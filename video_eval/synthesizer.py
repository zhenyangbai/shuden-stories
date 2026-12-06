"""Lead synthesizer: deduplicates issues, cross-checks signals, computes verdict & ranks takes."""
from __future__ import annotations

import statistics

from .config import EvalConfig, load_config
from .schemas import (
    CalibratedGate,
    CalibratedScore,
    EvalReport,
    EvalRequest,
    MediaSignals,
    SeverityLevel,
    SpecialistReport,
    TakeComparisonReport,
    TakeRankEntry,
    TimestampedIssue,
    TranscriptReport,
    VerdictType,
)

SEVERITY_ORDER: dict[SeverityLevel, int] = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
}

DIMENSION_WEIGHTS: dict[str, float] = {
    "visual_physics": 0.32,
    "audio_lipsync": 0.28,
    "rubric_script": 0.25,
    "viewer_engagement": 0.15,
}


def _collect_deterministic_issues(request: EvalRequest, signals: MediaSignals) -> list[TimestampedIssue]:
    """Generate objective, zero-hallucination technical issues from MediaSignals."""
    issues: list[TimestampedIssue] = []

    if request.expected_frame_count and signals.frame_count:
        if abs(signals.frame_count - request.expected_frame_count) > 2:
            issues.append(
                TimestampedIssue(
                    start_s=0.0,
                    end_s=signals.duration_s,
                    dimension="technical",
                    severity="critical",
                    title="Frame count mismatch",
                    description=(
                        f"Expected {request.expected_frame_count} frames, got {signals.frame_count} "
                        f"({signals.duration_s:.2f}s @ {signals.fps} fps)."
                    ),
                    suggested_fix="Re-render or re-encode shot to exact target frame count.",
                    corroborated_by_signal=True,
                    source_specialist="deterministic_signals",
                )
            )

    for iv in signals.black_intervals:
        issues.append(
            TimestampedIssue(
                start_s=iv.start_s,
                end_s=iv.end_s,
                dimension="technical",
                severity="high",
                title="Black frames detected",
                description=f"Black video segment from {iv.start_s:.2f}s to {iv.end_s:.2f}s.",
                suggested_fix="Trim or re-render across the black frame gap.",
                corroborated_by_signal=True,
                source_specialist="deterministic_signals",
            )
        )

    for iv in signals.freeze_intervals:
        if iv.end_s - iv.start_s >= 0.75:
            issues.append(
                TimestampedIssue(
                    start_s=iv.start_s,
                    end_s=iv.end_s,
                    dimension="technical",
                    severity="high",
                    title="Frozen video frames detected",
                    description=f"Static/frozen video segment from {iv.start_s:.2f}s to {iv.end_s:.2f}s.",
                    suggested_fix="Re-render shot with stronger motion cues to avoid frozen frames.",
                    corroborated_by_signal=True,
                    source_specialist="deterministic_signals",
                )
            )

    if signals.true_peak_db is not None and signals.true_peak_db > -0.3:
        issues.append(
            TimestampedIssue(
                start_s=0.0,
                end_s=signals.duration_s,
                dimension="audio_lipsync",
                severity="medium",
                title="Audio clipping risk",
                description=f"Audio true peak is {signals.true_peak_db:.2f} dBFS (> -0.3 dBFS).",
                suggested_fix="Apply loudness normalization / limiter (-1.0 dBTP).",
                corroborated_by_signal=True,
                source_specialist="deterministic_signals",
            )
        )

    # Detect unexpected scene cuts when expected cuts are known (or in single-shot take mode)
    if request.mode == "take" and signals.scene_cut_timestamps:
        for cut_t in signals.scene_cut_timestamps:
            issues.append(
                TimestampedIssue(
                    start_s=max(0.0, round(cut_t - 0.15, 2)),
                    end_s=round(cut_t + 0.15, 2),
                    dimension="visual_physics",
                    severity="high",
                    title="Unexpected mid-take scene cut / reframing",
                    description=f"Deterministic scene-change detector flagged an abrupt cut at {cut_t:.2f}s in a single-take shot.",
                    suggested_fix="Lock camera framing and add explicit static-camera / no-cut constraint.",
                    corroborated_by_signal=True,
                    source_specialist="deterministic_signals",
                )
            )
    elif request.expected_cut_timestamps:
        for cut_t in signals.scene_cut_timestamps:
            if all(abs(cut_t - exp) > 0.65 for exp in request.expected_cut_timestamps):
                issues.append(
                    TimestampedIssue(
                        start_s=max(0.0, round(cut_t - 0.15, 2)),
                        end_s=round(cut_t + 0.15, 2),
                        dimension="visual_physics",
                        severity="medium",
                        title="Unscheduled scene cut detected",
                        description=f"Scene change at {cut_t:.2f}s does not match expected shot boundaries {request.expected_cut_timestamps}.",
                        suggested_fix="Inspect contact sheet around this timestamp for unintended cut or reframing.",
                        corroborated_by_signal=True,
                        source_specialist="deterministic_signals",
                    )
                )

    return issues


