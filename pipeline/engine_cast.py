#!/usr/bin/env python3
"""Animal Resources — runs an HR episode through the Mochi engine (engine.py, unmodified).

Same arguments as engine.py:
    python3 engine_cast.py episodes/hr_ep01_octopus.json
    python3 engine_cast.py episodes/hr_ep01_octopus.json --only 3
    python3 engine_cast.py episodes/hr_ep01_octopus.json --music
    python3 engine_cast.py episodes/hr_ep01_octopus.json --restore 2
    python3 engine_cast.py episodes/hr_ep01_octopus.json --captions   # only re-burn captions (no API)

Episode JSON fields on top of engine.py's (title, resolution, style, music, shots[]):
    "character"  cast text sent with every shot (replaces Mochi's CHARACTER)
    "refs"       reference image folder, normally "refs" (empty → text-only, never Mochi's)
    "film"       how the music prompt describes the film
    "voice"      false (default): characters babble in the tone of their line
                 true: characters speak their lines aloud in English
    "captions"   burn the lines in as captions (default: true — most Shorts are watched muted)
    "end_card"   the "TRUE:" fact card
    "end_card_hold"  seconds of freeze-frame after the action for the card (default 3.0;
                 0 = overlay the card on the last 3.5 s of the final shot instead)
    "trim_end"   seconds cut from the very end before the freeze-frame (default 0), for when the
                 model's last frames jump back to the reference image
Per shot:
    "speaker"    who says the line, e.g. "The octopus"
    "line"       what they say (babbled or spoken) — also the caption
    "caption"    caption-only text (e.g. a title card); overrides "line" on screen

Outputs in output/<episode>/: <episode>_final.mp4 (from engine.py, no captions),
<episode>_captioned.mp4 (the one to post) and <episode>.srt (upload as YouTube captions).
"""
from env import gcp_project
import base64
import os
import json
import pathlib
import subprocess
import sys
import time

import engine
from google import genai

BABBLE_RULE = ("Characters speak only in wordless, expressive babble — no real words — whose "
               "tone, rhythm and emotion match their line. No text, captions, subtitles, "
               "signs or writing anywhere in the picture. No watermarks.")
VOICE_RULE = ("Characters speak their quoted lines aloud in clear, natural English with "
              "deadpan comic timing, and say nothing else. No text, captions, subtitles, "
              "signs or writing anywhere in the picture. No watermarks.")
# engine.py's own rules tell the camera to keep moving, which made the HR office shots wander.
# This show is a locked-off sketch, so replace them.
SHOT_RULE = ("One unbroken take of about 8 seconds from a LOCKED-OFF camera: the camera "
             "never moves, pans, tilts, orbits, zooms or reframes, and never cuts — no scene cuts, "
             "no insert shots, no close-ups, no jump cuts. If the shot uses time ranges like [0-3s], "
             "they are beats of action within this single static take, not separate shots.")
CONTINUE_RULE = ("CONTINUITY: The first image is the exact last frame of the previous shot. Start this "
                 "video exactly on that frame — same set, lighting, characters, positions and the SAME "
                 "fixed camera position and framing — and continue the action from there. The camera "
                 "does not move at all.")
VOICE_AUDIO_RULE = ("SOUND: diegetic sound only — ambience, foley, sound effects and the "
                    "characters' spoken lines. Absolutely NO music, no soundtrack, no "
                    "instruments, no singing, no musical stings. Music will be added later.")


def _args():
    argv = sys.argv[1:]
    ep_arg = next((a for a in argv if a.endswith(".json")), None)
    if not ep_arg:
        sys.exit("Usage: python3 engine_cast.py episodes/<episode>.json [engine.py options | --captions]")
    return pathlib.Path(ep_arg), argv


