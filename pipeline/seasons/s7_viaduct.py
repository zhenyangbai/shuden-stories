"""Season 7 — 高架駅 The Viaduct (Singapore). Writes episodes/lasttrain_s7eNN_*.json.

Cast: Daichi = portraits/final/daichi_front.png, Yuna = portraits/final/yuna_front.png.
Opening Scene (Ep 1): refs_s7e01/opening.png (Elevated Singapore MRT viaduct platform at midnight).

    python3 seasons/s7_viaduct.py --dry-run
    python3 seasons/s7_viaduct.py --only 1
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, LOOK, LIPS_SILENT, NOBODY_ELSE  # noqa: E402

MUSIC = (
    "Nocturnal Japanese romance drama instrumental set in humid midnight Singapore: warm Fender Rhodes electric piano, "
    "intimate fingerpicked electric and nylon guitar, subtle muted bass pulse, soft brushed percussion, warm analog tape "
    "saturation, around 74 BPM, magnetic unspoken tension and late-night longing, no vocals. Fill the whole 32+ seconds. {extra}"
)

S = Season(
    code="s7",
    title="The Viaduct",
    tag_label="高架駅 THE VIADUCT",
    music=MUSIC,
    music_volume=0.28,
    film="tense, magnetic, nostalgic Japanese live-action situationship drama set in Singapore",
    look=LOOK,
)
tag, episode = S.tag, S.episode

# ---------------------------------------------------------------------------------------------------------------
# Cast (portraits/final/{daichi,yuna}_front.png — preserved verbatim)
# ---------------------------------------------------------------------------------------------------------------
DAICHI = (
    "DAICHI (matches the studio portrait of the man in white Oxford shirt and silver glasses): a 29-year-old Japanese "
    "marine-logistics transfer from Osaka living in Singapore; lean, slightly tired build, short neat dark-brown hair "
    "slightly damp at the temples from tropical humidity, gentle observant eyes behind thin silver-rimmed rectangular "
    "glasses, subtle fatigue lines, warm understated smile. Voice: gentle late-20s Japanese man, low warm baritone "
    "whose polite corporate Tokyo Japanese slips into raw Osaka Kansai dialect when his guard drops."
)
YUNA = (
    "YUNA (matches the studio portrait of the woman in olive sleeveless top and cream trousers): a 28-year-old Japanese "
    "pastry sous-chef working in Tiong Bahru, Singapore; delicate poised frame, dark espresso-brown shoulder-length hair "
    "loosely swept up with a warm amber tortoiseshell claw clip and stray humid wisps framing her cheeks, expressive "
    "dark eyes, calm wry warmth hiding old heartbreak. Voice: clear, warm, composed late-20s Tokyo woman's alto, "
    "effortlessly cool when teasing, fragile when cornered."
)
SCALE = (
    " SIZE AND SCALE: Daichi is lean and slightly taller than Yuna — side by side at the same distance from the camera, "
    "the top of Yuna's head reaches roughly Daichi's eyebrows/temple (about 8–10 cm shorter than him). Never make "
    "Daichi tower over Yuna, and never make Yuna taller than Daichi."
)
PORTRAITS = ["portraits/final/daichi_front.png", "portraits/final/yuna_front.png"]

UNCUT = "ONE CONTINUOUS UNCUT TAKE, the frame never moves, exactly as in the start frame: NO cuts, NO zoom. "
SPEAK = (
    "SPEAKS OUT LOUD on camera (not a voiceover, not a thought): the mouth clearly OPENS and the lips visibly form "
    "each syllable in sync"
)
THINK = (
    " During the inner thought nobody speaks: both mouths stay CLOSED and still (the thought is heard only as a "
    "voice-over added later)."
)


def talk(who, other):
    return {
        "speaker": (
            f"{who} only (speaking aloud with clearly visible lip movement; saying EXACTLY these words and "
            f"nothing else — no word before or after them). {other} never speaks in this shot."
        )
    }


def vo_daichi(text, at=1.8):
    return {
        "text": text,
        "at": at,
        "voice": "Puck",
        "style": "[softly, a young man's private inner thought, low and unguarded, almost a whisper]",
        "gain": 1.65,
    }


def vo_yuna(text, at=1.8):
    return {
        "text": text,
        "at": at,
        "voice": "Aoede",
        "style": "[softly, a young woman's private inner thought, warm and conflicted, almost a whisper]",
        "gain": 1.65,
    }


# ---------------------------------------------------------------------------------------------------------------
# Ep 1 — Fogged Lenses (Preserves exact opening scene: refs_s7e01/opening.png)
# ---------------------------------------------------------------------------------------------------------------
WEAR1 = (
    "WARDROBE (identical in every shot): Daichi wears a crisp white cotton Oxford button-down shirt with top button "
    "undone and sleeves neatly rolled to mid-forearm, dark charcoal tailored trousers, dark brown belt, silver "
    "wristwatch, thin silver-rimmed glasses, and a dark navy nylon commuter tote bag. Yuna wears a relaxed olive-green "
    "sleeveless washed-linen top, high-waisted cream wide-leg cotton trousers, amber tortoiseshell claw hair clip, "
    "small gold hoop earrings, thin brown leather-strap watch, and an off-white canvas shoulder tote bag." + SCALE
)
VIADUCT_PLATFORM = (
    "Open-air elevated MRT viaduct platform in Singapore at 11:58 PM humid tropical night: sleek brushed-steel "
    "platform screen doors on the left, clean wet-sheen concrete floor reflecting warm overhead strip lights, high "
    "curved canopy above, and dark silhouettes of lush tropical rain trees beside the viaduct against a misty indigo "
    "night sky. YUNA stands on the LEFT and DAICHI stands on the RIGHT facing each other near the platform edge. "
    "FIXED CAMERA: a locked-off, eye-level medium-full two-shot down the platform; faces large and clear. "
    + NOBODY_ELSE
)

episode(
    1,
    "fogged_lenses",
    "Ep 1: Fogged Lenses",
    [DAICHI, YUNA],
    WEAR1,
    VIADUCT_PLATFORM,
    "Late November in Singapore, 18-degree last train air colliding with 30-degree midnight humidity. MOOD: instant "
    "magnetic spark, wry observation, dangerous attraction.",
    "On the empty elevated Singapore MRT platform at night: Yuna stands on the left in her olive sleeveless linen top "
    "and cream trousers, holding out a clean white folded tissue; Daichi stands on the right in his white Oxford shirt, "
    "touching his fogged silver-rimmed glasses with his right hand, mouths closed.",
    [
        {
            "prompt": (
                UNCUT
                + "Yuna on the LEFT holding out a white folded tissue, Daichi on the RIGHT touching the bridge of his "
                "white-fogged silver glasses. [0-1.0s] Daichi squints helplessly through his fogged lenses in the thick "
                "humid night air. [1.0-4.8s] Daichi "
                + SPEAK
                + " with a wry half-laugh; Yuna watches him on the left with a knowing, amused half-smile, silent. "
                "[4.8-8s] Yuna holds the folded white tissue steady an inch closer to his hand, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "…うわ、真っ白や。一歩も動けへん。",
            "caption": "THE VIADUCT\nEp 1 · Fogged Lenses\n\"…Whoa, completely white. I can't take a single step.\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 1 · Fogged Lenses"],
                [1.1, 4.8, "\"…Whoa, completely white.\nI can't take a single step.\""],
            ],
            "audio": "Present, clearly audible humid tropical night crickets, faint MRT platform hum, his startled wry Japanese line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "Yuna on the LEFT, Daichi on the RIGHT. [0-1.0s] Yuna tilts her head slightly, eyes bright and "
                "observant under the warm platform lights. [1.0-5.0s] Yuna "
                + SPEAK
                + ", calm, teasing, and unexpectedly bold; Daichi freezes in surprise at hearing Japanese—and realizing "
                "she has noticed him before—silent. [5.0-8s] Daichi slowly takes the white tissue from her fingers, "
                "their fingertips brushing briefly, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "今月ずっと同じ車両ですよね。…ほら、拭いて。",
            "caption": "\"We've been in the same car all month, right? …Here, wipe them.\"",
            "caption_parts": [[1.0, 5.0, "\"We've been in the same car all month, right?\n…Here, wipe them.\""]],
            "audio": "Present, clearly audible tropical night breeze in the rain trees, her warm teasing Japanese line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Daichi slips his silver glasses "
                "off, wipes the condensation away with her tissue, and slides them back on. [4-8s] Seeing Yuna clearly "
                "up close for the first time, his breath catches for half a beat while Yuna holds his gaze without "
                "looking away." + THINK
            ),
            "mute": True,
            "voiceover": vo_daichi("…視界が戻った瞬間、ちょっと後悔した。目が離せへん。", 1.8),
            "caption": "(Daichi, thinking) \"…The second my lenses cleared, I almost regretted it. I couldn't look away.\"",
            "caption_parts": [
                [1.8, 6.4, "(Daichi, thinking) \"…The second my lenses cleared,\nI almost regretted it.\""]
            ],
            "audio": "Present, clearly audible soft rustle of tissue, humid night cicadas and distant rail hum. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "Yuna on the LEFT, Daichi on the RIGHT wearing clear glasses now. [0-1.0s] Daichi folds the tissue "
                "slowly, looking straight back at Yuna with disarming honesty. [1.0-4.8s] Daichi "
                + SPEAK
                + ", low and half-smiling; Yuna is SILENT. [4.8-8s] Yuna's calm composure cracks into an intrigued, "
                "dangerous half-smile under the canopy lights, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "…見えへんままの方が、安全やった気がします。",
            "caption": "\"…Staying blind might've been safer for me.\"",
            "caption_parts": [
                [1.1, 4.8, "\"…Staying blind might've been\nsafer for me.\""],
                [6.0, 7.95, tag(1)],
            ],
            "audio": "Present, clearly audible warm night breeze, distant night birds, his low magnetic line. No other voices.",
        },
    ],
    corner_tag="シンガポール · 11月",
    synopsis="Stepping off the freezing 18-degree last train into 30-degree Singapore midnight air, Daichi's glasses fog blind—and Yuna steps in, admitting she's noticed him in the same car all month.",
    portraits=PORTRAITS,
    first_frame_gcs_uri="gs://shuden-stories-media/refs/refs_s7e01/opening.png",
)
S.hooks[1] = "18°C train into 30°C night.\nShe'd watched him all month."


# ---------------------------------------------------------------------------------------------------------------
# Ep 2 — Already Choped (Tiong Bahru open-air corner kopitiam marble table with a tissue packet at 12:20 AM)
# ---------------------------------------------------------------------------------------------------------------
WEAR2 = (
    "WARDROBE (identical in every shot): Daichi wears his white Oxford shirt with sleeves rolled to the elbows, top "
    "two buttons undone in the heat, and his thin silver-rimmed glasses. Yuna wears her olive sleeveless washed-linen "
    "top, cream trousers, gold hoop earrings, and amber claw clip." + SCALE
)
KOPITIAM = (
    "At a quiet open-air corner kopitiam round white-marble table under a colonial shophouse walkway in Tiong Bahru at "
    "12:20 AM: warm tungsten ceiling bulbs, dark bentwood chairs, ONE small white pocket tissue packet resting dead-center "
    "on the marble tabletop beside two tall glasses of iced kopi with condensation; beyond the archway, rain-slicked "
    "tropical street trees shimmer in warm amber streetlight bokeh with zero readable signs. DAICHI sits on the LEFT "
    "and YUNA sits on the RIGHT across the small marble table. FIXED CAMERA: locked-off eye-level frontal medium "
    "two-shot; both seen from the waist up, faces large and clear. " + NOBODY_ELSE
)

episode(
    2,
    "chope",
    "Ep 2: Already Choped",
    [DAICHI, YUNA],
    WEAR2,
    KOPITIAM,
    "Late November, 12:20 AM humid breeze under a quiet Tiong Bahru kopitiam ceiling fan. MOOD: witty Singapore "
    "'chope' clash turning straight into flirty 'no-strings' situationship armor.",
    "At a small round marble kopitiam table in Tiong Bahru past midnight: Daichi sits on the left in his rolled-sleeve "
    "white Oxford shirt and silver glasses, looking slightly caught-out beside his iced kopi, mouth closed; Yuna sits "
    "across on the right in her olive sleeveless linen top and amber hair clip, pointing one finger lightly at a white "
    "pocket tissue packet on the marble table between them with a wry, amused half-smile, mouth closed; warm tropical "
    "night bokeh behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT across the marble table with a white pocket tissue packet "
                "between them. [0-1.0s] Yuna taps one finger lightly beside the tissue packet on the table, catching "
                "Daichi sitting at her table. [1.0-5.0s] Yuna "
                + SPEAK
                + ", dry, teasing, and matter-of-fact; Daichi is SILENT, blinking down at the tissue packet as he "
                "recognizes the woman from the MRT platform. [5.0-8s] Daichi starts to half-rise apologetically, then "
                "pauses as Yuna doesn't tell him to leave, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "それ、忘れ物じゃなくて『チョープ』。…私の席なんですけど。",
            "caption": "THE VIADUCT\nEp 2 · Already Choped\n\"That's not lost—it's 'chope.' …You're in my claimed seat.\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 2 · Already Choped"],
                [1.1, 5.0, "\"That's not lost—it's 'chope.'\n…You're sitting in my claimed seat.\""],
            ],
            "audio": "Present, clearly audible clink of ice in glass, slow ceiling fan hum, night crickets, her dry teasing line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Recovering quickly, a slow wry smile tugs at "
                "Daichi's mouth behind his silver glasses as he settles back into the chair. [1.0-5.1s] Glancing from "
                "the tissue packet straight up to Yuna's eyes, Daichi "
                + SPEAK
                + " in a smooth Osaka cadence; Yuna is SILENT, caught pleasantly off guard by his boldness. [5.1-8s] "
                "Yuna hides a genuine smirk behind her iced kopi glass, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "ティッシュ一つで場所取れるんや。…ほな今夜、向かいの席は僕がチョープで。",
            "caption": "\"One tissue claims a spot here? …Then tonight, I'm choping the seat across from you.\"",
            "caption_parts": [
                [1.1, 5.1, "\"One tissue claims a spot here? …Then tonight,\nI'm choping the seat across from you.\""]
            ],
            "audio": "Present, clearly audible warm night ambience, ceiling fan whirr, his smooth playful Osaka line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Yuna slides the white tissue "
                "packet back toward her side of the marble table, her fingertips brushing Daichi's knuckles for a "
                "lingering beat. [4-8s] Both hold eye contact across the small table—way too electric for strangers."
                + THINK
            ),
            "mute": True,
            "voiceover": vo_yuna("…席は取れても、駐在の人はどうせ帰る。…最初から線を引かなきゃ。", 1.8),
            "caption": "(Yuna, thinking) \"…A tissue can claim a table, never an expat who's going to leave. Draw the line now.\"",
            "caption_parts": [
                [1.8, 6.4, "(Yuna, thinking) \"…You can claim a table here—\nnever an expat who'll eventually leave.\""]
            ],
            "audio": "Present, clearly audible soft rustle of tissue packet on marble, humid Singapore night crickets. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Resting her chin lightly on one palm, Yuna looks at "
                "Daichi with cool, dangerous charm—setting the rule that defines their whole situationship. [1.0-5.1s] "
                "Yuna "
                + SPEAK
                + "; Daichi is SILENT. [5.1-8s] Daichi's eyes crinkle behind his silver glasses in a quiet, intrigued "
                "smile—accepting her dangerous terms—both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "席はいいけど、私まではチョープ禁止ね。…駐在の人とは付き合わないから。",
            "caption": "\"Keep the seat—just don't try choping me. …I don't date expats.\"",
            "caption_parts": [
                [1.1, 5.1, "\"Keep the seat—just don't try choping me.\n…I don't date expats.\""],
                [6.0, 7.95, tag(2)],
            ],
            "audio": "Present, clearly audible soft tropical breeze, quiet night street hush, her low challenging line. No other voices.",
        },
    ],
    corner_tag="シンガポール · 11月",
    synopsis="Daichi accidentally sits at a Tiong Bahru kopitiam table Yuna 'choped' with a tissue packet—and when he tries to claim the seat across from her, she warns him: keep the seat, just don't try choping me.",
    portraits=PORTRAITS,
)
S.hooks[2] = "He sat at an 'empty' table.\n\"Keep the seat—don't chope me.\""


# ---------------------------------------------------------------------------------------------------------------
# Ep 3 — Five More Minutes (Peranakan shophouse five-foot way doorway in a 1 AM Sumatra squall)
# ---------------------------------------------------------------------------------------------------------------
WEAR3 = (
    "WARDROBE (identical in every shot): Daichi wears a slightly rain-dampened pale-blue Oxford shirt with rolled "
    "sleeves, dark trousers, and his thin silver-rimmed glasses, holding one closed wet black umbrella at his side. "
    "Yuna wears a fitted black sleeveless knit top, cream wide-leg trousers, and her amber claw clip, holding a small "
    "brass apartment key ring in her hand." + SCALE
)
SHOPHOUSE_DOOR = (
    "Under the sheltered Peranakan tiled five-foot way archway right outside Yuna's wooden shophouse stair door at "
    "1:10 AM during a ferocious tropical Sumatra squall: warm amber wall lantern glowing overhead, patterned heritage "
    "floor tiles glistening with rain mist; just beyond the white plaster column behind them, torrential silver sheets "
    "of rain hammer the empty wet street. DAICHI stands on the LEFT and YUNA stands very close on the RIGHT by her door. "
    "FIXED CAMERA: locked-off eye-level frontal medium two-shot; both seen from the waist up, faces large and clear. "
    + NOBODY_ELSE
)

episode(
    3,
    "five_minutes",
    "Ep 3: Five More Minutes",
    [DAICHI, YUNA],
    WEAR3,
    SHOPHOUSE_DOOR,
    "Early December, 1:10 AM torrential Sumatra squall trapping them at Yuna's shophouse door. MOOD: breathless "
    "proximity, temptation at the doorstep, razor-thin restraint.",
    "Under a warm amber-lit Singapore shophouse archway during a 1 AM downpour: Daichi stands on the left in his "
    "slightly damp pale-blue rolled-sleeve shirt and silver glasses, looking intently down at Yuna, mouth closed; Yuna "
    "stands very close on the right in her black sleeveless knit top holding a small brass key near her door, looking "
    "up at him with parted composure, mouth closed; sheets of tropical rain pouring behind the column.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT holding her brass key ring. [0-1.0s] Torrential rain roars "
                "just past the archway; Yuna glances from the flooded street up to Daichi's damp shoulder. [1.0-5.0s] "
                "Before she can stop herself, Yuna "
                + SPEAK
                + ", quiet and impulsive; Daichi is SILENT. [5.0-8s] Realizing what she just invited, Yuna's fingers "
                "tighten around her keys, breath catching, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…雨、やむまで上、来ます？タオルくらいあるし。",
            "caption": "THE VIADUCT\nEp 3 · Five More Minutes\n\"…Want to come upstairs till the rain stops?\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 3 · Five More Minutes"],
                [1.1, 5.0, "\"…Want to come upstairs\ntill the rain stops?\""],
            ],
            "audio": "Present, clearly audible heavy tropical downpour hammering outside the walkway, faint jingle of keys, her quiet impulsive line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Daichi steps half a pace closer to shield her from "
                "a gust of rain spray, stopping inches away without touching her. [1.0-5.1s] Looking straight down into "
                "her eyes, Daichi "
                + SPEAK
                + " in a low Osaka inflection; Yuna is SILENT. [5.1-8s] Yuna's pulse visibly jumps at his honesty, "
                "staring up at him in the amber lantern light, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "…今夜上がったら、ただの飲み友達では帰れへんですよ。",
            "caption": "\"…If I come upstairs tonight, we're not leaving it at 'drink partners.'\"",
            "caption_parts": [[1.1, 5.1, "\"…If I come upstairs tonight,\nwe're not staying 'just drink partners.'\""]],
            "audio": "Present, clearly audible roar of rain on tropical street, distant low thunder, his low steady Osaka line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Neither steps back; Daichi gently "
                "reaches up and brushes a single rain droplet from the edge of Yuna's jaw with the back of his knuckle, "
                "lingering one heartbeat too long. [4-8s] Yuna leans a fraction into the warmth before catching herself."
                + THINK
            ),
            "mute": True,
            "voiceover": vo_daichi("…ほんまは、断ってほしくなかったくせに。", 1.8),
            "caption": "(Daichi, thinking) \"…Truth is, part of me hoped she wouldn't let me leave.\"",
            "caption_parts": [
                [1.8, 6.2, "(Daichi, thinking) \"…Part of me hoped\nshe wouldn't let me leave.\""]
            ],
            "audio": "Present, clearly audible drumming monsoon rain, quiet electric stillness under the arch. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Yuna lowers the key from the lock, refusing to go "
                "inside yet. [1.0-4.8s] Looking up at him with raw, quiet honesty, Yuna "
                + SPEAK
                + "; Daichi is SILENT. [4.8-8s] Daichi exhales a small helpless smile and leans his shoulder beside "
                "hers against the wall as the storm pours on, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…じゃあ、ここで五分だけ。まだ帰らないで。",
            "caption": "\"…Then five more minutes right here. Don't go yet.\"",
            "caption_parts": [
                [1.1, 4.8, "\"…Then five more minutes right here.\nDon't go yet.\""],
                [6.0, 7.95, tag(3)],
            ],
            "audio": "Present, clearly audible steady tropical downpour, warm night hush, her soft breathless line. No other voices.",
        },
    ],
    corner_tag="シンガポール · 12月",
    synopsis="Caught outside Yuna's shophouse door in a 1 AM Sumatra squall, she impulsively invites him upstairs—and Daichi warns her what crossing that threshold will break.",
    portraits=PORTRAITS,
)
S.hooks[3] = "1 AM outside her door.\n\"Come up till the rain stops.\""


# ---------------------------------------------------------------------------------------------------------------
# Ep 4 — Nothing Changed (Exterior spiral shophouse stairwell landing at 6:45 AM humid blue-gold dawn)
# ---------------------------------------------------------------------------------------------------------------
WEAR4 = (
    "WARDROBE (identical in every shot): Daichi wears last night's slightly rumpled white Oxford shirt with the collar "
    "unbuttoned, no tie, hair slightly tousled, wearing his thin silver-rimmed glasses. Yuna wears an oversized soft "
    "heather-grey lounge T-shirt tucked into relaxed cream linen trousers, hair loosely clipped up with sleepy morning "
    "wisps, holding two warm takeaway paper cups of kopi." + SCALE
)
MORNING_LANDING = (
    "On the quiet open-air second-floor concrete balcony landing of a Tiong Bahru heritage shophouse at 6:45 AM humid "
    "blue-gold dawn: pale morning sky filtering through lush green rain-tree leaves behind the white balustrade, soft "
    "golden sunrise rim-light mixing with cool morning shadow. DAICHI stands on the LEFT and YUNA stands on the RIGHT "
    "holding two takeaway coffee cups. FIXED CAMERA: locked-off eye-level frontal medium two-shot; both seen from the "
    "waist up, faces large and clear. " + NOBODY_ELSE
)

episode(
    4,
    "nothing_changed",
    "Ep 4: Nothing Changed",
    [DAICHI, YUNA],
    WEAR4,
    MORNING_LANDING,
    "Early December, 6:45 AM humid Singapore dawn after crossing the line the night before. MOOD: tender morning-after "
    "fragility colliding with panicked self-protection.",
    "On a quiet Tiong Bahru shophouse exterior balcony landing at soft blue-gold dawn: Daichi stands on the left in "
    "last night's rumpled white Oxford shirt and silver glasses, looking tenderly and seriously at Yuna, mouth closed; "
    "Yuna stands on the right in a soft oversized grey T-shirt and loose clip updo, handing him a takeaway coffee cup "
    "while avoiding his eyes defensively, mouth closed; lush tropical morning trees behind the railing.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT holding two warm takeaway coffee cups. [0-1.0s] Yuna hands "
                "one cup to Daichi in the quiet morning light; Daichi takes it gently and searches her face. [1.0-4.9s] "
                "Daichi "
                + SPEAK
                + ", earnest and gentle; Yuna is SILENT, stiffening slightly in morning-after panic. [4.9-8s] Yuna "
                "glances down at her cup, terrified he is about to express regret, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "…ユナさん。昨日のこと、ちゃんと話したくて。",
            "caption": "THE VIADUCT\nEp 4 · Nothing Changed\n\"…Yuna. About last night—I want to talk properly.\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 4 · Nothing Changed"],
                [1.1, 4.9, "\"…Yuna. About last night—\nI want to talk properly.\""],
            ],
            "audio": "Present, clearly audible tropical morning koel bird call, soft dawn breeze, his quiet earnest voice. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Before Daichi can say another word, Yuna lifts her "
                "chin and puts on a bright, overly breezy shield. [1.0-5.1s] Yuna "
                + SPEAK
                + ", cutting him off quickly; Daichi is SILENT, freezing as her words hit him. [5.1-8s] Yuna takes a "
                "quick sip of coffee to hide her shaking fingers, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "重くしないでください。大人なんだし、何も変わらないでしょ？",
            "caption": "\"Don't make it heavy. We're adults—nothing changed, right?\"",
            "caption_parts": [[1.1, 5.1, "\"Don't make it heavy.\nWe're adults—nothing changed, right?\""]],
            "audio": "Present, clearly audible morning breeze in the trees, distant early bus hum, her brisk defensive line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Daichi stares at her shielded "
                "profile, hurt flickering behind his silver glasses before he masks it to respect her space. [4-8s] "
                "Yuna keeps her eyes fixed past the railing, gripping her warm cup tightly." + THINK
            ),
            "mute": True,
            "voiceover": vo_daichi("…何も変わらんわけ、ないやろ。こっちはもう手遅れやのに。", 1.8),
            "caption": "(Daichi, thinking) \"…How could nothing change? It's already way too late for me.\"",
            "caption_parts": [
                [1.8, 6.4, "(Daichi, thinking) \"…How could nothing change?\nIt's already too late for me.\""]
            ],
            "audio": "Present, clearly audible rustle of rain-tree leaves, soft tropical morning birdsong. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Daichi swallows his real answer and gives a quiet, "
                "restrained nod. [1.0-4.7s] Daichi "
                + SPEAK
                + ", soft and bittersweet; Yuna is SILENT. [4.7-8s] Hearing him agree, Yuna's shoulders drop a fraction "
                "— safe on the surface, aching underneath — both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "…そうやね。いつも通りです。",
            "caption": "\"…Right. Same as always.\"",
            "caption_parts": [
                [1.1, 4.6, "\"…Right. Same as always.\""],
                [6.0, 7.95, tag(4)],
            ],
            "audio": "Present, clearly audible quiet dawn breeze, distant city waking up, his restrained quiet line. No other voices.",
        },
    ],
    corner_tag="シンガポール · 12月",
    synopsis="At 6:45 AM on Yuna's shophouse landing after spending the night together, Daichi tries to talk honestly—until Yuna panics and insists 'nothing changed.'",
    portraits=PORTRAITS,
)
S.hooks[4] = "6:45 AM on her balcony.\n\"Nothing changed, right?\""


# ---------------------------------------------------------------------------------------------------------------
# Ep 5 — Secret Menu (Warm amber-lit Tiong Bahru bakery back-alley doorway at 11:40 PM)
# ---------------------------------------------------------------------------------------------------------------
WEAR5 = (
    "WARDROBE (identical in every shot): Daichi wears a dark-navy short-sleeve camp-collar shirt over a white tee, "
    "dark trousers, and his thin silver-rimmed glasses. Yuna wears a clean white chef-style linen overshirt with rolled "
    "sleeves over a charcoal apron tied at the waist and her amber tortoiseshell claw clip, holding a small plain kraft "
    "pastry box." + SCALE
)
BAKERY_ALLEY = (
    "Outside the warm tungsten-lit back kitchen doorway of a boutique Tiong Bahru bakery in a quiet humid lane at "
    "11:40 PM: warm golden bakery light spilling from the open doorway behind Yuna onto damp paving stones and lush "
    "potted palms in soft bokeh, zero readable signage. DAICHI stands on the LEFT leaning lightly near the doorframe "
    "and YUNA stands on the RIGHT holding a small plain kraft pastry box. FIXED CAMERA: locked-off eye-level frontal "
    "medium two-shot; both seen from the waist up, faces large and clear. " + NOBODY_ELSE
)

episode(
    5,
    "secret_menu",
    "Ep 5: Secret Menu",
    [DAICHI, YUNA],
    WEAR5,
    BAKERY_ALLEY,
    "Mid December, 11:40 PM warm vanilla-scented bakery doorway in Tiong Bahru. MOOD: domestic intimacy disguised as "
    "'casual,' catching each other caring too much.",
    "Outside a warm golden-lit Tiong Bahru bakery back doorway late at night: Daichi stands on the left in his dark-navy "
    "short-sleeve overshirt and silver glasses, looking fondly and knowingly at the small plain kraft pastry box Yuna is "
    "handing him, mouth closed; Yuna stands on the right in her white linen baker's overshirt and charcoal apron, looking "
    "slightly flustered as she holds out the box, mouth closed; warm amber doorway glow and lush night palms behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT holding out the small plain kraft pastry box. [0-1.0s] Daichi "
                "takes the warm box from Yuna's hands, noticing how carefully she packed it after her shift. [1.0-5.0s] "
                "Looking straight at her with a quiet, knowing half-smile, Daichi "
                + SPEAK
                + "; Yuna is SILENT. [5.0-8s] Yuna's cheeks color faintly in the warm doorway light, caught remembering "
                "every detail about him, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "甘さ控えめやろ？…割り切ってる割に、僕のこと覚えすぎです。",
            "caption": "THE VIADUCT\nEp 5 · Secret Menu\n\"Less sweet, right? …For 'just casual,' you remember everything about me.\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 5 · Secret Menu"],
                [1.1, 5.1, "\"Less sweet, right? …For 'just casual,'\nyou remember everything about me.\""],
            ],
            "audio": "Present, clearly audible soft rustle of kraft pastry box, night crickets, kitchen exhaust hum, his warm teasing line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Yuna crosses her arms lightly over her charcoal "
                "apron, deflecting out of habit even though her eyes are soft. [1.0-4.9s] Yuna "
                + SPEAK
                + ", brisk and unconvincing; Daichi is SILENT, smiling faintly. [4.9-8s] Yuna tucks a stray humid lock "
                "of hair behind her ear, looking away first, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "新作の試食係にちょうどいいだけです。うぬぼれないで。",
            "caption": "\"You're just a convenient taste-tester. Don't flatter yourself.\"",
            "caption_parts": [[1.1, 4.9, "\"You're just a convenient taste-tester.\nDon't flatter yourself.\""]],
            "audio": "Present, clearly audible warm night alley hush, faint kitchen clink, her flustered teasing line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Daichi notices a tiny dab of "
                "white pastry flour near Yuna's wrist and gently brushes it off with his thumb. [4-8s] Neither pulls "
                "away; Yuna looks down at his thumb against her wrist, her guarded breathing slowing." + THINK
            ),
            "mute": True,
            "voiceover": vo_yuna("…試作品なんて嘘だ。最初から、この人ひとりの分しか焼いてない。", 1.8),
            "caption": "(Yuna, thinking) \"…'Test batch' was a lie. I baked this one box only for him.\"",
            "caption_parts": [
                [1.8, 6.4, "(Yuna, thinking) \"…'Test batch' was a lie.\nI baked this box only for him.\""]
            ],
            "audio": "Present, clearly audible gentle night breeze through palm leaves, quiet intimate stillness. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT holding the pastry box, YUNA on the RIGHT. [0-1.0s] Daichi's gaze lingers on "
                "hers, warm and dangerously sincere. [1.0-4.8s] Daichi "
                + SPEAK
                + ", soft and steady; Yuna is SILENT. [4.8-8s] Yuna forgets to argue back, watching him with parted "
                "composure under the golden doorway lamp, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "…他の誰にも、試食させんといてくださいね。",
            "caption": "\"…Just don't let anyone else taste-test for you.\"",
            "caption_parts": [
                [1.1, 4.8, "\"…Just don't let anyone else\ntaste-test for you.\""],
                [6.0, 7.95, tag(5)],
            ],
            "audio": "Present, clearly audible warm tropical night crickets, quiet lane hush, his low possessive-soft line. No other voices.",
        },
    ],
    corner_tag="シンガポール · 12月",
    synopsis="Three weeks into pretending 'nothing changed,' Yuna brings Daichi a custom less-sweet midnight pastry box after closing—and neither can hide how exclusive they've quietly become.",
    portraits=PORTRAITS,
)
S.hooks[5] = "They swore to keep it casual.\nShe still memorized his taste."


# ---------------------------------------------------------------------------------------------------------------
# Ep 6 — Unread Since Friday (Singapore Strait seawall railing at night with distant ship lights)
# ---------------------------------------------------------------------------------------------------------------
WEAR6 = (
    "WARDROBE (identical in every shot): Daichi wears a dark charcoal rolled-sleeve button-down shirt, dark trousers, "
    "and his thin silver-rimmed glasses, jaw tight and guarded. Yuna wears an emerald-green sleeveless silk-linen "
    "blouse, cream tailored trousers, gold hoop earrings, and her amber claw clip, holding her dark phone at her side."
    + SCALE
)
SEAWALL = (
    "Along the stone waterfront promenade railing overlooking the dark Singapore Strait at 11:50 PM: behind the metal "
    "and stone seawall handrail, dozens of warm golden cargo-ship anchor lights shimmer across black water under a "
    "humid indigo night sky in creamy bokeh. DAICHI stands on the LEFT gripping the railing and YUNA stands close on "
    "the RIGHT facing him. FIXED CAMERA: locked-off eye-level frontal medium two-shot; both seen from the waist up, "
    "faces large and clear. " + NOBODY_ELSE
)

episode(
    6,
    "unread_friday",
    "Ep 6: Unread Since Friday",
    [DAICHI, YUNA],
    WEAR6,
    SEAWALL,
    "Mid December, humid sea wind off the Singapore Strait, unspoken jealousy boiling over. MOOD: sharp, stung, "
    "corporate composure snapping into raw Osaka honesty.",
    "At a quiet Singapore waterfront railing at night with golden ship lights shimmering on dark water behind them: "
    "Daichi stands on the left in a dark charcoal rolled-sleeve shirt and silver glasses, jaw tight, looking slightly "
    "away toward the water, mouth closed; Yuna stands close on the right in an emerald sleeveless blouse holding her "
    "dark phone at her side, looking sharply and hurtfully at Daichi, mouth closed.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Warm sea wind stirs Yuna's hair wisps as she "
                "confronts Daichi's two-day silence. [1.0-5.1s] Yuna "
                + SPEAK
                + ", hurt masked as cool irritation; Daichi is SILENT, jaw muscles tightening. [5.1-8s] Daichi turns "
                "his head slowly from the dark water to look straight at her, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "金曜から既読もつけないなんて。…自由って約束でしたよね？",
            "caption": "THE VIADUCT\nEp 6 · Unread Since Friday\n\"Left unread since Friday? …I thought we agreed we were free.\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 6 · Unread Since Friday"],
                [1.1, 5.1, "\"Left unread since Friday?\n…I thought we agreed we were free.\""],
            ],
            "audio": "Present, clearly audible lapping seawater against the seawall, warm sea breeze, her sharp stung line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Daichi's polite corporate mask snaps completely; "
                "he faces Yuna squarely, eyes dark and intense behind his silver glasses. [1.0-5.3s] Dropping straight "
                "into raw Osaka dialect, Daichi "
                + SPEAK
                + "; Yuna is SILENT, stunned breathless. [5.3-8s] Yuna's fingers loosen on her phone, blindsided by "
                "how badly it got to him, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "線引いたんはユナさんやんか。他の男に誘われた話、笑って聞けるか。",
            "caption": "\"You drew the line, Yuna. How am I supposed to smile hearing another guy asked you out?\"",
            "caption_parts": [
                [1.1, 5.3, "\"You drew the line, Yuna. How can I smile\nhearing another guy asked you out?\""]
            ],
            "audio": "Present, clearly audible ocean wind, distant low ship horn on the strait, his raw intense Osaka line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Daichi catches himself breathing "
                "hard, raking one hand roughly through his damp hair as he realizes he just broke their unspoken rule. "
                "[4-8s] Yuna stares up at him, her heart racing, secretly relieved he hated it." + THINK
            ),
            "mute": True,
            "voiceover": vo_yuna("…断ったって言おうとしたのに。そんな顔されたら、もう隠せない。", 1.8),
            "caption": "(Yuna, thinking) \"…I turned him down instantly. When he looks at me like that, I can't pretend anymore.\"",
            "caption_parts": [
                [1.8, 6.4, "(Yuna, thinking) \"…I turned him down instantly.\nWhen you look like that, I can't pretend.\""]
            ],
            "audio": "Present, clearly audible rhythmic harbour waves, humid midnight wind, heavy emotional tension. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Yuna steps half a pace closer to the railing beside "
                "him, her voice dropping all armor. [1.0-4.9s] Yuna "
                + SPEAK
                + ", quiet and fiercely honest; Daichi is SILENT. [4.9-8s] Daichi freezes, all anger draining out of "
                "him as their shoulders nearly touch over the dark water, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…断りましたよ、その場で。誰のせいだと思ってるんですか。",
            "caption": "\"…I turned him down on the spot. Whose fault do you think that is?\"",
            "caption_parts": [
                [1.1, 4.9, "\"…I turned him down on the spot.\nWhose fault do you think that is?\""],
                [6.0, 7.95, tag(6)],
            ],
            "audio": "Present, clearly audible gentle seawall waves, warm night breeze, her quiet devastating confession. No other voices.",
        },
    ],
    corner_tag="シンガポール · 12月",
    synopsis="After disappearing all weekend when another chef asked Yuna out, Daichi's polite restraint snaps at the seawall in raw Osaka jealousy.",
    portraits=PORTRAITS,
)
S.hooks[6] = "No labels, no jealousy—right?\nUntil another guy asked her out."


# ---------------------------------------------------------------------------------------------------------------
# Ep 7 — Tropical Detour (Overhead bougainvillea pedestrian footbridge above midnight avenue lights)
# ---------------------------------------------------------------------------------------------------------------
WEAR7 = (
    "WARDROBE (identical in every shot): Daichi wears his white Oxford shirt with rolled sleeves, collar open, and "
    "thin silver-rimmed glasses. Yuna wears a deep terracotta sleeveless linen top, cream wide-leg trousers, gold "
    "hoops, and her amber claw clip." + SCALE
)
FOOTBRIDGE = (
    "On an elevated concrete pedestrian footbridge lined with lush magenta bougainvillea planters high above a wet "
    "Singapore avenue at 12:25 AM: warm overhead walkway lighting, and far below behind the steel railing, golden and "
    "crimson car headlights and taillights blur into dreamy ribbons of bokeh through humid night mist. DAICHI stands "
    "on the LEFT and YUNA stands on the RIGHT facing each other. FIXED CAMERA: locked-off eye-level frontal medium "
    "two-shot; both seen from the waist up, faces large and clear. " + NOBODY_ELSE
)

episode(
    7,
    "tropical_detour",
    "Ep 7: Tropical Detour",
    [DAICHI, YUNA],
    WEAR7,
    FOOTBRIDGE,
    "Late December, 12:25 AM high above streaming avenue lights—the confrontation that fractures their situationship. "
    "MOOD: raw heartbreak, exposed scars, painful ultimatum.",
    "On a bougainvillea-lined Singapore pedestrian footbridge late at night above blurred ribbons of golden and red "
    "traffic lights: Daichi stands on the left in his white rolled-sleeve shirt and silver glasses, leaning earnestly "
    "toward Yuna, mouth closed; Yuna stands on the right in her terracotta sleeveless top, arms lightly crossed over "
    "her chest with glistening, guarded eyes, mouth closed.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT on the footbridge. [0-1.0s] Daichi steps closer, refusing to "
                "let them slip back into pretending after the seawall. [1.0-5.0s] Daichi "
                + SPEAK
                + ", direct and unguarded; Yuna is SILENT, gripping her own elbows. [5.0-8s] Yuna closes her eyes for "
                "half a beat as headlights stream far below, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "もう誤魔化すのやめませんか。…僕ら、今なんなんですか。",
            "caption": "THE VIADUCT\nEp 7 · Tropical Detour\n\"Let's stop pretending already. …What are we doing, Yuna?\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 7 · Tropical Detour"],
                [1.1, 5.0, "\"Let's stop pretending already.\n…What are we doing, Yuna?\""],
            ],
            "audio": "Present, clearly audible distant muted hum of midnight avenue traffic below, warm breeze, his direct aching question. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Yuna opens her glistening dark eyes, her cool "
                "Tokyo composure finally cracking wide open. [1.0-5.4s] Yuna "
                + SPEAK
                + ", raw and trembling slightly with old hurt; Daichi is SILENT, stricken. [5.4-8s] Daichi goes "
                "completely still as he realizes someone left her behind here before, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "前の人も『残る』って言って帰国したの。…もう誰かの寄り道は嫌なんです。",
            "caption": "\"The last guy promised he'd stay too—right before his flight home. …I won't be someone's detour again.\"",
            "caption_parts": [
                [1.1, 5.4, "\"The last guy swore he'd stay—then flew home.\n…I won't be someone's detour again.\""]
            ],
            "audio": "Present, clearly audible soft night wind rustling bougainvillea leaves, distant traffic hush, her raw trembling confession. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Daichi instinctively reaches his "
                "hand out toward Yuna's wrist, wanting to pull her in. [4-8s] Yuna flinches half a step back to protect "
                "herself, leaving his hand suspended in the humid night air between them." + THINK
            ),
            "mute": True,
            "voiceover": vo_daichi("…来月、大阪本社から帰任打診が来てるなんて、今言ったら壊れる。", 1.8),
            "caption": "(Daichi, thinking) \"…Osaka HQ just offered to pull me home next month. If I speak without choosing first, I'll break her.\"",
            "caption_parts": [
                [1.8, 6.4, "(Daichi, thinking) \"…Osaka HQ wants me back next month.\nWords alone would only break her.\""]
            ],
            "audio": "Present, clearly audible low midnight wind across the bridge, distant car tyres on damp asphalt. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT lowering his hand slowly, YUNA on the RIGHT. [0-1.0s] Seeing him hesitate for "
                "that single second, Yuna reads his silence all too well, a heartbroken smile ghosting across her face. "
                "[1.0-5.0s] Yuna "
                + SPEAK
                + ", quiet and final; Daichi is SILENT, unable to lie to her. [5.0-8s] Yuna holds her chin up, eyes "
                "shining in the amber bridge light, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…ほら、黙った。覚悟がないなら、優しくしないで。",
            "caption": "\"…See? You went quiet. Unless you're staying, stop being kind to me.\"",
            "caption_parts": [
                [1.1, 5.0, "\"…See? You went quiet.\nUnless you're staying, stop being kind.\""],
                [6.0, 7.95, tag(7)],
            ],
            "audio": "Present, clearly audible lonely midnight wind and distant city hum, her soft heartbreaking ultimatum. No other voices.",
        },
    ],
    corner_tag="シンガポール · 12月",
    synopsis="On an elevated midnight footbridge, Daichi demands to know what they are—and Yuna reveals the expat heartbreak behind her rule right as his own hesitation gives him away.",
    portraits=PORTRAITS,
)
S.hooks[7] = "\"What are we doing?\"\nOne second of silence ruined it."


# ---------------------------------------------------------------------------------------------------------------
# Ep 8 — Two Seats Apart (Elevated MRT platform bench after two weeks of no contact)
# ---------------------------------------------------------------------------------------------------------------
WEAR8 = (
    "WARDROBE (identical in every shot): Daichi wears a slightly rumpled pale-grey Oxford shirt with rolled sleeves, "
    "dark trousers, and his thin silver-rimmed glasses, looking tired from sleepless nights. Yuna wears a muted "
    "charcoal sleeveless linen blouse, cream trousers, and her amber claw clip, canvas tote on her lap." + SCALE
)
PLATFORM_BENCH = (
    "On a sleek metal waiting bench under the warm amber canopy of the empty elevated Singapore MRT viaduct platform at "
    "11:55 PM in light warm mist: brushed-steel platform screen doors softly blurred behind one side and wet dark "
    "tropical rain-tree crowns beyond the railing. DAICHI sits on the LEFT end of the bench and YUNA sits on the RIGHT "
    "end with a deliberate one-seat gap between them. FIXED CAMERA: locked-off eye-level symmetrical frontal medium "
    "two-shot; both seen from the thighs up, faces large and clear. " + NOBODY_ELSE
)

episode(
    8,
    "two_seats_apart",
    "Ep 8: Two Seats Apart",
    [DAICHI, YUNA],
    WEAR8,
    PLATFORM_BENCH,
    "Late December, two weeks of agonizing radio silence broken by crossing paths at the last train again. MOOD: "
    "aching distance, pride crumbling, undeniable pull.",
    "Sitting on an empty elevated Singapore MRT platform bench near midnight with a deliberate gap between them: Daichi "
    "sits on the left in a pale-grey rolled-sleeve shirt and silver glasses, hands clasped loosely between his knees, "
    "glancing sideways at Yuna, mouth closed; Yuna sits on the right in a charcoal sleeveless blouse with her canvas "
    "tote on her lap, staring straight ahead trying to stay composed, mouth closed; misty tropical rain trees behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT on the platform bench with a gap between them. [0-1.0s] After "
                "two weeks of silence, Yuna steals a quick sideways glance at Daichi's tired face. [1.0-4.9s] Failing "
                "to act indifferent, Yuna "
                + SPEAK
                + ", quiet and guarded; Daichi is SILENT. [4.9-8s] Daichi turns his head slowly toward her across the "
                "empty middle seat, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…二週間ぶりですね。少し、痩せました？",
            "caption": "THE VIADUCT\nEp 8 · Two Seats Apart\n\"…Two weeks, huh. Did you lose weight?\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 8 · Two Seats Apart"],
                [1.1, 4.9, "\"…Two weeks, huh.\nDid you lose weight?\""],
            ],
            "audio": "Present, clearly audible distant light rain in tropical trees, quiet MRT platform hum, her soft guarded line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Daichi lets out a tiny, rueful breath, zero "
                "pretense left in him. [1.0-5.0s] Looking quietly at her profile, Daichi "
                + SPEAK
                + "; Yuna is SILENT, her throat tightening. [5.0-8s] Yuna's fingers grip the strap of her canvas tote "
                "tightly on her lap, unable to look away from the truth of it, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "ひとりで食べるカヤトースト、全然おいしくなかったです。",
            "caption": "\"Kaya toast by myself didn't taste like anything at all.\"",
            "caption_parts": [[1.1, 5.0, "\"Kaya toast by myself\ndidn't taste like anything at all.\""]],
            "audio": "Present, clearly audible night cicadas, humid platform hush, his quiet honest admission. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Neither moves to leave; Daichi "
                "rests his open hand palm-down on the empty metal bench seat halfway between them—not forcing, just "
                "waiting. [4-8s] Yuna glances down at his hand inches from hers, her resolve wavering." + THINK
            ),
            "mute": True,
            "voiceover": vo_yuna("…ルール通り離れたのに、こんなに息が苦しいなんて聞いてない。", 1.8),
            "caption": "(Yuna, thinking) \"…I walked away just like my rule said. Nobody told me breathing would hurt this much.\"",
            "caption_parts": [
                [1.8, 6.4, "(Yuna, thinking) \"…I followed my own rule.\nWhy does breathing hurt this much?\""]
            ],
            "audio": "Present, clearly audible soft mist dripping from platform eaves, distant train rail chime. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Yuna finally turns her head to meet Daichi's eyes, "
                "her cool armor cracking. [1.0-4.9s] Yuna "
                + SPEAK
                + ", barely above a whisper; Daichi is SILENT. [4.9-8s] Daichi holds her gaze steadily—because he was "
                "hoping to see her—both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…なんで、車両変えなかったんですか。",
            "caption": "\"…Why didn't you move to a different car?\"",
            "caption_parts": [
                [1.1, 4.9, "\"…Why didn't you move\nto a different car?\""],
                [6.0, 7.95, tag(8)],
            ],
            "audio": "Present, clearly audible warm night breeze, crickets, her fragile quiet question. No other voices.",
        },
    ],
    corner_tag="シンガポール · 12月",
    synopsis="Two weeks after ending things on the footbridge, Daichi and Yuna end up on the same midnight platform bench—two seats apart and miserable.",
    portraits=PORTRAITS,
)
S.hooks[8] = "Two weeks of no contact.\nSame 11:55 PM train car."


# ---------------------------------------------------------------------------------------------------------------
# Ep 9 — Two-Year Lease (Warm amber-lit shophouse veranda table in light rain, concrete proof over promises)
# ---------------------------------------------------------------------------------------------------------------
WEAR9 = (
    "WARDROBE (identical in every shot): Daichi wears a crisp white Oxford shirt with rolled sleeves, dark charcoal "
    "trousers, and his thin silver-rimmed glasses, placing a cream legal-sized envelope and brass apartment key on the "
    "table. Yuna wears her olive sleeveless linen top under a soft open oatmeal cardigan, cream trousers, and her "
    "amber claw clip." + SCALE
)
VERANDA_TABLE = (
    "At a small dark-wood veranda table under a warm amber-lit Peranakan shophouse colonnade in Tiong Bahru at 11:30 PM "
    "during a gentle warm rain: soft rain curtains shimmering past tropical palms in the street bokeh behind them, a "
    "plain cream envelope and a single brass key resting on the dark wood table between two warm porcelain cups. "
    "DAICHI sits on the LEFT and YUNA sits on the RIGHT across the small corner of the table. FIXED CAMERA: locked-off "
    "eye-level frontal medium two-shot; both seen from the waist up, faces large and clear. " + NOBODY_ELSE
)

episode(
    9,
    "two_year_lease",
    "Ep 9: Two-Year Lease",
    [DAICHI, YUNA],
    WEAR9,
    VERANDA_TABLE,
    "Late December, 11:30 PM gentle rain outside a glowing Tiong Bahru veranda—actions speaking louder than promises. "
    "MOOD: decisive, breathless disbelief, shattering every excuse.",
    "At a warm amber-lit Tiong Bahru shophouse veranda table in gentle night rain: Daichi sits on the left in his white "
    "rolled-sleeve Oxford shirt and silver glasses, sliding a plain cream envelope onto the dark wood table with quiet "
    "certainty, mouth closed; Yuna sits on the right in an oatmeal cardigan over her olive top, staring down at the "
    "envelope in stunned disbelief, mouth closed; soft rain and tropical palms glowing behind them.",
    [
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT across the veranda table. [0-1.0s] Daichi rests his hand "
                "calmly beside the cream envelope on the table, meeting Yuna's eyes without wavering. [1.0-5.2s] Daichi "
                + SPEAK
                + ", steady and decisive; Yuna is SILENT, her eyes widening in shock. [5.2-8s] Yuna looks down at the "
                "envelope and back up at his face, breathless, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "大阪への帰任、断りました。現地採用に切り替えて、二年の契約更新してきた。",
            "caption": "THE VIADUCT\nEp 9 · Two-Year Lease\n\"I turned Osaka down. Switched to a local contract—and signed a two-year lease.\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 9 · Two-Year Lease"],
                [1.1, 5.2, "\"I turned Osaka down. Switched to local—\nand signed a two-year lease here.\""],
            ],
            "audio": "Present, clearly audible gentle tropical rain pattering outside the veranda, slide of paper on wood, his steady clear voice. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT, YUNA on the RIGHT. [0-1.0s] Yuna's hands tremble slightly on the edge of the "
                "table, completely overwhelmed by what he just gave up. [1.0-5.0s] Yuna "
                + SPEAK
                + ", voice catching between shock and emotion; Daichi is SILENT, watching her gently. [5.0-8s] Yuna "
                "blinks rapidly as tears gather along her lower lashes, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…正気ですか？本社の席まで捨てて、なんの保証もないのに。",
            "caption": "\"…Are you out of your mind? Giving up HQ with zero guarantee?\"",
            "caption_parts": [[1.1, 5.0, "\"…Are you out of your mind?\nGiving up HQ with zero guarantee?\""]],
            "audio": "Present, clearly audible soft warm rain, night crickets, her shaken emotional question. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Daichi reaches across the narrow "
                "wood table and gently covers Yuna's trembling fingers with his warm hand. [4-8s] This time Yuna does "
                "not pull back; she turns her palm up slightly under his." + THINK
            ),
            "mute": True,
            "voiceover": vo_daichi("…保証なんか要らん。失う方が、何倍も怖かった。", 1.8),
            "caption": "(Daichi, thinking) \"…I didn't need a guarantee. Losing her scared me ten times more.\"",
            "caption_parts": [
                [1.8, 6.4, "(Daichi, thinking) \"…I didn't need a guarantee.\nLosing her scared me ten times more.\""]
            ],
            "audio": "Present, clearly audible gentle rain dripping from shophouse eaves, quiet warm room tone. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "DAICHI on the LEFT holding her hand on the table, YUNA on the RIGHT. [0-1.0s] Daichi looks straight "
                "into Yuna's glistening dark eyes, soft Osaka warmth in his expression. [1.0-5.0s] Daichi "
                + SPEAK
                + ", clear and wholehearted; Yuna is SILENT. [5.0-8s] A tear finally slips past Yuna's lashes as she "
                "laughs silently through a radiant, unguarded smile, squeezing his hand back, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "寄り道やないです。…もう、曖昧な関係は終わりにしよう、ユナ。",
            "caption": "\"You're not a detour. …Let's end the 'almost,' Yuna.\"",
            "caption_parts": [
                [1.1, 5.0, "\"You're not a detour.\n…Let's end the 'almost,' Yuna.\""],
                [6.0, 7.95, tag(9)],
            ],
            "audio": "Present, clearly audible soft tropical rain, warm night hush, his tender decisive confession. No other voices.",
        },
    ],
    corner_tag="シンガポール · 12月",
    synopsis="Instead of asking Yuna to trust empty promises, Daichi turns down Osaka repatriation, switches to a local Singapore contract, and puts a signed two-year lease on the table.",
    portraits=PORTRAITS,
)
S.hooks[9] = "He didn't bring an apology.\nHe brought a two-year lease."


# ---------------------------------------------------------------------------------------------------------------
# Ep 10 — Clear Lenses (Full-circle return to Ep 1's elevated Singapore MRT viaduct platform at 11:58 PM)
# ---------------------------------------------------------------------------------------------------------------
WEAR10 = (
    "WARDROBE (identical in every shot): Daichi wears his crisp white cotton Oxford shirt with rolled sleeves, dark "
    "charcoal trousers, thin silver-rimmed glasses, and navy commuter tote. Yuna wears her olive-green sleeveless "
    "washed-linen top, high-waisted cream wide-leg trousers, amber tortoiseshell claw clip, gold hoops, and off-white "
    "canvas tote." + SCALE
)
VIADUCT_FINALE = (
    "Matching Episode 1's exact open-air elevated MRT viaduct platform in Singapore at 11:58 PM humid tropical night: "
    "sleek brushed-steel platform screen doors on the left, clean concrete floor reflecting warm overhead strip lights, "
    "high curved canopy above, and lush tropical rain trees against the indigo night sky. YUNA stands on the LEFT and "
    "DAICHI stands close beside her on the RIGHT—no cautious distance left between them. FIXED CAMERA: locked-off "
    "eye-level medium-full two-shot down the platform; faces large and clear. " + NOBODY_ELSE
)

episode(
    10,
    "clear_lenses",
    "Ep 10: Clear Lenses",
    [DAICHI, YUNA],
    WEAR10,
    VIADUCT_FINALE,
    "New Year's week in Singapore, 30-degree midnight air on the exact viaduct platform where they met—now officially "
    "theirs. MOOD: playful full-circle callback, effortless intimacy, home.",
    "On the empty elevated Singapore MRT viaduct platform at night matching Episode 1's exact location and framing: "
    "Yuna stands on the left in her olive sleeveless linen top and cream trousers, smiling warmly while holding a "
    "folded white tissue near Daichi; Daichi stands close on the right in his white Oxford shirt and clear silver "
    "glasses, smiling fondly down at her, mouths closed.",
    [
        {
            "prompt": (
                UNCUT
                + "YUNA on the LEFT, DAICHI on the RIGHT standing close on the viaduct platform. [0-1.0s] Yuna holds "
                "up a clean white tissue toward Daichi's faintly misted silver glasses with an affectionate teasing "
                "grin. [1.0-4.9s] Yuna "
                + SPEAK
                + "; Daichi is SILENT, smiling sheepishly. [4.9-8s] Daichi lets Yuna dab the corner of his glasses "
                "frame herself instead of taking the tissue, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "現地採用になったのに、まだ眼鏡曇るんですか？",
            "caption": "THE VIADUCT\nEp 10 · Clear Lenses\n\"Local contract now, and your glasses still fog up?\"",
            "caption_parts": [
                [0.2, 2.0, "THE VIADUCT\nEp 10 · Clear Lenses"],
                [1.1, 4.9, "\"Local contract now,\nand your glasses still fog up?\""],
            ],
            "audio": "Present, clearly audible tropical night crickets, warm platform breeze, her bright affectionate teasing line. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "YUNA on the LEFT, DAICHI on the RIGHT. [0-1.0s] Daichi gently catches Yuna's hand holding the "
                "tissue, his eyes warm and clear behind his silver glasses. [1.0-5.0s] Daichi "
                + SPEAK
                + ", soft and playful; Yuna is SILENT, her smile deepening. [5.0-8s] Daichi smoothly laces his fingers "
                "through hers, natural and unhurried, lips closed. "
                + LIPS_SILENT
            ),
            **talk("Daichi", "Yuna"),
            "line": "わざとです。…そうしたらユナが構ってくれるから。",
            "caption": "\"On purpose. …That way you stop and take care of me.\"",
            "caption_parts": [[1.1, 5.0, "\"On purpose.\n…That way you stop and take care of me.\""]],
            "audio": "Present, clearly audible warm breeze in the rain trees, soft rustle, his fond playful Osaka cadence. No other voices.",
        },
        {
            "prompt": (
                UNCUT
                + "NOBODY SPEAKS ON CAMERA: both mouths stay CLOSED and still. [0-4s] Hand in hand under the warm "
                "viaduct canopy lights, Yuna leans her shoulder lightly against Daichi's arm, looking down at their "
                "joined hands with quiet disbelief that she finally let someone stay. [4-8s] Daichi's thumb brushes "
                "hers reassuringly." + THINK
            ),
            "mute": True,
            "voiceover": vo_yuna("…誰もいなくならない三十度の夜が、やっと私の居場所になった。", 1.8),
            "caption": "(Yuna, thinking) \"…A thirty-degree night where nobody leaves finally became home.\"",
            "caption_parts": [
                [1.8, 6.4, "(Yuna, thinking) \"…A thirty-degree night where nobody leaves\nfinally became home.\""]
            ],
            "audio": "Present, clearly audible nocturnal cicadas, distant soft rail chime, peaceful humid night air. No on-camera voices.",
        },
        {
            "prompt": (
                UNCUT
                + "YUNA on the LEFT, DAICHI on the RIGHT holding hands. [0-1.0s] Yuna looks up at Daichi, completely "
                "unguarded and radiant. [1.0-4.6s] Yuna "
                + SPEAK
                + ", warm and intimate; Daichi is SILENT. [4.6-8s] Daichi nods with his warmest closed-mouth smile of "
                "the season as they stand close under the golden canopy lights, both mouths closed. "
                + LIPS_SILENT
            ),
            **talk("Yuna", "Daichi"),
            "line": "…帰ろっか、ダイチ。うちの近くまで。",
            "caption": "\"…Let's go home, Daichi.\"",
            "caption_parts": [
                [1.1, 4.5, "\"…Let's go home, Daichi.\""],
                [5.8, 7.95, tag(10)],
            ],
            "audio": "Present, clearly audible warm Singapore night breeze, crickets, her tender intimate final line. No other voices.",
        },
    ],
    corner_tag="シンガポール · 終電",
    synopsis="Back on the exact elevated midnight platform where Daichi's glasses first fogged white, there are no rules or gaps left between them—just two hands laced together on the walk home.",
    portraits=PORTRAITS,
)
S.hooks[10] = "Same 18°C train, same fog.\nNo rules between them now."


# ---------------------------------------------------------------------------------------------------------------
# Curated 4-option Lyria score palettes per episode
# ---------------------------------------------------------------------------------------------------------------
_SCORE_SUITES = {
    1: {
        "opt_A_midnight_spark": "Nocturnal Japanese indie romance score: warm Fender Rhodes electric piano, fingerpicked clean electric guitar, soft muted bass pulse, brushed snare, 76 BPM, magnetic late-night first encounter in humid air, no vocals. Fill the whole 32+ seconds.",
        "opt_B_citypop_mist": "Sultry late-night Japanese city-pop ballad instrumental: glassy analog Rhodes, chorus-kissed guitar melody, warm fretless bass, gentle groove, 78 BPM, wry curiosity and instant attraction, no vocals. Fill the whole 32+ seconds.",
        "opt_C_velvet_acoustic": "Intimate fingerpicked nylon-string guitar and warm Rhodes chords over a soft atmospheric pad, 72 BPM, tender nocturnal intrigue, no vocals. Fill the whole 32+ seconds.",
        "opt_D_viaduct_lofi": "Warm midnight jazz-hop instrumental: muted electric piano, upright bass, subtle vinyl warmth and brushed rimshot, 74 BPM, alluring late-night calm, no vocals. Fill the whole 32+ seconds.",
    },
    2: {
        "opt_A_no_strings_rhodes": "Slinky late-night indie R&B jazz instrumental: warm detuned Fender Rhodes, subtle muted bassline, clean guitar harmonics, soft rimshot groove, 80 BPM, flirty 'no-strings' pact and unspoken tension, no vocals. Fill the whole 32+ seconds.",
        "opt_B_kopitiam_groove": "Warm nocturnal lounge-indie instrumental: mellow electric guitar melody, Rhodes chords, upright bass, brushed snare, 76 BPM, playful guarded banter, no vocals. Fill the whole 32+ seconds.",
        "opt_C_amber_citypop": "Dreamy Japanese midnight AOR instrumental: warm analog synth pad, electric piano, round bass, 78 BPM, cool armor hiding attraction, no vocals. Fill the whole 32+ seconds.",
        "opt_D_intimate_nylon": "Close-mic nylon guitar and Rhodes duet with subtle low pulse, 74 BPM, wry late-night conspiracy, no vocals. Fill the whole 32+ seconds.",
    },
    3: {
        "opt_A_squall_tension": "Moody atmospheric Japanese romance score: minor-key felt piano and warm Rhodes, deep heartbeat bass pulse, aching solo cello entering softly at 16s, 68 BPM, rain-trapped doorstep temptation and restraint, no vocals. Fill the whole 32+ seconds.",
        "opt_B_doorstep_rain": "Sultry nocturnal cinema instrumental: reverberant clean electric guitar swells, warm electric piano, subtle ambient pad, 70 BPM, breathless proximity in a storm, no vocals. Fill the whole 32+ seconds.",
        "opt_C_amber_strings": "Intimate chamber-indie romance score: close-mic piano, warm cello and viola pad, soft brushed cymbal, 66 BPM, magnetic unspoken desire, no vocals. Fill the whole 32+ seconds.",
        "opt_D_midnight_pulse": "Late-night indie R&B ballad instrumental: warm Rhodes, deep sub-bass, delicate guitar melody, 72 BPM, 'don't go yet' tension, no vocals. Fill the whole 32+ seconds.",
    },
    4: {
        "opt_A_dawn_fragile": "Bittersweet morning-after indie film score: sparse close-mic felt piano, fragile solo cello line, warm room reverb, 64 BPM, tender vulnerability colliding with defensive panic, no vocals. Fill the whole 32+ seconds.",
        "opt_B_blue_gold_guitar": "Delicate fingerpicked acoustic and clean electric guitars with soft ambient pad, 68 BPM, quiet morning ache and unsaid feelings, no vocals. Fill the whole 32+ seconds.",
        "opt_C_unsaid_rhodes": "Wistful Japanese TV drama ballad instrumental: soft Rhodes chords, muted bass, gentle strings swelling subtly at 16s, 66 BPM, guarded heartbreak, no vocals. Fill the whole 32+ seconds.",
        "opt_D_shophouse_morning": "Minimalist warm piano and soft nylon guitar instrumental, 70 BPM, fragile restraint at dawn, no vocals. Fill the whole 32+ seconds.",
    },
    5: {
        "opt_A_secret_sweetness": "Warm, alluring nocturnal indie romance score: Fender Rhodes electric piano, tender clean guitar melody, soft brushed groove, warm bass, 76 BPM, domestic intimacy disguised as casual, no vocals. Fill the whole 32+ seconds.",
        "opt_B_bakery_glow": "Cozy yet magnetic Japanese midnight drama instrumental: fingerpicked nylon guitar, warm electric piano, subtle cello warmth, 72 BPM, caught caring too much, no vocals. Fill the whole 32+ seconds.",
        "opt_C_velvet_lofi": "Intimate late-night jazz-pop instrumental: glassy Rhodes, warm fretless bass, soft rimshot, 78 BPM, flirty exclusive chemistry, no vocals. Fill the whole 32+ seconds.",
        "opt_D_tender_strings": "Warm felt piano and solo violin/cello chamber groove, 70 BPM, quiet possessive tenderness, no vocals. Fill the whole 32+ seconds.",
    },
    6: {
        "opt_A_seawall_jealousy": "Tense, emotionally charged Japanese romance drama score: minor-key Rhodes and pulsing muted bass opening into an aching electric guitar and cello swell at 12s, 72 BPM, unspoken jealousy and sudden honesty, no vocals. Fill the whole 32+ seconds.",
        "opt_B_dark_water_noir": "Atmospheric nocturnal cinema score: moody piano chords, lush dark strings, slow brushed snare, 68 BPM, stung pride melting into confession, no vocals. Fill the whole 32+ seconds.",
        "opt_C_strait_lights": "Expressive clean electric guitar ballad over warm Rhodes and deep bass pulse, 70 BPM, raw Osaka vulnerability at midnight, no vocals. Fill the whole 32+ seconds.",
        "opt_D_aching_cello": "Dramatic chamber-indie score: close-mic felt piano and passionate solo cello melody, 66 BPM, magnetic confrontation, no vocals. Fill the whole 32+ seconds.",
    },
    7: {
        "opt_A_footbridge_break": "Dramatic, heartbreaking Japanese TV romance climax score: sparse reverberant felt piano building into a soaring, tearful solo cello and warm string section at 14s, 64 BPM, exposed heartbreak and painful ultimatum, no vocals. Fill the whole 32+ seconds.",
        "opt_B_bougainvillea_elegy": "Emotional late-night cinema instrumental: weeping clean electric guitar notes, deep warm piano chords, subtle low pulse, 66 BPM, raw confrontation and silence, no vocals. Fill the whole 32+ seconds.",
        "opt_C_detour_strings": "Intimate dramatic string quartet and felt piano score, 62 BPM, fragile confession and lingering cliffhanger, no vocals. Fill the whole 32+ seconds.",
        "opt_D_midnight_fracture": "Bittersweet Rhodes and solo cello ballad with warm tape saturation, 68 BPM, aching unresolved love, no vocals. Fill the whole 32+ seconds.",
    },
    8: {
        "opt_A_empty_seat_piano": "Lonely, aching nocturnal felt piano and distant solo cello instrumental, warm analog room tone, 64 BPM, two weeks of silence and undeniable pull across an empty bench, no vocals. Fill the whole 32+ seconds.",
        "opt_B_misty_platform": "Wistful Japanese indie drama score: delicate fingerpicked electric guitar, soft Rhodes pad, subtle heartbeat bass, 68 BPM, crumbling pride and quiet longing, no vocals. Fill the whole 32+ seconds.",
        "opt_C_rain_tree_strings": "Tender melancholic piano and warm chamber strings swelling gently in the second half, 66 BPM, quiet emotional reunion, no vocals. Fill the whole 32+ seconds.",
        "opt_D_late_car_rhodes": "Warm muted Fender Rhodes and upright bass nocturnal ballad, 70 BPM, bittersweet vulnerability, no vocals. Fill the whole 32+ seconds.",
    },
    9: {
        "opt_A_lease_catharsis": "Deeply moving, romantic Japanese drama turning-point score: intimate felt piano opening into a warm, soaring cello, acoustic guitar, and lush string embrace at 14s, 70 BPM, decisive commitment and joyful tears in the rain, no vocals. Fill the whole 32+ seconds.",
        "opt_B_veranda_rain_bloom": "Warm cinematic indie romance instrumental: shimmering Rhodes electric piano, expressive clean guitar melody, soft brushed drums and strings, 74 BPM, disbelief turning into relief and love, no vocals. Fill the whole 32+ seconds.",
        "opt_C_heartfelt_acoustic": "Fingerpicked nylon and steel-string guitars with warm cello and piano, 72 BPM, sincere wholehearted devotion, no vocals. Fill the whole 32+ seconds.",
        "opt_D_golden_lantern": "Lush nostalgic Japanese TV romance finale-eve ballad: warm piano, strings, and gentle bass, 68 BPM, ending the 'almost' forever, no vocals. Fill the whole 32+ seconds.",
    },
    10: {
        "opt_A_clear_lenses_home": "Warm, radiant full-circle Japanese romance finale score: nostalgic Fender Rhodes, fingerpicked acoustic and clean electric guitars, gentle brushed groove, and tender warm strings, 76 BPM, playful intimacy and coming home together at midnight, no vocals. Fill the whole 32+ seconds.",
        "opt_B_viaduct_citypop_finale": "Dreamy late-night Japanese indie AOR finale instrumental: glassy electric piano, chorus-kissed guitar melody, warm bass, brushed snare, 78 BPM, effortless happiness under golden platform lights, no vocals. Fill the whole 32+ seconds.",
        "opt_C_thirty_degrees_strings": "Tender close-mic felt piano, nylon guitar, and warm string quartet resolving on a lingering golden chord, 72 BPM, peaceful belonging, no vocals. Fill the whole 32+ seconds.",
        "opt_D_last_train_together": "Cozy nocturnal jazz-pop ballad instrumental: warm Rhodes, upright bass, gentle guitar harmonics, 74 BPM, romantic series curtain call, no vocals. Fill the whole 32+ seconds.",
    },
}
S.music_options.update(_SCORE_SUITES)

for _name, _ep in S.eps:
    _ep.setdefault("first_frame_gcs_uri", f"gs://shuden-stories-media/refs/{_ep['refs']}/opening.png")

if __name__ == "__main__":
    S.main()
