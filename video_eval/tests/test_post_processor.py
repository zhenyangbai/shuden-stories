"""Unit tests for Post-Prod Engineer inner-voiceover TTS & Gemini Omni audio extraction."""
from __future__ import annotations

import base64
import pathlib
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT / "agents"), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from shuden_factory.post_processor import (  # noqa: E402
    PostProcessPlan,
    VoiceoverUpdate,
    _fallback_plan,
    _find_ffmpeg,
    _format_ass_text,
    _synth_voiceover_omni,
    _voiceover_stem_name,
)
from web_ui.services import _heuristic_final_gate_route, classify_final_gate_feedback  # noqa: E402


def test_voiceover_stem_name_tts_and_omni() -> None:
    assert _voiceover_stem_name(0, {"voice": "Puck", "engine": "tts"}) == "vo_shot01_Puck.wav"
    assert _voiceover_stem_name(0, {"voice": "Puck"}) == "vo_shot01_Puck.wav"
    assert _voiceover_stem_name(2, {"voice": "Puck", "engine": "omni"}) == "vo_shot03_omni.wav"


def test_fallback_plan_voiceover_tts_and_omni() -> None:
    base = PostProcessPlan()

    p_default = _fallback_plan(
        "change the inner voice to きょう、英語も広東語も、全部ダメだった。",
        base,
        silent_shots=[1, 3],
        available_music_keys=[],
    )
    assert len(p_default.voiceover_updates) == 1
    assert p_default.voiceover_updates[0].shot_number == 1
    assert p_default.voiceover_updates[0].engine == "omni"
    assert p_default.voiceover_updates[0].text == "きょう、英語も広東語も、全部ダメだった。"

    p_tts = _fallback_plan(
        "change shot 3 inner voice using tts to きょう、英語も広東語も、全部ダメだった。",
        base,
        silent_shots=[1, 3],
        available_music_keys=[],
    )
    assert len(p_tts.voiceover_updates) == 1
    assert p_tts.voiceover_updates[0].shot_number == 3
    assert p_tts.voiceover_updates[0].engine == "tts"

    p_omni = _fallback_plan(
        "extract shot 2 inner voice from gemini omni",
        base,
        silent_shots=[1, 3],
        available_music_keys=[],
    )
    assert len(p_omni.voiceover_updates) == 1
    assert p_omni.voiceover_updates[0].shot_number == 2
    assert p_omni.voiceover_updates[0].engine == "omni"

    p_rm = _fallback_plan(
        "remove the inner voiceover on shot 1",
        base,
        silent_shots=[1, 3],
        available_music_keys=[],
    )
    assert len(p_rm.voiceover_updates) == 1
    assert p_rm.voiceover_updates[0].remove is True


def test_heuristic_router_sends_voiceover_and_omni_to_post_process() -> None:
    r1 = _heuristic_final_gate_route("change the inner voice to きょう、英語も広東語も、全部ダメだった。")
    assert r1["action"] == "post_process"

    r2 = _heuristic_final_gate_route("regenerate shot 1 inner voice with gemini omni")
    assert r2["action"] == "post_process"

    r3 = _heuristic_final_gate_route("regenerate starting frame and k0-k4 keyframes")
    assert r3["action"] == "regen_keyframes"
    assert r3["update_spec_first"] is False

    r4 = _heuristic_final_gate_route("change the starting frame to a stopped late-night escalator and regenerate k0-k4")
    assert r4["action"] == "regen_keyframes"
    assert r4["update_spec_first"] is True

    r5 = _heuristic_final_gate_route("update story spec: make shot 3 silent")
    assert r5["action"] == "update_story_spec"

    # Caption / subtitle / backslash fixes route instantaneously to post_process (never update_story_spec or redo_shot)
    r6 = classify_final_gate_feedback('can you fix the extra "\\" in the captions?')
    assert r6["action"] == "post_process"

    r7 = classify_final_gate_feedback("fix the typo in shot 2 caption")
    assert r7["action"] == "post_process"


