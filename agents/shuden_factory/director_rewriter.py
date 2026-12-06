"""Gemini 4 Neon Director Shot Rewriter for bounded in-loop shot retries.

Takes the current shot spec, video_eval issues & rewrite instructions, and optional
human feedback, and returns a minimal targeted patch for `patch_shot_prompt`.
"""
from __future__ import annotations

import json
import re
from typing import Any

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .config import DIRECTOR_MODEL, PROJECT_ID


HOUSE_RULES = {
    "NOBODY_ELSE": (
        "NOBODY ELSE in frame: completely empty background with zero pedestrians, "
        "extras, silhouettes, or partial figures at the frame edges."
    ),
    "DOORS_SHUT": (
        "Train/tram doors remain completely CLOSED while moving; doors only open when "
        "fully stopped at a platform."
    ),
    "FIXED_CAMERA": (
        "FIXED CAMERA: locked-off, eye-level shot matching the opening reference framing "
        "with zero pan, tilt, orbit, reframing, or scene cut."
    ),
}


class ShotRewritePatch(BaseModel):
    revised_prompt: str
    revised_audio: str = ""
    mute: bool | None = None
    rules_applied: list[str] = Field(default_factory=list)
    rewrite_focus: str = ""
    change_summary: str = ""


def _extract_json(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.S)
    if m:
        raw = m.group(1)
    else:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            raw = raw[start : end + 1]
    return json.loads(raw)


def rewrite_shot_prompt(
    *,
    shot_number: int,
    current_shot: dict[str, Any],
    eval_result: dict[str, Any] | None = None,
    human_note: str = "",
    attempt: int = 1,
    model: str | None = None,
) -> ShotRewritePatch:
    """Use Gemini 4 Neon to generate a targeted shot prompt rewrite from QA feedback."""
    issues = (eval_result or {}).get("top_issues") or []
    instructions = (eval_result or {}).get("top_rewrite_instructions") or []
    rationale = (eval_result or {}).get("rationale") or ""
    original_prompt = str(current_shot.get("_original_prompt") or current_shot.get("prompt") or "")
    has_locked_endpoints = bool(current_shot.get("first_frame") and current_shot.get("last_frame"))
    endpoint_note = (
        "\nCRITICAL KEYFRAME RULE: This shot renders between a locked `first_frame` and `last_frame` whose exterior "
        "scenery or character poses advance across the 8 seconds. NEVER instruct the vehicle or exterior background to "
        "be 'completely parked', 'motionless', or have 'zero exterior scrolling' — allow smooth, natural continuous motion "
        "connecting the starting frame to the ending frame!"
        if has_locked_endpoints
        else ""
    )

    prompt = f"""You are the Director for 終電 Shuden Stories (photorealistic 9:16 Japanese live-action vertical micro-dramas, 8-second shots on Gemini Omni 1.2 Flash).
Shot {shot_number} failed QA on attempt {attempt}. Produce a CONCISE, NATURAL, TARGETED rewrite of the shot prompt and audio instructions to fix the exact QA issues below while keeping the original dramatic beat intact.

STYLE & ANTI-BLOAT RULES:
- Keep `revised_prompt` crisp and natural (60–120 words max, matching ORIGINAL AUTHORED PROMPT's concise [0-2s] / [2-5s] / [5-8s] beat style). NEVER output a 200+ word wall of repetitive negative clauses or robotic acting directions ('statue-still', 'jaw clenched').
- Rewrite starting from the ORIGINAL AUTHORED PROMPT so previous failed rewrites do not accumulate bloat, adding ONLY the specific clarifications needed to solve the QA issues.
- Also provide `rewrite_focus`: a single imperative 1–2 sentence command (max 35 words) stating the #1 physical/framing/dialogue fix that will be placed at the VERY TOP of the video model prompt so it cannot be ignored.{endpoint_note}

ORIGINAL AUTHORED PROMPT:
{original_prompt}

CURRENT SHOT SPEC:
{json.dumps(current_shot, indent=2, ensure_ascii=False)}

QA CRITIC RATIONALE:
{rationale or "(none)"}

QA TIMESTAMPED ISSUES:
{json.dumps(issues[:8], indent=2, ensure_ascii=False)}

QA REWRITE INSTRUCTIONS:
{json.dumps(instructions, indent=2, ensure_ascii=False)}

HUMAN DIRECTOR NOTE:
{human_note or "(none)"}

AVAILABLE HOUSE GUARDRAILS (include their exact rule key in rules_applied if relevant):
{json.dumps(HOUSE_RULES, indent=2, ensure_ascii=False)}

Return ONLY valid JSON:
{{
  "revised_prompt": "Updated full shot visual prompt preserving characters, wardrobe, and story beat while fixing the QA issues.",
  "rewrite_focus": "1-2 short imperative sentences naming the exact defect to prevent on this retry (placed at top of model prompt).",
  "revised_audio": "Updated audio/ambience direction (or empty string to keep current audio).",
  "mute": null or true or false,
  "rules_applied": ["FIXED_CAMERA", "NOBODY_ELSE"],
  "change_summary": "One concise sentence describing what changed."
}}"""

    client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
    resp = client.models.generate_content(
        model=model or DIRECTOR_MODEL,
        contents=[prompt],
        config=types.GenerateContentConfig(
            temperature=0.25,
            response_mime_type="application/json",
        ),
    )
    data = _extract_json(resp.text or "{}")
    revised_prompt = str(data.get("revised_prompt") or current_shot.get("prompt") or "")
    rules = [str(r) for r in (data.get("rules_applied") or []) if str(r) in HOUSE_RULES]

    # Ensure selected house guardrails are explicitly reinforced if not already present
    for key in rules:
        snippet = HOUSE_RULES[key]
        if key.replace("_", " ").lower() not in revised_prompt.lower() and snippet[:24].lower() not in revised_prompt.lower():
            revised_prompt = f"{revised_prompt.rstrip()} {snippet}"

    change_summary = str(data.get("change_summary") or "Applied QA rewrite instructions.")
    rewrite_focus = str(data.get("rewrite_focus") or "").strip()
    if not rewrite_focus and (instructions or human_note):
        rewrite_focus = str(human_note.strip() or instructions[0])[:220]

    return ShotRewritePatch(
        revised_prompt=revised_prompt,
        revised_audio=str(data.get("revised_audio") or ""),
        mute=data.get("mute") if isinstance(data.get("mute"), bool) else None,
        rules_applied=rules,
        rewrite_focus=rewrite_focus,
        change_summary=change_summary,
    )
