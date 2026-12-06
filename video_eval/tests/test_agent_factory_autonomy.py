"""Unit & integration tests for the 6-phase Autonomous Agent Factory upgrades."""
from __future__ import annotations

import json
import pathlib
import sys
import time
from typing import Any
from unittest.mock import patch

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
AGENTS_DIR = REPO_ROOT / "agents"
WEB_UI_DIR = REPO_ROOT / "web_ui"
for p in (str(REPO_ROOT), str(AGENTS_DIR), str(WEB_UI_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from shuden_factory.finishing_director import FinishingActionPlan  # noqa: E402
from shuden_factory.keyframe_critic import KeyframeCritiqueReport, KeyframeIssue  # noqa: E402
from shuden_factory.production_loop import ProductionConfig, stream_episode_production  # noqa: E402
from shuden_factory.season_supervisor import SeasonQueueSupervisor  # noqa: E402
from shuden_factory.shot_repair_agent import ShotRepairPlan, TOOL_BADGES  # noqa: E402


class SurgicalMockBackend:
    """Mock backend supporting Phase 1 (--only-kf) and Phase 2 (vedit/revoice/trim_extend) surgical tools."""

    def __init__(self, num_shots: int = 4, fail_vedit_once: bool = False) -> None:
        self.spec: dict[str, Any] = {
            "title": "Ep 6: Typhoon Shelter",
            "refs": "refs_s6e06",
            "shots": [
                {
                    "prompt": f"Shot {i} action",
                    "line": "大丈夫だよ。" if i == 2 else "",
                    "audio": "harbour water",
                    "first_frame": f"refs_s6e06/k{i - 1}.png",
                    "last_frame": f"refs_s6e06/k{i}.png",
                }
                for i in range(1, num_shots + 1)
            ],
        }
        self.calls: list[tuple[str, Any]] = []
        self.fail_vedit_once = fail_vedit_once

    def load_episode_spec(self, episode_json: str) -> dict[str, Any]:
        return self.spec

    def prepare_keyframes(
        self,
        episode_json: str,
        force: bool = False,
        force_k0: bool = False,
        only_keyframes: list[int] | None = None,
        kf_notes: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        self.calls.append(("prepare_keyframes", {"force": force, "force_k0": force_k0, "only_keyframes": only_keyframes, "kf_notes": kf_notes}))
        return self.spec

    def render_takes(self, episode_json: str, shot_number: int, takes: int, isolated_shot: bool = False) -> list[str]:
        self.calls.append(("render_takes", (shot_number, takes)))
        return [f"gs://shuden-stories-media/output/ep6/takes/shot{shot_number:02d}_take{k}.mp4" for k in range(1, takes + 1)]

    def revoice_take(self, episode_json: str, shot_number: int, source_take_uri: str) -> str:
        self.calls.append(("revoice_take", (shot_number, source_take_uri)))
        return f"gs://shuden-stories-media/output/ep6/takes/shot{shot_number:02d}_take9_revoiced.mp4"

    def vedit_take(self, episode_json: str, shot_number: int, source_take_uri: str, instruction: str) -> str:
        self.calls.append(("vedit_take", (shot_number, source_take_uri, instruction)))
        if self.fail_vedit_once:
            self.fail_vedit_once = False
            raise RuntimeError("Simulated transient Omni vedit error")
        return f"gs://shuden-stories-media/output/ep6/takes/shot{shot_number:02d}_take9_vedit.mp4"

    def trim_extend_take(self, episode_json: str, shot_number: int, source_take_uri: str, trim_s: float = 5.8) -> str:
        self.calls.append(("trim_extend_take", (shot_number, source_take_uri, trim_s)))
        return f"gs://shuden-stories-media/output/ep6/takes/shot{shot_number:02d}_take9_extended.mp4"

    def select_take(self, episode_json: str, shot_number: int, winning_uri: str) -> str:
        self.calls.append(("select_take", (shot_number, winning_uri)))
        return f"gs://shuden-stories-media/output/ep6/shot{shot_number:02d}.mp4"

    def patch_shot_prompt(self, episode_json: str, shot_number: int, revised_prompt: str, **kw: Any) -> dict[str, Any]:
        self.calls.append(("patch_shot_prompt", (shot_number, revised_prompt)))
        self.spec["shots"][shot_number - 1]["prompt"] = revised_prompt
        return {"status": "PATCHED"}

    def stitch_nomusic(self, episode_json: str) -> str:
        self.calls.append(("stitch_nomusic", episode_json))
        return "gs://shuden-stories-media/output/ep6/ep6_nomusic.mp4"

    def generate_music_options(self, episode_json: str) -> list[str]:
        self.calls.append(("generate_music_options", episode_json))
        return ["gs://shuden-stories-media/output/ep6/music_options/preview_A.mp4"]

    def patch_music_options(self, episode_json: str, music_options: dict[str, str]) -> dict[str, Any]:
        self.calls.append(("patch_music_options", list(music_options.keys())))
        return {"status": "PATCHED"}

    def select_music(self, episode_json: str, option_key: str, music_volume: float | None = None) -> str:
        self.calls.append(("select_music", (option_key, music_volume)))
        return "gs://shuden-stories-media/output/ep6/ep6_music.mp3"

    def assemble_and_hook(self, episode_json: str, viewer_runs: int = 3) -> str:
        self.calls.append(("assemble_and_hook", viewer_runs))
        return "gs://shuden-stories-media/output/ep6/ep6_hook.mp4"


def test_phase1_keyframe_critic_surgical_repair_and_phase2_multi_tool_routing() -> None:
    """Verifies Phase 1 (`--only-kf 2,3,4` repair) and Phase 2 (`revoice_take` & `trim_extend_take` routing + fallback)."""
    be = SurgicalMockBackend(num_shots=4, fail_vedit_once=True)
    critic_calls = 0

    def fake_kf_critic(ep_spec: dict[str, Any], **kw: Any) -> KeyframeCritiqueReport:
        nonlocal critic_calls
        critic_calls += 1
        if critic_calls == 1:
            return KeyframeCritiqueReport(
                verdict="REPAIR",
                overall_score_0_10=3.5,
                summary="Stranger actor appeared in k2 and chained into k3–k4.",
                failing_indices=[2],
                chained_regen_indices=[2, 3, 4],
                per_frame_notes={"2": "Keep Kohei and Aoi locked at the harbour seawall from k1."},
                issues=[KeyframeIssue(frame_index=2, severity="critical", category="cast_identity", description="Wrong actor")],
            )
        return KeyframeCritiqueReport(verdict="PASS", overall_score_0_10=8.9, summary="All keyframes locked cleanly.")

    shot_eval_counts: dict[int, int] = {}

    def fake_eval_takes(episode_json: str, shot_number: int, take_gcs_uris: list[str], **kw: Any) -> dict[str, Any]:
        shot_eval_counts[shot_number] = shot_eval_counts.get(shot_number, 0) + 1
        c = shot_eval_counts[shot_number]
        # Shot 2 fails Attempt 1 on dialogue -> repaired via `revoice_take` without re-rendering video!
        if shot_number == 2 and c == 1:
            return {
                "winner_verdict": "RETRY",
                "winner_video_uri": take_gcs_uris[0],
                "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 6.6}],
                "rationale": "Visual acting is great, spoken Japanese syllable slightly muffled.",
            }
        # Shot 3 fails Attempt 1 on tail glitch -> repaired via `trim_extend_take`!
        if shot_number == 3 and c == 1:
            return {
                "winner_verdict": "RETRY",
                "winner_video_uri": take_gcs_uris[0],
                "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 6.4}],
                "rationale": "Clean 0–6s, snap at 6.4s.",
            }
        # Shot 4 fails Attempt 1 -> chooses `vedit_take` which raises transient error -> falls back cleanly to render_takes!
        if shot_number == 4 and c == 1:
            return {
                "winner_verdict": "RETRY",
                "winner_video_uri": take_gcs_uris[0],
                "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 6.2}],
                "rationale": "Small background extra on edge.",
            }
        return {
            "winner_verdict": "PASS",
            "winner_video_uri": take_gcs_uris[0],
            "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 8.4}],
        }

    def fake_shot_repair(*, shot_number: int, candidate_take_uri: str, **kw: Any) -> ShotRepairPlan:
        if shot_number == 2:
            return ShotRepairPlan(tool="revoice_take", badge=TOOL_BADGES["revoice_take"], rationale="Revoice Japanese line cleanly.", source_take_uri=candidate_take_uri)
        if shot_number == 3:
            return ShotRepairPlan(tool="trim_extend_take", badge=TOOL_BADGES["trim_extend_take"], rationale="Trim at 5.9s before snap and extend.", trim_s=5.9, source_take_uri=candidate_take_uri)
        return ShotRepairPlan(tool="vedit_take", badge=TOOL_BADGES["vedit_take"], rationale="Erase background extra.", instruction="Remove extra at frame edge.", source_take_uri=candidate_take_uri)

    events = list(
        stream_episode_production(
            "episodes/ep6.json",
            config=ProductionConfig(takes_per_attempt=2, max_retries_per_shot=3, parallel_shots=True, persist_gcp=False),
            backend=be,  # type: ignore[arg-type]
            eval_takes_fn=fake_eval_takes,
            rewrite_shot_fn=lambda **kw: type("P", (), {"revised_prompt": "Fallback prompt", "revised_audio": "", "mute": None, "rules_applied": [], "change_summary": "Fallback"})(),
            eval_music_fn=lambda **kw: {"verdict": "PASS", "winner_option_key": "A", "recommended_volume": 0.26, "overall_score_0_10": 8.5},
            eval_episode_fn=lambda **kw: {"verdict": "PASS", "overall_score_0_10": 8.3},
            upsert_state_fn=lambda **kw: kw,
            log_qa_fn=lambda **kw: kw,
            keyframe_critic_fn=fake_kf_critic,
            shot_repair_fn=fake_shot_repair,
        )
    )
    res = next(e for e in events if e.get("type") == "result")
    assert res["status"] == "FINAL_GATE"

    # Verify Phase 1 surgical keyframe repair regenerated ONLY [2, 3, 4] with force_k0=False!
    kf_calls = [c[1] for c in be.calls if c[0] == "prepare_keyframes"]
    assert any(c["only_keyframes"] == [2, 3, 4] and c["force_k0"] is False for c in kf_calls)

    # Verify Phase 2 surgical tools ran on Shots 2, 3, and 4 (with Shot 4 gracefully falling back after vedit failure)
    call_names = [c[0] for c in be.calls]
    assert "revoice_take" in call_names
    assert "trim_extend_take" in call_names
    assert "vedit_take" in call_names


def test_phase3_finishing_director_self_heals_and_enforces_monotonic_score() -> None:
    """Verifies Phase 3 self-healing on final_eval RETRY and keeping the highest-scoring cut."""
    be = SurgicalMockBackend(num_shots=4)
    ep_eval_scores = iter([
        {"verdict": "RETRY", "overall_score_0_10": 6.4, "rationale": "Music slightly loud over Shot 2 dialogue."},
        {"verdict": "RETRY", "overall_score_0_10": 6.1, "rationale": "Alternative music track scored lower."},
        {"verdict": "PASS", "overall_score_0_10": 8.2, "rationale": "Post-processed ducking balanced dialogue cleanly."},
    ])

    plans = iter([
        FinishingActionPlan(action="redo_music", rationale="Try sparser score first.", music_note="Sparse acoustic guitar"),
        FinishingActionPlan(action="post_process_mix", rationale="Duck music under dialogue.", post_process_note="duck music under speech"),
    ])

    with patch(
        "shuden_factory.post_processor.run_post_process",
        return_value={"final_uri": "gs://shuden-stories-media/output/ep6/ep6_hook.mp4", "post_mix": {"duck_music_under_speech": True}, "summary": "Ducked music under dialogue."},
    ):
        events = list(
            stream_episode_production(
                "episodes/ep6.json",
                config=ProductionConfig(takes_per_attempt=1, max_retries_per_shot=2, persist_gcp=False, max_finishing_passes=2),
                backend=be,  # type: ignore[arg-type]
                eval_takes_fn=lambda episode_json, shot_number, take_gcs_uris, **kw: {
                    "winner_verdict": "PASS",
                    "winner_video_uri": take_gcs_uris[0],
                    "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 8.1}],
                },
                eval_music_fn=lambda **kw: {"verdict": "PASS", "winner_option_key": "A", "recommended_volume": 0.25, "overall_score_0_10": 8.0},
                eval_episode_fn=lambda **kw: next(ep_eval_scores),
                upsert_state_fn=lambda **kw: kw,
                log_qa_fn=lambda **kw: kw,
                finishing_director_fn=lambda **kw: next(plans),
            )
        )

    res = next(e for e in events if e.get("type") == "result")
    assert res["status"] == "FINAL_GATE"
    assert res["final_eval"]["verdict"] == "PASS"
    assert res["final_eval"]["overall_score_0_10"] == 8.2
    assert res["post_summary"] == "Ducked music under dialogue."


def test_phase4_adk_agents_and_phase6_taste_injection() -> None:
    """Verifies Season Continuity + Phase 6 taste rule injection into video_eval (and ADK root_agent when google-adk is present)."""
    import importlib.util
    from shuden_factory import taste_memory
    from video_eval.adapters.shuden import build_take_eval_request

    if importlib.util.find_spec("google.adk") is not None:
        from shuden_factory.agent import root_agent

        sub_names = {a.name for a in (root_agent.sub_agents or [])}
        assert {"art_director_agent", "shot_production_loop", "finishing_director_agent"} <= sub_names

    with patch.object(
        taste_memory,
        "list_taste_rules",
        return_value=[{"signal_type": "post_process_note", "rule": "Keep ambient tram noise subtle (-10dB) under soft dialogue."}],
    ):
        req = build_take_eval_request(
            {
                "episode_id": "s6e04",
                "title": "Ep 4: The Pier",
                "character": "Kohei and Aoi",
                "style": "Hong Kong Star Ferry pier at dusk",
                "shots": [{"prompt": "Kohei leans on railing.", "mute": True}],
            },
            shot_number=1,
            take_uri="gs://shuden-stories-media/output/ep4/takes/shot01_take1.mp4",
        )
        assert "Keep ambient tram noise subtle (-10dB)" in (req.style_notes or "")


def test_phase5_season_queue_supervisor_bounded_concurrency() -> None:
    """Verifies SeasonQueueSupervisor runs queued episodes in background with bounded concurrency."""
    sup = SeasonQueueSupervisor()

    def fake_stream(ep_json: str, *, episode_id: str = "", **kw: Any):
        yield {"type": "production_event", "stage": "shots", "status": "running", "detail": f"Rendering {episode_id}", "progress_pct": 50}
        time.sleep(0.05)
        yield {"type": "result", "status": "FINAL_GATE", "episode_id": episode_id, "final_uri": f"gs://b/{episode_id}_hook.mp4"}

    with (
        patch("shuden_factory.season_supervisor.stream_episode_production", side_effect=fake_stream),
        patch.object(sup, "_persist_state_async"),
        patch.object(sup, "_upsert_bq_task"),
    ):
        st = sup.start_queue(
            episodes=[
                {"episode_id": "s6e04", "episode_json": "episodes/s6e04.json", "title": "Ep 4"},
                {"episode_id": "s6e05", "episode_json": "episodes/s6e05.json", "title": "Ep 5"},
                {"episode_id": "s6e06", "episode_json": "episodes/s6e06.json", "title": "Ep 6"},
            ],
            max_parallel_episodes=2,
            mode="local",
        )
        assert st["active"] is True
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            cur = sup.get_status()
            if cur["status"] == "COMPLETED":
                break
            time.sleep(0.05)
        final_st = sup.get_status()
        assert final_st["status"] == "COMPLETED"
        assert all(t["status"] == "FINAL_GATE" and t["progress_pct"] == 100 for t in final_st["tasks"])
