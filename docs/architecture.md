# Shuden Stories — Autonomous Agent Factory Architecture

> **Status:** Living Design Document (v3 — Autonomous Closed-Loop Factory)  
> **GCP Project ID:** `shuden-stories`  
> **Primary Region:** `asia-southeast1` (Vertex AI reasoning & media models on `global`)  
> **Active Anthology:** Seasons 1–6 (60 episodes) · `@shuden.stories` on YouTube Shorts

---

## 1. Overview & Design Principles

The **Shuden Stories Agent Factory** autonomously writes, art-directs, renders, diagnoses, repairs, mixes, and evaluates **終電 Shuden Stories** 9:16 vertical micro-dramas (4 shots × 8 s, 1080p, Japanese dialogue/inner-voice + burned-in English captions + original Lyria score) while preserving strict human sign-off at **`FINAL_GATE`** before publishing to YouTube Shorts.

### Core Principles
1. **Unified ADK & Production Brain.**  
   Both Vertex AI Agent Engine (`agents/shuden_factory/agent.py`) and the Live Production Studio (`production_loop.py`) share the same specialist modules: **Art Director Keyframe Critic**, **Diagnostic Multi-Tool Shot Repair Agent**, **Self-Healing Finishing Director**, and **Season Continuity / Taste Memory**.
2. **Surgical Repair Over Blind Re-Rendering.**  
   Instead of throwing away an entire storyboard or 8-second Veo shot on a localized defect:
   - **Keyframes (`k0`–`k4`):** `keyframe_critic.py` inspects cast identity, background bleed, and wardrobe continuity *before* shot rendering, regenerating only `first_bad..k4` via `make_refs.py --only-kf`.
   - **Shots (`shot01`–`shot04`):** `shot_repair_agent.py` diagnoses `video_eval` findings and routes to `revoice_take` (voice/lip-sync), `vedit_take` (extra person/prop inpainting), `trim_extend_take` (tail glitch cut + Veo continuation), or `rewrite_and_rerender` (full scene failure), capped at 5 iterations.
   - **Episode Cut (`<ep>_hook.mp4`):** `finishing_director.py` runs up to 2 bounded self-healing passes (`post_process_mix`, `redo_music`, `repair_single_shot`) guarded by a **monotonic score check** that rolls back from GCS backup if quality regresses.
3. **Durable Checkpointing & Unattended Season Queue.**  
   Every run streams incremental checkpoints + heartbeats to GCS (`production_runs/<run_id>.json`, `production_runs/active/<ep>.json`) and BigQuery (`production_tasks`). `SeasonQueueSupervisor` runs whole seasons overnight with bounded concurrency and automatic promoted-shot resume, parking finished cuts at `FINAL_GATE`.
4. **Closed-Loop Continuity, Director Taste & Audience Memory.**  
   Approving an episode at `FINAL_GATE` updates `seasons/<sN>/continuity_guide.json`; manual `use_take`, `post_process`, and `redo_*` actions record structured rules into `taste_preferences`; and `youtube_publisher.py` syncs `@shuden.stories` Shorts views/retention into `youtube_analytics` + `memory/youtube_insights.json` to steer future Writers' Room pitches and QA rubrics.

---

## 2. System Topology

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/system-architecture.png" />
  <source media="(prefers-color-scheme: light)" srcset="assets/system-architecture-light.png" />
  <img alt="Shuden Stories — System Topology" src="assets/system-architecture.png" />
</picture>

