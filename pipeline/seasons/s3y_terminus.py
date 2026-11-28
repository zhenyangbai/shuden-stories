"""Season 3 — 終点 The Terminus, YOUTHFUL REWRITE with the new cast (11 Nov). Writes episodes/lasttrain_s3yeNN_*.json.

The old-cast episodes stay untouched in seasons/s3_terminus.py (eps 1–2 locked). Plan: project doc terminus-season3-youthful.md.
Takumi (24, rookie last attendant, mustard scarf) = portraits/s3/r6_takumi_5.png; Rin (22, photography student, cream
earmuffs, red scarf) = portraits/s3/r7_rin_4.png. Reference sets in portraits/final/{takumi,rin}_*.png.

    python3 seasons/s3y_terminus.py --only 1
    bash scripts/q.sh "episodes/lasttrain_s3ye01_bench.json --shots 1 --takes 3"
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, LIPS_SILENT, NOBODY_ELSE, DOORS_SHUT  # noqa: E402,F401

MUSIC = ("Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell "
         "lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. {extra}")
S = Season(code="s3y", title="The Terminus", tag_label="終点 THE TERMINUS", music=MUSIC, music_volume=0.30,
           film="youthful, romantic Japanese live-action TV drama")
episode = S.episode

TAKUMI = ("TAKUMI (matches the reference photos of the man with the mustard-yellow scarf): a handsome young Japanese man, the "
          "last attendant of this tiny station; medium-length black hair tucked behind one ear, a refined face, a faint "
          "shadow of stubble, quiet thoughtful eyes. Voice: low, calm, a little shy, few words.")
RIN = ("RIN (matches the reference photos of the young woman with the cream earmuffs and the cherry-red scarf): a pretty "
       "young Japanese woman, a photography student from Tokyo; dark hair in a messy half-up bun with loose strands and "
       "wispy see-through bangs, FLUFFY CREAM FAUX-FUR EARMUFFS that she wears in EVERY outdoor shot, bright curious eyes. "
       "Voice: soft, bright, a little teasing.")
SCALE = (" SIZE AND SCALE: Rin is a little shorter than Takumi — seated at the same distance from the camera, the top of "
         "her head is level with about his chin and her head is the same size as his.")
WEAR1 = ("WARDROBE (identical in every shot): Takumi wears his navy station-attendant greatcoat (no logos, no badges), his "
         "chunky mustard-yellow knitted scarf, brown trousers and dark boots, no hat, no gloves. Rin wears her fluffy cream "
         "earmuffs, her oversized cream puffer jacket, her cherry-red knitted scarf, dark trousers and brown boots, a small "
         "beige shoulder bag, and a vintage film camera (no visible brand) on a strap." + SCALE)

PLATFORM = ("A tiny old wooden terminus platform at the very end of a single snowy track in rural Hokkaido. A long weathered "
            "wooden bench stands across the frame in the foreground, seen dead STRAIGHT-ON and centred, running off both "
            "edges of the frame. Directly behind it, centred and softly out of focus, an old cream one-car diesel railcar "
            "with a red stripe faces the camera, standing still, its doors CLOSED, its windows glowing warm, nobody inside. "
            "Snow-heavy pines on both sides, an old warm lamp glowing at the top right. No signs, no lettering, no readable "
            "text anywhere. FIXED CAMERA: a locked-off, eye-level, perfectly frontal, symmetrical MEDIUM shot framed from "
            "just above head height down to about the knees, exactly as in the reference image. This exact angle never "
            "changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 1 — 10 days left: the bench (re-made with the new cast; same beats as the old FINAL + Rin's inner voice)
# ---------------------------------------------------------------------------------------------------------------
episode(1, "bench", "Ep 1: The Bench", [TAKUMI, RIN], WEAR1, PLATFORM,
        "Deep winter, BLUE HOUR just before dawn: deep cold blue light on the snow, warm amber from the lamp and the railcar's "
        "windows, light steady snowfall glinting gold in the lamplight, breath vapour and steam from the cup in the cold. MOOD: hushed, lonely, the last days of something — about to be interrupted.",
        "Takumi sits alone at the RIGHT end of the bench, facing the camera, holding a small steaming thermos cup in both "
        "hands; the rest of the bench is empty; the railcar stands behind, facing the camera, doors closed, windows glowing.",
        [
            {"prompt": ("One continuous take, the frame never moves. Takumi sits alone at the RIGHT end of the bench exactly "
                        "as in the start frame; the rest of the bench stays EMPTY. Light steady snowfall. NOBODY SPEAKS: his "
                        "mouth stays closed the whole time. [0-4s] He sits very still holding the steaming thermos cup in "
                        "both hands, breath and steam misting, looking ahead; he takes one small sip. [4-5.5s] A camera "
                        "shutter clicks somewhere off-screen to the LEFT. [5.5-8s] He slowly lowers the cup and turns his "
                        "head toward the LEFT edge of the frame, where the sound came from, faintly surprised. The railcar "
                        "behind stays exactly where it is, doors closed."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 1 · The Bench",
             "caption_parts": [[0.3, 5.0, "THE TERMINUS\nEp 1 · The Bench"]],
             "audio": "Wind, soft falling snow, the railcar's diesel engine idling low behind, then one crisp film-camera "
                      "shutter click off-screen at about 4.5 s. No voices."},
            {"prompt": ("Same locked-off frontal medium view, the framing does not change. Light steady snowfall. From the very "
                        "first frame Takumi is looking toward the LEFT edge of the frame, exactly as in the start frame. "
                        "[0-3s] Rin (exactly the young woman in the portrait reference: fluffy cream earmuffs, cherry-red "
                        "scarf, cream puffer jacket) walks in from the LEFT edge of the frame along the platform IN FRONT OF "
                        "the bench (between the bench and the camera), lowering her film camera from her eye; she never "
                        "walks through or behind the bench. [3-5s] She stops at the far LEFT end of the bench, turns and "
                        "sits down on it, leaving a WIDE empty gap of bench between them. [5-8s] She settles, rests the "
                        "camera in her lap and gives Takumi one brief curious sideways glance, then looks ahead. The camera "
                        "stays perfectly still. Rin does NOT touch her earmuffs, her hair or her scarf; her earmuffs stay "
                        "on the whole time. Takumi looks back ahead. NOBODY SPEAKS: both mouths stay closed the whole time."),
             "mute": True,
             "audio": "Footsteps crunching in snow, wind, the diesel engine idling. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both seated on the bench with a small "
                        "gap between them, exactly as in the start frame: NO cuts, NO cut to a closer shot, NO zoom, the framing never "
                        "changes for all 8 seconds. Light steady snowfall. [0-3.5s] Takumi, still looking straight ahead, "
                        "not at her, says quietly, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, lips "
                        "pressed together. [3.5-4.5s] Rin turns her head and looks at him. [4.5-7s] Rin answers with a "
                        "small smile, SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT, lips pressed "
                        "together. [7-8s] He glances at her for a moment. " + LIPS_SILENT),
             "speaker": "Takumi, then Rin (each speaking aloud on camera with clearly visible lip movement; saying "
                        "exactly these words, nothing added)",
             "line": "…撮るなら、今のうちですよ。 — だから来たんです。",
             "caption": "\"Take it while you still can.\"\n\"That's why I came.\"",
             "caption_parts": [[0.4, 3.4, "\"Take it while you still can.\""], [4.6, 7.2, "\"That's why I came.\""]],
             "audio": "Wind, soft snow, the diesel engine idling, their two quiet voices. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both seated as in the start "
                        "frame: NO cuts, NO cut to a closer shot, NO zoom, the framing never changes. Light steady snowfall. "
                        "[0-0.5s] The railcar's horn sounds once behind them. [0.5s onward] Behind them the railcar, its doors "
                        "staying CLOSED, starts to pull away immediately, moving straight back AWAY from the camera down the "
                        "track, getting smaller and smaller, its red tail lights glowing, until it is small in the distance "
                        "by the end. [0.5-3s] AT THE SAME TIME Takumi, looking ahead, says flatly, SPEAKING ALOUD, his lips "
                        "visibly moving in sync; Rin is SILENT, lips pressed together. [3-4s] Rin's eyes widen in shock, "
                        "lips closed. [4-8s] Rin slowly turns her head and shoulders to look back over her shoulder at the "
                        "departing railcar, her lips staying closed, utterly silent — she makes NO sound at all: no gasp, no "
                        "'ha', no word, no sigh; Takumi calmly takes a sip from his cup. " + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement, between 0.5 and 3 seconds; saying "
                        "exactly these words, nothing added). Rin never speaks aloud in this shot.",
             "line": "…今日の列車、あれだけですよ。",
             "caption": "\"That's the only train today.\"",
             "caption_parts": [[0.05, 2.4, "\"That's the only train today.\""], [2.55, 4.85, "(Rin, thinking) \"…Wait. No way.\""]],
             "voiceover": {"text": "…え。うそでしょ。", "at": 2.55, "voice": "Aoede",
                           "style": "[softly, stunned, a young woman's private inner thought, almost a whisper]", "gain": 1.6},
             "audio": "One long low diesel horn at the very start, the engine revving as the railcar pulls away and fades "
                      "into the distance, his quiet voice from 0.5 s, wind. Rin makes no sound at all. No other voices."},
        ],
        switch=[{"shot": 2, "refs": "refs_s3e01l"}],   # 2: Rin's portrait only (face guide; keeps shot 1's framing). 3–4: refs TBD
        corner_tag="あと10日 · 10 days left",
        refs="refs_s3e01m",
        first_frame="refs_s3e01m/opening.png",
        )   # handoff_pick off: all shots are chosen and hand-trimmed
# Ep 1 edit (12 Nov): shot 1 = take 2, shot 2 = take 3, shot 3 = take 1, shot 4 = take 5 with its first 18 frames (0.75 s, the
# moment both look away) cut: output/…/shot04_untrimmed_take5.mp4 → shot04.mp4; shot 4 captions/voiceover shifted by -0.75 s.
END1 = ' The music starts right away at a quiet but audible level (no silent intro), stays soft under the dialogue, lifts a little when the train pulls away near the end, and ends on an unresolved, hanging note like a cliffhanger. It fills the WHOLE length with no early ending.'
ARC1 = 'Score written to picture for a 31-second scene, following its beats exactly: 0-8 s: blue-hour dawn, a young man alone on a snowy platform bench, quiet and a little lonely — the music starts audibly from the very first second, sparse and soft. 8-16 s: a young woman walks in and sits at the other end of the bench — the music lifts with a light, curious, slightly playful melody, like something new beginning. 16-24 s: they exchange two quiet lines and look at each other — warm, tender, a gentle heart-flutter, staying soft under the voices. 24-31 s: the only train of the day pulls away behind them while she realises she has missed it — a small rising swell, then it drops to a single held, unresolved note at the very end, like a cliffhanger. No vocals. Fill the WHOLE 31+ seconds with no early ending.'
S.music_options.update({1: {
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, gentle gated drum machine entering at 8 s, around 78 BPM, nostalgic and dreamy. ' + ARC1,
    'CP2_mellowsax': 'Mellow Japanese city-pop instrumental: dreamy chorus-drenched clean guitar, warm Rhodes, a soft saxophone-like synth melody, round bass and laid-back drums, around 82 BPM, cosy and wistful. ' + ARC1,
    'CP3_lofi': 'Lo-fi city-pop instrumental: dusty vinyl crackle, warm detuned electric piano, a soft muted-guitar riff, mellow bass and a relaxed head-nod beat, around 80 BPM, intimate, warm and a little melancholy. ' + ARC1,
    'CP4_ballad': 'Slow 1980s Japanese city-pop ballad instrumental: lush DX7-style electric piano, shimmering synth strings, fretless bass, a gentle clean guitar melody and soft brushed drum machine, around 72 BPM, tender and heart-fluttering. ' + ARC1,
    'CP5_airy': 'Airy, sparkling winter city-pop instrumental: bright synth bells, light funky clean guitar, airy synth pads, smooth bass and crisp soft drums, around 90 BPM, stylish, hopeful and full of first-love excitement. ' + ARC1,
}})
S.music_override.update({1: (S.music_options[1]['CP1_winternight'], 0.30)})   # user picked CP1 (12 Nov): output/…/music_options/opt_CP1_winternight.mp3
S.hooks[1] = "This station closes\nin 10 days."

WAITING = ("The tiny old wooden waiting room of the terminus station: worn plank walls, one long wooden bench against the "
           "back wall facing the camera, a large frosted multi-pane window centred behind the bench with low golden "
           "sunrise light glowing through it over snowy fields, a cast-iron pot-bellied stove glowing orange at the RIGHT "
           "edge of the frame with a dented kettle steaming on top. No signs, no posters, no timetables, no readable text "
           "anywhere. FIXED CAMERA: a locked-off, eye-level, perfectly frontal, symmetrical MEDIUM shot framed from just "
           "above their heads down to about the knees, exactly as in the reference image; this exact angle never "
           "changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 2 — 9 days left: the stove (straight on from Ep 1: she missed the only train)
# ---------------------------------------------------------------------------------------------------------------
episode(2, "stove", "Ep 2: The Stove", [TAKUMI, RIN], WEAR1, WAITING,
        "Deep winter, just after sunrise: low golden light glowing through the frosted window behind them, rim-lighting "
        "her earmuffs and his hair, the stove's warm orange light on their faces from the side, faint breath vapour and "
        "steam. MOOD: stranded, shy, the first warmth between two strangers.",
        "Rin sits on the LEFT of the bench and Takumi on the RIGHT with a small gap between them, both facing the camera; "
        "Rin's hands are tucked into her sleeves, the camera in her lap; Takumi holds a small steaming ceramic teacup; the "
        "stove and kettle glow at the right edge.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame. NOBODY SPEAKS: "
                        "both mouths stay closed the whole time. Takumi holds a small steaming handleless ceramic teacup; "
                        "there is ONLY ONE cup in the scene. [0-2.5s] Rin, cold, rubs her hands together and blows into "
                        "them, breath misting. [2.5-4.5s] Takumi glances at her, hesitates, then holds his warm teacup out "
                        "toward her without a word. [4.5-8s] She takes the cup in both hands and their fingers touch on it "
                        "for a moment — both freeze, looking down at the cup — then he slowly lets go and she keeps holding "
                        "the cup in both hands, warming them, until the end. The cup never disappears. Rin does NOT touch her "
                        "earmuffs, hair or scarf."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 2 · The Stove",
             "caption_parts": [[0.3, 5.0, "THE TERMINUS\nEp 2 · The Stove"]],   # inner voice removed by the user (12 Nov)
             "audio": "The stove crackling, the kettle hissing softly, the soft clink of the ceramic cup. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both seated exactly as in the "
                        "start frame: NO cuts, NO zoom. Rin holds the steaming cup in both hands. [0-1s] She takes a small "
                        "sip. [1-3.5s] Takumi, looking ahead, not at her, says quietly, SPEAKING ALOUD, his lips visibly "
                        "moving in sync; Rin is SILENT, lips pressed together. [3.5-6s] Rin lowers the cup and glances back "
                        "over her shoulder at the frosted window, then lets out a small silent breath. [6-8s] She looks "
                        "down into the cup. Takumi's hands are empty, resting on his knees; he has NO cup and does not drink. "
                        + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying exactly these words, "
                        "nothing added). Rin never speaks in this shot.",
             "line": "次の列車は、明日の朝です。",
             "caption": "\"The next train is tomorrow morning.\"",
             "caption_parts": [[1.1, 3.7, "\"The next train is tomorrow morning.\""]],
             "audio": "The stove crackling, the kettle, his quiet voice, then only a soft breath and the stove. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both seated: NO cuts, NO "
                        "zoom. [0-1s] Takumi hesitates, glancing at the stove. [1-3.5s] Takumi, still looking at the stove, "
                        "says quietly, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, lips pressed together. "
                        "[3.5-8s] Rin slowly turns her head to look at him, the cup paused just below her lips, her eyebrows "
                        "rising a little in surprise; her lips stay closed. Takumi keeps looking at the stove. " + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying exactly these words, "
                        "nothing added). Rin never speaks aloud in this shot.",
             "line": "…上に、空いてる部屋、あります。",
             "caption": "\"…There's a spare room upstairs.\"",
             "caption_parts": [[1.1, 3.7, "\"…There's a spare room upstairs.\""], [4.3, 6.9, "(Rin, thinking) \"…Wait, what does that mean?\""]],
             "voiceover": {"text": "…それって、どういう意味？", "at": 4.2, "voice": "Aoede",
                           "style": "[softly, flustered, a young woman's private inner thought, almost a whisper]", "gain": 1.6},
             "audio": "The stove crackling, his quiet voice, then only the stove and the kettle. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both seated: NO cuts, NO "
                        "zoom. NOBODY SPEAKS ALOUD: both mouths stay closed the whole time. [0-3s] Takumi suddenly realises "
                        "how that sounded: his eyes widen, he turns his face away toward the window and rubs the back of his "
                        "neck, embarrassed, his ears going red. [3-6s] Rin hides a smile behind the cup, glancing sideways "
                        "at him. [6-8s] He glances back at her; their eyes meet; both quickly look away. Rin does NOT touch "
                        "her earmuffs, hair or scarf."),
             "mute": True,
             "caption": "(Takumi, thinking) \"…What am I saying?\"",
             "caption_parts": [[0.15, 2.25, "(Takumi, thinking) \"…What am I saying?\""]],
             "voiceover": {"text": "…何言ってんだ、俺。", "at": 0.05, "voice": "Puck",
                           "style": "[quietly embarrassed, under his breath]", "gain": 1.6},
             "audio": "The stove crackling, the kettle hissing. No voices."},
        ],
        corner_tag="あと9日 · 9 days left",
        refs="refs_s3e02h",
        first_frame="refs_s3e02h/opening.png",
        )
ARC2 = 'Score written to picture for a 31-second scene, following its beats exactly: 0-8 s: a cold little station waiting room at sunrise, she rubs her frozen hands and he quietly hands her his warm teacup, their fingers touch — the music starts audibly from the very first second, soft and warm, with a tiny sparkle at the touch. 8-16 s: he tells her the next train is tomorrow morning; she sighs — the music settles, gentle and a little wistful. 16-24 s: he awkwardly offers the spare room upstairs and she turns to him, surprised — a playful, curious little lift, like a heart skipping. 24-31 s: he realises how that sounded and turns away embarrassed while she hides a smile behind the cup — cute, warm and light, ending on a soft, unresolved, smiling chord. No vocals. Fill the WHOLE 31+ seconds with no early ending.'
S.music_options.update({2: {
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. ' + ARC2,
    'CP6_morningcafe': 'Morning city-pop instrumental: warm Rhodes chords, a light muted funky guitar, soft round bass, a gentle shaker and rim-click groove, a sparkling vibraphone melody, around 84 BPM, cosy, sunny and sweet. ' + ARC2,
    'CP7_cutecitypop': 'Cute, playful city-pop instrumental: bouncy electric piano, a plucky synth melody with a glockenspiel double, light slap-free bass, finger snaps and soft drums, around 92 BPM, shy, teasing and heart-fluttering. ' + ARC2,
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC2,
    'CP9_lofi_citypop': 'Lo-fi city-pop instrumental: dusty vinyl crackle, warm detuned Rhodes, a mellow chorus guitar riff, round bass and a relaxed head-nod beat, a little toy-piano sparkle, around 80 BPM, intimate, warm and a little playful. ' + ARC2,
}})
S.music_override.update({2: (S.music_options[2]['CP7_cutecitypop'], 0.30)})   # user picked CP7 (12 Nov)
S.hooks[2] = "One train a day.\nShe missed it."

# Ep 2 edit (12 Nov): shots = take 1 / take 2 / take 2 / take 3; shot 4: first 24 frames (both facing the camera) cut and
# 6 motion-interpolated frames added from shot 3's last frame (net -0.75 s; original output/…/shot04_untrimmed_take3.mp4).
ENDLINE = ("The very END of the single railway line: an old weathered wooden buffer stop (a heavy timber frame with a small "
           "round red lamp on top, no signs, no lettering) stands in the CENTRE foreground, its snowy top beam at about "
           "waist height between the two people; behind it the two snowy rails run straight back away from the camera "
           "toward the tiny wooden station far in the distance; bare birch trees and deep snow on both sides, mountains on "
           "the horizon. No signs, no lettering, no readable text anywhere. FIXED CAMERA: a locked-off, standing eye-level, "
           "perfectly frontal, symmetrical MEDIUM shot framed from just above their heads down to about the knees, exactly "
           "as in the reference image; this exact angle never changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 3 — 8 days left: the end of the line (the buffer-stop legend)
# ---------------------------------------------------------------------------------------------------------------
episode(3, "endofline", "Ep 3: The End of the Line", [TAKUMI, RIN], WEAR1 + " Rin also wears her cherry-red knit mittens.",
        ENDLINE,
        "Deep winter, a crisp sunny morning: deep blue sky, low sunlight from the side lighting their faces warmly, long "
        "blue shadows on the snow, fine glittering diamond dust (tiny ice crystals) drifting in the air, NO falling snow, "
        "breath vapour. MOOD: fresh, bright, playful, a first flirtation.",
        "Rin stands on the LEFT of the buffer stop and Takumi on the RIGHT, both facing the camera, the buffer stop's snowy "
        "top beam between them in the foreground.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame. Glittering diamond "
                        "dust drifts in the sunlight. [0-4.5s] Takumi brushes the snow off the top beam of the buffer stop "
                        "with his bare hand, as he does every morning; Rin raises her film camera and takes a photo of the "
                        "buffer stop, then lowers it. [4.8-6.8s] Takumi, still looking down at the beam, not at her, says "
                        "quietly, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, lips pressed together. "
                        "[6.8-8s] Rin just smiles to herself, lips closed. Rin does NOT touch her earmuffs, hair or scarf. "
                        + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying exactly these words, "
                        "nothing added). Rin never speaks in this shot.",
             "line": "…帰らなかったんだ。",
             "caption": "\"…So you didn't go home.\"",
             "caption_parts": [[0.3, 4.6, "THE TERMINUS\nEp 3 · The End of the Line"], [5.0, 7.0, "\"…So you didn't go home.\""]],
             "audio": "Wind, the soft crunch of snow, a hand brushing snow off wood, one film-camera shutter click at about "
                      "3 s, his quiet voice. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both standing exactly as in "
                        "the start frame: NO cuts, NO zoom. [0-1s] Takumi looks down at the buffer stop. [1-5s] Takumi, a "
                        "little too casually, still looking at the buffer stop, not at her, says quietly, SPEAKING ALOUD, his "
                        "lips visibly moving in sync; Rin is SILENT, lips pressed together. [5-8s] Rin looks at him, then down "
                        "at the buffer stop, and a small mischievous smile spreads across her face, lips closed. "
                        + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying exactly these words, "
                        "nothing added). Rin never speaks in this shot.",
             "line": "ここ、ふたりで触ると、離れられないって。…地元の言い伝え。",
             "caption": "\"They say if two people touch this together, they can never part.\"",
             "caption_parts": [[1.1, 3.4, "\"They say if two people touch this together…\""], [3.4, 5.4, "\"…they can never part. Just a local legend.\""]],
             "audio": "Wind, the faint crunch of snow, his quiet voice. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both standing: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed the whole time. [0-2s] Rin, without hesitating, places "
                        "her red-mittened hand flat on the top beam of the buffer stop. [2-4s] She reaches over, takes "
                        "Takumi's bare hand and places it on top of her mittened hand on the beam. [4-8s] Takumi freezes, "
                        "staring down at their hands; Rin looks at their hands with a soft, satisfied smile. Their hands stay "
                        "together on the beam until the end. Rin does NOT touch her earmuffs, hair or scarf."),
             "mute": True,
             # inner voices removed by the user (12 Nov)
             "audio": "Wind, the soft rustle of a knitted mitten on wood. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, both standing with their hands "
                        "together on the buffer stop's beam as in the start frame: NO cuts, NO zoom. [0-1s] Rin looks up at "
                        "Takumi. [1-3.5s] Rin, teasing, says softly, SPEAKING ALOUD, her lips visibly moving in sync; Takumi "
                        "is SILENT, lips pressed together. [3.5-8s] Takumi turns his face away toward the distant station, "
                        "his ears going red, a small helpless smile; Rin keeps smiling at him. Their hands stay together on "
                        "the beam. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing "
                        "added). Takumi never speaks aloud in this shot.",
             "line": "…これで、離れられないね。",
             "caption": "\"…Now we can never part.\"",
             "caption_parts": [[1.1, 3.6, "\"…Now we can never part.\""]],
             "audio": "Wind, her soft voice, then only the wind. No other voices."},
        ],
        corner_tag="あと8日 · 8 days left",
        refs="refs_s3e03g",
        first_frame="refs_s3e03g/opening.png",
        )
ARC3 = "Score written to picture for a 31-second scene, following its beats exactly: 0-8 s: a crisp, sunny snowy morning at the very end of a railway line, he brushes snow off the old buffer stop while she takes a photo, then he quietly notices she didn't go home — the music starts audibly from the very first second, bright, fresh and light. 8-16 s: he casually tells her a local legend — the music turns a little curious and mysterious, gentle. 16-24 s: without hesitating she puts her hand on the buffer stop and pulls his hand on top of hers — a heart-fluttering sparkle, a sweet rising lift. 24-31 s: she teases him and he looks away, blushing — cute, playful and warm, ending on a soft, unresolved, smiling chord. No vocals. Fill the WHOLE 31+ seconds with no early ending."
S.music_options.update({3: {
    'CP7_cutecitypop': 'Cute, playful city-pop instrumental: bouncy electric piano, a plucky synth melody with a glockenspiel double, light bass, finger snaps and soft drums, around 92 BPM, shy, teasing and heart-fluttering. ' + ARC3,
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. ' + ARC3,
    'CP10_sunnydrive': 'Sunny, breezy city-pop instrumental: bright clean funky guitar, sparkling electric piano, a cheerful synth-bell hook, bouncy bass and crisp light drums, around 96 BPM, fresh, youthful and full of first-love excitement. ' + ARC3,
    'CP11_sweetbells': 'Sweet winter city-pop instrumental: twinkling glockenspiel and synth bells over warm Rhodes chords, soft round bass, gentle shaker and rim clicks, around 86 BPM, cute, airy and romantic. ' + ARC3,
    'CP12_playfulfunk': 'Playful light-funk city-pop instrumental: muted guitar cuts, a bubbly synth bass, a cheeky clavinet-like riff, a whistle-like synth melody, light claps, around 100 BPM, mischievous, bright and fun. ' + ARC3,
}})
S.music_override.update({3: (S.music_options[3]['CP1_winternight'], 0.30)})   # user picked CP1 (12 Nov)
S.hooks[3] = "Touch it together,\nand you'll never part."

TICKET = ("The tiny old wooden ticket window of the terminus station, seen from the waiting-room side: a worn wooden counter "
          "under an open sliding window in a weathered plank wall; inside the booth an old brass ticket-dating press, a small "
          "wooden rack of plain blank card tickets (no printing), an ink pad and a small wooden hand stamp; a single warm "
          "pendant lamp hangs above the counter inside; a window behind the booth shows a deep-blue snowy dusk. TAKUMI stands "
          "INSIDE the booth behind the counter; RIN stands OUTSIDE on the LEFT, leaning on the counter. No signs, no posters, "
          "no timetables, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, frontal MEDIUM shot framed from "
          "just above their heads down to about the waist, exactly as in the reference image; this exact angle never "
          "changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 4 — 7 days left: the ticket window (no inner voices)
# ---------------------------------------------------------------------------------------------------------------
episode(4, "ticketwindow", "Ep 4: The Ticket Window", [TAKUMI, RIN], WEAR1, TICKET,
        "Deep winter dusk: deep blue twilight outside, a single warm pendant lamp casting golden light on both faces and the "
        "counter, dust motes in the light, faint breath vapour. MOOD: nostalgic, tender, a first glimpse of who he is.",
        "Takumi stands inside the booth behind the counter stamping a card ticket with the brass press; Rin leans in at the "
        "counter on the LEFT, watching him, her face turned three-quarters toward him.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame. NOBODY SPEAKS: both "
                        "mouths stay closed the whole time. VERY SIMPLE, SLOW, MINIMAL MOVEMENT. [0-8s] Takumi stands still behind the "
                        "counter holding ONE small blank card ticket in both hands at chest height, looking down at it quietly "
                        "and fondly; once, slowly, he turns it over in his fingers. He does NOT stamp anything and does NOT touch "
                        "the brass press or the stamp; they stay still on the counter. Rin leans on the counter, watching him, a "
                        "small curious smile. Only gentle breathing and small blinks otherwise. Rin does NOT touch her "
                        "earmuffs, hair or scarf."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 4 · The Ticket Window",
             "caption_parts": [[0.3, 5.0, "THE TERMINUS\nEp 4 · The Ticket Window"]],
             "audio": "The soft hum of the lamp, wind outside, the faint rustle of card. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, exactly as in the start frame: "
                        "NO cuts, NO zoom. [0-1s] Rin lifts her chin from her hand and looks up at Takumi. [1-3.5s] Rin asks "
                        "softly, SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT, lips pressed together. "
                        "[3.5-8s] Takumi pauses and looks down at the card ticket lying on the counter, thinking, his hands "
                        "still; Rin waits, watching him, lips closed. Minimal, slow movement. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing "
                        "added). Takumi never speaks in this shot.",
             "line": "…どうして、ここを選んだの？",
             "caption": "\"…Why did you choose this place?\"",
             "caption_parts": [[1.1, 3.7, "\"…Why did you choose this place?\""]],
             "audio": "The lamp's hum, wind outside, her soft voice. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, exactly as in the start frame: "
                        "NO cuts, NO zoom. Minimal, slow movement. [0-1s] Takumi keeps looking down at the card ticket on the counter. "
                        "[1-5s] Takumi, looking down at the ticket, not at her, says quietly, SPEAKING ALOUD, his lips visibly moving in sync; Rin is "
                        "SILENT, lips pressed together. [5-8s] Rin's face softens into a gentle smile as she looks at him; "
                        "Takumi glances up at her. " + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing "
                        "added). Rin never speaks in this shot.",
             "line": "じいちゃんの駅だから。最後まで、見届けたくて。",
             "caption": "\"It was my grandpa's station. I want to see it through to the end.\"",
             "caption_parts": [[1.1, 3.0, "\"It was my grandpa's station.\""], [3.0, 5.4, "\"I want to see it through to the end.\""]],
             "audio": "The lamp's hum, wind outside, his quiet voice. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off frontal medium view, exactly as in the start frame: "
                        "NO cuts, NO zoom. ONLY THESE FEW SIMPLE, SLOW MOVEMENTS, nothing else. "
                        "[0-1.5s] Rin lays her bare LEFT hand flat on the counter, palm down, fingers together, between them; her "
                        "LEFT hand stays flat on the counter until 4s. Her right hand stays down at her side, out of the way. "
                        "[1.5-2.3s] Takumi presses the small wooden hand stamp once onto the open blue ink pad on the counter. "
                        "[2.3-3.5s] He presses the inked stamp gently straight down onto the BACK OF HER LEFT HAND — in the "
                        "centre of the back of the hand, between the knuckles and the wrist, NOT on her fingers — ONE time, "
                        "holds it for a moment, lifts it straight up and puts it down on the counter. His other hand stays still. "
                        "[3.5s onward] A CLEARLY VISIBLE STAMP MARK is now printed in the CENTRE OF THE BACK OF HER LEFT HAND "
                        "(not on the fingers): a bold DARK-BLUE INK SNOWFLAKE, about the size of a large coin, crisp and easy "
                        "to see against her pale skin (a simple six-armed snowflake shape, no letters). Her fingers have NO "
                        "marks. The snowflake stays on the back of her LEFT hand, clearly visible, until the very end of the "
                        "shot — it never moves, fades or disappears, and there is only ONE snowflake. "
                        "[4-5s] Rin raises her LEFT hand to chest height and turns the back of it toward the camera to look at "
                        "the blue snowflake, then turns her face toward Takumi so her face and mouth are clearly visible to the "
                        "camera; she keeps her LEFT hand raised with the snowflake on its back facing the camera until the end. "
                        "[5-7.5s] Rin, smiling, says exactly ONE short line, SPEAKING ALOUD, her lips clearly opening and "
                        "closing with every syllable, in sync. "
                        "[7.5-8s] Rin keeps smiling with her lips closed. "
                        "Takumi is SILENT the whole time, lips pressed together; after the stamp he looks away with a shy, "
                        "embarrassed smile. Nobody touches anything else. " + LIPS_SILENT),
             "speaker": "Rin only, one line only, between 5 and 7.5 seconds, speaking aloud with clearly visible lip "
                        "movement. She says EXACTLY these six syllable groups and nothing else — no word before them (no 「いや」, no 「えー」), no word after them: 「洗えないじゃん、これ。」 Takumi never speaks.",
             "line": "…洗えないじゃん、これ。",
             "caption": "\"…Now I can't wash this off.\"",
             "caption_parts": [[5.1, 7.6, "\"…Now I can't wash this off.\""]],
             "audio": "The lamp's hum, two soft taps of a rubber stamp (ink pad, then her hand), wind outside, her soft voice. No other voices."},
        ],
        corner_tag="あと7日 · 7 days left",
        refs="refs_s3e04g",
        first_frame="refs_s3e04g/opening.png",
        )
ARC4 = "Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a tiny old ticket window at snowy dusk under a warm lamp, he quietly looks at an old card ticket while she watches him — the music starts audibly from the very first second, warm, nostalgic and gentle. 8-16 s: she softly asks why he chose this place — curious and tender, staying soft under the voice. 16-24 s: he says it was his grandpa's station and he wants to see it through to the end — touching, a small emotional swell. 24-32 s: she holds out her hand and he stamps a little snowflake on it; she grins — sweet, playful sparkle, ending on a soft, unresolved, smiling chord. No vocals. Fill the WHOLE 32+ seconds with no early ending."
S.music_options.update({4: {
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. ' + ARC4,
    'CP7_cutecitypop': 'Cute, playful city-pop instrumental: bouncy electric piano, a plucky synth melody with a glockenspiel double, light bass, finger snaps and soft drums, around 92 BPM, shy, teasing and heart-fluttering. ' + ARC4,
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC4,
    'CP13_duskradio': 'Dusk-radio city-pop instrumental: warm Rhodes chords, a mellow nylon-guitar melody, soft synth pads, round bass and a gentle laid-back beat, a little music-box sparkle, around 80 BPM, nostalgic, warm and intimate. ' + ARC4,
    'CP11_sweetbells': 'Sweet winter city-pop instrumental: twinkling glockenspiel and synth bells over warm Rhodes chords, soft round bass, gentle shaker and rim clicks, around 86 BPM, cute, airy and romantic. ' + ARC4,
}})
S.music_override.update({4: (S.music_options[4]['CP13_duskradio'], 0.30)})   # user picked CP13 (12 Nov)
S.hooks[4] = "He's the last attendant\nthis station will ever have."

WEAR5 = ("WARDROBE (indoors at night, identical in every shot): Rin wears NO earmuffs, an oversized cream cable-knit sweater and "
         "her cherry-red knitted scarf loosely around her neck. Takumi wears a grey hoodie and his chunky mustard-yellow knitted "
         "scarf. Both sit with their legs under the kotatsu quilt." + SCALE)
KOTATSU = ("A small old tatami room upstairs in the station house at night: a low wooden kotatsu table covered with a thick, soft "
           "patterned quilt (plain colours, no text); on the tabletop a few printed photographs, a small paperback book and a "
           "bowl of mandarin oranges; a window behind Takumi shows snow falling in the blue night. TAKUMI sits on the FAR side "
           "of the kotatsu facing the camera; RIN sits on the LEFT side of the kotatsu, turned three-quarters toward the camera. "
           "No signs, no posters, no screens, no readable text anywhere. FIXED CAMERA: a locked-off, seated eye-level MEDIUM "
           "shot, exactly as in the reference image; this exact angle never changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 5 — 6 days left: the kotatsu (his heater broke)
# ---------------------------------------------------------------------------------------------------------------
episode(5, "kotatsu", "Ep 5: The Kotatsu", [TAKUMI, RIN], WEAR5, KOTATSU,
        "Deep winter night: the soft warm orange glow of the kotatsu heater leaking from under the quilt, one small warm "
        "table lamp, cold snow-blue moonlight through the window, gentle snow falling outside. MOOD: shy, cosy, heart-fluttering.",
        "Takumi sits on the far side of the kotatsu facing the camera holding a paperback; Rin sits on the left side looking "
        "at her printed photographs.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame. NOBODY SPEAKS: both "
                        "mouths stay closed the whole time. SIMPLE, SLOW, MINIMAL MOVEMENT. [0-8s] Rin quietly looks through "
                        "her printed photographs, sliding one aside on the tabletop. Takumi holds the open paperback but is "
                        "clearly still cold: shoulders hunched, he pulls the kotatsu quilt a little higher and gives one small "
                        "shiver, pretending to keep reading. Snow falls outside the window."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 5 · The Kotatsu",
             "caption_parts": [[0.3, 5.0, "THE TERMINUS\nEp 5 · The Kotatsu"]],
             "audio": "A quiet night room: the faint hum of the kotatsu heater, wind against the window, the soft rustle of "
                      "photographs and a quilt. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. MINIMAL MOVEMENT. [0-1s] Rin glances up at Takumi. [1-2.5s] Rin asks softly, SPEAKING ALOUD, her "
                        "lips visibly moving in sync; Takumi is SILENT, lips pressed together. [2.5-3.5s] A short pause. "
                        "[3.5-5s] Takumi, eyes still on his book, answers briefly, SPEAKING ALOUD, his lips visibly moving in "
                        "sync; Rin is SILENT, lips pressed together. [5-8s] He gives a tiny shiver; Rin looks back down at her "
                        "photos, hiding a small smile, lips closed. " + LIPS_SILENT),
             "speaker": "Rin, then Takumi (each speaking aloud with clearly visible lip movement; saying EXACTLY these words "
                        "and nothing else — no word before or after them)",
             "line": "…寒い？ — …別に。",
             "caption": "\"…Cold?\"\n\"…Not really.\"",
             "caption_parts": [[1.1, 2.7, "\"…Cold?\""], [3.6, 5.2, "\"…Not really.\""]],
             "audio": "The heater's faint hum, wind outside, their two quiet voices. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed the whole time. MINIMAL MOVEMENT. [0-2s] Rin looks at her "
                        "photos and Takumi at his book, both still. [2-3s] At the SAME moment both of them suddenly FREEZE, "
                        "eyes widening slightly — under the quilt their feet have touched (the feet are NOT shown; only their "
                        "faces react). [3-5s] They glance at each other for a moment. [5-8s] Both quickly look back down — Rin at "
                        "her photos with pink cheeks, Takumi at his book without turning the page. Neither of them moves away."),
             "mute": True,
             "caption": "(Rin, thinking) \"…He's not moving his foot.\"",
             "caption_parts": [[5.7, 7.9, "(Rin, thinking) \"…He's not moving his foot.\""]],
             "voiceover": {"text": "…足、どけないんだ。", "at": 5.5, "voice": "OmniRin", "gain": 1.4},   # Omni-generated (output/lasttrain_s3ye05_vo_rin take 2)
             "audio": "The heater's faint hum, wind outside, a tiny rustle of the quilt at about 2 s. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS ALOUD: both mouths stay closed the whole time. MINIMAL MOVEMENT. [0-3s] Both stay "
                        "frozen, eyes down — Rin at her photos, Takumi at his book without turning the page. [3-5.5s] Takumi's "
                        "ears go red and he lifts the paperback slightly to hide the lower half of his face. [5.5-6.5s] At the "
                        "SAME moment they both steal a quick glance at each other. [6.5-8s] Both look back down at once, "
                        "smiling shyly. Neither of them moves away."),
             "mute": True,
             "caption": "(Takumi, thinking) \"…As if I could.\"",
             "caption_parts": [[0.5, 2.6, "(Takumi, thinking) \"…As if I could.\""]],
             "voiceover": {"text": "…どけられるわけ、ないだろ。", "at": 0.3, "voice": "OmniTakumi", "gain": 1.4},   # Omni-generated (output/lasttrain_s3ye05_vo_takumi take 2)
             "audio": "The heater's faint hum, wind outside, the soft rustle of a paperback. No voices."},
        ],
        corner_tag="あと6日 · 6 days left",
        refs="refs_s3e05g",
        first_frame="refs_s3e05g/opening.png",
        )
ARC5 = 'Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a cosy tatami room at night, snow falling outside, she looks through photos while he pretends to read under the kotatsu — the music starts audibly from the very first second, soft, warm and intimate. 8-16 s: she asks if he is cold, he says not really — gentle and a little playful, staying soft under the voices. 16-24 s: their feet touch under the kotatsu and both freeze — a small heart-skip pause, then a tender, fluttering lift. 24-32 s: neither moves away; they steal a glance and smile shyly — sweet, warm and shy, ending on a soft, unresolved, smiling chord. No vocals. Fill the WHOLE 32+ seconds with no early ending.'
S.music_options.update({5: {
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. ' + ARC5,
    'CP7_cutecitypop': 'Cute, playful city-pop instrumental: bouncy electric piano, a plucky synth melody with a glockenspiel double, light bass, finger snaps and soft drums, around 92 BPM, shy, teasing and heart-fluttering. ' + ARC5,
    'CP13_duskradio': 'Dusk-radio city-pop instrumental: warm Rhodes chords, a mellow nylon-guitar melody, soft synth pads, round bass and a gentle laid-back beat, a little music-box sparkle, around 80 BPM, nostalgic, warm and intimate. ' + ARC5,
    'CP14_midnightkotatsu': 'Late-night lo-fi city-pop instrumental: soft warm Rhodes, a gentle muted-guitar riff, a dreamy synth-bell melody, round bass, a soft brushed beat and faint vinyl warmth, around 76 BPM, cosy, shy and tender. ' + ARC5,
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC5,
}})
S.music_override.update({5: (S.music_options[5]['CP8_dreamyballad'], 0.30)})   # user picked CP8 (12 Nov)
S.hooks[5] = "His heater broke.\nThere's only one kotatsu."

WEAR6 = ("WARDROBE (identical in every shot): Rin wears NO earmuffs, her oversized cream puffer jacket and her cherry-red knitted "
         "scarf. Takumi wears his navy station-attendant greatcoat (no logos) and his chunky mustard-yellow knitted scarf." + SCALE)
BLIZZARD = ("The tiny old wooden waiting room of the terminus station at night during a fierce blizzard and a POWER CUT: all electric "
            "lights are OFF; the ONLY light is one small brass oil lantern with a warm flickering flame, standing on the long wooden "
            "bench between them; a frosted multi-pane window centred behind them shows snow driving sideways in the dark. RIN sits "
            "on the LEFT of the bench and TAKUMI on the RIGHT, facing the camera. No signs, no posters, no screens, no readable text "
            "anywhere. FIXED CAMERA: a locked-off, seated eye-level, frontal, symmetrical MEDIUM shot, exactly as in the reference "
            "image; this exact angle never changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 6 — 5 days left: the blizzard (power cut, first fight, almost-kiss). No inner voices.
# ---------------------------------------------------------------------------------------------------------------
episode(6, "blizzard", "Ep 6: The Blizzard", [TAKUMI, RIN], WEAR6, BLIZZARD,
        "Deep winter night, a howling blizzard: pitch dark except the warm flickering oil-lantern light on their faces from "
        "below, deep shadows, breath faintly visible in the cold. MOOD: tense, then raw and intimate.",
        "Rin sits on the left of the bench and Takumi on the right, a little apart, the oil lantern between them, both looking "
        "away from each other.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame. NOBODY SPEAKS: both "
                        "mouths stay closed the whole time. MINIMAL MOVEMENT. [0-8s] They sit apart on the bench, both stubbornly "
                        "looking away from each other — Rin down at her hands, Takumi toward the right — tense after an argument. "
                        "The lantern flame flickers; the window rattles in the wind; their breath mists in the cold. Rin glances "
                        "at him once, then looks away again."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 6 · The Blizzard",
             "caption_parts": [[0.3, 5.0, "THE TERMINUS\nEp 6 · The Blizzard"]],
             "audio": "A howling blizzard outside, wind rattling the window, the soft hiss of an oil lantern. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. MINIMAL MOVEMENT. [0-1.5s] Both still, looking away from each other. [1.5-4.5s] Takumi, still not "
                        "looking at her, says quietly and firmly, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, "
                        "lips pressed together. [4.5-8s] Rin flinches slightly and lowers her eyes, hurt, lips closed; Takumi "
                        "keeps looking away. " + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Rin never speaks in this shot.",
             "line": "…撮るなら、言ってよ。",
             "caption": "\"…If you're going to shoot me, ask first.\"",
             "caption_parts": [[1.6, 4.6, "\"…If you're going to shoot me, ask first.\""]],
             "audio": "The blizzard howling, the lantern's hiss, his quiet voice. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. MINIMAL MOVEMENT. [0-1.5s] Rin slowly turns her head and looks straight at Takumi. [1.5-6s] Rin "
                        "says softly but clearly, SPEAKING ALOUD, her lips visibly moving in sync, a short pause in the middle; "
                        "Takumi is SILENT, lips pressed together. [6-8s] Takumi slowly turns his head and looks back at her for "
                        "the first time; their eyes meet in the lantern light. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Takumi never speaks in this shot.",
             "line": "じゃあ言う。…撮りたい。ずっと。",
             "caption": "\"Then I'll say it. …I want to. Forever.\"",
             "caption_parts": [[1.1, 2.9, "\"Then I'll say it.\""], [2.9, 6.1, "\"…I want to. Forever.\""]],
             "audio": "The blizzard howling, the lantern's hiss, her soft voice. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed the whole time. SIMPLE, SLOW MOVEMENT. [0-4.5s] Looking into "
                        "each other's eyes, they slowly lean toward each other across the bench, their faces coming closer and "
                        "closer in the warm lantern glow, eyes half-closing. [4.5s] Just before their lips touch, the ceiling "
                        "lights suddenly snap back ON: the whole room floods with bright warm electric light. [4.8-8s] Startled, "
                        "they jerk apart and sit up straight, looking away from each other, flustered and embarrassed; Rin covers "
                        "her mouth with her hand; Takumi rubs the back of his neck. Their lips NEVER touch."),
             "mute": True,
             "audio": "The blizzard howling, the lantern's hiss, then at 4.5 s a sharp electric click and hum as the lights come "
                      "back on. No voices."},
        ],
        corner_tag="あと5日 · 5 days left",
        refs="refs_s3e06g",
        first_frame="refs_s3e06g/opening.png",
        )
ARC6 = 'Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a dark station waiting room in a blizzard during a power cut, lit by one oil lantern; they sit apart after an argument — the music starts audibly from the very first second, sparse, tense and melancholic. 8-16 s: he coldly tells her to ask before photographing him; she flinches — low, aching, a little sad, staying soft under the voice. 16-24 s: she turns and confesses she wants to photograph him forever; he finally looks at her — the music warms and swells, emotional and romantic. 24-28 s: they slowly lean in for a kiss in the lantern glow — the music builds, breath-held, heart-pounding, then CUTS to near silence at 28.5 s when the lights snap on. 28.5-32 s: they jump apart, flustered — a light, awkward, slightly comic little sting, ending on an unresolved chord. No vocals. Fill the WHOLE 32+ seconds with no early ending.'
S.music_options.update({6: {
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC6,
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. ' + ARC6,
    'CP15_blizzardballad': 'Moody late-night city-pop ballad instrumental: dark warm Rhodes chords, a lonely fretless-bass melody, shimmering synth pads like wind, a slow heartbeat-like drum machine, a soft saxophone-like synth lead in the swell, around 70 BPM, tense, aching and romantic. ' + ARC6,
    'CP16_neonsnow': 'Cinematic city-pop instrumental: slow pulsing analog synth arpeggio, lush 80s electric piano, airy pads, gated reverb drums entering at the swell, a yearning synth lead, around 76 BPM, dramatic, romantic and nostalgic. ' + ARC6,
    'CP13_duskradio': 'Dusk-radio city-pop instrumental: warm Rhodes chords, a mellow nylon-guitar melody, soft synth pads, round bass and a gentle laid-back beat, a little music-box sparkle, around 80 BPM, nostalgic, warm and intimate. ' + ARC6,
}})
S.music_override.update({6: (S.music_options[6]['CP8_dreamyballad'], 0.30)})   # user picked CP8 (12 Nov)
S.hooks[6] = "No train. No power.\nTheir first fight."

WEAR7 = ("WARDROBE (identical in every shot): Takumi wears his navy station-attendant greatcoat (no logos) with deep side pockets "
         "and his chunky mustard-yellow knitted scarf, no gloves. Rin wears her fluffy cream earmuffs, her oversized cream puffer "
         "jacket, her cherry-red knitted scarf, BARE hands (no mittens, no gloves) and a vintage film camera (no visible brand) "
         "on a strap." + SCALE)
BRIDGE = ("An old weathered wooden railway trestle bridge over a wide FROZEN river in rural Hokkaido at DAWN: a single snowy "
          "track runs straight away from the camera down the middle of the bridge, wooden handrails on both sides, snowy hills "
          "and bare birch trees beyond; the low rising sun sits exactly in the centre of the frame on the horizon with a tall "
          "glowing golden SUN PILLAR rising straight up from it into the pale pink-and-blue sky; glittering diamond dust in the "
          "air. RIN stands on the LEFT and TAKUMI on the RIGHT, side by side on the bridge, facing the camera. No signs, no "
          "lettering, no readable text anywhere. FIXED CAMERA: a locked-off, standing eye-level, perfectly frontal, symmetrical "
          "MEDIUM shot, exactly as in the reference image; this exact angle never changes. " + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Ep 7 — 4 days left: THE LAST PHOTO (redo 13 Nov, option D; opening B). The hands/pocket version is archived in output/lasttrain_s3ye07_bridge_v1hands.
# ---------------------------------------------------------------------------------------------------------------
BRIDGE_D = ("An old weathered wooden railway trestle bridge over a wide FROZEN river in rural Hokkaido at DAWN: the snowy "
            "track and wooden handrail recede behind them, snowy hills and bare birch trees beyond; the low rising sun glows "
            "on the horizon exactly in the centre of the frame BETWEEN their heads, with a golden SUN PILLAR rising from it; "
            "glittering diamond dust in the air. RIN is on the LEFT and TAKUMI on the RIGHT, standing close, shoulders almost "
            "touching. No signs, no lettering, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, frontal "
            "MEDIUM CLOSE-UP from the chest up, both faces LARGE, exactly as in the reference image; this exact angle never "
            "changes. " + NOBODY_ELSE)
episode(7, "bridge", "Ep 7: The Bridge", [TAKUMI, RIN], WEAR7, BRIDGE_D,
        "Deep winter dawn: the rising sun backlighting them with warm golden rim light on hair, earmuffs and breath, soft "
        "light bouncing off the snow onto their faces, glittering diamond dust, NO falling snow. MOOD: luminous, sweet, "
        "playful, then bittersweet.",
        "Rin on the left holds her film camera near her chin with both hands, looking sideways up at Takumi with a teasing "
        "smile; Takumi on the right looks down at her, embarrassed.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "MINIMAL, SLOW MOVEMENT. [0-3s] Rin looks up at Takumi with a teasing smile, holding her film camera "
                        "near her chin; both mouths closed. [3-5s] Rin says one short line to him, SPEAKING ALOUD, her lips "
                        "visibly moving in sync; Takumi is SILENT, lips pressed together, looking away shyly. [5-8s] Rin turns "
                        "the camera around in her hands so the lens points back at the two of them, and starts to raise it. "
                        "Rin does NOT touch her earmuffs, hair or scarf. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else). Takumi never speaks in this shot.",
             "line": "一緒に撮ろう。",
             "caption": "THE TERMINUS\nEp 7 · The Bridge\n\"Let's take one together.\"",
             "caption_parts": [[0.3, 2.8, "THE TERMINUS\nEp 7 · The Bridge"], [3.1, 5.0, "\"Let's take one together.\""]],
             "audio": "A still, cold dawn: a faint wind, the soft creak of old wooden planks, her one quiet line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. ONLY THESE SIMPLE, SLOW MOVEMENTS. [0-1.5s] Rin holds her film camera out in front of them at "
                        "arm's length with her RIGHT hand, slightly above head height, the lens pointing back at their two "
                        "faces; the camera stays in her hand the whole time. [1.5-3.5s] Takumi, leaning down toward her, says "
                        "one short reluctant line, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, smiling. "
                        "[3.5-5s] Rin leans her head against his so they are CHEEK TO CHEEK, both looking up at the camera in her "
                        "hand. [5-5.5s] She presses the shutter once. [5.5-8s] They stay cheek to cheek a moment longer; Rin "
                        "laughs softly with her lips closed, Takumi smiles for the first time, a real shy smile. " + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else). Rin never speaks in this shot.",
             "line": "…写真、苦手なんだけど。",
             "caption": "\"…I hate having my photo taken.\"",
             "caption_parts": [[0.2, 2.3, "\"…I hate having my photo taken.\""]],
             "audio": "Faint wind, his one quiet line, then a single crisp mechanical film-camera SHUTTER CLICK at about 5 "
                      "seconds, a soft laugh. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. SMOOTH, CONTINUOUS MOVEMENT from the very first frame. [0-1.5s] Still cheek to cheek, Rin slowly lowers the "
                        "camera from above their heads down to her chest and holds it there; they ease apart a little but stay very "
                        "close, shoulders touching; both mouths closed. [1.5-3.5s] Rin, looking out at the sunrise, asks softly, "
                        "SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT, lips pressed together. [3.5-4.5s] A "
                        "short pause. [4.5-7s] Takumi, looking at the sunrise, answers quietly, SPEAKING ALOUD, his lips visibly moving in sync, with "
                        "a short pause in the middle; Rin is SILENT. [7-8s] Rin looks up at him, lips closed. " + LIPS_SILENT),
             "speaker": "Rin, then Takumi (each speaking aloud with clearly visible lip movement; saying EXACTLY these words "
                        "and nothing else — no word before or after them)",
             "line": "終わったら、どうするの？ — 札幌。…凛は？",
             "caption": "\"When it's over, what will you do?\"\n\"Sapporo. …And you, Rin?\"",
             "caption_parts": [[1.6, 3.6, "\"When it's over, what will you do?\""], [4.6, 7.1, "\"Sapporo. …And you, Rin?\""]],
             "audio": "Faint wind, the creak of wooden planks, their two quiet voices. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. They stand very close, shoulders touching; Rin holds her film camera lowered at her chest. MINIMAL "
                        "MOVEMENT. [0-1s] Rin lowers her eyes. [1-2.5s] Rin answers with one quiet word, SPEAKING ALOUD, her "
                        "lips visibly moving in sync; Takumi is SILENT, lips pressed together. [2.5-8s] Silence: both look out "
                        "at the sunrise, still standing close; Takumi's jaw tightens, his eyes sad, lips closed; Rin's fingers "
                        "tighten around the camera. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying EXACTLY this one word and nothing "
                        "else — no word before or after it). Takumi never speaks aloud in this shot.",
             "line": "…東京。",
             "caption": "\"…Tokyo.\"",
             "caption_parts": [[1.1, 2.6, "\"…Tokyo.\""], [4.6, 7.0, "(Takumi, thinking) \"…If only I could tell her not to go.\""]],
             "voiceover": {"text": "…行くなって、言えたら。", "at": 4.4, "voice": "OmniTakumi", "gain": 1.4},
             "audio": "Faint wind, her single quiet word, then only the wind and distant ice cracking. No other voices."},
        ],
        corner_tag="あと4日 · 4 days left",
        refs="refs_s3e07d",
        first_frame="refs_s3e07d/opening.png",
        )
S.hooks[7] = "4 days left.\nShe's photographed everything here. Except them."
ARC7 = 'Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: dawn on a snowy wooden bridge, a golden sun pillar; she teases him and says let\'s take a photo together — the music starts audibly from the very first second, light, warm and playful. 8-16 s: he grumbles that he hates photos, she lifts the camera and they lean cheek to cheek for a selfie, the shutter clicks — sweet, bubbly and heart-fluttering. 16-24 s: she lowers the camera and quietly asks what he will do when it is over; he says Sapporo, and asks about her — the music softens and slows, wistful, staying gentle under the voices. 24-32 s: she says Tokyo; silence; he thinks he wishes he could tell her not to go — tender, aching and bittersweet, ending on a soft, unresolved chord. No vocals. Fill the WHOLE 32+ seconds with no early ending.'
S.music_options.update({7: {
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC7,
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. ' + ARC7,
    'CP7_cutecitypop': 'Cute, playful city-pop instrumental: bouncy electric piano, a plucky synth melody with a glockenspiel double, light bass, finger snaps and soft drums, around 92 BPM, shy, teasing and heart-fluttering, slowing and softening for the bittersweet ending. ' + ARC7,
    'CP17_sunrisepolaroid': 'Sunrise city-pop instrumental: shimmering 80s electric piano, a bright chorus-guitar melody, warm synth pads, round bass and a soft laid-back beat, a little music-box sparkle, around 84 BPM, hopeful, sweet and nostalgic. ' + ARC7,
    'CP13_duskradio': 'Dusk-radio city-pop instrumental: warm Rhodes chords, a mellow nylon-guitar melody, soft synth pads, round bass and a gentle laid-back beat, a little music-box sparkle, around 80 BPM, nostalgic, warm and intimate. ' + ARC7,
}})
S.music_override.update({7: (S.music_options[7]['CP17_sunrisepolaroid'], 0.30)})   # user picked CP17 (13 Nov)

# ---------------------------------------------------------------------------------------------------------------
# Ep 8 — 3 days left: the lanterns (opening A, 13 Nov; option D tried, archived in output/lasttrain_s3ye08_lanterns_vD). Gallery offer; he tells her to go; Omni inner voice for Takumi in shot 4.
# ---------------------------------------------------------------------------------------------------------------
WEAR8 = ("WARDROBE (identical in every shot): Takumi wears his navy station-attendant greatcoat (no logos) and his chunky "
         "mustard-yellow knitted scarf, no gloves. Rin wears her fluffy cream earmuffs, her oversized cream puffer jacket and "
         "her cherry-red knitted scarf, bare hands; no bag, no camera, no phone. Each of them holds one small round glowing paper lantern (no writing) in both hands at waist height in every shot." + SCALE)
LANTERNS = ("The tiny old wooden terminus platform in rural Hokkaido at DUSK (blue hour): the snowy platform under the old "
            "wooden station eaves, a long string of round PAPER LANTERNS (plain cream and soft red paper, NO writing, NO "
            "letters, NO symbols) hanging along the eaves on the left and receding down the platform to the centre, glowing warm amber, snow-heavy pines and a deep blue-violet sky "
            "with a last band of pink. RIN stands on the LEFT and TAKUMI on the RIGHT, side by side facing the camera, each holding a small glowing paper lantern in both hands at waist height. No signs, "
            "no lettering, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, perfectly frontal, symmetrical MEDIUM shot from "
            "head to thighs, exactly as in the reference image; this exact angle never changes. " + NOBODY_ELSE)
episode(8, "lanterns", "Ep 8: The Lanterns", [TAKUMI, RIN], WEAR8, LANTERNS,
        "Blue-hour dusk: warm amber lantern light on their faces against the cold blue snow and sky, breath vapour glowing, "
        "NO falling snow. MOOD: tender at first, then quietly heartbroken.",
        "Rin on the left and Takumi on the right stand side by side facing the camera, each holding a glowing paper lantern in "
        "both hands at waist height, glancing at each other.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "MINIMAL, SLOW MOVEMENT. [0-2.5s] They stand side by side holding their glowing lanterns, glancing at "
                        "each other with small smiles; both mouths closed. "
                        "[2.5-3.3s] Rin's smile fades; she looks down at the lantern in her hands, not at him. [3.3-6.3s] Rin says one quiet line, "
                        "SPEAKING ALOUD, her lips visibly moving in sync, with a short pause in the middle; Takumi is SILENT, "
                        "lips pressed together, watching her. [6.3-8s] Rin keeps looking down at her lantern, lips closed. Both keep holding their lanterns the whole time. "
                        "Rin does NOT touch her earmuffs, hair or scarf. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Takumi never speaks in this shot.",
             "line": "東京のギャラリーが…展示しないかって。",
             "caption": "THE TERMINUS\nEp 8 · The Lanterns\n\"A gallery in Tokyo… wants to show my photos.\"",
             "caption_parts": [[0.3, 2.8, "THE TERMINUS\nEp 8 · The Lanterns"], [3.4, 6.4, "\"A gallery in Tokyo… wants to show my photos.\""]],
             "audio": "A still, cold dusk: faint wind, the soft rustle of paper lanterns, her one quiet line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. They stand side by side, each holding a glowing lantern in both hands. MINIMAL MOVEMENT. [0-3s] "
                        "Silence: Takumi looks down at the lantern in his hands, his jaw tight, lips closed; Rin waits, looking at him. "
                        "[3-6s] Takumi, still looking at his lantern, says one short line with a forced gentle smile, SPEAKING "
                        "ALOUD, his lips visibly moving in sync; Rin is SILENT, lips pressed together. [6-8s] Rin's eyes "
                        "glisten; both lips closed. " + LIPS_SILENT),
             "speaker": "Takumi only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Rin never speaks in this shot.",
             "line": "行けよ。いい写真なんだから。",
             "caption": "\"Go. They're good photos.\"",
             "caption_parts": [[3.1, 6.1, "\"Go. They're good photos.\""]],
             "audio": "Faint wind, the rustle of paper lanterns, his one quiet line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. They stand side by side, each holding a glowing lantern in both hands. MINIMAL MOVEMENT. [0-1s] Rin turns her head and looks up at Takumi. "
                        "[1-3s] Rin says one short, hurt line, SPEAKING ALOUD, her lips visibly moving in sync, her voice "
                        "small; Takumi is SILENT, lips pressed together. [3-8s] Silence: Takumi looks away down the platform, "
                        "lips closed; Rin keeps looking at him, hurt, lips closed. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Takumi never speaks in this shot.",
             "line": "…止めてくれないんだ。",
             "caption": "\"…So you won't stop me.\"",
             "caption_parts": [[1.1, 3.2, "\"…So you won't stop me.\""]],
             "audio": "Faint wind, the rustle of paper lanterns, her one small line, then silence. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed the whole time. [0-3s] Rin lowers her eyes, turns away "
                        "and walks slowly out of the frame to the LEFT, carrying her lantern; she is gone by 3 seconds. [3-8s] "
                        "Takumi stands alone holding his glowing lantern, looking toward where she went, then down; his eyes "
                        "sad, lips pressed together, completely still. " + LIPS_SILENT),
             "mute": True,
             "caption": "(Takumi, thinking) \"…The truth is, I don't want her to go.\"",
             "caption_parts": [[4.2, 7.2, "(Takumi, thinking) \"…The truth is, I don't want her to go.\""]],
             "voiceover": {"text": "…本当は、行ってほしくない。", "at": 4.0, "voice": "OmniTakumi", "gain": 1.4},
             "audio": "Faint wind, her soft footsteps in the snow fading away, the gentle rustle of paper lanterns. No voices."},
        ],
        corner_tag="あと3日 · 3 days left",
        refs="refs_s3e08g",
        first_frame="refs_s3e08g/opening.png",
        )
S.hooks[8] = "3 days left.\nShe got her dream offer. He told her to go."
ARC8 = 'Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: blue-hour dusk on a snowy station platform, the two of them holding glowing paper lanterns; she quietly tells him a Tokyo gallery wants to show her photos — the music starts audibly from the very first second, warm and tender but already wistful. 8-16 s: a long silence, then he tells her to go, that they are good photos — soft and restrained, staying gentle under his voice, a sad undertone. 16-24 s: she asks, hurt, so he won\'t stop her; he looks away — aching, the harmony darkening. 24-32 s: she walks away with her lantern, her footsteps fading; he stands alone and thinks that the truth is he doesn\'t want her to go — heartbroken and tender, a lonely melody, ending on a soft, unresolved chord. No vocals. Fill the WHOLE 32+ seconds with no early ending.'
S.music_options.update({8: {
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC8,
    'CP17_sunrisepolaroid': 'Sunrise city-pop instrumental: shimmering 80s electric piano, a bright chorus-guitar melody, warm synth pads, round bass and a soft laid-back beat, a little music-box sparkle, around 84 BPM, hopeful, sweet and nostalgic, turning wistful. ' + ARC8,
    'CP15_blizzardballad': 'Moody late-night city-pop ballad instrumental: dark warm Rhodes chords, a lonely fretless-bass melody, shimmering synth pads, a slow heartbeat-like drum machine, a soft saxophone-like synth lead, around 70 BPM, aching and romantic. ' + ARC8,
    'CP18_lanternlight': 'Twilight city-pop ballad instrumental: warm Wurlitzer electric piano, a gentle nylon-guitar melody, soft analog string pads, a music-box counter-melody, round bass and a very soft brushed beat, around 70 BPM, nostalgic, bittersweet and tender. ' + ARC8,
    'CP13_duskradio': 'Dusk-radio city-pop instrumental: warm Rhodes chords, a mellow nylon-guitar melody, soft synth pads, round bass and a gentle laid-back beat, a little music-box sparkle, around 80 BPM, nostalgic, warm and intimate. ' + ARC8,
}})
S.music_override.update({8: (S.music_options[8]['CP15_blizzardballad'], 0.30)})   # user picked CP15 (13 Nov)

# ---------------------------------------------------------------------------------------------------------------
# Ep 9 — 2 days left: the darkroom (opening B, 13 Nov: their Ep 7 selfie print hangs between them). Shut in for 3 minutes; shot 4 = she gives him the selfie print (the kiss version was dropped, 13 Nov). No inner voice.
# ---------------------------------------------------------------------------------------------------------------
WEAR9 = ("WARDROBE (indoors at night, identical in every shot): Rin wears NO earmuffs, an oversized cream cable-knit sweater and "
         "her cherry-red knitted scarf loosely around her neck. Takumi wears a grey hoodie and his chunky mustard-yellow knitted "
         "scarf. Nobody holds anything." + SCALE)
DARKROOM = ("A TINY makeshift DARKROOM in the old station storeroom at night, lit ONLY by a single deep-RED safelight bulb at the top "
            "centre; everything bathed in rich red light with deep shadows; old wooden plank walls, a closed wooden door in the "
            "background, a narrow counter with developing trays and unlabelled brown bottles, wet photo prints hanging from a thin "
            "line with wooden pegs — one print hangs in the CENTRE between them showing the two of them cheek to cheek in a snowy "
            "selfie; it stays exactly where it is. RIN is on the LEFT and TAKUMI on the RIGHT, shoulder to shoulder, faces close. "
            "No signs, no lettering, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, frontal MEDIUM CLOSE-UP "
            "from the chest up, both faces LARGE, exactly as in the reference image; this exact angle never changes. " + NOBODY_ELSE)
episode(9, "darkroom", "Ep 9: The Darkroom", [TAKUMI, RIN], WEAR9, DARKROOM,
        "Only the deep red safelight: soft red highlights on skin and hair, deep shadows, faces clearly readable. MOOD: hushed, "
        "intimate, breath-held, then tender.",
        "Rin on the left and Takumi on the right stand shoulder to shoulder, faces close, looking up at the photo print of "
        "themselves hanging between them.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "MINIMAL MOVEMENT. [0-2.5s] Both look at the print hanging between them; both mouths closed. [2.5-3.5s] "
                        "Takumi turns his head toward the door behind them, about to leave. [3.5-6s] Rin quickly puts her hand on "
                        "his arm and says one urgent line in a hushed voice, SPEAKING ALOUD, her lips visibly moving in sync; "
                        "Takumi is SILENT, lips pressed together, and freezes. [6-8s] Takumi turns back to her; her hand stays on "
                        "his arm; both lips closed. " + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement, urgent but hushed; saying EXACTLY these "
                        "words and nothing else — no word before or after them). Takumi never speaks in this shot.",
             "line": "開けないで！フィルム、だめになる。",
             "caption": "THE TERMINUS\nEp 9 · The Darkroom\n\"Don't open it! The film will be ruined.\"",
             "caption_parts": [[0.3, 2.8, "THE TERMINUS\nEp 9 · The Darkroom"], [3.6, 6.1, "\"Don't open it! The film will be ruined.\""]],
             "audio": "A hushed tiny room: the faint hum of the safelight, a drip of water, her urgent whisper. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. They stand shoulder to shoulder, faces close. MINIMAL MOVEMENT. [0-1s] Takumi looks at Rin. "
                        "[1-2.5s] Takumi asks two quiet words, SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT. "
                        "[2.5-3.5s] A short pause. [3.5-5s] Rin answers with two quiet words, SPEAKING ALOUD, her lips visibly "
                        "moving in sync, not looking at him; Takumi is SILENT. [5-8s] Silence: they stand very close, not "
                        "looking at each other, both shy, lips closed. " + LIPS_SILENT),
             "speaker": "Takumi, then Rin (each speaking aloud with clearly visible lip movement; saying EXACTLY these words "
                        "and nothing else — no word before or after them)",
             "line": "…何分？ — …3分。",
             "caption": "\"…How long?\"\n\"…3 minutes.\"",
             "caption_parts": [[1.1, 2.6, "\"…How long?\""], [3.6, 5.1, "\"…3 minutes.\""]],
             "audio": "The steady TICK-TICK of a mechanical kitchen timer starts and continues, the faint safelight hum, their "
                      "two quiet voices. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. They stand shoulder to shoulder, faces close. MINIMAL MOVEMENT. [0-1.5s] Silence; Takumi takes a "
                        "breath. [1.5-4.5s] Takumi, turning to look at Rin, asks one quiet line, SPEAKING ALOUD, his lips "
                        "visibly moving in sync; Rin is SILENT, lips pressed together. [4.5-5.5s] Rin slowly turns to face him. "
                        "[5.5-7s] Rin answers softly, SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT. "
                        "[7-8s] They look into each other's eyes, faces very close, lips closed. " + LIPS_SILENT),
             "speaker": "Takumi, then Rin (each speaking aloud with clearly visible lip movement; saying EXACTLY these words "
                        "and nothing else — no word before or after them). Takumi's question is read いくなって いったら、こまる？ "
                        "in standard Tokyo Japanese and ENDS on the word こまる with a rising question intonation — he does NOT add "
                        "と, の, か or any other sound after こまる. Rin answers こまらない.",
             "line": "…行くなって言ったら、困る？ — …困らない。",
             "caption": "\"…If I told you not to go… would that be a problem?\"\n\"…No.\"",
             "caption_parts": [[1.6, 4.6, "\"…If I told you not to go… would that be a problem?\""], [5.6, 7.1, "\"…No.\""]],
             "audio": "The steady tick of the kitchen timer, the faint safelight hum, their two quiet voices. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NO KISS. SIMPLE, SLOW MOVEMENTS. [0-2s] Rin reaches up with her RIGHT hand and gently unclips the "
                        "photo print of the two of them from the line between them (the wooden peg stays on the line). [2-3s] She "
                        "presses the print into Takumi's hands at chest height; he holds it in both hands, the image facing him. "
                        "[3-4s] Rin, looking up at him, says two soft words, SPEAKING ALOUD, her lips visibly moving in sync; "
                        "Takumi is SILENT. [4-4.8s] A kitchen timer rings somewhere off to the side; they both glance toward the "
                        "sound, then back at each other. [4.8-7s] Takumi, holding the print, murmurs one soft line to her, "
                        "SPEAKING ALOUD, his lips visibly moving in sync; Rin is SILENT, smiling, lips closed. [7-8s] Rin laughs "
                        "softly with her lips closed; they stay close. " + LIPS_SILENT),
             "speaker": "Rin, then Takumi (each speaking aloud with clearly visible lip movement, softly; saying EXACTLY these "
                        "words and nothing else — no word before or after them)",
             "line": "…持ってて。 — …あと3分、ほしい。",
             "caption": "\"…Keep it.\"\n\"…I want 3 more minutes.\"",
             "caption_parts": [[3.2, 4.4, "\"…Keep it.\""], [4.9, 7.2, "\"…I want 3 more minutes.\""]],
             "audio": "The timer's steady tick, the soft rustle of photo paper, her two soft words, then at about 4 seconds the "
                      "bright RING of a mechanical kitchen timer bell, then quiet; his soft murmur, a soft laugh. No other voices."},
        ],
        corner_tag="あと2日 · 2 days left",
        refs="refs_s3e09g",
        first_frame="refs_s3e09g/opening.png",
        )
S.hooks[9] = "2 days left.\n3 minutes in the dark. They can't open the door."
ARC9 = 'Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a tiny red-lit darkroom at night; he turns to leave and she stops him — don\'t open the door, the film will be ruined — the music starts audibly from the very first second, hushed, intimate, a little suspenseful. 8-16 s: he asks how long, she says three minutes; a kitchen timer ticks; they stand close, shy — soft, tender, heart-fluttering, staying quiet under the voices. 16-24 s: he finally asks if it would be a problem if he told her not to go; she says no — the music slowly swells, warm and emotional. 24-32 s: she takes their photo off the line and gives it to him, keep it; the timer rings; he says he wants three more minutes; she laughs softly — sweet, glowing and romantic, ending on a soft, warm, unresolved chord. No vocals. Fill the WHOLE 32+ seconds with no early ending.'
S.music_options.update({9: {
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC9,
    'CP15_blizzardballad': 'Moody late-night city-pop ballad instrumental: dark warm Rhodes chords, a lonely fretless-bass melody, shimmering synth pads, a slow heartbeat-like drum machine, a soft saxophone-like synth lead in the swell, around 70 BPM, aching and romantic. ' + ARC9,
    'CP19_redlight': 'Intimate late-night city-pop instrumental: soft muted Rhodes, a ticking clock-like rim-click groove, a breathy synth-flute melody, warm fretless bass, gentle analog pads swelling in the second half, around 74 BPM, hushed, shy and romantic. ' + ARC9,
    'CP17_sunrisepolaroid': 'Sunrise city-pop instrumental: shimmering 80s electric piano, a bright chorus-guitar melody, warm synth pads, round bass and a soft laid-back beat, a little music-box sparkle, around 84 BPM, hopeful, sweet and nostalgic. ' + ARC9,
    'CP14_midnightkotatsu': 'Late-night lo-fi city-pop instrumental: soft warm Rhodes, a gentle muted-guitar riff, a dreamy synth-bell melody, round bass, a soft brushed beat and faint vinyl warmth, around 76 BPM, cosy, shy and tender. ' + ARC9,
}})
S.music_override.update({9: (S.music_options[9]['CP17_sunrisepolaroid'], 0.30)})   # user picked CP17 (13 Nov)

# ---------------------------------------------------------------------------------------------------------------
# Ep 10 — closing day: the terminus (opening = B edited, 13 Nov: same bench as Ep 1; Rin standing with her suitcase, Takumi seated). She waves goodbye and walks off; the last
# train leaves; she comes back and sits with NO gap. Finale A — she stays.
# ---------------------------------------------------------------------------------------------------------------
WEAR10 = ("WARDROBE (identical in every shot): Takumi wears his navy station-attendant greatcoat (no logos), his chunky "
          "mustard-yellow knitted scarf, brown trousers and dark boots, no hat, no gloves. Rin wears her fluffy cream earmuffs, her "
          "oversized cream puffer jacket, her cherry-red knitted scarf, dark trousers and brown boots, and carries a small vintage brown leather suitcase in her LEFT hand "
          "(the only suitcase)." + SCALE)
LASTNIGHT = ("The tiny old wooden terminus platform at the end of the single snowy track in rural Hokkaido on its LAST NIGHT: deep "
             "blue-black sky, gentle snowfall. A long weathered wooden bench stands across the frame in the foreground, seen dead "
             "STRAIGHT-ON and centred. Directly behind it, centred, the old cream one-car diesel railcar with a red stripe faces the "
             "camera, its windows and headlights glowing warm. Snow-heavy pines on both sides, an old warm lamp glowing at the top "
             "right. No signs, no lettering, no readable text, no destination board text anywhere. FIXED CAMERA: a locked-off, "
             "eye-level, perfectly frontal, symmetrical MEDIUM shot, exactly as in the reference image; this exact angle never "
             "changes. " + NOBODY_ELSE)
episode(10, "terminus", "Ep 10: The Terminus", [TAKUMI, RIN], WEAR10, LASTNIGHT,
        "Last night, deep winter: cold blue night, gentle falling snow, warm light from the railcar windows and the old lamp on "
        "their faces, breath vapour. MOOD: quiet, aching, then tender and warm.",
        "Rin stands on the left in front of the bench holding her small suitcase in her left hand, looking down at Takumi "
        "with a sad smile; Takumi sits alone on the right half of the bench, head bowed; the glowing railcar with its door "
        "open behind them.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "NOBODY SPEAKS: both mouths stay closed the whole time. SIMPLE, SLOW MOVEMENTS. [0-2.5s] Rin stands "
                        "still holding her suitcase, looking down at Takumi; he stays seated, head bowed. "
                        "[2.5-4.5s] She gives him a small sad smile and a little wave goodbye with her free RIGHT hand. "
                        "[4.5-8s] Carrying the suitcase, she walks away to the LEFT and out of the frame; she is gone by 7.5 seconds. Takumi stays seated "
                        "on the right, looking down at his hands; he does not wave. Rin does NOT touch her earmuffs, hair or scarf."),
             "mute": True,
             "caption": "THE TERMINUS\nEp 10 · The Terminus",
             "caption_parts": [[0.3, 4.5, "THE TERMINUS\nEp 10 · The Terminus"]],
             "audio": "A quiet snowy night: the idling rumble of the diesel railcar, soft snowfall, her footsteps crunching away "
                      "in the snow. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: Takumi's mouth stays closed the whole time. Rin is NOT in this shot. [0-2s] Takumi "
                        "sits alone on the right side of the bench, head bowed, completely still. [2-3s] Behind him the railcar's "
                        "doors slide shut. [3-8s] The railcar slowly pulls away, moving straight away from the camera down the "
                        "single track into the snowy dark, its rear lights shrinking; Takumi does not turn around, his eyes closed, "
                        "jaw tight."),
             "mute": True,
             "audio": "The hiss of the doors closing, the diesel engine revving and the railcar slowly rumbling away into the "
                      "distance, fading; then only the soft snowfall. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. The departing railcar is still visible far away down the track exactly as in the start frame, a small "
                        "glowing shape; it keeps slowly receding and fades into the snowy dark by about 4 seconds — it does NOT "
                        "vanish suddenly. [0-1.5s] Takumi sits alone, head bowed. "
                        "[1.5-2.5s] Rin walks back in from the LEFT carrying her suitcase, sets it down "
                        "on the snow and sits down right next to him with NO gap, her shoulder touching his. [2.5-5s] Rin, looking ahead, says one line "
                        "softly, SPEAKING ALOUD, her lips visibly moving in sync; Takumi lifts his head, stunned, SILENT, lips "
                        "pressed together. [5-5.5s] A short pause. [5.5-7.5s] Rin turns to him with a small smile and says three "
                        "soft words, SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT. [7.5-8s] Both lips closed. "
                        + LIPS_SILENT),
             "speaker": "Rin only (speaking aloud with clearly visible lip movement, softly; saying EXACTLY these words and "
                        "nothing else — no word before or after them). Takumi never speaks in this shot.",
             "line": "最後の列車、乗り遅れちゃった。 — …今度は、わざと。",
             "caption": "\"I missed the last train.\"\n\"…On purpose, this time.\"",
             "caption_parts": [[2.6, 5.1, "\"I missed the last train.\""], [5.6, 7.6, "\"…On purpose, this time.\""]],
             "audio": "Soft snowfall, her footsteps in the snow, her two soft lines. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. They sit side by side on the bench with NO gap, shoulders touching. The departing railcar is still a "
                        "tiny light far down the track exactly as in the start frame; it slowly fades away into the snowy dark — it "
                        "does NOT vanish suddenly. "
                        "[0-1s] Takumi looks at her. [1-3.5s] Takumi says one quiet line, a tearful half-smile, SPEAKING ALOUD, his "
                        "lips visibly moving in sync; Rin is SILENT. [3.5-4.2s] A short pause. [4.2-5.2s] Rin answers with one "
                        "soft word, SPEAKING ALOUD, her lips visibly moving in sync; Takumi is SILENT. [5.2-8s] Rin rests her head "
                        "on Takumi's shoulder; he leans his head gently against hers; both close their eyes, smiling, lips closed; "
                        "the old lamp at the top right slowly dims and goes out; snow keeps falling. " + LIPS_SILENT),
             "speaker": "Takumi, then Rin (each speaking aloud with clearly visible lip movement; saying EXACTLY these words "
                        "and nothing else — no word before or after them)",
             "line": "…次の列車は、もう来ないよ。 — 知ってる。",
             "caption": "\"…There won't be another train.\"\n\"I know.\"\nThe station closed. They didn't.",
             "caption_parts": [[0.2, 2.7, "\"…There won't be another train.\""], [3.3, 4.4, "\"I know.\""],
                               [5.0, 7.1, "The station closed.\nThey didn't."]],   # shot 4 start trimmed 28 fr + 6 interpolated (14 Nov)
             "audio": "Soft snowfall, his quiet line, her one soft word, then silence and the faint hum of the lamp fading out. "
                      "No other voices."},
        ],
        corner_tag="閉駅の日 · Closing day",
        refs="refs_s3e10g",
        first_frame="refs_s3e10g/opening.png",
        )
S.hooks[10] = "The last train leaves tonight.\nShe has a ticket."
ARC10 = 'Score written to picture for a 32-second season finale, following its beats exactly: 0-8 s: the last night at a snowy station, the last train waiting with its doors open; she stands with her suitcase, waves goodbye to him and walks away — the music starts audibly from the very first second, tender, sad and nostalgic. 8-16 s: he sits alone, head bowed, as the doors close and the last train slowly pulls away into the dark — aching, lonely, the melody thinning out. 16-24 s: footsteps; she comes back and sits right beside him — she missed the last train, on purpose this time — the music lifts with quiet joy and warmth, a hopeful swell. 24-32 s: he says there won\'t be another train, she says I know, rests her head on his shoulder, the station lamp goes out — full, warm and emotional, then softening to a gentle, glowing final chord with a long ring-out. No vocals. Fill the WHOLE 32+ seconds with no early ending.'
S.music_options.update({10: {
    'CP8_dreamyballad': 'Dreamy 80s city-pop ballad instrumental: lush DX7-style electric piano, airy synth strings, a soft flugelhorn-like synth melody, fretless bass and a slow brushed drum machine, around 72 BPM, tender and warm. ' + ARC10,
    'CP1_winternight': 'Winter-night city-pop instrumental, slow and romantic: glassy 80s FM electric piano chords, a soft synth-bell lead melody, smooth fretless bass, a gentle gated drum machine, around 78 BPM, nostalgic and dreamy. ' + ARC10,
    'CP17_sunrisepolaroid': 'Sunrise city-pop instrumental: shimmering 80s electric piano, a bright chorus-guitar melody, warm synth pads, round bass and a soft laid-back beat, a little music-box sparkle, around 84 BPM, hopeful, sweet and nostalgic. ' + ARC10,
    'CP15_blizzardballad': 'Moody late-night city-pop ballad instrumental: dark warm Rhodes chords, a lonely fretless-bass melody, shimmering synth pads, a slow heartbeat-like drum machine, a soft saxophone-like synth lead in the swell, around 70 BPM, aching and romantic. ' + ARC10,
    'CP20_lasttrain': 'Cinematic city-pop finale ballad instrumental: a solo felt-piano intro, then lush 80s electric piano, warm analog string pads, a soaring synth-lead melody in the swell, fretless bass and a slow gated drum machine entering for the reunion, around 72 BPM, bittersweet then triumphant and warm. ' + ARC10,
}})
S.music_override.update({10: (S.music_options[10]['CP17_sunrisepolaroid'], 0.30)})   # user picked CP17 (14 Nov)

S.lock(10)  # Ep 10 FINAL (14 Nov): opening = B edited (Rin standing with suitcase); shots = fill 2 (end-frame locked) / take 3 / take 3 (train kept receding) / take 1 (first 28 fr trimmed + 6 interpolated, lamp fade added in edit), no inner voice, music CP17
S.lock(9)   # Ep 9 FINAL (13 Nov): opening B; shots = take 2 / take 1 / take 3 (と muted) / photo fill 1 (end-frame locked, extra words muted, start re-aligned to shot 3), no inner voice, music CP17
S.lock(8)   # Ep 8 FINAL (13 Nov): opening A (D tried); shots = take 2 / take 2 / take 1 (0.3 s blend at cut) / take 3 (light denoise), Omni inner voice take 1, music CP15
S.lock(7)   # Ep 7 FINAL (13 Nov): The Last Photo — opening B; shots = take 2 / selfie fill 2 (end-frame locked) / take 1 / take 3 (audio denoised), Omni inner voice take 2, music CP17
S.lock(6)   # Ep 6 FINAL (12 Nov): shots = take 2/1/2/2, no inner voices, music CP8
S.lock(5)   # Ep 5 FINAL (12 Nov): shots = take 1/1/1/1, Omni inner voices (set 2), music CP8
S.lock(4)   # Ep 4 FINAL (12 Nov): shots = take 2 (new minimal) / take 1 / take 2 / take 15 (left-hand stamp), no inner voices, music CP13
S.lock(1)
S.lock(3)   # Ep 3 FINAL (12 Nov): shots = take 2 / take 1 / take 3 / take 1, no inner voices, music CP1
S.lock(2)   # Ep 2 FINAL (12 Nov)   # Ep 1 FINAL (12 Nov)

if __name__ == "__main__":
    S.main()
