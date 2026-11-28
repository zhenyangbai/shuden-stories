"""Edit an existing shot with the Omni video model: keep everything, change only what the instruction says.
queue: refs vedit <src.mp4> <dest.mp4> <instruction.txt> <ref1.png> [ref2.png ...]"""
from env import gcp_project
import base64, sys, time, pathlib
import engine

ROOT = engine.ROOT


def main(args):
    src, dest, ins = (ROOT / a for a in args[:3])
    refs = [ROOT / a for a in args[3:]]
    client = engine.genai.Client(vertexai=True, project=gcp_project(),
                                location=engine.LOCATION)
    vid = {"type": "video", "mime_type": "video/mp4", "data": base64.b64encode(src.read_bytes()).decode()}
    imgs = [engine.img_item(r.read_bytes(), "image/png" if r.suffix == ".png" else "image/jpeg") for r in refs]
    tags = " ".join(f"<IMAGE_REF_{n}>@Image{n + 1}" for n in range(len(imgs)))
    text = (f"[# Sources <VIDEO>@Video1] [# References {tags}]\n\nEdit this video. Keep EVERYTHING identical — the "
            "exact camera framing, timing, the set, the light, every movement, the woman's face, expression and "
            "performance. Change only this: " + ins.read_text().strip())
    t0 = time.time()
    it = client.interactions.create(model=engine.VIDEO_MODEL, input=[vid] + imgs + [{"type": "text", "text": text}],
                                    response_format={"type": "video", "aspect_ratio": "9:16", "resolution": "1080p"})
    engine.save_video(it.output_video, dest)
    print(f"VEDIT_OK {dest.name} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main(sys.argv[1:])