> Editable Figma source: [Dark (Midnight Lantern)](https://www.figma.com/design/Ymf25TwMwqDQvMgfTFcSbp?node-id=3-20) · [Light (Warm Paper)](https://www.figma.com/design/Ymf25TwMwqDQvMgfTFcSbp?node-id=7-79) · Vector SVGs: [`dark.svg`](assets/system-architecture.svg) · [`light.svg`](assets/system-architecture-light.svg)

---

## 3. Autonomous Episode Lifecycle & Closed-Loop Gates

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/episode-lifecycle.png" />
  <source media="(prefers-color-scheme: light)" srcset="assets/episode-lifecycle-light.png" />
  <img alt="Shuden Stories — Autonomous Episode Lifecycle" src="assets/episode-lifecycle.png" />
</picture>

> Editable Figma source: [Dark (Midnight Lantern)](https://www.figma.com/design/Ymf25TwMwqDQvMgfTFcSbp?node-id=4-43) · [Light (Warm Paper)](https://www.figma.com/design/Ymf25TwMwqDQvMgfTFcSbp?node-id=7-564) · Vector SVGs: [`dark.svg`](assets/episode-lifecycle.svg) · [`light.svg`](assets/episode-lifecycle-light.svg)

---

## 4. Specialist Agent & Module Roster

| Agent / Module | File | Model / Runtime | Responsibility |
|---|---|---|---|
| **Unified ADK Orchestrator** | `agents/shuden_factory/agent.py` | `gemini-4-neon` (ADK `SequentialAgent`) | Coordinates `art_director_agent` → `shot_production_loop` → `finishing_director_agent` with 15 cloud/eval/memory tools. |
| **Season Queue Supervisor** | `agents/shuden_factory/season_supervisor.py` | Async Background Supervisor (`shuden-web-ui`) | Runs multi-episode batches overnight with bounded `asyncio.Semaphore` concurrency, BigQuery `production_tasks` persistence, and GCS checkpoint resume. |
| **Art Director & Keyframe Critic** | `agents/shuden_factory/keyframe_critic.py` | `gemini-4-neon` Multimodal | Audits `k0`–`k4` against cast portraits and `continuity_guide.json`; computes SHA-256 `critic_pass.json` cache; chains surgical `--only-kf` repairs. |
| **Diagnostic Shot Repair Agent** | `agents/shuden_factory/shot_repair_agent.py` | `gemini-4-neon` | Inspects `video_eval` dimensions/issues and selects `revoice_take`, `vedit_take`, `trim_extend_take`, or `rewrite_and_rerender` with graceful render fallback. |
| **Self-Healing Finishing Director** | `agents/shuden_factory/finishing_director.py` | `gemini-4-neon` | Diagnoses full-episode `eval_episode` verdicts to trigger `post_process_mix`, `redo_music`, or `repair_single_shot`, backed by GCS monotonic score rollback. |
| **Continuity Guide Agent** | `agents/shuden_factory/continuity_agent.py` | `gemini-4-neon` + GCS/BQ | Maintains `seasons/<sN>/continuity_guide.json` (cast invariants, wardrobe timeline, prop ledger, emotional state) as episodes lock at `FINAL_GATE`. |
| **Director Taste Memory** | `agents/shuden_factory/taste_memory.py` | `gemini-4-neon` + BigQuery | Distills implicit/explicit human overrides (`use_take`, `post_process`, `redo_shot`, `redo_music`) into `taste_preferences` injected into QA & Writers' Room. |
| **4-Stage Video Eval Engine** | `video_eval/` | `ffmpeg` + `gemini-3.5-transcribe` + `gemini-4-neon` / `hydrogen` + `gemini-decision-1` | Evidence-grounded scoring, mouth-crop strips, verbatim Japanese ASR, multimodal specialist critics, and calibrated hard-gate probabilities. |
| **Writers' Room & Showrunner** | `web_ui/ideation.py` + `antigravity-preview-09-2026` | `gemini-4-neon` + `gemini-nano-banana-3` | Streams season pitches informed by Continuity, Taste, and YouTube Audience retention; authors `seasons/*.py` & PRs. |
| **Code Mender** | Google Cloud Security Agent | `shuden-ssm` (`us-central1`) | Continuously scans mirrored repo for vulnerabilities and opens tested remediation PRs. |

---

## 5. BigQuery Warehouse Schema (`shuden-stories.shuden_stories` — 10 Tables)

| Table | Purpose | Key Columns |
|---|---|---|
| `seasons` | Season-level canon & arc | `season_code`, `title`, `tag_label`, `theme`, `arc_summary`, `default_music`, `youtube_playlist_id`, `status` |
| `characters` | Cast continuity guide | `character_id`, `name`, `season_codes`, `visual_description`, `voice_profile`, `portrait_gcs_uri` |
| `episodes` | Episode storyline, gate state & YouTube link | `episode_id`, `season_code`, `ep_number`, `title`, `state`, `music_pick`, `final_gcs_uri`, `youtube_video_id`, `youtube_url` |
| `shots` | Per-shot script & winning take lineage | `episode_id`, `shot_number`, `action_prompt`, `speaker`, `japanese_line`, `english_caption`, `retry_count`, `winning_take_gcs_uri` |
| `qa_runs` | Take & episode QA telemetry | `run_id`, `episode_id`, `shot_number`, `review_type`, `score_out_of_10`, `decision`, `issues_json` |
| `video_eval_runs` | 4-stage calibrated evaluation runs | `eval_run_id`, `source_app`, `episode_id`, `mode`, `overall_score`, `verdict`, `confidence`, `report_json` |
| `video_eval_issues` | Timestamped multimodal & signal defects | `eval_run_id`, `episode_id`, `shot_number`, `severity`, `category`, `start_s`, `end_s`, `description` |
| `production_tasks` | Autonomous Season Queue task state | `task_id`, `batch_id`, `season_id`, `episode_id`, `status`, `run_id`, `checkpoint_gcs_uri`, `final_score` |
| `taste_preferences` | Learned Director Taste rules | `pref_id`, `season_id`, `episode_id`, `source_action`, `category`, `rule_text`, `raw_note`, `weight` |
| `youtube_analytics` | Synced `@shuden.stories` Shorts performance | `video_id`, `episode_id`, `season_id`, `views`, `likes`, `comments`, `avg_view_duration_s`, `avg_view_percentage` |

---

## 6. Render Worker Step Contract (`worker/entrypoint.py`)

`shuden-render-worker` runs statelessly on Cloud Run Jobs (4 vCPU, 8 GiB RAM, scale-to-0) and mirrors `LocalPipelineBackend`:

| Worker `STEP` | Underlying Command / Module | Purpose & GCS Output |
|---|---|---|
| `prepare_keyframes` | `make_refs.py <ep>.json [--only-kf k2,k3,k4]` | Generates `k0`–`k4` (or surgical subset using `KF_NOTES_JSON`) with word-boundary cast matching and portrait-bleed prevention → `refs/refs_<ep>/` + `sets/v*/` |
| `render_takes` | `drama.py <ep>.json --shots K --takes N` | Renders candidate 8s 9:16 Veo shots → `output/<ep>/takes/shot0K_take*.mp4` |
| `revoice_take` | `revoice.py <take>.mp4 --episode <ep>.json --shot K` | Surgical voice/lip-sync replacement using Gemini TTS + `shot["line"]` → new candidate take `.mp4` |
| `vedit_take` | `vedit.py <take>.mp4 "<instruction>" --episode <ep>.json` | Surgical generative video inpainting (extra cast/prop/wardrobe fix) → new candidate take `.mp4` |
| `trim_extend_take` | `extend.py <take>.mp4 "<prompt>" --trim-to <sec>` | Cuts tail defect at `<sec>` and extends cleanly back to 8.0s (192 frames) → new candidate take `.mp4` |
| `promote_take` | GCS copy | Promotes winning candidate take → `output/<ep>/shot0K.mp4` |
| `generate_music` | `make_refs.py musicopts <ep>.json` | Generates Lyria score candidates → `output/<ep>/music_options/opt_*.mp3` |
| `assemble_and_hook` | `drama.py --stitch-only` + `hook.py` | Mixes dialogue + Lyria score, burns captions & opening hook → `output/<ep>/<ep>_hook.mp4` |
| `post_process` | FFmpeg audio ducking / gain / trim re-mix | Non-destructively re-mixes music volume, voice boost, bg ducking, or fades without re-rendering shots |
| `eval_take` / `eval_episode` | `video_eval` 4-stage engine | Runs deterministic signals + ASR + Gemini 4 critics + `gemini-decision-1` → `eval_evidence/` + BigQuery |

---

## 7. GCS Storage & Durable State Layout (`gs://shuden-stories-media`)

```text
gs://shuden-stories-media/
├── branding/                        # 16:9 season banners & series artwork
├── portraits/final/                 # Canonical studio cast portraits (S1–S6+)
├── seasons/
│   └── s6/continuity_guide.json     # Living cast, wardrobe, prop & emotional arc ledger
├── memory/
│   └── youtube_insights.json        # Synced @shuden.stories Shorts views & retention hooks
├── production_runs/
│   ├── active/<ep>.json             # Cross-instance live run heartbeats
│   └── prod_<ts>_<id>.json          # Incremental event logs & resume checkpoints
├── refs/
│   └── refs_s6e06/
│       ├── k0.png .. k4.png         # Active continuity keyframes
│       ├── critic_pass.json         # SHA-256 Art Director critic pass cache
│       └── sets/v1..vN/             # Versioned keyframe sets selectable in Web UI
├── output/
│   └── lasttrain_s6e08_<slug>/
│       ├── takes/                   # Candidate & surgically repaired shot takes
│       ├── music_options/           # Lyria score options
│       ├── shot01.mp4 .. shot04.mp4 # Promoted shots (used for checkpoint resume)
│       ├── reel_cover.jpg           # Custom 9:16 Shorts cover
│       └── lasttrain_s6e08_<slug>_hook.mp4
└── final/
    └── s1..s6/                      # Human-approved locked Shorts (.mp4 + .srt)
```
