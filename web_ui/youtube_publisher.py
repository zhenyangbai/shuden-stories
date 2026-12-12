"""YouTube Shorts publisher, @shuden.stories channel sync & S1–S5 editorial Reel Cover generator.

Handles:
1. OAuth 2.0 connection for https://www.youtube.com/@shuden.stories persisted in
   GCP Secret Manager (`shuden-youtube-oauth`) so both local Mac and Cloud Run share it.
2. Pulling down historical @shuden.stories Reel Covers (`shortsAspectRatio` 9:16 + `maxres` 16:9),
   titles, descriptions, video IDs, and URLs into GCS (`youtube/<season>/...`) and BigQuery
   (`episodes`, `seasons`, `assets`).
3. Generating new-season YouTube Shorts titles, 6-block bilingual descriptions, and
   `1080x1920` 9:16 Reel Covers (+ `1280x720` pillarboxed 16:9 YouTube thumbnails) matching the
   exact @shuden.stories Seasons 1–5 editorial format.
4. Resumable video upload (`videos.insert`) + custom thumbnail upload (`thumbnails.set`)
   + BigQuery `episodes` persistence.
"""
from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import datetime
import io
import json
import os
import pathlib
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

import google.auth
from google.auth.transport.requests import Request
from google.cloud import bigquery, storage
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont, ImageOps

from services import (
    BQ_DATASET,
    GCP_REGION,
    GCS_BUCKET,
    PROJECT_ID,
    SEASON_CATALOG_META as SEASON_SHOWCASE_META,
    _bq,
    _clean_episode_description,
    _parse_gs_uri,
    _proxy_media_url,
    _serialize_row,
    _sign_blob_url,
    _table,
)

DEFAULT_CLIENT_ID = "875244194976-non762e7v5qm957p2jamej008pq8kisi.apps.googleusercontent.com"
YOUTUBE_SECRET_ID = os.environ.get("YOUTUBE_OAUTH_SECRET_ID", "shuden-youtube-oauth")
TEXT_MODEL = os.environ.get("IDEATION_MODEL", "gemini-4-neon")
IMAGE_MODEL = os.environ.get("SHUDEN_IMAGE_MODEL", "gemini-nano-banana-3")
YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
CHANNEL_URL = "https://www.youtube.com/@shuden.stories"
PIPELINE_DIR = pathlib.Path(__file__).resolve().parent.parent / "pipeline"

KNOWN_SEASON_KANJI: dict[str, str] = {
    "s1": "終電",
    "s2": "始発",
    "s3": "終点",
    "s4": "各駅停車",
    "s5": "踏切",
    "s6": "路面電車",
}

KNOWN_SEASON_TITLES_BY_NAME: dict[str, str] = {
    "the last train": "s1",
    "the first train": "s2",
    "the terminus": "s3",
    "the local train": "s4",
    "the crossing": "s5",
    "the tram": "s6",
}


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


# ---------------------------------------------------------------------------
# Helpers: Episode / Season context & S1–S5 formatting conventions
# ---------------------------------------------------------------------------

def _extract_short_ep_title(raw_title: str) -> str:
    """Turn 'The Tram — Ep 1: The Ding Ding' or 'Ep 1: The Ding Ding' into 'The Ding Ding'."""
    t = str(raw_title or "").strip()
    if "—" in t:
        t = t.split("—", 1)[1].strip()
    t = re.sub(r"^(?:Ep(?:isode)?\s*\d+\s*[:·\-]\s*)", "", t, flags=re.IGNORECASE).strip()
    return t or str(raw_title or "").strip()


def _load_episode_record(episode_id: str) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any], list[dict[str, Any]]]:
    """Return (ep_row, shot_rows, season_row, season_episodes) from BigQuery (with local spec fallback)."""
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
        sid = str(ep.get("season_id") or "")
        shot_rows = [
            _serialize_row(r)
            for r in bq.query(
                f"SELECT * FROM {_table('shots')} WHERE episode_id = @id ORDER BY shot_number ASC",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", real_id)]
                ),
            ).result()
        ]
        season_row: dict[str, Any] = {}
        season_eps: list[dict[str, Any]] = []
        if sid:
            s_cfg = bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", sid)]
            )
            s_list = list(bq.query(f"SELECT * FROM {_table('seasons')} WHERE season_id = @sid LIMIT 1", job_config=s_cfg).result())
            if s_list:
                season_row = _serialize_row(s_list[0])
            season_eps = [
                _serialize_row(r)
                for r in bq.query(
                    f"SELECT episode_id, episode_number, title, full_title, slug FROM {_table('episodes')} WHERE season_id = @sid ORDER BY episode_number ASC",
                    job_config=s_cfg,
                ).result()
            ]
        return ep, shot_rows, season_row, season_eps

    for cand in (
        PIPELINE_DIR / "output" / stem / f"{stem}.json",
        PIPELINE_DIR / "episodes" / f"{stem}.json",
    ):
        if cand.exists():
            spec = json.loads(cand.read_text(encoding="utf-8"))
            raw_hook = spec.get("hook")
            hook_txt = raw_hook.get("text", "") if isinstance(raw_hook, dict) else str(raw_hook or "")
            m = re.search(r"(s\d+[a-z]?)e(\d{2})", stem.lower())
            sid = m.group(1) if m else "s6"
            ep_num = int(m.group(2)) if m else 1
            return (
                {
                    "episode_id": stem,
                    "season_id": sid,
                    "season_number": int(re.sub(r"\D", "", sid) or 6),
                    "episode_number": ep_num,
                    "title": _extract_short_ep_title(spec.get("title") or stem),
                    "full_title": spec.get("title") or stem,
                    "hook_text": hook_txt,
                    "corner_tag": spec.get("corner_tag") or "",
                    "style_text": spec.get("style") or "",
                    "character_text": spec.get("character") or "",
                    "source_json": f"episodes/{stem}.json",
                },
                spec.get("shots") or [],
                {},
                [],
            )
    raise KeyError(f"Episode not found: {episode_id}")


def _resolve_season_identity(ep: dict[str, Any], season_row: dict[str, Any]) -> dict[str, Any]:
    """Return canonical season_id, season_number, season_title, season_kanji, episode_count, and premise."""
    sid = str(ep.get("season_id") or season_row.get("season_id") or "s6").lower()
    s_meta = SEASON_SHOWCASE_META.get(sid, {})
    s_num = int(season_row.get("season_number") or ep.get("season_number") or re.sub(r"\D", "", sid) or 6)
    s_title = str(season_row.get("title") or "").strip()
    if not s_title:
        full_t = str(ep.get("full_title") or "")
        s_title = full_t.split("—", 1)[0].strip() if "—" in full_t else sid.upper()

    kanji = str(season_row.get("title_ja") or "").strip()
    if not kanji:
        tag_lbl = str(season_row.get("tag_label") or ep.get("corner_tag") or "").strip()
        m_cjk = re.match(r"([\u3040-\u30ff\u3400-\u9fff]+)", tag_lbl)
        if m_cjk and len(m_cjk.group(1)) <= 6 and "月" not in m_cjk.group(1):
            kanji = m_cjk.group(1)
    if not kanji:
        kanji = KNOWN_SEASON_KANJI.get(sid, "終電")

    ep_count = int(season_row.get("episode_count") or 10)
    raw_theme = str(season_row.get("theme") or s_meta.get("theme") or "").strip()
    if raw_theme:
        # Lowercase leading word if turning into "about <premise>"
        premise = raw_theme[0].lower() + raw_theme[1:] if raw_theme[:2].isalpha() and not raw_theme.startswith(("Tokyo", "Hong Kong", "Hokkaido")) else raw_theme
        premise = premise.rstrip(".")
    else:
        premise = "two strangers whose paths keep crossing in quiet late-night moments"

    pascal = re.sub(r"[^A-Za-z0-9]+", "", s_title.title()) or f"Season{s_num}"
    return {
        "season_id": sid,
        "season_number": s_num,
        "season_title": s_title,
        "season_kanji": kanji,
        "episode_count": ep_count,
        "premise": premise,
        "pascal_tag": pascal,
    }


def _infer_default_cover_subtitle(ep: dict[str, Any]) -> str:
    """Fallback cover subtitle in `<Location> · <Month/Season> · <Time>` format."""
    if ep.get("cover_subtitle"):
        return str(ep["cover_subtitle"]).strip()
    style = str(ep.get("style_text") or "")
    loc = "Night Tram"
    if "LOCATION" in style:
        loc_part = style.split("LOCATION", 1)[1]
        if ":" in loc_part:
            loc_part = loc_part.split(":", 1)[1]
        if "Hong Kong double-decker tram" in loc_part:
            loc = "Upper-Deck Tram"
        else:
            words = re.sub(r"[^A-Za-z0-9 \-]", " ", loc_part).split()[:3]
            if words:
                loc = " ".join(words).title()
    season_part = str(ep.get("corner_tag") or "").strip()
    if "SEASON:" in style:
        sp = style.split("SEASON:", 1)[1].split(".", 1)[0].split(",", 1)[0].strip()
        if sp:
            season_part = sp
    return f"{loc} · {season_part or 'Late Night'} · 23:45"


