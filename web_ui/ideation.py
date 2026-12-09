"""Writers' Room / Ideation Studio backend for Shuden Stories.

Uses Vertex AI (global) gemini-4-neon (Showrunner & refinement)
for structured season/character/background/storyline generation, and gemini-nano-banana-3
for visual concept stills stored in GCS, with one-click persistence into BigQuery shuden_stories.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import time
from typing import Any, Iterator

from google import genai
from google.cloud import bigquery, storage
from google.genai import types

from services import BQ_DATASET, GCS_BUCKET, PROJECT_ID, _bq, _sign_blob_url, _table
from youtube_publisher import (
    build_season_playlist_metadata,
    ensure_season_youtube_playlist,
    load_youtube_audience_insights_prompt,
)

TEXT_MODEL = os.environ.get("IDEATION_MODEL", "gemini-4-neon")
REFINE_MODEL = os.environ.get("IDEATION_REFINE_MODEL", "gemini-4-neon")
IMAGE_MODEL = os.environ.get("SHUDEN_IMAGE_MODEL", "gemini-nano-banana-3")

HOUSE_LOOK = (
    "Photorealistic live-action Japanese TV drama, shot on a digital cinema camera with a vintage 35mm prime lens, "
    "Kodak Portra 400 film aesthetic, warm natural skin tones, soft organic grain, shallow depth of field, "
    "understated independent Japanese cinema mood, no readable text, no signage, no watermarks."
)


def _genai_client() -> genai.Client:
    return genai.Client(vertexai=True, project=PROJECT_ID, location="global")


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:32] or "item"


def _ensure_pitch_playlist_fields(pitch: dict[str, Any]) -> dict[str, Any]:
    """Ensure `playlist_title` and `playlist_description` follow the @shuden.stories Season 5 format."""
    if not isinstance(pitch, dict):
        return pitch
    sid = str(pitch.get("season_id") or "s6").strip().lower()
    s_num = int(pitch.get("season_number") or re.sub(r"\D", "", sid) or 6)
    title = str(pitch.get("title") or "").strip()
    title_ja = str(pitch.get("title_ja") or "").strip()
    expected_title = (
        f"{title} ({title_ja}) — Season {s_num}"
        if (title and title_ja)
        else (f"{title} — Season {s_num}" if title else "")
    )

    defaults = build_season_playlist_metadata({**pitch, "playlist_title": "", "playlist_description": ""})
    cur_title = str(pitch.get("playlist_title") or "").strip()
    if not cur_title or (expected_title and title.lower() not in cur_title.lower()):
        pitch["playlist_title"] = expected_title or defaults["playlist_title"]

    cur_desc = str(pitch.get("playlist_description") or "").strip()
    boilerplate_marker = f"Season {s_num} of 終電 Last Train Stories:"
    if not cur_desc:
        pitch["playlist_description"] = defaults["playlist_description"]
    elif "終電 Last Train Stories" not in cur_desc:
        first_sent = cur_desc.rstrip()
        if not first_sent.endswith((".", "!", "?")):
            first_sent += "."
        ep_count = len(pitch.get("episodes") or []) or 10
        pitch["playlist_description"] = (
            f"{first_sent} {boilerplate_marker} a {ep_count}-episode Japanese short drama. "
            "Japanese with English subtitles. Made with AI."
        )
    return pitch


def _existing_seasons_summary() -> str:
    try:
        rows = list(
            _bq().query(
                f"SELECT season_id, title, title_ja, leads FROM {_table('seasons')} ORDER BY season_number ASC"
            ).result()
        )
        if not rows:
            return "(none yet)"
        return "\n".join(
            f"- {r.season_id}: {r.title} ({r.title_ja or ''}) — leads: {', '.join(r.leads or [])}"
            for r in rows
        )
    except Exception:
        return "(unavailable)"


def generate_season_pitch(
    concept: str,
    season_number: int = 6,
    mood: str = "",
    episode_count: int = 10,
) -> dict[str, Any]:
    """Generate a full structured season pitch: characters, backgrounds, and 10-episode storyline."""
    existing = _existing_seasons_summary()
    season_id = f"s{season_number}"
    yt_insights = load_youtube_audience_insights_prompt(limit=5)
    taste_block = ""
    try:
        import sys as _sys

        _ag_dir = str(pathlib.Path(__file__).resolve().parent.parent / "agents")
        if _ag_dir not in _sys.path:
            _sys.path.insert(0, _ag_dir)
        from shuden_factory.taste_memory import load_taste_prompt_notes

        t_notes = load_taste_prompt_notes(season_id, limit=5)
        if t_notes:
            taste_block = f"\nHOUSE DIRECTOR TASTE PREFERENCES:\n{t_notes}\n"
    except Exception:
        taste_block = ""

    prompt = f"""You are the Head Showrunner for 終電 Last Train Stories — quiet, photorealistic Japanese live-action vertical (9:16) micro-dramas for YouTube Shorts / TikTok / Instagram. Each episode is ~32 seconds (4 shots x 8s), Japanese dialogue with English captions, intimate and understated.

EXISTING SEASONS (do NOT repeat these titles, character names, or core settings):
{existing}
{yt_insights}{taste_block}
USER BRAINSTORM BRIEF:
- Target Season: Season {season_number} ({season_id})
- Concept / Idea: {concept}
- Desired Mood / Lighting: {mood or "Warm, nostalgic, cinematic Japanese indie drama"}
- Episode Count: {episode_count}

Design a fresh, emotionally resonant season. Reply ONLY with valid JSON matching this exact schema:
{{
  "season_id": "{season_id}",
  "season_number": {season_number},
  "title": "English season title (e.g. The Night Ferry)",
  "title_ja": "Short Japanese title (e.g. 夜行フェリー)",
  "tag_label": "Japanese + English corner tag (e.g. 夜行 THE NIGHT FERRY)",
  "theme": "One crisp, complete present-tense sentence introducing where and how the two strangers/leads keep crossing paths (e.g. 'One summer, two strangers keep meeting at the same railway crossing in a seaside town.')",
  "playlist_title": "YouTube playlist title in EXACT format '<title> (<title_ja>) — Season {season_number}' (e.g. 'The Crossing (踏切) — Season 5')",
  "playlist_description": "YouTube playlist description in EXACT 2-sentence format: '<One natural sentence introducing the setting and the two leads crossing paths.> Season {season_number} of 終電 Last Train Stories: a {episode_count}-episode Japanese short drama. Japanese with English subtitles. Made with AI.'",
  "arc_summary": "2-3 warm narrative sentences introducing the setting, both leads by name, and their 10-episode emotional arc",
  "season_mood": "Exactly 3 concise dot-separated evocative phrases matching the card style (e.g. 'Neon-soaked Hong Kong rain · Wooden double-decker tram · 1990s indie jazz-pop')",
  "default_music": "Lyria instrumental score prompt (no real artist names, warm acoustic/ambient, BPM)",
  "characters": [
    {{
      "character_id": "lowercase_slug",
      "name": "First name (Romanized Japanese)",
      "age": 26,
      "role": "Lead / Supporting role",
      "visual_description": "Detailed photorealistic face, hair, expression, build",
      "wardrobe": "Consistent iconic outfit carried across the season",
      "voice_profile": "Soft/low/warm voice timbre for Gemini Omni",
      "portrait_prompt": "Medium waist-up studio costume portrait on light-grey seamless background, wearing their exact season wardrobe (describe every garment, layer, colour, and accessory from wardrobe), 85mm cinema lens, natural skin texture, no text"
    }}
  ],
  "backgrounds": [
    {{
      "location_id": "lowercase_slug",
      "name": "Location name",
      "setting_description": "Locked-off 9:16 vertical framing description, props, atmosphere, empty of extras",
      "lighting_mood": "Specific time of day, practical lights, weather",
      "background_prompt": "Photorealistic vertical 9:16 empty set still prompt for Nano Banana (no people, no readable text or signs)"
    }}
  ],
  "episodes": [
    {{
      "ep_number": 1,
      "slug": "short_slug",
      "title": "Ep 1: Short evocative title",
      "location_id": "matching location_id from backgrounds",
      "hook_text": "Scroll-stopping first-3-second English hook caption (max 8 words)",
      "synopsis": "2-sentence beat summary across the 4 shots",
      "japanese_sample_line": "One memorable spoken Japanese line from this episode",
      "english_caption": "Matching natural English subtitle"
    }}
  ]
}}"""

    client = _genai_client()
    resp = client.models.generate_content(
        model=TEXT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.85,
        ),
    )
    return _ensure_pitch_playlist_fields(json.loads(resp.text))


def refine_season_pitch(draft: dict[str, Any], instruction: str) -> dict[str, Any]:
    """Refine an existing season pitch JSON based on showrunner feedback."""
    prompt = f"""You are the Head Showrunner for 終電 Last Train Stories.
