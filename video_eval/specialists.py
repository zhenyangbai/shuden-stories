"""Four parallel multimodal specialist critics for evidence-grounded video evaluation."""
from __future__ import annotations

import json
import pathlib
import random
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from google.genai import types

from .config import EvalConfig, get_genai_client, load_config
from .schemas import (
    DimensionName,
    EvalRequest,
    MediaSignals,
    SeverityLevel,
    SpecialistReport,
    TimestampedIssue,
    TranscriptReport,
)
from .signals import extract_frame_strip

SCORING_ANCHOR = (
    "SCORING ANCHOR (calibrate 0–10 realistically for AI-generated vertical micro-dramas):\n"
    "- 9.0–10.0: Exceptional, cinema-grade, virtually flawless.\n"
    "- 7.8–8.9: Shippable (PASS) — natural acting/physics/audio that works on a phone screen; may have minor `low`/`medium` "
    "generative quirks (subtle acting variation like omitting a small shrug, slight end-of-shot gaze/arm posture difference "
    "while scene & framing match, soft distant bokeh signage, quiet raw-take ambient LUFS, minor hand/prop softness).\n"
    "- 6.0–6.9: Needs retry — has at least ONE genuine HIGH-severity deal-breaker a normal viewer immediately notices.\n"
    "- 4.0–5.9: Clear failure — broken lip-sync, wrong/missing spoken Japanese words, unwanted jump cut, obvious anatomy/prop teleportation, or distracting extra.\n"
    "- 0.0–3.9: Severe failure / unusable.\n"
    "CRITICAL CALIBRATION RULE: Reserve `critical` and `high` STRICTLY for unmistakable deal-breakers visible at normal "
    "playback speed on a phone (unintended jump cut, wrong scene/camera angle, wrong spoken word, visible talking on a silent "
    "beat, hallucinated/vanishing prop, or unscripted stranger). Subtle performance nuances, minor posture/gaze differences "
    "at endpoints when camera framing and positions match, or quiet room-tone audio MUST be `low` or `medium`, NEVER `high`. "
    "If you report ZERO `critical` and ZERO `high` issues, your `raw_score_0_10` MUST be in 7.8–8.9.\n"
)

PERSONA_PROMPTS: dict[str, str] = {
    "late_night_scroller": (
        "You are an ordinary person scrolling vertical short-form video feeds on your phone late at night. "
        "You have NEVER heard of this channel or series. You swipe away within 1–2 seconds if nothing hooks you."
    ),
    "genre_enthusiast": (
        "You love cinematic micro-dramas and short storytelling, but you have high taste and immediately notice "
        "awkward pacing, flat emotion, or AI uncanniness."
    ),
    "critical_editor": (
        "You are a ruthless short-form video editor judging retention mechanics: 0–2s hook clarity, visual payoff, "
        "caption readability, and whether viewers will watch the next episode."
    ),
}


def _guess_mime(uri: str, default: str) -> str:
    lower = uri.lower()
    if lower.endswith(".png"):
        return "image/png"
    if lower.endswith((".jpg", ".jpeg")):
        return "image/jpeg"
    if lower.endswith(".webp"):
        return "image/webp"
    if lower.endswith(".mp4"):
        return "video/mp4"
    if lower.endswith(".mov"):
        return "video/quicktime"
    if lower.endswith(".webm"):
        return "video/webm"
    return default


def _to_part(uri_or_path: str, *, default_mime: str, use_vertex_gs: bool = True) -> types.Part | None:
    if not uri_or_path:
        return None
    mime = _guess_mime(uri_or_path, default_mime)
    if uri_or_path.startswith("gs://"):
        if use_vertex_gs:
            # Verify reference images exist in GCS so a deleted/missing ref never crashes Vertex AI with 404
            if mime.startswith("image/") and "/" in uri_or_path[5:]:
                try:
                    from google.cloud import storage

                    bkt, blob_name = uri_or_path[5:].split("/", 1)
                    if not storage.Client().bucket(bkt).blob(blob_name).exists():
                        return None
                except Exception:
                    pass
            return types.Part.from_uri(file_uri=uri_or_path, mime_type=mime)
        return None
    p = pathlib.Path(uri_or_path)
    if p.exists() and p.is_file():
        return types.Part.from_bytes(data=p.read_bytes(), mime_type=mime)
    return None


