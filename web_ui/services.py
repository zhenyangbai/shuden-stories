"""BigQuery & GCS data access layer for the Shuden Stories Cloud Run Web UI."""
from __future__ import annotations

import datetime
import json
import mimetypes
import os
import pathlib
import re
import sys
import tempfile
import time
import urllib.parse
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Iterator

import google.auth
from google.auth.transport.requests import Request
from google.cloud import bigquery, storage

_HERE = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
for _p in (str(_HERE), str(_HERE / "agents"), str(_REPO_ROOT), str(_REPO_ROOT / "agents")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "shuden-stories")
GCP_REGION = os.environ.get("GCP_REGION", "asia-southeast1")
BQ_DATASET = os.environ.get("BQ_DATASET", "shuden_stories")
GCS_BUCKET = os.environ.get("GCS_BUCKET", "shuden-stories-media")
SIGN_TTL_MINUTES = int(os.environ.get("SIGNED_URL_TTL_MINUTES", "60"))

# Gate transition map when the human approves a creative gate
NEXT_STATE_ON_APPROVE = {
    "SCRIPT_GATE": "REFS",
    "REF_GATE": "SHOTS",
    "MUSIC_GATE": "FINALIZE",
    "FINAL_GATE": "final",
    "ESCALATED": "SHOTS",
}

PREV_STATE_ON_REVISION = {
    "SCRIPT_GATE": "DRAFT",
    "REF_GATE": "REFS",
    "MUSIC_GATE": "MUSIC",
    "FINAL_GATE": "SHOTS",
    "ESCALATED": "SHOTS",
}


def _bq() -> bigquery.Client:
    return bigquery.Client(project=PROJECT_ID, location=GCP_REGION)


def _table(name: str) -> str:
    return f"`{PROJECT_ID}.{BQ_DATASET}.{name}`"


def _serialize_row(row: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in dict(row).items():
        if isinstance(v, (datetime.datetime, datetime.date)):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out


_SIGNING_CACHE: dict[str, Any] = {"expires_at": 0.0, "sa_email": None, "token": None}


def _get_signing_identity() -> tuple[str | None, str | None]:
    """Cache IAM service account email + access token for v4 IAM signBlob."""
    now = time.monotonic()
    if now < _SIGNING_CACHE["expires_at"] and _SIGNING_CACHE["token"]:
        return _SIGNING_CACHE["sa_email"], _SIGNING_CACHE["token"]
    creds, _ = google.auth.default()
    creds.refresh(Request())
    sa_email = getattr(creds, "service_account_email", None)
    token = getattr(creds, "token", None)
    _SIGNING_CACHE["sa_email"] = sa_email
    _SIGNING_CACHE["token"] = token
    _SIGNING_CACHE["expires_at"] = now + 2400.0  # 40 min
    return sa_email, token


def _proxy_media_url(bucket_name: str, blob_name: str) -> str:
    uri = f"gs://{bucket_name}/{blob_name}"
    return f"/api/media?uri={urllib.parse.quote(uri, safe='')}"


def _sign_blob_url(blob: storage.Blob) -> str:
    """Generate a v4 signed URL, falling back to the authenticated /api/media proxy."""
    expiration = datetime.timedelta(minutes=SIGN_TTL_MINUTES)
    try:
        return blob.generate_signed_url(version="v4", expiration=expiration, method="GET")
    except Exception:
        try:
            sa_email, token = _get_signing_identity()
            if sa_email and token:
                return blob.generate_signed_url(
                    version="v4",
                    expiration=expiration,
                    method="GET",
                    service_account_email=sa_email,
                    access_token=token,
                )
        except Exception:
            pass
        return _proxy_media_url(blob.bucket.name, blob.name)


def _parse_gs_uri(uri: str) -> tuple[str, str] | None:
    if not uri or not uri.startswith("gs://"):
        return None
    rest = uri[5:]
    if "/" not in rest:
        return None
    bucket_name, blob_path = rest.split("/", 1)
    return bucket_name, blob_path


def list_episodes(state: str | None = None, season_code: str | None = None) -> list[dict[str, Any]]:
    """List episodes from BigQuery with latest viewer_review hook/overall scores."""
    client = _bq()
    clauses: list[str] = []
    params: list[bigquery.ScalarQueryParameter] = []
    if state:
        if state.upper() == "LOCKED":
            clauses.append("LOWER(e.status) IN ('final', 'locked', 'shipped')")
        else:
            clauses.append("LOWER(e.status) = LOWER(@state)")
            params.append(bigquery.ScalarQueryParameter("state", "STRING", state))
    if season_code:
        clauses.append("e.season_id = @season_code")
        params.append(bigquery.ScalarQueryParameter("season_code", "STRING", season_code))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    sql = f"""
    WITH latest_viewer AS (
      SELECT
        episode_id,
        hook_avg,
        overall_avg,
        median_swipe_s,
        ROW_NUMBER() OVER (PARTITION BY episode_id ORDER BY created_at DESC) AS rn
      FROM {_table('qa_runs')}
      WHERE review_type = 'viewer_review'
    ),
    shot_retries AS (
      SELECT episode_id, COUNTIF(UPPER(decision) = 'RETRY') AS max_retry_count
      FROM {_table('qa_runs')}
      GROUP BY episode_id
    )
    SELECT
      e.episode_id,
      e.season_id AS season_code,
      e.season_number,
      e.episode_number AS ep_number,
      e.slug,
      COALESCE(e.full_title, e.title, e.episode_id) AS title,
      e.hook_text,
      e.corner_tag,
      e.resolution,
      e.music_prompt AS music_pick,
      e.music_volume,
      e.shot_count,
      e.status AS state,
      e.source_json,
      e.refs_gcs_prefix,
      e.first_frame_gcs_uri,
      e.final_gcs_uri,
      e.srt_gcs_uri,
      e.duration_s,
      e.frames,
      e.updated_at,
      v.hook_avg,
      v.overall_avg,
      v.median_swipe_s,
      COALESCE(r.max_retry_count, 0) AS max_retry_count
    FROM {_table('episodes')} e
    LEFT JOIN latest_viewer v ON e.episode_id = v.episode_id AND v.rn = 1
    LEFT JOIN shot_retries r ON e.episode_id = r.episode_id
    {where}
    ORDER BY e.season_number DESC, e.episode_number ASC
    """
    cfg = bigquery.QueryJobConfig(query_parameters=params)
    return [_serialize_row(r) for r in client.query(sql, job_config=cfg).result()]


def list_episode_media(ep: dict[str, Any]) -> dict[str, list[dict[str, str]]]:
    """List relevant GCS preview assets for an episode and sign their URLs."""
    client = storage.Client(project=PROJECT_ID)
    media: dict[str, list[dict[str, str]]] = {
        "refs": [],
        "music_options": [],
        "qa_sheets": [],
        "takes": [],
        "finals": [],
    }
    seen_uris: set[str] = set()

    def add_blob(category: str, bucket_name: str, blob: storage.Blob) -> None:
        uri = f"gs://{bucket_name}/{blob.name}"
        if uri in seen_uris:
            return
        seen_uris.add(uri)
        media[category].append(
            {"name": blob.name.split("/")[-1], "uri": uri, "url": _sign_blob_url(blob)}
        )

    # 1. Direct URIs stored on the episode row (final_gcs_uri, first_frame_gcs_uri, refs_gcs_prefix)
    for field, category in (("final_gcs_uri", "finals"), ("first_frame_gcs_uri", "refs")):
        parsed = _parse_gs_uri(ep.get(field) or "")
        if parsed:
            bname, bpath = parsed
            blob = client.bucket(bname).blob(bpath)
            add_blob(category, bname, blob)

    refs_prefix_parsed = _parse_gs_uri(ep.get("refs_gcs_prefix") or "")
    if refs_prefix_parsed:
        bname, prefix = refs_prefix_parsed
        for blob in client.bucket(bname).list_blobs(prefix=prefix):
            if blob.name.endswith((".png", ".jpg", ".jpeg")):
                add_blob("refs", bname, blob)

    # 2. Factory output bucket conventions (music_options/, qa/, takes/, _hook.mp4)
    default_bucket = client.bucket(GCS_BUCKET)
    episode_id = ep["episode_id"]
    for blob in default_bucket.list_blobs(prefix=f"output/{episode_id}/"):
        fname = blob.name.split("/")[-1]
        if "/music_options/" in blob.name and fname.endswith((".mp3", ".wav")):
            add_blob("music_options", GCS_BUCKET, blob)
        elif "/qa/" in blob.name and fname.endswith((".jpg", ".png")):
            add_blob("qa_sheets", GCS_BUCKET, blob)
        elif "/takes/" in blob.name and fname.endswith(".mp4"):
            add_blob("takes", GCS_BUCKET, blob)
        elif fname.endswith(("_hook.mp4", "_captioned.mp4")):
            add_blob("finals", GCS_BUCKET, blob)

    return media


def get_episode_detail(episode_id: str) -> dict[str, Any] | None:
    """Return full episode detail: metadata, shots, QA history, and signed GCS previews."""
    client = _bq()
    params = [bigquery.ScalarQueryParameter("episode_id", "STRING", episode_id)]
    cfg = bigquery.QueryJobConfig(query_parameters=params)

    ep_sql = f"""
    SELECT
      e.episode_id,
      e.season_id AS season_code,
      e.season_number,
      e.episode_number AS ep_number,
      e.slug,
      COALESCE(e.full_title, e.title, e.episode_id) AS title,
      e.hook_text,
      e.corner_tag,
      e.resolution,
      e.music_prompt AS music_pick,
      e.music_volume,
      e.character_text,
      e.style_text AS synopsis,
      e.shot_count,
      e.status AS state,
      e.source_json,
      e.refs_gcs_prefix,
      e.first_frame_gcs_uri,
      e.final_gcs_uri,
      e.srt_gcs_uri,
      e.duration_s,
      e.frames,
      e.updated_at
    FROM {_table('episodes')} e
    WHERE e.episode_id = @episode_id
    """
    ep_rows = [_serialize_row(r) for r in client.query(ep_sql, job_config=cfg).result()]
    if not ep_rows:
        return None
    ep = ep_rows[0]

    shots_sql = f"""
    SELECT
      episode_id,
      shot_number,
      prompt AS action_prompt,
      speaker,
      line AS japanese_line,
      caption AS english_caption,
      audio,
      mute,
      0 AS retry_count,
      IF(mute, 'SILENT', 'DIALOGUE') AS status
    FROM {_table('shots')}
    WHERE episode_id = @episode_id
    ORDER BY shot_number ASC
    """
    shots = [_serialize_row(r) for r in client.query(shots_sql, job_config=cfg).result()]

    qa_runs = [
        _serialize_row(r)
        for r in client.query(
            f"SELECT * FROM {_table('qa_runs')} WHERE episode_id = @episode_id ORDER BY created_at DESC LIMIT 25",
            job_config=cfg,
        ).result()
    ]

    try:
        media = list_episode_media(ep)
    except Exception as exc:  # noqa: BLE001
        media = {"refs": [], "music_options": [], "qa_sheets": [], "takes": [], "finals": [], "error": str(exc)}

    return {"episode": ep, "shots": shots, "qa_runs": qa_runs, "media": media}


def apply_gate_decision(
    episode_id: str,
    action: str,
    note: str = "",
    music_pick: str = "",
    music_volume: float | None = None,
) -> dict[str, Any]:
    """Apply a human gate decision in BigQuery and log an audit row in qa_runs."""
    detail = get_episode_detail(episode_id)
    if not detail:
        raise KeyError(f"Episode not found: {episode_id}")

    current_state = detail["episode"]["state"]
    if action == "approve":
        next_state = NEXT_STATE_ON_APPROVE.get(current_state, current_state)
    elif action == "request_revision":
        next_state = PREV_STATE_ON_REVISION.get(current_state, current_state)
    elif action == "pick_music":
        next_state = "FINALIZE"
    elif action == "override_escalation":
        next_state = "SHOTS"
    else:
        raise ValueError(f"Unsupported action: {action}")

    client = _bq()
    sql = f"""
    UPDATE {_table('episodes')}
    SET
      status = @next_state,
      music_prompt = IF(@music_pick != '', @music_pick, music_prompt),
      music_volume = IF(@music_volume IS NOT NULL, @music_volume, music_volume),
      updated_at = CURRENT_TIMESTAMP()
    WHERE episode_id = @episode_id
    """
    cfg = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("episode_id", "STRING", episode_id),
            bigquery.ScalarQueryParameter("next_state", "STRING", next_state),
            bigquery.ScalarQueryParameter("music_pick", "STRING", music_pick),
            bigquery.ScalarQueryParameter("music_volume", "FLOAT64", music_volume),
        ]
    )
    client.query(sql, job_config=cfg).result()

    run_id = str(uuid.uuid4())
    row = {
        "run_id": run_id,
        "episode_id": episode_id,
        "shot_number": None,
        "take_gcs_uri": None,
        "review_type": f"human_gate:{current_state}",
        "score_out_of_10": None,
        "hook_avg": None,
        "overall_avg": None,
        "median_swipe_s": None,
        "decision": action.upper(),
        "issues_json": json.dumps({"note": note, "music_pick": music_pick, "next_state": next_state}),
    }
    client.insert_rows_json(f"{PROJECT_ID}.{BQ_DATASET}.qa_runs", [row])
    if action == "approve" and next_state in {"final", "locked", "shipped"}:
        try:
            from shuden_factory.continuity_agent import record_locked_episode_continuity

            record_locked_episode_continuity(episode_id, director_note=note)
        except Exception:
            pass
    return {"episode_id": episode_id, "previous_state": current_state, "state": next_state, "run_id": run_id}


def _sign_gs_uri(uri: str | None, gcs_client: storage.Client | None = None) -> str | None:
    if not uri:
        return None
    parsed = _parse_gs_uri(uri)
    if not parsed:
        return uri
    bucket_name, blob_path = parsed
    client = gcs_client or storage.Client(project=PROJECT_ID)
    blob = client.bucket(bucket_name).blob(blob_path)
    return _sign_blob_url(blob)


# Rich editorial metadata for shipped seasons (merged with live BigQuery seasons/characters/episodes)
SEASON_CATALOG_META: dict[str, dict[str, Any]] = {
    "s1": {
        "banner_gcs_uri": f"gs://{GCS_BUCKET}/branding/s1/season_banner_16x9.jpg",
        "theme": "Two strangers who keep missing the last train — and the quiet reason one of them misses it on purpose.",
        "introduction": (
            "Set across Tokyo's sleeping suburban platforms, late-night ramen counters, and glowing konbini aisles, "
            "The Last Train follows office worker Saki and quiet barista Ren through four seasons of missed departures, "
            "unspoken feelings, and the ghost of someone who used to wait at the station."
        ),
        "mood": "Warm amber sodium lamps · Kodak Portra 400 grain · Midnight Tokyo stillness",
        "music_vibe": "Sparse, tender solo piano at 70 BPM with soft room reverb",
        "accent": "linear-gradient(135deg, #1e293b 0%, #78350f 55%, #b45309 100%)",
        "characters": [
            {
                "character_id": "saki",
                "name": "Saki",
                "age": 28,
                "role": "Lead · Office Worker",
                "bio": "Chin-length dark-brown bob, mustard knitted scarf, warm and a little shy after long Tokyo workdays.",
                "voice_profile": "Soft, quiet, slightly hesitant",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/saki_front.png",
            },
            {
                "character_id": "ren",
                "name": "Ren",
                "age": 30,
                "role": "Lead · Barista",
                "bio": "Thin round gold-wire glasses, dark wool overcoat, calm eyes carrying a quiet memory of the platform.",
                "voice_profile": "Low, calm, warm, few words",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/ren_front.png",
            },
            {
                "character_id": "mio",
                "name": "Mio",
                "age": 30,
                "role": "Supporting · Ren's Ex",
                "bio": "Wavy chestnut hair, bold red lipstick, camel wool coat — poised, elegant, and impossible to ignore.",
                "voice_profile": "Cool, poised, slightly teasing",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/mio_front.png",
            },
        ],
    },
    "s2": {
        "banner_gcs_uri": f"gs://{GCS_BUCKET}/branding/s2/season_banner_16x9.jpg",
        "theme": "Where one night ends and another morning begins — two people meeting in the pale peach hour before sunrise.",
        "introduction": (
            "On an old open-air seaside line in Onomichi overlooking the Seto Inland Sea, bakery apprentice Hana heads to "
            "work on the 5:12 a.m. first train while late-night radio DJ Sota rides home with headphones around his neck. "
            "Across ten dawns, two opposite schedules slowly align."
        ),
        "mood": "Pre-dawn indigo fading to pale peach · Seto Inland Sea · Quiet optimism",
        "music_vibe": "Soft fingerpicked nylon-string guitar & felt piano at 66 BPM",
        "accent": "linear-gradient(135deg, #0f172a 0%, #1d4ed8 55%, #fb923c 100%)",
        "characters": [
            {
                "character_id": "hana",
                "name": "Hana",
                "age": 26,
                "role": "Lead · Bakery Apprentice",
                "bio": "Sky-blue scarf, messy half-up ponytail, sleepy freckles that light up the moment she laughs.",
                "voice_profile": "Clear, light, slightly dry",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/hana_front.png",
            },
            {
                "character_id": "sota",
                "name": "Sota",
                "age": 31,
                "role": "Lead · Late-Night Radio DJ",
                "bio": "Shaggy dark hair, black over-ear headphones resting around his neck, tired eyes and a lopsided smile.",
                "voice_profile": "Low, warm, sleepy, shy",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/sota_front.png",
            },
        ],
    },
    "s3": {
        "banner_gcs_uri": f"gs://{GCS_BUCKET}/branding/s3/season_banner_16x9.jpg",
        "theme": "Ten days before a snowy Hokkaido terminus closes forever — a rookie attendant and a Tokyo photographer.",
        "introduction": (
            "At the very end of a single snowbound track in rural Hokkaido, rookie station attendant Takumi keeps a "
            "wooden platform alive for its final winter. When Tokyo photography student Rin arrives with her vintage film "
            "camera and cream earmuffs to document the closing line, every shutter click counts down to goodbye."
        ),
        "mood": "Deep Hokkaido snow · Warm railcar windows · Dreamy winter city-pop",
        "music_vibe": "80s FM electric piano, synth-bell melody & fretless bass at 78 BPM",
        "accent": "linear-gradient(135deg, #0f172a 0%, #334155 50%, #991b1b 100%)",
        "characters": [
            {
                "character_id": "takumi",
                "name": "Takumi",
                "age": 24,
                "role": "Lead · Rookie Station Attendant",
                "bio": "Navy greatcoat and chunky mustard-yellow scarf; the quiet last keeper of a disappearing station.",
                "voice_profile": "Low, calm, a little shy",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/takumi_front.png",
            },
            {
                "character_id": "rin",
                "name": "Rin",
                "age": 22,
                "role": "Lead · Photography Student",
                "bio": "Fluffy cream earmuffs, cherry-red scarf, and a vintage film camera capturing the station's final days.",
                "voice_profile": "Soft, bright, gently teasing",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/rin_front.png",
            },
        ],
    },
    "s4": {
        "banner_gcs_uri": f"gs://{GCS_BUCKET}/branding/s4/season_banner_16x9.jpg",
        "theme": "A florist's assistant and a field sound recordist collecting the disappearing sounds of a coastal local line.",
        "introduction": (
            "Riding a vintage wood-trimmed coastal train during golden hour, Natsuki carries kraft-wrapped wildflowers "
            "while Haru records the quiet music of piers, vending machines, and unmanned stations. Before a Tokyo "
            "deadline pulls them apart, one shared earphone changes what they are listening for."
        ),
        "mood": "Golden-hour coastline · Vintage green velvet seats · Autumn wildflowers",
        "music_vibe": "Warm fingerpicked acoustic guitar & solo cello at 68 BPM",
        "accent": "linear-gradient(135deg, #134e4a 0%, #0f766e 50%, #d97706 100%)",
        "characters": [
            {
                "character_id": "natsuki",
                "name": "Natsuki",
                "age": 25,
                "role": "Lead · Florist's Assistant",
                "bio": "Cozy oatmeal knit cardigan and a small bouquet of autumn wildflowers; observant and quietly warm.",
                "voice_profile": "Soft, clear, slightly shy",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/natsuki_front.png",
            },
            {
                "character_id": "haru",
                "name": "Haru",
                "age": 28,
                "role": "Lead · Field Sound Recordist",
                "bio": "Charcoal overshirt, handheld field recorder and wired monitor earphone, listening for small truths.",
                "voice_profile": "Low, gentle, unhurried",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/haru_front.png",
            },
        ],
    },
    "s5": {
        "banner_gcs_uri": f"gs://{GCS_BUCKET}/branding/s5/season_banner_16x9.jpg",
        "theme": "Two strangers trapped side-by-side behind the same summer railway crossing barrier every afternoon.",
        "introduction": (
            "In a sun-drenched seaside town lined with blue hydrangeas, lively delivery runner Mei and dry-humored "
            "bicycle mechanic Yuuto keep getting caught by the same ringing level crossing. Between passing cream-and-green "
            "local trains, heat haze, and melon soda, thirty seconds at the barrier turns into a whole summer."
        ),
        "mood": "Sunlit summer afternoons · Blue hydrangeas · Playful seaside city-pop",
        "music_vibe": "Bright 80s electric piano & breezy chorus-guitar city-pop at 92 BPM",
        "accent": "linear-gradient(135deg, #0369a1 0%, #0d9488 55%, #eab308 100%)",
        "characters": [
            {
                "character_id": "mei",
                "name": "Mei",
                "age": 23,
                "role": "Lead · Delivery Runner",
                "bio": "Straw sun hat, yellow gingham summer dress, sun freckles and bright, impatient energy.",
                "voice_profile": "Bright, quick, playful and teasing",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/mei_front.png",
            },
            {
                "character_id": "yuuto",
                "name": "Yuuto",
                "age": 26,
                "role": "Lead · Bicycle Mechanic",
                "bio": "Faded teal work shirt, white towel around his neck, tousled black hair and calm amused eyes.",
                "voice_profile": "Low, calm, dry, few words",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/yuuto_front.png",
            },
        ],
    },
    "s6": {
        "banner_gcs_uri": f"gs://{GCS_BUCKET}/branding/s6/season_banner_16x9.jpg",
        "theme": "Two Japanese expats riding the same late-night Hong Kong double-decker tram through neon rain.",
        "introduction": (
            "On the wooden upper deck of an old green-and-cream Ding Ding rattling across Hong Kong Island, tired "
            "office worker Kohei mutters about the freezing air-con and catches the dry amusement of Aoi, a sharp-eyed "
            "fellow expat in thick black glasses. Over ten humid June nights, shared sighs turn into quiet comfort "
            "2,800 km from Tokyo."
        ),
        "mood": "Neon-soaked Hong Kong rain · Wooden double-decker tram · 1990s indie jazz-pop",
        "music_vibe": "Warm detuned Rhodes electric piano & dreamy chorus-soaked guitar at 78 BPM",
        "accent": "linear-gradient(135deg, #14532d 0%, #9a3412 55%, #b45309 100%)",
        "characters": [
            {
                "character_id": "aoi",
                "name": "Aoi",
                "age": 28,
                "role": "Lead · Hong Kong Expat",
                "bio": "Thick black rectangular acetate glasses, sun-tanned skin, olive overshirt over cream linen, and a wry quick half-smile.",
                "voice_profile": "Young early-20s Tokyo woman's voice — bright, light, airy and effortlessly cool",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/aoi_front.png",
            },
            {
                "character_id": "kohei",
                "name": "Kohei",
                "age": 30,
                "role": "Lead · Relocated Office Worker",
                "bio": "Slightly rumpled pale-blue short-sleeve oxford, worn dark leather shoulder bag, and small warm eyes that crinkle when he smiles.",
                "voice_profile": "Soft, slightly hesitant, deadpan-polite, dry self-deprecating humour",
                "portrait_gcs_uri": f"gs://{GCS_BUCKET}/portraits/final/kohei_front.png",
            },
        ],
    },
}


