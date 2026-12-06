"""Multimodal Art Director Keyframe Critic & Surgical Repair Planner (Phase 1).

Inspects `[k0.png .. kN.png]` alongside matched cast portraits and the episode's
shot beats BEFORE expensive video renders start. Detects cast bleed (wrong actor),
location/camera jumps, wardrobe drift, missing beat progression, or unwanted text/collages,
and computes minimal surgical `--only-kf` regeneration plans (`k_m .. kN`).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
from typing import Any, Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .config import DIRECTOR_MODEL, GCS_BUCKET, PIPELINE_DIR, PROJECT_ID


class KeyframeIssue(BaseModel):
    frame_index: int = Field(..., ge=0, le=12)
    severity: Literal["critical", "high", "medium", "low"] = "high"
    category: Literal["cast_identity", "scene_continuity", "wardrobe", "beat_progression", "artifact"] = "scene_continuity"
    description: str = ""
    repair_instruction: str = ""


class KeyframeCritiqueReport(BaseModel):
    verdict: Literal["PASS", "REPAIR"] = "PASS"
    overall_score_0_10: float = 8.5
    summary: str = ""
    failing_indices: list[int] = Field(default_factory=list)
    chained_regen_indices: list[int] = Field(default_factory=list)
    per_frame_notes: dict[str, str] = Field(default_factory=dict)
    issues: list[KeyframeIssue] = Field(default_factory=list)
    cached: bool = False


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


def _load_image_bytes(uri_or_path: str) -> bytes | None:
    if not uri_or_path:
        return None
    if uri_or_path.startswith("gs://"):
        try:
            from google.cloud import storage

            bkt, blob_path = uri_or_path[5:].split("/", 1)
            blob = storage.Client(project=PROJECT_ID).bucket(bkt).blob(blob_path)
            if blob.exists():
                return blob.download_as_bytes()
        except Exception:
            return None
        return None
    p = pathlib.Path(uri_or_path)
    if not p.is_absolute():
        p = PIPELINE_DIR / p
    if p.exists() and p.is_file():
        return p.read_bytes()
    return None


def _resolve_keyframe_bytes(refs_dir_name: str, total_shots: int) -> dict[int, bytes]:
    frames: dict[int, bytes] = {}
    for idx in range(total_shots + 1):
        fname = f"k{idx}.png"
        local_p = PIPELINE_DIR / refs_dir_name / fname
        if local_p.exists() and local_p.is_file():
            frames[idx] = local_p.read_bytes()
            continue
        raw = _load_image_bytes(f"gs://{GCS_BUCKET}/refs/{refs_dir_name}/{fname}")
        if raw:
            frames[idx] = raw
    return frames


def compute_keyframes_fingerprint(frames: dict[int, bytes]) -> str:
    h = hashlib.sha256()
    for idx in sorted(frames):
        h.update(f"{idx}:{len(frames[idx])}:".encode("utf-8"))
        h.update(hashlib.sha256(frames[idx]).digest())
    return h.hexdigest()[:24]


def load_cached_keyframe_pass(refs_dir_name: str, fingerprint: str) -> KeyframeCritiqueReport | None:
    """Return cached PASS report if exact k0..kN bytes already passed critique."""
    if not refs_dir_name or not fingerprint:
        return None
    raw_txt = ""
    local_cache = PIPELINE_DIR / refs_dir_name / "critic_pass.json"
    if local_cache.exists():
        try:
            raw_txt = local_cache.read_text(encoding="utf-8")
        except Exception:
            raw_txt = ""
    if not raw_txt:
        try:
            from google.cloud import storage

            blob = storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(f"refs/{refs_dir_name}/critic_pass.json")
            if blob.exists():
                raw_txt = blob.download_as_text(encoding="utf-8")
        except Exception:
            raw_txt = ""
    if not raw_txt:
        return None
    try:
        data = json.loads(raw_txt)
        if data.get("fingerprint") == fingerprint and data.get("verdict") == "PASS":
            rep = KeyframeCritiqueReport(**{k: v for k, v in data.items() if k != "fingerprint"})
            rep.cached = True
            return rep
    except Exception:
        return None
    return None


def save_cached_keyframe_pass(refs_dir_name: str, fingerprint: str, report: KeyframeCritiqueReport) -> None:
    if not refs_dir_name or not fingerprint or report.verdict != "PASS":
        return
    payload = json.dumps({**report.model_dump(), "fingerprint": fingerprint}, indent=2, ensure_ascii=False)
    try:
        local_dir = PIPELINE_DIR / refs_dir_name
        if local_dir.exists():
            (local_dir / "critic_pass.json").write_text(payload, encoding="utf-8")
    except Exception:
        pass
    try:
        from google.cloud import storage

        storage.Client(project=PROJECT_ID).bucket(GCS_BUCKET).blob(
            f"refs/{refs_dir_name}/critic_pass.json"
        ).upload_from_string(payload, content_type="application/json")
    except Exception:
        pass


def evaluate_keyframes(
    ep_spec: dict[str, Any],
    *,
    ref_images: list[dict[str, Any]] | None = None,
    continuity_notes: str = "",
    use_cache: bool = True,
    model: str | None = None,
) -> KeyframeCritiqueReport:
    """Audit k0..kN keyframes against cast portraits, location/wardrobe continuity, and shot beats."""
    shots = ep_spec.get("shots") or []
    total_shots = len(shots) or 4
    refs_dir_name = str(ep_spec.get("refs") or "").strip()
    if not refs_dir_name:
        return KeyframeCritiqueReport(verdict="PASS", summary="No refs folder configured; skipping keyframe critique.")

    frames = _resolve_keyframe_bytes(refs_dir_name, total_shots)
    missing = [i for i in range(total_shots + 1) if i not in frames]
    if missing:
        return KeyframeCritiqueReport(
            verdict="REPAIR",
            overall_score_0_10=0.0,
            summary=f"Missing keyframe(s): {', '.join(f'k{i}' for i in missing)}.",
            failing_indices=missing,
            chained_regen_indices=list(range(min(missing), total_shots + 1)),
        )

    fp = compute_keyframes_fingerprint(frames)
    if use_cache:
        cached = load_cached_keyframe_pass(refs_dir_name, fp)
        if cached is not None:
            return cached

    parts: list[Any] = []
    image_manifest: list[str] = []
    img_counter = 0

    # 1. Attach cast portraits (face identity reference only)
    for item in ref_images or []:
        if item.get("kind") != "portrait":
            continue
        raw = _load_image_bytes(str(item.get("uri") or ""))
        if not raw:
            continue
        img_counter += 1
        mime = "image/jpeg" if str(item.get("uri", "")).lower().endswith((".jpg", ".jpeg")) else "image/png"
        parts.append(types.Part.from_bytes(data=raw, mime_type=mime))
        image_manifest.append(f"Image {img_counter}: CAST PORTRAIT — {item.get('name')} (face/hair/glasses identity reference ONLY; ignore portrait background & portrait clothes)")

    # 2. Attach k0..kN in chronological order
    for idx in range(total_shots + 1):
        img_counter += 1
        parts.append(types.Part.from_bytes(data=frames[idx], mime_type="image/png"))
        role = "Opening starting frame (0s of Shot 1)" if idx == 0 else f"Ending frame of Shot {idx} / Starting frame of Shot {idx + 1}" if idx < total_shots else f"Final ending frame of Shot {total_shots}"
        image_manifest.append(f"Image {img_counter}: KEYFRAME k{idx} ({role})")

    shots_desc = "\n".join(
        f"- k{i - 1} -> k{i} (Shot {i}): {sh.get('prompt', '')}"
        for i, sh in enumerate(shots, start=1)
    )
    cont_block = f"\nSEASON CONTINUITY RULES:\n{continuity_notes.strip()}\n" if continuity_notes.strip() else ""

    prompt = f"""You are the Lead Art Director & Continuity Critic for 終電 Shuden Stories (photorealistic 9:16 live-action vertical drama).
