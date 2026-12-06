# 終電 Shuden Stories — Agent Factory

**Quiet Japanese romances told in 30 seconds — written, directed, scored, and evaluated by an AI Agent Factory.**

This repository showcases the end-to-end creative pipeline, multi-agent orchestration, evidence-grounded video evaluation engine, and cinema-styled Web UI behind **終電 Shuden Stories**, an anthology of original 9:16 vertical micro-dramas (6 seasons · 60 episodes).

> **Live Demo — Agent Factory Web UI:** **[https://shuden-stories.cloud.run/](https://shuden-stories.cloud.run/)**
>
> Explore the published anthology, inspect cast portraits and 9:16 Shorts, replay autonomous production runs, evaluate videos with the 4-stage `video_eval` engine, brainstorm new seasons in the live Writers' Room, and browse the GCP architecture.

---

## Seasons Anthology

| Season | Title | Leads | Setting & Mood |
|---|---|---|---|
| **S1** | **終電 The Last Train** | Saki & Ren | Midnight Tokyo suburban platforms, late-night ramen counters, warm sodium lamps |
| **S2** | **始発 The First Train** | Hana & Sota | Onomichi seaside line at 5:12 a.m., pale peach dawn over the Seto Inland Sea |
| **S3** | **終点 The Terminus** | Takumi & Rin | A snowbound rural Hokkaido terminus in its final winter before closing |
| **S4** | **各駅停車 The Local Train** | Natsuki & Haru | Coastal autumn local train, a closing flower shop, and a ticking departure date |
| **S5** | **踏切 The Crossing** | Mei & Yuuto | Summer railway crossing, cicadas, wind chimes, and brief golden-hour encounters |
| **S6** | **路面電車 The Tram** | Aoi & Kohei | Neon-soaked Hong Kong June rain, wooden double-decker Ding Ding tram, 1990s indie jazz-pop |

---

## System Architecture

Shuden Stories runs as a closed-loop **Autonomous Agent Factory** powered by **Antigravity** and **Gemini 4 Neon (`gemini-4-neon`)**, backed by Vertex AI media models, serverless Cloud Run compute, durable GCS checkpointing, and closed-loop Director Taste + YouTube Audience memory.

```mermaid
flowchart TB
  subgraph Control["Tier 1 · Showcase, Control & Queue Surface (Cloud Run · IAP)"]
    Web["Cloud Run Web UI (shuden-web-ui)<br/>9:16 Shorts Showcase · Live Production Studio · Autonomous Season Queue"]
    Gate["Human FINAL_GATE + YouTube Shorts Publisher<br/>Custom 9:16 Reel Cover · Analytics Sync"]
  end

  subgraph Agents["Tier 2 · Autonomous Multi-Agent Runtimes (ADK + Gemini 4 Neon)"]
    Sup["Season Queue Supervisor & Unified ADK Orchestrator<br/>Bounded Concurrency · GCS Checkpoint Resume"]
    Art["Art Director & Keyframe Critic (k0–k4)<br/>SHA-256 Pass Cache · Surgical --only-kf Chaining"]
    Loop["Parallel 4-Shot Loop + Diagnostic Shot Repair Agent<br/>revoice · vedit · trim+extend · rewrite_and_rerender (5-Retry Cap)"]
    Fin["Self-Healing Finishing Director<br/>post_process_mix · redo_music · repair_single_shot · Monotonic Score Guard"]
    VE["4-Stage Video Evaluation Engine (video_eval)<br/>ffmpeg Signals · ASR · Gemini 4 Critics · Decision-1"]
    Mem["Closed-Loop Continuity, Taste & YT Memory<br/>Season Continuity Bible · Implicit/Explicit Taste Rules · Audience Retention"]
    SR["Writers' Room & Antigravity Showrunner<br/>antigravity-preview-09-2026 + Gemini 4 Neon"]
  end

  subgraph Compute["Tier 3 · Serverless Media Compute & Models"]
    Job["Cloud Run Render Worker (shuden-render-worker · Scale-to-0)<br/>pipeline/ + video_eval/ + surgical repair steps + ffmpeg"]
    Models["Vertex AI Models (global) & YouTube APIs<br/>Gemini 4 Neon · Omni 1.2 Flash · Nano Banana 2.1<br/>Lyria · Gemini TTS · Transcribe · Decision-1"]
  end

  subgraph Data["Tier 4 · GitOps, 10-Table Warehouse & Durable Lake"]
    BQ["BigQuery (shuden_stories · 10 Tables)<br/>seasons, characters, episodes, shots, qa_runs, video_eval_*,<br/>production_tasks, taste_preferences, youtube_analytics"]
    GCS["Cloud Storage (gs://shuden-stories-media)<br/>portraits, refs/sets, takes, finals, production_runs/,<br/>seasons/*/continuity_bible.json, memory/youtube_insights.json"]
    Git["GitHub → Secure Source Manager + Cloud Build + CodeMender"]
  end

  Web --> Sup
  Sup --> Art --> Loop --> Fin --> Gate
  Art & Loop & Fin --> VE
  Art & Loop & Fin --> Job
  Job --> Models
  Gate -->|"Lock Canon, Taste & YT Views"| Mem
  Mem -->|"Inject Bible, Taste & Retention"| SR & Art & VE
  Web --> SR
  SR --> Git
  Sup & VE & Mem <--> BQ
  Job & Sup & Mem <--> GCS
  Web <--> BQ & GCS
```

See [`docs/architecture.md`](docs/architecture.md) for the full technical design document.

---

## Key Components

| Directory | Role |
|---|---|
| [`web_ui/`](web_ui/README.md) | Cinema-styled FastAPI + vanilla HTML/CSS/JS control surface: 9:16 Shorts showcase, parallel Live Production Studio with multi-run switcher, **Autonomous Season Queue** drawer, human `FINAL_GATE` + YouTube Shorts/Reel Cover publisher, 4-stage Video Evaluator, Writers' Room, and interactive Architecture explorer. |
| [`agents/`](agents/README.md) | Unified ADK & runtime package (`shuden_factory`) powered by **Gemini 4 Neon**: `keyframe_critic` (surgical `k0`–`k4` gate), `shot_repair_agent` (multi-tool routing), `finishing_director` (monotonic self-healing cut), `continuity_agent`, `season_supervisor`, and `taste_memory`. |
| [`video_eval/`](video_eval/) | 4-stage evidence-grounded video evaluation engine combining deterministic `ffmpeg`/`ffprobe` signals, verbatim ASR (`gemini-3.5-transcribe`), parallel Gemini 4 multimodal critics (injected with learned Director Taste preferences), and calibrated `gemini-decision-1` gating. |
| [`pipeline/`](pipeline/README.md) | End-to-end 9:16 J-drama generation & surgical repair engine: word-boundary cast matching & `k0`–`k4` keyframes (`make_refs.py --only-kf`), 8s shots (`drama.py`), surgical repairs (`revoice.py`, `vedit.py`, `extend.py --trim-to`), Lyria score + FFmpeg ducking/gain, and burned-in captions/hooks. |
| [`worker/`](worker/) | Scale-to-zero Cloud Run Job (`shuden-render-worker`) executing full rendering, 4-stage evaluation, and surgical repair steps (`revoice_take`, `vedit_take`, `trim_extend_take`, `post_process`) against GCS. |
| [`infra/`](infra/README.md) | GCP infrastructure overview, 10-table BigQuery schema (`production_tasks`, `taste_preferences`, `youtube_analytics`), Cloud Build GitOps triggers, Secure Source Manager mirroring, and CodeMender security scanning. |
| [`docs/architecture.md`](docs/architecture.md) | Living v3 architecture specification detailing autonomous loops, surgical repair routing, monotonic quality guards, durable checkpointing, and closed-loop memory. |

---

## Design Principles

- **Autonomous end-to-end production with a strict human `FINAL_GATE`:** The factory autonomously validates keyframes, renders and repairs 4 shots in parallel, mixes music, self-heals the stitched cut, and queues episodes overnight—stopping strictly at `FINAL_GATE` before publishing to YouTube Shorts.
- **Diagnostic surgical repair over blind re-rendering:** Failed keyframes regenerate only `first_bad..k4`, failed shots route to `revoice_take`, `vedit_take`, `trim_extend_take`, or `rewrite_and_rerender` (`max_iterations=5`), and episode-level audio/pacing issues self-heal via `finishing_director` with automatic GCS rollback if score regresses.
- **Evidence-grounded QA:** `video_eval` grounds every verdict in deterministic frame/audio telemetry, high-FPS mouth-crop strips, verbatim transcription, and calibrated `gemini-decision-1` hard gates.
- **Closed-loop continuity, taste & audience memory:** Approved cuts automatically update the Season Continuity Bible, capture implicit/explicit Director Taste preferences (`use_take`, `post_process`, `redo_*`), and feed live `@shuden.stories` YouTube retention insights back into Writers' Room ideation and QA rubrics.
