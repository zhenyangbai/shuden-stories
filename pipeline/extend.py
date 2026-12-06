"""Extend an existing shot with Omni (continue it from its last frame) instead of starting a new clip from a still.
queue: refs extend <ep.json> <shotN (1-based, the NEW shot)> <src.mp4> <dest.mp4> [seconds=8]
Saves the raw response as <dest>_raw.mp4; dest = only the new part (last `seconds` s if the model returns source+extension)."""
import base64, json, subprocess, sys, time, pathlib
import engine, engine_cast
from env import gcp_project

ROOT = engine.ROOT


def _resolve(p: str) -> pathlib.Path:
    cand = pathlib.Path(p)
    return cand if cand.is_absolute() else (ROOT / cand)


def trim_and_extend(ep_arg: str, shot_n: int, src_arg: str, dest_arg: str, trim_s: float, target_total_s: float = 8.0) -> None:
    """Trim `src` cleanly at `trim_s` (removing a tail glitch) and extend seamlessly back to `target_total_s`."""
    ep_path, src, dest = _resolve(ep_arg), _resolve(src_arg), _resolve(dest_arg)
    dest.parent.mkdir(parents=True, exist_ok=True)
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    engine_cast._patch_engine(ep)
    shot = ep["shots"][int(shot_n) - 1]
    refs = engine.load_refs()
    client = engine.genai.Client(vertexai=True, project=gcp_project(), location=engine.LOCATION)

    trim_s = max(2.5, min(target_total_s - 1.5, float(trim_s)))
    ext_secs = max(4, int(round(target_total_s - trim_s + 0.5)))  # Omni extend supports >=4s cleanly, then we trim exact total
    prefix_mp4 = dest.with_name(dest.stem + "_prefix.mp4")
    silent_prefix = dest.with_name(dest.stem + "_prefix_silent.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(src), "-t", f"{trim_s:.2f}",
        "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", str(prefix_mp4),
    ], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(prefix_mp4), "-an", "-c:v", "copy", str(silent_prefix)], check=True)

    vid = {"type": "video", "mime_type": "video/mp4", "data": base64.b64encode(silent_prefix.read_bytes()).decode()}
    tags = " ".join(f"<IMAGE_REF_{k}>@Image{k + 1}" for k in range(len(refs)))
    parts = [
        f"[# Sources <VIDEO>@Video1] [# References {tags}]" if tags else "[# Sources <VIDEO>@Video1]",
        f"EXTEND THIS VIDEO seamlessly from its very last frame ({trim_s:.1f}s) to complete the remaining beat of this 8-second shot. "
        "Keep the exact same locked-off camera, framing, set, light, people, faces, glasses, and clothes. "
        "Do NOT cut, zoom, or restart the action; continue smoothly and naturally with mouths relaxed and closed at the end.",
        engine.CHARACTER,
        f"SETTING & STYLE: {ep.get('style', '')}",
        f"FULL SHOT BEAT FOR CONTEXT: {shot.get('prompt', '')}",
    ]
    if shot.get("audio"):
        parts.append(f"AMBIENCE IN REMAINING SECONDS: {shot['audio']}")
    parts.append(engine.AUDIO_RULE)
    text = "\n\n".join(parts)
    raw = dest.with_name(dest.stem + "_extraw.mp4")

    def once():
        it = client.interactions.create(
            model=engine.VIDEO_MODEL,
            input=[vid] + list(refs) + [{"type": "text", "text": text}],
            response_format={"type": "video", "aspect_ratio": "9:16", "resolution": "1080p", "duration": f"{ext_secs}s", "task": "extend"},
        )
        engine.save_video(it.output_video, raw)

    engine.call_api(once, f"trim+extend shot {shot_n}", 2)
    d_pre, d_raw = engine.duration(prefix_mp4), engine.duration(raw)
    tail_needed = max(0.8, target_total_s - d_pre)
    tail_mp4 = dest.with_name(dest.stem + "_tail.mp4")
    if d_raw > d_pre + 0.5:
        fps = 24
        start_f = round(d_pre * fps)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(raw),
            "-vf", f"trim=start_frame={start_f}:duration={tail_needed:.2f},setpts=PTS-STARTPTS",
            "-af", f"atrim=start={d_pre:.2f}:duration={tail_needed:.2f},asetpts=PTS-STARTPTS",
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", str(tail_mp4),
        ], check=True)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(raw), "-t", f"{tail_needed:.2f}",
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", str(tail_mp4),
        ], check=True)

    # Concatenate prefix (preserving original spoken audio in 0..trim_s) + extended tail
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(prefix_mp4), "-i", str(tail_mp4),
        "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(dest),
    ], check=True)
    for tmp_f in (prefix_mp4, silent_prefix, raw, tail_mp4):
        tmp_f.unlink(missing_ok=True)
    print(f"TRIM_EXTEND_OK {dest.name} ({engine.duration(dest):.2f}s)")