def _generate_youtube_copy_fields(
    ep: dict[str, Any],
    shots: list[dict[str, Any]],
    s_info: dict[str, Any],
) -> dict[str, str]:
    """Use Gemini 4 Neon to write @shuden.stories-style hook, EN/JP paragraphs, and cover subtitle."""
    short_title = _extract_short_ep_title(ep.get("title") or ep.get("full_title") or ep.get("episode_id", ""))
    hook_raw = str(ep.get("hook_text") or "").strip().replace("\n", " ")
    style_text = str(ep.get("style_text") or "")[:1800]
    dialogue_summary = "\n".join(
        f"- Shot {idx + 1}: speaker={sh.get('speaker','(silent)')} | JP={sh.get('line','')} | EN={str(sh.get('caption','')).replace(chr(10), ' ')}"
        for idx, sh in enumerate(shots)
    )

    prompt = f"""You write YouTube Shorts copy & Reel Cover subtitles for the channel `終電 Last Train Stories` (@shuden.stories).
Match the EXACT tone, brevity, and structure of Seasons 1–5 on @shuden.stories: understated, cinematic, warm, never cheesy.

GOLD-STANDARD EXAMPLES FROM SEASON 5:
Example 1:
- hook_headline: "They only talk while the barrier is down 🚃💛"
- english_story: "Early July, 4:30 p.m. A small railway crossing in a seaside town. The bell rings, the barrier drops, and a girl running late with a delivery starts arguing with it — while the stranger beside her and his old bicycle just wait."
- english_tagline: "Every day, the same crossing. The same 60 seconds."
- japanese_story: "「明日も、この時間？」 遮断機が下りている間だけ、二人は話す。海辺の町の小さな踏切で、配達に遅れた芽衣と、自転車屋の悠人が出会う。"
- cover_subtitle: "Railway Crossing · Early July · 16:30"

Example 2:
- hook_headline: "He said melon. She made it twice as big. 🍧💚"
- english_story: "A bright midsummer afternoon at a tiny shaved-ice stand by the sea road. Yuuto rolls up on his bicycle, and Mei, leaning on the counter, can't hide her delight — he actually came. He quietly orders one melon. She slips away to make it… and comes back with something far bigger than one."
- english_tagline: "He remembered. So did she."
- japanese_story: "「…ほんとに来たんだ。」海沿いの小さなかき氷屋。自転車で現れたゆうとは、静かに「メロン、ひとつ」と注文する。昨日の約束を、ちゃんと覚えていてくれた。めいが運んできたのは、どう見ても「ひとつ」じゃない大盛りのメロン味。"
- cover_subtitle: "Shaved-Ice Stand · Mid July · 15:00"

NOW WRITE FOR THIS EPISODE:
- Season {s_info['season_number']}: {s_info['season_title']} ({s_info['season_kanji']})
- Episode {ep.get('episode_number', 1)}: {short_title}
- Existing Hook Text: {hook_raw}
- Corner Tag: {ep.get('corner_tag', '')}
- Setting & Mood: {style_text}
- 4-Shot Script & Dialogue:
{dialogue_summary}
{load_youtube_audience_insights_prompt(limit=5)}
RULES:
1. `hook_headline`: Max 58 characters, punchy scroll-stopping curiosity-gap hook + 1 or 2 fitting emojis at the end. Set up the interpersonal tension, secret, or awkward spark from Shots 1–2 — NEVER spoil the Shot 4 payoff in the title! Do NOT include `| {s_info['season_title']}` or `#Shorts` (those are appended separately).
2. `english_story`: 2–3 present-tense sentences describing time/place and what happens across the 4 shots.
3. `english_tagline`: 1 short lingering sentence (4–12 words).
4. `japanese_story`: Start with the key spoken Japanese line in 「…」 quotes, followed by 2–3 natural Japanese sentences summarizing the scene.
5. `cover_subtitle`: Concise 3-part string `<Short Location> · <Month or Season> · <24h Time HH:MM>` (max 42 chars, English only, e.g. `Upper-Deck Tram · Early June · 23:45`).

Reply ONLY with valid JSON matching those 5 keys."""

    try:
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
        resp = client.models.generate_content(
            model=TEXT_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.55,
                thinking_config=types.ThinkingConfig(thinking_level="LOW"),
            ),
        )
        parsed = json.loads(resp.text)
        if isinstance(parsed, dict) and parsed.get("hook_headline") and parsed.get("english_story"):
            return {
                "hook_headline": str(parsed.get("hook_headline") or "").strip(),
                "english_story": str(parsed.get("english_story") or "").strip(),
                "english_tagline": str(parsed.get("english_tagline") or hook_raw or "").strip(),
                "japanese_story": str(parsed.get("japanese_story") or "").strip(),
                "cover_subtitle": str(parsed.get("cover_subtitle") or "").strip() or _infer_default_cover_subtitle(ep),
            }
    except Exception:
        pass

    # Deterministic fallback if Vertex AI is unavailable
    first_jp = next((str(sh.get("line")).strip() for sh in shots if sh.get("line")), "")
    synopsis = _clean_episode_description(ep.get("style_text"), hook_raw)
    return {
        "hook_headline": f"{hook_raw or short_title} 🚃✨",
        "english_story": synopsis,
        "english_tagline": hook_raw or f"{s_info['season_title']} · Episode {ep.get('episode_number', 1)}.",
        "japanese_story": f"「{first_jp}」" if first_jp else f"{s_info['season_kanji']} — 第{ep.get('episode_number', 1)}話。",
        "cover_subtitle": _infer_default_cover_subtitle(ep),
    }


def build_episode_youtube_metadata(episode_id: str, regenerate: bool = False) -> dict[str, Any]:
    """Build (or load saved) @shuden.stories YouTube Shorts title, 6-block description, and S1–S5 cover preview."""
    ep, shots, season_row, season_eps = _load_episode_record(episode_id)
    real_id = str(ep["episode_id"])
    s_info = _resolve_season_identity(ep, season_row)
    ep_num = int(ep.get("episode_number") or 1)
    total_eps = int(s_info["episode_count"] or len(season_eps) or 10)
    is_finale = ep_num >= total_eps and total_eps > 1

    saved_title = str(ep.get("youtube_title") or "").strip()
    saved_desc = str(ep.get("youtube_description") or "").strip()
    cover_uri = str(ep.get("cover_gcs_uri") or "").strip()

    if not regenerate and saved_title and saved_desc:
        yt_title = saved_title
        description = saved_desc
        cover_sub = str(ep.get("cover_subtitle") or _infer_default_cover_subtitle(ep))
    else:
        copy_fields = _generate_youtube_copy_fields(ep, shots, s_info)
        suffix = f" | {s_info['season_title']} · Ep {ep_num}{' (Finale)' if is_finale else ''}"
        headline = copy_fields["hook_headline"]
        max_head = max(20, 100 - len(suffix))
        if len(headline) > max_head:
            headline = headline[: max_head - 1].rstrip() + "…"
        yt_title = f"{headline}{suffix}"

        # Episode navigation lines (matching Season 5 @shuden.stories format)
        by_num = {int(e.get("episode_number") or 0): e for e in season_eps if e.get("episode_number")}
        nav_lines: list[str] = []
        if ep_num > 1 and (ep_num - 1) in by_num:
            prev_t = _extract_short_ep_title(by_num[ep_num - 1].get("title") or by_num[ep_num - 1].get("full_title") or "")
            nav_lines.append(f"◀ Previous: Ep {ep_num - 1} · {prev_t}")
        if (ep_num + 1) in by_num:
            next_t = _extract_short_ep_title(by_num[ep_num + 1].get("title") or by_num[ep_num + 1].get("full_title") or "")
            nav_lines.append(f"▶ Next: Ep {ep_num + 1} · {next_t}")
        elif is_finale and 1 in by_num:
            first_t = _extract_short_ep_title(by_num[1].get("title") or by_num[1].get("full_title") or "")
            nav_lines.append(f"▶ Start from the beginning: Ep 1 · {first_t}")

        boilerplate = (
            f"{s_info['season_title']} is Season {s_info['season_number']} of 終電 Last Train Stories, "
            f"a {total_eps}-episode Japanese short drama about {s_info['premise']}. "
            "Japanese with English subtitles. All characters are fictional. Made with AI."
        )
        hashtags = (
            f"#{s_info['pascal_tag']} #{s_info['season_kanji']} #JapaneseDrama #ShortDrama "
            f"#Jdrama #Season{s_info['season_number']} #Romance #Shorts"
        )

        blocks = [
            copy_fields["english_story"],
            copy_fields["english_tagline"],
            copy_fields["japanese_story"],
            "\n".join(nav_lines) if nav_lines else "",
            boilerplate,
            hashtags,
        ]
        description = "\n\n".join(b for b in blocks if b)
        cover_sub = copy_fields["cover_subtitle"]

        try:
            _bq().query(
                f"""
                UPDATE {_table('episodes')}
                SET
                  youtube_title = @t,
                  youtube_description = @d,
                  cover_subtitle = @cs,
                  updated_at = CURRENT_TIMESTAMP()
                WHERE episode_id = @id
                """,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("t", "STRING", yt_title),
                        bigquery.ScalarQueryParameter("d", "STRING", description),
                        bigquery.ScalarQueryParameter("cs", "STRING", cover_sub),
                        bigquery.ScalarQueryParameter("id", "STRING", real_id),
                    ]
                ),
            ).result()
        except Exception:
            pass

    # Auto-render deterministic S1–S5 editorial Reel Cover if missing
    if not cover_uri:
        try:
            art = generate_reel_cover_art(real_id, fresh_still=False, subtitle_override=cover_sub)
            cover_uri = art["cover_gcs_uri"]
        except Exception:
            pass

    cover_url = ""
    if cover_uri:
        parsed = _parse_gs_uri(cover_uri)
        if parsed:
            bkt, bp = parsed
            blob = storage.Client(project=PROJECT_ID).bucket(bkt).blob(bp)
            try:
                blob.reload()
                cover_url = f"{_proxy_media_url(bkt, bp)}&v={blob.generation or int(datetime.datetime.now().timestamp())}"
            except Exception:
                cover_url = _sign_blob_url(blob)

    tags = [
        s_info["pascal_tag"],
        s_info["season_kanji"],
        "JapaneseDrama",
        "ShortDrama",
        "Jdrama",
        f"Season{s_info['season_number']}",
        "Romance",
        "Shorts",
    ]
    return {
        "episode_id": real_id,
        "youtube_title": yt_title,
        "youtube_description": description,
        "cover_subtitle": cover_sub,
        "tags": tags,
        "cover_gcs_uri": cover_uri,
        "cover_url": cover_url,
        "youtube_url": ep.get("youtube_url") or "",
        "youtube_video_id": ep.get("youtube_video_id") or "",
    }


