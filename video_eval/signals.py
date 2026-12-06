"""Deterministic ffmpeg/ffprobe media signal extraction and visual evidence sheet generation."""
from __future__ import annotations

import glob
import json
import math
import pathlib
import re
import subprocess
import tempfile
from typing import Any, Callable

import numpy as np
from PIL import Image, ImageDraw

from .schemas import EvalRequest, MediaSignals, MouthROI, TimeInterval

PluginFn = Callable[[pathlib.Path, EvalRequest], Any]
_DOMAIN_PLUGINS: dict[str, PluginFn] = {}


def register_plugin(name: str, fn: PluginFn) -> None:
    """Register an optional domain-specific deterministic signal plugin."""
    _DOMAIN_PLUGINS[name] = fn


def _run_cmd(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def _parse_fps(rate_str: str) -> float:
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        den_f = float(den)
        return round(float(num) / den_f, 3) if den_f else 0.0
    return round(float(rate_str), 3)


def probe_video(video_path: pathlib.Path) -> dict[str, Any]:
    """Extract exact container, stream, frame count, and EBU R128 loudness metrics."""
    proc = _run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_format",
            "-show_streams",
            "-print_format",
            "json",
            str(video_path),
        ]
    )
    info = json.loads(proc.stdout or "{}")
    streams = info.get("streams", [])
    fmt = info.get("format", {})

    v_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})

    width = int(v_stream.get("width") or 0)
    height = int(v_stream.get("height") or 0)
    fps = _parse_fps(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "0/1")
    duration_s = float(fmt.get("duration") or v_stream.get("duration") or 0.0)

    raw_frames = v_stream.get("nb_read_frames") or v_stream.get("nb_frames")
    frame_count = int(raw_frames) if raw_frames and str(raw_frames).isdigit() else int(round(duration_s * fps))

    gcd = math.gcd(width, height) if width and height else 1
    aspect_ratio = f"{width // gcd}:{height // gcd}" if width and height else ""

    loudness_lufs: float | None = None
    true_peak_db: float | None = None
    if a_stream:
        ebur = _run_cmd(
            [
                "ffmpeg",
                "-hide_banner",
                "-i",
                str(video_path),
                "-af",
                "ebur128=peak=true",
                "-f",
                "null",
                "-",
            ],
            check=False,
        )
        stderr = ebur.stderr or ""
        summary_block = stderr.split("Summary:")[-1] if "Summary:" in stderr else stderr
        m_i_all = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", summary_block)
        m_tp_all = re.findall(r"Peak:\s+(-?\d+(?:\.\d+)?)\s+dBFS", summary_block)
        if m_i_all:
            loudness_lufs = float(m_i_all[-1])
        if m_tp_all:
            true_peak_db = float(m_tp_all[-1])

    return {
        "duration_s": round(duration_s, 3),
        "fps": fps,
        "frame_count": frame_count,
        "width": width,
        "height": height,
        "aspect_ratio": aspect_ratio,
        "video_codec": str(v_stream.get("codec_name") or ""),
        "audio_codec": str(a_stream.get("codec_name") or ""),
        "audio_sample_rate": int(a_stream.get("sample_rate") or 0),
        "loudness_lufs": loudness_lufs,
        "true_peak_db": true_peak_db,
    }


def _parse_intervals(
    stderr: str, start_pattern: str, end_pattern: str, duration_s: float
) -> list[TimeInterval]:
    starts = [float(m.group(1)) for m in re.finditer(start_pattern, stderr)]
    ends = [float(m.group(1)) for m in re.finditer(end_pattern, stderr)]
    intervals: list[TimeInterval] = []
    for idx, s in enumerate(starts):
        e = ends[idx] if idx < len(ends) else duration_s
        if e >= s:
            intervals.append(TimeInterval(start_s=round(s, 3), end_s=round(e, 3)))
    return intervals


def _invert_intervals(silences: list[TimeInterval], duration_s: float) -> list[TimeInterval]:
    if duration_s <= 0:
        return []
    if not silences:
        return [TimeInterval(start_s=0.0, end_s=round(duration_s, 3))]
    speech: list[TimeInterval] = []
    cursor = 0.0
    for iv in sorted(silences, key=lambda x: x.start_s):
        if iv.start_s > cursor + 0.05:
            speech.append(TimeInterval(start_s=round(cursor, 3), end_s=round(iv.start_s, 3)))
        cursor = max(cursor, iv.end_s)
    if duration_s > cursor + 0.05:
        speech.append(TimeInterval(start_s=round(cursor, 3), end_s=round(duration_s, 3)))
    return speech


