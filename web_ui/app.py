"""FastAPI server for the Shuden Stories Cloud Run Web UI (creative gates, Writers' Room & architecture)."""
from __future__ import annotations

import pathlib
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ideation import (
    generate_concept_image,
    generate_season_pitch,
    refine_season_pitch,
    save_pitch_to_bigquery,
)
from services import (
    BQ_DATASET,
    GCP_REGION,
    GCS_BUCKET,
    PROJECT_ID,
    apply_gate_decision,
    get_episode_detail,
    list_episodes,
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