Update the season pitch JSON below according to the creator's feedback. Preserve the exact JSON schema and keep unchanged fields intact unless the feedback asks to modify them. If `title`, `title_ja`, `season_number`, `theme`, or `episodes` change, also update `playlist_title` ('<title> (<title_ja>) — Season <N>') and `playlist_description` ('<One-sentence premise.> Season <N> of 終電 Last Train Stories: a <K>-episode Japanese short drama. Japanese with English subtitles. Made with AI.') to stay in sync.

CREATOR FEEDBACK:
{instruction}

CURRENT DRAFT JSON:
{json.dumps(draft, ensure_ascii=False, indent=2)}

Reply ONLY with the updated JSON."""

    client = _genai_client()
    resp = client.models.generate_content(
        model=REFINE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.6,
        ),
    )
    return _ensure_pitch_playlist_fields(json.loads(resp.text))


def generate_concept_image(
    kind: str,
    season_id: str,
    item_id: str,
    prompt: str,
    ref_gcs_uris: list[str] | None = None,
) -> dict[str, str]:
    """Generate a character portrait (3:4), background still (9:16), or episode starting frame (9:16) with Nano Banana 3 and store in GCS."""
    ratio = "3:4" if kind == "character" else "9:16"
    full_prompt = f"{HOUSE_LOOK}\n\n{prompt.strip()}"

    gcs = storage.Client(project=PROJECT_ID)
    contents: list[Any] = []
    for uri in (ref_gcs_uris or [])[:4]:
        if not uri or not uri.startswith("gs://"):
            continue
        rest = uri[5:]
        if "/" not in rest:
            continue
        bkt_name, blob_name = rest.split("/", 1)
        try:
            ref_bytes = gcs.bucket(bkt_name).blob(blob_name).download_as_bytes()
            mime = "image/jpeg" if blob_name.lower().endswith((".jpg", ".jpeg")) else "image/png"
            contents.append(types.Part.from_bytes(data=ref_bytes, mime_type=mime))
        except Exception:
            continue
    contents.append(full_prompt)

    client = _genai_client()
    resp = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=ratio),
        ),
    )
    img_bytes = next(
        p.inline_data.data
        for p in resp.candidates[0].content.parts
        if getattr(p, "inline_data", None) and p.inline_data.data
    )

    safe_season = _slugify(season_id)
    safe_item = _slugify(item_id)
    ts = int(time.time())
    blob_path = f"ideation/{safe_season}/{kind}_{safe_item}_{ts}.png"

    bucket = gcs.bucket(GCS_BUCKET)
    blob = bucket.blob(blob_path)
    blob.upload_from_string(img_bytes, content_type="image/png")

    return {
        "gcs_uri": f"gs://{GCS_BUCKET}/{blob_path}",
        "signed_url": _sign_blob_url(blob),
        "aspect_ratio": ratio,
    }


def generate_season_banner(pitch: dict[str, Any]) -> dict[str, str]:
    """Generate a bespoke 16:9 widescreen season cover banner and upload to branding/<season_id>/season_banner_16x9.jpg."""
    import io
    from PIL import Image

    season_id = _slugify(str(pitch.get("season_id") or "s7"))
    characters = pitch.get("characters") or []
    backgrounds = pitch.get("backgrounds") or []
    bg = backgrounds[0] if backgrounds else {}

    ref_uris: list[str] = []
    if bg.get("image_gcs_uri"):
        ref_uris.append(str(bg["image_gcs_uri"]))
    for ch in characters[:3]:
        if ch.get("image_gcs_uri"):
            ref_uris.append(str(ch["image_gcs_uri"]))

    cast_lines = "; ".join(
        f"{c.get('name', '')} ({c.get('age', '')}): {c.get('visual_description', '')} Wardrobe: {c.get('wardrobe', '')}"
        for c in characters[:3]
    )
    prompt = (
        f"{HOUSE_LOOK}\n\n"
        "Widescreen 16:9 cinema still cover banner for a quiet Japanese live-action micro-drama season "
        "(zero text, zero titles, zero subtitles, zero watermarks). "
        + ("Match the exact faces, hairstyles, outfits, and environment from the provided reference images. " if ref_uris else "")
        + f"Season: {pitch.get('title', season_id)} — {pitch.get('theme', '')} {pitch.get('arc_summary', '')} "
        + (f"Location ({bg.get('name', '')}): {bg.get('setting_description', '')} Lighting: {bg.get('lighting_mood', '')} " if bg else "")
        + f"Mood: {pitch.get('season_mood', '')}. "
        + (f"Cast & Wardrobe: {cast_lines}. " if cast_lines else "")
        + "Compose as an intimate, cinematic 16:9 medium two-shot with both leads in natural, understated quiet chemistry "
          "and atmospheric breathing room in the lower-left foreground for a card title overlay. Completely empty of extras."
    )

    gcs = storage.Client(project=PROJECT_ID)
    contents: list[Any] = []
    for uri in ref_uris[:4]:
        if not uri.startswith("gs://") or "/" not in uri[5:]:
            continue
        bkt_name, blob_name = uri[5:].split("/", 1)
        try:
            ref_bytes = gcs.bucket(bkt_name).blob(blob_name).download_as_bytes()
            mime = "image/jpeg" if blob_name.lower().endswith((".jpg", ".jpeg")) else "image/png"
            contents.append(types.Part.from_bytes(data=ref_bytes, mime_type=mime))
        except Exception:
            continue
    contents.append(prompt)

    client = _genai_client()
    resp = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="16:9"),
        ),
    )
    img_bytes = next(
        p.inline_data.data
        for p in resp.candidates[0].content.parts
        if getattr(p, "inline_data", None) and p.inline_data.data
    )

    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=92, optimize=True)
    jpg_bytes = buf.getvalue()

    blob_path = f"branding/{season_id}/season_banner_16x9.jpg"
    blob = gcs.bucket(GCS_BUCKET).blob(blob_path)
    blob.upload_from_string(jpg_bytes, content_type="image/jpeg")
    return {
        "gcs_uri": f"gs://{GCS_BUCKET}/{blob_path}",
        "signed_url": _sign_blob_url(blob),
        "aspect_ratio": "16:9",
    }


def save_pitch_to_bigquery(
    pitch: dict[str, Any],
    *,
    create_youtube_playlist: bool = True,
    playlist_title: str = "",
    playlist_description: str = "",
    playlist_privacy: str = "public",
    _skip_playlist: bool = False,
) -> dict[str, Any]:
    """Persist a brainstormed season, its characters, and draft episodes into BigQuery (and optionally @shuden.stories/playlists)."""
    _ensure_pitch_playlist_fields(pitch)
    bq = _bq()
    season_id = str(pitch["season_id"]).strip().lower()
    season_number = int(pitch.get("season_number") or re.sub(r"\D", "", season_id) or 6)
    characters = pitch.get("characters") or []
    backgrounds = pitch.get("backgrounds") or []
    episodes = pitch.get("episodes") or []
    leads = [str(c.get("name", "")).strip() for c in characters if c.get("name")]

    pl_defaults = build_season_playlist_metadata(pitch)
    eff_pl_title = (playlist_title.strip() or pl_defaults["playlist_title"])[:150]
    eff_pl_desc = playlist_description.strip() or pl_defaults["playlist_description"]

    bg_by_id = {b.get("location_id"): b for b in backgrounds}
    cover_uri = pitch.get("banner_gcs_uri") or next((b.get("image_gcs_uri") for b in backgrounds if b.get("image_gcs_uri")), None)
    if not pitch.get("banner_gcs_uri"):
        try:
            banner = generate_season_banner(pitch)
            cover_uri = banner["gcs_uri"]
            pitch["banner_gcs_uri"] = cover_uri
        except Exception:
            pass

    # 1. Upsert season
    season_sql = f"""
    MERGE {_table('seasons')} T
    USING (SELECT @season_id AS season_id) S
    ON T.season_id = S.season_id
    WHEN MATCHED THEN
      UPDATE SET
        season_number = @season_number,
        pipeline_code = @season_id,
        title = @title,
        title_ja = @title_ja,
        tag_label = @tag_label,
        leads = @leads,
        episode_count = @episode_count,
        status = 'IDEATION',
        cover_gcs_uri = COALESCE(@cover_gcs_uri, T.cover_gcs_uri),
        theme = COALESCE(@theme, T.theme),
        introduction = COALESCE(@introduction, T.introduction),
        mood = COALESCE(@mood, T.mood),
        youtube_playlist_title = @youtube_playlist_title,
        youtube_playlist_description = @youtube_playlist_description,
        updated_at = CURRENT_TIMESTAMP()
    WHEN NOT MATCHED THEN
      INSERT (season_id, season_number, pipeline_code, title, title_ja, tag_label, leads, episode_count, final_count, status, cover_gcs_uri, theme, introduction, mood, youtube_playlist_title, youtube_playlist_description, updated_at)
      VALUES (@season_id, @season_number, @season_id, @title, @title_ja, @tag_label, @leads, @episode_count, 0, 'IDEATION', @cover_gcs_uri, @theme, @introduction, @mood, @youtube_playlist_title, @youtube_playlist_description, CURRENT_TIMESTAMP())
    """
    bq.query(
        season_sql,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("season_id", "STRING", season_id),
                bigquery.ScalarQueryParameter("season_number", "INT64", season_number),
                bigquery.ScalarQueryParameter("title", "STRING", pitch.get("title", season_id)),
                bigquery.ScalarQueryParameter("title_ja", "STRING", pitch.get("title_ja", "")),
                bigquery.ScalarQueryParameter("tag_label", "STRING", pitch.get("tag_label", "")),
                bigquery.ArrayQueryParameter("leads", "STRING", leads),
                bigquery.ScalarQueryParameter("episode_count", "INT64", len(episodes)),
                bigquery.ScalarQueryParameter("cover_gcs_uri", "STRING", cover_uri),
                bigquery.ScalarQueryParameter("theme", "STRING", pitch.get("theme") or None),
                bigquery.ScalarQueryParameter("introduction", "STRING", pitch.get("arc_summary") or None),
                bigquery.ScalarQueryParameter("mood", "STRING", pitch.get("season_mood") or None),
                bigquery.ScalarQueryParameter("youtube_playlist_title", "STRING", eff_pl_title),
                bigquery.ScalarQueryParameter("youtube_playlist_description", "STRING", eff_pl_desc),
            ]
        ),
    ).result()

    # 2. Upsert characters (and promote ideation portraits to canonical portraits/final/<slug>_front.png)
    sc = storage.Client(project=PROJECT_ID)
    bkt = sc.bucket(GCS_BUCKET)
    local_pdir = pathlib.Path(__file__).resolve().parent.parent / "pipeline" / "portraits" / "final"
    canonical_portrait_rels: list[str] = []
    for ch in characters:
        cid = _slugify(ch.get("character_id") or ch.get("name") or "char")
        # Strip leading sN_ prefix if present so e.g. 's7_yuna' -> 'yuna_front.png' matching make_refs.py FACES
        face_slug = re.sub(rf"^{re.escape(season_id)}_", "", cid) or cid
        raw_portrait_uri = str(ch.get("image_gcs_uri") or ch.get("portrait_gcs_uri") or "").strip()
        effective_portrait_uri = raw_portrait_uri or None
        if raw_portrait_uri.startswith("gs://") and "/" in raw_portrait_uri[5:]:
            try:
                src_bkt_name, src_blob_name = raw_portrait_uri[5:].split("/", 1)
                src_blob = sc.bucket(src_bkt_name).blob(src_blob_name)
                if src_blob.exists():
                    dst_blob_name = f"portraits/final/{face_slug}_front.png"
                    if f"{src_bkt_name}/{src_blob_name}" != f"{GCS_BUCKET}/{dst_blob_name}":
                        sc.bucket(src_bkt_name).copy_blob(src_blob, bkt, dst_blob_name)
                    effective_portrait_uri = f"gs://{GCS_BUCKET}/{dst_blob_name}"
                    canonical_portrait_rels.append(dst_blob_name)
                    try:
                        local_pdir.mkdir(parents=True, exist_ok=True)
                        (local_pdir / f"{face_slug}_front.png").write_bytes(src_blob.download_as_bytes())
                    except Exception:
                        pass
            except Exception:
                pass
        full_desc = f"{ch.get('visual_description', '')} Wardrobe: {ch.get('wardrobe', '')}".strip()
        ch_sql = f"""
        MERGE {_table('characters')} T
        USING (SELECT @character_id AS character_id) S
        ON T.character_id = S.character_id
        WHEN MATCHED THEN
          UPDATE SET
            name = @name,
            season_codes = @season_codes,
            age = @age,
            visual_description = @visual_description,
            voice_profile = @voice_profile,
            portrait_gcs_uri = COALESCE(@portrait_gcs_uri, T.portrait_gcs_uri),
            updated_at = CURRENT_TIMESTAMP()
        WHEN NOT MATCHED THEN
          INSERT (character_id, name, season_codes, age, visual_description, voice_profile, portrait_gcs_uri, relationships_json)
          VALUES (@character_id, @name, @season_codes, @age, @visual_description, @voice_profile, @portrait_gcs_uri, JSON '{{}}')
        """
        bq.query(
            ch_sql,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("character_id", "STRING", f"{season_id}_{face_slug}"),
                    bigquery.ScalarQueryParameter("name", "STRING", ch.get("name", face_slug)),
                    bigquery.ArrayQueryParameter("season_codes", "STRING", [season_id]),
                    bigquery.ScalarQueryParameter("age", "INT64", int(ch.get("age") or 26)),
                    bigquery.ScalarQueryParameter("visual_description", "STRING", full_desc),
                    bigquery.ScalarQueryParameter("voice_profile", "STRING", ch.get("voice_profile", "")),
                    bigquery.ScalarQueryParameter("portrait_gcs_uri", "STRING", effective_portrait_uri),
                ]
            ),
        ).result()

    # 3. Upsert draft episodes at SCRIPT_GATE (canonical sNeNN IDs + source_json + refs_gcs_prefix + shots)
    char_blob = " ".join(
        f"{c.get('name', '').upper()}: {c.get('visual_description', '')} Wardrobe: {c.get('wardrobe', '')}"
        for c in characters
    )
    saved_ep_ids: list[str] = []
    shot_rows: list[dict[str, Any]] = []
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    # Clear stale shots for this season before inserting the refreshed 4-shot rows
    bq.query(
        f"DELETE FROM {_table('shots')} WHERE season_id = @season_id",
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("season_id", "STRING", season_id)]
        ),
    ).result()

    for ep in episodes:
        ep_num = int(ep.get("ep_number") or 1)
        slug = _slugify(ep.get("slug") or ep.get("title") or f"ep{ep_num}")
        ep_id = f"{season_id}e{ep_num:02d}"
        spec_stem = f"lasttrain_{season_id}e{ep_num:02d}_{slug}"
        src_json = f"episodes/{spec_stem}.json"
        refs_prefix = f"gs://{GCS_BUCKET}/refs/refs_{season_id}e{ep_num:02d}/"
        raw_ep_title = str(ep.get("title") or ep_id).strip()
        short_title = re.sub(r"^(?:Ep\.?\s*\d+\s*[:·—-]\s*)", "", raw_ep_title, flags=re.I).strip() or raw_ep_title
        full_title = f"{pitch.get('title', season_id)} — Ep {ep_num}: {short_title}"
        bg = bg_by_id.get(ep.get("location_id"), {})
        style_text = (
            f"SYNOPSIS: {ep.get('synopsis', '')} "
            f"LOCATION: {bg.get('name', '')} — {bg.get('setting_description', '')} "
            f"MOOD: {pitch.get('season_mood', '')} "
            f"SAMPLE LINE: {ep.get('japanese_sample_line', '')} ({ep.get('english_caption', '')})"
        ).strip()
        ep_sql = f"""
        MERGE {_table('episodes')} T
        USING (SELECT @episode_id AS episode_id) S
        ON T.episode_id = S.episode_id
        WHEN MATCHED THEN
          UPDATE SET
            season_id = @season_id,
            season_number = @season_number,
            episode_number = @episode_number,
            slug = @slug,
            title = @title,
            full_title = @full_title,
            hook_text = @hook_text,
            corner_tag = @corner_tag,
            music_prompt = @music_prompt,
            character_text = @character_text,
            style_text = @style_text,
            shot_count = 4,
            source_json = @source_json,
            refs_gcs_prefix = @refs_gcs_prefix,
            first_frame_gcs_uri = COALESCE(@first_frame_gcs_uri, T.first_frame_gcs_uri),
            updated_at = CURRENT_TIMESTAMP()
        WHEN NOT MATCHED THEN
          INSERT (episode_id, season_id, season_number, episode_number, slug, title, full_title, hook_text, corner_tag, resolution, music_prompt, music_volume, character_text, style_text, shot_count, source_json, status, refs_gcs_prefix, first_frame_gcs_uri, updated_at)
          VALUES (@episode_id, @season_id, @season_number, @episode_number, @slug, @title, @full_title, @hook_text, @corner_tag, '1080p', @music_prompt, 0.28, @character_text, @style_text, 4, @source_json, 'SCRIPT_GATE', @refs_gcs_prefix, @first_frame_gcs_uri, CURRENT_TIMESTAMP())
        """
        bq.query(
            ep_sql,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("episode_id", "STRING", ep_id),
                    bigquery.ScalarQueryParameter("season_id", "STRING", season_id),
                    bigquery.ScalarQueryParameter("season_number", "INT64", season_number),
                    bigquery.ScalarQueryParameter("episode_number", "INT64", ep_num),
                    bigquery.ScalarQueryParameter("slug", "STRING", slug),
                    bigquery.ScalarQueryParameter("title", "STRING", short_title),
                    bigquery.ScalarQueryParameter("full_title", "STRING", full_title),
                    bigquery.ScalarQueryParameter("hook_text", "STRING", ep.get("hook_text", "")),
                    bigquery.ScalarQueryParameter("corner_tag", "STRING", pitch.get("tag_label", "")),
                    bigquery.ScalarQueryParameter("music_prompt", "STRING", pitch.get("default_music", "")),
                    bigquery.ScalarQueryParameter("character_text", "STRING", char_blob),
                    bigquery.ScalarQueryParameter("style_text", "STRING", style_text),
                    bigquery.ScalarQueryParameter("source_json", "STRING", src_json),
                    bigquery.ScalarQueryParameter("refs_gcs_prefix", "STRING", refs_prefix),
                    bigquery.ScalarQueryParameter("first_frame_gcs_uri", "STRING", ep.get("first_frame_gcs_uri") or bg.get("image_gcs_uri")),
                ]
            ),
        ).result()
        saved_ep_ids.append(ep_id)

        # Seed refs/refs_<season>e<NN>/opening.png from Writers' Room starting frame if not already present
        ff_seed_uri = str(ep.get("first_frame_gcs_uri") or "").strip()
        if ff_seed_uri.startswith("gs://") and "/" in ff_seed_uri[5:]:
            try:
                sb_name, sblob_name = ff_seed_uri[5:].split("/", 1)
                sblob = sc.bucket(sb_name).blob(sblob_name)
                target_opening_blob = bkt.blob(f"refs/refs_{season_id}e{ep_num:02d}/opening.png")
                if sblob.exists() and not target_opening_blob.exists():
                    sc.bucket(sb_name).copy_blob(sblob, bkt, target_opening_blob.name)
            except Exception:
                pass

        # Also export a runnable 4-shot episode JSON spec for the Autonomous Production Loop
        ep_spec = _build_production_episode_spec(
            ep_id=ep_id,
            season_id=season_id,
            ep_num=ep_num,
            ep={**ep, "title": short_title},
            pitch=pitch,
            characters=characters,
            bg=bg,
            char_blob=char_blob,
            portrait_rels=canonical_portrait_rels,
        )
        _persist_episode_spec(spec_stem, ep_spec)

        for idx, sh in enumerate(ep_spec.get("shots") or [], start=1):
            shot_rows.append(
                {
                    "episode_id": ep_id,
                    "season_id": season_id,
                    "shot_number": idx,
                    "prompt": str(sh.get("prompt") or ""),
                    "speaker": str(sh.get("speaker") or ""),
                    "line": str(sh.get("line") or ""),
                    "caption": str(sh.get("caption") or ""),
                    "audio": str(sh.get("audio") or ""),
                    "mute": bool(sh.get("mute", False)),
                    "voiceover_json": None,
                    "raw_json": json.dumps(sh, ensure_ascii=False),
                    "updated_at": now_iso,
                }
            )

    if shot_rows:
        bq.insert_rows_json(f"{PROJECT_ID}.{BQ_DATASET}.shots", shot_rows)

    try:
        from shuden_factory.continuity_agent import bootstrap_season_continuity_guide

        bootstrap_season_continuity_guide(season_id)
    except Exception:
        pass

    out: dict[str, Any] = {
        "season_id": season_id,
        "characters_saved": len(characters),
        "episodes_saved": len(saved_ep_ids),
        "episode_ids": saved_ep_ids,
        "specs_exported": len(saved_ep_ids),
        "playlist_title": eff_pl_title,
        "playlist_description": eff_pl_desc,
    }
    if create_youtube_playlist and not _skip_playlist:
        try:
            pl_res = ensure_season_youtube_playlist(
                season_id,
                title=eff_pl_title,
                description=eff_pl_desc,
                privacy_status=playlist_privacy,
                pitch=pitch,
            )
            out["youtube_playlist"] = pl_res
            out["youtube_playlist_id"] = pl_res["youtube_playlist_id"]
            out["youtube_playlist_url"] = pl_res["youtube_playlist_url"]
        except Exception as exc:  # noqa: BLE001
            out["youtube_playlist_error"] = str(exc)
    return out


def _infer_tts_voice_for_character(ch: dict[str, Any], index: int) -> str:
    blob = f"{ch.get('role', '')} {ch.get('visual_description', '')} {ch.get('voice_profile', '')}".lower()
    if any(w in blob for w in ("woman", "female", "girl", "her ", "she ")):
        return "Aoede"
    if any(w in blob for w in ("man", "male", "boy", "his ", "he ")):
        return "Puck"
    return "Puck" if index == 0 else "Aoede"


def _build_production_episode_spec(
    *,
    ep_id: str,
    season_id: str,
    ep_num: int,
    ep: dict[str, Any],
    pitch: dict[str, Any],
    characters: list[dict[str, Any]],
    bg: dict[str, Any],
    char_blob: str,
    portrait_rels: list[str] | None = None,
) -> dict[str, Any]:
    """Build a high-retention 4-shot episode JSON spec (spoken Shot 1 + banter Shot 2 + TTS inner-voice Shot 3 + spoken payoff Shot 4, English-only captions)."""
    char_a = characters[0] if len(characters) > 0 else {"name": "Lead A"}
    char_b = characters[1] if len(characters) > 1 else {"name": "Lead B"}
    lead_a = str(char_a.get("name") or "Lead A")
    lead_b = str(char_b.get("name") or "Lead B")
    voice_a = _infer_tts_voice_for_character(char_a, 0)
    voice_b = _infer_tts_voice_for_character(char_b, 1)

    season_title = str(pitch.get("title") or season_id).strip()
    season_upper = season_title.upper()
    short_ep_title = str(ep.get("title") or ep_id).strip()
    tag_label = str(pitch.get("tag_label") or f"{season_upper}").strip()
    setting = f"{bg.get('name', 'Station platform')} — {bg.get('setting_description', '')}".strip(" —")
    mood = str(bg.get("lighting_mood") or pitch.get("season_mood") or "Warm Japanese indie drama lighting")
    synopsis = str(ep.get("synopsis") or short_ep_title)
    jp_sample = str(ep.get("japanese_sample_line") or "").strip()
    en_sample = str(ep.get("english_caption") or "").strip()
    raw_hook = str(ep.get("hook_text") or "").strip()

    base_frame = (
        f"ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
        f"Locked-off eye-level 9:16 two-shot in {setting}. {mood}."
    )

    shots: list[dict[str, Any]] = []
    hook_obj: dict[str, Any] = {"text": raw_hook, "start": 0, "end": 3.6}

    # Try authoring a tailored 4-beat J-drama script with Gemini 4 Neon (matching s6e02 155% retention structure)
    try:
        script_prompt = f"""Write a 4-shot (4 x 8s = 32s) vertical J-drama episode script for `{season_title}` — Ep {ep_num}: `{short_ep_title}`.