def _parse_issues(
    raw_issues: list[dict[str, Any]],
    *,
    default_dimension: DimensionName,
    specialist: str,
) -> list[TimestampedIssue]:
    issues: list[TimestampedIssue] = []
    valid_dims = {"visual_physics", "audio_lipsync", "rubric_script", "viewer_engagement", "technical"}
    valid_sevs = {"critical", "high", "medium", "low"}
    for item in raw_issues:
        dim = item.get("dimension", default_dimension)
        if dim not in valid_dims:
            dim = default_dimension
        sev = str(item.get("severity", "medium")).lower()
        if sev not in valid_sevs:
            sev = "medium"
        start_s = max(0.0, float(item.get("start_s", 0.0) or 0.0))
        end_s = max(start_s, float(item.get("end_s", start_s + 0.5) or start_s))
        issues.append(
            TimestampedIssue(
                start_s=round(start_s, 2),
                end_s=round(end_s, 2),
                dimension=dim,  # type: ignore[arg-type]
                severity=sev,  # type: ignore[arg-type]
                title=str(item.get("title") or item.get("category") or "Issue"),
                description=str(item.get("description") or item.get("issue") or ""),
                suggested_fix=str(item.get("suggested_fix") or ""),
                confirmed_by_zoom=bool(item.get("confirmed_by_zoom", False)),
                source_specialist=specialist,
            )
        )
    return issues


def _call_json_model(
    contents: list[Any],
    *,
    model: str,
    cfg: EvalConfig,
    temperature: float = 0.15,
) -> dict[str, Any]:
    client = get_genai_client(cfg)
    last_exc: Exception | None = None
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=temperature,
                ),
            )
            return json.loads(resp.text or "{}")
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            msg = str(exc).lower()
            if attempt < 3 and ("429" in msg or "resource_exhausted" in msg or "503" in msg or "unavailable" in msg):
                time.sleep((2 ** attempt) * 4.0 + random.uniform(0.5, 2.5))
                continue
            raise
    raise last_exc or RuntimeError("Model call failed")


