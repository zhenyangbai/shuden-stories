"""Unit tests for the autonomous 4-shot + music -> FINAL_GATE production loop."""
from __future__ import annotations

import pathlib
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
AGENTS_DIR = REPO_ROOT / "agents"
for p in (str(REPO_ROOT), str(AGENTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from shuden_factory.director_rewriter import ShotRewritePatch  # noqa: E402
from shuden_factory.production_loop import (  # noqa: E402
    ProductionConfig,
    stream_episode_production,
)


class FakeBackend:
    """In-memory mock backend recording every render, patch, stitch, and music call."""

    def __init__(self, num_shots: int = 4) -> None:
        self.spec: dict[str, Any] = {
            "title": "Ep 1: Test Crossing",
            "shots": [{"prompt": f"Original prompt shot {i}", "audio": "ambience"} for i in range(1, num_shots + 1)],
        }
        self.calls: list[tuple[str, Any]] = []
        self.render_counts: dict[int, int] = {}
        self.music_rounds = 0

    def load_episode_spec(self, episode_json: str) -> dict[str, Any]:
        return self.spec

    def render_takes(self, episode_json: str, shot_number: int, takes: int) -> list[str]:
        self.render_counts[shot_number] = self.render_counts.get(shot_number, 0) + 1
        attempt = self.render_counts[shot_number]
        self.calls.append(("render_takes", (shot_number, attempt, takes)))
        return [
            f"gs://shuden-stories-media/output/ep1/takes/shot{shot_number:02d}_a{attempt}_take{k}.mp4"
            for k in range(1, takes + 1)
        ]

    def select_take(self, episode_json: str, shot_number: int, winning_uri: str) -> str:
        self.calls.append(("select_take", (shot_number, winning_uri)))
        return f"gs://shuden-stories-media/output/ep1/shot{shot_number:02d}.mp4"

    def patch_shot_prompt(
        self,
        episode_json: str,
        shot_number: int,
        revised_prompt: str,
        revised_audio: str = "",
        mute: bool | None = None,
        rules_applied: list[str] | None = None,
    ) -> dict[str, Any]:
        self.calls.append(("patch_shot_prompt", (shot_number, revised_prompt)))
        self.spec["shots"][shot_number - 1]["prompt"] = revised_prompt
        return {"status": "PATCHED"}

    def stitch_nomusic(self, episode_json: str) -> str:
        self.calls.append(("stitch_nomusic", episode_json))
        return "gs://shuden-stories-media/output/ep1/ep1_nomusic.mp4"

    def generate_music_options(self, episode_json: str) -> list[str]:
        self.music_rounds += 1
        self.calls.append(("generate_music_options", self.music_rounds))
        return [
            "gs://shuden-stories-media/output/ep1/music_options/preview_B_lofi.mp4",
            "gs://shuden-stories-media/output/ep1/music_options/preview_D_cinematic.mp4",
        ]

    def patch_music_options(self, episode_json: str, music_options: dict[str, str]) -> dict[str, Any]:
        self.calls.append(("patch_music_options", list(music_options.keys())))
        self.spec["music_options"] = music_options
        return {"status": "PATCHED"}

    def select_music(self, episode_json: str, option_key: str, music_volume: float | None = None) -> str:
        self.calls.append(("select_music", (option_key, music_volume)))
        return "gs://shuden-stories-media/output/ep1/ep1_music.mp3"

    def assemble_and_hook(self, episode_json: str, viewer_runs: int = 3) -> str:
        self.calls.append(("assemble_and_hook", viewer_runs))
        return "gs://shuden-stories-media/output/ep1/ep1_hook.mp4"


def _collect_result(gen) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    events = list(gen)
    results = [e for e in events if e.get("type") == "result"]
    assert len(results) == 1
    return events, results[0]


def test_happy_path_4_shots_plus_music_to_final_gate() -> None:
    be = FakeBackend(num_shots=4)
    states: list[str] = []

    def eval_takes(episode_json, shot_number, take_gcs_uris, **kwargs):
        return {
            "winner_verdict": "PASS",
            "winner_video_uri": take_gcs_uris[1],
            "ranking": [{"video_uri": take_gcs_uris[1], "overall_score_0_10": 8.8}],
        }

    def eval_music(episode_json, preview_gcs_uris, **kwargs):
        return {
            "verdict": "PASS",
            "winner_option_key": "D_cinematic",
            "recommended_volume": 0.28,
            "overall_score_0_10": 8.9,
            "rationale": "Warm solo piano fits the midnight platform mood cleanly.",
        }

    def eval_episode(episode_json, video_gcs_uri, **kwargs):
        return {"verdict": "PASS", "overall_score_0_10": 8.7}

    def upsert_state(**kwargs):
        states.append(kwargs["state"])
        return kwargs

    _, result = _collect_result(
        stream_episode_production(
            "episodes/ep1.json",
            config=ProductionConfig(takes_per_attempt=3, max_retries_per_shot=5, persist_gcp=True),
            backend=be,
            eval_takes_fn=eval_takes,
            eval_music_fn=eval_music,
            eval_episode_fn=eval_episode,
            upsert_state_fn=upsert_state,
            log_qa_fn=lambda **kw: kw,
        )
    )

    assert result["status"] == "FINAL_GATE"
    assert len(result["shots"]) == 4
    assert all(s["attempts"] == 1 and s["verdict"] == "PASS" for s in result["shots"])
    assert result["flagged_shots"] == []
    assert result["music"]["winner_option_key"] == "D_cinematic"
    assert result["final_uri"].endswith("_hook.mp4")
    assert states == ["SHOTS", "FINAL_GATE"]


def test_shot_retry_with_director_rewrite_then_pass() -> None:
    be = FakeBackend(num_shots=4)

    def eval_takes(episode_json, shot_number, take_gcs_uris, **kwargs):
        if shot_number == 2 and be.render_counts[2] == 1:
            return {
                "winner_verdict": "RETRY",
                "winner_video_uri": take_gcs_uris[0],
                "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 5.5}],
                "top_rewrite_instructions": ["Keep lips firmly closed in silent shot."],
                "top_issues": [{"severity": "high", "title": "Mouth opened"}],
            }
        return {
            "winner_verdict": "PASS",
            "winner_video_uri": take_gcs_uris[0],
            "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 8.6}],
        }

    def rewrite_shot(**kwargs):
        return ShotRewritePatch(
            revised_prompt=f"REVISED shot {kwargs['shot_number']} with LIPS_SILENT",
            rules_applied=["LIPS_SILENT"],
            change_summary="Added LIPS_SILENT guardrail.",
        )

    events, result = _collect_result(
        stream_episode_production(
            "episodes/ep1.json",
            config=ProductionConfig(persist_gcp=False),
            backend=be,
            eval_takes_fn=eval_takes,
            rewrite_shot_fn=rewrite_shot,
            eval_music_fn=lambda **kw: {"verdict": "PASS", "winner_option_key": "B_lofi", "recommended_volume": 0.26, "overall_score_0_10": 8.4},
            eval_episode_fn=lambda **kw: {"verdict": "PASS", "overall_score_0_10": 8.5},
        )
    )

    assert result["status"] == "FINAL_GATE"
    assert result["shots"][1]["attempts"] == 2
    assert result["shots"][1]["verdict"] == "PASS"
    assert "Added LIPS_SILENT guardrail." in result["shots"][1]["rewrites"]
    assert "REVISED shot 2" in be.spec["shots"][1]["prompt"]

    shot2_events = [e for e in events if e.get("type") == "production_event" and e.get("shot_number") == 2]
    assert [e.get("substep") for e in shot2_events] == ["render", "eval", "rewrite", "rewrite", "render", "eval", "done"]
    assert shot2_events[-1].get("take_uris") and shot2_events[-1].get("promoted_uri")


def test_retry_cap_best_take_fallback_and_hard_stop() -> None:
    # 1) Best-take fallback (default): reaches FINAL_GATE with shot 3 flagged
    be1 = FakeBackend(num_shots=4)

    def eval_takes_fail_s3(episode_json, shot_number, take_gcs_uris, **kwargs):
        if shot_number == 3:
            score = 6.0 + 0.3 * be1.render_counts[3]
            return {
                "winner_verdict": "RETRY",
                "winner_video_uri": take_gcs_uris[0],
                "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": score}],
            }
        return {
            "winner_verdict": "PASS",
            "winner_video_uri": take_gcs_uris[0],
            "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 8.5}],
        }

    _, res1 = _collect_result(
        stream_episode_production(
            "episodes/ep1.json",
            config=ProductionConfig(max_retries_per_shot=2, escalation_policy="best_take", persist_gcp=False),
            backend=be1,
            eval_takes_fn=eval_takes_fail_s3,
            rewrite_shot_fn=lambda **kw: ShotRewritePatch(revised_prompt="patched", change_summary="patched"),
            eval_music_fn=lambda **kw: {"verdict": "PASS", "winner_option_key": "D_cinematic", "recommended_volume": 0.28, "overall_score_0_10": 8.2},
            eval_episode_fn=lambda **kw: {"verdict": "PASS", "overall_score_0_10": 7.9},
        )
    )
    assert res1["status"] == "FINAL_GATE"
    assert res1["flagged_shots"] == [3]
    assert res1["shots"][2]["flagged_warning"] is True

    # 2) Hard-stop policy: stops early with ESCALATED
    be2 = FakeBackend(num_shots=4)
    _, res2 = _collect_result(
        stream_episode_production(
            "episodes/ep1.json",
            config=ProductionConfig(max_retries_per_shot=2, escalation_policy="hard_stop", persist_gcp=False),
            backend=be2,
            eval_takes_fn=lambda episode_json, shot_number, take_gcs_uris, **kw: {
                "winner_verdict": "RETRY" if shot_number == 2 else "PASS",
                "winner_video_uri": take_gcs_uris[0],
                "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 5.0 if shot_number == 2 else 8.5}],
            },
            rewrite_shot_fn=lambda **kw: ShotRewritePatch(revised_prompt="patched", change_summary="patched"),
        )
    )
    assert res2["status"] == "ESCALATED"
    assert res2["escalated_shot"] == 2


