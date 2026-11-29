# Shuden Stories — Agent Factory Architecture

> **Status:** Living Design Document (v2)  
> **GCP Project ID:** `shuden-stories`  
> **Primary Region:** `asia-southeast1` (Vertex AI media models on `global`)  
> **Target First Factory Season:** Season 5 (with existing `portraits/final/` and S1–S4 assets migrated to GCS)

---

## 1. Overview & Design Principles

The **Shuden Stories Agent Factory** automates the end-to-end production of **終電 Last Train Stories** episodes (4 shots × 8 s, 9:16, 1080p, Japanese audio + burned-in English captions) while keeping you in control at high-leverage creative gates.

### Core Principles
1. **Right-size each agent's runtime.**  
   Use **`antigravity-preview-09-2026`** only where a full coding/Git sandbox shines (**Showrunner / Writer**). Run the **Orchestrator, Director/Casting, and QA/Critic** on **Vertex AI Agent Engine Runtime (ADK)** inside GCP project `shuden-stories` for native IAM, direct `gs://` multimodal inspection (zero media egress), managed sessions, and Cloud Trace observability.
2. **Separate agent reasoning from heavy media compute.**  
   Heavy `ffmpeg` processing and long-running Vertex AI media calls (Omni, Nano Banana, Lyria, TTS) run in stateless **Cloud Run Jobs** that scale to zero.
3. **Three clean stores for three data types.**  
   - **GitHub + Secure Source Manager:** Source code, `seasons/*.py`, and locked `episodes/*.json`.
   - **BigQuery (`shuden_stories` dataset):** Structured storyline bible, characters, episode beats, shot retry logs, and QA/viewer-review metrics.
   - **GCS Bucket:** Large media (`portraits/`, `refs/`, `output/`, `final/`).
4. **Bounded autonomy with human creative gates.**  
   An ADK `LoopAgent` enforces a **retry cap of 5** per shot/step. Creative approvals (script, opening ref, music pick, final cut) and escalated retries surface in a **lightweight Cloud Run Web UI**.

---

## 2. Locked Architectural Decisions

| Area | Decision |
|---|---|
| **GCP Project & Region** | Project **`shuden-stories`**, primary region **`asia-southeast1`** (Vertex AI media models on `global`). |
| **Source of Truth & Security** | **GitHub** (`github.com/zhenyangbai/shuden-stories`) is primary; mirrored into **Secure Source Manager (SSM)** (`us-central1`) to drive **Cloud Build** and **Code Mender**. |
| **Agent Runtimes (Hybrid)** | **`antigravity-preview-09-2026`** for **Showrunner / Writer** (coding & PR sandbox); **Vertex AI Agent Engine Runtime (ADK)** for **Orchestrator**, **Director / Casting**, and **QA / Critic**; **Code Mender** for continuous security patching. |
| **Media Compute** | **Cloud Run Jobs** (containerized `pipeline/` + Python 3.12 + `ffmpeg`), invoked directly by Agent Engine via IAM and optionally via a **Cloud Run MCP Server** for `antigravity-preview-09-2026` / IDE access. |
| **Storyline & Analytics Store** | **BigQuery** (`shuden-stories.shuden_stories` in `asia-southeast1`) for storyline bible, characters, episode beats, shot lineage, and QA / viewer-review metrics. |
| **Approval Surface** | **Lightweight Cloud Run Web UI** for reviewing scripts, previewing opening refs, auditioning music options, approving final cuts, and resolving escalated retries. |
| **Media Migration** | Upload existing `portraits/final/` and S1–S4 refs/finals to GCS; start fresh automated factory production with **Season 5**. |
| **Retry Guardrail** | **Retry cap = 5** per shot/step (`LoopAgent(max_iterations=5)`) before escalating to human review in the Web UI. |

---

## 3. System Topology

