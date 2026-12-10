#!/usr/bin/env python3
"""Live-action J-drama tests (The Last Train) — runs through engine_cast.py / engine.py (unmodified copies).

    python3 drama.py episodes/lasttrain_ep01_spring.json [--only N | --from N | --music | --captions]

Differences from engine_cast.py: characters speak Japanese ("line"), English is burned in from "caption";
an inner-voice line is a voice-over with closed lips; the camera is static except an explicit
slow push-in; photoreal live action. Music comes from "music" + "film" as in engine_cast.py.
"""
import json
import sys

import engine_cast
import engine

JP_VOICE_RULE = ("Characters speak their quoted lines aloud in soft, natural, quiet Japanese, "
                 "exactly as written, word for word, with no added words or sentence-ending suffixes, and say nothing else. When a line is marked as an INNER VOICE, it is heard only "
                 "as a clearly audible, close voice-over (as loud as normal dialogue) while the character's lips stay closed. All characters are "
                 "fictional adults and must not resemble any real person. No burned-in subtitles, captions, title cards, UI overlays, or watermarks.")
SILENT_VOICE_RULE = ("SILENT NON-SPEAKING SHOT: No character speaks, whispers, mouths words, or makes any vocal sound in this shot. "
                     "Every character's mouth and lips stay 100% firmly CLOSED and completely motionless from the first frame to the last frame — "
                     "zero lip movement, zero mouth opening. All characters are fictional adults and must not resemble any real person. "
                     "No burned-in subtitles, captions, title cards, UI overlays, or watermarks.")
SILENT_AUDIO_RULE = ("SOUND: quiet environmental ambience and foley ONLY. Absolutely NO human voices, NO speech, "
                     "NO whispering, NO mumbling, NO sighing, NO music, no soundtrack, no instruments.")
DRAMA_SHOT_RULE = ("One unbroken take of about 8 seconds, filmed like a quiet Japanese live-action TV "
                   "drama. The camera is STATIC on a fixed position and never pans, orbits or "
                   "reframes — the only allowed move is a very slow push-in, and only if THIS SHOT "
                   "explicitly asks for it. Never cuts: no scene cuts, no insert shots, no jump cuts, "
                   "no change of angle. If the shot uses time ranges like [0-3s], they are beats of "
                   "action within this single take.")


def _cues_with_parts(ep, out_dir, _orig=engine_cast._cues):
    """Like engine_cast._cues, but a shot with "caption_parts": [[start, end, text], ...] gets several timed captions."""
    cues = _orig(ep, out_dir)
    if not any(sh.get("caption_parts") for sh in ep["shots"]):
        return cues
    starts, t = [], 0.0
    for i in range(len(ep["shots"])):
        starts.append(t)
        clip = out_dir / f"shot{i + 1:02d}.mp4"
        t += engine.duration(clip) if clip.exists() else 0
    out = []
    for c in cues:
        idx = next((i for i, st in enumerate(starts) if abs(c[0] - (st + 0.3)) < 0.05), None)
        parts = ep["shots"][idx].get("caption_parts") if idx is not None else None
        if parts and c[3] == "Line":
            out += [(starts[idx] + a, min(starts[idx] + b, c[1]), txt, "Line") for a, b, txt in parts if starts[idx] + a < c[1]]
        else:
            out.append(c)
    return out


engine_cast._cues = _cues_with_parts

