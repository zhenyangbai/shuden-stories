"""Autonomous Music Critic for Shuden Stories powered by Gemini 4 Neon.

Listens to rendered music preview mixes (preview_<option_key>.mp4) alongside the
episode's mood, dialogue, and emotional arc to autonomously pick the best Lyria
track (or propose a refined Lyria prompt when none of the candidates fit).
"""
from __future__ import annotations

import json
import pathlib
import re
from typing import Any, Literal

from google.genai import types
from pydantic import BaseModel, Field

from video_eval.config import EvalConfig, get_genai_client, load_config


class MusicOptionScore(BaseModel):
    option_key: str
    preview_uri: str
    overall_score_0_10: float = Field(ge=0.0, le=10.0)
    mood_fit_0_10: float = Field(ge=0.0, le=10.0)
    dialogue_clarity_0_10: float = Field(ge=0.0, le=10.0)
    emotional_arc_0_10: float = Field(ge=0.0, le=10.0)
    recommended_volume: float = Field(default=0.28, ge=0.10, le=0.60)
    notes: str = ""


class MusicComparisonReport(BaseModel):
    verdict: Literal["PASS", "RETRY"]
    winner_option_key: str
    winner_preview_uri: str
    recommended_volume: float = Field(default=0.28, ge=0.10, le=0.60)
    overall_score_0_10: float = Field(ge=0.0, le=10.0)
    rationale: str
    ranking: list[MusicOptionScore] = Field(default_factory=list)
    refined_lyria_prompt: str = ""


def _extract_option_key(uri: str) -> str:
    name = pathlib.Path(uri).stem
    if name.startswith("preview_"):
        return name[len("preview_") :]
    if name.startswith("opt_"):
        return name[len("opt_") :]
    return name


def _media_part(uri: str) -> types.Part:
    if uri.startswith("gs://"):
        return types.Part.from_uri(file_uri=uri, mime_type="video/mp4")
    p = pathlib.Path(uri)
    return types.Part.from_bytes(data=p.read_bytes(), mime_type="video/mp4")


def _extract_json_block(text: str) -> dict[str, Any]:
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


def evaluate_music_previews(
    preview_uris: list[str],
    *,
    episode_title: str = "",
    episode_mood: str = "",
    episode_synopsis: str = "",
    dialogue_lines: list[str] | None = None,
    human_note: str = "",
    pass_threshold: float = 7.2,
    cfg: EvalConfig | None = None,
) -> MusicComparisonReport:
    """Evaluate 1..N mixed music preview videos with Gemini 4 Neon and pick the best track."""
    if not preview_uris:
        raise ValueError("preview_uris must contain at least one preview MP4 URI or path.")

    config = cfg or load_config()
    client = get_genai_client(config)

    option_entries = [(_extract_option_key(uri), uri) for uri in preview_uris]
    dialogue_summary = "\n".join(f"- {ln}" for ln in (dialogue_lines or []) if ln.strip()) or "(mostly silent / ambient)"

    prompt = f"""You are the Music Supervisor & Audio Critic for 終電 Shuden Stories — quiet, photorealistic ~30-second Japanese vertical micro-dramas.
Listen carefully to each candidate preview video below (same 4 stitched shots mixed with different Lyria instrumental scores + dialogue/voice-overs).

EPISODE CONTEXT:
- Title: {episode_title or "Untitled Shuden Episode"}
- Desired Mood / Lighting: {episode_mood or "Quiet, intimate, understated Japanese indie cinema"}
- Synopsis: {episode_synopsis or "—"}
- Dialogue / Inner Voice Lines:
{dialogue_summary}
{f"- Director/Human Music Note: {human_note}" if human_note else ""}

CANDIDATE OPTIONS (in exact order attached):
{chr(10).join(f"{i+1}. option_key={k!r} ({uri})" for i, (k, uri) in enumerate(option_entries))}

EVALUATION RUBRIC:
1. mood_fit_0_10: Does the instrumentation, tempo, and emotional tone match the quiet Japanese drama mood?
2. dialogue_clarity_0_10: Are Japanese dialogue and inner-voice lines clearly audible above the score (not masked or muddy)?
3. emotional_arc_0_10: Does the score carry the 30-second 4-shot arc cleanly without jarring cuts or premature silence?
4. recommended_volume: Ideal mix level between 0.18 and 0.42 (default ~0.28).

Return ONLY valid JSON matching this schema:
{{
  "verdict": "PASS" or "RETRY",
  "winner_option_key": "<best option_key from candidates>",
  "recommended_volume": 0.28,
  "overall_score_0_10": 8.4,
  "rationale": "2-3 concise sentences explaining why this track fits best (or why all tracks failed).",
  "ranking": [
    {{
      "option_key": "<key>",
      "overall_score_0_10": 8.4,
      "mood_fit_0_10": 8.6,
      "dialogue_clarity_0_10": 8.5,
      "emotional_arc_0_10": 8.2,
      "recommended_volume": 0.28,
      "notes": "Short observation on mood, balance, and ending."
    }}
  ],
  "refined_lyria_prompt": "If verdict is RETRY (best score < {pass_threshold}), write an improved instrumental Lyria prompt (NO real artist names, specify instruments, BPM, mood, and full 32s arc). Otherwise empty string."
}}"""

    contents: list[Any] = [prompt]
    for k, uri in option_entries:
        contents.append(f"Candidate option_key={k}:")
        contents.append(_media_part(uri))

    response = client.models.generate_content(
        model=config.critic_model,
        contents=contents,
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
        ),
    )

    data = _extract_json_block(response.text or "{}")
    key_to_uri = dict(option_entries)
    winner_key = str(data.get("winner_option_key") or option_entries[0][0])
    if winner_key not in key_to_uri:
        winner_key = option_entries[0][0]

    ranking: list[MusicOptionScore] = []
    for item in data.get("ranking") or []:
        k = str(item.get("option_key") or "")
        if k not in key_to_uri:
            continue
        ranking.append(
            MusicOptionScore(
                option_key=k,
                preview_uri=key_to_uri[k],
                overall_score_0_10=float(item.get("overall_score_0_10", 0.0)),
                mood_fit_0_10=float(item.get("mood_fit_0_10", 0.0)),
                dialogue_clarity_0_10=float(item.get("dialogue_clarity_0_10", 0.0)),
                emotional_arc_0_10=float(item.get("emotional_arc_0_10", 0.0)),
                recommended_volume=float(item.get("recommended_volume", 0.28)),
                notes=str(item.get("notes", "")),
            )
        )
    ranking.sort(key=lambda r: r.overall_score_0_10, reverse=True)

    overall = float(
        data.get("overall_score_0_10")
        or (ranking[0].overall_score_0_10 if ranking else 0.0)
    )
    verdict: Literal["PASS", "RETRY"] = (
        "PASS"
        if str(data.get("verdict", "")).upper() == "PASS" and overall >= pass_threshold
        else "RETRY"
    )
    return MusicComparisonReport(
        verdict=verdict,
        winner_option_key=winner_key,
        winner_preview_uri=key_to_uri[winner_key],
        recommended_volume=float(data.get("recommended_volume", 0.28)),
        overall_score_0_10=overall,
        rationale=str(data.get("rationale", "")),
        ranking=ranking,
        refined_lyria_prompt=str(data.get("refined_lyria_prompt", "")),
    )
