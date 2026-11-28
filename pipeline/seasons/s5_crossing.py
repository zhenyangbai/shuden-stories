"""Season 5 — 踏切 The Crossing (v2: they wait on the SAME side of the crossing). Writes episodes/lasttrain_s5eNN_*.json.

Plan: project doc crossing-season4-plan.md. Mei = portraits/s5/mei_4.png, Yuuto = portraits/s5/yuuto_4.png.
Reference sets in portraits/final/{mei,yuuto}_*.png.

    python3 seasons/s5_crossing.py --only 1
    bash scripts/q.sh "episodes/lasttrain_s5e01_bell.json --shots 1 --takes 3"
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, LIPS_SILENT, NOBODY_ELSE  # noqa: E402,F401

MUSIC = ("Summer city-pop instrumental: bright 80s electric piano, a breezy chorus-guitar melody, warm synth pads, round "
         "bass and a laid-back beat, around 92 BPM, sunny, playful and nostalgic. {extra}")
S = Season(code="s5", title="The Crossing", tag_label="踏切 THE CROSSING", music=MUSIC, music_volume=0.30,
           film="youthful, romantic Japanese live-action TV drama")
episode = S.episode
_v2_retired = lambda *a, **k: None   # v2 Eps 3-4 kept for reference, not written

MEI = ("MEI (matches the reference photos of the young woman in the straw sun hat): a pretty young Japanese woman; long wavy "
       "brown hair worn half-up with a lemon-yellow scrunchie, a few sun freckles, bright lively eyes. Voice: bright, quick, "
       "a little impatient and teasing.")
YUUTO = ("YUUTO (matches the reference photos of the young man with the white towel): a handsome young Japanese man who runs "
         "a bicycle repair shop; tousled curly black hair, a thin silver ear cuff, calm amused eyes. Voice: low, calm, dry, "
         "few words.")
SCALE = (" SIZE AND SCALE: Mei is shorter than Yuuto — the top of her head is level with about his chin.")
WEAR1 = ("WARDROBE (identical in every shot): Mei wears her natural straw sun hat and a sleeveless yellow-and-white gingham "
         "summer dress and holds a small plain cardboard delivery box. Yuuto wears his faded teal work shirt and a white towel "
         "round his neck, and holds the handlebars of his old bicycle." + SCALE)
CROSSING = ("A small railway level crossing in a Japanese seaside town on a summer late afternoon, golden light. Mei and "
            "Yuuto stand side by side, shoulder to shoulder, close behind the lowered black-and-yellow striped barrier arm, "
            "which runs across the frame at their waist height; IN FRONT of the barrier, between them and the camera, a "
            "single railway track (two steel rails set in the road) runs horizontally across the bottom of the frame from the "
            "left edge to the right edge; behind them a low old stone wall with blue hydrangeas, old houses and green hills "
            "softly blurred, summer sky. There is NO signal post, NO signal lights, NO crossing sign and NO barrier machinery "
            "anywhere in the frame — only the barrier arm. MEI is on the LEFT and YUUTO on the RIGHT. No signs, no lettering, no readable "
            "text anywhere, including on any train. FIXED CAMERA: a locked-off, eye-level, frontal two-shot from across the track, both "
            "seen from head to feet, exactly as in the reference image; this exact angle never changes. "
            + NOBODY_ELSE)
TRAIN = ("a short cream-and-green local train (no text on it) runs along the track in the FOREGROUND, from left to right, "
         "between the camera and them, passing right in front of the barrier; for a few seconds its moving green-and-cream "
         "side fills the lower and middle part of the frame and hides them, then its last car clears the frame and they are "
         "revealed again; the houses behind them stay still and nothing passes behind them")

# ---------------------------------------------------------------------------------------------------------------
# Ep 1 — The Bell (opening = v6 option 4: no signal gantry; stone wall + hydrangeas; track in the foreground)
# ---------------------------------------------------------------------------------------------------------------
episode(1, "bell", "Ep 1: The Bell", [MEI, YUUTO], WEAR1, CROSSING,
        "Early July, golden late-afternoon summer light, warm and hazy, cicadas. MOOD: light, playful, the spark of a "
        "first meeting.",
        "Mei on the left, arms folded over a small parcel, smiles at the camera; Yuuto on the right, hands on his bicycle "
        "handlebars, glances sideways at her; both stand just behind the lowered barrier, with the empty railway track "
        "running across the foreground in front of them; a red crossing light glowing at the top left.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "[0-2s] The crossing bell rings off-screen; Mei, smiling, glances down at her wristwatch "
                        "and her smile drops. [2-5s] She turns to the barrier and complains in one quick, exasperated line, "
                        "SPEAKING ALOUD, her lips visibly moving in sync; Yuuto is SILENT, lips pressed together, amused. "
                        "[5-8s] Mei huffs and taps her foot, glaring at the barrier; Yuuto keeps watching her sideways with a "
                        "small smile. Mei does NOT touch her hat or hair. " + LIPS_SILENT),
             "speaker": "Mei only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Yuuto never speaks in this shot.",
             "line": "もう、なんで今なの！",
             "caption": "THE CROSSING\nEp 1 · The Bell\n\"Ugh, why now?!\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 1 · The Bell"], [2.1, 4.9, "\"Ugh, why now?!\""]],
             "audio": "The ding-ding-ding of a Japanese railway crossing bell, cicadas, her one exasperated line. No other "
                      "voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. The bell keeps ringing. [0-1s] Mei glares at the barrier. [1-4s] Yuuto, without looking at "
                        "her, says one calm, dry line, SPEAKING ALOUD, his lips visibly moving in sync; Mei is SILENT. "
                        "[4-6s] Mei turns to stare at him, half annoyed, half amused, lips closed. [6-8s] Yuuto shrugs "
                        "slightly, lips closed, a faint smile. " + LIPS_SILENT),
             "speaker": "Yuuto only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and "
                        "nothing else — no word before or after them). Mei never speaks in this shot.",
             "line": "…電車が通ったら、開くよ。",
             "caption": "\"…It opens when the train's gone.\"",
             "caption_parts": [[1.1, 4.1, "\"…It opens when the train's gone.\""]],
             "audio": "The crossing bell, cicadas, his one calm line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed. [0-1.5s] They stand side by side, Mei pouting, Yuuto "
                        "calm. [1.5-6s] " + TRAIN + "; as it clears they are revealed squinting in the rush of wind, "
                        "Mei holding her hat brim with one hand. [6-8s] The train has gone; the wind settles; Mei glances "
                        "up at Yuuto and laughs silently, lips closed; he smiles back."),
             "mute": True,
             "audio": "The bell, then the loud rumble, clatter and whoosh of a local train passing right in front, wind, "
                      "then cicadas again. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. [0-1.5s] The bell stops, and the black-and-yellow barrier arm in front of them swings smoothly UP out of the top of the frame and STAYS UP — it never comes back down; after that there is no barrier in front of them. "
                        "[1.5-3.5s] Mei turns to Yuuto and asks "
                        "one short, light question with a hopeful little smile, SPEAKING ALOUD, her lips visibly moving in "
                        "sync; Yuuto is SILENT. [3.5-8s] Yuuto, surprised, looks at her, then gives a small nod and a shy "
                        "smile, lips closed; Mei beams. " + LIPS_SILENT),
             "speaker": "Mei only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Yuuto never speaks in this shot.",
             "line": "明日も、この時間？",
             "caption": "\"Same time tomorrow?\"",
             "caption_parts": [[1.6, 3.6, "\"Same time tomorrow?\""]],
             "audio": "The bell stopping, the soft whirr of the barrier rising, cicadas, distant waves, her one bright "
                      "line. No other voices."},
        ],
        corner_tag="7月 · July",
        refs="refs_s5e01g",
        first_frame="refs_s5e01g/opening.png",
        )
S.hooks[1] = "They only talk\nwhile the barrier is down."

ARC1 = ('Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a bright summer evening at a '
        'small seaside railway crossing; the crossing bell starts ringing and the barrier comes down in front of a young '
        'woman in a straw hat, who checks her watch, annoyed — the music starts audibly from the very first second, light '
        'and a little bouncy, playfully impatient. 8-16 s: the young man beside her with his bicycle quietly says the '
        'barrier will open once the train passes — the music softens, curious and shy, staying under his voice. 16-24 s: '
        'a little green train rushes past right in front of them, her hat nearly blows off and they both laugh — the music '
        'lifts and sparkles, breezy and joyful. 24-32 s: the bell stops, the barrier rises, she asks "same time tomorrow?" '
        'and he nods — warm, hopeful, heart-fluttering, ending on a gentle open chord that rings out like the start of '
        'something. No vocals. Fill the WHOLE 32+ seconds with no early ending.')
S.music_options.update({1: {
    'SP1_seabreeze': 'Breezy summer city-pop instrumental: bright 80s electric piano, a chorus-drenched clean guitar melody, warm synth pads, round fretless bass, light drum machine with shaker, around 92 BPM, sunny, nostalgic and sweet. ' + ARC1,
    'SP2_sunsetfm': 'Sunset FM city-pop instrumental: glassy DX7 electric piano chords, a soft synth-brass hook, slap-free round bass, crisp gated drums and a sparkling glockenspiel, around 96 BPM, golden-hour, stylish and romantic. ' + ARC1,
    'SP3_cicadalofi': 'Lo-fi summer city-pop instrumental: warm detuned Rhodes, dusty vinyl crackle, a mellow muted-guitar riff, a lazy head-nod beat and a hint of distant cicadas, around 84 BPM, cosy, warm and a little wistful. ' + ARC1,
    'SP4_ramune': 'Cute, fizzy summer city-pop instrumental: bouncy electric piano, a plucky synth melody doubled by marimba, light funky guitar, finger snaps and soft drums, around 100 BPM, playful, shy and full of first-crush excitement. ' + ARC1,
    'SP5_coastballad': 'Slow seaside city-pop ballad instrumental: lush electric piano, airy synth strings, a gentle nylon-and-clean-guitar melody, fretless bass and a soft brushed drum machine, around 76 BPM, tender, hopeful and heart-fluttering. ' + ARC1,
}})
S.music_override.update({1: (S.music_options[1]['SP1_seabreeze'], 0.30)})   # user picked SP1 (15 Nov)

# ---------------------------------------------------------------------------------------------------------------
# Ep 2 — Heat Haze (opening = option 1: Mei offers the melon shaved ice; Yuuto wiping his forehead)
# ---------------------------------------------------------------------------------------------------------------
WEAR2 = ("WARDROBE (identical in every shot): Mei wears her natural straw sun hat and a sleeveless pale sky-blue summer "
         "sundress, and holds two plain paper cups of Japanese shaved ice with small spoons — bright red strawberry and "
         "bright green melon (no writing or logo on the cups). Yuuto wears his faded teal work shirt with the sleeves rolled "
         "up and a white towel round his neck, and stands with his old bicycle." + SCALE)
CROSSING2 = CROSSING.replace("on a summer late afternoon, golden light",
                             "on a scorching midsummer early afternoon: harsh bright sun, high white sky, short shadows, "
                             "heat haze shimmering over the rails and the asphalt")
ICE_RULE = " There are only ever TWO cups of shaved ice: the red one and the green one."
episode(2, "heathaze", "Ep 2: Heat Haze", [MEI, YUUTO], WEAR2, CROSSING2,
        "Mid July, a scorching hot early afternoon, heat haze, loud cicadas. MOOD: sweet, playful, a small kindness.",
        "Mei on the left, beaming, holds the green melon shaved ice out towards Yuuto, the red one in her other hand; "
        "Yuuto on the right, hot and wilting, wipes the sweat off his forehead with the back of his bare hand (no cloth in his hand; his white towel stays draped round his neck) and looks at the cup in surprise; "
        "both stand just behind the lowered barrier, with the empty railway track running across the foreground.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "Heat haze shimmers over the rails. The crossing bell rings off-screen. [0-2s] Yuuto lowers his bare hand from his forehead (he holds nothing in it; the towel stays round his neck), "
                        "blinking at the cup she is holding out. [2-5s] Mei, smiling, says one bright, slightly bossy line, "
                        "SPEAKING ALOUD, her lips visibly moving in sync, still holding the green cup out to him; Yuuto is "
                        "SILENT, lips pressed together. [5-8s] Mei nudges the cup a little closer to him, eyebrows raised; "
                        "Yuuto hesitates, lips closed. Nobody takes the cup yet." + ICE_RULE + " " + LIPS_SILENT),
             "speaker": "Mei only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Yuuto never speaks in this shot.",
             "line": "溶ける前に食べて。",
             "caption": "THE CROSSING\nEp 2 · Heat Haze\n\"Eat it before it melts.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 2 · Heat Haze"], [2.1, 4.9, "\"Eat it before it melts.\""]],
             "audio": "The ding-ding-ding of a Japanese railway crossing bell, very loud cicadas, her one bright line. No "
                      "other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. The bell keeps ringing. [0-1s] Mei lets go of the green cup; Yuuto now holds it in both hands and "
                        "looks from the cup to her. [1-3.5s] Yuuto, surprised, asks one very short, quiet question, SPEAKING "
                        "ALOUD, his lips visibly moving in sync; Mei is SILENT. [3.5-6s] Mei just shrugs and smiles, lips "
                        "closed. [6-8s] They each hold their own cup — Mei the red one, Yuuto the green one — and Yuuto gives a small, "
                        "shy smile, lips closed." + ICE_RULE + " " + LIPS_SILENT),
             "speaker": "Yuuto only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and "
                        "nothing else — no word before or after them). Mei never speaks in this shot.",
             "line": "…いいの？",
             "caption": "\"…For me?\"",
             "caption_parts": [[1.1, 3.4, "\"…For me?\""]],
             "audio": "The crossing bell, loud cicadas, his one quiet line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed except for eating. [0-1.5s] Side by side, each eats a "
                        "spoonful of shaved ice from their own cup, Mei the red one, Yuuto the green one. [1.5-6s] " + TRAIN +
                        "; as it clears they are revealed in the rush of wind, Mei holding her hat brim with one hand. "
                        "[6-8s] The train has gone; Yuuto squeezes his eyes shut and presses a hand to his forehead with "
                        "brain freeze; Mei laughs silently at him, lips closed." + ICE_RULE),
             "mute": True,
             "audio": "The bell, then the loud rumble, clatter and whoosh of a local train passing right in front, wind, "
                      "then cicadas again. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. It STARTS EXACTLY ON THE START FRAME, with no jump: Mei still laughing, her hand raised near her hat brim, "
                        "and Yuuto still pressing his hand to his forehead from the brain freeze, both in exactly the "
                        "poses and positions shown. The barrier stays exactly where it is. [0-1s] Yuuto slowly lowers his "
                        "hand, recovering from the brain freeze, while Mei's laugh settles. "
                        "[1-3.5s] Mei turns to him and asks one short, playful question, SPEAKING ALOUD, her lips visibly "
                        "moving in sync; Yuuto is SILENT while she speaks. [3.5-5.5s] Yuuto holds up his green cup and answers "
                        "with ONE quiet word, SPEAKING ALOUD, his lips visibly moving; Mei is silent. [5.5-8s] Mei grins at "
                        "him; Yuuto smiles back, lips closed; both stay where they are." + ICE_RULE + " " + LIPS_SILENT),
             "speaker": "Mei asks the question first, then Yuuto answers with one word (each speaking aloud with clearly "
                        "visible lip movement; saying EXACTLY these words and nothing else).",
             "line": "明日は、何味がいい？ …メロン。",
             "caption": "\"What flavour tomorrow?\" \"…Melon.\"",
             "caption_parts": [[1.1, 3.5, "\"What flavour tomorrow?\""], [3.7, 5.4, "\"…Melon.\""]],
             "audio": "Cicadas, distant waves, her playful question, then his one quiet word. No other voices."},
        ],
        corner_tag="7月 · July",
        refs="refs_s5e02g",
        first_frame="refs_s5e02g/opening.png",
        )
S.hooks[2] = "It's 35°C.\nShe brought two."

ARC2 = ('Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a scorching midsummer afternoon '
        'at a small seaside railway crossing, heat haze, the crossing bell ringing; a young woman in a straw hat holds out a '
        'cup of shaved ice to the sweaty young man beside her — the music starts audibly from the very first second, light, '
        'sunny and a little teasing. 8-16 s: surprised, he quietly asks "for me?" and takes it — the music softens, shy and '
        'sweet, staying under his voice. 16-24 s: a little green train rushes past in front of them while they eat, then he '
        'gets brain freeze and she laughs — the music lifts, bright, bouncy and playful. 24-32 s: she asks what flavour he '
        'wants tomorrow and he says "melon" — warm, cosy, heart-fluttering, ending on a gentle open chord that rings out. '
        'No vocals. Fill the WHOLE 32+ seconds with no early ending.')
S.music_options.update({2: {
    'SP1_seabreeze': 'Breezy summer city-pop instrumental: bright 80s electric piano, a chorus-drenched clean guitar melody, warm synth pads, round fretless bass, light drum machine with shaker, around 92 BPM, sunny, nostalgic and sweet. ' + ARC2,
    'SP2_sunsetfm': 'Sunset FM city-pop instrumental: glassy DX7 electric piano chords, a soft synth-brass hook, slap-free round bass, crisp gated drums and a sparkling glockenspiel, around 96 BPM, golden-hour, stylish and romantic. ' + ARC2,
    'SP4_ramune': 'Cute, fizzy summer city-pop instrumental: bouncy electric piano, a plucky synth melody doubled by marimba, light funky guitar, finger snaps and soft drums, around 100 BPM, playful, shy and full of first-crush excitement. ' + ARC2,
    'SP6_kakigori': 'Sparkly summer city-pop instrumental: twinkling vibraphone and celesta melody over warm Rhodes, a light muted funk guitar, soft bass and a breezy shuffle beat, around 94 BPM, sweet, icy-cool and charming. ' + ARC2,
    'SP7_heathaze': 'Lazy, sun-drenched city-pop instrumental: woozy detuned electric piano, a slow chorus-guitar melody, warm tape saturation, soft round bass and a relaxed laid-back groove, around 82 BPM, hazy, warm and tender. ' + ARC2,
}})
S.music_override.update({2: (S.music_options[2]['SP1_seabreeze'], 0.30)})   # user picked SP1 (15 Nov); track stretched 1.5% to fill 32 s

# ---------------------------------------------------------------------------------------------------------------
# Ep 3 — The Shower (opening = option 4: both under his clear umbrella, tilted towards Mei; she laughs)
# ---------------------------------------------------------------------------------------------------------------
WEAR3 = ("WARDROBE (identical in every shot): Mei wears her natural straw sun hat and a sleeveless mid-calf sage-green summer "
         "sundress with a small white floral print and a thin belt, with sandals, and holds a small brown paper shopping bag. "
         "Yuuto wears his faded teal work shirt (darkened with rain on his right shoulder) and a white towel round his neck, "
         "and holds his old bicycle with one hand and a large transparent clear-vinyl umbrella in the other." + SCALE)
CROSSING3 = CROSSING.replace("on a summer late afternoon, golden light",
                             "during a sudden heavy summer evening shower: dark grey sky, soft diffused light, heavy rain "
                             "streaking down, the asphalt and rails wet and glistening with puddles and reflections, the "
                             "hydrangeas glossy with rain")
UMBRELLA_RULE = (" There is only ever ONE umbrella: Yuuto's clear one. It stays open and tilted towards Mei, so rain falls on "
                 "Yuuto's right shoulder.")
_v2_retired(3, "shower", "Ep 3: The Shower", [MEI, YUUTO], WEAR3, CROSSING3,
        "Late July, a sudden heavy evening shower (yuudachi), rain drumming on the umbrella. MOOD: tender, shy, a small "
        "sacrifice noticed.",
        "Both stand close together under Yuuto's clear umbrella, which he tilts towards Mei so the rain pours onto his own "
        "right shoulder; Mei, on the left, laughing, brushes raindrops off her dress and glances sideways at his wet "
        "shoulder; Yuuto, on the right, holds the umbrella and his bicycle; the lowered barrier in front of them and the "
        "wet empty railway track across the foreground.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "Heavy rain falls; the crossing bell rings off-screen. [0-2s] Mei's laugh fades as she notices the rain "
                        "soaking Yuuto's shoulder. [2-5s] Mei turns her face up towards him and SPEAKS OUT LOUD on camera (not a "
                        "voiceover, not a thought): her mouth clearly OPENS and her lips visibly form each syllable in sync "
                        "as she says one line; Yuuto is SILENT, lips pressed together, keeping the umbrella over her. "
                        "[5-8s] Mei keeps looking at his wet shoulder, touched; Yuuto looks straight ahead." + UMBRELLA_RULE
                        + " " + LIPS_SILENT),
             "speaker": "Mei only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Yuuto never speaks in this shot.",
             "line": "あなたが濡れてる。",
             "caption": "THE CROSSING\nEp 3 · The Shower\n\"…You're getting wet.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 3 · The Shower"], [2.1, 4.9, "\"…You're getting wet.\""]],
             "audio": "Heavy rain drumming on the clear umbrella and splashing on the road, the ding-ding-ding of the crossing "
                      "bell, her one soft line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. Heavy rain; the bell keeps ringing. [0-1s] Yuuto keeps his eyes ahead. [1-3.5s] Yuuto says one "
                        "short, calm line without looking at her, SPEAKING ALOUD, his lips visibly moving in sync; Mei is "
                        "SILENT. [3.5-8s] Mei looks at him for a moment, then shyly edges a little closer to him under the "
                        "umbrella, lips closed; Yuuto doesn't move, a faint smile." + UMBRELLA_RULE + " " + LIPS_SILENT),
             "speaker": "Yuuto only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and "
                        "nothing else — no word before or after them). Mei never speaks in this shot.",
             "line": "…いいから。",
             "caption": "\"…It's fine.\"",
             "caption_parts": [[1.1, 3.4, "\"…It's fine.\""]],
             "audio": "Heavy rain on the umbrella, the crossing bell, his one calm line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed. [0-1.5s] They stand close under the umbrella in the "
                        "rain. [1.5-6s] " + TRAIN + ", its wheels throwing up spray from the wet rails; as it clears they are "
                        "revealed again, now standing shoulder to shoulder under the umbrella. [6-8s] The train has gone; Mei "
                        "glances up at Yuuto and quickly looks away, smiling, lips closed." + UMBRELLA_RULE),
             "mute": True,
             "audio": "Heavy rain, the bell, then the loud rumble, clatter and hiss of a local train passing right in front "
                      "through the rain, spray, then rain again. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. The barrier stays exactly where it is. Mei holds her paper bag in her LEFT hand the whole time. [0-1.5s] "
                        "Yuuto puts the umbrella handle into Mei's RIGHT hand and closes her fingers around it; from then on "
                        "Mei's right hand GRIPS the umbrella handle and holds the umbrella up over her own head for the rest of "
                        "the shot — the umbrella is always held by a hand, it never floats on its own. [1.5-4s] Yuuto says one short line, SPEAKING ALOUD, his lips visibly "
                        "moving in sync; Mei is SILENT, holding the umbrella. [4-6.5s] Yuuto turns and wheels his bicycle away "
                        "to the RIGHT along the road on their side of the barrier, out into the rain, and leaves the frame at "
                        "the right edge; he never crosses the barrier or the track. [6.5-8s] Mei, alone, holding the clear "
                        "umbrella over her head in her right hand, watches the spot where he left, a small smile, lips closed." + 
                        " There is only ever ONE umbrella: the clear one, which Mei holds after he hands it over. " + LIPS_SILENT),
             "speaker": "Yuuto only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and "
                        "nothing else — no word before or after them). Mei never speaks in this shot.",
             "line": "返さなくていい。",
             "caption": "\"You don't have to give it back.\"",
             "caption_parts": [[1.6, 4.0, "\"You don't have to give it back.\""]],
             "audio": "Heavy rain on the umbrella, his one quiet line, the tick of bicycle wheels on wet asphalt fading away, "
                      "rain. No other voices."},
        ],
        corner_tag="7月 · July",
        refs="refs_s5e03g",
        first_frame="refs_s5e03g/opening.png",
        )
# (v2 hook retired)

ARC3 = ('Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a sudden heavy summer rain shower '
        'at a small seaside railway crossing; a young man holds his clear umbrella over a young woman and gets soaked himself; '
        'she notices and says softly "you\'re getting wet" — the music starts audibly from the very first second, gentle, '
        'tender and a little wistful, like rain on a window. 8-16 s: he quietly says "it\'s fine" and she edges closer — soft, '
        'shy and warm, staying under his voice. 16-24 s: a little green train rushes past in front of them in the rain — the '
        'music swells a little, romantic and sweeping. 24-32 s: he hands her the umbrella, says "you don\'t have to give it '
        'back" and wheels his bike off into the rain, leaving her smiling — bittersweet and hopeful, ending on a gentle open '
        'chord that rings out. No vocals. Fill the WHOLE 32+ seconds with no early ending.')
# (v2 Ep 3 music options retired)

# ---------------------------------------------------------------------------------------------------------------
# Ep 4 — The Wind Chime (opening = option 2: Mei holds the glass wind chime and turns to Yuuto, mouth closed)
# ---------------------------------------------------------------------------------------------------------------
WEAR4 = ("WARDROBE (identical in every shot): Mei wears her natural straw sun hat and a sleeveless mid-calf soft peach linen "
         "summer dress with sandals, and holds a small clear glass Japanese wind chime (furin) with a red goldfish painted on it "
         "by its short string in her right hand, a plain BLANK pale-blue paper strip hanging below it. Yuuto wears his faded "
         "teal work shirt and a white towel round his neck, and holds his old bicycle." + SCALE)
CROSSING4 = CROSSING.replace("on a summer late afternoon, golden light",
                             "at a calm summer dusk: a soft pink-and-orange sunset sky fading to blue, warm low light, the "
                             "first warm street lamps glowing in the distance, a gentle breeze")
CHIME_RULE = " There is only ever ONE wind chime, held by its string in Mei's right hand; its paper strip is blank."
_v2_retired(4, "windchime", "Ep 4: The Wind Chime", [MEI, YUUTO], WEAR4, CROSSING4,
        "Early August, dusk, a gentle sea breeze, the soft tinkle of the glass wind chime. MOOD: curious, shy, a small "
        "step closer.",
        "Mei on the left holds the glass wind chime by its string in front of her and has just turned to look at Yuuto with "
        "a curious little smile, mouth closed; Yuuto on the right, hands on his bicycle, looks calmly ahead; the lowered "
        "barrier in front of them and the empty railway track across the foreground.",
        [
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
                        "The crossing bell rings off-screen; the wind chime tinkles softly in the breeze. [0-2s] Mei looks at "
                        "Yuuto, as if realising something. [2-5.5s] Mei SPEAKS OUT LOUD on camera (not a voiceover, not a "
                        "thought): her mouth clearly OPENS and her lips visibly form each syllable in sync as she says one "
                        "line; Yuuto is SILENT, lips pressed together, and turns his head towards her. [5.5-8s] Mei waits for "
                        "his answer with a curious smile, lips closed." + CHIME_RULE + " " + LIPS_SILENT),
             "speaker": "Mei only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Yuuto never speaks in this shot.",
             "line": "そういえば、名前、聞いてなかった。",
             "caption": "THE CROSSING\nEp 4 · The Wind Chime\n\"I never asked your name.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 4 · The Wind Chime"], [2.3, 5.6, "\"Come to think of it…\nI never asked your name.\""]],
             "audio": "The ding-ding-ding of the crossing bell, the soft tinkle of a glass wind chime, a gentle breeze, her "
                      "one curious line. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. The bell keeps ringing. [0-1.5s] Yuuto looks at Mei, a little surprised. [1.5-3.5s] Yuuto SPEAKS "
                        "OUT LOUD on camera, his mouth visibly opening and his lips moving in sync, saying ONE quiet word — his "
                        "name; Mei is SILENT. [3.5-8s] Mei smiles to herself, lips closed, looking down at the wind chime; "
                        "Yuuto looks away, a little shy, lips closed." + CHIME_RULE + " " + LIPS_SILENT),
             "speaker": "Yuuto only (speaking aloud with clearly visible lip movement; saying EXACTLY this word and nothing "
                        "else). Mei never speaks in this shot.",
             "line": "…悠人。",
             "caption": "\"…Yuuto.\"",
             "caption_parts": [[1.5, 3.6, "\"…Yuuto.\""]],
             "audio": "The crossing bell, the wind chime, his one quiet word. No other voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. NOBODY SPEAKS: both mouths stay closed. [0-1.5s] They stand side by side at dusk. [1.5-6s] "
                        + TRAIN + "; its rush of wind sets the glass wind chime in Mei's hand swinging and ringing wildly; as "
                        "the train clears they are revealed again. [6-8s] The train has gone; Mei holds the chime up, laughing "
                        "silently with her lips closed, and Yuuto smiles at her." + CHIME_RULE),
             "mute": True,
             "audio": "The bell, then the loud rumble, clatter and whoosh of a local train passing right in front, the glass "
                      "wind chime ringing wildly in its wind, then the gentle breeze again. No voices."},
            {"prompt": ("ONE CONTINUOUS UNCUT TAKE from the same locked-off view, exactly as in the start frame: NO cuts, NO "
                        "zoom. The barrier stays exactly where it is. [0-1s] Mei lowers the wind chime and turns to Yuuto. "
                        "[1-4.5s] Mei SPEAKS OUT LOUD on camera, her mouth clearly opening and her lips forming each syllable "
                        "in sync, saying one short, bright line; Yuuto is SILENT. [4.5-8s] Yuuto gives a small smile and a nod, "
                        "lips closed; Mei beams, lips closed." + CHIME_RULE + " " + LIPS_SILENT),
             "speaker": "Mei only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and nothing "
                        "else — no word before or after them). Yuuto never speaks in this shot.",
             "line": "芽衣。…また明日ね。",
             "caption": "\"I'm Mei. …See you tomorrow.\"",
             "caption_parts": [[1.1, 4.5, "\"I'm Mei.\n…See you tomorrow.\""]],
             "audio": "The bell stopping, the wind chime, distant waves, her one bright line. No other voices."},
        ],
        corner_tag="8月 · August",
        refs="refs_s5e04g",
        first_frame="refs_s5e04g/opening.png",
        )
# (v2 hook retired)

ARC4 = ('Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: a calm summer dusk at a small '
        'seaside railway crossing, pink-and-orange sky, a glass wind chime tinkling; a young woman turns to the young man '
        'beside her and realises she never asked his name — the music starts audibly from the very first second, soft, '
        'curious and twinkly. 8-16 s: he quietly tells her his name and she smiles to herself — shy, sweet and warm, staying '
        'under his voice. 16-24 s: a little green train rushes past in front of them and its wind sets the wind chime '
        'ringing; she laughs — the music lifts, sparkling and joyful. 24-32 s: she tells him her name and says "see you '
        'tomorrow" — warm, glowing, heart-fluttering, ending on a gentle open chord that rings out like a wind chime. No '
        'vocals. Fill the WHOLE 32+ seconds with no early ending.')
# (v2 Ep 4 music options retired)

# =================================================================================================================
# STORYLINE v3 (16 Nov): Eps 3–10 around town, different backgrounds, occasional inner voice; Ep 10 returns to the
# Ep 1 crossing. Plan: project doc claude/crossing-season4-v3-storyline.md. Openings: refs_s5v3/epNN.png.
# =================================================================================================================
def cam(where):
    return (where + " No signs, no lettering, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level shot, "
            "exactly as in the reference image; this exact angle and framing never change, both people stay large in "
            "frame. " + NOBODY_ELSE)

def talk(who, other, beats):
    return {"speaker": f"{who} only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and "
                       f"nothing else — no word before or after them). {other} never speaks in this shot."}

def vo_mei(text, at):
    return {"text": text, "at": at, "voice": "Aoede",
            "style": "[softly, a young woman's private inner thought, almost a whisper]", "gain": 1.6}

def vo_yuuto(text, at):
    return {"text": text, "at": at, "voice": "Puck",
            "style": "[softly, a young man's private inner thought, low and quiet, almost a whisper]", "gain": 1.6}

UNCUT = "ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
SPEAK = ("SPEAKS OUT LOUD on camera (not a voiceover, not a thought): the mouth clearly OPENS and the lips visibly form "
         "each syllable in sync")
THINK = (" During the inner thought nobody speaks: both mouths stay CLOSED and still (the thought is heard only as a "
         "voice-over added later).")

# ---- Ep 3 — The Melon Order (shaved-ice stand) -------------------------------------------------------------------
STAND = cam("Grandma's tiny old wooden shaved-ice stand by the sea road on a bright midsummer afternoon: a plain "
            "sky-blue cloth awning with no writing, the edge of a plain wooden counter along the bottom of the frame, "
            "the sea softly blurred behind. CLOSE chest-up two-shot: Mei behind the counter on the LEFT, Yuuto at the "
            "counter on the RIGHT, both in three-quarter view facing each other, both faces large. The ice machine is "
            "just beyond the LEFT edge of the frame, OUT OF FRAME; it is never seen.")
WEAR_E3 = ("WARDROBE (identical in every shot): Mei wears a sleeveless white linen top and a pale-blue apron, NO hat; "
           "HAIR (never changes): ALL her long wavy brown hair is pulled back into ONE low ponytail at the nape of her neck, "
           "tied with a lemon-yellow scrunchie, with a few soft side-swept strands at the front — NO loose hair over her "
           "shoulders, exactly as in the hair reference photo. Yuuto wears his faded teal work shirt and a white towel "
           "round his neck." + SCALE)
CUP = ("ONE white paper cup heaped with a huge, absurdly tall mound of shaved ice drenched in bright green melon syrup, "
       "dripping over the rim")
episode(3, "melon", "Ep 3: The Melon Order", [MEI, YUUTO], WEAR_E3, STAND,
        "Late July, bright hot afternoon, cicadas and distant waves. MOOD: playful, flustered, a happy surprise.",
        "Close two-shot across the counter: Mei on the left and Yuuto on the right look at each other, mouths closed; "
        "nothing in their hands; the blue awning and the blurred sea behind.",
        [
            {"prompt": (UNCUT + "[0-1.5s] Mei looks at Yuuto, surprised to see him. [1.5-4.5s] Mei " + SPEAK + ", one "
                        "short line with a small teasing smile; Yuuto is SILENT. [4.5-8s] Yuuto gives a small, shy shrug, "
                        "lips closed; Mei keeps smiling at him, lips closed. Nobody holds anything." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "…ほんとに来たんだ。",
             "caption": "THE CROSSING\nEp 3 · The Melon Order\n\"…You actually came.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 3 · The Melon Order"], [1.6, 4.5, "\"…You actually came.\""]],
             "audio": "Cicadas, distant waves, her one teasing line. No other voices."},
            {"prompt": (UNCUT + "[0-1s] Yuuto looks at Mei. [1-3s] Yuuto " + SPEAK + ", ordering in one short quiet "
                        "line; Mei is SILENT. [3-5s] Mei bites back a big smile, lips closed. [5-8s] Mei turns to her right, "
                        "towards the LEFT edge of the frame, and steps sideways OUT OF FRAME at the LEFT edge, where the ice "
                        "machine is (out of frame); she never turns her back to the camera. Nobody holds anything." + THINK + " " + LIPS_SILENT),
             **talk("Yuuto", "Mei", None),
             "line": "…メロン、ひとつ。",
             "caption": "\"…One melon, please.\"",
             "caption_parts": [[1.0, 3.2, "\"…One melon, please.\""], [5.2, 7.6, "(Mei, thinking) \"…He remembered.\""]],
             "voiceover": vo_mei("…覚えてたんだ。", 5.2),
             "audio": "Cicadas, his one quiet line. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS: both mouths stay closed. [0-5s] Mei is OFF-SCREEN beyond the LEFT edge, "
                        "making the ice; only Yuuto is in frame on the right at the counter, watching towards the LEFT edge "
                        "with a small smile, lips closed. [5-8s] Mei steps back into the frame from the LEFT edge to her place "
                        "behind the counter, facing Yuuto, holding in both hands " + CUP + ", trying to look casual. The ice machine is never seen."),
             "mute": True,
             "audio": "The rhythmic scrape of a hand-crank ice shaver off-screen, the glug of syrup, cicadas. No voices."},
            {"prompt": (UNCUT + "[0-1.5s] Mei sets " + CUP + " on the counter in front of Yuuto; Yuuto stares at the "
                        "enormous mound, eyebrows raised. [1.5-4s] Mei " + SPEAK + ", one short line, said slowly and clearly, "
                        "every syllable distinct (o-o-mo-ri, sa-a-bi-su yo), looking away with a little pout; Yuuto is SILENT. [4-8s] Yuuto laughs silently, lips closed, and picks up the spoon "
                        "beside the cup; Mei peeks at him and smiles, lips closed. There is only ONE cup." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "おおもり、サービスよ。",
             "caption": "\"Extra large. On the house.\"",
             "caption_parts": [[1.4, 4.2, "\"Extra large.\nOn the house.\""]],
             "audio": "Cicadas, distant waves, her one short line. No other voices."},
        ],
        switch=[{"shot": 2, "refs": "refs_s5e03v3_faces"}, {"shot": 3, "refs": "refs_s5e03v3_hair"}],
        corner_tag="7月 · July", refs="refs_s5e03v3", first_frame="refs_s5e03v3/opening.png")
S.hooks[3] = "He said melon.\nShe made it twice as big."

# ---- Ep 4 — The Chain (bike shop) --------------------------------------------------------------------------------
SHOP = cam("Inside Yuuto's small old bicycle repair shop with its wide front open to the street, warm late-afternoon "
           "light streaming in; bicycles hanging on the walls, wheels and tools, a workbench. Mei's delivery bicycle "
           "with a front basket stands between them. Mei crouches on the LEFT, Yuuto crouches on the RIGHT by the "
           "chain; frontal two-shot at their low eye level, both faces visible.")
WEAR_E4 = ("WARDROBE (identical in every shot): Mei wears her natural straw sun hat and a sleeveless soft peach linen "
           "dress. Yuuto wears his faded teal work shirt and a white towel round his neck." + SCALE)
episode(4, "chain", "Ep 4: The Chain", [MEI, YUUTO], WEAR_E4, SHOP,
        "Early August, warm late-afternoon light, the tick of a freewheel, cicadas outside. MOOD: cosy, curious, close.",
        "Yuuto crouches fixing the bicycle chain, hands a little greasy; Mei crouches beside him watching closely, a small "
        "smudge of grease on her cheek, mouth closed.",
        [
            {"prompt": (UNCUT + "[0-2s] Yuuto works the chain back onto the gear; Mei watches. [2-5s] Mei turns to him "
                        "and " + SPEAK + ", one curious line; Yuuto is SILENT, still working. [5-8s] Yuuto stops and looks "
                        "at her, surprised, lips closed; Mei waits, lips closed." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "名前、まだ聞いてなかった。",
             "caption": "THE CROSSING\nEp 4 · The Chain\n\"I still don't know your name.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 4 · The Chain"], [2.2, 5.2, "\"I still don't know your name.\""]],
             "audio": "The tick of a bicycle freewheel, the clink of the chain, cicadas outside, her one line. No other "
                      "voices."},
            {"prompt": (UNCUT + "[0-1.5s] Yuuto looks at her. [1.5-3.5s] Yuuto " + SPEAK + ", saying ONE word, his name; "
                        "Mei is SILENT. [3.5-8s] Mei smiles; Yuuto notices the grease smudge on her cheek and, a little shy, "
                        "points at his own cheek to tell her, lips closed." + LIPS_SILENT),
             **talk("Yuuto", "Mei", None),
             "line": "悠人。",
             "caption": "\"Yuuto.\"",
             "caption_parts": [[1.5, 3.5, "\"Yuuto.\""]],
             "audio": "The workshop hum, cicadas, his one word. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-4s] Mei rubs the wrong cheek, making the smudge worse; Yuuto laughs "
                        "silently, takes the clean end of the white towel round his neck and gently wipes the smudge off "
                        "her cheek. [4-8s] They both freeze, suddenly very close; Mei holds her breath, lips closed; Yuuto "
                        "pulls back, embarrassed, lips closed."),
             "mute": True,
             "voiceover": vo_yuuto("…近い。", 5.0),
             "caption_parts": [[5.0, 6.8, "(Yuuto, thinking) \"…Too close.\""]],
             "audio": "Quiet workshop, cicadas outside, a soft breeze. No voices."},
            {"prompt": (UNCUT + "[0-1s] Mei stands up a little, flustered. [1-3.5s] Mei " + SPEAK + ", saying her name "
                        "brightly; Yuuto is SILENT. [3.5-8s] Yuuto spins the pedal; the fixed chain runs smoothly; they "
                        "smile at each other, lips closed." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "私、芽衣。",
             "caption": "\"I'm Mei.\"",
             "caption_parts": [[1.0, 3.4, "\"I'm Mei.\""]],
             "audio": "Her one bright line, then the smooth whirr of a bicycle wheel spinning, cicadas. No other voices."},
        ],
        corner_tag="8月 · August", refs="refs_s5e04v3", first_frame="refs_s5e04v3/opening.png")
S.hooks[4] = "Four days of small talk.\nShe still didn't know his name."

# ---- Ep 5 — Evening Shower (bus shelter) -------------------------------------------------------------------------
SHELTER = cam("A tiny old wooden bus shelter on a country seaside road during a sudden heavy summer evening shower: a "
              "plain wooden bench inside, rain pouring off the edge of its tin roof in a curtain, grey-blue light, wet "
              "asphalt and green rice fields behind. Mei sits on the LEFT of the bench, Yuuto on the RIGHT; a closed "
              "clear umbrella leans against the bench; seen frontally from outside the shelter.")
WEAR_E5 = ("WARDROBE (identical in every shot): Mei wears a sleeveless sage-green floral sundress, hair damp. Yuuto "
           "wears his faded teal work shirt (damp) and a white towel round his neck. There is only ONE umbrella: a clear "
           "one." + SCALE)
episode(5, "shower", "Ep 5: Evening Shower", [MEI, YUUTO], WEAR_E5, SHELTER,
        "Mid August, a sudden heavy evening shower drumming on the tin roof. MOOD: hushed, tender, waiting.",
        "Both sit side by side on the bench, a little wet, looking out at the rain; the clear umbrella leans against the "
        "bench; mouths closed.",
        [
            {"prompt": (UNCUT + "Heavy rain pours off the roof. [0-2s] They sit watching the rain. [2-4.5s] Mei " + SPEAK
                        + ", one soft line, still looking out; Yuuto is SILENT. [4.5-8s] Yuuto glances at her, then back "
                        "at the rain, lips closed; Mei hugs her knees, lips closed." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "…やまないね。",
             "caption": "THE CROSSING\nEp 5 · Evening Shower\n\"…It won't stop.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 5 · Evening Shower"], [2.2, 4.5, "\"…It won't stop.\""]],
             "audio": "Heavy rain drumming on a tin roof and splashing on the road, her one soft line. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS: both mouths stay closed. [0-4s] Mei shivers slightly; Yuuto takes the "
                        "dry white towel from round his neck and drapes it over her shoulders without a word. [4-8s] Mei "
                        "looks at him, surprised; their shoulders are now almost touching; Yuuto keeps looking at the rain."
                        + THINK),
             "mute": True,
             "voiceover": vo_yuuto("…このまま、やまなきゃいいのに。", 4.6),
             "caption_parts": [[4.6, 7.6, "(Yuuto, thinking) \"…I wish it would never stop.\""]],
             "audio": "Heavy rain on the tin roof, the soft rustle of the towel. No voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-4s] The rain slowly eases to a drizzle; light brightens a little over "
                        "the fields. [4-8s] Mei, wrapped in his towel, slowly leans her shoulder against his; Yuuto goes "
                        "very still, lips closed."),
             "mute": True,
             "audio": "Rain easing to a soft drizzle, dripping eaves, a distant frog. No voices."},
            {"prompt": (UNCUT + "[0-1.5s] Yuuto picks up the clear umbrella and puts it into Mei's hand. [1.5-4s] Yuuto "
                        + SPEAK + ", one short line; Mei is SILENT, holding the umbrella in her right hand. [4-6.5s] "
                        "Yuuto stands and runs out of the shelter to the RIGHT into the drizzle and out of frame. [6.5-8s] "
                        "Mei, alone on the bench in his towel, holding the umbrella, smiles to herself, lips closed. The "
                        "umbrella is always held by a hand." + LIPS_SILENT),
             **talk("Yuuto", "Mei", None),
             "line": "返さなくていい。",
             "caption": "\"You don't have to give it back.\"",
             "caption_parts": [[1.5, 4.0, "\"You don't have to give it back.\""]],
             "audio": "Drizzle, his one quiet line, quick footsteps splashing away. No other voices."},
        ],
        corner_tag="8月 · August", refs="refs_s5e05v3", first_frame="refs_s5e05v3/opening.png")
S.hooks[5] = "One bench.\nOne umbrella.\nNo bus coming."

# ---- Ep 6 — The Beach (dusk, first fight) ------------------------------------------------------------------------
BEACH = cam("A quiet sandy beach at dusk, the sky deep orange and violet over a calm sea, a low concrete sea wall "
            "behind. Mei stands on the LEFT, barefoot, holding her sandals; Yuuto stands a step apart on the RIGHT, "
            "hands in his pockets; seen at eye level from slightly in front and to the side.")
WEAR_E6 = ("WARDROBE (identical in every shot): Mei wears a white short-sleeved linen shirt-dress, barefoot, holding her "
           "sandals. Yuuto wears his faded teal work shirt and a white towel round his neck." + SCALE)
episode(6, "beach", "Ep 6: The Beach", [MEI, YUUTO], WEAR_E6, BEACH,
        "Mid August, dusk, soft waves. MOOD: wistful, tense, the first crack.",
        "Mei faces the sea, troubled, holding her sandals; Yuuto, a step apart, looks at her; long shadows on the sand; "
        "mouths closed.",
        [
            {"prompt": (UNCUT + "Soft waves. [0-2s] Mei looks at the sea, gathering courage. [2-5.5s] Mei turns to Yuuto "
                        "and " + SPEAK + ", one quiet line; Yuuto is SILENT. [5.5-8s] Yuuto's face falls slightly; he "
                        "looks away at the sea, lips closed." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "九月には、東京に戻るの。",
             "caption": "THE CROSSING\nEp 6 · The Beach\n\"I go back to Tokyo in September.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 6 · The Beach"], [2.2, 5.6, "\"I go back to Tokyo\nin September.\""]],
             "audio": "Soft waves, a distant gull, her one quiet line. No other voices."},
            {"prompt": (UNCUT + "[0-2s] Yuuto keeps looking at the sea. [2-4s] Yuuto " + SPEAK + ", two flat quiet "
                        "syllables, not looking at her; Mei is SILENT. [4-8s] Mei stares at him, hurt, waiting for more; "
                        "he says nothing more, lips closed." + LIPS_SILENT),
             **talk("Yuuto", "Mei", None),
             "line": "…そっか。",
             "caption": "\"…I see.\"",
             "caption_parts": [[2.0, 4.0, "\"…I see.\""]],
             "audio": "Waves, his one flat word. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS: both mouths stay closed. [0-4s] Mei waits, her eyes glistening; Yuuto "
                        "doesn't turn. [4-8s] Mei turns away and starts walking off along the sand to the LEFT, sandals in "
                        "hand." + THINK),
             "mute": True,
             "voiceover": vo_mei("…引き止めてよ。", 1.2),
             "caption_parts": [[1.2, 3.6, "(Mei, thinking) \"…Ask me to stay.\""]],
             "audio": "Waves, her bare footsteps on the sand. No voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-3s] Mei walks away to the LEFT out of frame. [3-8s] Yuuto, alone, "
                        "finally turns to look where she went, then walks slowly away to the RIGHT, the dusk sky behind "
                        "him; the beach is left empty with their two lines of footprints going opposite ways."),
             "mute": True,
             "audio": "Waves, slow footsteps on sand fading, the wind. No voices."},
        ],
        corner_tag="8月 · August", refs="refs_s5e06v3", first_frame="refs_s5e06v3/opening.png")
S.hooks[6] = "Summer has an end date.\nShe just told him."

# ---- Ep 7 — Fireworks (sea-wall steps, from behind) --------------------------------------------------------------
STEPS = cam("Summer festival night on the stone steps of the sea wall, seen FROM BEHIND them slightly to the side: huge "
            "colourful fireworks blooming over the dark sea in front of them, their silhouettes rim-lit by the glow. Mei "
            "sits on the LEFT, Yuuto on the RIGHT, side by side on the same step, faces turned partly towards each other "
            "in profile.")
WEAR_E7 = ("WARDROBE (identical in every shot): Mei wears a deep navy cotton yukata with a white morning-glory pattern and "
           "a soft yellow obi, hair in a loose low bun with the lemon-yellow scrunchie. Yuuto wears a dark grey jinbei."
           + SCALE)
episode(7, "fireworks", "Ep 7: Fireworks", [MEI, YUUTO], WEAR_E7, STEPS,
        "Late August, festival night, fireworks booming over the sea. MOOD: reconciliation without words, breathless.",
        "Seen from behind: they sit side by side on the steps, a small gap between them, looking at the fireworks over "
        "the sea; their hands rest on the step, NOT touching; mouths closed.",
        [
            {"prompt": (UNCUT + "Fireworks bloom over the sea. [0-3s] They sit with a small awkward gap between them, "
                        "watching. [3-6s] Mei, in profile, " + SPEAK + ", one soft word; Yuuto is SILENT. [6-8s] Yuuto "
                        "turns his head slightly towards her, lips closed." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "…きれい。",
             "caption": "THE CROSSING\nEp 7 · Fireworks\n\"…Beautiful.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 7 · Fireworks"], [3.0, 5.6, "\"…Beautiful.\""]],
             "audio": "Fireworks booming and crackling over the sea, a distant festival crowd, her one soft word. No "
                      "other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS: both mouths stay closed. [0-8s] Yuuto is not watching the fireworks at "
                        "all — he looks at Mei's profile lit by their colours; Mei keeps watching the sky." + THINK),
             "mute": True,
             "voiceover": vo_yuuto("…花火なんか、見てない。", 2.0),
             "caption_parts": [[2.0, 4.8, "(Yuuto, thinking) \"…I'm not watching the fireworks.\""]],
             "audio": "Fireworks booming, crackling sparks. No voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-5s] A big golden firework fills the sky; Yuuto's hand slowly moves "
                        "across the stone step and covers Mei's hand. [5-8s] Mei looks down at their hands, then turns her "
                        "hand over and laces her fingers with his, lips closed."),
             "mute": True,
             "audio": "A huge firework boom and a long golden crackle. No voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-8s] Holding hands, they lean a little closer; Mei rests her head on "
                        "Yuuto's shoulder as the final burst of fireworks lights the sea; both faces, in profile, "
                        "softly smiling, lips closed."),
             "mute": True,
             "audio": "The grand finale of fireworks, then the hush of the sea and a distant cheer. No voices."},
        ],
        corner_tag="8月 · August", refs="refs_s5e07v3", first_frame="refs_s5e07v3/opening.png")
S.hooks[7] = "They didn't apologise.\nThey didn't have to."

# ---- Ep 8 — Sparklers (shop step at night) -----------------------------------------------------------------------
STEP = cam("Late night on the front step of Yuuto's closed bicycle shop (shutter half down, one warm bulb above), a quiet "
           "street. Mei sits on the LEFT of the low step, Yuuto on the RIGHT; close frontal two-shot at their eye level, "
           "faces large; a small metal bucket of water beside them.")
WEAR_E8 = ("WARDROBE (identical in every shot): Mei wears a simple white cotton T-shirt and a long soft mustard skirt. "
           "Yuuto wears his faded teal work shirt." + SCALE)
SPARK = " Each of them holds ONE lit senko-hanabi sparkler, small crackling sparks lighting their faces from below."
episode(8, "sparklers", "Ep 8: Sparklers", [MEI, YUUTO], WEAR_E8, STEP,
        "End of August, late night, crickets, the tiny crackle of sparklers. MOOD: intimate, honest, bittersweet.",
        "Both sit on the step, EACH holding one lit senko-hanabi sparkler, sparks lighting their faces; mouths closed.",
        [
            {"prompt": (UNCUT + "[0-2s] They watch their sparklers crackle." + SPARK + " [2-5s] Yuuto " + SPEAK + ", one "
                        "quiet line, with a small challenging smile; Mei is SILENT. [5-8s] Mei grins and nods, accepting "
                        "the game, lips closed." + LIPS_SILENT),
             **talk("Yuuto", "Mei", None),
             "line": "先に落ちたら、本当のこと言う。",
             "caption": "THE CROSSING\nEp 8 · Sparklers\n\"Whoever's drops first tells the truth.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 8 · Sparklers"], [2.0, 5.2, "\"Whoever's drops first\ntells the truth.\""]],
             "audio": "Crickets, the tiny crackle of two sparklers, his one quiet line. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS: both mouths stay closed." + SPARK + " [0-5s] They hold their sparklers "
                        "very still, watching the glowing beads. [5-8s] Mei's glowing bead trembles and drops to the "
                        "ground first; she gasps silently, lips closed; Yuuto looks at her."),
             "mute": True,
             "audio": "Crickets, crackling sparks, a tiny hiss as a glowing bead drops. No voices."},
            {"prompt": (UNCUT + "[0-2s] Mei looks at her dead sparkler, then at Yuuto. [2-5s] Mei " + SPEAK + ", one "
                        "quiet honest line; Yuuto is SILENT. [5-8s] Yuuto's sparkler keeps glowing; he looks at her, "
                        "stunned, lips closed." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "…帰りたくない。",
             "caption": "\"…I don't want to go back.\"",
             "caption_parts": [[2.0, 4.8, "\"…I don't want to go back.\""]],
             "audio": "Crickets, one sparkler still crackling, her one quiet line. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-6s] Yuuto's sparkler slowly burns out and its glowing bead falls too; "
                        "in the dim warm light of the bulb they sit in silence, shoulders touching. [6-8s] Mei leans her "
                        "head against his shoulder, lips closed."),
             "mute": True,
             "voiceover": vo_yuuto("…俺も。", 2.4),
             "caption_parts": [[2.4, 4.4, "(Yuuto, thinking) \"…Me neither.\""]],
             "audio": "Crickets, the last crackle fading, a distant wave. No voices."},
        ],
        corner_tag="8月 · August", refs="refs_s5e08v3", first_frame="refs_s5e08v3/opening.png")
S.hooks[8] = "Whoever's sparkler drops first\nhas to tell the truth."

# ---- Ep 9 — The Last Train of Summer (station platform) ----------------------------------------------------------
PLATFORM = cam("A small old seaside railway station platform on a bright, slightly hazy late-summer morning: a single "
               "wooden bench, potted morning glories, the sea beyond the fence. A cream-and-green two-car local train "
               "(no text on it) waits with its doors open behind them, DOORS facing the platform. Mei stands on the LEFT "
               "with her suitcase, Yuuto on the RIGHT, facing each other at arm's length; seen along the platform in "
               "three-quarter view, faces large.")
WEAR_E9 = ("WARDROBE (identical in every shot): Mei wears her natural straw sun hat and a light linen blouse with a "
           "cardigan over her arm, and has a medium suitcase. Yuuto wears his faded teal work shirt and a white towel round "
           "his neck." + SCALE)
episode(9, "lasttrain", "Ep 9: The Last Train of Summer", [MEI, YUUTO], WEAR_E9, PLATFORM,
        "Last day of August, morning, cicadas fading, the train idling. MOOD: bittersweet goodbye, words unsaid.",
        "Mei with her suitcase faces Yuuto at arm's length on the platform; the train waits behind with doors open; both "
        "unsure; mouths closed.",
        [
            {"prompt": (UNCUT + "The train idles. [0-8s] They stand facing each other; neither knows what to say; Mei "
                        "grips her suitcase handle; Yuuto looks down, then up at her. Both mouths stay closed." + THINK),
             "mute": True,
             "voiceover": vo_yuuto("…言え。今、言え。", 3.0),
             "caption": "THE CROSSING\nEp 9 · The Last Train of Summer",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 9 · The Last Train of Summer"],
                               [3.0, 5.4, "(Yuuto, thinking) \"…Say it. Say it now.\""]],
             "audio": "A train idling, a few late cicadas, gulls. No voices."},
            {"prompt": (UNCUT + "[0-1.5s] Mei takes a breath. [1.5-3.5s] Mei " + SPEAK + ", starting one word, but a "
                        "loud departure bell rings over it; Yuuto is SILENT, leaning in, straining to hear. [3.5-8s] The "
                        "bell keeps ringing; Mei gives up, a sad little smile, and picks up her suitcase, lips closed."
                        + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "好き──",
             "caption": "\"I lo—\"",
             "caption_parts": [[1.5, 3.5, "\"I lo—\""]],
             "audio": "Her one word cut off by a loud ringing station departure bell, the train idling. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-4s] Mei steps onto the train with her suitcase and turns in the "
                        "doorway; Yuuto takes one step forward. [4-8s] The doors slide shut between them; Mei stands "
                        "behind the door window, palm on the glass, lips closed."),
             "mute": True,
             "audio": "The departure bell stopping, the hiss and thud of train doors closing. No voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-8s] The train slowly pulls away to the LEFT, Mei's face in the door "
                        "window sliding out of frame; Yuuto is left alone on the platform, watching it go, his hand half "
                        "raised, lips closed."),
             "mute": True,
             "voiceover": vo_yuuto("…言えなかった。", 4.6),
             "caption_parts": [[4.6, 6.8, "(Yuuto, thinking) \"…I couldn't say it.\""]],
             "audio": "The train's motor rising as it pulls away and fades, cicadas, the sea. No voices."},
        ],
        corner_tag="8月31日 · Aug 31", refs="refs_s5e09v3", first_frame="refs_s5e09v3/opening.png")
S.hooks[9] = "She said it.\nThe bell was louder."

# ---- Ep 10 — The Crossing (one year later, the Ep 1 shot) --------------------------------------------------------
WEAR_E10 = ("WARDROBE (identical in every shot): Mei wears her natural straw sun hat and a sleeveless white summer dress. "
            "Yuuto wears his faded teal work shirt and a white towel round his neck, and holds his old bicycle." + SCALE)
episode(10, "crossing", "Ep 10: The Crossing", [MEI, YUUTO], WEAR_E10, CROSSING,
        "July, ONE YEAR LATER, golden late-afternoon light, cicadas, the crossing bell. MOOD: homecoming, quiet joy.",
        "Mei has just stepped up beside Yuuto behind the lowered barrier, looking at him with a soft knowing smile; Yuuto "
        "turns to her, surprised; the empty track across the foreground.",
        [
            {"prompt": (UNCUT + "The crossing bell rings. [0-2s] Yuuto stares at Mei, unable to believe it. [2-5s] Mei "
                        + SPEAK + ", one soft line with a smile; Yuuto is SILENT. [5-8s] Yuuto's surprise melts into a "
                        "slow smile, lips closed." + LIPS_SILENT),
             **talk("Mei", "Yuuto", None),
             "line": "…この時間だと思った。",
             "caption": "THE CROSSING\nEp 10 · The Crossing\n\"…I thought you'd be here at this time.\"",
             "caption_parts": [[0.3, 2.8, "THE CROSSING\nEp 10 · The Crossing"], [2.2, 5.2, "\"…I thought you'd be here\nat this time.\""]],
             "audio": "The ding-ding-ding of the crossing bell, cicadas, her one soft line. No other voices."},
            {"prompt": (UNCUT + "The bell keeps ringing. [0-1.5s] Yuuto looks at her. [1.5-5s] Yuuto " + SPEAK + ", one "
                        "quiet line; Mei is SILENT. [5-8s] Mei's eyes fill; she laughs softly, lips closed." + LIPS_SILENT),
             **talk("Yuuto", "Mei", None),
             "line": "…聞こえてたよ。去年の。",
             "caption": "\"…I heard you. Last year.\"",
             "caption_parts": [[1.5, 5.0, "\"…I heard you.\nLast year.\""]],
             "audio": "The crossing bell, his one quiet line. No other voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS: both mouths stay closed. [0-1.5s] They stand side by side. [1.5-6s] " + TRAIN
                        + "; as it clears they are revealed holding hands. [6-8s] Mei smiles up at Yuuto."),
             "mute": True,
             "audio": "The bell, then the rumble and whoosh of a local train passing right in front, cicadas. No voices."},
            {"prompt": (UNCUT + "NOBODY SPEAKS. [0-8s] The bell stops. Holding hands, with Yuuto wheeling his bicycle "
                        "with his other hand, they stand together looking ahead with quiet happy smiles as the golden light "
                        "glows, lips closed. The barrier stays where it is."),
             "mute": True,
             "voiceover": vo_mei("…ただいま。", 3.2),
             "caption_parts": [[3.2, 5.4, "(Mei, thinking) \"…I'm home.\""]],
             "audio": "The bell stopping, cicadas, distant waves. No voices."},
        ],
        corner_tag="一年後 · One year later", refs="refs_s5e10v3", first_frame="refs_s5e10v3/opening.png")
S.hooks[10] = "One year later.\nSame crossing.\nSame time."

# v2 Ep 4 (windchime) retired 16 Nov — final kept in output/FINAL_crossing_S5/
# v2 Ep 3 (shower) retired 16 Nov — final kept in output/FINAL_crossing_S5/
S.lock(2)   # Ep 2 FINAL (15 Nov): opening = option 1 edited (B1: wipes forehead with back of hand, no cloth); shots = take 3 / take 1 (cicada buzz cut ~10 dB, original in output/…/loud/) / take 2 (0.42 s blend at cut) / round-1 take 1 (first 10 frames replaced by an optical-flow morph from shot 3's last frame), music SP1 Sea Breeze
S.lock(1)   # Ep 1 FINAL (15 Nov): opening v6 opt 4 (no gantry); shots = take 1 / take 1 / take 2 (train in front) / r1 fill (end-frame locked, barrier hinged right, stays up, 0.33 s blend at cut); bell & train softened in edit (originals in output/…/loud/), music SP1 Sea Breeze

if __name__ == "__main__":
    S.main()
