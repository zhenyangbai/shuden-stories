#!/usr/bin/env python3
"""Make character reference photos for The Last Train with Nano Banana 2.1 (Vertex AI).

Feeds the episode-1 frames in portraits/sources/ so the faces match the existing renders.
Writes portraits/<name>_<kind>_<n>.png — pick the best one per character for the refs folders.
"""
from env import gcp_project
import os
import pathlib
import time

from google import genai
from google.genai import types

ROOT = pathlib.Path(__file__).parent
SRC, OUT = ROOT / "portraits" / "sources", ROOT / "portraits"
MODELS = ["gemini-nano-banana-2.1", "gemini-3.1-flash-image", "gemini-3-pro-image"]
VARIANTS = 2

COMMON = ("Use the attached film stills ONLY to match this exact person's face, facial features, age, skin tone "
          "and hairstyle as closely as possible — it must clearly be the same person. Create a new photorealistic "
          "photograph: a fictional adult character for a Japanese TV drama, natural skin texture, no retouching, "
          "shot on a cinema camera with an 85mm lens, soft even studio light, plain light-grey seamless background, "
          "neutral calm expression, looking straight at the camera. No text, no watermark, no props.")
PEOPLE = {
    "saki": ("SAKI: a Japanese woman of about 28 with shoulder-length straight black hair and blunt bangs, small "
             "silver hoop earrings. She wears a plain white crew-neck T-shirt.", ["saki_a.jpg", "saki_b.jpg"]),
    "ren": ("REN: a Japanese man of about 30 with slightly messy short black hair, thin round wire-rimmed glasses "
            "and light stubble. He wears a plain white crew-neck T-shirt.", ["ren_a.jpg", "ren_b.jpg"]),
}
KINDS = {
    "portrait": ("Head-and-shoulders portrait, face filling the upper half of the frame.", "3:4"),
    "full": ("Full-body photo standing straight, arms relaxed, whole body in frame from head to shoes, "
             "plain dark trousers and simple dark shoes.", "9:16"),
}


def main():
    project = gcp_project()
    client = genai.Client(vertexai=True, project=project, location="global")
    model = None
    for name, (who, files) in PEOPLE.items():
        imgs = [types.Part.from_bytes(data=(SRC / f).read_bytes(), mime_type="image/jpeg") for f in files]
        for kind, (framing, ratio) in KINDS.items():
            for n in range(1, VARIANTS + 1):
                dest = OUT / f"{name}_{kind}_{n}.png"
                if dest.exists():
                    print(f"{dest.name}: exists, keeping"); continue
                prompt = f"{who} {framing} {COMMON}"
                for m in ([model] if model else MODELS):
                    try:
                        r = client.models.generate_content(
                            model=m, contents=[*imgs, prompt],
                            config=types.GenerateContentConfig(
                                response_modalities=["IMAGE"],
                                image_config=types.ImageConfig(aspect_ratio=ratio)))
                        part = next(p for p in r.candidates[0].content.parts if p.inline_data)
                        dest.write_bytes(part.inline_data.data)
                        model = m
                        print(f"  ✓ {dest.name} ({m})"); break
                    except Exception as e:  # noqa: BLE001
                        print(f"  ✗ {dest.name} with {m}: {str(e)[:200]}")
                        if "429" in str(e):
                            time.sleep(60)
                time.sleep(3)
    print(f"\nDone. Model used: {model}. Photos in {OUT}")


if __name__ == "__main__":
    main()
