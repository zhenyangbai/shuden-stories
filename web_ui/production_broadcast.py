"""Read-only live broadcast & GCS replay persistence for the Autonomous Production Loop.

Allows public visitors to watch an active production loop live over SSE (`GET /api/production/live`)
or replay recent completed runs (`GET /api/production/runs`) without being able to trigger anything.
"""
from __future__ import annotations

import datetime
import json
import queue
import threading
import uuid
from typing import Any, Iterator

from google.cloud import storage

from services import GCS_BUCKET, PROJECT_ID


class ProductionBroadcastHub:
    """In-memory pub/sub hub for live production SSE + GCS archive for replay."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active_run: dict[str, Any] | None = None
        self._last_completed: dict[str, Any] | None = None
        self._subscribers: set[queue.Queue[dict[str, Any] | None]] = set()

    def start_run(self, *, episode_id: str, episode_json: str, title: str, mode: str) -> str:
        run_id = f"prod_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        with self._lock:
            self._active_run = {
                "run_id": run_id,
                "episode_id": episode_id,
                "episode_json": episode_json,
                "title": title or episode_id,
                "mode": mode,
                "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "status": "RUNNING",
                "events": [],
            }
        return run_id

    def publish(self, event: dict[str, Any]) -> None:
        with self._lock:
            if self._active_run is not None:
                # Keep full production_event & result records, cap noisy raw log lines
                if event.get("type") != "heartbeat":
                    if event.get("type") != "production_log" or len(self._active_run["events"]) < 400:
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

    def finish_run(self, status: str = "DONE") -> None:
        run_copy: dict[str, Any] | None = None
        with self._lock:
            if self._active_run is not None:
                self._active_run["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                if self._active_run.get("status") == "RUNNING":
                    self._active_run["status"] = status
                run_copy = dict(self._active_run)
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

    def _persist_to_gcs(self, run_data: dict[str, Any]) -> None:
        try:
            client = storage.Client(project=PROJECT_ID)
            bucket = client.bucket(GCS_BUCKET)
            payload = json.dumps(run_data, ensure_ascii=False)
            bucket.blob(f"production_runs/{run_data['run_id']}.json").upload_from_string(
                payload, content_type="application/json"
            )
            bucket.blob("production_runs/latest.json").upload_from_string(
                payload, content_type="application/json"
            )
        except Exception:  # noqa: BLE001
            pass

    def get_latest_run(self) -> dict[str, Any] | None:
        with self._lock:
            if self._active_run is not None:
                return dict(self._active_run)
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

    def list_recent_runs(self, limit: int = 10) -> dict[str, Any]:
        with self._lock:
            active = dict(self._active_run) if self._active_run else None
        latest = self.get_latest_run()
        recent: list[dict[str, Any]] = []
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
            )[:limit]
            for b in blobs:
                try:
                    d = json.loads(b.download_as_text(encoding="utf-8"))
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
                except Exception:  # noqa: BLE001
                    continue
        except Exception:  # noqa: BLE001
            pass
        return {"active": bool(active), "latest_run": latest, "recent_runs": recent}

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

    def subscribe_live(self) -> Iterator[dict[str, Any]]:
        """Yield catch-up events from the active run and then stream live updates until completion."""
        q: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=256)
        with self._lock:
            if self._active_run is None:
                return
            catchup = list(self._active_run["events"])
            self._subscribers.add(q)
        try:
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
