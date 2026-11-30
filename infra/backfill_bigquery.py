"""Backfill BigQuery shuden-stories.shuden_stories from pipeline/episodes/*.json.

Reads unmodified pipeline/episodes/*.json and loads seasons, characters,
episodes, and shots into BigQuery via `bq load --replace` (idempotent).
"""
from __future__ import annotations

import datetime
import json
import pathlib
import re
import subprocess
import tempfile

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
EPISODES_DIR = REPO_ROOT / "pipeline" / "episodes"
PROJECT_ID = "shuden-stories"
DATASET = "shuden_stories"
LOCATION = "asia-southeast1"
BUCKET = "shuden-stories-media"

EP_RE = re.compile(r"^lasttrain_(s\d+y?)e(\d{2})_([a-z0-9_]+)$")
SKIP_SUFFIXES = ("_vo_", "_fill", "_r2", "handofftest")

SEASONS_META = [
    ("s1", "The Last Train", "終電 THE LAST TRAIN", "Tokyo late-night romance on the last train", "SHIPPED"),
    ("s2", "The First Train", "始発 THE FIRST TRAIN", "Early-morning encounters on the first train", "SHIPPED"),
    ("s3", "The Terminus (Original)", "終点 THE TERMINUS", "Snowy rural terminus closing in 10 days", "ARCHIVED"),
    ("s3y", "The Terminus", "終点 THE TERMINUS", "Deep-winter terminus anthology", "SHIPPED"),
    ("s4", "The Local Train", "各停 THE LOCAL TRAIN", "Coastal golden-hour local train romance", "SHIPPED"),
    ("s5", "The Crossing", "踏切 THE CROSSING", "Summer seaside railway crossing stories", "IN_PRODUCTION"),
]

CHARACTERS_META = [
    ("saki", "Saki", ["s1"], 26, "Soft-spoken Japanese office worker on the last train", "Soft female", f"gs://{BUCKET}/portraits/final/saki_front.png"),
    ("ren", "Ren", ["s1"], 28, "Quiet, calm Japanese architect riding the last train", "Low calm male", f"gs://{BUCKET}/portraits/final/ren_front.png"),
    ("mio", "Mio", ["s1", "s4"], 30, "Confident, elegant Japanese woman with wavy chestnut hair and red lipstick", "Clear warm female", f"gs://{BUCKET}/portraits/final/mio_front.png"),
    ("hana", "Hana", ["s2"], 25, "Warm early-shift bakery worker on the first train", "Bright gentle female", f"gs://{BUCKET}/portraits/final/hana_front.png"),
    ("sota", "Sota", ["s2"], 27, "Thoughtful night-shift worker heading home at dawn", "Calm gentle male", f"gs://{BUCKET}/portraits/final/sota_front.png"),
    ("natsuki", "Natsuki", ["s4"], 25, "Florist's assistant in oatmeal knit cardigan carrying autumn wildflowers", "Soft, clear, slightly shy female", f"gs://{BUCKET}/portraits/final/natsuki_front.png"),
    ("haru", "Haru", ["s4"], 28, "Field sound recordist in charcoal overshirt with handheld audio recorder", "Low, gentle, unhurried male", f"gs://{BUCKET}/portraits/final/haru_front.png"),
]

# Known shipped final URIs in gs://shuden-stories-media/final/
FINAL_URI_MAP = {
    ("s4", 3): f"gs://{BUCKET}/final/s4/S4E03_flower_shop.mp4",
    ("s4", 4): f"gs://{BUCKET}/final/s4/S4E04_pier.mp4",
    ("s4", 5): f"gs://{BUCKET}/final/s4/S4E05_vending_machine.mp4",
    ("s4", 6): f"gs://{BUCKET}/final/s4/S4E06_unmanned_station.mp4",
    ("s4", 7): f"gs://{BUCKET}/final/s4/S4E07_one_earphone.mp4",
    ("s4", 8): f"gs://{BUCKET}/final/s4/S4E08_coastal_cafe.mp4",
    ("s4", 9): f"gs://{BUCKET}/final/s4/S4E09_level_crossing.mp4",
    ("s4", 10): f"gs://{BUCKET}/final/s4/S4E10_end_of_the_line.mp4",
    ("s5", 1): f"gs://{BUCKET}/final/s5/crossing_s5e01_bell.mp4",
    ("s5", 2): f"gs://{BUCKET}/final/s5/crossing_s5e02_heathaze.mp4",
    ("s5", 3): f"gs://{BUCKET}/final/s5/crossing_s5e03_melon.mp4",
}


