"""Autonomous end-to-end Episode Production Loop for 終電 Shuden Stories.

Orchestrates:
  1. Sequential shot production (shots 1..4) with bounded retries (max 5/shot),
     4-stage video_eval, and Gemini 4 Neon Director prompt rewrites.
  2. No-music stitch (<ep>_nomusic.mp4).
  3. Autonomous Lyria music generation + Gemini 4 Neon Music Critic selection
     (with optional prompt-refinement retry round).
  4. Final stitch + voice-overs + captions + opening hook (<ep>_hook.mp4).
  5. Full-episode 4-stage video_eval and handoff to FINAL_GATE for human approval.

Supports both Cloud Run Jobs + GCS (`mode="cloud"`) and local `pipeline/`
execution (`mode="local"`), and streams structured events for CLI or Web UI SSE.
"""
from __future__ import annotations

import gc
import json
import os
import pathlib
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Literal, Protocol

from .config import GCS_BUCKET, MAX_RETRY_CAP, PROJECT_ID
from .director_rewriter import rewrite_shot_prompt
from .tools.bigquery_tools import log_qa_run, upsert_episode_state
from .tools.cloud_run_jobs import (
    assemble_and_hook,
    generate_music_options,
    patch_music_options,
    patch_shot_prompt,
    prepare_keyframes as cloud_prepare_keyframes,
    render_takes,
    revoice_take as cloud_revoice_take,
    select_music,
    select_take,
    stitch_nomusic,
    trim_extend_take as cloud_trim_extend_take,
    vedit_take as cloud_vedit_take,
)
from .tools.video_eval_tools import (
    evaluate_episode_video,
    evaluate_music_options,
    evaluate_shot_takes,
)

PIPELINE_DIR = pathlib.Path(__file__).resolve().parents[2] / "pipeline"

_LOCAL_SPEC_LOCK = threading.Lock()
_PARALLEL_REDO_LOCK = threading.Lock()
_ACTIVE_SHOT_REDOS: dict[str, int] = {}
_ACCUMULATED_REDO_SHOTS: dict[str, dict[int, dict[str, Any]]] = {}
_EPISODE_STITCH_LOCKS: dict[str, threading.Lock] = {}


class _ParallelShotRedoSlot:
    """Tracks concurrent per-shot redo workers on the same episode so only the final worker runs post-stitch."""

    def __init__(self, ep_key: str, enabled: bool) -> None:
        self.ep_key = ep_key
        self.enabled = bool(enabled and ep_key)
        self._released = False
        if self.enabled:
            with _PARALLEL_REDO_LOCK:
                _ACTIVE_SHOT_REDOS[self.ep_key] = _ACTIVE_SHOT_REDOS.get(self.ep_key, 0) + 1
                _EPISODE_STITCH_LOCKS.setdefault(self.ep_key, threading.Lock())

    def complete_shots(self, summaries: list[dict[str, Any]]) -> tuple[int, list[dict[str, Any]]]:
        """Record completed shot summaries, release this worker's slot, and return (remaining_workers, merged_summaries)."""
        if not self.enabled:
            return 0, summaries
        with _PARALLEL_REDO_LOCK:
            bucket = _ACCUMULATED_REDO_SHOTS.setdefault(self.ep_key, {})
            for s in summaries:
                if s.get("shot_number") is not None:
                    bucket[int(s["shot_number"])] = s
            if not self._released:
                self._released = True
                _ACTIVE_SHOT_REDOS[self.ep_key] = max(0, _ACTIVE_SHOT_REDOS.get(self.ep_key, 1) - 1)
            remaining = _ACTIVE_SHOT_REDOS.get(self.ep_key, 0)
            if remaining == 0:
                acc = _ACCUMULATED_REDO_SHOTS.pop(self.ep_key, {})
                return 0, [acc[k] for k in sorted(acc)]
            return remaining, summaries

    def release_aborted(self) -> None:
        if not self.enabled:
            return
        with _PARALLEL_REDO_LOCK:
            if not self._released:
                self._released = True
                _ACTIVE_SHOT_REDOS[self.ep_key] = max(0, _ACTIVE_SHOT_REDOS.get(self.ep_key, 1) - 1)
                if _ACTIVE_SHOT_REDOS.get(self.ep_key, 0) == 0:
                    _ACCUMULATED_REDO_SHOTS.pop(self.ep_key, None)


class ProductionBackend(Protocol):
    """Execution backend for rendering, patching, stitching, and music promotion."""

    def load_episode_spec(self, episode_json: str) -> dict[str, Any]: ...
    def render_takes(self, episode_json: str, shot_number: int, takes: int) -> list[str]: ...
    def select_take(self, episode_json: str, shot_number: int, winning_uri: str) -> str: ...
    def patch_shot_prompt(
        self,
        episode_json: str,
        shot_number: int,
        revised_prompt: str,
        revised_audio: str = "",
        mute: bool | None = None,
        rules_applied: list[str] | None = None,
    ) -> dict[str, Any]: ...
    def stitch_nomusic(self, episode_json: str) -> str: ...
    def generate_music_options(self, episode_json: str) -> list[str]: ...
    def patch_music_options(self, episode_json: str, music_options: dict[str, str]) -> dict[str, Any]: ...
    def select_music(self, episode_json: str, option_key: str, music_volume: float | None = None) -> str: ...
    def assemble_and_hook(self, episode_json: str, viewer_runs: int = 3) -> str: ...


class CloudRunBackend:
    """Dispatches heavy media work to shuden-render-worker Cloud Run Jobs & GCS."""

    def __init__(self, log_callback: Callable[[str], None] | None = None) -> None:
        self.log_callback = log_callback

    def prepare_keyframes(
        self,
        episode_json: str,
        force: bool = False,
        force_k0: bool = False,
        only_keyframes: list[int] | None = None,
        kf_notes: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        res = cloud_prepare_keyframes(
            episode_json=episode_json,
            force=force,
            force_k0=force_k0,
            only_keyframes=only_keyframes,
            kf_notes=kf_notes,
            log_callback=self.log_callback,
        )
        if res.get("status") != "SUCCEEDED":
            raise RuntimeError(f"prepare_keyframes failed: {res}")
        return self.load_episode_spec(episode_json)

    def load_episode_spec(self, episode_json: str) -> dict[str, Any]:
        # Prefer GCS working copy if keyframes or prompt rewrites have been patched there
        try:
            from google.cloud import storage

            stem = pathlib.Path(episode_json).stem
            blob = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(f"output/{stem}/episode_working.json")
            if blob.exists():
                return json.loads(blob.download_as_text(encoding="utf-8"))
        except Exception:
            pass
        p = pathlib.Path(episode_json)
        if not p.exists():
            p = PIPELINE_DIR / episode_json
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        # On Cloud Run, load episode spec directly from BigQuery (episodes + shots)
        from google.cloud import bigquery

        client = bigquery.Client(project=PROJECT_ID)
        clean_k = episode_json.split(":", 1)[-1] if episode_json.startswith("bigquery:") else episode_json
        stem = pathlib.Path(clean_k).stem
        ds = os.environ.get("BQ_DATASET", "shuden_stories")
        ep_rows = list(
            client.query(
                f"SELECT * FROM `{PROJECT_ID}.{ds}.episodes` WHERE source_json = @k OR source_json = @ck OR episode_id = @ck OR episode_id = @s LIMIT 1",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("k", "STRING", episode_json),
                        bigquery.ScalarQueryParameter("ck", "STRING", clean_k),
                        bigquery.ScalarQueryParameter("s", "STRING", stem),
                    ]
                ),
            ).result()
        )
        if not ep_rows:
            raise FileNotFoundError(f"Episode spec not found locally or in BigQuery: {episode_json}")
        ep_row = dict(ep_rows[0])
        ep_id = str(ep_row["episode_id"])
        shot_rows = list(
            client.query(
                f"SELECT * FROM `{PROJECT_ID}.{ds}.shots` WHERE episode_id = @id ORDER BY shot_number ASC",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", ep_id)]
                ),
            ).result()
        )
        shots: list[dict[str, Any]] = []
        for sr in shot_rows:
            sdict = dict(sr)
            raw = sdict.get("raw_json")
            if raw:
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, dict):
                        shots.append(parsed)
                        continue
                except Exception:
                    pass
            shots.append(
                {
                    "prompt": sdict.get("prompt") or "",
                    "speaker": sdict.get("speaker") or "",
                    "line": sdict.get("line") or "",
                    "caption": sdict.get("caption") or "",
                    "audio": sdict.get("audio") or "",
                    "mute": bool(sdict.get("mute")) if sdict.get("mute") is not None else False,
                }
            )
        refs_pfx = str(ep_row.get("refs_gcs_prefix") or "").strip().rstrip("/")
        refs_folder = refs_pfx.split("/")[-1] if refs_pfx else f"refs_{ep_id}"
        return {
            "episode_id": ep_id,
            "source_json": ep_row.get("source_json") or f"episodes/{ep_id}.json",
            "title": ep_row.get("full_title") or ep_row.get("title") or ep_id,
            "resolution": ep_row.get("resolution") or "1080p",
            "refs": refs_folder,
            "refs_gcs_prefix": ep_row.get("refs_gcs_prefix") or f"gs://{GCS_BUCKET}/refs/{refs_folder}/",
            "first_frame_gcs_uri": ep_row.get("first_frame_gcs_uri") or "",
            "music_volume": ep_row.get("music_volume") if ep_row.get("music_volume") is not None else 0.3,
            "music": ep_row.get("music_prompt") or "",
            "character": ep_row.get("character_text") or "",
            "style": ep_row.get("style_text") or "",
            "corner_tag": ep_row.get("corner_tag") or "",
            "hook": {"text": ep_row.get("hook_text") or ""} if ep_row.get("hook_text") else "",
            "shots": shots,
        }

    def render_takes(
        self,
        episode_json: str,
        shot_number: int,
        takes: int,
        isolated_shot: bool = False,
    ) -> list[str]:
        res = render_takes(
            episode_json=episode_json,
            shot_number=shot_number,
            takes=takes,
            isolated_shot=isolated_shot,
            log_callback=self.log_callback,
        )
        if res.get("status") != "SUCCEEDED":
            raise RuntimeError(f"render_takes failed for shot {shot_number}: {res}")
        return list(res.get("take_gcs_uris") or [])

    def revoice_take(self, episode_json: str, shot_number: int, source_take_uri: str) -> str:
        res = cloud_revoice_take(
            episode_json=episode_json,
            shot_number=shot_number,
            source_take_uri=source_take_uri,
            log_callback=self.log_callback,
        )
        if res.get("status") != "SUCCEEDED" or not res.get("take_gcs_uri"):
            raise RuntimeError(f"revoice_take failed for shot {shot_number}: {res}")
        return str(res["take_gcs_uri"])

    def vedit_take(self, episode_json: str, shot_number: int, source_take_uri: str, instruction: str) -> str:
        res = cloud_vedit_take(
            episode_json=episode_json,
            shot_number=shot_number,
            source_take_uri=source_take_uri,
            instruction=instruction,
            log_callback=self.log_callback,
        )
        if res.get("status") != "SUCCEEDED" or not res.get("take_gcs_uri"):
            raise RuntimeError(f"vedit_take failed for shot {shot_number}: {res}")
        return str(res["take_gcs_uri"])

    def trim_extend_take(self, episode_json: str, shot_number: int, source_take_uri: str, trim_s: float = 5.8) -> str:
        res = cloud_trim_extend_take(
            episode_json=episode_json,
            shot_number=shot_number,
            source_take_uri=source_take_uri,
            trim_s=trim_s,
            log_callback=self.log_callback,
        )
        if res.get("status") != "SUCCEEDED" or not res.get("take_gcs_uri"):
            raise RuntimeError(f"trim_extend_take failed for shot {shot_number}: {res}")
        return str(res["take_gcs_uri"])

    def select_take(self, episode_json: str, shot_number: int, winning_uri: str) -> str:
        stem = pathlib.Path(episode_json.split(":", 1)[-1]).stem
        fname = pathlib.Path(winning_uri).name
        if winning_uri.startswith("gs://"):
            try:
                from google.cloud import storage

                bkt_name, src_blob_path = winning_uri[5:].split("/", 1)
                m_stem = re.match(r"^output/([^/]+)/takes/", src_blob_path)
                if m_stem:
                    stem = m_stem.group(1)
                client = storage.Client(project=PROJECT_ID)
                bucket = client.bucket(bkt_name)
                src_blob = bucket.blob(src_blob_path)
                if src_blob.exists():
                    dest_path = f"output/{stem}/shot{shot_number:02d}.mp4"
                    bucket.copy_blob(src_blob, bucket, dest_path)
                    if self.log_callback:
                        self.log_callback(f"[GCS] Promoted {fname} → gs://{bkt_name}/{dest_path}")
                    return f"gs://{bkt_name}/{dest_path}"
            except Exception:
                pass
        rel = f"output/{stem}/takes/{fname}"
        res = select_take(episode_json=episode_json, shot_number=shot_number, take_rel_path=rel)
        if res.get("status") != "SUCCEEDED":
            raise RuntimeError(f"select_take failed for shot {shot_number}: {res}")
        return f"gs://{GCS_BUCKET}/output/{stem}/shot{shot_number:02d}.mp4"

    def patch_shot_prompt(
        self,
        episode_json: str,
        shot_number: int,
        revised_prompt: str,
        revised_audio: str = "",
        mute: bool | None = None,
        rules_applied: list[str] | None = None,
        rewrite_focus: str = "",
    ) -> dict[str, Any]:
        return patch_shot_prompt(
            episode_json=episode_json,
            shot_number=shot_number,
            revised_prompt=revised_prompt,
            revised_audio=revised_audio,
            mute=mute,
            rules_applied=rules_applied,
            rewrite_focus=rewrite_focus,
        )

    def stitch_nomusic(self, episode_json: str) -> str:
        res = stitch_nomusic(episode_json=episode_json)
        if res.get("status") != "SUCCEEDED":
            raise RuntimeError(f"stitch_nomusic failed: {res}")
        return str(res.get("nomusic_gcs_uri") or "")

    def generate_music_options(self, episode_json: str) -> list[str]:
        res = generate_music_options(episode_json=episode_json)
        if res.get("status") != "SUCCEEDED":
            raise RuntimeError(f"generate_music_options failed: {res}")
        return list(res.get("preview_gcs_uris") or [])

    def patch_music_options(self, episode_json: str, music_options: dict[str, str]) -> dict[str, Any]:
        return patch_music_options(episode_json=episode_json, music_options=music_options)

    def select_music(self, episode_json: str, option_key: str, music_volume: float | None = None) -> str:
        res = select_music(episode_json=episode_json, option_key=option_key, music_volume=music_volume)
        if res.get("status") != "SUCCEEDED":
            raise RuntimeError(f"select_music failed: {res}")
        return str(res.get("music_gcs_uri") or "")

    def assemble_and_hook(self, episode_json: str, viewer_runs: int = 3) -> str:
        res = assemble_and_hook(episode_json=episode_json, viewer_runs=viewer_runs)
        if res.get("status") != "SUCCEEDED":
            raise RuntimeError(f"assemble_and_hook failed: {res}")
        stem = pathlib.Path(episode_json).stem
        return f"gs://{GCS_BUCKET}/output/{stem}/{stem}_hook.mp4"


class ProductionCancelled(Exception):
    """Raised when an active production loop is stopped by the user."""