def _clean_episode_description(style_text: str | None, hook_text: str | None) -> str:
    """Extract a clean, human-readable episode description from style_text/synopsis."""
    raw = (style_text or "").strip()
    if not raw:
        return hook_text or "A quiet 32-second micro-drama episode in the Shuden Stories universe."
    # Writers' Room episodes store "SYNOPSIS: ... LOCATION: ... MOOD: ..."
    if "SYNOPSIS:" in raw:
        part = raw.split("SYNOPSIS:", 1)[1]
        for stop in ("LOCATION:", "MOOD:", "SAMPLE LINE:"):
            if stop in part:
                part = part.split(stop, 1)[0]
        if part.strip():
            return part.strip()
    # Shipped episodes often contain "MOOD: ..." or "LOCATION (everything happens here): ..."
    if "MOOD:" in raw:
        mood_part = raw.split("MOOD:", 1)[1].strip()
        if mood_part:
            return mood_part[:280]
    if "LOCATION" in raw and ":" in raw.split("LOCATION", 1)[1]:
        loc_part = raw.split("LOCATION", 1)[1].split(":", 1)[1].strip()
        if loc_part:
            return loc_part[:280]
    return raw[:280]


def list_seasons_showcase() -> list[dict[str, Any]]:
    """Return all seasons enriched with editorial intro, cast portraits, and playable episode videos."""
    bq = _bq()
    gcs = storage.Client(project=PROJECT_ID)

    season_rows = [
        _serialize_row(r)
        for r in bq.query(
            f"SELECT * FROM {_table('seasons')} ORDER BY season_number ASC"
        ).result()
    ]

    char_rows = [
        _serialize_row(r)
        for r in bq.query(
            f"""
            SELECT character_id, name, season_codes, age, visual_description, voice_profile, portrait_gcs_uri
            FROM {_table('characters')}
            ORDER BY name ASC
            """
        ).result()
    ]

    ep_sql = f"""
    WITH latest_eval AS (
      SELECT
        video_gcs_uri,
        run_id,
        verdict,
        overall_score_0_10,
        ROW_NUMBER() OVER (PARTITION BY video_gcs_uri ORDER BY created_at DESC) AS rn
      FROM {_table('video_eval_runs')}
    ),
    latest_viewer AS (
      SELECT
        episode_id,
        hook_avg,
        overall_avg,
        ROW_NUMBER() OVER (PARTITION BY episode_id ORDER BY created_at DESC) AS rn
      FROM {_table('qa_runs')}
      WHERE review_type = 'viewer_review'
    )
    SELECT
      e.episode_id,
      e.season_id,
      e.season_number,
      e.episode_number AS ep_number,
      e.slug,
      COALESCE(e.full_title, e.title, e.episode_id) AS title,
      e.hook_text,
      e.corner_tag,
      e.style_text,
      e.character_text,
      e.status AS state,
      e.duration_s,
      e.refs_gcs_prefix,
      e.first_frame_gcs_uri,
      e.cover_gcs_uri,
      e.final_gcs_uri,
      e.youtube_video_id,
      e.youtube_url,
      e.music_prompt,
      v.hook_avg,
      v.overall_avg,
      ev.run_id AS latest_eval_run_id,
      ev.verdict AS latest_eval_verdict,
      ev.overall_score_0_10 AS latest_eval_score
    FROM {_table('episodes')} e
    LEFT JOIN latest_viewer v ON e.episode_id = v.episode_id AND v.rn = 1
    LEFT JOIN latest_eval ev ON e.final_gcs_uri = ev.video_gcs_uri AND ev.rn = 1
    ORDER BY e.season_number ASC, e.episode_number ASC
    """
    ep_rows = [_serialize_row(r) for r in bq.query(ep_sql).result()]

    eps_by_season: dict[str, list[dict[str, Any]]] = {}
    for ep in ep_rows:
        sid = str(ep.get("season_id") or "")
        raw_state = str(ep.get("state") or "DRAFT").strip()
        is_approved = raw_state.lower() in {"final", "locked", "shipped"}
        refs_pfx = str(ep.get("refs_gcs_prefix") or "").strip().rstrip("/")
        thumb_uri = (
            ep.get("first_frame_gcs_uri")
            or (f"{refs_pfx}/opening.png" if refs_pfx.startswith("gs://") else None)
            or ep.get("cover_gcs_uri")
        )
        approved_video_uri = ep.get("final_gcs_uri") if is_approved else None
        ep_item = {
            "episode_id": ep["episode_id"],
            "season_id": sid,
            "ep_number": ep.get("ep_number"),
            "slug": ep.get("slug"),
            "title": ep.get("title") or ep["episode_id"],
            "hook_text": ep.get("hook_text") or "",
            "description": _clean_episode_description(ep.get("style_text"), ep.get("hook_text")),
            "state": raw_state,
            "is_approved": is_approved,
            "duration_s": ep.get("duration_s") if is_approved else None,
            "final_gcs_uri": approved_video_uri,
            "youtube_video_id": ep.get("youtube_video_id") or None,
            "youtube_url": ep.get("youtube_url") or None,
            "video_url": _sign_gs_uri(approved_video_uri, gcs_client=gcs) if approved_video_uri else None,
            "thumbnail_url": _sign_gs_uri(thumb_uri, gcs_client=gcs),
            "hook_avg": ep.get("hook_avg") if is_approved else None,
            "overall_avg": ep.get("overall_avg") if is_approved else None,
            "latest_eval_run_id": ep.get("latest_eval_run_id") if is_approved else None,
            "latest_eval_verdict": ep.get("latest_eval_verdict") if is_approved else None,
            "latest_eval_score": ep.get("latest_eval_score") if is_approved else None,
        }
        eps_by_season.setdefault(sid, []).append(ep_item)

    chars_by_season: dict[str, list[dict[str, Any]]] = {}
    for ch in char_rows:
        for sc in (ch.get("season_codes") or []):
            chars_by_season.setdefault(str(sc), []).append(ch)

    seasons_out: list[dict[str, Any]] = []
    for s in season_rows:
        sid = str(s.get("season_id") or "")
        meta = SEASON_CATALOG_META.get(sid, {})
        season_eps = eps_by_season.get(sid, [])

        # Merge curated characters with BigQuery characters (preferring BigQuery portraits/fields when present)
        bq_chars = chars_by_season.get(sid, [])
        bq_by_name = {str(c.get("name", "")).lower(): c for c in bq_chars}
        merged_chars: list[dict[str, Any]] = []
        seen_names: set[str] = set()

        for mc in meta.get("characters", []):
            key = mc["name"].lower()
            seen_names.add(key)
            bqc = bq_by_name.get(key)
            portrait_uri = (bqc.get("portrait_gcs_uri") if bqc else None) or mc.get("portrait_gcs_uri")
            merged_chars.append(
                {
                    "character_id": (bqc.get("character_id") if bqc else None) or mc["character_id"],
                    "name": mc["name"],
                    "age": (bqc.get("age") if bqc and bqc.get("age") else None) or mc.get("age"),
                    "role": mc.get("role", "Lead"),
                    "bio": mc.get("bio") or (bqc.get("visual_description") if bqc else ""),
                    "voice_profile": (bqc.get("voice_profile") if bqc and bqc.get("voice_profile") else None)
                    or mc.get("voice_profile", ""),
                    "portrait_url": _sign_gs_uri(portrait_uri, gcs_client=gcs),
                }
            )

        for bqc in bq_chars:
            key = str(bqc.get("name", "")).lower()
            if key in seen_names:
                continue
            seen_names.add(key)
            merged_chars.append(
                {
                    "character_id": bqc.get("character_id"),
                    "name": bqc.get("name"),
                    "age": bqc.get("age"),
                    "role": "Lead",
                    "bio": bqc.get("visual_description") or "",
                    "voice_profile": bqc.get("voice_profile") or "",
                    "portrait_url": _sign_gs_uri(bqc.get("portrait_gcs_uri"), gcs_client=gcs),
                }
            )

        # Cover priority: dedicated 16:9 widescreen banner -> BigQuery cover_gcs_uri -> first episode thumbnail
        cover_uri = meta.get("banner_gcs_uri") or s.get("cover_gcs_uri")
        cover_url = _sign_gs_uri(cover_uri, gcs_client=gcs) if cover_uri else None
        if not cover_url:
            cover_url = next((e["thumbnail_url"] for e in season_eps if e.get("thumbnail_url")), None)

        # Fallback theme/intro for newly ideated seasons saved via Writers' Room
        fallback_intro = (
            season_eps[0]["description"]
            if season_eps
            else f"An original vertical micro-drama season featuring {', '.join(s.get('leads') or [])}."
        )
        seasons_out.append(
            {
                "season_id": sid,
                "season_number": s.get("season_number"),
                "title": s.get("title") or sid,
                "title_ja": s.get("title_ja") or "",
                "tag_label": s.get("tag_label") or sid.upper(),
                "status": s.get("status") or "complete",
                "leads": s.get("leads") or [c["name"] for c in merged_chars],
                "episode_count": s.get("episode_count") or len(season_eps),
                "final_count": sum(1 for e in season_eps if e.get("is_approved")),
                "theme": meta.get("theme") or s.get("theme") or fallback_intro,
                "introduction": meta.get("introduction") or s.get("introduction") or fallback_intro,
                "mood": meta.get("mood") or s.get("mood") or "Photorealistic 9:16 Japanese live-action micro-drama",
                "music_vibe": meta.get("music_vibe") or (season_eps[0].get("music_prompt") if season_eps else ""),
                "accent": meta.get("accent") or "linear-gradient(135deg, #1e293b 0%, #3b0764 55%, #2563eb 100%)",
                "cover_url": cover_url,
                "youtube_playlist_id": s.get("youtube_playlist_id"),
                "youtube_playlist_url": s.get("youtube_playlist_url"),
                "youtube_playlist_title": s.get("youtube_playlist_title"),
                "characters": merged_chars,
                "episodes": season_eps,
            }
        )

    return seasons_out


def _safe_json_load(val: Any, default: Any) -> Any:
    if val is None:
        return default
    if isinstance(val, (dict, list)):
        return val
    try:
        return json.loads(val)
    except Exception:  # noqa: BLE001
        return default


