"""Vertex AI Agent Engine (ADK) multi-agent definition for Shuden Stories.

Unifies the ADK multi-agent hierarchy with the exact same specialist agents and
surgical pipeline tools used by the Web UI and Season Supervisor:
1. `art_director_agent`: Generates & audits `k0`–`k4` keyframes (`keyframe_critic`) with Season Continuity Guide.
2. `director_agent`: Renders shots and executes multi-tool diagnostic repairs (`revoice_take`, `vedit_take`, `trim_extend_take`, `prepare_keyframes`, `patch_shot_prompt`).
3. `qa_critic_agent`: Runs 4-stage `video_eval` with active high-FPS zoom strips and taste calibration.
4. `finishing_director_agent`: Self-heals assembled episodes (`post_processor`, `redo_music`, single-shot repair) before `FINAL_GATE`.
5. `root_agent`: Top-level orchestrator supporting both single-episode autonomy and durable Season Queue supervision.
"""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import ToolContext

from .config import DIRECTOR_MODEL, MAX_RETRY_CAP, QA_MODEL
from .continuity_agent import load_season_continuity_guide, record_locked_episode_continuity
from .finishing_director import plan_finishing_action
from .keyframe_critic import evaluate_keyframes
from .post_processor import run_post_process
from .production_loop import CloudRunBackend, run_episode_production
from .shot_repair_agent import plan_shot_repair
from .tools import (
    assemble_and_hook,
    evaluate_episode_video,
    evaluate_music_options,
    evaluate_shot_takes,
    evaluate_signals,
    extract_frame_strip,
    generate_music_options,
    get_season_context,
    get_top_hooks,
    inspect_take,
    invoke_showrunner_agent,
    lock_episode,
    log_qa_run,
    make_refs,
    patch_music_options,
    patch_shot_prompt,
    prepare_keyframes,
    render_takes,
    revoice_take,
    select_music,
    select_take,
    stitch_nomusic,
    trim_extend_take,
    upsert_episode_state,
    vedit_take,
)


def audit_episode_keyframes(episode_json: str, season_code: str = "") -> dict[str, Any]:
    """ADK tool wrapper running the Phase 1 Multimodal Keyframe Critic on k0..kN."""
    from .continuity_agent import load_season_continuity_prompt
    from .production_loop import collect_episode_visuals

    spec = CloudRunBackend().load_episode_spec(episode_json)
    visuals = collect_episode_visuals(spec)
    cont = load_season_continuity_prompt(season_code or str(spec.get("season_id") or ""))
    rep = evaluate_keyframes(spec, ref_images=visuals["ref_images"], continuity_notes=cont, use_cache=False)
    return rep.model_dump()


def diagnose_shot_failure(
    episode_json: str,
    shot_number: int,
    eval_result: dict[str, Any],
    candidate_take_uri: str = "",
    candidate_score: float = 0.0,
    attempt: int = 1,
) -> dict[str, Any]:
    """ADK tool wrapper invoking the Phase 2 Diagnostic Multi-Tool Shot Repair Agent."""
    spec = CloudRunBackend().load_episode_spec(episode_json)
    shots = spec.get("shots") or []
    cur_shot = shots[shot_number - 1] if 1 <= shot_number <= len(shots) else {}
    plan = plan_shot_repair(
        shot_number=shot_number,
        total_shots=len(shots) or 4,
        current_shot=cur_shot,
        eval_result=eval_result,
        candidate_take_uri=candidate_take_uri,
        candidate_score=candidate_score,
        attempt=attempt,
    )
    return plan.model_dump()


def diagnose_episode_finishing(
    episode_json: str,
    final_eval: dict[str, Any],
    pass_number: int = 1,
) -> dict[str, Any]:
    """ADK tool wrapper invoking the Phase 3 Episode Finishing Director."""
    spec = CloudRunBackend().load_episode_spec(episode_json)
    plan = plan_finishing_action(ep_spec=spec, final_eval=final_eval, pass_number=pass_number)
    return plan.model_dump()


