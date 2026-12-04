"""Vertex AI Agent Engine (ADK) multi-agent definition for Shuden Stories."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import ToolContext

from .config import DIRECTOR_MODEL, MAX_RETRY_CAP, QA_MODEL
from .production_loop import run_episode_production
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
    render_takes,
    select_music,
    select_take,
    stitch_nomusic,
    upsert_episode_state,
)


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
    # Signal the enclosing LoopAgent (max_iterations=5) that this shot passed QA.
    tool_context.actions.escalate = True
    return {"status": "APPROVED", "select": select_res, "qa_run": qa_res}


director_agent = LlmAgent(
    name="director_agent",
    model=DIRECTOR_MODEL,
    description=(
        "Directs casting, opening/switch reference frames, and shot rendering on "
        "Cloud Run Jobs; rewrites shot prompts when QA rejects takes."
    ),
    instruction=(
        "You are the Director & Casting Lead for 終電 Last Train Stories.\n"
        "1. Read season/character continuity from BigQuery (`get_season_context`).\n"
        "2. Generate reference frames with `make_refs` if not already present.\n"
        "3. Render shots sequentially (1..4) using `render_takes(episode_json, shot_number, takes=3)`.\n"
        "4. If QA rejected the previous attempt, incorporate the exact house rules "
        "(FIXED_CAMERA, NOBODY_ELSE, DOORS_SHUT) and apply a fast in-loop prompt fix via "
        "`patch_shot_prompt` before re-rendering.\n"
        "5. Never modify files inside pipeline/ directly."
    ),
    tools=[
        get_season_context,
        make_refs,
        render_takes,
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
        "1. Prefer `evaluate_shot_takes` on candidate take GCS URIs to run the full 4-stage "
        "video_eval pipeline (ffmpeg/ffprobe signals, 4 FPS mouth strip, gemini-3.5-transcribe ASR, "
        "parallel visual/audio/rubric specialists, and calibrated gemini-decision-1 gating).\n"
        "2. For assembled episodes at FINAL_GATE, call `evaluate_episode_video` to include blind "
        "multi-persona viewer engagement scoring alongside technical/script QA.\n"
        "3. Use `extract_frame_strip` or legacy `inspect_take` if you need targeted visual confirmation.\n"
        "4. If `winner_verdict == 'PASS'` and `winner_video_uri` is returned, call `approve_shot_take` "
        "to promote it, log the run to BigQuery, and exit the retry loop.\n"
        "5. If `winner_verdict == 'ESCALATE'` or the retry cap (5) is hit, set episode state to `ESCALATED` "
        "via `upsert_episode_state` for human review in the Web UI.\n"
        "6. Otherwise call `log_qa_run(decision='RETRY', ...)` passing the concrete `top_rewrite_instructions` "
        "back to the Director."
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
    description=(
        "Bounded Director <-> QA retry loop enforcing the 5-retry cap per shot "
        "before escalating to the Cloud Run Web UI."
    ),
    sub_agents=[director_agent, qa_critic_agent],
    max_iterations=MAX_RETRY_CAP,
)

root_agent = LlmAgent(
    name="shuden_factory_orchestrator",
    model=DIRECTOR_MODEL,
    description=(
        "Top-level orchestrator for the Shuden Stories Agent Factory. Autonomously "
        "produces shots 1..4 with bounded QA retries, evaluates and selects the best "
        "Lyria score, stitches the final Short with captions & hook, and pauses at "
        "FINAL_GATE for human approval."
    ),
    instruction=(
        "You are the Shuden Stories Agent Factory Orchestrator (GCP project: shuden-stories).\n"
        "Run episodes autonomously end-to-end until FINAL_GATE:\n"
        "- Prefer `run_episode_production(episode_json, ...)` to execute the full autonomous "
        "loop: sequential shots 1..4 (render -> 4-stage video_eval -> Director prompt rewrite "
        "retries up to 5x -> promote) -> stitch_nomusic -> Lyria music_options -> Gemini 4 Neon "
        "Music Critic selection -> assemble_and_hook -> full-episode video_eval -> FINAL_GATE.\n"
        "- Do NOT pause for manual per-shot approval or manual MUSIC_GATE selection.\n"
        "- Pause at FINAL_GATE so the human reviews the finished stitched 30s Short with music "
        "in the Web UI.\n"
        "- Once the human approves at FINAL_GATE, run `lock_episode`."
    ),
    tools=[
        run_episode_production,
        get_season_context,
        get_top_hooks,
        upsert_episode_state,
        invoke_showrunner_agent,
        stitch_nomusic,
        generate_music_options,
        patch_music_options,
        evaluate_music_options,
        select_music,
        assemble_and_hook,
        lock_episode,
    ],
    sub_agents=[shot_production_loop],
)