```mermaid
flowchart TD
  Human["You"] --> WebUI["Approval & Control Web UI (Cloud Run, asia-southeast1)"]
  WebUI <--> AE["Vertex AI Agent Engine Runtime — ADK (shuden-stories)"]

  subgraph AE_BOX["Vertex AI Agent Engine (ADK)"]
    Orch["Factory Orchestrator (SequentialAgent)"]
    Dir["Director / Casting Agent"]
    QA["QA / Critic Agent"]
    Orch --> Dir
    Dir <-->|"LoopAgent (max_iterations=5)"| QA
  end

  AE -->|"Interactions API (background=True)"| Show["Showrunner Agent (antigravity-preview-09-2026)"]
  Show -->|"Streamable HTTP MCP (optional)"| MCP["Pipeline MCP Server (Cloud Run Service)"]

  AE -->|"Direct IAM Dispatch"| Jobs["Render Workers (Cloud Run Jobs: pipeline/ + ffmpeg)"]
  MCP -->|"Dispatch"| Jobs

  Jobs --> Vertex["Vertex AI Media (Omni, Nano Banana, Lyria, TTS)"]
  QA -->|"Direct gs:// Multimodal Inspect"| Vertex
  Jobs <--> GCS["GCS Media Bucket (asia-southeast1)"]
  WebUI -->|"Signed URLs"| GCS

  AE <--> BQ["BigQuery: shuden_stories (Storyline, Cast, QA Metrics)"]
  Show <-->|"Story Bible & Past Scores"| BQ
  WebUI <--> BQ

  Show -->|"PRs: seasons/*.py, locked JSONs"| GH["GitHub (Primary: zhenyangbai/shuden-stories)"]
  GH -->|"Mirror"| SSM["Secure Source Manager (us-central1)"]
  CM["Code Mender (Security Agent)"] -->|"Scan & Patch PRs"| SSM
  SSM -->|"Cloud Build Triggers"| Jobs
  SSM -->|"Cloud Build Triggers"| MCP
```

---

## 4. Episode Production Lifecycle & Creative Gates

```mermaid
stateDiagram-v2
  [*] --> DRAFT: Showrunner queries BigQuery & writes seasons/s5_*.py
  DRAFT --> SCRIPT_GATE: PR opened + episode beats saved to BigQuery
  SCRIPT_GATE --> REFS: Approved in Web UI & merged
  REFS --> REF_GATE: Director triggers make_refs -> opening.png in GCS
  REF_GATE --> SHOTS: Opening ref approved in Web UI
  SHOTS --> QA_LOOP: ADK LoopAgent renders takes (--shots K --takes 3)
  QA_LOOP --> SHOTS: QA rejects & Director rewrites (retries <= 5)
  QA_LOOP --> ESCALATED: Retry cap (5) reached
  ESCALATED --> SHOTS: Human guidance / prompt override in Web UI
  QA_LOOP --> MUSIC: All 4 shots picked & logged to BigQuery
  MUSIC --> MUSIC_GATE: musicopts audio previews in Web UI
  MUSIC_GATE --> FINALIZE: User picks track in Web UI
  FINALIZE --> FINAL_GATE: Assemble + hook + viewer_review -> BigQuery
  FINAL_GATE --> LOCKED: series.py lock + PR merged + FINAL/ in GCS
  LOCKED --> [*]
```

### Creative Gates in the Cloud Run Web UI
1. **Script Gate (`SCRIPT_GATE`):** View storyline beats (from BigQuery), Japanese dialogue, English captions, and hook text alongside the GitHub PR diff; approve or request revisions.
2. **Opening Reference Gate (`REF_GATE`):** Inspect `opening.png` (and any `refs_switch` frames) via signed GCS URLs; approve or ask Director to run `editref`.
3. **Music Gate (`MUSIC_GATE`):** Audition Lyria `opt_*.mp3` previews inline and pick the winning track + volume.
4. **Final Cut Gate (`FINAL_GATE`):** Watch `<ep>_hook.mp4` with `viewer_review.py` scores (`hook_avg`, `overall_avg`, `median_swipe_s`) and `gemini_review.json` verdict; approve to lock.
5. **Escalation View (`ESCALATED`):** Shown only when a shot hits the **5-retry cap**, displaying frame strips, `lipcheck.sh` mouth crops, and QA failure reasons from BigQuery/GCS so you can pick a take manually or override the prompt.

---

## 5. Agent Roster & Runtime Mapping

