# Infrastructure Setup (`shuden-stories`)

GCP foundation provisioned for the Shuden Stories Agent Factory (leaving `pipeline/` completely untouched).

## Provisioned Resources

| Resource | Name / URI | Location |
|---|---|---|
| **GCP Project** | `shuden-stories` (`875244194976`) | — |
| **GCS Media Bucket** | `gs://shuden-stories-media` | `asia-southeast1` |
| **Artifact Registry** | `asia-southeast1-docker.pkg.dev/shuden-stories/shuden-factory` | `asia-southeast1` |
| **BigQuery Dataset** | `shuden-stories.shuden_stories` | `asia-southeast1` |
| **BigQuery Tables** | `seasons`, `characters`, `episodes`, `shots`, `qa_runs` | `asia-southeast1` |
| **Worker Service Account** | `shuden-worker@shuden-stories.iam.gserviceaccount.com` | Global |
| **Factory Service Account** | `shuden-factory@shuden-stories.iam.gserviceaccount.com` | Global |
| **Secure Source Manager** | `shuden-ssm` | `us-central1` |

## Re-applying BigQuery Schema

```bash
bq --project_id=shuden-stories --location=asia-southeast1 query --use_legacy_sql=false < infra/bigquery_schema.sql
```

## Notes
- **Secure Source Manager (SSM)** is provisioned in `us-central1` (`shuden-ssm`) since `asia-southeast1` is not a supported SSM region and `us-central1` maximizes compatibility with preview integrations like Code Mender.
