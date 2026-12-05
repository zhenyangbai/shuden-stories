"""YouTube Shorts publisher & Reel Cover Art generator for @shuden.stories.

Handles:
1. OAuth 2.0 connection for https://www.youtube.com/@shuden.stories persisted in
   GCP Secret Manager (`shuden-youtube-oauth`) so both local Mac and Cloud Run share it.
2. Auto-generation of YouTube Shorts title, bilingual description, tags, and
   9:16 Reel Cover Art (+ 16:9 <2MB YouTube API thumbnail) via Nano Banana 2.1.
3. Resumable video upload (`videos.insert`) + custom thumbnail upload (`thumbnails.set`)
   + BigQuery `episodes` persistence (`youtube_video_id`, `youtube_url`, `cover_gcs_uri`).
"""
from __future__ import annotations

import base64
import io
import json
import os
import pathlib
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

import google.auth
from google.auth.transport.requests import Request
from google.cloud import bigquery, storage
from google import genai
from google.genai import types
from PIL import Image

from services import (
    BQ_DATASET,
    GCP_REGION,
    GCS_BUCKET,
    PROJECT_ID,
    SEASON_CATALOG_META as SEASON_SHOWCASE_META,
    _bq,
    _clean_episode_description,
    _parse_gs_uri,
    _serialize_row,
    _sign_blob_url,
    _table,
)

DEFAULT_CLIENT_ID = "875244194976-non762e7v5qm957p2jamej008pq8kisi.apps.googleusercontent.com"
YOUTUBE_SECRET_ID = os.environ.get("YOUTUBE_OAUTH_SECRET_ID", "shuden-youtube-oauth")
IMAGE_MODEL = os.environ.get("SHUDEN_IMAGE_MODEL", "gemini-nano-banana-2.1")
YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
]
CHANNEL_URL = "https://www.youtube.com/@shuden.stories"
PIPELINE_DIR = pathlib.Path(__file__).resolve().parent.parent / "pipeline"


def _gcp_access_token() -> str:
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    creds.refresh(Request())
    return str(creds.token)


def load_youtube_oauth() -> dict[str, Any]:
    """Load YouTube OAuth JSON (`client_id`, `client_secret`, `refresh_token`) from env or Secret Manager."""
    raw_env = os.environ.get("YOUTUBE_OAUTH_JSON", "").strip()
    if raw_env:
        try:
            data = json.loads(raw_env)
            data.setdefault("client_id", os.environ.get("GOOGLE_OAUTH_CLIENT_ID") or DEFAULT_CLIENT_ID)
            return data
        except Exception:
            pass

    url = (
        f"https://secretmanager.googleapis.com/v1/projects/{PROJECT_ID}"
        f"/secrets/{YOUTUBE_SECRET_ID}/versions/latest:access"
    )
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {_gcp_access_token()}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            b64 = body.get("payload", {}).get("data", "")
            decoded = base64.b64decode(b64).decode("utf-8") if b64 else "{}"
            data = json.loads(decoded or "{}")
    except Exception:
        data = {}

    data.setdefault("client_id", os.environ.get("GOOGLE_OAUTH_CLIENT_ID") or DEFAULT_CLIENT_ID)
    return data


def save_youtube_oauth(updates: dict[str, Any]) -> dict[str, Any]:
    """Merge `updates` into `shuden-youtube-oauth` in GCP Secret Manager."""
    current = load_youtube_oauth()
    current.update({k: v for k, v in updates.items() if v is not None})
    payload_b64 = base64.b64encode(json.dumps(current, indent=2).encode("utf-8")).decode("ascii")

    url = (
        f"https://secretmanager.googleapis.com/v1/projects/{PROJECT_ID}"
        f"/secrets/{YOUTUBE_SECRET_ID}:addVersion"
    )
    body = json.dumps({"payload": {"data": payload_b64}}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {_gcp_access_token()}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        _ = resp.read()
    return current


def _refresh_youtube_access_token(oauth_cfg: dict[str, Any]) -> str:
    client_id = str(oauth_cfg.get("client_id") or "").strip()
    client_secret = str(oauth_cfg.get("client_secret") or "").strip()
    refresh_token = str(oauth_cfg.get("refresh_token") or "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "YouTube OAuth is not connected yet. Click 'Connect @shuden.stories YouTube' in the Approval Desk first."
        )

    form = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=form,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            tok = json.loads(resp.read().decode("utf-8"))
            return str(tok["access_token"])
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"YouTube OAuth token refresh failed ({exc.code}): {detail}") from exc


