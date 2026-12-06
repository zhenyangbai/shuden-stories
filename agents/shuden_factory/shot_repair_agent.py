"""Diagnostic Multi-Tool Shot Repair Agent (Phase 2).

Replaces single-hammer prompt rewriting with root-cause diagnosis across the full
`pipeline/` surgical toolbelt:
- `revoice_take` (`revoice.py`): visuals strong, defect isolated to spoken line / TTS timing
- `trim_extend_take` (`extend.py --trim-to`): first ~5.5s+ clean, high defect isolated to tail
- `vedit_take` (`vedit.py`): performance/camera locked, localized visual/prop/extra defect
- `regen_keyframe_and_render` (`make_refs.py --only-kf`): defect caused by bad endpoint keyframe
- `rewrite_prompt_and_render` (`director_rewriter.py`): general acting/blocking/camera failure
"""
from __future__ import annotations

import json
import re
from typing import Any, Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .config import DIRECTOR_MODEL, PROJECT_ID
from .director_rewriter import ShotRewritePatch, rewrite_shot_prompt

RepairToolName = Literal[
    "revoice_take",
    "trim_extend_take",
    "vedit_take",
    "regen_keyframe_and_render",
    "rewrite_prompt_and_render",
]

TOOL_BADGES: dict[str, str] = {
    "revoice_take": "🎙 Revoice Take",
    "trim_extend_take": "✂️ Trim + Extend",
    "vedit_take": "🪄 Omni Video Edit",
    "regen_keyframe_and_render": "🖼 Keyframe Fix + Render",
    "rewrite_prompt_and_render": "✍️ Prompt Rewrite",
}


class ShotRepairPlan(BaseModel):
    tool: RepairToolName = "rewrite_prompt_and_render"
    badge: str = "✍️ Prompt Rewrite"
    rationale: str = ""
    instruction: str = ""
    trim_s: float = Field(default=5.8, ge=2.5, le=7.0)
    target_keyframe: int | None = None
    source_take_uri: str = ""
    rewrite_patch: ShotRewritePatch | None = None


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


