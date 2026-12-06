"""Tools that dispatch the containerized shuden-render-worker Cloud Run Job."""
from __future__ import annotations

import json
import pathlib
import threading
from typing import Any

from google.cloud import run_v2, storage

from ..config import GCP_REGION, GCS_BUCKET, PROJECT_ID, RENDER_JOB_NAME

PIPELINE_DIR = pathlib.Path(__file__).resolve().parents[3] / "pipeline"
_gcs_patch_lock = threading.Lock()


def _ep_stem(episode_json: str) -> str:
    return pathlib.Path(episode_json).stem


def _gcs_list_uris(prefix: str, suffix: str = "") -> list[str]:
    client = storage.Client(project=PROJECT_ID)
    bucket = client.bucket(GCS_BUCKET)
    uris: list[str] = []
    for blob in bucket.list_blobs(prefix=prefix):
        if blob.name.endswith("/"):
            continue
        if suffix and not blob.name.endswith(suffix):
            continue
        uris.append(f"gs://{GCS_BUCKET}/{blob.name}")
    return sorted(uris)


def list_shot_takes(episode_json: str, shot_number: int) -> list[str]:
    """List rendered GCS take URIs for a given episode shot."""
    stem = _ep_stem(episode_json)
    prefix = f"output/{stem}/takes/shot{shot_number:02d}_take"
    return _gcs_list_uris(prefix, suffix=".mp4")


def list_music_previews(episode_json: str) -> list[str]:
    """List rendered GCS music preview MP4 URIs for an episode."""
    stem = _ep_stem(episode_json)
    prefix = f"output/{stem}/music_options/preview_"
    return _gcs_list_uris(prefix, suffix=".mp4")


def patch_shot_prompt(
    episode_json: str,
    shot_number: int,
    revised_prompt: str = "",
    revised_audio: str = "",
    mute: bool | None = None,
    rules_applied: list[str] | None = None,
    rewrite_focus: str = "",
) -> dict[str, Any]:
    """Patch a single shot's prompt/audio in GCS output/<ep>/episode_working.json for in-loop retries."""
    stem = _ep_stem(episode_json)
    client = storage.Client(project=PROJECT_ID)
    bucket = client.bucket(GCS_BUCKET)
    blob = bucket.blob(f"output/{stem}/episode_working.json")

    with _gcs_patch_lock:
        if blob.exists():
            ep = json.loads(blob.download_as_text(encoding="utf-8"))
        else:
            local_path = PIPELINE_DIR / episode_json
            if not local_path.exists():
                raise FileNotFoundError(f"Episode JSON not found: {local_path}")
            ep = json.loads(local_path.read_text(encoding="utf-8"))

        shots = ep.get("shots", [])
        idx = shot_number - 1
        if idx < 0 or idx >= len(shots):
            raise ValueError(f"shot_number={shot_number} out of range (1..{len(shots)})")

        shot = shots[idx]
        if revised_prompt:
            shot.setdefault("_original_prompt", shot.get("prompt", ""))
            shot["prompt"] = revised_prompt
        if rewrite_focus:
            shot["rewrite_focus"] = rewrite_focus
        if revised_audio:
            shot["audio"] = revised_audio
        if mute is not None:
            shot["mute"] = mute
        if rules_applied:
            shot["rules_applied"] = list(rules_applied)

        blob.upload_from_string(
            json.dumps(ep, indent=2, ensure_ascii=False),
            content_type="application/json",
        )
    return {
        "status": "PATCHED",
        "episode_working_uri": f"gs://{GCS_BUCKET}/output/{stem}/episode_working.json",
        "shot_number": shot_number,
        "rules_applied": rules_applied or [],
    }


def patch_music_options(episode_json: str, music_options: dict[str, str]) -> dict[str, Any]:
    """Update music_options in GCS output/<ep>/episode_working.json for an autonomous music retry round."""
    stem = _ep_stem(episode_json)
    client = storage.Client(project=PROJECT_ID)
    bucket = client.bucket(GCS_BUCKET)
    blob = bucket.blob(f"output/{stem}/episode_working.json")

    if blob.exists():
        ep = json.loads(blob.download_as_text(encoding="utf-8"))
    else:
        local_path = PIPELINE_DIR / episode_json
        ep = json.loads(local_path.read_text(encoding="utf-8"))

    ep["music_options"] = dict(music_options)
    blob.upload_from_string(
        json.dumps(ep, indent=2, ensure_ascii=False),
        content_type="application/json",
    )
    return {
        "status": "PATCHED",
        "episode_working_uri": f"gs://{GCS_BUCKET}/output/{stem}/episode_working.json",
        "option_keys": list(music_options.keys()),
    }


