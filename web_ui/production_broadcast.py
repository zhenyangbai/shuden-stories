"""Read-only live broadcast & GCS replay persistence for the Autonomous Production Loop.

Allows public visitors to watch an active production loop live over SSE (`GET /api/production/live`)
or replay recent completed runs (`GET /api/production/runs`) without being able to trigger anything.
"""
from __future__ import annotations

import datetime
import json
import pathlib
import queue
import re
import threading
import uuid
from typing import Any, Iterator

from google.cloud import bigquery, storage

from services import BQ_DATASET, GCP_REGION, GCS_BUCKET, PROJECT_ID


class ProductionBroadcastHub:
    """In-memory pub/sub hub for live production SSE + GCS archive for replay."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active_run: dict[str, Any] | None = None
        self._active_workers: int = 0
        self._prior_result: dict[str, Any] | None = None
        self._last_completed: dict[str, Any] | None = None
        self._subscribers: set[queue.Queue[dict[str, Any] | None]] = set()

    def _find_latest_run_for_episode(self, episode_id: str, episode_json: str) -> dict[str, Any] | None:
        """Find the most recent archived run matching this episode (in-memory or GCS)."""
        want_key = self._canonical_episode_key({"episode_id": episode_id, "episode_json": episode_json})
        target_ids = {x for x in (episode_id, pathlib.Path(episode_json).stem) if x}
        with self._lock:
            lc = dict(self._last_completed) if self._last_completed else None
        if lc:
            lc_key = self._canonical_episode_key(lc)
            lc_ids = {lc.get("episode_id"), pathlib.Path(str(lc.get("episode_json") or "")).stem}
            if (want_key and lc_key == want_key) or (target_ids & lc_ids):
                return lc
        try:
            client = storage.Client(project=PROJECT_ID)
            blobs = sorted(
                (
                    b
                    for b in client.bucket(GCS_BUCKET).list_blobs(prefix="production_runs/prod_")
                    if b.name.endswith(".json")
                ),
                key=lambda b: b.name,
                reverse=True,
            )[:25]
            for b in blobs:
                try:
                    d = json.loads(b.download_as_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    continue
                d_key = self._canonical_episode_key(d)
                d_ids = {d.get("episode_id"), pathlib.Path(str(d.get("episode_json") or "")).stem}
                if (want_key and d_key == want_key) or (target_ids & d_ids):
                    return d
        except Exception:  # noqa: BLE001
            pass
        return None

    def start_run(
        self,
        *,
        episode_id: str,
        episode_json: str,
        title: str,
        mode: str,
        append_to_existing: bool = False,
        action_label: str = "",
        human_note: str = "",
    ) -> str:
        want_key = self._canonical_episode_key({"episode_id": episode_id, "episode_json": episode_json, "title": title})
        director_ev: dict[str, Any] | None = None
        if action_label:
            detail = f"{action_label}: {human_note}" if human_note else action_label
            director_ev = {
                "type": "production_event",
                "stage": "final_gate",
                "status": "running",
                "agent": "Human Director",
                "detail": detail,
                "elapsed_s": 0.0,
            }

        # 1. Join an already-active run on the same episode (e.g. parallel Redo Shot 1 + Redo Shot 4)
        if append_to_existing:
            joined_run_id = ""
            subs_to_notify: list[queue.Queue[dict[str, Any] | None]] = []
            with self._lock:
                if self._active_run is not None and want_key and self._canonical_episode_key(self._active_run) == want_key:
                    self._active_workers += 1
                    if director_ev:
                        self._active_run["events"].append(director_ev)
                        subs_to_notify = list(self._subscribers)
                    joined_run_id = str(self._active_run["run_id"])
            if joined_run_id:
                if director_ev:
                    for q in subs_to_notify:
                        try:
                            q.put_nowait(director_ev)
                        except queue.Full:
                            pass
                return joined_run_id

        existing = (
            self._find_latest_run_for_episode(episode_id, episode_json)
            if append_to_existing
            else None
        )
        if existing:
            run_id = str(existing["run_id"])
            prior_events = [e for e in (existing.get("events") or []) if e.get("type") != "result"]
            prior_result = existing.get("result")
            if director_ev:
                prior_events.append(director_ev)
            subs_to_notify = []
            with self._lock:
                # Re-check in case a sibling parallel redo just created _active_run while we read GCS
                if self._active_run is not None and want_key and self._canonical_episode_key(self._active_run) == want_key:
                    self._active_workers += 1
                    if director_ev:
                        self._active_run["events"].append(director_ev)
                        subs_to_notify = list(self._subscribers)
                    run_id = str(self._active_run["run_id"])
                else:
                    self._prior_result = dict(prior_result) if isinstance(prior_result, dict) else None
                    self._active_workers = 1
                    self._active_run = {
                        **existing,
                        "episode_id": existing.get("episode_id") or episode_id,
                        "episode_json": existing.get("episode_json") or episode_json,
                        "title": existing.get("title") or title or episode_id,
                        "mode": mode,
                        "status": "RUNNING",
                        "events": prior_events,
                    }
            if subs_to_notify and director_ev:
                for q in subs_to_notify:
                    try:
                        q.put_nowait(director_ev)
                    except queue.Full:
                        pass
            return run_id

        run_id = f"prod_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        initial_events = [director_ev] if (append_to_existing and director_ev) else []
        with self._lock:
            self._prior_result = None
            self._active_workers = 1
            self._active_run = {
                "run_id": run_id,
                "episode_id": episode_id,
                "episode_json": episode_json,
                "title": title or episode_id,
                "mode": mode,
                "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "status": "RUNNING",
                "events": initial_events,
            }
        return run_id

    def _merge_incremental_result(self, event: dict[str, Any], base_prior: dict[str, Any] | None = None) -> dict[str, Any]:
        """When appending a Redo Shot / Redo Music run, preserve unchanged shots & music from the prior result."""
        prior = base_prior or self._prior_result
        if not prior or event.get("type") != "result":
            return event
        merged = dict(event)

        # Merge shot summaries by shot_number (new redone shot overwrites old shot; other shots stay intact)
        prior_shots = {int(s["shot_number"]): s for s in (prior.get("shots") or []) if s.get("shot_number")}
        new_shots = {int(s["shot_number"]): s for s in (event.get("shots") or []) if s.get("shot_number")}
        if prior_shots or new_shots:
            combined = {**prior_shots, **new_shots}
            merged["shots"] = [combined[k] for k in sorted(combined)]
            merged["flagged_shots"] = [
                k for k in sorted(combined) if combined[k].get("flagged_warning")
            ]

        # Preserve prior music summary when Redo Shot skipped music
        if not merged.get("music") and prior.get("music"):
            merged["music"] = prior["music"]

        return merged

    def publish(self, event: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            active_res = (self._active_run.get("result") if self._active_run else None)
            base_prior = active_res if isinstance(active_res, dict) else self._prior_result

            # If a parallel shot redo promoted its take early while waiting for sibling redos, merge its shot summary now
            if event.get("type") == "redo_shot_done" and base_prior:
                updated_prior = self._merge_incremental_result({**base_prior, "type": "result", "shots": event.get("shots") or []}, base_prior)
                self._prior_result = updated_prior
                if self._active_run is not None:
                    self._active_run["result"] = updated_prior

            if event.get("type") == "result" and base_prior:
                event = self._merge_incremental_result(event, base_prior)
                self._prior_result = event
            if self._active_run is not None:
                # Keep full production_event & result records, cap noisy raw log lines
                if event.get("type") not in ("heartbeat", "redo_shot_done"):
                    if event.get("type") != "production_log" or len(self._active_run["events"]) < 500:
                        self._active_run["events"].append(event)
                if event.get("type") == "result":
                    self._active_run["status"] = str(event.get("status") or "DONE")
                    self._active_run["result"] = event
            subs = list(self._subscribers)
        for q in subs:
            try:
                q.put_nowait(event)
            except queue.Full:
                pass
        return event

    def finish_run(self, status: str = "DONE") -> None:
        run_copy: dict[str, Any] | None = None
        subs: list[queue.Queue[dict[str, Any] | None]] = []
        with self._lock:
            if self._active_run is not None:
                self._active_workers = max(0, self._active_workers - 1)
                if self._active_workers > 0:
                    # Another parallel shot redo is still running on this episode — persist snapshot, keep stream open
                    run_copy = {**self._active_run, "events": list(self._active_run.get("events") or [])}
                else:
                    self._active_run["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                    if self._active_run.get("status") == "RUNNING":
                        self._active_run["status"] = status
                    run_copy = {**self._active_run, "events": list(self._active_run.get("events") or [])}
                    self._last_completed = run_copy
                    self._active_run = None
                    subs = list(self._subscribers)
        for q in subs:
            try:
                q.put_nowait(None)
            except queue.Full:
                pass
        if run_copy:
            self._persist_to_gcs(run_copy)

    @staticmethod
    def _canonical_episode_key(run_data: dict[str, Any]) -> str:
        """Normalize episode identifiers (e.g. 's6e01' and 'lasttrain_s6e01_dingding' -> 's6e01')."""
        for raw in (run_data.get("episode_id"), run_data.get("episode_json"), run_data.get("title")):
            s = str(raw or "").strip().lower()
            if not s:
                continue
            m = re.search(r"(s\d+[a-z]?e\d+)", s)
            if m:
                return m.group(1)
        ep_id = str(run_data.get("episode_id") or "").strip().lower()
        if ep_id:
            return ep_id
        ep_json = str(run_data.get("episode_json") or "").strip()
        return pathlib.Path(ep_json.split(":", 1)[-1]).stem.lower() if ep_json else ""

    def _persist_to_gcs(self, run_data: dict[str, Any]) -> None:
        failed_statuses = {"ERROR", "CANCELLED", "CANCELED", "FAILED"}
        try:
            client = storage.Client(project=PROJECT_ID)
            bucket = client.bucket(GCS_BUCKET)
            payload = json.dumps(run_data, ensure_ascii=False)
            run_id = str(run_data["run_id"])
            bucket.blob(f"production_runs/{run_id}.json").upload_from_string(
                payload, content_type="application/json"
            )
            bucket.blob("production_runs/latest.json").upload_from_string(
                payload, content_type="application/json"
            )

            # Supersede older completed runs for the same episode so only the latest completed run remains
            cur_status = str(run_data.get("status") or "DONE").upper()
            ep_key = self._canonical_episode_key(run_data)
            if ep_key and cur_status not in failed_statuses:
                for blob in bucket.list_blobs(prefix="production_runs/prod_"):
                    if not blob.name.endswith(".json") or blob.name == f"production_runs/{run_id}.json":
                        continue
                    try:
                        other = json.loads(blob.download_as_text(encoding="utf-8"))
                    except Exception:  # noqa: BLE001
                        continue
                    other_status = str(other.get("status") or "DONE").upper()
                    if other_status in failed_statuses:
                        continue
                    if self._canonical_episode_key(other) == ep_key:
                        try:
                            blob.delete()
                        except Exception:  # noqa: BLE001
                            pass
        except Exception:  # noqa: BLE001
            pass

    def get_latest_completed_run(self) -> dict[str, Any] | None:
        with self._lock:
            if self._last_completed is not None:
                return dict(self._last_completed)
        try:
            client = storage.Client(project=PROJECT_ID)
            blob = client.bucket(GCS_BUCKET).blob("production_runs/latest.json")
            if blob.exists():
                return json.loads(blob.download_as_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
        return None

    def get_latest_run(self) -> dict[str, Any] | None:
        with self._lock:
            if self._active_run is not None:
                return dict(self._active_run)
        return self.get_latest_completed_run()

    def list_recent_runs(self, limit: int = 10) -> dict[str, Any]:
        with self._lock:
            active_raw = dict(self._active_run) if self._active_run else None
        active_summary = (
            {
                "run_id": active_raw.get("run_id"),
                "episode_id": active_raw.get("episode_id"),
                "episode_json": active_raw.get("episode_json"),
                "title": active_raw.get("title"),
                "mode": active_raw.get("mode"),
                "started_at": active_raw.get("started_at"),
                "event_count": len(active_raw.get("events") or []),
            }
            if active_raw
            else None
        )
        latest = self.get_latest_completed_run()
        recent: list[dict[str, Any]] = []
        failed_statuses = {"ERROR", "CANCELLED", "CANCELED", "FAILED"}
        seen_completed_episodes: set[str] = set()
        try:
            client = storage.Client(project=PROJECT_ID)
            blobs = sorted(
                (
                    b
                    for b in client.bucket(GCS_BUCKET).list_blobs(prefix="production_runs/prod_")
                    if b.name.endswith(".json")
                ),
                key=lambda b: b.name,
                reverse=True,
            )[: max(limit * 3, 25)]
            for b in blobs:
                try:
                    d = json.loads(b.download_as_text(encoding="utf-8"))
                    st = str(d.get("status") or "DONE").upper()
                    ep_key = self._canonical_episode_key(d)
                    if ep_key and st not in failed_statuses:
                        if ep_key in seen_completed_episodes:
                            continue
                        seen_completed_episodes.add(ep_key)
                    recent.append(
                        {
                            "run_id": d.get("run_id"),
                            "episode_id": d.get("episode_id"),
                            "title": d.get("title"),
                            "status": d.get("status"),
                            "started_at": d.get("started_at"),
                            "event_count": len(d.get("events") or []),
                        }
                    )
                    if len(recent) >= limit:
                        break
                except Exception:  # noqa: BLE001
                    continue
        except Exception:  # noqa: BLE001
            pass
        return {
            "active": bool(active_summary),
            "active_run": active_summary,
            "latest_run": latest,
            "recent_runs": recent,
        }

    def get_run_by_id(self, run_id: str) -> dict[str, Any] | None:
        if not run_id or "/" in run_id or ".." in run_id:
            return None
        with self._lock:
            if self._active_run and self._active_run.get("run_id") == run_id:
                return dict(self._active_run)
            if self._last_completed and self._last_completed.get("run_id") == run_id:
                return dict(self._last_completed)
        try:
            client = storage.Client(project=PROJECT_ID)
            blob = client.bucket(GCS_BUCKET).blob(f"production_runs/{run_id}.json")
            if blob.exists():
                return json.loads(blob.download_as_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
        return None

    def purge_failed_runs(self) -> dict[str, Any]:
        """Delete ERROR / CANCELLED / FAILED run logs from GCS and safely remove orphaned output/<stem>/ media.

        Protects any episode that has a remaining good run or is at FINAL_GATE / final / locked in BigQuery.
        """
        failed_statuses = {"ERROR", "CANCELLED", "CANCELED", "FAILED"}
        deleted_ids: list[str] = []
        failed_stems: set[str] = set()
        protected_stems: set[str] = set()
        remaining: list[tuple[str, dict[str, Any]]] = []

        client = storage.Client(project=PROJECT_ID)
        bucket = client.bucket(GCS_BUCKET)
        blobs = sorted(
            (
                b
                for b in bucket.list_blobs(prefix="production_runs/prod_")
                if b.name.endswith(".json")
            ),
            key=lambda b: b.name,
            reverse=True,
        )
        for b in blobs:
            try:
                data = json.loads(b.download_as_text(encoding="utf-8"))
                status = str(data.get("status") or "").upper()
                ep_stem = pathlib.Path(str(data.get("episode_json") or data.get("episode_id") or "")).stem
                ep_id = str(data.get("episode_id") or "")
                if status in failed_statuses:
                    b.delete()
                    deleted_ids.append(str(data.get("run_id") or b.name))
                    if ep_stem:
                        failed_stems.add(ep_stem)
                else:
                    remaining.append((b.name, data))
                    if ep_stem:
                        protected_stems.add(ep_stem)
                    if ep_id:
                        protected_stems.add(ep_id)
            except Exception:  # noqa: BLE001
                continue

        # Also protect any episode marked FINAL_GATE / final / locked / shipped in BigQuery
        try:
            bq = bigquery.Client(project=PROJECT_ID, location=GCP_REGION)
            sql = f"""
                SELECT episode_id, source_json
                FROM `{PROJECT_ID}.{BQ_DATASET}.episodes`
                WHERE LOWER(status) IN ('final_gate', 'final', 'locked', 'shipped')
            """
            for row in bq.query(sql).result():
                if row.episode_id:
                    protected_stems.add(str(row.episode_id))
                if row.source_json:
                    protected_stems.add(pathlib.Path(str(row.source_json)).stem)
        except Exception:  # noqa: BLE001
            # If BigQuery cannot be queried, skip media deletion to stay safe
            failed_stems.clear()

        # Delete orphaned GCS output/<stem>/ files only for episodes with NO protected run/status
        deleted_media_count = 0
        cleaned_episodes: list[str] = []
        for stem in sorted(failed_stems - protected_stems):
            if not stem or "/" in stem or ".." in stem:
                continue
            prefix = f"output/{stem}/"
            removed_here = 0
            for mblob in bucket.list_blobs(prefix=prefix):
                try:
                    mblob.delete()
                    removed_here += 1
                    deleted_media_count += 1
                except Exception:  # noqa: BLE001
                    continue
            if removed_here:
                cleaned_episodes.append(stem)

        # Refresh production_runs/latest.json and in-memory cache
        latest_blob = bucket.blob("production_runs/latest.json")
        newest = remaining[0][1] if remaining else None
        if newest is not None:
            latest_blob.upload_from_string(
                json.dumps(newest, ensure_ascii=False),
                content_type="application/json",
            )
        elif latest_blob.exists():
            latest_blob.delete()

        with self._lock:
            if self._last_completed and str(self._last_completed.get("status") or "").upper() in failed_statuses:
                self._last_completed = newest

        return {
            "deleted_count": len(deleted_ids),
            "deleted_run_ids": deleted_ids,
            "deleted_media_count": deleted_media_count,
            "cleaned_episodes": cleaned_episodes,
            "remaining_count": len(remaining),
        }

    def subscribe_live(self) -> Iterator[dict[str, Any]]:
        """Yield run metadata + catch-up events from the active run, then stream live updates."""
        q: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=256)
        with self._lock:
            if self._active_run is None:
                return
            meta_ev = {
                "type": "run_meta",
                "run_id": self._active_run.get("run_id"),
                "episode_id": self._active_run.get("episode_id"),
                "title": self._active_run.get("title") or self._active_run.get("episode_id"),
                "mode": self._active_run.get("mode"),
            }
            catchup = list(self._active_run["events"])
            self._subscribers.add(q)
        try:
            yield meta_ev
            for ev in catchup:
                yield ev
            while True:
                try:
                    item = q.get(timeout=15.0)
                except queue.Empty:
                    yield {"type": "heartbeat"}
                    continue
                if item is None:
                    break
                yield item
        finally:
            with self._lock:
                self._subscribers.discard(q)


production_hub = ProductionBroadcastHub()
