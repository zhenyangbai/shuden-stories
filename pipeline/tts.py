"""Inner-thought voice-overs: tries Gemini Omni 1.2 Flash audio extraction first, falling back to Gemini TTS."""
from env import gcp_project
import array
import base64
import os
import pathlib
import re
import shutil
import subprocess
import wave

from google import genai
from google.genai import types

ROOT = pathlib.Path(__file__).parent
OMNI_MODEL = os.environ.get("OMNI_MODEL", "gemini-omni-1.2-flash")
MODELS = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-tts", "gemini-2.5-pro-tts"]

FEMALE_VOICES = {
    "aoede", "leda", "kore", "zephyr", "sulafat", "callirrhoe", "laomedeia",
    "despina", "autonoe", "erinome", "vindemiatrix", "pulcherrima", "achernar", "chertan",
}


def _split_inline_style(text: str, style: str | None) -> tuple[str, str]:
    raw = (text or "").strip()
    st = (style or "").strip()
    m = re.match(r"^\[([^\]]+)\]\s*(.+)$", raw, flags=re.S)
    if m:
        if not st:
            st = m.group(1).strip()
        raw = m.group(2).strip()
    else:
        st = st.strip("[] ").strip()
    return raw, st


def _infer_actor_context(voice: str, style: str, character_desc: str = "", caption: str = "") -> tuple[str, str]:
    low_meta = f"{style} {caption}".lower()
    if any(w in low_meta for w in ("woman", "female", "girl", "her ")):
        is_female = True
    elif any(w in low_meta for w in ("man", "male", "boy", "his ")):
        is_female = False
    else:
        is_female = (voice or "").strip().lower() in FEMALE_VOICES

    actor_label = "young Japanese woman (late 20s)" if is_female else "young Japanese man (late 20s)"
    char_voice_hint = ""
    if character_desc:
        # Match character name from caption e.g. "(Yuna, thinking)" or "(Daichi, thinking)" if present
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
            char_voice_hint = m_v.group(0).strip() if m_v else chosen_block[:260].strip()
    return actor_label, char_voice_hint


def _wav_stats(path: pathlib.Path) -> tuple[float, int]:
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


def synth_omni(text: str, voice: str, style: str | None, dest: pathlib.Path, *, character_desc: str = "", caption: str = "") -> pathlib.Path:
    """Synthesize inner-thought voiceover via Gemini Omni 1.2 Flash audio extraction."""
    clean_text, clean_style = _split_inline_style(text, style)
    if not clean_text:
        raise ValueError("Cannot synthesize empty inner-voice text.")

    actor_label, char_voice_hint = _infer_actor_context(voice, clean_style, character_desc=character_desc, caption=caption)
    persona = clean_style or f"soft, intimate, understated inner monologue by a {actor_label}, quiet close-mic whisper"
    voice_ctx = f"\nACTOR VOICE PROFILE: {actor_label}. {char_voice_hint}".strip()
    prompt = (
        "STUDIO VOICE-OVER BOOTH RECORDING (audio extraction only): "
        f"A solo {actor_label} voice actor sitting still in a dimly lit, completely soundproof Japanese recording booth "
        "speaking softly into a close-up studio condenser microphone. "
        "AUDIO REQUIREMENT (CRITICAL): Completely silent room tone — ZERO background music, ZERO ambience, ZERO wind, "
        "ZERO traffic, ZERO sound effects, ZERO extra words before or after the line.\n"
        f"{voice_ctx}\n"
        f"DELIVERY STYLE: {persona}.\n"
        f"EXACT JAPANESE LINE TO SPEAK ONCE (starting around 0.4s, natural unhurried pacing): 「{clean_text}」\n"
        "Speak ONLY those exact Japanese words clearly and naturally, then remain completely silent."
    )

    ff = shutil.which("ffmpeg") or "ffmpeg"
    client = genai.Client(vertexai=True, project=gcp_project(), location="global")
    interaction = client.interactions.create(
        model=OMNI_MODEL,
        input=[{"type": "text", "text": prompt}],
        response_format={"type": "video", "aspect_ratio": "9:16", "resolution": "360p"},
    )
    vid = getattr(interaction, "output_video", None)
    if vid is None:
        raise RuntimeError("Gemini Omni returned no output_video")

    dest = pathlib.Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    raw_mp4 = dest.with_suffix(".omni_src.mp4")
    trimmed_wav = dest.with_suffix(".trimmed.wav")
    try:
        if getattr(vid, "data", None):
            raw_mp4.write_bytes(base64.b64decode(vid.data))
        elif str(getattr(vid, "uri", "")).startswith("gs://"):
            from google.cloud import storage

            bname, _, blob_path = vid.uri[5:].partition("/")
            storage.Client(project=gcp_project()).bucket(bname).blob(blob_path).download_to_filename(str(raw_mp4))
        else:
            raise RuntimeError("Gemini Omni output_video had neither inline data nor gs:// URI")

        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(raw_mp4)],
            capture_output=True, text=True, check=False,
        ).stdout
        if not (probe or "").strip():
            raise RuntimeError("Gemini Omni clip contained no audio stream")

        subprocess.run(
            [
                ff, "-y", "-loglevel", "error",
                "-i", str(raw_mp4),
                "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
                "-af", "highpass=f=85,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB:stop_periods=-1:stop_duration=0.4:stop_threshold=-42dB",
                str(trimmed_wav),
            ],
            check=True,
        )
        secs, peak = _wav_stats(trimmed_wav)
        max_secs = max(7.0, 2.2 + 0.45 * len(clean_text))
        if secs < 0.35 or peak < 600:
            raise RuntimeError(f"Gemini Omni audio was silent/too short ({secs:.2f}s, peak={peak})")
        if secs > max_secs:
            raise RuntimeError(f"Gemini Omni audio exceeded max length ({secs:.1f}s > {max_secs:.1f}s)")
        trimmed_wav.replace(dest)
        print(f"  ✓ {dest.name} ({secs:.1f}s, {OMNI_MODEL} @ global, {actor_label})")
        return dest
    finally:
        raw_mp4.unlink(missing_ok=True)
        trimmed_wav.unlink(missing_ok=True)