def deduplicate_and_corroborate_issues(
    issues: list[TimestampedIssue],
    signals: MediaSignals,
) -> list[TimestampedIssue]:
    """Merge overlapping issues (±1.0s on same dimension) and mark signal corroboration."""
    sorted_issues = sorted(
        issues,
        key=lambda i: (-SEVERITY_ORDER[i.severity], i.start_s, i.dimension),
    )
    merged: list[TimestampedIssue] = []

    for issue in sorted_issues:
        # Cross-check with deterministic scene cuts or silence/speech signals
        if issue.dimension == "visual_physics" and any(
            abs(cut - issue.start_s) <= 0.75 or abs(cut - issue.end_s) <= 0.75
            for cut in signals.scene_cut_timestamps
        ):
            issue.corroborated_by_signal = True

        duplicate = None
        for existing in merged:
            if existing.dimension == issue.dimension and (
                abs(existing.start_s - issue.start_s) <= 1.0
                and abs(existing.end_s - issue.end_s) <= 1.5
            ):
                duplicate = existing
                break

        if duplicate is not None:
            if SEVERITY_ORDER[issue.severity] > SEVERITY_ORDER[duplicate.severity]:
                duplicate.severity = issue.severity
            if issue.confirmed_by_zoom:
                duplicate.confirmed_by_zoom = True
            if issue.corroborated_by_signal:
                duplicate.corroborated_by_signal = True
            if issue.evidence_uri and not duplicate.evidence_uri:
                duplicate.evidence_uri = issue.evidence_uri
            if issue.suggested_fix and issue.suggested_fix not in duplicate.suggested_fix:
                duplicate.suggested_fix = (
                    f"{duplicate.suggested_fix}; {issue.suggested_fix}".strip("; ")
                )
        else:
            merged.append(issue.model_copy())

    merged.sort(key=lambda i: (-SEVERITY_ORDER[i.severity], i.start_s))
    return merged


