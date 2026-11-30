"""Deploy shuden_factory root_agent to Vertex AI Agent Engine Runtime."""
from __future__ import annotations

import os
import pathlib

import vertexai
from vertexai import agent_engines
from vertexai.preview.reasoning_engines import AdkApp

from shuden_factory import root_agent
from shuden_factory.config import FACTORY_SA, GCS_BUCKET, PROJECT_ID

# Note: Vertex AI Agent Engine deployment region (defaults to us-central1 if asia-southeast1
# is not enabled for Agent Engine in your project; override via AGENT_ENGINE_REGION).
AGENT_ENGINE_REGION = os.environ.get("AGENT_ENGINE_REGION", "asia-southeast1")
STAGING_BUCKET = os.environ.get("STAGING_BUCKET", f"gs://{GCS_BUCKET}")
REQ_FILE = pathlib.Path(__file__).resolve().parent / "requirements.txt"


def main() -> None:
    vertexai.init(
        project=PROJECT_ID,
        location=AGENT_ENGINE_REGION,
        staging_bucket=STAGING_BUCKET,
    )
    app = AdkApp(agent=root_agent, enable_tracing=True)
    requirements = [
        line.strip()
        for line in REQ_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    env_vars = {
        "GCS_BUCKET": GCS_BUCKET,
        "GCP_REGION": "asia-southeast1",
        "VERTEX_MODEL_LOCATION": "global",
        "BQ_DATASET": "shuden_stories",
        "RENDER_JOB_NAME": "shuden-render-worker",
        "MAX_RETRY_CAP": "5",
    }
    existing = os.environ.get("AGENT_ENGINE_RESOURCE", "").strip()
    if existing:
        remote_agent = agent_engines.update(
            resource_name=existing,
            agent_engine=app,
            display_name="shuden-stories-factory",
            description="Shuden Stories Agent Factory (ADK Orchestrator + Director/QA LoopAgent)",
            requirements=requirements,
            extra_packages=["shuden_factory"],
            service_account=FACTORY_SA,
            env_vars=env_vars,
        )
    else:
        remote_agent = agent_engines.create(
            app,
            display_name="shuden-stories-factory",
            description="Shuden Stories Agent Factory (ADK Orchestrator + Director/QA LoopAgent)",
            requirements=requirements,
            extra_packages=["shuden_factory"],
            service_account=FACTORY_SA,
            env_vars=env_vars,
        )
    print("Deployed Vertex AI Agent Engine resource:", remote_agent.resource_name)


if __name__ == "__main__":
    main()