def get_youtube_status() -> dict[str, Any]:
    """Return live connection status and connected YouTube channel details."""
    cfg = load_youtube_oauth()
    client_id = str(cfg.get("client_id") or DEFAULT_CLIENT_ID)
    has_secret = bool(str(cfg.get("client_secret") or "").strip())
    has_refresh = bool(str(cfg.get("refresh_token") or "").strip())
    if not (has_secret and has_refresh):
        return {
            "connected": False,
            "client_id": client_id,
            "has_client_secret": has_secret,
            "target_channel": CHANNEL_URL,
        }

    try:
        access_token = _refresh_youtube_access_token(cfg)
        req = urllib.request.Request(
            "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        items = data.get("items") or []
        if not items:
            return {
                "connected": True,
                "client_id": client_id,
                "has_client_secret": True,
                "channel_title": cfg.get("channel_title") or "YouTube Account (no channel found)",
                "channel_handle": cfg.get("channel_handle") or "",
                "channel_url": CHANNEL_URL,
            }
        snip = items[0].get("snippet") or {}
        custom_url = str(snip.get("customUrl") or "")
        ch_url = f"https://www.youtube.com/{custom_url}" if custom_url.startswith("@") else CHANNEL_URL
        return {
            "connected": True,
            "client_id": client_id,
            "has_client_secret": True,
            "channel_id": items[0].get("id", ""),
            "channel_title": snip.get("title") or "@shuden.stories",
            "channel_handle": custom_url or "@shuden.stories",
            "channel_url": ch_url,
        }
    except Exception as exc:
        return {
            "connected": False,
            "client_id": client_id,
            "has_client_secret": has_secret,
            "error": str(exc),
            "target_channel": CHANNEL_URL,
        }


def build_oauth_authorize_url(redirect_uri: str, state: str = "") -> str:
    cfg = load_youtube_oauth()
    client_id = str(cfg.get("client_id") or DEFAULT_CLIENT_ID).strip()
    if not str(cfg.get("client_secret") or "").strip():
        raise RuntimeError("Save OAuth Client Secret first before starting YouTube authorization.")
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(YOUTUBE_SCOPES),
        "access_type": "offline",
        "prompt": "consent select_account",
        "include_granted_scopes": "true",
    }
    if state:
        params["state"] = state
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}"


