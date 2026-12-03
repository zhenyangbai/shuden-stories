#!/usr/bin/env python3
"""Season 6 (路面電車 THE TRAM — Hong Kong) character candidates & location concept stills.

Uses Nano Banana 2.1 (Vertex AI) via make_refs.gen().
Writes:
  portraits/s6/aoi_{1..4}.png        (3:4 candidate portraits for Aoi — tan skin, black glasses)
  portraits/s6/kohei_{1..4}.png      (3:4 candidate portraits for Kohei — small eyes, modest height/build)
  portraits/s6/locations/loc_*.png   (9:16 Hong Kong location scouting stills with authentic HK neon)
  portraits/s6/{aoi_cast,kohei_cast,locations_sheet}.jpg  (labeled contact sheets)
"""
import os
import pathlib
import time

import make_refs as mr

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "portraits" / "s6"
LOC_OUT = OUT / "locations"

CHAR_LOOK = (
    "A candid, intimate 35mm film photograph, like a still from a warm Hong Kong / Japanese indie film: "
    "shot on Kodak Portra 400 with a 50mm lens, soft natural film grain, warm amber and subtle emerald neon "
    "bokeh, gentle halation, shallow depth of field, natural skin with real texture, pores and tiny imperfections, "
    "no retouching, no heavy makeup. Waist-up portrait, the person looks slightly off camera, caught in a real, "
    "quiet moment with a natural, understated expression. A fictional adult character; must not resemble any real "
    "person. No watermark, no subtitles."
)