def test_music_retry_and_targeted_redos() -> None:
    # Music round 1 RETRY -> refined Lyria prompt -> round 2 PASS
    be = FakeBackend(num_shots=4)
    music_eval_calls = 0

    def eval_music_retry(**kwargs):
        nonlocal music_eval_calls
        music_eval_calls += 1
        if music_eval_calls == 1:
            return {
                "verdict": "RETRY",
                "winner_option_key": "B_lofi",
                "recommended_volume": 0.25,
                "overall_score_0_10": 6.1,
                "refined_lyria_prompt": "Sparse felt piano and gentle train ambience, 64 BPM, warm melancholic.",
            }
        return {
            "verdict": "PASS",
            "winner_option_key": "R2_refined",
            "recommended_volume": 0.26,
            "overall_score_0_10": 8.8,
            "rationale": "Refined felt piano fits perfectly.",
        }

    _, res = _collect_result(
        stream_episode_production(
            "episodes/ep1.json",
            skip_shots=True,
            human_note="Softer piano score",
            config=ProductionConfig(max_music_rounds=2, persist_gcp=False),
            backend=be,
            eval_music_fn=eval_music_retry,
            eval_episode_fn=lambda **kw: {"verdict": "PASS", "overall_score_0_10": 8.8},
        )
    )
    assert res["status"] == "FINAL_GATE"
    assert res["shots"] == []
    assert music_eval_calls == 2
    assert res["music"]["winner_option_key"] == "R2_refined"
    assert any(c[0] == "patch_music_options" for c in be.calls)


