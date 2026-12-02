"""BigQuery & GCS data access layer for the Shuden Stories Cloud Run Web UI."""
from __future__ import annotations

import datetime
import json
import os
import uuid
from typing import Any

import google.auth
from google.auth.transport.requests import Request
from google.cloud import bigquery, storage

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


def _sign_blob_url(blob: storage.Blob) -> str:
    """Generate a v4 signed URL (works on Cloud Run via IAM signBlob without JSON keys)."""
    expiration = datetime.timedelta(minutes=SIGN_TTL_MINUTES)
    try:
        return blob.generate_signed_url(version="v4", expiration=expiration, method="GET")
    except Exception:
        creds, _ = google.auth.default()
        creds.refresh(Request())
        sa_email = getattr(creds, "service_account_email", None)
        if sa_email and creds.token:
            return blob.generate_signed_url(
                version="v4",
                expiration=expiration,
                method="GET",
                service_account_email=sa_email,
                access_token=creds.token,
            )
        return f"https://storage.googleapis.com/{blob.bucket.name}/{blob.name}"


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
    return {"episode_id": episode_id, "previous_state": current_state, "state": next_state, "run_id": run_id}
