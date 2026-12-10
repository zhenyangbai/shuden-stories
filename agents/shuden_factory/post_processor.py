"""AI-guided Post-Production Mixer & Finishing Pass for FINAL_GATE episodes.

Interprets natural-language Director notes (e.g. "reduce the sound of the background
and increase the music", "duck music under dialogue", "mute ambient sound in shot 4",
"boost voice clarity", "warmer grade", or "reset mix") with Gemini 4 Neon and remixes
from pristine GCS stems (`shot01..0N.mp4` / `_nomusic.mp4` + `_music.mp3` + `voiceovers/`)
plus captions & hook in seconds—without re-rendering video or Lyria tracks.
"""
from __future__ import annotations

import array
import base64
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from typing import Any, Callable, Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .config import BQ_DATASET, DIRECTOR_MODEL, GCS_BUCKET, PROJECT_ID

TTS_MODELS = (
    "gemini-3.8-flash-tts",
    "gemini-3.1-flash-tts-preview",
    "gemini-2.5-flash-tts",
    "gemini-2.5-pro-tts",
)
OMNI_MODEL = os.environ.get("OMNI_MODEL", "gemini-omni-1.2-flash")


class VoiceoverUpdate(BaseModel):
    shot_number: int = Field(ge=1, le=12)
    text: str = Field(
        default="",
        description="Exact Japanese inner-voiceover line to synthesize. Leave empty to keep existing text when only changing engine, voice, timing, or gain.",
    )
    engine: Literal["tts", "omni"] = Field(
        default="omni",
        description="'omni' (Gemini Omni 1.2 Flash audio extraction, default primary inner voice with automatic TTS fallback) or 'tts' (Gemini TTS, only when the Director explicitly asks for TTS instead of Omni).",
    )
    voice: str = Field(
        default="",
        description="Optional Gemini TTS prebuilt voice name (e.g. Puck, Leda, Charon, Kore, Aoede). Leave empty to keep existing.",
    )
    style: str = Field(
        default="",
        description="Optional short delivery style note (e.g. 'softly whispering, tired young man'). Leave empty to keep existing.",
    )
    at: float | None = Field(
        default=None,
        description="Optional start offset in seconds within the shot. Leave null to keep existing.",
    )
    gain: float | None = Field(
        default=None,
        description="Optional voiceover stem gain multiplier (typical 1.4–2.2). Leave null to keep existing.",
    )
    caption_en: str = Field(
        default="",
        description="Optional updated English subtitle text ONLY if the Director explicitly asked to change the subtitle/meaning.",
    )
    remove: bool = Field(
        default=False,
        description="Set true ONLY if the Director explicitly asks to remove or mute the inner voiceover on this shot.",
    )


class CaptionUpdate(BaseModel):
    shot_number: int = Field(ge=1, le=12)
    caption: str = Field(
        default="",
        description="Updated English subtitle text for this shot (use '\\n' for natural 2-line breaks). Populate ONLY when the Director explicitly asks to change subtitle wording.",
    )


class PostProcessPlan(BaseModel):
    reset_to_default: bool = False
    music_volume: float = Field(default=0.28, ge=0.0, le=1.5)
    music_option_key: str = ""
    shot_volume: float = Field(default=1.0, ge=0.0, le=2.5)
    per_shot_volume: dict[str, float] = Field(default_factory=dict)
    bg_denoise_db: float = Field(default=0.0, ge=0.0, le=30.0)
    highpass_hz: int = Field(default=0, ge=0, le=350)
    lowpass_hz: int = Field(default=0, ge=0, le=18000)
    dialogue_boost_db: float = Field(default=0.0, ge=-6.0, le=10.0)
    voiceover_volume: float = Field(default=1.0, ge=0.0, le=2.5)
    duck_music_under_speech: bool = False
    normalize_loudness: bool = False
    video_brightness: float = Field(default=0.0, ge=-0.25, le=0.25)
    video_contrast: float = Field(default=1.0, ge=0.7, le=1.4)
    video_saturation: float = Field(default=1.0, ge=0.5, le=1.6)
    color_temp_k: int = Field(default=0, ge=0, le=10000)
    hook_text_override: str = ""
    caption_updates: list[CaptionUpdate] = Field(default_factory=list)
    voiceover_updates: list[VoiceoverUpdate] = Field(default_factory=list)
    summary: str = ""


def _find_ffmpeg() -> str:
    for cand in (
        os.environ.get("HR_FFMPEG"),
        "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
        "/usr/local/opt/ffmpeg-full/bin/ffmpeg",
        shutil.which("ffmpeg"),
    ):
        if cand and pathlib.Path(cand).exists():
            try:
                out = subprocess.run([cand, "-hide_banner", "-filters"], capture_output=True, text=True, check=False).stdout
                if " subtitles " in out:
                    return cand
            except Exception:
                continue
    return shutil.which("ffmpeg") or "ffmpeg"


def _ass_font(mac_font: str = "Arial", linux_font: str = "Noto Sans CJK JP") -> str:
    if sys.platform == "darwin":
        return mac_font
    for p in (
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ):
        if pathlib.Path(p).exists():
            return linux_font
    return mac_font


