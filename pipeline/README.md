# Shuden Pipeline — 終電 Last Train Stories (`pipeline/`)

The core generative media engine behind **終電 Shuden Stories**: 10 episodes per season, each ~30 seconds (4 chained 8-second shots, 9:16 vertical, 1080p), with Japanese dialogue, original instrumental scores, and burned-in English captions and opening hooks.

## Seasons

| Season | Definition | Status |
|---|---|---|
| **S1 終電 The Last Train** (Saki & Ren) | `seasons/s1_last_train.py` | Shipped (locked) |
| **S2 始発 The First Train** (Hana & Sota) | `seasons/s2_first_train.py` | Shipped (locked) |
| **S3 終点 The Terminus** (Takumi & Rin) | `seasons/s3_terminus.py`, `seasons/s3y_terminus.py` | Shipped |
| **S4 各駅停車 The Local Train** (Natsuki & Haru) | `seasons/s4_local_train.py` | Shipped |
| **S5 踏切 The Crossing** (Mei & Yuuto) | `seasons/s5_crossing.py` | Shipped |
| **Season Template** | `seasons/_template.py` | Blueprint for new seasons |

## Production Architecture

```text
seasons/sN_*.py ──(series.py)──► episodes/lasttrain_sNeNN_<slug>.json
                                        │
make_refs.py ───────────────────────────┼─► opening & switch reference frames (Nano Banana 2.1)
drama.py → engine_cast.py → engine.py ──┴─► chained 8s shots (Gemini Omni 1.2 Flash)
                                             → inner voice (Gemini TTS)
                                             → score (Lyria) → stitch & captions
hook.py ──────────────────────────────────► top opening hook burn-in → final .mp4 + .srt
```

### Core Modules

- **`series.py`** — Shared cinematography look (`LOOK`, `KEEP`), the `Season` builder (episode specs, hooks, music options, episode locking), and battle-tested continuity guardrails (`LIPS_SILENT`, `NOBODY_ELSE`, `DOORS_SHUT`).
- **`drama.py`** — J-drama layer handling Japanese dialogue pacing, silent-shot enforcement, multi-part captions, inner-voice mixing, and multi-take generation.
- **`engine_cast.py` & `engine.py`** — Underlying shot generation, last-frame chaining, audio/video stitching, score mixing, and subtitle burn-in.
- **Casting & References (`characters.py`, `portraits.py`, `charsheet.py`, `make_refs.py`)** — Consistent studio portraits and scene-specific opening/switch reference frames via `gemini-nano-banana-2.1`.
- **Audio, Post & Review (`tts.py`, `vo_variants.py`, `revoice.py`, `music_options.py`, `vedit.py`, `hook.py`, `review.py`, `viewer_review.py`)** — Inner-voice TTS variants, Lyria music previews, Omni video edits, hook caption overlays, and blind-viewer scoring.
- **`scripts/`** — Local Antigravity render-loop helpers (`loop_watch.command`, `q.sh`, `lipcheck.sh`, `render_season.command`, `make_portraits.command`).

## Hard-Won Production Rules

- **Frame-accurate concat:** Every re-encoded shot normalizes to `-r 24 -video_track_timescale 90000 -ar 48000 -ac 2` (192 frames per 8-second shot, 768 frames per 4-shot episode) to prevent concat frame drops.
- **Continuity & lip-sync discipline:** Multi-take screening rejects reframed takes, ad-libbed words, stray extras at frame edges, and open doors on moving trains; mouth-crop strips verify silent shots stay silent.
- **Model constraints:** Lyria prompts describe instrumentation, tempo, and mood without naming real artists; Omni `vedit` runs on muted clips when editing visual elements.