def test_synth_voiceover_omni_extracts_audio_wav(tmp_path: pathlib.Path) -> None:
    ff = _find_ffmpeg()
    src_mp4 = tmp_path / "dummy_omni.mp4"
    subprocess.run(
        [
            ff, "-y", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=black:s=360x640:d=1.5",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1.5",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000",
            str(src_mp4),
        ],
        check=True,
    )
    b64_mp4 = base64.b64encode(src_mp4.read_bytes()).decode("ascii")

    mock_client = MagicMock()
    mock_client.interactions.create.return_value = SimpleNamespace(
        output_video=SimpleNamespace(data=b64_mp4, uri=None)
    )

    dest = tmp_path / "vo_shot01_omni.wav"
    logs: list[str] = []
    with patch("shuden_factory.post_processor.genai.Client", return_value=mock_client):
        out = _synth_voiceover_omni(
            text="きょう、英語も広東語も、全部ダメだった。",
            style="softly whispering, tired young man",
            character_desc="KOHEI: Japanese man, 30, soft dry voice",
            dest=dest,
            ffmpeg_bin=ff,
            log=logs.append,
        )

    assert out == dest
    assert dest.exists()
    assert dest.stat().st_size > 1000
    assert any("Extracted Gemini Omni inner voiceover audio" in m for m in logs)
    assert mock_client.interactions.create.call_count == 1
    call_kwargs = mock_client.interactions.create.call_args.kwargs
    assert call_kwargs["response_format"]["resolution"] == "360p"


def test_format_ass_text_never_emits_double_backslash_before_newline() -> None:
    s1 = _format_ass_text("THE TRAM\nEp 5 · The Escalator")
    assert s1 == r"THE TRAM\NEp 5 · The Escalator"
    assert r"\\N" not in s1

    s2 = _format_ass_text('"…Oh, the view\'s pretty nice\\\nfrom up here."')
    assert s2 == r'''"…Oh, the view's pretty nice\Nfrom up here."'''
    assert r"\\N" not in s2

    # Curly apostrophe U+2019 (renders full-width in Noto Sans CJK) and accidental contraction space collapse cleanly
    s3 = _format_ass_text("(Kohei, thinking) “I can\u2019t tell her yet…\nthey can' t know.”")
    assert s3 == r'''(Kohei, thinking) "I can't tell her yet…\Nthey can't know."'''
    assert "\u2019" not in s3 and "can' t" not in s3

    # Stray trailing backslash at end of line or end of string is stripped cleanly
    assert _format_ass_text("THE TRAM\\") == "THE TRAM"


def test_pipeline_tts_tries_omni_first_and_falls_back_to_tts(tmp_path: pathlib.Path, monkeypatch) -> None:
    pipeline_dir = ROOT / "pipeline"
    if str(pipeline_dir) not in sys.path:
        sys.path.insert(0, str(pipeline_dir))
    import tts as pipeline_tts

    char_desc = (
        "DAICHI (man): 29-year-old Japanese man. Voice: gentle late-20s Japanese man, low warm Osaka baritone. "
        "YUNA (woman): 28-year-old Japanese woman. Voice: clear, warm late-20s Tokyo woman's alto."
    )
    actor_f, hint_f = pipeline_tts._infer_actor_context("Aoede", "", character_desc=char_desc, caption='(Yuna, thinking) "…"')
    assert "woman" in actor_f
    assert "Tokyo woman's alto" in hint_f

    actor_m, hint_m = pipeline_tts._infer_actor_context("Puck", "", character_desc=char_desc, caption='(Daichi, thinking) "…"')
    assert "man" in actor_m
    assert "Osaka baritone" in hint_m

    # 1. When Omni succeeds, synth() uses synth_omni and never calls synth_tts
    dest_ok = tmp_path / "vo_omni_ok.wav"
    calls: list[str] = []

    def _fake_omni_ok(text, voice, style, dest, **kw):
        calls.append("omni")
        pathlib.Path(dest).write_bytes(b"OMNI_WAV")
        return pathlib.Path(dest)

    def _fake_tts(text, voice, style, dest):
        calls.append("tts")
        pathlib.Path(dest).write_bytes(b"TTS_WAV")
        return pathlib.Path(dest)

    monkeypatch.setattr(pipeline_tts, "synth_omni", _fake_omni_ok)
    monkeypatch.setattr(pipeline_tts, "synth_tts", _fake_tts)
    out1 = pipeline_tts.synth("[softly] 嘘。…まだ行かないで。", "Aoede", None, dest_ok, character_desc=char_desc)
    assert out1.read_bytes() == b"OMNI_WAV"
    assert calls == ["omni"]

    # 2. When Omni raises (e.g. silent clip or API failure), synth() cleanly falls back to synth_tts
    calls.clear()
    dest_fb = tmp_path / "vo_fallback.wav"

    def _fake_omni_fail(*a, **kw):
        calls.append("omni_fail")
        raise RuntimeError("Gemini Omni audio was silent")

    monkeypatch.setattr(pipeline_tts, "synth_omni", _fake_omni_fail)
    out2 = pipeline_tts.synth("[softly] 嘘。…まだ行かないで。", "Aoede", None, dest_fb, character_desc=char_desc)
    assert out2.read_bytes() == b"TTS_WAV"
    assert calls == ["omni_fail", "tts"]
