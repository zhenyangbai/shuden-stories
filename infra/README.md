# Infrastructure & Cloud Architecture (`infra/`)

Google Cloud foundation powering the **終電 Shuden Stories** Autonomous Agent Factory, combining scale-to-zero media compute, durable GCS checkpointing, a 10-table BigQuery narrative/telemetry/memory warehouse, and automated security scanning.

## Cloud Topology (`shuden-stories`)

| Layer | Resource | Purpose |
|---|---|---|
| **Media & Checkpoint Lake** | Cloud Storage (`gs://shuden-stories-media`, `asia-southeast1`) | Stores 16:9 season key art, cast portraits, versioned `k0`–`k4` keyframe sets (`critic_pass.json`), candidate/repaired takes, Lyria scores, `video_eval` strips, durable run checkpoints (`production_runs/`), `seasons/*/continuity_bible.json`, `memory/youtube_insights.json`, and shipped Shorts + 9:16 Reel covers. |
| **Narrative, Queue & Memory Warehouse** | BigQuery (`shuden_stories`, `asia-southeast1` · **10 tables**) | Core bible & QA (`seasons`, `characters`, `episodes`, `shots`, `qa_runs`, `video_eval_runs`, `video_eval_issues`) plus autonomous queue & closed-loop memory (`production_tasks`, `taste_preferences`, `youtube_analytics`). |
| **Multi-Agent Runtime** | Vertex AI Agent Engine (`asia-southeast1` + `global` models) | Hosts unified `shuden_factory` ADK agents (`art_director_agent`, `shot_production_loop`, `finishing_director_agent`) on **Gemini 4 Neon** with native GCP IAM access to BigQuery, GCS, and Cloud Run Jobs. |
| **Serverless Compute** | Cloud Run Service (`shuden-web-ui`, IAP) & Cloud Run Job (`shuden-render-worker`) | Serves the Showcase, Live Studio, and Autonomous Season Queue UI, and runs scale-to-zero `pipeline/` + surgical repair (`revoice`, `vedit`, `trim_extend`, `post_process`) + `video_eval` batch jobs. |
| **GitOps & Security** | GitHub → Secure Source Manager (`shuden-ssm`) + Cloud Build + CodeMender | GitHub mirrors automatically to SSM via Workload Identity Federation; Cloud Build deploys `web_ui/` and `worker/` on push and runs CodeMender SARIF vulnerability scans. |

## Files in This Directory

- `bigquery_schema.sql` — DDL for all 10 `shuden_stories` narrative, evaluation, queue, taste, and YouTube analytics tables.
- `backfill_bigquery.py` — Utility used to index existing seasons, characters, and shipped episodes into BigQuery.
