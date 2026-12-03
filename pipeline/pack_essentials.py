#!/usr/bin/env python3
"""Pack the essentials of the shuden pipeline into one zip for moving to another Mac.

    python3 pack_essentials.py          # -> ~/Desktop/shuden-essentials.zip  (+ a file list)

Includes: code (*.py, *.sh, README, requirements, .gitignore), seasons/, scripts/, episodes/*.json,
webui_backfill/ (minus out/), portraits/ (all), branding/, every refs_* folder an episode JSON points to,
and the top-level finals (*.mp4/*.srt) of every output/FINAL_* folder.
Excludes: render work in output/lasttrain_*, longform/, unpicked ref options, .venv, .git, caches.
"""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/Desktop/shuden-essentials.zip")
SKIP_PARTS = {"__pycache__", ".DS_Store", ".venv", ".git", "out"}


def walk(d):
    for base, dirs, files in os.walk(os.path.join(ROOT, d)):
        dirs[:] = [x for x in dirs if x not in SKIP_PARTS]
        for f in files:
            if f not in SKIP_PARTS:
                yield os.path.relpath(os.path.join(base, f), ROOT)


files = []
for f in os.listdir(ROOT):
    p = os.path.join(ROOT, f)
    if os.path.isfile(p) and (f.endswith((".py", ".sh", ".md", ".txt")) or f == ".gitignore"):
        files.append(f)
for d in ["seasons", "scripts", "webui_backfill", "portraits", "branding"]:
    if os.path.isdir(os.path.join(ROOT, d)):
        files += list(walk(d))
files += [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "episodes", "*.json"))]

refs = set()
for p in glob.glob(os.path.join(ROOT, "episodes", "*.json")):
    try:
        d = json.load(open(p))
    except Exception:
        continue
    if d.get("refs"):
        refs.add(d["refs"])
    for s in d.get("refs_switch") or []:
        if isinstance(s, dict) and s.get("refs"):
            refs.add(s["refs"])
    if d.get("first_frame"):
        refs.add(d["first_frame"].split("/")[0])
for r in sorted(refs):
    if os.path.isdir(os.path.join(ROOT, r)):
        files += list(walk(r))

for fd in glob.glob(os.path.join(ROOT, "output", "FINAL_*")):
    for f in os.listdir(fd):
        if f.endswith((".mp4", ".srt")):
            files.append(os.path.relpath(os.path.join(fd, f), ROOT))

files = sorted(set(files))
total = sum(os.path.getsize(os.path.join(ROOT, f)) for f in files)
lst = DEST[:-4] + "_files.txt"
open(lst, "w").write("\n".join(files) + "\n")
print(f"{len(files)} files, {total/1e9:.2f} GB, {len(refs)} refs folders -> {DEST}")
if os.path.exists(DEST):
    os.remove(DEST)
subprocess.run(["zip", "-q", "-0", DEST, "-@"], input="\n".join(files).encode(), cwd=ROOT, check=True)
print(f"done: {os.path.getsize(DEST)/1e9:.2f} GB  (list: {lst})")
