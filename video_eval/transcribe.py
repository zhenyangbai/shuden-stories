"""Dedicated verbatim speech-to-text using gemini-3.5-transcribe + script alignment."""
from __future__ import annotations

import json
import pathlib
import subprocess
import tempfile
from difflib import SequenceMatcher

from google.genai import types

from .config import EvalConfig, get_genai_client, load_config
from .schemas import EvalRequest, TranscriptReport, TranscriptSegment


def extract_audio_wav(video_path: pathlib.Path, out_wav: pathlib.Path) -> pathlib.Path | None:
    """Extract 16kHz mono WAV audio from a video file for high-accuracy ASR."""
    proc = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size < 100:
        return None
    return out_wav


def _normalize_text(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def check_script_alignment(
    transcript: TranscriptReport,
    request: EvalRequest,
) -> list[str]:
    """Compare verbatim transcript against expected script beats."""
    issues: list[str] = []
    if not request.script_beats:
        return issues

    full_norm = _normalize_text(transcript.full_text)
    for beat in request.script_beats:
        expected = (beat.expected_dialogue or "").strip()
        if not expected:
            # Check if unexpected speech happened during a silent beat
            if beat.silent_lips:
                overlapping = [
                    seg.text
                    for seg in transcript.segments
                    if seg.end_s > beat.start_s + 0.15 and seg.start_s < beat.end_s - 0.15 and seg.text.strip()
                ]
                if overlapping:
                    issues.append(
                        f"Shot {beat.shot_number} ({beat.start_s:.1f}-{beat.end_s:.1f}s) is marked silent/no-dialogue "
                        f"but speech was heard: {' | '.join(overlapping)}"
                    )
            continue

        exp_norm = _normalize_text(expected)
        if not exp_norm:
            continue

        # Check window segments first, then fall back to full transcript similarity
        window_text = " ".join(
            seg.text
            for seg in transcript.segments
            if seg.end_s >= beat.start_s - 0.8 and seg.start_s <= beat.end_s + 0.8
        )
        win_norm = _normalize_text(window_text)
        ratio = max(
            SequenceMatcher(None, exp_norm, win_norm).ratio() if win_norm else 0.0,
            SequenceMatcher(None, exp_norm, full_norm).ratio() if full_norm else 0.0,
        )
        if ratio < 0.65:
            issues.append(
                f"Shot {beat.shot_number} ({beat.start_s:.1f}-{beat.end_s:.1f}s) dialogue mismatch "
                f"(similarity={ratio:.2f}): expected={expected!r}, heard={window_text or transcript.full_text!r}"
            )
    return issues


def transcribe_video(
    video_path: pathlib.Path,
    request: EvalRequest,
    cfg: EvalConfig | None = None,
) -> TranscriptReport:
    """Transcribe video audio verbatim with timestamps using gemini-3.5-transcribe."""
    cfg = cfg or load_config()
    languages = sorted({b.language for b in request.script_beats if b.language}) or ["ja", "en"]
    lang_hint = ", ".join(languages)

    with tempfile.TemporaryDirectory() as tmp:
        wav_path = extract_audio_wav(video_path, pathlib.Path(tmp) / "audio.wav")
        if wav_path is None:
            return TranscriptReport(
                full_text="",
                language=languages[0],
                segments=[],
                script_alignment_issues=["No audio track detected in video."],
                model_used="none",
            )

        audio_bytes = wav_path.read_bytes()

    prompt = (
        f"Transcribe all spoken dialogue verbatim (do not paraphrase, do not drop filler or ad-libbed words). "
        f"Primary language hint: {lang_hint}. "
        'Reply ONLY with JSON: {"language": "...", "full_text": "...", '
        '"segments": [{"start_s": 0.0, "end_s": 2.5, "text": "...", "speaker_hint": "female|male|unknown"}]}'
    )

    client = get_genai_client(cfg)
    audio_part = types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")

    models_to_try = [cfg.transcribe_model, cfg.fast_model]
    last_err: Exception | None = None
    for model_name in dict.fromkeys(models_to_try):
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=[audio_part, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.0,
                ),
            )
            data = json.loads(resp.text or "{}")
            segments = [
                TranscriptSegment(
                    start_s=float(s.get("start_s", 0.0)),
                    end_s=float(s.get("end_s", 0.0)),
                    text=str(s.get("text", "")),
                    speaker_hint=s.get("speaker_hint"),
                )
                for s in data.get("segments", [])
            ]
            report = TranscriptReport(
                full_text=str(data.get("full_text") or " ".join(s.text for s in segments)).strip(),
                language=str(data.get("language") or languages[0]),
                segments=segments,
                model_used=model_name,
            )
            report.script_alignment_issues = check_script_alignment(report, request)
            return report
        except Exception as exc:  # noqa: BLE001
            last_err = exc

    return TranscriptReport(
        full_text="",
        language=languages[0],
        segments=[],
        script_alignment_issues=[f"Transcription failed: {last_err}"],
        model_used="failed",
    )
