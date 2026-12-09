#!/usr/bin/env python3
"""Mochi episode generator.

Video:  Gemini Omni 1.2 Flash (Vertex AI) — sound effects + babble only, no music.
        Each shot starts from the previous shot's last frame, so the action flows.
Music:  Lyria 3 Pro (Vertex AI) — one instrumental track per episode, mixed under.

Auth: Google Cloud credentials (gcloud auth application-default login).

Usage:
    python3 engine.py episodes/ep01_shanghai.json
    python3 engine.py episodes/ep01_shanghai.json --only 4   # redo just shot 4 (start+end locked)
    python3 engine.py episodes/ep01_shanghai.json --from 4   # redo shot 4 and everything after
    python3 engine.py episodes/ep01_shanghai.json --until 3  # redo shots 1-3 (shot 3 ends on shot 4's start)
    python3 engine.py episodes/ep01_shanghai.json --from 3 --until 5   # redo shots 3-5
    python3 engine.py episodes/ep01_shanghai.json --music    # redo only the music + mix
    python3 engine.py episodes/ep01_shanghai.json --restore 6  # bring back shot 6's previous take (no API)
    python3 engine.py episodes/ep01_shanghai.json --res 1080p
"""
from env import gcp_project
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import time

from google import genai

VIDEO_MODEL = os.environ.get("OMNI_MODEL", "gemini-omni-1.2-flash")   # Vertex AI ID, served from 'global'; episodes can set "video_model"
MUSIC_FADES = True  # False when the music file is already faded and levelled ("music_premixed")
MUSIC_MODEL = "lyria-3-pro-preview"
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "global")
MUSIC_VOLUME = float(os.environ.get("MOCHI_MUSIC_VOLUME", "0.28"))  # under the SFX
ROOT = pathlib.Path(__file__).parent
REFS = ROOT / "refs"
SHOT_PAUSE = float(os.environ.get("MOCHI_SHOT_PAUSE", "15"))  # seconds between shots (quota)
MAX_QUOTA_WAITS = 6  # 429 retries: ~30s, 60s, 2m, 4m, 8m, 10m

CHARACTER = (
    "MOCHI: the character from the reference images — a small, round xiaolongbao "
    "(soup dumpling) with soft off-white dough skin, pleated twisted top knot, "
    "glossy black bead eyes, small curved eyebrows, a tiny smile, rosy blush cheeks, "
    "stubby arms and two short legs. Always wears a small red canvas backpack with "
    "contrast stitching, dark straps, a front pocket with a brown buckle, and a "
    "'BAO' tag on the side. Look: handcrafted claymation / stop-motion miniature, "
    "warm soft lighting, shallow depth of field. Keep Mochi's exact proportions, "
    "colours and backpack identical to the reference images. Mochi is short and round "
    "— about as wide as he is tall — and must never stretch, grow taller or become "
    "elongated. All characters are "
    "claymation and speak only in cute wordless babbles, giggles and gasps — no "
    "real words or dialogue. No text overlays, no subtitles, no watermarks."
)
AUDIO_RULE = (
    "SOUND: diegetic sound only — ambience, foley, sound effects and character "
    "babbles. Absolutely NO music, no soundtrack, no instruments, no singing, "
    "no musical stings. Music will be added later."
)
SHOT_RULE = (
    "One unbroken take of about 8-10 seconds. The camera moves continuously and never "
    "cuts: no scene cuts, no insert shots, no close-up cutaways, no jump cuts. If the shot "
    "uses time ranges like [0-3s], they are beats within this single take, joined by "
    "smooth camera movement — not separate shots."
)
CONTINUE_RULE = (
    "CONTINUITY: The first image is the exact last frame of the previous shot. "
    "Start this video exactly on that frame — same set, lighting, characters, "
    "positions and camera — and continue the action smoothly from there. "
    "Any camera move or change of place happens naturally within the shot."
)
END_RULE = (
    "ENDING: The {n} image is the exact first frame of the NEXT shot. End this video "
    "exactly on that frame, so the two shots join seamlessly."
)


