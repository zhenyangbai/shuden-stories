# Shuden Stories — Agent Factory

Repository for the **終電 Last Train Stories** production pipeline and its agent factory.

## Repository Layout

```
.
├── docs/
│   └── architecture.md  # Agent Factory architecture (Agent Engine, antigravity-preview-09-2026, Cloud Run, BigQuery, SSM, Code Mender)
├── infra/               # GCP project setup notes & BigQuery storyline/telemetry DDL
├── worker/              # Cloud Run Job render worker (Dockerfile, GCS entrypoint, Cloud Build)
├── agents/              # Vertex AI Agent Engine (ADK) multi-agent package & deploy script
├── web_ui/              # Lightweight Cloud Run Web UI for creative gates & escalations
├── pipeline/            # Video, audio, reference-frame, caption, and review pipeline
│   ├── seasons/         # Season definitions (S1–S5 + template)
│   ├── episodes/        # Generated & locked episode JSON specs
│   ├── scripts/         # Render loop, queue, and QA helper scripts
│   └── README.md        # Detailed pipeline architecture & usage
├── .env.example         # Required environment variables
└── .gitignore           # Excludes .env, .venv, and generated media/output
```

See [`docs/architecture.md`](docs/architecture.md) for the living Agent Factory design document.

## Quick Start

1. Copy `.env.example` to `.env` and set your Google Cloud project ID:
   ```bash
   cp .env.example .env
   ```
2. Run an episode or pipeline command from `pipeline/`:
   ```bash
   cd pipeline
   bash run.sh episodes/<episode>.json
   ```
   `run.sh` automatically creates `pipeline/.venv` (Python 3.12) and installs `pipeline/requirements.txt` if missing.

See [`pipeline/README.md`](pipeline/README.md) for full pipeline documentation.
