"""New warm character candidates for The Last Train (Nano Banana 2.1). Writes portraits/v2/<name>_<n>.png."""
from env import gcp_project
import pathlib
import time

from google.genai import types

import make_refs as mr

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "portraits" / "v2"
LOOK = ("A candid, intimate 35mm film photograph, like a still from a warm Japanese indie film: shot on Kodak Portra 400 "
        "with a 50mm lens, soft natural film grain, warm honey-toned light, gentle halation, shallow depth of field with creamy "
        "bokeh, natural skin with real texture, pores and tiny imperfections, no retouching, no make-up look. Waist-up, the "
        "person looks slightly off camera, caught in a real, quiet moment with a soft, genuine expression that feels warm and "
        "a little wistful. A fictional adult character; must not resemble any real person. No text, no watermark.")
PEOPLE = {
 "saki": [
  "SAKI, a Japanese woman of about 28: a soft, gentle round face, shoulder-length wavy dark-brown hair with wispy see-through "
  "bangs, warm brown eyes with faint smile lines, a few loose strands across her cheek. She wears an oversized cream cable-knit "
  "cardigan over a white blouse. Setting: by a café window at dusk, warm lamplight on her face, city lights blurred behind her; "
  "she is half-smiling to herself, holding a warm mug.",
  "SAKI, a Japanese woman of about 28: a chin-length soft bob with curtain bangs, large expressive dark eyes, a tiny mole under "
  "her left eye, slightly flushed cheeks from the cold. She wears a beige trench coat over a navy knit sweater and a mustard "
  "knitted scarf. Setting: a quiet residential street at golden hour, low sun behind her lighting her hair; she has just "
  "laughed and is tucking hair behind her ear.",
  "SAKI, a Japanese woman of about 28: long straight black hair loosely tied in a low ponytail with strands falling around her "
  "face, a natural bare face, soft tired eyes, a small kind mouth. She wears a light grey hoodie under an open camel coat. "
  "Setting: inside a late-night train carriage, warm interior light, dark window behind her; she leans her head against the "
  "window, eyes half-closed, a faint smile.",
  "SAKI, a Japanese woman of about 28: messy chin-length layered hair, warm brown eyes, a slightly crooked shy smile with a "
  "dimple, a few freckles across her nose. She wears a faded denim shirt over a white T-shirt with a small silver necklace. "
  "Setting: a small cosy bookshop in warm afternoon light, shelves softly blurred behind her; she glances up from a book.",
 ],
 "ren": [
  "REN, a Japanese man of about 30: soft wavy black hair falling over his forehead, round tortoiseshell glasses, kind dark "
  "eyes, a gentle closed-mouth smile, faint stubble. He wears a cream roll-neck sweater. Setting: behind the counter of a small "
  "warm coffee shop at night, a pendant lamp glowing above him; he is looking down, wiping a cup, smiling at something.",
  "REN, a Japanese man of about 30: short tousled black hair, no glasses, warm brown eyes, a strong but soft jaw with light "
  "stubble, a quiet steady gaze. He wears a navy work jacket over a white T-shirt with a canvas barista apron. Setting: a "
  "street at dusk outside a coffee shop with a warm glowing window; he is leaning on the doorframe, looking down the street.",
  "REN, a Japanese man of about 30: slightly longer black hair tucked behind his ears, thin round gold-wire glasses, a soft "
  "beard shadow, thoughtful eyes with a hint of sadness and a small warm smile. He wears a charcoal knit sweater under a dark "
  "wool overcoat and a grey scarf. Setting: an old station platform at night lit by warm sodium lamps; he sits on a bench, "
  "his breath faintly misting, looking at the tracks.",
  "REN, a Japanese man of about 30: messy textured black hair, an easy lopsided smile, a dimple on one cheek, warm eyes that "
  "crinkle when he smiles, no glasses. He wears an olive-green work jacket over a grey hoodie. Setting: a riverside path at "
  "golden hour, warm sunlight behind him; he has turned towards someone off camera mid-laugh.",
 ],
}


def main():
    client = mr.genai.Client(vertexai=True, project=gcp_project(),
                             location="global")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, variants in PEOPLE.items():
        for n, who in enumerate(variants, 1):
            dest = OUT / f"{name}_{n}.png"
            if dest.exists():
                print(f"{dest.name}: exists, keeping"); continue
            mr.gen(client, [f"{who}\n\n{LOOK}"], "3:4", dest)
            time.sleep(2)
    print("CHARS_DONE")


if __name__ == "__main__":
    main()