def _ffprobe_duration(path: pathlib.Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    return float((out or "").strip() or 0.0)


def _has_audio_stream(path: pathlib.Path) -> bool:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    return bool((out or "").strip())


def _extract_json_obj(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.S)
    if m:
        raw = m.group(1)
    else:
        s = raw.find("{")
        e = raw.rfind("}")
        if s != -1 and e != -1 and e > s:
            raw = raw[s : e + 1]
    return json.loads(raw)


def _fallback_plan(
    instruction: str,
    base_plan: PostProcessPlan,
    silent_shots: list[int],
    available_music_keys: list[str],
) -> PostProcessPlan:
    low = instruction.lower()
    if any(w in low for w in ("reset", "default mix", "original mix", "clear post")):
        return PostProcessPlan(
            reset_to_default=True,
            music_volume=0.28,
            summary="Reset all post-processing & audio mix levels back to default (music vol 0.28).",
        )

    plan = base_plan.model_copy(deep=True)
    changes: list[str] = []

    # Explicit music volume number e.g. "music to 0.42" or "music volume 45%"
    m_vol = re.search(r"music(?:\s+volume|\s+vol|\s+level)?\s*(?:to|=|at)?\s*(0?\.\d+|1\.\d+|\d{1,3}%)", low)
    if m_vol:
        val_str = m_vol.group(1)
        val = float(val_str[:-1]) / 100.0 if val_str.endswith("%") else float(val_str)
        plan.music_volume = round(max(0.0, min(1.2, val)), 2)
        changes.append(f"music vol → {plan.music_volume:.2f}")
    elif any(k in low for k in ("increase music", "louder music", "more music", "raise music", "boost music", "music up", "increase the sound of the music", "music louder")):
        bump = 0.16 if any(w in low for w in ("much", "lot", "way")) else 0.10
        plan.music_volume = round(min(1.0, plan.music_volume + bump), 2)
        changes.append(f"music vol → {plan.music_volume:.2f}")
    elif any(k in low for k in ("reduce music", "lower music", "quieter music", "less music", "music down", "softer music", "music quieter")):
        drop = 0.12 if any(w in low for w in ("much", "lot", "way")) else 0.08
        plan.music_volume = round(max(0.04, plan.music_volume - drop), 2)
        changes.append(f"music vol → {plan.music_volume:.2f}")
    elif "mute music" in low or "no music" in low:
        plan.music_volume = 0.0
        changes.append("muted music")

    for mk in available_music_keys:
        if mk.lower() in low:
            plan.music_option_key = mk
            changes.append(f"switched score → {mk}")
            break

    # Background / ambient noise reduction
    if any(k in low for k in ("background", "ambient", "ambience", "noise", "tram sound", "rain sound", "cafe sound", "street sound", "rumble", "hiss")):
        if any(k in low for k in ("reduce", "lower", "quieter", "less", "remove", "clean", "suppress", "cut", "soften", "down")):
            plan.bg_denoise_db = max(plan.bg_denoise_db, 16.0 if "much" in low or "lot" in low else 12.0)
            plan.highpass_hz = max(plan.highpass_hz, 140)
            plan.lowpass_hz = plan.lowpass_hz or 9000
            plan.dialogue_boost_db = max(plan.dialogue_boost_db, 2.5)
            plan.shot_volume = round(min(plan.shot_volume, 0.85), 2)
            for sn in silent_shots:
                plan.per_shot_volume.setdefault(str(sn), 0.5)
            changes.append(f"bg noise reduction -{plan.bg_denoise_db:.0f} dB + 140 Hz rumble cut + quieter silent shots")
        elif any(k in low for k in ("increase", "louder", "more", "boost", "up")):
            plan.bg_denoise_db = 0.0
            plan.shot_volume = round(min(1.8, plan.shot_volume + 0.25), 2)
            changes.append(f"shot/ambience vol → {plan.shot_volume:.2f}")

    # Per-shot volume e.g. "mute shot 4" or "reduce shot 2 sound"
    for m_sh in re.finditer(r"shot\s*(\d)\b", low):
        sn_str = m_sh.group(1)
        window = low[max(0, m_sh.start() - 28) : min(len(low), m_sh.end() + 36)]
        if "mute" in window:
            plan.per_shot_volume[sn_str] = 0.0
            changes.append(f"muted Shot {sn_str} audio")
        elif any(w in window for w in ("reduce", "lower", "quieter", "soft")):
            plan.per_shot_volume[sn_str] = 0.45
            changes.append(f"Shot {sn_str} audio → 0.45x")
        elif any(w in window for w in ("louder", "boost", "increase")):
            plan.per_shot_volume[sn_str] = 1.35
            changes.append(f"Shot {sn_str} audio → 1.35x")

    if any(k in low for k in ("louder dialogue", "clearer dialogue", "boost voice", "louder voice", "speech clearer", "hear dialogue")):
        plan.dialogue_boost_db = max(plan.dialogue_boost_db + 3.0, 4.0)
        changes.append(f"vocal clarity +{plan.dialogue_boost_db:.1f} dB")

    if "duck" in low or "sidechain" in low:
        plan.duck_music_under_speech = True
        changes.append("enabled music ducking under dialogue")

    if "normalize" in low or "lufs" in low:
        plan.normalize_loudness = True
        changes.append("enabled -15 LUFS loudness normalization")

    if "warmer" in low:
        plan.color_temp_k = 5600
        changes.append("warmer 5600K grade")
    elif "cooler" in low:
        plan.color_temp_k = 7400
        changes.append("cooler 7400K grade")
    if "brighter" in low:
        plan.video_brightness = round(min(0.15, plan.video_brightness + 0.05), 2)
        changes.append(f"brightness +{plan.video_brightness:.2f}")
    elif "darker" in low:
        plan.video_brightness = round(max(-0.15, plan.video_brightness - 0.05), 2)
        changes.append(f"brightness {plan.video_brightness:.2f}")

    # Inner voiceover regeneration / engine switch fallback (defaults to Gemini Omni first, falling back to TTS)
    if any(k in low for k in ("inner voice", "voiceover", "voice-over", "inner thought", "monologue")):
        engine: Literal["tts", "omni"] = "tts" if ("tts" in low and "omni" not in low) else "omni"
        m_sn = re.search(r"shot\s*#?(\d)\b", low)
        sn = int(m_sn.group(1)) if m_sn else 1
        m_txt = re.search(r"(?:to|line|text|say)\s*[:：]?\s*[「\"']?([^\"'」\n]+)[」\"']?", instruction, re.I)
        new_txt = m_txt.group(1).strip() if m_txt else ""
        # Strip trailing engine clause if captured e.g. "... using gemini omni"
        new_txt = re.sub(r"\s*(?:using|with|via|from)\s+(?:gemini\s+)?(?:omni|tts).*$", "", new_txt, flags=re.I).strip()
        if any(w in low for w in ("remove", "delete", "no inner voice", "mute inner voice")):
            plan.voiceover_updates = [VoiceoverUpdate(shot_number=sn, remove=True)]
            changes.append(f"removed Shot {sn} inner voiceover")
        elif new_txt or "omni" in low or "tts" in low or any(w in low for w in ("regen", "re-record", "redo", "change", "update", "extract")):
            plan.voiceover_updates = [VoiceoverUpdate(shot_number=sn, text=new_txt, engine=engine)]
            changes.append(f"regenerated Shot {sn} inner voiceover via {engine.upper()}")

    if any(k in low for k in ("caption", "subtitle", "backslash", "apostrophe", "re-burn", "reburn")):
        changes.append("re-burned normalized subtitles & hook overlay")

    plan.summary = "Applied post-mix: " + (", ".join(changes) if changes else instruction.strip())
    return plan


def _synth_voiceover_tts(
    *,
    text: str,
    voice: str,
    style: str,
    dest: pathlib.Path,
    log: Callable[[str], None],
) -> pathlib.Path:
    """Synthesize a clean Japanese inner-voiceover WAV via Gemini TTS on Vertex AI."""
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Cannot synthesize empty voiceover text.")

    # Never prepend long English bracketed descriptions inline — Gemini TTS may translate & read them aloud.
    short_tag = "[softly whispering]"
    if style and style.startswith("[") and len(style) <= 32:
        short_tag = style
    sys_style = (
        style.strip("[] ").strip()
        if style and not style.startswith("[")
        else "Speak softly and clearly in natural Japanese as an intimate inner thought. Speak ONLY the exact Japanese text provided and nothing else."
    )

    attempts: list[tuple[str, str | None]] = [
        (f"{short_tag} {clean_text}", None),
        (clean_text, sys_style),
    ]
    max_secs = 2.0 + 0.42 * len(clean_text)
    last_err: Exception | None = None

    for loc in ("global", "us-central1"):
        client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
        for model_name in TTS_MODELS:
            for prompt, sysi in attempts:
                try:
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=sysi,
                            response_modalities=["AUDIO"],
                            speech_config=types.SpeechConfig(
                                voice_config=types.VoiceConfig(
                                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                                )
                            ),
                        ),
                    )
                    part = next(p for p in resp.candidates[0].content.parts if p.inline_data)
                    data = part.inline_data.data
                    mime = part.inline_data.mime_type or ""
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if "wav" in mime:
                        dest.write_bytes(data)
                    else:
                        rate = 24000
                        if "rate=" in mime:
                            rate = int(mime.split("rate=")[1].split(";")[0])
                        with wave.open(str(dest), "wb") as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(rate)
                            wf.writeframes(data)
                    with wave.open(str(dest)) as wf:
                        secs = wf.getnframes() / wf.getframerate()
                    if secs > max_secs:
                        log(f"[Post-Prod Engineer] TTS take {secs:.1f}s > {max_secs:.1f}s guard (likely read instructions); retrying…")
                        dest.unlink(missing_ok=True)
                        continue
                    log(f"[Post-Prod Engineer] Synthesized TTS voiceover ({secs:.1f}s, {model_name} @ {loc}, voice={voice}).")
                    return dest
                except Exception as exc:  # noqa: BLE001
                    last_err = exc
    raise RuntimeError(f"Gemini TTS voiceover synthesis failed: {last_err}")


