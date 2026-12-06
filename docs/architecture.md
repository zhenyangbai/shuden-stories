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
   Approving an episode at `FINAL_GATE` updates `seasons/<sN>/continuity_bible.json`; manual `use_take`, `post_process`, and `redo_*` actions record structured rules into `taste_preferences`; and `youtube_publisher.py` syncs `@shuden.stories` Shorts views/retention into `youtube_analytics` + `memory/youtube_insights.json` to steer future Writers' Room pitches and QA rubrics.

---

## 2. System Topology

```mermaid
flowchart TB
  Human["Human Showrunner / Creative Director"] --> WebUI["Cloud Run Web UI — shuden-web-ui (IAP, asia-southeast1)<br/>Shorts Showcase · Live Studio · Season Queue · FINAL_GATE"]

  subgraph Orchestration["Autonomous Agent Factory (ADK + Gemini 4 Neon)"]
    Sup["SeasonQueueSupervisor + Unified ADK root_agent<br/>Bounded Concurrency · GCS Checkpoint Resume"]
    Art["art_director_agent + keyframe_critic.py<br/>k0–k4 Cast/Wardrobe Gate · SHA-256 Cache · --only-kf"]
    ShotLoop["shot_production_loop (LoopAgent max_iterations=5)<br/>director_agent ↔ qa_critic_agent + shot_repair_agent.py"]
    Finish["finishing_director_agent + finishing_director.py<br/>Bounded Self-Healing Cut (<=2 Passes) + Monotonic Guard"]
    Eval["4-Stage Video Evaluation Engine (video_eval)<br/>ffmpeg Signals · ASR · Parallel Gemini 4 Critics · Decision-1"]
    Memory["Closed-Loop Memory Layer<br/>continuity_agent · taste_memory · youtube_publisher Analytics"]
    Show["Writers' Room SSE + Antigravity Showrunner<br/>antigravity-preview-09-2026 + Gemini 4 Neon"]
  end

  WebUI <-->|"Live SSE · Queue Control · Gate Decisions"| Sup
  WebUI <-->|"Live Pitching & Concept Art"| Show
  Sup --> Art --> ShotLoop --> Finish
  Art & ShotLoop & Finish --> Eval

  subgraph Compute["Serverless Media Compute & External APIs"]
    Jobs["Cloud Run Job — shuden-render-worker (Scale-to-0)<br/>prepare_keyframes · render_takes · revoice_take · vedit_take ·<br/>trim_extend_take · post_process · assemble_and_hook · eval_*"]
    Vertex["Vertex AI Models (global)<br/>Gemini 4 Neon & Hydrogen · Omni 1.2 Flash · Nano Banana 2.1 ·<br/>Lyria · Gemini TTS · gemini-3.5-transcribe · gemini-decision-1"]
    YT["YouTube Data v3 & Analytics v2 APIs<br/>@shuden.stories Shorts Upload · 9:16 Reel Cover · Retention Sync"]
  end

  Art & ShotLoop & Finish -->|"Direct IAM / Local Subprocess"| Jobs
  Jobs --> Vertex
  Eval --> Vertex
  WebUI -->|"Publish Approved Cut + 9:16 Cover"| YT
  YT -->|"Views, Likes & Avg View %"| Memory
  WebUI -->|"FINAL_GATE Lock + Taste Signals"| Memory
  Memory -->|"Inject Continuity, Taste & Audience Hooks"| Show & Art & Eval

  subgraph Data["GitOps, 10-Table BigQuery Warehouse & GCS Lake"]
    BQ["BigQuery: shuden-stories.shuden_stories (10 Tables)<br/>seasons · characters · episodes · shots · qa_runs · video_eval_* ·<br/>production_tasks · taste_preferences · youtube_analytics"]
    GCS["GCS: gs://shuden-stories-media (asia-southeast1)<br/>portraits/ · refs/ (+ sets/v*) · output/ · final/ ·<br/>production_runs/ · seasons/*/continuity_bible.json · memory/"]
    GH["GitHub (zhenyangbai/shuden-stories)"] -->|"WIF Mirror"| SSM["Secure Source Manager (shuden-ssm)"]
    CM["Code Mender (Security Agent)"] -->|"SARIF Scan & Patch PRs"| SSM
    SSM -->|"Cloud Build"| WebUI & Jobs
  end

  Show -->|"PRs: seasons/*.py, episodes/*.json"| GH
  Sup & Eval & Memory & WebUI <--> BQ
  Jobs & Sup & Memory & WebUI <--> GCS
```

---

## 3. Autonomous Episode Lifecycle & Closed-Loop Gates

