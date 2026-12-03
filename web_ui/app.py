"""FastAPI server for the Shuden Stories Cloud Run Web UI (creative gates, Writers' Room & architecture)."""
from __future__ import annotations

import json
import mimetypes
import pathlib
import re
from typing import Any, Iterator, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from google.cloud import storage
from pydantic import BaseModel, Field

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
from services import (
    BQ_DATASET,
    GCP_REGION,
    GCS_BUCKET,
    PROJECT_ID,
    apply_gate_decision,
    get_episode_detail,
    get_eval_run_detail,
    list_episodes,
    list_eval_runs,
    list_seasons_showcase,
    submit_video_eval,
    submit_video_eval_stream,
)

STATIC_DIR = pathlib.Path(__file__).resolve().parent / "static"

app = FastAPI(title="Shuden Stories — Agent Factory Control UI", version="0.2.0")


class GateDecisionRequest(BaseModel):
    action: Literal["approve", "request_revision", "pick_music", "override_escalation"]
    note: str = Field(default="", max_length=2000)
    music_pick: str = Field(default="", max_length=500)
    music_volume: float | None = Field(default=None, ge=0.0, le=1.0)


class SeasonPitchRequest(BaseModel):
    concept: str = Field(..., min_length=3, max_length=2000)
    season_number: int = Field(default=6, ge=1, le=99)
    mood: str = Field(default="", max_length=500)
    episode_count: int = Field(default=10, ge=1, le=15)


class RefinePitchRequest(BaseModel):
    draft: dict
    instruction: str = Field(..., min_length=2, max_length=2000)


class ConceptImageRequest(BaseModel):
    kind: Literal["character", "background"]
    season_id: str = Field(..., min_length=1, max_length=32)
    item_id: str = Field(..., min_length=1, max_length=64)
    prompt: str = Field(..., min_length=5, max_length=3000)


class SavePitchRequest(BaseModel):
    pitch: dict


class VideoEvalSubmitRequest(BaseModel):
    video_gcs_uri: str = Field(..., min_length=3, max_length=2000)
    mode: Literal["take", "episode", "general"] = "general"
    title: str = Field(default="", max_length=300)
    style_notes: str = Field(default="", max_length=3000)
    rubric_yaml: str = Field(default="", max_length=12000)
    viewer_runs: int = Field(default=3, ge=0, le=5)
    reference_image_uris: list[str] = Field(default_factory=list)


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
    return FileResponse(STATIC_DIR / "index.html")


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
                    "Cache-Control": "private, max-age=3600",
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
        "Cache-Control": "private, max-age=3600",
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
def api_gate_decision(episode_id: str, payload: GateDecisionRequest) -> dict:
    try:
        return apply_gate_decision(
            episode_id=episode_id,
            action=payload.action,
            note=payload.note,
            music_pick=payload.music_pick,
            music_volume=payload.music_volume,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/ideation/season-pitch")
def api_ideation_pitch(payload: SeasonPitchRequest) -> dict:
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
def api_ideation_refine(payload: RefinePitchRequest) -> dict:
    try:
        pitch = refine_season_pitch(draft=payload.draft, instruction=payload.instruction)
        return {"pitch": pitch}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/ideation/generate-image")
def api_ideation_image(payload: ConceptImageRequest) -> dict:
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
def api_ideation_save(payload: SavePitchRequest) -> dict:
    try:
        return save_pitch_to_bigquery(pitch=payload.pitch)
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
def api_submit_eval_run(payload: VideoEvalSubmitRequest) -> dict:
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
def api_submit_eval_run_stream(payload: VideoEvalSubmitRequest) -> StreamingResponse:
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
def api_ideation_pitch_stream(payload: SeasonPitchRequest) -> StreamingResponse:
    return _sse_response(
        stream_season_pitch(
            concept=payload.concept,
            season_number=payload.season_number,
            mood=payload.mood,
            episode_count=payload.episode_count,
        )
    )


@app.post("/api/ideation/refine/stream")
def api_ideation_refine_stream(payload: RefinePitchRequest) -> StreamingResponse:
    return _sse_response(
        stream_refine_pitch(draft=payload.draft, instruction=payload.instruction)
    )


@app.post("/api/ideation/generate-image/stream")
def api_ideation_image_stream(payload: ConceptImageRequest) -> StreamingResponse:
    return _sse_response(
        stream_concept_image(
            kind=payload.kind,
            season_id=payload.season_id,
            item_id=payload.item_id,
            prompt=payload.prompt,
        )
    )


@app.post("/api/ideation/save-to-bigquery/stream")
def api_ideation_save_stream(payload: SavePitchRequest) -> StreamingResponse:
    return _sse_response(stream_save_pitch(pitch=payload.pitch))