def synthesize_report(
    request: EvalRequest,
    signals: MediaSignals,
    transcript: TranscriptReport | None,
    specialist_reports: list[SpecialistReport],
    calibrated_gates: list[CalibratedGate],
    calibrated_scores: list[CalibratedScore],
    *,
    calibration_backend: str = "gemini-decision-1",
    run_id: str | None = None,
    cfg: EvalConfig | None = None,
) -> EvalReport:
    """Combine all 4 stages into a single deterministic EvalReport with verdict & rewrite hints."""
    cfg = cfg or load_config()

    # 1. Gather & deduplicate all issues
    all_issues = _collect_deterministic_issues(request, signals)
    for rep in specialist_reports:
        all_issues.extend(rep.issues)
    issues = deduplicate_and_corroborate_issues(all_issues, signals)

    # 2. Compute per-dimension scores (0–10) blending calibrated scores & specialist raw scores
    dim_scores: dict[str, float] = {}
    for rep in specialist_reports:
        raw_s = float(rep.raw_score_0_10)
        # Enforce SCORING_ANCHOR consistency on non-viewer critics: 0 critical/high issues cannot score in the 6.x retry band
        if rep.specialist != "viewer_engagement" and raw_s < 7.6:
            dim_crit_high = sum(
                1 for i in issues if i.dimension == rep.specialist and i.severity in {"critical", "high"}
            )
            if dim_crit_high == 0:
                med_cnt = sum(1 for i in issues if i.dimension == rep.specialist and i.severity == "medium")
                low_cnt = sum(1 for i in issues if i.dimension == rep.specialist and i.severity == "low")
                raw_s = max(raw_s, max(7.6, 8.3 - 0.2 * med_cnt - 0.08 * low_cnt))
        dim_scores[rep.specialist] = round(raw_s, 2)

    for cscore in calibrated_scores:
        cal_10 = round(cscore.score_normalized * 10.0, 2)
        if cscore.dimension in dim_scores:
            # Weight calibrated score higher (65%) than raw LLM score (35%)
            dim_scores[cscore.dimension] = round(cal_10 * 0.65 + dim_scores[cscore.dimension] * 0.35, 2)
        else:
            dim_scores[cscore.dimension] = cal_10

    # Weighted overall score (0–10); skip un-run viewer_engagement in single-take mode (viewer_runs == 0)
    num = 0.0
    den = 0.0
    for dim, weight in DIMENSION_WEIGHTS.items():
        if dim == "viewer_engagement" and request.mode == "take" and request.viewer_runs == 0:
            continue
        if dim in dim_scores:
            num += dim_scores[dim] * weight
            den += weight
    overall_10 = round(num / den, 2) if den > 0 else 0.0
    overall_norm = overall_10 / 10.0

    # Aggregate confidence
    confs = [g.confidence for g in calibrated_gates] + [s.confidence for s in calibrated_scores]
    overall_confidence = round(statistics.mean(confs), 3) if confs else 0.75

    # 3. Deterministic gating logic: PASS / RETRY / ESCALATE
    failed_gates = [g for g in calibrated_gates if not g.passed]
    critical_issues = [i for i in issues if i.severity == "critical"]

    verdict: VerdictType
    reason: str
    if failed_gates:
        low_conf_only = all(g.confidence < cfg.min_confidence for g in failed_gates)
        gate_names = ", ".join(g.id for g in failed_gates)
        if low_conf_only:
            verdict = "ESCALATE"
            reason = f"Borderline low-confidence hard gate failure ({gate_names}); human review recommended."
        else:
            verdict = "RETRY"
            reason = f"Failed calibrated hard gate(s): {gate_names}."
    elif critical_issues:
        verdict = "RETRY"
        reason = f"Found {len(critical_issues)} critical issue(s): {critical_issues[0].title}."
    elif overall_norm >= cfg.pass_threshold:
        if overall_confidence < cfg.min_confidence:
            verdict = "ESCALATE"
            reason = (
                f"Score {overall_10:.1f}/10 meets threshold, but calibration confidence "
                f"({overall_confidence:.2f} < {cfg.min_confidence:.2f}) is low."
            )
        else:
            verdict = "PASS"
            reason = f"All calibrated hard gates passed; overall score {overall_10:.1f}/10 (confidence {overall_confidence:.2f})."
    else:
        verdict = "RETRY"
        reason = (
            f"Overall score {overall_10:.1f}/10 is below pass threshold ({cfg.pass_threshold * 10:.1f}/10)."
        )

    # 4. Prioritized, concrete rewrite instructions (always populate on non-passing takes, including medium/low issues)
    rewrite_instructions: list[str] = []
    for g in failed_gates:
        rewrite_instructions.append(f"[HARD GATE: {g.id}] Fix violation: {g.description or g.id}")
    for iss in issues:
        if iss.severity in {"critical", "high"} and iss.suggested_fix:
            line = f"[{iss.start_s:.1f}s–{iss.end_s:.1f}s | {iss.dimension}] {iss.title}: {iss.suggested_fix}"
            if line not in rewrite_instructions:
                rewrite_instructions.append(line)
    if verdict != "PASS" and len(rewrite_instructions) < 4:
        for iss in issues:
            if iss.severity in {"medium", "low"} and (iss.suggested_fix or iss.description):
                fix = iss.suggested_fix or iss.description
                line = f"[{iss.start_s:.1f}s–{iss.end_s:.1f}s | {iss.dimension}] {iss.title}: {fix}"
                if line not in rewrite_instructions:
                    rewrite_instructions.append(line)
                if len(rewrite_instructions) >= 6:
                    break
    rewrite_instructions = rewrite_instructions[:8]

    # Collect evidence URIs
    evidence_uris: dict[str, str] = {}
    if signals.contact_sheet_uri:
        evidence_uris["contact_sheet"] = signals.contact_sheet_uri
    if signals.mouth_strip_uri:
        evidence_uris["mouth_strip"] = signals.mouth_strip_uri
    if signals.boundary_strip_uri:
        evidence_uris["boundary_strip"] = signals.boundary_strip_uri
    for rep in specialist_reports:
        for idx, zuri in enumerate(rep.zoom_evidence_uris):
            evidence_uris[f"{rep.specialist}_zoom_{idx + 1}"] = zuri

    kwargs = {"run_id": run_id} if run_id else {}
    return EvalReport(
        **kwargs,
        video_uri=request.video_uri,
        source_app=request.source_app,
        entity_id=request.entity_id,
        shot_number=request.shot_number,
        mode=request.mode,
        verdict=verdict,
        verdict_reason=reason,
        overall_score_0_10=overall_10,
        confidence=overall_confidence,
        dimension_scores=dim_scores,
        signals=signals,
        transcript=transcript,
        specialist_reports=specialist_reports,
        calibrated_gates=calibrated_gates,
        calibrated_scores=calibrated_scores,
        issues=issues,
        rewrite_instructions=rewrite_instructions,
        evidence_uris=evidence_uris,
        calibration_backend=calibration_backend,
    )