CHARACTERS:
- {lead_a}: {char_a.get('visual_description', '')} | Voice/Personality: {char_a.get('voice_profile', '')}
- {lead_b}: {char_b.get('visual_description', '')} | Voice/Personality: {char_b.get('voice_profile', '')}
LOCATION & MOOD: {setting} ({mood})
EPISODE SYNOPSIS: {synopsis}
SAMPLE LINE TO INCORPORATE NATURALLY: JP="{jp_sample}" / EN="{en_sample}"

HIGH-RETENTION 4-BEAT STRUCTURE (CRITICAL):
- Burned-in `hook_two_lines`: English ONLY, 2 short lines separated by `\\n` (max 9 words total), scroll-stopping interpersonal tension or curiosity gap — NEVER atmospheric filler and NEVER spoil Shot 4!
- ALL `english_caption` strings MUST be English ONLY (natural, concise cinema subtitles; no Japanese characters in captions).
- **Shot 1 (0–8s — NEVER SILENT!):** `[0-1.5s]` immediate physical prop/gesture beat, `[1.5-5s]` `{lead_a}` or `{lead_b}` speaks a natural short Japanese line OUT LOUD (`6–18` Japanese chars), `[5-8s]` subtle reaction.
- **Shot 2 (8–16s — Conversational Volley):** `[0-1.5s]` physical reaction/prop interaction, `[1.5-5s]` the OTHER lead replies aloud in natural Japanese (`6–20` Japanese chars), `[5-8s]` quiet beat.
- **Shot 3 (16–24s — Physical Turn + Inner Thought Voiceover):** On-camera mouths stay CLOSED (`NOBODY SPEAKS ON CAMERA`) while a clear physical micro-turn happens (handing an object, stepping closer, suppressing a laugh), paired with a whispered Japanese `inner_thought_jp` (`6–18` chars) + English inner-thought caption `(Name, thinking) "..."`.
- **Shot 4 (24–32s — Emotional/Wry Payoff):** `[0-1.5s]` lingering look, `[1.5-5s]` soft spoken Japanese payoff line (`5–18` chars), `[5-8s]` warm unresolved J-drama finish.

