"""Pydantic v2 data contracts for the standalone Video Evaluation Agent."""
from __future__ import annotations

import datetime
import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field

DimensionName = Literal[
    "visual_physics",
    "audio_lipsync",
    "rubric_script",
    "viewer_engagement",
    "technical",
]
SeverityLevel = Literal["critical", "high", "medium", "low"]
VerdictType = Literal["PASS", "RETRY", "ESCALATE"]


class MouthROI(BaseModel):
    """Crop region (pixels) for high-FPS mouth/face strip generation."""

    label: str = Field(..., description="Character or subject label (e.g. 'left', 'saki').")
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)
    width: int = Field(..., gt=0)
    height: int = Field(..., gt=0)


class RubricItem(BaseModel):
    """A single evaluation criterion (either a binary hard gate or an ordered score rubric)."""

    id: str = Field(..., min_length=1, description="Unique identifier, e.g. 'no_anatomy_warp'.")
    dimension: DimensionName = "rubric_script"
    description: str = Field(..., min_length=3)
    check_type: Literal["hard_gate", "score"] = "score"
    weight: float = Field(default=1.0, ge=0.0, le=10.0)
    true_description: str | None = Field(
        default=None, description="For hard_gate: what 'true' (pass or violation) means."
    )
    false_description: str | None = Field(
        default=None, description="For hard_gate: what 'false' means."
    )
    fail_when_true: bool = Field(
        default=True,
        description="For hard_gate: if True, P(yes) >= threshold means the gate FAILED (defect detected).",
    )
    levels: list[str] | None = Field(
        default=None,
        description="For score: ordered level descriptions from lowest (0) to highest (N-1).",
    )


class ScriptBeat(BaseModel):
    """Expected narrative/action/dialogue beat for a specific time window."""

    shot_number: int = Field(default=1, ge=1)
    start_s: float = Field(default=0.0, ge=0.0)
    end_s: float = Field(default=8.0, gt=0.0)
    action: str = Field(default="")
    speaker: str | None = None
    expected_dialogue: str | None = None
    language: str = "ja"
    expected_caption: str | None = None
    sound_cue: str | None = None
    silent_lips: bool = Field(
        default=False,
        description="True for silent/inner-voice/narration shots where character lips must stay closed.",
    )
    constraints: list[str] = Field(
        default_factory=list,
        description="Hard constraints for this beat (e.g. 'NOBODY_ELSE', 'DOORS_SHUT', 'LOCKED_CAMERA').",
    )


class EvalRequest(BaseModel):
    """Input specification for evaluating a single video."""

    video_uri: str = Field(..., description="Local file path or gs:// URI to the video.")
    reference_image_uris: list[str] = Field(
        default_factory=list,
        description="Optional reference frames or character portraits (local paths or gs:// URIs).",
    )
    first_frame_uri: str | None = Field(
        default=None,
        description="Optional locked starting keyframe (local path or gs:// URI) that the video must begin on at 0.0s.",
    )
    last_frame_uri: str | None = Field(
        default=None,
        description="Optional locked ending keyframe (local path or gs:// URI) that the video must end on at the final frame.",
    )
    rubric: list[RubricItem] = Field(default_factory=list)
    script_beats: list[ScriptBeat] = Field(default_factory=list)
    mode: Literal["take", "episode", "general"] = "general"
    expected_frame_count: int | None = None
    expected_fps: float | None = None
    expected_cut_timestamps: list[float] = Field(
        default_factory=list,
        description="Expected shot-join timestamps in seconds (e.g. [8.0, 16.0, 24.0]).",
    )
    mouth_rois: list[MouthROI] = Field(default_factory=list)
    viewer_runs: int = Field(default=3, ge=0, le=10)
    viewer_personas: list[str] = Field(
        default_factory=lambda: [
            "late_night_scroller",
            "genre_enthusiast",
            "critical_editor",
        ]
    )
    domain_plugins: list[str] = Field(default_factory=list)
    source_app: str = "standalone"
    entity_id: str | None = None
    shot_number: int | None = None
    title: str = ""
    style_notes: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class TimeInterval(BaseModel):
    """A start/end timestamp interval in seconds."""

    start_s: float
    end_s: float