def _run_worker_job(
    env_overrides: dict[str, str],
    wait: bool = True,
    log_callback: Any = None,
) -> dict[str, Any]:
    """Trigger an execution of shuden-render-worker with per-task env vars."""
    client = run_v2.JobsClient()
    job_name = f"projects/{PROJECT_ID}/locations/{GCP_REGION}/jobs/{RENDER_JOB_NAME}"
    merged_env = {
        "GOOGLE_CLOUD_PROJECT": PROJECT_ID,
        "GCS_BUCKET": GCS_BUCKET,
        **env_overrides,
    }
    action = env_overrides.get("JOB_ACTION", "unknown")
    shot_info = f" shot={env_overrides['SHOT_NUM']}" if env_overrides.get("SHOT_NUM") else ""
    if log_callback:
        log_callback(f"[Cloud Run Job] Dispatching {RENDER_JOB_NAME} (action={action}{shot_info})…")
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
    if log_callback:
        log_callback(f"[Cloud Run Job] Execution started ({action}{shot_info}) — waiting for completion…")
    if not wait:
        return {"status": "DISPATCHED", "operation": operation.operation.name, "env": env_overrides}
    execution = operation.result()
    status = "SUCCEEDED" if execution.succeeded_count else "FAILED"
    if log_callback:
        log_callback(f"[Cloud Run Job] {execution.name.split('/')[-1]} finished → {status}")
    return {
        "status": status,
        "execution": execution.name,
        "succeeded_count": execution.succeeded_count,
        "failed_count": execution.failed_count,
        "log_uri": execution.log_uri,
    }


def prepare_keyframes(
    episode_json: str,
    force: bool = False,
    force_k0: bool = False,
    only_keyframes: list[int] | None = None,
    kf_notes: dict[str, str] | None = None,
    log_callback: Any = None,
) -> dict[str, Any]:
    """Pre-generate k0..kN keyframes via shuden-render-worker and upload them to GCS."""
    import json as _json

    env = {
        "JOB_ACTION": "prepare_keyframes",
        "EPISODE_JSON": episode_json,
        "FORCE": "1" if force else "0",
        "FORCE_K0": "1" if force_k0 else "0",
    }
    if only_keyframes:
        env["ONLY_KF"] = ",".join(str(int(i)) for i in only_keyframes)
    if kf_notes:
        env["KF_NOTES_JSON"] = _json.dumps(kf_notes, ensure_ascii=False)
    return _run_worker_job(env, log_callback=log_callback)


def make_refs(season_code: str, episode_numbers: list[int]) -> dict[str, Any]:
    """Generate opening and switch reference frames for the given season and episode numbers."""
    return _run_worker_job(
        {
            "JOB_ACTION": "make_refs",
            "SEASON_CODE": season_code,
            "EPISODE_NUMS": ",".join(str(n) for n in episode_numbers),
        }
    )


def render_takes(
    episode_json: str,
    shot_number: int,
    takes: int = 3,
    isolated_shot: bool = False,
    log_callback: Any = None,
) -> dict[str, Any]:
    """Render N takes of a specific shot for an episode JSON and return the newly rendered GCS take URIs."""
    import re

    try:
        before = set(list_shot_takes(episode_json, shot_number))
    except Exception:  # noqa: BLE001
        before = set()

    res = _run_worker_job(
        {
            "JOB_ACTION": "render_takes",
            "EPISODE_JSON": episode_json,
            "SHOT_NUM": str(shot_number),
            "TAKES": str(takes),
            "ISOLATED_SHOT": "1" if isolated_shot else "0",
        },
        log_callback=log_callback,
    )
    if res.get("status") == "SUCCEEDED":
        try:
            def _take_num(uri: str) -> int:
                m = re.search(r"_take(\d+)\.mp4$", uri)
                return int(m.group(1)) if m else 0

            after = sorted(list_shot_takes(episode_json, shot_number), key=_take_num)
            new_takes = [u for u in after if u not in before]
            res["take_gcs_uris"] = new_takes or after[-takes:]
        except Exception:  # noqa: BLE001
            res["take_gcs_uris"] = []
    return res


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


