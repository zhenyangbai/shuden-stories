# shuden-pipeline — 終電 Last Train Stories

AI-made Japanese short dramas for YouTube Shorts / TikTok / Instagram: 10 episodes per season, each ~32 s
(4 shots × 8 s, 9:16, 1080p), Japanese audio with burned-in English captions.

| Season | File | Status |
|---|---|---|
| S1 終電 The Last Train (Saki & Ren) | `seasons/s1_last_train.py` | shipped — frozen (never overwrites, `--force` to regenerate) |
| S2 始発 The First Train (Hana & Sota) | `seasons/s2_first_train.py` | shipped — all 10 episodes locked |
| S3 終点 The Terminus | `seasons/s3_terminus.py`, `seasons/s3y_terminus.py` (youthful rewrite) | shipped |
| S4 各駅停車 The Local Train (Natsuki & Haru) | `seasons/s4_local_train.py` | shipped |
| S5 踏切 The Crossing (Mei & Yuuto) | `seasons/s5_crossing.py` | in progress |
| New season | `seasons/_template.py` → copy it | — |

Finals: `output/FINAL_last_train_S1/`, `output/FINAL_first_train_S2/` (`.mp4` + `.srt`).
Detailed production notes and lessons: the "AI Shorts" project doc `claude/first-train-season2-anthology.md`.

## How it fits together

```
seasons/sN_*.py ──(series.py)──► episodes/lasttrain_sNeNN_<slug>.json
                                        │
make_refs.py  `refs sN M`  ─────────────┼─► refs_sNeMM/opening.png (+ switch refs)   Nano Banana
run.sh → drama.py → engine_cast.py → engine.py ───┴─► output/<episode>/shotNN.mp4 → stitched → music → captions
                                                 Gemini Omni (video+voice), Lyria (music), Gemini TTS (inner voice)
make_refs.py  `refs hook …` ───────────────► output/<episode>/<episode>_hook.mp4 → copy to FINAL_…
```

- **`series.py`** — shared look (`LOOK`, `KEEP`), the `Season` class (episode builder, hooks, music options/picks,
  locking) and prompt snippets that fixed past problems (`LIPS_SILENT`, `NOBODY_ELSE`, `DOORS_SHUT`).
- **`drama.py`** — the J-drama engine: Japanese voice rules, silent-shot rules, `caption_parts`, voice-overs,
  `--takes N`. It drives **`engine_cast.py`** and **`engine.py`** (the original engine from the Mochi / HR channels:
  shot generation, chaining by last frame, stitching, music, captions). Treat those two as the engine; change
  behaviour in `drama.py` where possible.
- Python env: `./.venv` (Python 3.12; `run.sh` rebuilds it from `requirements.txt` if it's missing). Requires `GOOGLE_CLOUD_PROJECT` in your environment or `.env` (see `../.env.example`), region `global`.

## The render loop (how Claude drives the Mac)

Double-click `scripts/loop_watch.command` and leave it open. A request is one line in `output/loop_go`; the log is
`output/loop.log` (`LOOP_START … LOOP_DONE`). Several chats can share the loop, so queue with
`bash scripts/q.sh "<request>"` — it waits until the loop is idle and confirms the job started.

| Request | What it does |
|---|---|
| `episodes/<ep>.json` | render missing shots, then stitch + music + captions (existing shots are kept) |
| `episodes/<ep>.json --shots N --takes 3` | 3 takes of shot N → `output/<ep>/takes/shotNN_takeK.mp4` |
| `episodes/<ep>.json --only N` | redo shot N locked between shot N-1's end and shot N+1's start (fixes a cut) |
| `refs sN M …` | reference frames for season N, episodes M… (+ `refs_switch` refs with a `ref_prompt`) |
| `refs editref <src.png> <dest.png> <instruction.txt>` | edit a reference image (skips if dest exists) |
| `refs checktakes <mp4…>` | Gemini transcribes what is said in each take (unreliable on lips — check crops) |
| `refs musicopts episodes/<ep>.json` | one Lyria track + preview per `music_options` style |
| `refs vovar <ep.json> <shotN>` | inner-voice TTS variants |
| `refs revoice episodes/<ep>.json <shotN> <take.mp4>` | swap on-camera speech for a TTS voice (on-air/radio lines) |
| `refs vedit <src_mute.mp4> <dest.mp4> <instr.txt> [refs…]` | Omni video edit (good for removing people; not lips/faces) |
| `refs hook episodes/<ep>.json` | burn the top hook caption → `<ep>_hook.mp4` |
| `refs viewer runs=3 <mp4…>` | "stranger in the feed" review: hook score, swipe, overall |

## Making an episode

1. Write it in the season file (`python3 seasons/sN_….py --only M` writes just that JSON).
2. `refs sN M` → check `refs_sNeMM/opening.png`. A character who walks in mid-episode: add
   `portraits/final/<name>_front.png` to the switch-ref folder.
3. Shot by shot: `--shots K --takes 3`, review (frame strip, mouth crops with `scripts/lipcheck.sh`, checktakes for
   words, frame-diff the last 10 frames for glitches), copy the pick to `output/<ep>/shotKK.mp4`.
4. Assemble (`episodes/<ep>.json`), `refs musicopts`, user picks → `S.music_override[M] = (style, 0.30)`, copy
   `opt_<k>.mp3` to `<ep>_music.mp3`, assemble again, `refs hook`, check 768 frames, copy to `FINAL_…`.
5. Lock it: `python3 series.py lock episodes/<ep>.json` and add `S.lock(M)` to the season file.

## Rules that save time
- Every re-encoded shot: `-r 24 -video_track_timescale 90000 -ar 48000 -ac 2` (else the concat drops frames).
- Frame count = 192 × shots (768 for 4 shots).
- Reject reframed takes, ad-libbed words, extras at the frame edge, trains with open doors while moving.
- Lyria refuses prompts naming real artists. Omni `vedit` refuses clips with speech (feed a muted copy).
- `rm` in this folder needs the Mac's delete permission; clean `takes/`, `music_options/` when a season ships.

## Layout
```
series.py  seasons/  episodes/          code + episode JSONs (git)
drama.py engine_cast.py engine.py run.sh          engine
make_refs.py tts.py music_options.py hook.py revoice.py vedit.py vo_variants.py viewer_review.py review.py dirs.py
characters.py portraits.py charsheet.py s3_candidates.py   casting / portraits
branding.py                             channel banners, posters, Instagram assets
scripts/                                loop_watch.command, q.sh, lipcheck.sh, render_season.command, make_portraits.command
archive/                                one-off scripts from S1/S2 (kept for reference)
refs_*/ portraits/ branding/ output/    media (not in git)
```