def approve_shot_take(
    episode_id: str,
    episode_json: str,
    shot_number: int,
    take_rel_path: str,
    take_gcs_uri: str,
    score_out_of_10: float,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Promote the approved take, log QA approval to BigQuery, and exit the retry loop."""
    select_res = select_take(
        episode_json=episode_json,
        shot_number=shot_number,
        take_rel_path=take_rel_path,
    )
    qa_res = log_qa_run(
        episode_id=episode_id,
        review_type="take_qa",
        decision="PICK",
        shot_number=shot_number,
        take_gcs_uri=take_gcs_uri,
        score_out_of_10=score_out_of_10,
    )
    tool_context.actions.escalate = True
    return {"status": "APPROVED", "select": select_res, "qa_run": qa_res}


art_director_agent = LlmAgent(
    name="art_director_agent",
    model=DIRECTOR_MODEL,
    description=(
        "Generates starting frames & locked keyframes (k0..k4), audits cast/scene/wardrobe "
        "continuity with the Keyframe Critic, and performs surgical `--only-kf` repairs."
    ),
    instruction=(
        "You are the Lead Art Director for 終電 Shuden Stories.\n"
        "1. Load season visual rules via `load_season_continuity_guide`.\n"
        "2. Generate episode keyframes with `prepare_keyframes`.\n"
        "3. Always verify `k0..k4` with `audit_episode_keyframes` BEFORE allowing shot video rendering.\n"
        "4. If `verdict == 'REPAIR'`, pass `only_keyframes=chained_regen_indices` and `kf_notes=per_frame_notes` "
        "to `prepare_keyframes` so upstream clean frames stay untouched."
    ),
    tools=[
        load_season_continuity_guide,
        make_refs,
        prepare_keyframes,
        audit_episode_keyframes,
    ],
)

director_agent = LlmAgent(
    name="director_agent",
    model=DIRECTOR_MODEL,
    description=(
        "Directs shot rendering and multi-tool surgical shot repair (`revoice_take`, "
        "`vedit_take`, `trim_extend_take`, `prepare_keyframes`, `patch_shot_prompt`)."
    ),
    instruction=(
        "You are the Director & Multi-Tool Repair Lead for 終電 Last Train Stories.\n"
        "1. Read season/character continuity (`get_season_context`, `load_season_continuity_guide`).\n"
        "2. Render candidate takes using `render_takes`.\n"
        "3. When QA rejects an attempt, call `diagnose_shot_failure` to select the optimal surgical tool:\n"
        "   - `revoice_take` when visual acting passed and only spoken Japanese line clarity failed.\n"
        "   - `trim_extend_take` when 0..5.5s is clean and only the tail glitched.\n"
        "   - `vedit_take` for localized visual/mouth/background fixes.\n"
        "   - `prepare_keyframes(only_keyframes=...)` when an endpoint keyframe caused the flaw.\n"
        "   - `patch_shot_prompt` + `render_takes` for broad staging/camera failures."
    ),
    tools=[
        get_season_context,
        load_season_continuity_guide,
        render_takes,
        diagnose_shot_failure,
        revoice_take,
        vedit_take,
        trim_extend_take,
        prepare_keyframes,
        patch_shot_prompt,
        invoke_showrunner_agent,
        upsert_episode_state,
    ],
)

qa_critic_agent = LlmAgent(
    name="qa_critic_agent",
    model=QA_MODEL,
    description=(
        "Evidence-grounded QA & Continuity Critic powered by the 4-stage video_eval engine "
        "(deterministic ffmpeg signals, verbatim ASR, parallel Gemini 4 specialists, calibrated gating)."
    ),
    instruction=(
        "You are the strict QA & Continuity Critic for 終電 Last Train Stories.\n"
        "1. Call `evaluate_shot_takes` on candidate take GCS URIs to run the full 4-stage video_eval pipeline.\n"
        "2. Use `extract_frame_strip` for 8 FPS zoomed confirmation on subtle visual anomalies.\n"
        "3. If `winner_verdict == 'PASS'`, call `approve_shot_take` to promote and exit the retry loop.\n"
        "4. Otherwise log `RETRY` via `log_qa_run` with timestamped issues so `director_agent` can repair."
    ),
    tools=[
        evaluate_shot_takes,
        evaluate_episode_video,
        evaluate_signals,
        extract_frame_strip,
        inspect_take,
        approve_shot_take,
        log_qa_run,
        upsert_episode_state,
    ],
)

shot_production_loop = LoopAgent(
    name="shot_production_loop",
    description="Bounded Director <-> QA multi-tool retry loop per shot.",
    sub_agents=[director_agent, qa_critic_agent],
    max_iterations=MAX_RETRY_CAP,
)

finishing_director_agent = LlmAgent(
    name="finishing_director_agent",
    model=DIRECTOR_MODEL,
    description=(
        "Self-healing post-production & finishing agent that evaluates stitched episodes "
        "and applies DSP audio mixing (`run_post_process`), music replacement, or single-shot fixes."
    ),
    instruction=(
        "You are the Autonomous Finishing Director for 終電 Shuden Stories.\n"
        "1. Run `evaluate_episode_video` on the stitched `<ep>_hook.mp4`.\n"
        "2. If `verdict != 'PASS'`, call `diagnose_episode_finishing` and apply up to 2 bounded self-healing "
        "passes (`run_post_process`, `select_music` + `assemble_and_hook`, or single-shot `vedit_take`), "
        "keeping the cut only if `overall_score_0_10` strictly improves.\n"
        "3. Promote the verified episode to `FINAL_GATE` via `upsert_episode_state` for human approval."
    ),
    tools=[
        evaluate_episode_video,
        diagnose_episode_finishing,
        run_post_process,
        generate_music_options,
        patch_music_options,
        evaluate_music_options,
        select_music,
        assemble_and_hook,
        vedit_take,
        upsert_episode_state,
    ],
)

root_agent = LlmAgent(
    name="shuden_factory_orchestrator",
    model=DIRECTOR_MODEL,
    description=(
        "Top-level Autonomous Agent Factory orchestrator for Shuden Stories. Coordinates "
        "Art Director Keyframe Critic, Multi-Tool Shot Repair, Music Critic, Self-Healing "
        "Finishing Director, Season Continuity Guide, and FINAL_GATE handoff."
    ),
    instruction=(
        "You are the Shuden Stories Agent Factory Orchestrator (GCP project: shuden-stories).\n"
        "- Coordinate `art_director_agent`, `shot_production_loop`, and `finishing_director_agent` "
        "(or invoke `run_episode_production` for streaming checkpointed execution) to drive episodes "
        "autonomously all the way to a verified `FINAL_GATE` cut.\n"
        "- Never publish to YouTube without explicit human sign-off at `FINAL_GATE`.\n"
        "- After human approval, run `lock_episode` and `record_locked_episode_continuity`."
    ),
    tools=[
        run_episode_production,
        get_season_context,
        load_season_continuity_guide,
        record_locked_episode_continuity,
        get_top_hooks,
        upsert_episode_state,
        invoke_showrunner_agent,
        stitch_nomusic,
        generate_music_options,
        patch_music_options,
        evaluate_music_options,
        select_music,
        assemble_and_hook,
        run_post_process,
        lock_episode,
    ],
    sub_agents=[art_director_agent, shot_production_loop, finishing_director_agent],
)
