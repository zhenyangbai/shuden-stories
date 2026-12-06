"""Tests for the Shuden Stories adapter translating real episode JSONs into EvalRequests."""
from __future__ import annotations

import pathlib

from video_eval.adapters.shuden import (
    SHUDEN_DEFAULT_MOUTH_ROIS,
    build_episode_eval_request,
    build_take_eval_request,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
EP1_JSON = REPO_ROOT / "pipeline" / "episodes" / "lasttrain_s1e01_platform.json"


def test_build_take_eval_request_silent_voiceover_shot() -> None:
    # Shot 2 of S1E01 is an INNER VOICE / voiceover shot where Saki's lips must remain closed
    req = build_take_eval_request(
        EP1_JSON,
        shot_number=2,
        take_uri="gs://shuden-stories-media/output/lasttrain_s1e01_platform/takes/shot02_take1.mp4",
    )
    assert req.mode == "take"
    assert req.source_app == "shuden_stories"
    assert req.expected_frame_count == 192
    assert req.shot_number == 2
    assert len(req.script_beats) == 1
    beat = req.script_beats[0]
    # Relaxed Shuden house rules disable strict silent_lips gating on voiceover shots
    assert beat.silent_lips is False
    assert "LIPS_SILENT" not in beat.constraints
    assert "NOBODY_ELSE" in beat.constraints
    assert beat.expected_dialogue == "この人も、乗り遅れた…？"
    assert len(req.mouth_rois) == len(SHUDEN_DEFAULT_MOUTH_ROIS)
    assert any(r.id == "shuden_nobody_else" and r.check_type == "hard_gate" for r in req.rubric)


def test_build_episode_eval_request_full_4_shots() -> None:
    req = build_episode_eval_request(
        EP1_JSON,
        video_uri="gs://shuden-stories-media/final/s1/lasttrain_s1e01_platform_hook.mp4",
        viewer_runs=3,
    )
    assert req.mode == "episode"
    assert req.expected_frame_count == 192 * 4
    assert req.expected_cut_timestamps == [8.0, 16.0, 24.0]
    assert len(req.script_beats) == 4
    # Shot 3 has spoken dialogue aloud -> silent_lips must be False
    assert req.script_beats[2].silent_lips is False
    assert req.script_beats[2].expected_dialogue == "冷えますね。"
    assert req.viewer_runs == 3
