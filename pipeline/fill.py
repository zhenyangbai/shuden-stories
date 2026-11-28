"""Re-render part of a shot: a new 8 s take that starts on a given frame (and optionally ends on another), with a
replacement prompt. Use its first part to replace the bad tail of a take.
Queue: refs fill <episode.json> <shotN> <first.jpg> <last.jpg|-> <prompt.txt> <dest.mp4>"""
from env import gcp_project
import json, pathlib, sys
import engine, engine_cast, drama  # noqa: F401  (drama sets the drama rules on import? no — patch below)

ROOT = pathlib.Path(__file__).parent


def main(args):
    ep_path, n, first, last, prm, dest = args[:6]
    ep = json.loads((ROOT / ep_path).read_text()); i = int(n) - 1
    engine_cast._patch_engine(ep)
    engine.SHOT_RULE = drama.DRAMA_SHOT_RULE
    engine.CHARACTER = (ep.get("character", "") + " " + drama.SILENT_VOICE_RULE).strip()
    engine.AUDIO_RULE = drama.SILENT_AUDIO_RULE
    if ep.get("video_model"): engine.VIDEO_MODEL = ep["video_model"]
    shot = dict(ep["shots"][i]); shot["prompt"] = (ROOT / prm).read_text().strip()
    ep["shots"] = ep["shots"][:i] + [shot] + ep["shots"][i + 1:]
    sw = [x for x in ep.get("refs_switch", []) if int(x["shot"]) <= i + 1]
    engine.REFS = ROOT / (sw[-1]["refs"] if sw else ep["refs"])
    refs = engine.load_refs()
    import os
    from google import genai
    client = genai.Client(vertexai=True, project=gcp_project(), location=engine.LOCATION)
    lastp = None if last == "-" else ROOT / last
    engine.generate_shot(client, refs, ep, i, ep.get("resolution", "1080p"), ROOT / dest, ROOT / first, lastp)
    print("FILL_DONE", dest)


if __name__ == "__main__":
    main(sys.argv[1:])
