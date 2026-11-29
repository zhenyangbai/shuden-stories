# Shuden Stories — ADK Agents (Vertex AI Agent Engine Runtime)

Multi-agent package (`shuden_factory`) running on **Vertex AI Agent Engine Runtime** with Google ADK:

- **`shuden_factory_orchestrator`** (`root_agent`): Coordinates the episode lifecycle, BigQuery storyline bible, creative gate state updates, and the `antigravity-preview-09-2026` Showrunner.
- **`shot_production_loop`** (`LoopAgent`, `max_iterations=5`): Bounded Director ↔ QA retry loop enforcing the 5-retry cap before escalating to the Cloud Run Web UI.
- **`director_agent`**: Triggers `shuden-render-worker` Cloud Run Jobs (`make_refs`, `render_takes`) and applies house prompt rules (`LIPS_SILENT`, `NOBODY_ELSE`, `DOORS_SHUT`).
- **`qa_critic_agent`**: Runs `inspect_take`, logs telemetry to BigQuery `shuden_stories.qa_runs`, and calls `approve_shot_take` to promote the winning take and exit the loop.

## Local Testing (ADK Dev UI)

```bash
cd agents
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GOOGLE_CLOUD_PROJECT=shuden-stories
adk web
```

## Deploy to Vertex AI Agent Engine

```bash
cd agents
python deploy.py
```