def compare_takes(reports: list[EvalReport]) -> TakeComparisonReport:
    """Rank N candidate takes for the same shot and pick the winning take."""
    if not reports:
        return TakeComparisonReport(rationale="No candidate takes provided.")

    verdict_rank = {"PASS": 3, "ESCALATE": 2, "RETRY": 1}

    def _sort_key(r: EvalReport) -> tuple[int, int, float, float]:
        crit_cnt = sum(1 for i in r.issues if i.severity == "critical")
        high_cnt = sum(1 for i in r.issues if i.severity == "high")
        return (
            verdict_rank[r.verdict],
            -(crit_cnt * 10 + high_cnt),
            r.overall_score_0_10,
            r.confidence,
        )

    ordered = sorted(reports, key=_sort_key, reverse=True)
    ranking = [
        TakeRankEntry(
            rank=idx + 1,
            video_uri=r.video_uri,
            verdict=r.verdict,
            overall_score_0_10=r.overall_score_0_10,
            confidence=r.confidence,
            critical_issue_count=sum(1 for i in r.issues if i.severity == "critical"),
            summary=r.verdict_reason,
        )
        for idx, r in enumerate(ordered)
    ]

    best = ordered[0]
    rationale = (
        f"Selected {best.video_uri} (verdict={best.verdict}, score={best.overall_score_0_10:.1f}/10, "
        f"confidence={best.confidence:.2f}) out of {len(ordered)} takes. {best.verdict_reason}"
    )
    return TakeComparisonReport(
        winner_video_uri=best.video_uri if best.verdict == "PASS" else None,
        winner_verdict=best.verdict,
        ranking=ranking,
        rationale=rationale,
        reports=ordered,
    )