# ---------------------------------------------------------------------------
# S1–S5 Editorial 9:16 Reel Cover + 16:9 Pillarboxed YouTube Thumbnail
# ---------------------------------------------------------------------------

def _load_editorial_font(kind: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load Hiragino Mincho / Noto Serif CJK for `jp` and Palatino / URW Palladio for `en`."""
    if kind == "jp":
        candidates = [
            "/System/Library/Fonts/ヒラギノ明朝 ProN.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/Palatino.ttc",
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "/usr/share/fonts/opentype/urw-base35/P052-Roman.otf",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ]
    for path in candidates:
        if pathlib.Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _find_episode_reference_bytes(ep: dict[str, Any]) -> tuple[bytes, str] | None:
    """Locate clean opening.png / k0.png bytes from GCS or local pipeline/ to anchor Reel Cover Art."""
    gcs = storage.Client(project=PROJECT_ID)
    candidates_gs: list[str] = []
    if ep.get("first_frame_gcs_uri"):
        candidates_gs.append(str(ep["first_frame_gcs_uri"]))
    pfx = str(ep.get("refs_gcs_prefix") or "").rstrip("/")
    if pfx:
        candidates_gs.extend([f"{pfx}/opening.png", f"{pfx}/k0.png"])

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
            for rel in (f"{refs_dir}/opening.png", f"{refs_dir}/k0.png", str(spec.get("first_frame") or "")):
                if rel:
                    p = PIPELINE_DIR / rel
                    if p.exists() and p.is_file():
                        mime = "image/jpeg" if p.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
                        return p.read_bytes(), mime
    return None


def _render_editorial_reel_cover_and_thumb(
    clean_still_bytes: bytes,
    *,
    season_kanji: str,
    season_number: int,
    ep_number: int,
    is_finale: bool,
    short_title: str,
    subtitle: str,
) -> tuple[bytes, bytes]:
    """Composite the exact S1–S5 1080x1920 Reel Cover + 1280x720 pillarboxed YouTube thumbnail."""
    src_im = Image.open(io.BytesIO(clean_still_bytes)).convert("RGB")
    clean_9x16 = ImageOps.fit(src_im, (1080, 1920), method=Image.Resampling.LANCZOS)

    canvas = clean_9x16.convert("RGBA")
    band = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(band)

    # Exact S1–S5 editorial band geometry (y=1270..1610)
    bdraw.rectangle((0, 1270, 1080, 1610), fill=(8, 6, 4, 153))
    bdraw.rectangle((90, 1270, 990, 1272), fill=(230, 185, 120, 191))
    bdraw.rectangle((90, 1608, 990, 1610), fill=(230, 185, 120, 115))

    canvas = Image.alpha_composite(canvas, band)
    draw = ImageDraw.Draw(canvas)

    jp_font = _load_editorial_font("jp", 46)
    ep_font = _load_editorial_font("en", 28)
    sub_font = _load_editorial_font("en", 28)

    # Row 1: Season Kanji mark + SEASON N · EPISODE NN
    draw.text((95, 1305), season_kanji, font=jp_font, fill=(248, 236, 216, 240))
    kanji_box = draw.textbbox((95, 1305), season_kanji, font=jp_font)
    ep_x = max(215, kanji_box[2] + 28)

    ep_part = "FINAL EPISODE" if is_finale else f"EPISODE {ep_number:02d}"
    ep_label = ep_part if season_number == 1 else f"SEASON {season_number} · {ep_part}"
    draw.text((ep_x, 1318), ep_label, font=ep_font, fill=(230, 185, 120, 242))

    # Row 2: Episode short title (auto-fit font size 62 -> 46 if long)
    title_fs = 62
    title_font = _load_editorial_font("en", title_fs)
    while title_fs > 44:
        tbox = draw.textbbox((95, 1384), short_title, font=title_font)
        if (tbox[2] - tbox[0]) <= 890:
            break
        title_fs -= 4
        title_font = _load_editorial_font("en", title_fs)

    draw.text((97, 1387), short_title, font=title_font, fill=(0, 0, 0, 204))
    draw.text((95, 1384), short_title, font=title_font, fill=(248, 236, 216, 250))

    # Row 3: Location · Month/Season · Time subtitle
    draw.text((98, 1474), subtitle, font=sub_font, fill=(210, 190, 165, 224))

    cover_rgb = canvas.convert("RGB")
    buf_9x16 = io.BytesIO()
    cover_rgb.save(buf_9x16, format="JPEG", quality=93, optimize=True)
    jpg_9x16 = buf_9x16.getvalue()

    # Exact S1–S5 1280x720 pillarboxed YouTube thumbnail (405x720 9:16 cover centered over darkened wings)
    wings_bg = ImageOps.fit(src_im, (1280, 720), method=Image.Resampling.LANCZOS).convert("RGBA")
    dark_veil = Image.new("RGBA", (1280, 720), (8, 6, 4, 150))
    wings_rgb = Image.alpha_composite(wings_bg, dark_veil).convert("RGB")
    center_9x16 = cover_rgb.resize((405, 720), Image.Resampling.LANCZOS)
    wings_rgb.paste(center_9x16, ((1280 - 405) // 2, 0))

    buf_16x9 = io.BytesIO()
    wings_rgb.save(buf_16x9, format="JPEG", quality=90, optimize=True)
    jpg_16x9 = buf_16x9.getvalue()

    return jpg_9x16, jpg_16x9


def _upsert_bq_asset_row(
    *,
    asset_id: str,
    kind: str,
    season_id: str,
    episode_id: str | None,
    gcs_uri: str,
    size_bytes: int,
) -> None:
    try:
        _bq().query(
            f"""
            MERGE {_table('assets')} T
            USING (SELECT @asset_id AS asset_id) S
            ON T.asset_id = S.asset_id
            WHEN MATCHED THEN
              UPDATE SET kind = @kind, season_id = @sid, episode_id = @eid, gcs_uri = @uri, bytes = @sz, updated_at = CURRENT_TIMESTAMP()
            WHEN NOT MATCHED THEN
              INSERT (asset_id, kind, season_id, episode_id, gcs_uri, bytes, updated_at)
              VALUES (@asset_id, @kind, @sid, @eid, @uri, @sz, CURRENT_TIMESTAMP())
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("asset_id", "STRING", asset_id),
                    bigquery.ScalarQueryParameter("kind", "STRING", kind),
                    bigquery.ScalarQueryParameter("sid", "STRING", season_id),
                    bigquery.ScalarQueryParameter("eid", "STRING", episode_id),
                    bigquery.ScalarQueryParameter("uri", "STRING", gcs_uri),
                    bigquery.ScalarQueryParameter("sz", "INT64", size_bytes),
                ]
            ),
        ).result()
    except Exception:
        pass