def _clean_speaker_label(who: str) -> tuple[str, str]:
    """Split a verbose speaker field ('Kohei only (...). Aoi never speaks.') into (short_name, rule_note)."""
    import re
    raw = (who or "The character").strip()
    m = re.match(r"^([A-Za-z0-9_À-ÿ\u3040-\u30ff\u4e00-\u9fff]+)\s*(?:only\b|\()", raw)
    if m:
        return m.group(1), raw
    if len(raw) <= 28 and "(" not in raw and "." not in raw:
        return raw, ""
    first_tok = raw.split()[0].rstrip(",.:;()") if raw.split() else "The character"
    return first_tok, raw


def _build_episode(ep, src):
    """Write the expanded episode (lines folded into prompts) to episodes/.build/<same name>."""
    voice = bool(ep.get("voice"))
    out = json.loads(json.dumps(ep))
    for shot in out["shots"]:
        line, who = shot.get("line"), shot.get("speaker", "The character")
        if line:
            short_who, speaker_rule = _clean_speaker_label(who)
            if voice:
                rule_suffix = f" ({speaker_rule})" if speaker_rule else ""
                shot["prompt"] += f' {short_who} speaks aloud: "{line}"{rule_suffix}'
            else:
                shot["prompt"] += f' {short_who} babbles furiously, as if saying: "{line}"'
    build = src.parent / ".build" / src.name
    build.parent.mkdir(exist_ok=True)
    build.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return build


def _patch_engine(ep):
    voice = bool(ep.get("voice"))
    engine.CHARACTER = (ep.get("character", "") + " " + (VOICE_RULE if voice else BABBLE_RULE)).strip()
    engine.SHOT_RULE = SHOT_RULE
    engine.CONTINUE_RULE = CONTINUE_RULE
    if voice:
        engine.AUDIO_RULE = VOICE_AUDIO_RULE

    refs_dir = engine.ROOT / ep["refs"] if ep.get("refs") else None
    imgs = []
    if refs_dir and refs_dir.is_dir():
        imgs = [
            p for p in refs_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
            and not (len(p.stem) >= 2 and p.stem[0].lower() == "k" and p.stem[1:].isdigit())
        ]
    if imgs:
        engine.REFS = refs_dir
    else:
        print(f"No reference images in {refs_dir or '(none set)'}: text descriptions only.")
        engine.load_refs = lambda: []
        _strip_empty_reference_tag()

    film = ep.get("film")
    if film:
        def generate_music(client, ep, seconds, dest, retries=2):
            prompt = (f"Instrumental background score for a {seconds:.0f}-second {film}. "
                      f"{ep['music']} Make the piece exactly {seconds:.0f} seconds long, with a "
                      "clear ending in the last 3 seconds. Strictly instrumental — no vocals, "
                      "no lyrics, no humming. Keep it quiet and uncluttered so dialogue and "
                      "sound effects sit on top.")

            def once():
                t0 = time.time()
                it = client.interactions.create(model=engine.MUSIC_MODEL, input=prompt)
                dest.write_bytes(base64.b64decode(it.output_audio.data))
                print(f"  ✓ {dest.name} ({time.time() - t0:.0f}s, {engine.duration(dest):.0f}s of music)")

            engine.call_api(once, "music", retries)

        engine.generate_music = generate_music


def _strip_empty_reference_tag():
    """With no reference images, engine.py would still send an empty '[# References ]' tag."""
    real_client = engine.genai.Client

    class _Interactions:
        def __init__(self, inner):
            self._inner = inner

        def create(self, **kw):
            for item in kw.get("input") or []:
                if isinstance(item, dict) and item.get("type") == "text":
                    item["text"] = item["text"].replace(" [# References ]", "") \
                                               .replace("[# References ]", "").lstrip()
            return self._inner.create(**kw)

    class _Client:
        def __init__(self, *a, **kw):
            self._c = real_client(*a, **kw)
            self.interactions = _Interactions(self._c.interactions)

    class _GenAI:
        Client = _Client

    engine.genai = _GenAI


# ---------- captions ----------

