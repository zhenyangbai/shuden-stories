"""Tests for issue deduplication, calibrated gating (PASS/RETRY/ESCALATE), and take ranking."""
from __future__ import annotations

from video_eval.config import EvalConfig
from video_eval.schemas import (
    CalibratedGate,
    CalibratedScore,
    EvalRequest,
    MediaSignals,
    SpecialistReport,
    TimestampedIssue,
)
from video_eval.synthesizer import compare_takes, synthesize_report


def _base_request(mode: str = "take") -> EvalRequest:
    return EvalRequest(
        video_uri="gs://shuden-stories-media/output/ep1/takes/shot01_take1.mp4",
        mode=mode,  # type: ignore[arg-type]
        expected_frame_count=192 if mode == "take" else None,
        source_app="shuden_stories",
        entity_id="lasttrain_s1e01_platform",
        shot_number=1 if mode == "take" else None,
    )


def _good_scores() -> list[CalibratedScore]:
    return [
        CalibratedScore(id="score_visual_physics", dimension="visual_physics", score_normalized=0.90, confidence=0.88),
        CalibratedScore(id="score_audio_lipsync", dimension="audio_lipsync", score_normalized=0.88, confidence=0.85),
        CalibratedScore(id="score_rubric_script", dimension="rubric_script", score_normalized=0.92, confidence=0.90),
        CalibratedScore(id="score_viewer_engagement", dimension="viewer_engagement", score_normalized=0.82, confidence=0.80),
    ]


def _good_gates() -> list[CalibratedGate]:
    return [
        CalibratedGate(id="gate_critical_visual_defect", probability=0.05, confidence=0.92, passed=True),
        CalibratedGate(id="gate_lipsync_or_silent_violation", probability=0.08, confidence=0.89, passed=True),
    ]


def test_pass_verdict_and_deduplication() -> None:
    req = _base_request("take")
    sig = MediaSignals(duration_s=8.0, fps=24.0, frame_count=192, scene_cut_timestamps=[])
    reps = [
        SpecialistReport(
            specialist="visual_physics",
            raw_score_0_10=8.8,
            issues=[
                TimestampedIssue(start_s=2.0, end_s=2.5, dimension="visual_physics", severity="low", title="Minor grain", suggested_fix="Keep"),
                TimestampedIssue(start_s=2.2, end_s=2.6, dimension="visual_physics", severity="medium", title="Grain spike", confirmed_by_zoom=True, suggested_fix="Denoise"),
            ],
        ),
        SpecialistReport(specialist="audio_lipsync", raw_score_0_10=8.5),
        SpecialistReport(specialist="rubric_script", raw_score_0_10=9.0),
        SpecialistReport(specialist="viewer_engagement", raw_score_0_10=8.0),
    ]
    report = synthesize_report(req, sig, None, reps, _good_gates(), _good_scores(), cfg=EvalConfig())
    assert report.verdict == "PASS"
    assert report.overall_score_0_10 >= 8.0
    # Two overlapping visual_physics issues at ~2.0s should merge into 1, preserving higher severity & confirmed_by_zoom
    assert len(report.issues) == 1
    assert report.issues[0].severity == "medium"
    assert report.issues[0].confirmed_by_zoom is True


def test_hard_gate_failure_triggers_retry_and_low_confidence_triggers_escalate() -> None:
    req = _base_request("take")
    sig = MediaSignals(duration_s=8.0, fps=24.0, frame_count=192)
    reps = [SpecialistReport(specialist="visual_physics", raw_score_0_10=8.0)]

    # High-confidence hard gate failure -> RETRY
    failed_high_conf = [
        CalibratedGate(
            id="gate_lipsync_or_silent_violation",
            probability=0.88,
            confidence=0.86,
            passed=False,
            description="Lips moved during silent beat",
        )
    ]
    rep_retry = synthesize_report(req, sig, None, reps, failed_high_conf, _good_scores(), cfg=EvalConfig())
    assert rep_retry.verdict == "RETRY"
    assert any("gate_lipsync_or_silent_violation" in h for h in rep_retry.rewrite_instructions)

    # Low-confidence borderline hard gate failure -> ESCALATE
    failed_low_conf = [
        CalibratedGate(
            id="gate_lipsync_or_silent_violation",
            probability=0.58,
            confidence=0.45,
            passed=False,
            description="Ambiguous mouth motion",
        )
    ]
    rep_esc = synthesize_report(req, sig, None, reps, failed_low_conf, _good_scores(), cfg=EvalConfig())
    assert rep_esc.verdict == "ESCALATE"