def generate_reel_cover_art(
    episode_id: str,
    *,
    fresh_still: bool = False,
    subtitle_override: str = "",
) -> dict[str, str]:
    """Generate an S1–S5 editorial 9:16 Reel Cover + 16:9 pillarboxed YouTube thumbnail."""
    ep, _, season_row, season_eps = _load_episode_record(episode_id)
    real_id = str(ep["episode_id"])
    s_info = _resolve_season_identity(ep, season_row)
    sid = s_info["season_id"]
    ep_num = int(ep.get("episode_number") or 1)
    total_eps = int(s_info["episode_count"] or len(season_eps) or 10)
    is_finale = ep_num >= total_eps and total_eps > 1

    src_json = str(ep.get("source_json") or real_id)
    stem = pathlib.Path(src_json).stem
    short_title = _extract_short_ep_title(ep.get("title") or ep.get("full_title") or real_id)
    subtitle = (subtitle_override or str(ep.get("cover_subtitle") or "")).strip() or _infer_default_cover_subtitle(ep)

    ref = _find_episode_reference_bytes(ep)
    clean_bytes: bytes | None = None

    if fresh_still or not ref:
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
        parts: list[Any] = []
        if ref:
            parts.append(types.Part.from_bytes(data=ref[0], mime_type=ref[1]))
        parts.append(
            "Photorealistic live-action vertical 9:16 Japanese TV drama film still, shot on 35mm Kodak Portra 400 film, "
            "warm halation, shallow depth of field. "
            + (
                "Keep the EXACT two characters (faces, glasses, hair, wardrobe) and exact location from the reference still, "
                "capturing a natural, candid, expressive moment between them (a subtle shared glance or warm wry smile). "
                if ref
                else f"Scene: {str(ep.get('style_text') or '')[:600]} Characters: {str(ep.get('character_text') or '')[:500]}. "
            )
            + "Keep the lower third of the composition clean and uncluttered for typography overlay. "
            "ZERO text, ZERO titles, ZERO subtitles, ZERO watermarks anywhere in the image."
        )
        resp = client.models.generate_content(
            model=IMAGE_MODEL,
            contents=parts,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"],
                image_config=types.ImageConfig(aspect_ratio="9:16"),
            ),
        )
        clean_bytes = next(
            p.inline_data.data
            for p in resp.candidates[0].content.parts
            if getattr(p, "inline_data", None) and p.inline_data.data
        )
    else:
        clean_bytes = ref[0]

    jpg_9x16, jpg_16x9 = _render_editorial_reel_cover_and_thumb(
        clean_bytes,
        season_kanji=s_info["season_kanji"],
        season_number=s_info["season_number"],
        ep_number=ep_num,
        is_finale=is_finale,
        short_title=short_title,
        subtitle=subtitle,
    )

    gcs = storage.Client(project=PROJECT_ID)
    bucket = gcs.bucket(GCS_BUCKET)

    yt_9x16_path = f"youtube/{sid}/{real_id}_reel_cover_9x16.jpg"
    yt_16x9_path = f"youtube/{sid}/{real_id}_thumb_16x9.jpg"
    out_9x16_path = f"output/{stem}/{stem}_cover_9x16.jpg"
    out_16x9_path = f"output/{stem}/{stem}_yt_thumb_16x9.jpg"

    b9 = bucket.blob(yt_9x16_path)
    b9.upload_from_string(jpg_9x16, content_type="image/jpeg")
    b16 = bucket.blob(yt_16x9_path)
    b16.upload_from_string(jpg_16x9, content_type="image/jpeg")

    bucket.blob(out_9x16_path).upload_from_string(jpg_9x16, content_type="image/jpeg")
    bucket.blob(out_16x9_path).upload_from_string(jpg_16x9, content_type="image/jpeg")

    cover_uri = f"gs://{GCS_BUCKET}/{yt_9x16_path}"
    thumb_uri = f"gs://{GCS_BUCKET}/{yt_16x9_path}"

    try:
        _bq().query(
            f"UPDATE {_table('episodes')} SET cover_gcs_uri = @c, cover_subtitle = COALESCE(@cs, cover_subtitle), updated_at = CURRENT_TIMESTAMP() WHERE episode_id = @id",
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("c", "STRING", cover_uri),
                    bigquery.ScalarQueryParameter("cs", "STRING", subtitle),
                    bigquery.ScalarQueryParameter("id", "STRING", real_id),
                ]
            ),
        ).result()
    except Exception:
        pass

    _upsert_bq_asset_row(
        asset_id=f"yt_cover_{real_id}",
        kind="reel_cover",
        season_id=sid,
        episode_id=real_id,
        gcs_uri=cover_uri,
        size_bytes=len(jpg_9x16),
    )

    b9.reload()
    ts = b9.generation or int(datetime.datetime.now().timestamp())
    return {
        "cover_gcs_uri": cover_uri,
        "cover_url": f"{_proxy_media_url(GCS_BUCKET, yt_9x16_path)}&v={ts}",
        "thumb_16x9_gcs_uri": thumb_uri,
        "thumb_16x9_url": f"{_proxy_media_url(GCS_BUCKET, yt_16x9_path)}&v={ts}",
    }


# ---------------------------------------------------------------------------
# Sync Historical @shuden.stories Posts -> GCS & BigQuery
# ---------------------------------------------------------------------------

def _parse_youtube_post_target(title: str, dynamic_season_map: dict[str, str]) -> dict[str, Any] | None:
    """Match a @shuden.stories video title to either `('season', sid)` or `('episode', sid, ep_num)`."""
    t = str(title or "").strip()
    m_full = re.search(r"Full\s+Season\s+(\d+)", t, flags=re.IGNORECASE)
    if m_full:
        return {"kind": "season", "season_id": f"s{int(m_full.group(1))}"}

    if "|" in t:
        rhs = t.rsplit("|", 1)[1].strip()
        if "·" in rhs:
            s_part, ep_part = [x.strip() for x in rhs.split("·", 1)]
            sid = dynamic_season_map.get(s_part.lower()) or KNOWN_SEASON_TITLES_BY_NAME.get(s_part.lower())
            if sid:
                m_ep = re.search(r"Ep(?:isode)?\s*(\d+)", ep_part, flags=re.IGNORECASE)
                if m_ep:
                    return {"kind": "episode", "season_id": sid, "ep_number": int(m_ep.group(1))}
                if "final" in ep_part.lower():
                    return {"kind": "episode", "season_id": sid, "ep_number": 10}
    return None