def stitch_nomusic(episode_json: str) -> dict[str, Any]:
    """Stitch the 4 selected shots into output/<ep>/<ep>_nomusic.mp4 in GCS before music generation."""
    res = _run_worker_job(
        {
            "JOB_ACTION": "stitch_nomusic",
            "EPISODE_JSON": episode_json,
        }
    )
    if res.get("status") == "SUCCEEDED":
        stem = _ep_stem(episode_json)
        res["nomusic_gcs_uri"] = f"gs://{GCS_BUCKET}/output/{stem}/{stem}_nomusic.mp4"
    return res


def generate_music_options(episode_json: str) -> dict[str, Any]:
    """Generate Lyria music option previews and return their GCS preview URIs."""
    res = _run_worker_job(
        {
            "JOB_ACTION": "music_options",
            "EPISODE_JSON": episode_json,
        }
    )
    if res.get("status") == "SUCCEEDED":
        try:
            res["preview_gcs_uris"] = list_music_previews(episode_json)
        except Exception:  # noqa: BLE001
            res["preview_gcs_uris"] = []
    return res


def select_music(
    episode_json: str,
    option_key: str,
    music_volume: float | None = None,
) -> dict[str, Any]:
    """Promote the winning Lyria music option (opt_<key>.mp3) to output/<ep>/<ep>_music.mp3 in GCS."""
    env = {
        "JOB_ACTION": "select_music",
        "EPISODE_JSON": episode_json,
        "OPTION_KEY": option_key,
    }
    if music_volume is not None:
        env["MUSIC_VOLUME"] = f"{float(music_volume):.2f}"
    res = _run_worker_job(env)
    if res.get("status") == "SUCCEEDED":
        stem = _ep_stem(episode_json)
        res["music_gcs_uri"] = f"gs://{GCS_BUCKET}/output/{stem}/{stem}_music.mp3"
    return res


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


def _capture_new_single_take(episode_json: str, shot_number: int, before: set[str], res: dict[str, Any]) -> dict[str, Any]:
    import re as _re

    if res.get("status") == "SUCCEEDED":
        try:
            def _tnum(uri: str) -> int:
                m = _re.search(r"_take(\d+)\.mp4$", uri)
                return int(m.group(1)) if m else 0

            after = sorted(list_shot_takes(episode_json, shot_number), key=_tnum)
            created = [u for u in after if u not in before]
            res["take_gcs_uri"] = created[-1] if created else (after[-1] if after else "")
        except Exception:  # noqa: BLE001
            res["take_gcs_uri"] = ""
    return res


def revoice_take(
    episode_json: str,
    shot_number: int,
    source_take_uri: str,
    log_callback: Any = None,
) -> dict[str, Any]:
    """Synthesize clean Gemini TTS dialogue timed to the actor's speech envelope onto a new numbered take."""
    before = set(list_shot_takes(episode_json, shot_number))
    res = _run_worker_job(
        {
            "JOB_ACTION": "revoice_take",
            "EPISODE_JSON": episode_json,
            "SHOT_NUM": str(shot_number),
            "SOURCE_TAKE_URI": source_take_uri,
        },
        log_callback=log_callback,
    )
    return _capture_new_single_take(episode_json, shot_number, before, res)


def vedit_take(
    episode_json: str,
    shot_number: int,
    source_take_uri: str,
    instruction: str,
    log_callback: Any = None,
) -> dict[str, Any]:
    """Surgically edit an existing take with Gemini Omni video-to-video into a new numbered take."""
    before = set(list_shot_takes(episode_json, shot_number))
    res = _run_worker_job(
        {
            "JOB_ACTION": "vedit_take",
            "EPISODE_JSON": episode_json,
            "SHOT_NUM": str(shot_number),
            "SOURCE_TAKE_URI": source_take_uri,
            "EDIT_INSTRUCTION": instruction,
        },
        log_callback=log_callback,
    )
    return _capture_new_single_take(episode_json, shot_number, before, res)


def trim_extend_take(
    episode_json: str,
    shot_number: int,
    source_take_uri: str,
    trim_s: float = 5.8,
    log_callback: Any = None,
) -> dict[str, Any]:
    """Trim a clean prefix (`0..trim_s`) before a tail glitch and seamlessly extend back to 8.0s."""
    before = set(list_shot_takes(episode_json, shot_number))
    res = _run_worker_job(
        {
            "JOB_ACTION": "trim_extend_take",
            "EPISODE_JSON": episode_json,
            "SHOT_NUM": str(shot_number),
            "SOURCE_TAKE_URI": source_take_uri,
            "TRIM_S": f"{float(trim_s):.2f}",
        },
        log_callback=log_callback,
    )
    return _capture_new_single_take(episode_json, shot_number, before, res)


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
