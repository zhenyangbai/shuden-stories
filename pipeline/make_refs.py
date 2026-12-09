#!/usr/bin/env python3
"""Nano Banana 3: Mio's portrait + one opening-frame reference per Last Train S1 episode.

Writes portraits/mio_portrait_1.png and refs_s1eNN/opening.png (plus refs_s1e10b/opening.png).
Existing files are kept — delete one to regenerate it.  Optional args: episode numbers, e.g. 3 7
"""
from env import gcp_project
import json
import os
import pathlib
import re
import sys
import time

from google import genai
from google.genai import types

ROOT = pathlib.Path(__file__).parent
MODEL = os.environ.get("SHUDEN_IMAGE_MODEL", "gemini-nano-banana-3")
FACES = {"Saki": ROOT / "portraits/final/saki_front.png", "Ren": ROOT / "portraits/final/ren_front.png",
         "Mio": ROOT / "portraits/final/mio_front.png",
         "Hana": ROOT / "portraits/final/hana_front.png", "Sota": ROOT / "portraits/final/sota_front.png",
         "Natsuki": ROOT / "portraits/final/natsuki_front.png", "Haru": ROOT / "portraits/final/haru_front.png",
         "Aoi": ROOT / "portraits/final/aoi_front.png", "Kohei": ROOT / "portraits/final/kohei_front.png"}
for _pf in (ROOT / "portraits/final").glob("*_front.png"):
    FACES.setdefault(_pf.name[: -len("_front.png")].capitalize(), _pf)
MIO = ("A photorealistic head-and-shoulders portrait of MIO, a fictional Japanese woman of about 30: long wavy "
       "chestnut-brown hair, bold red lipstick, a thin gold necklace, confident and elegant, neutral calm "
       "expression looking straight at the camera. She wears a plain white crew-neck T-shirt. Shot on a cinema "
       "camera with an 85mm lens, soft even studio light, plain light-grey seamless background, natural skin "
       "texture. No text, no watermark.")


def png(path):
    return types.Part.from_bytes(data=path.read_bytes(), mime_type="image/png")


def gen(client, parts, ratio, dest):
    for attempt in range(4):
        try:
            r = client.models.generate_content(
                model=MODEL, contents=parts,
                config=types.GenerateContentConfig(response_modalities=["IMAGE"],
                                                   image_config=types.ImageConfig(aspect_ratio=ratio, **({'image_size': '2K'} if '_2k' in dest.name else {}))))
            data = next(p.inline_data.data for p in r.candidates[0].content.parts if p.inline_data)
            if dest.suffix.lower() == ".png" and not data.startswith(b"\x89PNG"):
                import io
                from PIL import Image

                buf = io.BytesIO()
                Image.open(io.BytesIO(data)).convert("RGB").save(buf, format="PNG")
                data = buf.getvalue()
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(data)
            print(f"  ✓ {dest.relative_to(ROOT)}")
            return
        except Exception as e:  # noqa: BLE001
            print(f"  ✗ {dest.name} attempt {attempt + 1}: {str(e)[:200]}")
            time.sleep(60 if "429" in str(e) else 5)
    raise SystemExit(f"Could not make {dest}")


def _match_episode_cast(ep, text: str | None = None):
    """Return [(name, path)] for cast portraits matched strictly on whole-word boundaries."""
    ep_cast_text = (str(ep.get("character", "")) + " " + str(ep.get("cast", ""))).strip()
    target_text = text if text is not None else ep_cast_text
    matched = []
    for n, p in FACES.items():
        if not p.exists():
            continue
        # Must appear as a standalone word in target_text, AND if episode defines character/cast, must also belong to this episode's cast
        if not re.search(rf"\b{re.escape(n)}\b", target_text, re.IGNORECASE):
            continue
        if ep_cast_text and not re.search(rf"\b{re.escape(n)}\b", ep_cast_text, re.IGNORECASE):
            continue
        matched.append((n, p))
    return matched