_FEMALE_TTS_VOICES = {
    "aoede", "leda", "kore", "zephyr", "sulafat", "callirrhoe", "laomedeia",
    "despina", "autonoe", "erinome", "vindemiatrix", "pulcherrima", "achernar", "chertan",
}


def _infer_omni_actor_profile(voice: str, style: str, character_desc: str, caption: str) -> tuple[str, str]:
    low_meta = f"{style} {caption}".lower()
    if any(w in low_meta for w in ("woman", "female", "girl", "her ")):
        is_female = True
    elif any(w in low_meta for w in ("man", "male", "boy", "his ")):
        is_female = False
    else:
        is_female = (voice or "").strip().lower() in _FEMALE_TTS_VOICES

    actor_label = "young Japanese woman (late 20s)" if is_female else "young Japanese man (late 20s)"
    char_voice_hint = ""
    if character_desc:
        m_cap = re.search(r"\(([A-Za-z]+)", caption or "")
        target_name = m_cap.group(1).upper() if m_cap else ""
        blocks = re.split(r"(?=\b[A-Z]{3,}\s*\()", character_desc)
        chosen_block = ""
        if target_name:
            chosen_block = next((b for b in blocks if b.lstrip().upper().startswith(target_name)), "")
        if not chosen_block:
            gender_kw = ("woman", "female") if is_female else ("man", "male")
            chosen_block = next((b for b in blocks if any(g in b.lower() for g in gender_kw)), "")
        if chosen_block:
            m_v = re.search(r"Voice:\s*([^.]+\.)", chosen_block)
            char_voice_hint = m_v.group(0).strip() if m_v else chosen_block[:280].strip()
    return actor_label, char_voice_hint


def _wav_duration_and_peak(path: pathlib.Path) -> tuple[float, int]:
    with wave.open(str(path), "rb") as wf:
        nframes = wf.getnframes()
        rate = wf.getframerate() or 48000
        sampwidth = wf.getsampwidth()
        raw = wf.readframes(nframes)
    secs = nframes / rate if rate else 0.0
    if sampwidth == 2 and raw:
        samples = array.array("h")
        samples.frombytes(raw[: len(raw) - (len(raw) % 2)])
        peak = max((abs(s) for s in samples), default=0)
    else:
        peak = 1000 if raw else 0
    return secs, peak


def _synth_voiceover_omni(
    *,
    text: str,
    style: str,
    character_desc: str,
    dest: pathlib.Path,
    ffmpeg_bin: str,
    log: Callable[[str], None],
    voice: str = "",
    caption: str = "",
) -> pathlib.Path:
    """Generate a studio-isolated Japanese inner-voiceover clip with Gemini Omni 1.2 Flash and extract its audio WAV."""
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Cannot synthesize empty Omni voiceover text.")

    actor_label, char_voice_hint = _infer_omni_actor_profile(voice, style, character_desc, caption)
    voice_persona = style.strip("[] ").strip() or f"soft, intimate, understated Japanese inner monologue by a {actor_label}, quiet close-mic whisper"
    char_hint = f"\nCHARACTER VOICE CONTEXT: {actor_label}. {char_voice_hint or character_desc[:320]}".strip()
    prompt = (
        "STUDIO VOICE-OVER BOOTH RECORDING (audio extraction only): "
        f"A solo {actor_label} voice actor in a still, dimly lit, soundproof Japanese voice-acting studio booth with a close-up studio condenser microphone. "
        "AUDIO REQUIREMENT (CRITICAL): Completely silent room tone — ZERO background music, ZERO ambience, ZERO wind, "
        "ZERO traffic, ZERO sound effects, ZERO extra words before or after the line. "
        f"DELIVERY STYLE: {voice_persona}.{char_hint}\n"
        f"EXACT JAPANESE LINE TO SPEAK ONCE (starting promptly around 0.4s, natural unhurried pacing): 「{clean_text}」\n"
        "Speak ONLY those exact Japanese words clearly and naturally, then remain completely silent until the end of the clip."
    )

    log(f"[Post-Prod Engineer] Generating inner voiceover via Gemini Omni ({OMNI_MODEL}) for audio extraction…")
    client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
    interaction = client.interactions.create(
        model=OMNI_MODEL,
        input=[{"type": "text", "text": prompt}],
        response_format={"type": "video", "aspect_ratio": "9:16", "resolution": "360p"},
    )
    vid = getattr(interaction, "output_video", None)
    if vid is None:
        raise RuntimeError("Gemini Omni returned no output_video to extract voiceover audio from.")

    dest.parent.mkdir(parents=True, exist_ok=True)
    raw_mp4 = dest.with_suffix(".omni_src.mp4")
    trimmed_wav = dest.with_suffix(".trimmed.wav")
    try:
        if getattr(vid, "data", None):
            raw_mp4.write_bytes(base64.b64decode(vid.data))
        elif str(getattr(vid, "uri", "")).startswith("gs://"):
            from google.cloud import storage

            bname, _, blob_path = vid.uri[5:].partition("/")
            storage.Client(project=PROJECT_ID).bucket(bname).blob(blob_path).download_to_filename(str(raw_mp4))
        else:
            raise RuntimeError("Gemini Omni output_video had neither inline data nor gs:// URI.")

        if not _has_audio_stream(raw_mp4):
            raise RuntimeError("Gemini Omni generated clip has no audio stream.")

        # Extract clean 48 kHz mono WAV with rumble cut + gentle leading/trailing silence trim
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-i", str(raw_mp4),
                "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
                "-af", "highpass=f=85,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB:stop_periods=-1:stop_duration=0.4:stop_threshold=-42dB",
                str(trimmed_wav),
            ],
            check=True,
        )
        secs, peak = _wav_duration_and_peak(trimmed_wav)
        max_secs = max(7.0, 2.2 + 0.45 * len(clean_text))
        if secs < 0.35 or peak < 600:
            raise RuntimeError(f"Gemini Omni output contained no audible speech ({secs:.2f}s, peak={peak}).")
        if secs > max_secs:
            raise RuntimeError(f"Gemini Omni output exceeded max line duration ({secs:.1f}s > {max_secs:.1f}s).")
        trimmed_wav.replace(dest)
        log(f"[Post-Prod Engineer] Extracted Gemini Omni inner voiceover audio ({secs:.1f}s WAV).")
        return dest
    finally:
        raw_mp4.unlink(missing_ok=True)
        trimmed_wav.unlink(missing_ok=True)


def _voiceover_stem_name(shot_idx: int, vo: dict[str, Any]) -> str:
    if str(vo.get("engine") or "tts").lower() == "omni":
        return f"vo_shot{shot_idx + 1:02d}_omni.wav"
    vname = str(vo.get("voice") or "Leda").strip() or "Leda"
    return f"vo_shot{shot_idx + 1:02d}_{vname}.wav"


