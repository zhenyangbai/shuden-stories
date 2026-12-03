"""High-level 4-stage orchestrator for evaluating one video or comparing multiple takes."""
from __future__ import annotations

import pathlib
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor

from .calibrate import calibrate_evaluation
from .config import EvalConfig, load_config
from .schemas import EvalReport, EvalRequest, TakeComparisonReport
from .signals import extract_all_signals
from .specialists import run_all_specialists
from .storage import persist_report_to_bigquery, resolve_local_video, upload_eval_artifacts
from .synthesizer import compare_takes, synthesize_report
from .transcribe import transcribe_video


def evaluate_video(
    request: EvalRequest,
    *,
    persist_gcp: bool = False,
    evidence_dir: pathlib.Path | None = None,
    run_id: str | None = None,
    cfg: EvalConfig | None = None,
) -> EvalReport:
    """Run the full 4-stage evidence-grounded evaluation pipeline on a single video.

    Stage 1: Deterministic ffmpeg/ffprobe signals + evidence sheets + verbatim ASR (gemini-3.5-transcribe)
    Stage 2: 4 parallel specialist critics (visual_physics + zoom, audio_lipsync, rubric_script, blind viewer)
    Stage 3: Calibrated gating & rubric scoring (gemini-decision-1 v1beta with Vertex fallback)
    Stage 4: Lead synthesis, verdict (PASS/RETRY/ESCALATE), optional GCS + BigQuery persistence
    """
    cfg = cfg or load_config()
    run_id = run_id or str(uuid.uuid4())

    with tempfile.TemporaryDirectory(prefix=f"veval_{run_id[:8]}_") as tmp:
        tmp_path = pathlib.Path(tmp)
        ev_dir = evidence_dir or (tmp_path / "evidence")
        ev_dir.mkdir(parents=True, exist_ok=True)

        local_video = resolve_local_video(request.video_uri, tmp_path / "media", cfg=cfg)

        # Stage 1: Deterministic media signals & verbatim transcription in parallel
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_sig = pool.submit(extract_all_signals, local_video, request, ev_dir)
            f_asr = pool.submit(transcribe_video, local_video, request, cfg)
            signals = f_sig.result()
            transcript = f_asr.result()

        # Stage 2: Parallel specialist critics (with bounded on-demand zoom loop)
        specialist_reports = run_all_specialists(
            request,
            signals,
            transcript,
            local_video_path=local_video,
            evidence_dir=ev_dir,
            cfg=cfg,
        )

        # Stage 3: Calibrated gating & scoring
        gates, scores, cal_backend = calibrate_evaluation(
            request,
            signals,
            specialist_reports,
            local_video_path=local_video,
            cfg=cfg,
        )

        # Stage 4: Synthesis & verdict
        report = synthesize_report(
            request,
            signals,
            transcript,
            specialist_reports,
            gates,
            scores,
            calibration_backend=cal_backend,
            run_id=run_id,
            cfg=cfg,
        )

        if persist_gcp:
            report = upload_eval_artifacts(report, ev_dir, cfg=cfg)
            persist_report_to_bigquery(report, cfg=cfg)

        return report


def evaluate_and_compare_takes(
    requests: list[EvalRequest],
    *,
    persist_gcp: bool = False,
    cfg: EvalConfig | None = None,
) -> TakeComparisonReport:
    """Evaluate multiple candidate takes in parallel and rank them to pick the winner."""
    cfg = cfg or load_config()
    if not requests:
        return compare_takes([])

    with ThreadPoolExecutor(max_workers=min(3, len(requests))) as pool:
        futures = [pool.submit(evaluate_video, req, persist_gcp=persist_gcp, cfg=cfg) for req in requests]
        reports = [f.result() for f in futures]

    return compare_takes(reports)
