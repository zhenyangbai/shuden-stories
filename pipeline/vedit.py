"""Edit an existing shot with the Omni video model: keep everything, change only what the instruction says.
queue: refs vedit <src.mp4> <dest.mp4> <instruction.txt> <ref1.png> [ref2.png ...]"""
from env import gcp_project
import base64, sys, time, pathlib
import engine

ROOT = engine.ROOT


def _resolve(p: str) -> pathlib.Path:
    cand = pathlib.Path(p)
    return cand if cand.is_absolute() else (ROOT / cand)


def main(args):
    src, dest, ins = (_resolve(a) for a in args[:3])
    refs = [_resolve(a) for a in args[3:] if _resolve(a).exists()]
    client = engine.genai.Client(vertexai=True, project=gcp_project(),
                                location=engine.LOCATION)
    vid = {"type": "video", "mime_type": "video/mp4", "data": base64.b64encode(src.read_bytes()).decode()}
    imgs = [engine.img_item(r.read_bytes(), "image/png" if r.suffix == ".png" else "image/jpeg") for r in refs]
    tags = " ".join(f"<IMAGE_REF_{n}>@Image{n + 1}" for n in range(len(imgs)))
    ref_hdr = f" [# References {tags}]" if tags else ""
    text = (f"[# Sources <VIDEO>@Video1]{ref_hdr}\n\nEdit this video. Keep EVERYTHING else identical — the "
            "exact camera framing, timing, the set, the light, every movement, and every character's exact face, "
            "hair, glasses, outfit, expression, and performance. Change only this: " + ins.read_text().strip())
    t0 = time.time()
    dest.parent.mkdir(parents=True, exist_ok=True)
    it = client.interactions.create(model=engine.VIDEO_MODEL, input=[vid] + imgs + [{"type": "text", "text": text}],
                                    response_format={"type": "video", "aspect_ratio": "9:16", "resolution": "1080p"})
    engine.save_video(it.output_video, dest)
    print(f"VEDIT_OK {dest.name} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main(sys.argv[1:])
