# Shuden Stories — Cloud Run Web UI

Lightweight FastAPI + zero-dependency HTML/CSS/JS approval surface for human creative gates (`SCRIPT_GATE`, `REF_GATE`, `MUSIC_GATE`, `FINAL_GATE`) and 5-retry `ESCALATED` reviews.

- Reads/writes episode state & QA history in BigQuery (`shuden-stories.shuden_stories`).
- Generates short-lived v4 signed URLs for GCS media previews (`opening.png`, `music_options/*.mp3`, `qa/*_lipcheck.jpg`, `<ep>_hook.mp4`).
- Deploys to Cloud Run (`shuden-web-ui`, `asia-southeast1`) with `--no-allow-unauthenticated` (IAM/IAP protected).

## Run Locally

```bash
cd web_ui
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GOOGLE_CLOUD_PROJECT=shuden-stories
uvicorn app:app --reload --port 8080
```

## Deploy via Cloud Build

```bash
gcloud builds submit --project=shuden-stories --config=web_ui/cloudbuild.yaml .
```