def run_visual_physics_critic(
    request: EvalRequest,
    signals: MediaSignals,
    *,
    local_video_path: pathlib.Path | None = None,
    evidence_dir: pathlib.Path | None = None,
    cfg: EvalConfig | None = None,
) -> SpecialistReport:
    """Specialist 1: Physics, anatomy, continuity, camera stability, and on-demand zoom verification."""
    cfg = cfg or load_config()
    video_source = str(local_video_path) if local_video_path and local_video_path.exists() else request.video_uri
    parts: list[Any] = []
    v_part = _to_part(video_source, default_mime="video/mp4", use_vertex_gs=cfg.use_vertexai)
    if v_part is not None:
        parts.append(v_part)

    if request.first_frame_uri:
        ff_part = _to_part(request.first_frame_uri, default_mime="image/png", use_vertex_gs=cfg.use_vertexai)
        if ff_part is not None:
            parts.append("PROVIDED STARTING KEYFRAME (video MUST begin matching this exact framing, poses, and scene at 0.0s):")
            parts.append(ff_part)

    if request.last_frame_uri:
        lf_part = _to_part(request.last_frame_uri, default_mime="image/png", use_vertex_gs=cfg.use_vertexai)
        if lf_part is not None:
            parts.append("PROVIDED ENDING KEYFRAME (video MUST finish matching this exact framing, poses, and scene at the final frame):")
            parts.append(lf_part)

    for ref_uri in request.reference_image_uris[:4]:
        rp = _to_part(ref_uri, default_mime="image/png", use_vertex_gs=cfg.use_vertexai)
        if rp is not None:
            parts.append(rp)

    for sheet_uri in (signals.contact_sheet_uri, signals.boundary_strip_uri):
        if sheet_uri:
            sp = _to_part(sheet_uri, default_mime="image/jpeg", use_vertex_gs=cfg.use_vertexai)
            if sp is not None:
                parts.append(sp)

    signal_context = {
        "duration_s": signals.duration_s,
        "fps": signals.fps,
        "frame_count": signals.frame_count,
        "resolution": f"{signals.width}x{signals.height}",
        "expected_cut_timestamps": request.expected_cut_timestamps,
        "detected_scene_cuts": signals.scene_cut_timestamps,
        "freeze_intervals": [iv.model_dump() for iv in signals.freeze_intervals],
        "black_intervals": [iv.model_dump() for iv in signals.black_intervals],
        "plugin_outputs": signals.plugin_outputs,
        "style_notes": request.style_notes,
    }

    endpoint_clause = ""
    if request.first_frame_uri or request.last_frame_uri:
        targets = []
        if request.first_frame_uri:
            targets.append("the PROVIDED STARTING KEYFRAME at 0.0s")
        if request.last_frame_uri:
            targets.append("the PROVIDED ENDING KEYFRAME at the final second")
        endpoint_clause = (
            f"5. KEYFRAME ENDPOINT ADHERENCE: Compare the video's opening/closing frames against {' and '.join(targets)}. "
            "Verify that the video matches the camera framing, setting, and core character positions/orientations. "
            "Mark `critical` ONLY if the model completely ignored an endpoint (e.g., wrong camera angle, characters facing "
            "front instead of turned away, or unrelated background). Mark `medium` or `low` (NOT `high`) for minor hand, "
            "arm, or subtle gaze variations when framing and character positions match.\n"
        )

    transition_clause = ""
    if request.mode == "episode" and request.expected_cut_timestamps:
        cuts_str = ", ".join(f"{t:.1f}s" for t in request.expected_cut_timestamps)
        transition_clause = (
            f"5. SHOT-TO-SHOT TRANSITIONS (inspect every shot boundary at {cuts_str} in both the video and the "
            "shot-boundary strip): check for jarring jump cuts, teleporting hands/head/gaze, posture snap-backs, "
            "camera framing or zoom shifts, sudden exposure/color-grade flicker, character face/wardrobe drift, "
            "abrupt exterior background swaps, or boundary freeze-frames. Report any distracting transition flaw "
            "with timestamps centered on the cut (e.g. 7.8s–8.3s) and a concrete suggested_fix.\n"
        )

    prompt = (
        "You are a calibrated Visual & Physics QA Critic for AI-generated vertical micro-dramas.\n"
        "Inspect the video, any provided reference frames, the timestamped contact sheet, and the shot-boundary strip.\n"
        f"{SCORING_ANCHOR}\n"
        f"DETERMINISTIC SIGNALS:\n{json.dumps(signal_context, ensure_ascii=False, indent=1)}\n\n"
        "Evaluate ONLY visual & physical integrity:\n"
        "1. PHYSICS & ANATOMY: extra/merged fingers, warped faces, sliding/floating feet, clipping through objects, "
        "impossible gravity, duplicating/vanishing props. (Only mark HIGH/CRITICAL if clearly distracting on a phone screen.)\n"
        "2. CONTINUITY & IDENTITY: character face/outfit/hair/prop drift vs reference frames (if provided) or across shot joins.\n"
        "3. CAMERA & FRAMING: unwanted cuts, snap-backs, sudden reframing, or distracting extras entering the frame.\n"
        "4. IMAGE QUALITY: distracting garbled text/signs, severe flicker, or major artifacts.\n"
        f"{endpoint_clause}{transition_clause}\n"
        "If any subtle visual defect needs closer high-FPS inspection, include up to 2 entries in `zoom_requests`.\n"
        'Reply ONLY with JSON: {"summary": "...", "raw_score_0_10": 0.0, '
        '"issues": [{"start_s": 0.0, "end_s": 1.0, "severity": "critical|high|medium|low", '
        '"title": "...", "description": "...", "suggested_fix": "..."}], '
        '"zoom_requests": [{"start_s": 1.0, "end_s": 2.5, "reason": "..."}]}'
    )
    parts.append(prompt)

    data = _call_json_model(parts, model=cfg.critic_model, cfg=cfg, temperature=0.15)
    issues = _parse_issues(
        data.get("issues", []),
        default_dimension="visual_physics",
        specialist="visual_physics_critic",
    )
    zoom_uris: list[str] = []

    # Bounded on-demand zoom verification loop
    zoom_reqs = data.get("zoom_requests") or []
    if local_video_path and local_video_path.exists() and evidence_dir and zoom_reqs and cfg.max_zoom_calls > 0:
        for idx, zreq in enumerate(zoom_reqs[: cfg.max_zoom_calls]):
            z_start = max(0.0, float(zreq.get("start_s", 0.0)))
            z_end = min(signals.duration_s or (z_start + 2.0), max(z_start + 0.5, float(zreq.get("end_s", z_start + 1.5))))
            z_reason = str(zreq.get("reason", "inspect suspected visual defect"))
            out_path = evidence_dir / f"zoom_visual_{idx + 1}.jpg"
            strip = extract_frame_strip(local_video_path, z_start, z_end, out_path, fps=8.0)
            if strip is None:
                continue
            zoom_uris.append(str(strip))
            z_part = _to_part(str(strip), default_mime="image/jpeg", use_vertex_gs=False)
            if z_part is None:
                continue
            z_prompt = (
                f"High-FPS (8 fps) zoomed frame strip for [{z_start:.2f}s – {z_end:.2f}s].\n"
                f"Suspected issue to verify: {z_reason}\n"
                'Reply ONLY with JSON: {"confirmed": true|false, "severity": "critical|high|medium|low", '
                '"title": "...", "description": "...", "suggested_fix": "..."}'
            )
            try:
                z_data = _call_json_model([z_part, z_prompt], model=cfg.critic_model, cfg=cfg, temperature=0.1)
                if z_data.get("confirmed"):
                    sev = str(z_data.get("severity", "high")).lower()
                    if sev not in {"critical", "high", "medium", "low"}:
                        sev = "high"
                    issues.append(
                        TimestampedIssue(
                            start_s=round(z_start, 2),
                            end_s=round(z_end, 2),
                            dimension="visual_physics",
                            severity=sev,  # type: ignore[arg-type]
                            title=str(z_data.get("title") or "Zoom-confirmed visual defect"),
                            description=str(z_data.get("description") or z_reason),
                            evidence_uri=str(strip),
                            suggested_fix=str(z_data.get("suggested_fix") or ""),
                            confirmed_by_zoom=True,
                            source_specialist="visual_physics_critic_zoom",
                        )
                    )
            except Exception:  # noqa: BLE001
                pass

    return SpecialistReport(
        specialist="visual_physics",
        summary=str(data.get("summary") or ""),
        raw_score_0_10=float(min(10.0, max(0.0, float(data.get("raw_score_0_10", 5.0))))),
        issues=issues,
        metrics={"zoom_checks_performed": len(zoom_uris)},
        model_used=cfg.critic_model,
        zoom_evidence_uris=zoom_uris,
    )