def detect_temporal_anomalies(
    video_path: pathlib.Path,
    duration_s: float,
    *,
    scene_threshold: float = 0.32,
) -> dict[str, Any]:
    """Run silencedetect, freezedetect, blackdetect, and scene-cut detection."""
    # 1. Speech/silence intervals (bandpass 300-3000Hz for vocal clarity)
    sil_proc = _run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(video_path),
            "-vn",
            "-af",
            "highpass=f=300,lowpass=f=3000,silencedetect=n=-30dB:d=0.3",
            "-f",
            "null",
            "-",
        ],
        check=False,
    )
    silence_intervals = _parse_intervals(
        sil_proc.stderr or "",
        r"silence_start:\s*([0-9.]+)",
        r"silence_end:\s*([0-9.]+)",
        duration_s,
    )
    speech_intervals = _invert_intervals(silence_intervals, duration_s)

    # 2. Freeze & black frames
    vf_proc = _run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(video_path),
            "-an",
            "-vf",
            "freezedetect=n=-60dB:d=0.5,blackdetect=d=0.15:pix_th=0.10",
            "-f",
            "null",
            "-",
        ],
        check=False,
    )
    vf_err = vf_proc.stderr or ""
    freeze_intervals = _parse_intervals(
        vf_err,
        r"freeze_start:\s*([0-9.]+)",
        r"freeze_end:\s*([0-9.]+)",
        duration_s,
    )
    black_intervals = _parse_intervals(
        vf_err,
        r"black_start:([0-9.]+)",
        r"black_end:([0-9.]+)",
        duration_s,
    )

    # 3. Scene-change timestamps (catches unintended cuts or abrupt reframing)
    sc_proc = _run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(video_path),
            "-an",
            "-vf",
            f"select='gt(scene,{scene_threshold})',showinfo",
            "-f",
            "null",
            "-",
        ],
        check=False,
    )
    scene_cuts = sorted(
        {
            round(float(m.group(1)), 3)
            for m in re.finditer(r"pts_time:([0-9.]+)", sc_proc.stderr or "")
            if float(m.group(1)) > 0.1
        }
    )

    return {
        "silence_intervals": silence_intervals,
        "speech_intervals": speech_intervals,
        "freeze_intervals": freeze_intervals,
        "black_intervals": black_intervals,
        "scene_cut_timestamps": scene_cuts,
    }


def _tile_images(
    frames: list[tuple[Image.Image, str]],
    out_path: pathlib.Path,
    *,
    cols: int = 8,
    thumb_width: int = 240,
) -> pathlib.Path | None:
    """Stitch labeled PIL images into a clean grid JPEG (no ffmpeg libfreetype dependency)."""
    if not frames:
        return None
    sample_w, sample_h = frames[0][0].size
    scale = thumb_width / max(sample_w, 1)
    thumb_h = max(int(round(sample_h * scale)), 1)
    cols = max(1, min(cols, len(frames)))
    rows = math.ceil(len(frames) / cols)

    canvas = Image.new("RGB", (cols * thumb_width, rows * thumb_h), (15, 17, 22))
    draw = ImageDraw.Draw(canvas)

    for idx, (img, label) in enumerate(frames):
        resized = img.resize((thumb_width, thumb_h), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        x0, y0 = c * thumb_width, r * thumb_h
        canvas.paste(resized, (x0, y0))
        if label:
            badge_w = min(thumb_width - 4, max(44, len(label) * 7 + 10))
            draw.rectangle([x0 + 2, y0 + 2, x0 + 2 + badge_w, y0 + 18], fill=(0, 0, 0))
            draw.text((x0 + 6, y0 + 4), label, fill=(255, 235, 90))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out_path), format="JPEG", quality=88)
    return out_path


def generate_contact_sheet(
    video_path: pathlib.Path,
    out_path: pathlib.Path,
    *,
    fps: float = 2.0,
    max_frames: int = 48,
    duration_s: float = 0.0,
) -> pathlib.Path | None:
    """Create a timestamped overview contact sheet of the video."""
    eff_fps = fps
    if duration_s > 0 and duration_s * eff_fps > max_frames:
        eff_fps = max(0.5, max_frames / duration_s)

    with tempfile.TemporaryDirectory() as tmp:
        _run_cmd(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(video_path),
                "-vf",
                f"fps={eff_fps:.3f}",
                f"{tmp}/f_%04d.jpg",
            ]
        )
        paths = sorted(glob.glob(f"{tmp}/f_*.jpg"))[:max_frames]
        frames: list[tuple[Image.Image, str]] = []
        for idx, p in enumerate(paths):
            t_s = idx / eff_fps
            frames.append((Image.open(p).convert("RGB"), f"{t_s:05.2f}s"))
        return _tile_images(frames, out_path, cols=8, thumb_width=220)