| Agent | Runtime | Inputs | Outputs / Actions |
|---|---|---|---|
| **Showrunner / Writer** | **`antigravity-preview-09-2026`** (forked custom agent) | `github.com/zhenyangbai/shuden-stories`, `pipeline/series.py`, BigQuery `seasons`/`characters`/`qa_runs` | Writes `seasons/s5_*.py`, runs `series.py` to emit `episodes/*.json`, updates BigQuery storyline tables, opens PRs on GitHub |
| **Factory Orchestrator** | **Vertex AI Agent Engine (ADK `SequentialAgent`)** | Episode state (BigQuery / Agent Engine session), Web UI gate decisions | Advances episodes through states, invokes Showrunner via Interactions API, runs Director ↔ QA `LoopAgent`, pauses at creative gates |
| **Director / Casting** | **Vertex AI Agent Engine (ADK)** | Episode JSON, BigQuery `characters`, `portraits/final/`, QA rejection hints | Triggers `make_refs` / `editref` / `render_takes` Cloud Run Jobs via IAM; rewrites shot prompts using house rules (`LIPS_SILENT`, `NOBODY_ELSE`, `DOORS_SHUT`) |
| **QA / Critic** | **Vertex AI Agent Engine (ADK)** | Direct `gs://` take videos, `lipcheck.sh` sheets, `dirs.py` output, `gemini_review.json`, `viewer_review` `summary.json` | Verifies frame counts (`192 × shots`), lip sync, continuity, scenery direction, and swipe scores; logs metrics to BigQuery `qa_runs`; picks winning take or returns structured rejection reason |
| **Code Mender** | **Google Cloud Security Agent** (on SSM) | Mirrored repo in Secure Source Manager (`pipeline/`, `agents/`, `mcp_server/`, `web_ui/`, Dockerfiles) | Continuously detects security vulnerabilities and unsafe patterns (e.g., subprocess/shell handling, dependency CVEs), generates tested patches, and opens review PRs |

---

## 6. BigQuery Storyline & Production Schema (`shuden-stories.shuden_stories`)

Stored in `asia-southeast1` so both agents (Showrunner, Director, QA) and the Cloud Run Web UI share one queryable source of truth for narrative continuity and quality analytics.

| Table | Purpose | Key Columns |
|---|---|---|
| `seasons` | Season-level bible & arc | `season_code`, `title`, `tag_label`, `theme`, `arc_summary`, `default_music`, `status`, `created_at` |
| `characters` | Cast continuity bible | `character_id`, `name`, `season_codes`, `age`, `visual_description`, `voice_profile`, `portrait_gcs_uri`, `relationships_json` |
| `episodes` | Episode storyline & state | `episode_id`, `season_code`, `ep_number`, `slug`, `title`, `synopsis`, `location`, `hook_text`, `state`, `pr_url`, `music_pick`, `final_gcs_uri`, `updated_at` |
| `shots` | Per-shot script & lineage | `episode_id`, `shot_number`, `action_prompt`, `speaker`, `japanese_line`, `english_caption`, `rules_applied`, `retry_count`, `winning_take_gcs_uri`, `status` |
| `qa_runs` | Take & final review telemetry | `run_id`, `episode_id`, `shot_number`, `take_gcs_uri`, `review_type` (`take_qa` \| `gemini_review` \| `viewer_review`), `score_out_of_10`, `hook_avg`, `median_swipe_s`, `decision`, `issues_json`, `created_at` |

---

## 7. Render Worker & Pipeline MCP Contract

Heavy media operations run as **Cloud Run Jobs** (`worker/Dockerfile`: `python:3.12-slim` + `ffmpeg` + `pipeline/requirements.txt`). Agent Engine agents dispatch jobs directly via GCP IAM; the thin **Pipeline MCP Server** (Cloud Run Service, Streamable HTTP) exposes the same operations to `antigravity-preview-09-2026` and local IDE/CLI workflows:

| Operation / Tool | Underlying `pipeline/` Command | Key Outputs in GCS |
|---|---|---|
| `make_refs(season, episodes)` | `python make_refs.py sN M ...` | `refs/<season>/<ep>/opening.png` (+ switch refs) |
| `edit_ref(src_uri, dest_uri, instruction)` | `python make_refs.py editref ...` | Updated reference `.png` |
| `render_takes(episode_json, shot, takes=3)` | `python drama.py <ep>.json --shots K --takes 3` | `output/<ep>/takes/shotKK_take{1..3}.mp4` |
| `inspect_take(take_uri, episode_json)` | `scripts/lipcheck.sh` + `dirs.py` + `review.py` | Mouth-crop sheet `.jpg`, pole directions, `gemini_review.json` |
| `select_take(episode_json, shot, take_uri)` | Copy winning take → `shotKK.mp4` | `output/<ep>/shotKK.mp4` |
| `generate_music_options(episode_json)` | `python make_refs.py musicopts <ep>.json` | `output/<ep>/music_options/opt_*.mp3` |
| `assemble_and_hook(episode_json, music_pick)` | `drama.py` + `hook.py` + `viewer_review.py` | `<ep>_hook.mp4`, `.srt`, `viewer_review/summary.json` |
| `lock_episode(episode_json)` | `python series.py lock <ep>.json` | `episode_locked.json` + copy to `final/<season>/` |

