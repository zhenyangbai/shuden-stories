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
import time
import uuid
from typing import Any, Iterator

from google.cloud import bigquery, storage

from services import BQ_DATASET, GCP_REGION, GCS_BUCKET, PROJECT_ID


class ProductionBroadcastHub:
    """In-memory pub/sub hub for live production SSE + GCS archive for replay."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active_runs: dict[str, dict[str, Any]] = {}
        self._completed_by_episode: dict[str, dict[str, Any]] = {}
        self._last_completed: dict[str, Any] | None = None
        self._last_checkpoint_ts: dict[str, float] = {}
        self._gcs_slot_locks: dict[str, threading.Lock] = {}

    def _get_gcs_slot_lock(self, slot_key: str) -> threading.Lock:
        key = slot_key or "_default"
        with self._lock:
            lk = self._gcs_slot_locks.get(key)
            if lk is None:
                lk = threading.Lock()
                self._gcs_slot_locks[key] = lk
            return lk

    @property
    def _active_run(self) -> dict[str, Any] | None:
        """Backwards-compatible view returning the newest active episode run (or None)."""
        if not self._active_runs:
            return None
        last_slot = next(reversed(self._active_runs.values()))
        return last_slot["run"]

    def _find_latest_run_for_episode(self, episode_id: str, episode_json: str) -> dict[str, Any] | None:
        """Find the most recent archived run matching this episode (in-memory or GCS)."""
        want_key = self._canonical_episode_key({"episode_id": episode_id, "episode_json": episode_json})
        target_ids = {x for x in (episode_id, pathlib.Path(episode_json).stem) if x}
        with self._lock:
            if want_key and want_key in self._completed_by_episode:
                return dict(self._completed_by_episode[want_key])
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
        ep_key = (
            self._canonical_episode_key({"episode_id": episode_id, "episode_json": episode_json, "title": title})
            or str(episode_id or pathlib.Path(episode_json).stem or "default").strip().lower()
        )
        director_ev: dict[str, Any] | None = None
        if action_label:
            detail = f"{action_label}: {human_note}" if human_note else action_label
            director_ev = {
                "type": "production_event",
                "stage": "final_gate",
                "status": "running",
                "agent": "Human Director",
                "detail": detail,
                "episode_id": episode_id or ep_key,
                "episode_key": ep_key,
                "elapsed_s": 0.0,
            }

        # 1. Join an already-active run on THIS SAME episode (e.g. parallel Redo Shot 1 + Redo Shot 4 on s6e02)
        if append_to_existing:
            joined_run_id = ""
            subs_to_notify: list[queue.Queue[dict[str, Any] | None]] = []
            with self._lock:
                slot = self._active_runs.get(ep_key)
                if slot is not None:
                    slot["workers"] += 1
                    if director_ev:
                        slot["run"]["events"].append(director_ev)
                        subs_to_notify = list(slot["subscribers"])
                    joined_run_id = str(slot["run"]["run_id"])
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
                slot = self._active_runs.get(ep_key)
                if slot is not None:
                    slot["workers"] += 1
                    if director_ev:
                        slot["run"]["events"].append(director_ev)
                        subs_to_notify = list(slot["subscribers"])
                    run_id = str(slot["run"]["run_id"])
                else:
                    self._active_runs[ep_key] = {
                        "ep_key": ep_key,
                        "workers": 1,
                        "prior_result": dict(prior_result) if isinstance(prior_result, dict) else None,
                        "subscribers": set(),
                        "run": {
                            **existing,
                            "episode_id": existing.get("episode_id") or episode_id or ep_key,
                            "episode_key": ep_key,
                            "episode_json": existing.get("episode_json") or episode_json,
                            "title": existing.get("title") or title or episode_id,
                            "mode": mode,
                            "status": "RUNNING",
                            "events": prior_events,
                        },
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
            existing_subs = self._active_runs[ep_key]["subscribers"] if ep_key in self._active_runs else set()
            self._active_runs[ep_key] = {
                "ep_key": ep_key,
                "workers": 1,
                "prior_result": None,
                "subscribers": existing_subs,
                "run": {
                    "run_id": run_id,
                    "episode_id": episode_id or ep_key,
                    "episode_key": ep_key,
                    "episode_json": episode_json,
                    "title": title or episode_id,
                    "mode": mode,
                    "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "status": "RUNNING",
                    "events": initial_events,
                },
            }
        return run_id

    @staticmethod
    def _merge_incremental_result(event: dict[str, Any], prior: dict[str, Any] | None = None) -> dict[str, Any]:
        """When appending a Redo Shot / Redo Music / Use Take run, preserve unchanged shots & music from prior result."""
        if not prior or event.get("type") != "result":
            return event
        merged = dict(event)

        prior_shots = {int(s["shot_number"]): s for s in (prior.get("shots") or []) if s.get("shot_number")}
        new_shots = {int(s["shot_number"]): s for s in (event.get("shots") or []) if s.get("shot_number")}
        if prior_shots or new_shots:
            combined = {**prior_shots, **new_shots}
            merged["shots"] = [combined[k] for k in sorted(combined)]
            merged["flagged_shots"] = [
                k for k in sorted(combined) if combined[k].get("flagged_warning")
            ]

        if not merged.get("music") and prior.get("music"):
            merged["music"] = prior["music"]

        return merged

    def _resolve_slot_key_unlocked(self, episode_key: str = "", event: dict[str, Any] | None = None) -> str:
        if episode_key:
            norm = self._canonical_episode_key({"episode_id": episode_key}) or episode_key.strip().lower()
            if norm in self._active_runs:
                return norm
        if event:
            ev_key = str(event.get("episode_key") or "").strip().lower() or self._canonical_episode_key(event)
            if ev_key and ev_key in self._active_runs:
                return ev_key
        if len(self._active_runs) == 1:
            return next(iter(self._active_runs))
        return ""

    def publish(self, event: dict[str, Any], *, episode_key: str = "") -> dict[str, Any]:
        subs: list[queue.Queue[dict[str, Any] | None]] = []
        with self._lock:
            slot_key = self._resolve_slot_key_unlocked(episode_key, event)
            slot = self._active_runs.get(slot_key) if slot_key else None
            if slot is not None:
                active_run = slot["run"]
                event = {
                    **event,
                    "episode_key": slot_key,
                    "episode_id": event.get("episode_id") or active_run.get("episode_id"),
                }
                active_res = active_run.get("result")
                base_prior = active_res if isinstance(active_res, dict) else slot.get("prior_result")

                if event.get("type") == "redo_shot_done" and base_prior:
                    updated_prior = self._merge_incremental_result(
                        {**base_prior, "type": "result", "shots": event.get("shots") or []},
                        base_prior,
                    )
                    slot["prior_result"] = updated_prior
                    active_run["result"] = updated_prior

                if event.get("type") == "result" and base_prior:
                    event = self._merge_incremental_result(event, base_prior)
                    slot["prior_result"] = event

                if event.get("type") not in ("heartbeat", "redo_shot_done"):
                    if event.get("type") != "production_log" or len(active_run["events"]) < 500:
                        active_run["events"].append(event)
                if event.get("type") == "result":
                    active_run["status"] = str(event.get("status") or "DONE")
                    active_run["result"] = event
                subs = list(slot["subscribers"])
        for q in subs:
            try:
                q.put_nowait(event)
            except queue.Full:
                pass
        # Phase 5: Incremental background GCS checkpointing & active heartbeat (throttled to <=1 write/12s or stage milestone)
        now_m = time.monotonic()
        is_milestone = event.get("type") == "production_event" and event.get("status") in {"done", "warn", "error"}
        if slot_key and (is_milestone or now_m - self._last_checkpoint_ts.get(slot_key, 0.0) >= 12.0):
            self._last_checkpoint_ts[slot_key] = now_m
            self._checkpoint_active_slot_async(slot_key)
        return event

    def _checkpoint_active_slot_async(self, slot_key: str) -> None:
        with self._lock:
            slot = self._active_runs.get(slot_key)
            if not slot:
                return
            r = slot["run"]
            evs = list(r.get("events") or [])
            last_prod_ev = next((e for e in reversed(evs) if e.get("type") == "production_event"), {})
            run_snap = {**r, "events": evs}
            hb_snap = {
                "run_id": r.get("run_id"),
                "episode_id": r.get("episode_id"),
                "episode_key": slot_key,
                "episode_json": r.get("episode_json"),
                "title": r.get("title"),
                "mode": r.get("mode"),
                "started_at": r.get("started_at"),
                "heartbeat_epoch": time.time(),
                "worker_count": int(slot.get("workers") or 1),
                "event_count": len(evs),
                "latest_detail": str(last_prod_ev.get("detail") or ""),
            }

        def _write_gcs() -> None:
            slot_lk = self._get_gcs_slot_lock(slot_key)
            with slot_lk:
                # Never let an in-flight checkpoint overwrite a run that has already finished or been replaced
                with self._lock:
                    cur_slot = self._active_runs.get(slot_key)
                    if not cur_slot:
                        return
                    cur_run = cur_slot["run"]
                    if cur_run.get("run_id") != run_snap.get("run_id") or cur_run.get("status") != "RUNNING":
                        return
                try:
                    bucket = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
                    bucket.blob(f"production_runs/active/{slot_key}.json").upload_from_string(
                        json.dumps(hb_snap, ensure_ascii=False),
                        content_type="application/json",
                    )
                    run_id = str(run_snap.get("run_id") or "")
                    if run_id:
                        bucket.blob(f"production_runs/{run_id}.json").upload_from_string(
                            json.dumps(run_snap, ensure_ascii=False),
                            content_type="application/json",
                        )
                except Exception:
                    pass

        threading.Thread(target=_write_gcs, daemon=True).start()

    def finish_run(self, status: str = "DONE", *, episode_key: str = "") -> None:
        run_copy: dict[str, Any] | None = None
        subs: list[queue.Queue[dict[str, Any] | None]] = []
        with self._lock:
            slot_key = self._resolve_slot_key_unlocked(episode_key)
            slot = self._active_runs.get(slot_key) if slot_key else None
            if slot is not None:
                active_run = slot["run"]
                slot["workers"] = max(0, int(slot["workers"]) - 1)
                if slot["workers"] > 0:
                    run_copy = {**active_run, "events": list(active_run.get("events") or [])}
                else:
                    active_run["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                    if active_run.get("status") == "RUNNING":
                        active_run["status"] = status
                    run_copy = {**active_run, "events": list(active_run.get("events") or [])}
                    self._completed_by_episode[slot_key] = run_copy
                    self._last_completed = run_copy
                    subs = list(slot["subscribers"])
                    self._active_runs.pop(slot_key, None)
        for q in subs:
            try:
                q.put_nowait(None)
            except queue.Full:
                pass
        if run_copy:
            self._last_checkpoint_ts.pop(slot_key, None)
            slot_lk = self._get_gcs_slot_lock(slot_key)
            with slot_lk:
                if slot_key and not self._active_runs.get(slot_key):
                    try:
                        b = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(f"production_runs/active/{slot_key}.json")
                        if b.exists():
                            b.delete()
                    except Exception:
                        pass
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
            if self._active_runs:
                last_slot = next(reversed(self._active_runs.values()))
                return dict(last_slot["run"])
        return self.get_latest_completed_run()

    def list_recent_runs(self, limit: int = 30) -> dict[str, Any]:
        active_runs: list[dict[str, Any]] = []
        with self._lock:
            for ep_key, slot in self._active_runs.items():
                r = slot["run"]
                evs = r.get("events") or []
                last_prod_ev = next((e for e in reversed(evs) if e.get("type") == "production_event"), {})
                active_runs.append(
                    {
                        "run_id": r.get("run_id"),
                        "episode_id": r.get("episode_id"),
                        "episode_key": ep_key,
                        "episode_json": r.get("episode_json"),
                        "title": r.get("title"),
                        "mode": r.get("mode"),
                        "started_at": r.get("started_at"),
                        "worker_count": int(slot.get("workers") or 1),
                        "event_count": len(evs),
                        "latest_detail": str(last_prod_ev.get("detail") or ""),
                    }
                )
        seen_active_keys = {str(a.get("episode_key") or "") for a in active_runs}
        recent: list[dict[str, Any]] = []
        failed_statuses = {"ERROR", "CANCELLED", "CANCELED", "FAILED"}
        seen_completed_episodes: set[str] = set()
        try:
            client = storage.Client(project=PROJECT_ID)
            bucket = client.bucket(GCS_BUCKET)
            # Merge cross-instance / post-restart active heartbeats fresh within 180s
            now_epoch = time.time()
            for hb_blob in bucket.list_blobs(prefix="production_runs/active/"):
                if not hb_blob.name.endswith(".json"):
                    continue
                try:
                    hb = json.loads(hb_blob.download_as_text(encoding="utf-8"))
                    ek = str(hb.get("episode_key") or "").strip().lower()
                    hb_ts = float(hb.get("heartbeat_epoch") or 0.0)
                    if ek and ek not in seen_active_keys and (now_epoch - hb_ts) <= 180.0:
                        seen_active_keys.add(ek)
                        active_runs.append({k: v for k, v in hb.items() if k != "heartbeat_epoch"})
                except Exception:  # noqa: BLE001
                    continue

            blobs = sorted(
                (
                    b
                    for b in bucket.list_blobs(prefix="production_runs/prod_")
                    if b.name.endswith(".json")
                ),
                key=lambda b: b.name,
                reverse=True,
            )[: max(limit * 3, 60)]
            for b in blobs:
                try:
                    d = json.loads(b.download_as_text(encoding="utf-8"))
                    st = str(d.get("status") or "DONE").upper()
                    ep_key = self._canonical_episode_key(d)
                    if st == "RUNNING":
                        if ep_key in seen_active_keys:
                            continue
                        # Self-heal runs whose final_gate milestone checkpoint raced ahead of finish_run
                        evs_list = d.get("events") or []
                        has_final_gate_done = any(
                            e.get("type") == "production_event" and e.get("stage") == "final_gate" and e.get("status") == "done"
                            for e in reversed(evs_list[-6:])
                        )
                        if has_final_gate_done:
                            st = "FINAL_GATE"
                            d["status"] = "FINAL_GATE"
                        else:
                            continue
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
        active_summary = active_runs[0] if active_runs else None
        latest = self.get_latest_completed_run()
        return {
            "active": bool(active_runs),
            "active_run": active_summary,
            "active_runs": active_runs,
            "latest_run": latest,
            "recent_runs": recent,
        }

    def get_run_by_id(self, run_id: str) -> dict[str, Any] | None:
        if not run_id or "/" in run_id or ".." in run_id:
            return None
        with self._lock:
            for slot in self._active_runs.values():
                if slot["run"].get("run_id") == run_id:
                    return dict(slot["run"])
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

    def _subscribe_gcs_remote_run(self, episode_id: str | None = None) -> Iterator[dict[str, Any]]:
        """Tail a cross-instance active run from GCS checkpoints when not hosted in this process's RAM."""
        try:
            bucket = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
            now_epoch = time.time()
            want = (
                (self._canonical_episode_key({"episode_id": episode_id}) or episode_id.strip().lower())
                if episode_id
                else ""
            )
            chosen_hb: dict[str, Any] | None = None
            for hb_blob in bucket.list_blobs(prefix="production_runs/active/"):
                if not hb_blob.name.endswith(".json"):
                    continue
                try:
                    hb = json.loads(hb_blob.download_as_text(encoding="utf-8"))
                except Exception:
                    continue
                hb_ts = float(hb.get("heartbeat_epoch") or 0.0)
                if (now_epoch - hb_ts) > 180.0:
                    continue
                ek = str(hb.get("episode_key") or "").strip().lower()
                if want:
                    if ek == want or str(hb.get("run_id") or "") == episode_id or str(hb.get("episode_id") or "").lower() == episode_id.lower():
                        chosen_hb = hb
                        break
                elif chosen_hb is None or hb_ts > float(chosen_hb.get("heartbeat_epoch") or 0.0):
                    chosen_hb = hb

            if not chosen_hb:
                return
            run_id = str(chosen_hb.get("run_id") or "").strip()
            slot_key = str(chosen_hb.get("episode_key") or "").strip().lower()
            ep_id = str(chosen_hb.get("episode_id") or slot_key)
            if not run_id:
                return

            yield {
                "type": "run_meta",
                "run_id": run_id,
                "episode_id": ep_id,
                "episode_key": slot_key,
                "episode_json": chosen_hb.get("episode_json"),
                "title": chosen_hb.get("title") or ep_id,
                "mode": chosen_hb.get("mode"),
            }

            sent_count = 0
            yielded_result = False
            last_hb_emit = time.monotonic()
            run_blob = bucket.blob(f"production_runs/{run_id}.json")
            hb_blob_ref = bucket.blob(f"production_runs/active/{slot_key}.json")

            while True:
                run_data: dict[str, Any] = {}
                try:
                    if run_blob.exists():
                        run_data = json.loads(run_blob.download_as_text(encoding="utf-8"))
                except Exception:
                    run_data = {}

                evs = run_data.get("events") or []
                if len(evs) > sent_count:
                    for ev in evs[sent_count:]:
                        if ev.get("type") == "result":
                            yielded_result = True
                        yield ev
                    sent_count = len(evs)
                    last_hb_emit = time.monotonic()

                status = str(run_data.get("status") or "RUNNING").upper()
                if status != "RUNNING":
                    res_obj = run_data.get("result")
                    if isinstance(res_obj, dict) and not yielded_result:
                        yield res_obj
                    yield {"type": "run_closed", "episode_key": slot_key, "episode_id": ep_id}
                    break

                # Check if active heartbeat was removed or expired
                still_alive = True
                try:
                    if not hb_blob_ref.exists():
                        still_alive = False
                    else:
                        cur_hb = json.loads(hb_blob_ref.download_as_text(encoding="utf-8"))
                        if (time.time() - float(cur_hb.get("heartbeat_epoch") or 0.0)) > 180.0:
                            still_alive = False
                except Exception:
                    pass

                if not still_alive:
                    # Re-read final run snapshot once in case finish_run just landed
                    try:
                        if run_blob.exists():
                            final_data = json.loads(run_blob.download_as_text(encoding="utf-8"))
                            final_evs = final_data.get("events") or []
                            for ev in final_evs[sent_count:]:
                                if ev.get("type") == "result":
                                    yielded_result = True
                                yield ev
                            res_obj = final_data.get("result")
                            if isinstance(res_obj, dict) and not yielded_result:
                                yield res_obj
                    except Exception:
                        pass
                    yield {"type": "run_closed", "episode_key": slot_key, "episode_id": ep_id}
                    break

                if time.monotonic() - last_hb_emit >= 12.0:
                    yield {"type": "heartbeat", "episode_key": slot_key}
                    last_hb_emit = time.monotonic()
                time.sleep(3.0)
        except GeneratorExit:
            return
        except Exception:
            return

    def subscribe_live(self, episode_id: str | None = None) -> Iterator[dict[str, Any]]:
        """Yield run metadata + catch-up events from the requested active episode run, then stream live updates."""
        q: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=256)
        slot_key = ""
        with self._lock:
            if self._active_runs:
                if episode_id:
                    want = self._canonical_episode_key({"episode_id": episode_id}) or episode_id.strip().lower()
                    if want in self._active_runs:
                        slot_key = want
                    else:
                        for k, sl in self._active_runs.items():
                            if str(sl["run"].get("run_id") or "") == episode_id or str(sl["run"].get("episode_id") or "").lower() == episode_id.lower():
                                slot_key = k
                                break
                else:
                    slot_key = next(reversed(self._active_runs))
            if slot_key:
                slot = self._active_runs[slot_key]
                active_run = slot["run"]
                meta_ev = {
                    "type": "run_meta",
                    "run_id": active_run.get("run_id"),
                    "episode_id": active_run.get("episode_id"),
                    "episode_key": slot_key,
                    "episode_json": active_run.get("episode_json"),
                    "title": active_run.get("title") or active_run.get("episode_id"),
                    "mode": active_run.get("mode"),
                }
                catchup = list(active_run["events"])
                slot["subscribers"].add(q)
        if not slot_key:
            yield from self._subscribe_gcs_remote_run(episode_id=episode_id)
            return
        try:
            yield meta_ev
            for ev in catchup:
                yield ev
            while True:
                try:
                    item = q.get(timeout=15.0)
                except queue.Empty:
                    yield {"type": "heartbeat", "episode_key": slot_key}
                    continue
                if item is None:
                    yield {"type": "run_closed", "episode_key": slot_key, "episode_id": active_run.get("episode_id")}
                    break
                yield item
        finally:
            with self._lock:
                sl = self._active_runs.get(slot_key)
                if sl is not None:
                    sl["subscribers"].discard(q)


production_hub = ProductionBroadcastHub()
