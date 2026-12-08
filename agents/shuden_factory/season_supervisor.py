"""Durable Background Season Queue Supervisor (Phase 5).

Runs multi-episode autonomous queues (e.g. Season 6 Eps 4–10 overnight) in a detached
background worker pool independent of browser HTTP connections, with:
- Bounded episode concurrency (`max_parallel_episodes = 2` default) to prevent Vertex 429 quota thrash
- Stage-level checkpoint persistence in BigQuery (`production_tasks`) + GCS (`production_runs/season_queue_state.json`)
- Automatic checkpoint resume (`resume_checkpoints=True`) skipping already-promoted shots
- Live event streaming through `production_hub` so `#prod-live-picker` displays every active worker
"""
from __future__ import annotations

import concurrent.futures
import datetime
import json
import pathlib
import re
import threading
import time
import uuid
from typing import Any

from google.cloud import bigquery, storage

from .config import BQ_DATASET, GCS_BUCKET, PROJECT_ID
from .production_loop import ProductionConfig, stream_episode_production

QUEUE_STATE_BLOB = "production_runs/season_queue_state.json"


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class SeasonQueueSupervisor:
    """Detached multi-episode autonomous queue manager with GCS & BigQuery checkpoints."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._batch_id: str = ""
        self._season_id: str = ""
        self._status: str = "IDLE"
        self._max_parallel: int = 2
        self._mode: str = "local"
        self._resume_checkpoints: bool = True
        self._tasks: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []
        self._cancel_events: dict[str, threading.Event] = {}
        self._global_cancel = threading.Event()
        self._supervisor_thread: threading.Thread | None = None

    def _persist_state_async(self) -> None:
        with self._lock:
            snapshot = {
                "batch_id": self._batch_id,
                "season_id": self._season_id,
                "status": self._status,
                "max_parallel_episodes": self._max_parallel,
                "mode": self._mode,
                "resume_checkpoints": self._resume_checkpoints,
                "updated_at": _utc_now(),
                "tasks": [dict(self._tasks[k]) for k in self._order if k in self._tasks],
            }

        def _upload() -> None:
            try:
                storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(QUEUE_STATE_BLOB).upload_from_string(
                    json.dumps(snapshot, indent=2, ensure_ascii=False),
                    content_type="application/json",
                )
            except Exception:
                pass

        threading.Thread(target=_upload, daemon=True).start()

    def _upsert_bq_task(self, task: dict[str, Any]) -> None:
        def _write() -> None:
            try:
                bq = bigquery.Client(project=PROJECT_ID)
                tbl = f"`{PROJECT_ID}.{BQ_DATASET}.production_tasks`"
                sql = f"""
                MERGE {tbl} T
                USING (SELECT @task_id AS task_id) S
                ON T.task_id = S.task_id
                WHEN MATCHED THEN UPDATE SET
                  status = @status,
                  current_stage = @stage,
                  progress_pct = @pct,
                  run_id = @run_id,
                  error_message = @err,
                  heartbeat_at = CURRENT_TIMESTAMP(),
                  updated_at = CURRENT_TIMESTAMP()
                WHEN NOT MATCHED THEN INSERT (
                  task_id, batch_id, season_id, episode_id, episode_json, title,
                  status, current_stage, progress_pct, worker_mode, run_id, error_message, heartbeat_at
                ) VALUES (
                  @task_id, @batch_id, @season_id, @episode_id, @episode_json, @title,
                  @status, @stage, @pct, @mode, @run_id, @err, CURRENT_TIMESTAMP()
                )
                """
                bq.query(
                    sql,
                    job_config=bigquery.QueryJobConfig(
                        query_parameters=[
                            bigquery.ScalarQueryParameter("task_id", "STRING", str(task.get("task_id") or "")),
                            bigquery.ScalarQueryParameter("batch_id", "STRING", str(task.get("batch_id") or "")),
                            bigquery.ScalarQueryParameter("season_id", "STRING", str(task.get("season_id") or "")),
                            bigquery.ScalarQueryParameter("episode_id", "STRING", str(task.get("episode_id") or "")),
                            bigquery.ScalarQueryParameter("episode_json", "STRING", str(task.get("episode_json") or "")),
                            bigquery.ScalarQueryParameter("title", "STRING", str(task.get("title") or "")),
                            bigquery.ScalarQueryParameter("status", "STRING", str(task.get("status") or "QUEUED")),
                            bigquery.ScalarQueryParameter("stage", "STRING", str(task.get("current_stage") or "")),
                            bigquery.ScalarQueryParameter("pct", "INT64", int(task.get("progress_pct") or 0)),
                            bigquery.ScalarQueryParameter("mode", "STRING", str(task.get("worker_mode") or "")),
                            bigquery.ScalarQueryParameter("run_id", "STRING", str(task.get("run_id") or "")),
                            bigquery.ScalarQueryParameter("err", "STRING", str(task.get("error_message") or "")),
                        ]
                    ),
                ).result()
            except Exception:
                pass

        threading.Thread(target=_write, daemon=True).start()

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            if self._order:
                tasks = [dict(self._tasks[k]) for k in self._order if k in self._tasks]
                active_cnt = sum(1 for t in tasks if t.get("status") in {"QUEUED", "RUNNING"})
                return {
                    "active": active_cnt > 0 and self._status == "RUNNING",
                    "batch_id": self._batch_id,
                    "season_id": self._season_id,
                    "status": self._status,
                    "max_parallel_episodes": self._max_parallel,
                    "mode": self._mode,
                    "resume_checkpoints": self._resume_checkpoints,
                    "tasks": tasks,
                }
        # Hydrate last saved queue state from GCS if process started fresh
        try:
            blob = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(QUEUE_STATE_BLOB)
            if blob.exists():
                saved = json.loads(blob.download_as_text(encoding="utf-8"))
                saved.setdefault("active", False)
                return saved
        except Exception:
            pass
        return {"active": False, "batch_id": "", "season_id": "", "status": "IDLE", "tasks": []}

    def start_queue(
        self,
        *,
        episodes: list[dict[str, Any]],
        max_parallel_episodes: int = 2,
        mode: str = "local",
        takes_per_attempt: int = 2,
        max_retries_per_shot: int = 3,
        parallel_shots: bool = True,
        resume_checkpoints: bool = True,
        broadcast_hub: Any = None,
    ) -> dict[str, Any]:
        if not episodes:
            raise ValueError("No episodes provided for autonomous queue.")

        with self._lock:
            if self._supervisor_thread and self._supervisor_thread.is_alive() and self._status == "RUNNING":
                raise RuntimeError("An autonomous season queue is already running. Stop it first or wait for completion.")

            self._global_cancel = threading.Event()
            self._batch_id = f"batch_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:5]}"
            first_ep = str(episodes[0].get("episode_id") or "")
            m_sid = re.match(r"^(s\d+)", first_ep.lower())
            self._season_id = m_sid.group(1) if m_sid else "s6"
            self._status = "RUNNING"
            self._max_parallel = max(1, min(4, int(max_parallel_episodes)))
            self._mode = mode
            self._resume_checkpoints = bool(resume_checkpoints)
            self._tasks.clear()
            self._order.clear()
            self._cancel_events.clear()

            for item in episodes:
                ep_id = str(item.get("episode_id") or "").strip().lower()
                if not ep_id:
                    continue
                ep_json = str(item.get("episode_json") or f"bigquery:{ep_id}")
                title = str(item.get("title") or ep_id)
                m_num = re.search(r"e(\d+)", ep_id)
                ep_num = int(m_num.group(1)) if m_num else 1
                task_id = f"{self._batch_id}_{ep_id}"
                task_rec = {
                    "task_id": task_id,
                    "batch_id": self._batch_id,
                    "season_id": self._season_id,
                    "episode_id": ep_id,
                    "ep_number": ep_num,
                    "episode_json": ep_json,
                    "title": title,
                    "status": "QUEUED",
                    "current_stage": "queued",
                    "detail": "Waiting for worker slot…",
                    "progress_pct": 0,
                    "worker_mode": mode,
                    "run_id": "",
                    "final_uri": "",
                    "error_message": "",
                    "updated_at": _utc_now(),
                }
                self._tasks[ep_id] = task_rec
                self._order.append(ep_id)
                self._cancel_events[ep_id] = threading.Event()
                self._upsert_bq_task(task_rec)

        self._persist_state_async()

        def _run_batch() -> None:
                def _run_single(ep_key: str) -> None:
                    with self._lock:
                        task = self._tasks.get(ep_key)
                        c_ev = self._cancel_events.get(ep_key)
                    if not task or (c_ev and c_ev.is_set()) or self._global_cancel.is_set():
                        with self._lock:
                            if task:
                                task["status"] = "CANCELLED"
                                task["detail"] = "Cancelled before start."
                        return

                    ep_json = task["episode_json"]
                    title = task["title"]
                    run_id = ""
                    if broadcast_hub is not None:
                        run_id = broadcast_hub.start_run(
                            episode_id=ep_key,
                            episode_json=ep_json,
                            title=title,
                            mode=mode,
                            append_to_existing=False,
                        )
                    with self._lock:
                        task["status"] = "RUNNING"
                        task["current_stage"] = "init"
                        task["run_id"] = run_id
                        task["detail"] = "Autonomous worker starting…"
                        task["updated_at"] = _utc_now()
                    self._upsert_bq_task(task)
                    self._persist_state_async()

                    cfg = ProductionConfig(
                        takes_per_attempt=takes_per_attempt,
                        max_retries_per_shot=max_retries_per_shot,
                        mode="local" if mode == "local" else "cloud",
                        parallel_shots=parallel_shots,
                        resume_checkpoints=resume_checkpoints,
                    )
                    final_status = "DONE"
                    last_persist_t = 0.0
                    try:
                        for event in stream_episode_production(
                            ep_json,
                            episode_id=ep_key,
                            season_code=self._season_id.upper(),
                            ep_number=int(task.get("ep_number") or 1),
                            slug=pathlib.Path(ep_json.split(":", 1)[-1]).stem,
                            title=title,
                            config=cfg,
                            cancel_event=c_ev,
                        ):
                            if broadcast_hub is not None:
                                broadcast_hub.publish(event, episode_key=ep_key)
                            if event.get("type") == "production_event":
                                with self._lock:
                                    task["current_stage"] = str(event.get("stage") or task["current_stage"])
                                    task["detail"] = str(event.get("detail") or task["detail"])
                                    if event.get("progress_pct") is not None:
                                        task["progress_pct"] = max(int(task["progress_pct"]), int(event["progress_pct"]))
                                    task["updated_at"] = _utc_now()
                                now_m = time.monotonic()
                                if now_m - last_persist_t >= 10.0:
                                    last_persist_t = now_m
                                    self._persist_state_async()
                                    self._upsert_bq_task(task)
                            elif event.get("type") == "result":
                                final_status = str(event.get("status") or "FINAL_GATE")
                                with self._lock:
                                    task["status"] = final_status
                                    task["current_stage"] = "final_gate" if final_status == "FINAL_GATE" else final_status.lower()
                                    task["progress_pct"] = 100 if final_status == "FINAL_GATE" else task["progress_pct"]
                                    task["final_uri"] = str(event.get("final_uri") or "")
                                    task["detail"] = f"Completed → {final_status}"
                                    task["updated_at"] = _utc_now()
                    except Exception as exc:  # noqa: BLE001
                        final_status = "ERROR"
                        with self._lock:
                            task["status"] = "ERROR"
                            task["error_message"] = str(exc)[:400]
                            task["detail"] = f"Failed: {str(exc)[:140]}"
                            task["updated_at"] = _utc_now()
                        if broadcast_hub is not None:
                            broadcast_hub.publish(
                                {
                                    "type": "production_event",
                                    "stage": "error",
                                    "status": "error",
                                    "detail": f"Queue worker error on {ep_key}: {exc}",
                                    "episode_id": ep_key,
                                },
                                episode_key=ep_key,
                            )
                    finally:
                        if broadcast_hub is not None:
                            broadcast_hub.finish_run(final_status, episode_key=ep_key)
                        self._upsert_bq_task(task)
                        self._persist_state_async()

                try:
                    with concurrent.futures.ThreadPoolExecutor(max_workers=self._max_parallel) as pool:
                        futs = [pool.submit(_run_single, k) for k in list(self._order)]
                        for f in concurrent.futures.as_completed(futs):
                            try:
                                f.result()
                            except Exception:
                                pass
                finally:
                    with self._lock:
                        self._status = "CANCELLED" if self._global_cancel.is_set() else "COMPLETED"
                    self._persist_state_async()

        t_sup = threading.Thread(target=_run_batch, daemon=True, name="season-queue-supervisor")
        with self._lock:
            self._supervisor_thread = t_sup
        t_sup.start()

        return self.get_status()

    def stop_queue(self, episode_id: str = "") -> dict[str, Any]:
        target = str(episode_id or "").strip().lower()
        with self._lock:
            if target:
                ev = self._cancel_events.get(target)
                if ev:
                    ev.set()
                t = self._tasks.get(target)
                if t and t.get("status") == "QUEUED":
                    t["status"] = "CANCELLED"
                    t["detail"] = "Removed from queue."
            else:
                self._global_cancel.set()
                for ev in self._cancel_events.values():
                    ev.set()
                for t in self._tasks.values():
                    if t.get("status") == "QUEUED":
                        t["status"] = "CANCELLED"
                        t["detail"] = "Queue stopped by user."
        self._persist_state_async()
        return self.get_status()


season_queue_supervisor = SeasonQueueSupervisor()