def backpack_note(mode):
    """Per-shot override for the backpack (shot field "backpack": "none" | "receives")."""
    if mode == "none":
        return ("BACKPACK OVERRIDE: In this shot Mochi does NOT have his backpack — no "
                "backpack, no straps, nothing on his back. Ignore the backpack shown in the "
                "reference images; use them only for Mochi's body, face and style.")
    if mode == "receives":
        return ("BACKPACK OVERRIDE: Mochi starts this shot WITHOUT his backpack (nothing on his "
                "back) and only receives the small red BAO backpack during this shot, exactly "
                "as described. Before that moment, no backpack or straps are visible on him.")
    return ""


def img_item(data: bytes, mime=None):
    if mime is None:
        mime = "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
    return {"type": "image", "mime_type": mime, "data": base64.b64encode(data).decode()}


def _is_generated_keyframe(path: pathlib.Path) -> bool:
    stem = path.stem.lower()
    return len(stem) >= 2 and stem[0] == "k" and stem[1:].isdigit()


def load_refs():
    imgs = sorted(
        p for p in REFS.iterdir()
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"} and not _is_generated_keyframe(p)
    )
    if not imgs:
        return []
    print(f"Using {len(imgs)} reference image(s): {', '.join(p.name for p in imgs)}")
    return [img_item(p.read_bytes(), "image/png" if p.suffix.lower() == ".png" else "image/jpeg")
            for p in imgs]


def _probe_frames(clip):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                          "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(clip)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return int(out.split(",")[0])


