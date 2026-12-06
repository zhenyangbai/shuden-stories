# Shuden Stories — Showcase, Live Studio & Autonomous Control UI (`web_ui/`)

A FastAPI + zero-dependency HTML/CSS/JS web application serving as both the **public cinema showcase** for **終電 Shuden Stories** and the **Autonomous Agent Factory live studio & `FINAL_GATE` control surface**.

## Surfaces

- **Seasons Showcase & 9:16 Shorts Player:** Presents all seasons with 16:9 key art, cast profiles, and an edge-to-edge **9:16 vertical Shorts grid** alongside a scroll-snapping **Vertical Feed** theater mode.
- **Live Autonomous Production Studio & Season Queue:** Streams parallel 4-shot production over SSE with multi-run `<select>` switching, Art Director `k0`–`k4` critic & versioned keyframe set selector, live surgical repair badges (`revoice`, `vedit`, `trim+extend`, `rewrite`), self-healing Finishing Director status, and a collapsible **Autonomous Season Queue** drawer for bounded-concurrency unattended season runs.
- **Human `FINAL_GATE` & YouTube Shorts Publisher:** Keeps final release strictly human-approved, supporting non-destructive FFmpeg `post_process` audio ducking/gain adjustments, 1-click YouTube Shorts upload with custom `9:16` Reel Cover (`thumbnails.set` retry backoff), and `@shuden.stories` YouTube Analytics retention sync.
- **Interactive 4-Stage Video Evaluator:** Streams live SSE progress from `video_eval` on any episode or take—displaying calibrated scores, hard-gate probabilities, clickable timestamped issues, and visual evidence strips.
- **Writers' Room (Closed-Loop Agent Ideation):** Streams multi-agent season pitches grounded in the Season Continuity Guide, learned Director Taste preferences, and YouTube Audience retention insights.
- **Interactive Architecture Explorer:** Visualizes the Autonomous Closed-Loop Pipeline and 4-tier Google Cloud topology across Control, Agents, Compute, and Data tiers.

## Module Layout

- `app.py` — FastAPI routes, SSE streaming endpoints, Season Queue & Memory APIs, taste capture hooks, and Range-capable media proxy.
- `production_broadcast.py` — Multi-run SSE broadcast hub with incremental GCS checkpointing and cross-instance active run discovery.
- `services.py` — BigQuery queries, GCS signed URL generation, `FINAL_GATE` Continuity Guide lock hook, and asset management.
- `youtube_publisher.py` — OAuth YouTube Shorts uploader, custom 9:16 Reel Cover setter, and YouTube Analytics → BigQuery/GCS sync.
- `ideation.py` — Streaming Writers' Room pitch generation (`gemini-4-neon`) + visual concept rendering (`gemini-nano-banana-2.1`) injected with Director Taste & YouTube Audience insights.
- `static/index.html` — Single-file frontend built with modern CSS (`light-dark()`, `aspect-ratio`, container queries, native `<dialog>`, scroll-snap).
