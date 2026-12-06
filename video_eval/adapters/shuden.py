"""Shuden Stories adapter: translates episode JSON specs & house rules into video_eval requests."""
from __future__ import annotations

import json
import os
import pathlib
import re
import uuid
from typing import Any

from google.cloud import bigquery

from ..config import EvalConfig, load_config
from ..schemas import EvalReport, EvalRequest, MouthROI, RubricItem, ScriptBeat

# Standard Shuden 1080x1920 vertical 2-character mouth ROIs (matching pipeline/scripts/lipcheck.sh)
SHUDEN_DEFAULT_MOUTH_ROIS = [
    MouthROI(label="left_char", x=250, y=1040, width=220, height=150),
    MouthROI(label="right_char", x=610, y=1040, width=220, height=150),
]

SHUDEN_HOUSE_RUBRIC: list[RubricItem] = [
    RubricItem(
        id="shuden_nobody_else",
        dimension="rubric_script",
        description="Are there any unintended background extras or strangers visible at the edges of the frame (NOBODY_ELSE rule)?",
        check_type="hard_gate",
        fail_when_true=True,
        true_description="An unscripted extra, bystander, or stray limb appears in the frame.",
        false_description="Only the scripted characters appear; the platform/train is otherwise empty.",
    ),
    RubricItem(
        id="shuden_doors_shut",
        dimension="visual_physics",
        description="If inside a moving train, are the train doors visibly open while moving (DOORS_SHUT rule)?",
        check_type="hard_gate",
        fail_when_true=True,
        true_description="Train doors are open while the train is in motion.",
        false_description="Doors are closed during motion, or scene is not inside a moving train.",
    ),
    RubricItem(
        id="shuden_no_garbled_text",
        dimension="visual_physics",
        description="Are there distracting garbled/AI-mangled Japanese or English signs, logos, or unreadable clocks?",
        check_type="score",
        levels=[
            "Severe garbled AI text dominates the frame.",
            "Noticeable mangled signage.",
            "Minor background text artifacts.",
            "Clean signage or properly blurred background.",
            "Completely natural, artifact-free visuals with crisp intended captions only.",
        ],
    ),
]

SHUDEN_EPISODE_TRANSITION_RUBRIC: list[RubricItem] = [
    RubricItem(
        id="shuden_shot_transitions",
        dimension="visual_physics",
        description=(
            "Rate the smoothness and continuity of transitions across every shot boundary "
            "(e.g. 8s, 16s, 24s): pose/gaze continuity, locked camera framing, lighting/colour consistency, "
            "character identity stability, and seamless exterior motion without jarring jump cuts or snap-backs."
        ),
        check_type="score",
        levels=[
            "Jarring jump cuts, teleporting poses/props, or abrupt camera/lighting snaps across shot joins.",
            "Noticeable continuity jumps (posture, gaze, face/outfit drift, or abrupt background swap) at one or more shot boundaries.",
            "Mostly continuous across shots with minor posture, timing, or background-motion hiccups at a join.",
            "Smooth, natural shot-to-shot flow with only subtle micro-shifts at a boundary.",
            "Seamless cinematic continuity across every shot join — pose, gaze, framing, lighting, and exterior motion flow cleanly.",
        ],
    ),
]


SHUDEN_FRAME_ENDPOINT_GATE = RubricItem(
    id="shuden_frame_endpoints",
    dimension="visual_physics",
    description=(
        "Does the video fail to match the provided starting frame at 0.0s or fail to land on the provided "
        "ending frame at the final second (wrong composition, camera angle, character poses, or scene)? "
        "(Only applies to the starting/ending frames explicitly provided.)"
    ),
    check_type="hard_gate",
    fail_when_true=True,
    true_description="The video ignores or clearly diverges from a provided starting frame at 0.0s or ending frame at the final second.",
    false_description="The video begins matching the provided starting frame and/or ends matching the provided ending frame cleanly.",
)


PIPELINE_DIR = pathlib.Path(__file__).resolve().parents[2] / "pipeline"


def _gcs_blob_exists(gs_uri: str) -> bool:
    if not gs_uri.startswith("gs://") or "/" not in gs_uri[5:]:
        return False
    try:
        from google.cloud import storage

        bkt_name, blob_name = gs_uri[5:].split("/", 1)
        project = os.environ.get("GOOGLE_CLOUD_PROJECT", "shuden-stories")
        return storage.Client(project=project).bucket(bkt_name).blob(blob_name).exists()
    except Exception:
        return False