def run_audio_lipsync_critic(
    request: EvalRequest,
    signals: MediaSignals,
    transcript: TranscriptReport | None,
    *,
    local_video_path: pathlib.Path | None = None,
    cfg: EvalConfig | None = None,
) -> SpecialistReport:
    """Specialist 2: Verbatim dialogue accuracy, voice consistency, mouth-strip lip-sync, audio mix & captions."""
    cfg = cfg or load_config()
    video_source = str(local_video_path) if local_video_path and local_video_path.exists() else request.video_uri
    parts: list[Any] = []
    v_part = _to_part(video_source, default_mime="video/mp4", use_vertex_gs=cfg.use_vertexai)
    if v_part is not None:
        parts.append(v_part)

    if signals.mouth_strip_uri:
        mp = _to_part(signals.mouth_strip_uri, default_mime="image/jpeg", use_vertex_gs=cfg.use_vertexai)
        if mp is not None:
            parts.append(mp)

    context = {
        "loudness_lufs": signals.loudness_lufs,
        "true_peak_db": signals.true_peak_db,
        "speech_intervals": [iv.model_dump() for iv in signals.speech_intervals],
        "silence_intervals": [iv.model_dump() for iv in signals.silence_intervals],
        "verbatim_transcript": transcript.model_dump() if transcript else None,
        "script_beats": [
            {
                "shot": b.shot_number,
                "window_s": [b.start_s, b.end_s],
                "speaker": b.speaker,
                "expected_dialogue": b.expected_dialogue,
                "expected_caption": b.expected_caption,
                "silent_lips": b.silent_lips,
                "sound_cue": b.sound_cue,
            }
            for b in request.script_beats
        ],
    }

    take_note = (
        "NOTE: This is a raw single-shot TAKE — burned-in captions, inner-voice TTS, loudness normalization, and background "
        "music are added later during assembly. Do NOT penalize missing captions, missing voice-over, missing music, or quiet "
        "ambient LUFS (-24 to -45 LUFS) as long as any spoken on-camera dialogue is intelligible.\n"
        if request.mode == "take"
        else ""
    )
    prompt = (
        "You are a calibrated Audio, Dialogue & Lip-Sync QA Supervisor for AI-generated vertical micro-dramas.\n"
        "You are given the video, a 4 FPS cropped mouth-movement strip, deterministic speech/silence intervals, "
        "and a verbatim ASR transcript.\n"
        f"{SCORING_ANCHOR}\n"
        f"{take_note}"
        f"AUDIO & SCRIPT CONTEXT:\n{json.dumps(context, ensure_ascii=False, indent=1)}\n\n"
        "Evaluate fairly:\n"
        "1. DIALOGUE ACCURACY: Did the speaker deliver the expected meaning/lines naturally in the right language? Flag "
        "wrong words, glaring ad-libs, or garbled speech (minor natural Japanese particle/intonation variation is LOW).\n"
        "2. LIP-SYNC & SILENT LIPS: Using the 4 FPS mouth strip + speech intervals, do lips move in sync with spoken "
        "dialogue? For any beat where `silent_lips: true`, lips must stay closed — flag clear visible talking as HIGH or CRITICAL.\n"
        "3. VOICE & AUDIO MIX: Consistent speaker voice and clean ambience without jarring glitches or clipping.\n"
        "4. CAPTIONS (assembled episodes only): If burned-in captions exist, verify they match spoken dialogue and timing.\n\n"
        'Reply ONLY with JSON: {"summary": "...", "raw_score_0_10": 0.0, '
        '"lip_sync_ok": true|false, "silent_lips_violated": true|false, '
        '"issues": [{"start_s": 0.0, "end_s": 1.0, "severity": "critical|high|medium|low", '
        '"title": "...", "description": "...", "suggested_fix": "..."}]}'
    )
    parts.append(prompt)

    data = _call_json_model(parts, model=cfg.critic_model, cfg=cfg, temperature=0.15)
    issues = _parse_issues(
        data.get("issues", []),
        default_dimension="audio_lipsync",
        specialist="audio_lipsync_critic",
    )
    return SpecialistReport(
        specialist="audio_lipsync",
        summary=str(data.get("summary") or ""),
        raw_score_0_10=float(min(10.0, max(0.0, float(data.get("raw_score_0_10", 5.0))))),
        issues=issues,
        metrics={
            "lip_sync_ok": bool(data.get("lip_sync_ok", True)),
            "silent_lips_violated": bool(data.get("silent_lips_violated", False)),
        },
        model_used=cfg.critic_model,
    )


