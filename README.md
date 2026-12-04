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

Shuden Stories is built around **Antigravity** and **Gemini 4 Neon (`gemini-4-neon`)** as the primary reasoning and orchestration model, backed by Vertex AI media models and serverless Google Cloud infrastructure.

```mermaid
flowchart TB
  subgraph UI["Showcase & Control Surface (Cloud Run · IAP)"]
    Web["Web UI — Shorts Showcase · Video Evaluator · Writers' Room · Architecture"]
  end

  subgraph Agents["Multi-Agent Orchestration"]
    AE["Vertex AI Agent Engine (ADK)<br/>Orchestrator · Director · QA Critic (Gemini 4 Neon)<br/>Bounded 5-Retry LoopAgent"]
    SR["Showrunner & Writers' Room<br/>Antigravity (antigravity-preview-09-2026) + Gemini 4 Neon"]
    VE["4-Stage Video Evaluation Engine (video_eval)<br/>ffmpeg Signals · ASR · Gemini 4 Critics · Decision-1"]
  end

  subgraph Compute["Serverless Media Compute & Models"]
    Job["Cloud Run Render Worker (Scale-to-0)<br/>pipeline/ + ffmpeg"]
    Models["Vertex AI Models (global)<br/>Gemini 4 Neon · Omni 1.2 Flash · Nano Banana 2.1<br/>Lyria · Gemini TTS · Transcribe · Decision-1"]
  end

  subgraph Data["Narrative Bible, Media Lake & GitOps"]
    BQ["BigQuery — seasons, characters, episodes, shots, qa_runs, video_eval_*"]
    GCS["Cloud Storage — key art, portraits, refs, takes, scores, finals"]
    Git["GitHub → Secure Source Manager + CodeMender"]
  end

  Web --> AE
  Web --> SR
  Web --> VE
  AE --> VE
  AE --> Job
  Job --> Models
  SR --> Git
  AE --> BQ
  Job --> GCS
  Web --> BQ
  Web --> GCS
```

See [`docs/architecture.md`](docs/architecture.md) for the full technical design document.

---

## Key Components

| Directory | Role |
|---|---|
| [`web_ui/`](web_ui/README.md) | Cinema-styled FastAPI + vanilla HTML/CSS/JS showcase featuring a 9:16 Shorts grid & vertical feed, interactive 4-stage Video Evaluator, live SSE Writers' Room ideation studio, and interactive Architecture explorer. |
| [`agents/`](agents/README.md) | Vertex AI Agent Engine (ADK) multi-agent package (`shuden_factory`) powered by **Gemini 4 Neon**, enforcing bounded Director ↔ QA retry loops (5-retry cap) and human creative gates. |
| [`video_eval/`](video_eval/) | 4-stage evidence-grounded video evaluation engine combining deterministic `ffmpeg`/`ffprobe` signals, verbatim ASR (`gemini-3.5-transcribe`), parallel Gemini 4 multimodal critics, and calibrated `gemini-decision-1` gating. |
| [`pipeline/`](pipeline/README.md) | End-to-end 9:16 J-drama generation engine: character casting & portraits (`gemini-nano-banana-2.1`), chained 8-second shots (`gemini-omni-1.2-flash`), inner-voice narration (Gemini TTS), original scores (Lyria), and burned-in captions/hooks. |
| [`worker/`](worker/) | Containerized Cloud Run Job (`shuden-render-worker`) that syncs assets from GCS, executes `pipeline/` and `video_eval/` stages on demand, and scales to zero when idle. |
| [`infra/`](infra/README.md) | GCP infrastructure overview, BigQuery narrative/telemetry schema, Cloud Build GitOps triggers, Secure Source Manager mirroring, and CodeMender security scanning. |
| [`docs/architecture.md`](docs/architecture.md) | Living architecture specification detailing agent boundaries, creative gates, storage layout, and observability. |

---

## Design Principles

- **Human-in-the-loop creative gates:** Agents automate script drafting, reference generation, multi-take rendering, QA inspection, and assembly, while pausing at `SCRIPT_GATE`, `REF_GATE`, `MUSIC_GATE`, and `FINAL_GATE` for creative sign-off.
- **Bounded autonomy:** Shot production runs inside a `LoopAgent(max_iterations=5)` so failed takes trigger targeted prompt rewrites rather than runaway retries, escalating to the Web UI if the cap is reached.
- **Evidence-grounded QA:** Rather than relying on single-pass LLM opinions, `video_eval` grounds every verdict in deterministic frame/audio telemetry, high-FPS mouth-crop strips, verbatim transcription, and calibrated hard gates.
- **Visual & narrative continuity:** Character portraits, wardrobes, opening/switch reference frames, and locked episode specs are versioned in Git and indexed in BigQuery so every episode feels part of the same world.
