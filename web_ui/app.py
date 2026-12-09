"""FastAPI server for the Shuden Stories Cloud Run Web UI (creative gates, Writers' Room & architecture)."""
from __future__ import annotations

import json
import mimetypes
import os
import pathlib
import re
import sys
import threading
import urllib.parse
from typing import Any, Iterator, Literal

_HERE = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
for _p in (str(_HERE), str(_HERE / "agents"), str(_REPO_ROOT), str(_REPO_ROOT / "agents")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, RedirectResponse, Response, StreamingResponse
from google.cloud import storage
from pydantic import BaseModel, Field

from auth import (
    clear_session_cookie,
    get_current_admin,
    get_google_client_id,
    is_public_mode,
    require_admin,
    set_session_cookie,
    verify_google_id_token,
)
from ideation import (
    generate_concept_image,
    generate_season_pitch,
    refine_season_pitch,
    save_pitch_to_bigquery,
    stream_concept_image,
    stream_refine_pitch,
    stream_save_pitch,
    stream_season_pitch,
)
from production_broadcast import production_hub
from services import (
    BQ_DATASET,
    GCP_REGION,
    GCS_BUCKET,
    PROJECT_ID,
    apply_gate_decision,
    classify_final_gate_feedback,
    delete_assets,
    get_bq_episode_spec,
    get_episode_detail,
    get_episode_eval_summary,
    get_episode_music_options,
    get_eval_run_detail,
    list_asset_scopes,
    list_bq_episode_specs,
    list_episode_keyframe_sets,
    list_episode_takes,
    list_episodes,
    list_eval_runs,
    list_scoped_assets,
    list_seasons_showcase,
    purge_scoped_assets,
    purge_unused_episode_takes,
    select_episode_keyframes,
    select_episode_music_option,
    select_episode_shot_take,
    submit_video_eval,
    submit_video_eval_stream,
    update_episode_story_spec,
)
from youtube_publisher import (
    build_episode_youtube_metadata,
    build_oauth_authorize_url,
    ensure_season_youtube_playlist,
    exchange_code_and_save,
    generate_reel_cover_art,
    get_youtube_status,
    push_episode_cover_to_youtube,
    save_youtube_oauth,
    sync_youtube_analytics_to_bigquery,
    sync_youtube_channel_to_gcp,
    upload_episode_to_youtube,
)

STATIC_DIR = pathlib.Path(__file__).resolve().parent / "static"

app = FastAPI(title="Shuden Stories — Agent Factory Control UI", version="0.2.0")


class GateDecisionRequest(BaseModel):
    action: Literal["approve", "request_revision", "pick_music", "override_escalation"]
    note: str = Field(default="", max_length=2000)
    music_pick: str = Field(default="", max_length=500)
    music_volume: float | None = Field(default=None, ge=0.0, le=1.0)
    publish_youtube: bool = Field(default=False)
    youtube_title: str = Field(default="", max_length=120)
    youtube_description: str = Field(default="", max_length=5000)
    youtube_privacy: Literal["public", "unlisted", "private"] = "public"
    video_uri: str = Field(default="", max_length=2000)
    cover_gcs_uri: str = Field(default="", max_length=2000)


class YouTubeOAuthConfigRequest(BaseModel):
    client_id: str = Field(default="", max_length=300)
    client_secret: str = Field(..., min_length=8, max_length=300)


class SeasonPitchRequest(BaseModel):
    concept: str = Field(..., min_length=3, max_length=2000)
    season_number: int = Field(default=6, ge=1, le=99)
    mood: str = Field(default="", max_length=500)
    episode_count: int = Field(default=10, ge=1, le=15)


class RefinePitchRequest(BaseModel):
    draft: dict
    instruction: str = Field(..., min_length=2, max_length=2000)


class ConceptImageRequest(BaseModel):
    kind: Literal["character", "background", "starting_frame"]
    season_id: str = Field(..., min_length=1, max_length=32)
    item_id: str = Field(..., min_length=1, max_length=64)
    prompt: str = Field(..., min_length=5, max_length=5000)
    ref_gcs_uris: list[str] = Field(default_factory=list)


class SavePitchRequest(BaseModel):
    pitch: dict
    create_youtube_playlist: bool = Field(default=True)
    playlist_title: str = Field(default="", max_length=150)
    playlist_description: str = Field(default="", max_length=5000)
    playlist_privacy: Literal["public", "unlisted", "private"] = "public"


class SeasonPlaylistRequest(BaseModel):
    title: str = Field(default="", max_length=150)
    description: str = Field(default="", max_length=5000)
    privacy_status: Literal["public", "unlisted", "private"] = "public"


class UpdateEpisodeSpecRequest(BaseModel):
    instruction: str = Field(default="", max_length=4000)
    spec: dict[str, Any] | None = None
    spec_json: str = Field(default="", max_length=200000)


class VideoEvalSubmitRequest(BaseModel):
    video_gcs_uri: str = Field(..., min_length=3, max_length=2000)
    mode: Literal["take", "episode", "general"] = "general"
    title: str = Field(default="", max_length=300)
    style_notes: str = Field(default="", max_length=3000)
    rubric_yaml: str = Field(default="", max_length=12000)
    viewer_runs: int = Field(default=3, ge=0, le=5)
    reference_image_uris: list[str] = Field(default_factory=list)


class SelectKeyframeSetRequest(BaseModel):
    set_id: str = Field(..., min_length=2, max_length=16)
    frame_key: str | None = Field(default=None, max_length=16)


class RouteFeedbackRequest(BaseModel):
    note: str = Field(..., min_length=1, max_length=2000)


class ProductionRunRequest(BaseModel):
    episode_json: str = Field(..., min_length=3, max_length=400)
    episode_id: str = Field(default="", max_length=120)
    season_code: str = Field(default="", max_length=32)
    ep_number: int = Field(default=1, ge=1, le=99)
    slug: str = Field(default="", max_length=120)
    title: str = Field(default="", max_length=300)
    mode: Literal["cloud", "local"] | None = None
    action: Literal["full", "regen_keyframes", "redo_all", "redo_shot", "redo_music", "post_process", "use_take", "auto_feedback"] = "full"
    shot_number: int | None = Field(default=None, ge=1, le=12)
    take_uri: str = Field(default="", max_length=2000)
    take_score: float | None = Field(default=None, ge=0.0, le=10.0)
    human_note: str = Field(default="", max_length=2000)
    takes_per_attempt: int = Field(default=2, ge=1, le=5)
    max_retries_per_shot: int = Field(default=3, ge=1, le=8)
    escalation_policy: Literal["best_take", "hard_stop"] = "best_take"
    parallel_shots: bool = Field(default=False)
    resume_checkpoints: bool = Field(default=False)


class SeasonQueueItem(BaseModel):
    episode_id: str = Field(..., min_length=2, max_length=120)
    episode_json: str = Field(default="", max_length=400)
    title: str = Field(default="", max_length=300)


class SeasonQueueStartRequest(BaseModel):
    episodes: list[SeasonQueueItem] = Field(..., min_length=1, max_length=20)
    max_parallel_episodes: int = Field(default=2, ge=1, le=4)
    takes_per_attempt: int = Field(default=2, ge=1, le=5)
    max_retries_per_shot: int = Field(default=3, ge=1, le=8)
    parallel_shots: bool = Field(default=True)
    resume_checkpoints: bool = Field(default=True)


class GoogleSignInRequest(BaseModel):
    credential: str = Field(..., min_length=20)


class BqDeleteItem(BaseModel):
    table: str = Field(..., min_length=1, max_length=64)
    keys: dict[str, Any]


class AssetDeleteRequest(BaseModel):
    gcs_uris: list[str] = Field(default_factory=list)
    bq_deletes: list[BqDeleteItem] = Field(default_factory=list)
    clean_bq_refs: bool = Field(default=True)


class AssetPurgeRequest(BaseModel):
    season_id: str = Field(..., min_length=1, max_length=32)
    episode_id: str | None = Field(default=None, max_length=120)
    target: Literal["gcs_only", "bq_only", "all", "ideation_only"] = "all"
    categories: list[str] | None = Field(default=None)
    include_season_row: bool = Field(default=False)
    confirm_text: str = Field(..., min_length=1, max_length=120)


class SelectMusicOptionRequest(BaseModel):
    option_key: str = Field(..., min_length=1, max_length=160)
    music_volume: float | None = Field(default=None, ge=0.02, le=0.80)


class SelectShotTakeRequest(BaseModel):
    shot_number: int = Field(..., ge=1, le=12)
    take_uri: str = Field(..., min_length=3, max_length=2000)


@app.get("/api/auth/status")
def api_auth_status(request: Request) -> dict[str, Any]:
    admin = get_current_admin(request)
    return {
        "is_admin": bool(admin),
        "email": admin if admin and admin != "local-dev" else None,
        "public_mode": is_public_mode(),
        "google_client_id": get_google_client_id(),
    }


@app.post("/api/auth/google")
def api_auth_google(payload: GoogleSignInRequest, response: Response) -> dict[str, Any]:
    user = verify_google_id_token(payload.credential)
    set_session_cookie(response, user["email"])
    return {"is_admin": True, "email": user["email"], "name": user["name"]}


@app.post("/api/auth/logout")
def api_auth_logout(response: Response) -> dict[str, Any]:
    clear_session_cookie(response)
    return {"is_admin": not is_public_mode(), "email": None}


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {
        "status": "ok",
        "project": PROJECT_ID,
        "region": GCP_REGION,
        "dataset": BQ_DATASET,
        "bucket": GCS_BUCKET,
    }


@app.get("/")
def index() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


def _sse_response(events: Iterator[dict[str, Any]]) -> StreamingResponse:
    def _gen() -> Iterator[str]:
        try:
            for item in events:
                yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"
        except Exception as exc:  # noqa: BLE001
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/seasons")
def api_list_seasons() -> dict:
    try:
        seasons = list_seasons_showcase()
        return {"seasons": seasons, "project": PROJECT_ID, "region": GCP_REGION}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


_MEDIA_GCS_CLIENT: storage.Client | None = None


def _media_gcs_client() -> storage.Client:
    global _MEDIA_GCS_CLIENT
    if _MEDIA_GCS_CLIENT is None:
        _MEDIA_GCS_CLIENT = storage.Client(project=PROJECT_ID)
    return _MEDIA_GCS_CLIENT


@app.get("/api/media")
def api_proxy_media(
    request: Request,
    uri: str = Query(..., min_length=6, max_length=2000),
) -> Response:
    """Authenticated GCS media proxy with HTTP Range support (for local ADC & IAM fallback)."""
    prefix = f"gs://{GCS_BUCKET}/"
    if not uri.startswith(prefix):
        raise HTTPException(status_code=403, detail=f"Only media in {prefix} is allowed")
    blob_path = uri[len(prefix) :].lstrip("/")
    if not blob_path or ".." in blob_path:
        raise HTTPException(status_code=400, detail="Invalid media path")

    blob = _media_gcs_client().bucket(GCS_BUCKET).blob(blob_path)
    try:
        blob.reload()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=404, detail=f"Media not found: {blob_path}") from exc

    size = int(blob.size or 0)
    etag = f'"{blob.generation or blob.etag or ""}"'
    content_type = blob.content_type or mimetypes.guess_type(blob_path)[0] or "application/octet-stream"
    range_header = request.headers.get("range")

    if range_header and size > 0:
        m = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if m:
            start = int(m.group(1))
            end = int(m.group(2)) if m.group(2) else min(start + 2 * 1024 * 1024 - 1, size - 1)
            end = min(end, size - 1)
            if start > end or start >= size:
                raise HTTPException(status_code=416, detail="Requested range not satisfiable")
            chunk = blob.download_as_bytes(start=start, end=end)
            return Response(
                content=chunk,
                status_code=206,
                media_type=content_type,
                headers={
                    "Content-Range": f"bytes {start}-{end}/{size}",
                    "Accept-Ranges": "bytes",
                    "Content-Length": str(len(chunk)),
                    "ETag": etag,
                    "Cache-Control": "private, no-cache",
                },
            )

    def _iter_blob() -> Iterator[bytes]:
        with blob.open("rb") as f:
            while True:
                data = f.read(256 * 1024)
                if not data:
                    break
                yield data

    headers = {
        "Accept-Ranges": "bytes",
        "ETag": etag,
        "Cache-Control": "private, no-cache",
    }
    if size > 0:
        headers["Content-Length"] = str(size)
    return StreamingResponse(_iter_blob(), media_type=content_type, headers=headers)