def run_rubric_script_critic(
    request: EvalRequest,
    signals: MediaSignals,
    transcript: TranscriptReport | None,
    *,
    local_video_path: pathlib.Path | None = None,
    cfg: EvalConfig | None = None,
) -> SpecialistReport:
    """Specialist 3: Verifies script beats, acting/story clarity, and custom rubric constraints."""
    cfg = cfg or load_config()
    video_source = str(local_video_path) if local_video_path and local_video_path.exists() else request.video_uri
    parts: list[Any] = []
    v_part = _to_part(video_source, default_mime="video/mp4", use_vertex_gs=cfg.use_vertexai)
    if v_part is not None:
        parts.append(v_part)

    for ref_uri in request.reference_image_uris[:2]:
        rp = _to_part(ref_uri, default_mime="image/png", use_vertex_gs=cfg.use_vertexai)
        if rp is not None:
            parts.append(rp)

    context = {
        "title": request.title,
        "mode": request.mode,
        "duration_s": signals.duration_s,
        "script_beats": [b.model_dump() for b in request.script_beats],
        "rubric": [r.model_dump() for r in request.rubric],
        "transcript_full_text": transcript.full_text if transcript else "",
    }

    prompt = (
        "You are a calibrated Script Supervisor & Rubric Evaluator for AI-generated vertical micro-dramas.\n"
        "Compare the video against the script beat(s) and custom rubric items below.\n"
        f"{SCORING_ANCHOR}\n"
        f"SCRIPT & RUBRIC:\n{json.dumps(context, ensure_ascii=False, indent=1)}\n\n"
        "Evaluate fairly:\n"
        "1. BEAT EXECUTION: Did the core scripted action and emotional tone come through clearly and naturally?\n"
        "2. NEGATIVE CONSTRAINTS: Were hard constraints respected (NOBODY_ELSE, DOORS_SHUT, LOCKED_CAMERA)?\n"
        "3. RUBRIC ITEMS: Evaluate each custom rubric item and report pass/fail with timestamps.\n\n"
        'Reply ONLY with JSON: {"summary": "...", "raw_score_0_10": 0.0, '
        '"beat_results": [{"shot_number": 1, "passed": true|false, "note": "..."}], '
        '"rubric_results": [{"id": "...", "passed": true|false, "note": "..."}], '
        '"issues": [{"start_s": 0.0, "end_s": 1.0, "severity": "critical|high|medium|low", '
        '"title": "...", "description": "...", "suggested_fix": "..."}]}'
    )
    parts.append(prompt)

    data = _call_json_model(parts, model=cfg.critic_model, cfg=cfg, temperature=0.15)
    issues = _parse_issues(
        data.get("issues", []),
        default_dimension="rubric_script",
        specialist="rubric_script_critic",
    )
    return SpecialistReport(
        specialist="rubric_script",
        summary=str(data.get("summary") or ""),
        raw_score_0_10=float(min(10.0, max(0.0, float(data.get("raw_score_0_10", 5.0))))),
        issues=issues,
        metrics={
            "beat_results": data.get("beat_results", []),
            "rubric_results": data.get("rubric_results", []),
        },
        model_used=cfg.critic_model,
    )


