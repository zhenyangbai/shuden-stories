"""Reference set for the chosen characters, edited from their source photos (keeps the same person)."""
from env import gcp_project
import pathlib
import time

import make_refs as mr

ROOT = pathlib.Path(__file__).parent
F = ROOT / "portraits" / "final"
KEEP = ("This is the SAME person as in the attached photo: keep the exact face, facial features, age, skin, hair and hairstyle "
        "identical — it must clearly be the same individual. A candid 35mm film photograph on Kodak Portra 400, 50mm lens, soft "
        "film grain, warm natural light, natural skin texture, no retouching. A fictional adult. No text, no watermark.")
VIEWS = {
 "saki": ("Saki, wearing her beige trench coat over a navy knit sweater and the mustard knitted scarf",
          "on a quiet residential street at dusk, warm street lamps and lit windows softly blurred behind her"),
 "ren": ("Ren, wearing his dark wool overcoat over a charcoal knit sweater and the grey scarf, with his thin round gold-wire glasses",
         "on an old station platform at night under warm sodium lamps, softly blurred behind him"),
 "mio": ("Mio, with her long, glossy wavy chestnut-brown hair worn loose over one shoulder, bold red lipstick and a thin gold "
         "necklace, wearing her camel wool coat over a cream turtleneck",
         "on a city street at night outside a softly lit café window, warm lights blurred behind her"),
 "hana": ("Hana, a Japanese woman of about 26 with dark-brown hair in a messy half-up ponytail and a few freckles, wearing her "
          "olive-green quilted jacket over a white tee and her sky-blue knit scarf",
          "on an empty seaside station platform at dawn, pale blue sky and the sea softly blurred behind her"),
 "sota": ("Sota, a Japanese man of about 31 with shaggy dark-brown hair and light stubble, wearing his big dark charcoal "
          "parka with black over-ear headphones around his neck",
          "on an empty seaside station platform at dawn, pale blue sky and the sea softly blurred behind him"),
 "takumi": ("Takumi, a handsome young Japanese man with medium-length black hair tucked behind one ear, a refined face with a "
            "straight nose, a faint shadow of stubble and quiet thoughtful eyes, wearing his navy station-attendant greatcoat (no "
            "logos) and his chunky mustard-yellow knitted scarf",
            "on a tiny snowy terminus platform in rural Hokkaido, soft blue winter light, snow-covered pines softly blurred behind him"),
 "rin": ("Rin, a pretty young Japanese woman with dark hair in a messy half-up bun, loose strands and wispy see-through bangs, "
         "wearing fluffy cream faux-fur earmuffs, her oversized cream puffer jacket and her cherry-red knitted scarf, a vintage "
         "film camera (no visible brand) on a strap",
         "on a tiny snowy terminus platform in rural Hokkaido, a wooden station hut with a glowing stove window softly blurred behind her"),
 "mei": ("Mei, a pretty young Japanese woman with long wavy brown hair worn half-up with a lemon-yellow scrunchie and a few "
         "sun freckles, wearing her natural straw sun hat and a soft yellow-and-white gingham summer dress",
         "beside a small railway crossing in a Japanese seaside town in summer, the blue sea and a seawall softly blurred behind her"),
 "yuuto": ("Yuuto, a handsome young Japanese man with tousled curly black hair and a thin silver ear cuff, wearing his faded "
           "teal work shirt untucked with a white towel around his neck",
           "beside a small railway crossing in a Japanese seaside town in summer, a single track and green hills softly blurred behind him"),
 "aoi": ("Aoi, a Japanese woman of about 28 with warm sun-tanned skin, shoulder-length dark-brown hair loosely clipped half-up "
         "with a matte claw clip and loose wispy strands, wearing her distinctive thick black-rimmed rectangular acetate glasses, "
         "a cream sleeveless linen blouse and an unbuttoned olive cotton overshirt",
         "inside the upper deck of an old wooden Hong Kong tram at night, rain-streaked glass and warm amber and emerald Hong Kong neon softly blurred behind her"),
 "kohei": ("Kohei, a Japanese man of about 30 with modest shorter build (not very tall), distinctive small narrow warm dark eyes, "
           "neat slightly tousled short black hair and faint stubble, wearing his slightly rumpled pale-blue short-sleeve oxford "
           "button-down shirt (top button undone) and dark chinos with a dark shoulder bag",
           "inside the upper deck of an old wooden Hong Kong tram at night, rain-streaked glass and warm amber and emerald Hong Kong neon softly blurred behind him"),
}
SHOTS = {
 "front": ("Head-and-shoulders portrait, facing the camera directly, looking into the lens with a soft, natural, slightly "
           "warm expression.", "3:4"),
 "three_quarter": ("Head-and-shoulders portrait in three-quarter view, face turned about 45 degrees to the left, gaze off "
                   "camera, a gentle thoughtful expression.", "3:4"),
 "full": ("Full-length photo, standing naturally, whole body visible from head to shoes, relaxed posture.", "9:16"),
}


def main():
    client = mr.genai.Client(vertexai=True, project=gcp_project(),
                             location="global")
    for name, (who, where) in VIEWS.items():
        src = F / f"{name}_source.png"
        for shot, (framing, ratio) in SHOTS.items():
            dest = F / f"{name}_{shot}.png"
            if dest.exists():
                print(f"{dest.name}: exists, keeping"); continue
            mr.gen(client, [mr.png(src), f"{who}, {where}. {framing} {KEEP}"], ratio, dest)
            time.sleep(2)
    print("SHEET_DONE")


if __name__ == "__main__":
    main()