@app.get("/api/episodes")
def api_list_episodes(
    state: str | None = Query(default=None),
    season_code: str | None = Query(default=None),
) -> dict:
    try:
        episodes = list_episodes(state=state, season_code=season_code)
        return {"episodes": episodes, "project": PROJECT_ID, "region": GCP_REGION}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/episodes/{episode_id}")
def api_get_episode(episode_id: str) -> dict:
    try:
        detail = get_episode_detail(episode_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    if not detail:
        raise HTTPException(status_code=404, detail=f"Episode {episode_id!r} not found")
    return detail


@app.post("/api/episodes/{episode_id}/decision")
def api_gate_decision(
    episode_id: str,
    payload: GateDecisionRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        try:
            res = apply_gate_decision(
                episode_id=episode_id,
                action=payload.action,
                note=payload.note,
                music_pick=payload.music_pick,
                music_volume=payload.music_volume,
            )
        except KeyError:
            if not (payload.action == "approve" and payload.publish_youtube):
                raise
            res = {"episode_id": episode_id, "state": "final"}

        if payload.action == "approve" and payload.publish_youtube:
            yt_res = upload_episode_to_youtube(
                episode_id,
                title=payload.youtube_title,
                description=payload.youtube_description,
                privacy_status=payload.youtube_privacy,
                video_uri=payload.video_uri,
                cover_gcs_uri=payload.cover_gcs_uri,
            )
            res["youtube"] = yt_res
        return res
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def _youtube_redirect_uri(request: Request) -> str:
    proto = request.headers.get("x-forwarded-proto") or ("https" if os.environ.get("K_SERVICE") else request.url.scheme)
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}/api/youtube/oauth/callback"


@app.get("/api/youtube/status")
def api_youtube_status(request: Request, _admin: str = Depends(require_admin)) -> dict:
    st = get_youtube_status()
    st["redirect_uri"] = _youtube_redirect_uri(request)
    return st


@app.post("/api/youtube/config")
def api_youtube_save_config(
    payload: YouTubeOAuthConfigRequest,
    request: Request,
    _admin: str = Depends(require_admin),
) -> dict:
    updates: dict[str, Any] = {"client_secret": payload.client_secret.strip()}
    if payload.client_id.strip():
        updates["client_id"] = payload.client_id.strip()
    save_youtube_oauth(updates)
    st = get_youtube_status()
    st["redirect_uri"] = _youtube_redirect_uri(request)
    return st


@app.get("/api/youtube/oauth/start")
def api_youtube_oauth_start(request: Request, _admin: str = Depends(require_admin)) -> RedirectResponse:
    try:
        auth_url = build_oauth_authorize_url(redirect_uri=_youtube_redirect_uri(request))
        return RedirectResponse(url=auth_url, status_code=302)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/youtube/oauth/callback")
def api_youtube_oauth_callback(
    request: Request,
    code: str = Query(default=""),
    error: str = Query(default=""),
    _admin: str = Depends(require_admin),
) -> RedirectResponse:
    if error:
        return RedirectResponse(url=f"/?yt_error={urllib.parse.quote(error)}#production", status_code=302)
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code.")
    try:
        exchange_code_and_save(code=code, redirect_uri=_youtube_redirect_uri(request))
        return RedirectResponse(url="/?yt_connected=1#production", status_code=302)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"YouTube OAuth failed: {exc}") from exc


