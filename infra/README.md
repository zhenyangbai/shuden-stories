# Infrastructure & Cloud Architecture (`infra/`)

Google Cloud foundation powering the **終電 Shuden Stories** Agent Factory, designed to keep the core `pipeline/` decoupled while providing serverless media compute, structured narrative/QA telemetry, and automated security scanning.

## Cloud Topology (`shuden-stories`)

| Layer | Resource | Purpose |
|---|---|---|
| **Media Lake** | Cloud Storage (`gs://shuden-stories-media`, `asia-southeast1`) | Stores 16:9 season key art, character portraits, opening/switch refs, candidate takes, Lyria scores, `video_eval` evidence strips, and shipped `.mp4` + `.srt` finals. |
| **Narrative & Telemetry Warehouse** | BigQuery (`shuden_stories`, `asia-southeast1`) | Structured tables (`seasons`, `characters`, `episodes`, `shots`, `qa_runs`, `video_eval_runs`, `video_eval_issues`) shared across the Web UI, ADK agents, Writers' Room, and `video_eval`. |
| **Multi-Agent Runtime** | Vertex AI Agent Engine (`asia-southeast1` + `global` models) | Hosts `shuden_factory` ADK agents powered by **Gemini 4 Neon** with native GCP IAM access to BigQuery, GCS, and Cloud Run Jobs. |
| **Serverless Compute** | Cloud Run Service (`shuden-web-ui`, IAP) & Cloud Run Job (`shuden-render-worker`) | Serves the Showcase & Control Web UI and runs scale-to-zero `pipeline/` + `ffmpeg` + `video_eval` batch jobs. |
| **GitOps & Security** | GitHub → Secure Source Manager (`shuden-ssm`) + Cloud Build + CodeMender | GitHub mirrors automatically to SSM via Workload Identity Federation; Cloud Build deploys `web_ui/` and `worker/` on push and runs CodeMender SARIF vulnerability scans. |

## Files in This Directory

- `bigquery_schema.sql` — DDL for the `shuden_stories` narrative bible and evaluation telemetry tables.
- `backfill_bigquery.py` — Utility used to index existing seasons, characters, and shipped episodes into BigQuery.
