"""Season 6 — 路面電車 The Tram (Hong Kong). Writes episodes/lasttrain_s6eNN_*.json.

Plan: season6_plan.md.
Cast: Aoi = portraits/s6/aoi_1.png, Kohei = portraits/s6/kohei_1.png.
Reference sets in portraits/final/{aoi,kohei}_{source,front,three_quarter,full}.png.

    python3 seasons/s6_tram.py --dry-run
    python3 seasons/s6_tram.py --only 1
    bash scripts/q.sh "refs s6 1"
    bash scripts/q.sh "episodes/lasttrain_s6e01_dingding.json --shots 1 --takes 3"
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, LOOK, LIPS_SILENT, NOBODY_ELSE  # noqa: E402,F401

# ---------------------------------------------------------------------------------------------------------------
# Season settings (override LOOK's "no readable text" clause so Hong Kong neon signs can show authentic Traditional Chinese)
# ---------------------------------------------------------------------------------------------------------------
HK_LOOK = LOOK.replace(
    "No readable text anywhere: no signs, posters, menus, labels, logos, numbers, screens with writing or clock faces "
    "— any signage or packaging is soft, blurred and unreadable. ",
    "Authentic Hong Kong atmosphere: readable Traditional Chinese neon signs (e.g. 押, 酒家, 茶餐廳, 冰室, 酒吧, 香港) "
    "glowing naturally in the midground/background in warm red, emerald green and amber, softened naturally by shallow "
    "depth of field; keep foreground objects unbranded and avoid garbled English text. ",
)

MUSIC = (
    "Nostalgic 1990s Hong Kong late-night indie jazz-pop instrumental: warm detuned Rhodes electric piano, a dreamy "
    "chorus-soaked clean electric guitar melody, soft muted bass, gentle brushed snare, subtle vinyl warmth, around "
    "78 BPM, humid, wry, intimate and wistful. {extra}"
)

S = Season(
    code="s6",
    title="The Tram",
    tag_label="路面電車 THE TRAM",
    music=MUSIC,
    music_volume=0.30,
    film="warm, wry, nostalgic Japanese live-action TV drama set in Hong Kong",
    look=HK_LOOK,
)
tag, episode = S.tag, S.episode

# ---------------------------------------------------------------------------------------------------------------
# Cast (portraits/final/{aoi,kohei}_*.png)
# ---------------------------------------------------------------------------------------------------------------
AOI = (
    "AOI (matches the reference photos of the tan woman with black glasses): a Japanese woman of about 28 living in "
    "Hong Kong; warm sun-tanned skin, shoulder-length dark-brown hair loosely clipped half-up with a matte claw clip "
    "and wispy strands framing her face, distinctive THICK BLACK-RIMMED RECTANGULAR ACETATE GLASSES worn in EVERY "
    "shot, bright observant dark eyes, a wry quick half-smile. Voice: young early-20s Tokyo woman's voice — bright, "
    "light, higher-pitched, airy and modern with a relaxed, effortlessly cool casual cadence."
)
KOHEI = (
    "KOHEI (matches the reference photos of the man with small eyes): a Japanese man of about 30 living in Hong Kong; "
    "NOT very tall, modest everyday build, distinctive small narrow warm single-lid dark eyes that crinkle into "
    "crescent lines when he smiles, neat slightly tousled short black hair, faint stubble, gentle understated face. "
    "Voice: soft, slightly hesitant, deadpan-polite, dry self-deprecating humour."
)
SCALE = (
    " SIZE AND SCALE: Kohei is not very tall (modest build), yet still slightly taller than Aoi — side by side at the "
    "same distance from the camera, the top of Aoi's head reaches roughly Kohei's eyebrows/temple (about 6–8 cm "
    "shorter than him). Never make Kohei tower over Aoi, and never make Aoi taller than Kohei."
)

UNCUT = "ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
SPEAK = (
    "SPEAKS OUT LOUD on camera (not a voiceover, not a thought): the mouth clearly OPENS and the lips visibly form "
    "each syllable in sync"
)

def talk(who, other):
    return {
        "speaker": (
            f"{who} only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and "
            f"nothing else — no word before or after them). {other} never speaks in this shot."
        )
    }

# ---------------------------------------------------------------------------------------------------------------
# Ep 1 — The Ding Ding (Upper deck of an old wooden Hong Kong double-decker tram at night)
# ---------------------------------------------------------------------------------------------------------------
WEAR1 = (
    "WARDROBE (identical in every shot): Aoi wears a breathable cream sleeveless linen blouse with an unbuttoned olive "
    "cotton overshirt draped loosely over her shoulders and her thick black-rimmed rectangular glasses, a plain canvas "
    "tote resting on her lap. Kohei wears a slightly rumpled pale-blue short-sleeve oxford button-down shirt (top "
    "button undone), dark chinos, and a worn dark leather shoulder bag resting on his lap." + SCALE
)

TRAM = (
    "Inside the upper deck of an old green-and-cream wooden Hong Kong double-decker tram (Ding Ding) at night: a "
    "warm varnished wooden bench seat runs ACROSS the frame facing the camera, dark-green painted iron armrests and "
    "vertical grab poles, warm overhead vintage bulbs casting amber light. Behind the bench, rain-streaked tram "
    "windows look out onto a humid Hong Kong Island street at night where warm red, emerald green, and amber "
    "Traditional Chinese Hong Kong neon signs (押, 酒家, 茶餐廳, 香港) drift slowly past from left to right, softly "
    "reflected in the wet glass. KOHEI sits on the LEFT and AOI sits on the RIGHT on the same wooden bench with a "
    "small gap between them. FIXED CAMERA: a locked-off, eye-level, symmetrical STRAIGHT-ON frontal medium two-shot "
    "from across the upper deck; both are seen from about the thighs up, faces large and clear. This exact angle "
    "never changes. " + NOBODY_ELSE
)

episode(
    1,
    "dingding",
    "Ep 1: The Ding Ding",
    [KOHEI, AOI],
    WEAR1,
    TRAM,
    "Early June in Hong Kong, warm humid rainy night outside, freezing air-conditioning inside the tram. MOOD: tired, "
    "wry, nostalgic — the instant relief of hearing Japanese 2,800 km from home.",
    "Kohei sits on the left half of the wooden tram bench, tired after overtime, arms lightly crossed over his "
    "short-sleeve pale-blue shirt in the cold air-con, looking ahead with a weary expression, mouth closed; Aoi sits "
    "on the right half of the same bench with a small gap between them, wearing her thick black glasses and olive "
    "overshirt over her cream linen top, looking tiredly towards the rain-streaked window, mouth closed; warm vintage "
    "tram bulbs above and glowing Hong Kong Traditional Chinese neon signs (押, 茶餐廳, 酒家) outside the wet windows.",
    [
        {
            "prompt": (
                UNCUT
                + "[0-2s] The wooden tram gently sways as glowing neon drifts slowly past the wet windows behind them; "
                "Kohei shivers slightly and rubs his forearms in his short-sleeve shirt, letting out a quiet tired sigh. "
                "[2-5.5s] Looking straight ahead, muttering to himself in Japanese, Kohei "
                + SPEAK
                + ", saying one dry, exhausted line; Aoi is SILENT, lips pressed together. [5.5-8s] Hearing Japanese, "
                "Aoi blinks in surprise behind her black glasses and slowly turns her head towards Kohei, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…なんで香港、こんなに寒いんだ。",
            "caption": "THE TRAM\nEp 1 · The Ding Ding\n\"…Why is Hong Kong always this freezing?\"",
            "caption_parts": [
                [0.3, 2.5, "THE TRAM\nEp 1 · The Ding Ding"],
                [2.1, 5.6, "\"…Why is Hong Kong\nalways this freezing?\""],
            ],
            "audio": (
                "The gentle rhythmic clatter and hum of an old Hong Kong wooden tram moving at night, faint rain on "
                "glass, air-con hum, his one quiet muttered Japanese line. No other voices."
            ),
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Aoi looks at Kohei with a wry, amused glint behind her black glasses; Kohei hasn't noticed "
                "her looking yet. [1.5-5s] Aoi "
                + SPEAK
                + ", replying casually in Japanese with a dry half-smile; Kohei is SILENT. [5-8s] Kohei freezes in "
                "startled embarrassment at being overheard, slowly turning his head to stare at her, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "冷房は強めが礼儀らしいよ。",
            "caption": "\"Apparently, freezing AC is good manners here.\"",
            "caption_parts": [[1.5, 5.1, "\"Apparently, freezing AC\nis good manners here.\""]],
            "audio": "Gentle tram rattle, faint rain outside, her one dry amused line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-2s] Kohei blinks sheepishly at Aoi, caught off guard, "
                "then lets out a silent embarrassed laugh as his small eyes crinkle warmly. [2-5.5s] The tram slows "
                "slightly with a soft metallic ding-ding bell; warm amber and emerald Hong Kong neon washes softly "
                "across their faces through the rain-streaked glass. [5.5-8s] Aoi laughs quietly with lips closed and "
                "pushes her black glasses gently up her nose, looking genuinely amused."
            ),
            "mute": True,
            "audio": (
                "The gentle rumble of the slowing Hong Kong tram, a clear classic metallic 'ding-ding' tram bell, "
                "soft rain against the glass. No voices."
            ),
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] The tram glides gently forward again; Aoi turns back towards Kohei with a warm, wry smile. "
                "[1.5-4s] Aoi "
                + SPEAK
                + ", asking one short, light question; Kohei is SILENT. [4-8s] Kohei's shoulders visibly relax; he "
                "gives a relieved, gentle nod and a warm closed-mouth smile, his small eyes crinkling, and Aoi smiles "
                "back as neon lights drift past the window. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "…東京から？",
            "caption": "\"…From Tokyo?\"",
            "caption_parts": [[1.5, 3.8, "\"…From Tokyo?\""], [6.0, 7.95, tag(1)]],
            "audio": "Gentle tram clatter, rain on glass, her one warm quiet question. No other voices.",
        },
    ],
    corner_tag="香港 · 6月",
)

S.hooks[1] = "2,800 km from Tokyo.\nSame tired sigh."

ARC1 = (
    "Score written to picture for a 32-second scene, following its beats exactly: 0-8 s: night inside the upper deck "
    "of a rattling wooden Hong Kong tram in the rain, neon drifting past; a tired Japanese expat shivers in the cold "
    "air-con and mutters to himself — the music starts audibly from the very first second, warm, slightly weary and "
    "wistful. 8-16 s: the Japanese woman sitting next to him hears him and replies with a dry joke about freezing "
    "AC — the music lightens with a wry, curious smile, staying gentle under her voice. 16-24 s: the tram bell rings "
    "'ding-ding' and neon washes across their faces as they share a quiet laugh — warm, nostalgic, intimate Hong Kong "
    "night groove. 24-32 s: she asks softly 'From Tokyo?' and he nods, relieved — tender, cosy, ending on a warm "
    "lingering Rhodes chord. No vocals. Fill the WHOLE 32+ seconds with no early ending."
)

S.music_options.update(
    {
        1: {
            "HK1_midnight_tram": (
                "Nostalgic 1990s Hong Kong late-night indie jazz-pop instrumental: warm detuned Rhodes electric piano, "
                "dreamy chorus-soaked clean electric guitar melody, soft muted bass, brushed snare, around 78 BPM, "
                "humid, wry and intimate. " + ARC1
            ),
            "HK2_neon_rain": (
                "Dreamy late-night Hong Kong cinema instrumental: lush warm electric piano, sparse melancholic muted "
                "tenor saxophone phrase, soft upright bass and gentle vinyl hiss, around 72 BPM, romantic and nostalgic. "
                + ARC1
            ),
            "HK3_wanchai_lofi": (
                "Warm late-night Hong Kong lo-fi city-pop instrumental: glassy electric piano chords, a mellow clean "
                "guitar riff, round warm bass, soft rimshot groove, around 84 BPM, cosy, wry and bittersweet. " + ARC1
            ),
            "HK4_harbour_strings": (
                "Intimate indie film score instrumental: close-mic felt piano, soft fingerpicked nylon guitar, subtle "
                "warm string pad, around 70 BPM, tender, homesick and comforting. " + ARC1
            ),
        }
    }
)

THINK = (
    " During the inner thought nobody speaks: both mouths stay CLOSED and still (the thought is heard only as a "
    "voice-over added later)."
)


def vo_aoi(text, at):
    return {
        "text": text,
        "at": at,
        "voice": "Aoede",
        "style": "[softly, a young woman's private inner thought, warm and wry, almost a whisper]",
        "gain": 1.6,
    }


def vo_kohei(text, at):
    return {
        "text": text,
        "at": at,
        "voice": "Puck",
        "style": "[softly, a young man's private inner thought, low and quiet, almost a whisper]",
        "gain": 1.6,
    }


# ---------------------------------------------------------------------------------------------------------------
# Ep 2 — Iced Lemon Tea (Retro Hong Kong cha chaan teng corner booth at night)
# ---------------------------------------------------------------------------------------------------------------
WEAR2 = (
    "WARDROBE (identical in every shot): Aoi wears a crisp white short-sleeve cotton button-down shirt (rolled sleeves) "
    "and her thick black-rimmed rectangular glasses, hair clipped half-up with her matte claw clip. Kohei wears a "
    "slightly rumpled white oxford shirt with sleeves rolled to the elbows over a grey undershirt." + SCALE
)
CHACHAANTENG = (
    "Inside a classic retro Hong Kong cha chaan teng (冰室 / 茶餐廳) corner booth at night: pale mint-green square wall "
    "tiles, dark-green vinyl booth benches facing each other across a narrow cream Formica table in the foreground. "
    "On the table stand TWO tall clear glasses of Hong Kong iced lemon tea packed with thick yellow lemon slices and "
    "long metal spoons, plus a small plain paper napkin holder. On the tiled wall behind the table hang vintage "
    "Traditional Chinese plaques (冰室, 凍檸茶, 奶茶); outside the large front window, glowing Hong Kong neon signs "
    "reflect warmly. KOHEI sits on the LEFT vinyl bench and AOI sits on the RIGHT vinyl bench across the table from "
    "each other, angled slightly toward the camera. FIXED CAMERA: a locked-off, eye-level, symmetrical frontal medium "
    "two-shot from the open end of the booth; both seen from the waist up, faces large and clear. This exact angle "
    "never changes. " + NOBODY_ELSE
)
episode(
    2,
    "lemontea",
    "Ep 2: Iced Lemon Tea",
    [KOHEI, AOI],
    WEAR2,
    CHACHAANTENG,
    "Late June, humid Hong Kong night, warm overhead fluorescent glow inside the retro café. MOOD: wry, playful, "
    "comfortable.",
    "Kohei sits on the left green vinyl bench looking skeptically at his tall glass of iced lemon tea on the Formica "
    "table, hand near the glass, mouth closed; Aoi sits across from him on the right green vinyl bench, leaning "
    "slightly forward with an amused glint behind her thick black glasses, mouth closed; two tall glasses of iced "
    "lemon tea with thick lemon slices and long spoons on the table between them; mint-green wall tiles with vintage "
    "Traditional Chinese plaques (冰室, 凍檸茶, 奶茶) and warm glowing neon outside the window.",
    [
        {
            "prompt": (
                UNCUT
                + "[0-2s] Kohei takes a tentative sip of his iced lemon tea and sets it down with a mild grimace. "
                "[2-5.5s] Looking across at Aoi, Kohei "
                + SPEAK
                + ", saying one deadpan bewildered line; Aoi is SILENT, suppressing a grin. [5.5-8s] Aoi shakes her "
                "head with amused exasperation, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…なんか、ただの薄い紅茶なんですけど。",
            "caption": "THE TRAM\nEp 2 · Iced Lemon Tea\n\"…It just tastes like weak tea.\"",
            "caption_parts": [
                [0.3, 2.5, "THE TRAM\nEp 2 · Iced Lemon Tea"],
                [2.1, 5.5, "\"…It just tastes like weak tea.\""],
            ],
            "audio": "Soft clink of ice in glass, gentle ceiling fan hum, distant café clatter, his deadpan line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Aoi reaches across, picks up the long metal spoon in Kohei's glass, and demonstrates firmly "
                "jabbing and crushing the lemon slices at the bottom. [1.5-4.5s] Aoi "
                + SPEAK
                + ", instructing him briskly with a grin; Kohei is SILENT, watching intently. [4.5-8s] Aoi lets go of "
                "the spoon and sits back, lips closed; Kohei blinks at the glass. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "潰すの。思いっきり。",
            "caption": "\"You crush it. Really go for it.\"",
            "caption_parts": [[1.5, 4.5, "\"You crush it.\nReally go for it.\""]],
            "audio": "Clinking metal spoon against glass and ice, her bright teasing line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-3s] Kohei grips the long spoon and stabs the lemon slice "
                "a bit too enthusiastically; a tiny splash flicks onto Aoi's black glasses. [3-5s] Kohei freezes, "
                "horrified and apologetic, lips closed. [5-8s] Aoi bursts out laughing silently, takes a paper napkin "
                "and dabs her glasses with a grin, waving off his panic."
            ),
            "mute": True,
            "audio": "Clink of spoon and ice, tiny splash, soft hum of the cha chaan teng. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-2s] Kohei tentatively takes a second sip from his crushed iced lemon tea. [2-4.5s] His small "
                "eyes widen in genuine surprise and he "
                + SPEAK
                + ", saying one short delighted line; Aoi is SILENT. [4.5-8s] Aoi smirks proudly behind her black "
                "glasses and takes a sip of her own tea; Kohei nods happily, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…あ、うまい。",
            "caption": "\"…Oh, that's actually good.\"",
            "caption_parts": [[2.0, 4.5, "\"…Oh, that's actually good.\""], [6.0, 7.95, tag(2)]],
            "audio": "Ice clinking, ceiling fan hum, his surprised happy line. No other voices.",
        },
    ],
    corner_tag="香港 · 6月",
)
S.hooks[2] = "He still doesn't know\nhow to order here."


# ---------------------------------------------------------------------------------------------------------------
# Ep 3 — Signal 3 (Covered old Hong Kong street arcade overhang in Sheung Wan during heavy rain)
# ---------------------------------------------------------------------------------------------------------------
WEAR3 = (
    "WARDROBE (identical in every shot): Aoi wears a navy sleeveless knit top under a lightweight beige linen cardigan "
    "and her thick black-rimmed rectangular glasses, hair clipped half-up. Kohei wears a pale-blue short-sleeve oxford "
    "shirt (slightly damp on the left shoulder) and dark chinos, holding ONE comically small dark-navy foldable "
    "umbrella open above both of them." + SCALE
)
ARCADE = (
    "At the wet edge of a covered old Hong Kong tong lau street arcade overhang in Sheung Wan at night during a warm "
    "summer monsoon downpour: heavy rain streaking down just beyond the concrete overhang, glistening wet pavement "
    "reflecting glowing red, emerald, and amber Traditional Chinese Hong Kong neon signs (押, 茶餐廳, 酒家) along the "
    "narrow street behind them. KOHEI stands on the LEFT and AOI stands close beside him on the RIGHT under his tiny "
    "open foldable umbrella, shoulders nearly touching. FIXED CAMERA: a locked-off, eye-level, straight-on frontal "
    "medium-full two-shot; both seen from the knees up so their slight height difference (Kohei slightly taller than "
    "Aoi, not very tall) is clearly visible. This exact angle never changes. " + NOBODY_ELSE
)
episode(
    3,
    "signal3",
    "Ep 3: Signal 3",
    [KOHEI, AOI],
    WEAR3,
    ARCADE,
    "Early July, warm monsoon downpour at night, wet neon reflections on concrete. MOOD: wry, close, quietly sweet.",
    "Kohei on the left and Aoi on the right stand close together under Kohei's comically small open dark foldable "
    "umbrella at the wet edge of a Sheung Wan tong lau arcade overhang at night; Kohei is slightly taller than Aoi "
    "(top of her head near his eyebrows, modest build), holding the umbrella handle; Aoi glances up at the tiny "
    "umbrella canopy with an amused look behind her black glasses, both mouths closed; heavy rain falling behind them "
    "with glowing Hong Kong neon signs (押, 茶餐廳) reflected on the wet street.",
    [
        {
            "prompt": (
                UNCUT
                + "Heavy rain streams just past the overhang. [0-1.5s] Aoi glances up at the tiny umbrella canopy "
                "barely covering them. [1.5-4.5s] Turning to Kohei with a dry teasing smirk, Aoi "
                + SPEAK
                + "; Kohei is SILENT, holding the umbrella steady. [4.5-8s] Kohei glances up at his own tiny umbrella "
                "as if considering it seriously, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "その傘、子ども用？",
            "caption": "THE TRAM\nEp 3 · Signal 3\n\"Is this umbrella for kids?\"",
            "caption_parts": [
                [0.3, 2.3, "THE TRAM\nEp 3 · Signal 3"],
                [1.6, 4.6, "\"Is this umbrella for kids?\""],
            ],
            "audio": "Heavy tropical rain drumming on the umbrella and street, distant city hum, her dry teasing line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1s] Kohei glances slightly down at Aoi, completely deadpan. [1-5s] Kohei "
                + SPEAK
                + ", delivering his modest matter-of-fact reply; Aoi is SILENT. [5-8s] Aoi blinks, then hides a "
                "genuine laugh behind a wry smile, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "僕、背が低いんで。普段は足りるんです。",
            "caption": "\"I'm not tall. Usually it's enough.\"",
            "caption_parts": [[1.1, 5.1, "\"I'm not tall.\nUsually it's enough.\""]],
            "audio": "Heavy rain on the umbrella, his calm deadpan line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-2s] A sudden gust of warm wind blows rain mist towards "
                "them. [2-5.5s] Because he's only slightly taller, Aoi easily reaches up and puts her hand on the "
                "umbrella handle right below his to tilt it into the wind, her shoulder bumping his. [5.5-8s] Kohei "
                "glances down at their hands together on the handle, quietly flustered, lips closed."
            ),
            "mute": True,
            "audio": "Gust of warm wind and rain pattering louder against the canopy, distant traffic hiss. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Both stay close under the small umbrella, watching the neon-lit rain. [1.5-4.5s] Looking "
                "out at the wet street with a soft smile, Aoi "
                + SPEAK
                + "; Kohei is SILENT. [4.5-8s] Kohei looks at her profile, his small eyes crinkling into a shy, "
                "happy smile, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "…まあ、ちょうどいいか。",
            "caption": "\"…Well, I guess it's just right.\"",
            "caption_parts": [[1.6, 4.6, "\"…Well, I guess it's just right.\""], [6.0, 7.95, tag(3)]],
            "audio": "Steady rain on the umbrella, her soft warm line. No other voices.",
        },
    ],
    corner_tag="香港 · 7月",
)
S.hooks[3] = "Her umbrella broke.\nHis is way too small."


# ---------------------------------------------------------------------------------------------------------------
# Ep 4 — The Pier (Star Ferry Pier wooden railing at blue hour overlooking Victoria Harbour)
# ---------------------------------------------------------------------------------------------------------------
WEAR4 = (
    "WARDROBE (identical in every shot): Aoi wears a faded striped cotton T-shirt under a relaxed charcoal summer "
    "blazer and her thick black-rimmed rectangular glasses, holding ONE plain unlabelled cold beverage can. Kohei "
    "wears a slightly rumpled white short-sleeve dress shirt with the top button undone and dark trousers, dark "
    "shoulder bag at his side." + SCALE
)
PIER = (
    "The open-air wooden deck railing of the Hong Kong Star Ferry Pier at deep blue twilight (blue hour): weathered "
    "wooden handrail on worn painted dark-green iron posts running horizontally across the middle ground. Behind "
    "them stretches calm dark Victoria Harbour shimmering with warm golden, emerald, and magenta reflections, the "
    "glowing Hong Kong skyline (with soft glowing Traditional Chinese neon like 天星小輪 across the water), and a "
    "classic green-and-white Star Ferry gliding slowly in the distance. KOHEI stands on the LEFT leaning heavily "
    "against the wooden railing, and AOI stands beside him on the RIGHT. FIXED CAMERA: a locked-off, eye-level, "
    "frontal medium two-shot facing them with the harbour behind them; both seen from the waist up, faces large and "
    "clear. This exact angle never changes. " + NOBODY_ELSE
)
episode(
    4,
    "pier",
    "Ep 4: The Pier",
    [KOHEI, AOI],
    WEAR4,
    PIER,
    "Late July, deep blue twilight over Victoria Harbour, warm humid sea breeze moving Aoi's loose hair strands. "
    "MOOD: exhausted, tender, quiet relief.",
    "Kohei on the left leans tiredly with his elbows on the weathered wooden railing of the Hong Kong Star Ferry Pier "
    "at blue hour, collar loose, looking drained, mouth closed; Aoi stands beside him on the right (slightly shorter "
    "than him) wearing her black glasses and charcoal summer blazer, holding a plain cold beverage can in one hand "
    "and looking at him with quiet concern, mouth closed; dark shimmering Victoria Harbour, a classic Star Ferry, and "
    "the glowing Hong Kong skyline behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Kohei leans heavily on the "
                "wooden railing, staring down at the water, shoulders slumped from a rough workday; warm sea breeze "
                "stirs their hair. [4-8s] Aoi watches him quietly, lips closed." + THINK
            ),
            "mute": True,
            "voiceover": vo_kohei("今日、英語も広東語も、全部ダメだった。", 1.2),
            "caption": "THE TRAM\nEp 4 · The Pier\n(Kohei) \"My English, my Cantonese — everything fell apart today.\"",
            "caption_parts": [
                [0.3, 2.3, "THE TRAM\nEp 4 · The Pier"],
                [1.4, 5.8, "(Kohei, thinking) \"My English, my Cantonese —\neverything fell apart today.\""],
            ],
            "audio": "Gentle lapping of harbour waves, warm sea breeze, distant low ferry horn. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-2s] Aoi gently taps the cold beverage can against Kohei's cheek; he blinks and looks up in "
                "surprise. [2-5s] Holding the can out to him with a gentle smile, Aoi "
                + SPEAK
                + "; Kohei is SILENT. [5-8s] Kohei takes the cold can in both hands, visibly softening, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "今日は、英語禁止ね。",
            "caption": "\"No English allowed tonight.\"",
            "caption_parts": [[2.0, 5.0, "\"No English allowed tonight.\""]],
            "audio": "Harbour water, breeze, soft metallic click of the can, her warm gentle line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-3s] Kohei lets out a long, quiet sigh of relief, "
                "holding the cold can against his cheek for a second before leaning back beside Aoi. [3-8s] Together "
                "they look out over the shimmering harbour lights as a distant Star Ferry glides past."
            ),
            "mute": True,
            "audio": "Soft harbour waves, distant gentle ferry horn echoing across Victoria Harbour, breeze. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Kohei looks down at the can in his hands, then glances gently at Aoi. [1.5-4.5s] Kohei "
                + SPEAK
                + ", speaking softly and sincerely; Aoi is SILENT. [4.5-8s] Aoi smiles warmly behind her black "
                "glasses and gives a tiny nod, lips closed; both look peacefully at the harbour lights. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…葵さん、ありがとう。",
            "caption": "\"…Thanks, Aoi.\"",
            "caption_parts": [[1.6, 4.4, "\"…Thanks, Aoi.\""], [6.0, 7.95, tag(4)]],
            "audio": "Harbour waves, warm evening breeze, his quiet grateful line. No other voices.",
        },
    ],
    corner_tag="香港 · 7月",
)
S.hooks[4] = "Eight minutes across.\nJust enough to breathe."


# ---------------------------------------------------------------------------------------------------------------
# Ep 5 — The Escalator (Central–Mid-Levels Escalator at night)
# ---------------------------------------------------------------------------------------------------------------
WEAR5 = (
    "WARDROBE (identical in every shot): Aoi wears a navy sleeveless top under an open beige linen cardigan and her "
    "thick black-rimmed rectangular glasses. Kohei wears an untucked muted sage-green linen overshirt over a plain "
    "white T-shirt and dark chinos." + SCALE
)
ESCALATOR = (
    "Riding upward on the Central–Mid-Levels Escalator in Hong Kong at night under its curved overhead canopy and "
    "warm fluorescent tube lights: stainless-steel sides and black rubber handrails frame the narrow escalator; "
    "outside the open glass side panels, a steep atmospheric SoHo street glows in the humid night with authentic "
    "readable Traditional Chinese Hong Kong neon signs (酒吧, 茶餐廳, 大押) in amber, emerald, and red drifting slowly "
    "downward/backward as the escalator ascends. KOHEI stands on the LEFT one escalator step HIGHER than AOI on the "
    "RIGHT, making him noticeably a full head taller than her at the start. FIXED CAMERA: a locked-off, eye-level, "
    "frontal medium two-shot travelling smoothly upward with them; both seen from the thighs up, faces large and "
    "clear. This exact angle never changes. " + NOBODY_ELSE
)
episode(
    5,
    "escalator",
    "Ep 5: The Escalator",
    [KOHEI, AOI],
    WEAR5,
    ESCALATOR,
    "Early August, humid Friday night in SoHo / Mid-Levels, warm tube glow and glowing neon drifting past. MOOD: "
    "playful, wry, quietly flirty.",
    "On the ascending Central–Mid-Levels Escalator at night under warm overhead tube lights: Kohei stands on the left "
    "ONE escalator step higher than Aoi on the right, resting one hand on the black rubber handrail and looking down "
    "at the top of Aoi's head with quiet amusement, mouth closed; Aoi stands one step lower on the right in her thick "
    "black glasses and beige linen cardigan, glancing up at him, mouth closed; glowing Hong Kong SoHo neon signs "
    "(酒吧, 茶餐廳, 大押) visible outside the glass side panels.",
    [
        {
            "prompt": (
                UNCUT
                + "The escalator hums steadily upward as SoHo neon drifts slowly down past the glass. [0-2s] Standing "
                "one step higher, Kohei notices he's looking down at the top of Aoi's head and his small eyes crinkle "
                "with quiet mischief. [2-5.5s] Kohei "
                + SPEAK
                + ", delivering one deadpan amused line; Aoi is SILENT. [5.5-8s] Aoi blinks up at him through her "
                "black glasses, immediately catching on, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…あ、景色がいいですね。",
            "caption": "THE TRAM\nEp 5 · The Escalator\n\"…Oh, the view's pretty nice from up here.\"",
            "caption_parts": [
                [0.3, 2.3, "THE TRAM\nEp 5 · The Escalator"],
                [2.1, 5.5, "\"…Oh, the view's pretty nice\nfrom up here.\""],
            ],
            "audio": "Steady mechanical hum of the Mid-Levels escalator, distant SoHo street ambience, his deadpan line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1s] Aoi gives Kohei a wry, unimpressed half-smile from the lower step. [1-4.5s] Aoi "
                + SPEAK
                + ", teasing him briskly; Kohei is SILENT. [4.5-8s] Kohei chuckles silently, looking sheepishly "
                "pleased with himself, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "一段上なだけで、調子に乗らないで。",
            "caption": "\"Don't let one step go to your head.\"",
            "caption_parts": [[1.1, 4.6, "\"Don't let one step\ngo to your head.\""]],
            "audio": "Escalator hum, faint night breeze, her crisp teasing line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-3.5s] With a casual shrug, Aoi "
                "steps smoothly UP onto Kohei's exact escalator step right beside him so they are shoulder-to-shoulder "
                "at their usual close height (Kohei just slightly taller again). [3.5-8s] Surprised by how close she "
                "suddenly is on the narrow step, Kohei stiffens slightly while Aoi looks straight ahead with a calm "
                "little smile." + THINK
            ),
            "mute": True,
            "voiceover": vo_aoi("…でも、これくらいの高さのほうが落ち着く。", 4.0),
            "caption": "(Aoi) \"…Still, I like this height better.\"",
            "caption_parts": [[4.0, 7.6, "(Aoi, thinking) \"…Still, I like this height better.\""]],
            "audio": "Soft footstep on metal escalator tread, steady escalator hum, SoHo ambience. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Standing shoulder-to-shoulder on the same step, Kohei glances sideways at Aoi. [1.5-5s] "
                "Kohei "
                + SPEAK
                + ", admitting it softly with a shy smile; Aoi is SILENT. [5-8s] Aoi grins, looking ahead as the "
                "glowing neon drifts past them upward into the Mid-Levels night, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…やっぱり、こっちのほうがいいです。",
            "caption": "\"…Actually, this is better.\"",
            "caption_parts": [[1.6, 5.0, "\"…Actually, this is better.\""], [6.0, 7.95, tag(5)]],
            "audio": "Escalator hum, distant city night, his quiet warm line. No other voices.",
        },
    ],
    corner_tag="香港 · 8月",
)
S.hooks[5] = "One step higher.\nSuddenly he's tall."


# ---------------------------------------------------------------------------------------------------------------
# Ep 6 — Typhoon Shelter (Causeway Bay / Aberdeen typhoon shelter seawall at twilight before a storm)
# ---------------------------------------------------------------------------------------------------------------
WEAR6 = (
    "WARDROBE (identical in every shot): Aoi wears a breathable cream linen sleeveless top and dark-green linen "
    "trousers, holding her thick black-rimmed rectangular glasses in her hands to wipe the humid mist off them in "
    "shots 1–3 (putting them back on in shot 3). Kohei wears a light-grey short-sleeve cotton camp-collar shirt and "
    "dark chinos." + SCALE
)
SHELTER = (
    "Along the low concrete seawall of a Hong Kong typhoon shelter (Causeway Bay / Aberdeen) at eerie golden-violet "
    "twilight just before a summer typhoon: calm glassy dark water behind them dotted with softly blurred moored "
    "wooden sampans and warm glowing shoreline apartment blocks with distant Hong Kong neon reflections, heavy "
    "amber-and-violet clouds overhead. KOHEI stands on the LEFT and AOI stands on the RIGHT beside the low seawall. "
    "FIXED CAMERA: a locked-off, eye-level, frontal medium two-shot; both seen from the waist up, faces large and "
    "clear. This exact angle never changes. " + NOBODY_ELSE
)
episode(
    6,
    "shelter",
    "Ep 6: Typhoon Shelter",
    [KOHEI, AOI],
    WEAR6,
    SHELTER,
    "Late August, eerie humid twilight stillness before a Signal 8 typhoon, warm amber-violet sky. MOOD: quiet, "
    "unguarded, heart-skipping.",
    "At a Hong Kong typhoon shelter seawall at golden-violet twilight: Kohei stands on the left in his grey "
    "camp-collar shirt, looking quietly toward Aoi, mouth closed; Aoi stands on the right (slightly shorter than him), "
    "having just taken off her thick black-rimmed glasses and holding them in her hands to wipe the humid mist from "
    "the lenses with the hem of her linen top, squinting softly without her glasses, mouth closed; calm dark water, "
    "moored wooden sampans, and glowing twilight skyline behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-4s] In the thick pre-storm humidity, Aoi carefully "
                "wipes the mist off her black glasses with the hem of her shirt, squinting gently at the twilight "
                "water. [4-8s] Kohei turns to look at her without her glasses for the first time and freezes quietly."
            ),
            "mute": True,
            "audio": "Eerie pre-typhoon stillness, soft slap of water against wooden sampan hulls, distant creak of ropes. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Still looking at Aoi without her glasses, Kohei blinks, caught off guard. [1.5-5s] Before "
                "he can stop himself, Kohei "
                + SPEAK
                + ", blurting it out softly and honestly; Aoi is SILENT, blinking in surprise. [5-8s] Kohei "
                "immediately realizes what he said, looks stiffly ahead, ears flushing, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…眼鏡なくても、きれいですね。",
            "caption": "THE TRAM\nEp 6 · Typhoon Shelter\n\"…You look pretty without your glasses too.\"",
            "caption_parts": [
                [0.3, 2.2, "THE TRAM\nEp 6 · Typhoon Shelter"],
                [1.6, 5.1, "\"…You look pretty\nwithout your glasses too.\""],
            ],
            "audio": "Quiet harbour water, distant wind, his quiet flustered confession. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-3.5s] Kohei stares rigidly straight ahead, mortified "
                "and fidgeting slightly. [3.5-8s] Aoi looks at him for a beat, her surprise melting into a warm, shy "
                "smile as she slips her thick black glasses back onto her face."
            ),
            "mute": True,
            "audio": "Gentle water lapping against the seawall, rising pre-storm breeze. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Pushing her black glasses neatly up her nose, Aoi turns toward Kohei with a soft teasing "
                "smile. [1.5-5s] Aoi "
                + SPEAK
                + "; Kohei is SILENT. [5-8s] Kohei quickly shakes his head no, giving a tiny embarrassed smile as "
                "his small eyes crinkle, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "…今、聞こえなかったことにする？",
            "caption": "\"…Should I pretend I didn't hear that?\"",
            "caption_parts": [[1.6, 5.0, "\"…Should I pretend\nI didn't hear that?\""], [6.0, 7.95, tag(6)]],
            "audio": "Water against sampans, warm pre-storm breeze, her soft teasing line. No other voices.",
        },
    ],
    corner_tag="香港 · 8月",
)
S.hooks[6] = "The city only slows down\nbefore a storm."


# ---------------------------------------------------------------------------------------------------------------
# Ep 7 — Black Rain (Tiny dim-lit Hong Kong street-level laundromat during a Black Rainstorm warning)
# ---------------------------------------------------------------------------------------------------------------
WEAR7 = (
    "WARDROBE (identical in every shot): Aoi wears a soft charcoal cotton overshirt over a white tee and her thick "
    "black-rimmed rectangular glasses, hair slightly damp at the edges. Kohei wears his slightly damp pale-blue "
    "oxford shirt and dark chinos, holding a dark smartphone in one hand." + SCALE
)
LAUNDROMAT = (
    "Inside a tiny, dim-lit Hong Kong street-level self-service laundromat at night during a Black Rainstorm warning: "
    "warm tungsten overhead bulb casting golden light inside, a low metal-and-wood bench running across the frame; "
    "behind them, a wide rain-lashed glass shopfront showing sheets of torrential rain pouring onto the empty street "
    "and glowing Traditional Chinese neon signs (洗衣, 押, 麵) blurred through the water; vintage washing machines "
    "softly blurred at the sides. KOHEI sits on the LEFT and AOI sits on the RIGHT on the small bench. FIXED CAMERA: "
    "a locked-off, eye-level, straight-on frontal medium two-shot; both seen from the thighs up, faces large and "
    "clear. This exact angle never changes. " + NOBODY_ELSE
)
episode(
    7,
    "blackrain",
    "Ep 7: Black Rain",
    [KOHEI, AOI],
    WEAR7,
    LAUNDROMAT,
    "Early September, Black Rainstorm night, torrential rain hammering outside, quiet warm glow inside. MOOD: "
    "hushed, heavy, deeply tender.",
    "Inside a small warm-lit Hong Kong laundromat at night during a Black Rainstorm: Kohei sits on the left of the "
    "bench looking down at his softly glowing smartphone in his hand, his face quietly falling, mouth closed; Aoi "
    "sits beside him on the right in her thick black glasses, watching his expression with gentle concern, mouth "
    "closed; sheets of torrential rain streaming down the glass shopfront behind them with glowing Hong Kong neon "
    "signs outside.",
    [
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-4s] Torrential rain hammers against the glass behind "
                "them; Kohei stares silently at the message glowing on his phone, his expression sinking. [4-8s] He "
                "switches the screen off, slips the phone slowly into his pocket, and stares ahead."
            ),
            "mute": True,
            "audio": "Heavy drumming of torrential Black Rain on glass and street, quiet hum of a laundromat light. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Watching Kohei's quiet face, Aoi tilts her head gently. [1.5-4s] Aoi "
                + SPEAK
                + ", asking softly and carefully; Kohei is SILENT. [4-8s] Kohei gives a slow, reluctant nod without "
                "looking at her, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "…東京から？",
            "caption": "THE TRAM\nEp 7 · Black Rain\n\"…From Tokyo?\"",
            "caption_parts": [
                [0.3, 2.2, "THE TRAM\nEp 7 · Black Rain"],
                [1.6, 4.1, "\"…From Tokyo?\""],
            ],
            "audio": "Heavy rain outside the glass, quiet hum inside, her gentle soft question. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-8s] Kohei rests his forearms on "
                "his knees, staring out at the pouring storm in heavy silence; Aoi watches him quietly, sensing he "
                "isn't ready to say more." + THINK
            ),
            "mute": True,
            "voiceover": vo_kohei("春に異動かもしれないなんて、まだ言えない。", 1.5),
            "caption": "(Kohei) \"I can't tell her yet… they might transfer me back in spring.\"",
            "caption_parts": [
                [1.5, 6.2, "(Kohei, thinking) \"I can't tell her yet…\nthey might transfer me back in spring.\""]
            ],
            "audio": "Steady torrential rain drumming outside, distant muffled thunder. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-3s] Aoi doesn't press him; she quietly shifts a few "
                "inches closer on the bench and leans her shoulder gently against Kohei's arm. [3-8s] Kohei blinks, "
                "then closes his eyes for a second and lets his shoulders drop in quiet gratitude as the storm pours "
                "outside."
            ),
            "mute": True,
            "caption": tag(7),
            "caption_parts": [[6.0, 7.95, tag(7)]],
            "audio": "Heavy rain drumming peacefully on the glass, warm quiet room tone. No voices.",
        },
    ],
    corner_tag="香港 · 9月",
)
S.hooks[7] = "The whole city stopped.\nSo did we."


# ---------------------------------------------------------------------------------------------------------------
# Ep 8 — The Rooftop (Old Hong Kong tong lau rooftop at night)
# ---------------------------------------------------------------------------------------------------------------
WEAR8 = (
    "WARDROBE (identical in every shot): Aoi wears a relaxed olive cotton overshirt over her cream sleeveless top "
    "and her thick black-rimmed rectangular glasses, holding a plain cold drink can. Kohei wears a soft white cotton "
    "shirt with rolled sleeves and dark trousers, holding a plain cold drink can." + SCALE
)
ROOFTOP = (
    "On the weathered concrete rooftop of an old Hong Kong walk-up apartment building (tong lau) at night: a low "
    "weathered parapet wall runs behind them; beyond it, dense warm-lit Hong Kong apartment windows, glowing rooftop "
    "Traditional Chinese neon signs (大廈, 酒家) in the distance, and warm humid night sky. KOHEI on the LEFT and AOI "
    "on the RIGHT sit side by side on two low red-and-blue plastic stools facing the camera, holding plain cold cans. "
    "FIXED CAMERA: a locked-off, eye-level, straight-on frontal medium two-shot; both seen from the knees up, faces "
    "large and clear. This exact angle never changes. " + NOBODY_ELSE
)
episode(
    8,
    "rooftop",
    "Ep 8: The Rooftop",
    [KOHEI, AOI],
    WEAR8,
    ROOFTOP,
    "Late September, warm breezy Hong Kong night, city lights glowing softly below. MOOD: bittersweet, honest, "
    "quietly aching.",
    "On an old Hong Kong tong lau rooftop at night: Kohei on the left and Aoi on the right sit side by side on low "
    "plastic stools in front of the weathered concrete parapet, each holding a plain cold drink can; Kohei looks down "
    "at his can with a quiet serious expression, mouth closed; Aoi wears her thick black glasses and olive overshirt, "
    "looking out into the warm night, mouth closed; glowing Hong Kong apartment blocks and distant neon behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Kohei turns the cold can slowly in his hands, gathering courage. [1.5-5.5s] Looking "
                "down, Kohei "
                + SPEAK
                + ", telling her quietly; Aoi is SILENT, going very still. [5.5-8s] The night breeze lifts Aoi's "
                "hair; she doesn't look at him yet, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "来年の春、東京に戻されるかもしれない。",
            "caption": "THE TRAM\nEp 8 · The Rooftop\n\"Next spring… they might send me back to Tokyo.\"",
            "caption_parts": [
                [0.3, 2.2, "THE TRAM\nEp 8 · The Rooftop"],
                [1.6, 5.6, "\"Next spring… they might\nsend me back to Tokyo.\""],
            ],
            "audio": "Warm rooftop night breeze, distant muted Hong Kong city hum, his quiet hesitant line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Aoi pushes her black glasses up slightly to steady herself, putting on a brave casual "
                "smile. [1.5-5.5s] Aoi "
                + SPEAK
                + ", keeping her voice light and slightly brittle; Kohei is SILENT, watching her carefully. [5.5-8s] "
                "Her smile fades a fraction as she looks away, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "そっか。…まあ、香港、疲れるもんね。",
            "caption": "\"I see. …Well, Hong Kong is exhausting, isn't it.\"",
            "caption_parts": [[1.6, 5.5, "\"I see.\n…Well, Hong Kong is exhausting, isn't it.\""]],
            "audio": "Warm night breeze, distant city hum, her light slightly brittle line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-8s] Both sit quietly looking out "
                "over the glowing night skyline; Aoi's fingers tighten slightly around her can, eyes glistening faintly "
                "behind her black glasses." + THINK
            ),
            "mute": True,
            "voiceover": vo_aoi("嘘。…まだ行かないで。", 2.0),
            "caption": "(Aoi) \"Liar. …Don't go yet.\"",
            "caption_parts": [[2.0, 5.8, "(Aoi, thinking) \"Liar. …Don't go yet.\""]],
            "audio": "Warm rooftop breeze, distant hum of Hong Kong at night. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Kohei turns steadily toward Aoi's profile. [1.5-4.5s] Kohei "
                + SPEAK
                + ", speaking softly and firmly; Aoi is SILENT. [4.5-8s] Aoi's breath catches; she turns to look "
                "right back at him, startled and moved, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…僕は、まだいたいです。",
            "caption": "\"…I still want to stay.\"",
            "caption_parts": [[1.6, 4.6, "\"…I still want to stay.\""], [6.0, 7.95, tag(8)]],
            "audio": "Quiet rooftop breeze, distant city night, his steady quiet line. No other voices.",
        },
    ],
    corner_tag="香港 · 9月",
)
S.hooks[8] = "Two years.\nThat's all they gave him."


# ---------------------------------------------------------------------------------------------------------------
# Ep 9 — After the Rain (Quiet back-alley dai pai dong table after an October rain)
# ---------------------------------------------------------------------------------------------------------------
WEAR9 = (
    "WARDROBE (identical in every shot): Aoi wears a warm oatmeal light cardigan over a white top and her thick "
    "black-rimmed rectangular glasses. Kohei wears his sage-green linen overshirt over a white T-shirt and dark "
    "chinos." + SCALE
)
ALLEY = (
    "At a quiet back-alley Hong Kong dai pai dong (open-air street stall) folding table after a light October rain at "
    "night: wet flagstones glistening with warm amber and emerald reflections of overhead Traditional Chinese Hong "
    "Kong neon signs (大排檔, 海鮮, 酒家) glowing down the narrow alley behind them; on the round folding table in the "
    "foreground sits a steaming ceramic claypot, two plain white bowls, and chopsticks. KOHEI sits on the LEFT and "
    "AOI sits on the RIGHT on plastic stools beside the steaming table. FIXED CAMERA: a locked-off, eye-level, "
    "frontal medium two-shot across the edge of the table; both seen from the waist up, faces large and clear. This "
    "exact angle never changes. " + NOBODY_ELSE
)
episode(
    9,
    "alley",
    "Ep 9: After the Rain",
    [KOHEI, AOI],
    WEAR9,
    ALLEY,
    "Mid October, cool crisp night after a brief rain, warm steam rising from the claypot, glowing alley neon. "
    "MOOD: warm, laughing, heartfelt turning point.",
    "At a quiet rain-slicked Hong Kong back-alley dai pai dong table at night: Kohei sits on the left and Aoi sits on "
    "the right with a gently steaming ceramic claypot and two plain bowls on the table between them; Kohei looks "
    "sheepish and amused, mouth closed; Aoi wears her thick black glasses and oatmeal cardigan, smiling warmly as "
    "wisps of steam rise near the table, mouth closed; wet alley flagstones and glowing Traditional Chinese neon signs "
    "(大排檔, 海鮮, 酒家) behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "Warm steam drifts up from the claypot. [0-1.5s] Kohei glances off-camera toward the stall, then "
                "winces in comic defeat. [1.5-5s] Turning back to Aoi with a sheepish grin, Kohei "
                + SPEAK
                + "; Aoi is SILENT, trying not to laugh. [5-8s] Kohei scratches the back of his neck, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…あ、また広東語、通じなかった。",
            "caption": "THE TRAM\nEp 9 · After the Rain\n\"…Ah, my Cantonese failed again.\"",
            "caption_parts": [
                [0.3, 2.2, "THE TRAM\nEp 9 · After the Rain"],
                [1.6, 5.0, "\"…Ah, my Cantonese failed again.\""],
            ],
            "audio": "Distant wok sizzle, dripping rain from eaves, quiet night alley, his sheepish line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-4s] Aoi laughs genuinely and scoops a steaming portion "
                "from the claypot into Kohei's bowl. [4-8s] A wisp of warm steam rises and lightly fogs her black "
                "glasses; she blinks and laughs silently while Kohei smiles fondly at her."
            ),
            "mute": True,
            "audio": "Soft clink of ceramic spoon and bowl, gentle hiss of steam, quiet night alley. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Waiting for her laugh to settle, Kohei sets his chopsticks down and looks straight at "
                "Aoi with quiet sincerity. [1.5-5s] Kohei "
                + SPEAK
                + ", clear and steady; Aoi is SILENT, freezing in surprise. [5-8s] Aoi stares at him through her "
                "faintly misty glasses, her eyes lighting up, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "香港、延長願い出しました。",
            "caption": "\"I asked to extend my stay in Hong Kong.\"",
            "caption_parts": [[1.6, 5.1, "\"I asked to extend my stay\nin Hong Kong.\""]],
            "audio": "Quiet alley night, faint distant wok clatter, his clear heartfelt line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Aoi blinks, completely unguarded, a huge warm smile breaking across her face. [1.5-4s] "
                "Aoi "
                + SPEAK
                + ", soft and deeply fond; Kohei is SILENT. [4-8s] Kohei's small eyes crinkle into his biggest, "
                "happiest closed-mouth smile of the season as steam curls softly between them. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "…ばかだね。",
            "caption": "\"…You're an idiot.\"",
            "caption_parts": [[1.6, 4.1, "\"…You're an idiot.\""], [6.0, 7.95, tag(9)]],
            "audio": "Warm alley night, faint rain drip, her affectionate soft line. No other voices.",
        },
    ],
    corner_tag="香港 · 10月",
)
S.hooks[9] = "He practiced one phrase\nall week."


# ---------------------------------------------------------------------------------------------------------------
# Ep 10 — Last Ding Ding (Returns to Ep 1's exact upper-deck wooden tram at night, crisp October breeze)
# ---------------------------------------------------------------------------------------------------------------
WEAR10 = (
    "WARDROBE (identical in every shot): Aoi wears her cream linen top with her olive cotton overshirt worn open and "
    "her thick black-rimmed rectangular glasses, canvas tote on her lap. Kohei wears his pale-blue oxford shirt with "
    "rolled sleeves, dark chinos, and his worn dark leather shoulder bag resting on his lap." + SCALE
)
TRAM10 = TRAM.replace(
    "rain-streaked tram windows",
    "tram windows cracked open to the crisp October night air (no rain, dry clear glass)",
).replace(
    "with a small gap between them",
    "sitting comfortably close together on the same wooden bench",
)
episode(
    10,
    "lasttram",
    "Ep 10: Last Ding Ding",
    [KOHEI, AOI],
    WEAR10,
    TRAM10,
    "Late October in Hong Kong, crisp autumn night breeze blowing gently through the open tram window, warm amber "
    "tram bulbs and glowing Hong Kong neon outside. MOOD: full-circle warmth, peaceful, home.",
    "Matching Episode 1's exact upper-deck wooden Hong Kong tram and camera framing, except now the night is dry "
    "and crisp with the wooden tram window cracked open to the autumn breeze: Kohei on the left and Aoi on the right "
    "sit comfortably close together on the wooden bench, both relaxed and softly smiling, mouths closed; warm vintage "
    "tram bulbs above and glowing Hong Kong Traditional Chinese neon signs (押, 茶餐廳, 酒家) drifting past outside.",
    [
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-4s] Side by side on the wooden tram bench, the crisp "
                "October breeze through the open window gently lifts Aoi's loose hair strands; neither of them is "
                "shivering or sighing. [4-8s] Both glance out at the glowing neon street with calm, happy expressions."
            ),
            "mute": True,
            "audio": "Gentle rhythmic clatter of the wooden Hong Kong tram, soft autumn breeze through the open window. No voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1.5s] Aoi turns her head toward Kohei with a warm, affectionate teasing smile behind her black "
                "glasses. [1.5-5s] Aoi "
                + SPEAK
                + "; Kohei is SILENT, smiling gently. [5-8s] Kohei looks thoughtfully at her, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Aoi", "Kohei"),
            "line": "もう、日本に帰りたくない？",
            "caption": "THE TRAM\nEp 10 · Last Ding Ding\n\"Not homesick for Japan anymore?\"",
            "caption_parts": [
                [0.3, 2.3, "THE TRAM\nEp 10 · Last Ding Ding"],
                [1.6, 5.1, "\"Not homesick for Japan anymore?\""],
            ],
            "audio": "Wooden tram clatter, crisp night breeze, her warm teasing question. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "[0-1s] Kohei's small eyes crinkle warmly as he looks at Aoi. [1-4.5s] Kohei "
                + SPEAK
                + ", calm, quiet, and completely sure; Aoi is SILENT. [4.5-8s] Aoi smiles softly, her eyes shining "
                "behind her black glasses, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Kohei", "Aoi"),
            "line": "…今は、ここがいいです。",
            "caption": "\"…Right now, I like it here.\"",
            "caption_parts": [[1.1, 4.6, "\"…Right now, I like it here.\""]],
            "audio": "Gentle tram rattle, autumn breeze, his calm warm answer. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS: both mouths stay closed. [0-3s] A clear metallic tram bell rings softly (ding-ding) "
                "as warm amber and emerald Hong Kong neon glides past the open window. [3-8s] Aoi gently leans her "
                "head onto Kohei's shoulder — fitting effortlessly since he is just slightly taller than her — and "
                "both smile peacefully into the Hong Kong night."
            ),
            "mute": True,
            "caption": tag(10),
            "caption_parts": [[5.8, 7.95, tag(10)]],
            "audio": "Clear classic metallic 'ding-ding' tram bell, gentle wooden tram clatter, warm autumn night breeze. No voices.",
        },
    ],
    corner_tag="香港 · 10月",
)
S.hooks[10] = "Same tram.\nDifferent city now."

if __name__ == "__main__":
    S.main()
