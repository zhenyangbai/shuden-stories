"""Tool that invokes the managed antigravity-preview-09-2026 Showrunner agent."""
from __future__ import annotations

import os
from typing import Any

from google import genai

from ..config import GITHUB_REPO_URL, SHOWRUNNER_AGENT


def invoke_showrunner_agent(
    task_prompt: str,
    previous_interaction_id: str = "",
    environment_id: str = "",
    background: bool = True,
) -> dict[str, Any]:
    """Run the Showrunner / Writer coding agent on antigravity-preview-09-2026.

    Mounts github.com/zhenyangbai/shuden-stories into a remote sandbox so the
    agent can read pipeline/series.py and prior seasons, write seasons/s5_*.py,
    generate episodes/*.json, and prepare PRs.
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY must be set (via Secret Manager) to invoke antigravity-preview-09-2026."
        )

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    env: Any = (
        environment_id
        if environment_id
        else {
            "type": "remote",
            "sources": [
                {
                    "type": "repository",
                    "source": GITHUB_REPO_URL,
                    "target": "/workspace/shuden-stories",
                }
            ],
        }
    )

    kwargs: dict[str, Any] = {
        "agent": SHOWRUNNER_AGENT,
        "input": task_prompt,
        "environment": env,
        "background": background,
    }
    if previous_interaction_id:
        kwargs["previous_interaction_id"] = previous_interaction_id

    interaction = client.interactions.create(**kwargs)
    return {
        "interaction_id": getattr(interaction, "id", None),
        "environment_id": getattr(interaction, "environment_id", None),
        "status": getattr(interaction, "status", "SUBMITTED"),
        "output_text": getattr(interaction, "output_text", None),
    }
