"""Voice-overs with Gemini TTS (for inner thoughts), so the video model never animates the mouth."""
from env import gcp_project
import os
import pathlib
import subprocess
import wave

from google import genai
from google.genai import types

ROOT = pathlib.Path(__file__).parent
MODELS = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-tts", "gemini-2.5-pro-tts"]


def synth(text, voice, style, dest):
    dest = pathlib.Path(dest)
    if dest.exists():
        return dest
    last = None
    attempts = [(text, style), ("[softly whispering] " + text, None)]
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
                if secs > 1.5 + 0.35 * len(text):   # it read the instructions aloud too
                    print(f"  ✗ {dest.name}: {secs:.1f}s is too long for the line, retrying differently")
                    dest.unlink(); continue
                print(f"  ✓ {dest.name} ({secs:.1f}s, {m} @ {loc}, voice {voice}, {'system style' if sysi else 'tag'})")
                return dest
            except Exception as e:  # noqa: BLE001
                last = e; print(f"  ✗ {m} @ {loc}: {str(e)[:160]}")
    raise SystemExit(f"TTS failed: {last}")


def mix_voiceovers(ep, video_in, video_out, shot_durations, vo_dir):
    """Mix each shot's "voiceover" into the video at shot start + "at" seconds."""
    vos, t = [], 0.0
    for i, (shot, d) in enumerate(zip(ep["shots"], shot_durations)):
        v = shot.get("voiceover")
        if v:
            st = v.get("style", "")
            spoken = f"{st} {v['text']}" if st.startswith("[") else v["text"]
            f = synth(spoken, v.get("voice", "Leda"), None if st.startswith("[") else st,
                      pathlib.Path(vo_dir) / f"vo_shot{i + 1:02d}_{v.get('voice', 'Leda')}.wav")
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