def _resolve_frame_uri(val: str | None) -> str | None:
    if not val:
        return None
    s = str(val).strip()
    if not s:
        return None
    if s.startswith("gs://"):
        return s if _gcs_blob_exists(s) else None
    if s.startswith(("http://", "https://")):
        return s
    bucket = os.environ.get("GCS_BUCKET", "shuden-stories-media")
    clean = s.lstrip("/")
    cand = None
    if clean.startswith("refs_"):
        cand = f"gs://{bucket}/refs/{clean}"
    elif clean.startswith(("refs/", "portraits/", "output/")):
        cand = f"gs://{bucket}/{clean}"
    if cand:
        return cand if _gcs_blob_exists(cand) else None
    p = pathlib.Path(s)
    if not p.is_absolute():
        p = PIPELINE_DIR / p
    return str(p) if p.exists() else None


def _load_episode_spec(episode_spec: str | pathlib.Path | dict[str, Any]) -> tuple[dict[str, Any], str]:
    if isinstance(episode_spec, dict):
        return episode_spec, str(episode_spec.get("episode_id") or episode_spec.get("title") or "episode")
    p = pathlib.Path(episode_spec)
    candidates = [
        p,
        PIPELINE_DIR / "output" / p.stem / f"{p.stem}.json",
        PIPELINE_DIR / p,
    ]
    for cand in candidates:
        if cand.exists():
            return json.loads(cand.read_text(encoding="utf-8")), cand.stem
    raise FileNotFoundError(f"Episode spec not found: {episode_spec} (searched {[str(c) for c in candidates]})")


def _shot_to_beat(
    shot: dict[str, Any],
    shot_number: int,
    start_s: float,
    duration_s: float = 8.0,
    *,
    include_voiceover: bool = True,
) -> ScriptBeat:
    prompt_text = str(shot.get("prompt") or "")
    line = shot.get("line")

    constraints = ["NOBODY_ELSE", "LOCKED_CAMERA"]
    if re.search(r"\b(train|tram|subway|carriage)\b", prompt_text, flags=re.IGNORECASE):
        constraints.append("DOORS_SHUT")

    vo_text = shot.get("voiceover", {}).get("text") if isinstance(shot.get("voiceover"), dict) else None
    expected_dlg = line or (vo_text if include_voiceover else None)
    return ScriptBeat(
        shot_number=shot_number,
        start_s=start_s,
        end_s=start_s + duration_s,
        action=prompt_text,
        speaker=shot.get("speaker"),
        expected_dialogue=expected_dlg,
        language="ja",
        expected_caption=shot.get("caption"),
        sound_cue=shot.get("audio"),
        silent_lips=False,
        constraints=constraints,
    )


def _append_taste_style_notes(base_notes: str, ep_id: str) -> str:
    try:
        import sys

        _agents_dir = str(pathlib.Path(__file__).resolve().parents[2] / "agents")
        if _agents_dir not in sys.path:
            sys.path.insert(0, _agents_dir)
        from shuden_factory.taste_memory import load_taste_prompt_notes

        taste = load_taste_prompt_notes(ep_id[:2], limit=5)
        if taste:
            return f"{base_notes}\nLEARNED DIRECTOR TASTE PREFERENCES:\n{taste}"
    except Exception:
        pass
    return base_notes


def build_take_eval_request(
    episode_spec: str | pathlib.Path | dict[str, Any],
    *,
    shot_number: int,
    take_uri: str,
    reference_image_uris: list[str] | None = None,
    first_frame_uri: str | None = None,
    last_frame_uri: str | None = None,
    viewer_runs: int = 0,
) -> EvalRequest:
    """Translate a single Shuden Stories 8-second shot take into an EvalRequest."""
    ep, ep_id = _load_episode_spec(episode_spec)
    shots = ep.get("shots") or []
    if not (1 <= shot_number <= len(shots)):
        raise ValueError(f"shot_number={shot_number} out of range for episode with {len(shots)} shots.")

    shot = shots[shot_number - 1]
    beat = _shot_to_beat(
        shot,
        shot_number=shot_number,
        start_s=0.0,
        duration_s=8.0,
        include_voiceover=not bool(shot.get("mute")),
    )

    ff_uri = _resolve_frame_uri(first_frame_uri) or _resolve_frame_uri(shot.get("first_frame"))
    if not ff_uri and shot_number == 1:
        ff_uri = _resolve_frame_uri(ep.get("first_frame"))
    lf_uri = _resolve_frame_uri(last_frame_uri) or _resolve_frame_uri(shot.get("last_frame"))

    style_text = str(ep.get("style") or "")
    is_transit_vehicle = bool(
        re.search(r"\b(train|tram|subway|carriage)\b", f"{style_text} {beat.action}", flags=re.IGNORECASE)
    )
    rubric = [
        item for item in SHUDEN_HOUSE_RUBRIC
        if item.id != "shuden_doors_shut" or is_transit_vehicle
    ]
    if ff_uri or lf_uri:
        rubric.append(SHUDEN_FRAME_ENDPOINT_GATE)

    plugins = []
    if is_transit_vehicle:
        plugins.append("shuden_pole_direction")

    return EvalRequest(
        video_uri=take_uri,
        reference_image_uris=reference_image_uris or [],
        first_frame_uri=ff_uri,
        last_frame_uri=lf_uri,
        rubric=rubric,
        script_beats=[beat],
        mode="take",
        expected_frame_count=192,
        expected_fps=24.0,
        expected_cut_timestamps=[],
        mouth_rois=list(SHUDEN_DEFAULT_MOUTH_ROIS),
        viewer_runs=viewer_runs,
        domain_plugins=plugins,
        source_app="shuden_stories",
        entity_id=ep_id,
        shot_number=shot_number,
        title=f"{ep.get('title', ep_id)} — Shot {shot_number}",
        style_notes=_append_taste_style_notes(f"CHARACTERS: {ep.get('character', '')}\nSTYLE: {style_text}", ep_id),
    )


