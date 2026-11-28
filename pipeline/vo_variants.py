"""Try several inner-voice variants for one shot. Queue: refs vovar episodes/<ep>.json <shotN>
Writes output/<ep>/vo_variants/<k>.wav and preview_<k>.mp4 (full episode: nomusic + music + other VOs + this variant)."""
import json, pathlib, subprocess, sys
import engine, tts

ROOT = pathlib.Path(__file__).parent
VARIANTS = {
 'F1_kore': ('Kore', '[softly, playful, a private thought]'),
 'F2_leda': ('Leda', '[softly, playful, a private thought]'),
 'F3_zephyr': ('Zephyr', '[softly, playful, a private thought]'),
 'F4_callirrhoe': ('Callirrhoe', '[softly, playful, a private thought]'),
 'F5_laomedeia': ('Laomedeia', '[softly, playful, a private thought]'),
 'F6_despina': ('Despina', '[softly, playful, a private thought]'),
}


def main(ep_path, shot_n):
    ep = json.loads((ROOT / ep_path).read_text()); name = pathlib.Path(ep_path).stem; n = int(shot_n)
    d = ROOT / "output" / name; od = d / "vo_variants"; od.mkdir(exist_ok=True)
    v = ep["shots"][n - 1]["voiceover"]
    durs = [engine.duration(d / f"shot{i + 1:02d}.mp4") for i in range(len(ep["shots"]))]
    at = sum(durs[:n - 1]) + float(v.get("at", 0))
    if "music_volume" in ep: engine.MUSIC_VOLUME = float(ep["music_volume"])
    base = od / "base.mp4"
    engine.mix(d / f"{name}_nomusic.mp4", d / f"{name}_music.mp3", base)
    others = [(i, s["voiceover"]) for i, s in enumerate(ep["shots"]) if s.get("voiceover") and i != n - 1]
    for k, (voice, style) in VARIANTS.items():
        w = tts.synth(f"{style} {v['text']}", voice, None, od / f"{k}.wav")
        ins, fc, lab = [], [], []
        items = [(d / "voiceovers" / f"vo_shot{i + 1:02d}_{o.get('voice', 'Leda')}.wav", sum(durs[:i]) + float(o.get('at', 0)), float(o.get('gain', 1))) for i, o in others]
        items.append((w, at, float(v.get("gain", 1.6))))
        for j, (f, t, g) in enumerate(items, 1):
            ins += ["-i", str(f)]; fc.append(f"[{j}:a]aresample=48000,volume={g},adelay={int(t*1000)}|{int(t*1000)}[v{j}]"); lab.append(f"[v{j}]")
        fc.append(f"[0:a]{''.join(lab)}amix=inputs={len(lab)+1}:duration=first:normalize=0[a]")
        out = od / f"preview_{k}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(base), *ins, "-filter_complex", ";".join(fc),
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", str(out)], check=True)
        print("VOVAR", k, engine.duration(w))
    print("VOVAR_DONE")