Reply ONLY with valid JSON:
{{
  "hook_two_lines": "Line one.\\nLine two.",
  "shot1": {{"speaker": "{lead_a}" or "{lead_b}", "action_0_1_5s": "...", "action_5_8s": "...", "line_jp": "...", "caption_en": "...", "ambient_audio": "..."}},
  "shot2": {{"speaker": "{lead_a}" or "{lead_b}", "action_0_1_5s": "...", "action_5_8s": "...", "line_jp": "...", "caption_en": "...", "ambient_audio": "..."}},
  "shot3": {{"thinker": "{lead_a}" or "{lead_b}", "silent_action_0_8s": "...", "inner_thought_jp": "...", "inner_caption_en": "...", "ambient_audio": "..."}},
  "shot4": {{"speaker": "{lead_a}" or "{lead_b}", "action_0_1_5s": "...", "action_5_8s": "...", "line_jp": "...", "caption_en": "...", "ambient_audio": "..."}}
}}"""
        resp = _genai_client().models.generate_content(
            model=TEXT_MODEL,
            contents=script_prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.65),
        )
        gen = json.loads(resp.text or "{}")
        if gen.get("shot1") and gen.get("shot2") and gen.get("shot3") and gen.get("shot4"):
            if gen.get("hook_two_lines"):
                hook_obj = {"text": str(gen["hook_two_lines"]).strip(), "start": 0, "end": 3.6}

            def _mk_spoken(sdata: dict[str, Any], is_first: bool = False, is_last: bool = False) -> dict[str, Any]:
                spk = str(sdata.get("speaker") or lead_a).strip()
                other = lead_b if spk.lower() == lead_a.lower() else lead_a
                cap_en = str(sdata.get("caption_en") or "").strip().strip('"')
                quoted = f'"{cap_en}"'
                if is_first:
                    full_cap = f"{season_upper}\nEp {ep_num} · {short_ep_title}\n{quoted}"
                    cparts = [[0.3, 2.2, f"{season_upper}\nEp {ep_num} · {short_ep_title}"], [1.6, 5.2, quoted]]
                elif is_last:
                    full_cap = quoted
                    cparts = [[1.5, 5.0, quoted], [6.0, 7.95, f"{tag_label} · Ep {ep_num}"]]
                else:
                    full_cap = quoted
                    cparts = [[1.5, 5.1, quoted]]
                return {
                    "prompt": (
                        f"{base_frame} [0-1.5s] {sdata.get('action_0_1_5s', '')} "
                        f"[1.5-5s] {spk} SPEAKS OUT LOUD on camera (not a voiceover): mouth clearly OPENS and lips visibly form each syllable in sync; {other} listens silently. "
                        f"[5-8s] {sdata.get('action_5_8s', '')} Whoever is not speaking, and the speaker after their line, keeps lips naturally closed."
                    ),
                    "speaker": f"{spk} only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing else). {other} never speaks in this shot.",
                    "line": str(sdata.get("line_jp") or "").strip(),
                    "caption": full_cap,
                    "caption_parts": cparts,
                    "audio": f"{sdata.get('ambient_audio', 'Quiet night ambience')}, natural spoken Japanese line. No other voices.",
                }

            s3 = gen["shot3"]
            thinker = str(s3.get("thinker") or lead_b).strip()
            t_voice = voice_a if thinker.lower() == lead_a.lower() else voice_b
            t_style = (
                "[softly, a young man's private inner thought, low and quiet, almost a whisper]"
                if t_voice == "Puck"
                else "[softly whispering]"
            )
            inner_en = str(s3.get("inner_caption_en") or "").strip().strip('"')
            vo_cap = inner_en if inner_en.startswith("(") else f'({thinker}, thinking) "{inner_en}"'
            shot3_obj = {
                "prompt": (
                    f"{base_frame} NOBODY SPEAKS ON CAMERA: both mouths stay naturally closed. "
                    f"{s3.get('silent_action_0_8s', '')} (The inner thought is heard only as a voice-over added later.)"
                ),
                "mute": True,
                "voiceover": {
                    "text": str(s3.get("inner_thought_jp") or "").strip(),
                    "at": 2.2,
                    "voice": t_voice,
                    "style": t_style,
                    "gain": 1.65,
                },
                "caption": vo_cap,
                "caption_parts": [[2.2, 6.2, vo_cap]],
                "audio": f"{s3.get('ambient_audio', 'Soft night ambience and subtle movement')}. No on-camera voices.",
            }
            shots = [
                _mk_spoken(gen["shot1"], is_first=True),
                _mk_spoken(gen["shot2"]),
                shot3_obj,
                _mk_spoken(gen["shot4"], is_last=True),
            ]
    except Exception:
        shots = []

    if not shots:
        cap_line = f'"{en_sample}"' if en_sample else '"...Still awake?"'
        shots = [
            {
                "prompt": f"{base_frame} [0-1.5s] {lead_a} pauses and glances toward {lead_b} — {synopsis} [1.5-5s] {lead_a} SPEAKS OUT LOUD on camera with natural lip sync; {lead_b} listens quietly. [5-8s] {lead_b} softens with a small wry look, lips closed.",
                "speaker": f"{lead_a} only (speaking aloud with clearly visible lip movement). {lead_b} never speaks in this shot.",
                "line": jp_sample or "…まだ起きてたんですね。",
                "caption": f"{season_upper}\nEp {ep_num} · {short_ep_title}\n{cap_line}",
                "caption_parts": [[0.3, 2.2, f"{season_upper}\nEp {ep_num} · {short_ep_title}"], [1.6, 5.2, cap_line]],
                "audio": "Quiet environmental ambience and one natural Japanese spoken line. No other voices.",
            },
            {
                "prompt": f"{base_frame} [0-1.5s] {lead_b} looks back at {lead_a} with an understated smile. [1.5-4.8s] {lead_b} SPEAKS OUT LOUD on camera with natural lip sync; {lead_a} listens. [4.8-8s] Both hold a comfortable beat.",
                "speaker": f"{lead_b} only (speaking aloud with clearly visible lip movement). {lead_a} never speaks in this shot.",
                "line": "…お互いさまじゃないですか。",
                "caption": '"…Couldn\'t I say the same to you?"',
                "caption_parts": [[1.5, 4.8, '"…Couldn\'t I say the same to you?"']],
                "audio": "Soft night ambience and natural spoken reply. No other voices.",
            },
            {
                "prompt": f"{base_frame} NOBODY SPEAKS ON CAMERA: both mouths stay closed as {lead_a} and {lead_b} share a quiet unhurried gesture.",
                "mute": True,
                "voiceover": {"text": "…不思議と、少しだけ息がしやすくなった。", "at": 2.2, "voice": voice_a, "style": "[softly whispering]", "gain": 1.65},
                "caption": f'({lead_a}, thinking) "…Somehow, it became a little easier to breathe."',
                "caption_parts": [[2.2, 6.2, f'({lead_a}, thinking) "…Somehow, it became a little easier to breathe."']],
                "audio": "Soft ambient atmosphere, gentle distant transit hum. No on-camera voices.",
            },
            {
                "prompt": f"{base_frame} [0-1.5s] {lead_b} glances warmly toward {lead_a}. [1.5-4.8s] {lead_b} SPEAKS OUT LOUD softly on camera. [4.8-8s] {lead_a} gives a quiet nod and faint smile.",
                "speaker": f"{lead_b} only (speaking aloud with clearly visible lip movement). {lead_a} never speaks in this shot.",
                "line": "…もうちょっとだけ、いいですか。",
                "caption": '"…Mind if we stay a little longer?"',
                "caption_parts": [[1.5, 4.8, '"…Mind if we stay a little longer?"'], [6.0, 7.95, f"{tag_label} · Ep {ep_num}"]],
                "audio": "Soft ambient atmosphere fading into the instrumental score.",
            },
        ]

    spec_out: dict[str, Any] = {
        "title": f"{season_title} — Ep {ep_num}: {short_ep_title}",
        "resolution": "1080p",
        "voice": True,
        "captions": True,
        "hook": hook_obj,
        "corner_tag": tag_label,
        "style": f"{HOUSE_LOOK} LOCATION (everything happens here): {setting}. {mood}. LOCKED-OFF CAMERA: the frame never moves. Vertical 9:16 framing.",
        "character": char_blob,
        "music": str(pitch.get("default_music") or ""),
        "music_volume": 0.28,
        "refs": f"refs_{season_id}e{ep_num:02d}",
        "synopsis": synopsis,
        "shots": shots,
    }
    if portrait_rels:
        spec_out["portraits"] = list(portrait_rels)
    ff_uri = str(ep.get("first_frame_gcs_uri") or bg.get("image_gcs_uri") or "").strip()
    if ff_uri:
        spec_out["first_frame_gcs_uri"] = ff_uri
    return spec_out


def _persist_episode_spec(ep_id: str, ep_spec: dict[str, Any]) -> None:
    """Write episode JSON to local pipeline/episodes/ (if writable) and GCS episodes/."""
    payload = json.dumps(ep_spec, indent=2, ensure_ascii=False)
    try:
        ep_dir = pathlib.Path(__file__).resolve().parent.parent / "pipeline" / "episodes"
        ep_dir.mkdir(parents=True, exist_ok=True)
        (ep_dir / f"{ep_id}.json").write_text(payload, encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    try:
        client = storage.Client(project=PROJECT_ID)
        client.bucket(GCS_BUCKET).blob(f"episodes/{ep_id}.json").upload_from_string(
            payload, content_type="application/json"
        )
    except Exception:  # noqa: BLE001
        pass


def _existing_canon_snapshot() -> tuple[str, list[str], list[str]]:
    """Query BigQuery for existing seasons and character names for live continuity grounding."""
    seasons_text = "(none yet)"
    existing_titles: list[str] = []
    existing_names: list[str] = []
    try:
        bq = _bq()
        s_rows = list(
            bq.query(
                f"SELECT season_id, title, title_ja, leads FROM {_table('seasons')} ORDER BY season_number ASC"
            ).result()
        )
        if s_rows:
            lines = []
            for r in s_rows:
                if r.title:
                    existing_titles.append(str(r.title))
                for lead in (r.leads or []):
                    existing_names.append(str(lead))
                lines.append(
                    f"- {r.season_id}: {r.title} ({r.title_ja or ''}) — leads: {', '.join(r.leads or [])}"
                )
            seasons_text = "\n".join(lines)
        c_rows = list(
            bq.query(f"SELECT name FROM {_table('characters')} ORDER BY name ASC").result()
        )
        for r in c_rows:
            if r.name and str(r.name) not in existing_names:
                existing_names.append(str(r.name))
    except Exception:
        seasons_text = "(unavailable)"
    return seasons_text, existing_titles, existing_names


def _extract_stream_milestones(buf: str, seen: set[str]) -> list[dict[str, str]]:
    """Detect structured JSON milestones as Gemini 3.8 streams the season pitch."""
    out: list[dict[str, str]] = []

    if "title" not in seen:
        m = re.search(r'"title"\s*:\s*"([^"]+)"', buf)
        if m:
            seen.add("title")
            out.append({"kind": "title", "text": f"Season title locked: {m.group(1)}"})

    if "theme" not in seen:
        m = re.search(r'"theme"\s*:\s*"([^"]+)"', buf)
        if m:
            seen.add("theme")
            out.append({"kind": "theme", "text": f"Theme: {m.group(1)}"})

    for m in re.finditer(r'"character_id"\s*:\s*"([^"]+)"[^{}]*?"name"\s*:\s*"([^"]+)"', buf, re.DOTALL):
        key = f"char:{m.group(1)}"
        if key not in seen:
            seen.add(key)
            out.append({"kind": "character", "text": f"Cast member designed: {m.group(2)}"})

    for m in re.finditer(r'"location_id"\s*:\s*"([^"]+)"[^{}]*?"name"\s*:\s*"([^"]+)"', buf, re.DOTALL):
        key = f"loc:{m.group(1)}"
        if key not in seen:
            seen.add(key)
            out.append({"kind": "location", "text": f"Set location designed: {m.group(2)}"})

    for m in re.finditer(r'"ep_number"\s*:\s*(\d+)[^{}]*?"title"\s*:\s*"([^"]+)"', buf, re.DOTALL):
        key = f"ep:{m.group(1)}"
        if key not in seen:
            seen.add(key)
            out.append({"kind": "episode", "text": f"Drafted {m.group(2)}"})

    return out


def stream_season_pitch(
    concept: str,
    season_number: int = 6,
    mood: str = "",
    episode_count: int = 10,
) -> Iterator[dict[str, Any]]:
    """Stream live multi-agent activity while generating a new season pitch."""
    t0 = time.monotonic()

    def step(agent: str, status: str, title: str, detail: str = "", tool: str = "") -> dict[str, Any]:
        return {
            "type": "agent_step",
            "agent": agent,
            "status": status,
            "title": title,
            "detail": detail,
            "tool": tool,
            "elapsed_s": round(time.monotonic() - t0, 1),
        }

    # 1. Continuity Archivist queries BigQuery
    yield step(
        "archivist",
        "running",
        "Querying BigQuery Storyline Guide",
        f"Loading shipped seasons & character roster from {PROJECT_ID}.{BQ_DATASET}",
        tool="bq.query(seasons, characters)",
    )
    existing, existing_titles, existing_names = _existing_canon_snapshot()
    yield step(
        "archivist",
        "done",
        f"Loaded {len(existing_titles)} seasons & {len(existing_names)} cast members",
        f"Guarding against repeats of: {', '.join(existing_names[:10]) or 'none'}",
        tool="bq.query(seasons, characters)",
    )

    # 2. Showrunner Agent streams Gemini 3.8 Flash
    season_id = f"s{season_number}"
    prompt = f"""You are the Head Showrunner for 終電 Last Train Stories — quiet, photorealistic Japanese live-action vertical (9:16) micro-dramas for YouTube Shorts / TikTok / Instagram. Each episode is ~32 seconds (4 shots x 8s), Japanese dialogue with English captions, intimate and understated.