def _ts_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _ts_ass(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _hold(ep):
    """Seconds of freeze-frame added after the action to show the end card (0 = overlay instead)."""
    return float(ep.get("end_card_hold", 3.0)) if ep.get("end_card") else 0.0


def _cues(ep, out_dir):
    """(start, end, text, style) for each shot's caption, timed from the real shot lengths.
    The end card goes on a freeze of the last frame after the action, so it never hides the punchline."""
    cues, t = [], 0.0
    n = len(ep["shots"])
    hold = _hold(ep)
    for i, shot in enumerate(ep["shots"]):
        clip = out_dir / f"shot{i + 1:02d}.mp4"
        d = engine.duration(clip) if clip.exists() else 0
        text = shot.get("caption") or shot.get("line")
        end = t + d - 0.2
        if i == n - 1 and ep.get("end_card") and not hold:      # old behaviour: overlay the card
            card_start = max(t + 0.5, t + d - 3.5)
            if text:
                cues.append((t + 0.3, card_start - 0.1, text, "Line"))
            cues.append((card_start, t + d, ep["end_card"], "Fact"))
        elif text:
            cues.append((t + 0.3, end, text, "Line"))
        t += d
    trim = float(ep.get("trim_end", 0))
    if trim:
        t -= trim
        cues = [(a, min(b, t - 0.05), txt, st) for a, b, txt, st in cues if a < t]
    if hold:
        cues.append((t, t + hold, ep["end_card"], "Fact"))
    return cues


def _caption_ffmpeg():
    """An ffmpeg that has the 'subtitles' filter (libass). Homebrew's lean ffmpeg doesn't;
    its keg-only ffmpeg-full does, so prefer that when it's installed."""
    import os
    import shutil
    candidates = [os.environ.get("HR_FFMPEG"),
                  "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
                  "/usr/local/opt/ffmpeg-full/bin/ffmpeg",
                  shutil.which("ffmpeg")]
    for c in candidates:
        if c and pathlib.Path(c).exists():
            out = subprocess.run([c, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
            if " subtitles " in out:
                return c
    return None


def _ass_font(mac_font: str = "Arial", linux_font: str = "Noto Sans CJK JP") -> str:
    if sys.platform == "darwin":
        return mac_font
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            return linux_font
    return mac_font


def _ass_escape_newlines(txt: str) -> str:
    import re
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
    cleaned = re.sub(r"\b([A-Za-z]+)'\s+(t|s|m|re|ve|ll|d)\b", r"\1'\2", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace("\\r\\n", "\n").replace("\r\n", "\n").replace("\\n", "\n")
    cleaned = re.sub(r"\\+\n", "\n", cleaned).replace(r"\\N", r"\N")
    return cleaned.replace("\n", r"\N")


def burn_captions(ep, name):
    out_dir = engine.ROOT / "output" / name
    final = out_dir / f"{name}_final.mp4"
    if not final.exists():
        return
    cues = _cues(ep, out_dir)
    srt = out_dir / f"{name}.srt"
    srt.write_text("".join(f"{k}\n{_ts_srt(a)} --> {_ts_srt(b)}\n{txt}\n\n"
                           for k, (a, b, txt, _) in enumerate(cues, 1)))
    if not ep.get("captions", True):
        print(f"📝 Captions off: nothing burned in. Subtitle file: {srt}")
        return
    line_font = _ass_font("Arial", "Noto Sans CJK HK")
    ass = out_dir / f"{name}.ass"
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 0\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
        "Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Line,{line_font},46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,1,2,50,50,250,1\n"
        f"Style: Fact,{line_font},40,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,3,14,0,2,50,50,250,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        + "".join(f"Dialogue: 0,{_ts_ass(a)},{_ts_ass(b)},{st},,0,0,0,,{_ass_escape_newlines(txt)}\n"
                  for a, b, txt, st in cues))
    captioned = out_dir / f"{name}_captioned.mp4"
    ff = _caption_ffmpeg()
    if not ff:
        print("!! Couldn't burn captions: no ffmpeg with subtitle support. Run: brew install ffmpeg-full\n"
              f"   then: bash run.sh episodes/{name}.json --captions   (uncaptioned version: {final})")
        return
    hold = _hold(ep)
    vf = f"subtitles=filename='{ass.name}'"
    audio = ["-c:a", "copy"]
    if hold:   # freeze the last frame for the end card; pad the sound with silence to match
        vf = f"tpad=stop_mode=clone:stop_duration={hold},{vf}"
        audio = ["-af", f"apad=pad_dur={hold}", "-c:a", "aac", "-b:a", "192k"]
    trim = float(ep.get("trim_end", 0))
    cut = ["-t", f"{engine.duration(final) - trim:.3f}"] if trim else []
    subprocess.run([ff, "-y", "-loglevel", "error", *cut, "-i", str(final),
                    "-vf", vf, "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                    *audio, "-movflags", "+faststart", captioned.name],
                   check=True, cwd=out_dir)
    print(f"💬 Captioned episode: {captioned}")


REVIEW_MODELS = ["gemini-3.8-flash", "gemini-3.8-flash-preview", "gemini-3.8-flash-latest"]


def review_episode(ep, name):
    """Ask Gemini to watch the captioned episode and list mistakes (writes output/<name>/review.json)."""
    from google.genai import types
    out_dir = engine.ROOT / "output" / name
    video = out_dir / f"{name}_captioned.mp4"
    project = gcp_project()
    client = genai.Client(vertexai=True, project=project, location=engine.LOCATION)
    try:
        avail = sorted(m.name for m in client.models.list() if "3.8" in m.name and "flash" in m.name)
        print("Gemini 3.8 Flash models visible:", avail or "(none listed)")
    except Exception as e:
        avail = []
        print("Could not list models:", e)
    cands = [a.split("/")[-1] for a in avail] + REVIEW_MODELS
    script = json.dumps({"character": ep.get("character"), "style": ep.get("style"),
                         "shots": ep["shots"], "end_card": ep.get("end_card")}, ensure_ascii=False, indent=1)
    prompt = ("You are a strict video QA reviewer for a 9:16 stop-motion comedy short (~34 s: 4 shots of ~8 s, "
              "then a 3 s freeze-frame with a fact card). Here is the script it was generated from:\n" + script +
              "\n\nWatch the whole video and list EVERY mistake against the script and against common sense: "
              "characters changing appearance or going off-model, objects appearing/disappearing/duplicating, "
              "continuity jumps between shots (~0, 8, 16, 24 s), camera moves or cuts, props in the wrong place, "
              "missing or unclear story beats (is each gag clearly visible?), stray effects (sparkles, speech bubbles), "
              "readable garbled text in the image, captions not matching the action, the final freeze-frame "
              "not showing the stamped red X, audio/voice problems. "
              "Reply ONLY with JSON: {\"verdict\": \"pass\"|\"fail\", \"mistakes\": [{\"time\": \"mm:ss\", "
              "\"shot\": 1-4 or 0 for end card, \"severity\": \"high\"|\"medium\"|\"low\", \"issue\": \"...\", "
              "\"fix\": \"suggested prompt change\"}]}")
    part = types.Part.from_bytes(data=video.read_bytes(), mime_type="video/mp4")
    last = None
    for model in dict.fromkeys(cands):
        try:
            r = client.models.generate_content(model=model, contents=[part, prompt],
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2))
            (out_dir / "review.json").write_text(r.text)
            (out_dir / "review_model.txt").write_text(model)
            print(f"REVIEW_MODEL {model}"); print(r.text); return
        except Exception as e:
            last = e; print(f"model {model} failed: {str(e)[:200]}")
    raise SystemExit(f"No Gemini 3.8 Flash model worked: {last}")


if __name__ == "__main__":
    src, argv = _args()
    ep = json.loads(src.read_text())
    name = src.stem
    if "--review" in argv:
        review_episode(ep, name)
        sys.exit()
    if "--captions" in argv:
        burn_captions(ep, name)
        sys.exit()
    _patch_engine(ep)
    sys.argv = [sys.argv[0]] + [str(_build_episode(ep, src)) if a == str(src) or a.endswith(src.name) else a
                                for a in argv]
    engine.main()
    burn_captions(ep, name)