def test_deterministic_frame_count_mismatch_forces_retry() -> None:
    req = _base_request("take")
    sig = MediaSignals(duration_s=7.0, fps=24.0, frame_count=168)  # expected 192
    reps = [SpecialistReport(specialist="visual_physics", raw_score_0_10=9.0)]
    report = synthesize_report(req, sig, None, reps, _good_gates(), _good_scores(), cfg=EvalConfig())
    assert report.verdict == "RETRY"
    assert any(i.title == "Frame count mismatch" and i.severity == "critical" for i in report.issues)


def test_compare_takes_selects_best_passing_take() -> None:
    sig = MediaSignals(duration_s=8.0, fps=24.0, frame_count=192)
    req1 = _base_request("take")
    req1.video_uri = "gs://bucket/take1.mp4"
    req2 = _base_request("take")
    req2.video_uri = "gs://bucket/take2.mp4"

    r1 = synthesize_report(
        req1,
        sig,
        None,
        [SpecialistReport(specialist="visual_physics", raw_score_0_10=7.9)],
        _good_gates(),
        [CalibratedScore(id="s1", dimension="visual_physics", score_normalized=0.79, confidence=0.8)],
        cfg=EvalConfig(),
    )
    r2 = synthesize_report(
        req2,
        sig,
        None,
        [SpecialistReport(specialist="visual_physics", raw_score_0_10=9.4)],
        _good_gates(),
        [CalibratedScore(id="s2", dimension="visual_physics", score_normalized=0.95, confidence=0.9)],
        cfg=EvalConfig(),
    )

    comp = compare_takes([r1, r2])
    assert comp.winner_video_uri == "gs://bucket/take2.mp4"
    assert comp.winner_verdict == "PASS"
    assert comp.ranking[0].video_uri == "gs://bucket/take2.mp4"
    assert comp.ranking[0].rank == 1


def test_fallback_calibration_anchors_zero_high_scores_and_dedups_cross_critic_gates() -> None:
    from video_eval.adapters.shuden import SHUDEN_FRAME_ENDPOINT_GATE, build_take_eval_request, build_episode_eval_request
    from video_eval.calibrate import calibrate_evaluation

    cfg = EvalConfig(gemini_api_key="")  # force Vertex specialist_fallback
    req = _base_request("take")
    req.rubric = [SHUDEN_FRAME_ENDPOINT_GATE]
    sig = MediaSignals(duration_s=8.0, fps=24.0, frame_count=192)

    # 1. Zero critical/high issues with compressed 6.8 raw LLM scores -> anchored into >= 7.8 PASS band
    clean_reps = [
        SpecialistReport(
            specialist="visual_physics",
            raw_score_0_10=6.8,
            issues=[TimestampedIssue(start_s=3.0, end_s=4.0, dimension="visual_physics", severity="low", title="Soft distant bokeh")],
        ),
        SpecialistReport(
            specialist="audio_lipsync",
            raw_score_0_10=6.9,
            issues=[TimestampedIssue(start_s=0.0, end_s=8.0, dimension="audio_lipsync", severity="low", title="Quiet ambience")],
        ),
        SpecialistReport(specialist="rubric_script", raw_score_0_10=7.0, issues=[]),
    ]
    gates, scores, backend = calibrate_evaluation(req, sig, clean_reps, cfg=cfg)
    assert backend == "specialist_fallback"
    assert all(g.passed for g in gates)
    rep = synthesize_report(req, sig, None, clean_reps, gates, scores, calibration_backend=backend, cfg=cfg)
    assert rep.verdict == "PASS"
    assert rep.overall_score_0_10 >= 7.8

    # 2. Duplicate overlapping high endpoint issue reported by two critics at [7.2s-8.0s] collapses to 1 hit (does not trip hard gate)
    dup_reps = [
        SpecialistReport(
            specialist="visual_physics",
            raw_score_0_10=6.6,
            issues=[TimestampedIssue(start_s=7.2, end_s=8.0, dimension="visual_physics", severity="high", title="Ending keyframe gaze drift")],
        ),
        SpecialistReport(
            specialist="rubric_script",
            raw_score_0_10=6.7,
            issues=[TimestampedIssue(start_s=7.3, end_s=8.0, dimension="rubric_script", severity="high", title="Ending keyframe gaze mismatch")],
        ),
    ]
    dup_gates, _, _ = calibrate_evaluation(req, sig, dup_reps, cfg=cfg)
    ep_gate = next(g for g in dup_gates if g.id == "shuden_frame_endpoints")
    assert ep_gate.passed is True

    # 3. Inner-voiceover muted shot does not expect VO audio in raw single-take ASR, but does in full episode mode
    ep_spec = {
        "episode_id": "s6e05",
        "title": "Ep 5",
        "style": "Stationary escalator in Hong Kong",
        "shots": [
            {
                "prompt": "Nobody speaks on camera.",
                "mute": True,
                "voiceover": {"text": "…でも、これくらいの高さのほうが落ち着く。", "at": 4.0, "voice": "Aoede"},
            }
        ],
    }
    take_req = build_take_eval_request(ep_spec, shot_number=1, take_uri="gs://b/t1.mp4")
    assert take_req.script_beats[0].expected_dialogue is None
    assert take_req.script_beats[0].silent_lips is False
    ep_req = build_episode_eval_request(ep_spec, video_uri="gs://b/final.mp4")
    assert ep_req.script_beats[0].expected_dialogue == "…でも、これくらいの高さのほうが落ち着く。"


