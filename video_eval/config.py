"""Runtime configuration and Google GenAI client factory for video_eval."""
from __future__ import annotations

import os
from dataclasses import dataclass

from google import genai


@dataclass(frozen=True)
class EvalConfig:
    """Configuration for the video evaluation pipeline."""

    project_id: str = os.environ.get("GOOGLE_CLOUD_PROJECT", "shuden-stories")
    gcp_region: str = os.environ.get("GCP_REGION", "asia-southeast1")
    vertex_location: str = os.environ.get("VERTEX_MODEL_LOCATION", "global")
    gcs_bucket: str = os.environ.get("GCS_BUCKET", "shuden-stories-media")
    bq_dataset: str = os.environ.get("BQ_DATASET", "shuden_stories")

    # Frontier Gemini 4 & specialized models
    critic_model: str = os.environ.get("VIDEO_EVAL_CRITIC_MODEL", "gemini-4-neon")
    fast_model: str = os.environ.get("VIDEO_EVAL_FAST_MODEL", "gemini-4-hydrogen")
    transcribe_model: str = os.environ.get("VIDEO_EVAL_TRANSCRIBE_MODEL", "gemini-3.5-transcribe")
    decision_model: str = os.environ.get("VIDEO_EVAL_DECISION_MODEL", "gemini-decision-1")

    # Gating thresholds
    pass_threshold: float = float(os.environ.get("VIDEO_EVAL_PASS_THRESHOLD", "0.78"))
    min_confidence: float = float(os.environ.get("VIDEO_EVAL_MIN_CONFIDENCE", "0.65"))
    hard_gate_fail_prob: float = float(os.environ.get("VIDEO_EVAL_HARD_GATE_FAIL_PROB", "0.55"))

    # Video processing knobs
    media_resolution: str = os.environ.get("VIDEO_EVAL_MEDIA_RESOLUTION", "high")
    use_agentic_video: bool = os.environ.get("VIDEO_EVAL_AGENTIC_VIDEO", "false").lower() in {
        "1",
        "true",
        "yes",
    }
    max_zoom_calls: int = int(os.environ.get("VIDEO_EVAL_MAX_ZOOM_CALLS", "2"))

    # Optional Gemini Developer API key (enables v1beta Decisions API & agentic video mode)
    gemini_api_key: str = os.environ.get("GEMINI_API_KEY", "").strip()
    use_vertexai: bool = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "true").lower() in {
        "1",
        "true",
        "yes",
    }


def load_config() -> EvalConfig:
    """Reload configuration dynamically from the current environment."""
    return EvalConfig(
        project_id=os.environ.get("GOOGLE_CLOUD_PROJECT", "shuden-stories"),
        gcp_region=os.environ.get("GCP_REGION", "asia-southeast1"),
        vertex_location=os.environ.get("VERTEX_MODEL_LOCATION", "global"),
        gcs_bucket=os.environ.get("GCS_BUCKET", "shuden-stories-media"),
        bq_dataset=os.environ.get("BQ_DATASET", "shuden_stories"),
        critic_model=os.environ.get("VIDEO_EVAL_CRITIC_MODEL", "gemini-4-neon"),
        fast_model=os.environ.get("VIDEO_EVAL_FAST_MODEL", "gemini-4-hydrogen"),
        transcribe_model=os.environ.get("VIDEO_EVAL_TRANSCRIBE_MODEL", "gemini-3.5-transcribe"),
        decision_model=os.environ.get("VIDEO_EVAL_DECISION_MODEL", "gemini-decision-1"),
        pass_threshold=float(os.environ.get("VIDEO_EVAL_PASS_THRESHOLD", "0.78")),
        min_confidence=float(os.environ.get("VIDEO_EVAL_MIN_CONFIDENCE", "0.65")),
        hard_gate_fail_prob=float(os.environ.get("VIDEO_EVAL_HARD_GATE_FAIL_PROB", "0.55")),
        media_resolution=os.environ.get("VIDEO_EVAL_MEDIA_RESOLUTION", "high"),
        use_agentic_video=os.environ.get("VIDEO_EVAL_AGENTIC_VIDEO", "false").lower()
        in {"1", "true", "yes"},
        max_zoom_calls=int(os.environ.get("VIDEO_EVAL_MAX_ZOOM_CALLS", "2")),
        gemini_api_key=os.environ.get("GEMINI_API_KEY", "").strip(),
        use_vertexai=os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "true").lower()
        in {"1", "true", "yes"},
    )


def get_genai_client(
    cfg: EvalConfig | None = None,
    *,
    v1beta: bool = False,
    prefer_developer_api: bool = False,
) -> genai.Client:
    """Create a Google GenAI SDK client for Vertex AI or Gemini Developer API.

    - When ``prefer_developer_api=True`` and ``GEMINI_API_KEY`` is set, uses the
      Gemini Developer API (required for v1beta Decisions API ``gemini-decision-1``).
    - Otherwise uses Vertex AI IAM when ``cfg.use_vertexai`` is True, supporting
      direct ``gs://`` media URIs with zero egress.
    """
    cfg = cfg or load_config()
    http_options = {"api_version": "v1beta"} if v1beta else None

    if prefer_developer_api and cfg.gemini_api_key:
        return genai.Client(api_key=cfg.gemini_api_key, http_options=http_options)

    if cfg.use_vertexai or not cfg.gemini_api_key:
        return genai.Client(
            vertexai=True,
            project=cfg.project_id,
            location=cfg.vertex_location,
            http_options=http_options,
        )

    return genai.Client(api_key=cfg.gemini_api_key, http_options=http_options)