Inspect the attached cast portraits and keyframes `k0` through `k{total_shots}` before expensive video generation begins.

ATTACHED IMAGES:
{chr(10).join(image_manifest)}

EPISODE LOCATION & LOOK:
{ep_spec.get("style", "")}

EPISODE CHARACTERS & WARDROBE:
{ep_spec.get("character", "")}

OPENING FRAME PROMPT (k0):
{ep_spec.get("ref_prompt") or (shots[0].get("prompt", "") if shots else "")}

SHOT PROGRESSION (k0 -> k{total_shots}):
{shots_desc}
{cont_block}
EVALUATE THESE 5 HARD GATES:
1. `cast_identity` (CRITICAL): Every person in `k0`..`k{total_shots}` MUST match the cast portraits' exact faces, hair, age, and glasses rules (unless a shot explicitly states glasses are held/removed). Flag CRITICAL immediately if a different actor/stranger replaces a lead in any keyframe!
2. `scene_continuity` (CRITICAL): `k0`..`k{total_shots}` must stay in the EXACT same episode location and locked camera framing established in `k0` (do NOT jump to a train station, tram interior, or close-up solo portrait unless explicitly scripted; for moving vehicles, interior stays locked while exterior window bokeh advances).
3. `wardrobe` (HIGH): Characters must wear the EXACT same episode wardrobe across `k0`..`k{total_shots}` (never revert to an outfit from a portrait reference).
4. `beat_progression` (MEDIUM/HIGH): Keyframes should reflect key physical state changes (e.g. glasses removed/put back on, head resting on shoulder, holding umbrella/cup). Subtle pose shifts are completely fine!
5. `artifact` (HIGH): No burned-in subtitles, English/Japanese UI text captions, watermarks, or split-screen collages (natural background neon shop signs in Hong Kong are expected and allowed).