```mermaid
stateDiagram-v2
  [*] --> QUEUED: SeasonQueueSupervisor / Live Studio Start
  QUEUED --> KEYFRAME_GATE: Load Season Continuity Bible + Taste Notes
  KEYFRAME_GATE --> KEYFRAME_REPAIR: keyframe_critic flags cast/wardrobe/bg bleed
  KEYFRAME_REPAIR --> KEYFRAME_GATE: make_refs.py --only-kf first_bad..k4 (<=2 rounds)
  KEYFRAME_GATE --> PARALLEL_SHOTS: k0–k4 PASS (cached in critic_pass.json)

  PARALLEL_SHOTS --> SHOT_QA: Render 4 shots in parallel (or resume promoted GCS shots)
  SHOT_QA --> SURGICAL_REPAIR: Shot fails hard gate or score < threshold (attempt < 5)
  SURGICAL_REPAIR --> SHOT_QA: plan_shot_repair -> revoice | vedit | trim+extend | rewrite
  SHOT_QA --> MUSIC_AND_STITCH: All 4 shots promoted (or best-take fallback)

  MUSIC_AND_STITCH --> EPISODE_EVAL: Lyria score + hook burn-in + 4-stage episode eval
  EPISODE_EVAL --> FINISHING_HEAL: Score < 8.0 or mix/shot issue (pass <= 2)
  FINISHING_HEAL --> EPISODE_EVAL: post_process_mix | redo_music | repair_single_shot (Monotonic Guard)
  EPISODE_EVAL --> FINAL_GATE: Cut passes or best backup restored

  FINAL_GATE --> PUBLISHED: Human approves -> YouTube Shorts + 9:16 Reel Cover
  PUBLISHED --> MEMORY_SYNC: Update Continuity Bible + Taste Rules + YT Analytics
  MEMORY_SYNC --> [*]
```

---

## 4. Specialist Agent & Module Roster

| Agent / Module | File | Model / Runtime | Responsibility |
|---|---|---|---|
| **Unified ADK Orchestrator** | `agents/shuden_factory/agent.py` | `gemini-4-neon` (ADK `SequentialAgent`) | Coordinates `art_director_agent` → `shot_production_loop` → `finishing_director_agent` with 15 cloud/eval/memory tools. |
| **Season Queue Supervisor** | `agents/shuden_factory/season_supervisor.py` | Async Background Supervisor (`shuden-web-ui`) | Runs multi-episode batches overnight with bounded `asyncio.Semaphore` concurrency, BigQuery `production_tasks` persistence, and GCS checkpoint resume. |
| **Art Director & Keyframe Critic** | `agents/shuden_factory/keyframe_critic.py` | `gemini-4-neon` Multimodal | Audits `k0`–`k4` against cast portraits and `continuity_bible.json`; computes SHA-256 `critic_pass.json` cache; chains surgical `--only-kf` repairs. |
| **Diagnostic Shot Repair Agent** | `agents/shuden_factory/shot_repair_agent.py` | `gemini-4-neon` | Inspects `video_eval` dimensions/issues and selects `revoice_take`, `vedit_take`, `trim_extend_take`, or `rewrite_and_rerender` with graceful render fallback. |
| **Self-Healing Finishing Director** | `agents/shuden_factory/finishing_director.py` | `gemini-4-neon` | Diagnoses full-episode `eval_episode` verdicts to trigger `post_process_mix`, `redo_music`, or `repair_single_shot`, backed by GCS monotonic score rollback. |
| **Continuity Bible Agent** | `agents/shuden_factory/continuity_agent.py` | `gemini-4-neon` + GCS/BQ | Maintains `seasons/<sN>/continuity_bible.json` (cast invariants, wardrobe timeline, prop ledger, emotional state) as episodes lock at `FINAL_GATE`. |
| **Director Taste Memory** | `agents/shuden_factory/taste_memory.py` | `gemini-4-neon` + BigQuery | Distills implicit/explicit human overrides (`use_take`, `post_process`, `redo_shot`, `redo_music`) into `taste_preferences` injected into QA & Writers' Room. |
| **4-Stage Video Eval Engine** | `video_eval/` | `ffmpeg` + `gemini-3.5-transcribe` + `gemini-4-neon` / `hydrogen` + `gemini-decision-1` | Evidence-grounded scoring, mouth-crop strips, verbatim Japanese ASR, multimodal specialist critics, and calibrated hard-gate probabilities. |
| **Writers' Room & Showrunner** | `web_ui/ideation.py` + `antigravity-preview-09-2026` | `gemini-4-neon` + `gemini-nano-banana-2.1` | Streams season pitches informed by Continuity, Taste, and YouTube Audience retention; authors `seasons/*.py` & PRs. |
| **Code Mender** | Google Cloud Security Agent | `shuden-ssm` (`us-central1`) | Continuously scans mirrored repo for vulnerabilities and opens tested remediation PRs. |

---

## 5. BigQuery Warehouse Schema (`shuden-stories.shuden_stories` — 10 Tables)

| Table | Purpose | Key Columns |
|---|---|---|
| `seasons` | Season-level bible & arc | `season_code`, `title`, `tag_label`, `theme`, `arc_summary`, `default_music`, `youtube_playlist_id`, `status` |
| `characters` | Cast continuity bible | `character_id`, `name`, `season_codes`, `visual_description`, `voice_profile`, `portrait_gcs_uri` |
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
│   └── s6/continuity_bible.json     # Living cast, wardrobe, prop & emotional arc ledger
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
