"""Self-Healing Episode Finishing Director (Phase 3).

Inspects the full-episode 4-stage `final_eval` report BEFORE promoting to `FINAL_GATE`.
When `final_eval` flags an actionable episode-level issue (audio mix/background noise,
music clash, hook readability, or a single culprit shot/boundary cut), plans a bounded
autonomous finishing pass (`post_process_mix`, `redo_music`, or `repair_single_shot`)
with a strict monotonic quality guard so episode quality can only improve.
"""
from __future__ import annotations

import json
import re
from typing import Any, Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .config import DIRECTOR_MODEL, PROJECT_ID

FinishingActionType = Literal[
    "accept_for_gate",
    "post_process_mix",
    "redo_music",
    "repair_single_shot",
]


class FinishingActionPlan(BaseModel):
    action: FinishingActionType = "accept_for_gate"
    rationale: str = ""
    post_process_note: str = ""
    music_note: str = ""
    culprit_shot: int | None = None
    shot_repair_mode: Literal["vedit", "rerender"] = "vedit"
    shot_instruction: str = ""
    hook_text_override: str = ""
    rules_flagged: list[str] = Field(default_factory=list)


def _extract_json(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.S)
    if m:
        raw = m.group(1)
    else:
        s, e = raw.find("{"), raw.rfind("}")
        if s != -1 and e > s:
            raw = raw[s : e + 1]
    return json.loads(raw)


def plan_finishing_action(
    *,
    ep_spec: dict[str, Any],
    final_eval: dict[str, Any],
    shot_summaries: list[dict[str, Any]] | None = None,
    music_summary: dict[str, Any] | None = None,
    pass_number: int = 1,
    already_tried_actions: list[str] | None = None,
    taste_notes: str = "",
    model: str | None = None,
) -> FinishingActionPlan:
    """Decide how (or whether) to self-heal an assembled episode before FINAL_GATE."""
    verdict = str(final_eval.get("verdict") or "PASS").upper()
    score = float(final_eval.get("overall_score_0_10") or 0.0)
    if verdict == "PASS" and score >= 7.4:
        return FinishingActionPlan(action="accept_for_gate", rationale=f"Episode passed final_eval ({score:.1f}/10).")

    issues = final_eval.get("top_issues") or final_eval.get("issues") or []
    instructions = final_eval.get("top_rewrite_instructions") or final_eval.get("rewrite_instructions") or []
    dim_scores = final_eval.get("dimension_scores") or {}
    rationale = str(final_eval.get("verdict_reason") or final_eval.get("rationale") or "")
    total_shots = len(ep_spec.get("shots") or []) or 4
    tried = set(already_tried_actions or [])

    allowed = ["accept_for_gate"]
    if "post_process_mix" not in tried:
        allowed.append("post_process_mix")
    if "redo_music" not in tried:
        allowed.append("redo_music")
    if "repair_single_shot" not in tried:
        allowed.append("repair_single_shot")

    if len(allowed) == 1:
        return FinishingActionPlan(action="accept_for_gate", rationale="All bounded finishing actions already attempted.")

    taste_block = f"\nHOUSE EDITORIAL TASTE PREFERENCES:\n{taste_notes.strip()}\n" if taste_notes.strip() else ""

    prompt = f"""You are the Autonomous Finishing Director for 終電 Shuden Stories (32s 4-shot 9:16 Japanese vertical drama).
The stitched episode just ran full-episode 4-stage `final_eval` and scored {score:.1f}/10 (`{verdict}`) on finishing pass {pass_number}.
Choose ONE bounded self-healing action from `{json.dumps(allowed)}` to fix the episode BEFORE presenting it to the human at FINAL_GATE:

ACTION GUIDE:
1. `post_process_mix` (FASTEST, ~10s, $0 video spend — PREFER FIRST for audio/hook/grade):
   - Choose when issues involve music drowning dialogue, loud background ambient/rain/tram noise, uneven shot loudness, muffled voice clarity, colour warmth/contrast, or opening hook wording.
   - Provide a clear natural-language DSP mix instruction in `post_process_note` (e.g. "duck music under spoken dialogue, reduce background ambient noise by 10dB, boost voice clarity, and lower music volume to 0.20").
2. `redo_music`:
   - Choose ONLY when the music track's genre, tempo, or emotional tone fundamentally clashes with the scene (not just volume). Provide `music_note`.
3. `repair_single_shot`:
   - Choose ONLY when ONE specific shot (`1`..`{total_shots}`, each ~8s: Shot 1=0–8s, Shot 2=8–16s, Shot 3=16–24s, Shot 4=24–32s) has a severe visual/acting/transition defect dragging down the whole episode.
   - Set `culprit_shot` (`1`..`{total_shots}`), `shot_repair_mode` (`"vedit"` for localized visual/mouth/extra fix, or `"rerender"` for full acting/camera re-shoot), and `shot_instruction`.
4. `accept_for_gate`:
   - Choose if all remaining issues are minor subjective viewer-persona preferences (`viewer_engagement` nitpicks with zero high/critical technical, visual, or audio flaws) so we don't waste compute chasing noise.

EPISODE CONTEXT:
- Title: {ep_spec.get("title", "")}
- Hook: {json.dumps(ep_spec.get("hook", ""), ensure_ascii=False)}
- Shot summaries: {json.dumps(shot_summaries or [], ensure_ascii=False)}
- Selected music: {json.dumps(music_summary or {}, ensure_ascii=False)}
- Already tried actions: {sorted(tried)}
- final_eval rationale: {rationale}
- dimension_scores: {json.dumps(dim_scores, ensure_ascii=False)}
- timestamped issues: {json.dumps(issues[:10], ensure_ascii=False)}
- rewrite instructions: {json.dumps(instructions, ensure_ascii=False)}{taste_block}

Reply ONLY with valid JSON:
{{
  "action": "one of {allowed}",
  "rationale": "One concise sentence explaining the root cause and chosen finishing fix.",
  "post_process_note": "Natural-language DSP/mix note if action == post_process_mix",
  "music_note": "Music direction note if action == redo_music",
  "culprit_shot": 3,
  "shot_repair_mode": "vedit|rerender",
  "shot_instruction": "Targeted shot fix if action == repair_single_shot"
}}"""

    try:
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
        resp = client.models.generate_content(
            model=model or DIRECTOR_MODEL,
            contents=[prompt],
            config=types.GenerateContentConfig(
                temperature=0.15,
                response_mime_type="application/json",
            ),
        )
        data = _extract_json(resp.text or "{}")
        raw_action = str(data.get("action") or "accept_for_gate").strip()
        action: FinishingActionType = raw_action if raw_action in allowed else "accept_for_gate"  # type: ignore[assignment]
        c_shot = data.get("culprit_shot")
        culprit = max(1, min(total_shots, int(c_shot))) if c_shot is not None else None
        mode_raw = str(data.get("shot_repair_mode") or "vedit").lower()
        s_mode: Literal["vedit", "rerender"] = "rerender" if mode_raw == "rerender" else "vedit"
        return FinishingActionPlan(
            action=action,
            rationale=str(data.get("rationale") or "Evaluated episode finishing options."),
            post_process_note=str(data.get("post_process_note") or ""),
            music_note=str(data.get("music_note") or ""),
            culprit_shot=culprit,
            shot_repair_mode=s_mode,
            shot_instruction=str(data.get("shot_instruction") or ""),
        )
    except Exception as exc:
        return FinishingActionPlan(action="accept_for_gate", rationale=f"Finishing planner skipped ({exc}).")
