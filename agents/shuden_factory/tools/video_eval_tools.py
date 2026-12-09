"""ADK tool wrappers connecting Shuden Stories QA/Critic to the standalone video_eval engine."""
from __future__ import annotations

from typing import Any, Callable, TypeVar
import json
import pathlib
import time

from video_eval.adapters.shuden import (
    build_episode_eval_request,
    build_take_eval_request,
    mirror_to_shuden_qa_runs,
)
from video_eval.music_critic import evaluate_music_previews
from video_eval.runner import evaluate_and_compare_takes, evaluate_video

PIPELINE_DIR = pathlib.Path(__file__).resolve().parents[3] / "pipeline"
_T = TypeVar("_T")


def _retry_transient_eval(fn: Callable[[], _T], attempts: int = 3) -> _T:
    last_exc: Exception | None = None
    for att in range(1, attempts + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            msg = f"{type(exc).__name__}: {exc}".lower()
            is_transient = any(
                tok in msg
                for tok in (
                    "server disconnected",
                    "remoteprotocolerror",
                    "connection reset",
                    "connection aborted",
                    "timed out",
                    "timeout",
                    "temporarily unavailable",
                    "503",
                    "502",
                    "429",
                )
            )
            if not is_transient or att >= attempts:
                raise
            time.sleep(3.0 * att)
    assert last_exc is not None
    raise last_exc


def evaluate_shot_takes(
    episode_json: str,
    shot_number: int,
    take_gcs_uris: list[str],
    reference_image_uris: list[str] | None = None,
    first_frame_uri: str | None = None,
    last_frame_uri: str | None = None,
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
            first_frame_uri=first_frame_uri,
            last_frame_uri=last_frame_uri,
            viewer_runs=0,
        )
        for uri in take_gcs_uris
    ]
    comparison = _retry_transient_eval(lambda: evaluate_and_compare_takes(requests, persist_gcp=persist_gcp))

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
    report = _retry_transient_eval(lambda: evaluate_video(req, persist_gcp=persist_gcp))
    if persist_gcp:
        try:
            mirror_to_shuden_qa_runs(report, episode_id=episode_id, shot_number=None)
        except Exception:  # noqa: BLE001
            pass
    return report.model_dump()


def evaluate_music_options(
    episode_json: str,
    preview_gcs_uris: list[str],
    episode_id: str | None = None,
    human_note: str = "",
    persist_gcp: bool = True,
) -> dict[str, Any]:
    """Evaluate rendered Lyria music preview MP4s with Gemini 4 Neon and pick the best track."""
    ep_path = pathlib.Path(episode_json)
    if not ep_path.exists():
        ep_path = PIPELINE_DIR / episode_json
    ep_data = json.loads(ep_path.read_text(encoding="utf-8")) if ep_path.exists() else {}

    dialogue_lines = [
        f"Shot {i + 1}: {sh.get('line') or sh.get('vo', {}).get('text', '')}"
        for i, sh in enumerate(ep_data.get("shots", []))
        if sh.get("line") or (isinstance(sh.get("vo"), dict) and sh["vo"].get("text"))
    ]

    report = _retry_transient_eval(
        lambda: evaluate_music_previews(
            preview_gcs_uris,
            episode_title=str(ep_data.get("title") or ep_path.stem),
            episode_mood=str(ep_data.get("style") or ep_data.get("music") or ""),
            episode_synopsis=str(ep_data.get("synopsis") or ep_data.get("hook") or ""),
            dialogue_lines=dialogue_lines,
            human_note=human_note,
        )
    )
    dumped = report.model_dump()

    # Persist full per-option Music Critic evaluation to local + GCS music_options/music_eval.json
    stem = pathlib.Path(str(episode_json).split(":", 1)[-1]).stem
    try:
        from ..config import GCS_BUCKET, PROJECT_ID
        from google.cloud import storage

        bkt = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
        eval_blob_path = f"output/{stem}/music_options/music_eval.json"
        eval_blob = bkt.blob(eval_blob_path)
        merged_ranking_by_key: dict[str, dict[str, Any]] = {}
        if eval_blob.exists():
            try:
                prev_eval = json.loads(eval_blob.download_as_text(encoding="utf-8"))
                for r_item in prev_eval.get("ranking") or []:
                    if isinstance(r_item, dict) and r_item.get("option_key"):
                        merged_ranking_by_key[str(r_item["option_key"])] = dict(r_item)
            except Exception:
                pass
        for r_item in dumped.get("ranking") or []:
            if isinstance(r_item, dict) and r_item.get("option_key"):
                merged_ranking_by_key[str(r_item["option_key"])] = dict(r_item)
        merged_ranking = sorted(
            merged_ranking_by_key.values(),
            key=lambda x: float(x.get("overall_score_0_10") or 0.0),
            reverse=True,
        )
        persisted_eval = {
            **dumped,
            "episode_id": episode_id or stem,
            "stem": stem,
            "ranking": merged_ranking,
        }
        payload_txt = json.dumps(persisted_eval, indent=2, ensure_ascii=False)
        local_opt_dir = PIPELINE_DIR / "output" / stem / "music_options"
        local_opt_dir.mkdir(parents=True, exist_ok=True)
        (local_opt_dir / "music_eval.json").write_text(payload_txt, encoding="utf-8")
        if persist_gcp:
            eval_blob.upload_from_string(payload_txt, content_type="application/json")
    except Exception:  # noqa: BLE001
        pass

    if persist_gcp and episode_id:
        try:
            from .bigquery_tools import log_qa_run

            log_qa_run(
                episode_id=episode_id,
                review_type="music_eval",
                decision=report.verdict,
                shot_number=None,
                take_gcs_uri=report.winner_preview_uri,
                score_out_of_10=report.overall_score_0_10,
                issues=[
                    {
                        "option_key": report.winner_option_key,
                        "recommended_volume": report.recommended_volume,
                        "rationale": report.rationale,
                        "ranking": dumped.get("ranking", []),
                    }
                ],
            )
        except Exception:  # noqa: BLE001
            pass

    return dumped