def list_eval_runs(
    limit: int = 50,
    source_app: str | None = None,
    verdict: str | None = None,
) -> list[dict[str, Any]]:
    """List recent standalone & Shuden video_eval runs from BigQuery."""
    client = _bq()
    clauses: list[str] = []
    params: list[bigquery.ScalarQueryParameter] = [
        bigquery.ScalarQueryParameter("limit", "INT64", limit)
    ]
    if source_app:
        clauses.append("source_app = @source_app")
        params.append(bigquery.ScalarQueryParameter("source_app", "STRING", source_app))
    if verdict:
        clauses.append("UPPER(verdict) = UPPER(@verdict)")
        params.append(bigquery.ScalarQueryParameter("verdict", "STRING", verdict))

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
    SELECT
      run_id,
      source_app,
      entity_id,
      shot_number,
      video_gcs_uri,
      mode,
      verdict,
      verdict_reason,
      overall_score_0_10,
      confidence,
      dimension_scores_json,
      calibration_backend,
      created_at
    FROM {_table('video_eval_runs')}
    {where}
    ORDER BY created_at DESC
    LIMIT @limit
    """
    cfg = bigquery.QueryJobConfig(query_parameters=params)
    rows = []
    for r in client.query(sql, job_config=cfg).result():
        item = _serialize_row(r)
        item["dimension_scores"] = _safe_json_load(item.pop("dimension_scores_json", None), {})
        rows.append(item)
    return rows


def get_eval_run_detail(run_id: str) -> dict[str, Any] | None:
    """Fetch a single video_eval run, its timestamped issues, and signed GCS media/evidence URLs."""
    client = _bq()
    cfg = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("run_id", "STRING", run_id)]
    )
    run_rows = [
        _serialize_row(r)
        for r in client.query(
            f"SELECT * FROM {_table('video_eval_runs')} WHERE run_id = @run_id LIMIT 1",
            job_config=cfg,
        ).result()
    ]
    if not run_rows:
        return None

    run = run_rows[0]
    run["dimension_scores"] = _safe_json_load(run.pop("dimension_scores_json", None), {})
    run["calibrated_gates"] = _safe_json_load(run.pop("calibrated_gates_json", None), [])
    run["calibrated_scores"] = _safe_json_load(run.pop("calibrated_scores_json", None), [])
    run["signals"] = _safe_json_load(run.pop("signals_json", None), {})
    run["transcript"] = _safe_json_load(run.pop("transcript_json", None), None)
    run["rewrite_instructions"] = _safe_json_load(run.pop("rewrite_instructions_json", None), [])

    raw_evidence = _safe_json_load(run.pop("evidence_uris_json", None), {})
    signed_evidence = {k: _sign_gs_uri(v) for k, v in raw_evidence.items() if v}

    issue_rows = [
        _serialize_row(r)
        for r in client.query(
            f"""
            SELECT * FROM {_table('video_eval_issues')}
            WHERE run_id = @run_id
            ORDER BY start_s ASC
            """,
            job_config=cfg,
        ).result()
    ]
    for iss in issue_rows:
        if iss.get("evidence_uri"):
            iss["evidence_signed_url"] = _sign_gs_uri(iss["evidence_uri"])

    return {
        "run": run,
        "video_signed_url": _sign_gs_uri(run.get("video_gcs_uri")),
        "evidence_signed_urls": signed_evidence,
        "issues": issue_rows,
    }


def submit_video_eval(
    video_gcs_uri: str,
    mode: str = "general",
    title: str = "",
    style_notes: str = "",
    rubric_yaml: str = "",
    viewer_runs: int = 3,
    reference_image_uris: list[str] | None = None,
    persist_gcp: bool = True,
) -> dict[str, Any]:
    """Run the 4-stage video_eval pipeline on a submitted GCS video and persist to BigQuery."""
    import sys
    import pathlib
    import yaml

    repo_root = str(pathlib.Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

    from video_eval.runner import evaluate_video
    from video_eval.schemas import EvalRequest, RubricItem

    rubric_items: list[RubricItem] = []
    if rubric_yaml.strip():
        parsed = yaml.safe_load(rubric_yaml) or {}
        raw_items = parsed.get("rubric", parsed) if isinstance(parsed, dict) else parsed
        rubric_items = [RubricItem(**item) for item in (raw_items or [])]

    req = EvalRequest(
        video_uri=video_gcs_uri,
        mode=mode if mode in {"take", "episode", "general"} else "general",  # type: ignore[arg-type]
        title=title,
        style_notes=style_notes,
        rubric=rubric_items,
        reference_image_uris=reference_image_uris or [],
        viewer_runs=viewer_runs,
        source_app="web_ui",
    )
    report = evaluate_video(req, persist_gcp=persist_gcp)
    return report.model_dump()


def submit_video_eval_stream(
    video_gcs_uri: str,
    mode: str = "general",
    title: str = "",
    style_notes: str = "",
    rubric_yaml: str = "",
    viewer_runs: int = 3,
    reference_image_uris: list[str] | None = None,
    persist_gcp: bool = True,
) -> Iterator[dict[str, Any]]:
    """Run the 4-stage video_eval pipeline while yielding live stage-by-stage progress events."""
    import yaml

    repo_root = str(pathlib.Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

    from video_eval.calibrate import calibrate_evaluation
    from video_eval.config import load_config
    from video_eval.schemas import EvalRequest, RubricItem
    from video_eval.signals import extract_all_signals
    from video_eval.specialists import run_all_specialists
    from video_eval.storage import persist_report_to_bigquery, resolve_local_video, upload_eval_artifacts
    from video_eval.synthesizer import synthesize_report
    from video_eval.transcribe import transcribe_video

    t0 = time.monotonic()

    def ev(stage: str, status: str, label: str, detail: str = "") -> dict[str, Any]:
        return {
            "type": "eval_stage",
            "stage": stage,
            "status": status,
            "label": label,
            "detail": detail,
            "elapsed_s": round(time.monotonic() - t0, 1),
        }

    rubric_items: list[RubricItem] = []
    if rubric_yaml.strip():
        parsed = yaml.safe_load(rubric_yaml) or {}
        raw_items = parsed.get("rubric", parsed) if isinstance(parsed, dict) else parsed
        rubric_items = [RubricItem(**item) for item in (raw_items or [])]

    req = EvalRequest(
        video_uri=video_gcs_uri,
        mode=mode if mode in {"take", "episode", "general"} else "general",  # type: ignore[arg-type]
        title=title,
        style_notes=style_notes,
        rubric=rubric_items,
        reference_image_uris=reference_image_uris or [],
        viewer_runs=viewer_runs,
        source_app="web_ui",
    )

    cfg = load_config()
    run_id = str(uuid.uuid4())

    with tempfile.TemporaryDirectory(prefix=f"veval_{run_id[:8]}_") as tmp:
        tmp_path = pathlib.Path(tmp)
        ev_dir = tmp_path / "evidence"
        ev_dir.mkdir(parents=True, exist_ok=True)

        yield ev("ingest", "running", "Fetching Video from GCS", f"Downloading {video_gcs_uri}")
        local_video = resolve_local_video(req.video_uri, tmp_path / "media", cfg=cfg)
        yield ev("ingest", "done", "Video Ready", f"Downloaded {local_video.name}")

        yield ev(
            "stage1",
            "running",
            "Stage 1 · Deterministic Signals & ASR",
            "Running ffmpeg/ffprobe scene & loudness analysis + gemini-3.5-transcribe in parallel",
        )
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_sig = pool.submit(extract_all_signals, local_video, req, ev_dir)
            f_asr = pool.submit(transcribe_video, local_video, req, cfg)
            signals = f_sig.result()
            transcript = f_asr.result()
        dur_s = getattr(signals, "duration_s", None)
        yield ev(
            "stage1",
            "done",
            "Stage 1 · Signals & Transcript Complete",
            f"Duration {dur_s:.1f}s · Evidence strips extracted" if dur_s else "Signals & transcript extracted",
        )

        yield ev(
            "stage2",
            "running",
            "Stage 2 · Parallel Specialist Critics",
            f"Running visual_physics, audio_lipsync, rubric_script, and {viewer_runs} blind viewer persona(s)",
        )
        specialist_reports = run_all_specialists(
            req,
            signals,
            transcript,
            local_video_path=local_video,
            evidence_dir=ev_dir,
            cfg=cfg,
        )
        total_issues = sum(len(getattr(sr, "issues", []) or []) for sr in specialist_reports)
        yield ev(
            "stage2",
            "done",
            "Stage 2 · Specialist Critics Complete",
            f"{len(specialist_reports)} specialists finished · {total_issues} candidate finding(s)",
        )

        yield ev(
            "stage3",
            "running",
            "Stage 3 · Calibrated Gating & Scoring",
            "Computing calibrated probabilities & rubric scores (gemini-decision-1)",
        )
        gates, scores, cal_backend = calibrate_evaluation(
            req,
            signals,
            specialist_reports,
            local_video_path=local_video,
            cfg=cfg,
        )
        yield ev(
            "stage3",
            "done",
            "Stage 3 · Calibration Complete",
            f"Backend: {cal_backend} · {len(gates)} hard gate(s), {len(scores)} scored dimension(s)",
        )

        yield ev(
            "stage4",
            "running",
            "Stage 4 · Synthesis & BigQuery Persistence",
            "Merging findings into verdict, uploading evidence strips to GCS & logging to BigQuery",
        )
        report = synthesize_report(
            req,
            signals,
            transcript,
            specialist_reports,
            gates,
            scores,
            calibration_backend=cal_backend,
            run_id=run_id,
            cfg=cfg,
        )
        if persist_gcp:
            report = upload_eval_artifacts(report, ev_dir, cfg=cfg)
            persist_report_to_bigquery(report, cfg=cfg)

        yield ev(
            "stage4",
            "done",
            f"Verdict: {report.verdict} ({report.overall_score_0_10:.1f}/10)",
            report.verdict_reason or "Evaluation persisted to BigQuery",
        )
        yield {"type": "result", "report": report.model_dump()}


def list_bq_episode_specs() -> list[dict[str, Any]]:
    """List episode specs from BigQuery (`shuden_stories.episodes`) for Cloud Run production."""
    client = _bq()
    sql = f"""
        SELECT
            episode_id,
            season_id,
            season_number,
            episode_number,
            title,
            full_title,
            hook_text,
            shot_count,
            source_json,
            status
        FROM {_table('episodes')}
        ORDER BY season_number DESC, episode_number ASC, episode_id ASC
    """
    specs: list[dict[str, Any]] = []
    for row in client.query(sql).result():
        ep_id = str(row["episode_id"])
        src_json = str(row["source_json"] or f"episodes/{ep_id}.json")
        title = str(row["full_title"] or row["title"] or ep_id)
        specs.append(
            {
                "episode_json": src_json,
                "episode_id": ep_id,
                "season_id": str(row["season_id"] or ""),
                "season_number": row["season_number"],
                "episode_number": row["episode_number"],
                "title": title,
                "shot_count": int(row["shot_count"] or 4),
                "hook_text": str(row["hook_text"] or ""),
                "status": str(row["status"] or ""),
                "source": "bigquery",
            }
        )
    return specs


def get_bq_episode_spec(episode_key: str) -> dict[str, Any] | None:
    """Reconstruct an episode spec JSON and its GCS reference/frame visuals from BigQuery."""
    client = _bq()
    clean_key = str(episode_key or "").strip()
    if clean_key.startswith("bigquery:"):
        clean_key = clean_key.split(":", 1)[1]
    stem = pathlib.Path(clean_key).stem
    ep_sql = f"""
        SELECT *
        FROM {_table('episodes')}
        WHERE source_json = @key OR episode_id = @key OR episode_id = @clean_key OR episode_id = @stem
        LIMIT 1
    """
    job_cfg = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("key", "STRING", episode_key),
            bigquery.ScalarQueryParameter("clean_key", "STRING", clean_key),
            bigquery.ScalarQueryParameter("stem", "STRING", stem),
        ]
    )
    rows = list(client.query(ep_sql, job_config=job_cfg).result())
    if not rows:
        return None
    ep_row = _serialize_row(rows[0])
    ep_id = str(ep_row["episode_id"])

    shots_sql = f"""
        SELECT *
        FROM {_table('shots')}
        WHERE episode_id = @ep_id
        ORDER BY shot_number ASC
    """
    shot_rows = list(
        client.query(
            shots_sql,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("ep_id", "STRING", ep_id)]
            ),
        ).result()
    )

    shots: list[dict[str, Any]] = []
    for sr in shot_rows:
        sdict = _serialize_row(sr)
        raw = sdict.get("raw_json")
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    shots.append(parsed)
                    continue
            except Exception:
                pass
        sh: dict[str, Any] = {
            "prompt": sdict.get("prompt") or "",
            "speaker": sdict.get("speaker") or "",
            "line": sdict.get("line") or "",
            "caption": sdict.get("caption") or "",
            "audio": sdict.get("audio") or "",
            "mute": bool(sdict.get("mute")) if sdict.get("mute") is not None else False,
        }
        if sdict.get("voiceover_json"):
            try:
                sh["voiceover"] = json.loads(sdict["voiceover_json"])
            except Exception:
                pass
        shots.append(sh)

    refs_prefix = str(ep_row.get("refs_gcs_prefix") or "")
    refs_folder = refs_prefix.rstrip("/").split("/")[-1] if refs_prefix.rstrip("/") else ""
    src_json_rel = str(ep_row.get("source_json") or f"episodes/{ep_id}.json")
    src_stem = pathlib.Path(src_json_rel).stem

    ep_spec: dict[str, Any] = {
        "episode_id": ep_id,
        "season_id": ep_row.get("season_id") or "",
        "title": ep_row.get("full_title") or ep_row.get("title") or ep_id,
        "resolution": ep_row.get("resolution") or "1080p",
        "voice": True,
        "captions": True,
        "refs": refs_folder,
        "music_volume": ep_row.get("music_volume") if ep_row.get("music_volume") is not None else 0.3,
        "music": ep_row.get("music_prompt") or "",
        "character": ep_row.get("character_text") or "",
        "style": ep_row.get("style_text") or "",
        "corner_tag": ep_row.get("corner_tag") or "",
        "hook": {"text": ep_row.get("hook_text") or "", "start": 0, "end": 3.6} if ep_row.get("hook_text") else "",
        "refs_gcs_prefix": refs_prefix,
        "first_frame_gcs_uri": ep_row.get("first_frame_gcs_uri") or "",
        "source_json": src_json_rel,
        "shots": shots,
    }

    # Overlay active GCS working copy (`output/<stem>/episode_working.json`) if present
    is_working_copy = False
    spec_path_label = f"bigquery:{PROJECT_ID}.{BQ_DATASET}.episodes/{ep_id}"
    sc = storage.Client(project=PROJECT_ID)
    try:
        wblob = sc.bucket(GCS_BUCKET).blob(f"output/{src_stem}/episode_working.json")
        if wblob.exists():
            working_spec = json.loads(wblob.download_as_text(encoding="utf-8"))
            if isinstance(working_spec, dict) and working_spec.get("shots"):
                ep_spec.update(working_spec)
                ep_spec["episode_id"] = ep_id
                shots = ep_spec.get("shots") or shots
                is_working_copy = True
                spec_path_label = f"gs://{GCS_BUCKET}/output/{src_stem}/episode_working.json"
    except Exception:
        pass

    # List reference images and k0..kN keyframes from GCS if refs_gcs_prefix is set
    ref_images: list[dict[str, str]] = []
    gcs_kfs: dict[str, str] = {}
    gcs_opening_uri = ""
    parsed_prefix = _parse_gs_uri(refs_prefix)
    if parsed_prefix:
        bkt_name, pfx = parsed_prefix
        try:
            for blob in sc.list_blobs(bkt_name, prefix=pfx, delimiter="/"):
                fname = pathlib.Path(blob.name).name
                if not fname or not fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                    continue
                gs_uri = f"gs://{bkt_name}/{blob.name}"
                if fname.lower() == "opening.png":
                    gcs_opening_uri = gs_uri
                if fname.lower().startswith("k") and fname[1:2].isdigit():
                    gcs_kfs[fname.lower()] = gs_uri
                else:
                    ref_images.append({"name": fname, "uri": gs_uri, "kind": "scene"})
        except Exception:
            pass

    # Attach character studio portraits from BigQuery characters / GCS portraits/final/*_front.png
    seen_ref_uris = {r["uri"] for r in ref_images}
    season_id = str(ep_row.get("season_id") or "")
    if season_id:
        try:
            char_sql = f"""
                SELECT name, portrait_gcs_uri
                FROM {_table('characters')}
                WHERE @season_id IN UNNEST(season_codes)
                  AND portrait_gcs_uri IS NOT NULL
                ORDER BY name ASC
            """
            for crow in client.query(
                char_sql,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("season_id", "STRING", season_id)]
                ),
            ).result():
                puri = str(crow.portrait_gcs_uri or "").strip()
                cname = str(crow.name or "").strip()
                if puri and puri not in seen_ref_uris:
                    seen_ref_uris.add(puri)
                    ref_images.append({"name": f"{cname} (portrait)", "uri": puri, "kind": "portrait"})
        except Exception:
            pass
    if not any(r.get("kind") == "portrait" for r in ref_images):
        cast_text = str(ep_spec.get("character") or "").upper()
        if cast_text.strip():
            try:
                import re as _re
                for blob in sc.list_blobs(GCS_BUCKET, prefix="portraits/final/", delimiter="/"):
                    fname = pathlib.Path(blob.name).name
                    if not fname.endswith("_front.png"):
                        continue
                    cname = fname[: -len("_front.png")].upper()
                    if cname and _re.search(rf"\b{_re.escape(cname)}\b", cast_text):
                        puri = f"gs://{GCS_BUCKET}/{blob.name}"
                        if puri not in seen_ref_uris:
                            seen_ref_uris.add(puri)
                            ref_images.append({"name": f"{cname.title()} (portrait)", "uri": puri, "kind": "portrait"})
            except Exception:
                pass

    shots_preview: list[dict[str, Any]] = []
    for idx, sh in enumerate(shots, start=1):
        ff_uri = gcs_kfs.get(f"k{idx - 1}.png") or ""
        if not ff_uri and idx == 1:
            ff_uri = str(ep_row.get("first_frame_gcs_uri") or "") or gcs_opening_uri
        lf_uri = gcs_kfs.get(f"k{idx}.png") or ""
        vo = sh.get("voiceover") or sh.get("vo") or {}
        shots_preview.append(
            {
                "shot_number": idx,
                "first_frame_uri": ff_uri,
                "last_frame_uri": lf_uri,
                "shot_prompt": str(sh.get("prompt") or ""),
                "shot_line": str(sh.get("line") or (vo.get("text") if isinstance(vo, dict) else "") or ""),
                "shot_caption": str(sh.get("caption") or ""),
                "shot_audio": str(sh.get("audio") or ""),
            }
        )

    raw_hook_val = ep_spec.get("hook")
    eff_hook_text = (
        str(raw_hook_val.get("text") or "")
        if isinstance(raw_hook_val, dict)
        else str(raw_hook_val or ep_row.get("hook_text") or "")
    ).replace("\n", " ").strip()

    return {
        "episode_id": ep_id,
        "title": ep_spec["title"],
        "spec_path": spec_path_label,
        "is_working_copy": is_working_copy,
        "spec_json": json.dumps(ep_spec, indent=2, ensure_ascii=False),
        "spec": ep_spec,
        "ref_images": ref_images,
        "refs_dir": refs_prefix,
        "hook_text": eff_hook_text,
        "shots_preview": shots_preview,
        "source": "bigquery",
    }


def save_episode_story_spec(episode_key: str, updated_spec: dict[str, Any]) -> dict[str, Any]:
    """Validate and persist an updated episode story spec across BigQuery, GCS, and local pipeline files."""
    if not isinstance(updated_spec, dict):
        raise ValueError("Story spec must be a JSON object.")
    raw_shots = updated_spec.get("shots")
    if not isinstance(raw_shots, list) or not raw_shots or not all(isinstance(s, dict) for s in raw_shots):
        raise ValueError("Story spec must contain a non-empty 'shots' array of shot objects.")

    existing_bundle = get_bq_episode_spec(episode_key)
    if not existing_bundle or not isinstance(existing_bundle.get("spec"), dict):
        raise ValueError(f"Episode spec not found in BigQuery: {episode_key}")

    prior_spec = existing_bundle["spec"]
    ep_id = str(existing_bundle["episode_id"])
    season_id = str(prior_spec.get("season_id") or updated_spec.get("season_id") or "")
    src_json_rel = str(prior_spec.get("source_json") or updated_spec.get("source_json") or f"episodes/{ep_id}.json")
    src_stem = pathlib.Path(src_json_rel).stem

    # Merge while preserving immutable asset/routing anchors unless explicitly overridden
    merged_spec: dict[str, Any] = {**prior_spec, **updated_spec}
    merged_spec["episode_id"] = ep_id
    if season_id:
        merged_spec["season_id"] = season_id
    merged_spec["source_json"] = src_json_rel
    for anchor_key in ("refs", "refs_gcs_prefix", "first_frame_gcs_uri"):
        if not merged_spec.get(anchor_key) and prior_spec.get(anchor_key):
            merged_spec[anchor_key] = prior_spec[anchor_key]

    prior_shots = prior_spec.get("shots") or []
    cleaned_shots: list[dict[str, Any]] = []
    for idx, sh in enumerate(raw_shots):
        sh_copy = dict(sh)
        if idx < len(prior_shots) and isinstance(prior_shots[idx], dict):
            for kf_field in ("first_frame", "last_frame"):
                if not sh_copy.get(kf_field) and prior_shots[idx].get(kf_field):
                    sh_copy[kf_field] = prior_shots[idx][kf_field]
        cleaned_shots.append(sh_copy)
    merged_spec["shots"] = cleaned_shots

    hook_val = merged_spec.get("hook")
    hook_text = (
        str(hook_val.get("text") or "").strip()
        if isinstance(hook_val, dict)
        else str(hook_val or "").strip()
    )
    full_title = str(merged_spec.get("title") or ep_id).strip()
    short_title = full_title.split("—", 1)[-1].strip() if "—" in full_title else full_title
    music_prompt = str(merged_spec.get("music") or "")
    try:
        music_vol = float(merged_spec.get("music_volume")) if merged_spec.get("music_volume") is not None else 0.3
    except (TypeError, ValueError):
        music_vol = 0.3
    char_text = str(merged_spec.get("character") or "")
    style_text = str(merged_spec.get("style") or "")
    corner_tag = str(merged_spec.get("corner_tag") or "")

    bq = _bq()
    # 1. Update BigQuery episodes row
    bq.query(
        f"""
        UPDATE {_table('episodes')}
        SET title = @short_title,
            full_title = @full_title,
            hook_text = @hook_text,
            corner_tag = @corner_tag,
            music_prompt = @music_prompt,
            music_volume = @music_vol,
            character_text = @char_text,
            style_text = @style_text,
            shot_count = @shot_count,
            updated_at = CURRENT_TIMESTAMP()
        WHERE episode_id = @ep_id
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("short_title", "STRING", short_title),
                bigquery.ScalarQueryParameter("full_title", "STRING", full_title),
                bigquery.ScalarQueryParameter("hook_text", "STRING", hook_text),
                bigquery.ScalarQueryParameter("corner_tag", "STRING", corner_tag),
                bigquery.ScalarQueryParameter("music_prompt", "STRING", music_prompt),
                bigquery.ScalarQueryParameter("music_vol", "FLOAT64", music_vol),
                bigquery.ScalarQueryParameter("char_text", "STRING", char_text),
                bigquery.ScalarQueryParameter("style_text", "STRING", style_text),
                bigquery.ScalarQueryParameter("shot_count", "INT64", len(cleaned_shots)),
                bigquery.ScalarQueryParameter("ep_id", "STRING", ep_id),
            ]
        ),
    ).result()

    # 2. Replace BigQuery shots rows for this episode via SQL DML (avoids streaming-buffer locks)
    bq.query(
        f"DELETE FROM {_table('shots')} WHERE episode_id = @ep_id",
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("ep_id", "STRING", ep_id)]
        ),
    ).result()

    for idx, sh in enumerate(cleaned_shots, start=1):
        vo_obj = sh.get("voiceover") or sh.get("vo")
        vo_json = json.dumps(vo_obj, ensure_ascii=False) if isinstance(vo_obj, dict) else None
        raw_json_str = json.dumps(sh, ensure_ascii=False)
        bq.query(
            f"""
            INSERT INTO {_table('shots')}
              (episode_id, season_id, shot_number, prompt, speaker, line, caption, audio, mute, voiceover_json, raw_json, updated_at)
            VALUES
              (@ep_id, @season_id, @sn, @prompt, @speaker, @line, @caption, @audio, @mute, @vo_json, @raw_json, CURRENT_TIMESTAMP())
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("ep_id", "STRING", ep_id),
                    bigquery.ScalarQueryParameter("season_id", "STRING", season_id),
                    bigquery.ScalarQueryParameter("sn", "INT64", idx),
                    bigquery.ScalarQueryParameter("prompt", "STRING", str(sh.get("prompt") or "")),
                    bigquery.ScalarQueryParameter("speaker", "STRING", str(sh.get("speaker") or "")),
                    bigquery.ScalarQueryParameter("line", "STRING", str(sh.get("line") or "")),
                    bigquery.ScalarQueryParameter("caption", "STRING", str(sh.get("caption") or "")),
                    bigquery.ScalarQueryParameter("audio", "STRING", str(sh.get("audio") or "")),
                    bigquery.ScalarQueryParameter("mute", "BOOL", bool(sh.get("mute")) if sh.get("mute") is not None else False),
                    bigquery.ScalarQueryParameter("vo_json", "STRING", vo_json),
                    bigquery.ScalarQueryParameter("raw_json", "STRING", raw_json_str),
                ]
            ),
        ).result()

    # 3. Upload updated JSON to GCS working copy + canonical episodes/<stem>.json
    payload_str = json.dumps(merged_spec, indent=2, ensure_ascii=False)
    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)
    bucket.blob(f"output/{src_stem}/episode_working.json").upload_from_string(
        payload_str, content_type="application/json"
    )
    bucket.blob(src_json_rel).upload_from_string(
        payload_str, content_type="application/json"
    )

    # 4. Sync local pipeline files when running on Mac so local subprocesses pick up changes immediately
    if not os.environ.get("K_SERVICE"):
        pipeline_root = pathlib.Path(__file__).resolve().parent.parent / "pipeline"
        for loc_path in (
            pipeline_root / src_json_rel,
            pipeline_root / "episodes" / f"{src_stem}.json",
            pipeline_root / "output" / src_stem / f"{src_stem}.json",
        ):
            try:
                if loc_path.parent.exists():
                    loc_path.write_text(payload_str, encoding="utf-8")
            except Exception:
                pass

    refreshed = get_bq_episode_spec(ep_id) or existing_bundle
    refreshed.pop("spec", None)
    return refreshed


def update_episode_story_spec(
    episode_key: str,
    *,
    instruction: str = "",
    spec_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Update an episode story spec via natural-language Showrunner prompt (Gemini 4 Neon) and/or direct JSON edits."""
    clean_inst = str(instruction or "").strip()
    if not clean_inst and spec_override is None:
        raise ValueError("Provide either a prompt instruction or an updated story spec JSON object.")

    if not clean_inst and spec_override is not None:
        saved = save_episode_story_spec(episode_key, spec_override)
        saved["change_summary"] = "Saved manual JSON story spec edits to BigQuery & GCS."
        return saved

    base_bundle = get_bq_episode_spec(episode_key)
    if not base_bundle or not isinstance(base_bundle.get("spec"), dict):
        raise ValueError(f"Episode spec not found in BigQuery: {episode_key}")

    current_spec = (
        spec_override
        if isinstance(spec_override, dict) and isinstance(spec_override.get("shots"), list) and spec_override.get("shots")
        else base_bundle["spec"]
    )

    from google import genai
    from google.genai import types

    refine_model = os.environ.get("IDEATION_REFINE_MODEL", "gemini-4-neon")
    prompt = f"""You are the Head Showrunner & Script Editor for 終電 Last Train Stories — quiet, photorealistic Japanese live-action vertical (9:16) micro-dramas (typically 4 shots x 8s = 32s, Japanese dialogue with English subtitles).

Apply the Director's instruction below to update the episode's JSON story spec cleanly and precisely.

PRODUCTION RULES TO RESPECT:
1. Keep immutable asset/routing fields (`episode_id`, `season_id`, `refs`, `refs_gcs_prefix`, `first_frame_gcs_uri`, `source_json`, and per-shot `first_frame` / `last_frame`) intact unless the Director explicitly asks to add/remove shots.
2. Visual shot `prompt` rules: locked-off 9:16 framing (`FIXED CAMERA` / `ONE CONTINUOUS UNCUT TAKE`), consistent character names, faces, and wardrobe matching `character`, zero readable text/subtitles/watermarks inside video prompts.
3. Dialogue & lip-sync rules:
   - Spoken shot: set `speaker` (e.g. `"Aoi only"`), Japanese `line`, natural English `caption`, `mute: false`, and ensure the visual `prompt` shows only that speaker's mouth moving while the listener's mouth stays closed.
   - Silent / ambient shot: omit `line` (or `""`), set `mute: true` (or keep ambient `audio` with `"No voices; both mouths stay closed"` in `prompt`).
   - Inner-thought voiceover shot: keep `voiceover` object (`{{"text": "...", "voice": "...", "style": "..."}}`), English `caption`, and keep both characters' mouths closed in `prompt`.
4. Only modify the shots or top-level fields (`title`, `hook`, `music`, `music_volume`, `character`, `style`, `shots`, etc.) relevant to the Director's instruction; preserve unaffected shots verbatim.

DIRECTOR INSTRUCTION:
{clean_inst}

CURRENT EPISODE SPEC JSON:
{json.dumps(current_spec, ensure_ascii=False, indent=2)}

Reply ONLY with valid JSON matching this exact wrapper structure:
{{
  "change_summary": "1-2 concise sentences summarizing exactly what was updated in the story spec",
  "spec": {{ ...full updated episode spec JSON... }}
}}"""

    gclient = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
    resp = gclient.models.generate_content(
        model=refine_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.5,
            thinking_config=types.ThinkingConfig(thinking_level="LOW"),
        ),
    )
    parsed = json.loads(resp.text or "{}")
    new_spec = parsed.get("spec") if isinstance(parsed, dict) and isinstance(parsed.get("spec"), dict) else parsed
    summary = (
        str(parsed.get("change_summary") or "").strip()
        if isinstance(parsed, dict)
        else ""
    ) or "Updated episode story spec with Gemini 4 Neon."

    saved = save_episode_story_spec(episode_key, new_spec)
    saved["change_summary"] = summary
    return saved