def detect_rules(text: str) -> list[str]:
    rules: list[str] = []
    if "lips PRESSED TOGETHER" in text or "lips stay closed" in text:
        rules.append("LIPS_SILENT")
    if "otherwise completely EMPTY" in text:
        rules.append("NOBODY_ELSE")
    if "DOORS STAY FIRMLY SHUT" in text:
        rules.append("DOORS_SHUT")
    return rules


def bq_load(table: str, rows: list[dict]) -> None:
    if not rows:
        return
    with tempfile.NamedTemporaryFile("w", suffix=".ndjson", delete=False, encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        path = f.name
    try:
        subprocess.run(
            [
                "bq",
                f"--project_id={PROJECT_ID}",
                f"--location={LOCATION}",
                "load",
                "--replace",
                "--source_format=NEWLINE_DELIMITED_JSON",
                f"{DATASET}.{table}",
                path,
            ],
            check=True,
        )
    finally:
        pathlib.Path(path).unlink(missing_ok=True)


def main() -> None:
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    seasons_rows = [
        {
            "season_code": code,
            "title": title,
            "tag_label": tag,
            "theme": theme,
            "arc_summary": theme,
            "default_music": "",
            "status": status,
            "created_at": now,
            "updated_at": now,
        }
        for code, title, tag, theme, status in SEASONS_META
    ]

    characters_rows = [
        {
            "character_id": cid,
            "name": name,
            "season_codes": scodes,
            "age": age,
            "visual_description": desc,
            "voice_profile": voice,
            "portrait_gcs_uri": uri,
            "relationships_json": "{}",
            "created_at": now,
            "updated_at": now,
        }
        for cid, name, scodes, age, desc, voice, uri in CHARACTERS_META
    ]

    episodes_rows: list[dict] = []
    shots_rows: list[dict] = []

    # Deduplicate canonical episodes by (season_code, ep_number)
    seen_ep_keys: set[tuple[str, int]] = set()
    for path in sorted(EPISODES_DIR.glob("lasttrain_*.json")):
        stem = path.stem
        if any(tok in stem for tok in SKIP_SUFFIXES):
            continue
        m = EP_RE.match(stem)
        if not m:
            continue
        season_code, ep_num_s, slug = m.group(1), m.group(2), m.group(3)
        ep_num = int(ep_num_s)
        if (season_code, ep_num) in seen_ep_keys:
            continue
        seen_ep_keys.add((season_code, ep_num))

        ep = json.loads(path.read_text(encoding="utf-8"))
        final_uri = FINAL_URI_MAP.get((season_code, ep_num))
        if season_code == "s5":
            state = "FINAL_GATE" if final_uri else "SCRIPT_GATE"
        else:
            state = "LOCKED"

        hook = ep.get("hook")
        hook_text = hook.get("text", "") if isinstance(hook, dict) else (hook or "")
        style_text = ep.get("style", "")
        loc_match = re.search(r"LOCATION[^:]*:\s*([^.]+\.)", style_text)
        location = loc_match.group(1).strip() if loc_match else ""

        episodes_rows.append(
            {
                "episode_id": stem,
                "season_code": season_code,
                "ep_number": ep_num,
                "slug": slug,
                "title": ep.get("title", stem),
                "synopsis": ep.get("ref_prompt", ""),
                "location": location,
                "hook_text": hook_text,
                "state": state,
                "pr_url": "https://github.com/zhenyangbai/shuden-stories",
                "music_pick": ep.get("music", ""),
                "music_volume": float(ep.get("music_volume", 0.24)),
                "final_gcs_uri": final_uri,
                "created_at": now,
                "updated_at": now,
            }
        )

        for idx, sh in enumerate(ep.get("shots", []), start=1):
            prompt = sh.get("prompt", "")
            shots_rows.append(
                {
                    "episode_id": stem,
                    "shot_number": idx,
                    "action_prompt": prompt,
                    "speaker": sh.get("speaker") or "",
                    "japanese_line": sh.get("line") or "",
                    "english_caption": sh.get("caption") or "",
                    "rules_applied": detect_rules(prompt + " " + style_text),
                    "retry_count": 0,
                    "winning_take_gcs_uri": None,
                    "status": "LOCKED" if state == "LOCKED" else "PENDING",
                    "updated_at": now,
                }
            )

    print(
        f"Loading BigQuery: {len(seasons_rows)} seasons, {len(characters_rows)} characters, "
        f"{len(episodes_rows)} episodes, {len(shots_rows)} shots"
    )
    bq_load("seasons", seasons_rows)
    bq_load("characters", characters_rows)
    bq_load("episodes", episodes_rows)
    bq_load("shots", shots_rows)
    print("BQ_BACKFILL_OK")


if __name__ == "__main__":
    main()
