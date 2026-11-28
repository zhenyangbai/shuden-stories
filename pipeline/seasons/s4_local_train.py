"""Season 4 — 各駅停車 The Local Train (Natsuki & Haru). Eps 3–10 rewritten 22 Nov 2026 (cold opens, Tokyo deadline). Writes episodes/lasttrain_s4eNN_*.json.

    python3 seasons/s4_local_train.py [--only N] [--dry-run]
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, LIPS_SILENT, NOBODY_ELSE  # noqa: E402,F401

# ---------------------------------------------------------------------------------------------------------------
# Season settings
# ---------------------------------------------------------------------------------------------------------------
MUSIC = ("Warm, nostalgic coastal-town instrumental: soft fingerpicked acoustic guitar and gentle solo cello, "
         "unhurried around 68 BPM, starting almost inaudibly from the very first second, tender and intimate. {extra}")
S = Season(code="s4",
           title="The Local Train",
           tag_label="各駅停車 THE LOCAL TRAIN",
           music=MUSIC,
           music_volume=0.30,
           film="warm, understated Japanese live-action TV drama")
tag, episode = S.tag, S.episode

# ---------------------------------------------------------------------------------------------------------------
# Cast & Wardrobe
# ---------------------------------------------------------------------------------------------------------------
NATSUKI = ("NATSUKI (matches the reference photos of the young woman in the oatmeal cardigan): a Japanese woman of about 25, "
           "a florist's assistant; soft shoulder-length dark-brown hair, gentle observant eyes, a calm warm face; "
           "always carrying a small kraft-paper-wrapped bouquet of autumn wildflowers (or a single wrapped stem). "
           "Voice: soft, clear, slightly shy.")
HARU = ("HARU (matches the reference photos of the young man in the charcoal overshirt): a Japanese man of about 28, "
        "a field sound recordist; neat dark hair, attentive thoughtful eyes, a quiet half-smile; carrying a small black "
        "handheld field audio recorder with a thin black wired monitor earphone. "
        "Voice: low, gentle, unhurried.")

WEAR1 = ("WARDROBE (identical in every shot): Natsuki wears a cozy oatmeal knit cardigan over a plain white tee, a long "
         "dark skirt, and carries her kraft-paper-wrapped wildflower bouquet. Haru wears a charcoal cotton overshirt "
         "over a heather-grey tee, dark trousers, and keeps his small black handheld field recorder with him.")

# ---------------------------------------------------------------------------------------------------------------
# Locations (8 distinct coastal-town settings along the local line)
# ---------------------------------------------------------------------------------------------------------------
TRAIN_CAR = ("Inside a quiet vintage wood-trimmed Japanese coastal local train car: green velvet bench seats facing "
             "each other across a narrow wooden aisle, wide windows framing the coastal sea outside. No signs, no "
             "lettering, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, symmetrical straight-on "
             "medium shot down the center aisle. This exact angle never changes. " + NOBODY_ELSE)

TRAIN_BENCH = ("Inside a quiet vintage wood-trimmed Japanese coastal local train car: a moss-green velvet bench seat "
               "runs horizontally across the frame, with a wide wood-framed train window directly behind them framing "
               "the golden-hour ocean. No signs, no lettering, no readable text anywhere. FIXED CAMERA: a locked-off, "
               "eye-level, symmetrical straight-on frontal MEDIUM shot framed from just above head height down to "
               "about the knees. This exact angle never changes. " + NOBODY_ELSE)

OVERPASS = ("A quiet pedestrian footbridge (rikkyo) spanning over coastal railway tracks at sunset: wire-mesh safety "
            "fence running horizontally behind them, warm amber sky and distant ocean out of focus. No signs, no "
            "lettering, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, straight-on medium shot "
            "along the walkway. This exact angle never changes. " + NOBODY_ELSE)

FLOWER_SHOP = ("Outside a tiny, warm-lit neighborhood flower shop on a quiet narrow Japanese street at dusk: blurred "
               "buckets of autumn flowers and warm amber shopfront glass behind. No signs, no lettering, no readable "
               "text anywhere. FIXED CAMERA: a locked-off, eye-level, straight-on medium shot from the street. "
               "This exact angle never changes. " + NOBODY_ELSE)

PIER = ("A quiet concrete coastal breakwater and seawall steps at low tide during golden hour: wide calm ocean "
        "horizon and soft pink-gold sky behind, gentle reflections on the water. No signs, no readable text anywhere. "
        "FIXED CAMERA: a locked-off, eye-level, straight-on medium shot along the seawall steps. This exact angle "
        "never changes. " + NOBODY_ELSE)

VENDING = ("A quiet rainy-evening alley beside a pair of softly glowing vending machines (blurred, no readable text or "
           "logos): wet asphalt reflecting warm white and amber light, steady rain falling behind. FIXED CAMERA: a "
           "locked-off, eye-level, straight-on medium shot under the narrow eave. This exact angle never changes. "
           + NOBODY_ELSE)

STATION = ("Inside a tiny, weathered wooden unmanned coastal train station waiting room at dusk: warm overhead bulb, "
           "open wooden doorway behind framing the dim blue sea and empty platform. No signs, no readable text anywhere. "
           "FIXED CAMERA: a locked-off, eye-level, straight-on medium shot facing the wooden bench and doorway. "
           "This exact angle never changes. " + NOBODY_ELSE)

KISSATEN = ("Inside a quiet, warm retro Japanese kissaten (coffee shop) at the window counter looking out toward the "
            "coastal train tracks at dusk: polished dark wood counter in the foreground, warm pendant lamp glow. No "
            "signs, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, straight-on medium shot across "
            "the counter. This exact angle never changes. " + NOBODY_ELSE)

CROSSING = ("At a quiet coastal neighborhood railway level crossing (fumikiri) at deep-indigo twilight: a yellow-and-"
            "black striped barrier arm cuts horizontally across the midground, soft red signal glow blurred behind. "
            "No signs, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, straight-on medium shot. "
            "This exact angle never changes. " + NOBODY_ELSE)


# ---------------------------------------------------------------------------------------------------------------
# Ep 1 — 野の花 The Wildflowers (Inside the Golden-Hour Coastal Local Train)
# ---------------------------------------------------------------------------------------------------------------
episode(1, "wildflowers", "Ep 1: The Last Car", [NATSUKI, HARU], WEAR1, TRAIN_BENCH,
        "Late-October golden hour, warm amber sunlight streaming through the wide train window behind them, ocean "
        "glinting outside. MOOD: quiet, sunlit, a small unspoken curiosity.",
        "Natsuki (left) and Haru (right) sit side-by-side on the same green velvet bench with a polite gap between "
        "them, facing forward; Natsuki holds her kraft-paper wildflower bouquet and Haru holds his small black field "
        "audio recorder.",
        [
            {"prompt": ("One continuous take, the frame never moves. Both seated on the green velvet bench as in the "
                        "reference. The train is MOVING steadily along the coast: outside the wide window behind them, "
                        "the sparkling ocean horizon and occasional utility poles glide continuously past from LEFT to "
                        "RIGHT, with gentle train sway. NOBODY SPEAKS: both mouths stay closed. [0-4s] Haru holds his "
                        "field recorder lightly in his lap, listening; Natsuki shifts the kraft-paper bouquet in her "
                        "hands, paper rustling softly. [4-8s] Haru glances slightly down at his recorder, then turns "
                        "his head slightly toward Natsuki's bouquet, faintly amused. " + LIPS_SILENT),
             "mute": True,
             "caption": "THE LOCAL TRAIN\nEp 1 · The Last Car",
             "caption_parts": [[0.3, 5.0, "THE LOCAL TRAIN\nEp 1 · The Last Car"]],
             "audio": "Rhythmic clack of local train rails, coastal wind, crisp rustle of kraft paper at 2s. No voices."},
            {"prompt": ("One continuous take, the frame never moves. The train is MOVING steadily along the coast in "
                        "the exact same direction: outside the wide window behind them, ocean waves and occasional "
                        "utility poles glide continuously from LEFT to RIGHT (never right to left). [0-3.5s] Natsuki "
                        "notices him looking, hugs the bouquet slightly closer, turns slightly toward him and asks "
                        "shyly, SPEAKING ALOUD, her lips visibly moving in sync; Haru is SILENT, lips closed. [3.5-8s] "
                        "Haru lowers the recorder slightly and smiles gently, shaking his head no, lips closed. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added)",
             "line": "あの…紙の音、入っちゃいました？",
             "caption": "\"Um… did the paper get in your recording?\"",
             "caption_parts": [[0.4, 3.3, "\"Um… did the paper get in your recording?\""]],
             "audio": "Train rail rhythm, Natsuki's quiet voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The train is MOVING steadily along the coast in "
                        "the exact same direction: outside the wide window behind them, ocean and occasional utility "
                        "poles glide steadily from LEFT to RIGHT (never right to left). [0-3.5s] Haru turns his head "
                        "slightly toward her and answers warmly, SPEAKING ALOUD, his lips visibly moving in sync; "
                        "Natsuki is SILENT, blinking in soft surprise. [3.5-8s] Both look forward as warm golden "
                        "sunlight glows on their hair. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added)",
             "line": "ええ。でも、悪くない音でしたよ。",
             "caption": "\"Yeah. Though it wasn't a bad sound.\"",
             "caption_parts": [[0.4, 3.3, "\"Yeah. Though it wasn't a bad sound.\""]],
             "audio": "Train rail rhythm, Haru's calm low voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The train is MOVING steadily along the coast in "
                        "the exact same direction: outside the wide window behind them, sparkling ocean and occasional "
                        "utility poles glide from LEFT to RIGHT (never right to left). NOBODY SPEAKS: both mouths stay closed. "
                        "[0-4s] Natsuki looks down at her wildflowers and hides a small smile. [4-8s] Haru presses "
                        "record again and rests the recorder lightly on his lap as golden light warms the carriage. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[6.2, 7.95, tag(1)]],
             "audio": "Soft click of a button, steady coastal train hum fading gently. No voices."},
        ],
        refs="refs_s4e01")

# ---------------------------------------------------------------------------------------------------------------
# Ep 2 — 陸橋 The Overpass (Pedestrian Footbridge at Sunset)
# ---------------------------------------------------------------------------------------------------------------
episode(2, "overpass", "Ep 2: The Overpass", [NATSUKI, HARU], WEAR1, OVERPASS,
        "Deep amber sunset over coastal railway tracks, breeze moving Natsuki's hair and flower petals. MOOD: warm "
        "recognition, slight shyness, sudden urgency.",
        "Haru stands ALONE on the right near the wire-mesh fence, one black wired earphone in his ear, holding his "
        "handheld field recorder; the left side of the walkway is EMPTY.",
        [
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS. [0-3s] Haru stands ALONE at the "
                        "fence with one wired earphone in, holding his field recorder as a local train rumbles softly "
                        "below. [3-6s] Natsuki walks in from the LEFT holding her kraft-paper bouquet, pauses in "
                        "recognition, and steps up beside him at the railing. [6-8s] She glances at the recorder in "
                        "his hand. " + LIPS_SILENT),
             "mute": True,
             "caption": "THE LOCAL TRAIN\nEp 2 · The Overpass",
             "caption_parts": [[0.3, 4.2, "THE LOCAL TRAIN\nEp 2 · The Overpass"]],
             "audio": "Distant train passing below, evening coastal wind, footsteps approaching from left. No voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-3.8s] Natsuki turns slightly toward him and "
                        "asks shyly, SPEAKING ALOUD, her lips visibly moving in sync; Haru is SILENT, caught slightly "
                        "by surprise. [3.8-8s] Haru lowers his field recorder slightly and turns his head toward her. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "あの、先週の電車のかた…ですよね？",
             "caption": "\"Um… you're from last week's train, right?\"",
             "caption_parts": [[0.4, 3.6, "\"Um… you're from last week's train, right?\""]],
             "audio": "Evening wind, Natsuki's soft clear voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-3.5s] Haru smiles warmly, glancing at her "
                        "wildflower bouquet, and replies, SPEAKING ALOUD, his lips visibly moving in sync; Natsuki is "
                        "SILENT, blinking in soft surprise. [3.5-8s] Natsuki looks down slightly, hiding a warm "
                        "smile. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "はい。野の花の人、ですよね。",
             "caption": "\"Yeah. The wildflowers, right?\"",
             "caption_parts": [[0.4, 3.2, "\"Yeah. The wildflowers, right?\""]],
             "audio": "Evening wind, Haru's gentle warm voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. [0-4s] "
                        "Natsuki holds her bouquet closer with a soft warm smile in the sunset light, thinking quietly "
                        "without moving her lips, while Haru looks gently at her. [4-8s] A local train passes below "
                        "behind the wire-mesh fence; both Natsuki and Haru calmly turn their heads together to watch "
                        "the train glide away below, quiet and unhurried. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[0.6, 3.4, "(Natsuki, thinking) \"He remembered.\""],
                               [6.2, 7.95, tag(2)]],
             "voiceover": {"text": "覚えててくれたんだ。", "at": 0.6, "voice": "Leda",
                           "style": "[softly, sweetly, like a young woman in her early twenties, touched]", "gain": 1.6},
             "audio": "Evening breeze, gentle local train passing below at 4s, quiet coastal sunset ambience. No voices."},
        ],
        refs="refs_s4e02")


# ===============================================================================================================
# Eps 3–10 — REWRITE (22 Nov 2026), from the review in the project doc claude/local-train-season4-review.md
#   • Season spine: her flower shop closes this month and she is moving to Tokyo on "the last Friday".
#     That is the deadline that gives every episode stakes, and every hook restates it.
#   • Cold opens: shot 1 is the charged line, with BOTH leads in frame from the first frame. No title card;
#     the series/episode tag stays at the end of shot 4.
#   • Friction: Ep 6 is a real argument; Ep 7 makes up. The recording is consensual (Ep 4: "delete it?" / "don't").
#   • Wardrobe moves with the calendar: autumn knits (3–4) → rain coats (5) → wool coats (6–10).
# ===============================================================================================================

# From Ep 3 on she no longer carries a bouquet in every scene; props are given per episode.
NATSUKI2 = ("NATSUKI (matches the reference photos of the young woman with soft shoulder-length dark-brown hair): a "
            "Japanese woman of about 25, a florist's assistant; soft shoulder-length dark-brown hair, gentle observant "
            "eyes, a calm warm face, smooth clear even skin with NO freckles. Voice: soft, clear, slightly shy.")

WEAR_AUTUMN = ("WARDROBE (identical in every shot): Natsuki wears a cozy oatmeal knit cardigan over a plain white tee and "
               "a long dark skirt. Haru wears a charcoal cotton overshirt over a heather-grey tee and dark trousers, and "
               "keeps his small black handheld field recorder with its thin black wired earphone.")
WEAR_RAIN = ("WARDROBE (identical in every shot): Natsuki wears a long navy trench coat over her oatmeal cardigan, her "
             "hair slightly damp from the rain. Haru wears a dark olive waxed field jacket over his charcoal overshirt "
             "and keeps his small black handheld field recorder with its thin black wired earphone.")
WEAR_COAT = ("WARDROBE (identical in every shot): Natsuki wears a camel wool coat over a cream turtleneck, a long dark "
             "skirt and a soft burgundy knit scarf. Haru wears a navy wool peacoat over a grey crew-neck knit and dark "
             "trousers, and keeps his small black handheld field recorder with its thin black wired earphone.")

TRAIN_BOX = ("Inside a quiet vintage wood-trimmed Japanese coastal local train car: a BOX SEAT of two short moss-green "
             "velvet benches facing each other under a wide wood-framed window with a small ledge, the sea outside. No "
             "signs, no hand straps, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, side-on medium shot "
             "from the aisle, both people in profile facing each other. This exact angle never changes. " + NOBODY_ELSE)

TWO_SHOT = (" Both faces are clearly readable from the very first frame: a CLOSE MEDIUM TWO-SHOT, framed from mid-chest "
            "up, the two of them filling the frame together.")

# ---------------------------------------------------------------------------------------------------------------
# Ep 3 — 花屋の軒先 The Flower Shop · the shop is closing
# ---------------------------------------------------------------------------------------------------------------
episode(3, "flowershop", "Ep 3: The Flower Shop", [NATSUKI2, HARU], WEAR_AUTUMN, FLOWER_SHOP + TWO_SHOT,
        "Warm amber shopfront glow spilling onto a quiet tiled street at dusk, a few emptied flower buckets stacked "
        "by the door. MOOD: a sweet meeting with sudden bad news underneath.",
        "Natsuki (left) and Haru (right, matching his attached reference portrait exactly) stand close together outside "
        "the warm-lit flower shop, facing each other in a three-quarter angle. Haru holds ONE warm canned coffee in "
        "each hand (two cans total). Natsuki holds a single kraft-paper-wrapped wildflower stem. Haru is only slightly "
        "taller than Natsuki.",
        [
            {"prompt": ("One continuous take, the frame never moves. Both stand together as in the reference, Haru "
                        "holding one canned coffee in each hand. [0-3.8s] Natsuki glances back at the stacked empty "
                        "buckets and tells him quietly, SPEAKING ALOUD, her lips visibly moving in sync; Haru is "
                        "SILENT, his smile fading in surprise. [3.8-8s] Haru looks from the buckets back to her face. "
                        + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "このお店、今月で閉まるんです。",
             "caption": "\"This shop closes at the end of the month.\"",
             "caption_parts": [[0.4, 3.6, "\"This shop closes at the end of the month.\""]],
             "audio": "Quiet dusk street, Natsuki's soft voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-4s] Haru holds one coffee can out toward her "
                        "and says gently but firmly, SPEAKING ALOUD, his lips visibly moving in sync; Natsuki is "
                        "SILENT, blinking. [4-6s] Natsuki takes the warm can in both hands, a surprised small smile. [6-8s] Haru "
                        "slips his own small coffee can into the side pocket of his charcoal overshirt and lets his "
                        "empty hands rest at his sides. "
                        + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "じゃあ、閉まるまで毎日来ます。",
             "caption": "\"Then I'll come every day until it closes.\"",
             "caption_parts": [[0.4, 3.6, "\"Then I'll come every day until it closes.\""]],
             "audio": "Quiet dusk street, Haru's gentle low voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-4s] Natsuki holds the single kraft-wrapped "
                        "wildflower stem out to him and says softly, SPEAKING ALOUD, her lips visibly moving in sync; "
                        "Haru is SILENT, touched. [4-8s] Haru takes the stem carefully with his free hand. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "じゃあ、これ。一本だけ、取っておいたんです。",
             "caption": "\"Then take this. I saved one for you.\"",
             "caption_parts": [[0.4, 3.8, "\"Then take this. I saved one for you.\""]],
             "audio": "Evening street hum, soft paper rustle, Natsuki's warm voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. [0-4.5s] "
                        "Haru looks down at the wildflower stem, smiling quietly; Natsuki watches his face, hiding a "
                        "shy smile behind her coffee can. [4.5-8s] They stand side by side under the amber shopfront "
                        "light as dusk deepens. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[1.0, 4.2, "(Natsuki, thinking) \"Truth is… I was hoping you'd come.\""],
                               [6.3, 7.95, tag(3)]],
             # Omni-generated inner voice (episodes/lasttrain_s4e03_vo_natsuki.json, take 1), cleaned and stored as
             # output/<ep>/voiceovers/vo_shot04_NatsukiOmni.wav; no style, so tts.synth reuses the file.
             "voiceover": {"text": "ほんとは、来るかなって待ってた。", "at": 1.0, "voice": "NatsukiOmni", "gain": 3.0},
             "audio": "Quiet evening ambience, soft clink of a coffee can. No voices."},
        ],
        refs="refs_s4e03")

# ---------------------------------------------------------------------------------------------------------------
# Ep 4 — 防波堤 The Pier · her voice on his recorder; "don't delete it, I'm leaving"
# ---------------------------------------------------------------------------------------------------------------
episode(4, "pier", "Ep 4: The Pier", [NATSUKI2, HARU], WEAR_AUTUMN, PIER + TWO_SHOT,
        "Soft pink-gold twilight over calm low-tide water, gentle sea breeze. MOOD: vulnerable, breath-catching reveal.",
        "Natsuki (left) and Haru (right) sit close together on the concrete seawall steps. Natsuki already has Haru's "
        "single black wired earphone in her right ear, the thin cable running to the small black field recorder in "
        "Haru's hands; her eyes are wide in surprise.",
        [
            {"prompt": ("One continuous take, the frame never moves. Both seated as in the reference, the earphone "
                        "already in Natsuki's ear. [0-3.8s] Natsuki presses the earphone closer, then turns to him in "
                        "stunned disbelief and asks, SPEAKING ALOUD, her lips visibly moving in sync; Haru is SILENT, "
                        "looking out at the water. [3.8-8s] Waves lap softly against the concrete. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "これ…電車の日の、私の声？",
             "caption": "\"Wait… is that my voice from the train?\"",
             "caption_parts": [[0.4, 3.6, "\"Wait… is that my voice from the train?\""]],
             "audio": "Gentle waves, faint tinny playback from the earphone, Natsuki's stunned voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-1s] Both hold EXACTLY the pose of the first image: "
                        "Natsuki in profile looking at Haru, Haru looking at her; nobody turns toward the camera and the "
                        "framing does not change. [1-3.8s] Haru lifts the recorder slightly, his thumb resting on its button, and says quietly and honestly, SPEAKING ALOUD, his lips visibly "
                        "moving in sync; Natsuki is SILENT. [3.8-8s] He waits, not pressing the button, looking at her. "
                        + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "嫌なら、今ここで消します。",
             "caption": "\"If it bothers you, I'll delete it right now.\"",
             "caption_parts": [[0.4, 3.6, "\"If it bothers you, I'll delete it right now.\""]],
             "audio": "Waves lapping, Haru's calm low voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-1s] Natsuki is still in PROFILE looking at Haru, "
                        "exactly as in the first image; she does NOT turn toward the camera. [1-4s] Still facing Haru, she "
                        "gently puts her hand over his on the recorder and says, SPEAKING ALOUD, her lips visibly moving in sync; Haru is SILENT, "
                        "frozen. [4-8s] She looks down at their hands, her smile sad. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "消さないで。…もうすぐ、この町を出るから。",
             "caption": "\"Don't. …I'm leaving this town soon.\"",
             "caption_parts": [[0.4, 3.9, "\"Don't. …I'm leaving this town soon.\""]],
             "audio": "Waves, Natsuki's quiet voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. [0-1s] "
                        "Both hold EXACTLY the pose of the first image; the framing does not change. [1-4.5s] "
                        "Haru turns his head to look at her, stunned and quiet; Natsuki's hands rest in her lap exactly as in the first image. [4.5-8s] "
                        "Natsuki leans an inch closer until her shoulder rests against his, both looking out at the "
                        "pink-gold water. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[0.8, 4.4, "(Haru, thinking) \"I only record what I'm afraid I'll forget.\""],
                               [6.2, 7.95, tag(4)]],
             # Omni inner voice (episodes/lasttrain_s4e04_vo_haru.json, take 3) -> voiceovers/vo_shot04_HaruOmni.wav
             "voiceover": {"text": "忘れそうな時間だけ、残しておきたくて。", "at": 0.8, "voice": "HaruOmni", "gain": 3.0},
             "audio": "Calm sea waves, distant buoy bell. No voices."},
        ],
        refs="refs_s4e04")

# ---------------------------------------------------------------------------------------------------------------
# Ep 5 — 自販機の前 The Vending Machine · rain, one earphone, "if I ask, I'll ask you to stay"
# ---------------------------------------------------------------------------------------------------------------
episode(5, "vending", "Ep 5: The Vending Machine", [NATSUKI2, HARU], WEAR_RAIN, VENDING + TWO_SHOT,
        "Slate-blue rainy evening, wet asphalt reflecting warm white and amber vending-machine glow, heavy rain "
        "falling just beyond the eave. MOOD: close, sheltered, unsaid feelings.",
        "Natsuki (left) and Haru (right) shelter shoulder to shoulder under a narrow eave beside blurred glowing "
        "vending machines, sharing ONE wired black earphone: it is in Natsuki's left ear, the thin cable running to "
        "the field recorder in Haru's hand. Rain pours behind them.",
        [
            {"prompt": ("One continuous take, the frame never moves. Both shelter as in the reference, sharing the "
                        "earphone. Rain pours steadily behind them. [0-3.8s] Natsuki, without looking at him, asks "
                        "quietly, SPEAKING ALOUD, her lips visibly moving in sync; Haru is SILENT, watching the rain. "
                        "[3.8-8s] Haru's jaw tightens slightly; he keeps his eyes on the rain. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "どこに行くのか、聞かないんですか？",
             "caption": "\"You're not going to ask where I'm going?\"",
             "caption_parts": [[0.4, 3.6, "\"You're not going to ask where I'm going?\""]],
             "audio": "Heavy rain on asphalt, vending machine hum, Natsuki's soft voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-4s] Haru answers without turning, honest and "
                        "low, SPEAKING ALOUD, his lips visibly moving in sync; Natsuki is SILENT and turns to look at "
                        "his profile. [4-8s] Rain drums on the eave above them. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "聞いたら、行かないでって言いそうで。",
             "caption": "\"If I ask, I'll end up asking you to stay.\"",
             "caption_parts": [[0.4, 3.8, "\"If I ask, I'll end up asking you to stay.\""]],
             "audio": "Rain, Haru's low steady voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-4s] Natsuki looks down and answers him "
                        "anyway, SPEAKING ALOUD, her lips visibly moving in sync; Haru is SILENT and finally turns to "
                        "her. [4-8s] They look at each other in the vending-machine glow. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "…東京です。最後の金曜に、出ます。",
             "caption": "\"…Tokyo. I leave on the last Friday.\"",
             "caption_parts": [[0.4, 3.8, "\"…Tokyo. I leave on the last Friday.\""]],
             "audio": "Rain, Natsuki's quiet voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. [0-4s] A "
                        "cold gust blows rain under the eave; Natsuki steps half a pace closer and their shoulders "
                        "press together. [4-8s] Haru's fingers brush hers along the earphone cable and stay there. "
                        + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[0.8, 4.0, "(Natsuki, thinking) \"I wish he'd just said it.\""], [6.2, 7.95, tag(5)]],
             # Omni inner voice (episodes/lasttrain_s4e05_vo_natsuki.json, take 1) -> voiceovers/vo_shot04_NatsukiOmni.wav
             "voiceover": {"text": "言ってくれたら、よかったのに。", "at": 0.8, "voice": "NatsukiOmni", "gain": 3.0},
             "audio": "Steady rain, a gust of wind, distant thunder fading. No voices."},
        ],
        refs="refs_s4e05")

# ---------------------------------------------------------------------------------------------------------------
# Ep 6 — 無人駅 The Unmanned Station · the argument
# ---------------------------------------------------------------------------------------------------------------
episode(6, "station", "Ep 6: The Unmanned Station", [NATSUKI2, HARU], WEAR_COAT, STATION,
        "Blue-hour dusk inside a tiny weathered wooden coastal waiting room, single warm bulb overhead, sea visible "
        "through the open doorway, cold November air. MOOD: hurt, frustrated, the first real argument.",
        "Natsuki stands in front of the old wooden bench on the left, facing Haru; Haru stands on the right near the "
        "open wooden doorway, recorder in his coat pocket. Both are clearly in frame, about two steps apart, tense.",
        [
            {"prompt": ("One continuous take, the frame never moves. Both stand as in the reference. [0-3.8s] Natsuki "
                        "faces him and asks, hurt and frustrated, SPEAKING ALOUD, her lips visibly moving in sync; "
                        "Haru is SILENT, caught off guard. [3.8-8s] Haru looks down at the wooden floor. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "どうして、行かないでって言わないんですか。",
             "caption": "\"Why won't you just ask me to stay?\"",
             "caption_parts": [[0.4, 3.6, "\"Why won't you just ask me to stay?\""]],
             "audio": "Coastal wind through the doorway, Natsuki's hurt voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-4s] Haru looks up and answers gently, too "
                        "gently, SPEAKING ALOUD, his lips visibly moving in sync; Natsuki is SILENT, her eyes "
                        "glistening. [4-8s] Distant train headlights sweep across the platform outside. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "ずっと、行きたかった場所なんでしょう。",
             "caption": "\"It's where you've always wanted to go, isn't it?\"",
             "caption_parts": [[0.4, 3.8, "\"It's where you've always wanted to go, isn't it?\""]],
             "audio": "Wind, approaching train rumble, Haru's gentle voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The train's warm lights glow in the doorway as it "
                        "stops with its doors shut. [0-3.5s] Natsuki gives a small, hurt laugh and says, SPEAKING "
                        "ALOUD, her lips visibly moving in sync; Haru is SILENT. [3.5-8s] She walks past him and out "
                        "through the doorway toward the train. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "…ずるいです、それ。",
             "caption": "\"…That's not fair.\"",
             "caption_parts": [[0.4, 3.0, "\"…That's not fair.\""]],
             "audio": "Train brakes hissing outside, Natsuki's quiet voice, footsteps on wood. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS. [0-1s] The last edge of "
                        "Natsuki's camel coat slips away OUT THROUGH THE OPEN DOORWAY behind Haru onto the platform, "
                        "and then Haru is ALONE in the waiting room. The wooden walls, the corner, the bench and the "
                        "doorframe stay EXACTLY as they are: solid weathered wood that never opens, moves or changes. "
                        "[1-4s] Warm train lights slide past the open doorway as the train pulls away with her on it. [4-8s] Haru stands under the single bulb, staring at the empty platform. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[1.0, 4.4, "(Haru, thinking) \"The truth is, I was just scared.\""], [6.2, 7.95, tag(6)]],
             # Omni inner voice (episodes/lasttrain_s4e06_vo_haru.json, take 2) -> voiceovers/vo_shot04_HaruOmni.wav
             "voiceover": {"text": "本当は、怖かっただけだ。", "at": 1.0, "voice": "HaruOmni", "gain": 3.0},
             "audio": "Train pulling away into coastal wind, then silence. No voices."},
        ],
        refs="refs_s4e06", handoff_min_sigma=1.0)

# ---------------------------------------------------------------------------------------------------------------
# Ep 7 — 片耳 One Earphone (on the local train) · the apology and the recording (replaces "The Empty Seat")
# ---------------------------------------------------------------------------------------------------------------
episode(7, "emptyseat", "Ep 7: One Earphone", [NATSUKI2, HARU], WEAR_COAT, TRAIN_BOX,
        "Golden-hour sunlight slanting across the green velvet benches, dust motes in the amber air. MOOD: awkward "
        "silence after a fight, melting into tenderness.",
        "Box seat seen side-on: Natsuki sits on the LEFT bench facing right, arms folded, cool and a little hurt; "
        "Haru sits on the RIGHT bench facing her, knees almost touching, leaning forward with his black field recorder "
        "and wired earphone in his hands. Sea window between and behind them.",
        [
            {"prompt": ("One continuous take, the frame never moves. The train is MOVING steadily along the coast; the "
                        "sea glides past the windows. [0-3.5s] Haru leans forward slightly and says quietly, SPEAKING "
                        "ALOUD, his lips visibly moving in sync; Natsuki is SILENT, arms folded. "
                        "[3.5-8s] Natsuki looks away to the window, then back at him. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "この前は、すみませんでした。",
             "caption": "\"About the other night… I'm sorry.\"",
             "caption_parts": [[0.4, 3.3, "\"About the other night… I'm sorry.\""]],
             "audio": "Rhythmic local train clatter, Haru's quiet voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The train keeps MOVING; the sea glides past. "
                        "[0-3.5s] Haru holds the single black wired earphone out across the aisle toward her and asks, "
                        "SPEAKING ALOUD, his lips visibly moving in sync; Natsuki is SILENT. [3.5-8s] After a moment "
                        "she takes the earphone and puts it in her ear. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "これ、聴いてもらえますか。",
             "caption": "\"Will you listen to this?\"",
             "caption_parts": [[0.4, 3.0, "\"Will you listen to this?\""]],
             "audio": "Train rhythm, Haru's low voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. The train "
                        "keeps MOVING. [0-5s] Natsuki listens to the earphone, very still; her eyes slowly fill and "
                        "she presses her lips together. [5-8s] Haru watches her nervously across the aisle. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[0.8, 5.0, "(his recording) \"Friday, 4:40… it's my favourite time of the week.\""]],
             # Omni voice (episodes/lasttrain_s4e07_vo_haru.json, take 2) -> voiceovers/vo_shot03_HaruOmni.wav
             "voiceover": {"text": "金曜の四時四十分が、一週間で一番好きな時間です。", "at": 0.8, "voice": "HaruOmni",
                           "gain": 2.5},   # user: a little quieter
             "audio": "Train rhythm, soft hum of the carriage. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. The train "
                        "keeps MOVING. [0-3s] Natsuki STAYS SEATED on her own bench on the LEFT the whole time and NEVER stands up; the earphone "
                        "stays in her ear. Still smiling, she slowly leans forward across the narrow gap between the "
                        "two benches. [3-8s] She rests her head gently against Haru's shoulder, eyes closing; Haru "
                        "tilts his head toward hers, both still sitting on their own facing benches, golden light "
                        "filling the carriage. "+ LIPS_SILENT),
             "mute": True,
             "caption_parts": [[6.2, 7.95, tag(7)]],
             "audio": "Train rhythm, velvet seat creak, warm carriage hum. No voices."},
        ],
        refs="refs_s4e07")

# ---------------------------------------------------------------------------------------------------------------
# Ep 8 — 海辺の喫茶店 The Coastal Cafe · one last favour
# ---------------------------------------------------------------------------------------------------------------
episode(8, "kissaten", "Ep 8: The Coastal Cafe", [NATSUKI2, HARU], WEAR_COAT, KISSATEN + TWO_SHOT,
        "Warm retro kissaten window counter at dusk, dark polished wood, two steaming cups of hot coffee, coastal train "
        "tracks visible through the glass. MOOD: tender, bittersweet, five days left.",
        "Natsuki (left) and Haru (right) sit side by side on stools at the window counter, two steaming coffee cups in "
        "front of them, Haru's field recorder on the counter between the cups. Both clearly in frame, turned slightly "
        "toward each other.",
        [
            {"prompt": ("One continuous take, the frame never moves. Both seated as in the reference. [0-3.8s] Natsuki "
                        "wraps her hands around her cup and asks him softly, SPEAKING ALOUD, her lips visibly moving in "
                        "sync; Haru is SILENT, turning to her. [3.8-8s] Haru looks at her. "
                        + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "最後に、ひとつだけお願いしてもいいですか。",
             "caption": "\"Can I ask you one last favour?\"",
             "caption_parts": [[0.4, 3.6, "\"Can I ask you one last favour?\""]],
             "audio": "Quiet cafe ambience, muffled train passing outside, Natsuki's soft voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-3s] Haru, already turned toward Natsuki and looking right at her exactly as in the first image (he does NOT look down or away), answers at once, SPEAKING ALOUD, his "
                        "lips visibly moving in sync, saying ONLY that one short phrase and nothing else; then his lips close and he stays SILENT for the rest of the shot; Natsuki is SILENT. [3-8s] Natsuki smiles a little at how fast he "
                        "answered, looking down into her coffee. The tracks outside the window start EMPTY; around 3s a green-and-cream local train arrives from the distance on the left and glides past outside the window toward the right, in one steady direction. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "なんでも言って。",
             "caption": "\"Anything. Just say it.\"",
             "caption_parts": [[0.4, 2.8, "\"Anything. Just say it.\""]],
             "audio": "Soft cafe ambience, Haru's warm voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. [0-4s] Natsuki slides his field recorder across "
                        "the counter toward him and says, SPEAKING ALOUD, her lips visibly moving in sync; Haru is "
                        "SILENT. [4-8s] Haru looks down at the recorder in front of him. Outside the window, the train already passing in the first image keeps gliding toward the RIGHT in the same steady direction, its carriages moving out past the right edge, never stopping or reversing; once its last carriage has passed the tracks stay empty and no other train appears. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "この町の音、全部録っておいてください。",
             "caption": "\"Record every sound of this town for me.\"",
             "caption_parts": [[0.4, 3.8, "\"Record every sound of this town for me.\""]],
             "audio": "Cafe hum, Natsuki's quiet voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. [0-5s] "
                        "Haru rests his hand on the recorder and looks at her, not at it; Natsuki gazes out at the "
                        "tracks. [5-8s] Warm pendant light glows over them as twilight deepens outside. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[0.8, 4.6, "(Haru, thinking) \"The sound I want to keep most is your voice.\""],
                               [6.2, 7.95, tag(8)]],
             # Omni inner voice (episodes/lasttrain_s4e08_vo_haru.json) -> voiceovers/vo_shot04_HaruOmni.wav (take TBD)
             "voiceover": {"text": "一番残したい音は、あなたの声なのに。", "at": 0.8, "voice": "HaruOmni", "gain": 2.5},
             "audio": "Quiet room tone, distant crossing chime. No voices."},
        ],
        refs="refs_s4e08")

# ---------------------------------------------------------------------------------------------------------------
# Ep 9 — 踏切 The Level Crossing · the confession the train drowns out
# ---------------------------------------------------------------------------------------------------------------
episode(9, "crossing", "Ep 9: The Level Crossing", [NATSUKI2, HARU], WEAR_COAT, CROSSING + TWO_SHOT,
        "Deep-indigo twilight at a coastal neighborhood level crossing, yellow-and-black barrier arm down, soft red "
        "signal glow. MOOD: electric, the moment he finally says it.",
        "Natsuki (left) and Haru (right) stand close together on the near side of the closed crossing barrier, "
        "facing each other in three-quarter view; a blurred local train rushes past behind the barrier, wind lifting "
        "Natsuki's hair and scarf.",
        [
            {"prompt": ("One continuous take, the frame never moves. A local train ROARS past behind the barrier, moving steadily from left to right, wind whipping Natsuki's hair and scarf. [0-3.5s] Haru turns to her and says "
                        "something short and heartfelt, SPEAKING ALOUD, his lips visibly moving, but the deafening train "
                        "noise swallows his voice; Natsuki is SILENT, leaning in, unable to hear. [3.5-6.5s] The train keeps rushing past in the same direction; Natsuki looks at him, puzzled. [6.5-8s] The "
                        "last car clears off the RIGHT side; the tracks behind the barrier are now EMPTY, the barrier "
                        "stays down and the red signal keeps blinking; both stay still. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud, but his voice is almost completely drowned by the train; saying exactly these words, nothing added)",
             "line": "好きです。",
             "caption": "\"…\" (lost under the train)",
             "caption_parts": [[0.4, 3.2, "\"…\" (lost under the train)"]],
             "audio": "A deafening local train rushing past and the crossing bell ringing; Haru's voice is buried under it, barely audible; the train roar fades as the last car passes, the bell keeps ringing. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The rails behind them stay completely EMPTY and still for the whole shot; nothing passes and nothing arrives. The crossing bell stops ringing and the red signal goes dark. The striped barrier arm stays DOWN and completely STATIONARY in exactly the same position for the whole shot; it never lifts, moves or swings. [0-3.5s] Natsuki asks him, SPEAKING ALOUD, her lips visibly "
                        "moving in sync; Haru is SILENT, breathing out. [3.5-8s] They stand in the sudden quiet; the barrier stays down and still and the empty rails stay empty. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "今、なんて言ったんですか？",
             "caption": "\"What did you just say?\"",
             "caption_parts": [[0.4, 3.0, "\"What did you just say?\""]],
             "audio": "Crossing bell stopping, sudden quiet, Natsuki's voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The striped barrier arm stays DOWN and completely STATIONARY for the whole shot, never moving; total quiet. The rails behind them stay completely EMPTY and still for the whole shot; nothing passes and nothing arrives. [0-4s] Haru looks "
                        "right at her and says it again, clearly, SPEAKING ALOUD, his lips visibly moving in sync; "
                        "Natsuki is SILENT. [4-8s] Natsuki's eyes shine; she presses her lips together, holding back a "
                        "smile. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "好きです。…今度は、聞こえました？",
             "caption": "\"I like you. …Did you hear it this time?\"",
             "caption_parts": [[0.4, 3.8, "\"I like you. …Did you hear it this time?\""]],
             "audio": "Quiet evening air, distant surf, Haru's steady voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. [0-4s] "
                        "Natsuki takes his hand. [4-8s] They stay standing side by side, hand in hand, close together in the indigo twilight, looking at each other with small smiles; nobody walks anywhere. The striped barrier arm stays DOWN and completely STATIONARY the whole time, never moving. The rails stay completely EMPTY and still the whole time; nothing passes and nothing arrives. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[0.6, 3.8, "(Natsuki, thinking) \"I heard it the first time.\""], [6.2, 7.95, tag(9)]],
             # Omni inner voice (episodes/lasttrain_s4e09_vo_natsuki.json) -> voiceovers/vo_shot04_NatsukiOmni.wav
             "voiceover": {"text": "最初から、聞こえてたよ。", "at": 0.6, "voice": "NatsukiOmni", "gain": 3.0},
             "audio": "Quiet evening air, distant ocean surf. No voices."},
        ],
        refs="refs_s4e09")

# ---------------------------------------------------------------------------------------------------------------
# Ep 10 — 終点まで The End of the Line · her last ride; he packed a suitcase too (mirrors Ep 1: same bench, no gap)
# ---------------------------------------------------------------------------------------------------------------
episode(10, "endoftheline", "Ep 10: The End of the Line", [NATSUKI2, HARU], WEAR_COAT, TRAIN_BENCH,
        "Golden-hour coastal sunlight flooding the vintage train car, a mirror of Episode 1's light, warmer and closer. "
        "MOOD: full-circle warmth, a happy surprise.",
        "Natsuki (left) and Haru (right) sit side by side on the same green velvet bench with NO gap between them, "
        "shoulders touching, facing forward. Natsuki holds a small kraft-paper bouquet of wildflowers; a small "
        "suitcase stands at her feet, and a second small suitcase stands at Haru's feet. Haru holds his field recorder.",
        [
            {"prompt": ("One continuous take, the frame never moves. The train is MOVING steadily along the coast: "
                        "outside the wide window behind them, the ocean and occasional utility poles glide from LEFT "
                        "to RIGHT (never right to left). [0-3.5s] Natsuki glances down at the suitcase by Haru's feet, "
                        "then up at him, and asks, SPEAKING ALOUD, her lips visibly moving in sync; Haru is SILENT, "
                        "looking straight ahead, fighting a smile. [3.5-8s] Natsuki keeps staring at him. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "その荷物…まさか。",
             "caption": "\"That suitcase… don't tell me…\"",
             "caption_parts": [[0.4, 3.2, "\"That suitcase… don't tell me…\""]],
             "audio": "Steady coastal train rhythm, Natsuki's surprised voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The train keeps MOVING, the ocean gliding from "
                        "LEFT to RIGHT behind them. [0-3.8s] Haru turns to her with a shy grin and says, SPEAKING "
                        "ALOUD, his lips visibly moving in sync; Natsuki is SILENT, her mouth falling open slightly. "
                        "[3.8-8s] Haru lifts the field recorder a little, as if as proof. " + LIPS_SILENT),
             "speaker": "Haru only (speaking aloud; saying exactly these words, nothing added)",
             "line": "東京の音も、録ってみたくなって。",
             "caption": "\"I got curious what Tokyo sounds like.\"",
             "caption_parts": [[0.4, 3.6, "\"I got curious what Tokyo sounds like.\""]],
             "audio": "Steady coastal train rhythm, Haru's warm voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. The train keeps MOVING, the ocean gliding from "
                        "LEFT to RIGHT behind them. [0-3.5s] Natsuki laughs with teary eyes and says, SPEAKING ALOUD, "
                        "her lips visibly moving in sync; Haru is SILENT, smiling. [3.5-8s] She wipes the corner of her "
                        "eye with one finger. " + LIPS_SILENT),
             "speaker": "Natsuki only (speaking aloud; saying exactly these words, nothing added)",
             "line": "…ほんと、ずるい人。",
             "caption": "\"…You really are impossible.\"",
             "caption_parts": [[0.4, 3.0, "\"…You really are impossible.\""]],
             "audio": "Steady coastal train rhythm, Natsuki's laughing voice. No other voices."},
            {"prompt": ("One continuous take, the frame never moves. NOBODY SPEAKS: both mouths stay closed. The train "
                        "keeps MOVING, the ocean gliding from LEFT to RIGHT. [0-4s] Natsuki rests her head on Haru's "
                        "shoulder. [4-8s] Haru quietly presses record on his field recorder, and the ocean opens up "
                        "wide in the golden window behind them. " + LIPS_SILENT),
             "mute": True,
             "caption_parts": [[0.8, 4.2, "(Haru, thinking) \"This one, I'll never forget.\""], [6.0, 7.95, tag(10)]],
             # Omni inner voice (episodes/lasttrain_s4e10_vo_haru.json) -> voiceovers/vo_shot04_HaruOmni.wav
             "voiceover": {"text": "この音は、忘れない。", "at": 0.8, "voice": "HaruOmni", "gain": 2.5},
             "audio": "Soft click of a button, warm coastal train hum, distant sea waves. No voices."},
        ],
        refs="refs_s4e10")

# ---------------------------------------------------------------------------------------------------------------
# Hooks & Music Options  (Eps 3–10: each hook is a stand-alone premise with the deadline in it)
# ---------------------------------------------------------------------------------------------------------------
# Continuity lesson from Ep 4 (23 Nov): Omni drifts from the locked start frame (turns faces to camera, reframes).
# From Ep 5 on, every shot after the first opens by holding the first image exactly.
HOLD = ("It starts EXACTLY on the first image: same framing, same poses, same head angles and hand positions; "
        "nobody turns toward the camera and the framing never changes. ")
for _name, _ep in S.eps:
    if S.number(_name) >= 5:
        _ep["handoff_soften"] = True   # stop Omni's sharpening compounding shot to shot (engine.soften_handoff)
        for _sh in _ep["shots"][1:]:
            if HOLD not in _sh["prompt"]:
                _sh["prompt"] = _sh["prompt"].replace("the frame never moves. ", "the frame never moves. " + HOLD, 1)

S.hooks.update({
    1: "She rode the 4:40 local every Friday.\nHe recorded the sound of her paper bag.",
    2: "She thought he wouldn't remember her.\nHe remembered the flowers.",
    3: "Her flower shop closes this month.\nHe only just found it.",
    4: "He kept a recording of her voice.\nShe asked him not to delete it.",
    5: "One earphone. No umbrella.\n\"If I ask, I'll ask you to stay.\"",
    6: "She wanted him to say \"stay.\"\nHe said the kind thing instead.",
    7: "They hadn't spoken since the fight.\nThen he held out one earphone.",
    8: "Five days before she leaves for Tokyo.\nShe asked him for one last favour.",
    9: "He finally confessed.\nA passing train drowned it out.",
    10: "Her last ride on the local line.\nHe packed a suitcase too.",
})

S.music_options.update({
    n: {
        "A_guitar_cello": "Soft fingerpicked nylon-string guitar and warm solo cello, 68 BPM, coastal autumn nostalgia.",
        "B_felt_piano": "Intimate felt piano with subtle room reverb and warm upright bass, 66 BPM, gentle and tender.",
        "C_rhodes_breeze": "Warm Rhodes electric piano with brushed snare and soft acoustic guitar, 72 BPM, golden-hour calm.",
        "D_strings_minimal": "Sparse chamber strings and delicate acoustic guitar harmonics, 64 BPM, bittersweet and airy.",
    }
    for n in range(1, 11)
})
# Ep 9 round 2 (user asked for 4 different options, 26 Nov) — A–D files are kept in music_options/
S.music_options[9] = {
    "E_indie_folk_swell": "Warm indie-folk: gently strummed acoustic guitar slowly building with soft swelling strings and light "
                          "piano, 74 BPM, hopeful and heart-racing, the moment of a confession.",
    "F_dream_pop": "Dreamy Japanese dream-pop: shimmering reverb-washed electric guitar, soft synth pads, a gentle heartbeat "
                   "kick drum, 70 BPM, breathless, glowing twilight.",
    "G_piano_strings_bloom": "Emotional piano with a string quartet that starts sparse and blooms warmly, 66 BPM, cinematic "
                             "Japanese drama confession scene, tender and swelling.",
    "H_celesta_musicbox": "Delicate celesta and music-box melody over soft pizzicato strings and a warm pad, 68 BPM, tender, "
                          "innocent and glowing.",
}
# Ep 10 round 2 (user asked for 4 more options, 26 Nov) — A–D files are kept in music_options/
S.music_options[10] = {
    "E_acoustic_pop_joy": "Uplifting Japanese acoustic pop: bright strummed acoustic guitar, glockenspiel, soft hand claps and "
                          "warm bass, 92 BPM, joyful, a full-circle happy ending.",
    "F_cinematic_finale": "Warm cinematic piano with full strings rising to a gentle, emotional finale, 70 BPM, bittersweet "
                          "joy, end-credits feeling.",
    "G_citypop_sunset": "Breezy 80s Japanese city-pop: clean chorus electric guitar, Rhodes, fretless bass and soft drums, "
                        "96 BPM, a golden-hour seaside ride, happy and nostalgic.",
    "H_ukulele_whistle": "Light ukulele and a soft whistled melody with brushed percussion and warm upright bass, 88 BPM, "
                         "sweet, playful, a new beginning.",
}
# Ep 5 round 2 (user asked for 4 different options, 23 Nov) — A–D files are kept in music_options/
S.music_options[5] = {
    "E_rain_citypop_ballad": "Dreamy 80s Japanese city-pop ballad for a rainy night: lush DX7-style electric piano, airy synth "
                             "strings, fretless bass, slow brushed drum machine, 72 BPM, tender and longing.",
    "F_lofi_rain": "Lo-fi hip hop for a rainy evening: dusty warm piano chords, soft vinyl crackle, mellow boom-bap drums, "
                   "round sub bass, 70 BPM, cozy and wistful.",
    "G_solo_piano_minor": "Sparse solo grand piano in a minor key with long sustain and gentle rubato, 60 BPM, quiet, "
                          "melancholy and intimate, like unspoken words.",
    "H_ambient_guitar_musicbox": "Ambient reverb-washed electric guitar swells with soft synth pads and a delicate music-box "
                                 "melody, 64 BPM, hushed, glowing and bittersweet.",
}
S.music_override.update({
    3: (S.music_options[3]["A_guitar_cello"], 0.30),   # user pick 22 Nov
    4: (S.music_options[4]["C_rhodes_breeze"], 0.30),  # user pick 23 Nov
    5: (S.music_options[5]["E_rain_citypop_ballad"], 0.30),  # user pick 23 Nov (round 2)
    6: (S.music_options[6]["C_rhodes_breeze"], 0.30),  # user pick 23 Nov
    7: (S.music_options[7]["B_felt_piano"], 0.36),     # user pick 23 Nov, music a little louder
    8: (S.music_options[8]["B_felt_piano"], 0.36),     # user pick 25 Nov
    9: (S.music_options[9]["E_indie_folk_swell"], 0.30),  # user pick 26 Nov (round 2)
    10: (S.music_options[10]["E_acoustic_pop_joy"], 0.30),  # user pick 26 Nov (round 2)
})

S.lock(3)   # Ep 3 final, 22 Nov 2026
S.lock(4)   # Ep 4 final, 23 Nov 2026
S.lock(5)   # Ep 5 final, 23 Nov 2026
S.lock(6)   # Ep 6 final, 23 Nov 2026
S.lock(7)   # Ep 7 final, 23 Nov 2026
S.lock(8)   # Ep 8 final, 25 Nov 2026
S.lock(9)   # Ep 9 final, 26 Nov 2026
S.lock(10)  # Ep 10 final, 26 Nov 2026

if __name__ == "__main__":
    S.main()
