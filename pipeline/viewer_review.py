"""'Stranger in the Shorts feed' review: Gemini watches a FINAL episode with NO script or context,
as a first-time viewer scrolling Shorts, and says when/why it would swipe. Runs N times per video.
Usage (via loop_go):  refs viewer [runs=3] output/FINAL_last_train_S1/*.mp4
Writes output/viewer_review/<video>.json and output/viewer_review/summary.json"""
from env import gcp_project
import json, os, pathlib, statistics, sys
from google import genai
from google.genai import types
from review import pick_models

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "output" / "viewer_review"

PROMPT = """You are an ordinary person scrolling the YouTube Shorts feed on your phone late in the evening.
You have NEVER heard of this channel or series. You know nothing about the characters or the story.
You see hundreds of Shorts a day and you swipe away the moment something fails to grab you.
This video just appeared in your feed. WATCH every frame and LISTEN to the audio, second by second,
exactly as that viewer would (the English captions burned in are what you read).

Be brutally honest. Do not be polite to the creator. Most Shorts lose most viewers in the first 2 seconds.

Reply ONLY with JSON:
{
 "first_impression_0_1s": "what you see/hear/read in the very first second and how it makes you feel",
 "would_swipe": true|false,
 "swipe_at_s": number or null,          // second at which you'd swipe away (null if you watch to the end)
 "why_swipe_or_stay": "...",
 "interest_by_second": [{"t": 0, "interest_0_10": n, "note": "..."}, ... every 2 seconds to the end],
 "understood_story": "in one sentence, what you think is happening",
 "confusing_moments": [{"t": "m:ss", "what": "..."}],
 "strongest_moment": {"t": "m:ss", "what": "...", "why": "..."},
 "would_watch_next_episode": true|false,
 "would_subscribe": true|false,
 "would_like_or_comment": "none|like|comment",
 "better_opening": "concrete suggestion for a new first 2 seconds using ONLY moments, lines or images that already exist later in this video (give its timestamp)",
 "better_first_caption": "a short hook caption (max 8 words) to overlay in the first 2 s",
 "hook_score_0_10": n,
 "overall_score_0_10": n
}"""


def run(video, runs, client, models):
    part = types.Part.from_bytes(data=video.read_bytes(), mime_type="video/mp4")
    results = []
    for i in range(runs):
        for model in models:
            try:
                r = client.models.generate_content(
                    model=model, contents=[part, PROMPT],
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=1.0))
                d = json.loads(r.text); d["_model"] = model; results.append(d)
                print(f"  run {i+1}: model={model} swipe={d.get('would_swipe')} at={d.get('swipe_at_s')} "
                      f"hook={d.get('hook_score_0_10')} overall={d.get('overall_score_0_10')}")
                break
            except Exception as e:  # noqa: BLE001
                print(f"  model {model} failed: {str(e)[:150]}")
    return results


def main(args):
    runs = 3
    files = []
    for a in args:
        if a.startswith("runs="): runs = int(a.split("=")[1])
        elif a.endswith(".mp4"): files.append(ROOT / a if not a.startswith("/") else pathlib.Path(a))
    OUT.mkdir(parents=True, exist_ok=True)
    client = genai.Client(vertexai=True, project=gcp_project(), location="global")
    models = [m for m in pick_models(client) if "flash" in m] or pick_models(client)
    summary = {}
    for f in sorted(files):
        print(f"=== {f.name}")
        res = run(f, runs, client, models)
        (OUT / f"{f.stem}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
        if res:
            sw = [r.get("swipe_at_s") for r in res if r.get("would_swipe") and r.get("swipe_at_s") is not None]
            summary[f.stem] = {
                "runs": len(res),
                "swiped_runs": sum(bool(r.get("would_swipe")) for r in res),
                "median_swipe_s": statistics.median(sw) if sw else None,
                "hook_avg": round(statistics.mean(r.get("hook_score_0_10", 0) for r in res), 1),
                "overall_avg": round(statistics.mean(r.get("overall_score_0_10", 0) for r in res), 1),
                "next_ep_runs": sum(bool(r.get("would_watch_next_episode")) for r in res),
                "better_openings": [r.get("better_opening") for r in res],
                "better_captions": [r.get("better_first_caption") for r in res],
            }
        (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("VIEWER_DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