def test_parallel_shot_redos_defer_stitch_to_last_worker() -> None:
    import threading
    import time

    be = FakeBackend(num_shots=4)
    shot1_done_rendering = threading.Event()
    allow_shot4_finish = threading.Event()

    orig_render = be.render_takes

    def controlled_render(episode_json: str, shot_number: int, takes: int):
        uris = orig_render(episode_json, shot_number, takes)
        if shot_number == 1:
            shot1_done_rendering.set()
        elif shot_number == 4:
            # Hold Shot 4 until Shot 1 has finished and deferred its stitch
            allow_shot4_finish.wait(timeout=3.0)
        return uris

    be.render_takes = controlled_render  # type: ignore[method-assign]

    results: dict[int, dict] = {}

    def run_redo(sn: int) -> None:
        evs = list(
            stream_episode_production(
                "episodes/lasttrain_s6e02_lemontea.json",
                episode_id="s6e02",
                target_shots=[sn],
                skip_music=True,
                human_note=f"Note for shot {sn}",
                config=ProductionConfig(persist_gcp=False),
                backend=be,
                eval_takes_fn=lambda episode_json, shot_number, take_gcs_uris, **kw: {
                    "winner_verdict": "PASS",
                    "winner_video_uri": take_gcs_uris[0],
                    "ranking": [{"video_uri": take_gcs_uris[0], "overall_score_0_10": 8.0 + 0.1 * shot_number}],
                },
                rewrite_shot_fn=lambda **kw: ShotRewritePatch(revised_prompt=f"patched {kw['shot_number']}", change_summary="ok"),
                eval_episode_fn=lambda **kw: {"verdict": "PASS", "overall_score_0_10": 8.6},
            )
        )
        results[sn] = next(e for e in reversed(evs) if e.get("type") in ("result", "redo_shot_done"))
        if sn == 1:
            allow_shot4_finish.set()

    t1 = threading.Thread(target=run_redo, args=(1,))
    t4 = threading.Thread(target=run_redo, args=(4,))
    t4.start()
    time.sleep(0.05)
    t1.start()
    t1.join(timeout=5.0)
    t4.join(timeout=5.0)

    # Shot 1 finished first and deferred stitching; Shot 4 ran stitch ONCE and returned merged summaries [1, 4]
    assert results[1]["status"] == "SHOT_PROMOTED"
    assert results[4]["status"] == "FINAL_GATE"
    assert [s["shot_number"] for s in results[4]["shots"]] == [1, 4]
    assert sum(1 for c in be.calls if c[0] == "stitch_nomusic") == 1
    assert sum(1 for c in be.calls if c[0] == "assemble_and_hook") == 1