PEOPLE = {
    "aoi": [
        (
            "AOI, a Japanese woman of about 28 living in Hong Kong: warm sun-tanned skin (healthy golden-brown outdoor "
            "tan from weekend hiking and swimming), wearing distinctive thick black-rimmed rectangular acetate glasses, "
            "shoulder-length dark-brown hair loosely clipped half-up with a matte claw clip with soft wispy strands "
            "framing her face, bright observant dark eyes behind her glasses, a wry, relaxed half-smile. She wears a "
            "breathable cream sleeveless linen blouse with an unbuttoned olive cotton overshirt draped loosely over her "
            "shoulders. Setting: inside the upper deck of an old wooden Hong Kong tram at night, rain-streaked glass "
            "behind her glowing with softly blurred amber and emerald Traditional Chinese neon signs (押, 酒家)."
        ),
        (
            "AOI, a Japanese woman of about 28 living in Hong Kong: warm sun-tanned skin, wearing classic thick "
            "black-rimmed slightly rounded acetate glasses, a textured chin-length dark-brown bob tucked behind one ear, "
            "natural dark brows, subtle freckles across her sun-kissed cheeks, calm intelligent eyes and a faint warm "
            "smile. She wears a crisp white cotton button-down shirt with rolled-up sleeves and a thin canvas tote strap "
            "on her shoulder. Setting: seated in a retro Hong Kong cha chaan teng booth at night, pale mint-green wall "
            "tiles and warm overhead fluorescent light, softly blurred neon outside the window."
        ),
        (
            "AOI, a Japanese woman of about 28 living in Hong Kong: rich warm sun-tanned complexion, wearing bold "
            "black-rimmed square acetate glasses slightly resting on her nose, long wavy dark-brown hair tied in a "
            "messy low bun with loose strands in the humid air, warm expressive eyes, a small crooked teasing smile. "
            "She wears a navy sleeveless knit top under a lightweight beige linen cardigan. Setting: on the Central–"
            "Mid-Levels Escalator in Hong Kong at night under warm tube lights, blurred red and green Hong Kong neon "
            "signs (茶餐廳, 酒吧) glowing through the glass side panels."
        ),
        (
            "AOI, a Japanese woman of about 28 living in Hong Kong: natural sun-tanned golden-olive skin, wearing "
            "distinctive medium-thick black-rimmed acetate glasses, medium-length straight dark hair with light "
            "side-swept bangs, understated bare-faced beauty, gentle tired-after-work eyes and a soft sincere smile. "
            "She wears a faded striped cotton T-shirt under a relaxed charcoal summer blazer. Setting: by the wooden "
            "railing of the Hong Kong Star Ferry Pier at deep blue dusk, warm Victoria Harbour lights shimmering in "
            "the background."
        ),
    ],
    "kohei": [
        (
            "KOHEI, a Japanese man of about 30 living in Hong Kong: NOT very tall, modest slender-average build and "
            "narrow shoulders (ordinary approachable guy, not a tall fashion model), with distinctive small, narrow "
            "single-lid dark eyes that look warm and gentle, slightly tousled neat short black hair in the humidity, "
            "soft natural jawline with very faint stubble, quiet deadpan-kind expression with a shy closed-mouth smile. "
            "He wears a slightly rumpled pale-blue short-sleeve oxford button-down shirt with the top button undone, "
            "carrying a plain dark shoulder bag strap. Setting: inside the upper deck of an old wooden Hong Kong tram "
            "at night, blurred warm amber and emerald Hong Kong neon signs (押, 茶餐廳) outside the rain-streaked window."
        ),
        (
            "KOHEI, a Japanese man of about 30 living in Hong Kong: modest shorter stature and compact everyday build, "
            "distinctive small, narrow warm dark eyes with subtle crinkles at the corners, soft medium-short black hair "
            "parted casually over his forehead, understated friendly face, slightly tired after overtime with a gentle "
            "self-deprecating half-smile. He wears a crisp white cotton shirt with sleeves rolled to the elbows over a "
            "grey undershirt. Setting: seated in a retro Hong Kong cha chaan teng booth at night, warm vintage light "
            "and pale green tiles softly blurred behind him."
        ),
        (
            "KOHEI, a Japanese man of about 30 living in Hong Kong: not tall, relaxed modest build, distinctive small "
            "narrow Japanese single-lid eyes with an observant, slightly wistful gaze, neat short black hair, clean-"
            "shaven natural skin, quiet unassuming charm. He wears an untucked muted sage-green linen overshirt over a "
            "plain white T-shirt. Setting: riding the Central–Mid-Levels Escalator in Hong Kong at night under warm "
            "overhead light, softly glowing Traditional Chinese neon signs (酒吧, 大押) blurred behind the glass panels."
        ),
        (
            "KOHEI, a Japanese man of about 30 living in Hong Kong: shorter modest frame, approachable ordinary guy, "
            "distinctive small narrow dark eyes that crinkle warmly when he smiles, short slightly wavy black hair, "
            "faint shadow of stubble, honest gentle face. He wears a light grey short-sleeve cotton camp-collar shirt "
            "with a plain canvas tote over one shoulder. Setting: leaning near the wooden railing of the Hong Kong "
            "Star Ferry Pier at deep blue dusk, Victoria Harbour lights glowing softly across the water behind him."
        ),
    ],
}

LOC_LOOK = (
    "Photorealistic live-action 35mm film still from a warm, nostalgic Hong Kong / Japanese indie drama, vertical 9:16 "
    "framing. Shot on Kodak Portra 400 with a 35mm prime lens, soft organic grain, gentle halation around neon and "
    "practical lamps, warm Wong Kar-wai night colour palette — amber sodium light, humid emerald green and warm red "
    "neon reflections on wet surfaces, deep soft shadows. Authentic readable Traditional Chinese Hong Kong neon signs "
    "in the midground/background. Completely EMPTY of people (no actors, no passers-by) — pure atmospheric location "
    "scouting frame with a locked-off eye-level symmetrical camera composition. No subtitles, no watermark."
)

