#!/usr/bin/env python3
"""Find stale takes / superseded renders in the shuden pipeline and park them in _to_delete/.

    python3 cleanup_stale.py            # dry run: list what would move, with sizes
    python3 cleanup_stale.py --apply    # move them into _to_delete/<same path> (+ MANIFEST.tsv)
    python3 cleanup_stale.py --restore  # put everything in _to_delete/ back where it was

Nothing is deleted. After checking, free the space with:  rm -rf _to_delete

Never touched: FINAL_* top-level videos/srt, longform/, the chosen shotNN.mp4 + handoff PNGs,
episode_locked.json, voiceovers/vo dirs, episodes/, seasons/, portraits/, branding/, code,
any refs dir an episode JSON points to, old-cast S3 work, and EVERYTHING for episodes that
don't have a final yet (S5 eps 8-10 while they're in progress).
"""
import glob
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "output")
PARK = os.path.join(ROOT, "_to_delete")

# season code in output dir names -> (FINAL dir, final filename prefix)
SEASONS = {
    "s1": ("FINAL_last_train_S1", "lasttrain_s1e"),
    "s2": ("FINAL_first_train_S2", "firsttrain_s2e"),
    "s3y": ("FINAL_terminus_S3_new", "terminus_s3e"),
    "s5": ("FINAL_crossing_S5", "crossing_s5e"),
}
HELPER = re.compile(r"_vo_|^vo_")
STALE_SUBDIRS = re.compile(r"^(takes.*|review|music_options.*|music_old|size_try.*|before_.*|old_final|picked.*|"
                           r"cand|fix\d*|cutin|smooth|_stale|v1_before_quality|fill)$")
STALE_FILES = re.compile(r"^(shot\d\d_before_takes\.mp4|ep\d+_opt\d+_.*\.mp4|music_opt\d+_.*\.mp3|raw\.mp4)$")
FINAL_STALE = {"old", "old_v1", "old_720p_nov3", "tests", "_v2_retired"}
OUT_LOOSE = re.compile(r"(\.bak.*|\.log)$|^_ep3_simple.*\.py$|^_s5v3_block\.py$|^s5v3_shot1_batch\.sh$|^_tmp_e10$")
REFS_WORK = re.compile(r"^refs_.*(_opts\d*|_r2opts|_v\dopts|_work|_drafts|_orig|_stars_opts)$|^refs_s5test$")


def size(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    t = 0
    for d, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(d, f))
            except OSError:
                pass
    return t


def finals():
    """{(code, ep): (slug, size)} for every episode that has a final video."""
    got = {}
    for code, (fdir, pre) in SEASONS.items():
        for f in glob.glob(os.path.join(OUT, fdir, pre + "[0-9][0-9]_*.mp4")):
            m = re.match(re.escape(pre) + r"(\d\d)_(.+)\.mp4$", os.path.basename(f))
            got[(code, int(m.group(1)))] = (m.group(2), os.path.getsize(f))
    return got


def made_final(p, fsize):
    """True if this render folder holds a video byte-identical in size to the published final."""
    for f in os.listdir(p):
        if f.endswith(".mp4") and os.path.getsize(os.path.join(p, f)) == fsize:
            return True
    return False


def referenced_refs():
    used = set()
    for f in glob.glob(os.path.join(ROOT, "episodes", "*.json")):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if d.get("refs"):
            used.add(d["refs"])
        for s in d.get("refs_switch") or []:
            if isinstance(s, dict) and s.get("refs"):
                used.add(s["refs"])
        if d.get("first_frame"):
            used.add(d["first_frame"].split("/")[0])
    return used


