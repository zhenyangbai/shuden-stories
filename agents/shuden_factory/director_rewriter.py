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
    "LIPS_SILENT": (
        "SILENT NON-SPEAKING SHOT: Every character's lips remain 100% firmly closed and "
        "motionless from first frame to last frame — zero lip movement, zero speech."
    ),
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

    prompt = f"""You are the Director for 終電 Shuden Stories (photorealistic 9:16 Japanese live-action vertical micro-dramas, 8-second shots on Gemini Omni 1.2 Flash).
Shot {shot_number} failed QA on attempt {attempt}. Produce a MINIMAL, TARGETED rewrite of the shot prompt and audio instructions to fix the exact issues below without breaking character continuity or story beats.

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

    return ShotRewritePatch(
        revised_prompt=revised_prompt,
        revised_audio=str(data.get("revised_audio") or ""),
        mute=data.get("mute") if isinstance(data.get("mute"), bool) else None,
        rules_applied=rules,
        change_summary=str(data.get("change_summary") or "Applied QA rewrite instructions."),
    )