LOCATIONS = {
    "loc_01_tram": (
        "Interior of the upper deck of an old green-and-cream wooden Hong Kong double-decker tram (Ding Ding) at night: "
        "warm varnished wooden bench seats and dark-green metal frames, warm overhead vintage ceiling bulbs, rain-"
        "streaked side windows looking out onto a humid Hong Kong Island street (Wan Chai / Causeway Bay) glowing with "
        "authentic readable Traditional Chinese neon signs (押, 酒家, 茶餐廳, 香港) in warm red, emerald green, and amber "
        "reflected in the wet window glass. Eye-level frontal view facing a two-person wooden bench seat."
    ),
    "loc_02_chachaanteng": (
        "Interior of a classic retro Hong Kong cha chaan teng (冰室 / 茶餐廳) corner booth at night: pale mint-green "
        "square wall tiles, dark green vinyl booth seating, a worn cream Formica table in the foreground with two tall "
        "clear glasses of Hong Kong iced lemon tea packed with yellow lemon slices and long metal spoons, warm overhead "
        "fluorescent glow, vintage Traditional Chinese menu plaques on the wall (冰室, 凍檸茶, 奶茶), and glowing neon "
        "reflections through the front glass window. Eye-level straight-on frontal view of the empty booth."
    ),
    "loc_03_escalator": (
        "On the Central–Mid-Levels Escalator in Hong Kong at night looking straight along the ascending stainless-steel "
        "escalator steps and black rubber handrails under the curved overhead canopy with warm fluorescent tube lights; "
        "through the open sides and glass panels, a steep atmospheric SoHo street glows in the humid night mist with "
        "authentic readable Traditional Chinese Hong Kong neon signs (酒吧, 茶餐廳, 大押) in amber, emerald, and red, "
        "wet tropical foliage and glistening asphalt below. Symmetrical eye-level framing."
    ),
    "loc_04_ferry_pier": (
        "The open-air wooden deck railing of the Hong Kong Star Ferry Pier at deep blue twilight (blue hour): worn "
        "painted dark-green metal posts and weathered wooden handrail running horizontally across the middle ground, "
        "calm dark Victoria Harbour water shimmering with warm golden, emerald, and magenta reflections, the iconic "
        "Hong Kong skyline softly glowing across the water, and the warm-lit silhouette of a classic green-and-white "
        "Star Ferry gliding in the distance. Eye-level straight-on frontal view of the empty railing."
    ),
}


def make_sheet(paths, labels, dest, cols=2):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("PIL not installed, skipping contact sheet", dest.name)
        return
    imgs = [Image.open(p).convert("RGB") for p in paths if p.exists()]
    if not imgs:
        return
    w, h = imgs[0].size
    # Resize each tile to max 600px wide for fast viewing
    tw = 600
    th = int(h * (tw / w))
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    for idx, (im, lbl) in enumerate(zip(imgs, labels)):
        im_r = im.resize((tw, th), Image.Resampling.LANCZOS)
        x = (idx % cols) * tw
        y = (idx // cols) * th
        sheet.paste(im_r, (x, y))
        draw.rectangle([x + 12, y + 12, x + 220, y + 48], fill=(0, 0, 0))
        draw.text((x + 22, y + 22), lbl, fill=(255, 255, 255))
    sheet.save(dest, quality=90)
    print(f"  ✓ sheet {dest.relative_to(ROOT)}")


def main():
    from env import gcp_project
    client = mr.genai.Client(
        vertexai=True,
        project=gcp_project(),
        location="global",
    )
    OUT.mkdir(parents=True, exist_ok=True)
    LOC_OUT.mkdir(parents=True, exist_ok=True)

    for name, variants in PEOPLE.items():
        paths, labels = [], []
        for n, who in enumerate(variants, 1):
            dest = OUT / f"{name}_{n}.png"
            paths.append(dest)
            labels.append(f"{name.upper()} #{n}")
            if dest.exists():
                print(f"{dest.relative_to(ROOT)}: exists, keeping")
                continue
            mr.gen(client, [f"{who}\n\n{CHAR_LOOK}"], "3:4", dest)
            time.sleep(2)
        make_sheet(paths, labels, OUT / f"{name}_cast.jpg", cols=2)

    loc_paths, loc_labels = [], []
    for slug, desc in LOCATIONS.items():
        dest = LOC_OUT / f"{slug}.png"
        loc_paths.append(dest)
        loc_labels.append(slug)
        if dest.exists():
            print(f"{dest.relative_to(ROOT)}: exists, keeping")
            continue
        mr.gen(client, [f"{desc}\n\n{LOC_LOOK}"], "9:16", dest)
        time.sleep(2)
    make_sheet(loc_paths, loc_labels, OUT / "locations_sheet.jpg", cols=2)
    print("S6_CONCEPTS_DONE")


if __name__ == "__main__":
    main()