def plan_post_process(
    *,
    instruction: str,
    ep_spec: dict[str, Any],
    available_music_keys: list[str] | None = None,
) -> PostProcessPlan:
    """Use Gemini 4 Neon to translate a natural-language post-processing note into exact DSP parameters."""
    existing_mix = ep_spec.get("post_mix") if isinstance(ep_spec.get("post_mix"), dict) else {}
    cur_music_vol = float(existing_mix.get("music_volume", ep_spec.get("music_volume", 0.28)) or 0.28)
    base_plan = PostProcessPlan(**{**existing_mix, "music_volume": cur_music_vol})

    shots = ep_spec.get("shots") or []
    shot_meta = []
    silent_shots: list[int] = []
    for idx, sh in enumerate(shots, start=1):
        has_line = bool(sh.get("line"))
        vo_obj = sh.get("voiceover") or sh.get("vo")
        has_vo = bool(vo_obj)
        if not has_line:
            silent_shots.append(idx)
        shot_meta.append(
            {
                "shot_number": idx,
                "has_spoken_dialogue": has_line,
                "has_inner_voiceover": has_vo,
                "voiceover": vo_obj if isinstance(vo_obj, dict) else None,
                "line": sh.get("line") or "",
                "caption": sh.get("caption") or "",
                "caption_parts": sh.get("caption_parts") or [],
                "audio_desc": sh.get("audio") or "",
            }
        )

    avail_keys = available_music_keys or []
    if not instruction.strip():
        base_plan.summary = f"Re-mixed episode with current settings (music vol {base_plan.music_volume:.2f})."
        return base_plan

    prompt = f"""You are the Re-Recording Mixer & Finishing Colorist for "Shuden Stories" (9:16 Japanese live-action micro-dramas).
Translate the Director's post-processing note into exact, cumulative ffmpeg DSP parameters on top of the current mix state.

CURRENT MIX STATE (update cumulatively unless the Director asks to reset):
{json.dumps(base_plan.model_dump(), indent=2, ensure_ascii=False)}

EPISODE SHOTS AUDIO BREAKDOWN:
{json.dumps(shot_meta, indent=2, ensure_ascii=False)}

AVAILABLE EXISTING MUSIC OPTION KEYS (only set music_option_key if Director explicitly asks to switch track):
{json.dumps(avail_keys)}

MIXING GUIDELINES:
- Each shot clip (`shot01..04.mp4`) has a single audio track containing spoken Japanese dialogue (if `has_spoken_dialogue=true`) + environmental background ambience (tram, rain, cafe, street). Silent shots (`has_spoken_dialogue=false`) have ONLY background ambience!
- Music (`_music.mp3`) is a separate stem mixed at `music_volume` (typical range 0.12–0.55; default is 0.28).
  - "increase music" / "make music louder": raise `music_volume` by ~+0.10 to +0.16 (e.g. 0.28 → 0.40 or 0.44).
  - "reduce music" / "quieter music": lower `music_volume` by ~-0.08 to -0.12 (e.g. 0.28 → 0.18).
- When the Director asks to "reduce the sound of the background" / "reduce ambient noise":
  1. Keep spoken Japanese dialogue clear! Set `bg_denoise_db` (12–18 dB FFT spectral noise reduction), `highpass_hz` (130–160 Hz to cut low rumble), `lowpass_hz` (8500–10000 Hz if taming rain/hiss), and `dialogue_boost_db` (+2.0 to +3.5 dB vocal clarity at 2.2 kHz), with `shot_volume` ~0.80–0.90 (NOT near 0 on speaking shots so speech stays audible!).
  2. On SILENT shots (`has_spoken_dialogue=false`), also lower `per_shot_volume` (e.g. {{"4": 0.45}}) because silent shots contain 100% background noise and zero speech!
  3. Only lower `shot_volume` aggressively across all shots (e.g. 0.3–0.5) if the Director explicitly says "lower all shot/video audio" or "mute background completely".
- `duck_music_under_speech`: set true if Director asks to duck music during dialogue or keep music loud in pauses without covering voices.
- `voiceover_updates`: YOU CAN DIRECTLY REGENERATE, ADD, UPDATE, OR REMOVE INNER VOICEOVER STEMS!
  - Whenever the Director asks to change, fix pronunciation of, add, re-record, or remove an inner voiceover / inner thought (e.g. "change the inner voice to きょう、英語も広東語も、全部ダメだった。", "extract the inner voice from gemini omni", "use gemini omni for shot 1 voiceover", "make shot 1 inner voice use Charon", "remove the inner voiceover"), add an entry to `voiceover_updates` targeting the matching `shot_number` (if no shot number is named, target the existing `has_inner_voiceover=true` shot, or Shot 1).
  - Set `engine="omni"` by default (Gemini Omni 1.2 Flash is our primary inner-voice engine and automatically falls back to Gemini TTS on error). Only set `engine="tts"` if the Director explicitly requests Gemini TTS instead of Omni.
  - Only set `text` if changing or adding the Japanese line (leave `""` to keep the existing text when only switching engine/voice/gain/at).
  - Only set `caption_en` if the Director also wants the English subtitle changed; leave `""` for pronunciation-only kana tweaks (e.g. 今日 → きょう).
  - Leave `voiceover_updates: []` for pure mix/volume/color/hook requests!
- `caption_updates`:
  - Subtitles and hook overlays are ALWAYS freshly re-burned on every post-processing run with automatic ASS line-break (`\\N`) and ASCII apostrophe/quote normalization!
  - Therefore, if the Director asks to fix extra backslashes (`\\`), extra spaces in contractions (`can' t`), curly quotes, or simply re-burn captions cleanly, keep `caption_updates: []` (so existing caption text and multi-line breaks remain untouched while being cleanly re-burned) and set `summary` to explain that subtitles were cleanly re-burned without formatting artifacts.
  - Populate `caption_updates` ONLY when the Director explicitly asks to rewrite or fix specific English words/typos inside a shot's subtitle text.
- `color_temp_k`: 0 means unchanged; <6500 (e.g. 5500) makes image warmer/golden; >6500 (e.g. 7500) makes image cooler/blue.
- If Director asks to reset/revert post-processing, set `reset_to_default=true`, `music_volume=0.28`, `shot_volume=1.0`, `per_shot_volume={{}}`, `bg_denoise_db=0`, `highpass_hz=0`, `lowpass_hz=0`, `dialogue_boost_db=0`, `duck_music_under_speech=false`, `caption_updates=[]`, `voiceover_updates=[]`.
- Write a concise, clear 1-sentence `summary` naming the exact subtitle re-burn, voiceover regenerations, and/or dB / volume / filter adjustments applied.

DIRECTOR NOTE:
{instruction.strip()}

Return JSON matching PostProcessPlan schema only."""

    try:
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
        resp = client.models.generate_content(
            model=DIRECTOR_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=PostProcessPlan,
                temperature=0.15,
                thinking_config=types.ThinkingConfig(thinking_level="LOW"),
            ),
        )
        plan = PostProcessPlan(**_extract_json_obj(resp.text or "{}"))
        if plan.reset_to_default:
            return PostProcessPlan(
                reset_to_default=True,
                music_volume=0.28,
                summary=plan.summary or "Reset all post-processing & audio mix levels back to default (music vol 0.28).",
            )
        if not plan.summary:
            plan.summary = f"Applied post-mix (music vol {plan.music_volume:.2f}, shot vol {plan.shot_volume:.2f}, denoise -{plan.bg_denoise_db:.0f} dB)."
        return plan
    except Exception:
        return _fallback_plan(instruction, base_plan, silent_shots, avail_keys)