def frame(client, ep, scene, dest, extra_imgs=()):
    if dest.exists():
        print(f"{dest.relative_to(ROOT)}: exists, keeping"); return
    people = [n for n, _ in _match_episode_cast(ep, scene)]
    parts = [png(FACES[n]) for n in people] + [png(p) for p in extra_imgs]
    labels = ", ".join(f"image {i + 1} = {n}" for i, n in enumerate(people))
    loc = (f" Images {len(people) + 1}–{len(parts)} are earlier stills from this same location: match the location, "
           "camera position and lighting exactly, but NOT the people's positions or poses — place the people exactly as "
           "described in THIS FRAME below." if extra_imgs else "")
    no_text = "No subtitles or watermarks anywhere." if "Traditional Chinese" in ep["style"] else "No text, subtitles or watermarks anywhere."
    prompt = (f"Create one single film still (not a collage) from a Japanese live-action TV drama, vertical 9:16. "
              f"The attached portraits show the actors' faces ({labels}): every person in the still must look exactly "
              f"like their portrait — same face, hair and age — but IGNORE the white T-shirts and dress them as "
              f"described below. If a character wears glasses in their portrait, they wear the same glasses here.{loc}\n\nLOOK AND LOCATION: {ep['style']}\n\nCHARACTERS AND OUTFITS: {ep['character']}\n\n"
              f"THIS FRAME: {scene} Only these people are in the frame. Full figures where described, naturally "
              f"lit, no motion blur. {no_text}")
    gen(client, parts + [prompt], "9:16", dest)


def edit_from(client, src, dest, instruction):
    """Make a reference by editing another one, so camera, set and people stay identical."""
    if dest.exists():
        print(f"{dest.relative_to(ROOT)}: exists, keeping"); return
    prompt = ("Edit this film still. Keep EVERYTHING identical — the exact camera position and framing, the bench, the "
              "station, the lighting, Ren and his pose, both people's faces, hair and clothes — and change only this: "
              + instruction + " Photorealistic, same look. No text.")
    gen(client, [png(src), prompt], "9:16", dest)