def test_manual_take_override_promotes_without_rerendering() -> None:
    be = FakeBackend(num_shots=4)
    eval_ep_called = 0

    def count_eval_ep(**kw):
        nonlocal eval_ep_called
        eval_ep_called += 1
        return {"verdict": "PASS", "overall_score_0_10": 8.0}

    _, res = _collect_result(
        stream_episode_production(
            "episodes/lasttrain_s6e02_lemontea.json",
            episode_id="s6e02",
            target_shots=[4],
            skip_music=True,
            override_take_uri="gs://shuden-stories-media/output/lasttrain_s6e02_lemontea/takes/shot04_take12.mp4",
            override_take_score=6.85,
            config=ProductionConfig(persist_gcp=False),
            backend=be,
            eval_episode_fn=count_eval_ep,
        )
    )
    assert res["status"] == "FINAL_GATE"
    assert res["shots"][0]["shot_number"] == 4
    assert res["shots"][0]["verdict"] == "PASS (MANUAL)"
    assert res["shots"][0]["score_0_10"] == 6.85
    assert res["shots"][0]["flagged_warning"] is False
    # Zero new video renders and zero full-episode eval delay — only select_take + stitch_nomusic + assemble_and_hook
    assert not any(c[0] == "render_takes" for c in be.calls)
    assert any(c[0] == "select_take" and c[1][0] == 4 for c in be.calls)
    assert any(c[0] == "stitch_nomusic" for c in be.calls)
    assert any(c[0] == "assemble_and_hook" for c in be.calls)
    assert eval_ep_called == 0


def test_multi_try_attempt_takes_history_accumulates_across_retries() -> None:
    be = FakeBackend(num_shots=1)
    take_counter = 0

    def numbered_render(episode_json: str, shot_number: int, takes: int, isolated_shot: bool = False):
        nonlocal take_counter
        out = []
        for _ in range(takes):
            take_counter += 1
            out.append(f"gs://shuden-stories-media/output/ep1/takes/shot{shot_number:02d}_take{take_counter}.mp4")
        return out

    be.render_takes = numbered_render  # type: ignore[method-assign]

    scores_by_call = [
        (6.4, 6.2),  # Try 1
        (6.9, 6.7),  # Try 2 (best across all tries!)
        (6.5, 6.3),  # Try 3
    ]
    eval_idx = 0

    def eval_fn(episode_json: str, shot_number: int, take_gcs_uris: list[str], **kw):
        nonlocal eval_idx
        s0, s1 = scores_by_call[eval_idx]
        eval_idx += 1
        return {
            "winner_verdict": "RETRY",
            "winner_video_uri": take_gcs_uris[0],
            "rationale": f"Try {eval_idx} rationale",
            "ranking": [
                {"video_uri": take_gcs_uris[0], "overall_score_0_10": s0, "verdict": "RETRY"},
                {"video_uri": take_gcs_uris[1], "overall_score_0_10": s1, "verdict": "RETRY"},
            ],
        }

    evs, res = _collect_result(
        stream_episode_production(
            "episodes/ep1.json",
            skip_music=True,
            config=ProductionConfig(takes_per_attempt=2, max_retries_per_shot=3, persist_gcp=False),
            backend=be,
            eval_takes_fn=eval_fn,
            rewrite_shot_fn=lambda **kw: ShotRewritePatch(revised_prompt="rewritten", change_summary="tweaked"),
            eval_episode_fn=lambda **kw: {"verdict": "PASS", "overall_score_0_10": 7.5},
        )
    )
    assert res["status"] == "FINAL_GATE"
    warn_ev = next(e for e in evs if e.get("stage") == "shot_1" and e.get("status") == "warn")
    hist = warn_ev["attempt_takes_history"]
    # All 6 takes across Try 1, Try 2, and Try 3 are preserved with their exact try numbers & scores
    assert len(hist) == 6
    assert [h["attempt"] for h in hist] == [1, 1, 2, 2, 3, 3]
    assert [h["score_0_10"] for h in hist] == [6.4, 6.2, 6.9, 6.7, 6.5, 6.3]
    # Try 2's best take (take3, 6.9) was promoted and explicitly flagged as active_take_uri
    assert warn_ev["active_take_uri"].endswith("shot01_take3.mp4")