def test_pipeline_keyframe_isolation_and_top_of_prompt_rewrite_focus(tmp_path) -> None:
    import json as _json
    import sys as _sys
    import pathlib as _pathlib

    pipe_dir = _pathlib.Path(__file__).resolve().parents[2] / "pipeline"
    if str(pipe_dir) not in _sys.path:
        _sys.path.insert(0, str(pipe_dir))
    import engine as _engine
    import engine_cast as _engine_cast

    # Verify k0..k4 are excluded from load_refs
    refs_dir = tmp_path / "refs_test"
    refs_dir.mkdir()
    tiny_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
    (refs_dir / "opening.png").write_bytes(tiny_png)
    (refs_dir / "k0.png").write_bytes(tiny_png)
    (refs_dir / "k1.png").write_bytes(tiny_png)
    old_refs = _engine.REFS
    try:
        _engine.REFS = refs_dir
        loaded = _engine.load_refs()
        assert len(loaded) == 1  # opening.png only, never k0/k1
    finally:
        _engine.REFS = old_refs

    # Verify generate_shot with prev_frame + next_frame sends ONLY 2 images (no R2V ref bleed) and puts rewrite_focus on top
    captured: dict = {}

    class _FakeInteractions:
        def create(self, **kwargs):
            captured.update(kwargs)

            class _Out:
                output_video = type("V", (), {"data": __import__("base64").b64encode(b"fake").decode()})()

            return _Out()

    fake_client = type("C", (), {"interactions": _FakeInteractions()})()
    f1 = tmp_path / "k1.png"
    f2 = tmp_path / "k2.png"
    f1.write_bytes(tiny_png)
    f2.write_bytes(tiny_png)
    ep = {
        "style": "HK night escalator",
        "shots": [
            {"prompt": "Shot 1 secret text"},
            {
                "prompt": "Aoi teases Kohei.",
                "rewrite_focus": "Keep both characters facing each other with empty hands.",
                "audio": "Night ambience",
            },
            {"prompt": "Shot 3 secret text"},
        ],
    }
    dest = tmp_path / "shot02.mp4"
    _engine.generate_shot(fake_client, [{"type": "image", "mime_type": "image/png", "data": "AAA"}], ep, 1, "1080p", dest, f1, f2)
    inp = captured["input"]
    img_parts = [p for p in inp if p["type"] == "image"]
    txt_part = next(p["text"] for p in inp if p["type"] == "text")
    assert len(img_parts) == 2  # strictly [prev_frame, next_frame], extra refs suppressed!
    assert "CRITICAL DIRECTOR FIX FOR THIS TAKE (MUST FOLLOW): Keep both characters facing each other" in txt_part
    assert txt_part.index("CRITICAL DIRECTOR FIX") < txt_part.index("SETTING & STYLE")
    assert "Shot 1 secret text" not in txt_part
    assert "Shot 3 secret text" not in txt_part

    # Verify verbose speaker parenthetical is formatted cleanly without '. says:'
    src_json = tmp_path / "ep.json"
    ep_voice = {
        "voice": True,
        "shots": [
            {
                "prompt": "Kohei smiles.",
                "speaker": "Kohei only (speaking aloud with clearly visible lip movement). Aoi never speaks.",
                "line": "…あ、景色がいいですね。",
            }
        ],
    }
    src_json.write_text(_json.dumps(ep_voice), encoding="utf-8")
    built_path = _engine_cast._build_episode(ep_voice, src_json)
    built = _json.loads(built_path.read_text(encoding="utf-8"))
    assert 'Kohei speaks aloud: "…あ、景色がいいですね。"' in built["shots"][0]["prompt"]
    assert ". says:" not in built["shots"][0]["prompt"]
