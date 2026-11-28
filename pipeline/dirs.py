"""Scenery direction from passing poles: prints runs of >=3 consecutive monotonic jumps (40-200 px @12fps) in a window strip."""
import sys, subprocess, tempfile, glob, numpy as np
from PIL import Image
for clip in sys.argv[1:]:
    d = tempfile.mkdtemp()
    subprocess.run(["ffmpeg","-loglevel","error","-i",clip,"-vf","fps=12,crop=560:420:120:400,format=gray",f"{d}/f_%03d.png"],check=True)
    V = np.stack([np.asarray(Image.open(f), float) for f in sorted(glob.glob(f"{d}/*.png"))])
    D = np.abs(V - np.median(V, 0)); xs = []
    for dd in D:
        c = dd.sum(0); xs.append(int(c.argmax()) if c.max() > c.mean()*6 and c.max() > 2000 else None)
    runs, cur = [], []
    for a, b in zip(xs, xs[1:]):
        if a is not None and b is not None and 40 < abs(b - a) < 200 and (not cur or np.sign(b - a) == np.sign(cur[-1])):
            cur.append(b - a)
        else:
            if len(cur) >= 2: runs.append(cur)
            cur = [b - a] if (a is not None and b is not None and 40 < abs(b - a) < 200) else []
    if len(cur) >= 2: runs.append(cur)
    dirs = ["L->R" if r[0] > 0 else "R->L" for r in runs]
    print(clip.split('/')[-1], dirs or "no pole passes", runs)
