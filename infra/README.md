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
| **Secure Source Manager** | `shuden-ssm` (repo: `shuden-stories`, vulnerability scanning enabled) | `us-central1` |
| **Cloud Run Web UI (IAP)** | `shuden-web-ui` (`https://shuden-web-ui-w2y37n4pta-as.a.run.app`) | `asia-southeast1` |
| **Cloud Run Render Job** | `shuden-render-worker` | `asia-southeast1` |
| **Vertex AI Agent Engine** | `projects/875244194976/locations/asia-southeast1/reasoningEngines/7286146897922752512` | `asia-southeast1` |

## Secure Source Manager & Cloud Build

- **Web UI:** https://shuden-ssm-875244194976.us-central1.sourcemanager.dev/shuden-stories/shuden-stories
- **Git HTTPS:** `https://shuden-ssm-875244194976-git.us-central1.sourcemanager.dev/shuden-stories/shuden-stories.git`
- **Cloud Build GitOps triggers:** `.cloudbuild/triggers.yaml`
  - `deploy-render-worker`: runs `worker/cloudbuild.yaml` on pushes to `main` touching `pipeline/**`, `worker/**`, or `video_eval/**`.
  - `deploy-web-ui`: runs `web_ui/cloudbuild.yaml` on pushes to `main` touching `web_ui/**` or `video_eval/**`.
  - `codemender-scan-on-push` / `codemender-scan-on-pr`: runs `.cloudbuild/codemender.yaml` (Google CodeMender CLI `cm find --diff`) on pushes and pull requests to `main`, failing on `CRITICAL,HIGH` findings and uploading SARIF reports to `gs://shuden-stories-media/security/codemender/`.
- **GitHub → SSM auto-mirror:** `.github/workflows/mirror-to-ssm.yml` (configure `GCP_WORKLOAD_IDENTITY_PROVIDER` and `GCP_SSM_MIRROR_SA` in GitHub repo secrets to enable automatic mirroring on every push).

### Manual Mirror Push (from local machine)
```bash
git -c credential.helper='!f() { echo "username=oauth2"; echo "password=$(gcloud auth print-access-token)"; }; f' \
  push ssm main:main
```

## Re-applying BigQuery Schema

```bash
bq --project_id=shuden-stories --location=asia-southeast1 query --use_legacy_sql=false < infra/bigquery_schema.sql
```