def plan():
    items = []  # (category, abs path)
    fin = finals()
    ep_dirs = {}
    for p in sorted(glob.glob(os.path.join(OUT, "lasttrain_*"))):
        m = re.match(r"lasttrain_(s1|s2|s3y|s5)e(\d\d)_(.+)$", os.path.basename(p))
        if m and os.path.isdir(p):
            ep_dirs.setdefault((m.group(1), int(m.group(2))), []).append((m.group(3), p))

    for key, dirs in sorted(ep_dirs.items()):
        if key not in fin:
            continue  # in progress: leave everything alone
        slug, fsize = fin[key]
        names = {s for s, _ in dirs}
        matched = [s for s, p in dirs if not HELPER.search(s) and made_final(p, fsize)]
        if matched:   # the folder that actually produced the published video
            canon = slug + "_r2" if slug + "_r2" in matched else (slug if slug in matched else matched[0])
        else:
            canon = slug + "_r2" if slug + "_r2" in names else slug
        for s, p in dirs:
            if HELPER.search(s):
                continue
            if s != canon:
                items.append(("superseded episode render", p))
                continue
            for e in sorted(os.listdir(p)):
                q = os.path.join(p, e)
                if os.path.isdir(q) and STALE_SUBDIRS.match(e):
                    items.append(("unused takes / options / work", q))
                elif os.path.isfile(q) and STALE_FILES.match(e):
                    items.append(("unused takes / options / work", q))

    for p in sorted(glob.glob(os.path.join(OUT, "lasttrain_s5test_*")) +
                    glob.glob(os.path.join(OUT, "lasttrain_*_handofftest"))):
        items.append(("test renders", p))

    for code, (fdir, _) in SEASONS.items():
        for sub in sorted(FINAL_STALE):
            q = os.path.join(OUT, fdir, sub)
            if os.path.isdir(q):
                items.append(("old finals", q))

    for e in sorted(os.listdir(OUT)):
        if OUT_LOOSE.search(e):
            items.append(("backups / logs / scratch", os.path.join(OUT, e)))

    used = referenced_refs()
    for p in sorted(glob.glob(os.path.join(ROOT, "refs_*"))):
        b = os.path.basename(p)
        if not os.path.isdir(p) or b in used or re.search(r"s5e(08|09|10)", b):
            continue
        if REFS_WORK.match(b):
            items.append(("ref option sheets / work", p))
    seen, uniq = set(), []
    for cat, p in items:
        if p not in seen:
            seen.add(p)
            uniq.append((cat, p))
    return uniq


def merge_move(src, dst):
    """Move src to dst; if dst already exists as a folder (earlier partial run), merge into it."""
    if os.path.isdir(src) and os.path.isdir(dst):
        for e in os.listdir(src):
            merge_move(os.path.join(src, e), os.path.join(dst, e))
        os.rmdir(src)
    elif not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
    else:
        raise SystemExit(f"refusing to overwrite {dst}")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--restore" and len(sys.argv) > 2:   # restore one parked path, e.g. output/lasttrain_s5e01_bell
        rel = sys.argv[2].rstrip("/")
        merge_move(os.path.join(PARK, rel), os.path.join(ROOT, rel))
        print("restored", rel)
        return
    if mode == "--restore":
        man = os.path.join(PARK, "MANIFEST.tsv")
        for line in open(man):
            _, rel = line.rstrip("\n").split("\t")[:2]
            src, dst = os.path.join(PARK, rel), os.path.join(ROOT, rel)
            if os.path.exists(src) and not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.move(src, dst)
        print("restored")
        return

    items = plan()
    by_cat, total = {}, 0
    rows = []
    for cat, p in items:
        s = size(p)
        total += s
        by_cat[cat] = by_cat.get(cat, 0) + s
        rows.append((cat, os.path.relpath(p, ROOT), s))
    for cat, rel, s in rows:
        print(f"{s/1e6:9.1f} MB  {cat:30s} {rel}")
    print("\nBy category:")
    for cat, s in sorted(by_cat.items(), key=lambda x: -x[1]):
        print(f"  {s/1e9:6.2f} GB  {cat}")
    print(f"  {total/1e9:6.2f} GB  TOTAL ({len(rows)} items)")

    if mode != "--apply":
        print("\nDry run. Run with --apply to move these into _to_delete/.")
        return
    os.makedirs(PARK, exist_ok=True)
    with open(os.path.join(PARK, "MANIFEST.tsv"), "a") as man:
        for cat, rel, s in rows:
            merge_move(os.path.join(ROOT, rel), os.path.join(PARK, rel))
            man.write(f"{cat}\t{rel}\t{s}\n")
    print(f"\nMoved {len(rows)} items ({total/1e9:.2f} GB) into _to_delete/. "
          "Check it, then free the space with:  rm -rf _to_delete   (or undo: --restore)")


if __name__ == "__main__":
    main()
