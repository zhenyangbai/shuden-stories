"""Season Continuity Bible & Cross-Episode Memory Agent (Phase 4).

Maintains a living `continuity_bible.json` per season in GCS (`seasons/<sid>/continuity_bible.json`)
bootstrapped from BigQuery (`seasons`, `characters`, and locked `episodes`), and automatically
updates it whenever a new episode is approved & locked at `FINAL_GATE`.

Injects cross-episode visual, wardrobe, character-scale, and emotional-arc rules into:
- Art Director Keyframe Critic (`keyframe_critic.py`)
- Shot Repair & Director Rewriter (`shot_repair_agent.py` / `director_rewriter.py`)
- Showrunner (`ideation.py`)
"""
from __future__ import annotations

import datetime
import json
import re
from typing import Any

from google.cloud import bigquery, storage

from .config import BQ_DATASET, DIRECTOR_MODEL, GCS_BUCKET, PROJECT_ID


def _norm_season_id(season_code: str) -> str:
    s = str(season_code or "").strip().lower()
    m = re.match(r"^(s\d+)", s)
    if m:
        return m.group(1)
    if s.isdigit():
        return f"s{s}"
    return s or "s6"


def _bible_blob_path(season_id: str) -> str:
    return f"seasons/{_norm_season_id(season_id)}/continuity_bible.json"


