"""Closed-Loop Human Editorial Taste Memory (Phase 6).

Captures structured preference signals whenever the Human Director:
- Overrides a shot take (`take_override`)
- Applies a `Post-Process Final` mix/grade note (`post_process_note`)
- Issues a `Redo Shot` / `Redo Music` note (`redo_note`)
- Edits YouTube title/description copy (`youtube_copy_edit`)

Distills concise reusable "House Taste Rules" into BigQuery (`taste_preferences`) and
a fast GCS summary (`memory/taste_rules.json` with 60s in-memory TTL cache) injected
automatically into `video_eval`, `shot_repair_agent`, `finishing_director`, `post_processor`,
and `ideation.py`.
"""
from __future__ import annotations

import datetime
import json
import re
import threading
import time
import uuid
from typing import Any

from google.cloud import bigquery, storage

from .config import BQ_DATASET, DIRECTOR_MODEL, GCS_BUCKET, PROJECT_ID

TASTE_CACHE_BLOB = "memory/taste_rules.json"
_MEM_LOCK = threading.Lock()
_CACHED_RULES: list[dict[str, Any]] | None = None
_CACHED_AT: float = 0.0


def _season_from_episode(episode_id: str) -> str:
    m = re.match(r"^(s\d+)", str(episode_id or "").strip().lower())
    return m.group(1) if m else "s6"


def _distill_rule(signal_type: str, director_note: str, chosen_uri: str, displaced_uri: str) -> str:
    note = (director_note or "").strip()
    if not note and signal_type == "take_override":
        return f"Human preferred {chosen_uri.split('/')[-1]} over {displaced_uri.split('/')[-1]}."
    if not note:
        return ""
    if len(note) <= 110:
        return note
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
        resp = client.models.generate_content(
            model=DIRECTOR_MODEL,
            contents=[
                f"Distill ONE concise reusable editorial taste rule (max 22 words) from this Human Director feedback "
                f"({signal_type}): {note!r}\nReply ONLY JSON: {{\"rule\": \"...\"}}"
            ],
            config=types.GenerateContentConfig(temperature=0.1, response_mime_type="application/json"),
        )
        r = str(json.loads(resp.text or "{}").get("rule") or "").strip()
        if r:
            return r
    except Exception:
        pass
    return note[:140]


def record_taste_preference(
    *,
    episode_id: str,
    signal_type: str,
    shot_number: int | None = None,
    chosen_uri: str = "",
    displaced_uri: str = "",
    director_note: str = "",
    metadata: dict[str, Any] | None = None,
    background: bool = True,
) -> dict[str, Any]:
    """Persist a human editorial signal to BigQuery `taste_preferences` and update `memory/taste_rules.json`."""
    pref_id = f"pref_{uuid.uuid4().hex[:12]}"
    sid = _season_from_episode(episode_id)

    def _work() -> None:
        global _CACHED_RULES, _CACHED_AT
        distilled = _distill_rule(signal_type, director_note, chosen_uri, displaced_uri)
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        row = {
            "pref_id": pref_id,
            "season_id": sid,
            "episode_id": episode_id,
            "shot_number": shot_number,
            "signal_type": signal_type,
            "chosen_uri": chosen_uri or None,
            "displaced_uri": displaced_uri or None,
            "director_note": director_note or None,
            "distilled_rule": distilled or None,
            "metadata_json": json.dumps(metadata or {}, ensure_ascii=False),
            "created_at": now_iso,
        }
        try:
            bigquery.Client(project=PROJECT_ID).insert_rows_json(
                f"{PROJECT_ID}.{BQ_DATASET}.taste_preferences",
                [row],
            )
        except Exception:
            pass

        if distilled:
            try:
                bkt = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET)
                blob = bkt.blob(TASTE_CACHE_BLOB)
                existing: list[dict[str, Any]] = []
                if blob.exists():
                    existing = json.loads(blob.download_as_text(encoding="utf-8")).get("rules") or []
                # Deduplicate identical distilled rules and keep newest 12
                filtered = [r for r in existing if str(r.get("rule") or "").lower() != distilled.lower()]
                updated = [
                    {
                        "pref_id": pref_id,
                        "season_id": sid,
                        "episode_id": episode_id,
                        "signal_type": signal_type,
                        "rule": distilled,
                        "created_at": now_iso,
                    },
                    *filtered[:11],
                ]
                blob.upload_from_string(
                    json.dumps({"updated_at": now_iso, "rules": updated}, indent=2, ensure_ascii=False),
                    content_type="application/json",
                )
                with _MEM_LOCK:
                    _CACHED_RULES = updated
                    _CACHED_AT = time.monotonic()
            except Exception:
                pass

    if background:
        threading.Thread(target=_work, daemon=True).start()
    else:
        _work()
    return {"pref_id": pref_id, "episode_id": episode_id, "signal_type": signal_type}


def list_taste_rules(limit: int = 8) -> list[dict[str, Any]]:
    global _CACHED_RULES, _CACHED_AT
    now_m = time.monotonic()
    with _MEM_LOCK:
        if _CACHED_RULES is not None and (now_m - _CACHED_AT) < 60.0:
            return list(_CACHED_RULES[:limit])

    rules: list[dict[str, Any]] = []
    try:
        blob = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(TASTE_CACHE_BLOB)
        if blob.exists():
            rules = json.loads(blob.download_as_text(encoding="utf-8")).get("rules") or []
    except Exception:
        rules = []

    with _MEM_LOCK:
        _CACHED_RULES = rules
        _CACHED_AT = now_m
    return list(rules[:limit])


def load_taste_prompt_notes(season_code: str = "", limit: int = 6) -> str:
    """Return concise bullet lines of learned Human Director taste rules (cached in-memory for 60s)."""
    rules = list_taste_rules(limit=limit)
    if not rules:
        return ""
    bullets = [
        f"- [{r.get('signal_type', 'taste')}] {r.get('rule')}"
        for r in rules
        if r.get("rule") and r.get("signal_type") != "take_override"
    ]
    if not bullets:
        bullets = [f"- {r.get('rule')}" for r in rules[:3] if r.get("rule")]
    return "\n".join(bullets[:limit])