def _frame_png(clip, index, dest):
    """Frame `index` (0-based) of `clip` as a lossless full-resolution PNG."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), "-vf", f"select=eq(n\\,{index})",
                    "-frames:v", "1", str(dest)], check=True)
    return dest


HANDOFF_PICK = os.environ.get("HANDOFF_PICK") == "1"    # or episode key "handoff_pick": true
HANDOFF_CLEAN = os.environ.get("HANDOFF_CLEAN") == "1"  # or episode key "handoff_clean": true
HANDOFF_WINDOW = 10   # frames at the end of a shot considered as the hand-off frame
HANDOFF_MAX_TRIM = 7  # never cut more than this many frames (~0.3 s) off the end of a shot


def _tail_stats(clip, total):
    """Sharpness (Laplacian variance) and change-from-previous-frame for the last frames, on a small grey copy."""
    w, h = 180, 320
    start = max(0, total - HANDOFF_WINDOW)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(clip), "-vf",
                          f"select=gte(n\\,{start}),setpts=PTS-STARTPTS,scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    frames = [raw[k:k + w * h] for k in range(0, len(raw) - w * h + 1, w * h)]
    sharp, diff = [], []
    for k, f in enumerate(frames):
        acc = acc2 = n = 0
        for y in range(1, h - 1, 2):
            r = y * w
            for x in range(1, w - 1, 2):
                c = r + x
                lap = 4 * f[c] - f[c - 1] - f[c + 1] - f[c - w] - f[c + w]
                acc += lap; acc2 += lap * lap; n += 1
        sharp.append(acc2 / n - (acc / n) ** 2)
        if k:
            g = frames[k - 1]
            diff.append(sum(abs(f[i] - g[i]) for i in range(0, w * h, 7)) / (w * h / 7))
        else:
            diff.append(0.0)
    return start, sharp, diff


def pick_handoff(sharp, diff):
    """Index (within the tail) of the frame to hand off: skip a glitch/snap-back at the very end, prefer sharp."""
    m = len(sharp)
    if m < 3:
        return m - 1, "too short"
    d = sorted(diff[1:]); med = d[len(d) // 2]
    spikes = [k for k in range(1, m) if diff[k] > max(4 * med, med + 6)]
    end = spikes[0] if spikes else m          # frames from the first spike on are the glitch
    lo = max(0, m - 1 - HANDOFF_MAX_TRIM)
    cands = list(range(lo, end)) or [m - 1]
    best = max(sharp[k] for k in cands)
    last = cands[-1]
    k = max(c for c in cands if sharp[c] >= 0.85 * best)   # the latest frame that is (nearly) as sharp as the best
    why = (f"glitch at -{m - spikes[0]} frames, " if spikes else "") + \
          (f"sharpest frame {m - 1 - k} from the end" if k != m - 1 else "last frame is clean")
    return k, why


def last_frame(clip: pathlib.Path, dest: pathlib.Path, pick: bool = False):
    """The hand-off frame for the next shot, saved as a lossless PNG (dest's suffix is forced to .png).
    pick=True: choose the sharpest clean frame among the last few (skipping glitches/snap-backs at the very end)
    and trim the shot so it really ends there; done once per clip (sidecar shotNN.handoff.json)."""
    dest = dest.with_suffix(".png")
    total = _probe_frames(clip)
    side = clip.with_suffix(".handoff.json")
    if pick and not (side.exists() and side.stat().st_mtime >= clip.stat().st_mtime - 5):
        start, sharp, diff = _tail_stats(clip, total)
        k, why = pick_handoff(sharp, diff)
        cut = len(sharp) - 1 - k
        info = {"frames": total, "trimmed": cut, "why": why,
                "sharpness": [round(v) for v in sharp], "change": [round(v, 1) for v in diff]}
        if cut:
            keep = total - cut
            backup = clip.with_name(clip.stem + "_untrimmed.mp4")
            if not backup.exists():
                shutil.copy(clip, backup)
            tmp = clip.with_name(clip.stem + "_trim_tmp.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip),
                            "-vf", f"trim=end_frame={keep},setpts=PTS-STARTPTS",
                            "-af", f"atrim=end={keep / 24:.4f},asetpts=PTS-STARTPTS",
                            "-r", "24", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                            "-pix_fmt", "yuv420p", "-video_track_timescale", "90000",
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(tmp)], check=True)
            tmp.replace(clip)
            total = _probe_frames(clip)
            print(f"  hand-off: trimmed {cut} frame(s) off {clip.name} ({why}); original kept as {backup.name}")
        else:
            print(f"  hand-off: {clip.name} ends on a clean frame ({why})")
        side.write_text(json.dumps(info))
    return _frame_png(clip, total - 1, dest)


def _edge_level(img: pathlib.Path, sigma: float = 0.0) -> float:
    """Fine-detail energy of an image: mean |image - blur(image)| on the middle of the frame (where faces are),
    after an optional gaussian blur of `sigma`. Uses ffmpeg only (no numpy)."""
    pre = f"gblur=sigma={sigma}," if sigma > 0 else ""
    fc = (f"[0:v]scale=720:-2,{pre}crop=iw:ih*0.45:0:ih*0.25,format=gray,split[a][b];[b]gblur=sigma=2[c];"
          "[a][c]blend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG")
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(img), "-filter_complex", fc, "-f", "null", "-"],
                       capture_output=True, text=True)
    vals = [float(l.split("=")[-1]) for l in r.stderr.splitlines() if "lavfi.signalstats.YAVG" in l]
    return vals[-1] if vals else 0.0


def soften_handoff(frame: pathlib.Path, ref: pathlib.Path, min_sigma: float = 0.0) -> pathlib.Path:
    """Omni sharpens the frame it starts from, so chained shots get crunchier each time (S4 Eps 4–5).
    Blur the hand-off frame until its edge level matches the episode's opening reference, and hand THAT to
    the next shot. Cached as <frame>_soft.png while newer than the frame."""
    dest = frame.with_name(frame.stem + "_soft.png")
    if dest.exists() and dest.stat().st_mtime >= frame.stat().st_mtime:
        print(f"  hand-off: using cached {dest.name}")
        return dest
    target, have = _edge_level(ref), _edge_level(frame)
    sigma = 0.0
    if have > target * 1.05:
        lo, hi = 0.0, 4.0
        for _ in range(10):
            mid = (lo + hi) / 2
            if _edge_level(frame, mid) > target:
                lo = mid
            else:
                hi = mid
        sigma = round(hi, 2)
    sigma = max(sigma, min_sigma)   # a light blur also gets past Omni's false "prominent individual" flags
    if sigma > 0:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(frame), "-vf", f"gblur=sigma={sigma}",
                        str(dest)], check=True)
    else:
        shutil.copy(frame, dest)
    print(f"  hand-off: softened {frame.name} (edge {have:.2f} -> target {target:.2f}, sigma {sigma}) -> {dest.name}")
    return dest


def first_frame(clip: pathlib.Path, dest: pathlib.Path):
    return _frame_png(clip, 0, dest.with_suffix(".png"))


CLEAN_MODEL = os.environ.get("SHUDEN_IMAGE_MODEL", "gemini-nano-banana-3")


def clean_handoff(client, ep, frame: pathlib.Path):
    """Restore a hand-off frame with Nano Banana (sharper, de-artefacted, faces matched to the cast portraits),
    keeping composition and poses identical. Cached as <frame>_clean.png while it is newer than the frame."""
    dest = frame.with_name(frame.stem + "_clean.png")
    if dest.exists() and dest.stat().st_mtime >= frame.stat().st_mtime:
        print(f"  hand-off: using cached {dest.name}")
        return dest
    import re as _re
    from google.genai import types
    text = " ".join(str(ep.get(k, "")) for k in ("character", "cast"))
    faces = [p for p in sorted((ROOT / "portraits" / "final").glob("*_front.png"))
             if _re.search(rf"\b{_re.escape(p.stem[:-6])}\b", text, _re.IGNORECASE)]
    labels = ", ".join(f"image {n + 2} = {p.stem[:-6].capitalize()}" for n, p in enumerate(faces))
    prompt = ("Image 1 is the LAST frame of a shot in a live-action Japanese TV drama; it will be the FIRST frame of the "
              "next shot, so the result must line up with it exactly. Restore image 1: keep the EXACT same camera "
              "framing, composition, background, lighting, colour grade and film grain, and every person's exact "
              "position, pose, head angle, gaze, expression, hands and clothing. Only improve quality: sharpen soft "
              "or smeared areas, remove video compression artefacts and AI distortions, and fix any warped hands or "
              "features." + (f" The attached portraits ({labels}) show the actors: make each person's face match "
                             "their portrait exactly (same face shape, eyes, nose, mouth, hair) without changing "
                             "the pose, angle or expression." if faces else "") +
              " Do not add, remove or move anything. No text, no watermark.")
    parts = [types.Part.from_bytes(data=frame.read_bytes(), mime_type="image/png")] + \
            [types.Part.from_bytes(data=p.read_bytes(), mime_type="image/png") for p in faces] + [prompt]
    def once():
        r = client.models.generate_content(
            model=CLEAN_MODEL, contents=parts,
            config=types.GenerateContentConfig(response_modalities=["IMAGE"],
                                               image_config=types.ImageConfig(aspect_ratio="9:16")))
        data = next(p.inline_data.data for p in r.candidates[0].content.parts if p.inline_data)
        dest.write_bytes(data)
    call_api(once, f"clean {frame.name}", 2)
    print(f"  hand-off: cleaned {frame.name} -> {dest.name}" + (f" (faces: {labels})" if faces else ""))
    return dest


def save_video(vid, dest):
    if getattr(vid, "data", None):
        dest.write_bytes(base64.b64decode(vid.data))
    elif str(getattr(vid, "uri", "")).startswith("gs://"):
        from google.cloud import storage
        bucket, _, blob = vid.uri[5:].partition("/")
        storage.Client().bucket(bucket).blob(blob).download_to_filename(str(dest))
    else:
        raise RuntimeError("no video in response")


def generate_shot(client, refs, ep, i, res, dest, prev_frame=None, next_frame=None, retries=2):
    """prev_frame → used as FIRST_FRAME; next_frame → used as LAST_FRAME (needs prev_frame)."""
    shot = ep["shots"][i]
    if next_frame and not prev_frame:
        next_frame = None  # Omni requires LAST_FRAME to be paired with FIRST_FRAME

    frames = []
    frame_notes = []
    if prev_frame and next_frame:
        frames.append(img_item(prev_frame.read_bytes()))
        frames.append(img_item(next_frame.read_bytes()))
        frame_notes.append(
            "Use the first image as the exact starting frame (0s) and the second image as the exact "
            "final frame (8s), smoothly bridging the motion, expressions, and locked camera framing "
            "between them in one continuous unbroken shot with zero jump cuts."
        )
    elif prev_frame:
        frames.append(img_item(prev_frame.read_bytes()))
        frame_notes.append(
            "Use this image as the exact starting frame (0s) — same set, lighting, characters, "
            "positions, and camera framing — and continue the action smoothly from there."
        )

    # When prev_frame (or prev_frame + next_frame) already locks the exact scene, wardrobe, and cast faces,
    # do NOT append extra reference images unless explicitly requested — extra images switch Gemini Omni
    # out of strict keyframe interpolation into R2V mode and bleed poses/props from other moments.
    active_refs = list(refs) if (not prev_frame or shot.get("use_refs_with_keyframes")) else []
    if active_refs:
        start_idx = len(frames) + 1
        end_idx = len(frames) + len(active_refs)
        ref_range = f"image {start_idx}" if start_idx == end_idx else f"images {start_idx}–{end_idx}"
        frame_notes.append(
            f"REFERENCES: Use {ref_range} as character, wardrobe, and environment references to keep "
            "faces, outfits, and lighting consistent (not as literal starting frames)."
        )

    parts = []
    if shot.get("rewrite_focus"):
        parts.append(f"CRITICAL DIRECTOR FIX FOR THIS TAKE (MUST FOLLOW): {shot['rewrite_focus']}")
    parts.append(f"THIS SHOT (0–8s): {shot['prompt']}")
    if shot.get("audio"):
        parts.append(f"SOUNDS IN THIS SHOT: {shot['audio']}")
    parts.append(SHOT_RULE)
    parts.append(AUDIO_RULE)

    # Only include adjacent-shot text prompts when NOT already anchored by keyframe images
    if not prev_frame and i > 0:
        parts.append(f"PREVIOUS SHOT (for context): {ep['shots'][i - 1]['prompt']}")
    if not next_frame and not prev_frame and i + 1 < len(ep["shots"]):
        parts.append(f"NEXT SHOT (for context): {ep['shots'][i + 1]['prompt']}")

    style_note = (
        f"SETTING & STYLE (if initial positions in style differ from THIS SHOT or the keyframe images, "
        f"follow THIS SHOT and the keyframe images): {ep['style']}"
        if prev_frame
        else f"SETTING & STYLE: {ep['style']}"
    )
    parts.extend(
        p for p in [
            CHARACTER,
            backpack_note(shot.get("backpack")),
            f"OTHER CHARACTERS (keep identical in every shot): {ep['cast']}" if ep.get("cast") else "",
            style_note,
        ]
        if p
    )

    inputs = frames + active_refs
    prompt = "\n\n".join(frame_notes + parts)
    inputs.append({"type": "text", "text": prompt})

    def once():
        t0 = time.time()
        interaction = client.interactions.create(
            model=VIDEO_MODEL, input=inputs,
            response_format={"type": "video", "aspect_ratio": "9:16", "resolution": res},
        )
        save_video(interaction.output_video, dest)
        print(f"  ✓ {dest.name} ({time.time() - t0:.0f}s)")

    call_api(once, f"shot {i + 1}", retries)


def is_quota_error(e):
    s = str(e).lower()
    return "429" in s or "resource_exhausted" in s or "too_many_requests" in s or "resource has been exhausted" in s


def call_api(fn, label, retries=2):
    """Run an API call. Quota (429) errors wait longer each time; other errors retry quickly."""
    failures = quota_waits = 0
    while True:
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            if is_quota_error(e) and quota_waits < MAX_QUOTA_WAITS:
                wait = min(30 * 2 ** quota_waits, 600) + random.uniform(0, 10)
                quota_waits += 1
                print(f"  ⏳ {label}: Vertex AI quota limit (429), waiting {wait:.0f}s "
                      f"then retrying ({quota_waits}/{MAX_QUOTA_WAITS})…")
                time.sleep(wait)
                continue
            failures += 1
            print(f"  ✗ {label} attempt {failures} failed: {e}")
            if failures > retries:
                if is_quota_error(e):
                    print("  Still rate-limited. Wait a while and rerun the same command "
                          "(finished shots are kept), or request a higher quota in the Cloud console.")
                raise
            time.sleep(10)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


def stitch(clips, out):
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    str(out)], check=True)
    lst.unlink()


def generate_music(client, ep, seconds, dest, retries=2):
    prompt = (
        f"Instrumental background score for a {seconds:.0f}-second children's claymation "
        f"short film. {ep['music']} Make the piece exactly {seconds:.0f} seconds long: "
        "a short gentle intro, a playful main section that builds, and a warm, clear "
        "ending in the last 5 seconds. Strictly instrumental — no vocals, no lyrics, "
        "no humming. Keep it light and uncluttered so sound effects sit on top."
    )
    def once():
        t0 = time.time()
        interaction = client.interactions.create(model=MUSIC_MODEL, input=prompt)
        dest.write_bytes(base64.b64decode(interaction.output_audio.data))
        print(f"  ✓ {dest.name} ({time.time() - t0:.0f}s, {duration(dest):.0f}s of music)")

    call_api(once, "music", retries)


def mix(video, music, out):
    secs = duration(video)
    fade_start = max(secs - 2.5, 0)
    # Music loops if shorter than the video, is trimmed to length, faded in/out,
    # and set under the shot audio (SFX + babble) at MUSIC_VOLUME.
    fades = f",afade=t=in:d=1,afade=t=out:st={fade_start:.2f}:d=2.5" if MUSIC_FADES else ""
    fc = (f"[1:a]atrim=0:{secs:.2f},asetpts=PTS-STARTPTS,volume={MUSIC_VOLUME}{fades}[m];"
          f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                    "-stream_loop", "-1", "-i", str(music), "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=pathlib.Path)
    ap.add_argument("--res", default=None, help="360p | 720p | 1080p | 4k")
    ap.add_argument("--from", dest="from_shot", type=int,
                    help="regenerate this shot and every shot after it (keeps continuity)")
    ap.add_argument("--until", dest="until_shot", type=int,
                    help="regenerate every shot up to and including this one; the last one "
                         "ends on the next shot's first frame (combine with --from for a range)")
    ap.add_argument("--only", type=int,
                    help="redo just this shot, locked between the end of the previous shot "
                         "and the start of the next one (same as --from N --until N)")
    ap.add_argument("--music", action="store_true", help="regenerate only the music and remix")
    ap.add_argument("--restore", type=int, metavar="N",
                    help="swap shot N with its saved previous take (shotNN_prev_take.mp4), then "
                         "re-stitch and remix with the existing music — no API calls")
    ap.add_argument("--parallel", action="store_true",
                    help="render independent shots in parallel (uses per-shot first_frame/last_frame keyframes)")
    ap.add_argument("--workers", type=int, default=4,
                    help="max concurrent Omni workers when --parallel is set (default 4)")
    args = ap.parse_args()
    if args.restore and (args.only or args.from_shot or args.until_shot or args.music):
        sys.exit("Use --restore on its own.")
    if args.only and (args.from_shot or args.until_shot):
        sys.exit("Use --only on its own, or --from/--until.")
    if args.only:
        args.from_shot = args.until_shot = args.only

    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is required: brew install ffmpeg")
    ep = json.loads(args.episode.read_text())
    res = args.res or ep.get("resolution", "720p")
    name = args.episode.stem
    out_dir = ROOT / "output" / name
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.restore:
        shot = out_dir / f"shot{args.restore:02d}.mp4"
        prev = out_dir / f"shot{args.restore:02d}_prev_take.mp4"
        if not prev.exists():
            sys.exit(f"No previous take found: {prev}")
        tmp = out_dir / f"shot{args.restore:02d}_swap.tmp.mp4"
        prev.replace(tmp)
        if shot.exists():
            shot.replace(prev)  # the take you're replacing becomes the new prev_take
        tmp.replace(shot)
        print(f"Restored the previous take of shot {args.restore} "
              f"(the take it replaced is now {prev.name}; run --restore {args.restore} again to swap back).")
        clips = [out_dir / f"shot{i + 1:02d}.mp4" for i in range(len(ep["shots"]))]
        if not all(c.exists() for c in clips):
            sys.exit("Some shots are missing — run the episode to finish them.")
        raw = out_dir / f"{name}_nomusic.mp4"
        stitch(clips, raw)
        music = out_dir / f"{name}_music.mp3"
        final = out_dir / f"{name}_final.mp4"
        if music.exists():
            mix(raw, music, final)
        else:
            shutil.copy(raw, final)
        print(f"\n🎬 Final episode ({duration(raw):.0f}s): {final}")
        return

    project = gcp_project()
    client = genai.Client(vertexai=True, project=project, location=LOCATION)

    clips = [out_dir / f"shot{i + 1:02d}.mp4" for i in range(len(ep["shots"]))]
    n = len(clips)
    first = args.from_shot or (1 if args.until_shot else None)
    last = args.until_shot or (n if args.from_shot else None)
    if first and not (1 <= first <= (last or n) <= n):
        sys.exit(f"Shot numbers must be between 1 and {n}, with --from ≤ --until.")

    if not args.music:
        refs = load_refs()
        # The shot after the redone range stays as-is, so lock the range's end to its first frame.
        end_lock = None
        if last and last < n and clips[last].exists() and not ep["shots"][last].get("cut"):
            end_lock = first_frame(clips[last], out_dir / f"shot{last + 1:02d}_first.png")
        if first:
            print(f"Redoing shot{'s' if first != last else ''} {first}"
                  f"{f'–{last}' if first != last else ''} of {n}"
                  f"{f', ending on the start of shot {last + 1}' if end_lock else ''}")
        def _resolve_kf(val):
            if not val:
                return None
            p = pathlib.Path(val)
            if not p.is_absolute():
                p = ROOT / p
            return p if p.exists() else None

        # Determine which shots need rendering
        pending_indices = []
        for i, dest in enumerate(clips):
            redo = bool(first) and first <= i + 1 <= last
            if args.only and (i + 1) != args.only:
                continue
            if dest.exists() and not redo:
                if not first:
                    print(f"Shot {i + 1}: exists, keeping")
                continue
            pending_indices.append((i, dest, redo))

        # Parallel keyframe mode: when --parallel is requested (or all pending shots have explicit first_frame)
        all_have_kfs = bool(pending_indices) and all(
            _resolve_kf(ep["shots"][i].get("first_frame")) is not None for i, _, _ in pending_indices
        )
        if (args.parallel or all_have_kfs) and len(pending_indices) > 1 and all_have_kfs:
            max_w = max(1, min(args.workers, len(pending_indices)))
            print(f"Parallel keyframe mode: rendering {len(pending_indices)} shots concurrently (workers={max_w})…")

            def _run_one(item):
                idx, dst, _ = item
                sh = ep["shots"][idx]
                prev_kf = _resolve_kf(sh.get("first_frame"))
                next_kf = _resolve_kf(sh.get("last_frame"))
                old_f = dst.with_name(f"shot{idx + 1:02d}_prev_take.mp4")
                if dst.exists():
                    dst.replace(old_f)
                locks = [w for w, f in (("start", prev_kf), ("end", next_kf if prev_kf else None)) if f]
                lock_note = " (locked " + " + ".join(locks) + ")" if locks else ""
                print(f"Shot {idx + 1}/{n} @ {res}{lock_note} [parallel]…")
                try:
                    generate_shot(client, refs, ep, idx, res, dst, prev_kf, next_kf)
                except Exception:
                    if old_f.exists() and not dst.exists():
                        old_f.replace(dst)
                    raise

            with ThreadPoolExecutor(max_workers=max_w) as pool:
                futs = [pool.submit(_run_one, item) for item in pending_indices]
                for fut in as_completed(futs):
                    fut.result()
        else:
            generated = 0
            for i, dest, redo in pending_indices:
                sh = ep["shots"][i]
                prev = _resolve_kf(sh.get("first_frame"))
                if prev is None and i > 0 and clips[i - 1].exists() and not sh.get("cut"):
                    prev = last_frame(clips[i - 1], out_dir / f"shot{i:02d}_last.png",
                                      pick=bool(ep.get("handoff_pick", HANDOFF_PICK)))
                    if ep.get("handoff_clean", HANDOFF_CLEAN):
                        prev = clean_handoff(client, ep, prev)
                    if ep.get("handoff_soften"):
                        ref_img = ROOT / ep["refs"] / "opening.png"
                        if ref_img.exists():
                            prev = soften_handoff(prev, ref_img, float(ep.get("handoff_min_sigma", 0)))
                nxt = _resolve_kf(sh.get("last_frame"))
                if nxt is None and redo and i + 1 == last:
                    nxt = end_lock
                old = dest.with_name(f"shot{i + 1:02d}_prev_take.mp4")
                if dest.exists():  # keep the old take, just in case
                    dest.replace(old)
                locks = [w for w, f in (("start", prev), ("end", nxt if prev else None)) if f]
                lock_note = " (locked " + " + ".join(locks) + ")" if locks else ""
                if generated and SHOT_PAUSE:
                    time.sleep(SHOT_PAUSE)  # spread requests out to stay under the per-minute quota
                print(f"Shot {i + 1}/{n} @ {res}{lock_note}…")
                generated += 1
                try:
                    generate_shot(client, refs, ep, i, res, dest, prev, nxt)
                except Exception:
                    if old.exists() and not dest.exists():
                        old.replace(dest)
                        print("  Kept the previous take.")
                    raise

    if not all(c.exists() for c in clips):
        sys.exit("Some shots are missing — run again to finish them.")

    raw = out_dir / f"{name}_nomusic.mp4"
    if not args.music or not raw.exists():
        stitch(clips, raw)
    secs = duration(raw)

    music = out_dir / f"{name}_music.mp3"
    # New music only when asked (--music) or missing — never just because shots were redone.
    if ep.get("music") and (args.music or not music.exists()):
        print(f"Music for {secs:.0f}s with Lyria 3 Pro…")
        generate_music(client, ep, secs, music)

    final = out_dir / f"{name}_final.mp4"
    if music.exists():
        mix(raw, music, final)
    else:
        shutil.copy(raw, final)
    print(f"\n🎬 Final episode ({secs:.0f}s): {final}")
    if secs < 60:
        print("   Under 60s — add a shot to the episode file and run again (existing shots are kept).")


if __name__ == "__main__":
    main()
