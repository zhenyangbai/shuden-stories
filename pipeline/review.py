"""Gemini video review for The Last Train episodes: watches AND listens, writes output/<ep>/gemini_review.{json,md}."""
from env import gcp_project
import json
import os
import pathlib
import re

from google import genai
from google.genai import types

ROOT = pathlib.Path(__file__).parent
FALLBACK = ["gemini-3.8-pro", "gemini-3.8-pro-preview", "gemini-3.8-flash", "gemini-3.8-flash-preview"]


def _ver(name):
    m = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0


def pick_models(client):
    try:
        names = [m.name.split("/")[-1] for m in client.models.list()]
    except Exception as e:  # noqa: BLE001
        print("Could not list models:", str(e)[:150]); names = []
    cands = [n for n in names if n.startswith("gemini-") and ("pro" in n or "flash" in n)
             and not any(x in n for x in ("image", "tts", "live", "audio", "lite", "embedding", "omni"))]
    cands.sort(key=lambda n: (_ver(n), "pro" in n, "preview" not in n), reverse=True)
    print("Review candidates:", cands[:6] or "(none listed)")
    return list(dict.fromkeys(cands[:4] + FALLBACK))


def review(ep_path):
    ep = json.loads(pathlib.Path(ep_path).read_text())
    name = pathlib.Path(ep_path).stem
    out_dir = ROOT / "output" / name
    video = out_dir / f"{name}_captioned.mp4"
    script = {"title": ep["title"], "characters": ep["character"], "location_and_style": ep["style"],
              "shots": [{"shot": i + 1, "starts_at_s": i * 8, "action": s["prompt"], "speaker": s.get("speaker"),
                         "spoken_japanese": s.get("line"), "english_caption": s.get("caption"),
                         "sound": s.get("audio")} for i, s in enumerate(ep["shots"])]}
    prompt = (
        "You are a meticulous film QA reviewer and script supervisor for a vertical 9:16 Japanese live-action-style "
        "TV drama short (about 30 s). The video was AI-generated from the script below as 4 shots of about 8 s each, "
        "joined at about 0:08, 0:16 and 0:24; English captions are burned in. WATCH every frame and LISTEN to all audio.\n\n"
        "SCRIPT:\n" + json.dumps(script, ensure_ascii=False, indent=1) + "\n\n"
        "List EVERY issue you can find, however small, with a precise timestamp. Check:\n"
        "1. PHYSICS/ANATOMY: people walking through objects, floating or sitting on nothing, sliding feet, objects "
        "appearing/vanishing/duplicating, wrong number of hands/fingers, hands merging with objects, warped faces.\n"
        "2. CONTINUITY: sudden jumps or snap-backs (especially at the shot joins), people teleporting, positions, "
        "outfits, bags, glasses, props changing between moments; lighting or set changing.\n"
        "3. CAMERA: unwanted moves, cuts or reframing (the script wants a fixed camera; only a slow push-in near the end).\n"
        "4. ACTING & STORY: does each action in the script actually happen, clearly, at the right time? Wrong or "
        "unnatural movements, awkward staring, missing beats, confusing staging, emotion not matching the moment.\n"
        "5. DIALOGUE AUDIO: is each Japanese line spoken correctly (write down exactly what you hear), by the right "
        "character, with natural pronunciation and the right voice (Saki: soft female; Ren: low calm male)? Do lips move "
        "for spoken lines and stay closed for INNER VOICE lines? Lip sync? Extra or missing speech, wrong language, "
        "voices changing between shots?\n"
        "6. SOUND: missing or wrong sound effects, music problems, glitches, abrupt audio cuts, level jumps at joins.\n"
        "7. CAPTIONS: caption timing vs speech, captions that don't match what is said or shown.\n"
        "8. IMAGE: readable or garbled text/signs, artefacts, flicker, blur, compression issues.\n\n"
        "Then judge which issues are worth fixing. Reply ONLY with JSON: {\"overall\": \"one-paragraph verdict\", "
        "\"score_out_of_10\": n, \"heard_dialogue\": [{\"time\": \"m:ss\", \"speaker\": \"...\", \"heard\": \"...\", "
        "\"matches_script\": true|false}], \"issues\": [{\"time\": \"m:ss-m:ss\", \"shot\": 1-4, \"category\": \"...\", "
        "\"severity\": \"high|medium|low\", \"issue\": \"...\", \"suggested_fix\": \"...\"}]}")
    client = genai.Client(vertexai=True, project=gcp_project(),
                          location="global")
    part = types.Part.from_bytes(data=video.read_bytes(), mime_type="video/mp4")
    last = None
    for model in pick_models(client):
        try:
            r = client.models.generate_content(
                model=model, contents=[part, prompt],
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2))
            data = json.loads(r.text)
            (out_dir / "gemini_review.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
            (out_dir / "gemini_review_model.txt").write_text(model)
            print(f"REVIEW_MODEL {model}")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return
        except Exception as e:  # noqa: BLE001
            last = e; print(f"model {model} failed: {str(e)[:200]}")
    raise SystemExit(f"No review model worked: {last}")
