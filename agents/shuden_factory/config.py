"""Runtime configuration for the Shuden Stories Agent Factory."""
import os
import pathlib

PIPELINE_DIR = pathlib.Path(__file__).resolve().parents[2] / "pipeline"

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "shuden-stories")
GCP_REGION = os.environ.get("GCP_REGION", "asia-southeast1")
GCS_BUCKET = os.environ.get("GCS_BUCKET", "shuden-stories-media")
BQ_DATASET = os.environ.get("BQ_DATASET", "shuden_stories")
RENDER_JOB_NAME = os.environ.get("RENDER_JOB_NAME", "shuden-render-worker")
WORKER_SA = os.environ.get(
    "WORKER_SERVICE_ACCOUNT",
    f"shuden-worker@{PROJECT_ID}.iam.gserviceaccount.com",
)
FACTORY_SA = os.environ.get(
    "FACTORY_SERVICE_ACCOUNT",
    f"shuden-factory@{PROJECT_ID}.iam.gserviceaccount.com",
)

# Bounded retry guardrail for Director <-> QA loop
MAX_RETRY_CAP = int(os.environ.get("MAX_RETRY_CAP", "5"))

# Route Vertex AI Gemini LLM calls to the global endpoint (while BQ/GCS/Cloud Run stay in asia-southeast1)
os.environ["GOOGLE_CLOUD_LOCATION"] = os.environ.get("VERTEX_MODEL_LOCATION", "global")

# Models / managed agents
DIRECTOR_MODEL = os.environ.get("DIRECTOR_MODEL", "gemini-4-neon")
QA_MODEL = os.environ.get("QA_MODEL", "gemini-4-neon")
SHOWRUNNER_AGENT = os.environ.get("SHOWRUNNER_AGENT", "antigravity-preview-09-2026")
GITHUB_REPO_URL = os.environ.get(
    "GITHUB_REPO_URL", "https://github.com/zhenyangbai/shuden-stories"
)
