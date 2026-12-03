"""Tools that dispatch the containerized shuden-render-worker Cloud Run Job."""
from __future__ import annotations

from typing import Any

from google.cloud import run_v2

from ..config import GCP_REGION, GCS_BUCKET, PROJECT_ID, RENDER_JOB_NAME


def _run_worker_job(env_overrides: dict[str, str], wait: bool = True) -> dict[str, Any]:
    """Trigger an execution of shuden-render-worker with per-task env vars."""
    client = run_v2.JobsClient()
    job_name = f"projects/{PROJECT_ID}/locations/{GCP_REGION}/jobs/{RENDER_JOB_NAME}"
    merged_env = {
        "GOOGLE_CLOUD_PROJECT": PROJECT_ID,
        "GCS_BUCKET": GCS_BUCKET,
        **env_overrides,
    }
    request = run_v2.RunJobRequest(
        name=job_name,
        overrides=run_v2.RunJobRequest.Overrides(
            container_overrides=[
                run_v2.RunJobRequest.Overrides.ContainerOverride(
                    env=[run_v2.EnvVar(name=k, value=v) for k, v in merged_env.items()]
                )
            ]
        ),
    )
    operation = client.run_job(request=request)
    if not wait:
        return {"status": "DISPATCHED", "operation": operation.operation.name, "env": env_overrides}
    execution = operation.result()
    return {
        "status": "SUCCEEDED" if execution.succeeded_count else "FAILED",
        "execution": execution.name,
        "succeeded_count": execution.succeeded_count,
        "failed_count": execution.failed_count,
        "log_uri": execution.log_uri,
    }


def make_refs(season_code: str, episode_numbers: list[int]) -> dict[str, Any]:
    """Generate opening and switch reference frames for the given season and episode numbers."""
    return _run_worker_job(
        {
            "JOB_ACTION": "make_refs",
            "SEASON_CODE": season_code,
            "EPISODE_NUMS": ",".join(str(n) for n in episode_numbers),
        }
    )


def render_takes(episode_json: str, shot_number: int, takes: int = 3) -> dict[str, Any]:
    """Render N takes of a specific shot for an episode JSON (e.g. 'episodes/lasttrain_s5e01_slug.json')."""
    return _run_worker_job(
        {
            "JOB_ACTION": "render_takes",
            "EPISODE_JSON": episode_json,
            "SHOT_NUM": str(shot_number),
            "TAKES": str(takes),
        }
    )


def inspect_take(episode_json: str, take_rel_path: str) -> dict[str, Any]:
    """Run lipcheck.sh and dirs.py on a rendered take and upload QA artifacts to GCS."""
    return _run_worker_job(
        {
            "JOB_ACTION": "inspect_take",
            "EPISODE_JSON": episode_json,
            "TAKE_REL_PATH": take_rel_path,
        }
    )


def select_take(episode_json: str, shot_number: int, take_rel_path: str) -> dict[str, Any]:
    """Promote a winning take to output/<ep>/shotNN.mp4 in GCS."""
    return _run_worker_job(
        {
            "JOB_ACTION": "select_take",
            "EPISODE_JSON": episode_json,
            "SHOT_NUM": str(shot_number),
            "TAKE_REL_PATH": take_rel_path,
        }
    )


def generate_music_options(episode_json: str) -> dict[str, Any]:
    """Generate Lyria music option previews for human selection in the Web UI."""
    return _run_worker_job(
        {
            "JOB_ACTION": "music_options",
            "EPISODE_JSON": episode_json,
        }
    )


def assemble_and_hook(episode_json: str, viewer_runs: int = 3) -> dict[str, Any]:
    """Assemble shots + music + captions, burn hook caption, and run Gemini + viewer reviews."""
    return _run_worker_job(
        {
            "JOB_ACTION": "assemble_and_hook",
            "EPISODE_JSON": episode_json,
            "VIEWER_RUNS": str(viewer_runs),
        }
    )


def lock_episode(episode_json: str, season_code: str) -> dict[str, Any]:
    """Lock the episode JSON and publish final .mp4 + .srt into gs://shuden-stories-media/final/<season>/."""
    return _run_worker_job(
        {
            "JOB_ACTION": "lock_episode",
            "EPISODE_JSON": episode_json,
            "SEASON_CODE": season_code,
        }
    )


def evaluate_signals(
    video_gcs_uri: str,
    run_id: str,
    mode: str = "general",
    expected_cuts: list[float] | None = None,
    domain_plugins: list[str] | None = None,
) -> dict[str, Any]:
    """Run deterministic ffmpeg/ffprobe signal & evidence-sheet extraction in the Cloud Run worker."""
    env = {
        "JOB_ACTION": "evaluate_signals",
        "VIDEO_GCS_URI": video_gcs_uri,
        "EVAL_RUN_ID": run_id,
        "EVAL_MODE": mode,
    }
    if expected_cuts:
        env["EXPECTED_CUTS"] = ",".join(str(t) for t in expected_cuts)
    if domain_plugins:
        env["DOMAIN_PLUGINS"] = ",".join(domain_plugins)
    return _run_worker_job(env)


def extract_frame_strip(
    video_gcs_uri: str,
    run_id: str,
    start_s: float,
    end_s: float,
    fps: float = 8.0,
    crop_box: list[int] | None = None,
) -> dict[str, Any]:
    """Extract an on-demand high-FPS zoomed frame strip in the Cloud Run worker."""
    env = {
        "JOB_ACTION": "extract_frame_strip",
        "VIDEO_GCS_URI": video_gcs_uri,
        "EVAL_RUN_ID": run_id,
        "START_S": str(start_s),
        "END_S": str(end_s),
        "FPS": str(fps),
    }
    if crop_box and len(crop_box) == 4:
        env["CROP_BOX"] = ",".join(str(int(v)) for v in crop_box)
    return _run_worker_job(env)
