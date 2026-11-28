# Shuden Stories — Agent Factory

Repository for the **終電 Last Train Stories** production pipeline and its agent factory.

## Repository Layout

```
.
├── pipeline/          # Video, audio, reference-frame, caption, and review pipeline
│   ├── seasons/       # Season definitions (S1–S4 + template)
│   ├── episodes/      # Generated & locked episode JSON specs
│   ├── scripts/       # Render loop, queue, and QA helper scripts
│   └── README.md      # Detailed pipeline architecture & usage
├── .env.example       # Required environment variables
└── .gitignore         # Excludes .env, .venv, and generated media/output
```

*(Agent factory orchestration, agents, and workflows will live alongside `pipeline/` at the repo root.)*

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
