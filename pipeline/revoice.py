"""Replace a shot's on-camera speech with the locked TTS voice (e.g. Sota's radio voice = Charon), timed to the lips.
Queue: refs revoice episodes/<ep>.json <shotN> <take.mp4>
- finds speech segments in the take's own audio (band-passed energy), one per text in shot["revoice"]["texts"]
- synthesises each text (cached in output/<ep>/voiceovers/rv_shotNN_k.wav), trims silence, time-stretches to the segment
- mutes the original speech segments (with short fades) and mixes the TTS in -> output/<ep>/shotNN.mp4 (-c:v copy)"""
import json, pathlib, subprocess, sys, tempfile, array, math
import tts

ROOT = pathlib.Path(__file__).parent


def envelope(wav, hop=0.02):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(wav), "-af", "highpass=f=250,lowpass=f=3500", "-ac", "1",
                          "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = array.array("h"); x.frombytes(raw); n = int(16000 * hop); db = []
    for i in range(0, len(x) - n, n):
        seg = x[i:i + n]; db.append(20 * math.log10(math.sqrt(sum(v * v for v in seg) / n) + 1))
    return db, hop


def segments(db, hop, k, gap=0.35, minlen=0.25):
    srt = sorted(db); thr = max(srt[int(len(srt) * 0.3)] + 12, max(db) - 28)
    on = [v > thr for v in db]; g = int(gap / hop); segs = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and (on[j] or any(on[j:j + g])): j += 1
            if (j - i) * hop >= minlen: segs.append([i * hop, j * hop])
            i = j
        else: i += 1
    while len(segs) > k:
        d = [segs[m + 1][0] - segs[m][1] for m in range(len(segs) - 1)]; m = d.index(min(d))
        segs[m] = [segs[m][0], segs[m + 1][1]]; del segs[m + 1]
    return segs, thr


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout)


def main(ep_path, shot_n, take, manual=None):
    ep = json.loads((ROOT / ep_path).read_text()); name = pathlib.Path(ep_path).stem; n = int(shot_n)
    rv = ep["shots"][n - 1]["revoice"]; texts = rv["texts"]
    d = ROOT / "output" / name; vo = d / "voiceovers"; vo.mkdir(exist_ok=True); take = ROOT / take
    db, hop = envelope(take); segs, thr = segments(db, hop, len(texts))
    if manual:   # "a-b,c-d" overrides detection
        segs = [[float(x) for x in p.split('-')] for p in manual.split(',')]
    print("speech segments in take:", [(round(a, 2), round(b, 2)) for a, b in segs], "thr", round(thr, 1))
    if len(segs) != len(texts): sys.exit(f"found {len(segs)} segments for {len(texts)} texts — check the take")
    tmp = pathlib.Path(tempfile.mkdtemp()); ins, fc, labels = [], [], []
    mute = "+".join(f"between(t,{a - 0.05:.2f},{b + 0.12:.2f})" for (a, b), t in zip(segs, texts) if t)  # None = keep original (other speaker)
    fc.append(f"[0:a]volume=enable='{mute}':volume=0[base]")
    k = 0
    for (a, b), text in zip(segs, texts):
        if not text:
            continue
        k += 1
        st = rv.get("style", "")
        raw = tts.synth(f"{st} {text}" if st.startswith("[") else text, rv.get("voice", "Charon"), None,
                        vo / f"rv_shot{n:02d}_{k}.wav")
        trimmed = tmp / f"t{k}.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_threshold=-45dB:stop_duration=0.2",
                        str(trimmed)], check=True)
        L = dur(trimmed); target = (b - a) + 0.1; tempo = min(max(L / target, 0.75), 1.35)
        print(f"  seg {k}: {a:.2f}-{b:.2f}s ({b - a:.2f}s), tts {L:.2f}s, atempo {tempo:.2f}")
        ins += ["-i", str(trimmed)]
        fc.append(f"[{k}:a]atempo={tempo:.3f},aresample=48000,volume={rv.get('gain', 1.3)},adelay={int(a * 1000)}|{int(a * 1000)}[v{k}]")
        labels.append(f"[v{k}]")
    fc.append(f"[base]{''.join(labels)}amix=inputs={len(labels) + 1}:duration=first:normalize=0[a]")
    out = d / f"shot{n:02d}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(take), *ins, "-filter_complex", ";".join(fc),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)], check=True)
    json.dump({"segments": segs}, open(d / f"revoice_shot{n:02d}.json", "w"))
    print("REVOICED", out)
