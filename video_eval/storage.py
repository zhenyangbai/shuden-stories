"""GCS media/evidence artifact management and BigQuery persistence for video_eval."""
from __future__ import annotations

import json
import pathlib
from typing import Any

from google.cloud import bigquery, storage

from .config import EvalConfig, load_config
from .schemas import EvalReport


def parse_gs_uri(uri: str) -> tuple[str, str] | None:
    if not uri or not uri.startswith("gs://"):
        return None
    rest = uri[5:]
    if "/" not in rest:
        return None
    bucket_name, blob_path = rest.split("/", 1)
    return bucket_name, blob_path


def resolve_local_video(video_uri: str, work_dir: pathlib.Path, cfg: EvalConfig | None = None) -> pathlib.Path:
    """Return a local Path for a local file or download it from gs:// into work_dir."""
    parsed = parse_gs_uri(video_uri)
    if parsed is None:
        p = pathlib.Path(video_uri)
        if not p.exists():
            raise FileNotFoundError(f"Video file not found: {video_uri}")
        return p

    cfg = cfg or load_config()
    bucket_name, blob_path = parsed
    client = storage.Client(project=cfg.project_id)
    dest = work_dir / pathlib.Path(blob_path).name
    dest.parent.mkdir(parents=True, exist_ok=True)
    client.bucket(bucket_name).blob(blob_path).download_to_filename(str(dest))
    return dest


def upload_eval_artifacts(
    report: EvalReport,
    local_evidence_dir: pathlib.Path,
    cfg: EvalConfig | None = None,
) -> EvalReport:
    """Upload local evidence sheets and eval_report.json to gs://<bucket>/evals/<run_id>/."""
    cfg = cfg or load_config()
    client = storage.Client(project=cfg.project_id)
    bucket = client.bucket(cfg.gcs_bucket)
    prefix = f"evals/{report.run_id}"

    # Upload all evidence JPEGs and rewrite local paths to gs:// URIs
    uri_map: dict[str, str] = {}
    if local_evidence_dir.exists():
        for path in sorted(local_evidence_dir.glob("*.jpg")):
            blob_name = f"{prefix}/{path.name}"
            bucket.blob(blob_name).upload_from_filename(str(path), content_type="image/jpeg")
            uri_map[str(path)] = f"gs://{cfg.gcs_bucket}/{blob_name}"

    if report.signals.contact_sheet_uri in uri_map:
        report.signals.contact_sheet_uri = uri_map[report.signals.contact_sheet_uri]
    if report.signals.mouth_strip_uri in uri_map:
        report.signals.mouth_strip_uri = uri_map[report.signals.mouth_strip_uri]
    if report.signals.boundary_strip_uri in uri_map:
        report.signals.boundary_strip_uri = uri_map[report.signals.boundary_strip_uri]

    for key, val in list(report.evidence_uris.items()):
        if val in uri_map:
            report.evidence_uris[key] = uri_map[val]

    for issue in report.issues:
        if issue.evidence_uri in uri_map:
            issue.evidence_uri = uri_map[issue.evidence_uri]

    report_blob = f"{prefix}/eval_report.json"
    bucket.blob(report_blob).upload_from_string(
        report.model_dump_json(indent=2),
        content_type="application/json",
    )
    report.report_gcs_uri = f"gs://{cfg.gcs_bucket}/{report_blob}"
    return report


def persist_report_to_bigquery(report: EvalReport, cfg: EvalConfig | None = None) -> dict[str, Any]:
    """Insert EvalReport into video_eval_runs and its issues into video_eval_issues."""
    cfg = cfg or load_config()
    client = bigquery.Client(project=cfg.project_id, location=cfg.gcp_region)

    run_row = {
        "run_id": report.run_id,
        "source_app": report.source_app,
        "entity_id": report.entity_id,
        "shot_number": report.shot_number,
        "video_gcs_uri": report.video_uri,
        "mode": report.mode,
        "verdict": report.verdict,
        "verdict_reason": report.verdict_reason,
        "overall_score_0_10": report.overall_score_0_10,
        "confidence": report.confidence,
        "dimension_scores_json": json.dumps(report.dimension_scores, ensure_ascii=False),
        "calibrated_gates_json": json.dumps(
            [g.model_dump() for g in report.calibrated_gates], ensure_ascii=False
        ),
        "calibrated_scores_json": json.dumps(
            [s.model_dump() for s in report.calibrated_scores], ensure_ascii=False
        ),
        "signals_json": report.signals.model_dump_json(),
        "transcript_json": report.transcript.model_dump_json() if report.transcript else None,
        "evidence_uris_json": json.dumps(report.evidence_uris, ensure_ascii=False),
        "rewrite_instructions_json": json.dumps(report.rewrite_instructions, ensure_ascii=False),
        "calibration_backend": report.calibration_backend,
        "report_gcs_uri": report.report_gcs_uri,
    }
    run_errors = client.insert_rows_json(f"{cfg.project_id}.{cfg.bq_dataset}.video_eval_runs", [run_row])
    if run_errors:
        raise RuntimeError(f"BigQuery video_eval_runs insert failed: {run_errors}")

    issue_rows = [
        {
            "issue_id": iss.issue_id,
            "run_id": report.run_id,
            "start_s": iss.start_s,
            "end_s": iss.end_s,
            "dimension": iss.dimension,
            "severity": iss.severity,
            "title": iss.title,
            "description": iss.description,
            "evidence_uri": iss.evidence_uri,
            "suggested_fix": iss.suggested_fix,
            "confirmed_by_zoom": iss.confirmed_by_zoom,
            "corroborated_by_signal": iss.corroborated_by_signal,
            "source_specialist": iss.source_specialist,
        }
        for iss in report.issues
    ]
    if issue_rows:
        iss_errors = client.insert_rows_json(
            f"{cfg.project_id}.{cfg.bq_dataset}.video_eval_issues", issue_rows
        )
        if iss_errors:
            raise RuntimeError(f"BigQuery video_eval_issues insert failed: {iss_errors}")

    return {"run_id": report.run_id, "issues_inserted": len(issue_rows)}