def plan_shot_repair(
    *,
    shot_number: int,
    total_shots: int,
    current_shot: dict[str, Any],
    eval_result: dict[str, Any] | None,
    candidate_take_uri: str = "",
    candidate_score: float = 0.0,
    human_note: str = "",
    attempt: int = 1,
    allow_surgical_media_tools: bool = True,
    allow_keyframe_regen: bool = True,
    taste_notes: str = "",
    model: str | None = None,
) -> ShotRepairPlan:
    """Diagnose the shot's QA failure mode and select the highest-precision repair tool."""
    eval_result = eval_result or {}
    issues = eval_result.get("top_issues") or []
    instructions = eval_result.get("top_rewrite_instructions") or []
    rationale = str(eval_result.get("rationale") or "")
    ranking = eval_result.get("ranking") or []
    top_rank = ranking[0] if ranking and isinstance(ranking[0], dict) else {}
    dim_scores = top_rank.get("dimension_scores") or eval_result.get("dimension_scores") or {}

    has_spoken_line = bool(str(current_shot.get("line") or "").strip()) and not bool(current_shot.get("mute"))

    # If surgical media tools aren't available on the backend (e.g. unit test FakeBackend) or no candidate video exists,
    # go straight to prompt rewrite.
    if not allow_surgical_media_tools or not candidate_take_uri:
        patch = rewrite_shot_prompt(
            shot_number=shot_number,
            current_shot=current_shot,
            eval_result=eval_result,
            human_note=human_note,
            attempt=attempt,
            model=model,
        )
        return ShotRepairPlan(
            tool="rewrite_prompt_and_render",
            badge=TOOL_BADGES["rewrite_prompt_and_render"],
            rationale=patch.change_summary,
            instruction=patch.revised_prompt,
            source_take_uri=candidate_take_uri,
            rewrite_patch=patch,
        )

    allowed_tools = ["rewrite_prompt_and_render", "vedit_take", "trim_extend_take"]
    if has_spoken_line:
        allowed_tools.append("revoice_take")
    if allow_keyframe_regen:
        allowed_tools.append("regen_keyframe_and_render")

    taste_block = f"\nHOUSE EDITORIAL TASTE PREFERENCES:\n{taste_notes.strip()}\n" if taste_notes.strip() else ""

    prompt = f"""You are the Lead Diagnostic Repair Agent for 終電 Shuden Stories (9:16 live-action vertical drama, 8-second takes).
Shot {shot_number} of {total_shots} scored {candidate_score:.1f}/10 on attempt {attempt}.
Instead of blindly throwing away a good visual take, diagnose the exact root cause and select the single best repair tool from:
{json.dumps(allowed_tools)}

TOOL SELECTION GUIDE (PREFER SURGICAL TOOLS OVER FULL RE-RENDERS WHENEVER VISUAL STAGING WORKS):
1. `revoice_take`: Choose when `has_spoken_line` is true, camera/visuals have ZERO critical/high `visual_physics` defects (`candidate_score >= 5.5`), and the failure is mispronounced/wrong spoken Japanese words (e.g., wrong kanji reading, muffled syllable, extra particle) while lips already moved at the right window.
2. `trim_extend_take`: Choose when `0.0s` through `~5.0s+` of the take is clean, and ALL high/critical defects occur near the tail (`start_s >= 4.8`, e.g., sudden jump cut, snap-back, extra walking in at 6.5s, mouth opening at 7.2s, or ending pose drift). Set `trim_s` (`4.5`–`6.8`) ~0.3s before the defect starts!
3. `vedit_take`: Choose when camera framing and core character blocking work (`candidate_score >= 5.5`, no mid-shot jump cut), and the defect is a localized visual issue that Gemini Omni video-to-video edit can fix cleanly while keeping everything else identical (e.g., remove an unscripted prop/can in someone's hand, erase a background extra, keep a silent character's mouth closed, fix a gaze direction). Keep `instruction` short and direct, ending with "Keep everything else the same."
4. `regen_keyframe_and_render`: Choose when an issue stems from a flawed or physically awkward starting/ending keyframe (`k{shot_number - 1}` or `k{shot_number}`), OR on `attempt >= 2` if `shuden_frame_endpoints` failed because the ending keyframe pose/scenery cannot be smoothly reached in 8 seconds. Set `target_keyframe` (`{shot_number - 1}` or `{shot_number}`) and describe the keyframe fix in `instruction`.
5. `rewrite_prompt_and_render`: Choose ONLY when broad multi-second acting, camera stability, or whole-clip blocking failed across `0–5s` and cannot be fixed surgically.

CONTEXT:
- has_spoken_line: {has_spoken_line}
- candidate_score: {candidate_score:.2f}
- dimension_scores: {json.dumps(dim_scores, ensure_ascii=False)}
- current_shot: {json.dumps(current_shot, ensure_ascii=False)}
- qa_rationale: {rationale}
- qa_issues: {json.dumps(issues[:8], ensure_ascii=False)}
- qa_rewrite_instructions: {json.dumps(instructions, ensure_ascii=False)}
- human_director_note: {human_note or "(none)"}{taste_block}

Reply ONLY with valid JSON:
{{
  "tool": "one of {allowed_tools}",
  "rationale": "One concise sentence explaining why this tool is optimal for this failure mode.",
  "instruction": "Targeted edit/keyframe instruction (required for vedit_take and regen_keyframe_and_render).",
  "trim_s": 5.8,
  "target_keyframe": {shot_number}
}}"""

    chosen_tool: RepairToolName = "rewrite_prompt_and_render"
    plan_rationale = ""
    instruction = ""
    trim_s = 5.8
    target_kf: int | None = None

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
        raw_tool = str(data.get("tool") or "rewrite_prompt_and_render").strip()
        if raw_tool in allowed_tools:
            chosen_tool = raw_tool  # type: ignore[assignment]
        plan_rationale = str(data.get("rationale") or "")
        instruction = str(data.get("instruction") or "")
        if data.get("trim_s") is not None:
            trim_s = max(2.5, min(7.0, float(data["trim_s"])))
        if data.get("target_keyframe") is not None:
            target_kf = max(0, min(total_shots, int(data["target_keyframe"])))
    except Exception:
        chosen_tool = "rewrite_prompt_and_render"

    rewrite_patch: ShotRewritePatch | None = None
    if chosen_tool in {"rewrite_prompt_and_render", "regen_keyframe_and_render"}:
        rewrite_patch = rewrite_shot_prompt(
            shot_number=shot_number,
            current_shot=current_shot,
            eval_result=eval_result,
            human_note=human_note,
            attempt=attempt,
            model=model,
        )
        if not plan_rationale:
            plan_rationale = rewrite_patch.change_summary

    return ShotRepairPlan(
        tool=chosen_tool,
        badge=TOOL_BADGES.get(chosen_tool, "✍️ Prompt Rewrite"),
        rationale=plan_rationale or "Selected optimal repair strategy.",
        instruction=instruction or (rewrite_patch.revised_prompt if rewrite_patch else ""),
        trim_s=trim_s,
        target_keyframe=target_kf if target_kf is not None else shot_number,
        source_take_uri=candidate_take_uri,
        rewrite_patch=rewrite_patch,
    )
