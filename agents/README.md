# Shuden Stories — Multi-Agent Orchestration (`agents/`)

The `shuden_factory` package implements the multi-agent orchestration layer for **終電 Shuden Stories** on **Vertex AI Agent Engine Runtime** using Google ADK, with **Gemini 4 Neon (`gemini-4-neon`)** as the primary model and **Antigravity (`antigravity-preview-09-2026`)** as the coding Showrunner.

## Agent Topology

- **`shuden_factory_orchestrator`** (`root_agent`, `gemini-4-neon`): Coordinates the end-to-end episode lifecycle (`DRAFT → SCRIPT_GATE → REFS → REF_GATE → SHOTS → QA_LOOP → MUSIC → MUSIC_GATE → FINALIZE → FINAL_GATE → LOCKED`), queries BigQuery continuity, dispatches the Antigravity Showrunner, and updates creative gate states for the Web UI.
- **`shot_production_loop`** (`LoopAgent`, `max_iterations=5`): Enforces a strict 5-retry cap per shot between the Director and QA Critic. If a shot cannot pass within five attempts, the episode escalates to human review (`ESCALATED`).
- **`director_agent`** (`gemini-4-neon`): Reads season/character continuity from BigQuery, triggers `shuden-render-worker` Cloud Run Jobs for reference frames and multi-take shot rendering, and incorporates QA rewrite instructions and house framing rules (`LIPS_SILENT`, `NOBODY_ELSE`, `DOORS_SHUT`).
- **`qa_critic_agent`** (`gemini-4-neon`): Invokes the 4-stage `video_eval` engine (`evaluate_shot_takes`, `evaluate_episode_video`, `evaluate_signals`) on GCS media URIs, logs structured telemetry to BigQuery, and calls `approve_shot_take` to promote winning takes and exit the loop.

## Module Layout

- `shuden_factory/agent.py` — ADK agent definitions, loop guardrails, and escalation logic.
- `shuden_factory/config.py` — Project, region, model (`gemini-4-neon`), and retry-cap configuration.
- `shuden_factory/tools/` — Tool wrappers for BigQuery continuity (`bigquery_tools.py`), Cloud Run render jobs (`cloud_run_jobs.py`), the Antigravity Showrunner (`showrunner_tool.py`), and the 4-stage evaluator (`video_eval_tools.py`).
- `deploy.py` — Deployment script for publishing the ADK package to Vertex AI Agent Engine.