class LocalPipelineBackend:
    """Runs local `pipeline/` subprocesses on Mac while reading/writing specs & media via BigQuery + GCS."""

    def __init__(
        self,
        pipeline_dir: pathlib.Path | None = None,
        log_callback: Callable[[str], None] | None = None,
        cancel_event: threading.Event | None = None,
    ) -> None:
        self.pipeline_dir = pipeline_dir or PIPELINE_DIR
        self.log_callback = log_callback
        self.cancel_event = cancel_event
        self._lock = threading.Lock()
        self._procs: set[subprocess.Popen[Any]] = set()
        self._synced_stems: set[str] = set()
        venv_py = self.pipeline_dir / ".venv" / "bin" / "python"
        self.python = str(venv_py) if venv_py.exists() else sys.executable

    def _gcs_bucket(self) -> Any:
        from google.cloud import storage

        return storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)

    def _upload_file(self, local_path: pathlib.Path, blob_name: str, content_type: str | None = None) -> str:
        blob = self._gcs_bucket().blob(blob_name)
        blob.upload_from_filename(str(local_path), content_type=content_type)
        return f"gs://{GCS_BUCKET}/{blob_name}"

    def _upload_working_json(self, stem: str, working: pathlib.Path) -> str:
        return self._upload_file(working, f"output/{stem}/episode_working.json", content_type="application/json")

    def _sync_from_cloud(self, episode_json: str, working: pathlib.Path) -> None:
        """Hydrate local working JSON and refs/ from GCS + BigQuery so Mac matches Cloud Run storage."""
        stem = pathlib.Path(episode_json).stem
        bucket = self._gcs_bucket()

        # 1. Load spec from GCS working copy -> BigQuery -> local fallback
        wblob = bucket.blob(f"output/{stem}/episode_working.json")
        spec: dict[str, Any] | None = None
        if wblob.exists():
            try:
                spec = json.loads(wblob.download_as_text(encoding="utf-8"))
            except Exception:
                spec = None

        if spec is None:
            try:
                spec = CloudRunBackend().load_episode_spec(episode_json)
            except Exception:
                src = pathlib.Path(episode_json)
                if not src.exists():
                    src = self.pipeline_dir / episode_json
                if src.exists():
                    spec = json.loads(src.read_text(encoding="utf-8"))

        if spec is None:
            raise FileNotFoundError(f"Episode spec not found in GCS, BigQuery, or local disk: {episode_json}")

        # Merge static fields (like ref_prompt/music_options/film/portraits) from local or GCS episode JSON if missing in BQ
        local_src = self.pipeline_dir / "episodes" / f"{stem}.json"
        if not local_src.exists():
            try:
                eblob = bucket.blob(f"episodes/{stem}.json")
                if eblob.exists():
                    local_src.parent.mkdir(parents=True, exist_ok=True)
                    local_src.write_text(eblob.download_as_text(encoding="utf-8"), encoding="utf-8")
            except Exception:
                pass
        if local_src.exists():
            try:
                local_defaults = json.loads(local_src.read_text(encoding="utf-8"))
                for k in ("refs", "film", "voice", "captions", "ref_prompt", "music_options", "portraits", "first_frame_gcs_uri"):
                    if not spec.get(k) and local_defaults.get(k) is not None:
                        spec[k] = local_defaults[k]
            except Exception:
                pass

        working.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

        # 1b. Sync cast studio portraits from GCS portraits/final/ & BigQuery characters so make_refs.py / engine.py find new seasons (e.g. s7+)
        local_portraits_dir = self.pipeline_dir / "portraits" / "final"
        local_portraits_dir.mkdir(parents=True, exist_ok=True)
        cast_text = (str(spec.get("character") or "") + " " + str(spec.get("cast") or "")).strip()
        try:
            for pblob in bucket.list_blobs(prefix="portraits/final/", delimiter="/"):
                fname = pathlib.Path(pblob.name).name
                if not fname.endswith("_front.png"):
                    continue
                cname = fname[: -len("_front.png")]
                dest_pf = local_portraits_dir / fname
                if not dest_pf.exists() and (not cast_text or re.search(rf"\b{re.escape(cname)}\b", cast_text, re.IGNORECASE)):
                    pblob.download_to_filename(str(dest_pf))
        except Exception:
            pass
        m_sid = re.search(r"(s\d+)", (str(spec.get("episode_id") or "") + " " + stem).lower())
        if m_sid:
            sid = m_sid.group(1)
            try:
                from google.cloud import bigquery

                bq = bigquery.Client(project=PROJECT_ID)
                ds = os.environ.get("BQ_DATASET", "shuden_stories")
                for crow in bq.query(
                    f"SELECT name, portrait_gcs_uri FROM `{PROJECT_ID}.{ds}.characters` WHERE @sid IN UNNEST(season_codes) AND portrait_gcs_uri IS NOT NULL",
                    job_config=bigquery.QueryJobConfig(query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", sid)]),
                ).result():
                    cname_slug = re.sub(r"[^a-z0-9]+", "_", str(crow.name or "").strip().lower()).strip("_")
                    puri = str(crow.portrait_gcs_uri or "").strip()
                    if not cname_slug or not puri.startswith("gs://") or "/" not in puri[5:]:
                        continue
                    dest_pf = local_portraits_dir / f"{cname_slug}_front.png"
                    if not dest_pf.exists():
                        pb_name, pblob_name = puri[5:].split("/", 1)
                        pblob = bucket.client.bucket(pb_name).blob(pblob_name)
                        if pblob.exists():
                            pblob.download_to_filename(str(dest_pf))
            except Exception:
                pass

        # 2. Sync refs/<refs_dir>/ from GCS (and seed opening.png from first_frame_gcs_uri if refs_dir has none yet!)
        refs_dir_name = str(spec.get("refs") or "").strip()
        if refs_dir_name:
            local_refs = self.pipeline_dir / refs_dir_name
            local_refs.mkdir(parents=True, exist_ok=True)
            gcs_names: set[str] = set()
            for blob in bucket.list_blobs(prefix=f"refs/{refs_dir_name}/", delimiter="/"):
                fname = pathlib.Path(blob.name).name
                if not fname:
                    continue
                gcs_names.add(fname)
                dest = local_refs / fname
                if not dest.exists() or fname.lower() == "opening.png" or fname.lower().startswith("k"):
                    blob.download_to_filename(str(dest))
            for kfile in local_refs.glob("k*.png"):
                if kfile.name not in gcs_names:
                    kfile.unlink(missing_ok=True)
            opening_local = local_refs / "opening.png"
            ff_seed = str(spec.get("first_frame_gcs_uri") or "").strip()
            if "opening.png" not in gcs_names and not opening_local.exists() and ff_seed.startswith("gs://") and "/" in ff_seed[5:]:
                try:
                    sb_name, sblob_name = ff_seed[5:].split("/", 1)
                    sblob = bucket.client.bucket(sb_name).blob(sblob_name)
                    if sblob.exists():
                        sblob.download_to_filename(str(opening_local))
                        bucket.blob(f"refs/{refs_dir_name}/opening.png").upload_from_filename(str(opening_local), content_type="image/png")
                except Exception:
                    pass

    def terminate_all(self) -> None:
        """Terminate all active child subprocesses spawned by this backend."""
        with self._lock:
            procs = list(self._procs)
        for p in procs:
            try:
                if p.poll() is None:
                    p.terminate()
            except Exception:
                pass
        for p in procs:
            try:
                if p.poll() is None:
                    p.wait(timeout=2.0)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass

    def _working_path(self, episode_json: str) -> pathlib.Path:
        stem = pathlib.Path(episode_json).stem
        out_dir = self.pipeline_dir / "output" / stem
        out_dir.mkdir(parents=True, exist_ok=True)
        working = out_dir / f"{stem}.json"
        with _LOCAL_SPEC_LOCK:
            if stem not in self._synced_stems or not working.exists():
                self._sync_from_cloud(episode_json, working)
                self._synced_stems.add(stem)
        return working

    def _run(self, cmd: list[str]) -> None:
        if self.cancel_event and self.cancel_event.is_set():
            raise ProductionCancelled("Production run stopped by user.")
        env = dict(os.environ)
        env.setdefault("GOOGLE_CLOUD_PROJECT", PROJECT_ID)
        env.setdefault("PYTHONUNBUFFERED", "1")
        proc = subprocess.Popen(
            cmd,
            cwd=str(self.pipeline_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        with self._lock:
            self._procs.add(proc)
        lines: list[str] = []
        try:
            assert proc.stdout is not None
            for raw_line in proc.stdout:
                if self.cancel_event and self.cancel_event.is_set():
                    proc.terminate()
                    raise ProductionCancelled("Production run stopped by user.")
                line = raw_line.rstrip("\n")
                if line:
                    lines.append(line)
                    if self.log_callback:
                        self.log_callback(line)
            rc = proc.wait()
        finally:
            with self._lock:
                self._procs.discard(proc)
        if self.cancel_event and self.cancel_event.is_set():
            raise ProductionCancelled("Production run stopped by user.")
        if rc != 0:
            tail = lines[-12:]
            detail = "\n".join(tail) or f"exit code {rc}"
            raise RuntimeError(f"{' '.join(cmd[:2])} failed:\n{detail}")

    def load_episode_spec(self, episode_json: str) -> dict[str, Any]:
        return json.loads(self._working_path(episode_json).read_text(encoding="utf-8"))

    def prepare_keyframes(
        self,
        episode_json: str,
        force: bool = False,
        force_k0: bool = False,
        only_keyframes: list[int] | None = None,
        kf_notes: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Pre-generate k0..kN first/last keyframes locally, upload to GCS refs/, and sync working JSON."""
        working = self._working_path(episode_json)
        stem = pathlib.Path(episode_json).stem
        if kf_notes:
            with _LOCAL_SPEC_LOCK:
                cur_spec = json.loads(working.read_text(encoding="utf-8"))
                cur_spec["_kf_notes"] = kf_notes
                working.write_text(json.dumps(cur_spec, indent=2, ensure_ascii=False), encoding="utf-8")
        cmd = [self.python, "make_refs.py", "keyframes", str(working)]
        if force:
            cmd.append("--force")
        if force_k0:
            cmd.append("--force-k0")
        if only_keyframes:
            cmd.extend(["--only-kf", ",".join(str(int(i)) for i in only_keyframes)])
        self._run(cmd)
        spec = json.loads(working.read_text(encoding="utf-8"))
        refs_dir_name = str(spec.get("refs") or "").strip()
        if refs_dir_name:
            local_refs = self.pipeline_dir / refs_dir_name
            if local_refs.exists():
                for img in sorted(local_refs.glob("*.png")):
                    self._upload_file(img, f"refs/{refs_dir_name}/{img.name}", content_type="image/png")
        self._upload_working_json(stem, working)
        return spec

    def render_takes(
        self,
        episode_json: str,
        shot_number: int,
        takes: int,
        isolated_shot: bool = False,
    ) -> list[str]:
        working = self._working_path(episode_json)
        stem = pathlib.Path(episode_json).stem
        takes_dir = self.pipeline_dir / "output" / stem / "takes"
        before = {p.resolve() for p in takes_dir.glob(f"shot{shot_number:02d}_take*.mp4")} if takes_dir.exists() else set()
        if isolated_shot:
            self._run([self.python, "drama.py", str(working), "--only", str(shot_number), "--takes", str(takes)])
        else:
            self._run([self.python, "drama.py", str(working), "--shots", str(shot_number), "--takes", str(takes)])
        def _take_num(p: pathlib.Path) -> int:
            m = re.search(r"_take(\d+)\.mp4$", p.name)
            return int(m.group(1)) if m else 0
        after = sorted(takes_dir.glob(f"shot{shot_number:02d}_take*.mp4"), key=_take_num)
        chosen = [p for p in after if p.resolve() not in before] or after[-takes:]
        return [
            self._upload_file(p, f"output/{stem}/takes/{p.name}", content_type="video/mp4")
            for p in chosen
        ]

    def _next_local_take_path(self, stem: str, shot_number: int) -> pathlib.Path:
        takes_dir = self.pipeline_dir / "output" / stem / "takes"
        takes_dir.mkdir(parents=True, exist_ok=True)
        nums = [
            int(m.group(1))
            for p in takes_dir.glob(f"shot{shot_number:02d}_take*.mp4")
            if (m := re.search(r"_take(\d+)\.mp4$", p.name))
        ]
        nxt = (max(nums) if nums else 0) + 1
        return takes_dir / f"shot{shot_number:02d}_take{nxt}.mp4"

    def _ensure_local_source_take(self, stem: str, source_take_uri: str) -> pathlib.Path:
        if source_take_uri.startswith("gs://"):
            fname = pathlib.Path(source_take_uri).name
            local_cand = self.pipeline_dir / "output" / stem / "takes" / fname
            if not local_cand.exists():
                local_cand.parent.mkdir(parents=True, exist_ok=True)
                bkt, bp = source_take_uri[5:].split("/", 1)
                from google.cloud import storage

                storage.Client(project=PROJECT_ID).bucket(bkt).blob(bp).download_to_filename(str(local_cand))
            return local_cand
        p = pathlib.Path(source_take_uri)
        return p if p.is_absolute() else (self.pipeline_dir / p)

    def revoice_take(self, episode_json: str, shot_number: int, source_take_uri: str) -> str:
        working = self._working_path(episode_json)
        stem = pathlib.Path(episode_json).stem
        local_src = self._ensure_local_source_take(stem, source_take_uri)
        dest_take = self._next_local_take_path(stem, shot_number)
        self._run([self.python, "revoice.py", str(working), str(shot_number), str(local_src), "-", str(dest_take)])
        return self._upload_file(dest_take, f"output/{stem}/takes/{dest_take.name}", content_type="video/mp4")

    def vedit_take(self, episode_json: str, shot_number: int, source_take_uri: str, instruction: str) -> str:
        import tempfile

        working = self._working_path(episode_json)
        stem = pathlib.Path(episode_json).stem
        spec = json.loads(working.read_text(encoding="utf-8"))
        refs_dir_name = str(spec.get("refs") or "").strip()
        local_src = self._ensure_local_source_take(stem, source_take_uri)
        dest_take = self._next_local_take_path(stem, shot_number)
        ref_args: list[str] = []
        if refs_dir_name:
            for kf_name in (f"k{shot_number - 1}.png", "opening.png"):
                cand = self.pipeline_dir / refs_dir_name / kf_name
                if cand.exists():
                    ref_args.append(str(cand))
                    break
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(instruction)
            ins_path = f.name
        try:
            self._run([self.python, "vedit.py", str(local_src), str(dest_take), ins_path, *ref_args])
        finally:
            pathlib.Path(ins_path).unlink(missing_ok=True)
        return self._upload_file(dest_take, f"output/{stem}/takes/{dest_take.name}", content_type="video/mp4")

    def trim_extend_take(self, episode_json: str, shot_number: int, source_take_uri: str, trim_s: float = 5.8) -> str:
        working = self._working_path(episode_json)
        stem = pathlib.Path(episode_json).stem
        local_src = self._ensure_local_source_take(stem, source_take_uri)
        dest_take = self._next_local_take_path(stem, shot_number)
        self._run([
            self.python, "extend.py", str(working), str(shot_number),
            str(local_src), str(dest_take), "--trim-to", f"{float(trim_s):.2f}",
        ])
        return self._upload_file(dest_take, f"output/{stem}/takes/{dest_take.name}", content_type="video/mp4")

    def select_take(self, episode_json: str, shot_number: int, winning_uri: str) -> str:
        stem = pathlib.Path(episode_json).stem
        dest = self.pipeline_dir / "output" / stem / f"shot{shot_number:02d}.mp4"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if winning_uri.startswith("gs://"):
            local_cand = self.pipeline_dir / "output" / stem / "takes" / pathlib.Path(winning_uri).name
            if local_cand.exists():
                shutil.copy2(local_cand, dest)
            else:
                bkt, bp = winning_uri[5:].split("/", 1)
                from google.cloud import storage

                storage.Client(project=PROJECT_ID).bucket(bkt).blob(bp).download_to_filename(str(dest))
        else:
            shutil.copy2(pathlib.Path(winning_uri), dest)
        return self._upload_file(dest, f"output/{stem}/shot{shot_number:02d}.mp4", content_type="video/mp4")

    def patch_shot_prompt(
        self,
        episode_json: str,
        shot_number: int,
        revised_prompt: str,
        revised_audio: str = "",
        mute: bool | None = None,
        rules_applied: list[str] | None = None,
        rewrite_focus: str = "",
    ) -> dict[str, Any]:
        working = self._working_path(episode_json)
        with _LOCAL_SPEC_LOCK:
            stem = pathlib.Path(episode_json).stem
            ep = json.loads(working.read_text(encoding="utf-8"))
            shot = ep["shots"][shot_number - 1]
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
            working.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
            gcs_uri = self._upload_working_json(stem, working)
            return {"status": "PATCHED", "working_path": str(working), "episode_working_uri": gcs_uri, "shot_number": shot_number}

    def stitch_nomusic(self, episode_json: str) -> str:
        working = self._working_path(episode_json)
        ep = json.loads(working.read_text(encoding="utf-8"))
        stem = pathlib.Path(episode_json).stem
        out_dir = self.pipeline_dir / "output" / stem
        n_shots = len(ep.get("shots", []))
        dest = out_dir / f"{stem}_nomusic.mp4"
        code = (
            "import pathlib, engine; "
            f"d = pathlib.Path({str(out_dir)!r}); "
            f"clips = [d / f'shot{{i:02d}}.mp4' for i in range(1, {n_shots + 1})]; "
            f"engine.stitch(clips, pathlib.Path({str(dest)!r}))"
        )
        self._run([self.python, "-c", code])
        return self._upload_file(dest, f"output/{stem}/{stem}_nomusic.mp4", content_type="video/mp4")

    def generate_music_options(self, episode_json: str) -> list[str]:
        working = self._working_path(episode_json)
        self._run([self.python, "make_refs.py", "musicopts", str(working)])
        stem = pathlib.Path(episode_json).stem
        opt_dir = self.pipeline_dir / "output" / stem / "music_options"
        for mp3 in sorted(opt_dir.glob("opt_*.mp3")):
            self._upload_file(mp3, f"output/{stem}/music_options/{mp3.name}", content_type="audio/mpeg")
        return [
            self._upload_file(p, f"output/{stem}/music_options/{p.name}", content_type="video/mp4")
            for p in sorted(opt_dir.glob("preview_*.mp4"))
        ]

    def patch_music_options(self, episode_json: str, music_options: dict[str, str]) -> dict[str, Any]:
        stem = pathlib.Path(episode_json).stem
        working = self._working_path(episode_json)
        ep = json.loads(working.read_text(encoding="utf-8"))
        ep["music_options"] = dict(music_options)
        working.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
        self._upload_working_json(stem, working)
        return {"status": "PATCHED", "option_keys": list(music_options.keys())}

    def select_music(self, episode_json: str, option_key: str, music_volume: float | None = None) -> str:
        stem = pathlib.Path(episode_json).stem
        out_dir = self.pipeline_dir / "output" / stem
        opt_dir = out_dir / "music_options"
        opt_dir.mkdir(parents=True, exist_ok=True)
        src = opt_dir / f"opt_{option_key}.mp3"
        if not src.exists():
            alt = opt_dir / f"{option_key}.mp3"
            if alt.exists():
                src = alt
            else:
                bkt = self._gcs_bucket()
                for cand_blob in (f"output/{stem}/music_options/opt_{option_key}.mp3", f"output/{stem}/music_options/{option_key}.mp3"):
                    bl = bkt.blob(cand_blob)
                    if bl.exists():
                        bl.download_to_filename(str(src))
                        break
        dest = out_dir / f"{stem}_music.mp3"
        shutil.copy2(src, dest)
        working = self._working_path(episode_json)
        ep = json.loads(working.read_text(encoding="utf-8")) if working.exists() else {}
        if music_volume is not None:
            ep["music_volume"] = float(music_volume)
        ep["selected_music_key"] = option_key
        if working.exists() or ep:
            working.parent.mkdir(parents=True, exist_ok=True)
            working.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
            self._upload_working_json(stem, working)
        active_meta = {
            "selected_option_key": option_key,
            "music_volume": float(ep.get("music_volume") or music_volume or 0.28),
        }
        active_file = opt_dir / "active_music.json"
        active_file.write_text(json.dumps(active_meta, indent=2, ensure_ascii=False), encoding="utf-8")
        try:
            self._upload_file(active_file, f"output/{stem}/music_options/active_music.json", content_type="application/json")
        except Exception:
            pass
        return self._upload_file(dest, f"output/{stem}/{stem}_music.mp3", content_type="audio/mpeg")

    def assemble_and_hook(self, episode_json: str, viewer_runs: int = 3) -> str:
        working = self._working_path(episode_json)
        self._run([self.python, "drama.py", str(working)])
        self._run([self.python, "hook.py", str(working)])
        stem = pathlib.Path(episode_json).stem
        out_dir = self.pipeline_dir / "output" / stem
        srt = out_dir / f"{stem}.srt"
        if srt.exists():
            self._upload_file(srt, f"output/{stem}/{srt.name}", content_type="text/plain")
        chosen_uri = ""
        for suffix in ("_final.mp4", "_captioned.mp4", "_hook.mp4"):
            cand = out_dir / f"{stem}{suffix}"
            if cand.exists():
                chosen_uri = self._upload_file(cand, f"output/{stem}/{cand.name}", content_type="video/mp4")
        return chosen_uri or f"gs://{GCS_BUCKET}/output/{stem}/{stem}_hook.mp4"


@dataclass
class ProductionConfig:
    takes_per_attempt: int = 2
    max_retries_per_shot: int = 3
    max_music_rounds: int = 2
    escalation_policy: Literal["best_take", "hard_stop"] = "best_take"
    viewer_runs: int = 3
    persist_gcp: bool = True
    mode: Literal["cloud", "local"] = "cloud"
    parallel_shots: bool = False
    enable_keyframe_critic: bool = True
    max_keyframe_repairs: int = 2
    enable_multi_tool_repair: bool = True
    enable_finishing_director: bool = True
    max_finishing_passes: int = 2
    resume_checkpoints: bool = False


@dataclass
class ShotIterationSummary:
    shot_number: int
    attempts: int
    verdict: str
    winning_uri: str
    score_0_10: float
    flagged_warning: bool = False
    rewrites: list[str] = field(default_factory=list)


def _best_candidate_from_eval(eval_res: dict[str, Any], fallback_uris: list[str]) -> tuple[str, float]:
    ranking = eval_res.get("ranking") or []
    if ranking:
        top = ranking[0]
        uri = str(top.get("video_uri") or eval_res.get("winner_video_uri") or (fallback_uris[0] if fallback_uris else ""))
        score = float(top.get("overall_score_0_10") or 0.0)
        return uri, score
    return str(eval_res.get("winner_video_uri") or (fallback_uris[0] if fallback_uris else "")), 0.0


def _gcs_blob_exists(gs_uri: str) -> bool:
    if not gs_uri.startswith("gs://") or "/" not in gs_uri[5:]:
        return False
    try:
        from google.cloud import storage

        bkt_name, blob_name = gs_uri[5:].split("/", 1)
        return storage.Client(project=PROJECT_ID).bucket(bkt_name).blob(blob_name).exists()
    except Exception:
        return False


def _resolve_local_asset(rel_or_abs: str | None) -> str:
    if not rel_or_abs:
        return ""
    s = str(rel_or_abs).strip()
    if not s:
        return ""
    if s.startswith("gs://"):
        return s if _gcs_blob_exists(s) else ""
    if s.startswith("http://") or s.startswith("https://"):
        return s
    # Normalize absolute local paths inside pipeline/ (e.g. /Users/.../pipeline/portraits/...)
    s_norm = s.replace("\\", "/")
    if "/pipeline/" in s_norm:
        clean = s_norm.split("/pipeline/", 1)[1].lstrip("/")
    else:
        clean = s_norm.lstrip("/")
    # Prefer canonical GCS URI on both Mac and Cloud Run so storage is 100% consistent
    cand = ""
    if clean.startswith("refs_"):
        cand = f"gs://{GCS_BUCKET}/refs/{clean}"
    elif clean.startswith(("refs/", "portraits/", "output/")):
        cand = f"gs://{GCS_BUCKET}/{clean}"
    if cand and _gcs_blob_exists(cand):
        return cand
    p = pathlib.Path(s)
    if not p.is_absolute():
        p = PIPELINE_DIR / p
    return str(p) if p.exists() else ""


def collect_episode_visuals(ep_spec: dict[str, Any]) -> dict[str, Any]:
    """Collect reference images (scene refs + cast portraits) and per-shot first/last frames + prompts."""
    ref_images: list[dict[str, str]] = []
    seen_uris: set[str] = set()

    def _add_ref_uri(name: str, uri: str, kind: str) -> None:
        if not uri or uri in seen_uris:
            return
        seen_uris.add(uri)
        ref_images.append({"name": name, "uri": uri, "kind": kind})

    def _add_ref(name: str, path: pathlib.Path, kind: str) -> None:
        _add_ref_uri(name, str(path), kind)

    refs_dir_name = str(ep_spec.get("refs") or "").strip()
    refs_gcs_prefix = str(ep_spec.get("refs_gcs_prefix") or "").strip()
    if not refs_gcs_prefix and refs_dir_name:
        refs_gcs_prefix = f"gs://{GCS_BUCKET}/refs/{refs_dir_name.strip('/')}/"

    opening_uri = str(ep_spec.get("first_frame_gcs_uri") or "").strip()
    gcs_kfs: dict[str, str] = {}

    # 1. Check GCS refs folder first so Cloud Run and archived run replays use canonical gs:// URIs
    if refs_gcs_prefix.startswith("gs://"):
        rest = refs_gcs_prefix[5:]
        if "/" in rest:
            bkt_name, pfx = rest.split("/", 1)
            try:
                from google.cloud import storage as _gcs

                sc = _gcs.Client(project=PROJECT_ID)
                for blob in sc.list_blobs(bkt_name, prefix=pfx, delimiter="/"):
                    fname = pathlib.Path(blob.name).name
                    if not fname or not fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                        continue
                    gs_uri = f"gs://{bkt_name}/{blob.name}"
                    low = fname.lower()
                    if low == "opening.png":
                        opening_uri = gs_uri
                    if low.startswith("k") and low[1:2].isdigit():
                        gcs_kfs[low] = gs_uri
                    else:
                        _add_ref_uri(fname, gs_uri, "scene")
            except Exception:
                pass

    # 2. Local fallback when running offline or before refs are synced to GCS
    if refs_dir_name and not any(r.get("kind") == "scene" for r in ref_images):
        local_refs = PIPELINE_DIR / refs_dir_name
        if local_refs.exists() and local_refs.is_dir():
            for img in sorted(local_refs.glob("*")):
                if img.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                    if img.name == "opening.png" and not opening_uri:
                        opening_uri = str(img)
                    if not (img.stem.startswith("k") and img.stem[1:].isdigit()):
                        _add_ref(img.name, img, "scene")

    # If no scene reference was in refs/ yet, surface first_frame_gcs_uri (e.g. Writers' Room starting frame)
    if opening_uri and not any(r.get("kind") == "scene" for r in ref_images):
        resolved_open = _resolve_local_asset(opening_uri) or opening_uri
        if resolved_open:
            _add_ref_uri("opening.png", resolved_open, "scene")

    matched_cast_names: set[str] = set()
    for p_entry in (ep_spec.get("portraits") or []):
        p_str = str(p_entry).strip()
        if not p_str:
            continue
        resolved_p = _resolve_local_asset(p_str)
        if resolved_p:
            base_stem = pathlib.Path(p_str).stem.replace("_front", "")
            matched_cast_names.add(base_stem.upper())
            _add_ref_uri(f"{base_stem.title()} (portrait)", resolved_p, "portrait")

    # Auto-match cast portraits: prefer canonical GCS portraits/final/ & BigQuery characters FIRST
    # so archived run replays never record Mac/container local paths; fall back to local disk offline.
    cast_text = (str(ep_spec.get("character") or "") + " " + str(ep_spec.get("cast") or "")).upper()
    if cast_text.strip():
        try:
            from google.cloud import storage as _gcs

            sc = _gcs.Client(project=PROJECT_ID)
            for blob in sc.list_blobs(GCS_BUCKET, prefix="portraits/final/", delimiter="/"):
                fname = pathlib.Path(blob.name).name
                if not fname.endswith("_front.png"):
                    continue
                cname = fname[: -len("_front.png")].upper()
                if cname and cname not in matched_cast_names and re.search(rf"\b{re.escape(cname)}\b", cast_text):
                    matched_cast_names.add(cname)
                    _add_ref_uri(f"{cname.title()} (portrait)", f"gs://{GCS_BUCKET}/{blob.name}", "portrait")
        except Exception:
            pass

    # Fallback to BigQuery characters table for any season cast portrait not yet in portraits/final/
    ep_ident = f"{ep_spec.get('episode_id') or ''} {refs_dir_name} {ep_spec.get('source_json') or ''}".lower()
    m_season = re.search(r"(s\d+)", ep_ident)
    if m_season:
        sid = m_season.group(1)
        try:
            from google.cloud import bigquery as _bq

            bq_client = _bq.Client(project=PROJECT_ID)
            ds = os.environ.get("BQ_DATASET", "shuden_stories")
            for crow in bq_client.query(
                f"SELECT name, portrait_gcs_uri FROM `{PROJECT_ID}.{ds}.characters` WHERE @sid IN UNNEST(season_codes) AND portrait_gcs_uri IS NOT NULL ORDER BY name ASC",
                job_config=_bq.QueryJobConfig(query_parameters=[_bq.ScalarQueryParameter("sid", "STRING", sid)]),
            ).result():
                cname_raw = str(crow.name or "").strip()
                cname_up = cname_raw.upper()
                puri = str(crow.portrait_gcs_uri or "").strip()
                if not cname_raw or not puri or cname_up in matched_cast_names:
                    continue
                if cast_text.strip() and not re.search(rf"\b{re.escape(cname_up)}\b", cast_text):
                    continue
                matched_cast_names.add(cname_up)
                _add_ref_uri(f"{cname_raw} (portrait)", puri, "portrait")
        except Exception:
            pass

    # Offline local fallback for cast portraits not yet uploaded to GCS
    portraits_dir = PIPELINE_DIR / "portraits" / "final"
    if portraits_dir.exists() and cast_text.strip():
        for pf in sorted(portraits_dir.glob("*_front.png")):
            cname = pf.stem.replace("_front", "").upper()
            if cname and cname not in matched_cast_names and re.search(rf"\b{re.escape(cname)}\b", cast_text):
                matched_cast_names.add(cname)
                _add_ref(f"{cname.title()} (portrait)", pf, "portrait")

    shots_preview: list[dict[str, Any]] = []
    for idx, sh in enumerate(ep_spec.get("shots") or [], start=1):
        sh_ff = _resolve_local_asset(sh.get("first_frame"))
        ff = sh_ff if sh_ff.startswith("gs://") else (gcs_kfs.get(f"k{idx - 1}.png", "") or sh_ff)
        if not ff and idx == 1:
            ep_ff = _resolve_local_asset(ep_spec.get("first_frame"))
            ff = (
                ep_ff
                if ep_ff.startswith("gs://")
                else ((opening_uri if opening_uri.startswith("gs://") else "") or ep_ff or opening_uri)
            )
        sh_lf = _resolve_local_asset(sh.get("last_frame"))
        lf = sh_lf if sh_lf.startswith("gs://") else (gcs_kfs.get(f"k{idx}.png", "") or sh_lf)
        shots_preview.append(
            {
                "shot_number": idx,
                "first_frame_uri": ff,
                "last_frame_uri": lf,
                "shot_prompt": str(sh.get("prompt") or ""),
                "shot_line": str(sh.get("line") or (sh.get("voiceover") or sh.get("vo") or {}).get("text") or ""),
                "shot_caption": str(sh.get("caption") or ""),
                "shot_audio": str(sh.get("audio") or ""),
            }
        )

    raw_hook = ep_spec.get("hook")
    hook_text = str(raw_hook.get("text") or "") if isinstance(raw_hook, dict) else str(raw_hook or "")

    return {
        "ref_images": ref_images,
        "refs_dir": refs_dir_name,
        "hook_text": hook_text.replace("\n", " "),
        "shots_preview": shots_preview,
    }


def _is_keyframe_filename(fname: str) -> bool:
    low = fname.lower()
    return low == "opening.png" or (low.startswith("k") and low.endswith(".png") and low[1:2].isdigit())


def _archive_active_keyframes_if_needed(
    bucket: Any,
    refs_dir_name: str,
    note: str = "",
    label: str = "",
    force_new_set: bool = False,
) -> str | None:
    """Snapshot active refs/<refs_dir>/{opening.png, k0..kN.png} into refs/<refs_dir>/sets/v<M>/ without deleting."""
    if bucket is None or not refs_dir_name:
        return None
    import datetime as _dt

    active_blobs: dict[str, Any] = {}
    for blob in bucket.list_blobs(prefix=f"refs/{refs_dir_name}/", delimiter="/"):
        fname = pathlib.Path(blob.name).name
        if fname and _is_keyframe_filename(fname):
            active_blobs[fname.lower()] = blob
    if not active_blobs:
        return None

    existing_nums: list[int] = []
    sets_blobs_by_num: dict[int, dict[str, str]] = {}
    for sblob in bucket.list_blobs(prefix=f"refs/{refs_dir_name}/sets/"):
        rel = sblob.name[len(f"refs/{refs_dir_name}/sets/") :]
        parts = rel.split("/")
        if len(parts) == 2 and parts[0].lower().startswith("v") and parts[0][1:].isdigit():
            vnum = int(parts[0][1:])
            existing_nums.append(vnum)
            sets_blobs_by_num.setdefault(vnum, {})[parts[1].lower()] = sblob.md5_hash or ""

    max_v = max(existing_nums) if existing_nums else 0
    if not force_new_set and max_v > 0:
        # Check if current active frames already match any archived set
        for vnum, md5_map in sets_blobs_by_num.items():
            compare_keys = [k for k in active_blobs if k in md5_map]
            if compare_keys and all((active_blobs[k].md5_hash or "") == md5_map[k] for k in compare_keys):
                return f"v{vnum}"

    next_v = max_v + 1
    set_id = f"v{next_v}"
    for fname, src_blob in sorted(active_blobs.items()):
        bucket.copy_blob(src_blob, bucket, f"refs/{refs_dir_name}/sets/{set_id}/{fname}")

    meta = {
        "set_id": set_id,
        "set_number": next_v,
        "created_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "note": note.strip(),
        "label": label or ("Original" if next_v == 1 and not note.strip() else f"Set #{next_v}"),
        "frame_names": sorted(active_blobs.keys()),
    }
    bucket.blob(f"refs/{refs_dir_name}/sets/{set_id}/meta.json").upload_from_string(
        json.dumps(meta, indent=2, ensure_ascii=False),
        content_type="application/json",
    )
    return set_id


def _wipe_episode_keyframes_and_working_spec(
    be: ProductionBackend,
    episode_json: str,
    human_note: str = "",
) -> dict[str, Any]:
    """Archive existing opening.png + k0..kN into sets/v<N>/, then clear active working slots for fresh generation."""
    stem = pathlib.Path(episode_json.split(":", 1)[-1]).stem
    try:
        from google.cloud import storage

        bucket = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
        wblob = bucket.blob(f"output/{stem}/episode_working.json")
        if wblob.exists():
            wblob.delete()
    except Exception:
        bucket = None

    if isinstance(be, LocalPipelineBackend):
        with _LOCAL_SPEC_LOCK:
            be._synced_stems.discard(stem)
            local_working = be.pipeline_dir / "output" / stem / f"{stem}.json"
            local_working.unlink(missing_ok=True)

    ep_spec = be.load_episode_spec(episode_json)
    if episode_json.startswith("bigquery:") and ep_spec.get("source_json"):
        episode_json = str(ep_spec["source_json"])
        stem = pathlib.Path(episode_json).stem
    refs_dir_name = str(ep_spec.get("refs") or f"refs_{stem}").strip()
    ep_spec["refs"] = refs_dir_name
    for sh in ep_spec.get("shots") or []:
        if isinstance(sh, dict):
            sh.pop("first_frame", None)
            sh.pop("last_frame", None)
    if human_note.strip():
        ep_spec["_keyframe_note"] = human_note.strip()

    if bucket is not None and refs_dir_name:
        # 1. Preserve current active opening.png + k0..kN in refs/<dir>/sets/v<N>/ BEFORE clearing active slots!
        try:
            _archive_active_keyframes_if_needed(bucket, refs_dir_name, label="Original")
        except Exception:
            pass
        # 2. Clear only the active top-level slots so make_refs.py generates a fresh set
        try:
            for blob in list(bucket.list_blobs(prefix=f"refs/{refs_dir_name}/", delimiter="/")):
                fname = pathlib.Path(blob.name).name
                if fname and _is_keyframe_filename(fname):
                    blob.delete()
        except Exception:
            pass
        if human_note.strip():
            try:
                bucket.blob(f"output/{stem}/episode_working.json").upload_from_string(
                    json.dumps(ep_spec, indent=2, ensure_ascii=False),
                    content_type="application/json",
                )
            except Exception:
                pass

    if isinstance(be, LocalPipelineBackend):
        if refs_dir_name:
            local_refs = be.pipeline_dir / refs_dir_name
            if local_refs.exists():
                (local_refs / "opening.png").unlink(missing_ok=True)
                for kf in local_refs.glob("k*.png"):
                    kf.unlink(missing_ok=True)
        local_working = be._working_path(episode_json)
        local_working.write_text(json.dumps(ep_spec, indent=2, ensure_ascii=False), encoding="utf-8")

    return ep_spec


def _sync_first_frame_uri_to_bigquery(ep_id: str, refs_dir_name: str) -> None:
    if not ep_id or not refs_dir_name:
        return
    try:
        from google.cloud import bigquery

        ds = os.environ.get("BQ_DATASET", "shuden_stories")
        uri = f"gs://{GCS_BUCKET}/refs/{refs_dir_name}/opening.png"
        bq = bigquery.Client(project=PROJECT_ID)
        bq.query(
            f"UPDATE `{PROJECT_ID}.{ds}.episodes` SET first_frame_gcs_uri = @uri, updated_at = CURRENT_TIMESTAMP() WHERE episode_id = @id",
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("uri", "STRING", uri),
                    bigquery.ScalarQueryParameter("id", "STRING", ep_id),
                ]
            ),
        ).result()
    except Exception:
        pass


def stream_episode_production(
    episode_json: str,
    *,
    episode_id: str | None = None,
    season_code: str = "",
    ep_number: int = 1,
    slug: str = "",
    title: str = "",
    target_shots: list[int] | None = None,
    skip_shots: bool = False,
    skip_music: bool = False,
    force_keyframes: bool = False,
    keyframes_only: bool = False,
    post_process_only: bool = False,
    human_note: str = "",
    override_take_uri: str = "",
    override_take_score: float | None = None,
    config: ProductionConfig | None = None,
    backend: ProductionBackend | None = None,
    cancel_event: threading.Event | None = None,
    eval_takes_fn: Callable[..., dict[str, Any]] = evaluate_shot_takes,
    rewrite_shot_fn: Callable[..., Any] = rewrite_shot_prompt,
    eval_music_fn: Callable[..., dict[str, Any]] = evaluate_music_options,
    eval_episode_fn: Callable[..., dict[str, Any]] = evaluate_episode_video,
    upsert_state_fn: Callable[..., dict[str, Any]] = upsert_episode_state,
    log_qa_fn: Callable[..., dict[str, Any]] = log_qa_run,
    keyframe_critic_fn: Callable[..., Any] | None = None,
    shot_repair_fn: Callable[..., Any] | None = None,
    finishing_director_fn: Callable[..., Any] | None = None,
) -> Iterator[dict[str, Any]]:
    """Run the autonomous episode production loop, yielding live structured events."""
    t0 = time.monotonic()
    ep_id = episode_id or pathlib.Path(episode_json).stem
    cfg = config or ProductionConfig()
    log_q: queue.Queue[str] = queue.Queue()
    be: ProductionBackend = backend or (
        LocalPipelineBackend(log_callback=log_q.put, cancel_event=cancel_event)
        if cfg.mode == "local"
        else CloudRunBackend(log_callback=log_q.put)
    )
    is_shot_redo = bool(target_shots and skip_music and not skip_shots)
    m_canon = re.search(r"(s\d+[a-z]?e\d+)", f"{ep_id} {episode_json}".lower())
    canon_ep_key = m_canon.group(1) if m_canon else pathlib.Path(episode_json.split(":", 1)[-1]).stem.lower()
    redo_slot = _ParallelShotRedoSlot(canon_ep_key, enabled=is_shot_redo)
    try:
        yield from _stream_episode_production_inner(
            episode_json,
            episode_id=ep_id,
            season_code=season_code,
            ep_number=ep_number,
            slug=slug,
            title=title,
            target_shots=target_shots,
            skip_shots=skip_shots,
            skip_music=skip_music,
            force_keyframes=force_keyframes,
            keyframes_only=keyframes_only,
            post_process_only=post_process_only,
            human_note=human_note,
            override_take_uri=override_take_uri,
            override_take_score=override_take_score,
            cfg=cfg,
            be=be,
            log_q=log_q,
            t0=t0,
            cancel_event=cancel_event,
            redo_slot=redo_slot,
            eval_takes_fn=eval_takes_fn,
            rewrite_shot_fn=rewrite_shot_fn,
            eval_music_fn=eval_music_fn,
            eval_episode_fn=eval_episode_fn,
            upsert_state_fn=upsert_state_fn,
            log_qa_fn=log_qa_fn,
            keyframe_critic_fn=keyframe_critic_fn,
            shot_repair_fn=shot_repair_fn,
            finishing_director_fn=finishing_director_fn,
        )
    except ProductionCancelled:
        if hasattr(be, "terminate_all"):
            be.terminate_all()  # type: ignore[attr-defined]
        yield {
            "type": "production_event",
            "stage": "cancelled",
            "status": "warn",
            "detail": "Production run stopped by user.",
            "agent": "Orchestrator",
            "elapsed_s": round(time.monotonic() - t0, 1),
        }
        yield {
            "type": "result",
            "status": "CANCELLED",
            "episode_id": ep_id,
            "elapsed_s": round(time.monotonic() - t0, 1),
        }
    finally:
        redo_slot.release_aborted()


def _stream_episode_production_inner(
    episode_json: str,
    *,
    episode_id: str,
    season_code: str,
    ep_number: int,
    slug: str,
    title: str,
    target_shots: list[int] | None,
    skip_shots: bool,
    skip_music: bool,
    force_keyframes: bool = False,
    keyframes_only: bool = False,
    post_process_only: bool = False,
    human_note: str,
    override_take_uri: str = "",
    override_take_score: float | None = None,
    cfg: ProductionConfig,
    be: ProductionBackend,
    log_q: queue.Queue[str],
    t0: float,
    cancel_event: threading.Event | None,
    redo_slot: _ParallelShotRedoSlot | None = None,
    eval_takes_fn: Callable[..., dict[str, Any]],
    rewrite_shot_fn: Callable[..., Any],
    eval_music_fn: Callable[..., dict[str, Any]],
    eval_episode_fn: Callable[..., dict[str, Any]],
    upsert_state_fn: Callable[..., dict[str, Any]],
    log_qa_fn: Callable[..., dict[str, Any]],
    keyframe_critic_fn: Callable[..., Any] | None = None,
    shot_repair_fn: Callable[..., Any] | None = None,
    finishing_director_fn: Callable[..., Any] | None = None,
) -> Iterator[dict[str, Any]]:
    def _check_cancel() -> None:
        if cancel_event and cancel_event.is_set():
            if hasattr(be, "terminate_all"):
                be.terminate_all()  # type: ignore[attr-defined]
            raise ProductionCancelled("Production run stopped by user.")

    def ev(stage: str, status: str, detail: str, **extra: Any) -> dict[str, Any]:
        return {
            "type": "production_event",
            "stage": stage,
            "status": status,
            "detail": detail,
            "elapsed_s": round(time.monotonic() - t0, 1),
            **extra,
        }

    def run_with_live_logs(stage: str, fn: Callable[[], Any]) -> Iterator[dict[str, Any]]:
        """Execute a potentially long backend/eval call in a thread while streaming stdout logs & heartbeats."""
        holder: dict[str, Any] = {}

        def _target() -> None:
            try:
                holder["value"] = fn()
            except BaseException as exc:  # noqa: BLE001
                holder["error"] = exc

        th = threading.Thread(target=_target, daemon=True)
        th.start()
        last_beat = time.monotonic()
        terminated_on_cancel = False
        while th.is_alive() or not log_q.empty():
            if cancel_event and cancel_event.is_set() and not terminated_on_cancel:
                terminated_on_cancel = True
                if hasattr(be, "terminate_all"):
                    be.terminate_all()  # type: ignore[attr-defined]
            try:
                line = log_q.get(timeout=0.5)
                yield {
                    "type": "production_log",
                    "stage": stage,
                    "line": line,
                    "elapsed_s": round(time.monotonic() - t0, 1),
                }
                last_beat = time.monotonic()
            except queue.Empty:
                if time.monotonic() - last_beat >= 4.0 and th.is_alive():
                    yield {
                        "type": "heartbeat",
                        "stage": stage,
                        "elapsed_s": round(time.monotonic() - t0, 1),
                    }
                    last_beat = time.monotonic()
        th.join()
        _check_cancel()
        if "error" in holder:
            raise holder["error"]
        return holder.get("value")

    # Guard against cross-episode spec mismatch (e.g. episode_id='s6e02' accidentally paired with s6e01's spec)
    if episode_id:
        m_id = re.search(r"(s\d+e\d+)", episode_id.lower())
        m_json = re.search(r"(s\d+e\d+)", episode_json.lower())
        if m_id and m_json and m_id.group(1) != m_json.group(1):
            episode_json = f"bigquery:{m_id.group(1)}"

    if force_keyframes:
        ep_spec = _wipe_episode_keyframes_and_working_spec(be, episode_json, human_note=human_note)
    else:
        ep_spec = be.load_episode_spec(episode_json)
    if episode_json.startswith("bigquery:") and ep_spec.get("source_json"):
        episode_json = str(ep_spec["source_json"])
    stem = pathlib.Path(episode_json.split(":", 1)[-1]).stem
    ep_id = episode_id or stem
    ep_title = title or str(ep_spec.get("title") or stem)
    total_shots = len(ep_spec.get("shots", [])) or 4
    shots_to_run = target_shots if target_shots is not None else list(range(1, total_shots + 1))

    is_manual_take = bool(override_take_uri and target_shots)
    is_shot_redo = bool(target_shots and skip_music and not skip_shots)
    is_incremental = bool(
        (target_shots or skip_shots or is_manual_take or post_process_only)
        and not force_keyframes
        and not keyframes_only
    )
    m_canon = re.search(r"(s\d+[a-z]?e\d+)", (ep_id or stem).lower())
    canon_ep_key = m_canon.group(1) if m_canon else (ep_id or stem).lower()

    visuals = collect_episode_visuals(ep_spec)
    ref_images = visuals["ref_images"]
    refs_dir_name = visuals["refs_dir"]
    shots_preview = visuals["shots_preview"]

    init_detail = (
        f"Post-processing final mix & grade for {ep_title}: “{human_note}”…"
        if post_process_only
        else (
            f"Regenerating starting frame (opening.png) & locked keyframes (k0–k{total_shots}) for {ep_title}…"
            if keyframes_only
            else (
                f"Denied previous cut — regenerating starting frame + k0–k{total_shots} and re-running all {len(shots_to_run)} shots + music for {ep_title}…"
                if force_keyframes
                else (
                    f"Promoting {pathlib.Path(override_take_uri).name} for Shot {shots_to_run[0]} & restitching {ep_title}…"
                    if is_manual_take
                    else (
                        f"Redoing Shot {', '.join(str(s) for s in shots_to_run)} in isolation for {ep_title} (mode={cfg.mode})…"
                        if is_shot_redo
                        else (
                            f"Redoing music selection & final mix for {ep_title} (mode={cfg.mode})…"
                            if skip_shots
                            else f"Starting autonomous production for {ep_title} ({len(shots_to_run)} shot(s), mode={cfg.mode}, {'parallel keyframes' if cfg.parallel_shots else 'sequential'})."
                        )
                    )
                )
            )
        )
    )
    yield ev(
        "init",
        "running",
        init_detail,
        agent="Post-Prod Engineer" if post_process_only else "Orchestrator",
        episode_id=ep_id,
        episode_json=episode_json,
        title=ep_title,
        ref_images=ref_images,
        refs_dir=refs_dir_name,
        hook_text=visuals["hook_text"],
        shots_preview=shots_preview,
        parallel_shots=cfg.parallel_shots,
        incremental=is_incremental,
        target_shots=shots_to_run,
        progress_pct=15 if post_process_only else 3,
    )

    if post_process_only:
        from .post_processor import run_post_process

        yield ev(
            "assemble_and_hook",
            "running",
            f"Post-Prod Engineer planning DSP chain & remixing stems for {ep_title}…",
            agent="Post-Prod Engineer",
            incremental=True,
            progress_pct=45,
        )
        pp_res = yield from run_with_live_logs(
            "assemble_and_hook",
            lambda: run_post_process(
                episode_json,
                episode_id=canon_ep_key,
                human_note=human_note,
                log_callback=log_q.put,
            ),
        )
        final_uri = str(pp_res.get("final_uri") or "")
        summary_txt = str(pp_res.get("summary") or "Post-processing applied.")
        yield ev(
            "assemble_and_hook",
            "done",
            summary_txt,
            agent="Post-Prod Engineer",
            final_uri=final_uri,
            post_mix=pp_res.get("post_mix"),
            incremental=True,
            cache_bust=True,
            progress_pct=96,
        )
        yield ev(
            "final_gate",
            "done",
            f"Post-processed video ready at FINAL_GATE — {summary_txt}",
            agent="Post-Prod Engineer",
            final_uri=final_uri,
            post_mix=pp_res.get("post_mix"),
            incremental=True,
            cache_bust=True,
            progress_pct=100,
        )
        yield {
            "type": "result",
            "status": "FINAL_GATE",
            "episode_id": canon_ep_key,
            "episode_json": episode_json,
            "title": ep_title,
            "final_uri": final_uri,
            "post_mix": pp_res.get("post_mix"),
            "post_summary": summary_txt,
            "cache_bust": str(int(time.time() * 1000)),
            "elapsed_s": round(time.monotonic() - t0, 1),
        }
        return

    # Optional Stage 0: Pre-generate (or force-regenerate) opening.png + k0..kN keyframes
    should_run_keyframes = (force_keyframes or keyframes_only or cfg.parallel_shots) and not skip_shots and hasattr(be, "prepare_keyframes")
    if should_run_keyframes:
        missing_kfs = force_keyframes or keyframes_only or any(
            not (sp["first_frame_uri"] and sp["last_frame_uri"])
            for sp in shots_preview
            if sp["shot_number"] in shots_to_run
        )
        if missing_kfs:
            yield ev(
                "keyframes",
                "running",
                (
                    f"Regenerating fresh starting frame (opening.png) + {total_shots + 1} keyframes (k0–k{total_shots}) with Nano Banana 3…"
                    if (force_keyframes or keyframes_only)
                    else f"Pre-generating {total_shots + 1} locked keyframes (k0–k{total_shots}) with Nano Banana 3 for parallel shot rendering…"
                ),
                agent="Art Director",
                progress_pct=25 if keyframes_only else 8,
            )
            ep_spec = yield from run_with_live_logs(
                "keyframes",
                lambda: be.prepare_keyframes(  # type: ignore[attr-defined]
                    episode_json,
                    force=bool(force_keyframes or keyframes_only),
                    force_k0=bool(force_keyframes or keyframes_only),
                ),
            )
            saved_set_id: str | None = None
            try:
                from google.cloud import storage

                _bkt = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
                saved_set_id = _archive_active_keyframes_if_needed(
                    _bkt,
                    str(ep_spec.get("refs") or refs_dir_name or ""),
                    note=human_note,
                    force_new_set=bool(force_keyframes or keyframes_only),
                )
            except Exception:
                pass
            if force_keyframes or keyframes_only:
                _sync_first_frame_uri_to_bigquery(canon_ep_key, str(ep_spec.get("refs") or refs_dir_name or ""))
            visuals = collect_episode_visuals(ep_spec)
            ref_images = visuals["ref_images"]
            refs_dir_name = visuals["refs_dir"]
            shots_preview = visuals["shots_preview"]

        # Phase 1: Multimodal Art Director Keyframe Critic & Surgical Repair Gate (k0..kN)
        critic_callable = keyframe_critic_fn
        if critic_callable is None and cfg.enable_keyframe_critic and isinstance(be, (LocalPipelineBackend, CloudRunBackend)):
            from .keyframe_critic import evaluate_keyframes as _eval_kfs

            critic_callable = _eval_kfs

        kf_critic_summary = ""
        if critic_callable is not None and not is_shot_redo:
            continuity_ctx = ""
            try:
                from .continuity_agent import load_season_continuity_prompt

                continuity_ctx = load_season_continuity_prompt(season_code or str(ep_spec.get("season_id") or ""))
            except Exception:
                continuity_ctx = ""

            for kf_pass in range(cfg.max_keyframe_repairs + 1):
                yield ev(
                    "keyframes",
                    "running",
                    f"Keyframe Critic auditing k0–k{total_shots} (cast identity, scene lock, wardrobe & beat progression)…",
                    agent="Keyframe Critic",
                    ref_images=ref_images,
                    shots_preview=shots_preview,
                    progress_pct=65 if keyframes_only else 13,
                )
                kf_rep = yield from run_with_live_logs(
                    "keyframes",
                    lambda es=ep_spec, ri=ref_images, cc=continuity_ctx, uc=(kf_pass == 0 and not missing_kfs): critic_callable(
                        es,
                        ref_images=ri,
                        continuity_notes=cc,
                        use_cache=uc,
                    ),
                )
                kf_verdict = str(getattr(kf_rep, "verdict", None) or (kf_rep.get("verdict") if isinstance(kf_rep, dict) else "PASS")).upper()
                kf_score = float(getattr(kf_rep, "overall_score_0_10", None) or (kf_rep.get("overall_score_0_10") if isinstance(kf_rep, dict) else 8.5) or 8.5)
                kf_sum = str(getattr(kf_rep, "summary", None) or (kf_rep.get("summary") if isinstance(kf_rep, dict) else "") or "")
                regen_idx = list(getattr(kf_rep, "chained_regen_indices", None) or (kf_rep.get("chained_regen_indices") if isinstance(kf_rep, dict) else []) or [])
                notes_map = dict(getattr(kf_rep, "per_frame_notes", None) or (kf_rep.get("per_frame_notes") if isinstance(kf_rep, dict) else {}) or {})

                if kf_verdict == "PASS" or not regen_idx or kf_pass >= cfg.max_keyframe_repairs:
                    kf_critic_summary = f" · Critic {kf_verdict} ({kf_score:.1f}/10)"
                    break

                kf_labels = ", ".join(f"k{i}" for i in regen_idx)
                yield ev(
                    "keyframes",
                    "warn",
                    f"Keyframe Critic flagged {kf_labels} ({kf_score:.1f}/10: {kf_sum}) — surgically repairing {kf_labels} (pass {kf_pass + 1}/{cfg.max_keyframe_repairs})…",
                    agent="Keyframe Critic",
                    ref_images=ref_images,
                    shots_preview=shots_preview,
                    progress_pct=75 if keyframes_only else 14,
                )
                ep_spec = yield from run_with_live_logs(
                    "keyframes",
                    lambda ri=regen_idx, nm=notes_map: be.prepare_keyframes(  # type: ignore[attr-defined]
                        episode_json,
                        force=False,
                        force_k0=(0 in ri),
                        only_keyframes=ri,
                        kf_notes=nm,
                    ),
                )
                try:
                    from google.cloud import storage

                    _bkt = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
                    saved_set_id = _archive_active_keyframes_if_needed(
                        _bkt,
                        str(ep_spec.get("refs") or refs_dir_name or ""),
                        note=f"Auto-repaired {kf_labels}: {kf_sum[:80]}",
                        force_new_set=True,
                    )
                except Exception:
                    pass
                if 0 in regen_idx:
                    _sync_first_frame_uri_to_bigquery(canon_ep_key, str(ep_spec.get("refs") or refs_dir_name or ""))
                visuals = collect_episode_visuals(ep_spec)
                ref_images = visuals["ref_images"]
                refs_dir_name = visuals["refs_dir"]
                shots_preview = visuals["shots_preview"]
                missing_kfs = True  # force cache_bust on UI after surgical repair

        if missing_kfs:
            set_tag = f" (saved as {locals().get('saved_set_id')} — switch sets anytime above)" if locals().get("saved_set_id") else ""
            yield ev(
                "keyframes",
                "done",
                (
                    f"Regenerated fresh starting frame (opening.png) & k0–k{total_shots}{set_tag}{kf_critic_summary}!"
                    if keyframes_only
                    else f"Generated & verified all {total_shots + 1} keyframes (k0–k{total_shots}){set_tag}{kf_critic_summary} — launching {len(shots_to_run)} shots!"
                ),
                agent="Art Director",
                ref_images=ref_images,
                shots_preview=shots_preview,
                keyframe_set_id=locals().get("saved_set_id") or "",
                cache_bust=True,
                progress_pct=100 if keyframes_only else 16,
            )
            if keyframes_only:
                yield {
                    "type": "result",
                    "status": "KEYFRAMES_READY",
                    "episode_id": ep_id,
                    "episode_json": episode_json,
                    "title": ep_title,
                    "ref_images": ref_images,
                    "shots_preview": shots_preview,
                    "elapsed_s": round(time.monotonic() - t0, 1),
                }
                return
        else:
            yield ev(
                "keyframes",
                "done",
                f"Using verified locked keyframes (k0–k{total_shots}){kf_critic_summary} — launching {len(shots_to_run)} shots in parallel!",
                agent="Art Director",
                ref_images=ref_images,
                shots_preview=shots_preview,
                progress_pct=14,
            )

    if cfg.persist_gcp and not skip_shots:
        try:
            upsert_state_fn(
                episode_id=ep_id,
                season_code=season_code,
                ep_number=ep_number,
                slug=slug or stem,
                title=ep_title,
                state="SHOTS",
            )
        except Exception:  # noqa: BLE001
            pass

    shot_summaries: list[dict[str, Any]] = []
    flagged_shots: list[int] = []

    def _shot_frames_for(spec: dict[str, Any], sn: int) -> tuple[str, str]:
        sh = (spec.get("shots") or [])[sn - 1]
        ff = _resolve_local_asset(sh.get("first_frame"))
        if not ff and refs_dir_name:
            ff = _resolve_local_asset(f"{refs_dir_name}/k{sn - 1}.png")
        if not ff and sn == 1:
            ff = _resolve_local_asset(spec.get("first_frame")) or _resolve_local_asset(spec.get("first_frame_gcs_uri"))
            if not ff and refs_dir_name:
                ff = _resolve_local_asset(f"{refs_dir_name}/opening.png")
                if not ff:
                    op = PIPELINE_DIR / refs_dir_name / "opening.png"
                    if op.exists():
                        ff = str(op)
        lf = _resolve_local_asset(sh.get("last_frame"))
        if not lf and refs_dir_name:
            lf = _resolve_local_asset(f"{refs_dir_name}/k{sn}.png")
        return ff, lf

    def _call_render_takes(sn: int, isolated: bool) -> list[str]:
        if isolated and isinstance(be, (LocalPipelineBackend, CloudRunBackend)):
            return be.render_takes(episode_json, sn, takes=cfg.takes_per_attempt, isolated_shot=True)
        return be.render_takes(episode_json, sn, takes=cfg.takes_per_attempt)

    def _compute_shot_repair_plan(
        sn: int,
        current_shot: dict[str, Any],
        eval_res: dict[str, Any],
        cand_uri: str,
        cand_score: float,
        attempt: int,
        is_parallel: bool,
    ) -> Any:
        """Invoke Phase 2 Diagnostic Multi-Tool Repair Agent (or injected override / legacy rewrite_shot_fn)."""
        from .shot_repair_agent import ShotRepairPlan, TOOL_BADGES, plan_shot_repair

        has_surgical = all(hasattr(be, m) for m in ("revoice_take", "vedit_take", "trim_extend_take"))
        allow_kf = hasattr(be, "prepare_keyframes") and (not is_parallel or sn == total_shots or len(shots_to_run) == 1)

        if shot_repair_fn is not None:
            raw_plan = shot_repair_fn(
                shot_number=sn,
                total_shots=total_shots,
                current_shot=current_shot,
                eval_result=eval_res,
                candidate_take_uri=cand_uri,
                candidate_score=cand_score,
                human_note=human_note,
                attempt=attempt,
                allow_surgical_media_tools=has_surgical,
                allow_keyframe_regen=allow_kf,
            )
            return raw_plan if isinstance(raw_plan, ShotRepairPlan) else ShotRepairPlan(**raw_plan)

        # Preserve custom rewrite_shot_fn injection in unit tests when surgical tools aren't on FakeBackend
        if not cfg.enable_multi_tool_repair or (rewrite_shot_fn is not rewrite_shot_prompt and not has_surgical):
            patch = rewrite_shot_fn(
                shot_number=sn,
                current_shot=current_shot,
                eval_result=eval_res,
                human_note=human_note,
                attempt=attempt,
            )
            return ShotRepairPlan(
                tool="rewrite_prompt_and_render",
                badge=TOOL_BADGES["rewrite_prompt_and_render"],
                rationale=patch.change_summary,
                instruction=patch.revised_prompt,
                source_take_uri=cand_uri,
                rewrite_patch=patch,
            )

        taste_ctx = ""
        try:
            from .taste_memory import load_taste_prompt_notes

            taste_ctx = load_taste_prompt_notes(season_code or canon_ep_key[:2])
        except Exception:
            taste_ctx = ""

        return plan_shot_repair(
            shot_number=sn,
            total_shots=total_shots,
            current_shot=current_shot,
            eval_result=eval_res,
            candidate_take_uri=cand_uri,
            candidate_score=cand_score,
            human_note=human_note,
            attempt=attempt,
            allow_surgical_media_tools=has_surgical,
            allow_keyframe_regen=allow_kf,
            taste_notes=taste_ctx,
        )

    def _apply_rewrite_patch(sn: int, patch: Any) -> None:
        focus = str(getattr(patch, "rewrite_focus", "") or "")
        kwargs: dict[str, Any] = {
            "revised_prompt": patch.revised_prompt,
            "revised_audio": patch.revised_audio,
            "mute": patch.mute,
            "rules_applied": patch.rules_applied,
        }
        if focus:
            try:
                be.patch_shot_prompt(episode_json, sn, rewrite_focus=focus, **kwargs)  # type: ignore[call-arg]
                return
            except TypeError:
                pass
        be.patch_shot_prompt(episode_json, sn, **kwargs)

    def _execute_surgical_or_render(sn: int, pending_plan: Any, isolated: bool) -> list[str]:
        """Run surgical single-take tool (`revoice_take` / `vedit_take` / `trim_extend_take`) with automatic render fallback."""
        if pending_plan is not None and pending_plan.tool in {"revoice_take", "vedit_take", "trim_extend_take"} and pending_plan.source_take_uri:
            try:
                if pending_plan.tool == "revoice_take":
                    return [be.revoice_take(episode_json, sn, pending_plan.source_take_uri)]  # type: ignore[attr-defined]
                if pending_plan.tool == "vedit_take":
                    return [be.vedit_take(episode_json, sn, pending_plan.source_take_uri, pending_plan.instruction)]  # type: ignore[attr-defined]
                if pending_plan.tool == "trim_extend_take":
                    return [be.trim_extend_take(episode_json, sn, pending_plan.source_take_uri, pending_plan.trim_s)]  # type: ignore[attr-defined]
            except ProductionCancelled:
                raise
            except Exception as exc:
                log_q.put(f"[Repair Agent] {pending_plan.tool} failed on Shot {sn} ({exc}); falling back to prompt rewrite + render.")
                cs = be.load_episode_spec(episode_json)["shots"][sn - 1]
                patch = rewrite_shot_fn(shot_number=sn, current_shot=cs, eval_result=None, human_note=pending_plan.instruction or human_note, attempt=1)
                _apply_rewrite_patch(sn, patch)
        return _call_render_takes(sn, isolated=isolated)

    # 1. Autonomous Shot Loop (or Instant Human Take Promotion, Parallel Keyframe Mode, or Sequential Chaining)
    if not skip_shots:
        def _record_attempt_takes(
            hist: list[dict[str, Any]],
            att: int,
            uris: list[str],
            ev_res: dict[str, Any] | None = None,
        ) -> list[dict[str, Any]]:
            rank_map: dict[str, dict[str, Any]] = {}
            if ev_res:
                for rk in ev_res.get("ranking") or []:
                    if isinstance(rk, dict) and rk.get("video_uri"):
                        rank_map[str(rk["video_uri"])] = rk
            by_uri = {item["uri"]: dict(item) for item in hist if item.get("uri")}
            for u in uris:
                if not u:
                    continue
                rk = rank_map.get(u, {})
                prev = by_uri.get(u, {})
                sc = rk.get("overall_score_0_10")
                by_uri[u] = {
                    "uri": u,
                    "attempt": prev.get("attempt") or att,
                    "score_0_10": round(float(sc), 2) if sc is not None else prev.get("score_0_10"),
                    "verdict": str(rk.get("verdict") or prev.get("verdict") or ""),
                    "reason": str(
                        (ev_res or {}).get("rationale") or prev.get("reason") or ""
                    ) if rk else str(prev.get("reason") or ""),
                }
            return list(by_uri.values())

        if not skip_shots and cfg.resume_checkpoints and not force_keyframes and not is_manual_take and not target_shots:
            # Phase 5: Skip shots that already have a promoted shotNN.mp4 in GCS from an earlier interrupted run
            resumed_shots: list[int] = []
            try:
                from google.cloud import storage as _gcs_chk

                _chk_bkt = _gcs_chk.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
                still_needed: list[int] = []
                for sn in shots_to_run:
                    prom_path = f"output/{stem}/shot{sn:02d}.mp4"
                    if _chk_bkt.blob(prom_path).exists():
                        prom_uri = f"gs://{GCS_BUCKET}/{prom_path}"
                        resumed_shots.append(sn)
                        ff_u, lf_u = _shot_frames_for(ep_spec, sn)
                        yield ev(
                            f"shot_{sn}",
                            "done",
                            f"Shot {sn} resumed from durable GCS checkpoint (`shot{sn:02d}.mp4`).",
                            agent="Orchestrator",
                            substep="done",
                            shot_number=sn,
                            attempt=1,
                            score=8.0,
                            promoted_uri=prom_uri,
                            active_take_uri=prom_uri,
                            first_frame_uri=ff_u,
                            last_frame_uri=lf_u,
                            progress_pct=20 + int((sn / (total_shots + 2)) * 40),
                        )
                        shot_summaries.append(
                            ShotIterationSummary(
                                shot_number=sn,
                                attempts=0,
                                verdict="PASS (CHECKPOINT)",
                                winning_uri=prom_uri,
                                score_0_10=8.0,
                                flagged_warning=False,
                                rewrites=["Resumed from promoted GCS checkpoint"],
                            ).__dict__
                        )
                    else:
                        still_needed.append(sn)
                if resumed_shots:
                    shots_to_run = still_needed
            except Exception:
                pass

        if is_manual_take:
            for shot_num in shots_to_run:
                take_name = pathlib.Path(override_take_uri).name
                yield ev(
                    f"shot_{shot_num}",
                    "running",
                    f"Promoting {take_name} as winning take for Shot {shot_num}…",
                    agent="Human Director",
                    substep="done",
                    shot_number=shot_num,
                    progress_pct=50,
                )
                promoted = yield from run_with_live_logs(
                    f"shot_{shot_num}",
                    lambda sn=shot_num: be.select_take(episode_json, sn, override_take_uri),
                )
                eff_score = float(override_take_score) if override_take_score is not None else 0.0
                yield ev(
                    f"shot_{shot_num}",
                    "done",
                    f"Promoted {take_name} for Shot {shot_num} (Human Director override).",
                    agent="Human Director",
                    substep="done",
                    shot_number=shot_num,
                    score=eff_score if override_take_score is not None else None,
                    promoted_uri=promoted,
                    active_take_uri=override_take_uri,
                    progress_pct=65,
                )
                shot_summaries.append(
                    ShotIterationSummary(
                        shot_number=shot_num,
                        attempts=1,
                        verdict="PASS (MANUAL)",
                        winning_uri=override_take_uri,
                        score_0_10=eff_score,
                        flagged_warning=False,
                        rewrites=[f"Human selected {take_name}"],
                    ).__dict__
                )
        elif cfg.parallel_shots and len(shots_to_run) > 1:
            par_q: queue.Queue[dict[str, Any]] = queue.Queue()
            par_results: dict[int, tuple[dict[str, Any], bool, bool]] = {}
            par_errors: list[Exception] = []
            # Serialize multi-take video_eval across parallel shots to avoid Vertex AI 429 TPM quota bursts
            eval_sem = threading.Semaphore(1)

            def _worker(sn: int) -> None:
                best_uri = ""
                best_score = -1.0
                rewrites: list[str] = []
                passed = False
                attempts_used = 0
                last_verdict = "RETRY"
                shot_take_hist: list[dict[str, Any]] = []
                try:
                    if human_note and target_shots and sn in target_shots:
                        cs = be.load_episode_spec(episode_json)["shots"][sn - 1]
                        par_q.put(ev(f"shot_{sn}", "running", f"Applying Director note to Shot {sn}…", shot_number=sn))
                        patch = rewrite_shot_fn(
                            shot_number=sn, current_shot=cs, eval_result=None, human_note=human_note, attempt=0
                        )
                        _apply_rewrite_patch(sn, patch)
                        rewrites.append(patch.change_summary)

                    pending_plan: Any = None
                    for attempt in range(1, cfg.max_retries_per_shot + 1):
                        _check_cancel()
                        attempts_used = attempt
                        current_spec = be.load_episode_spec(episode_json)
                        current_shot = current_spec["shots"][sn - 1]
                        ff_uri, lf_uri = _shot_frames_for(current_spec, sn)
                        shot_prompt = str(current_shot.get("prompt") or "")
                        shot_line = str(current_shot.get("line") or (current_shot.get("voiceover") or current_shot.get("vo") or {}).get("text") or "")
                        shot_caption = str(current_shot.get("caption") or "")
                        shot_audio = str(current_shot.get("audio") or "")

                        render_msg = (
                            f"Shot {sn} [parallel] · Attempt {attempt}/{cfg.max_retries_per_shot}: running {pending_plan.badge}…"
                            if (pending_plan and pending_plan.tool in {"revoice_take", "vedit_take", "trim_extend_take"})
                            else f"Shot {sn} [parallel] · Attempt {attempt}/{cfg.max_retries_per_shot}: rendering {cfg.takes_per_attempt} take(s) between keyframes…"
                        )
                        par_q.put(ev(
                            f"shot_{sn}", "running", render_msg,
                            agent="Repair Agent" if pending_plan else "Director Agent",
                            substep="render", shot_number=sn, attempt=attempt,
                            max_retries=cfg.max_retries_per_shot,
                            first_frame_uri=ff_uri, last_frame_uri=lf_uri,
                            shot_prompt=shot_prompt, shot_line=shot_line, shot_caption=shot_caption, shot_audio=shot_audio,
                            repair_tool=pending_plan.tool if pending_plan else "",
                            repair_badge=pending_plan.badge if pending_plan else "",
                            attempt_takes_history=list(shot_take_hist),
                            progress_pct=24,
                        ))
                        take_uris = _execute_surgical_or_render(sn, pending_plan, isolated=True)
                        pending_plan = None
                        if not take_uris:
                            raise RuntimeError(f"No take videos produced for shot {sn} on attempt {attempt}")
                        shot_take_hist = _record_attempt_takes(shot_take_hist, attempt, take_uris, None)

                        par_q.put(ev(
                            f"shot_{sn}", "running",
                            f"Shot {sn} [parallel] · Attempt {attempt}: evaluating {len(take_uris)} take(s) with 4-stage video_eval…",
                            agent="QA Critic", substep="eval", shot_number=sn, attempt=attempt,
                            max_retries=cfg.max_retries_per_shot,
                            first_frame_uri=ff_uri, last_frame_uri=lf_uri,
                            shot_prompt=shot_prompt, take_uris=take_uris,
                            attempt_takes_history=list(shot_take_hist), progress_pct=46,
                        ))
                        with eval_sem:
                            _check_cancel()
                            eval_res = eval_takes_fn(
                                episode_json=episode_json, shot_number=sn, take_gcs_uris=take_uris,
                                first_frame_uri=ff_uri or None, last_frame_uri=lf_uri or None,
                                episode_id=ep_id, persist_gcp=cfg.persist_gcp,
                            )
                        gc.collect()
                        shot_take_hist = _record_attempt_takes(shot_take_hist, attempt, take_uris, eval_res)
                        verdict = str(eval_res.get("winner_verdict") or "RETRY").upper()
                        last_verdict = verdict
                        cand_uri, cand_score = _best_candidate_from_eval(eval_res, take_uris)
                        if cand_score > best_score and cand_uri:
                            best_score = cand_score
                            best_uri = cand_uri
                        eval_feedback = {
                            "rationale": str(eval_res.get("rationale") or ""),
                            "ranking": eval_res.get("ranking") or [],
                            "top_issues": eval_res.get("top_issues") or [],
                            "top_rewrite_instructions": eval_res.get("top_rewrite_instructions") or [],
                            "attempt_takes_history": list(shot_take_hist),
                        }
                        if verdict == "PASS" and cand_uri:
                            promoted = be.select_take(episode_json, sn, cand_uri)
                            passed = True
                            par_q.put(ev(
                                f"shot_{sn}", "done",
                                f"Shot {sn} PASSED on attempt {attempt} ({cand_score:.1f}/10) → promoted.",
                                agent="QA Critic", substep="done", shot_number=sn, attempt=attempt, score=cand_score,
                                promoted_uri=promoted, active_take_uri=cand_uri, take_uris=take_uris,
                                first_frame_uri=ff_uri, last_frame_uri=lf_uri,
                                shot_prompt=shot_prompt, progress_pct=65, **eval_feedback,
                            ))
                            break
                        if attempt < cfg.max_retries_per_shot:
                            par_q.put(ev(
                                f"shot_{sn}", "running",
                                f"Shot {sn} scored {cand_score:.1f}/10 ({verdict}) — Repair Agent diagnosing failure mode…",
                                agent="Repair Agent", substep="rewrite", shot_number=sn, attempt=attempt, score=cand_score,
                                take_uris=take_uris, first_frame_uri=ff_uri, last_frame_uri=lf_uri, shot_prompt=shot_prompt, **eval_feedback,
                            ))
                            plan = _compute_shot_repair_plan(sn, current_shot, eval_res, cand_uri, cand_score, attempt, is_parallel=True)
                            if plan.tool == "regen_keyframe_and_render" and hasattr(be, "prepare_keyframes"):
                                tkf = int(plan.target_keyframe if plan.target_keyframe is not None else sn)
                                be.prepare_keyframes(  # type: ignore[attr-defined]
                                    episode_json, force=False, force_k0=(tkf == 0),
                                    only_keyframes=[tkf], kf_notes={str(tkf): plan.instruction},
                                )
                                ff_uri, lf_uri = _shot_frames_for(be.load_episode_spec(episode_json), sn)
                            if plan.rewrite_patch is not None:
                                _apply_rewrite_patch(sn, plan.rewrite_patch)
                            if plan.tool in {"revoice_take", "vedit_take", "trim_extend_take"}:
                                pending_plan = plan
                            summary_line = f"[{plan.badge}] {plan.rationale}"
                            rewrites.append(summary_line)
                            par_q.put(ev(
                                f"shot_{sn}", "running",
                                f"Shot {sn} repair selected: {summary_line}",
                                agent="Repair Agent", substep="rewrite", shot_number=sn, attempt=attempt,
                                first_frame_uri=ff_uri, last_frame_uri=lf_uri,
                                shot_prompt=plan.rewrite_patch.revised_prompt if plan.rewrite_patch else shot_prompt,
                                rewrite_summary=summary_line,
                                repair_tool=plan.tool,
                                repair_badge=plan.badge,
                                rules_applied=plan.rewrite_patch.rules_applied if plan.rewrite_patch else [],
                                attempt_takes_history=list(shot_take_hist),
                            ))

                    escalated = False
                    if not passed:
                        if cfg.escalation_policy == "hard_stop":
                            escalated = True
                            par_q.put(ev(
                                f"shot_{sn}", "error",
                                f"Shot {sn} hit {cfg.max_retries_per_shot}-retry cap — escalated for manual review.",
                                shot_number=sn, attempt_takes_history=list(shot_take_hist),
                            ))
                        else:
                            promoted = be.select_take(episode_json, sn, best_uri)
                            par_q.put(ev(
                                f"shot_{sn}", "warn",
                                f"Shot {sn} reached {cfg.max_retries_per_shot}-retry cap — promoted best take ({best_score:.1f}/10).",
                                shot_number=sn, score=best_score, promoted_uri=promoted,
                                active_take_uri=best_uri, attempt_takes_history=list(shot_take_hist),
                            ))
                    par_results[sn] = (
                        ShotIterationSummary(
                            shot_number=sn, attempts=attempts_used,
                            verdict="PASS" if passed else f"FALLBACK ({last_verdict})",
                            winning_uri=best_uri, score_0_10=max(best_score, 0.0),
                            flagged_warning=not passed, rewrites=rewrites,
                        ).__dict__,
                        not passed,
                        escalated,
                    )
                except ProductionCancelled:
                    return
                except Exception as exc:  # noqa: BLE001
                    par_errors.append(exc)
                    par_q.put(ev(f"shot_{sn}", "error", f"Shot {sn} failed: {exc}", shot_number=sn))

            with ThreadPoolExecutor(max_workers=min(4, len(shots_to_run))) as pool:
                futs = [pool.submit(_worker, sn) for sn in shots_to_run]
                last_beat = time.monotonic()
                terminated_on_cancel = False
                while any(not f.done() for f in futs) or not par_q.empty() or not log_q.empty():
                    if cancel_event and cancel_event.is_set() and not terminated_on_cancel:
                        terminated_on_cancel = True
                        if hasattr(be, "terminate_all"):
                            be.terminate_all()  # type: ignore[attr-defined]
                    drained = False
                    while not par_q.empty():
                        yield par_q.get_nowait()
                        drained = True
                    while not log_q.empty():
                        yield {
                            "type": "production_log",
                            "stage": "parallel_shots",
                            "line": log_q.get_nowait(),
                            "elapsed_s": round(time.monotonic() - t0, 1),
                        }
                        drained = True
                    if not drained:
                        time.sleep(0.25)
                        if time.monotonic() - last_beat >= 4.0:
                            yield {"type": "heartbeat", "stage": "parallel_shots", "elapsed_s": round(time.monotonic() - t0, 1)}
                            last_beat = time.monotonic()

            _check_cancel()
            if par_errors:
                raise par_errors[0]

            for sn in sorted(shots_to_run):
                summary, was_flagged, was_escalated = par_results[sn]
                shot_summaries.append(summary)
                if was_flagged:
                    flagged_shots.append(sn)
                if was_escalated:
                    yield {
                        "type": "result",
                        "status": "ESCALATED",
                        "episode_id": ep_id,
                        "escalated_shot": sn,
                        "shots": shot_summaries,
                    }
                    return
        else:
          for shot_num in shots_to_run:
            best_uri = ""
            best_score = -1.0
            rewrites: list[str] = []
            passed = False
            attempts_used = 0
            last_verdict = "RETRY"
            shot_take_hist: list[dict[str, Any]] = []

            # If a human note was supplied for a targeted redo, apply it before attempt 1
            if human_note and target_shots and shot_num in target_shots:
                current_shot = be.load_episode_spec(episode_json)["shots"][shot_num - 1]
                yield ev(f"shot_{shot_num}", "running", f"Applying Director note to Shot {shot_num} before rendering…", shot_number=shot_num)
                patch = rewrite_shot_fn(
                    shot_number=shot_num,
                    current_shot=current_shot,
                    eval_result=None,
                    human_note=human_note,
                    attempt=0,
                )
                _apply_rewrite_patch(shot_num, patch)
                rewrites.append(patch.change_summary)

            pending_plan: Any = None
            for attempt in range(1, cfg.max_retries_per_shot + 1):
                _check_cancel()
                attempts_used = attempt
                current_spec = be.load_episode_spec(episode_json)
                current_shot = current_spec["shots"][shot_num - 1]
                ff_uri, lf_uri = _shot_frames_for(current_spec, shot_num)
                shot_prompt = str(current_shot.get("prompt") or "")
                shot_line = str(current_shot.get("line") or (current_shot.get("voiceover") or current_shot.get("vo") or {}).get("text") or "")
                shot_caption = str(current_shot.get("caption") or "")
                shot_audio = str(current_shot.get("audio") or "")

                seq_render_msg = (
                    f"Shot {shot_num} · Attempt {attempt}/{cfg.max_retries_per_shot}: running {pending_plan.badge}…"
                    if (pending_plan and pending_plan.tool in {"revoice_take", "vedit_take", "trim_extend_take"})
                    else f"Shot {shot_num} · Attempt {attempt}/{cfg.max_retries_per_shot}: rendering {cfg.takes_per_attempt} take(s)…"
                )
                yield ev(
                    f"shot_{shot_num}",
                    "running",
                    seq_render_msg,
                    agent="Repair Agent" if pending_plan else "Director Agent",
                    substep="render",
                    shot_number=shot_num,
                    attempt=attempt,
                    max_retries=cfg.max_retries_per_shot,
                    first_frame_uri=ff_uri,
                    last_frame_uri=lf_uri,
                    shot_prompt=shot_prompt,
                    shot_line=shot_line,
                    shot_caption=shot_caption,
                    shot_audio=shot_audio,
                    repair_tool=pending_plan.tool if pending_plan else "",
                    repair_badge=pending_plan.badge if pending_plan else "",
                    attempt_takes_history=list(shot_take_hist),
                    progress_pct=int(((shot_num - 1) / (total_shots + 2)) * 100),
                )
                active_plan = pending_plan
                pending_plan = None
                take_uris = yield from run_with_live_logs(
                    f"shot_{shot_num}",
                    lambda sn=shot_num, pp=active_plan: _execute_surgical_or_render(sn, pp, isolated=bool(cfg.parallel_shots or target_shots)),
                )
                if not take_uris:
                    raise RuntimeError(f"No take videos produced for shot {shot_num} on attempt {attempt}")
                shot_take_hist = _record_attempt_takes(shot_take_hist, attempt, take_uris, None)

                yield ev(
                    f"shot_{shot_num}",
                    "running",
                    f"Shot {shot_num} · Attempt {attempt}: evaluating {len(take_uris)} take(s) with 4-stage video_eval…",
                    agent="QA Critic",
                    substep="eval",
                    shot_number=shot_num,
                    attempt=attempt,
                    max_retries=cfg.max_retries_per_shot,
                    first_frame_uri=ff_uri,
                    last_frame_uri=lf_uri,
                    shot_prompt=shot_prompt,
                    take_uris=take_uris,
                    attempt_takes_history=list(shot_take_hist),
                    progress_pct=int(((shot_num - 0.5) / (total_shots + 2)) * 100),
                )
                eval_res = yield from run_with_live_logs(
                    f"shot_{shot_num}",
                    lambda sn=shot_num, uris=take_uris, ff=ff_uri, lf=lf_uri: eval_takes_fn(
                        episode_json=episode_json,
                        shot_number=sn,
                        take_gcs_uris=uris,
                        first_frame_uri=ff or None,
                        last_frame_uri=lf or None,
                        episode_id=ep_id,
                        persist_gcp=cfg.persist_gcp,
                    ),
                )
                shot_take_hist = _record_attempt_takes(shot_take_hist, attempt, take_uris, eval_res)
                verdict = str(eval_res.get("winner_verdict") or "RETRY").upper()
                last_verdict = verdict
                cand_uri, cand_score = _best_candidate_from_eval(eval_res, take_uris)
                if cand_score > best_score and cand_uri:
                    best_score = cand_score
                    best_uri = cand_uri

                eval_feedback = {
                    "rationale": str(eval_res.get("rationale") or ""),
                    "ranking": eval_res.get("ranking") or [],
                    "top_issues": eval_res.get("top_issues") or [],
                    "top_rewrite_instructions": eval_res.get("top_rewrite_instructions") or [],
                    "attempt_takes_history": list(shot_take_hist),
                }

                if verdict == "PASS" and cand_uri:
                    promoted = be.select_take(episode_json, shot_num, cand_uri)
                    passed = True
                    yield ev(
                        f"shot_{shot_num}",
                        "done",
                        f"Shot {shot_num} PASSED on attempt {attempt} ({cand_score:.1f}/10) → promoted.",
                        agent="QA Critic",
                        substep="done",
                        shot_number=shot_num,
                        attempt=attempt,
                        score=cand_score,
                        promoted_uri=promoted,
                        active_take_uri=cand_uri,
                        take_uris=take_uris,
                        first_frame_uri=ff_uri,
                        last_frame_uri=lf_uri,
                        shot_prompt=shot_prompt,
                        progress_pct=int((shot_num / (total_shots + 2)) * 100),
                        **eval_feedback,
                    )
                    break

                if attempt < cfg.max_retries_per_shot:
                    yield ev(
                        f"shot_{shot_num}",
                        "running",
                        f"Shot {shot_num} scored {cand_score:.1f}/10 ({verdict}) — Repair Agent diagnosing failure mode…",
                        agent="Repair Agent",
                        substep="rewrite",
                        shot_number=shot_num,
                        attempt=attempt,
                        score=cand_score,
                        take_uris=take_uris,
                        first_frame_uri=ff_uri,
                        last_frame_uri=lf_uri,
                        shot_prompt=shot_prompt,
                        **eval_feedback,
                    )
                    plan = yield from run_with_live_logs(
                        f"shot_{shot_num}",
                        lambda sn=shot_num, cs=current_shot, er=eval_res, cu=cand_uri, csc=cand_score, att=attempt: _compute_shot_repair_plan(
                            sn, cs, er, cu, csc, att, is_parallel=False
                        ),
                    )
                    if plan.tool == "regen_keyframe_and_render" and hasattr(be, "prepare_keyframes"):
                        tkf = int(plan.target_keyframe if plan.target_keyframe is not None else shot_num)
                        regen_list = list(range(tkf, total_shots + 1)) if tkf > 0 else list(range(0, total_shots + 1))
                        yield from run_with_live_logs(
                            f"shot_{shot_num}",
                            lambda rl=regen_list, tk=tkf, ins=plan.instruction: be.prepare_keyframes(  # type: ignore[attr-defined]
                                episode_json,
                                force=False,
                                force_k0=(tk == 0),
                                only_keyframes=rl,
                                kf_notes={str(tk): ins},
                            ),
                        )
                        ff_uri, lf_uri = _shot_frames_for(be.load_episode_spec(episode_json), shot_num)
                    if plan.rewrite_patch is not None:
                        _apply_rewrite_patch(shot_num, plan.rewrite_patch)
                    if plan.tool in {"revoice_take", "vedit_take", "trim_extend_take"}:
                        pending_plan = plan
                    summary_line = plan.rationale if plan.tool == "rewrite_prompt_and_render" else f"[{plan.badge}] {plan.rationale}"
                    rewrites.append(summary_line)
                    yield ev(
                        f"shot_{shot_num}",
                        "running",
                        f"Shot {shot_num} repair selected ({plan.badge}): {plan.rationale}",
                        agent="Repair Agent",
                        substep="rewrite",
                        shot_number=shot_num,
                        attempt=attempt,
                        first_frame_uri=ff_uri,
                        last_frame_uri=lf_uri,
                        shot_prompt=plan.rewrite_patch.revised_prompt if plan.rewrite_patch else shot_prompt,
                        rewrite_summary=summary_line,
                        repair_tool=plan.tool,
                        repair_badge=plan.badge,
                        rules_applied=plan.rewrite_patch.rules_applied if plan.rewrite_patch else [],
                        attempt_takes_history=list(shot_take_hist),
                    )
                    if cfg.persist_gcp:
                        try:
                            log_qa_fn(
                                episode_id=ep_id,
                                review_type="shot_retry",
                                decision="RETRY",
                                shot_number=shot_num,
                                take_gcs_uri=cand_uri,
                                score_out_of_10=cand_score,
                                issues=[{"tool": plan.tool, "change_summary": summary_line, "rules": plan.rewrite_patch.rules_applied if plan.rewrite_patch else []}],
                            )
                        except Exception:  # noqa: BLE001
                            pass

            if not passed:
                if cfg.escalation_policy == "hard_stop":
                    if cfg.persist_gcp:
                        try:
                            upsert_state_fn(
                                episode_id=ep_id,
                                season_code=season_code,
                                ep_number=ep_number,
                                slug=slug or stem,
                                title=ep_title,
                                state="ESCALATED",
                            )
                        except Exception:  # noqa: BLE001
                            pass
                    yield ev(
                        f"shot_{shot_num}",
                        "error",
                        f"Shot {shot_num} hit {cfg.max_retries_per_shot}-retry cap — escalated for manual review.",
                        shot_number=shot_num,
                        attempt_takes_history=list(shot_take_hist),
                    )
                    yield {
                        "type": "result",
                        "status": "ESCALATED",
                        "episode_id": ep_id,
                        "escalated_shot": shot_num,
                        "shots": shot_summaries,
                    }
                    return

                # Recommended default: best-take fallback with warning flag so full cut still reaches FINAL_GATE
                promoted = be.select_take(episode_json, shot_num, best_uri)
                flagged_shots.append(shot_num)
                yield ev(
                    f"shot_{shot_num}",
                    "warn",
                    f"Shot {shot_num} reached {cfg.max_retries_per_shot}-retry cap — promoted best take ({best_score:.1f}/10) with FINAL_GATE warning.",
                    shot_number=shot_num,
                    score=best_score,
                    promoted_uri=promoted,
                    active_take_uri=best_uri,
                    attempt_takes_history=list(shot_take_hist),
                )

            shot_summaries.append(
                ShotIterationSummary(
                    shot_number=shot_num,
                    attempts=attempts_used,
                    verdict="PASS" if passed else f"FALLBACK ({last_verdict})",
                    winning_uri=best_uri,
                    score_0_10=max(best_score, 0.0),
                    flagged_warning=not passed,
                    rewrites=rewrites,
                ).__dict__
            )

    # Coordinate parallel single-shot redos: defer stitching until all in-flight shot redos for this episode finish
    if redo_slot is not None and redo_slot.enabled:
        remaining_redos, merged_summaries = redo_slot.complete_shots(shot_summaries)
        if remaining_redos > 0:
            yield ev(
                "stitch_nomusic",
                "idle",
                f"Shot {', '.join(str(s) for s in shots_to_run)} promoted — waiting for {remaining_redos} parallel shot redo(s) to finish before stitching…",
                agent="Orchestrator",
                incremental=True,
            )
            yield {
                "type": "redo_shot_done",
                "status": "SHOT_PROMOTED",
                "episode_id": ep_id,
                "episode_json": episode_json,
                "title": ep_title,
                "shots": shot_summaries,
                "remaining_parallel_redos": remaining_redos,
                "elapsed_s": round(time.monotonic() - t0, 1),
            }
            return
        shot_summaries = merged_summaries
        flagged_shots = [int(s["shot_number"]) for s in shot_summaries if s.get("flagged_warning")]

    with _PARALLEL_REDO_LOCK:
        stitch_lock = _EPISODE_STITCH_LOCKS.setdefault(canon_ep_key, threading.Lock())
    stitch_lock.acquire()
    try:
        # 2. Stitch 4 Shots (No Music)
        yield ev("stitch_nomusic", "running", "Stitching all 4 selected shots into silent cut (<ep>_nomusic.mp4)…", agent="Post & Stitch", progress_pct=72)
        nomusic_uri = yield from run_with_live_logs("stitch_nomusic", lambda: be.stitch_nomusic(episode_json))
        yield ev("stitch_nomusic", "done", "Silent 4-shot cut stitched.", agent="Post & Stitch", nomusic_uri=nomusic_uri, progress_pct=76)

        # 3. Autonomous Music Loop (Lyria Options -> Gemini 4 Neon Music Critic -> Promote)
        music_summary: dict[str, Any] = {}
        if not skip_music:
            for music_round in range(1, cfg.max_music_rounds + 1):
                yield ev(
                    "music",
                    "running",
                    f"Music Round {music_round}/{cfg.max_music_rounds}: generating Lyria score previews…",
                    agent="Music Critic",
                    round=music_round,
                    progress_pct=80,
                )
                preview_uris = yield from run_with_live_logs("music", lambda: be.generate_music_options(episode_json))
                if not preview_uris:
                    raise RuntimeError("No music preview MP4s were generated.")

                yield ev(
                    "music",
                    "running",
                    f"Music Round {music_round}: Gemini 4 Neon Music Critic evaluating {len(preview_uris)} score option(s)…",
                    agent="Music Critic",
                    round=music_round,
                    progress_pct=85,
                )
                music_res = yield from run_with_live_logs(
                    "music",
                    lambda uris=preview_uris: eval_music_fn(
                        episode_json=episode_json,
                        preview_gcs_uris=uris,
                        episode_id=ep_id,
                        human_note=human_note if skip_shots else "",
                        persist_gcp=cfg.persist_gcp,
                    ),
                )
                winner_key = str(music_res.get("winner_option_key") or "")
                rec_vol = float(music_res.get("recommended_volume") or 0.28)
                m_verdict = str(music_res.get("verdict") or "PASS").upper()
                m_score = float(music_res.get("overall_score_0_10") or 0.0)

                if m_verdict == "PASS" or music_round >= cfg.max_music_rounds:
                    promoted_music = be.select_music(episode_json, winner_key, music_volume=rec_vol)
                    music_summary = {
                        "round": music_round,
                        "verdict": m_verdict,
                        "winner_option_key": winner_key,
                        "recommended_volume": rec_vol,
                        "score_0_10": m_score,
                        "rationale": music_res.get("rationale", ""),
                        "music_uri": promoted_music,
                        "ranking": music_res.get("ranking", []),
                    }
                    yield ev(
                        "music",
                        "done",
                        f"Selected music track `{winner_key}` ({m_score:.1f}/10, vol={rec_vol:.2f}).",
                        agent="Music Critic",
                        music=music_summary,
                        progress_pct=90,
                    )
                    break

                refined_prompt = str(music_res.get("refined_lyria_prompt") or "").strip()
                if refined_prompt:
                    yield ev(
                        "music",
                        "running",
                        f"Music Round {music_round} scored {m_score:.1f}/10 — refining Lyria prompt for Round {music_round + 1}…",
                        agent="Music Critic",
                    )
                    be.patch_music_options(
                        episode_json,
                        {
                            f"R{music_round + 1}_refined": refined_prompt,
                            f"R{music_round + 1}_minimal": f"{refined_prompt} Ultra-sparse acoustic instrumentation, quiet space for dialogue.",
                        },
                    )

        # 4. Final Stitch + Voice-Overs + Captions + Opening Hook
        yield ev("assemble_and_hook", "running", "Mixing winning music, voice-overs, English captions, and opening hook…", agent="Post & Stitch", progress_pct=93)
        final_uri = yield from run_with_live_logs(
            "assemble_and_hook",
            lambda: be.assemble_and_hook(episode_json, viewer_runs=cfg.viewer_runs),
        )
        yield ev("assemble_and_hook", "done", "Final stitched Short rendered with music & hook.", agent="Post & Stitch", final_uri=final_uri, progress_pct=96)

        # 5. Full-Episode 4-Stage Video Eval (skipped on manual take override so restitch finishes fast)
        if is_manual_take:
            final_eval = {"verdict": "MANUAL_OVERRIDE", "overall_score_0_10": None}
            yield ev(
                "final_eval",
                "done",
                "Restitch complete with Human Director take selection.",
                agent="Human Director",
                progress_pct=99,
            )
        else:
            yield ev("final_eval", "running", "Running full-episode 4-stage video_eval (technical + rubric + blind viewers)…", agent="QA Critic", progress_pct=98)
            final_eval = yield from run_with_live_logs(
                "final_eval",
                lambda: eval_episode_fn(
                    episode_json=episode_json,
                    video_gcs_uri=final_uri,
                    viewer_runs=cfg.viewer_runs,
                    episode_id=ep_id,
                    persist_gcp=cfg.persist_gcp,
                ),
            )
            yield ev(
                "final_eval",
                "done" if str(final_eval.get("verdict") or "").upper() == "PASS" else "warn",
                f"Final eval: {final_eval.get('verdict')} ({float(final_eval.get('overall_score_0_10') or 0.0):.1f}/10).",
                agent="QA Critic",
                verdict=final_eval.get("verdict"),
                score=final_eval.get("overall_score_0_10"),
                progress_pct=99,
            )

            # Phase 3: Self-Healing Episode Finishing Director Loop (bounded, monotonic quality guard)
            finisher_callable = finishing_director_fn
            if (
                finisher_callable is None
                and cfg.enable_finishing_director
                and not is_shot_redo
                and isinstance(be, (LocalPipelineBackend, CloudRunBackend))
            ):
                from .finishing_director import plan_finishing_action as _plan_finish

                finisher_callable = _plan_finish

            if finisher_callable is not None and str(final_eval.get("verdict") or "").upper() != "PASS":
                from .finishing_director import FinishingActionPlan

                best_final_score = float(final_eval.get("overall_score_0_10") or 0.0)
                best_final_eval = dict(final_eval)
                tried_finish_actions: list[str] = []
                post_mix_applied: dict[str, Any] | None = None
                post_summary_applied = ""

                def _backup_or_restore_final(uri: str, *, restore: bool = False) -> None:
                    if not uri.startswith("gs://"):
                        return
                    try:
                        from google.cloud import storage

                        bkt_n, blob_p = uri[5:].split("/", 1)
                        bkt = storage.Client(project=PROJECT_ID).bucket(bkt_n)
                        bak_p = blob_p.replace("_hook.mp4", "_hook_best_backup.mp4")
                        if bak_p == blob_p:
                            bak_p = f"{blob_p}.bak"
                        if restore:
                            bak_b = bkt.blob(bak_p)
                            if bak_b.exists():
                                bkt.copy_blob(bak_b, bkt, blob_p)
                        else:
                            cur_b = bkt.blob(blob_p)
                            if cur_b.exists():
                                bkt.copy_blob(cur_b, bkt, bak_p)
                    except Exception:
                        pass

                _backup_or_restore_final(final_uri, restore=False)

                for fin_pass in range(1, cfg.max_finishing_passes + 1):
                    _check_cancel()
                    cur_ep_spec = be.load_episode_spec(episode_json)
                    f_plan_raw = yield from run_with_live_logs(
                        "final_eval",
                        lambda ces=cur_ep_spec, fe=best_final_eval, fp=fin_pass, ta=list(tried_finish_actions): finisher_callable(
                            ep_spec=ces,
                            final_eval=fe,
                            shot_summaries=shot_summaries,
                            music_summary=music_summary,
                            pass_number=fp,
                            already_tried_actions=ta,
                        ),
                    )
                    f_plan = f_plan_raw if isinstance(f_plan_raw, FinishingActionPlan) else FinishingActionPlan(**f_plan_raw)
                    if f_plan.action == "accept_for_gate":
                        yield ev(
                            "final_eval",
                            "done",
                            f"Finishing Director accepted cut ({best_final_score:.1f}/10): {f_plan.rationale}",
                            agent="Finishing Director",
                            score=best_final_score,
                            progress_pct=99,
                        )
                        break

                    tried_finish_actions.append(f_plan.action)
                    yield ev(
                        "final_eval",
                        "running",
                        f"Finishing Director Pass {fin_pass}/{cfg.max_finishing_passes} [{f_plan.action}]: {f_plan.rationale}",
                        agent="Finishing Director",
                        finishing_action=f_plan.action,
                        progress_pct=97,
                    )

                    candidate_post_mix: dict[str, Any] | None = None
                    candidate_post_summary = ""
                    try:
                        if f_plan.action == "post_process_mix":
                            from .post_processor import run_post_process

                            pp_note = f_plan.post_process_note or "duck music under spoken dialogue and balance ambient levels"
                            pp_out = yield from run_with_live_logs(
                                "assemble_and_hook",
                                lambda n=pp_note: run_post_process(
                                    episode_json,
                                    episode_id=canon_ep_key,
                                    human_note=n,
                                    log_callback=log_q.put,
                                ),
                            )
                            if pp_out.get("final_uri"):
                                final_uri = str(pp_out["final_uri"])
                            candidate_post_mix = pp_out.get("post_mix")
                            candidate_post_summary = str(pp_out.get("summary") or "")

                        elif f_plan.action == "redo_music":
                            m_note = f_plan.music_note or "sparser, quieter score that leaves clear room for spoken dialogue"
                            be.patch_music_options(
                                episode_json,
                                {
                                    f"Finish_{fin_pass}_a": m_note,
                                    f"Finish_{fin_pass}_b": f"{m_note} Delicate minimal acoustic texture.",
                                },
                            )
                            p_uris = yield from run_with_live_logs("music", lambda: be.generate_music_options(episode_json))
                            if p_uris:
                                m_res = yield from run_with_live_logs(
                                    "music",
                                    lambda u=p_uris, mn=m_note: eval_music_fn(
                                        episode_json=episode_json,
                                        preview_gcs_uris=u,
                                        episode_id=ep_id,
                                        human_note=mn,
                                        persist_gcp=cfg.persist_gcp,
                                    ),
                                )
                                w_key = str(m_res.get("winner_option_key") or "")
                                w_vol = float(m_res.get("recommended_volume") or 0.24)
                                if w_key:
                                    be.select_music(episode_json, w_key, music_volume=w_vol)
                                    music_summary.update({"winner_option_key": w_key, "recommended_volume": w_vol, "score_0_10": float(m_res.get("overall_score_0_10") or 0.0)})
                                    final_uri = yield from run_with_live_logs(
                                        "assemble_and_hook",
                                        lambda: be.assemble_and_hook(episode_json, viewer_runs=cfg.viewer_runs),
                                    )

                        elif f_plan.action == "repair_single_shot" and f_plan.culprit_shot:
                            csn = int(f_plan.culprit_shot)
                            prev_shot_sum = next((s for s in shot_summaries if int(s.get("shot_number", 0)) == csn), {})
                            src_u = str(prev_shot_sum.get("winning_uri") or "")
                            new_takes: list[str] = []
                            if f_plan.shot_repair_mode == "vedit" and src_u and hasattr(be, "vedit_take") and f_plan.shot_instruction:
                                try:
                                    repaired_u = yield from run_with_live_logs(
                                        f"shot_{csn}",
                                        lambda s=csn, u=src_u, ins=f_plan.shot_instruction: be.vedit_take(episode_json, s, u, ins),  # type: ignore[attr-defined]
                                    )
                                    new_takes = [repaired_u]
                                except Exception:
                                    new_takes = []
                            if not new_takes:
                                cs_dict = be.load_episode_spec(episode_json)["shots"][csn - 1]
                                patch = rewrite_shot_fn(shot_number=csn, current_shot=cs_dict, eval_result=best_final_eval, human_note=f_plan.shot_instruction, attempt=fin_pass)
                                be.patch_shot_prompt(episode_json, csn, revised_prompt=patch.revised_prompt, revised_audio=patch.revised_audio, mute=patch.mute, rules_applied=patch.rules_applied)
                                new_takes = yield from run_with_live_logs(f"shot_{csn}", lambda s=csn: _call_render_takes(s, isolated=True))
                            if new_takes:
                                ff_u, lf_u = _shot_frames_for(be.load_episode_spec(episode_json), csn)
                                s_eval = yield from run_with_live_logs(
                                    f"shot_{csn}",
                                    lambda s=csn, u=new_takes, ff=ff_u, lf=lf_u: eval_takes_fn(
                                        episode_json=episode_json, shot_number=s, take_gcs_uris=u,
                                        first_frame_uri=ff or None, last_frame_uri=lf or None,
                                        episode_id=ep_id, persist_gcp=cfg.persist_gcp,
                                    ),
                                )
                                win_u, win_sc = _best_candidate_from_eval(s_eval, new_takes)
                                if win_u:
                                    be.select_take(episode_json, csn, win_u)
                                    yield from run_with_live_logs("stitch_nomusic", lambda: be.stitch_nomusic(episode_json))
                                    final_uri = yield from run_with_live_logs(
                                        "assemble_and_hook",
                                        lambda: be.assemble_and_hook(episode_json, viewer_runs=cfg.viewer_runs),
                                    )
                    except ProductionCancelled:
                        raise
                    except Exception as fin_exc:
                        log_q.put(f"[Finishing Director] Pass {fin_pass} ({f_plan.action}) error: {fin_exc}")
                        continue

                    new_eval = yield from run_with_live_logs(
                        "final_eval",
                        lambda: eval_episode_fn(
                            episode_json=episode_json,
                            video_gcs_uri=final_uri,
                            viewer_runs=cfg.viewer_runs,
                            episode_id=ep_id,
                            persist_gcp=cfg.persist_gcp,
                        ),
                    )
                    new_score = float(new_eval.get("overall_score_0_10") or 0.0)
                    new_verdict = str(new_eval.get("verdict") or "").upper()
                    if new_verdict == "PASS" or new_score >= best_final_score:
                        best_final_score = new_score
                        best_final_eval = dict(new_eval)
                        final_eval = best_final_eval
                        if candidate_post_mix:
                            post_mix_applied = candidate_post_mix
                            post_summary_applied = candidate_post_summary
                        _backup_or_restore_final(final_uri, restore=False)
                        yield ev(
                            "final_eval",
                            "done" if new_verdict == "PASS" else "warn",
                            f"Finishing Pass {fin_pass} improved episode to {new_score:.1f}/10 ({new_verdict})!",
                            agent="Finishing Director",
                            verdict=new_verdict,
                            score=new_score,
                            cache_bust=True,
                            progress_pct=99,
                        )
                        if new_verdict == "PASS":
                            break
                    else:
                        _backup_or_restore_final(final_uri, restore=True)
                        final_eval = best_final_eval
                        yield ev(
                            "final_eval",
                            "warn",
                            f"Finishing Pass {fin_pass} scored {new_score:.1f}/10 vs prior {best_final_score:.1f}/10 — kept higher-scoring cut.",
                            agent="Finishing Director",
                            verdict=best_final_eval.get("verdict"),
                            score=best_final_score,
                            progress_pct=99,
                        )
    finally:
        stitch_lock.release()

    # 6. Hand off to FINAL_GATE for Human Approval
    if cfg.persist_gcp:
        try:
            upsert_state_fn(
                episode_id=ep_id,
                season_code=season_code,
                ep_number=ep_number,
                slug=slug or stem,
                title=ep_title,
                state="FINAL_GATE",
                final_gcs_uri=final_uri,
                music_pick=str(music_summary.get("winner_option_key") or ""),
                music_volume=music_summary.get("recommended_volume"),
            )
        except Exception:  # noqa: BLE001
            pass

    yield ev(
        "final_gate",
        "done",
        "Episode ready at FINAL_GATE for your approval.",
        final_uri=final_uri,
        flagged_shots=flagged_shots,
    )

    yield {
        "type": "result",
        "status": "FINAL_GATE",
        "episode_id": ep_id,
        "episode_json": episode_json,
        "title": ep_title,
        "final_uri": final_uri,
        "shots": shot_summaries,
        "flagged_shots": flagged_shots,
        "music": music_summary,
        "final_eval": final_eval,
        "post_mix": locals().get("post_mix_applied"),
        "post_summary": locals().get("post_summary_applied") or "",
        "elapsed_s": round(time.monotonic() - t0, 1),
    }


def run_episode_production(
    episode_json: str,
    *,
    episode_id: str | None = None,
    season_code: str = "",
    ep_number: int = 1,
    slug: str = "",
    title: str = "",
    takes_per_attempt: int = 3,
    max_retries_per_shot: int = MAX_RETRY_CAP,
    escalation_policy: Literal["best_take", "hard_stop"] = "best_take",
    mode: Literal["cloud", "local"] = "cloud",
) -> dict[str, Any]:
    """Synchronous ADK/CLI wrapper running the full autonomous loop until FINAL_GATE."""
    cfg = ProductionConfig(
        takes_per_attempt=takes_per_attempt,
        max_retries_per_shot=max_retries_per_shot,
        escalation_policy=escalation_policy,
        mode=mode,
    )
    final_result: dict[str, Any] = {}
    for event in stream_episode_production(
        episode_json,
        episode_id=episode_id,
        season_code=season_code,
        ep_number=ep_number,
        slug=slug,
        title=title,
        config=cfg,
    ):
        if event.get("type") == "result":
            final_result = event
    return final_result