CALIBRATION RULE:
- Mark `verdict: "PASS"` (`overall_score_0_10 >= 7.5`) if all keyframes keep the right actors, right episode location, right wardrobe, and coherent framing — do NOT nitpick minor film grain or subtle hand variations.
- Mark `verdict: "REPAIR"` ONLY when at least one `critical` or `high` issue exists that would ruin video rendering.

Reply ONLY with valid JSON:
{{
  "verdict": "PASS" or "REPAIR",
  "overall_score_0_10": 8.5,
  "summary": "One concise sentence summarizing keyframe continuity.",
  "issues": [
    {{
      "frame_index": 2,
      "severity": "critical|high|medium|low",
      "category": "cast_identity|scene_continuity|wardrobe|beat_progression|artifact",
      "description": "What went wrong in k2.",
      "repair_instruction": "Concrete instruction to fix k2 while staying locked to k1's camera, location, and wardrobe."
    }}
  ]
}}"""

    client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
    resp = client.models.generate_content(
        model=model or DIRECTOR_MODEL,
        contents=parts + [prompt],
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json",
        ),
    )
    data = _extract_json(resp.text or "{}")
    parsed_issues: list[KeyframeIssue] = []
    for raw_it in data.get("issues") or []:
        try:
            f_idx = max(0, min(total_shots, int(raw_it.get("frame_index", 0))))
            sev = str(raw_it.get("severity") or "medium").lower()
            if sev not in {"critical", "high", "medium", "low"}:
                sev = "medium"
            cat = str(raw_it.get("category") or "scene_continuity")
            if cat not in {"cast_identity", "scene_continuity", "wardrobe", "beat_progression", "artifact"}:
                cat = "scene_continuity"
            parsed_issues.append(
                KeyframeIssue(
                    frame_index=f_idx,
                    severity=sev,  # type: ignore[arg-type]
                    category=cat,  # type: ignore[arg-type]
                    description=str(raw_it.get("description") or ""),
                    repair_instruction=str(raw_it.get("repair_instruction") or ""),
                )
            )
        except Exception:
            continue

    blocking = [it for it in parsed_issues if it.severity in {"critical", "high"}]
    raw_verdict = str(data.get("verdict") or "PASS").upper()
    verdict: Literal["PASS", "REPAIR"] = "REPAIR" if (blocking and raw_verdict == "REPAIR") or any(it.severity == "critical" for it in blocking) else "PASS"

    failing = sorted({it.frame_index for it in blocking})
    chained: list[int] = []
    per_frame_notes: dict[str, str] = {}
    if verdict == "REPAIR" and failing:
        first_bad = min(failing)
        # Since k_{i+1} chains visually from k_i, regenerate from first_bad..total_shots
        chained = list(range(first_bad, total_shots + 1))
        for it in blocking:
            key = str(it.frame_index)
            if it.repair_instruction:
                prev = per_frame_notes.get(key, "")
                per_frame_notes[key] = f"{prev} {it.repair_instruction}".strip()

    report = KeyframeCritiqueReport(
        verdict=verdict,
        overall_score_0_10=float(data.get("overall_score_0_10") or (8.5 if verdict == "PASS" else 5.0)),
        summary=str(data.get("summary") or ("All keyframes verified." if verdict == "PASS" else "Keyframe repair required.")),
        failing_indices=failing,
        chained_regen_indices=chained,
        per_frame_notes=per_frame_notes,
        issues=parsed_issues,
    )
    if report.verdict == "PASS":
        save_cached_keyframe_pass(refs_dir_name, fp, report)
    return report