def synth_tts(text, voice, style, dest):
    dest = pathlib.Path(dest)
    clean_text, clean_style = _split_inline_style(text, style)
    last = None
    tag_prefix = f"[{clean_style}] " if clean_style and len(clean_style) <= 32 else "[softly whispering] "
    sys_style = clean_style or "Speak softly and clearly in natural Japanese as an intimate inner thought. Speak ONLY the exact Japanese text provided."
    attempts = [(tag_prefix + clean_text, None), (clean_text, sys_style)]
    for loc in ("global", "us-central1"):
        client = genai.Client(vertexai=True, project=gcp_project(), location=loc)
        for m in MODELS:
          for prompt, sysi in attempts:
            try:
                r = client.models.generate_content(
                    model=m, contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=sysi,
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
                part = next(p for p in r.candidates[0].content.parts if p.inline_data)
                data, mime = part.inline_data.data, part.inline_data.mime_type or ""
                dest.parent.mkdir(parents=True, exist_ok=True)
                if "wav" in mime:
                    dest.write_bytes(data)
                else:   # raw 16-bit PCM, usually 24 kHz
                    rate = 24000
                    if "rate=" in mime:
                        rate = int(mime.split("rate=")[1].split(";")[0])
                    with wave.open(str(dest), "wb") as w:
                        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data)
                with wave.open(str(dest)) as w:
                    secs = w.getnframes() / w.getframerate()
                if secs > 2.0 + 0.42 * len(clean_text):   # it read the instructions aloud too
                    print(f"  ✗ {dest.name}: {secs:.1f}s is too long for the line, retrying differently")
                    dest.unlink(); continue
                print(f"  ✓ {dest.name} ({secs:.1f}s, {m} @ {loc}, voice {voice}, {'system style' if sysi else 'tag'})")
                return dest
            except Exception as e:  # noqa: BLE001
                last = e; print(f"  ✗ {m} @ {loc}: {str(e)[:160]}")
    raise SystemExit(f"TTS failed: {last}")