def _ts_srt(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _ts_ass(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _ts_hook(s: float) -> str:
    s = max(0.0, float(s))
    return f"0:{int(s // 60):02d}:{s % 60:05.2f}"


def _normalize_caption_typography(txt: str) -> str:
    """Replace curly quotes/apostrophes (which render full-width in Noto Sans CJK) with proportional ASCII equivalents."""
    cleaned = str(txt).translate(
        str.maketrans(
            {
                "\u2018": "'",
                "\u2019": "'",
                "\u201b": "'",
                "\u02bc": "'",
                "\uff07": "'",
                "\u201c": '"',
                "\u201d": '"',
                "\uff02": '"',
            }
        )
    )
    # Strip stray trailing backslashes before line breaks or end of string (e.g. "nice\\" -> "nice")
    cleaned = re.sub(r"\\+(?=\r?\n|$)", "", cleaned)
    # Collapse accidental space inside English contractions (e.g. "can' t" -> "can't")
    cleaned = re.sub(r"\b([A-Za-z]+)'\s+(t|s|m|re|ve|ll|d)\b", r"\1'\2", cleaned, flags=re.IGNORECASE)
    return cleaned


def _format_ass_text(txt: str) -> str:
    """Convert multiline caption/hook text into clean ASS '\\N' line breaks with proportional ASCII quotes."""
    cleaned = _normalize_caption_typography(txt)
    cleaned = cleaned.replace("\\r\\n", "\n").replace("\r\n", "\n").replace("\\n", "\n")
    cleaned = re.sub(r"\\+\n", "\n", cleaned)
    cleaned = cleaned.replace(r"\\N", r"\N")
    return cleaned.replace("\n", r"\N")


def _build_caption_cues(ep: dict[str, Any], shot_durations: list[float]) -> list[tuple[float, float, str, str]]:
    cues: list[tuple[float, float, str, str]] = []
    t = 0.0
    shots = ep.get("shots") or []
    for i, shot in enumerate(shots):
        d = shot_durations[i] if i < len(shot_durations) else 8.0
        parts = shot.get("caption_parts")
        text = shot.get("caption") or shot.get("line")
        end = t + d - 0.2
        if parts and isinstance(parts, list):
            for part in parts:
                if isinstance(part, (list, tuple)) and len(part) >= 3:
                    a, b, txt = float(part[0]), float(part[1]), str(part[2])
                    if t + a < end and txt:
                        cues.append((t + a, min(t + b, end), txt, "Line"))
        elif text:
            cues.append((t + 0.3, end, str(text), "Line"))
        t += d
    return cues


def run_post_process(
    episode_json: str,
    *,
    episode_id: str = "",
    human_note: str = "",
    log_callback: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Download stems from GCS, apply AI-planned ffmpeg audio/video post-processing, and upload updated finals."""
    from google.cloud import bigquery, storage

    def _log(msg: str) -> None:
        if log_callback:
            log_callback(msg)

    sc = storage.Client(project=PROJECT_ID)
    bucket = sc.bucket(GCS_BUCKET)
    bq = bigquery.Client(project=PROJECT_ID)

    clean_key = episode_json.split(":", 1)[-1] if episode_json.startswith("bigquery:") else episode_json
    stem_guess = pathlib.Path(clean_key).stem
    ep_id = episode_id or stem_guess
    src_stem = stem_guess

    # Resolve canonical episode_id and source_json stem from BigQuery
    ep_row: dict[str, Any] = {}
    try:
        rows = list(
            bq.query(
                f"""
                SELECT *
                FROM `{PROJECT_ID}.{BQ_DATASET}.episodes`
                WHERE episode_id = @id OR source_json = @k OR episode_id = @s
                LIMIT 1
                """,
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("id", "STRING", ep_id),
                        bigquery.ScalarQueryParameter("k", "STRING", clean_key),
                        bigquery.ScalarQueryParameter("s", "STRING", stem_guess),
                    ]
                ),
            ).result()
        )
        if rows:
            ep_row = dict(rows[0])
            ep_id = str(ep_row.get("episode_id") or ep_id)
            if ep_row.get("source_json"):
                src_stem = pathlib.Path(str(ep_row["source_json"])).stem
    except Exception:
        pass

    # Load episode_working.json from GCS (or reconstruct from BigQuery shots)
    ep_spec: dict[str, Any] = {}
    wblob = bucket.blob(f"output/{src_stem}/episode_working.json")
    if wblob.exists():
        try:
            ep_spec = json.loads(wblob.download_as_text(encoding="utf-8"))
        except Exception:
            ep_spec = {}

    if not ep_spec.get("shots"):
        shot_rows = list(
            bq.query(
                f"SELECT * FROM `{PROJECT_ID}.{BQ_DATASET}.shots` WHERE episode_id = @id ORDER BY shot_number ASC",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("id", "STRING", ep_id)]
                ),
            ).result()
        )
        shots = []
        for sr in shot_rows:
            sd = dict(sr)
            raw_j = sd.get("raw_json")
            if raw_j:
                try:
                    shots.append(json.loads(raw_j))
                    continue
                except Exception:
                    pass
            shots.append(
                {
                    "prompt": sd.get("prompt") or "",
                    "speaker": sd.get("speaker") or "",
                    "line": sd.get("line") or "",
                    "caption": sd.get("caption") or "",
                    "audio": sd.get("audio") or "",
                }
            )
        ep_spec = {
            "episode_id": ep_id,
            "title": ep_row.get("full_title") or ep_row.get("title") or ep_id,
            "music_volume": ep_row.get("music_volume") if ep_row.get("music_volume") is not None else 0.28,
            "corner_tag": ep_row.get("corner_tag") or "",
            "hook": {"text": ep_row.get("hook_text") or "", "start": 0, "end": 3.6} if ep_row.get("hook_text") else "",
            "captions": True,
            "shots": shots,
        }
    else:
        if not ep_spec.get("hook") and ep_row.get("hook_text"):
            ep_spec["hook"] = {"text": ep_row.get("hook_text"), "start": 0, "end": 3.6}
        if not ep_spec.get("corner_tag") and ep_row.get("corner_tag"):
            ep_spec["corner_tag"] = ep_row.get("corner_tag")

    # Discover available music option tracks in GCS
    avail_music_keys: list[str] = []
    for mblob in bucket.list_blobs(prefix=f"output/{src_stem}/music_options/opt_"):
        fname = pathlib.Path(mblob.name).name
        if fname.startswith("opt_") and fname.endswith(".mp3"):
            avail_music_keys.append(fname[4:-4])

    _log(f"[Post-Prod Engineer] Planning DSP filter chain with {DIRECTOR_MODEL} for note: {human_note!r}")
    plan = plan_post_process(
        instruction=human_note,
        ep_spec=ep_spec,
        available_music_keys=sorted(avail_music_keys),
    )
    _log(f"[Post-Prod Engineer] {plan.summary}")

    ff = _find_ffmpeg()
    n_shots = len(ep_spec.get("shots") or []) or 4

    with tempfile.TemporaryDirectory(prefix=f"shuden_post_{src_stem}_") as tmp_s:
        tmp = pathlib.Path(tmp_s)

        # 1. Download shot01..0N.mp4 (preferred) or <stem>_nomusic.mp4
        shot_paths: list[pathlib.Path] = []
        for i in range(1, n_shots + 1):
            sb = bucket.blob(f"output/{src_stem}/shot{i:02d}.mp4")
            if sb.exists():
                sp = tmp / f"shot{i:02d}.mp4"
                sb.download_to_filename(str(sp))
                shot_paths.append(sp)

        nomusic_path = tmp / f"{src_stem}_nomusic.mp4"
        shot_durations: list[float] = []
        if len(shot_paths) == n_shots:
            _log(f"[Post-Prod Engineer] Downloaded {n_shots} pristine shot stems from GCS.")
            concat_clips: list[pathlib.Path] = []
            for idx, sp in enumerate(shot_paths, start=1):
                shot_durations.append(_ffprobe_duration(sp))
                gain = plan.per_shot_volume.get(str(idx))
                if gain is not None and abs(float(gain) - 1.0) > 0.01 and _has_audio_stream(sp):
                    adj = tmp / f"shot{idx:02d}_gain.mp4"
                    subprocess.run(
                        [
                            ff, "-y", "-loglevel", "error", "-i", str(sp),
                            "-af", f"volume={float(gain):.3f}",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            str(adj),
                        ],
                        check=True,
                    )
                    concat_clips.append(adj)
                else:
                    concat_clips.append(sp)
            lst = tmp / "concat.txt"
            lst.write_text("".join(f"file '{c.resolve()}'\n" for c in concat_clips), encoding="utf-8")
            subprocess.run(
                [
                    ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    str(nomusic_path),
                ],
                check=True,
            )
        else:
            nm_blob = bucket.blob(f"output/{src_stem}/{src_stem}_nomusic.mp4")
            if not nm_blob.exists():
                raise FileNotFoundError(f"Neither shot01..04.mp4 nor {src_stem}_nomusic.mp4 found in GCS for {src_stem}")
            nm_blob.download_to_filename(str(nomusic_path))
            total_d = _ffprobe_duration(nomusic_path)
            shot_durations = [total_d / n_shots] * n_shots

        # 2. Download music stem (switching to opt_<key>.mp3 if requested)
        music_path = tmp / f"{src_stem}_music.mp3"
        has_music = False
        if plan.music_option_key:
            opt_blob = bucket.blob(f"output/{src_stem}/music_options/opt_{plan.music_option_key}.mp3")
            if opt_blob.exists():
                opt_blob.download_to_filename(str(music_path))
                bucket.copy_blob(opt_blob, bucket, f"output/{src_stem}/{src_stem}_music.mp3")
                has_music = True
        if not has_music:
            m_blob = bucket.blob(f"output/{src_stem}/{src_stem}_music.mp3")
            if m_blob.exists():
                m_blob.download_to_filename(str(music_path))
                has_music = True

        # 3. Build & execute DSP audio mix (`nomusic.mp4` + `music.mp3` + `voiceovers/`) -> `<stem>_final.mp4`
        secs = _ffprobe_duration(nomusic_path)
        fade_start = max(secs - 2.5, 0.0)

        shot_af_parts: list[str] = ["aresample=48000"]
        if plan.highpass_hz > 0:
            shot_af_parts.append(f"highpass=f={int(plan.highpass_hz)}")
        if plan.lowpass_hz >= 4000:
            shot_af_parts.append(f"lowpass=f={int(plan.lowpass_hz)}")
        if plan.bg_denoise_db > 0:
            nr = min(30.0, max(6.0, float(plan.bg_denoise_db)))
            shot_af_parts.append(f"afftdn=nr={nr:.1f}:nf=-25:tn=1")
        if abs(plan.dialogue_boost_db) > 0.1:
            g = float(plan.dialogue_boost_db)
            shot_af_parts.append(f"equalizer=f=2200:t=q:w=1.15:g={g:.1f}")
            if g > 0:
                shot_af_parts.append("acompressor=threshold=-21dB:ratio=2.4:attack=15:release=180:makeup=1.6")
        if abs(plan.shot_volume - 1.0) > 0.01:
            shot_af_parts.append(f"volume={float(plan.shot_volume):.3f}")

        final_path = tmp / f"{src_stem}_final.mp4"
        _log("[Post-Prod Engineer] Running ffmpeg audio DSP chain & stem remix…")
        if has_music and plan.music_volume > 0.0:
            m_chain = (
                f"[1:a]aresample=48000,atrim=0:{secs:.2f},asetpts=PTS-STARTPTS,"
                f"volume={float(plan.music_volume):.3f},afade=t=in:d=1,afade=t=out:st={fade_start:.2f}:d=2.5[m]"
            )
            if plan.duck_music_under_speech:
                fc = (
                    f"[0:a]{','.join(shot_af_parts)},asplit=2[sa][sc];"
                    f"{m_chain};"
                    f"[m][sc]sidechaincompress=threshold=0.03:ratio=4:attack=25:release=380[md];"
                    f"[sa][md]amix=inputs=2:duration=first:dropout_transition=0:normalize=0"
                )
            else:
                fc = (
                    f"[0:a]{','.join(shot_af_parts)}[sa];"
                    f"{m_chain};"
                    f"[sa][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0"
                )
            if plan.normalize_loudness:
                fc += ",loudnorm=I=-15:TP=-1.5:LRA=11[a]"
            else:
                fc += "[a]"
            subprocess.run(
                [
                    ff, "-y", "-loglevel", "error",
                    "-i", str(nomusic_path),
                    "-stream_loop", "-1", "-i", str(music_path),
                    "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    str(final_path),
                ],
                check=True,
            )
        else:
            af_str = ",".join(shot_af_parts)
            if plan.normalize_loudness:
                af_str += ",loudnorm=I=-15:TP=-1.5:LRA=11"
            subprocess.run(
                [
                    ff, "-y", "-loglevel", "error",
                    "-i", str(nomusic_path),
                    "-af", af_str,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    str(final_path),
                ],
                check=True,
            )

        # 4. Apply any planned inner-voiceover updates (Gemini TTS or Gemini Omni audio extraction),
        #    then mix all inner-thought voiceovers (`output/<stem>/voiceovers/vo_shot*.wav`) into `_final.mp4`
        shots_list = ep_spec.get("shots") or []
        fresh_vo_files: dict[int, tuple[str, pathlib.Path]] = {}
        for upd in plan.voiceover_updates:
            idx = int(upd.shot_number) - 1
            if not (0 <= idx < len(shots_list)):
                continue
            sh = shots_list[idx]
            if upd.remove:
                sh.pop("voiceover", None)
                sh.pop("vo", None)
                _log(f"[Post-Prod Engineer] Removed inner voiceover on Shot {upd.shot_number}.")
                continue

            existing_vo = sh.get("voiceover") or sh.get("vo")
            vo_dict: dict[str, Any] = dict(existing_vo) if isinstance(existing_vo, dict) else {}
            if upd.text.strip():
                vo_dict["text"] = upd.text.strip()
            if upd.voice.strip():
                vo_dict["voice"] = upd.voice.strip()
            vo_dict.setdefault("voice", "Puck")
            vo_dict["engine"] = upd.engine
            if upd.style.strip():
                vo_dict["style"] = upd.style.strip()
            if upd.at is not None:
                vo_dict["at"] = float(upd.at)
            vo_dict.setdefault("at", 1.0)
            if upd.gain is not None:
                vo_dict["gain"] = float(upd.gain)
            vo_dict.setdefault("gain", 1.8)

            if not vo_dict.get("text"):
                _log(f"[Post-Prod Engineer] Skipped Shot {upd.shot_number} voiceover update (no text available).")
                continue

            if upd.caption_en.strip():
                sh["caption"] = upd.caption_en.strip()
                if isinstance(sh.get("caption_parts"), list) and sh["caption_parts"]:
                    last_part = sh["caption_parts"][-1]
                    if isinstance(last_part, list) and len(last_part) >= 3:
                        last_part[2] = upd.caption_en.strip()

            stem_fname = _voiceover_stem_name(idx, vo_dict)
            local_vp = tmp / stem_fname
            if vo_dict["engine"] == "omni":
                try:
                    _synth_voiceover_omni(
                        text=str(vo_dict["text"]),
                        voice=str(vo_dict.get("voice") or "Puck"),
                        style=str(vo_dict.get("style") or ""),
                        character_desc=str(ep_spec.get("character") or ""),
                        caption=str(sh.get("caption") or ""),
                        dest=local_vp,
                        ffmpeg_bin=ff,
                        log=_log,
                    )
                except Exception as omni_exc:  # noqa: BLE001
                    _log(f"[Post-Prod Engineer] Gemini Omni inner voice failed ({omni_exc}); falling back to Gemini TTS…")
                    vo_dict["engine"] = "tts"
                    stem_fname = _voiceover_stem_name(idx, vo_dict)
                    local_vp = tmp / stem_fname
                    _synth_voiceover_tts(
                        text=str(vo_dict["text"]),
                        voice=str(vo_dict.get("voice") or "Puck"),
                        style=str(vo_dict.get("style") or ""),
                        dest=local_vp,
                        log=_log,
                    )
            else:
                _synth_voiceover_tts(
                    text=str(vo_dict["text"]),
                    voice=str(vo_dict.get("voice") or "Puck"),
                    style=str(vo_dict.get("style") or ""),
                    dest=local_vp,
                    log=_log,
                )

            bucket.blob(f"output/{src_stem}/voiceovers/{stem_fname}").upload_from_filename(
                str(local_vp), content_type="audio/wav"
            )
            sh["voiceover"] = vo_dict
            sh.pop("vo", None)
            fresh_vo_files[idx] = (stem_fname, local_vp)

        vo_entries: list[tuple[pathlib.Path, float, float]] = []
        t_acc = 0.0
        for idx, sh in enumerate(shots_list):
            d_i = shot_durations[idx] if idx < len(shot_durations) else 8.0
            vo = sh.get("voiceover") or sh.get("vo")
            if isinstance(vo, dict) and vo.get("text"):
                vp: pathlib.Path | None = None
                if idx in fresh_vo_files:
                    vp = fresh_vo_files[idx][1]
                else:
                    stem_fname = _voiceover_stem_name(idx, vo)
                    vblob = bucket.blob(f"output/{src_stem}/voiceovers/{stem_fname}")
                    if not vblob.exists() and str(vo.get("engine") or "tts").lower() == "omni":
                        # Fallback to legacy TTS filename if Omni stem wasn't uploaded yet
                        vname = str(vo.get("voice") or "Leda")
                        vblob = bucket.blob(f"output/{src_stem}/voiceovers/vo_shot{idx + 1:02d}_{vname}.wav")
                    if vblob.exists():
                        vp = tmp / f"vo_shot{idx + 1:02d}.wav"
                        vblob.download_to_filename(str(vp))
                    else:
                        local_vo_cand = (
                            pathlib.Path(__file__).resolve().parents[2]
                            / "pipeline"
                            / "output"
                            / src_stem
                            / "voiceovers"
                            / stem_fname
                        )
                        if local_vo_cand.exists():
                            vp = tmp / f"vo_shot{idx + 1:02d}.wav"
                            shutil.copy2(local_vo_cand, vp)
                            try:
                                vblob.upload_from_filename(str(local_vo_cand), content_type="audio/wav")
                            except Exception:
                                pass
                        else:
                            # Synthesize missing inner voiceover on the fly (Omni primary -> TTS fallback)
                            _log(f"[Post-Prod Engineer] Synthesizing missing Shot {idx + 1} inner voiceover (Omni primary → TTS fallback)…")
                            gen_fname = f"vo_shot{idx + 1:02d}_omni.wav"
                            vp = tmp / gen_fname
                            try:
                                _synth_voiceover_omni(
                                    text=str(vo["text"]),
                                    voice=str(vo.get("voice") or "Puck"),
                                    style=str(vo.get("style") or ""),
                                    character_desc=str(ep_spec.get("character") or ""),
                                    caption=str(sh.get("caption") or ""),
                                    dest=vp,
                                    ffmpeg_bin=ff,
                                    log=_log,
                                )
                                vo["engine"] = "omni"
                            except Exception as omni_exc:  # noqa: BLE001
                                _log(f"[Post-Prod Engineer] Gemini Omni inner voice failed ({omni_exc}); falling back to Gemini TTS…")
                                vname = str(vo.get("voice") or "Puck")
                                gen_fname = f"vo_shot{idx + 1:02d}_{vname}.wav"
                                vp = tmp / gen_fname
                                _synth_voiceover_tts(
                                    text=str(vo["text"]),
                                    voice=vname,
                                    style=str(vo.get("style") or ""),
                                    dest=vp,
                                    log=_log,
                                )
                            bucket.blob(f"output/{src_stem}/voiceovers/{gen_fname}").upload_from_filename(
                                str(vp), content_type="audio/wav"
                            )
                            fresh_vo_files[idx] = (gen_fname, vp)
                if vp is not None and vp.exists():
                    gain = float(vo.get("gain", 1.0)) * float(plan.voiceover_volume)
                    vo_entries.append((vp, t_acc + float(vo.get("at", 0.0)), gain))
            t_acc += d_i

        if vo_entries:
            vo_out = tmp / f"{src_stem}_final_vo.mp4"
            cmd = [ff, "-y", "-loglevel", "error", "-i", str(final_path)]
            fc_parts, lbls = [], []
            for k, (vp, at_s, g) in enumerate(vo_entries, start=1):
                cmd += ["-i", str(vp)]
                delay_ms = int(max(0.0, at_s) * 1000)
                fc_parts.append(f"[{k}:a]aresample=48000,volume={g:.3f},adelay={delay_ms}|{delay_ms}[v{k}]")
                lbls.append(f"[v{k}]")
            fc_parts.append(f"[0:a]{''.join(lbls)}amix=inputs={len(vo_entries) + 1}:duration=first:dropout_transition=0:normalize=0[a]")
            cmd += [
                "-filter_complex", ";".join(fc_parts),
                "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(vo_out),
            ]
            subprocess.run(cmd, check=True)
            vo_out.replace(final_path)

        # 5. Burn captions + optional color grade + top hook -> `<stem>_captioned.mp4` & `<stem>_hook.mp4`
        for cupd in plan.caption_updates:
            c_idx = int(cupd.shot_number) - 1
            new_cap = str(cupd.caption or "").strip()
            if 0 <= c_idx < len(shots_list) and new_cap:
                sh_c = shots_list[c_idx]
                sh_c["caption"] = new_cap
                cparts = sh_c.get("caption_parts")
                if isinstance(cparts, list) and cparts:
                    target_pi = 1 if (c_idx == 0 and len(cparts) >= 2) else 0
                    if target_pi < len(cparts) and isinstance(cparts[target_pi], list) and len(cparts[target_pi]) >= 3:
                        cparts[target_pi][2] = new_cap
                _log(f"[Post-Prod Engineer] Updated Shot {cupd.shot_number} subtitle text.")

        _log("[Post-Prod Engineer] Re-burning subtitles & top hook onto remixed video…")
        cues = _build_caption_cues(ep_spec, shot_durations)
        srt_path = tmp / f"{src_stem}.srt"
        srt_path.write_text(
            "".join(
                f"{k}\n{_ts_srt(a)} --> {_ts_srt(b)}\n{_normalize_caption_typography(txt)}\n\n"
                for k, (a, b, txt, _) in enumerate(cues, 1)
            ),
            encoding="utf-8",
        )

        vf_grade: list[str] = []
        if plan.color_temp_k and 3500 <= int(plan.color_temp_k) <= 9500:
            vf_grade.append(f"colortemperature=temperature={int(plan.color_temp_k)}")
        if (
            abs(plan.video_brightness) > 0.005
            or abs(plan.video_contrast - 1.0) > 0.01
            or abs(plan.video_saturation - 1.0) > 0.01
        ):
            vf_grade.append(
                f"eq=brightness={plan.video_brightness:.3f}:contrast={plan.video_contrast:.3f}:saturation={plan.video_saturation:.3f}"
            )

        is_mac = sys.platform == "darwin"
        line_font = _ass_font("Hiragino Sans", "Noto Sans CJK HK")
        line_size = 38 if is_mac else 46
        ass_path = tmp / f"{src_stem}.ass"
        ass_path.write_text(
            "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 0\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
            "Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: Line,{line_font},{line_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,1,2,36,36,250,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
            + "".join(
                f"Dialogue: 0,{_ts_ass(a)},{_ts_ass(b)},{st},,0,0,0,,{_format_ass_text(txt)}\n"
                for a, b, txt, st in cues
            ),
            encoding="utf-8",
        )

        captioned_path = tmp / f"{src_stem}_captioned.mp4"
        cap_filters = list(vf_grade)
        if ep_spec.get("captions", True) and cues:
            cap_filters.append(f"subtitles=filename='{ass_path.name}'")

        if cap_filters:
            subprocess.run(
                [
                    ff, "-y", "-loglevel", "error", "-i", final_path.name,
                    "-vf", ",".join(cap_filters),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart",
                    captioned_path.name,
                ],
                cwd=tmp,
                check=True,
            )
        else:
            shutil.copy2(final_path, captioned_path)

        raw_hook = ep_spec.get("hook")
        hook_dict: dict[str, Any] | None = None
        if isinstance(raw_hook, dict) and raw_hook.get("text"):
            hook_dict = dict(raw_hook)
        elif isinstance(raw_hook, str) and raw_hook.strip():
            hook_dict = {"text": raw_hook.strip(), "start": 0, "end": 3.6}
        if plan.hook_text_override.strip():
            hook_dict = {**(hook_dict or {"start": 0, "end": 3.6}), "text": plan.hook_text_override.strip()}
            ep_spec["hook"] = hook_dict

        corner = str(ep_spec.get("corner_tag") or "").strip()
        hook_path = tmp / f"{src_stem}_hook.mp4"
        if hook_dict or corner:
            hook_font = _ass_font("Hiragino Sans", "Noto Sans CJK HK")
            hook_size = 44 if sys.platform == "darwin" else 54
            corner_font = _ass_font("Hiragino Sans", "Noto Sans CJK HK")
            hook_ass = tmp / f"{src_stem}_hook.ass"
            h_line = ""
            if hook_dict and hook_dict.get("text"):
                htxt = _format_ass_text(str(hook_dict["text"]))
                h_line = f"Dialogue: 0,{_ts_hook(hook_dict.get('start', 0))},{_ts_hook(hook_dict.get('end', 3.6))},Hook,,0,0,0,,{{\\fad(0,300)}}{htxt}\n"
            c_line = f"Dialogue: 0,{_ts_hook(0)},{_ts_hook(600)},Corner,,0,0,0,,{corner}\n" if corner else ""
            hook_ass.write_text(
                "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 0\n\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
                "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                f"Style: Hook,{hook_font},{hook_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,2,8,44,44,170,1\n"
                f"Style: Corner,{corner_font},26,&H00F0F0F0,&H00F0F0F0,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,2,1,9,40,40,48,1\n\n"
                "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                + h_line
                + c_line,
                encoding="utf-8",
            )
            subprocess.run(
                [
                    ff, "-y", "-loglevel", "error", "-i", captioned_path.name,
                    "-vf", f"subtitles=filename='{hook_ass.name}'",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
                    "-fps_mode", "passthrough", "-video_track_timescale", "90000",
                    "-c:a", "copy", "-movflags", "+faststart",
                    hook_path.name,
                ],
                cwd=tmp,
                check=True,
            )
        else:
            shutil.copy2(captioned_path, hook_path)

        # 6. Persist updated mix metadata & upload remixed finals to GCS (+ sync local pipeline/output if present)
        ep_spec["music_volume"] = float(plan.music_volume)
        if plan.reset_to_default:
            ep_spec.pop("post_mix", None)
        else:
            ep_spec["post_mix"] = {
                **plan.model_dump(exclude={"reset_to_default", "hook_text_override", "caption_updates", "voiceover_updates"}),
                "last_note": human_note.strip(),
            }

        _log("[Post-Prod Engineer] Uploading post-processed MP4s & mix settings to GCS…")
        for fpath, ctype in (
            (srt_path, "text/plain"),
            (ass_path, "text/plain"),
            (final_path, "video/mp4"),
            (captioned_path, "video/mp4"),
            (hook_path, "video/mp4"),
        ):
            if fpath.exists():
                bucket.blob(f"output/{src_stem}/{fpath.name}").upload_from_filename(str(fpath), content_type=ctype)

        w_str = json.dumps(ep_spec, indent=2, ensure_ascii=False)
        bucket.blob(f"output/{src_stem}/episode_working.json").upload_from_string(w_str, content_type="application/json")

        # Sync local Mac workspace if output directory exists
        local_out = pathlib.Path(__file__).resolve().parents[2] / "pipeline" / "output" / src_stem
        if local_out.exists():
            try:
                for fpath in (srt_path, final_path, captioned_path, hook_path):
                    if fpath.exists():
                        shutil.copy2(fpath, local_out / fpath.name)
                if fresh_vo_files:
                    local_vo_dir = local_out / "voiceovers"
                    local_vo_dir.mkdir(parents=True, exist_ok=True)
                    for stem_fname, vp in fresh_vo_files.values():
                        if vp.exists():
                            shutil.copy2(vp, local_vo_dir / stem_fname)
                local_w = local_out / f"{src_stem}.json"
                if local_w.exists():
                    local_w.write_text(w_str, encoding="utf-8")
            except Exception:
                pass

    final_uri = f"gs://{GCS_BUCKET}/output/{src_stem}/{src_stem}_hook.mp4"
    try:
        bq.query(
            f"""
            UPDATE `{PROJECT_ID}.{BQ_DATASET}.episodes`
            SET music_volume = @mvol, final_gcs_uri = @furi, updated_at = CURRENT_TIMESTAMP()
            WHERE episode_id = @id
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("mvol", "FLOAT64", float(plan.music_volume)),
                    bigquery.ScalarQueryParameter("furi", "STRING", final_uri),
                    bigquery.ScalarQueryParameter("id", "STRING", ep_id),
                ]
            ),
        ).result()
    except Exception:
        pass

    return {
        "episode_id": ep_id,
        "stem": src_stem,
        "final_uri": final_uri,
        "music_volume": float(plan.music_volume),
        "music_option_key": plan.music_option_key,
        "post_mix": ep_spec.get("post_mix"),
        "summary": plan.summary,
    }