def bootstrap_season_continuity_bible(season_code: str) -> dict[str, Any]:
    """Build or refresh a season's Continuity Bible from BigQuery seasons, characters, and locked episodes."""
    sid = _norm_season_id(season_code)
    bible: dict[str, Any] = {
        "season_id": sid,
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "title": "",
        "theme": "",
        "cast_invariants": [],
        "visual_rules": [
            "Kodak Portra 400 live-action 35mm cinema aesthetic with natural skin tones and soft film grain.",
            "Locked-off camera framing across each 8s shot with zero jump cuts or zoom shifts.",
            "Non-speaking characters keep mouths naturally closed; speaking characters articulate Japanese lines cleanly.",
        ],
        "location_anchors": {},
        "locked_episodes": [],
    }
    try:
        bq = bigquery.Client(project=PROJECT_ID)
        # 1. Season row
        s_rows = list(
            bq.query(
                f"SELECT * FROM `{PROJECT_ID}.{BQ_DATASET}.seasons` WHERE LOWER(season_id) = @sid LIMIT 1",
                job_config=bigquery.QueryJobConfig(query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", sid)]),
            ).result()
        )
        if s_rows:
            sr = dict(s_rows[0])
            bible["title"] = str(sr.get("title") or "")
            bible["theme"] = str(sr.get("arc_summary") or sr.get("subtitle") or "")

        # 2. Cast portraits & invariants
        c_rows = list(
            bq.query(
                f"""
                SELECT name, visual_description, voice_profile, portrait_gcs_uri
                FROM `{PROJECT_ID}.{BQ_DATASET}.characters`
                WHERE @sid IN UNNEST(season_codes) OR @sid_up IN UNNEST(season_codes)
                ORDER BY name ASC
                """,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("sid", "STRING", sid),
                        bigquery.ScalarQueryParameter("sid_up", "STRING", sid.upper()),
                    ]
                ),
            ).result()
        )
        for cr in c_rows:
            bible["cast_invariants"].append(
                {
                    "name": str(cr.name or ""),
                    "visual_description": str(cr.visual_description or ""),
                    "voice_profile": str(cr.voice_profile or ""),
                    "portrait_gcs_uri": str(cr.portrait_gcs_uri or ""),
                }
            )

        # 3. Approved / locked episodes in chronological order
        ep_rows = list(
            bq.query(
                f"""
                SELECT episode_id, episode_number, title, hook_text, status,
                       first_frame_gcs_uri, final_gcs_uri, music_prompt, location
                FROM `{PROJECT_ID}.{BQ_DATASET}.episodes`
                WHERE LOWER(season_id) = @sid
                ORDER BY episode_number ASC
                """,
                job_config=bigquery.QueryJobConfig(query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", sid)]),
            ).result()
        )
        for er in ep_rows:
            er_d = dict(er)
            st = str(er_d.get("status") or "").lower()
            ep_id = str(er_d.get("episode_id") or "")
            ff_uri = str(er_d.get("first_frame_gcs_uri") or f"gs://{GCS_BUCKET}/refs/refs_{ep_id}/opening.png")
            loc = str(er_d.get("location") or "").strip()
            if loc and ff_uri and loc not in bible["location_anchors"]:
                bible["location_anchors"][loc] = ff_uri
            if st in {"final", "locked", "shipped"}:
                bible["locked_episodes"].append(
                    {
                        "episode_id": ep_id,
                        "episode_number": int(er_d.get("episode_number") or 0),
                        "title": str(er_d.get("title") or ""),
                        "location": loc,
                        "hook_text": str(er_d.get("hook_text") or ""),
                        "opening_frame_uri": ff_uri,
                        "final_gcs_uri": str(er_d.get("final_gcs_uri") or ""),
                    }
                )
    except Exception:
        pass

    try:
        storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(_bible_blob_path(sid)).upload_from_string(
            json.dumps(bible, indent=2, ensure_ascii=False),
            content_type="application/json",
        )
    except Exception:
        pass
    return bible


def load_season_continuity_bible(season_code: str) -> dict[str, Any]:
    """Load `seasons/<sid>/continuity_bible.json` from GCS, bootstrapping from BigQuery if absent."""
    sid = _norm_season_id(season_code)
    try:
        blob = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(_bible_blob_path(sid))
        if blob.exists():
            return json.loads(blob.download_as_text(encoding="utf-8"))
    except Exception:
        pass
    return bootstrap_season_continuity_bible(sid)


def load_season_continuity_prompt(season_code: str) -> str:
    """Format a compact, high-signal continuity prompt snippet for downstream agents."""
    if not season_code:
        return ""
    bible = load_season_continuity_bible(season_code)
    lines: list[str] = []
    if bible.get("title"):
        lines.append(f"Season: {bible['season_id'].upper()} — {bible['title']}")
    for ci in bible.get("cast_invariants") or []:
        if ci.get("name") and ci.get("visual_description"):
            lines.append(f"- Cast Lock ({ci['name']}): {ci['visual_description'][:220]}")
    for rule in (bible.get("visual_rules") or [])[:4]:
        lines.append(f"- House Rule: {rule}")
    locked = bible.get("locked_episodes") or []
    if locked:
        prev_titles = ", ".join(f"{e['episode_id']} ({e['title']})" for e in locked[-4:])
        lines.append(f"- Previously Locked Episodes in Arc: {prev_titles}")
    return "\n".join(lines)


def record_locked_episode_continuity(episode_id: str, director_note: str = "") -> dict[str, Any]:
    """Refresh the Season Continuity Bible when an episode is approved & locked at FINAL_GATE."""
    m = re.match(r"^(s\d+)", str(episode_id or "").strip().lower())
    sid = m.group(1) if m else "s6"
    bible = bootstrap_season_continuity_bible(sid)
    if director_note.strip():
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
            resp = client.models.generate_content(
                model=DIRECTOR_MODEL,
                contents=[
                    f"Extract at most ONE reusable season-wide visual or acting continuity rule from this Director approval note "
                    f"for {episode_id} (or return empty string if episode-specific): {director_note!r}\n"
                    'Reply ONLY JSON: {"reusable_rule": "..."}'
                ],
                config=types.GenerateContentConfig(temperature=0.1, response_mime_type="application/json"),
            )
            rule = str(json.loads(resp.text or "{}").get("reusable_rule") or "").strip()
            if rule and rule not in bible["visual_rules"]:
                bible["visual_rules"].append(rule)
                storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(_bible_blob_path(sid)).upload_from_string(
                    json.dumps(bible, indent=2, ensure_ascii=False),
                    content_type="application/json",
                )
        except Exception:
            pass
    return bible