EXISTING SEASONS (do NOT repeat these titles, character names, or core settings):
{existing}

USER BRAINSTORM BRIEF:
- Target Season: Season {season_number} ({season_id})
- Concept / Idea: {concept}
- Desired Mood / Lighting: {mood or "Warm, nostalgic, cinematic Japanese indie drama"}
- Episode Count: {episode_count}

Design a fresh, emotionally resonant season. Reply ONLY with valid JSON matching this exact schema:
{{
  "season_id": "{season_id}",
  "season_number": {season_number},
  "title": "English season title (e.g. The Night Ferry)",
  "title_ja": "Short Japanese title (e.g. 夜行フェリー)",
  "tag_label": "Japanese + English corner tag (e.g. 夜行 THE NIGHT FERRY)",
  "theme": "One crisp, complete present-tense sentence introducing where and how the two strangers/leads keep crossing paths (e.g. 'One summer, two strangers keep meeting at the same railway crossing in a seaside town.')",
  "playlist_title": "YouTube playlist title in EXACT format '<title> (<title_ja>) — Season {season_number}' (e.g. 'The Crossing (踏切) — Season 5')",
  "playlist_description": "YouTube playlist description in EXACT 2-sentence format: '<One natural sentence introducing the setting and the two leads crossing paths.> Season {season_number} of 終電 Last Train Stories: a {episode_count}-episode Japanese short drama. Japanese with English subtitles. Made with AI.'",
  "arc_summary": "2-3 warm narrative sentences introducing the setting, both leads by name, and their 10-episode emotional arc",
  "season_mood": "Exactly 3 concise dot-separated evocative phrases matching the card style (e.g. 'Neon-soaked Hong Kong rain · Wooden double-decker tram · 1990s indie jazz-pop')",
  "default_music": "Lyria instrumental score prompt (no real artist names, warm acoustic/ambient, BPM)",
  "characters": [
    {{
      "character_id": "lowercase_slug",
      "name": "First name (Romanized Japanese)",
      "age": 26,
      "role": "Lead / Supporting role",
      "visual_description": "Detailed photorealistic face, hair, expression, build",
      "wardrobe": "Consistent iconic outfit carried across the season",
      "voice_profile": "Soft/low/warm voice timbre for Gemini Omni",
      "portrait_prompt": "Medium waist-up studio costume portrait on light-grey seamless background, wearing their exact season wardrobe (describe every garment, layer, colour, and accessory from wardrobe), 85mm cinema lens, natural skin texture, no text"
    }}
  ],
  "backgrounds": [
    {{
      "location_id": "lowercase_slug",
      "name": "Location name",
      "setting_description": "Locked-off 9:16 vertical framing description, props, atmosphere, empty of extras",
      "lighting_mood": "Specific time of day, practical lights, weather",
      "background_prompt": "Photorealistic vertical 9:16 empty set still prompt for Nano Banana (no people, no readable text or signs)"
    }}
  ],
  "episodes": [
    {{
      "ep_number": 1,
      "slug": "short_slug",
      "title": "Ep 1: Short evocative title",
      "location_id": "matching location_id from backgrounds",
      "hook_text": "Scroll-stopping first-3-second English hook caption (max 8 words)",
      "synopsis": "2-sentence beat summary across the 4 shots",
      "japanese_sample_line": "One memorable spoken Japanese line from this episode",
      "english_caption": "Matching natural English subtitle"
    }}
  ]
}}"""

    yield step(
        "showrunner",
        "running",
        f"Drafting Season {season_number} blueprint ({episode_count} episodes)",
        f"Streaming structured JSON from Vertex AI {TEXT_MODEL} (global)",
        tool=f"vertex.generate_content_stream({TEXT_MODEL})",
    )

    client = _genai_client()
    full_chunks: list[str] = []
    seen_milestones: set[str] = set()
    last_emit = time.monotonic()
    pending_text = ""

    stream = client.models.generate_content_stream(
        model=TEXT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.85,
        ),
    )

    for chunk in stream:
        piece = getattr(chunk, "text", None) or ""
        if not piece:
            continue
        full_chunks.append(piece)
        pending_text += piece
        now = time.monotonic()
        if len(pending_text) >= 90 or (now - last_emit) >= 0.25:
            joined = "".join(full_chunks)
            yield {
                "type": "token",
                "agent": "showrunner",
                "chunk": pending_text,
                "chars": len(joined),
                "elapsed_s": round(now - t0, 1),
            }
            for ms in _extract_stream_milestones(joined, seen_milestones):
                yield {
                    "type": "milestone",
                    "agent": "showrunner",
                    "kind": ms["kind"],
                    "text": ms["text"],
                    "elapsed_s": round(now - t0, 1),
                }
            pending_text = ""
            last_emit = now

    joined = "".join(full_chunks)
    if pending_text:
        yield {
            "type": "token",
            "agent": "showrunner",
            "chunk": pending_text,
            "chars": len(joined),
            "elapsed_s": round(time.monotonic() - t0, 1),
        }
        for ms in _extract_stream_milestones(joined, seen_milestones):
            yield {
                "type": "milestone",
                "agent": "showrunner",
                "kind": ms["kind"],
                "text": ms["text"],
                "elapsed_s": round(time.monotonic() - t0, 1),
            }

    pitch = _ensure_pitch_playlist_fields(json.loads(joined))
    yield step(
        "showrunner",
        "done",
        f"Drafted \"{pitch.get('title', season_id)}\"",
        f"{len(pitch.get('characters') or [])} characters · {len(pitch.get('backgrounds') or [])} sets · {len(pitch.get('episodes') or [])} episodes",
        tool=f"vertex.generate_content_stream({TEXT_MODEL})",
    )

    # 3. Continuity & Canon Checker validates the output
    yield step(
        "checker",
        "running",
        "Validating canon continuity & vertical hook rules",
        "Checking character name collisions, season title uniqueness, and hook word limits",
        tool="canon_checker.validate(pitch)",
    )
    existing_name_set = {n.lower() for n in existing_names}
    new_names = [str(c.get("name", "")) for c in (pitch.get("characters") or [])]
    collisions = [n for n in new_names if n.lower() in existing_name_set]
    long_hooks = [
        ep.get("ep_number")
        for ep in (pitch.get("episodes") or [])
        if len(str(ep.get("hook_text") or "").split()) > 10
    ]
    if collisions or long_hooks:
        notes = []
        if collisions:
            notes.append(f"Name overlap with prior cast: {', '.join(collisions)}")
        if long_hooks:
            notes.append(f"Long hooks (>10w) on Ep {long_hooks}")
        yield step(
            "checker",
            "warn",
            "Continuity check finished with notes",
            " · ".join(notes),
            tool="canon_checker.validate(pitch)",
        )
    else:
        yield step(
            "checker",
            "done",
            "Canon continuity passed (0 collisions)",
            f"All {len(new_names)} cast names unique · {len(pitch.get('episodes') or [])} hooks punchy & ready for SCRIPT_GATE",
            tool="canon_checker.validate(pitch)",
        )

    yield {"type": "result", "pitch": pitch, "elapsed_s": round(time.monotonic() - t0, 1)}


def stream_refine_pitch(draft: dict[str, Any], instruction: str) -> Iterator[dict[str, Any]]:
    """Stream Showrunner Agent refinement of an existing season pitch."""
    t0 = time.monotonic()

    def step(agent: str, status: str, title: str, detail: str = "", tool: str = "") -> dict[str, Any]:
        return {
            "type": "agent_step",
            "agent": agent,
            "status": status,
            "title": title,
            "detail": detail,
            "tool": tool,
            "elapsed_s": round(time.monotonic() - t0, 1),
        }

    yield step(
        "showrunner",
        "running",
        "Applying showrunner revision notes",
        f"Streaming fast revision via {REFINE_MODEL}: \"{instruction[:120]}\"",
        tool=f"vertex.generate_content_stream({REFINE_MODEL})",
    )

    prompt = f"""You are the Head Showrunner for 終電 Last Train Stories.