def run_viewer_engagement_critic(
    request: EvalRequest,
    *,
    local_video_path: pathlib.Path | None = None,
    cfg: EvalConfig | None = None,
) -> SpecialistReport:
    """Specialist 4: Strictly blind multi-persona 'stranger in the feed' retention & hook critic."""
    cfg = cfg or load_config()
    if request.viewer_runs <= 0:
        return SpecialistReport(
            specialist="viewer_engagement",
            summary="Viewer engagement simulation skipped (viewer_runs=0).",
            raw_score_0_10=7.5,
            metrics={"skipped": True},
            model_used="skipped",
        )

    video_source = str(local_video_path) if local_video_path and local_video_path.exists() else request.video_uri
    v_part = _to_part(video_source, default_mime="video/mp4", use_vertex_gs=cfg.use_vertexai)

    personas = request.viewer_personas or ["late_night_scroller"]
    run_personas = [personas[i % len(personas)] for i in range(request.viewer_runs)]

    def _single_run(persona_key: str) -> dict[str, Any]:
        persona_desc = PERSONA_PROMPTS.get(persona_key, PERSONA_PROMPTS["late_night_scroller"])
        prompt = (
            f"{persona_desc}\n"
            "Watch every frame and listen to the audio second by second. Be brutally honest — do not be polite.\n"
            'Reply ONLY with JSON: {"first_impression_0_2s": "...", "would_swipe": true|false, '
            '"swipe_at_s": null, "why_swipe_or_stay": "...", '
            '"interest_by_2s": [{"t": 0, "interest_0_10": 5, "note": "..."}], '
            '"understood_story": "...", "confusing_moments": [{"t_s": 0.0, "what": "..."}], '
            '"strongest_moment": {"t_s": 0.0, "what": "...", "why": "..."}, '
            '"would_watch_next_episode": true|false, "better_opening": "...", '
            '"better_first_caption": "...", "hook_score_0_10": 5.0, "overall_score_0_10": 5.0}'
        )
        contents = [v_part, prompt] if v_part is not None else [prompt]
        res = _call_json_model(contents, model=cfg.fast_model, cfg=cfg, temperature=0.85)
        res["_persona"] = persona_key
        return res

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(4, len(run_personas))) as pool:
        for res in pool.map(_single_run, run_personas):
            results.append(res)

    hook_scores = [float(r.get("hook_score_0_10", 5.0)) for r in results]
    overall_scores = [float(r.get("overall_score_0_10", 5.0)) for r in results]
    swipe_times = [float(r["swipe_at_s"]) for r in results if r.get("would_swipe") and r.get("swipe_at_s") is not None]
    swiped_runs = sum(bool(r.get("would_swipe")) for r in results)
    next_ep_runs = sum(bool(r.get("would_watch_next_episode")) for r in results)

    hook_avg = round(statistics.mean(hook_scores), 2) if hook_scores else 5.0
    overall_avg = round(statistics.mean(overall_scores), 2) if overall_scores else 5.0
    median_swipe_s = round(statistics.median(swipe_times), 2) if swipe_times else None

    issues: list[TimestampedIssue] = []
    if hook_avg < 6.0:
        best_open = next((r.get("better_opening") for r in results if r.get("better_opening")), "")
        issues.append(
            TimestampedIssue(
                start_s=0.0,
                end_s=2.0,
                dimension="viewer_engagement",
                severity="high" if hook_avg < 4.5 else "medium",
                title="Weak 0–2s opening hook",
                description=f"Blind viewer hook average is {hook_avg}/10 ({swiped_runs}/{len(results)} swiped away).",
                suggested_fix=str(best_open or "Open on the strongest visual/emotional tension beat in the first 2 seconds."),
                source_specialist="viewer_engagement_critic",
            )
        )
    for r in results:
        for cm in r.get("confusing_moments") or []:
            t_s = float(cm.get("t_s", 0.0) or 0.0)
            issues.append(
                TimestampedIssue(
                    start_s=round(max(0.0, t_s), 2),
                    end_s=round(max(0.0, t_s) + 1.5, 2),
                    dimension="viewer_engagement",
                    severity="low",
                    title="Confusing moment for first-time viewer",
                    description=str(cm.get("what") or ""),
                    suggested_fix="Clarify visual staging or caption context.",
                    source_specialist="viewer_engagement_critic",
                )
            )

    summary = (
        f"Blind {len(results)}-persona panel: hook_avg={hook_avg}/10, overall_avg={overall_avg}/10, "
        f"swiped={swiped_runs}/{len(results)}"
        + (f" (median swipe @ {median_swipe_s}s)" if median_swipe_s is not None else " (watched to end)")
    )
    return SpecialistReport(
        specialist="viewer_engagement",
        summary=summary,
        raw_score_0_10=round((hook_avg * 0.45 + overall_avg * 0.55), 2),
        issues=issues,
        metrics={
            "runs": len(results),
            "hook_avg": hook_avg,
            "overall_avg": overall_avg,
            "swiped_runs": swiped_runs,
            "median_swipe_s": median_swipe_s,
            "next_ep_runs": next_ep_runs,
            "better_openings": [r.get("better_opening") for r in results if r.get("better_opening")],
            "better_captions": [r.get("better_first_caption") for r in results if r.get("better_first_caption")],
            "raw_runs": results,
        },
        model_used=cfg.fast_model,
    )


def run_all_specialists(
    request: EvalRequest,
    signals: MediaSignals,
    transcript: TranscriptReport | None,
    *,
    local_video_path: pathlib.Path | None = None,
    evidence_dir: pathlib.Path | None = None,
    cfg: EvalConfig | None = None,
) -> list[SpecialistReport]:
    """Execute all 4 specialist critics in parallel."""
    cfg = cfg or load_config()
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_vis = pool.submit(
            run_visual_physics_critic,
            request,
            signals,
            local_video_path=local_video_path,
            evidence_dir=evidence_dir,
            cfg=cfg,
        )
        f_aud = pool.submit(
            run_audio_lipsync_critic,
            request,
            signals,
            transcript,
            local_video_path=local_video_path,
            cfg=cfg,
        )
        f_rub = pool.submit(
            run_rubric_script_critic,
            request,
            signals,
            transcript,
            local_video_path=local_video_path,
            cfg=cfg,
        )
        f_eng = pool.submit(
            run_viewer_engagement_critic,
            request,
            local_video_path=local_video_path,
            cfg=cfg,
        )
        return [f_vis.result(), f_aud.result(), f_rub.result(), f_eng.result()]