def synth(text, voice, style, dest, *, prefer_omni=True, character_desc="", caption=""):
    dest = pathlib.Path(dest)
    if dest.exists():
        return dest
    if prefer_omni and os.environ.get("SHUDEN_VO_ENGINE", "omni").lower() != "tts":
        try:
            return synth_omni(text, voice, style, dest, character_desc=character_desc, caption=caption)
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠ {dest.name}: Gemini Omni inner voice failed ({str(e)[:180]}); falling back to Gemini TTS…")
    return synth_tts(text, voice, style, dest)


def mix_voiceovers(ep, video_in, video_out, shot_durations, vo_dir):
    """Mix each shot's "voiceover" into the video at shot start + "at" seconds."""
    vos, t = [], 0.0
    vo_root = pathlib.Path(vo_dir)
    char_desc = str(ep.get("character") or "")
    for i, (shot, d) in enumerate(zip(ep["shots"], shot_durations)):
        v = shot.get("voiceover")
        if v:
            st = v.get("style", "")
            spoken = f"{st} {v['text']}" if st.startswith("[") else v["text"]
            omni_cand = vo_root / f"vo_shot{i + 1:02d}_omni.wav"
            target_wav = omni_cand if omni_cand.exists() else (vo_root / f"vo_shot{i + 1:02d}_{v.get('voice', 'Leda')}.wav")
            prefer_omni = str(v.get("engine") or "omni").lower() != "tts"
            f = synth(
                spoken,
                v.get("voice", "Leda"),
                None if st.startswith("[") else st,
                target_wav,
                prefer_omni=prefer_omni,
                character_desc=char_desc,
                caption=str(shot.get("caption") or ""),
            )
            vos.append((f, t + float(v.get("at", 0)), float(v.get("gain", 1.0))))
        t += d
    if not vos:
        return False
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video_in)]
    fc, labels = [], []
    for k, (f, at, g) in enumerate(vos, 1):
        cmd += ["-i", str(f)]
        fc.append(f"[{k}:a]aresample=48000,volume={g},adelay={int(at * 1000)}|{int(at * 1000)}[v{k}]")
        labels.append(f"[v{k}]")
    fc.append(f"[0:a]{''.join(labels)}amix=inputs={len(vos) + 1}:duration=first:dropout_transition=0:normalize=0[a]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(video_out)]
    subprocess.run(cmd, check=True)
    return True


def samples():
    text = "この人も、乗り遅れた…？"
    style = "Say softly and slowly, as a tired young woman's private, intimate inner thought, almost a whisper"
    out = ROOT / "output" / "voice_samples"
    for v in ("Leda", "Aoede", "Sulafat", "Kore"):
        synth(text, v, style, out / f"saki_inner_{v}.wav")
    print("VOICES_DONE")


def check_samples():
    from google.genai import types as T
    client = genai.Client(vertexai=True, project=gcp_project(), location="global")
    for f in sorted((ROOT / "output" / "voice_samples").glob("*.wav")):
        r = client.models.generate_content(model="gemini-3.8-flash", contents=[
            T.Part.from_bytes(data=f.read_bytes(), mime_type="audio/wav"),
            "Transcribe exactly what is spoken (Japanese), then in one short English sentence describe the voice: gender, "
            "apparent age, tone (whisper/soft/normal), emotion, and whether it sounds natural. Format: TRANSCRIPT: ... | VOICE: ..."])
        print(f"{f.name}: {r.text.strip()}")
    print("VOICES_DONE")


def check_takes(patterns):
    from google.genai import types as T
    client = genai.Client(vertexai=True, project=gcp_project(), location="global")
    files = []
    for p in ([patterns] if isinstance(patterns, str) else patterns):
        files += sorted(ROOT.glob(p)) if "*" in p else [ROOT / p]
    for f in files:
        r = client.models.generate_content(model="gemini-3.8-flash", contents=[
            T.Part.from_bytes(data=f.read_bytes(), mime_type="video/mp4"),
            "List every word spoken in this clip with approximate timestamps and who says it (the man with glasses = Ren, "
            "the woman with the mustard scarf = Saki), exactly as heard in Japanese. Also say whether each speaker's lips move "
            "when they speak, and whether the speech sounds natural. Be brief. One line per utterance, then one line VERDICT."])
        print(f"== {f.name}:\n{r.text.strip()}")
    print("CHECK_DONE")