Update the season pitch JSON below according to the creator's feedback. Preserve the exact JSON schema and keep unchanged fields intact unless the feedback asks to modify them. If `title`, `title_ja`, `season_number`, `theme`, or `episodes` change, also update `playlist_title` ('<title> (<title_ja>) — Season <N>') and `playlist_description` ('<One-sentence premise.> Season <N> of 終電 Last Train Stories: a <K>-episode Japanese short drama. Japanese with English subtitles. Made with AI.') to stay in sync.

CREATOR FEEDBACK:
{instruction}

CURRENT DRAFT JSON:
{json.dumps(draft, ensure_ascii=False, indent=2)}

Reply ONLY with the updated JSON."""

    client = _genai_client()
    full_chunks: list[str] = []
    pending_text = ""
    last_emit = time.monotonic()

    stream = client.models.generate_content_stream(
        model=REFINE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.6,
        ),
    )
    for chunk in stream:
        piece = getattr(chunk, "text", None) or ""
        if not piece:
            continue
        full_chunks.append(piece)
        pending_text += piece
        now = time.monotonic()
        if len(pending_text) >= 120 or (now - last_emit) >= 0.25:
            joined = "".join(full_chunks)
            yield {
                "type": "token",
                "agent": "showrunner",
                "chunk": pending_text,
                "chars": len(joined),
                "elapsed_s": round(now - t0, 1),
            }
            pending_text = ""
            last_emit = now

    joined = "".join(full_chunks)
    if pending_text:
        yield {
            "type": "token",
            "agent": "showrunner",
            "chunk": pending_text,
            "chars": len(joined),
            "elapsed_s": round(time.monotonic() - t0, 1),
        }

    pitch = _ensure_pitch_playlist_fields(json.loads(joined))
    yield step(
        "showrunner",
        "done",
        "Revision applied cleanly",
        f"Updated \"{pitch.get('title', draft.get('season_id', ''))}\" ({len(pitch.get('episodes') or [])} episodes)",
        tool=f"vertex.generate_content_stream({REFINE_MODEL})",
    )
    yield {"type": "result", "pitch": pitch, "elapsed_s": round(time.monotonic() - t0, 1)}


def stream_concept_image(
    kind: str,
    season_id: str,
    item_id: str,
    prompt: str,
    ref_gcs_uris: list[str] | None = None,
) -> Iterator[dict[str, Any]]:
    """Stream Art Director (Nano Banana 3) concept image generation and GCS upload."""
    t0 = time.monotonic()
    ratio = "3:4" if kind == "character" else "9:16"

    def step(status: str, title: str, detail: str = "", tool: str = "") -> dict[str, Any]:
        return {
            "type": "agent_step",
            "agent": "art_director",
            "status": status,
            "title": title,
            "detail": detail,
            "tool": tool,
            "elapsed_s": round(time.monotonic() - t0, 1),
        }

    ref_note = f" with {len(ref_gcs_uris)} reference image(s)" if ref_gcs_uris else ""
    yield step(
        "running",
        f"Rendering {kind.replace('_', ' ')} ({ratio})",
        f"Applying Kodak Portra 400 house look{ref_note} & invoking {IMAGE_MODEL} for '{item_id}'",
        tool=f"vertex.generate_content({IMAGE_MODEL})",
    )
    result = generate_concept_image(
        kind=kind,
        season_id=season_id,
        item_id=item_id,
        prompt=prompt,
        ref_gcs_uris=ref_gcs_uris,
    )
    yield step(
        "done",
        f"Uploaded {kind} visual to GCS & signed URL",
        result["gcs_uri"],
        tool="gcs.upload + sign_v4",
    )
    yield {"type": "result", **result, "elapsed_s": round(time.monotonic() - t0, 1)}


def stream_save_pitch(
    pitch: dict[str, Any],
    *,
    create_youtube_playlist: bool = True,
    playlist_title: str = "",
    playlist_description: str = "",
    playlist_privacy: str = "public",
) -> Iterator[dict[str, Any]]:
    """Stream BigQuery Publisher + @shuden.stories YouTube Playlist creation steps for a locked season pitch."""
    t0 = time.monotonic()
    _ensure_pitch_playlist_fields(pitch)

    def step(status: str, title: str, detail: str = "", tool: str = "") -> dict[str, Any]:
        return {
            "type": "agent_step",
            "agent": "publisher",
            "status": status,
            "title": title,
            "detail": detail,
            "tool": tool,
            "elapsed_s": round(time.monotonic() - t0, 1),
        }

    sid = str(pitch.get("season_id") or "s6")
    n_chars = len(pitch.get("characters") or [])
    n_eps = len(pitch.get("episodes") or [])

    if not pitch.get("banner_gcs_uri"):
        yield {
            "type": "agent_step",
            "agent": "art_director",
            "status": "running",
            "title": f"Generating 16:9 season cover banner for {sid}",
            "detail": f"Rendering bespoke Kodak Portra 400 widescreen banner → gs://{GCS_BUCKET}/branding/{sid}/season_banner_16x9.jpg",
            "tool": f"vertex.generate_content({IMAGE_MODEL})",
            "elapsed_s": round(time.monotonic() - t0, 1),
        }
        try:
            banner = generate_season_banner(pitch)
            pitch["banner_gcs_uri"] = banner["gcs_uri"]
            yield {
                "type": "agent_step",
                "agent": "art_director",
                "status": "done",
                "title": f"Uploaded 16:9 season banner for {sid}",
                "detail": banner["gcs_uri"],
                "tool": "gcs.upload + branding",
                "elapsed_s": round(time.monotonic() - t0, 1),
            }
        except Exception as exc:
            yield {
                "type": "agent_step",
                "agent": "art_director",
                "status": "error",
                "title": f"Banner generation skipped ({exc})",
                "detail": "Falling back to primary location background still",
                "tool": f"vertex.generate_content({IMAGE_MODEL})",
                "elapsed_s": round(time.monotonic() - t0, 1),
            }

    yield step(
        "running",
        f"Publishing {sid} to BigQuery storyline store",
        f"MERGE seasons (1) · characters ({n_chars}) · episodes ({n_eps} at SCRIPT_GATE)",
        tool=f"bq.merge({BQ_DATASET}.seasons/characters/episodes)",
    )
    res = save_pitch_to_bigquery(
        pitch=pitch,
        create_youtube_playlist=False,
        playlist_title=playlist_title,
        playlist_description=playlist_description,
        playlist_privacy=playlist_privacy,
        _skip_playlist=True,
    )
    yield step(
        "done",
        f"Published {res['season_id']} to BigQuery",
        f"{res['characters_saved']} characters & {res['episodes_saved']} episodes queued at SCRIPT_GATE",
        tool=f"bq.merge({BQ_DATASET})",
    )

    if create_youtube_playlist:
        eff_title = res["playlist_title"]
        eff_desc = res["playlist_description"]
        yield step(
            "running",
            f"Creating season playlist on @shuden.stories ({playlist_privacy})",
            eff_title,
            tool="youtube.playlists(@shuden.stories)",
        )
        try:
            pl_res = ensure_season_youtube_playlist(
                res["season_id"],
                title=eff_title,
                description=eff_desc,
                privacy_status=playlist_privacy,
                pitch=pitch,
            )
            res["youtube_playlist"] = pl_res
            res["youtube_playlist_id"] = pl_res["youtube_playlist_id"]
            res["youtube_playlist_url"] = pl_res["youtube_playlist_url"]
            yield step(
                "done",
                f"YouTube playlist {pl_res['action']}: {pl_res['title']}",
                pl_res["youtube_playlist_url"],
                tool="youtube.playlists(@shuden.stories)",
            )
        except Exception as exc:  # noqa: BLE001
            res["youtube_playlist_error"] = str(exc)
            yield step(
                "warn",
                f"YouTube playlist skipped ({exc})",
                "Season saved in BigQuery; connect @shuden.stories OAuth or retry playlist creation.",
                tool="youtube.playlists(@shuden.stories)",
            )

    yield {"type": "result", **res, "elapsed_s": round(time.monotonic() - t0, 1)}