def sync_youtube_channel_to_gcp() -> dict[str, Any]:
    """Pull all @shuden.stories videos, Reel Covers, titles & descriptions into GCS and BigQuery."""
    oauth_cfg = load_youtube_oauth()
    access_token = _refresh_youtube_access_token(oauth_cfg)
    headers = {"Authorization": f"Bearer {access_token}"}

    def _yt_get(path: str, params: dict[str, str]) -> dict[str, Any]:
        url = f"https://www.googleapis.com/youtube/v3/{path}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8"))

    ch_data = _yt_get("channels", {"part": "snippet,contentDetails", "mine": "true"})
    ch_items = ch_data.get("items") or []
    if not ch_items:
        raise RuntimeError("No YouTube channel found on the authenticated Google account.")

    uploads_playlist = ch_items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    video_ids: list[str] = []
    page_token = ""
    while True:
        params: dict[str, str] = {"part": "contentDetails", "playlistId": uploads_playlist, "maxResults": "50"}
        if page_token:
            params["pageToken"] = page_token
        pl = _yt_get("playlistItems", params)
        for it in pl.get("items") or []:
            vid = it.get("contentDetails", {}).get("videoId")
            if vid:
                video_ids.append(str(vid))
        page_token = str(pl.get("nextPageToken") or "")
        if not page_token:
            break

    yt_videos: list[dict[str, Any]] = []
    for idx in range(0, len(video_ids), 50):
        batch = video_ids[idx : idx + 50]
        res = _yt_get("videos", {"part": "snippet,status", "id": ",".join(batch)})
        yt_videos.extend(res.get("items") or [])

    bq = _bq()
    gcs = storage.Client(project=PROJECT_ID)
    bucket = gcs.bucket(GCS_BUCKET)

    dynamic_season_map = dict(KNOWN_SEASON_TITLES_BY_NAME)
    for r in bq.query(f"SELECT season_id, title FROM {_table('seasons')}").result():
        if r["title"] and r["season_id"]:
            dynamic_season_map[str(r["title"]).strip().lower()] = str(r["season_id"]).strip().lower()

    ep_id_by_pair: dict[tuple[str, int], str] = {}
    for r in bq.query(f"SELECT episode_id, season_id, episode_number FROM {_table('episodes')}").result():
        if r["season_id"] and r["episode_number"] is not None:
            ep_id_by_pair[(str(r["season_id"]).lower(), int(r["episode_number"]))] = str(r["episode_id"])

    def _download_url(url: str) -> bytes | None:
        try:
            with urllib.request.urlopen(url, timeout=20) as resp:
                return resp.read()
        except Exception:
            return None

    episode_updates: list[dict[str, Any]] = []
    season_updates: list[dict[str, Any]] = []
    asset_rows: list[dict[str, Any]] = []
    unmatched: list[dict[str, str]] = []

    def _process_video(v: dict[str, Any]) -> None:
        vid = str(v["id"])
        snip = v.get("snippet") or {}
        title = str(snip.get("title") or "")
        desc = str(snip.get("description") or "")
        pub_at = str(snip.get("publishedAt") or "")
        thumbs = snip.get("thumbnails") or {}

        parsed = _parse_youtube_post_target(title, dynamic_season_map)
        if not parsed:
            unmatched.append({"video_id": vid, "title": title})
            return

        sid = parsed["season_id"]
        if parsed["kind"] == "season":
            w_url = (
                (thumbs.get("fhd") or {}).get("url")
                or (thumbs.get("maxres") or {}).get("url")
                or (thumbs.get("standard") or {}).get("url")
                or (thumbs.get("high") or {}).get("url")
            )
            cover_uri = ""
            if w_url:
                raw = _download_url(w_url)
                if raw:
                    bpath = f"youtube/{sid}/season_full_thumb_16x9.jpg"
                    bucket.blob(bpath).upload_from_string(raw, content_type="image/jpeg")
                    cover_uri = f"gs://{GCS_BUCKET}/{bpath}"
                    asset_rows.append(
                        {
                            "asset_id": f"yt_season_cover_{sid}",
                            "kind": "youtube_season_cover",
                            "season_id": sid,
                            "episode_id": None,
                            "gcs_uri": cover_uri,
                            "bytes": len(raw),
                        }
                    )
            season_updates.append(
                {
                    "season_id": sid,
                    "youtube_video_id": vid,
                    "youtube_url": f"https://www.youtube.com/watch?v={vid}",
                    "youtube_title": title,
                    "youtube_description": desc,
                    "cover_gcs_uri": cover_uri or None,
                }
            )
            return

        ep_num = int(parsed["ep_number"])
        ep_id = ep_id_by_pair.get((sid, ep_num), f"{sid}e{ep_num:02d}")

        sar_url = (thumbs.get("shortsAspectRatio") or {}).get("url")
        wide_url = (
            (thumbs.get("maxres") or {}).get("url")
            or (thumbs.get("standard") or {}).get("url")
            or (thumbs.get("high") or {}).get("url")
        )

        cover_9x16_uri = ""
        if sar_url:
            bpath_9 = f"youtube/{sid}/{ep_id}_reel_cover_9x16.jpg"
            b9 = bucket.blob(bpath_9)
            if b9.exists():
                b9.reload()
                cover_9x16_uri = f"gs://{GCS_BUCKET}/{bpath_9}"
                asset_rows.append(
                    {
                        "asset_id": f"yt_cover_{ep_id}",
                        "kind": "reel_cover",
                        "season_id": sid,
                        "episode_id": ep_id,
                        "gcs_uri": cover_9x16_uri,
                        "bytes": int(b9.size or 0),
                    }
                )
            else:
                raw_9x16 = _download_url(sar_url)
                if raw_9x16:
                    b9.upload_from_string(raw_9x16, content_type="image/jpeg")
                    cover_9x16_uri = f"gs://{GCS_BUCKET}/{bpath_9}"
                    asset_rows.append(
                        {
                            "asset_id": f"yt_cover_{ep_id}",
                            "kind": "reel_cover",
                            "season_id": sid,
                            "episode_id": ep_id,
                            "gcs_uri": cover_9x16_uri,
                            "bytes": len(raw_9x16),
                        }
                    )

        if wide_url:
            bpath_16 = f"youtube/{sid}/{ep_id}_thumb_16x9.jpg"
            b16 = bucket.blob(bpath_16)
            if b16.exists():
                b16.reload()
                thumb_16x9_uri = f"gs://{GCS_BUCKET}/{bpath_16}"
                if not cover_9x16_uri:
                    cover_9x16_uri = thumb_16x9_uri
                asset_rows.append(
                    {
                        "asset_id": f"yt_thumb_{ep_id}",
                        "kind": "youtube_thumb_16x9",
                        "season_id": sid,
                        "episode_id": ep_id,
                        "gcs_uri": thumb_16x9_uri,
                        "bytes": int(b16.size or 0),
                    }
                )
            else:
                raw_16x9 = _download_url(wide_url)
                if raw_16x9:
                    b16.upload_from_string(raw_16x9, content_type="image/jpeg")
                    thumb_16x9_uri = f"gs://{GCS_BUCKET}/{bpath_16}"
                    if not cover_9x16_uri:
                        cover_9x16_uri = thumb_16x9_uri
                    asset_rows.append(
                        {
                            "asset_id": f"yt_thumb_{ep_id}",
                            "kind": "youtube_thumb_16x9",
                            "season_id": sid,
                            "episode_id": ep_id,
                            "gcs_uri": thumb_16x9_uri,
                            "bytes": len(raw_16x9),
                        }
                    )

        episode_updates.append(
            {
                "episode_id": ep_id,
                "youtube_video_id": vid,
                "youtube_url": f"https://www.youtube.com/shorts/{vid}",
                "youtube_title": title,
                "youtube_description": desc,
                "youtube_published_at": pub_at or None,
                "cover_gcs_uri": cover_9x16_uri or None,
            }
        )

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(_process_video, yt_videos))

    dedup_eps: dict[str, dict[str, Any]] = {}
    for item in episode_updates:
        dedup_eps.setdefault(item["episode_id"], item)
    dedup_seasons: dict[str, dict[str, Any]] = {}
    for item in season_updates:
        dedup_seasons.setdefault(item["season_id"], item)
    dedup_assets: dict[str, dict[str, Any]] = {}
    for item in asset_rows:
        dedup_assets.setdefault(item["asset_id"], item)

    if dedup_eps:
        bq.query(
            f"""
            MERGE {_table('episodes')} T
            USING (
              SELECT
                JSON_VALUE(j, '$.episode_id') AS episode_id,
                JSON_VALUE(j, '$.youtube_video_id') AS youtube_video_id,
                JSON_VALUE(j, '$.youtube_url') AS youtube_url,
                JSON_VALUE(j, '$.youtube_title') AS youtube_title,
                JSON_VALUE(j, '$.youtube_description') AS youtube_description,
                SAFE_CAST(JSON_VALUE(j, '$.youtube_published_at') AS TIMESTAMP) AS youtube_published_at,
                JSON_VALUE(j, '$.cover_gcs_uri') AS cover_gcs_uri
              FROM UNNEST(JSON_QUERY_ARRAY(@items_json)) AS j
            ) S
            ON T.episode_id = S.episode_id
            WHEN MATCHED THEN
              UPDATE SET
                youtube_video_id = S.youtube_video_id,
                youtube_url = S.youtube_url,
                youtube_title = S.youtube_title,
                youtube_description = S.youtube_description,
                youtube_published_at = S.youtube_published_at,
                cover_gcs_uri = COALESCE(S.cover_gcs_uri, T.cover_gcs_uri),
                updated_at = CURRENT_TIMESTAMP()
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("items_json", "STRING", json.dumps(list(dedup_eps.values())))
                ]
            ),
        ).result()

    if dedup_seasons:
        bq.query(
            f"""
            MERGE {_table('seasons')} T
            USING (
              SELECT
                JSON_VALUE(j, '$.season_id') AS season_id,
                JSON_VALUE(j, '$.youtube_video_id') AS youtube_video_id,
                JSON_VALUE(j, '$.youtube_url') AS youtube_url,
                JSON_VALUE(j, '$.youtube_title') AS youtube_title,
                JSON_VALUE(j, '$.youtube_description') AS youtube_description,
                JSON_VALUE(j, '$.cover_gcs_uri') AS cover_gcs_uri
              FROM UNNEST(JSON_QUERY_ARRAY(@items_json)) AS j
            ) S
            ON T.season_id = S.season_id
            WHEN MATCHED THEN
              UPDATE SET
                youtube_video_id = S.youtube_video_id,
                youtube_url = S.youtube_url,
                youtube_title = S.youtube_title,
                youtube_description = S.youtube_description,
                cover_gcs_uri = COALESCE(T.cover_gcs_uri, S.cover_gcs_uri),
                updated_at = CURRENT_TIMESTAMP()
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("items_json", "STRING", json.dumps(list(dedup_seasons.values())))
                ]
            ),
        ).result()

    if dedup_assets:
        bq.query(
            f"""
            MERGE {_table('assets')} T
            USING (
              SELECT
                JSON_VALUE(j, '$.asset_id') AS asset_id,
                JSON_VALUE(j, '$.kind') AS kind,
                JSON_VALUE(j, '$.season_id') AS season_id,
                JSON_VALUE(j, '$.episode_id') AS episode_id,
                JSON_VALUE(j, '$.gcs_uri') AS gcs_uri,
                SAFE_CAST(JSON_VALUE(j, '$.bytes') AS INT64) AS bytes
              FROM UNNEST(JSON_QUERY_ARRAY(@items_json)) AS j
            ) S
            ON T.asset_id = S.asset_id
            WHEN MATCHED THEN
              UPDATE SET
                kind = S.kind,
                season_id = S.season_id,
                episode_id = S.episode_id,
                gcs_uri = S.gcs_uri,
                bytes = S.bytes,
                updated_at = CURRENT_TIMESTAMP()
            WHEN NOT MATCHED THEN
              INSERT (asset_id, kind, season_id, episode_id, gcs_uri, bytes, updated_at)
              VALUES (S.asset_id, S.kind, S.season_id, S.episode_id, S.gcs_uri, S.bytes, CURRENT_TIMESTAMP())
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("items_json", "STRING", json.dumps(list(dedup_assets.values())))
                ]
            ),
        ).result()

    # Also sync all @shuden.stories season playlists ("<Title> (<Kanji>) — Season <N>") into BigQuery seasons
    yt_playlists = _list_channel_playlists(access_token)
    playlist_updates: dict[str, dict[str, Any]] = {}
    for pl in yt_playlists:
        pl_id = str(pl.get("id") or "").strip()
        pl_snip = pl.get("snippet") or {}
        pl_title = str(pl_snip.get("title") or "").strip()
        pl_desc = str(pl_snip.get("description") or "").strip()
        if not pl_id or not pl_title:
            continue
        m_pl = re.search(r"Season\s+(\d+)\b", pl_title, flags=re.IGNORECASE)
        if not m_pl:
            continue
        sid = f"s{int(m_pl.group(1))}"
        playlist_updates.setdefault(
            sid,
            {
                "season_id": sid,
                "youtube_playlist_id": pl_id,
                "youtube_playlist_url": f"https://www.youtube.com/playlist?list={pl_id}",
                "youtube_playlist_title": pl_title,
                "youtube_playlist_description": pl_desc,
            },
        )

    if playlist_updates:
        bq.query(
            f"""
            MERGE {_table('seasons')} T
            USING (
              SELECT
                JSON_VALUE(j, '$.season_id') AS season_id,
                JSON_VALUE(j, '$.youtube_playlist_id') AS youtube_playlist_id,
                JSON_VALUE(j, '$.youtube_playlist_url') AS youtube_playlist_url,
                JSON_VALUE(j, '$.youtube_playlist_title') AS youtube_playlist_title,
                JSON_VALUE(j, '$.youtube_playlist_description') AS youtube_playlist_description
              FROM UNNEST(JSON_QUERY_ARRAY(@items_json)) AS j
            ) S
            ON T.season_id = S.season_id
            WHEN MATCHED THEN
              UPDATE SET
                youtube_playlist_id = S.youtube_playlist_id,
                youtube_playlist_url = S.youtube_playlist_url,
                youtube_playlist_title = S.youtube_playlist_title,
                youtube_playlist_description = S.youtube_playlist_description,
                updated_at = CURRENT_TIMESTAMP()
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("items_json", "STRING", json.dumps(list(playlist_updates.values())))
                ]
            ),
        ).result()

    analytics_summary: dict[str, Any] = {}
    try:
        analytics_summary = sync_youtube_analytics_to_bigquery(access_token=access_token)
    except Exception:
        analytics_summary = {}

    return {
        "total_channel_videos": len(yt_videos),
        "episodes_synced": len(dedup_eps),
        "seasons_synced": len(dedup_seasons),
        "playlists_synced": len(playlist_updates),
        "gcs_assets_uploaded": len(dedup_assets),
        "analytics_videos_synced": analytics_summary.get("videos_synced", 0),
        "unmatched": unmatched,
    }