def generate_mouth_strip(
    video_path: pathlib.Path,
    out_path: pathlib.Path,
    *,
    width: int,
    height: int,
    mouth_rois: list[MouthROI] | None = None,
    fps: float = 4.0,
    max_frames_per_roi: int = 32,
) -> pathlib.Path | None:
    """Create a high-FPS (4 fps) mouth/face crop strip for lip-sync & silent-lips QA."""
    rois = list(mouth_rois or [])
    if not rois and width > 0 and height > 0:
        # Default upper-center face/mouth region heuristic for vertical or landscape framing
        crop_w = max(120, int(width * 0.42))
        crop_h = max(90, int(height * 0.22))
        crop_x = max(0, (width - crop_w) // 2)
        crop_y = max(0, int(height * 0.22))
        rois = [MouthROI(label="center", x=crop_x, y=crop_y, width=crop_w, height=crop_h)]

    if not rois:
        return None

    rows_imgs: list[Image.Image] = []
    with tempfile.TemporaryDirectory() as tmp:
        for roi_idx, roi in enumerate(rois):
            # Clamp ROI to frame bounds
            x = min(max(0, roi.x), max(0, width - 16))
            y = min(max(0, roi.y), max(0, height - 16))
            w = min(roi.width, max(16, width - x))
            h = min(roi.height, max(16, height - y))
            roi_dir = pathlib.Path(tmp) / f"roi_{roi_idx}"
            roi_dir.mkdir(parents=True, exist_ok=True)
            _run_cmd(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    str(video_path),
                    "-vf",
                    f"fps={fps:.2f},crop={w}:{h}:{x}:{y}",
                    f"{roi_dir}/m_%04d.jpg",
                ]
            )
            paths = sorted(roi_dir.glob("m_*.jpg"))[:max_frames_per_roi]
            frames = [
                (Image.open(p).convert("RGB"), f"{roi.label} {idx / fps:.2f}s")
                for idx, p in enumerate(paths)
            ]
            strip_path = roi_dir / "strip.jpg"
            tiled = _tile_images(frames, strip_path, cols=8, thumb_width=180)
            if tiled:
                rows_imgs.append(Image.open(tiled).convert("RGB"))

    if not rows_imgs:
        return None

    max_w = max(im.width for im in rows_imgs)
    total_h = sum(im.height for im in rows_imgs)
    stacked = Image.new("RGB", (max_w, total_h), (15, 17, 22))
    y_off = 0
    for im in rows_imgs:
        stacked.paste(im, (0, y_off))
        y_off += im.height
    out_path.parent.mkdir(parents=True, exist_ok=True)
    stacked.save(str(out_path), format="JPEG", quality=88)
    return out_path


def generate_boundary_strip(
    video_path: pathlib.Path,
    out_path: pathlib.Path,
    *,
    cut_timestamps: list[float],
    duration_s: float,
) -> pathlib.Path | None:
    """Extract before/after frames around each expected shot boundary for continuity QA."""
    valid_cuts = [t for t in cut_timestamps if 0.2 < t < max(0.0, duration_s - 0.2)]
    if not valid_cuts:
        return None

    offsets = (-0.12, -0.04, 0.04, 0.12)
    frames: list[tuple[Image.Image, str]] = []
    with tempfile.TemporaryDirectory() as tmp:
        for cut_idx, cut_t in enumerate(valid_cuts):
            for off_idx, off in enumerate(offsets):
                ts = max(0.0, min(duration_s - 0.01, cut_t + off))
                frame_file = pathlib.Path(tmp) / f"c{cut_idx}_{off_idx}.jpg"
                proc = _run_cmd(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-y",
                        "-ss",
                        f"{ts:.3f}",
                        "-i",
                        str(video_path),
                        "-frames:v",
                        "1",
                        str(frame_file),
                    ],
                    check=False,
                )
                if proc.returncode == 0 and frame_file.exists():
                    sign = "+" if off > 0 else ""
                    frames.append((Image.open(frame_file).convert("RGB"), f"cut@{cut_t:.1f}s {sign}{off:.2f}"))

    return _tile_images(frames, out_path, cols=4, thumb_width=240)