def main(args):
    if "--trim-to" in args:
        idx = args.index("--trim-to")
        trim_s = float(args[idx + 1])
        clean = [a for i, a in enumerate(args) if i not in (idx, idx + 1)]
        trim_and_extend(clean[0], int(clean[1]), clean[2], clean[3], trim_s=trim_s)
        return
    ep_path, n, src, dest = _resolve(args[0]), int(args[1]), _resolve(args[2]), _resolve(args[3])
    secs = int(args[4]) if len(args) > 4 else 8
    ep = json.loads(ep_path.read_text())
    engine_cast._patch_engine(ep)
    shot, prev = ep["shots"][n - 1], ep["shots"][n - 2]
    refs = engine.load_refs()
    client = engine.genai.Client(vertexai=True, project=gcp_project(),
                                 location=engine.LOCATION)
    silent = dest.with_name(dest.stem + "_srcsilent.mp4")   # a source WITH speech is refused as a "speech edit"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-an", "-c:v", "copy", str(silent)], check=True)
    vid = {"type": "video", "mime_type": "video/mp4", "data": base64.b64encode(silent.read_bytes()).decode()}
    tags = " ".join(f"<IMAGE_REF_{k}>@Image{k + 1}" for k in range(len(refs)))
    body = shot["prompt"]
    if shot.get("line"):
        body += f' {shot.get("speaker", "The character")} says: "{shot["line"]}"'
    parts = [f"[# Sources <VIDEO>@Video1] [# References {tags}]",
             f"EXTEND THIS VIDEO by exactly {secs} seconds. Continue the source video seamlessly from its very last frame, "
             "as one continuous take: the same locked-off camera, framing, set, light, people, faces, clothes and props, with "
             "every object exactly where it is at the end of the source. Do not restart, repeat or re-stage the source; the "
             "new seconds begin exactly where it ends.",
             engine.CHARACTER, f"SETTING & STYLE: {ep['style']}",
             f"THE SOURCE VIDEO (already filmed, for context): {prev['prompt']}",
             f"WHAT HAPPENS IN THE NEW {secs} SECONDS: {body}"]
    if shot.get("audio"):
        parts.append(f"SOUNDS IN THE NEW SECONDS: {shot['audio']}")
    parts.append(engine.AUDIO_RULE)
    text = "\n\n".join(parts)
    t0 = time.time()
    raw = dest.with_name(dest.stem + "_raw.mp4")

    def once():
        it = client.interactions.create(model=engine.VIDEO_MODEL, input=[vid] + list(refs) + [{"type": "text", "text": text}],
                                        response_format={"type": "video", "aspect_ratio": "9:16", "resolution": "1080p",
                                                         "duration": f"{secs}s", "task": "extend"})
        engine.save_video(it.output_video, raw)

    engine.call_api(once, f"extend shot {n}", 2)
    d_src, d_raw = engine.duration(src), engine.duration(raw)
    print(f"  raw {raw.name}: {d_raw:.2f}s (source {d_src:.2f}s) in {time.time() - t0:.0f}s")
    if d_raw > secs + 1.0:   # source + extension returned: keep only the new part
        fps = 24; start = round(d_src * fps)   # frame-exact: drop the re-rendered source frames
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-vf", f"trim=start_frame={start},setpts=PTS-STARTPTS",
                        "-af", f"atrim=start={d_src},asetpts=PTS-STARTPTS", "-c:v", "libx264", "-crf", "16",
                        "-preset", "veryfast", "-pix_fmt", "yuv420p", "-video_track_timescale", "90000", "-c:a", "aac",
                        str(dest)], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-c", "copy", "-video_track_timescale", "90000",
                        str(dest)], check=True)
    print(f"EXTEND_OK {dest.name} ({engine.duration(dest):.2f}s)")


if __name__ == "__main__":
    main(sys.argv[1:])