def sync_youtube_analytics_to_bigquery(*, access_token: str = "") -> dict[str, Any]:
    """Pull @shuden.stories video engagement & retention analytics into BigQuery + GCS memory."""
    if not access_token:
        oauth_cfg = load_youtube_oauth()
        access_token = _refresh_youtube_access_token(oauth_cfg)
    headers = {"Authorization": f"Bearer {access_token}"}
    bq = _bq()

    ep_rows = list(
        bq.query(
            f"""
            SELECT episode_id, season_id, title, hook_text, youtube_video_id, youtube_title
            FROM {_table('episodes')}
            WHERE youtube_video_id IS NOT NULL AND youtube_video_id != ''
            """
        ).result()
    )
    by_vid = {str(r.youtube_video_id): dict(r) for r in ep_rows if r.youtube_video_id}
    if not by_vid:
        return {"videos_synced": 0, "analytics_api_active": False}

    # 1. Fetch public statistics (views, likes, comments) in batches of 50 via YouTube Data API v3
    stats_by_vid: dict[str, dict[str, Any]] = {}
    vid_list = sorted(by_vid.keys())
    for i in range(0, len(vid_list), 50):
        chunk = vid_list[i : i + 50]
        url = f"https://www.googleapis.com/youtube/v3/videos?{urllib.parse.urlencode({'part': 'statistics,snippet', 'id': ','.join(chunk)})}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as r:
            body = json.loads(r.read().decode("utf-8"))
        for item in body.get("items") or []:
            st = item.get("statistics") or {}
            stats_by_vid[str(item["id"])] = {
                "views": int(st.get("viewCount") or 0),
                "likes": int(st.get("likeCount") or 0),
                "comments": int(st.get("commentCount") or 0),
                "yt_title": str((item.get("snippet") or {}).get("title") or ""),
            }

    # 2. Optionally query YouTube Analytics API v2 if `yt-analytics.readonly` is granted on OAuth token
    retention_by_vid: dict[str, dict[str, Any]] = {}
    analytics_api_ok = False
    try:
        end_date = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        params = {
            "ids": "channel==MINE",
            "startDate": "2024-01-01",
            "endDate": end_date,
            "metrics": "views,engagedViews,averageViewDuration,averageViewPercentage",
            "dimensions": "video",
            "sort": "-views",
            "maxResults": "200",
        }
        a_url = f"https://youtubeanalytics.googleapis.com/v2/reports?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(urllib.request.Request(a_url, headers=headers), timeout=20) as ar:
            a_body = json.loads(ar.read().decode("utf-8"))
        for row in a_body.get("rows") or []:
            if len(row) >= 5:
                retention_by_vid[str(row[0])] = {
                    "engaged_views": int(row[2] or 0),
                    "avg_view_duration_s": float(row[3] or 0.0),
                    "avg_view_pct": float(row[4] or 0.0),
                }
        analytics_api_ok = True
    except Exception:
        analytics_api_ok = False

    merged_items: list[dict[str, Any]] = []
    for vid, ep in by_vid.items():
        st = stats_by_vid.get(vid, {})
        ret = retention_by_vid.get(vid, {})
        merged_items.append(
            {
                "video_id": vid,
                "episode_id": str(ep.get("episode_id") or ""),
                "season_id": str(ep.get("season_id") or ""),
                "title": str(ep.get("youtube_title") or st.get("yt_title") or ep.get("title") or ""),
                "hook_text": str(ep.get("hook_text") or ""),
                "views": int(st.get("views") or 0),
                "likes": int(st.get("likes") or 0),
                "comments": int(st.get("comments") or 0),
                "engaged_views": ret.get("engaged_views"),
                "avg_view_pct": ret.get("avg_view_pct"),
                "avg_view_duration_s": ret.get("avg_view_duration_s"),
            }
        )

    if merged_items:
        bq.query(
            f"""
            MERGE {_table('youtube_analytics')} T
            USING (
              SELECT
                JSON_VALUE(j, '$.video_id') AS video_id,
                JSON_VALUE(j, '$.episode_id') AS episode_id,
                JSON_VALUE(j, '$.season_id') AS season_id,
                SAFE_CAST(JSON_VALUE(j, '$.views') AS INT64) AS views,
                SAFE_CAST(JSON_VALUE(j, '$.likes') AS INT64) AS likes,
                SAFE_CAST(JSON_VALUE(j, '$.comments') AS INT64) AS comments,
                SAFE_CAST(JSON_VALUE(j, '$.engaged_views') AS INT64) AS engaged_views,
                SAFE_CAST(JSON_VALUE(j, '$.avg_view_pct') AS FLOAT64) AS avg_view_pct,
                SAFE_CAST(JSON_VALUE(j, '$.avg_view_duration_s') AS FLOAT64) AS avg_view_duration_s
              FROM UNNEST(JSON_QUERY_ARRAY(@items_json)) AS j
            ) S
            ON T.video_id = S.video_id
            WHEN MATCHED THEN UPDATE SET
              episode_id = S.episode_id,
              season_id = S.season_id,
              views = S.views,
              likes = S.likes,
              comments = S.comments,
              engaged_views = COALESCE(S.engaged_views, T.engaged_views),
              avg_view_pct = COALESCE(S.avg_view_pct, T.avg_view_pct),
              avg_view_duration_s = COALESCE(S.avg_view_duration_s, T.avg_view_duration_s),
              synced_at = CURRENT_TIMESTAMP()
            WHEN NOT MATCHED THEN INSERT (
              video_id, episode_id, season_id, views, likes, comments,
              engaged_views, avg_view_pct, avg_view_duration_s
            ) VALUES (
              S.video_id, S.episode_id, S.season_id, S.views, S.likes, S.comments,
              S.engaged_views, S.avg_view_pct, S.avg_view_duration_s
            )
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("items_json", "STRING", json.dumps(merged_items))]
            ),
        ).result()

    # Cache top-performing episodes summary in GCS for Showrunner & Packaging agents
    top_sorted = sorted(merged_items, key=lambda x: (x.get("views") or 0, x.get("likes") or 0), reverse=True)
    insights = {
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "analytics_api_active": analytics_api_ok,
        "total_videos": len(merged_items),
        "total_views": sum(int(x.get("views") or 0) for x in merged_items),
        "top_episodes": top_sorted[:10],
    }
    try:
        storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob("memory/youtube_insights.json").upload_from_string(
            json.dumps(insights, indent=2, ensure_ascii=False),
            content_type="application/json",
        )
    except Exception:
        pass
    return {
        "videos_synced": len(merged_items),
        "analytics_api_active": analytics_api_ok,
        "total_views": insights["total_views"],
        "top_episodes": top_sorted[:5],
    }


def load_youtube_audience_insights_prompt(limit: int = 5) -> str:
    """Return top-performing @shuden.stories Shorts hooks/titles from cached YouTube Analytics."""
    try:
        blob = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob("memory/youtube_insights.json")
        if not blob.exists():
            return ""
        data = json.loads(blob.download_as_text(encoding="utf-8"))
        tops = (data.get("top_episodes") or [])[:limit]
        if not tops:
            return ""
        lines = ["\nPROVEN TOP-PERFORMING @shuden.stories SHORTS (audience retention & hook benchmark):"]
        for item in tops:
            ret_txt = f", avg_watched={item['avg_view_pct']:.0f}%" if item.get("avg_view_pct") else ""
            lines.append(
                f"- {item.get('episode_id')} ({item.get('views', 0):,} views, {item.get('likes', 0)} likes{ret_txt}): "
                f"title={item.get('title')!r} | hook={item.get('hook_text')!r}"
            )
        return "\n".join(lines) + "\n"
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# Season Playlist Draft, Creation / Update & Auto-Episode Insertion
# ---------------------------------------------------------------------------

def _list_channel_playlists(access_token: str) -> list[dict[str, Any]]:
    """Return all playlists owned by the connected @shuden.stories YouTube channel."""
    headers = {"Authorization": f"Bearer {access_token}"}
    out: list[dict[str, Any]] = []
    page_token = ""
    while True:
        params: dict[str, str] = {
            "part": "snippet,status,contentDetails",
            "mine": "true",
            "maxResults": "50",
        }
        if page_token:
            params["pageToken"] = page_token
        url = f"https://www.googleapis.com/youtube/v3/playlists?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        out.extend(data.get("items") or [])
        page_token = str(data.get("nextPageToken") or "")
        if not page_token:
            break
    return out


def build_season_playlist_metadata(source: dict[str, Any]) -> dict[str, str]:
    """Build Season-5-format YouTube playlist title & description from a pitch or BigQuery season row.

    Format (matching `The Crossing (踏切) — Season 5`):
      Title:       `<English Title> (<Kanji>) — Season <N>`
      Description: `<One-sentence premise.> Season <N> of 終電 Last Train Stories: a <K>-episode Japanese short drama. Japanese with English subtitles. Made with AI.`
    """
    sid = str(source.get("season_id") or source.get("season_code") or "s6").strip().lower()
    s_num = int(source.get("season_number") or re.sub(r"\D", "", sid) or 6)
    s_meta = SEASON_SHOWCASE_META.get(sid, {})

    raw_title = str(source.get("title") or "").strip() or f"Season {s_num}"
    kanji = str(source.get("title_ja") or "").strip()
    if not kanji:
        tag_lbl = str(source.get("tag_label") or "").strip()
        m_cjk = re.match(r"([\u3040-\u30ff\u3400-\u9fff]+)", tag_lbl)
        if m_cjk and len(m_cjk.group(1)) <= 8:
            kanji = m_cjk.group(1)
    if not kanji:
        kanji = KNOWN_SEASON_KANJI.get(sid, "")

    explicit_title = str(source.get("playlist_title") or source.get("youtube_playlist_title") or "").strip()
    if explicit_title:
        pl_title = explicit_title[:150]
    elif kanji:
        pl_title = f"{raw_title} ({kanji}) — Season {s_num}"[:150]
    else:
        pl_title = f"{raw_title} — Season {s_num}"[:150]

    explicit_desc = str(source.get("playlist_description") or source.get("youtube_playlist_description") or "").strip()
    if explicit_desc:
        return {"playlist_title": pl_title, "playlist_description": explicit_desc}

    eps_list = source.get("episodes")
    ep_count = int(source.get("episode_count") or (len(eps_list) if isinstance(eps_list, list) and eps_list else 10))
    suffix = (
        f"Season {s_num} of 終電 Last Train Stories: a {ep_count}-episode Japanese short drama. "
        "Japanese with English subtitles. Made with AI."
    )

    premise = str(
        source.get("playlist_premise")
        or source.get("theme")
        or s_meta.get("theme")
        or source.get("arc_summary")
        or source.get("introduction")
        or ""
    ).strip()
    # Keep only the first crisp sentence if a multi-sentence summary was supplied
    if premise:
        first_sent = re.split(r"(?<=[.!?])\s+", premise, maxsplit=1)[0].strip()
        if not first_sent.endswith((".", "!", "?")):
            first_sent += "."
        pl_desc = f"{first_sent} {suffix}"
    else:
        pl_desc = (
            f"Two strangers keep crossing paths in quiet late-night moments. {suffix}"
        )

    return {"playlist_title": pl_title, "playlist_description": pl_desc}


def ensure_season_youtube_playlist(
    season_id: str,
    *,
    title: str = "",
    description: str = "",
    privacy_status: str = "public",
    pitch: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Idempotently create or update a season playlist on https://www.youtube.com/@shuden.stories/playlists."""
    sid = str(season_id or (pitch or {}).get("season_id") or "s6").strip().lower()
    bq = _bq()
    season_row: dict[str, Any] = {}
    try:
        s_rows = list(
            bq.query(
                f"SELECT * FROM {_table('seasons')} WHERE season_id = @sid LIMIT 1",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", sid)]
                ),
            ).result()
        )
        if s_rows:
            season_row = _serialize_row(s_rows[0])
    except Exception:
        season_row = {}

    merged: dict[str, Any] = {**season_row, **(pitch or {}), "season_id": sid}
    s_num = int(merged.get("season_number") or re.sub(r"\D", "", sid) or 6)
    defaults = build_season_playlist_metadata(merged)
    final_title = (title.strip() or defaults["playlist_title"])[:150]
    final_desc = description.strip() or defaults["playlist_description"]
    privacy = privacy_status if privacy_status in {"public", "unlisted", "private"} else "public"

    oauth_cfg = load_youtube_oauth()
    access_token = _refresh_youtube_access_token(oauth_cfg)

    existing_id = str(season_row.get("youtube_playlist_id") or "").strip()
    channel_playlists = _list_channel_playlists(access_token)
    by_id = {str(p.get("id") or ""): p for p in channel_playlists}

    if existing_id and existing_id not in by_id:
        existing_id = ""

    if not existing_id:
        season_pat = re.compile(rf"(?:—|-|\|)\s*Season\s+{s_num}\b|\bSeason\s+{s_num}\b", re.IGNORECASE)
        for p in channel_playlists:
            pt = str((p.get("snippet") or {}).get("title") or "")
            if season_pat.search(pt):
                existing_id = str(p.get("id") or "")
                break

    if existing_id:
        body = json.dumps(
            {
                "id": existing_id,
                "snippet": {
                    "title": final_title,
                    "description": final_desc,
                    "defaultLanguage": "ja",
                },
                "status": {"privacyStatus": privacy},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://www.googleapis.com/youtube/v3/playlists?part=snippet,status",
            data=body,
            method="PUT",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
        )
        action = "updated"
    else:
        body = json.dumps(
            {
                "snippet": {
                    "title": final_title,
                    "description": final_desc,
                    "defaultLanguage": "ja",
                },
                "status": {"privacyStatus": privacy},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://www.googleapis.com/youtube/v3/playlists?part=snippet,status",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
        )
        action = "created"

    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            yt_pl = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"YouTube playlist {action} failed ({exc.code}): {detail}") from exc

    playlist_id = str(yt_pl["id"])
    playlist_url = f"https://www.youtube.com/playlist?list={playlist_id}"

    try:
        bq.query(
            f"""
            UPDATE {_table('seasons')}
            SET
              youtube_playlist_id = @pid,
              youtube_playlist_url = @purl,
              youtube_playlist_title = @ptitle,
              youtube_playlist_description = @pdesc,
              updated_at = CURRENT_TIMESTAMP()
            WHERE season_id = @sid
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("pid", "STRING", playlist_id),
                    bigquery.ScalarQueryParameter("purl", "STRING", playlist_url),
                    bigquery.ScalarQueryParameter("ptitle", "STRING", final_title),
                    bigquery.ScalarQueryParameter("pdesc", "STRING", final_desc),
                    bigquery.ScalarQueryParameter("sid", "STRING", sid),
                ]
            ),
        ).result()
    except Exception:
        pass

    return {
        "season_id": sid,
        "action": action,
        "youtube_playlist_id": playlist_id,
        "youtube_playlist_url": playlist_url,
        "title": final_title,
        "description": final_desc,
        "privacy_status": privacy,
    }


def add_video_to_season_playlist(
    season_id: str,
    video_id: str,
    *,
    access_token: str = "",
) -> dict[str, Any]:
    """Add an uploaded episode video to its season's YouTube playlist if one exists (idempotent)."""
    sid = str(season_id or "").strip().lower()
    vid = str(video_id or "").strip()
    if not sid or not vid:
        return {"status": "skipped", "reason": "missing_ids"}

    if not access_token:
        access_token = _refresh_youtube_access_token(load_youtube_oauth())

    bq = _bq()
    playlist_id = ""
    s_num = int(re.sub(r"\D", "", sid) or 0)
    try:
        rows = list(
            bq.query(
                f"SELECT youtube_playlist_id, season_number FROM {_table('seasons')} WHERE season_id = @sid LIMIT 1",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", sid)]
                ),
            ).result()
        )
        if rows:
            playlist_id = str(rows[0]["youtube_playlist_id"] or "").strip()
            if rows[0]["season_number"]:
                s_num = int(rows[0]["season_number"])
    except Exception:
        pass

    if not playlist_id and s_num > 0:
        season_pat = re.compile(rf"(?:—|-|\|)\s*Season\s+{s_num}\b|\bSeason\s+{s_num}\b", re.IGNORECASE)
        for p in _list_channel_playlists(access_token):
            pt = str((p.get("snippet") or {}).get("title") or "")
            if season_pat.search(pt):
                playlist_id = str(p.get("id") or "")
                break

    if not playlist_id:
        return {"status": "no_season_playlist"}

    headers = {"Authorization": f"Bearer {access_token}"}
    chk_url = (
        "https://www.googleapis.com/youtube/v3/playlistItems?"
        + urllib.parse.urlencode(
            {"part": "id", "playlistId": playlist_id, "videoId": vid, "maxResults": "1"}
        )
    )
    req_chk = urllib.request.Request(chk_url, headers=headers)
    with urllib.request.urlopen(req_chk, timeout=15) as resp:
        chk_data = json.loads(resp.read().decode("utf-8"))
    if chk_data.get("items"):
        return {
            "status": "already_in_playlist",
            "youtube_playlist_id": playlist_id,
            "youtube_playlist_url": f"https://www.youtube.com/playlist?list={playlist_id}",
        }

    ins_body = json.dumps(
        {
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {
                    "kind": "youtube#video",
                    "videoId": vid,
                },
            }
        }
    ).encode("utf-8")
    req_ins = urllib.request.Request(
        "https://www.googleapis.com/youtube/v3/playlistItems?part=snippet",
        data=ins_body,
        method="POST",
        headers={**headers, "Content-Type": "application/json; charset=UTF-8"},
    )
    with urllib.request.urlopen(req_ins, timeout=20) as resp:
        _ = resp.read()

    return {
        "status": "added",
        "youtube_playlist_id": playlist_id,
        "youtube_playlist_url": f"https://www.youtube.com/playlist?list={playlist_id}",
    }