class MediaSignals(BaseModel):
    """Deterministic objective telemetry extracted via ffprobe/ffmpeg."""

    duration_s: float = 0.0
    fps: float = 0.0
    frame_count: int = 0
    width: int = 0
    height: int = 0
    aspect_ratio: str = ""
    video_codec: str = ""
    audio_codec: str = ""
    audio_sample_rate: int = 0
    loudness_lufs: float | None = None
    true_peak_db: float | None = None
    silence_intervals: list[TimeInterval] = Field(default_factory=list)
    speech_intervals: list[TimeInterval] = Field(default_factory=list)
    freeze_intervals: list[TimeInterval] = Field(default_factory=list)
    black_intervals: list[TimeInterval] = Field(default_factory=list)
    scene_cut_timestamps: list[float] = Field(default_factory=list)
    contact_sheet_uri: str | None = None
    mouth_strip_uri: str | None = None
    boundary_strip_uri: str | None = None
    plugin_outputs: dict[str, Any] = Field(default_factory=dict)


class TranscriptSegment(BaseModel):
    """A single verbatim ASR segment."""

    start_s: float = 0.0
    end_s: float = 0.0
    text: str = ""
    speaker_hint: str | None = None


class TranscriptReport(BaseModel):
    """Verbatim speech-to-text report and script alignment check."""

    full_text: str = ""
    language: str = ""
    segments: list[TranscriptSegment] = Field(default_factory=list)
    script_alignment_issues: list[str] = Field(default_factory=list)
    model_used: str = ""


class TimestampedIssue(BaseModel):
    """A concrete, timestamped defect or quality issue found in the video."""

    issue_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    start_s: float = Field(default=0.0, ge=0.0)
    end_s: float = Field(default=0.0, ge=0.0)
    dimension: DimensionName = "visual_physics"
    severity: SeverityLevel = "medium"
    title: str = ""
    description: str = ""
    evidence_uri: str | None = None
    suggested_fix: str = ""
    confirmed_by_zoom: bool = False
    corroborated_by_signal: bool = False
    source_specialist: str = ""


class SpecialistReport(BaseModel):
    """Structured output from one parallel specialist critic."""

    specialist: DimensionName
    summary: str = ""
    raw_score_0_10: float = Field(default=0.0, ge=0.0, le=10.0)
    issues: list[TimestampedIssue] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    model_used: str = ""
    zoom_evidence_uris: list[str] = Field(default_factory=list)


class CalibratedGate(BaseModel):
    """A calibrated binary hard gate (from gemini-decision-1 noul or fallback)."""

    id: str
    probability: float = Field(..., ge=0.0, le=1.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    passed: bool
    fail_when_true: bool = True
    description: str = ""


class CalibratedScore(BaseModel):
    """A calibrated rubric score (from gemini-decision-1 score or fallback)."""

    id: str
    dimension: DimensionName = "rubric_script"
    score_normalized: float = Field(..., ge=0.0, le=1.0)
    expected_level: float = 0.0
    max_level: int = 4
    confidence: float = Field(..., ge=0.0, le=1.0)
    probabilities: dict[str, float] = Field(default_factory=dict)


class EvalReport(BaseModel):
    """Complete, persisted evaluation report for a video."""

    run_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    video_uri: str
    source_app: str = "standalone"
    entity_id: str | None = None
    shot_number: int | None = None
    mode: Literal["take", "episode", "general"] = "general"
    verdict: VerdictType = "RETRY"
    verdict_reason: str = ""
    overall_score_0_10: float = Field(default=0.0, ge=0.0, le=10.0)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    dimension_scores: dict[str, float] = Field(default_factory=dict)
    signals: MediaSignals = Field(default_factory=MediaSignals)
    transcript: TranscriptReport | None = None
    specialist_reports: list[SpecialistReport] = Field(default_factory=list)
    calibrated_gates: list[CalibratedGate] = Field(default_factory=list)
    calibrated_scores: list[CalibratedScore] = Field(default_factory=list)
    issues: list[TimestampedIssue] = Field(default_factory=list)
    rewrite_instructions: list[str] = Field(default_factory=list)
    evidence_uris: dict[str, str] = Field(default_factory=dict)
    calibration_backend: str = "gemini-decision-1"
    report_gcs_uri: str | None = None
    created_at: str = Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
    )


class TakeRankEntry(BaseModel):
    """Ranking entry for a candidate take in a multi-take comparison."""

    rank: int
    video_uri: str
    verdict: VerdictType
    overall_score_0_10: float
    confidence: float
    critical_issue_count: int
    summary: str = ""


class TakeComparisonReport(BaseModel):
    """Result of comparing N candidate takes for the same shot."""

    winner_video_uri: str | None = None
    winner_verdict: VerdictType = "RETRY"
    ranking: list[TakeRankEntry] = Field(default_factory=list)
    rationale: str = ""
    reports: list[EvalReport] = Field(default_factory=list)
