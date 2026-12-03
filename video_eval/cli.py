"""Command-line interface for running standalone or Shuden video evaluations."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import yaml

from .adapters.shuden import build_episode_eval_request, build_take_eval_request
from .runner import evaluate_and_compare_takes, evaluate_video
from .schemas import EvalReport, EvalRequest, RubricItem, ScriptBeat


def _load_rubric_yaml(path: pathlib.Path) -> list[RubricItem]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    items = raw.get("rubric", raw) if isinstance(raw, dict) else raw
    return [RubricItem(**item) for item in (items or [])]


def format_report_markdown(report: EvalReport) -> str:
    lines = [
        f"# Video Evaluation Report — `{report.verdict}` ({report.overall_score_0_10:.1f}/10, conf {report.confidence:.2f})",
        "",
        f"- **Run ID:** `{report.run_id}`",
        f"- **Video:** `{report.video_uri}`",
        f"- **Mode:** `{report.mode}` | **Calibration:** `{report.calibration_backend}`",
        f"- **Verdict Reason:** {report.verdict_reason}",
        "",
        "## Dimension Scores",
    ]
    for dim, score in report.dimension_scores.items():
        lines.append(f"- **{dim}**: {score:.1f} / 10")

    if report.calibrated_gates:
        lines += ["", "## Calibrated Hard Gates"]
        for g in report.calibrated_gates:
            icon = "PASS" if g.passed else "FAIL"
            lines.append(f"- `[{icon}]` **{g.id}** — P={g.probability:.2f}, conf={g.confidence:.2f}")

    if report.issues:
        lines += ["", "## Timestamped Issues"]
        for iss in report.issues:
            flags = []
            if iss.confirmed_by_zoom:
                flags.append("zoom-confirmed")
            if iss.corroborated_by_signal:
                flags.append("signal-corroborated")
            flag_str = f" ({', '.join(flags)})" if flags else ""
            lines.append(
                f"- **[{iss.severity.upper()}] {iss.start_s:.1f}s–{iss.end_s:.1f}s ({iss.dimension})** "
                f"{iss.title}{flag_str}: {iss.description}"
            )
            if iss.suggested_fix:
                lines.append(f"  - *Fix:* {iss.suggested_fix}")

    if report.rewrite_instructions:
        lines += ["", "## Actionable Rewrite Instructions"]
        for idx, hint in enumerate(report.rewrite_instructions, 1):
            lines.append(f"{idx}. {hint}")

    return "\n".join(lines) + "\n"


def _build_request_from_args(video_uri: str, args: argparse.Namespace) -> EvalRequest:
    if args.script:
        ep_path = pathlib.Path(args.script)
        if args.shot is not None:
            req = build_take_eval_request(
                ep_path,
                shot_number=args.shot,
                take_uri=video_uri,
                reference_image_uris=args.refs or [],
                viewer_runs=args.viewer_runs,
            )
        else:
            req = build_episode_eval_request(
                ep_path,
                video_uri=video_uri,
                reference_image_uris=args.refs or [],
                viewer_runs=args.viewer_runs,
            )
    else:
        req = EvalRequest(
            video_uri=video_uri,
            mode=args.mode,
            reference_image_uris=args.refs or [],
            viewer_runs=args.viewer_runs,
        )

    if args.rubric:
        req.rubric.extend(_load_rubric_yaml(pathlib.Path(args.rubric)))
    return req


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="video-eval",
        description="Evidence-grounded Video Evaluation Agent on Google Cloud.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_eval = sub.add_parser("evaluate", help="Evaluate a single video (or compare multiple takes).")
    p_eval.add_argument("videos", nargs="+", help="Local path(s) or gs:// URI(s) to evaluate.")
    p_eval.add_argument("--mode", choices=["take", "episode", "general"], default="general")
    p_eval.add_argument("--script", help="Optional Shuden episode JSON spec.")
    p_eval.add_argument("--shot", type=int, default=None, help="Shot number (1-based) when evaluating a take.")
    p_eval.add_argument("--rubric", help="Optional custom YAML rubric file.")
    p_eval.add_argument("--refs", nargs="*", help="Optional reference frame paths or gs:// URIs.")
    p_eval.add_argument("--viewer-runs", type=int, default=3, help="Number of blind viewer persona runs.")
    p_eval.add_argument("--persist-gcp", action="store_true", help="Upload artifacts to GCS and write to BigQuery.")
    p_eval.add_argument("--out-json", help="Write full JSON report to this path.")
    p_eval.add_argument("--out-md", help="Write Markdown summary report to this path.")

    args = parser.parse_args(argv)

    if args.command == "evaluate":
        if len(args.videos) == 1:
            req = _build_request_from_args(args.videos[0], args)
            report = evaluate_video(req, persist_gcp=args.persist_gcp)
            if args.out_json:
                pathlib.Path(args.out_json).write_text(report.model_dump_json(indent=2), encoding="utf-8")
            md = format_report_markdown(report)
            if args.out_md:
                pathlib.Path(args.out_md).write_text(md, encoding="utf-8")
            print(md)
            return 0 if report.verdict == "PASS" else 2

        reqs = [_build_request_from_args(v, args) for v in args.videos]
        comp = evaluate_and_compare_takes(reqs, persist_gcp=args.persist_gcp)
        if args.out_json:
            pathlib.Path(args.out_json).write_text(comp.model_dump_json(indent=2), encoding="utf-8")
        print(json.dumps(comp.model_dump(exclude={"reports"}), indent=2, ensure_ascii=False))
        return 0 if comp.winner_verdict == "PASS" else 2

    return 1


if __name__ == "__main__":
    sys.exit(main())
