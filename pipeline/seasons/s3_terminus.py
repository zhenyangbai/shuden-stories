"""Season 3 — 終点 The Terminus. Writes episodes/lasttrain_s3eNN_*.json.

A tiny wooden terminus at the end of a single snowy track in rural Hokkaido closes in 10 days. Takumi has been its only
attendant for 12 years; Rin, a Tokyo photographer, comes to shoot its final winter. One episode per day of the countdown.
Finale A: on closing night the last train leaves without her.

    python3 seasons/s3_terminus.py --dry-run
    python3 seasons/s3_terminus.py --only 1

No series label on screen (user, 10 Nov). Every episode carries a small corner countdown tag ("corner_tag"),
burned by hook.py together with the hook caption.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, LIPS_SILENT, NOBODY_ELSE, DOORS_SHUT  # noqa: E402,F401

MUSIC = ("Sparse, cold, tender score: felt piano and a soft bowed string pad, distant wind, around 64 BPM, starting "
         "almost inaudibly from the very first second. {extra}")
S = Season(code="s3", title="The Terminus", tag_label="終点 THE TERMINUS", music=MUSIC, music_volume=0.30,
           film="quiet, wintry, romantic Japanese live-action TV drama")
episode = S.episode

# ---------------------------------------------------------------------------------------------------------------
# Cast (portraits/final/{takumi,rin}_*.png)
# ---------------------------------------------------------------------------------------------------------------
TAKUMI = ("TAKUMI (matches the reference photos of the man with the rust-orange scarf): a Japanese man of about 34, the "
          "last attendant of this tiny station; tousled black hair, a strong jaw with light stubble, warm crinkled eyes, a "
          "guarded, quiet face. Voice: low, calm, dry, few words.")
RIN = ("RIN (matches the reference photos of the woman with the glasses and the cherry-red scarf): a Japanese woman of "
       "about 29, a photographer from Tokyo; dark hair in a messy low bun with loose strands, CLEAR OVAL GLASSES that she "
       "wears in EVERY shot, a searching, slightly tired face. Voice: soft, clear, a little guarded.")
SCALE = (" SIZE AND SCALE: Rin is only a little shorter than Takumi — seated side by side at the same distance from the "
         "camera, the top of her head is level with about his eyebrows and her head is the same size as his.")

WEAR1 = ("WARDROBE (identical in every shot): Takumi wears his heavy navy station-attendant greatcoat (no logos, no "
         "badges), his rust-orange knitted scarf, dark fingerless gloves, dark trousers and black boots, no hat. Rin wears "
         "her navy duffle coat with toggles, her chunky cherry-red knitted scarf, dark jeans and boots, and a vintage film "
         "camera on a strap around her neck." + SCALE)

PLATFORM = ("A tiny old wooden terminus platform at the very end of a single snowy track in rural Hokkaido. A weathered "
            "wooden bench stands across the frame in the foreground. Behind it the single track runs straight away from "
            "the camera, and an old cream one-car diesel railcar with a red stripe stands still on it, facing the camera, "
            "its doors CLOSED, warm light in its windows. A small snow-covered wooden shelter with one warm lamp on the "
            "left, tall snow-covered pines on the right, deep snow everywhere. No signs, no lettering, no readable text "
            "anywhere. FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal medium-wide shot of the bench, exactly "
            "as in the reference image. This exact angle never changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 1 — 10 days left: the bench
# ---------------------------------------------------------------------------------------------------------------
episode(1, "platform", "Ep 1: The Bench", [TAKUMI, RIN], WEAR1, PLATFORM,
        "Deep winter, blue dawn just before sunrise: cold blue light, the station lamp still glowing warm, light steady "
        "snowfall the whole time, breath vapour in the cold. MOOD: hushed, lonely, the last days of something.",
        "Takumi sits alone on the RIGHT end of the bench, facing the camera, holding a small steaming thermos cup in both "
        "gloved hands; the left half of the bench is empty; the railcar stands behind with its doors closed.",
        [
            {"prompt": ("One continuous take, the frame never moves. Takumi sits alone on the RIGHT end of the bench as in "
                        "the reference; the LEFT half of the bench stays EMPTY. Light steady snowfall. NOBODY SPEAKS: his "
                        "mouth stays closed the whole time. [0-4s] He sits very still, holding the steaming thermos cup, "
                        "breath misting, looking at the empty track. [4-5.5s] A camera shutter clicks somewhere off-screen "
                        "to the LEFT. [5.5-8s] He slowly lifts his eyes and turns his head toward the LEFT edge of the "
                        "frame, where the sound came from."),
             "mute": True,
             "audio": "Wind, soft falling snow, the railcar's diesel engine idling low behind, then one crisp film-camera "
                      "shutter click off-screen at about 5 s. No voices."},
            {"prompt": ("Same locked-off frontal view, the framing does not change. Light steady snowfall. From the very "
                        "first frame Takumi is looking toward the LEFT edge of the frame, exactly as in the start frame. "
                        "[0-3s] Rin (exactly the woman in the portrait reference: clear oval glasses, cherry-red scarf, "
                        "navy duffle coat) walks in from the LEFT edge of the frame along the platform IN FRONT OF the "
                        "bench (between the bench and the camera), lowering her film camera from her eye; she never "
                        "walks through or behind the bench. [3-5s] She stops at the LEFT end of the bench, turns and "
                        "sits down on it, leaving a gap between them. [5-8s] She settles, rests the camera in her lap and "
                        "gives Takumi one brief sideways glance, then looks ahead. The camera stays perfectly still. "
                        "Rin does NOT touch her glasses, her face or her scarf; her "
                        "glasses stay on the whole time. Takumi looks back at the track. NOBODY SPEAKS: both mouths "
                        "stay closed the whole time."),
             "mute": True,
             "audio": "Footsteps crunching in snow, wind, the diesel engine idling. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal wide view, both seated as in the start "
                        "frame: NO cuts, NO cut to a closer shot, NO zoom, the framing never changes for all 8 seconds. Light "
                        "steady snowfall. [0-3.5s] Takumi, still looking straight ahead at the track, not at her, says "
                        "quietly, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, lips pressed together. "
                        "[3.5-4.5s] Rin turns her head and looks at him. [4.5-7s] Rin answers softly, SPEAKING ALOUD, her "
                        "lips visibly moving in sync; Takumi is SILENT, lips pressed together. [7-8s] He glances at her "
                        "for a moment. " + LIPS_SILENT),
             "speaker": "Takumi, then Rin (each speaking aloud on camera with clearly visible lip movement; saying "
                        "exactly these words, nothing added)",
             "line": "…撮るなら、今のうちですよ。 — だから来たんです。",
             "caption": "\"Take it while you still can.\"\n\"That's why I came.\"",
             "caption_parts": [[0.4, 3.4, "\"Take it while you still can.\""], [4.6, 7.2, "\"That's why I came.\""]],
             "audio": "Wind, soft snow, the diesel engine idling, their two quiet voices. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal wide view, both seated as in the start "
                        "frame: NO cuts, NO cut to a closer shot, NO zoom, the framing never changes. Light steady snowfall. "
                        "Behind them the railcar stays exactly where it is; its doors stay CLOSED and it does NOT move or "
                        "leave. [0-1s] Takumi, who was glancing at Rin, slowly turns his head back to look ahead at the track; "
                        "the railcar's horn sounds once behind them. [2-5s] Takumi, now looking ahead, "
                        "says flatly, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, lips pressed "
                        "together. [5-8s] Rin freezes, then slowly turns her head to look back over her shoulder at the "
                        "railcar behind them, her lips staying closed, utterly silent — she makes NO sound at all: no gasp, no 'ha', no word, no sigh; Takumi takes a sip from his cup. "
                        + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying exactly these words, "
                        "nothing added). Rin never speaks in this shot.",
             "line": "…今日の列車、あれだけですよ。",
             "caption": "\"That's the only train today.\"",
             "caption_parts": [[2.3, 5.0, "\"That's the only train today.\""]],
             "audio": "One long low diesel horn at the start, the engine revving softly, wind, his quiet voice. After "
                      "his line: only wind and the engine — Rin makes no sound at all. No other voices."},
        ],
        switch=[{"shot": 2, "refs": "refs_s3e01c"}, {"shot": 3, "refs": "refs_s3e01e"}, {"shot": 4, "refs": "refs_s3e01f"}],   # 2: Rin portrait only (face guide; no scene image, so it keeps shot 1's framing)
        corner_tag="あと10日 · 10 days left",
        first_frame="refs_s3e01/opening.png",   # shot 1 starts on the reference so its framing matches shots 2–4
        )

WAITING = ("The tiny old wooden waiting room of the terminus station: worn plank walls, one long wooden bench along "
           "the back wall facing the camera, a small frosted window in the wall behind the bench showing pale blue snowy "
           "light, a cast-iron pot-bellied stove glowing orange at the RIGHT edge of the frame with a dented kettle "
           "steaming on top, and the entrance door just off-frame to the RIGHT. No signs, no posters, no timetables, no "
           "readable text anywhere. FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal MEDIUM two-shot framed "
           "from the waist up, exactly as in the reference image; this exact angle never changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 2 — 9 days left: the waiting room (she missed the only train)
# ---------------------------------------------------------------------------------------------------------------
episode(2, "waitingroom", "Ep 2: The Waiting Room", [TAKUMI, RIN], WEAR1, WAITING,
        "Deep winter, a few minutes after dawn: cold blue light through the frosted window, warm orange glow from the "
        "stove, no falling snow inside, faint breath vapour. MOOD: stranded, quiet, the first thaw between two strangers.",
        "Rin sits alone on the LEFT half of the bench, facing the camera, both hands on the film camera in her lap; the "
        "right half of the bench is empty; the stove and steaming kettle at the right edge.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves. Rin sits alone on the LEFT half of the bench "
                        "exactly as in the start frame; the RIGHT half stays EMPTY. NOBODY SPEAKS: her mouth stays "
                        "closed the whole time. [0-4s] She sits very still, breath faintly misting, looking down at the "
                        "camera in her lap, then slowly turns her head to glance back over her shoulder at the frosted "
                        "window, where the train is gone. [4-5.5s] She lets out a small silent breath and looks down "
                        "again. [5.5-8s] The door off-frame to the RIGHT creaks open; she looks up and turns her head "
                        "toward the RIGHT edge of the frame."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 2 · The Waiting Room",
             "caption_parts": [[0.3, 5.0, "THE TERMINUS\nEp 2 · The Waiting Room"]],
             "audio": "The stove crackling softly, the kettle hissing, wind outside, then a wooden door creaking open at "
                      "about 5.5 s with a gust of wind. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, the framing never "
                        "changes. From the very first frame Rin is looking toward the RIGHT edge of the frame, exactly as "
                        "in the start frame. [0-2.5s] Takumi (exactly the man in the portrait reference: tousled black "
                        "hair, light stubble, navy greatcoat, rust-orange scarf) walks in from the RIGHT edge of the frame, "
                        "brushing snow off his shoulders. [2.5-5.5s] Without a word he lifts the kettle off the stove and "
                        "pours tea into a small cup. [5.5-8s] He holds the cup out to Rin and she takes it in both "
                        "hands; he sits down on the RIGHT half of the bench. NOBODY SPEAKS: both mouths stay closed the "
                        "whole time."),
             "mute": True,
             "audio": "Boots on wooden boards, the door thudding shut, tea pouring from the kettle, the stove crackling. "
                      "No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both seated as in the "
                        "start frame, the framing never changes. Rin holds the steaming cup in both hands. [0.5-3.5s] "
                        "Takumi, looking ahead, not at her, says quietly, SPEAKING ALOUD, his lips visibly moving in "
                        "sync; Rin is SILENT, lips pressed together. [3.5-8s] Rin closes her eyes, lowers her head and "
                        "lets out a long silent sigh over the cup; Takumi sits still with his hands resting on his knees, "
                        "looking ahead. Takumi has NO cup and does NOT drink anything. " + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying exactly these words, "
                        "nothing added). Rin never speaks in this shot.",
             "line": "次の列車は、明日の朝です。",
             "caption": "\"The next train is tomorrow morning.\"",
             "caption_parts": [[0.6, 3.6, "\"The next train is tomorrow morning.\""]],
             "audio": "The stove crackling, the kettle, his quiet voice, then only a soft breath and the stove. No other "
                      "voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both seated, the framing "
                        "never changes. [0-1s] Rin looks up from the cup and turns her head toward Takumi. [1-3.5s] Rin "
                        "asks softly, SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT, lips pressed "
                        "together. [3.5-8s] Takumi pauses, glances at the stove, then at her; the corner of his mouth "
                        "lifts into the faintest smile. Nobody says anything more. Takumi has NO cup and does not drink; "
                        "Rin keeps holding her cup. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing "
                        "added). Takumi never speaks in this shot.",
             "line": "…泊まるところ、ありますか？",
             "caption": "\"…Is there anywhere to stay?\"",
             "caption_parts": [[1.1, 3.7, "\"…Is there anywhere to stay?\""]],
             "audio": "The stove crackling, the kettle hissing, her quiet voice, then silence and the stove. No other "
                      "voices."},
        ],
        switch=[{"shot": 2, "refs": "refs_s3e02c"}, {"shot": 3, "refs": "refs_s3e02d"}, {"shot": 4, "refs": "refs_s3e02e"}],   # 2: + Takumi portrait for his entrance; 3–4: shot 2's last frame (kept the lips working in ep 1)
        corner_tag="あと9日 · 9 days left",
        first_frame="refs_s3e02/opening.png",
        handoff_pick=True,   # hand each shot off from a clean, sharp end frame (avoids end-of-shot snap-backs)
        )

ENDLINE = ("The very END of the single railway line: an old weathered wooden buffer stop with a small round red lamp "
           "stands across the frame where the two snowy rails end; behind it the rails run straight back away from the "
           "camera toward the tiny wooden station far in the distance; bare birch trees on both sides, deep untouched snow "
           "everywhere. No signs, no lettering, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, "
           "STRAIGHT-ON frontal medium shot from about the knees up, exactly as in the reference image; this exact angle "
           "never changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 3 — 8 days left: the end of the line
# ---------------------------------------------------------------------------------------------------------------
episode(3, "endofline", "Ep 3: The End of the Line", [TAKUMI, RIN], WEAR1, ENDLINE,
        "Deep winter morning: soft white overcast light, light steady snowfall the whole time, breath vapour in the "
        "cold. MOOD: still, hushed, a quiet connection at the place where everything stops.",
        "Takumi stands alone on the RIGHT, in front of the wooden buffer stop, one gloved hand on the beam; the left half "
        "of the frame is empty snow.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves. Takumi stands alone on the RIGHT in front of "
                        "the buffer stop exactly as in the start frame; the LEFT half stays EMPTY. Light steady snowfall. "
                        "NOBODY SPEAKS: his mouth stays closed. [0-4s] He brushes the fresh snow off the small red lamp "
                        "with his glove, then rests his hand on the beam, breath misting. [4-6s] He looks out past the "
                        "end of the rails at the empty snow. [6-8s] Footsteps crunch in the snow off-screen to the LEFT; "
                        "he turns his head toward the LEFT edge of the frame."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 3 · The End of the Line",
             "caption_parts": [[0.3, 5.0, "THE TERMINUS\nEp 3 · The End of the Line"]],
             "audio": "Soft wind, falling snow, a glove brushing snow, then footsteps crunching through deep snow "
                      "off-screen from about 6 s. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal view, the framing never changes. "
                        "From the very first frame Takumi is looking toward the LEFT edge of the frame, exactly as in the "
                        "start frame. Light steady snowfall. [0-3s] Rin (exactly the woman in the portrait reference: "
                        "clear oval glasses, cherry-red scarf, navy duffle coat) wades in from the LEFT edge of the frame "
                        "through the deep snow, in front of the buffer stop, her film camera in her hands. [3-5s] She "
                        "stops on the LEFT side of the buffer stop, a little apart from him. [5-8s] She raises the "
                        "camera and takes a photograph of the buffer stop and the end of the rails; the shutter clicks. "
                        "Takumi watches her. NOBODY SPEAKS: both mouths stay closed the whole time. Rin's glasses stay "
                        "on the whole time."),
             "mute": True,
             "audio": "Boots crunching through deep snow, wind, then one crisp film-camera shutter click at about 6 s. "
                      "No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal view, both standing as in the start "
                        "frame, the framing never changes. Light steady snowfall. [0-3.5s] Takumi, looking out at the "
                        "snow beyond the end of the rails, says quietly, SPEAKING ALOUD, his lips visibly moving in sync; "
                        "Rin is SILENT, lips pressed together. [3.5-4.5s] Rin lowers her camera and looks at him. "
                        "[4.5-7s] Rin answers softly, SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT, "
                        "lips pressed together. [7-8s] He turns his head and looks at her. " + LIPS_SILENT),
             "speaker": "Takumi, then Rin (each speaking aloud on camera with clearly visible lip movement; saying "
                        "exactly these words, nothing added)",
             "line": "線路の先には、何もないんです。 — …だから撮りたいの。",
             "caption": "\"There's nothing past the end of the tracks.\"\n\"…That's why I want to photograph it.\"",
             "caption_parts": [[0.4, 3.5, "\"There's nothing past the end of the tracks.\""],
                               [4.6, 7.4, "\"…That's why I want to photograph it.\""]],
             "audio": "Soft wind, falling snow, their two quiet voices. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal view, both standing, the framing never "
                        "changes. Light steady snowfall. [0-3s] Rin turns toward Takumi and slowly raises her film camera "
                        "to her eye, pointing it at HIM. [3-5s] Takumi, caught off guard, turns his face away and tugs "
                        "his rust-orange scarf up over his chin, hiding a small embarrassed smile. [5-6s] The shutter "
                        "clicks. [6-8s] Rin lowers the camera with a quiet, teasing little smile; snow keeps falling. "
                        "NOBODY SPEAKS: both mouths stay closed the whole time."),
             "mute": True,
             "audio": "Soft wind, falling snow, one crisp film-camera shutter click at about 5.5 s, a soft breath of a "
                      "laugh from Rin with no words. No voices."},
        ],
        switch=[{"shot": 2, "refs": "refs_s3e03c"}, {"shot": 3, "refs": "refs_s3e03d"}, {"shot": 4, "refs": "refs_s3e03e"}],   # 2: + Rin portrait for her entrance; 3: shot 2's last frame
        corner_tag="あと8日 · 8 days left",
        first_frame="refs_s3e03/opening.png",
        handoff_pick=True,
        )

S.hooks.update({1: "This station closes\nin 10 days."})
S.hooks.update({3: "This is where\nthe tracks end."})
S.hooks.update({2: "One train a day.\nShe missed it."})
S.music_options.update({1: {
    "A_snowpiano": "Sparse felt piano and soft bowed strings, cold and tender, around 64 BPM, distant wind, nostalgic.",
    "B_musicbox": "A slow, fragile music-box melody over a warm string pad, wintry and lonely, around 60 BPM.",
    "C_guitar": "Gentle fingerpicked nylon guitar with soft piano chords, quiet and hopeful, around 70 BPM.",
    "D_ambient": "Minimal ambient score: warm drones, glassy bells and a slow piano motif, like falling snow, around 56 BPM.",
}})

EP2_SCORE = ("A tender, intimate winter score built on warm Rhodes electric piano and a delicate music-box melody, around "
             "64 BPM, no drums at first. 0-8 s (she is alone, stranded): a lone music-box melody, slow and fragile, over a "
             "faint low pad, lonely and cold, with space for a door creaking open near the end. 8-16 s (he comes in and pours "
             "her tea): warm Rhodes chords enter underneath the music box, like warmth spreading from a stove; a soft round "
             "bass joins. 16-24 s (he tells her the next train is tomorrow; she sighs): pull back almost to silence under the "
             "dialogue, just sustained Rhodes chords and a few music-box notes, gentle and resigned. 24-32 s (she asks if there "
             "is anywhere to stay; he almost smiles): a light brushed beat and a short rising Rhodes phrase lift the mood, "
             "ending on a warm, hopeful, slightly unresolved chord, like the first thaw between two strangers. The music "
             "starts right away at a quiet but audible level (no silent intro), stays soft under the dialogue, and fills the "
             "WHOLE length with no early ending.")
S.music_options.update({2: {f"M{k}_ep2score": EP2_SCORE for k in (1, 2, 3, 4)}})   # 4 takes of the episode-written score
S.music_override.update({2: (EP2_SCORE, 0.30)})   # user picked take M3 (output/…/music_options/opt_M3_ep2score.mp3)

# Ep 1 FINAL (11 Nov): shot 4 = hand-off test take 3, look-away cut + 6-frame motion-interpolated join, end trimmed at the mug sip,
# title card + hook + corner tag, music L (cinematic snow bells). Frozen in output/lasttrain_s3e01_platform/episode_locked.json.
S.lock(1)
# Ep 2 FINAL (11 Nov): shots = take 2 / take 1 / take 6 (no cup) / take 2; music M3 (episode-written Rhodes + music box).
S.lock(2)

if __name__ == "__main__":
    S.main()