if __name__ == "__main__":
    src, argv = engine_cast._args()
    ep = json.loads(src.read_text())
    if "--shots" in argv:   # render only the first N shots (e.g. to test shot 1 on its own)
        k = argv.index("--shots"); n = int(argv[k + 1]); del argv[k:k + 2]
        ep["shots"] = ep["shots"][:n]
    name = src.stem
    if "--make-refs" in argv:
        import make_refs
        make_refs.main()
        sys.exit()
    if "--review" in argv:
        import review
        review.review(src)
        sys.exit()
    if "--captions" in argv:
        engine_cast.burn_captions(ep, name)
        sys.exit()
    engine_cast._patch_engine(ep)
    if "music_volume" in ep:
        engine.MUSIC_VOLUME = float(ep["music_volume"])
    if ep.get("music_premixed"):   # music file already levelled and faded (e.g. recovered from a mix)
        engine.MUSIC_VOLUME, engine.MUSIC_FADES = 1.0, False
    if ep.get("video_model"):
        engine.VIDEO_MODEL = ep["video_model"]
    print(f"Video model: {engine.VIDEO_MODEL}")
    sw = ep.get("refs_switch")
    base_gen, base_refs = engine.generate_shot, engine.REFS
    sws = sorted(sw if isinstance(sw, list) else ([sw] if sw else []), key=lambda x: int(x["shot"]))

    def generate_shot(client, refs, ep_, i, *a, **kw):
        import re
        use = [x for x in sws if i + 1 >= int(x["shot"])]
        if use:
            engine.REFS = engine.ROOT / use[-1]["refs"]
            refs = engine.load_refs()
            engine.REFS = base_refs
        has_line = bool(ep_["shots"][i].get("line"))
        raw_char = ep.get("character", "")
        if not has_line:
            raw_char = re.sub(r"Voice:[^.]*\.", "", raw_char)
        engine.CHARACTER = (raw_char + " " + (JP_VOICE_RULE if has_line else SILENT_VOICE_RULE)).strip()
        engine.AUDIO_RULE = engine_cast.VOICE_AUDIO_RULE if has_line else SILENT_AUDIO_RULE
        sh_spec = ep_["shots"][i]
        if len(a) >= 3:
            prev_f = a[2]
            next_f = a[3] if len(a) >= 4 else None
            if prev_f is None and sh_spec.get("first_frame"):
                p = engine.ROOT / sh_spec["first_frame"]
                if p.exists():
                    prev_f = p
                    print(f"  shot {i + 1} starts on {sh_spec['first_frame']}")
            elif i == 0 and ep_.get("first_frame") and prev_f is None:
                # shot 1 starts on a given image (normally the scene reference), so its framing matches the later shots
                prev_f = engine.ROOT / ep_["first_frame"]
                print(f"  shot 1 starts on {ep_['first_frame']}")
            if next_f is None and sh_spec.get("last_frame"):
                p = engine.ROOT / sh_spec["last_frame"]
                if p.exists():
                    next_f = p
                    print(f"  shot {i + 1} ends on {sh_spec['last_frame']}")
            a = (a[0], a[1], prev_f, next_f) + tuple(a[4:])
        model_before = engine.VIDEO_MODEL
        if ep_["shots"][i].get("video_model"):   # per-shot override, e.g. 1.1 holds a locked start frame more exactly
            engine.VIDEO_MODEL = ep_["shots"][i]["video_model"]
            print(f"  shot {i + 1} model: {engine.VIDEO_MODEL}")
        try:
            return base_gen(client, refs, ep_, i, *a, **kw)
        finally:
            engine.VIDEO_MODEL = model_before

    engine.generate_shot = generate_shot
    engine.CHARACTER = (ep.get("character", "") + " " + JP_VOICE_RULE).strip()
    engine.SHOT_RULE = DRAMA_SHOT_RULE
    engine.AUDIO_RULE = engine_cast.VOICE_AUDIO_RULE
    sys.argv = [sys.argv[0]] + [str(engine_cast._build_episode(ep, src)) if a.endswith(src.name) else a
                                for a in argv]
    takes = 0
    if "--takes" in sys.argv:   # several takes of shot 1, saved as output/<ep>/takes/shot01_take<N>.mp4
        k = sys.argv.index("--takes"); takes = int(sys.argv[k + 1]); del sys.argv[k:k + 2]
    if takes:
        import shutil
        out_dir = engine.ROOT / "output" / name
        tdir = out_dir / "takes"; tdir.mkdir(parents=True, exist_ok=True)
        only_shot = None
        if "--only" in sys.argv:
            only_shot = int(sys.argv[sys.argv.index("--only") + 1])
        sn = f"shot{(only_shot or len(ep['shots'])):02d}"   # takes of --only K or the LAST shot in the episode
        start = len(list(tdir.glob(f"{sn}_take*.mp4")))
        for t in range(1, takes + 1):
            shot = out_dir / f"{sn}.mp4"
            if shot.exists():
                shot.replace(out_dir / f"{sn}_before_takes.mp4")
            try:
                engine.main()
            except SystemExit:
                if not shot.exists():
                    raise
            shutil.copy(shot, tdir / f"{sn}_take{start + t}.mp4")
            print(f"TAKE_SAVED {sn}_take{start + t}.mp4")
        import tts   # make the voice-over files too, so previews can include them
        for i, sh in enumerate(ep["shots"]):
            if only_shot and i + 1 != only_shot:
                continue
            v = sh.get("voiceover")
            if v:
                st = v.get("style", "")
                tts.synth(
                    f"{st} {v['text']}" if st.startswith("[") else v["text"],
                    v.get("voice", "Leda"),
                    None if st.startswith("[") else (st or None),
                    out_dir / "voiceovers" / f"vo_shot{i + 1:02d}_{v.get('voice', 'Leda')}.wav",
                    prefer_omni=str(v.get("engine") or "omni").lower() != "tts",
                    character_desc=str(ep.get("character") or ""),
                    caption=str(sh.get("caption") or ""),
                )
        sys.exit()
    engine.main()
    if any(sh.get("voiceover") for sh in ep["shots"]):   # inner thoughts mixed in afterwards (no mouth movement)
        import tts
        out_dir = engine.ROOT / "output" / name
        final = out_dir / f"{name}_final.mp4"
        durs = [engine.duration(out_dir / f"shot{i + 1:02d}.mp4") for i in range(len(ep["shots"]))]
        tmp = out_dir / f"{name}_final_vo.mp4"
        if tts.mix_voiceovers(ep, final, tmp, durs, out_dir / "voiceovers"):
            tmp.replace(final); print("VOICEOVERS_MIXED")
    engine_cast.burn_captions(ep, name)