def extract_frame_strip(
    video_path: pathlib.Path,
    start_s: float,
    end_s: float,
    out_path: pathlib.Path,
    *,
    fps: float = 8.0,
    crop_box: tuple[int, int, int, int] | None = None,
    max_frames: int = 24,
) -> pathlib.Path | None:
    """On-demand zoom tool: extract a high-FPS (optionally cropped) strip for [start_s, end_s]."""
    start_s = max(0.0, start_s)
    span = max(0.25, end_s - start_s)
    eff_fps = min(fps, max_frames / span)
    vf_parts = [f"fps={eff_fps:.3f}"]
    if crop_box is not None:
        x, y, w, h = crop_box
        vf_parts.append(f"crop={w}:{h}:{x}:{y}")

    with tempfile.TemporaryDirectory() as tmp:
        _run_cmd(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                f"{start_s:.3f}",
                "-t",
                f"{span:.3f}",
                "-i",
                str(video_path),
                "-vf",
                ",".join(vf_parts),
                f"{tmp}/z_%04d.jpg",
            ]
        )
        paths = sorted(glob.glob(f"{tmp}/z_*.jpg"))[:max_frames]
        frames = [
            (Image.open(p).convert("RGB"), f"{start_s + idx / eff_fps:05.2f}s")
            for idx, p in enumerate(paths)
        ]
        return _tile_images(frames, out_path, cols=6, thumb_width=260)


def _shuden_pole_direction_plugin(video_path: pathlib.Path, _req: EvalRequest) -> dict[str, Any]:
    """Detect horizontal scenery/pole motion direction in a train window strip (standalone dirs.py)."""
    with tempfile.TemporaryDirectory() as tmp:
        proc = _run_cmd(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-i",
                str(video_path),
                "-vf",
                "fps=12,crop=min(560\\,iw):min(420\\,ih):min(120\\,max(0\\,iw-560)):min(400\\,max(0\\,ih-420)),format=gray",
                f"{tmp}/f_%03d.png",
            ],
            check=False,
        )
        paths = sorted(glob.glob(f"{tmp}/*.png"))
        if proc.returncode != 0 or len(paths) < 4:
            return {"directions": [], "note": "insufficient frames"}

        arr = np.stack([np.asarray(Image.open(p), dtype=float) for p in paths])
        diff = np.abs(arr - np.median(arr, axis=0))
        xs: list[int | None] = []
        for frame_diff in diff:
            col_sum = frame_diff.sum(axis=0)
            xs.append(int(col_sum.argmax()) if col_sum.max() > col_sum.mean() * 6 and col_sum.max() > 2000 else None)

        runs: list[list[int]] = []
        cur: list[int] = []
        for a, b in zip(xs, xs[1:]):
            if a is not None and b is not None and 40 < abs(b - a) < 200 and (not cur or np.sign(b - a) == np.sign(cur[-1])):
                cur.append(b - a)
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = [b - a] if (a is not None and b is not None and 40 < abs(b - a) < 200) else []
        if len(cur) >= 2:
            runs.append(cur)

        directions = ["L->R" if r[0] > 0 else "R->L" for r in runs]
        return {"directions": directions, "run_count": len(runs)}


register_plugin("shuden_pole_direction", _shuden_pole_direction_plugin)


def extract_all_signals(
    video_path: pathlib.Path,
    request: EvalRequest,
    out_dir: pathlib.Path,
) -> MediaSignals:
    """Run all deterministic probes, anomaly detectors, evidence sheets, and domain plugins."""
    out_dir.mkdir(parents=True, exist_ok=True)
    probe = probe_video(video_path)
    anomalies = detect_temporal_anomalies(video_path, duration_s=probe["duration_s"])

    contact_sheet = generate_contact_sheet(
        video_path,
        out_dir / "contact_sheet.jpg",
        fps=2.0,
        duration_s=probe["duration_s"],
    )
    mouth_strip = generate_mouth_strip(
        video_path,
        out_dir / "mouth_strip.jpg",
        width=probe["width"],
        height=probe["height"],
        mouth_rois=request.mouth_rois,
        fps=4.0,
    )
    boundary_strip = generate_boundary_strip(
        video_path,
        out_dir / "boundary_strip.jpg",
        cut_timestamps=request.expected_cut_timestamps,
        duration_s=probe["duration_s"],
    )

    plugin_outputs: dict[str, Any] = {}
    for plugin_name in request.domain_plugins:
        fn = _DOMAIN_PLUGINS.get(plugin_name)
        if fn is not None:
            try:
                plugin_outputs[plugin_name] = fn(video_path, request)
            except Exception as exc:  # noqa: BLE001
                plugin_outputs[plugin_name] = {"error": str(exc)}

    return MediaSignals(
        **probe,
        **anomalies,
        contact_sheet_uri=str(contact_sheet) if contact_sheet else None,
        mouth_strip_uri=str(mouth_strip) if mouth_strip else None,
        boundary_strip_uri=str(boundary_strip) if boundary_strip else None,
        plugin_outputs=plugin_outputs,
    )
