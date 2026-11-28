"""Try several music styles for one episode without touching its locked music.
Queue: refs musicopts episodes/<ep>.json  -> output/<ep>/music_options/opt_<k>.mp3 + preview_<k>.mp4 (music + voice-overs, no captions)"""
from env import gcp_project
import json, pathlib, subprocess, shutil, os
from google import genai
import engine_cast, engine, tts

ROOT = pathlib.Path(__file__).parent
OPTIONS = {
 "B_lofi": "Warm lo-fi chillhop: soft Rhodes electric piano chords, gentle vinyl crackle, brushed lazy drums, round mellow bass, "
           "around 75 BPM, cosy early-morning commute feeling, relaxed and a little playful.",
 "C_musicbox": "Light, curious and gently comic: celesta / music-box melody over soft pizzicato strings and a little glockenspiel, "
               "around 90 BPM, a tiptoeing 'small secret discovery' feeling, warm and sweet, never silly.",
 "D_cinematic": "Cinematic ambient: sparse solo felt piano with long reverb over a soft warm synth pad and faint strings swelling "
                "slowly like sunrise, around 60 BPM, tender and wistful like a Japanese indie film.",
 "E_citypop": "Soft, nostalgic Japanese 1980s city-pop instrumental at low energy, like late-night radio: mellow electric piano, "
              "smooth fretless bass, light clean guitar chords, gentle drum machine, around 85 BPM, warm and dreamy.",
}


def main(ep_path):
    ep = json.loads((ROOT / ep_path).read_text()); name = pathlib.Path(ep_path).stem
    d = ROOT / "output" / name; od = d / "music_options"; od.mkdir(exist_ok=True)
    if "music_volume" in ep: engine.MUSIC_VOLUME = float(ep["music_volume"])
    engine_cast._patch_engine(ep)
    client = genai.Client(vertexai=True, project=gcp_project(), location=engine.LOCATION)
    raw = d / f"{name}_nomusic.mp4"; secs = engine.duration(raw)
    durs = [engine.duration(d / f"shot{i + 1:02d}.mp4") for i in range(len(ep["shots"]))]
    for k, style in ep.get("music_options", OPTIONS).items():
        mp3 = od / f"opt_{k}.mp3"
        if not mp3.exists():
            e2 = dict(ep); e2["music"] = style
            try:
                engine.generate_music(client, e2, secs, mp3)
            except SystemExit as e:
                print("music failed", k, e); continue
        mixed = od / f"tmp_{k}.mp4"; prev = od / f"preview_{k}.mp4"
        engine.mix(raw, mp3, mixed)
        if tts.mix_voiceovers(ep, mixed, prev, durs, d / "voiceovers"): mixed.unlink()
        else: mixed.replace(prev)
        print("PREVIEW", prev.name)
    print("MUSICOPTS_DONE")
