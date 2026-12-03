"""ADK tool wrappers connecting Shuden Stories QA/Critic to the standalone video_eval engine."""
from __future__ import annotations

from typing import Any

from video_eval.adapters.shuden import (
    build_episode_eval_request,
    build_take_eval_request,
    mirror_to_shuden_qa_runs,
)
from video_eval.runner import evaluate_and_compare_takes, evaluate_video


def evaluate_shot_takes(
    episode_json: str,
    shot_number: int,
    take_gcs_uris: list[str],
    reference_image_uris: list[str] | None = None,
    episode_id: str | None = None,
    persist_gcp: bool = True,
) -> dict[str, Any]:
    """Evaluate 1..N rendered takes for a Shuden shot using the 4-stage video_eval pipeline.

    Returns calibrated PASS/RETRY/ESCALATE verdict, winning take URI (if PASS),
    timestamped issues, and actionable Director rewrite instructions.
    """
    requests = [
        build_take_eval_request(
            episode_json,
            shot_number=shot_number,
            take_uri=uri,
            reference_image_uris=reference_image_uris or [],
            viewer_runs=0,
        )
        for uri in take_gcs_uris
    ]
    comparison = evaluate_and_compare_takes(requests, persist_gcp=persist_gcp)

    if persist_gcp and comparison.reports:
        best = comparison.reports[0]
        try:
            mirror_to_shuden_qa_runs(best, episode_id=episode_id, shot_number=shot_number)
        except Exception:  # noqa: BLE001
            pass

    return {
        "winner_video_uri": comparison.winner_video_uri,
        "winner_verdict": comparison.winner_verdict,
        "rationale": comparison.rationale,
        "ranking": [r.model_dump() for r in comparison.ranking],
        "top_rewrite_instructions": (
            comparison.reports[0].rewrite_instructions if comparison.reports else []
        ),
        "top_issues": (
            [i.model_dump() for i in comparison.reports[0].issues[:8]] if comparison.reports else []
        ),
    }


def evaluate_episode_video(
    episode_json: str,
    video_gcs_uri: str,
    reference_image_uris: list[str] | None = None,
    viewer_runs: int = 3,
    episode_id: str | None = None,
    persist_gcp: bool = True,
) -> dict[str, Any]:
    """Evaluate a full assembled Shuden episode across visual/audio/rubric/blind-viewer critics."""
    req = build_episode_eval_request(
        episode_json,
        video_uri=video_gcs_uri,
        reference_image_uris=reference_image_uris or [],
        viewer_runs=viewer_runs,
    )
    report = evaluate_video(req, persist_gcp=persist_gcp)
    if persist_gcp:
        try:
            mirror_to_shuden_qa_runs(report, episode_id=episode_id, shot_number=None)
        except Exception:  # noqa: BLE001
            pass
    return report.model_dump()
