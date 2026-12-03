# Shuden Stories — Showcase & Control Web UI (`web_ui/`)

A FastAPI + zero-dependency HTML/CSS/JS web application serving as both the **public-style cinema showcase** for **終電 Shuden Stories** and the **live Agent Factory demo & creative-gate control surface**.

## Surfaces

- **Seasons Showcase & 9:16 Shorts Player:** Presents all seasons with 16:9 key art, cast profiles, and an edge-to-edge **9:16 vertical Shorts grid** alongside a scroll-snapping **Vertical Feed** theater mode. Styled with a nocturnal ink and lantern-amber palette and `Shippori Mincho` display typography to match the series' late-night railway aesthetic.
- **Interactive 4-Stage Video Evaluator:** Streams live SSE progress from `video_eval` on any shipped episode or GCS take—displaying calibrated scores, hard-gate pass/fail probabilities, clickable timestamped issues, rewrite instructions, and high-FPS visual evidence strips.
- **Writers' Room (Live Agent Ideation):** Streams a multi-agent season pitch pipeline in real time over SSE—Continuity Archivist (BigQuery lookup) → Showrunner (`gemini-4-neon`) → Canon Checker → Art Director (`gemini-nano-banana-2.1` character portraits & 9:16 set stills) → BigQuery Publisher.
- **Interactive Architecture Explorer:** Visualizes the Google Cloud topology across Control, Agents, Compute, and Data tiers.
- **Creative Gate Approvals:** Connects to BigQuery (`shuden_stories`) and GCS signed/proxied media streams to review `SCRIPT_GATE`, `REF_GATE`, `MUSIC_GATE`, `FINAL_GATE`, and `ESCALATED` episodes.

## Module Layout

- `app.py` — FastAPI routes, SSE streaming endpoints, and authenticated Range-capable media proxy.
- `services.py` — BigQuery queries for seasons, episodes, creative gates, and `video_eval` telemetry, plus GCS signed URL generation.
- `ideation.py` — Streaming Writers' Room pitch generation, iterative refinement (`gemini-4-neon`), visual concept rendering (`gemini-nano-banana-2.1`), and BigQuery persistence.
- `static/index.html` — Single-file frontend with modern CSS (`light-dark()`, `aspect-ratio`, container queries, native `<dialog>`, scroll-snap).
