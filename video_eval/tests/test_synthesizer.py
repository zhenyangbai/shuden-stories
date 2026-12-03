"""Tests for issue deduplication, calibrated gating (PASS/RETRY/ESCALATE), and take ranking."""
from __future__ import annotations

from video_eval.config import EvalConfig
from video_eval.schemas import (
    CalibratedGate,
    CalibratedScore,
    EvalRequest,
    MediaSignals,
    SpecialistReport,
    TimestampedIssue,
)
from video_eval.synthesizer import compare_takes, synthesize_report


def _base_request(mode: str = "take") -> EvalRequest:
    return EvalRequest(
        video_uri="gs://shuden-stories-media/output/ep1/takes/shot01_take1.mp4",
        mode=mode,  # type: ignore[arg-type]
        expected_frame_count=192 if mode == "take" else None,
        source_app="shuden_stories",
        entity_id="lasttrain_s1e01_platform",
        shot_number=1 if mode == "take" else None,
    )


def _good_scores() -> list[CalibratedScore]:
    return [
        CalibratedScore(id="score_visual_physics", dimension="visual_physics", score_normalized=0.90, confidence=0.88),
        CalibratedScore(id="score_audio_lipsync", dimension="audio_lipsync", score_normalized=0.88, confidence=0.85),
        CalibratedScore(id="score_rubric_script", dimension="rubric_script", score_normalized=0.92, confidence=0.90),
        CalibratedScore(id="score_viewer_engagement", dimension="viewer_engagement", score_normalized=0.82, confidence=0.80),
    ]


def _good_gates() -> list[CalibratedGate]:
    return [
        CalibratedGate(id="gate_critical_visual_defect", probability=0.05, confidence=0.92, passed=True),
        CalibratedGate(id="gate_lipsync_or_silent_violation", probability=0.08, confidence=0.89, passed=True),
    ]


def test_pass_verdict_and_deduplication() -> None:
    req = _base_request("take")
    sig = MediaSignals(duration_s=8.0, fps=24.0, frame_count=192, scene_cut_timestamps=[])
    reps = [
        SpecialistReport(
            specialist="visual_physics",
            raw_score_0_10=8.8,
            issues=[
                TimestampedIssue(start_s=2.0, end_s=2.5, dimension="visual_physics", severity="low", title="Minor grain", suggested_fix="Keep"),
                TimestampedIssue(start_s=2.2, end_s=2.6, dimension="visual_physics", severity="medium", title="Grain spike", confirmed_by_zoom=True, suggested_fix="Denoise"),
            ],
        ),
        SpecialistReport(specialist="audio_lipsync", raw_score_0_10=8.5),
        SpecialistReport(specialist="rubric_script", raw_score_0_10=9.0),
        SpecialistReport(specialist="viewer_engagement", raw_score_0_10=8.0),
    ]
    report = synthesize_report(req, sig, None, reps, _good_gates(), _good_scores(), cfg=EvalConfig())
    assert report.verdict == "PASS"
    assert report.overall_score_0_10 >= 8.0
    # Two overlapping visual_physics issues at ~2.0s should merge into 1, preserving higher severity & confirmed_by_zoom
    assert len(report.issues) == 1
    assert report.issues[0].severity == "medium"
    assert report.issues[0].confirmed_by_zoom is True


def test_hard_gate_failure_triggers_retry_and_low_confidence_triggers_escalate() -> None:
    req = _base_request("take")
    sig = MediaSignals(duration_s=8.0, fps=24.0, frame_count=192)
    reps = [SpecialistReport(specialist="visual_physics", raw_score_0_10=8.0)]

    # High-confidence hard gate failure -> RETRY
    failed_high_conf = [
        CalibratedGate(
            id="gate_lipsync_or_silent_violation",
            probability=0.88,
            confidence=0.86,
            passed=False,
            description="Lips moved during silent beat",
        )
    ]
    rep_retry = synthesize_report(req, sig, None, reps, failed_high_conf, _good_scores(), cfg=EvalConfig())
    assert rep_retry.verdict == "RETRY"
    assert any("gate_lipsync_or_silent_violation" in h for h in rep_retry.rewrite_instructions)

    # Low-confidence borderline hard gate failure -> ESCALATE
    failed_low_conf = [
        CalibratedGate(
            id="gate_lipsync_or_silent_violation",
            probability=0.58,
            confidence=0.45,
            passed=False,
            description="Ambiguous mouth motion",
        )
    ]
    rep_esc = synthesize_report(req, sig, None, reps, failed_low_conf, _good_scores(), cfg=EvalConfig())
    assert rep_esc.verdict == "ESCALATE"


def test_deterministic_frame_count_mismatch_forces_retry() -> None:
    req = _base_request("take")
    sig = MediaSignals(duration_s=7.0, fps=24.0, frame_count=168)  # expected 192
    reps = [SpecialistReport(specialist="visual_physics", raw_score_0_10=9.0)]
    report = synthesize_report(req, sig, None, reps, _good_gates(), _good_scores(), cfg=EvalConfig())
    assert report.verdict == "RETRY"
    assert any(i.title == "Frame count mismatch" and i.severity == "critical" for i in report.issues)


def test_compare_takes_selects_best_passing_take() -> None:
    sig = MediaSignals(duration_s=8.0, fps=24.0, frame_count=192)
    req1 = _base_request("take")
    req1.video_uri = "gs://bucket/take1.mp4"
    req2 = _base_request("take")
    req2.video_uri = "gs://bucket/take2.mp4"

    r1 = synthesize_report(
        req1,
        sig,
        None,
        [SpecialistReport(specialist="visual_physics", raw_score_0_10=7.9)],
        _good_gates(),
        [CalibratedScore(id="s1", dimension="visual_physics", score_normalized=0.79, confidence=0.8)],
        cfg=EvalConfig(),
    )
    r2 = synthesize_report(
        req2,
        sig,
        None,
        [SpecialistReport(specialist="visual_physics", raw_score_0_10=9.4)],
        _good_gates(),
        [CalibratedScore(id="s2", dimension="visual_physics", score_normalized=0.95, confidence=0.9)],
        cfg=EvalConfig(),
    )

    comp = compare_takes([r1, r2])
    assert comp.winner_video_uri == "gs://bucket/take2.mp4"
    assert comp.winner_verdict == "PASS"
    assert comp.ranking[0].video_uri == "gs://bucket/take2.mp4"
    assert comp.ranking[0].rank == 1