def main():
    if "vovar" in sys.argv:
        import vo_variants
        k = sys.argv.index("vovar"); vo_variants.main(*sys.argv[k + 1:k + 3]); print("REFS_DONE"); return
    if "revoice" in sys.argv:
        import revoice
        k = sys.argv.index("revoice"); revoice.main(*sys.argv[k + 1:k + 5]); print("REFS_DONE"); return
    if "musicopts" in sys.argv:
        import music_options
        music_options.main(sys.argv[sys.argv.index("musicopts") + 1]); print("REFS_DONE"); return
    if "extend" in sys.argv:   # refs extend <ep.json> <shotN> <src.mp4> <dest.mp4> [seconds]
        import extend
        try:
            extend.main(sys.argv[sys.argv.index("extend") + 1:])
        except Exception as e:
            print("EXTEND_FAIL", repr(e)[:800])
        print("REFS_DONE"); return
    if "keyframes" in sys.argv:   # make_refs.py keyframes <ep.json> [--force] [--force-k0] [--only-kf 2,3,4]
        k = sys.argv.index("keyframes")
        ep_arg = pathlib.Path(sys.argv[k + 1])
        ep_path = ep_arg if ep_arg.is_absolute() else (ROOT / ep_arg)
        force = "--force" in sys.argv
        force_k0 = "--force-k0" in sys.argv
        only_kf: set[int] | None = None
        if "--only-kf" in sys.argv:
            ok_idx = sys.argv.index("--only-kf")
            if ok_idx + 1 < len(sys.argv):
                only_kf = {int(x.strip()) for x in sys.argv[ok_idx + 1].split(",") if x.strip().isdigit()}
        ep = json.loads(ep_path.read_text(encoding="utf-8"))
        kf_note = str(ep.get("_keyframe_note") or "").strip()
        kf_notes_map = ep.get("_kf_notes") if isinstance(ep.get("_kf_notes"), dict) else {}
        note_suffix = f"\n\nDIRECTOR NOTE (MUST FOLLOW): {kf_note}" if kf_note else ""
        refs_name = ep.get("refs") or f"refs_{ep_path.stem}"
        refs_dir = ROOT / refs_name
        refs_dir.mkdir(parents=True, exist_ok=True)
        client = genai.Client(vertexai=True, project=gcp_project(), location="global")

        # k0.png = opening frame (reuse existing opening.png if present unless --force-k0 or 0 in --only-kf)
        k0 = refs_dir / "k0.png"
        opening = refs_dir / "opening.png"
        regen_k0 = force_k0 or (only_kf is not None and 0 in only_kf)
        if regen_k0:
            k0.unlink(missing_ok=True)
            opening.unlink(missing_ok=True)
        if regen_k0 or (only_kf is None and not k0.exists()):
            if opening.exists() and not regen_k0:
                k0.write_bytes(opening.read_bytes())
                print(f"  ✓ {k0.relative_to(ROOT)} (copied from opening.png)")
            else:
                k0_frame_note = str(kf_notes_map.get("0") or "").strip()
                k0_extra = f"\n\nKEYFRAME k0 REPAIR NOTE: {k0_frame_note}" if k0_frame_note else ""
                scene_desc = (ep.get("ref_prompt") or ep["shots"][0]["prompt"]) + note_suffix + k0_extra
                frame(client, ep, scene_desc, k0)
                opening.write_bytes(k0.read_bytes())
                print(f"  ✓ {opening.relative_to(ROOT)} (synced from k0.png)")
        print(f"KEYFRAME_READY 0 {k0.relative_to(ROOT)}", flush=True)

        # Only attach external studio/cast portraits on k1..kN if a character enters mid-episode and was NOT already in k0 (ref_prompt).
        # Otherwise prev_kf (seeded from k0/opening.png) already contains the exact cast faces AND this episode's locked set & wardrobe,
        # preventing portrait backgrounds/outfits (e.g. Ep 1 tram portraits) from bleeding into later keyframes!
        k0_scene_text = str(ep.get("ref_prompt") or (ep["shots"][0]["prompt"] if ep.get("shots") else ""))
        k0_cast_names = {n for n, _ in _match_episode_cast(ep, k0_scene_text)}
        all_ep_cast = _match_episode_cast(ep)
        mid_entry_faces = [(n, p) for n, p in all_ep_cast if n not in k0_cast_names]
        no_text = "No subtitles or watermarks anywhere." if "Traditional Chinese" in ep.get("style", "") else "No text, subtitles or watermarks anywhere."

        style_lower = str(ep.get("style", "")).lower()
        shots = ep.get("shots") or []
        prev_kf = k0
        for idx, sh in enumerate(shots, start=1):
            dest_kf = refs_dir / f"k{idx}.png"
            should_gen = (idx in only_kf) if only_kf is not None else (force or not dest_kf.exists())
            if should_gen:
                dest_kf.unlink(missing_ok=True)
                frame_repair_note = str(kf_notes_map.get(str(idx)) or "").strip()
                frame_repair_suffix = f"\n\nKEYFRAME k{idx} REPAIR NOTE (CRITICAL): {frame_repair_note}" if frame_repair_note else ""
                shot_faces = [
                    (n, p) for n, p in mid_entry_faces
                    if re.search(rf"\b{re.escape(n)}\b", str(sh.get("prompt", "")), re.IGNORECASE)
                ]
                parts = [png(prev_kf)] + [png(p) for _, p in shot_faces]
                face_labels = ", ".join(f"image {j + 2} = {n}" for j, (n, _) in enumerate(shot_faces))
                face_note = (
                    f" Reference portraits ({face_labels}) show any newly entering actor's face ONLY (ignore the background and clothing in portrait images completely; keep Image 1's location and wardrobe)."
                    if face_labels else ""
                )
                shot_lower = str(sh.get("prompt", "")).lower()
                is_moving_vehicle = any(
                    kw in (style_lower + " " + shot_lower)
                    for kw in ("tram", "train car", "carriage", "bus", "ferry", "drifts", "glides", "moving")
                )
                if is_moving_vehicle:
                    env_rule = (
                        f"INTERIOR (LOCKED): Keep the EXACT same locked-off interior camera position, framing, vehicle seats, window frames, "
                        f"ceiling lamps, colour grade, film grain, faces, hair, and outfits as Image 1. "
                        f"EXTERIOR THROUGH WINDOWS (ADVANCING): The vehicle has moved ~8 seconds further along its route — "
                        f"COMPLETELY REPLACE the exterior street/scenery visible outside the windows with a NEW, DIFFERENT stretch of passing scenery "
                        f"(different softly blurred neon signs, shopfronts, street lights, and bokeh; do NOT repeat or keep the same exterior signs/buildings from Image 1). "
                    )
                else:
                    env_rule = (
                        "Edit this film still (Image 1). Keep EVERYTHING else in Image 1 IDENTICAL — the exact locked-off camera position, wide/medium two-shot framing (do NOT cut to a solo close-up unless the prompt explicitly removes someone), background set, lighting, colour grade, film grain, and both people's exact faces, hair, and episode outfits — and "
                    )
                shot_text = str(sh.get("prompt", ""))
                # Extract the final time-coded beat (e.g. "[4.5-8s] ...") so Nano Banana targets the 8s end state, not 0s!
                beats = re.findall(r"\[[^\]]*8s[^\]]*\][^\[]*", shot_text, re.IGNORECASE)
                end_beat = beats[-1].strip() if beats else shot_text
                prompt = (
                    f"Image 1 is the EXACT STARTING FRAME (0s) of Shot {idx} of a live-action vertical 9:16 TV drama.{face_note}\n\n"
                    f"Create the EXACT ENDING FRAME (8s) of Shot {idx}, immediately after all the actions described below finish. "
                    f"{env_rule}"
                    f"DO NOT return a near-duplicate copy of Image 1! You MUST visibly advance the characters from 0s to 8s: "
                    f"clearly update their head angles, gaze direction, facial expressions, posture, hand/prop positions, and any stepping/movement "
                    f"so Image 1 (0s) and this output (8s) are clearly distinct story beats.\n\n"
                    f"TARGET 8s END POSE (MUST MATCH THIS FINAL BEAT):\n{end_beat}\n\n"
                    f"FULL SHOT {idx} ACTION:\n{shot_text}{note_suffix}{frame_repair_suffix}\n\n"
                    f"All characters have natural, closed or relaxed mouths at the end of the shot. {no_text}"
                )
                gen(client, parts + [prompt], "9:16", dest_kf)
                # Guard against Nano Banana returning a near-identical copy of prev_kf: measure center-crop pixel diff
                try:
                    import subprocess as _sp
                    _diff_out = _sp.run(
                        [
                            "ffmpeg", "-v", "info", "-i", str(prev_kf), "-i", str(dest_kf),
                            "-filter_complex",
                            "[0:v]scale=180:320,crop=140:200:20:60,format=gray[a];"
                            "[1:v]scale=180:320,crop=140:200:20:60,format=gray[b];"
                            "[a][b]blend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                            "-f", "null", "-",
                        ],
                        capture_output=True, text=True, check=False,
                    ).stderr
                    _vals = [float(l.split("=")[-1]) for l in _diff_out.splitlines() if "lavfi.signalstats.YAVG" in l]
                    if _vals and _vals[-1] < 3.5:
                        print(f"  ↻ {dest_kf.name} was too similar to {prev_kf.name} (diff={_vals[-1]:.2f}); regenerating with stronger pose/expression delta…", flush=True)
                        dest_kf.unlink(missing_ok=True)
                        retry_prompt = (
                            prompt
                            + "\n\nCRITICAL RETRY: Your previous attempt looked almost identical to Image 1. "
                            "Make a CLEAR, UNMISTAKABLE change in the characters' head angles, eye gaze, facial expressions, and hand/body posture for the 8s ending beat while keeping the locked background and outfits identical."
                        )
                        gen(client, parts + [retry_prompt], "9:16", dest_kf)
                except Exception:
                    pass
            sh["first_frame"] = str(prev_kf.relative_to(ROOT))
            sh["last_frame"] = str(dest_kf.relative_to(ROOT))
            print(f"KEYFRAME_READY {idx} {dest_kf.relative_to(ROOT)}", flush=True)
            prev_kf = dest_kf

        ep.pop("_keyframe_note", None)
        ep.pop("_kf_notes", None)
        ep_path.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
        print("KEYFRAMES_DONE", flush=True)
        return
    if "fill" in sys.argv:   # refs fill <ep.json> <shotN> <first.jpg> <last.jpg|-> <prompt.txt> <dest.mp4>
        import fill
        fill.main(sys.argv[sys.argv.index("fill") + 1:]); print("REFS_DONE"); return
    if "genimg" in sys.argv:   # refs genimg <dest.png> <prompt.txt> <ratio> [ref.png ...]
        k = sys.argv.index("genimg"); dest, prm = ROOT / sys.argv[k + 1], ROOT / sys.argv[k + 2]; ratio = sys.argv[k + 3]
        imgs = [png(ROOT / a) for a in sys.argv[k + 4:]]
        client = genai.Client(vertexai=True, project=gcp_project(), location="global")
        if not dest.exists():
            gen(client, imgs + [prm.read_text().strip()], ratio, dest)
        print("REFS_DONE"); return
    if "editref2" in sys.argv:   # refs editref2 <src.png> <guide.png> <dest.png> <instruction.txt>
        k = sys.argv.index("editref2"); src, guide, dest, ins = (ROOT / a for a in sys.argv[k + 1:k + 5])
        client = genai.Client(vertexai=True, project=gcp_project(), location="global")
        if not dest.exists():
            gen(client, [png(src), png(guide), "Edit the FIRST image. The SECOND image is only a guide. Keep everything "
                 "in the first image identical (camera, framing, set, lighting, faces, poses, clothes) and change only this: "
                 + ins.read_text().strip() + " Photorealistic, same look. No text."], "9:16", dest)
        print("REFS_DONE"); return
    if "editref" in sys.argv:   # refs editref <src.png> <dest.png> <instruction.txt>
        k = sys.argv.index("editref"); src, dest, ins = (ROOT / a for a in sys.argv[k + 1:k + 4])
        ratio = sys.argv[k + 4] if len(sys.argv) > k + 4 else "9:16"   # optional aspect ratio, e.g. 3:4 for portraits
        client = genai.Client(vertexai=True, project=gcp_project(), location="global")
        if not dest.exists():
            gen(client, [png(src), "Edit this film still. Keep EVERYTHING else identical: exact camera position and framing, "
                 "the set, the lighting, both people, their faces, hair, poses and clothes. Change only this: " + ins.read_text().strip()
                 + " Photorealistic, same look. No text."], ratio, dest)
        print("REFS_DONE"); return
    if "vedit" in sys.argv:   # refs vedit <src.mp4> <dest.mp4> <instruction.txt> <ref.png...>
        import vedit
        try:
            vedit.main(sys.argv[sys.argv.index("vedit") + 1:])
        except Exception as e:
            print("VEDIT_FAIL", repr(e)[:600])
        print("REFS_DONE"); return
    if "hook" in sys.argv:
        import hook
        hook.main(sys.argv[sys.argv.index("hook") + 1]); print("REFS_DONE"); return
    if "s2e01train" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(), location="global")
        dest = ROOT / ("refs_s2e01c" if "v2" in sys.argv else "refs_s2e01b") / "opening.png"
        if not dest.exists():
            gen(client, [png(ROOT / "refs_s2e01" / "opening.png"),
                 "Edit this film still. Keep EVERYTHING identical: the exact camera position and framing, the bench, the lamp, "
                 "the canopy, the lighting, both people, their faces, hair, poses and clothes. Change only this: a short old "
                 "two-car local train (cream with an orange stripe) has pulled in and STOPPED on the near track directly behind the "
                 "bench, its wheels on the rails right behind the yellow tactile strip, its body close behind the people (there is NO second platform and NO empty track between the bench and the train), running across the whole width of the frame behind the two people, filling the background where the "
                 "railing and the sea were (the sea and islands are still visible above the train roof). Its windows glow with "
                 "warm interior light, the nearest door is open, and its warm light falls softly on the two people's backs and "
                 "shoulders. No readable text, numbers, signs or destination boards anywhere on the train. Photorealistic, same look."],
                "9:16", dest)
        print("REFS_DONE"); return
    if "s3cast" in sys.argv:
        import s3_candidates
        s3_candidates.main(); print("REFS_DONE"); return
    if "s2cast" in sys.argv:
        sys.path.insert(0, str(ROOT / 'archive')); import s2_candidates
        s2_candidates.main(); print("REFS_DONE"); return
    if "viewer" in sys.argv:
        import viewer_review
        viewer_review.main(sys.argv[sys.argv.index("viewer") + 1:]); print("REFS_DONE"); return
    if "mio" in sys.argv:
        sys.path.insert(0, str(ROOT / 'archive')); import mio_candidates
        mio_candidates.main(); print("REFS_DONE"); return
    if "chain10" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e10_platform_finale.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e10/opening.png")
        dest10b = ROOT / "refs_s1e10b/opening.png"
        if not dest10b.exists():
            prompt = (
                "Edit this film still (image 1). Image 2 is the close-up portrait of REN (the Japanese man of about 30 "
                "with slightly longer black hair tucked behind his ears, thin round gold-wire glasses, and a soft beard shadow). "
                "Keep EVERYTHING in image 1 identical — the exact camera position and close medium framing, the open train door "
                "immediately on the left, the background platform bench, vending machine, staircase and cherry tree in the right "
                "background, and Saki standing in the left-centre foreground in her beige trench coat — and add ONLY Ren standing "
                "in the right-centre foreground right beside Saki at the same foreground scale (filling 65–75% of the vertical screen "
                "height from mid-thigh/knees up), wearing a charcoal-grey wool overcoat, a grey wool scarf, and his thin round "
                "gold-wire glasses, looking warmly at Saki in three-quarter view with his mouth gently closed. Photorealistic, same look. No text."
            )
            gen(client, [png(ROOT / "refs_s1e10/opening.png"), png(FACES["Ren"]), prompt], "9:16", dest10b)
        print("REFS_DONE"); return
    if "chain9" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e09_footbridge.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e09/opening.png")
        s3_last = ROOT / "output/lasttrain_s1e09_footbridge/shot03_last.jpg"
        src9 = s3_last if s3_last.exists() else ROOT / "refs_s1e09/opening.png"
        edit_from(client, src9, ROOT / "refs_s1e09d/opening.png",
                  "Erase Saki (the short-haired woman in the beige trench coat and black shoulder bag on the left) completely "
                  "so Ren (the man in the charcoal wool overcoat and round gold-wire glasses on the right) now stands ALONE on "
                  "the right side of the pedestrian footbridge, looking quietly toward the empty left side of the bridge where "
                  "she walked away, with his mouth and lips gently closed in quiet sorrow. Fill in the empty concrete bridge deck, "
                  "left metal railing, chain-link fence, and blooming white plum tree naturally. Keep the exact camera position, "
                  "framing, lighting, and Ren identical.")
        print("REFS_DONE"); return
    if "chain8" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e08_shrine.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e08/opening.png")
        print("REFS_DONE"); return
    if "chain7" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e07_izakaya.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e07/opening.png")
        print("REFS_DONE"); return
    if "chain6" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e06_laundromat.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e06/opening.png")
        print("REFS_DONE"); return
    if "chain5" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e05_konbini.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e05/opening.png")
        edit_from(client, ROOT / "refs_s1e05/opening.png", ROOT / "refs_s1e05d/opening.png",
                  "Erase Mio (the long-haired woman in the camel coat on the right) so Saki (the short-haired woman in the "
                  "beige trench coat and burgundy scarf on the left) now stands ALONE in the convenience store aisle in the "
                  "exact same spot, holding the single small warm metal coffee can in both hands in front of her chest, her "
                  "mouth and lips gently closed as she looks down the aisle toward the glass front door in the background. "
                  "The open-front warmer shelf on the right is now empty where that last can was. Keep the camera framing, "
                  "Saki's face, chin-length brown bob and outfit, and the store aisle identical.")
        print("REFS_DONE"); return
    if "chain4" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        pour_src = pathlib.Path("/tmp/e04_saki_and_ren_pour.png")
        if pour_src.exists():
            edit_from(client, pour_src, ROOT / "refs_s1e04/opening.png",
                      "Erase the woman standing on the left customer side of the picture (including her tote bag and phone), "
                      "and nothing else. The image must otherwise stay pixel-identical: same framing, same crop, Ren behind "
                      "the wooden counter on the right in the exact same place and pose pouring steamed milk from the "
                      "stainless-steel pitcher into the white ceramic cup. Where the woman was on the left customer side, "
                      "show only the empty open customer floor, the bare wooden counter edge, the empty small wooden café "
                      "table and chair, and the big sunny floor-to-ceiling window behind. Ren is the ONLY person in the frame.")
        else:
            ep = json.loads((ROOT / "episodes/lasttrain_s1e04_cafe.json").read_text())
            frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e04/opening.png")
        dest4d = ROOT / "refs_s1e04d/opening.png"
        src4d_stunned = ROOT / "refs_s1e04d/opening_stunned.png.bak"
        if not dest4d.exists() and src4d_stunned.exists():
            edit_from(client, src4d_stunned, dest4d,
                      "Change ONLY the facial expression of Ren (the man in glasses and black apron behind the counter on the right): "
                      "instead of looking shocked or frowning, give him a calm, mature, gentle closed-lip smile, looking composed "
                      "and warm as he glances across the counter toward Saki and Mio. Keep Saki's mouth firmly closed and keep "
                      "everything else in the picture — Mio in the camel coat with red lipstick beside Saki, Saki in her grey blazer, "
                      "Ren's pose and glasses, the coffee cup, the counter, the lighting, and the exact framing — 100% pixel-identical.")
        elif not dest4d.exists():
            prompt = ("Edit this film still (image 1). Image 2 is the close-up portrait of MIO (the woman with long wavy "
                      "chestnut-brown hair, bold red lipstick, cream turtleneck and camel coat). Keep the exact camera "
                      "position, framing, café interior, the wooden counter separating the left customer side from Ren behind "
                      "the counter on the right, and lighting identical. Leave the background window table and chair completely "
                      "empty. Mio has walked up and now stands on the customer side of the counter right beside Saki, facing "
                      "Ren across the wooden counter, her face clearly matching her portrait in image 2. Both Ren (behind the "
                      "counter on the right, hands resting near the white ceramic cup on the counter) and Saki (on the customer "
                      "side beside Mio, with her mouth and lips firmly closed) are looking at Mio in quiet surprise. Photorealistic, same look. No text.")
            gen(client, [png(ROOT / "refs_s1e04b/opening.png"), png(FACES["Mio"]), prompt], "9:16", dest4d)
        print("REFS_DONE"); return
    if "chain3" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e03_fireworks.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e03/opening.png")
        edit_from(client, ROOT / "refs_s1e03/opening.png", ROOT / "refs_s1e03c/opening.png",
                  "Remove the black smartphone lying on the grass in front of Ren's knee so there is ONLY empty grass "
                  "on the ground. Instead, Ren now holds that single black smartphone in his right hand just above his "
                  "lap, its screen emitting a plain soft white glow onto his face and glasses as he looks down at it; "
                  "Saki turns her head slightly towards Ren, looking at the phone in his hand. No phone remains on the grass.")
        edit_from(client, ROOT / "refs_s1e03/opening.png", ROOT / "refs_s1e03d/opening.png",
                  "Erase Ren and the phone, and nothing else: Saki now sits ALONE on the grass in exactly the same place and "
                  "pose, looking towards the left where he went; where Ren was there is only empty grass. Keep the framing, "
                  "Saki, the river and the firework identical.")
        print("REFS_DONE"); return
    if "chain2" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        ep = json.loads((ROOT / "episodes/lasttrain_s1e02_ramen.json").read_text())
        frame(client, ep, ep["ref_prompt"], ROOT / "refs_s1e02c/opening.png")
        edit_from(client, ROOT / "refs_s1e02c/opening.png", ROOT / "refs_s1e02b/opening.png",
                  "There is NO bowl in front of Saki: the counter in front of her is bare wood (Ren keeps his steaming bowl). "
                  "Saki sits with her tote on her lap, hands resting on it.")
        edit_from(client, ROOT / "refs_s1e02b/opening.png", ROOT / "refs_s1e02/opening.png",
                  "Erase the woman sitting on the left side of the picture, and nothing else. The image must otherwise stay "
                  "pixel-identical: same framing, same crop, the man on the right in the exact same place and pose. Where she "
                  "was, show the empty round stool, the bare counter and the rainy window behind.")
        print("REFS_DONE"); return
    if "s3grid" in sys.argv:   # refs s3grid -> Season 3 LinkedIn 16:9 grid poster
        import runpy
        runpy.run_path(str(ROOT / "branding/s3/make_grid16x9.py")); print("REFS_DONE"); return
    if "brand" in sys.argv:
        import branding
        branding.main(); print("REFS_DONE"); return
    if "checktakes" in sys.argv:
        import tts
        tts.check_takes(sys.argv[sys.argv.index("checktakes") + 1:]); print("REFS_DONE"); return
    if "checkvoices" in sys.argv:
        import tts
        tts.check_samples(); print("REFS_DONE"); return
    if "voices" in sys.argv:
        import tts
        tts.samples(); print("REFS_DONE"); return
    if "sheet" in sys.argv:
        import charsheet
        charsheet.main(); print("REFS_DONE"); return
    if "chars" in sys.argv:
        import characters
        characters.main(); print("REFS_DONE"); return
    if "edit1can" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        edit_from(client, ROOT / "refs_s1e01b/opening.png", ROOT / "refs_s1e01c/opening.png",
                  "Saki now holds ONE small sealed can of hot tea (tab closed, no steam) in both hands, cupped against the "
                  "front of her coat just above the bag on her lap, and looks at it with a small soft smile. Ren's hands rest "
                  "on his knees and he holds nothing.")
        print("REFS_DONE"); return
    if "edit1ren" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        edit_from(client, ROOT / "refs_s1e01b/opening.png", ROOT / "refs_s1e01/opening.png",
                  "REMOVE Saki and her bag completely: Ren now sits ALONE on the RIGHT half of the bench, hands resting "
                  "on his knees, eyes lowered; the left half of the bench and the platform in front of it are empty. Fill "
                  "in the empty bench and background naturally.")
        print("REFS_DONE"); return
    if "edit1a" in sys.argv:
        client = genai.Client(vertexai=True, project=gcp_project(),
                              location="global")
        edit_from(client, ROOT / "refs_s1e01b/opening.png", ROOT / "refs_s1e01/opening.png",
                  "Saki is no longer sitting. She now STANDS on the platform IN FRONT of the bench (on the camera side, "
                  "nothing between her and the camera), just beyond the LEFT end of the bench, full figure visible, slightly "
                  "out of breath, her worn black tote bag slipping off her shoulder, looking back over her shoulder at the "
                  "empty tracks behind the bench. The left part of the bench seat is now empty.")
        print("REFS_DONE"); return
    want = {int(a) for a in sys.argv[1:] if a.isdigit()}
    client = genai.Client(vertexai=True, project=gcp_project(),
                          location="global")
    if not FACES["Mio"].exists():
        print("Mio's portrait…"); gen(client, [MIO], "3:4", FACES["Mio"])
    # `refs sN [M …]` → season N's episodes (default season 1), e.g. `refs s3 1 2`
    code = next((a for a in sys.argv[1:] if a[:1] == "s" and a[1:].isdigit()), "s1")
    pre = f"lasttrain_{code}e"
    for f in sorted((ROOT / "episodes").glob(pre + "*.json")):
        n = int(f.name[len(pre):len(pre) + 2])
        if want and n not in want:
            continue
        ep = json.loads(f.read_text())
        print(f"Ep {n}…")
        # finales mirror ep 1's place: pass ep 1's opening frame as an extra reference
        first = ROOT / f"refs_{code}e01/opening.png"
        extra = [first] if (n == 10 and first.exists()) else []
        frame(client, ep, ep["ref_prompt"], ROOT / ep["refs"] / "opening.png", extra)
        for sw in (ep.get("refs_switch") if isinstance(ep.get("refs_switch"), list) else [ep.get("refs_switch")] if ep.get("refs_switch") else []):
            if sw.get("ref_prompt"):
                frame(client, ep, sw["ref_prompt"], ROOT / sw["refs"] / "opening.png",
                      [ROOT / ep["refs"] / "opening.png"])
        time.sleep(3)
    print("REFS_DONE")


if __name__ == "__main__":
    main()