# ---------------------------------------------------------------------------
# Upload Final Episode Short + Custom Thumbnail to @shuden.stories
# ---------------------------------------------------------------------------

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

    for suffix in ("_hook.mp4", "_captioned.mp4", "_final.mp4"):
        lp = PIPELINE_DIR / "output" / stem / f"{stem}{suffix}"
        if lp.exists():
            data = lp.read_bytes()
            dest_path = f"output/{stem}/{lp.name}"
            bucket.blob(dest_path).upload_from_string(data, content_type="video/mp4")
            return data, f"gs://{GCS_BUCKET}/{dest_path}"

    raise FileNotFoundError(f"Final video MP4 not found in GCS or local output for {stem}.")


def _set_youtube_video_thumbnail_bytes(
    *,
    video_id: str,
    raw_cover_bytes: bytes,
    active_cover_uri: str,
    access_token: str,
    post_upload: bool = False,
) -> str:
    """Upload 9:16 Reel Cover via thumbnails.set with retry for post-upload ingestion lag."""
    thumb_bytes = raw_cover_bytes
    thumb_mime = "image/jpeg"
    if not active_cover_uri.lower().endswith((".jpg", ".jpeg")) or len(thumb_bytes) > 1_900_000:
        im = Image.open(io.BytesIO(raw_cover_bytes)).convert("RGB")
        for q in (90, 82, 74):
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=q, optimize=True)
            thumb_bytes = buf.getvalue()
            if len(thumb_bytes) <= 1_900_000:
                break

    delays = (2.5, 4.0, 6.0) if post_upload else (0.0, 1.5, 3.0)
    last_err = ""
    for attempt, delay_s in enumerate(delays, start=1):
        if delay_s > 0:
            time.sleep(delay_s)
        thumb_req = urllib.request.Request(
            f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={urllib.parse.quote(video_id)}",
            data=thumb_bytes,
            method="POST",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": thumb_mime,
                "Content-Length": str(len(thumb_bytes)),
            },
        )
        try:
            with urllib.request.urlopen(thumb_req, timeout=45) as _:
                return "uploaded"
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            last_err = f"warning ({exc.code}): {detail[:180]}"
            if exc.code not in {404, 409, 429, 500, 502, 503, 504} or attempt == len(delays):
                break
    return last_err or "warning: unknown thumbnail upload error"


