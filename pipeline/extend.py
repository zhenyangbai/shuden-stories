"""Extend an existing shot with Omni (continue it from its last frame) instead of starting a new clip from a still.
queue: refs extend <ep.json> <shotN (1-based, the NEW shot)> <src.mp4> <dest.mp4> [seconds=8]
Saves the raw response as <dest>_raw.mp4; dest = only the new part (last `seconds` s if the model returns source+extension)."""
import base64, json, subprocess, sys, time, pathlib
import engine, engine_cast
from env import gcp_project

ROOT = engine.ROOT


def main(args):
    ep_path, n, src, dest = ROOT / args[0], int(args[1]), ROOT / args[2], ROOT / args[3]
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
