"""Calibrated scoring and hard-gate evaluation using gemini-decision-1 (Decisions API v1beta).

Automatically falls back to structured Gemini 4 rubric aggregation when GEMINI_API_KEY
is not set (pure Vertex AI IAM environments).
"""
from __future__ import annotations

import base64
import json
import pathlib
from typing import Any

from .config import EvalConfig, get_genai_client, load_config
from .schemas import (
    CalibratedGate,
    CalibratedScore,
    DimensionName,
    EvalRequest,
    MediaSignals,
    SpecialistReport,
)

DEFAULT_SCORE_LEVELS = [
    "Unacceptable: severe defects or completely misses the goal.",
    "Poor: multiple noticeable issues requiring regeneration.",
    "Borderline: watchable but has clear flaws that hurt quality.",
    "Good: clean execution with only minor, non-distracting blemishes.",
    "Publish-ready: crisp, natural, faithful, and engaging with no notable defects.",
]


def _build_decision_questions(request: EvalRequest) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Build Decisions API `noul` hard gates and `score` rubric questions + metadata."""
    questions: dict[str, dict[str, Any]] = {}
    meta: dict[str, dict[str, Any]] = {}

    # 1. Default critical binary gates
    default_gates = [
        (
            "gate_critical_visual_defect",
            "Does this video contain a critical physics, anatomy, face-warping, or continuity defect?",
            "Clear anatomical distortion, impossible physics, teleporting objects, or broken identity.",
            "No severe visual or physical defects.",
            True,
        ),
        (
            "gate_unwanted_cut_or_reframe",
            "Does this video contain an unintended camera cut, snap-back, or distracting reframing?",
            "Unexpected jump cut, snap-back, or framing glitch not specified in the script.",
            "Camera framing and cuts are clean and intentional.",
            True,
        ),
    ]
    for gid, instr, t_desc, f_desc, fail_on_true in default_gates:
        questions[gid] = {
            "type": "noul",
            "instructions": instr,
            "criteria": {"true_description": t_desc, "false_description": f_desc},
        }
        meta[gid] = {"kind": "gate", "fail_when_true": fail_on_true, "description": instr}

    # 2. Custom rubric items from EvalRequest
    for item in request.rubric:
        if item.check_type == "hard_gate":
            q: dict[str, Any] = {"type": "noul", "instructions": item.description}
            if item.true_description and item.false_description:
                q["criteria"] = {
                    "true_description": item.true_description,
                    "false_description": item.false_description,
                }
            questions[item.id] = q
            meta[item.id] = {
                "kind": "gate",
                "fail_when_true": item.fail_when_true,
                "description": item.description,
            }
        else:
            levels = item.levels if item.levels and len(item.levels) >= 2 else DEFAULT_SCORE_LEVELS
            questions[item.id] = {
                "type": "score",
                "instructions": item.description,
                "criteria": levels,
            }
            meta[item.id] = {
                "kind": "score",
                "dimension": item.dimension,
                "max_level": len(levels) - 1,
            }

    # 3. Core 4-dimension calibrated rubric scores
    core_scores: list[tuple[str, DimensionName, str]] = [
        ("score_visual_physics", "visual_physics", "Rate visual quality, physics realism, anatomy, and continuity."),
        ("score_audio_lipsync", "audio_lipsync", "Rate dialogue accuracy, voice consistency, lip-sync, and audio mix."),
        ("score_rubric_script", "rubric_script", "Rate adherence to the script beats, acting intent, and constraints."),
        ("score_viewer_engagement", "viewer_engagement", "Rate opening hook strength, pacing, and viewer retention."),
    ]
    for sid, dim, instr in core_scores:
        if sid not in questions:
            questions[sid] = {
                "type": "score",
                "instructions": instr,
                "criteria": DEFAULT_SCORE_LEVELS,
            }
            meta[sid] = {"kind": "score", "dimension": dim, "max_level": len(DEFAULT_SCORE_LEVELS) - 1}

    return questions, meta


def _summarize_evidence_for_calibration(
    request: EvalRequest,
    signals: MediaSignals,
    specialist_reports: list[SpecialistReport],
) -> str:
    payload = {
        "mode": request.mode,
        "duration_s": signals.duration_s,
        "frame_count": signals.frame_count,
        "expected_frame_count": request.expected_frame_count,
        "detected_scene_cuts": signals.scene_cut_timestamps,
        "expected_cut_timestamps": request.expected_cut_timestamps,
        "specialists": [
            {
                "specialist": r.specialist,
                "summary": r.summary,
                "raw_score_0_10": r.raw_score_0_10,
                "metrics": {k: v for k, v in r.metrics.items() if k != "raw_runs"},
                "issues": [
                    {
                        "window": [i.start_s, i.end_s],
                        "severity": i.severity,
                        "title": i.title,
                        "description": i.description,
                        "confirmed_by_zoom": i.confirmed_by_zoom,
                    }
                    for i in r.issues
                ],
            }
            for r in specialist_reports
        ],
    }
    return "EVIDENCE SUMMARY:\n" + json.dumps(payload, ensure_ascii=False, indent=1)


def _dedup_gate_hits(hits: list[Any]) -> list[Any]:
    """Collapse cross-specialist duplicate hits covering the same ~1.5s window so one flaw is not double-counted."""
    sev_rank = {"critical": 4, "high": 3, "medium": 2, "low": 1}
    ordered = sorted(hits, key=lambda i: (-sev_rank.get(i.severity, 1), i.start_s))
    unique: list[Any] = []
    for iss in ordered:
        if any(abs(u.start_s - iss.start_s) <= 1.5 and abs(u.end_s - iss.end_s) <= 2.0 for u in unique):
            continue
        unique.append(iss)
    return unique


def _calibrate_specialist_norm(rep: SpecialistReport | None) -> float:
    """Calibrate specialist raw score against reported issue severities so clean takes are not compressed to ~7.0."""
    if rep is None:
        return 0.78
    raw_norm = max(0.0, min(1.0, rep.raw_score_0_10 / 10.0))
    crit = sum(1 for i in rep.issues if i.severity == "critical")
    high = sum(1 for i in rep.issues if i.severity == "high")
    med = sum(1 for i in rep.issues if i.severity == "medium")
    low = sum(1 for i in rep.issues if i.severity == "low")
    if crit == 0 and high == 0:
        # Enforce SCORING_ANCHOR: 0 critical + 0 high issues belongs in the shippable 7.6–9.0 band
        anchor_floor = max(0.76, 0.85 - 0.025 * med - 0.01 * low)
        return round(min(1.0, max(raw_norm, anchor_floor)), 3)
    return round(raw_norm, 3)


def _fallback_calibrate(
    request: EvalRequest,
    signals: MediaSignals,
    specialist_reports: list[SpecialistReport],
    meta: dict[str, dict[str, Any]],
    cfg: EvalConfig,
) -> tuple[list[CalibratedGate], list[CalibratedScore], str]:
    """Deterministic specialist-grounded fallback when gemini-decision-1 v1beta is unavailable."""
    by_dim = {r.specialist: r for r in specialist_reports}
    all_issues = [i for r in specialist_reports for i in r.issues]

    gates: list[CalibratedGate] = []
    scores: list[CalibratedScore] = []

    for qid, m in meta.items():
        if m["kind"] == "gate":
            fail_on_true = bool(m["fail_when_true"])
            # Match each gate strictly to relevant critical/high issues (never fail unrelated domain gates)
            def _text(iss: Any) -> str:
                return f"{iss.title} {iss.description}".lower()

            if "nobody_else" in qid:
                hits = [
                    i
                    for i in all_issues
                    if i.severity in {"critical", "high"}
                    and any(w in _text(i) for w in ("extra", "stranger", "bystander", "pedestrian", "passenger", "person in background", "background figure"))
                ]
            elif "doors_shut" in qid:
                hits = [
                    i
                    for i in all_issues
                    if i.severity in {"critical", "high"}
                    and "door" in _text(i)
                    and "open" in _text(i)
                ]
            elif "frame_endpoints" in qid:
                hits = [
                    i
                    for i in all_issues
                    if i.severity in {"critical", "high"}
                    and any(w in _text(i) for w in ("starting keyframe", "ending keyframe", "starting frame", "ending frame", "locked endpoint"))
                ]
            elif "cut" in qid or "reframe" in qid:
                hits = [
                    i
                    for i in all_issues
                    if i.severity in {"critical", "high"}
                    and ("cut" in _text(i) or "refram" in _text(i) or "snap-back" in _text(i))
                ]
            elif "visual" in qid:
                hits = [i for i in all_issues if i.dimension == "visual_physics" and i.severity == "critical"]
            elif "lip" in qid or "audio" in qid:
                hits = [i for i in all_issues if i.dimension == "audio_lipsync" and i.severity == "critical"]
            else:
                hits = []

            deduped_hits = _dedup_gate_hits(hits)
            crit_hits = sum(1 for i in deduped_hits if i.severity == "critical")
            high_hits = sum(1 for i in deduped_hits if i.severity == "high")
            # Single non-critical high pose/gaze blemish lowers score but shouldn't trip a binary hard gate alone
            prob_defect = min(0.95, 0.08 + 0.55 * crit_hits + 0.22 * high_hits)
            prob = prob_defect if fail_on_true else (1.0 - prob_defect)
            passed = (prob < cfg.hard_gate_fail_prob) if fail_on_true else (prob >= cfg.hard_gate_fail_prob)
            confidence = round(min(0.92, max(0.72, abs(prob - 0.5) * 1.8)), 3)
            gates.append(
                CalibratedGate(
                    id=qid,
                    probability=round(prob, 3),
                    confidence=confidence,
                    passed=passed,
                    fail_when_true=fail_on_true,
                    description=str(m.get("description", "")),
                )
            )
        else:
            dim: DimensionName = m["dimension"]
            max_level = int(m["max_level"])
            rep = by_dim.get(dim)
            cal_norm = _calibrate_specialist_norm(rep)
            expected_lvl = round(cal_norm * max_level, 3)
            scores.append(
                CalibratedScore(
                    id=qid,
                    dimension=dim,
                    score_normalized=cal_norm,
                    expected_level=expected_lvl,
                    max_level=max_level,
                    confidence=0.78,
                    probabilities={},
                )
            )

    return gates, scores, "specialist_fallback"


def calibrate_evaluation(
    request: EvalRequest,
    signals: MediaSignals,
    specialist_reports: list[SpecialistReport],
    *,
    local_video_path: pathlib.Path | None = None,
    cfg: EvalConfig | None = None,
) -> tuple[list[CalibratedGate], list[CalibratedScore], str]:
    """Run calibrated Decisions API (`gemini-decision-1`) over the video + specialist evidence."""
    cfg = cfg or load_config()
    questions, meta = _build_decision_questions(request)
    evidence_text = _summarize_evidence_for_calibration(request, signals, specialist_reports)

    # Decisions API (`v1beta/decisions`) requires GEMINI_API_KEY
    if not cfg.gemini_api_key:
        return _fallback_calibrate(request, signals, specialist_reports, meta, cfg)

    try:
        client = get_genai_client(cfg, v1beta=True, prefer_developer_api=True)
        input_blocks: list[dict[str, Any]] = [{"type": "text", "text": evidence_text}]
        if local_video_path and local_video_path.exists() and local_video_path.stat().st_size <= 18 * 1024 * 1024:
            b64 = base64.b64encode(local_video_path.read_bytes()).decode("utf-8")
            input_blocks.insert(0, {"type": "video", "data": b64, "mime_type": "video/mp4"})

        result = client.decisions.create(
            model=cfg.decision_model,
            input=input_blocks,
            questions=questions,
        )

        gates: list[CalibratedGate] = []
        scores: list[CalibratedScore] = []
        answers = getattr(result, "answers", {}) or {}

        for qid, m in meta.items():
            ans = answers.get(qid)
            if ans is None:
                continue
            if m["kind"] == "gate":
                prob = float(getattr(ans, "noul", 0.0))
                conf = float(getattr(ans, "confidence", 0.5))
                fail_on_true = bool(m["fail_when_true"])
                passed = (prob < cfg.hard_gate_fail_prob) if fail_on_true else (prob >= cfg.hard_gate_fail_prob)
                gates.append(
                    CalibratedGate(
                        id=qid,
                        probability=round(prob, 4),
                        confidence=round(conf, 4),
                        passed=passed,
                        fail_when_true=fail_on_true,
                        description=str(m.get("description", "")),
                    )
                )
            else:
                raw_score = float(getattr(ans, "score", 0.0))
                conf = float(getattr(ans, "confidence", 0.5))
                max_level = max(1, int(m["max_level"]))
                probs = dict(getattr(ans, "probabilities", {}) or {})
                scores.append(
                    CalibratedScore(
                        id=qid,
                        dimension=m["dimension"],
                        score_normalized=round(min(1.0, max(0.0, raw_score / max_level)), 4),
                        expected_level=round(raw_score, 3),
                        max_level=max_level,
                        confidence=round(conf, 4),
                        probabilities={str(k): round(float(v), 4) for k, v in probs.items()},
                    )
                )

        if gates or scores:
            return gates, scores, cfg.decision_model
    except Exception:  # noqa: BLE001
        pass

    return _fallback_calibrate(request, signals, specialist_reports, meta, cfg)