def build_episode_eval_request(
    episode_spec: str | pathlib.Path | dict[str, Any],
    *,
    video_uri: str,
    reference_image_uris: list[str] | None = None,
    viewer_runs: int = 3,
) -> EvalRequest:
    """Translate a full assembled Shuden Stories episode (4 x 8s shots) into an EvalRequest."""
    ep, ep_id = _load_episode_spec(episode_spec)
    shots = ep.get("shots") or []
    beats = [_shot_to_beat(s, shot_number=i + 1, start_s=i * 8.0, duration_s=8.0) for i, s in enumerate(shots)]
    cuts = [float((i + 1) * 8.0) for i in range(max(0, len(shots) - 1))]

    return EvalRequest(
        video_uri=video_uri,
        reference_image_uris=reference_image_uris or [],
        rubric=list(SHUDEN_HOUSE_RUBRIC) + list(SHUDEN_EPISODE_TRANSITION_RUBRIC),
        script_beats=beats,
        mode="episode",
        expected_frame_count=192 * len(shots) if shots else None,
        expected_fps=24.0,
        expected_cut_timestamps=cuts,
        mouth_rois=list(SHUDEN_DEFAULT_MOUTH_ROIS),
        viewer_runs=viewer_runs,
        domain_plugins=[],
        source_app="shuden_stories",
        entity_id=ep_id,
        shot_number=None,
        title=str(ep.get("title") or ep_id),
        style_notes=_append_taste_style_notes(f"CHARACTERS: {ep.get('character', '')}\nSTYLE: {ep.get('style', '')}", ep_id),
    )


def mirror_to_shuden_qa_runs(
    report: EvalReport,
    *,
    episode_id: str | None = None,
    shot_number: int | None = None,
    cfg: EvalConfig | None = None,
) -> dict[str, Any]:
    """Write a backward-compatible summary row to `shuden_stories.qa_runs`."""
    cfg = cfg or load_config()
    ep_id = episode_id or report.entity_id or "unknown"
    shot_num = shot_number if shot_number is not None else report.shot_number

    viewer_rep = next((r for r in report.specialist_reports if r.specialist == "viewer_engagement"), None)
    v_metrics = viewer_rep.metrics if viewer_rep else {}

    decision_map = {"PASS": "PICK", "RETRY": "RETRY", "ESCALATE": "ESCALATE"}
    review_type = "take_qa" if report.mode == "take" else "viewer_review"

    row = {
        "run_id": report.run_id or str(uuid.uuid4()),
        "episode_id": ep_id,
        "shot_number": shot_num,
        "take_gcs_uri": report.video_uri,
        "review_type": review_type,
        "score_out_of_10": report.overall_score_0_10,
        "hook_avg": v_metrics.get("hook_avg"),
        "overall_avg": v_metrics.get("overall_avg") or report.overall_score_0_10,
        "median_swipe_s": v_metrics.get("median_swipe_s"),
        "decision": decision_map.get(report.verdict, report.verdict),
        "issues_json": json.dumps([i.model_dump() for i in report.issues], ensure_ascii=False),
    }
    client = bigquery.Client(project=cfg.project_id, location=cfg.gcp_region)
    errors = client.insert_rows_json(f"{cfg.project_id}.{cfg.bq_dataset}.qa_runs", [row])
    if errors:
        raise RuntimeError(f"BigQuery qa_runs mirror insert failed: {errors}")
    return {"run_id": row["run_id"], "episode_id": ep_id, "decision": row["decision"]}