def exchange_code_and_save(code: str, redirect_uri: str) -> dict[str, Any]:
    cfg = load_youtube_oauth()
    client_id = str(cfg.get("client_id") or DEFAULT_CLIENT_ID).strip()
    client_secret = str(cfg.get("client_secret") or "").strip()
    if not client_secret:
        raise RuntimeError("Missing client_secret in shuden-youtube-oauth.")

    form = urllib.parse.urlencode(
        {
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=form,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        tok = json.loads(resp.read().decode("utf-8"))

    updates: dict[str, Any] = {"client_id": client_id, "client_secret": client_secret}
    if tok.get("refresh_token"):
        updates["refresh_token"] = tok["refresh_token"]
    save_youtube_oauth(updates)
    status = get_youtube_status()
    if status.get("channel_title"):
        save_youtube_oauth(
            {
                "channel_title": status.get("channel_title"),
                "channel_handle": status.get("channel_handle"),
            }
        )
    return status


def _load_episode_record(episode_id: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    bq = _bq()
    stem = pathlib.Path(episode_id).stem
    ep_rows = list(
        bq.query(
            f"""
            SELECT * FROM {_table('episodes')}
            WHERE episode_id = @id OR episode_id = @stem OR source_json LIKE CONCAT('%', @stem, '.json')
            LIMIT 1
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("id", "STRING", episode_id),
                    bigquery.ScalarQueryParameter("stem", "STRING", stem),
                ]
            ),
        ).result()
    )
    if ep_rows:
        ep = _serialize_row(ep_rows[0])
        real_id = str(ep["episode_id"])
        shot_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('shots')} WHERE episode_id = @id ORDER BY shot_number ASC",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", real_id)]
                ),
            ).result()
        ]
        return ep, shot_rows

    # Fallback to local JSON spec if episode has not been inserted into BigQuery yet
    for cand in (
        PIPELINE_DIR / "output" / stem / f"{stem}.json",
        PIPELINE_DIR / "episodes" / f"{stem}.json",
    ):
        if cand.exists():
            spec = json.loads(cand.read_text(encoding="utf-8"))
            raw_hook = spec.get("hook")
            hook_txt = raw_hook.get("text", "") if isinstance(raw_hook, dict) else str(raw_hook or "")
            return (
                {
                    "episode_id": stem,
                    "season_id": stem.split("e")[0].replace("lasttrain_", "") if "e" in stem else "s6",
                    "title": spec.get("title") or stem,
                    "full_title": spec.get("title") or stem,
                    "hook_text": hook_txt,
                    "corner_tag": spec.get("corner_tag") or "",
                    "style_text": spec.get("style") or "",
                    "character_text": spec.get("character") or "",
                    "source_json": f"episodes/{stem}.json",
                },
                spec.get("shots") or [],
            )
    raise KeyError(f"Episode not found: {episode_id}")


def build_episode_youtube_metadata(episode_id: str) -> dict[str, Any]:
    """Build default YouTube Shorts title, description, tags, and existing cover preview for an episode."""
    ep, shots = _load_episode_record(episode_id)
    sid = str(ep.get("season_id") or "").lower()
    s_meta = SEASON_SHOWCASE_META.get(sid, {})
    raw_title = str(ep.get("full_title") or ep.get("title") or episode_id).strip()

    # Keep YouTube title <= 100 chars with #Shorts
    base_title = f"{raw_title} | 終電 Shuden Stories"
    yt_title = f"{base_title} #Shorts" if len(base_title) <= 91 else f"{raw_title[:89]} #Shorts"

    hook = str(ep.get("hook_text") or "").strip().replace("\n", " ")
    synopsis = _clean_episode_description(ep.get("style_text"), hook)
    season_intro = str(s_meta.get("theme") or "").strip()

    dialogue_lines: list[str] = []
    for sh in shots:
        jp = str(sh.get("line") or "").strip()
        en = str(sh.get("caption") or "").strip().replace("\n", " ")
        if jp:
            dialogue_lines.append(f"「{jp}」" + (f" — {en}" if en else ""))

    desc_parts = []
    if hook:
        desc_parts.append(f"“{hook}”")
    if season_intro and season_intro.lower() not in synopsis.lower():
        desc_parts.append(season_intro)
    if synopsis and synopsis != hook:
        desc_parts.append(synopsis)
    if dialogue_lines:
        desc_parts.append("\n".join(dialogue_lines[:2]))
    desc_parts.append(
        "終電 Shuden Stories — Quiet Japanese romances told in 30 seconds.\n"
        f"Subscribe: {CHANNEL_URL}"
    )
    desc_parts.append("#Shorts #ShudenStories #終電 #JapaneseDrama #MicroDrama #ShortFilm #AI映画")
    description = "\n\n".join(p for p in desc_parts if p)

    cover_uri = str(ep.get("cover_gcs_uri") or "")
    cover_url = ""
    if cover_uri:
        parsed = _parse_gs_uri(cover_uri)
        if parsed:
            bkt, bp = parsed
            cover_url = _sign_blob_url(storage.Client(project=PROJECT_ID).bucket(bkt).blob(bp))

    return {
        "episode_id": ep["episode_id"],
        "youtube_title": yt_title,
        "youtube_description": description,
        "tags": ["Shorts", "ShudenStories", "終電", "JapaneseDrama", "MicroDrama", "ShortFilm"],
        "cover_gcs_uri": cover_uri,
        "cover_url": cover_url,
        "youtube_url": ep.get("youtube_url") or "",
        "youtube_video_id": ep.get("youtube_video_id") or "",
    }


def _find_episode_reference_bytes(ep: dict[str, Any]) -> tuple[bytes, str] | None:
    """Locate opening.png / k0.png bytes from GCS or local pipeline/ to anchor Reel Cover Art."""
    gcs = storage.Client(project=PROJECT_ID)
    candidates_gs: list[str] = []
    if ep.get("first_frame_gcs_uri"):
        candidates_gs.append(str(ep["first_frame_gcs_uri"]))
    pfx = str(ep.get("refs_gcs_prefix") or "").rstrip("/")
    if pfx:
        candidates_gs.extend([f"{pfx}/k0.png", f"{pfx}/opening.png"])

    for uri in candidates_gs:
        parsed = _parse_gs_uri(uri)
        if not parsed:
            continue
        bkt, bp = parsed
        blob = gcs.bucket(bkt).blob(bp)
        if blob.exists():
            mime = "image/jpeg" if bp.lower().endswith((".jpg", ".jpeg")) else "image/png"
            return blob.download_as_bytes(), mime

    src_json = str(ep.get("source_json") or ep.get("episode_id") or "")
    stem = pathlib.Path(src_json).stem
    for local_spec in (
        PIPELINE_DIR / "output" / stem / f"{stem}.json",
        PIPELINE_DIR / "episodes" / f"{stem}.json",
    ):
        if local_spec.exists():
            spec = json.loads(local_spec.read_text(encoding="utf-8"))
            refs_dir = str(spec.get("refs") or "")
            for rel in (f"{refs_dir}/k0.png", f"{refs_dir}/opening.png", str(spec.get("first_frame") or "")):
                if rel:
                    p = PIPELINE_DIR / rel
                    if p.exists() and p.is_file():
                        mime = "image/jpeg" if p.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
                        return p.read_bytes(), mime
    return None


def generate_reel_cover_art(episode_id: str) -> dict[str, str]:
    """Generate a 9:16 Reel Cover Art poster + <2MB 16:9 YouTube thumbnail with Nano Banana 2.1."""
    ep, _ = _load_episode_record(episode_id)
    real_id = str(ep["episode_id"])
    src_json = str(ep.get("source_json") or real_id)
    stem = pathlib.Path(src_json).stem
    title_text = str(ep.get("full_title") or ep.get("title") or real_id)
    corner_tag = str(ep.get("corner_tag") or "終電 SHUDEN STORIES")
    hook_text = str(ep.get("hook_text") or "").replace("\n", " ")

    ref = _find_episode_reference_bytes(ep)
    client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")

    parts_9x16: list[Any] = []
    if ref:
        parts_9x16.append(types.Part.from_bytes(data=ref[0], mime_type=ref[1]))
    parts_9x16.append(
        "Create a vertical 9:16 cinematic YouTube Shorts / Reel cover poster in Kodak Portra 400 35mm film style. "
        + ("Keep the EXACT characters, faces, glasses, wardrobe, lighting, and location from the reference image. " if ref else "")
        + "Frame an evocative, intimate cinematic moment from this scene with subtle warm halation and film grain. "
        f"Include clean, minimal, tasteful editorial poster typography at the top/bottom: small header '{corner_tag}', "
        f"main title '{title_text}'"
        + (f", and subtle subtitle '{hook_text}'" if hook_text else "")
        + ". Crisp legible cinema poster typography, uncluttered faces, no watermarks or logos."
    )

    resp_9x16 = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=parts_9x16,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="9:16"),
        ),
    )
    bytes_9x16 = next(
        p.inline_data.data
        for p in resp_9x16.candidates[0].content.parts
        if getattr(p, "inline_data", None) and p.inline_data.data
    )

    im_9x16 = Image.open(io.BytesIO(bytes_9x16)).convert("RGB")
    buf_9x16 = io.BytesIO()
    im_9x16.save(buf_9x16, format="JPEG", quality=92, optimize=True)
    jpg_9x16 = buf_9x16.getvalue()

    # Also generate a matching 16:9 <2MB YouTube thumbnail for `thumbnails.set`
    parts_16x9: list[Any] = [types.Part.from_bytes(data=jpg_9x16, mime_type="image/jpeg")]
    parts_16x9.append(
        "Adapt this exact vertical poster into a 16:9 widescreen YouTube thumbnail (1280x720 composition), "
        "keeping the exact same characters, faces, wardrobe, setting, film colour grade, and clean title typography."
    )
    resp_16x9 = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=parts_16x9,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="16:9"),
        ),
    )
    bytes_16x9 = next(
        p.inline_data.data
        for p in resp_16x9.candidates[0].content.parts
        if getattr(p, "inline_data", None) and p.inline_data.data
    )
    im_16x9 = Image.open(io.BytesIO(bytes_16x9)).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    buf_16x9 = io.BytesIO()
    im_16x9.save(buf_16x9, format="JPEG", quality=88, optimize=True)
    jpg_16x9 = buf_16x9.getvalue()

    gcs = storage.Client(project=PROJECT_ID)
    bucket = gcs.bucket(GCS_BUCKET)
    blob_9x16_path = f"output/{stem}/{stem}_cover_9x16.jpg"
    blob_16x9_path = f"output/{stem}/{stem}_yt_thumb_16x9.jpg"

    b9 = bucket.blob(blob_9x16_path)
    b9.upload_from_string(jpg_9x16, content_type="image/jpeg")
    b16 = bucket.blob(blob_16x9_path)
    b16.upload_from_string(jpg_16x9, content_type="image/jpeg")

    cover_uri = f"gs://{GCS_BUCKET}/{blob_9x16_path}"
    thumb_uri = f"gs://{GCS_BUCKET}/{blob_16x9_path}"

    # Persist cover_gcs_uri on the episode row if it exists in BigQuery
    try:
        _bq().query(
            f"UPDATE {_table('episodes')} SET cover_gcs_uri = @c, updated_at = CURRENT_TIMESTAMP() WHERE episode_id = @id",
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("c", "STRING", cover_uri),
                    bigquery.ScalarQueryParameter("id", "STRING", real_id),
                ]
            ),
        ).result()
    except Exception:
        pass

    return {
        "cover_gcs_uri": cover_uri,
        "cover_url": _sign_blob_url(b9),
        "thumb_16x9_gcs_uri": thumb_uri,
        "thumb_16x9_url": _sign_blob_url(b16),
    }


def _resolve_video_bytes_and_gcs_uri(
    ep: dict[str, Any],
    override_video_uri: str = "",
) -> tuple[bytes, str]:
    """Download or read the final episode MP4 bytes and ensure a canonical GCS URI exists."""
    gcs = storage.Client(project=PROJECT_ID)
    bucket = gcs.bucket(GCS_BUCKET)
    src_json = str(ep.get("source_json") or ep.get("episode_id") or "")
    stem = pathlib.Path(src_json).stem

    candidates = [
        override_video_uri.strip(),
        str(ep.get("final_gcs_uri") or "").strip(),
        f"gs://{GCS_BUCKET}/output/{stem}/{stem}_hook.mp4",
        f"gs://{GCS_BUCKET}/output/{stem}/{stem}_captioned.mp4",
        f"gs://{GCS_BUCKET}/output/{stem}/{stem}_final.mp4",
    ]

    for cand in candidates:
        if not cand:
            continue
        if cand.startswith("gs://"):
            parsed = _parse_gs_uri(cand)
            if not parsed:
                continue
            bkt, bp = parsed
            blob = gcs.bucket(bkt).blob(bp)
            if blob.exists():
                return blob.download_as_bytes(), cand
        else:
            p = pathlib.Path(cand)
            if not p.is_absolute():
                p = PIPELINE_DIR / p
            if p.exists() and p.is_file():
                data = p.read_bytes()
                dest_path = f"output/{stem}/{p.name}"
                bucket.blob(dest_path).upload_from_string(data, content_type="video/mp4")
                return data, f"gs://{GCS_BUCKET}/{dest_path}"

    # Local output fallback on Mac
    for suffix in ("_hook.mp4", "_captioned.mp4", "_final.mp4"):
        lp = PIPELINE_DIR / "output" / stem / f"{stem}{suffix}"
        if lp.exists():
            data = lp.read_bytes()
            dest_path = f"output/{stem}/{lp.name}"
            bucket.blob(dest_path).upload_from_string(data, content_type="video/mp4")
            return data, f"gs://{GCS_BUCKET}/{dest_path}"

    raise FileNotFoundError(f"Final video MP4 not found in GCS or local output for {stem}.")


def upload_episode_to_youtube(
    episode_id: str,
    *,
    title: str = "",
    description: str = "",
    privacy_status: str = "public",
    video_uri: str = "",
    cover_gcs_uri: str = "",
) -> dict[str, Any]:
    """Upload the final episode Short + custom cover thumbnail to @shuden.stories on YouTube."""
    oauth_cfg = load_youtube_oauth()
    access_token = _refresh_youtube_access_token(oauth_cfg)

    ep, _ = _load_episode_record(episode_id)
    real_id = str(ep["episode_id"])
    src_json = str(ep.get("source_json") or real_id)
    stem = pathlib.Path(src_json).stem

    defaults = build_episode_youtube_metadata(episode_id)
    yt_title = (title.strip() or defaults["youtube_title"])[:100]
    yt_desc = description.strip() or defaults["youtube_description"]
    tags = defaults["tags"]

    video_bytes, canonical_video_gcs = _resolve_video_bytes_and_gcs_uri(ep, override_video_uri=video_uri)

    # Ensure Reel Cover Art exists (generate on-the-fly if not yet created)
    active_cover_uri = cover_gcs_uri.strip() or str(ep.get("cover_gcs_uri") or "")
    thumb_16x9_uri = f"gs://{GCS_BUCKET}/output/{stem}/{stem}_yt_thumb_16x9.jpg"
    gcs = storage.Client(project=PROJECT_ID)
    if not active_cover_uri or not gcs.bucket(GCS_BUCKET).blob(f"output/{stem}/{stem}_yt_thumb_16x9.jpg").exists():
        art = generate_reel_cover_art(episode_id)
        active_cover_uri = art["cover_gcs_uri"]
        thumb_16x9_uri = art["thumb_16x9_gcs_uri"]

    # Step 1: Initiate YouTube Data API v3 resumable upload session
    metadata_body = json.dumps(
        {
            "snippet": {
                "title": yt_title,
                "description": yt_desc,
                "tags": tags,
                "categoryId": "1",  # Film & Animation
                "defaultLanguage": "ja",
                "defaultAudioLanguage": "ja",
            },
            "status": {
                "privacyStatus": privacy_status if privacy_status in {"public", "unlisted", "private"} else "public",
                "selfDeclaredMadeForKids": False,
            },
        }
    ).encode("utf-8")

    init_req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=metadata_body,
        method="POST",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(len(video_bytes)),
            "X-Upload-Content-Type": "video/mp4",
        },
    )
    try:
        with urllib.request.urlopen(init_req, timeout=30) as init_resp:
            upload_url = init_resp.headers.get("Location")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"YouTube upload session failed ({exc.code}): {detail}") from exc

    if not upload_url:
        raise RuntimeError("YouTube resumable upload did not return a Location header.")

    # Step 2: Upload the MP4 video bytes
    put_req = urllib.request.Request(
        upload_url,
        data=video_bytes,
        method="PUT",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Length": str(len(video_bytes)),
            "Content-Type": "video/mp4",
        },
    )
    try:
        with urllib.request.urlopen(put_req, timeout=300) as put_resp:
            yt_res = json.loads(put_resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"YouTube video upload failed ({exc.code}): {detail}") from exc

    video_id = str(yt_res["id"])
    youtube_url = f"https://www.youtube.com/shorts/{video_id}"

    # Step 3: Set custom thumbnail (`thumbnails.set`)
    thumbnail_status = "skipped"
    parsed_thumb = _parse_gs_uri(thumb_16x9_uri)
    if parsed_thumb:
        tbkt, tbp = parsed_thumb
        tblob = gcs.bucket(tbkt).blob(tbp)
        if tblob.exists():
            thumb_bytes = tblob.download_as_bytes()
            thumb_req = urllib.request.Request(
                f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={urllib.parse.quote(video_id)}",
                data=thumb_bytes,
                method="POST",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "image/jpeg",
                    "Content-Length": str(len(thumb_bytes)),
                },
            )
            try:
                with urllib.request.urlopen(thumb_req, timeout=45) as _:
                    thumbnail_status = "uploaded"
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                thumbnail_status = f"warning ({exc.code}): {detail[:180]}"

    # Step 4: Persist YouTube URL, cover art URI, and final video URI in BigQuery
    try:
        _bq().query(
            f"""
            UPDATE {_table('episodes')}
            SET
              status = 'final',
              final_gcs_uri = COALESCE(@final_uri, final_gcs_uri),
              cover_gcs_uri = COALESCE(@cover_uri, cover_gcs_uri),
              youtube_video_id = @vid,
              youtube_url = @yurl,
              updated_at = CURRENT_TIMESTAMP()
            WHERE episode_id = @id
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("final_uri", "STRING", canonical_video_gcs),
                    bigquery.ScalarQueryParameter("cover_uri", "STRING", active_cover_uri),
                    bigquery.ScalarQueryParameter("vid", "STRING", video_id),
                    bigquery.ScalarQueryParameter("yurl", "STRING", youtube_url),
                    bigquery.ScalarQueryParameter("id", "STRING", real_id),
                ]
            ),
        ).result()
    except Exception:
        pass

    return {
        "episode_id": real_id,
        "youtube_video_id": video_id,
        "youtube_url": youtube_url,
        "title": yt_title,
        "privacy_status": privacy_status,
        "cover_gcs_uri": active_cover_uri,
        "thumbnail_status": thumbnail_status,
    }
