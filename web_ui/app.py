"""FastAPI server for the Shuden Stories Cloud Run Web UI (creative gates & escalations)."""
from __future__ import annotations

import pathlib
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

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

app = FastAPI(title="Shuden Stories — Agent Factory Control UI", version="0.1.0")


class GateDecisionRequest(BaseModel):
    action: Literal["approve", "request_revision", "pick_music", "override_escalation"]
    note: str = Field(default="", max_length=2000)
    music_pick: str = Field(default="", max_length=500)
    music_volume: float | None = Field(default=None, ge=0.0, le=1.0)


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