def list_episode_takes(episode_key: str) -> dict[str, Any]:
    """List all rendered takes across all tries/runs for every shot of an episode, with Try grouping, eval scores & active flag."""
    import base64
    import datetime as _dt
    import hashlib
    import re as _re

    client = _bq()
    clean_key = str(episode_key or "").strip()
    if clean_key.startswith("bigquery:"):
        clean_key = clean_key.split(":", 1)[1]
    stem_guess = pathlib.Path(clean_key).stem

    ep_id = stem_guess
    src_stem = stem_guess
    shot_count = 4
    ep_title = stem_guess
    ep_status = ""
    youtube_url = ""
    youtube_video_id = ""
    try:
        rows = list(
            client.query(
                f"""
                SELECT episode_id, COALESCE(full_title, title, episode_id) AS title,
                       source_json, shot_count, status, youtube_url, youtube_video_id
                FROM {_table('episodes')}
                WHERE source_json = @key
                   OR source_json LIKE @like_stem
                   OR episode_id = @key
                   OR episode_id = @clean_key
                   OR episode_id = @stem
                LIMIT 1
                """,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("key", "STRING", episode_key),
                        bigquery.ScalarQueryParameter("like_stem", "STRING", f"%/{stem_guess}.json"),
                        bigquery.ScalarQueryParameter("clean_key", "STRING", clean_key),
                        bigquery.ScalarQueryParameter("stem", "STRING", stem_guess),
                    ]
                ),
            ).result()
        )
        if rows:
            ep_id = str(rows[0]["episode_id"] or stem_guess)
            ep_title = str(rows[0]["title"] or ep_id)
            ep_status = str(rows[0]["status"] or "").strip()
            youtube_url = str(rows[0]["youtube_url"] or "").strip()
            youtube_video_id = str(rows[0]["youtube_video_id"] or "").strip()
            src_json = str(rows[0]["source_json"] or "").strip()
            if src_json:
                src_stem = pathlib.Path(src_json).stem
            if rows[0]["shot_count"]:
                shot_count = int(rows[0]["shot_count"])
    except Exception:
        pass

    sc = storage.Client(project=PROJECT_ID)
    promoted_by_shot: dict[int, dict[str, Any]] = {}
    raw_takes_by_shot: dict[int, dict[int, dict[str, Any]]] = {i: {} for i in range(1, shot_count + 1)}

    shot_pat = _re.compile(rf"^output/{_re.escape(src_stem)}/shot(\d+)\.mp4$", _re.IGNORECASE)
    take_pat = _re.compile(rf"^output/{_re.escape(src_stem)}/takes/shot(\d+)_take(\d+)\.mp4$", _re.IGNORECASE)

    try:
        for blob in sc.list_blobs(GCS_BUCKET, prefix=f"output/{src_stem}/"):
            m_sh = shot_pat.match(blob.name)
            if m_sh:
                sn = int(m_sh.group(1))
                promoted_by_shot[sn] = {
                    "uri": f"gs://{GCS_BUCKET}/{blob.name}",
                    "md5": blob.md5_hash or "",
                    "generation": str(blob.generation or ""),
                }
                raw_takes_by_shot.setdefault(sn, {})
                continue
            m_tk = take_pat.match(blob.name)
            if m_tk:
                sn = int(m_tk.group(1))
                tnum = int(m_tk.group(2))
                raw_takes_by_shot.setdefault(sn, {})[tnum] = {
                    "take_number": tnum,
                    "name": pathlib.Path(blob.name).name,
                    "uri": f"gs://{GCS_BUCKET}/{blob.name}",
                    "size_bytes": int(blob.size or 0),
                    "md5": blob.md5_hash or "",
                    "updated_ts": blob.updated.timestamp() if blob.updated else None,
                    "updated_at": blob.updated.isoformat() if blob.updated else None,
                }
    except Exception:
        pass

    # Localhost fallback: also surface takes currently written on local disk before/during GCS upload
    if not os.environ.get("K_SERVICE"):
        pipeline_root = pathlib.Path(__file__).resolve().parent.parent / "pipeline"
        local_out = pipeline_root / "output" / src_stem
        if local_out.exists():
            for sh_file in local_out.glob("shot*.mp4"):
                m_loc_sh = _re.match(r"^shot(\d+)\.mp4$", sh_file.name, _re.IGNORECASE)
                if m_loc_sh:
                    sn = int(m_loc_sh.group(1))
                    if sn not in promoted_by_shot:
                        md5_b64 = base64.b64encode(hashlib.md5(sh_file.read_bytes()).digest()).decode("ascii")
                        promoted_by_shot[sn] = {
                            "uri": f"output/{src_stem}/{sh_file.name}",
                            "md5": md5_b64,
                            "generation": str(int(sh_file.stat().st_mtime)),
                        }
            local_takes_dir = local_out / "takes"
            if local_takes_dir.exists():
                for tk_file in local_takes_dir.glob("shot*_take*.mp4"):
                    m_loc_tk = _re.match(r"^shot(\d+)_take(\d+)\.mp4$", tk_file.name, _re.IGNORECASE)
                    if not m_loc_tk:
                        continue
                    sn = int(m_loc_tk.group(1))
                    tnum = int(m_loc_tk.group(2))
                    if tnum in raw_takes_by_shot.setdefault(sn, {}):
                        continue
                    st_stat = tk_file.stat()
                    dt_utc = _dt.datetime.fromtimestamp(st_stat.st_mtime, tz=_dt.timezone.utc)
                    raw_takes_by_shot[sn][tnum] = {
                        "take_number": tnum,
                        "name": tk_file.name,
                        "uri": f"output/{src_stem}/takes/{tk_file.name}",
                        "size_bytes": int(st_stat.st_size or 0),
                        "md5": base64.b64encode(hashlib.md5(tk_file.read_bytes()).digest()).decode("ascii"),
                        "updated_ts": st_stat.st_mtime,
                        "updated_at": dt_utc.isoformat(),
                    }

    # Attach latest 4-stage video_eval scores & verdicts from BigQuery (matched by URI or filename)
    eval_by_uri: dict[str, dict[str, Any]] = {}
    eval_by_fname: dict[str, dict[str, Any]] = {}
    try:
        like_prefix = f"gs://{GCS_BUCKET}/output/{src_stem}/takes/%"
        eval_rows = client.query(
            f"""
            SELECT video_gcs_uri, verdict, overall_score_0_10, verdict_reason, created_at
            FROM {_table('video_eval_runs')}
            WHERE video_gcs_uri LIKE @pfx
            ORDER BY created_at DESC
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("pfx", "STRING", like_prefix)]
            ),
        ).result()
        for r in eval_rows:
            v_uri = str(r["video_gcs_uri"] or "")
            if v_uri and v_uri not in eval_by_uri:
                entry = {
                    "verdict": str(r["verdict"] or ""),
                    "score_0_10": round(float(r["overall_score_0_10"]), 2) if r["overall_score_0_10"] is not None else None,
                    "reason": str(r["verdict_reason"] or ""),
                    "eval_ts": r["created_at"].timestamp() if r["created_at"] else None,
                }
                eval_by_uri[v_uri] = entry
                eval_by_fname.setdefault(pathlib.Path(v_uri).name, entry)
    except Exception:
        pass

    shots_out: dict[str, dict[str, Any]] = {}
    for sn in sorted(raw_takes_by_shot):
        prom = promoted_by_shot.get(sn) or {}
        prom_md5 = prom.get("md5") or ""
        prom_uri = prom.get("uri") or ""
        prom_gen = prom.get("generation") or ""
        active_take_uri = ""
        active_take_number: int | None = None

        # Cluster chronological takes (take1, take2, ...) into Try batches (Try 1, Try 2, ..., Try M)
        asc_takes = [raw_takes_by_shot[sn][k] for k in sorted(raw_takes_by_shot[sn])]
        try_by_tnum: dict[int, int] = {}
        cur_try = 0
        prev_ts: float | None = None
        same_try_count = 0
        for tk in asc_takes:
            ev_meta = eval_by_uri.get(tk["uri"]) or eval_by_fname.get(tk["name"]) or {}
            ts = tk.get("updated_ts") or ev_meta.get("eval_ts")
            if cur_try == 0:
                cur_try = 1
                same_try_count = 1
            elif ts is not None and prev_ts is not None:
                # Veo takes within the same Try finish within ~1-4 min; QA + rewrite + next Try takes >4 min
                if abs(ts - prev_ts) > 240 or same_try_count >= 4:
                    cur_try += 1
                    same_try_count = 1
                else:
                    same_try_count += 1
            else:
                if same_try_count >= 2:
                    cur_try += 1
                    same_try_count = 1
                else:
                    same_try_count += 1
            if ts is not None:
                prev_ts = ts
            try_by_tnum[int(tk["take_number"])] = cur_try
        total_tries = cur_try

        enriched: list[dict[str, Any]] = []
        for tk in reversed(asc_takes):
            tnum = int(tk["take_number"])
            ev_info = eval_by_uri.get(tk["uri"]) or eval_by_fname.get(tk["name"]) or {}
            is_act = bool(prom_md5 and tk["md5"] and tk["md5"] == prom_md5)
            if is_act and not active_take_uri:
                active_take_uri = tk["uri"]
                active_take_number = tnum
            t_try = try_by_tnum.get(tnum, 1)
            tk_uri = str(tk["uri"] or "")
            if tk_uri.startswith(f"gs://{GCS_BUCKET}/"):
                tk_bpath = tk_uri[len(f"gs://{GCS_BUCKET}/") :]
                tk_url = _proxy_media_url(GCS_BUCKET, tk_bpath)
            else:
                tk_url = f"/api/local-media?path={urllib.parse.quote(tk_uri, safe='')}"
            enriched.append(
                {
                    "take_number": tnum,
                    "try_number": t_try,
                    "is_latest_try": t_try == total_tries,
                    "name": tk["name"],
                    "uri": tk_uri,
                    "url": tk_url,
                    "size_bytes": int(tk.get("size_bytes") or 0),
                    "is_active": is_act,
                    "score_0_10": ev_info.get("score_0_10"),
                    "verdict": ev_info.get("verdict") or "",
                    "reason": ev_info.get("reason") or "",
                    "updated_at": tk["updated_at"],
                }
            )

        shots_out[str(sn)] = {
            "shot_number": sn,
            "promoted_uri": prom_uri,
            "promoted_generation": prom_gen,
            "active_take_uri": active_take_uri,
            "active_take_number": active_take_number,
            "take_count": len(enriched),
            "total_tries": total_tries,
            "takes": enriched,
        }

    is_locked = ep_status.lower() in {"final", "locked", "shipped"}
    is_youtube_published = bool(youtube_url or youtube_video_id)
    unused_take_count = 0
    unused_bytes = 0
    for s_info in shots_out.values():
        if not s_info.get("promoted_uri"):
            continue
        takes_list = s_info.get("takes") or []
        if not takes_list:
            continue
        kept_uri = s_info.get("active_take_uri") or takes_list[0].get("uri")
        for tk in takes_list:
            if tk.get("uri") != kept_uri:
                unused_take_count += 1
                unused_bytes += int(tk.get("size_bytes") or 0)

    return {
        "episode_id": ep_id,
        "title": ep_title,
        "stem": src_stem,
        "status": ep_status,
        "is_locked": is_locked,
        "youtube_url": youtube_url or (f"https://www.youtube.com/shorts/{youtube_video_id}" if youtube_video_id else ""),
        "youtube_video_id": youtube_video_id,
        "can_purge_unused_takes": bool(is_locked and is_youtube_published),
        "unused_take_count": unused_take_count,
        "unused_bytes": unused_bytes,
        "shots": shots_out,
    }


def purge_unused_episode_takes(episode_key: str, *, dry_run: bool = False) -> dict[str, Any]:
    """Delete unused old shot takes after an episode is locked AND published to YouTube.

    Always preserves:
      - output/<stem>/shot01..04.mp4 (promoted active shots)
      - output/<stem>/*_hook.mp4 / *_captioned.mp4 / *_nomusic.mp4 / *.srt / music_options / refs
      - The active take in output/<stem>/takes/ for each shot (or top/newest 1 take if MD5 differed)
    """
    info = list_episode_takes(episode_key)
    ep_id = str(info.get("episode_id") or episode_key)
    src_stem = str(info.get("stem") or "")
    if not info.get("is_locked") or not info.get("youtube_url"):
        raise ValueError(
            f"Episode {ep_id} must be locked (status='final') and pushed to YouTube before purging unused takes "
            f"(current status={info.get('status')!r}, youtube_url={info.get('youtube_url')!r})."
        )
    if not src_stem or "/" in src_stem or ".." in src_stem:
        raise ValueError(f"Invalid episode stem for {ep_id!r}: {src_stem!r}")

    kept_takes: list[dict[str, Any]] = []
    unused_takes: list[dict[str, Any]] = []
    for sn_str, s_info in sorted((info.get("shots") or {}).items(), key=lambda kv: int(kv[0])):
        sn = int(sn_str)
        takes_list = s_info.get("takes") or []
        if not takes_list:
            continue
        # Never purge a shot that does not have a promoted shotNN.mp4 safely stored
        if not s_info.get("promoted_uri"):
            for tk in takes_list:
                kept_takes.append({"shot_number": sn, "take_number": tk["take_number"], "uri": tk["uri"], "reason": "no_promoted_shot"})
            continue
        kept_uri = s_info.get("active_take_uri") or takes_list[0].get("uri")
        for tk in takes_list:
            if tk.get("uri") == kept_uri:
                kept_takes.append(
                    {
                        "shot_number": sn,
                        "take_number": tk["take_number"],
                        "uri": tk["uri"],
                        "score_0_10": tk.get("score_0_10"),
                    }
                )
            else:
                unused_takes.append(
                    {
                        "shot_number": sn,
                        "take_number": tk["take_number"],
                        "name": tk["name"],
                        "uri": tk["uri"],
                        "size_bytes": int(tk.get("size_bytes") or 0),
                    }
                )

    total_bytes = sum(int(t.get("size_bytes") or 0) for t in unused_takes)
    if dry_run or not unused_takes:
        return {
            "dry_run": dry_run,
            "episode_id": ep_id,
            "title": info.get("title") or ep_id,
            "stem": src_stem,
            "youtube_url": info.get("youtube_url") or "",
            "unused_count": len(unused_takes),
            "unused_bytes": total_bytes,
            "deleted_count": 0,
            "deleted_bytes": 0,
            "kept_takes": kept_takes,
            "unused_uris": [t["uri"] for t in unused_takes],
        }

    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)
    prefix_check = f"gs://{GCS_BUCKET}/output/{src_stem}/takes/"

    deleted_uris: list[str] = []
    deleted_bytes = 0
    errors: list[str] = []

    def _del_one(tk: dict[str, Any]) -> tuple[str | None, int, str | None]:
        uri = str(tk.get("uri") or "")
        f_stem = pathlib.Path(str(tk.get("name") or "")).stem
        freed = 0
        try:
            if uri.startswith(prefix_check):
                blob_path = uri[len(f"gs://{GCS_BUCKET}/") :]
                blob = bucket.blob(blob_path)
                if blob.exists():
                    blob.delete()
                freed = int(tk.get("size_bytes") or 0)
                # Also remove optional QA lipcheck/dirs sidecars for this deleted take if present
                if f_stem:
                    for sfx in ("_lipcheck.jpg", "_dirs.txt"):
                        qa_blob = bucket.blob(f"output/{src_stem}/qa/{f_stem}{sfx}")
                        if qa_blob.exists():
                            qa_blob.delete()
            if not os.environ.get("K_SERVICE"):
                pipeline_root = pathlib.Path(__file__).resolve().parent.parent / "pipeline"
                loc_file = pipeline_root / "output" / src_stem / "takes" / str(tk.get("name") or "")
                if loc_file.exists() and loc_file.is_file():
                    if not freed:
                        freed = int(loc_file.stat().st_size or 0)
                    loc_file.unlink(missing_ok=True)
            return uri, freed, None
        except Exception as exc:  # noqa: BLE001
            return None, 0, f"{uri}: {exc}"

    with ThreadPoolExecutor(max_workers=min(12, max(1, len(unused_takes)))) as pool:
        for d_uri, d_bytes, err in pool.map(_del_one, unused_takes):
            if d_uri:
                deleted_uris.append(d_uri)
                deleted_bytes += d_bytes
            if err:
                errors.append(err)

    # Clean BigQuery video_eval_runs and assets rows pointing to deleted gs:// take URIs
    cleaned_bq_rows = 0
    gs_deleted = [u for u in deleted_uris if u.startswith("gs://")]
    if gs_deleted:
        bq = _bq()
        for tbl_name, col_name in (("video_eval_runs", "video_gcs_uri"), ("assets", "gcs_uri")):
            try:
                job = bq.query(
                    f"DELETE FROM {_table(tbl_name)} WHERE {col_name} IN UNNEST(@uris)",
                    job_config=bigquery.QueryJobConfig(
                        query_parameters=[bigquery.ArrayQueryParameter("uris", "STRING", gs_deleted)]
                    ),
                )
                job.result()
                cleaned_bq_rows += int(job.num_dml_affected_rows or 0)
            except Exception:
                pass

    return {
        "dry_run": False,
        "episode_id": ep_id,
        "title": info.get("title") or ep_id,
        "stem": src_stem,
        "youtube_url": info.get("youtube_url") or "",
        "unused_count": 0,
        "unused_bytes": 0,
        "deleted_count": len(deleted_uris),
        "deleted_bytes": deleted_bytes,
        "deleted_uris": deleted_uris,
        "kept_takes": kept_takes,
        "cleaned_bq_rows": cleaned_bq_rows,
        "errors": errors,
    }


def _resolve_episode_refs_info(episode_key: str) -> tuple[str, str, str, int]:
    """Return (ep_id, src_stem, refs_folder, shot_count) for an episode key."""
    client = _bq()
    clean_key = str(episode_key or "").strip()
    if clean_key.startswith("bigquery:"):
        clean_key = clean_key.split(":", 1)[1]
    stem_guess = pathlib.Path(clean_key).stem

    ep_id = stem_guess
    src_stem = stem_guess
    refs_folder = f"refs_{stem_guess}"
    shot_count = 4
    try:
        rows = list(
            client.query(
                f"""
                SELECT episode_id, source_json, refs_gcs_prefix, shot_count
                FROM {_table('episodes')}
                WHERE source_json = @key OR episode_id = @key OR episode_id = @clean_key OR episode_id = @stem
                LIMIT 1
                """,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("key", "STRING", episode_key),
                        bigquery.ScalarQueryParameter("clean_key", "STRING", clean_key),
                        bigquery.ScalarQueryParameter("stem", "STRING", stem_guess),
                    ]
                ),
            ).result()
        )
        if rows:
            r0 = rows[0]
            ep_id = str(r0["episode_id"] or stem_guess)
            src_json = str(r0["source_json"] or "").strip()
            if src_json:
                src_stem = pathlib.Path(src_json).stem
            refs_pfx = str(r0["refs_gcs_prefix"] or "").strip().rstrip("/")
            if refs_pfx:
                refs_folder = refs_pfx.split("/")[-1]
            else:
                refs_folder = f"refs_{ep_id}"
            if r0["shot_count"]:
                shot_count = int(r0["shot_count"])
    except Exception:
        pass
    return ep_id, src_stem, refs_folder, shot_count


def list_episode_keyframe_sets(episode_key: str) -> dict[str, Any]:
    """List all versioned starting-frame + k0..kN sets in GCS refs/<dir>/sets/v*, auto-archiving v1 if needed."""
    ep_id, src_stem, refs_folder, shot_count = _resolve_episode_refs_info(episode_key)
    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)

    active_blobs: dict[str, storage.Blob] = {}
    try:
        for blob in bucket.list_blobs(prefix=f"refs/{refs_folder}/", delimiter="/"):
            fname = pathlib.Path(blob.name).name.lower()
            if fname == "opening.png" or (fname.startswith("k") and fname.endswith(".png") and fname[1:2].isdigit()):
                active_blobs[fname] = blob
    except Exception:
        pass

    sets_raw: dict[int, dict[str, Any]] = {}
    try:
        for sblob in bucket.list_blobs(prefix=f"refs/{refs_folder}/sets/"):
            rel = sblob.name[len(f"refs/{refs_folder}/sets/") :]
            parts = rel.split("/")
            if len(parts) != 2 or not (parts[0].lower().startswith("v") and parts[0][1:].isdigit()):
                continue
            vnum = int(parts[0][1:])
            entry = sets_raw.setdefault(
                vnum,
                {
                    "set_id": f"v{vnum}",
                    "set_number": vnum,
                    "created_at": None,
                    "note": "",
                    "label": f"Set #{vnum}",
                    "frames": {},
                    "md5s": {},
                },
            )
            fname = parts[1].lower()
            if fname == "meta.json":
                try:
                    meta = json.loads(sblob.download_as_text(encoding="utf-8"))
                    entry["created_at"] = meta.get("created_at") or entry["created_at"]
                    entry["note"] = str(meta.get("note") or "")
                    entry["label"] = str(meta.get("label") or entry["label"])
                except Exception:
                    pass
            elif fname == "opening.png" or (fname.startswith("k") and fname.endswith(".png") and fname[1:2].isdigit()):
                key = fname[: -len(".png")]  # 'opening', 'k0', 'k1', ...
                entry["frames"][key] = f"gs://{GCS_BUCKET}/{sblob.name}"
                entry["md5s"][fname] = sblob.md5_hash or ""
                if not entry["created_at"] and sblob.updated:
                    entry["created_at"] = sblob.updated.isoformat()
    except Exception:
        pass

    # Lazily snapshot current active frames as v1 so existing episodes immediately show Set #1 before any regen
    if active_blobs and not sets_raw:
        try:
            now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
            frames_map: dict[str, str] = {}
            md5_map: dict[str, str] = {}
            for fname, ablob in sorted(active_blobs.items()):
                dest_name = f"refs/{refs_folder}/sets/v1/{fname}"
                copied = bucket.copy_blob(ablob, bucket, dest_name)
                key = fname[: -len(".png")]
                frames_map[key] = f"gs://{GCS_BUCKET}/{dest_name}"
                md5_map[fname] = copied.md5_hash or ablob.md5_hash or ""
            meta = {
                "set_id": "v1",
                "set_number": 1,
                "created_at": now_iso,
                "note": "",
                "label": "Original",
                "frame_names": sorted(active_blobs.keys()),
            }
            bucket.blob(f"refs/{refs_folder}/sets/v1/meta.json").upload_from_string(
                json.dumps(meta, indent=2, ensure_ascii=False),
                content_type="application/json",
            )
            sets_raw[1] = {
                "set_id": "v1",
                "set_number": 1,
                "created_at": now_iso,
                "note": "",
                "label": "Original",
                "frames": frames_map,
                "md5s": md5_map,
            }
        except Exception:
            pass

    active_frames_out: dict[str, str] = {}
    per_frame_active_set: dict[str, str] = {}
    for fname, ablob in active_blobs.items():
        key = fname[: -len(".png")]
        active_frames_out[key] = f"gs://{GCS_BUCKET}/{ablob.name}"
        amd5 = ablob.md5_hash or ""
        if amd5:
            for vnum in sorted(sets_raw.keys(), reverse=True):
                if sets_raw[vnum]["md5s"].get(fname) == amd5:
                    per_frame_active_set[key] = f"v{vnum}"
                    break

    active_set_id = ""
    sets_list: list[dict[str, Any]] = []
    for vnum in sorted(sets_raw.keys(), reverse=True):
        s = sets_raw[vnum]
        md5s = s["md5s"]
        compare_fnames = [fn for fn in active_blobs if fn in md5s]
        is_full_match = bool(compare_fnames) and all(
            (active_blobs[fn].md5_hash or "") == md5s[fn] for fn in compare_fnames
        )
        if is_full_match and not active_set_id:
            active_set_id = s["set_id"]
        sets_list.append(
            {
                "set_id": s["set_id"],
                "set_number": s["set_number"],
                "label": s["label"],
                "note": s["note"],
                "created_at": s["created_at"],
                "is_active": is_full_match,
                "frames": s["frames"],
            }
        )

    return {
        "episode_id": ep_id,
        "stem": src_stem,
        "refs_folder": refs_folder,
        "shot_count": shot_count,
        "active_set_id": active_set_id,
        "active_frames": active_frames_out,
        "per_frame_active_set": per_frame_active_set,
        "sets": sets_list,
    }


def select_episode_keyframes(
    episode_key: str,
    set_id: str,
    frame_key: str | None = None,
) -> dict[str, Any]:
    """Promote a saved keyframe set (or a single frame like 'k2' / 'k0' from that set) to active in GCS & locally."""
    clean_set = str(set_id or "").strip().lower()
    if not re.match(r"^v\d+$", clean_set):
        raise ValueError(f"Invalid keyframe set_id: {set_id!r}")

    clean_frame = str(frame_key or "").strip().lower()
    if clean_frame and not re.match(r"^(opening|k\d+)$", clean_frame):
        raise ValueError(f"Invalid frame_key: {frame_key!r}")

    ep_id, src_stem, refs_folder, shot_count = _resolve_episode_refs_info(episode_key)
    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)

    if clean_frame:
        target_fnames = ["k0.png", "opening.png"] if clean_frame in {"k0", "opening"} else [f"{clean_frame}.png"]
    else:
        target_fnames = ["opening.png"] + [f"k{i}.png" for i in range(0, shot_count + 1)]

    copied_fnames: list[str] = []
    pipeline_root = pathlib.Path(__file__).resolve().parent.parent / "pipeline"
    local_refs = pipeline_root / refs_folder

    for fname in target_fnames:
        src_blob = bucket.blob(f"refs/{refs_folder}/sets/{clean_set}/{fname}")
        if not src_blob.exists():
            if fname == "opening.png":
                alt = bucket.blob(f"refs/{refs_folder}/sets/{clean_set}/k0.png")
                if alt.exists():
                    src_blob = alt
                else:
                    continue
            else:
                continue
        dest_blob_name = f"refs/{refs_folder}/{fname}"
        bucket.copy_blob(src_blob, bucket, dest_blob_name)
        copied_fnames.append(fname)
        if local_refs.exists():
            try:
                bucket.blob(dest_blob_name).download_to_filename(str(local_refs / fname))
            except Exception:
                pass

    if not copied_fnames:
        raise ValueError(f"No keyframe images found in {refs_folder}/sets/{clean_set}")

    # Ensure episode_working.json points shots 1..N at refs/<refs_folder>/k0..kN.png
    try:
        spec_bundle = get_bq_episode_spec(ep_id)
        if spec_bundle and isinstance(spec_bundle.get("spec"), dict):
            ep_spec = dict(spec_bundle["spec"])
            ep_spec["refs"] = refs_folder
            for idx, sh in enumerate(ep_spec.get("shots") or [], start=1):
                if isinstance(sh, dict):
                    sh["first_frame"] = f"{refs_folder}/k{idx - 1}.png"
                    sh["last_frame"] = f"{refs_folder}/k{idx}.png"
            payload_str = json.dumps(ep_spec, indent=2, ensure_ascii=False)
            bucket.blob(f"output/{src_stem}/episode_working.json").upload_from_string(
                payload_str,
                content_type="application/json",
            )
            local_working = pipeline_root / "output" / src_stem / f"{src_stem}.json"
            if local_working.parent.exists():
                local_working.write_text(payload_str, encoding="utf-8")
    except Exception:
        pass

    return list_episode_keyframe_sets(ep_id)


def get_episode_eval_summary(episode_key: str) -> dict[str, Any]:
    """Return latest episode-level 4-stage video_eval issues, failed gates, and recommendations for FINAL_GATE approval."""
    ep_id, src_stem, _, _ = _resolve_episode_refs_info(episode_key)
    client = _bq()
    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)

    row: dict[str, Any] | None = None
    try:
        rows = list(
            client.query(
                f"""
                SELECT
                  run_id, entity_id, mode, verdict, verdict_reason,
                  overall_score_0_10, confidence,
                  calibrated_gates_json, rewrite_instructions_json,
                  report_gcs_uri, created_at
                FROM {_table('video_eval_runs')}
                WHERE shot_number IS NULL
                  AND (
                    LOWER(entity_id) IN (LOWER(@ep_id), LOWER(@stem))
                    OR video_gcs_uri LIKE @uri_like
                  )
                ORDER BY created_at DESC
                LIMIT 1
                """,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("ep_id", "STRING", ep_id),
                        bigquery.ScalarQueryParameter("stem", "STRING", src_stem),
                        bigquery.ScalarQueryParameter("uri_like", "STRING", f"%/{src_stem}/%"),
                    ]
                ),
            ).result()
        )
        if rows:
            row = _serialize_row(rows[0])
    except Exception:
        row = None

    sev_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}

    def _parse_json_field(val: Any) -> Any:
        if isinstance(val, (list, dict)):
            return val
        if isinstance(val, str) and val.strip():
            try:
                return json.loads(val)
            except Exception:
                return None
        return None

    if row:
        report: dict[str, Any] = {}
        rep_uri = str(row.get("report_gcs_uri") or "")
        if rep_uri.startswith("gs://"):
            try:
                bname, _, bpath = rep_uri[5:].partition("/")
                report = json.loads(sc.bucket(bname).blob(bpath).download_as_text(encoding="utf-8"))
            except Exception:
                report = {}

        verdict = str(report.get("verdict") or row.get("verdict") or "").upper()
        score = report.get("overall_score_0_10")
        if score is None:
            score = row.get("overall_score_0_10")
        confidence = report.get("confidence")
        if confidence is None:
            confidence = row.get("confidence")
        verdict_reason = str(report.get("verdict_reason") or row.get("verdict_reason") or "").strip()

        raw_gates = report.get("calibrated_gates") or _parse_json_field(row.get("calibrated_gates_json")) or []
        failed_gates: list[dict[str, Any]] = []
        if isinstance(raw_gates, list):
            for g in raw_gates:
                if isinstance(g, dict) and g.get("passed") is False:
                    failed_gates.append(
                        {
                            "id": str(g.get("id") or ""),
                            "description": str(g.get("description") or g.get("id") or ""),
                            "probability": g.get("probability"),
                        }
                    )

        raw_issues = report.get("issues") if isinstance(report.get("issues"), list) else []
        norm_issues: list[dict[str, Any]] = []
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for iss in raw_issues:
            if not isinstance(iss, dict):
                continue
            sev = str(iss.get("severity") or "medium").lower()
            if sev not in counts:
                sev = "medium"
            counts[sev] += 1
            s0 = iss.get("start_s")
            s1 = iss.get("end_s")
            tr = f"{float(s0):.1f}s–{float(s1):.1f}s" if s0 is not None and s1 is not None else ""
            norm_issues.append(
                {
                    "severity": sev,
                    "dimension": str(iss.get("dimension") or ""),
                    "time_range": tr,
                    "title": str(iss.get("title") or "").strip(),
                    "description": str(iss.get("description") or "").strip(),
                    "suggested_fix": str(iss.get("suggested_fix") or "").strip(),
                }
            )
        norm_issues.sort(key=lambda x: (sev_rank.get(x["severity"], 9), x["time_range"]))

        recs_raw = (
            report.get("rewrite_instructions")
            or _parse_json_field(row.get("rewrite_instructions_json"))
            or []
        )
        recommendations: list[str] = []
        seen_rec: set[str] = set()
        if isinstance(recs_raw, list):
            for item in recs_raw:
                txt = str(item or "").strip()
                if txt and txt.lower() not in seen_rec:
                    seen_rec.add(txt.lower())
                    recommendations.append(txt)
        for iss in norm_issues:
            if iss["severity"] in {"critical", "high"} and iss["suggested_fix"]:
                fix = iss["suggested_fix"]
                if fix.lower() not in seen_rec and not any(fix[:40].lower() in r.lower() for r in recommendations):
                    seen_rec.add(fix.lower())
                    prefix = f"[{iss['time_range']}] " if iss["time_range"] else ""
                    recommendations.append(f"{prefix}{fix}")

        if failed_gates or counts["critical"] > 0 or verdict == "FAIL":
            guidance = "REVISE"
        elif verdict == "PASS" and counts["high"] == 0:
            guidance = "APPROVE"
        else:
            guidance = "REVIEW_CAREFULLY"

        return {
            "available": True,
            "source": "video_eval",
            "episode_id": ep_id,
            "run_id": row.get("run_id"),
            "verdict": verdict,
            "overall_score_0_10": float(score) if score is not None else None,
            "confidence": float(confidence) if confidence is not None else None,
            "verdict_reason": verdict_reason,
            "approval_guidance": guidance,
            "failed_gates": failed_gates,
            "issue_counts": counts,
            "total_issues": len(norm_issues),
            "issues": norm_issues[:6],
            "recommendations": recommendations[:4],
            "created_at": row.get("created_at"),
        }

    # Fallback: check output/<stem>/gemini_review.json in GCS
    rev_blob = bucket.blob(f"output/{src_stem}/gemini_review.json")
    if rev_blob.exists():
        try:
            rev = json.loads(rev_blob.download_as_text(encoding="utf-8"))
            score = rev.get("score_out_of_10")
            verdict = "PASS" if (score is not None and float(score) >= 7.0) else "RETRY"
            counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
            norm_issues = []
            recommendations = []
            for iss in rev.get("issues") or []:
                if not isinstance(iss, dict):
                    continue
                sev = str(iss.get("severity") or "medium").lower()
                if sev not in counts:
                    sev = "medium"
                counts[sev] += 1
                fix = str(iss.get("suggested_fix") or "").strip()
                norm_issues.append(
                    {
                        "severity": sev,
                        "dimension": str(iss.get("category") or ""),
                        "time_range": str(iss.get("time") or ""),
                        "title": str(iss.get("category") or f"Shot {iss.get('shot', '')}").strip(),
                        "description": str(iss.get("issue") or "").strip(),
                        "suggested_fix": fix,
                    }
                )
                if fix and sev in {"critical", "high", "medium"} and len(recommendations) < 4:
                    recommendations.append(fix)
            norm_issues.sort(key=lambda x: sev_rank.get(x["severity"], 9))
            guidance = "REVISE" if counts["critical"] > 0 else ("APPROVE" if verdict == "PASS" and counts["high"] == 0 else "REVIEW_CAREFULLY")
            return {
                "available": True,
                "source": "gemini_review",
                "episode_id": ep_id,
                "run_id": None,
                "verdict": verdict,
                "overall_score_0_10": float(score) if score is not None else None,
                "confidence": None,
                "verdict_reason": str(rev.get("overall") or "").strip(),
                "approval_guidance": guidance,
                "failed_gates": [],
                "issue_counts": counts,
                "total_issues": len(norm_issues),
                "issues": norm_issues[:6],
                "recommendations": recommendations,
                "created_at": rev_blob.updated.isoformat() if rev_blob.updated else None,
            }
        except Exception:
            pass

    return {"available": False, "episode_id": ep_id}


# ---------------------------------------------------------------------------
# Season & Episode Asset Manager (BigQuery + GCS inspection, delete & purge)
# ---------------------------------------------------------------------------

_BQ_DELETE_ALLOWLIST: dict[str, tuple[str, ...]] = {
    "seasons": ("season_id",),
    "characters": ("character_id",),
    "episodes": ("episode_id",),
    "shots": ("episode_id", "shot_number"),
    "assets": ("asset_id",),
    "qa_runs": ("run_id",),
    "video_eval_runs": ("run_id",),
}


def _categorize_blob(blob_path: str) -> str:
    low = blob_path.lower()
    if low.startswith("ideation/"):
        return "ideation"
    if low.startswith("youtube/"):
        return "youtube"
    if low.startswith("branding/"):
        return "branding"
    if low.startswith("portraits/"):
        return "portraits"
    if low.startswith("refs/"):
        return "refs"
    if low.startswith("episodes/"):
        return "spec"
    if low.startswith(("finals/", "final/")):
        return "captions" if low.endswith(".srt") else "finals"
    if low.startswith("output/"):
        if "/takes/" in low:
            return "takes"
        if "/music_options/" in low or low.endswith(("_music.mp3", ".wav", ".mp3")):
            return "music"
        if "/qa/" in low:
            return "qa"
        if low.endswith(".srt"):
            return "captions"
        if low.endswith(("_hook.mp4", "_captioned.mp4", "_nomusic.mp4")):
            return "finals"
        if low.endswith(".json"):
            return "spec"
        return "output"
    if low.startswith("evals/"):
        return "eval"
    return "other"


def _classify_media_type(blob_path: str, content_type: str | None = None) -> str:
    low = blob_path.lower()
    ct = (content_type or "").lower()
    if low.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")) or ct.startswith("image/"):
        return "image"
    if low.endswith((".mp4", ".mov", ".webm", ".mkv")) or ct.startswith("video/"):
        return "video"
    if low.endswith((".mp3", ".wav", ".ogg", ".m4a", ".aac")) or ct.startswith("audio/"):
        return "audio"
    if low.endswith(".json") or "json" in ct:
        return "json"
    if low.endswith((".srt", ".txt", ".yaml", ".yml", ".md", ".csv")) or ct.startswith("text/"):
        return "text"
    return "other"


def _validate_bucket_uri(uri: str) -> tuple[str, str]:
    """Validate that a gs:// URI belongs to GCS_BUCKET and has a safe non-empty blob path."""
    prefix = f"gs://{GCS_BUCKET}/"
    if not uri or not uri.startswith(prefix):
        raise ValueError(f"Only URIs inside {prefix} are allowed (got {uri!r})")
    blob_path = uri[len(prefix) :].lstrip("/")
    if not blob_path or blob_path.endswith("/") or ".." in blob_path.split("/"):
        raise ValueError(f"Invalid GCS blob path: {uri!r}")
    return GCS_BUCKET, blob_path


def list_asset_scopes() -> dict[str, Any]:
    """Return available seasons and episodes from BigQuery (plus any GCS-only seasons)."""
    bq = _bq()
    gcs = storage.Client(project=PROJECT_ID)

    seasons_by_id: dict[str, dict[str, Any]] = {}
    try:
        for r in bq.query(
            f"""
            SELECT season_id, season_number, title, title_ja, status, episode_count, cover_gcs_uri
            FROM {_table('seasons')}
            ORDER BY season_number DESC, season_id DESC
            """
        ).result():
            row = _serialize_row(r)
            sid = str(row["season_id"])
            seasons_by_id[sid] = {
                "season_id": sid,
                "season_number": row.get("season_number"),
                "title": row.get("title") or sid,
                "title_ja": row.get("title_ja") or "",
                "status": row.get("status") or "",
                "episode_count": row.get("episode_count") or 0,
                "in_bq": True,
            }
    except Exception:
        pass

    # Also discover any season folders in GCS (ideation/s7/, branding/s7/, finals/s7/) not yet in BQ
    for top in ("ideation/", "branding/", "finals/", "final/"):
        try:
            it = gcs.list_blobs(GCS_BUCKET, prefix=top, delimiter="/")
            list(it)
            for pfx in it.prefixes:
                seg = pfx[len(top) :].strip("/")
                if re.fullmatch(r"s\d+[a-z]?", seg) and seg not in seasons_by_id:
                    num_m = re.search(r"\d+", seg)
                    seasons_by_id[seg] = {
                        "season_id": seg,
                        "season_number": int(num_m.group(0)) if num_m else 0,
                        "title": f"Season {seg.upper()} (GCS only)",
                        "title_ja": "",
                        "status": "GCS_ONLY",
                        "episode_count": 0,
                        "in_bq": False,
                    }
        except Exception:
            pass

    episodes: list[dict[str, Any]] = []
    try:
        for r in bq.query(
            f"""
            SELECT
              episode_id,
              season_id,
              season_number,
              episode_number,
              slug,
              COALESCE(full_title, title, episode_id) AS title,
              status,
              source_json,
              refs_gcs_prefix,
              first_frame_gcs_uri,
              final_gcs_uri,
              srt_gcs_uri
            FROM {_table('episodes')}
            ORDER BY season_number DESC, episode_number ASC, episode_id ASC
            """
        ).result():
            episodes.append(_serialize_row(r))
    except Exception:
        pass

    seasons_sorted = sorted(
        seasons_by_id.values(),
        key=lambda s: (int(s.get("season_number") or 0), str(s.get("season_id") or "")),
        reverse=True,
    )
    return {
        "seasons": seasons_sorted,
        "episodes": episodes,
        "bucket": GCS_BUCKET,
        "dataset": f"{PROJECT_ID}.{BQ_DATASET}",
    }


def _episode_match_tokens(ep: dict[str, Any]) -> tuple[set[str], str]:
    """Return lowercase filename/path match tokens and canonical sXeYY code for an episode."""
    ep_id = str(ep.get("episode_id") or "").strip()
    season_id = str(ep.get("season_id") or "").strip()
    ep_num = ep.get("episode_number")
    src_json = str(ep.get("source_json") or "").strip()
    stem = pathlib.Path(src_json).stem if src_json else ""

    code = ""
    if season_id and ep_num is not None:
        code = f"{season_id}e{int(ep_num):02d}".lower()
    elif ep_id:
        m = re.search(r"(s\d+[a-z]?e\d{2})", ep_id.lower())
        if m:
            code = m.group(1)

    tokens: set[str] = set()
    if ep_id:
        tokens.add(ep_id.lower())
    if stem:
        tokens.add(stem.lower())
    if code:
        tokens.add(code)
    return tokens, code


def list_scoped_assets(
    season_id: str | None = None,
    episode_id: str | None = None,
) -> dict[str, Any]:
    """List all BigQuery records and GCS bucket objects associated with a season or episode."""
    if not season_id and not episode_id:
        raise ValueError("Provide either season_id or episode_id.")

    bq = _bq()
    gcs = storage.Client(project=PROJECT_ID)
    bucket = gcs.bucket(GCS_BUCKET)

    # 1. Resolve scope & query BigQuery records
    scope_type = "episode" if episode_id else "season"
    ep_rows: list[dict[str, Any]] = []
    season_rows: list[dict[str, Any]] = []
    char_rows: list[dict[str, Any]] = []
    shot_rows: list[dict[str, Any]] = []
    bq_asset_rows: list[dict[str, Any]] = []
    qa_rows: list[dict[str, Any]] = []
    eval_rows: list[dict[str, Any]] = []

    if episode_id:
        cfg = bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("episode_id", "STRING", episode_id)]
        )
        ep_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('episodes')} WHERE episode_id = @episode_id",
                job_config=cfg,
            ).result()
        ]
        if ep_rows and not season_id:
            season_id = str(ep_rows[0].get("season_id") or "")
        elif not season_id:
            m = re.search(r"(s\d+[a-z]?)e\d{2}", episode_id.lower())
            if m:
                season_id = m.group(1)
    elif season_id:
        cfg = bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("season_id", "STRING", season_id)]
        )
        season_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('seasons')} WHERE season_id = @season_id",
                job_config=cfg,
            ).result()
        ]
        char_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('characters')} WHERE @season_id IN UNNEST(season_codes) ORDER BY name ASC",
                job_config=cfg,
            ).result()
        ]
        ep_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('episodes')} WHERE season_id = @season_id ORDER BY episode_number ASC, episode_id ASC",
                job_config=cfg,
            ).result()
        ]

    ep_ids: list[str] = [str(e["episode_id"]) for e in ep_rows if e.get("episode_id")]
    if episode_id and episode_id not in ep_ids:
        ep_ids.append(episode_id)

    # Also collect stem/source_json variants for matching qa_runs & video_eval_runs
    ep_entity_ids: set[str] = set(ep_ids)
    for e in ep_rows:
        src = str(e.get("source_json") or "")
        if src:
            ep_entity_ids.add(pathlib.Path(src).stem)

    if episode_id:
        ep_cfg = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ArrayQueryParameter("ep_ids", "STRING", list(ep_entity_ids)),
                bigquery.ScalarQueryParameter("episode_id", "STRING", episode_id),
            ]
        )
        shot_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('shots')} WHERE episode_id = @episode_id ORDER BY shot_number ASC",
                job_config=ep_cfg,
            ).result()
        ]
        bq_asset_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('assets')} WHERE episode_id = @episode_id ORDER BY kind, gcs_uri",
                job_config=ep_cfg,
            ).result()
        ]
        qa_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('qa_runs')} WHERE episode_id IN UNNEST(@ep_ids) ORDER BY created_at DESC LIMIT 200",
                job_config=ep_cfg,
            ).result()
        ]
    elif season_id:
        s_cfg = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("season_id", "STRING", season_id),
                bigquery.ArrayQueryParameter("ep_ids", "STRING", list(ep_entity_ids) or ["__none__"]),
            ]
        )
        shot_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('shots')} WHERE season_id = @season_id OR episode_id IN UNNEST(@ep_ids) ORDER BY episode_id, shot_number ASC",
                job_config=s_cfg,
            ).result()
        ]
        bq_asset_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('assets')} WHERE season_id = @season_id OR episode_id IN UNNEST(@ep_ids) ORDER BY kind, episode_id, gcs_uri",
                job_config=s_cfg,
            ).result()
        ]
        if ep_entity_ids:
            qa_rows = [
                _serialize_row(r)
                for r in bq.query(
                    f"SELECT * FROM {_table('qa_runs')} WHERE episode_id IN UNNEST(@ep_ids) ORDER BY created_at DESC LIMIT 200",
                    job_config=s_cfg,
                ).result()
            ]

    # Collect known direct URIs from BigQuery rows so we can match video_eval_runs and direct GCS blobs
    direct_uris: set[str] = set()
    bq_asset_uris: set[str] = set()
    for sr in season_rows:
        if sr.get("cover_gcs_uri"):
            direct_uris.add(str(sr["cover_gcs_uri"]))
    for ch in char_rows:
        if ch.get("portrait_gcs_uri"):
            direct_uris.add(str(ch["portrait_gcs_uri"]))
    for ep in ep_rows:
        for fld in ("first_frame_gcs_uri", "final_gcs_uri", "srt_gcs_uri", "cover_gcs_uri"):
            if ep.get(fld):
                direct_uris.add(str(ep[fld]))
    for ar in bq_asset_rows:
        if ar.get("gcs_uri"):
            uri = str(ar["gcs_uri"])
            direct_uris.add(uri)
            bq_asset_uris.add(uri)
    for qr in qa_rows:
        if qr.get("take_gcs_uri"):
            direct_uris.add(str(qr["take_gcs_uri"]))

    # Query video_eval_runs linked to this season or episode
    try:
        ev_clauses: list[str] = []
        ev_params: list[Any] = []
        if ep_entity_ids:
            ev_clauses.append("entity_id IN UNNEST(@ep_ids)")
            ev_params.append(bigquery.ArrayQueryParameter("ep_ids", "STRING", list(ep_entity_ids)))
        if direct_uris:
            ev_clauses.append("video_gcs_uri IN UNNEST(@direct_uris)")
            ev_params.append(bigquery.ArrayQueryParameter("direct_uris", "STRING", list(direct_uris)))
        if scope_type == "season" and season_id:
            ev_clauses.append("REGEXP_CONTAINS(LOWER(video_gcs_uri), @season_pat)")
            ev_params.append(
                bigquery.ScalarQueryParameter(
                    "season_pat", "STRING", rf"(^|[/_\-]){re.escape(season_id.lower())}(e\d{{2}}|/)"
                )
            )
        if ev_clauses:
            eval_sql = f"""
                SELECT
                  run_id, source_app, entity_id, shot_number, video_gcs_uri, mode,
                  verdict, verdict_reason, overall_score_0_10, confidence,
                  report_gcs_uri, evidence_uris_json, created_at
                FROM {_table('video_eval_runs')}
                WHERE {' OR '.join(ev_clauses)}
                ORDER BY created_at DESC
                LIMIT 200
            """
            eval_rows = [
                _serialize_row(r)
                for r in bq.query(eval_sql, job_config=bigquery.QueryJobConfig(query_parameters=ev_params)).result()
            ]
            for ev in eval_rows:
                if ev.get("report_gcs_uri"):
                    direct_uris.add(str(ev["report_gcs_uri"]))
                ev_uris = _safe_json_load(ev.get("evidence_uris_json"), {})
                if isinstance(ev_uris, dict):
                    for v in ev_uris.values():
                        if isinstance(v, str) and v.startswith("gs://"):
                            direct_uris.add(v)
    except Exception:
        pass

    # 2. Discover GCS bucket objects related to the scope (in parallel)
    gcs_assets_by_uri: dict[str, dict[str, Any]] = {}

    def _blob_to_asset(blob: storage.Blob, assoc_ep_id: str | None = None) -> dict[str, Any]:
        uri = f"gs://{blob.bucket.name}/{blob.name}"
        ct = blob.content_type or mimetypes.guess_type(blob.name)[0] or "application/octet-stream"
        updated = blob.updated.isoformat() if getattr(blob, "updated", None) else None
        return {
            "gcs_uri": uri,
            "blob_path": blob.name,
            "name": blob.name.split("/")[-1],
            "category": _categorize_blob(blob.name),
            "media_type": _classify_media_type(blob.name, ct),
            "content_type": ct,
            "size_bytes": int(blob.size or 0),
            "updated_at": updated,
            "episode_id": assoc_ep_id,
            "url": _proxy_media_url(blob.bucket.name, blob.name),
            "in_bq_assets": uri in bq_asset_uris,
        }

    def _scan_prefix(prefix: str, assoc_ep_id: str | None = None, predicate: Any = None) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        try:
            for blob in bucket.list_blobs(prefix=prefix):
                if not blob.name or blob.name.endswith("/"):
                    continue
                if predicate and not predicate(blob.name):
                    continue
                found.append(_blob_to_asset(blob, assoc_ep_id=assoc_ep_id))
        except Exception:
            pass
        return found

    prefix_tasks: list[tuple[str, str | None, Any]] = []
    seen_prefixes: set[str] = set()

    def _queue_prefix(prefix: str, assoc_ep_id: str | None = None, predicate: Any = None) -> None:
        if prefix in seen_prefixes and predicate is None:
            return
        if predicate is None:
            seen_prefixes.add(prefix)
        prefix_tasks.append((prefix, assoc_ep_id, predicate))

    if scope_type == "episode":
        ep_obj = ep_rows[0] if ep_rows else {"episode_id": episode_id, "season_id": season_id}
        tokens, code = _episode_match_tokens(ep_obj)
        sid = str(ep_obj.get("season_id") or season_id or "").lower()

        def _matches_ep(name: str) -> bool:
            low = name.lower()
            return any(tok in low for tok in tokens)

        refs_pfx = _parse_gs_uri(str(ep_obj.get("refs_gcs_prefix") or ""))
        if refs_pfx and refs_pfx[0] == GCS_BUCKET:
            _queue_prefix(refs_pfx[1], assoc_ep_id=episode_id)
        if code:
            _queue_prefix(f"refs/refs_{code}", assoc_ep_id=episode_id)

        for tok in list(ep_entity_ids):
            _queue_prefix(f"output/{tok}/", assoc_ep_id=episode_id)

        _queue_prefix("episodes/", assoc_ep_id=episode_id, predicate=_matches_ep)

        if sid:
            _queue_prefix(f"finals/{sid}/", assoc_ep_id=episode_id, predicate=_matches_ep)
            _queue_prefix(f"final/{sid}/", assoc_ep_id=episode_id, predicate=_matches_ep)
            _queue_prefix(f"youtube/{sid}/", assoc_ep_id=episode_id, predicate=_matches_ep)
    else:
        sid = str(season_id or "").lower()
        season_ep_pat = re.compile(rf"(^|[/_\-]){re.escape(sid)}e\d{{2}}", re.IGNORECASE)

        _queue_prefix(f"ideation/{sid}/")
        _queue_prefix(f"youtube/{sid}/")
        _queue_prefix(f"branding/{sid}/")
        _queue_prefix(f"refs/refs_{sid}")
        _queue_prefix(f"finals/{sid}/")
        _queue_prefix(f"final/{sid}/")
        _queue_prefix("episodes/", predicate=lambda n: bool(season_ep_pat.search(n)))

        ep_tokens_lower = {t.lower() for t in ep_entity_ids if t}
        _queue_prefix(
            "output/",
            predicate=lambda n: bool(season_ep_pat.search(n))
            or any(n.lower().startswith(f"output/{t}/") for t in ep_tokens_lower),
        )

        # Any non-standard refs_gcs_prefix not covered by refs/refs_{sid}
        for ep in ep_rows:
            refs_pfx = _parse_gs_uri(str(ep.get("refs_gcs_prefix") or ""))
            if refs_pfx and refs_pfx[0] == GCS_BUCKET and not refs_pfx[1].startswith(f"refs/refs_{sid}"):
                _queue_prefix(refs_pfx[1], assoc_ep_id=str(ep.get("episode_id") or ""))

        char_prefixes: set[str] = set()
        for ch in char_rows:
            cid = str(ch.get("character_id") or "").lower()
            cname = str(ch.get("name") or "").lower()
            if cid:
                char_prefixes.add(cid)
                if "_" in cid:
                    char_prefixes.add(cid.split("_", 1)[1])
            if cname:
                char_prefixes.add(re.sub(r"[^a-z0-9]+", "_", cname).strip("_"))
        if char_prefixes:
            _queue_prefix(
                "portraits/final/",
                predicate=lambda n: any(
                    pathlib.Path(n).name.lower().startswith(f"{cp}_") or pathlib.Path(n).stem.lower() == cp
                    for cp in char_prefixes
                    if cp
                ),
            )

    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(_scan_prefix, pfx, aep, pred) for pfx, aep, pred in prefix_tasks]
        for fut in futs:
            for item in fut.result():
                gcs_assets_by_uri.setdefault(item["gcs_uri"], item)

    # Check any remaining direct gs:// URIs referenced by BigQuery rows in parallel
    missing_uris = [
        uri for uri in sorted(direct_uris)
        if uri not in gcs_assets_by_uri and uri.startswith(f"gs://{GCS_BUCKET}/")
    ]
    if missing_uris:
        def _probe_uri(uri: str) -> dict[str, Any] | None:
            parsed = _parse_gs_uri(uri)
            if not parsed or parsed[0] != GCS_BUCKET:
                return None
            blob = bucket.blob(parsed[1])
            try:
                blob.reload()
                return _blob_to_asset(blob, assoc_ep_id=episode_id)
            except Exception:
                return None

        with ThreadPoolExecutor(max_workers=12) as pool:
            for item in pool.map(_probe_uri, missing_uris[:60]):
                if item:
                    gcs_assets_by_uri.setdefault(item["gcs_uri"], item)

    gcs_assets = sorted(
        gcs_assets_by_uri.values(),
        key=lambda a: (a["category"], a["blob_path"]),
    )

    # Build BigQuery tables summary with delete key info
    bq_tables: list[dict[str, Any]] = []
    if scope_type == "season":
        bq_tables.append(
            {"table": "seasons", "key_columns": ["season_id"], "count": len(season_rows), "rows": season_rows}
        )
        bq_tables.append(
            {"table": "characters", "key_columns": ["character_id"], "count": len(char_rows), "rows": char_rows}
        )
    bq_tables.extend(
        [
            {"table": "episodes", "key_columns": ["episode_id"], "count": len(ep_rows), "rows": ep_rows},
            {"table": "shots", "key_columns": ["episode_id", "shot_number"], "count": len(shot_rows), "rows": shot_rows},
            {"table": "assets", "key_columns": ["asset_id"], "count": len(bq_asset_rows), "rows": bq_asset_rows},
            {"table": "qa_runs", "key_columns": ["run_id"], "count": len(qa_rows), "rows": qa_rows},
            {"table": "video_eval_runs", "key_columns": ["run_id"], "count": len(eval_rows), "rows": eval_rows},
        ]
    )

    category_counts: dict[str, int] = {}
    total_bytes = 0
    for item in gcs_assets:
        category_counts[item["category"]] = category_counts.get(item["category"], 0) + 1
        total_bytes += int(item.get("size_bytes") or 0)

    return {
        "scope": {
            "type": scope_type,
            "season_id": season_id,
            "episode_id": episode_id,
        },
        "summary": {
            "gcs_count": len(gcs_assets),
            "gcs_total_bytes": total_bytes,
            "bq_total_rows": sum(t["count"] for t in bq_tables),
            "category_counts": category_counts,
        },
        "gcs_assets": gcs_assets,
        "bq_tables": bq_tables,
    }


def delete_assets(
    gcs_uris: list[str] | None = None,
    bq_deletes: list[dict[str, Any]] | None = None,
    clean_bq_refs: bool = True,
) -> dict[str, Any]:
    """Delete specific GCS objects and/or BigQuery rows (strictly allowlisted)."""
    gcs = storage.Client(project=PROJECT_ID)
    bq = _bq()

    deleted_gcs: list[str] = []
    deleted_bq: list[dict[str, Any]] = []
    errors: list[str] = []

    valid_uris: list[str] = []
    for uri in gcs_uris or []:
        try:
            bkt_name, blob_path = _validate_bucket_uri(uri)
            blob = gcs.bucket(bkt_name).blob(blob_path)
            if blob.exists():
                blob.delete()
                deleted_gcs.append(uri)
                valid_uris.append(uri)
            else:
                # Still allow cleaning stale BQ refs if requested
                valid_uris.append(uri)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"GCS delete failed for {uri}: {exc}")

    # Clean up matching BQ `assets` rows & dangling URI columns when GCS blobs are deleted
    if clean_bq_refs and valid_uris:
        # Scrub deleted refs/<refs_dir>/k*.png references from GCS episode_working.json files
        deleted_rel_refs: dict[str, set[str]] = {}
        for uri in valid_uris:
            parsed = _parse_gs_uri(uri)
            if not parsed:
                continue
            _, bp = parsed
            parts = bp.split("/")
            if len(parts) >= 3 and parts[0] == "refs":
                refs_dir = parts[1]
                rel_ref = "/".join(parts[1:])  # e.g. refs_s6e01/k0.png
                deleted_rel_refs.setdefault(refs_dir, set()).add(rel_ref)
                deleted_rel_refs[refs_dir].add(uri)

        if deleted_rel_refs:
            try:
                prefixes = [f"gs://{GCS_BUCKET}/refs/{rd}/" for rd in deleted_rel_refs]
                ep_rows = list(
                    bq.query(
                        f"SELECT episode_id, source_json, refs_gcs_prefix FROM {_table('episodes')} WHERE refs_gcs_prefix IN UNNEST(@pfxs)",
                        job_config=bigquery.QueryJobConfig(
                            query_parameters=[bigquery.ArrayQueryParameter("pfxs", "STRING", prefixes)]
                        ),
                    ).result()
                )
                for er in ep_rows:
                    src = str(er["source_json"] or er["episode_id"])
                    stem = pathlib.Path(src).stem
                    pfx = str(er["refs_gcs_prefix"] or "")
                    rd = pfx.rstrip("/").split("/")[-1]
                    stale = deleted_rel_refs.get(rd, set())
                    if not stale:
                        continue
                    wblob = gcs.bucket(GCS_BUCKET).blob(f"output/{stem}/episode_working.json")
                    if wblob.exists():
                        spec = json.loads(wblob.download_as_text(encoding="utf-8"))
                        changed = False
                        if spec.get("first_frame") in stale:
                            spec.pop("first_frame", None)
                            changed = True
                        for sh in spec.get("shots") or []:
                            for fk in ("first_frame", "last_frame"):
                                if sh.get(fk) in stale:
                                    sh.pop(fk, None)
                                    changed = True
                        if changed:
                            wblob.upload_from_string(
                                json.dumps(spec, indent=2, ensure_ascii=False),
                                content_type="application/json",
                            )
                            deleted_bq.append({"table": f"gcs:output/{stem}/episode_working.json", "rows_affected": 1})
            except Exception as exc:  # noqa: BLE001
                errors.append(f"episode_working.json cleanup failed: {exc}")

        uri_cfg = bigquery.QueryJobConfig(
            query_parameters=[bigquery.ArrayQueryParameter("uris", "STRING", valid_uris)]
        )
        for sql, label in (
            (f"DELETE FROM {_table('assets')} WHERE gcs_uri IN UNNEST(@uris)", "assets"),
            (
                f"UPDATE {_table('episodes')} SET first_frame_gcs_uri = NULL, updated_at = CURRENT_TIMESTAMP() WHERE first_frame_gcs_uri IN UNNEST(@uris)",
                "episodes.first_frame_gcs_uri",
            ),
            (
                f"UPDATE {_table('episodes')} SET final_gcs_uri = NULL, updated_at = CURRENT_TIMESTAMP() WHERE final_gcs_uri IN UNNEST(@uris)",
                "episodes.final_gcs_uri",
            ),
            (
                f"UPDATE {_table('episodes')} SET srt_gcs_uri = NULL, updated_at = CURRENT_TIMESTAMP() WHERE srt_gcs_uri IN UNNEST(@uris)",
                "episodes.srt_gcs_uri",
            ),
            (
                f"UPDATE {_table('seasons')} SET cover_gcs_uri = NULL, updated_at = CURRENT_TIMESTAMP() WHERE cover_gcs_uri IN UNNEST(@uris)",
                "seasons.cover_gcs_uri",
            ),
            (
                f"UPDATE {_table('characters')} SET portrait_gcs_uri = NULL, updated_at = CURRENT_TIMESTAMP() WHERE portrait_gcs_uri IN UNNEST(@uris)",
                "characters.portrait_gcs_uri",
            ),
        ):
            try:
                job = bq.query(sql, job_config=uri_cfg)
                job.result()
                affected = int(job.num_dml_affected_rows or 0)
                if affected > 0:
                    deleted_bq.append({"table": label, "affected_rows": affected})
            except Exception as exc:  # noqa: BLE001
                errors.append(f"BQ ref cleanup failed for {label}: {exc}")

    # Explicit BigQuery row deletes
    for item in bq_deletes or []:
        table = str(item.get("table") or "").strip()
        if table not in _BQ_DELETE_ALLOWLIST:
            errors.append(f"Disallowed BigQuery table: {table!r}")
            continue
        allowed_cols = _BQ_DELETE_ALLOWLIST[table]
        keys = item.get("keys")
        if not isinstance(keys, dict) or not keys:
            errors.append(f"Missing keys for BigQuery delete on {table}")
            continue
        clauses: list[str] = []
        params: list[bigquery.ScalarQueryParameter] = []
        valid_req = True
        for col in allowed_cols:
            if col not in keys or keys[col] is None or keys[col] == "":
                errors.append(f"Missing required key {col!r} for table {table!r}")
                valid_req = False
                break
            val = keys[col]
            ptype = "INT64" if col == "shot_number" else "STRING"
            pval = int(val) if ptype == "INT64" else str(val)
            clauses.append(f"{col} = @{col}")
            params.append(bigquery.ScalarQueryParameter(col, ptype, pval))
        if not valid_req:
            continue
        try:
            cfg = bigquery.QueryJobConfig(query_parameters=params)
            job = bq.query(f"DELETE FROM {_table(table)} WHERE {' AND '.join(clauses)}", job_config=cfg)
            job.result()
            deleted_bq.append(
                {"table": table, "keys": keys, "affected_rows": int(job.num_dml_affected_rows or 0)}
            )
            if table == "video_eval_runs":
                try:
                    j2 = bq.query(
                        f"DELETE FROM {_table('video_eval_issues')} WHERE run_id = @run_id",
                        job_config=cfg,
                    )
                    j2.result()
                except Exception as exc2:  # noqa: BLE001
                    errors.append(f"BQ video_eval_issues cascade failed: {exc2}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"BQ delete failed for {table} ({keys}): {exc}")

    return {
        "deleted_gcs_count": len(deleted_gcs),
        "deleted_gcs": deleted_gcs,
        "deleted_bq": deleted_bq,
        "errors": errors,
    }


def purge_scoped_assets(
    season_id: str,
    episode_id: str | None = None,
    target: str = "all",
    categories: list[str] | None = None,
    include_season_row: bool = False,
    confirm_text: str = "",
) -> dict[str, Any]:
    """Purge all GCS objects and/or BigQuery rows for a season or episode."""
    expected_confirm = (episode_id or season_id or "").strip()
    if not expected_confirm:
        raise ValueError("season_id or episode_id is required to purge.")
    if confirm_text.strip() != expected_confirm:
        raise ValueError(f"Confirmation text must exactly match {expected_confirm!r}.")

    snapshot = list_scoped_assets(season_id=season_id, episode_id=episode_id)
    gcs = storage.Client(project=PROJECT_ID)
    bq = _bq()

    deleted_gcs: list[str] = []
    deleted_bq: dict[str, int] = {}
    errors: list[str] = []

    # 1. GCS Purge
    if target in ("gcs_only", "all", "ideation_only"):
        allowed_cats = {"ideation"} if target == "ideation_only" else (set(categories) if categories else None)
        for asset in snapshot["gcs_assets"]:
            if allowed_cats and asset["category"] not in allowed_cats:
                continue
            uri = asset["gcs_uri"]
            try:
                bkt_name, blob_path = _validate_bucket_uri(uri)
                gcs.bucket(bkt_name).blob(blob_path).delete()
                deleted_gcs.append(uri)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"GCS purge failed for {uri}: {exc}")

    # 2. BigQuery Purge
    if target in ("bq_only", "all"):
        table_map = {t["table"]: t["rows"] for t in snapshot["bq_tables"]}
        ep_ids = [str(r["episode_id"]) for r in table_map.get("episodes", []) if r.get("episode_id")]
        if episode_id and episode_id not in ep_ids:
            ep_ids.append(episode_id)
        qa_ids = [str(r["run_id"]) for r in table_map.get("qa_runs", []) if r.get("run_id")]
        eval_ids = [str(r["run_id"]) for r in table_map.get("video_eval_runs", []) if r.get("run_id")]
        asset_ids = [str(r["asset_id"]) for r in table_map.get("assets", []) if r.get("asset_id")]

        def _exec_del(tbl: str, sql: str, params: list[Any]) -> None:
            try:
                job = bq.query(sql, job_config=bigquery.QueryJobConfig(query_parameters=params))
                job.result()
                deleted_bq[tbl] = int(job.num_dml_affected_rows or 0)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"BQ purge failed for {tbl}: {exc}")

        if eval_ids:
            p = [bigquery.ArrayQueryParameter("ids", "STRING", eval_ids)]
            _exec_del("video_eval_issues", f"DELETE FROM {_table('video_eval_issues')} WHERE run_id IN UNNEST(@ids)", p)
            _exec_del("video_eval_runs", f"DELETE FROM {_table('video_eval_runs')} WHERE run_id IN UNNEST(@ids)", p)
        if qa_ids:
            _exec_del(
                "qa_runs",
                f"DELETE FROM {_table('qa_runs')} WHERE run_id IN UNNEST(@ids)",
                [bigquery.ArrayQueryParameter("ids", "STRING", qa_ids)],
            )
        if asset_ids:
            _exec_del(
                "assets",
                f"DELETE FROM {_table('assets')} WHERE asset_id IN UNNEST(@ids)",
                [bigquery.ArrayQueryParameter("ids", "STRING", asset_ids)],
            )
        if ep_ids:
            p_ep = [bigquery.ArrayQueryParameter("ep_ids", "STRING", ep_ids)]
            _exec_del("shots", f"DELETE FROM {_table('shots')} WHERE episode_id IN UNNEST(@ep_ids)", p_ep)
            _exec_del("episodes", f"DELETE FROM {_table('episodes')} WHERE episode_id IN UNNEST(@ep_ids)", p_ep)

        if not episode_id and include_season_row:
            char_ids = [str(r["character_id"]) for r in table_map.get("characters", []) if r.get("character_id")]
            if char_ids:
                _exec_del(
                    "characters",
                    f"DELETE FROM {_table('characters')} WHERE character_id IN UNNEST(@ids)",
                    [bigquery.ArrayQueryParameter("ids", "STRING", char_ids)],
                )
            _exec_del(
                "seasons",
                f"DELETE FROM {_table('seasons')} WHERE season_id = @season_id",
                [bigquery.ScalarQueryParameter("season_id", "STRING", season_id)],
            )
    elif target == "gcs_only" and deleted_gcs:
        # Clean up matching BQ `assets` rows for purged GCS blobs so they don't go stale
        try:
            job = bq.query(
                f"DELETE FROM {_table('assets')} WHERE gcs_uri IN UNNEST(@uris)",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ArrayQueryParameter("uris", "STRING", deleted_gcs)]
                ),
            )
            job.result()
            if job.num_dml_affected_rows:
                deleted_bq["assets"] = int(job.num_dml_affected_rows)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"BQ assets ref cleanup failed: {exc}")

    return {
        "scope": snapshot["scope"],
        "target": target,
        "deleted_gcs_count": len(deleted_gcs),
        "deleted_bq": deleted_bq,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# FINAL_GATE Unified Director Feedback Router
# ---------------------------------------------------------------------------


def _heuristic_final_gate_route(note: str) -> dict[str, Any]:
    """Deterministic fallback/fast-path router for FINAL_GATE Director notes."""
    low = note.strip().lower()
    if not low:
        raise ValueError("Enter a note in the comment box describing what to adjust, re-score, or redo.")

    # 1. Explicit full episode denial / all-shots regeneration
    full_redo_phrases = (
        "redo all",
        "redo everything",
        "deny all",
        "deny this cut",
        "deny and redo",
        "deny & redo",
        "start over",
        "from scratch",
        "all 4 shots",
        "all shots",
        "every shot",
    )
    if any(p in low for p in full_redo_phrases):
        return {
            "action": "redo_all",
            "shot_number": None,
            "reason": "Full episode redo requested (regenerating starting frame, k0–k4, all shots & music).",
        }

    # 1a. Starting frame / keyframe (k0-k4) edits or regeneration
    kf_phrases = (
        "starting frame",
        "start frame",
        "opening.png",
        "opening frame",
        "keyframe",
        "k0-k4",
        "k0–k4",
        "k0 to k4",
    )
    if any(p in low for p in kf_phrases) and "redo all" not in low and "deny" not in low:
        spec_change_words = ("change", "update", "make ", "wear", "add ", "remove ", "replace", "set ", "move ", "instead", "different", "switch", "stationary", "stopped")
        needs_spec = any(w in low for w in spec_change_words)
        return {
            "action": "regen_keyframes",
            "shot_number": None,
            "update_spec_first": needs_spec,
            "reason": (
                "Updating story spec for the starting frame, then regenerating opening.png & k0–k4 keyframes."
                if needs_spec
                else "Regenerating starting frame (opening.png) and k0–k4 continuity keyframes."
            ),
        }

    # 1b. Explicit Story Spec edits (dialogue, prompts, wardrobe, setting, script) without rendering yet
    spec_phrases = (
        "story spec",
        "update spec",
        "edit spec",
        "json spec",
        "script",
        "rewrite shot",
        "change the story",
        "update the story",
    )
    if any(p in low for p in spec_phrases):
        return {
            "action": "update_story_spec",
            "shot_number": None,
            "update_spec_first": False,
            "reason": "Updating episode JSON story spec via Showrunner (Gemini 4 Neon) and syncing to BigQuery + GCS.",
        }

    # 1c. Inner voiceover regeneration / TTS / Gemini Omni voice extraction -> fast post_process
    vo_phrases = ("inner voice", "voiceover", "voice-over", "inner thought", "monologue")
    if any(p in low for p in vo_phrases):
        return {
            "action": "post_process",
            "shot_number": None,
            "reason": "Updating inner voiceover stem (Gemini TTS or Gemini Omni audio extraction) and remixing.",
        }

    # 1d. Caption / subtitle / hook text fixes & re-burns -> fast post_process
    caption_phrases = (
        "caption",
        "captions",
        "subtitle",
        "subtitles",
        "hook text",
        "backslash",
        "apostrophe",
        "re-burn",
        "reburn",
    )
    if any(p in low for p in caption_phrases):
        return {
            "action": "post_process",
            "shot_number": None,
            "reason": "Updating and re-burning subtitles & hook overlay via fast post-processing.",
        }

    # 2. Targeted single-shot visual redo (unless purely an audio/volume tweak on that shot)
    shot_m = re.search(r"\bshot\s*#?([1-9]\d?)\b", low)
    audio_only_words = ("volume", "louder", "quieter", "mute ambient", "background sound", "background noise", "denoise", "duck")
    visual_shot_words = ("redo", "rerender", "re-render", "regenerate", "lips", "mouth", "look", "turn", "pose", "hand", "camera", "frame", "action", "expression", "wardrobe", "face")
    if shot_m and (any(w in low for w in visual_shot_words) or not any(a in low for a in audio_only_words)):
        sn = int(shot_m.group(1))
        return {
            "action": "redo_shot",
            "shot_number": sn,
            "reason": f"Targeted visual redo for Shot {sn}.",
        }

    # 3. New Lyria music generation (style / instrument / tempo / new track — NOT mere volume/ducking)
    new_music_phrases = (
        "redo music",
        "new music",
        "different music",
        "change music",
        "change the music",
        "replace music",
        "new lyria",
        "new score",
        "new soundtrack",
        "new track",
        "new bgm",
        "piano",
        "guitar",
        "cello",
        "violin",
        "strings",
        "synth",
        "lofi",
        "lo-fi",
        "jazz",
        "ambient pad",
        "bpm",
        "slower tempo",
        "faster tempo",
        "percussion",
        "drums",
        "melody",
        "instrumental",
    )
    if any(p in low for p in new_music_phrases):
        return {
            "action": "redo_music",
            "shot_number": None,
            "reason": "Generating new Lyria music candidates to match requested musical style/mood.",
        }

    # 4. Default for mix / volume / denoise / ducking / color grade / hook text -> fast ffmpeg post-processing
    return {
        "action": "post_process",
        "shot_number": None,
        "reason": "Applying fast stem post-processing (mix, audio balance, or grade) without re-rendering video.",
    }


_EXACT_PRESET_FRAGMENTS = (
    "reduce background ambient sound while keeping spoken dialogue clear",
    "increase the sound of the music",
    "lower the music volume slightly",
    "duck music slightly under spoken dialogue",
    "re-burn subtitles cleanly",
    "reset all post-processing and audio mix levels to default",
    "generate a new lyria music score",
    "deny this cut and redo all from scratch",
    "regenerate starting frame and k0-k4 keyframes",
)


def classify_final_gate_feedback(note: str) -> dict[str, Any]:
    """Route a natural-language Director/Showrunner prompt to the best pipeline action."""
    clean = str(note or "").strip()
    if not clean:
        raise ValueError("Please enter a Director or Showrunner prompt first.")

    low = clean.lower()
    # Instant zero-latency fast path for unambiguous quick-preset chips, caption re-burns, or explicit commands
    if (
        any(frag in low for frag in _EXACT_PRESET_FRAGMENTS)
        or low in {"redo music", "redo all", "reset mix", "regenerate starting frames", "regen keyframes", "reburn captions", "re-burn captions"}
        or (
            any(p in low for p in ("caption", "captions", "subtitle", "subtitles", "backslash", "apostrophe", "re-burn", "reburn"))
            and not any(sp in low for sp in ("story spec", "update spec", "edit spec", "json spec"))
        )
    ):
        return _heuristic_final_gate_route(clean)

    try:
        from google import genai
        from google.genai import types

        model_name = os.environ.get("IDEATION_REFINE_MODEL", "gemini-4-neon")
        prompt = f"""You are the Executive Showrunner & Pipeline Router for 終電 Last Train Stories.
Read the Director's prompt for this 4-shot episode and choose the single best pipeline action:

1. "update_story_spec" — Update the episode's JSON story spec (Showrunner Gemini 4 Neon) & sync to BigQuery/GCS (NO video/image/caption render yet):
   - Use ONLY when the Director explicitly asks to edit the story spec / script / shot prompts / wardrobe / setting before rendering (e.g. notes starting with "update story spec:" or "edit spec"). NEVER use "update_story_spec" to fix captions, subtitles, hook text, voiceover, or audio on an already-rendered video cut (use "post_process" instead so the video is actually re-burned!).
2. "regen_keyframes" — Regenerate `opening.png` starting frame and `k0–k4` continuity keyframes with Nano Banana 3:
   - Use for: regenerating starting frames / keyframes (`k0–k4`), OR changing the look/staging/wardrobe/lighting/background of the starting frame(s).
   - Set `"update_spec_first": true` whenever the Director asks to CHANGE something in the starting frame/keyframes (so the spec is updated before Nano Banana renders the new frames); set `"update_spec_first": false` if they only ask to re-roll/regenerate keyframes as-is.
3. "post_process" — Fast stem remix / subtitle re-burn / finishing pass (NO new video shot re-render or music generation):
   - Use for: fixing, editing, formatting, or re-burning captions / subtitles / hook text overlay (e.g. removing extra backslashes or spaces, fixing typos, changing subtitle wording), music volume louder/quieter, background noise/ambience reduction, dialogue boost, ducking music under speech, muting ambient sound on a shot, resetting the mix, brightness/contrast/saturation/color-warmth tweaks, OR changing/adding/removing/regenerating an inner voiceover / inner thought (via Gemini TTS or Gemini Omni audio extraction).
4. "redo_music" — Generate fresh Lyria music tracks & remix (keeps all 4 video shots):
   - Use for: requests for a new/different music track, instrument (e.g. piano, guitar, strings), tempo/BPM, musical genre, or score mood (NOT simple volume adjustments).
5. "redo_shot" — Re-render a single specific video shot (set `shot_number` 1..4, keeps the other 3 shots + music):
   - Use for: visual, acting, lip-sync, prop, or camera fixes targeting one specific rendered shot (e.g. "in shot 3 keep them facing the harbour").
6. "redo_all" — Deny the entire cut and regenerate `opening.png` + `k0–k4` keyframes + all 4 shots + music from scratch:
   - Use ONLY when the Director explicitly rejects/denies the whole episode, asks to redo all shots from scratch, or requests a full episode re-render.

DIRECTOR PROMPT:
{clean}

Reply ONLY with valid JSON:
{{
  "action": "update_story_spec" | "regen_keyframes" | "post_process" | "redo_music" | "redo_shot" | "redo_all",
  "shot_number": null or integer (1..4, required only when action == "redo_shot"),
  "update_spec_first": false or true (only true when action == "regen_keyframes" and the prompt asks to modify the starting frame/spec before regenerating),
  "reason": "One short crisp sentence explaining what will run"
}}"""

        gclient = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
        resp = gclient.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
                thinking_config=types.ThinkingConfig(thinking_level="LOW"),
            ),
        )
        parsed = json.loads(resp.text or "{}")
        act = str(parsed.get("action") or "").strip().lower()
        if act in {"update_story_spec", "regen_keyframes", "post_process", "redo_music", "redo_shot", "redo_all"}:
            sn_raw = parsed.get("shot_number")
            sn = int(sn_raw) if act == "redo_shot" and sn_raw is not None else None
            if act == "redo_shot" and not sn:
                m = re.search(r"\bshot\s*#?([1-9]\d?)\b", low)
                sn = int(m.group(1)) if m else 1
            return {
                "action": act,
                "shot_number": sn,
                "update_spec_first": bool(parsed.get("update_spec_first")) if act == "regen_keyframes" else False,
                "reason": str(parsed.get("reason") or "").strip() or f"Routed to {act}.",
            }
    except Exception:
        pass

    return _heuristic_final_gate_route(clean)


def _pretty_music_option_label(opt_key: str) -> str:
    s = str(opt_key or "").strip()
    if s.startswith("opt_"):
        s = s[4:]
    m_opt = re.match(r"^([A-Za-z])_(.+)$", s)
    if m_opt:
        letter = m_opt.group(1).upper()
        rest = m_opt.group(2).replace("_", " ").strip().title()
        return f"Option {letter} · {rest}"
    m_rnd = re.match(r"^R(\d+)_(.+)$", s, re.IGNORECASE)
    if m_rnd:
        rnum = m_rnd.group(1)
        rest = m_rnd.group(2).replace("_", " ").strip().title()
        return f"Round {rnum} · {rest}"
    return s.replace("_", " ").strip().title() or opt_key


def get_episode_music_options(episode_key: str) -> dict[str, Any]:
    """Return all rendered Lyria music options, Music Critic scores/notes, preview URLs, and active track for FINAL_GATE."""
    ep_id, src_stem, _, _ = _resolve_episode_refs_info(episode_key)
    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)
    bq_client = _bq()

    current_vol = 0.28
    source_json = f"episodes/{src_stem}.json"
    try:
        rows = list(
            bq_client.query(
                f"SELECT music_volume, source_json FROM {_table('episodes')} WHERE episode_id = @id LIMIT 1",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", ep_id)]
                ),
            ).result()
        )
        if rows:
            if rows[0].get("music_volume") is not None:
                current_vol = float(rows[0]["music_volume"])
            if rows[0].get("source_json"):
                source_json = str(rows[0]["source_json"])
    except Exception:
        pass

    # Load prompts from working copy or canonical episode JSON
    spec_prompts: dict[str, str] = {}
    working_selected_key = ""
    for gcs_spec_path in (f"output/{src_stem}/episode_working.json", source_json, f"episodes/{src_stem}.json"):
        try:
            bl = bucket.blob(gcs_spec_path)
            if bl.exists():
                sp = json.loads(bl.download_as_text(encoding="utf-8"))
                if isinstance(sp.get("music_options"), dict):
                    for k, v in sp["music_options"].items():
                        spec_prompts.setdefault(str(k), str(v))
                if not working_selected_key and sp.get("selected_music_key"):
                    working_selected_key = str(sp["selected_music_key"])
                if sp.get("music_volume") is not None and gcs_spec_path.endswith("episode_working.json"):
                    current_vol = float(sp["music_volume"])
        except Exception:
            pass
    if not spec_prompts:
        local_ep = pathlib.Path(__file__).resolve().parent.parent / "pipeline" / "episodes" / f"{src_stem}.json"
        if local_ep.exists():
            try:
                sp = json.loads(local_ep.read_text(encoding="utf-8"))
                if isinstance(sp.get("music_options"), dict):
                    spec_prompts = {str(k): str(v) for k, v in sp["music_options"].items()}
            except Exception:
                pass

    # Discover audio/video option blobs + active stem_music.mp3 MD5 in GCS
    audio_by_key: dict[str, dict[str, str]] = {}
    video_by_key: dict[str, dict[str, str]] = {}
    active_music_md5 = ""
    active_meta_key = ""
    eval_doc: dict[str, Any] = {}

    try:
        stem_music_blob = bucket.blob(f"output/{src_stem}/{src_stem}_music.mp3")
        if stem_music_blob.exists():
            stem_music_blob.reload()
            active_music_md5 = stem_music_blob.md5_hash or ""
    except Exception:
        pass

    try:
        for blob in sc.list_blobs(GCS_BUCKET, prefix=f"output/{src_stem}/music_options/"):
            fname = blob.name.rsplit("/", 1)[-1]
            if fname == "music_eval.json":
                try:
                    eval_doc = json.loads(blob.download_as_text(encoding="utf-8"))
                except Exception:
                    pass
            elif fname == "active_music.json":
                try:
                    am = json.loads(blob.download_as_text(encoding="utf-8"))
                    active_meta_key = str(am.get("selected_option_key") or "")
                    if am.get("music_volume") is not None:
                        current_vol = float(am["music_volume"])
                except Exception:
                    pass
            elif fname.endswith(".mp3") and fname.startswith("opt_"):
                okey = fname[4:-4]
                gen_qs = f"&v={blob.generation}" if blob.generation else ""
                audio_by_key[okey] = {
                    "uri": f"gs://{GCS_BUCKET}/{blob.name}",
                    "url": f"{_proxy_media_url(GCS_BUCKET, blob.name)}{gen_qs}",
                    "md5": blob.md5_hash or "",
                }
            elif fname.endswith(".mp4") and fname.startswith("preview_"):
                okey = fname[8:-4]
                gen_qs = f"&v={blob.generation}" if blob.generation else ""
                video_by_key[okey] = {
                    "uri": f"gs://{GCS_BUCKET}/{blob.name}",
                    "url": f"{_proxy_media_url(GCS_BUCKET, blob.name)}{gen_qs}",
                }
    except Exception:
        pass

    all_keys = sorted(set(audio_by_key.keys()) | set(video_by_key.keys()))
    if not all_keys:
        return {
            "episode_id": ep_id,
            "stem": src_stem,
            "available": False,
            "options": [],
        }

    # Retroactively hydrate Music Critic evaluation from archived production_runs + qa_runs if music_eval.json missing
    if not eval_doc or not eval_doc.get("ranking"):
        hydrated_ranking: dict[str, dict[str, Any]] = {}
        winner_key = ""
        winner_score: float | None = None
        winner_verdict = ""
        winner_rationale = ""
        rec_vol: float | None = None

        try:
            run_blobs = [
                b for b in sc.list_blobs(GCS_BUCKET, prefix="production_runs/prod_")
                if b.name.endswith(".json")
            ]
            run_blobs.sort(key=lambda b: b.name, reverse=True)
            for rb in run_blobs[:60]:
                try:
                    robj = json.loads(rb.download_as_text(encoding="utf-8"))
                except Exception:
                    continue
                reid = str(robj.get("episode_id") or robj.get("episode_key") or "").lower()
                rejson = str(robj.get("episode_json") or "").lower()
                if ep_id.lower() not in f"{reid} {rejson}" and src_stem.lower() not in f"{reid} {rejson}":
                    continue
                found_in_run = False
                for ev in robj.get("events") or []:
                    if ev.get("stage") == "music" and isinstance(ev.get("music"), dict):
                        mobj = ev["music"]
                        found_in_run = True
                        winner_key = str(mobj.get("winner_option_key") or winner_key)
                        if mobj.get("score_0_10") is not None:
                            winner_score = float(mobj["score_0_10"])
                        winner_verdict = str(mobj.get("verdict") or winner_verdict)
                        winner_rationale = str(mobj.get("rationale") or winner_rationale)
                        if mobj.get("recommended_volume") is not None:
                            rec_vol = float(mobj["recommended_volume"])
                        for rk in mobj.get("ranking") or []:
                            if isinstance(rk, dict) and rk.get("option_key"):
                                hydrated_ranking[str(rk["option_key"])] = dict(rk)
                if found_in_run and hydrated_ranking:
                    break
        except Exception:
            pass

        # Also check latest qa_runs music_eval in case Finishing Director did a final music pass
        try:
            qrows = list(
                bq_client.query(
                    f"""
                    SELECT score_out_of_10, decision, issues_json
                    FROM {_table('qa_runs')}
                    WHERE episode_id = @id AND review_type = 'music_eval'
                    ORDER BY created_at DESC
                    LIMIT 3
                    """,
                    job_config=bigquery.QueryJobConfig(
                        query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", ep_id)]
                    ),
                ).result()
            )
            if qrows:
                top_q = qrows[0]
                if top_q.get("score_out_of_10") is not None:
                    winner_score = float(top_q["score_out_of_10"])
                winner_verdict = str(top_q.get("decision") or winner_verdict)
                raw_iss = top_q.get("issues_json")
                iss_list = json.loads(raw_iss) if isinstance(raw_iss, str) and raw_iss.strip() else (raw_iss if isinstance(raw_iss, list) else [])
                if iss_list and isinstance(iss_list[0], dict):
                    i0 = iss_list[0]
                    if i0.get("option_key"):
                        winner_key = str(i0["option_key"])
                    if i0.get("rationale"):
                        winner_rationale = str(i0["rationale"])
                    if i0.get("recommended_volume") is not None:
                        rec_vol = float(i0["recommended_volume"])
                    for rk in i0.get("ranking") or []:
                        if isinstance(rk, dict) and rk.get("option_key"):
                            hydrated_ranking[str(rk["option_key"])] = dict(rk)
        except Exception:
            pass

        eval_doc = {
            "episode_id": ep_id,
            "stem": src_stem,
            "winner_option_key": winner_key,
            "overall_score_0_10": winner_score,
            "verdict": winner_verdict,
            "rationale": winner_rationale,
            "recommended_volume": rec_vol or current_vol,
            "ranking": list(hydrated_ranking.values()),
        }
        if hydrated_ranking or winner_key:
            try:
                bucket.blob(f"output/{src_stem}/music_options/music_eval.json").upload_from_string(
                    json.dumps(eval_doc, indent=2, ensure_ascii=False),
                    content_type="application/json",
                )
            except Exception:
                pass

    ranking_by_key: dict[str, dict[str, Any]] = {
        str(r["option_key"]): r
        for r in (eval_doc.get("ranking") or [])
        if isinstance(r, dict) and r.get("option_key")
    }
    critic_winner_key = str(eval_doc.get("winner_option_key") or "")

    # Determine active track (1. active_music.json, 2. MD5 match against <stem>_music.mp3, 3. working JSON, 4. critic winner)
    md5_matched_key = ""
    if active_music_md5:
        for okey, ainfo in audio_by_key.items():
            if ainfo.get("md5") and ainfo["md5"] == active_music_md5:
                md5_matched_key = okey
                break
    active_key = md5_matched_key or active_meta_key or working_selected_key or critic_winner_key
    if active_key and active_key not in all_keys:
        active_key = critic_winner_key if critic_winner_key in all_keys else (all_keys[0] if all_keys else "")

    options_out: list[dict[str, Any]] = []
    for okey in all_keys:
        rk = ranking_by_key.get(okey) or {}
        ainfo = audio_by_key.get(okey) or {}
        vinfo = video_by_key.get(okey) or {}
        sc_val = rk.get("overall_score_0_10")
        if sc_val is None and okey == critic_winner_key and eval_doc.get("overall_score_0_10") is not None:
            sc_val = eval_doc.get("overall_score_0_10")
        options_out.append(
            {
                "option_key": okey,
                "label": _pretty_music_option_label(okey),
                "prompt": spec_prompts.get(okey, ""),
                "is_active": okey == active_key,
                "is_critic_winner": okey == critic_winner_key,
                "audio_uri": ainfo.get("uri", ""),
                "audio_url": ainfo.get("url", ""),
                "preview_video_uri": vinfo.get("uri", ""),
                "preview_video_url": vinfo.get("url", ""),
                "overall_score_0_10": round(float(sc_val), 2) if sc_val is not None else None,
                "mood_fit_0_10": round(float(rk["mood_fit_0_10"]), 2) if rk.get("mood_fit_0_10") is not None else None,
                "dialogue_clarity_0_10": round(float(rk["dialogue_clarity_0_10"]), 2) if rk.get("dialogue_clarity_0_10") is not None else None,
                "emotional_arc_0_10": round(float(rk["emotional_arc_0_10"]), 2) if rk.get("emotional_arc_0_10") is not None else None,
                "recommended_volume": round(float(rk.get("recommended_volume") or current_vol), 2),
                "notes": str(rk.get("notes") or (eval_doc.get("rationale") if okey == critic_winner_key else "") or ""),
            }
        )

    # Sort: active first? Keep clean rank order (highest score first, then alphabetical) so comparison is intuitive
    options_out.sort(
        key=lambda x: (
            1 if x["overall_score_0_10"] is not None else 0,
            float(x["overall_score_0_10"] or 0.0),
            1 if x["is_active"] else 0,
        ),
        reverse=True,
    )

    return {
        "episode_id": ep_id,
        "stem": src_stem,
        "available": True,
        "active_option_key": active_key,
        "current_volume": round(current_vol, 2),
        "critic_winner_key": critic_winner_key,
        "critic_overall_score": round(float(eval_doc["overall_score_0_10"]), 2) if eval_doc.get("overall_score_0_10") is not None else None,
        "critic_verdict": str(eval_doc.get("verdict") or ""),
        "critic_rationale": str(eval_doc.get("rationale") or ""),
        "options": options_out,
    }


def select_episode_music_option(
    episode_key: str,
    *,
    option_key: str,
    music_volume: float | None = None,
) -> dict[str, Any]:
    """Promote one of the rendered Lyria music options and fast-remix the episode (<10s locally) without re-rendering shots."""
    import time as _time

    clean_opt = str(option_key or "").strip()
    if not clean_opt:
        raise ValueError("option_key is required.")

    ep_id, src_stem, _, _ = _resolve_episode_refs_info(episode_key)
    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)
    bq_client = _bq()

    # Verify the selected music MP3 exists in GCS (or locally)
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    local_out_dir = repo_root / "pipeline" / "output" / src_stem
    local_opt_mp3 = local_out_dir / "music_options" / f"opt_{clean_opt}.mp3"
    gcs_opt_blob = bucket.blob(f"output/{src_stem}/music_options/opt_{clean_opt}.mp3")
    if not gcs_opt_blob.exists() and not local_opt_mp3.exists():
        raise ValueError(f"Music option '{clean_opt}' MP3 not found for {ep_id}.")

    source_json = f"episodes/{src_stem}.json"
    shot_count = 4
    eff_vol = float(music_volume) if music_volume is not None else 0.28
    try:
        rows = list(
            bq_client.query(
                f"SELECT source_json, shot_count, music_volume FROM {_table('episodes')} WHERE episode_id = @id LIMIT 1",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", ep_id)]
                ),
            ).result()
        )
        if rows:
            if rows[0].get("source_json"):
                source_json = str(rows[0]["source_json"])
            if rows[0].get("shot_count"):
                shot_count = int(rows[0]["shot_count"])
            if music_volume is None and rows[0].get("music_volume") is not None:
                eff_vol = float(rows[0]["music_volume"])
    except Exception:
        pass
    eff_vol = max(0.02, min(0.80, round(eff_vol, 2)))

    from shuden_factory.production_loop import CloudRunBackend, LocalPipelineBackend

    is_cloud = bool(os.environ.get("K_SERVICE"))
    if is_cloud:
        be: Any = CloudRunBackend()
    else:
        be = LocalPipelineBackend()
        # Ensure promoted shot01..04.mp4 and voiceovers/ exist locally so drama.py never re-renders a shot
        local_out_dir.mkdir(parents=True, exist_ok=True)
        be.load_episode_spec(source_json)
        for sn in range(1, shot_count + 1):
            l_shot = local_out_dir / f"shot{sn:02d}.mp4"
            if not l_shot.exists():
                g_shot = bucket.blob(f"output/{src_stem}/shot{sn:02d}.mp4")
                if g_shot.exists():
                    g_shot.download_to_filename(str(l_shot))
        local_vo_dir = local_out_dir / "voiceovers"
        for vblob in sc.list_blobs(GCS_BUCKET, prefix=f"output/{src_stem}/voiceovers/"):
            vname = vblob.name.rsplit("/", 1)[-1]
            if vname:
                local_vo_dir.mkdir(parents=True, exist_ok=True)
                lv = local_vo_dir / vname
                if not lv.exists():
                    vblob.download_to_filename(str(lv))

    be.select_music(source_json, clean_opt, music_volume=eff_vol)
    final_uri = be.assemble_and_hook(source_json)

    # Persist active_music.json in GCS (ensuring CloudRunBackend path also records it)
    active_meta = {"selected_option_key": clean_opt, "music_volume": eff_vol}
    try:
        bucket.blob(f"output/{src_stem}/music_options/active_music.json").upload_from_string(
            json.dumps(active_meta, indent=2, ensure_ascii=False),
            content_type="application/json",
        )
    except Exception:
        pass

    # Update BigQuery episodes row (music_volume + final_gcs_uri)
    try:
        bq_client.query(
            f"""
            UPDATE {_table('episodes')}
            SET music_volume = @vol,
                final_gcs_uri = @furi,
                updated_at = CURRENT_TIMESTAMP()
            WHERE episode_id = @id
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("vol", "FLOAT64", eff_vol),
                    bigquery.ScalarQueryParameter("furi", "STRING", final_uri),
                    bigquery.ScalarQueryParameter("id", "STRING", ep_id),
                ]
            ),
        ).result()
    except Exception:
        pass

    # Record taste signal for closed-loop memory
    try:
        from shuden_factory.taste_memory import record_taste_preference

        record_taste_preference(
            episode_id=ep_id,
            signal_type="music_override",
            chosen_uri=f"gs://{GCS_BUCKET}/output/{src_stem}/music_options/opt_{clean_opt}.mp3",
            director_note=f"Human Director selected music track '{clean_opt}' at volume {eff_vol:.2f} at FINAL_GATE.",
        )
    except Exception:
        pass

    bust = int(_time.time() * 1000)
    bpath = final_uri.split(f"gs://{GCS_BUCKET}/", 1)[-1] if final_uri.startswith(f"gs://{GCS_BUCKET}/") else f"output/{src_stem}/{src_stem}_hook.mp4"
    video_url = f"{_proxy_media_url(GCS_BUCKET, bpath)}&v={bust}"
    updated_opts = get_episode_music_options(ep_id)
    return {
        "status": "OK",
        "episode_id": ep_id,
        "active_option_key": clean_opt,
        "music_volume": eff_vol,
        "final_uri": final_uri,
        "video_url": video_url,
        "music_options": updated_opts,
    }


def select_episode_shot_take(
    episode_key: str,
    *,
    shot_number: int,
    take_uri: str,
) -> dict[str, Any]:
    """Promote a specific rendered shot take to shotNN.mp4 and fast-restitch (<10s locally) with existing music & captions."""
    import shutil as _shutil
    import time as _time

    ep_id, src_stem, _, _ = _resolve_episode_refs_info(episode_key)
    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)
    bq_client = _bq()

    source_json = f"episodes/{src_stem}.json"
    shot_count = 4
    try:
        rows = list(
            bq_client.query(
                f"SELECT source_json, shot_count FROM {_table('episodes')} WHERE episode_id = @id LIMIT 1",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", ep_id)]
                ),
            ).result()
        )
        if rows:
            if rows[0].get("source_json"):
                source_json = str(rows[0]["source_json"])
            if rows[0].get("shot_count"):
                shot_count = int(rows[0]["shot_count"])
    except Exception:
        pass

    if shot_number < 1 or shot_number > max(shot_count, 12):
        raise ValueError(f"Invalid shot_number {shot_number}.")

    clean_uri = str(take_uri or "").strip()
    take_fname = pathlib.Path(clean_uri).name
    expected_prefix = f"shot{shot_number:02d}_take"
    if not take_fname.lower().startswith(expected_prefix) or not take_fname.lower().endswith(".mp4"):
        raise ValueError(f"Take '{take_fname}' does not belong to Shot {shot_number}.")

    repo_root = pathlib.Path(__file__).resolve().parent.parent
    local_out_dir = repo_root / "pipeline" / "output" / src_stem
    local_take_path = local_out_dir / "takes" / take_fname
    gcs_take_blob = bucket.blob(f"output/{src_stem}/takes/{take_fname}")
    gcs_prom_path = f"output/{src_stem}/shot{shot_number:02d}.mp4"

    if not gcs_take_blob.exists() and not local_take_path.exists():
        raise ValueError(f"Take file '{take_fname}' not found for {ep_id}.")

    # Promote in GCS (or upload local take to GCS first if local-only)
    if gcs_take_blob.exists():
        bucket.copy_blob(gcs_take_blob, bucket, gcs_prom_path)
    elif local_take_path.exists():
        gcs_take_blob.upload_from_filename(str(local_take_path), content_type="video/mp4")
        bucket.blob(gcs_prom_path).upload_from_filename(str(local_take_path), content_type="video/mp4")

    from shuden_factory.production_loop import CloudRunBackend, LocalPipelineBackend

    is_cloud = bool(os.environ.get("K_SERVICE"))
    if is_cloud:
        be: Any = CloudRunBackend()
    else:
        be = LocalPipelineBackend()
        local_out_dir.mkdir(parents=True, exist_ok=True)
        be.load_episode_spec(source_json)
        # Ensure promoted take is copied into local shotNN.mp4
        local_prom_shot = local_out_dir / f"shot{shot_number:02d}.mp4"
        if local_take_path.exists():
            _shutil.copy2(local_take_path, local_prom_shot)
        else:
            bucket.blob(gcs_prom_path).download_to_filename(str(local_prom_shot))
        # Ensure sibling shots, music MP3, and voiceovers exist locally so drama.py only restitches
        for sn in range(1, shot_count + 1):
            if sn == shot_number:
                continue
            sib = local_out_dir / f"shot{sn:02d}.mp4"
            if not sib.exists():
                gsib = bucket.blob(f"output/{src_stem}/shot{sn:02d}.mp4")
                if gsib.exists():
                    gsib.download_to_filename(str(sib))
        local_music = local_out_dir / f"{src_stem}_music.mp3"
        if not local_music.exists():
            gmus = bucket.blob(f"output/{src_stem}/{src_stem}_music.mp3")
            if gmus.exists():
                gmus.download_to_filename(str(local_music))
        local_vo_dir = local_out_dir / "voiceovers"
        for vblob in sc.list_blobs(GCS_BUCKET, prefix=f"output/{src_stem}/voiceovers/"):
            vname = vblob.name.rsplit("/", 1)[-1]
            if vname:
                local_vo_dir.mkdir(parents=True, exist_ok=True)
                lv = local_vo_dir / vname
                if not lv.exists():
                    vblob.download_to_filename(str(lv))

    final_uri = be.assemble_and_hook(source_json)

    try:
        bq_client.query(
            f"UPDATE {_table('episodes')} SET final_gcs_uri = @furi, updated_at = CURRENT_TIMESTAMP() WHERE episode_id = @id",
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("furi", "STRING", final_uri),
                    bigquery.ScalarQueryParameter("id", "STRING", ep_id),
                ]
            ),
        ).result()
    except Exception:
        pass

    try:
        from shuden_factory.taste_memory import record_taste_preference

        record_taste_preference(
            episode_id=ep_id,
            signal_type="take_override",
            shot_number=shot_number,
            chosen_uri=f"gs://{GCS_BUCKET}/output/{src_stem}/takes/{take_fname}",
            director_note=f"Human Director promoted {take_fname} for Shot {shot_number} at FINAL_GATE.",
        )
    except Exception:
        pass

    bust = int(_time.time() * 1000)
    bpath = final_uri.split(f"gs://{GCS_BUCKET}/", 1)[-1] if final_uri.startswith(f"gs://{GCS_BUCKET}/") else f"output/{src_stem}/{src_stem}_hook.mp4"
    video_url = f"{_proxy_media_url(GCS_BUCKET, bpath)}&v={bust}"
    return {
        "status": "OK",
        "episode_id": ep_id,
        "shot_number": shot_number,
        "take_name": take_fname,
        "final_uri": final_uri,
        "video_url": video_url,
        "takes": list_episode_takes(ep_id),
    }