---

## 8. Source Control, Security & CI/CD (GitHub + SSM + Code Mender)

1. **GitHub Primary:** All human and Showrunner agent development targets `https://github.com/zhenyangbai/shuden-stories` with branch protection on `main`.
2. **Mirror into Secure Source Manager (`us-central1`):** Commits/branches on GitHub mirror automatically into SSM (`shuden-ssm`) inside GCP project `shuden-stories`.
3. **Cloud Build Triggers (from SSM):**
   - Changes under `pipeline/` or `worker/` rebuild the **Render Worker** image and update the Cloud Run Job.
   - Changes under `agents/` deploy updated ADK agents to **Vertex AI Agent Engine Runtime**.
   - Changes under `mcp_server/` or `web_ui/` rebuild and deploy the respective Cloud Run Services in `asia-southeast1`.
4. **Code Mender Loop:**
   - Code Mender continuously audits the mirrored SSM repository (Python deps, Dockerfiles, `ffmpeg`/shell handling in `pipeline/` and `scripts/`).
   - Verified fix PRs are reviewed by you and synced back to GitHub `main`, triggering a clean Cloud Build redeploy.

---

## 9. GCS Storage Layout (`gs://shuden-stories-media`, `asia-southeast1`)

```text
gs://shuden-stories-media/
├── portraits/
│   └── final/                       # Migrated existing character portraits + S5 cast
├── refs/
│   ├── s1..s4/                      # Migrated existing reference frames
│   └── s5/
│       └── s5e01/opening.png        # Season 5 opening & switch refs
├── output/
│   └── lasttrain_s5e01_<slug>/
│       ├── takes/                   # shot01_take1.mp4 .. shot04_take3.mp4
│       ├── qa/                      # lipcheck sheets, gemini_review.json, dirs logs
│       ├── music_options/           # Lyria previews (opt_A.mp3, opt_B.mp3, ...)
│       ├── shot01.mp4 .. shot04.mp4
│       ├── episode_locked.json
│       └── lasttrain_s5e01_<slug>_hook.mp4
└── final/
    ├── s1..s4/                      # Migrated shipped finals (.mp4 + .srt)
    └── s5/                          # Shipped Season 5 finals (.mp4 + .srt)
```

---

## 10. Phased Implementation Roadmap

### Phase 1 — GCP Foundation, BigQuery Schema, GCS Migration & Render Worker
- Configure GCP project `shuden-stories` (`asia-southeast1`): enable Vertex AI, Agent Engine, Cloud Run, Cloud Build, Secure Source Manager, BigQuery, and GCS APIs.
- Provision `gs://shuden-stories-media` (`asia-southeast1`) and upload existing `portraits/final/`, S1–S4 refs, and shipped finals.
- Create BigQuery dataset `shuden_stories` (`asia-southeast1`) and tables (`seasons`, `characters`, `episodes`, `shots`, `qa_runs`), backfilling S1–S4 storyline metadata from `pipeline/seasons/*.py`.
- Build `worker/Dockerfile` (`python:3.12-slim` + `ffmpeg`) + GCS sync wrapper and validate a test Cloud Run Job execution.

### Phase 2 — Secure Source Manager, Cloud Build, Code Mender & MCP Server
- Set up GitHub → Secure Source Manager mirroring in `asia-southeast1`, Cloud Build triggers, and Code Mender repository onboarding.
- Build and deploy the **Pipeline MCP Server** (Cloud Run Service) exposing the Section 7 tool contract.

### Phase 3 — Agent Engine (ADK), Showrunner (`antigravity-preview-09-2026`) & Web UI
- Deploy **Orchestrator**, **Director/Casting**, and **QA/Critic** (with `LoopAgent(max_iterations=5)`) to **Vertex AI Agent Engine Runtime** connected to BigQuery, GCS, and Cloud Run Jobs.
- Register the forked **Showrunner** custom agent on **`antigravity-preview-09-2026`**.
- Build and deploy the **lightweight Cloud Run Web UI** for creative gates and escalation review.
- Produce the first end-to-end automated episode for **Season 5**.
