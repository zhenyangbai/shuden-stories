# Shuden Stories — Autonomous Multi-Agent Orchestration (`agents/`)

The `shuden_factory` package implements the unified multi-agent orchestration, diagnostic repair, continuity, queue supervision, and closed-loop memory layer for **終電 Shuden Stories** on **Vertex AI Agent Engine Runtime (ADK)** and the **Live Production Studio**, powered by **Gemini 4 Neon (`gemini-4-neon`)** and **Antigravity (`antigravity-preview-09-2026`)**.

## Unified Agent Topology

- **`shuden_factory_orchestrator`** (`root_agent`, `SequentialAgent`, `gemini-4-neon`): Coordinates end-to-end autonomous episode production (`art_director_agent` → `shot_production_loop` → `finishing_director_agent`) while holding `FINAL_GATE` strictly human-approved before YouTube publishing.
- **`art_director_agent` + `keyframe_critic.py`**: Audits `k0`–`k4` continuity keyframes against cast portraits and the Season Continuity Guide before Veo rendering, caches SHA-256 `critic_pass.json` fingerprints, and triggers surgical `--only-kf first_bad..k4` regeneration.
- **`shot_production_loop`** (`LoopAgent`, `max_iterations=5`): Pairs `director_agent` and `qa_critic_agent` with **`shot_repair_agent.py`**, routing shot defects to `revoice_take` (voice/lip-sync), `vedit_take` (cast/prop removal), `trim_extend_take` (tail cut + continuation), or `rewrite_and_rerender`.
- **`finishing_director_agent` + `finishing_director.py`**: Runs bounded episode-level self-healing passes (`max_finishing_passes = 2`: `post_process_mix`, `redo_music`, `repair_single_shot`) protected by a GCS backup/restore **monotonic score guard**.
- **`season_supervisor.py` (`SeasonQueueSupervisor`)**: Unattended overnight batch supervisor with bounded `asyncio.Semaphore` concurrency, BigQuery `production_tasks` persistence, and GCS promoted-shot checkpoint resume.
- **`continuity_agent.py` & `taste_memory.py`**: Maintain living `seasons/<sN>/continuity_guide.json` files and `taste_preferences` rules learned from human `use_take`, `post_process`, and `redo_*` notes.

## Module Layout

- `shuden_factory/agent.py` — Unified ADK multi-agent tree (`root_agent`, `art_director_agent`, `shot_production_loop`, `finishing_director_agent`).
- `shuden_factory/production_loop.py` — Streaming parallel 4-shot production engine, checkpoint resume, surgical repair routing, and monotonic finishing pass.
- `shuden_factory/keyframe_critic.py` — Multimodal `k0`–`k4` continuity critic & SHA-256 pass cache.
- `shuden_factory/shot_repair_agent.py` — Diagnostic multi-tool shot repair planner (`revoice` / `vedit` / `trim+extend` / `rewrite`).
- `shuden_factory/finishing_director.py` — Episode-level self-healing finishing planner.
- `shuden_factory/continuity_agent.py` — Living Season Continuity Guide generator & updater.
- `shuden_factory/season_supervisor.py` — Bounded-concurrency Season Queue supervisor.
- `shuden_factory/taste_memory.py` — Closed-loop human director taste memory.
- `shuden_factory/tools/` — Tool wrappers for BigQuery (`bigquery_tools.py`), Cloud Run render/repair jobs (`cloud_run_jobs.py`), Antigravity Showrunner (`showrunner_tool.py`), and 4-stage `video_eval` (`video_eval_tools.py`).
- `deploy.py` — Deployment script for publishing `shuden_factory` to Vertex AI Agent Engine.
