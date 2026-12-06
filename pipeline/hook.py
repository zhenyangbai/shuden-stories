"""Burn an episode's top-of-frame hook caption ("hook": {"text", "start", "end"}) onto <ep>_captioned.mp4
-> <ep>_hook.mp4. Queue via loop_go: refs hook episodes/<ep>.json"""
import json, pathlib, subprocess, sys
import engine_cast

ROOT = pathlib.Path(__file__).parent


def main(ep_path):
    ep = json.loads((ROOT / ep_path).read_text()); name = pathlib.Path(ep_path).stem
    h, corner = ep.get("hook"), ep.get("corner_tag")
    if isinstance(h, str) and h.strip():
        h = {"text": h.strip(), "start": 0, "end": 3.6}
    elif isinstance(h, dict) and h.get("text"):
        h = {"start": 0, "end": 3.6, **h}
    else:
        h = None
    if not h and not corner: print("no hook in", name); return
    d = ROOT / "output" / name
    ts = lambda s: f"0:{int(s // 60):02d}:{s % 60:05.2f}"
    hook_font = engine_cast._ass_font("Arial", "Noto Sans CJK HK")
    corner_font = engine_cast._ass_font("Hiragino Sans", "Noto Sans CJK HK")
    ass = d / f"{name}_hook.ass"
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 0\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
        "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Hook,{hook_font},54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,2,8,50,50,170,1\n"
        # small countdown tag in the top-right corner for the whole episode ("corner_tag")
        f"Style: Corner,{corner_font},26,&H00F0F0F0,&H00F0F0F0,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,2,1,9,40,40,48,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        + (f"Dialogue: 0,{ts(h.get('start', 0))},{ts(h['end'])},Hook,,0,0,0,,{{\\fad(0,300)}}{engine_cast._ass_escape_newlines(h['text'])}\n" if h else "")
        + (f"Dialogue: 0,{ts(0)},{ts(600)},Corner,,0,0,0,,{corner}\n" if corner else ""))
    ff = engine_cast._caption_ffmpeg()
    captioned = d / f"{name}_captioned.mp4"
    src = captioned if captioned.exists() else (d / f"{name}_final.mp4")
    out = d / f"{name}_hook.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", src.name, "-vf", f"subtitles=filename='{ass.name}'",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-fps_mode", "passthrough",
                    "-video_track_timescale", "90000", "-c:a", "copy", out.name], cwd=d, check=True)
    print("HOOK_DONE", out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python hook.py <episode.json>")
    main(sys.argv[1])
