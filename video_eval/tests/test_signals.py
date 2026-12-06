"""Tests for deterministic ffmpeg/ffprobe media signal extraction and visual evidence sheets."""
from __future__ import annotations

import pathlib
import subprocess

from PIL import Image

from video_eval.schemas import EvalRequest, MouthROI
from video_eval.signals import (
    detect_temporal_anomalies,
    extract_all_signals,
    extract_frame_strip,
    probe_video,
)


def _make_synthetic_video(out_path: pathlib.Path) -> pathlib.Path:
    """Create a 4s 24fps MP4 with a hard scene cut at 2.0s and a silence gap from 1.5s–2.8s."""
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=blue:s=360x640:r=24:d=2",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=360x640:r=24:d=2",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:duration=1.5",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=44100:cl=mono:d=1.3",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=660:duration=1.2",
        "-filter_complex",
        "[0:v][1:v]concat=n=2:v=1:a=0[v];[2:a][3:a][4:a]concat=n=3:v=0:a=1[a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    return out_path


def test_probe_anomalies_and_evidence_sheets(tmp_path: pathlib.Path) -> None:
    vid = _make_synthetic_video(tmp_path / "synthetic.mp4")

    probe = probe_video(vid)
    assert probe["width"] == 360
    assert probe["height"] == 640
    assert probe["aspect_ratio"] == "9:16"
    assert abs(probe["fps"] - 24.0) < 0.5
    assert 90 <= probe["frame_count"] <= 102
    assert probe["loudness_lufs"] is not None

    anomalies = detect_temporal_anomalies(vid, duration_s=probe["duration_s"])
    assert len(anomalies["silence_intervals"]) >= 1
    assert any(abs(t - 2.0) <= 0.25 for t in anomalies["scene_cut_timestamps"])

    req = EvalRequest(
        video_uri=str(vid),
        mode="episode",
        expected_cut_timestamps=[2.0],
        mouth_rois=[MouthROI(label="subject", x=80, y=140, width=160, height=120)],
    )
    ev_dir = tmp_path / "evidence"
    signals = extract_all_signals(vid, req, ev_dir)

    assert signals.contact_sheet_uri and pathlib.Path(signals.contact_sheet_uri).exists()
    assert signals.mouth_strip_uri and pathlib.Path(signals.mouth_strip_uri).exists()
    assert signals.boundary_strip_uri and pathlib.Path(signals.boundary_strip_uri).exists()

    # Verify generated images are valid JPEGs
    for uri in (signals.contact_sheet_uri, signals.mouth_strip_uri, signals.boundary_strip_uri):
        with Image.open(uri) as im:
            assert im.width > 100 and im.height > 50

    # Verify on-demand zoom strip extraction
    zoom_out = extract_frame_strip(vid, 1.5, 2.5, ev_dir / "zoom.jpg", fps=8.0, crop_box=(60, 100, 200, 200))
    assert zoom_out and zoom_out.exists()


def test_probe_ebur128_parses_summary_not_leading_silence(tmp_path: pathlib.Path) -> None:
    """Video starting with 0.6s of silence followed by speech-level tone must report Summary LUFS, not -70.0 LUFS."""
    vid = tmp_path / "leading_silence.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=black:s=360x640:r=24:d=2.6",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=0.6",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=2.0",
            "-filter_complex", "[1:a][2:a]concat=n=2:v=0:a=1[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(vid),
        ],
        check=True,
    )
    probe = probe_video(vid)
    assert probe["loudness_lufs"] is not None
    assert probe["loudness_lufs"] > -35.0