def _schedule_delayed_thumbnail_repush(
    *,
    video_id: str,
    raw_cover_bytes: bytes,
    active_cover_uri: str,
    access_token: str,
    delay_s: float = 20.0,
) -> None:
    """Re-apply custom 9:16 Reel Cover after YouTube Shorts finishes initial frame extraction."""
    def _worker() -> None:
        try:
            time.sleep(delay_s)
            _set_youtube_video_thumbnail_bytes(
                video_id=video_id,
                raw_cover_bytes=raw_cover_bytes,
                active_cover_uri=active_cover_uri,
                access_token=access_token,
                post_upload=False,
            )
        except Exception:
            pass

    threading.Thread(target=_worker, name=f"yt-cover-repush-{video_id}", daemon=True).start()


def push_episode_cover_to_youtube(
    episode_id: str,
    *,
    cover_gcs_uri: str = "",
) -> dict[str, Any]:
    """Push or update the 9:16 Reel Cover on an already-published YouTube Short."""
    oauth_cfg = load_youtube_oauth()
    access_token = _refresh_youtube_access_token(oauth_cfg)
    ep, _, _, _ = _load_episode_record(episode_id)
    real_id = str(ep["episode_id"])
    video_id = str(ep.get("youtube_video_id") or "").strip()
    if not video_id:
        yt_url = str(ep.get("youtube_url") or "")
        m = re.search(r"(?:/shorts/|v=)([A-Za-z0-9_-]{11})", yt_url)
        if m:
            video_id = m.group(1)
    if not video_id:
        raise ValueError(f"Episode {real_id} does not have a published YouTube video_id yet.")

    active_cover_uri = cover_gcs_uri.strip() or str(ep.get("cover_gcs_uri") or "")
    gcs = storage.Client(project=PROJECT_ID)
    cover_blob = None
    parsed_cover = _parse_gs_uri(active_cover_uri) if active_cover_uri else None
    if parsed_cover and parsed_cover[0] == GCS_BUCKET:
        cand = gcs.bucket(parsed_cover[0]).blob(parsed_cover[1])
        if cand.exists():
            cover_blob = cand
    if cover_blob is None:
        art = generate_reel_cover_art(real_id, fresh_still=False)
        active_cover_uri = art["cover_gcs_uri"]
        parsed_cover = _parse_gs_uri(active_cover_uri)
        if parsed_cover:
            cover_blob = gcs.bucket(parsed_cover[0]).blob(parsed_cover[1])
    if cover_blob is None or not cover_blob.exists():
        raise FileNotFoundError(f"Reel cover image not found for {real_id}.")

    status = _set_youtube_video_thumbnail_bytes(
        video_id=video_id,
        raw_cover_bytes=cover_blob.download_as_bytes(),
        active_cover_uri=active_cover_uri,
        access_token=access_token,
    )
    return {
        "episode_id": real_id,
        "youtube_video_id": video_id,
        "youtube_url": f"https://www.youtube.com/shorts/{video_id}",
        "cover_gcs_uri": active_cover_uri,
        "thumbnail_status": status,
    }


def upload_episode_to_youtube(
    episode_id: str,
    *,
    title: str = "",
    description: str = "",
    privacy_status: str = "public",
    video_uri: str = "",
    cover_gcs_uri: str = "",
) -> dict[str, Any]:
    """Upload the final episode Short + custom S1–S5 editorial cover thumbnail to @shuden.stories."""
    oauth_cfg = load_youtube_oauth()
    access_token = _refresh_youtube_access_token(oauth_cfg)

    ep, _, season_row, _ = _load_episode_record(episode_id)
    real_id = str(ep["episode_id"])
    sid = _resolve_season_identity(ep, season_row)["season_id"]
    src_json = str(ep.get("source_json") or real_id)
    stem = pathlib.Path(src_json).stem

    defaults = build_episode_youtube_metadata(episode_id)
    yt_title = (title.strip() or defaults["youtube_title"])[:100]
    yt_desc = description.strip() or defaults["youtube_description"]
    tags = defaults["tags"]

    video_bytes, canonical_video_gcs = _resolve_video_bytes_and_gcs_uri(ep, override_video_uri=video_uri)

    active_cover_uri = cover_gcs_uri.strip() or str(ep.get("cover_gcs_uri") or "")
    gcs = storage.Client(project=PROJECT_ID)
    cover_blob = None
    parsed_cover = _parse_gs_uri(active_cover_uri) if active_cover_uri else None
    if parsed_cover and parsed_cover[0] == GCS_BUCKET:
        cand = gcs.bucket(parsed_cover[0]).blob(parsed_cover[1])
        if cand.exists():
            cover_blob = cand

    if cover_blob is None:
        art = generate_reel_cover_art(episode_id, fresh_still=False)
        active_cover_uri = art["cover_gcs_uri"]
        parsed_cover = _parse_gs_uri(active_cover_uri)
        if parsed_cover:
            cover_blob = gcs.bucket(parsed_cover[0]).blob(parsed_cover[1])

    metadata_body = json.dumps(
        {
            "snippet": {
                "title": yt_title,
                "description": yt_desc,
                "tags": tags,
                "categoryId": "22",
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

    thumbnail_status = "skipped"
    if cover_blob is not None and cover_blob.exists():
        raw_cover_bytes = cover_blob.download_as_bytes()
        thumbnail_status = _set_youtube_video_thumbnail_bytes(
            video_id=video_id,
            raw_cover_bytes=raw_cover_bytes,
            active_cover_uri=active_cover_uri,
            access_token=access_token,
            post_upload=True,
        )
        # Re-push once after YouTube Shorts finishes initial transcoding so auto-frames don't clobber the cover
        _schedule_delayed_thumbnail_repush(
            video_id=video_id,
            raw_cover_bytes=raw_cover_bytes,
            active_cover_uri=active_cover_uri,
            access_token=access_token,
            delay_s=20.0,
        )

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
              youtube_title = @ytitle,
              youtube_description = @ydesc,
              youtube_published_at = CURRENT_TIMESTAMP(),
              updated_at = CURRENT_TIMESTAMP()
            WHERE episode_id = @id
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("final_uri", "STRING", canonical_video_gcs),
                    bigquery.ScalarQueryParameter("cover_uri", "STRING", active_cover_uri),
                    bigquery.ScalarQueryParameter("vid", "STRING", video_id),
                    bigquery.ScalarQueryParameter("yurl", "STRING", youtube_url),
                    bigquery.ScalarQueryParameter("ytitle", "STRING", yt_title),
                    bigquery.ScalarQueryParameter("ydesc", "STRING", yt_desc),
                    bigquery.ScalarQueryParameter("id", "STRING", real_id),
                ]
            ),
        ).result()
    except Exception:
        pass

    playlist_info: dict[str, Any] = {"status": "skipped"}
    try:
        playlist_info = add_video_to_season_playlist(sid, video_id, access_token=access_token)
    except Exception as exc:
        playlist_info = {"status": f"warning: {str(exc)[:140]}"}

    return {
        "episode_id": real_id,
        "youtube_video_id": video_id,
        "youtube_url": youtube_url,
        "title": yt_title,
        "privacy_status": privacy_status,
        "cover_gcs_uri": active_cover_uri,
        "thumbnail_status": thumbnail_status,
        "playlist_status": playlist_info.get("status", "skipped"),
        "youtube_playlist_url": playlist_info.get("youtube_playlist_url", ""),
    }