@app.get("/api/episodes/{episode_id}/youtube-metadata")
def api_episode_youtube_metadata(
    episode_id: str,
    regenerate: bool = Query(default=False),
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        return build_episode_youtube_metadata(episode_id, regenerate=regenerate)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/episodes/{episode_id}/youtube-cover")
def api_episode_youtube_cover(
    episode_id: str,
    fresh_still: bool = Query(default=False),
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        return generate_reel_cover_art(episode_id, fresh_still=fresh_still)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/episodes/{episode_id}/youtube-thumbnail")
def api_episode_youtube_thumbnail(
    episode_id: str,
    cover_gcs_uri: str = Query(default=""),
    _admin: str = Depends(require_admin),
) -> dict:
    """Re-push the 9:16 Reel Cover to an already-published YouTube Short."""
    try:
        return push_episode_cover_to_youtube(episode_id, cover_gcs_uri=cover_gcs_uri)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/youtube/sync-channel")
def api_youtube_sync_channel(_admin: str = Depends(require_admin)) -> dict:
    """Pull all @shuden.stories Reel Covers, titles, descriptions & playlists into GCS and BigQuery."""
    try:
        return sync_youtube_channel_to_gcp()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/youtube/sync-analytics")
def api_youtube_sync_analytics(_admin: str = Depends(require_admin)) -> dict:
    """Sync @shuden.stories audience views, likes, comments & retention analytics into BigQuery + GCS memory."""
    try:
        return sync_youtube_analytics_to_bigquery()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/memory/summary")
def api_memory_summary(season_id: str = Query(default="s6")) -> dict:
    """Return active Season Continuity Guide, learned House Taste Rules, and Top YouTube Insights."""
    from shuden_factory.continuity_agent import load_season_continuity_guide
    from shuden_factory.taste_memory import list_taste_rules

    yt_top: list[dict[str, Any]] = []
    try:
        from google.cloud import storage

        b = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob("memory/youtube_insights.json")
        if b.exists():
            yt_top = (json.loads(b.download_as_text(encoding="utf-8")).get("top_episodes") or [])[:5]
    except Exception:
        yt_top = []

    return {
        "season_id": season_id,
        "continuity_guide": load_season_continuity_guide(season_id),
        "taste_rules": list_taste_rules(limit=10),
        "youtube_top_episodes": yt_top,
    }


@app.post("/api/seasons/{season_id}/youtube-playlist")
def api_season_youtube_playlist(
    season_id: str,
    payload: SeasonPlaylistRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    """Create or update a season's YouTube playlist on @shuden.stories/playlists."""
    try:
        return ensure_season_youtube_playlist(
            season_id=season_id,
            title=payload.title,
            description=payload.description,
            privacy_status=payload.privacy_status,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/ideation/season-pitch")
def api_ideation_pitch(
    payload: SeasonPitchRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        pitch = generate_season_pitch(
            concept=payload.concept,
            season_number=payload.season_number,
            mood=payload.mood,
            episode_count=payload.episode_count,
        )
        return {"pitch": pitch}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/ideation/refine")
def api_ideation_refine(
    payload: RefinePitchRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        pitch = refine_season_pitch(draft=payload.draft, instruction=payload.instruction)
        return {"pitch": pitch}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/ideation/generate-image")
def api_ideation_image(
    payload: ConceptImageRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        return generate_concept_image(
            kind=payload.kind,
            season_id=payload.season_id,
            item_id=payload.item_id,
            prompt=payload.prompt,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/ideation/save-to-bigquery")
def api_ideation_save(
    payload: SavePitchRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        return save_pitch_to_bigquery(
            pitch=payload.pitch,
            create_youtube_playlist=payload.create_youtube_playlist,
            playlist_title=payload.playlist_title,
            playlist_description=payload.playlist_description,
            playlist_privacy=payload.playlist_privacy,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/eval/runs")
def api_list_eval_runs(
    limit: int = Query(default=50, ge=1, le=200),
    source_app: str | None = Query(default=None),
    verdict: str | None = Query(default=None),
) -> dict:
    try:
        runs = list_eval_runs(limit=limit, source_app=source_app, verdict=verdict)
        return {"runs": runs, "project": PROJECT_ID, "dataset": BQ_DATASET}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/eval/runs/{run_id}")
def api_get_eval_run(run_id: str) -> dict:
    try:
        detail = get_eval_run_detail(run_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    if not detail:
        raise HTTPException(status_code=404, detail=f"Evaluation run {run_id!r} not found")
    return detail


@app.post("/api/eval/run")
def api_submit_eval_run(
    payload: VideoEvalSubmitRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    try:
        report = submit_video_eval(
            video_gcs_uri=payload.video_gcs_uri,
            mode=payload.mode,
            title=payload.title,
            style_notes=payload.style_notes,
            rubric_yaml=payload.rubric_yaml,
            viewer_runs=payload.viewer_runs,
            reference_image_uris=payload.reference_image_uris,
        )
        return {"report": report}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/eval/run/stream")
def api_submit_eval_run_stream(
    payload: VideoEvalSubmitRequest,
    _admin: str = Depends(require_admin),
) -> StreamingResponse:
    return _sse_response(
        submit_video_eval_stream(
            video_gcs_uri=payload.video_gcs_uri,
            mode=payload.mode,
            title=payload.title,
            style_notes=payload.style_notes,
            rubric_yaml=payload.rubric_yaml,
            viewer_runs=payload.viewer_runs,
            reference_image_uris=payload.reference_image_uris,
        )
    )


@app.post("/api/ideation/season-pitch/stream")
def api_ideation_pitch_stream(
    payload: SeasonPitchRequest,
    _admin: str = Depends(require_admin),
) -> StreamingResponse:
    return _sse_response(
        stream_season_pitch(
            concept=payload.concept,
            season_number=payload.season_number,
            mood=payload.mood,
            episode_count=payload.episode_count,
        )
    )


@app.post("/api/ideation/refine/stream")
def api_ideation_refine_stream(
    payload: RefinePitchRequest,
    _admin: str = Depends(require_admin),
) -> StreamingResponse:
    return _sse_response(
        stream_refine_pitch(draft=payload.draft, instruction=payload.instruction)
    )


@app.post("/api/ideation/generate-image/stream")
def api_ideation_image_stream(
    payload: ConceptImageRequest,
    _admin: str = Depends(require_admin),
) -> StreamingResponse:
    return _sse_response(
        stream_concept_image(
            kind=payload.kind,
            season_id=payload.season_id,
            item_id=payload.item_id,
            prompt=payload.prompt,
            ref_gcs_uris=payload.ref_gcs_uris,
        )
    )


@app.post("/api/ideation/save-to-bigquery/stream")
def api_ideation_save_stream(
    payload: SavePitchRequest,
    _admin: str = Depends(require_admin),
) -> StreamingResponse:
    return _sse_response(
        stream_save_pitch(
            pitch=payload.pitch,
            create_youtube_playlist=payload.create_youtube_playlist,
            playlist_title=payload.playlist_title,
            playlist_description=payload.playlist_description,
            playlist_privacy=payload.playlist_privacy,
        )
    )


def _pipeline_path_to_gcs_uri(raw_path: str) -> str:
    """Map a local or relative pipeline asset path to its canonical gs:// URI when applicable."""
    norm = str(raw_path or "").strip().replace("\\", "/")
    if not norm or ".." in norm.split("/"):
        return ""
    if norm.startswith("gs://"):
        return norm
    rel = norm.split("/pipeline/", 1)[1].lstrip("/") if "/pipeline/" in norm else norm.lstrip("/")
    if rel.startswith("refs_"):
        return f"gs://{GCS_BUCKET}/refs/{rel}"
    if rel.startswith(("portraits/", "output/", "refs/", "episodes/", "music/")):
        return f"gs://{GCS_BUCKET}/{rel}"
    return ""


@app.get("/api/local-media")
def api_local_media(request: Request, path: str = Query(..., min_length=1)) -> Response:
    """Serve locally rendered pipeline media (takes, shots, music previews, finals) with GCS fallback."""
    if not os.environ.get("K_SERVICE"):
        pipeline_root = (pathlib.Path(__file__).resolve().parent.parent / "pipeline").resolve()
        target = pathlib.Path(path)
        if not target.is_absolute():
            target = pipeline_root / target
        resolved = target.resolve()
        try:
            resolved.relative_to(pipeline_root)
        except ValueError as exc:
            gcs_fallback = _pipeline_path_to_gcs_uri(path)
            if gcs_fallback:
                return api_proxy_media(request=request, uri=gcs_fallback)
            raise HTTPException(status_code=403, detail="Path must be inside pipeline/") from exc
        if resolved.exists() and resolved.is_file():
            mime, _ = mimetypes.guess_type(str(resolved))
            return FileResponse(resolved, media_type=mime or "application/octet-stream")

    gcs_uri = _pipeline_path_to_gcs_uri(path)
    if gcs_uri:
        return api_proxy_media(request=request, uri=gcs_uri)
    if os.environ.get("K_SERVICE"):
        raise HTTPException(status_code=404, detail="Local media proxy is disabled on Cloud Run.")
    raise HTTPException(status_code=404, detail=f"Local media not found: {path}")


@app.get("/api/production/runs")
def api_production_runs(limit: int = Query(default=30, ge=1, le=100)) -> dict:
    """Read-only endpoint returning active/latest & recent production runs for public showcase."""
    return production_hub.list_recent_runs(limit=limit)


@app.get("/api/production/runs/{run_id}")
def api_production_run_detail(run_id: str) -> dict:
    run = production_hub.get_run_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Production run {run_id!r} not found")
    return {"run": run}


@app.post("/api/production/runs/purge-failed")
def api_production_purge_failed(_admin: str = Depends(require_admin)) -> dict:
    """Owner-only: delete ERROR and CANCELLED production run archives from GCS."""
    try:
        return production_hub.purge_failed_runs()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/production/live")
def api_production_live_stream(episode_id: str | None = Query(default=None)) -> StreamingResponse:
    """Read-only SSE stream letting visitors/admins watch a specific active episode run in real time."""
    return _sse_response(production_hub.subscribe_live(episode_id=episode_id))


@app.get("/api/production/specs")
def api_list_production_specs() -> dict:
    """List available episode specs from BigQuery (consistent across Mac & Cloud Run)."""
    return {"specs": list_bq_episode_specs(), "source": "bigquery"}


@app.get("/api/production/spec-preview")
def api_production_spec_preview(episode_json: str = Query(..., min_length=2, max_length=400)) -> dict:
    """Return reference images, per-shot first/last frames + prompts, and formatted spec JSON from BigQuery & GCS."""
    bq_preview = get_bq_episode_spec(episode_json)
    if not bq_preview:
        raise HTTPException(status_code=404, detail=f"Episode spec not found in BigQuery: {episode_json}")
    bq_preview.pop("spec", None)
    return bq_preview


@app.post("/api/production/episodes/{episode_id}/spec")
def api_production_update_episode_spec(
    episode_id: str,
    payload: UpdateEpisodeSpecRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    """Update an episode's JSON story spec via natural-language prompt (Gemini 4 Neon) and/or direct JSON edits."""
    parsed_spec: dict[str, Any] | None = payload.spec
    if parsed_spec is None and payload.spec_json.strip():
        try:
            obj = json.loads(payload.spec_json)
            if not isinstance(obj, dict):
                raise ValueError("Story spec JSON root must be an object.")
            parsed_spec = obj
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON in story spec editor: {exc}") from exc
    try:
        return update_episode_story_spec(
            episode_id,
            instruction=payload.instruction,
            spec_override=parsed_spec,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/production/episodes/{episode_id}/eval-summary")
def api_production_episode_eval_summary(episode_id: str) -> dict:
    """Return latest episode-level 4-stage video_eval issues, failed gates, and recommendations for FINAL_GATE."""
    try:
        return get_episode_eval_summary(episode_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/production/episodes/{episode_id}/music-options")
def api_production_episode_music_options(episode_id: str) -> dict:
    """Return all rendered Lyria music options, Music Critic scores/notes, preview URLs, and active track for FINAL_GATE."""
    try:
        return get_episode_music_options(episode_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/production/episodes/{episode_id}/music-options/select")
def api_production_select_music_option(
    episode_id: str,
    payload: SelectMusicOptionRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    """Select one of the rendered Lyria music options and remix the FINAL_GATE episode."""
    ep_key = production_hub._canonical_episode_key({"episode_id": episode_id}) or episode_id.strip().lower()
    if ep_key in production_hub._active_runs:
        raise HTTPException(status_code=409, detail=f"Cannot switch music while {episode_id} has an active production run.")
    try:
        return select_episode_music_option(
            episode_id,
            option_key=payload.option_key,
            music_volume=payload.music_volume,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/production/episodes/{episode_id}/takes")
def api_production_episode_takes(episode_id: str) -> dict:
    """List all rendered takes across all attempts for every shot of an episode, with eval scores & active status."""
    try:
        return list_episode_takes(episode_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/production/episodes/{episode_id}/takes/select")
def api_production_select_shot_take(
    episode_id: str,
    payload: SelectShotTakeRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    """Promote a specific rendered take for one shot and fast-restitch the FINAL_GATE cut."""
    ep_key = production_hub._canonical_episode_key({"episode_id": episode_id}) or episode_id.strip().lower()
    if ep_key in production_hub._active_runs:
        raise HTTPException(status_code=409, detail=f"Cannot switch shot takes while {episode_id} has an active production run.")
    try:
        return select_episode_shot_take(
            episode_id,
            shot_number=payload.shot_number,
            take_uri=payload.take_uri,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/production/episodes/{episode_id}/takes/purge-unused")
def api_production_purge_unused_takes(
    episode_id: str,
    dry_run: bool = Query(default=False),
    _admin: str = Depends(require_admin),
) -> dict:
    """Purge unused old shot takes once an episode is locked and published to YouTube."""
    ep_key = production_hub._canonical_episode_key({"episode_id": episode_id}) or episode_id.strip().lower()
    if ep_key in production_hub._active_runs:
        raise HTTPException(status_code=409, detail=f"Cannot purge takes while {episode_id} has an active production run.")
    try:
        return purge_unused_episode_takes(episode_id, dry_run=dry_run)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/production/episodes/{episode_id}/keyframes")
def api_production_episode_keyframes(episode_id: str) -> dict:
    """List all versioned starting-frame + k0..kN keyframe sets for an episode."""
    try:
        return list_episode_keyframe_sets(episode_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/production/episodes/{episode_id}/keyframes/select")
def api_production_select_keyframes(
    episode_id: str,
    payload: SelectKeyframeSetRequest,
    _admin: str = Depends(require_admin),
) -> dict:
    """Promote a saved keyframe set (or a single frame like k2 from that set) to active."""
    try:
        return select_episode_keyframes(episode_id, set_id=payload.set_id, frame_key=payload.frame_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


_active_production_lock = threading.Lock()
_active_cancel_events_by_ep: dict[str, list[threading.Event]] = {}


@app.post("/api/production/stop")
def api_production_stop(
    episode_id: str | None = Query(default=None),
    _admin: str = Depends(require_admin),
) -> dict[str, Any]:
    """Stop one specific episode run (when episode_id is provided) or all active production runs."""
    import re as _re
    import subprocess

    target_key = ""
    if episode_id and episode_id.strip():
        target_key = (
            production_hub._canonical_episode_key({"episode_id": episode_id})
            or episode_id.strip().lower()
        )

    with _active_production_lock:
        if target_key:
            events = list(_active_cancel_events_by_ep.get(target_key) or [])
        else:
            events = [ev for ev_list in _active_cancel_events_by_ep.values() for ev in ev_list]
    for ev in events:
        ev.set()

    # Also signal the detached SeasonQueueSupervisor if this episode (or all) is running in a season batch
    try:
        from shuden_factory.season_supervisor import season_queue_supervisor

        season_queue_supervisor.stop_queue(target_key)
    except Exception:
        pass

    # Terminate stray local drama.py / make_refs.py child processes (scoped to target_key when specified)
    killed_orphans = 0
    safe_tok = _re.sub(r"[^a-z0-9_]", "", target_key) if target_key else ""
    patterns = (
        (f"drama.py .*{safe_tok}", f"make_refs.py keyframes .*{safe_tok}")
        if safe_tok
        else ("drama.py ", "make_refs.py keyframes")
    )
    for pattern in patterns:
        try:
            res = subprocess.run(["pkill", "-f", pattern], check=False)
            if res.returncode == 0:
                killed_orphans += 1
        except Exception:
            pass

    return {
        "stopped": True,
        "episode_key": target_key or "all",
        "cancelled_runs": len(events),
        "killed_process_groups": killed_orphans,
    }


@app.get("/api/production/queue")
def api_production_queue_status() -> dict[str, Any]:
    """Return status & per-episode checkpoints of the detached Autonomous Season Queue Supervisor."""
    from shuden_factory.season_supervisor import season_queue_supervisor

    return season_queue_supervisor.get_status()


@app.post("/api/production/queue/start")
def api_production_queue_start(
    payload: SeasonQueueStartRequest,
    _admin: str = Depends(require_admin),
) -> dict[str, Any]:
    """Start a detached multi-episode autonomous queue (survives browser tab close & resumes GCS checkpoints)."""
    from shuden_factory.season_supervisor import season_queue_supervisor

    effective_mode = "cloud" if os.environ.get("K_SERVICE") else "local"
    try:
        return season_queue_supervisor.start_queue(
            episodes=[it.model_dump() for it in payload.episodes],
            max_parallel_episodes=payload.max_parallel_episodes,
            mode=effective_mode,
            takes_per_attempt=payload.takes_per_attempt,
            max_retries_per_shot=payload.max_retries_per_shot,
            parallel_shots=payload.parallel_shots,
            resume_checkpoints=payload.resume_checkpoints,
            broadcast_hub=production_hub,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/production/queue/stop")
def api_production_queue_stop(
    episode_id: str = Query(default=""),
    _admin: str = Depends(require_admin),
) -> dict[str, Any]:
    """Cancel the active Autonomous Season Queue (or remove/stop a single episode in it)."""
    from shuden_factory.season_supervisor import season_queue_supervisor

    res = season_queue_supervisor.stop_queue(episode_id)
    if episode_id:
        api_production_stop(episode_id=episode_id, _admin=_admin)
    else:
        api_production_stop(episode_id=None, _admin=_admin)
    return res


@app.post("/api/production/route-feedback")
def api_production_route_feedback(
    payload: RouteFeedbackRequest,
    _admin: str = Depends(require_admin),
) -> dict[str, Any]:
    """Classify a FINAL_GATE Director note into post_process, redo_music, redo_shot, or redo_all."""
    try:
        return classify_final_gate_feedback(payload.note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/production/run/stream")
def api_production_run_stream(
    payload: ProductionRunRequest,
    _admin: str = Depends(require_admin),
) -> StreamingResponse:
    """Stream the autonomous 4-shot + music -> FINAL_GATE production loop over SSE (owner-only)."""
    import sys

    here = pathlib.Path(__file__).resolve().parent
    repo_root = here.parent
    for p in (str(here), str(here / "agents"), str(repo_root), str(repo_root / "agents")):
        if pathlib.Path(p).exists() and p not in sys.path:
            sys.path.insert(0, p)

    from shuden_factory.production_loop import ProductionConfig, stream_episode_production

    # Enforce execution backend by runtime environment: Cloud Run always uses Cloud Run Jobs; local Mac always uses local pipeline
    effective_mode: Literal["cloud", "local"] = "cloud" if os.environ.get("K_SERVICE") else "local"

    cfg = ProductionConfig(
        takes_per_attempt=payload.takes_per_attempt,
        max_retries_per_shot=payload.max_retries_per_shot,
        escalation_policy=payload.escalation_policy,
        mode=effective_mode,
        parallel_shots=payload.parallel_shots,
        resume_checkpoints=payload.resume_checkpoints,
    )
    if payload.action == "auto_feedback":
        if not payload.human_note.strip():
            raise HTTPException(status_code=400, detail="human_note is required when action='auto_feedback'.")
        routed = classify_final_gate_feedback(payload.human_note)
        payload.action = routed["action"]
        if routed.get("shot_number") and not payload.shot_number:
            payload.shot_number = int(routed["shot_number"])

    if payload.action in {"use_take", "post_process", "redo_shot", "redo_music", "redo_all"} and (payload.human_note.strip() or payload.take_uri.strip()):
        try:
            from shuden_factory.taste_memory import record_taste_preference

            sig_map = {
                "use_take": "take_override",
                "post_process": "post_process_note",
                "redo_shot": "redo_note",
                "redo_music": "redo_music_note",
                "redo_all": "redo_all_note",
            }
            record_taste_preference(
                episode_id=payload.episode_id or pathlib.Path(payload.episode_json.split(":", 1)[-1]).stem,
                signal_type=sig_map.get(payload.action, payload.action),
                shot_number=payload.shot_number,
                chosen_uri=payload.take_uri,
                director_note=payload.human_note,
            )
        except Exception:
            pass
    if payload.action == "use_take":
        if not payload.shot_number or not payload.take_uri.strip():
            raise HTTPException(status_code=400, detail="shot_number and take_uri are required for action='use_take'.")
    target_shots = (
        [payload.shot_number]
        if payload.action in {"redo_shot", "use_take"} and payload.shot_number
        else None
    )
    skip_shots = payload.action in {"redo_music", "post_process"}
    skip_music = payload.action in {"redo_shot", "use_take", "post_process"}
    force_keyframes = payload.action in {"regen_keyframes", "redo_all"}
    keyframes_only = payload.action == "regen_keyframes"
    post_process_only = payload.action == "post_process"

    if payload.action == "redo_all" and payload.episode_id:
        try:
            apply_gate_decision(
                episode_id=payload.episode_id,
                action="request_revision",
                note=payload.human_note or "Denied at FINAL_GATE — full redo including starting frame & k0–k4",
            )
        except Exception:
            pass

    def _broadcast_gen() -> Iterator[dict[str, Any]]:
        eff_ep_id = payload.episode_id or pathlib.Path(payload.episode_json.split(":", 1)[-1]).stem
        ep_key = (
            production_hub._canonical_episode_key(
                {"episode_id": eff_ep_id, "episode_json": payload.episode_json, "title": payload.title}
            )
            or eff_ep_id.lower()
        )
        cancel_event = threading.Event()
        with _active_production_lock:
            _active_cancel_events_by_ep.setdefault(ep_key, []).append(cancel_event)
        is_redo = payload.action in {"redo_shot", "redo_music", "use_take", "regen_keyframes", "post_process"}
        action_label = (
            f"Use {pathlib.Path(payload.take_uri).name} for Shot {payload.shot_number}"
            if payload.action == "use_take" and payload.shot_number
            else (
                f"Redo Shot {payload.shot_number}"
                if payload.action == "redo_shot" and payload.shot_number
                else (
                    "Redo Music"
                    if payload.action == "redo_music"
                    else (
                        "Post-Process Final Mix"
                        if payload.action == "post_process"
                        else (
                            "Regenerate Starting Frame & k0–k4"
                            if payload.action == "regen_keyframes"
                            else ("Deny & Redo All (incl. k0–k4)" if payload.action == "redo_all" else "")
                        )
                    )
                )
            )
        )
        production_hub.start_run(
            episode_id=eff_ep_id,
            episode_json=payload.episode_json,
            title=payload.title or eff_ep_id,
            mode=effective_mode,
            append_to_existing=is_redo,
            action_label=action_label,
            human_note=payload.human_note,
        )
        final_status = "DONE"
        try:
            for ev in stream_episode_production(
                payload.episode_json,
                episode_id=payload.episode_id or None,
                season_code=payload.season_code,
                ep_number=payload.ep_number,
                slug=payload.slug,
                title=payload.title,
                target_shots=target_shots,
                skip_shots=skip_shots,
                skip_music=skip_music,
                force_keyframes=force_keyframes,
                keyframes_only=keyframes_only,
                post_process_only=post_process_only,
                human_note=payload.human_note,
                override_take_uri=payload.take_uri.strip() if payload.action == "use_take" else "",
                override_take_score=payload.take_score if payload.action == "use_take" else None,
                config=cfg,
                cancel_event=cancel_event,
            ):
                ev = production_hub.publish(ev, episode_key=ep_key)
                if ev.get("type") == "result":
                    final_status = str(ev.get("status") or "DONE")
                yield ev
        except Exception:
            final_status = "ERROR"
            raise
        finally:
            with _active_production_lock:
                ep_list = _active_cancel_events_by_ep.get(ep_key)
                if ep_list and cancel_event in ep_list:
                    ep_list.remove(cancel_event)
                    if not ep_list:
                        _active_cancel_events_by_ep.pop(ep_key, None)
            production_hub.finish_run(status=final_status, episode_key=ep_key)

    return _sse_response(_broadcast_gen())


@app.get("/api/assets/scopes")
def api_asset_scopes(_admin: str = Depends(require_admin)) -> dict[str, Any]:
    """List available seasons and episodes for the Assets Manager tab (owner-only)."""
    try:
        return list_asset_scopes()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/assets")
def api_list_assets(
    season_id: str | None = Query(default=None, max_length=32),
    episode_id: str | None = Query(default=None, max_length=120),
    _admin: str = Depends(require_admin),
) -> dict[str, Any]:
    """List all GCS objects and BigQuery records related to a season or episode (owner-only)."""
    if not season_id and not episode_id:
        raise HTTPException(status_code=400, detail="Provide season_id or episode_id.")
    try:
        return list_scoped_assets(season_id=season_id, episode_id=episode_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/assets/delete")
def api_delete_assets(
    payload: AssetDeleteRequest,
    _admin: str = Depends(require_admin),
) -> dict[str, Any]:
    """Delete specific GCS objects and/or BigQuery rows (owner-only)."""
    if not payload.gcs_uris and not payload.bq_deletes:
        raise HTTPException(status_code=400, detail="Provide at least one gcs_uri or bq_delete item.")
    try:
        return delete_assets(
            gcs_uris=payload.gcs_uris,
            bq_deletes=[item.model_dump() for item in payload.bq_deletes],
            clean_bq_refs=payload.clean_bq_refs,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/assets/purge")
def api_purge_assets(
    payload: AssetPurgeRequest,
    _admin: str = Depends(require_admin),
) -> dict[str, Any]:
    """Purge all GCS objects and/or BigQuery rows for a season or episode (owner-only)."""
    try:
        return purge_scoped_assets(
            season_id=payload.season_id,
            episode_id=payload.episode_id,
            target=payload.target,
            categories=payload.categories,
            include_season_row=payload.include_season_row,
            confirm_text=payload.confirm_text,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc
