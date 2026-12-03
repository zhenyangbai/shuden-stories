"""Standalone Vertex AI Agent Engine (ADK) Video Evaluation Agent."""
from __future__ import annotations

import pathlib
from typing import Any

from google.adk.agents import LlmAgent

from .config import load_config
from .runner import evaluate_and_compare_takes, evaluate_video
from .schemas import EvalRequest, RubricItem, ScriptBeat
from .signals import extract_frame_strip
from .storage import resolve_local_video


def evaluate_video_tool(
    video_uri: str,
    mode: str = "general",
    title: str = "",
    style_notes: str = "",
    reference_image_uris: list[str] | None = None,
    rubric_items: list[dict[str, Any]] | None = None,
    script_beats: list[dict[str, Any]] | None = None,
    viewer_runs: int = 3,
    persist_gcp: bool = True,
) -> dict[str, Any]:
    """Run the 4-stage evidence-grounded video evaluation pipeline on a local or gs:// video."""
    req = EvalRequest(
        video_uri=video_uri,
        mode=mode if mode in {"take", "episode", "general"} else "general",  # type: ignore[arg-type]
        title=title,
        style_notes=style_notes,
        reference_image_uris=reference_image_uris or [],
        rubric=[RubricItem(**r) for r in (rubric_items or [])],
        script_beats=[ScriptBeat(**b) for b in (script_beats or [])],
        viewer_runs=viewer_runs,
    )
    report = evaluate_video(req, persist_gcp=persist_gcp)
    return report.model_dump()


def compare_video_takes_tool(
    video_uris: list[str],
    title: str = "",
    style_notes: str = "",
    reference_image_uris: list[str] | None = None,
    rubric_items: list[dict[str, Any]] | None = None,
    script_beats: list[dict[str, Any]] | None = None,
    persist_gcp: bool = True,
) -> dict[str, Any]:
    """Evaluate multiple candidate takes in parallel and rank them to select the best take."""
    requests = [
        EvalRequest(
            video_uri=uri,
            mode="take",
            title=title,
            style_notes=style_notes,
            reference_image_uris=reference_image_uris or [],
            rubric=[RubricItem(**r) for r in (rubric_items or [])],
            script_beats=[ScriptBeat(**b) for b in (script_beats or [])],
            viewer_runs=1,
        )
        for uri in video_uris
    ]
    comparison = evaluate_and_compare_takes(requests, persist_gcp=persist_gcp)
    return comparison.model_dump()


def zoom_frame_strip_tool(
    video_uri: str,
    start_s: float,
    end_s: float,
    fps: float = 8.0,
    out_path: str = "/tmp/video_eval_zoom.jpg",
) -> dict[str, Any]:
    """Extract a high-FPS zoomed frame strip for a specific [start_s, end_s] timestamp window."""
    work_dir = pathlib.Path("/tmp/video_eval_zoom_media")
    local_video = resolve_local_video(video_uri, work_dir)
    out = extract_frame_strip(local_video, start_s, end_s, pathlib.Path(out_path), fps=fps)
    return {"status": "OK" if out else "FAILED", "strip_path": str(out) if out else None}


_cfg = load_config()

video_eval_agent = LlmAgent(
    name="video_eval_agent",
    model=_cfg.fast_model,
    description=(
        "Standalone evidence-grounded Video Evaluation Agent on Google Cloud. "
        "Evaluates short-form videos across visual/physics QA, audio/lip-sync, "
        "script/rubric adherence, and blind viewer engagement with calibrated gating."
    ),
    instruction=(
        "You are an expert Video Evaluation Lead powered by a 4-stage Google Cloud evaluation stack:\n"
        "1. Deterministic ffmpeg/ffprobe signals + high-FPS evidence sheets + gemini-3.5-transcribe verbatim ASR.\n"
        "2. Four parallel multimodal specialist critics (visual_physics with zoom, audio_lipsync, rubric_script, blind viewer).\n"
        "3. Calibrated hard-gate & rubric scoring (gemini-decision-1).\n"
        "4. Deduplicated timestamped issues, PASS/RETRY/ESCALATE verdict, and actionable rewrite instructions.\n\n"
        "When asked to evaluate a single video, call `evaluate_video_tool`. "
        "When asked to pick the best among multiple takes, call `compare_video_takes_tool`. "
        "If the user asks to inspect a specific second range closely, call `zoom_frame_strip_tool`. "
        "Always report the verdict, calibrated overall score, confidence, failed hard gates, "
        "top timestamped issues, and concrete rewrite instructions."
    ),
    tools=[
        evaluate_video_tool,
        compare_video_takes_tool,
        zoom_frame_strip_tool,
    ],
)

root_agent = video_eval_agent
