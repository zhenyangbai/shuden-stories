"""Season 2 — 始発 The First Train (anthology: Hana & Sota, Onomichi). Writes episodes/lasttrain_s2eNN_*.json.

    python3 seasons/s2_first_train.py [--only N] [--dry-run]
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, LOOK, KEEP  # noqa: E402

HANA = ("HANA (matches the reference photos of the woman with the sky-blue scarf): a Japanese woman of about 26, a bakery "
        "apprentice; dark-brown hair in a messy half-up ponytail with loose strands around her face, a few freckles, straight "
        "brows, a calm, slightly sleepy face that lights up when she laughs. Voice: clear, light, a little dry.")
SOTA = ("SOTA (matches the reference photos of the man with the headphones): a Japanese man of about 31, a late-night radio "
        "DJ; shaggy dark-brown hair falling over his forehead, light stubble, tired heavy-lidded eyes, a soft lopsided smile; "
        "black over-ear headphones ALWAYS resting around his neck in every shot. Voice: low, warm, sleepy and a little shy.")
SAKI = ("SAKI (background cameo; matches the reference photo of the woman with the chin-length bob): a Japanese woman of about "
        "28 with a soft chin-length dark-brown bob and wispy bangs. Silent, small in the background.")
REN = ("REN (background cameo; matches the reference photo of the man with round gold glasses): a Japanese man of about 30 with "
       "slightly longer black hair and thin round gold-wire glasses. Silent, small in the background.")
MUSIC = ("Gentle, hopeful dawn theme: soft fingerpicked nylon-string guitar with a few sparse felt-piano notes, close and "
         "intimate, around 66 BPM, starting almost inaudibly from the very first second, warm and quietly optimistic. {extra}")


S = Season(code="s2", title="The First Train", tag_label="始発 THE FIRST TRAIN", music=MUSIC)
tag, episode = S.tag, S.episode


SEASIDE = ("a tiny, old open-air seaside station before dawn, full of character: a short weathered concrete platform with a "
           "small wooden canopy on painted iron posts, ONE old-fashioned lamp casting a warm amber pool of light, rusted white "
           "railings. An old wooden bench — worn, honey-coloured slats with a low backrest and dark-green iron armrests — runs "
           "ACROSS the frame from left to right in the middle ground; people sit ON its seat facing the camera, feet on the "
           "ground in front of it. Behind the bench: the yellow tactile strip, a single railway track, a low rusted railing, "
           "and beyond it the calm Seto Inland Sea with dark island silhouettes; the sky is deep pre-dawn blue fading to a thin "
           "band of pale peach at the horizon. FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal medium shot: the "
           "bench is parallel to the bottom of the frame and fills most of its width; both people are seen from about the knees "
           "up, faces large and clear. This exact frontal angle never changes.")

CARRIAGE = ("the inside of an old, slightly worn two-car local train on a coastal line, at sunrise: a long bench seat upholstered in "
            "faded warm-red moquette runs ACROSS the frame from left to right, facing the camera; behind it a row of wide windows "
            "with rounded corners shows ONLY open, calm Seto Inland Sea and a few small far-away islands near the horizon, the low "
            "sun rising over the water. Nothing is close to the windows: NO poles, NO posts, NO railings, NO wires, NO "
            "buildings outside, just distant sea and islands. The train glides very gently; the distant islands drift only "
            "VERY slowly from LEFT to RIGHT, barely moving. Silver grab poles at each end of the bench, a row of hanging straps along the top of the frame, "
            "warm cream walls. No advertisements, no maps, no signs, no screens, no readable text anywhere. FIXED CAMERA: a "
            "locked-off, eye-level, STRAIGHT-ON frontal view from the opposite bench across the aisle: the seat is parallel to the "
            "bottom of the frame; both people are seen from about the thighs up, faces large and clear. This exact angle never changes.")

BAKERY = ("the small back kitchen of an old neighbourhood bakery before dawn: a long stainless-steel worktable dusted with flour "
          "runs ACROSS the frame in the foreground; behind it, on the left, the warm orange glow of a deck oven with its door "
          "closed; on the right, wooden racks of empty baking trays; a small square window showing deep-blue pre-dawn sky; "
          "on a wooden shelf at shoulder height on the right sits ONE small, old, cream-coloured radio with a round speaker grille "
          "and two knobs (no screen, no text, no logo). Warm tungsten work light, flour dust drifting in the air. No signs, "
          "no labels, no readable text anywhere. FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON medium shot across the "
          "worktable: Hana is seen from the waist up, facing the camera, her face large and clear; the radio is clearly visible "
          "beside her. This exact angle never changes.")

WEAR3 = ("WARDROBE (identical in every shot): Hana wears a white baker's jacket with the sleeves pushed up and a beige canvas "
         "apron dusted with flour; her hair is in her messy half-up ponytail, tied back with a sky-blue cotton bandana; a little "
         "flour on her forearms. She is alone in the kitchen.")

BOOTH = ("a tiny, cosy local FM radio studio booth late at night: walls covered in grey acoustic foam panels, a wooden desk "
         "running across the frame in the foreground with a small mixing console of knobs and faders (no screens, no labels), a "
         "large black broadcast microphone on a sprung arm in front of the speaker, one warm desk lamp, and behind him on the wall "
         "a small round red light glowing (plain red, NO lettering). A small window behind him shows only darkness. Shelves of "
         "old CDs with blank spines. No signs, no posters, no screens, no readable text anywhere. FIXED CAMERA: a locked-off, "
         "eye-level, STRAIGHT-ON medium close shot across the desk: Sota is seen from the chest up, facing the camera, his face "
         "large and clear, the microphone beside his mouth but never hiding it. This exact angle never changes.")

WEAR4 = ("WARDROBE (identical in every shot): Sota wears a soft grey hoodie, his black over-ear headphones ON his ears (not "
         "around his neck) for the whole episode; his big charcoal parka hangs on the back of his chair. Shaggy hair, light "
         "stubble. He is alone in the booth.")

STAIRS = ("a steep old stone stairway in a hillside temple town at sunrise: wide, worn granite steps run ACROSS the frame; "
          "behind the two people the steps keep climbing up to a small wooden temple gate with a curved tiled roof, two moss-"
          "covered stone lanterns at the sides, bare winter branches, and above it all a soft pink-and-gold dawn sky. A ginger "
          "cat lies curled up asleep on a step behind them and stays there, completely still, the whole time. No signs, no "
          "plaques, no readable text anywhere. FIXED CAMERA: a locked-off, STRAIGHT-ON frontal medium shot from a few steps "
          "below at their eye level: both people sit side by side on the same step facing the camera, seen from the waist up, "
          "faces large and clear. This exact angle never changes.")

WEAR5 = ("WARDROBE (identical in every shot): Hana wears her olive-green quilted jacket over a white T-shirt, her chunky sky-blue "
         "knit scarf, dark jeans; a small plain brown paper bakery bag (no print) on her lap. Sota wears his big dark charcoal "
         "hooded parka, black over-ear headphones around his neck, dark trousers; he looks exhausted after his night shift.")

FERRY = ("the open upper deck of a small, old white car ferry crossing a calm island sea just after sunrise: in the foreground "
         "a long weathered wooden bench runs ACROSS the frame, facing the camera; directly behind it a white-painted railing, and "
         "beyond the railing only open glittering sea and a few far-away islands on the horizon (nothing close passes by). A plain "
         "orange life ring with no lettering hangs on the railing at the far left. No signs, no names, no numbers, no readable text "
         "anywhere. FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal medium shot: the two people on the bench are seen "
         "from the waist up, faces large and clear; the railing and sea fill the background. This exact angle never changes.")

WEAR6 = ("WARDROBE (identical in every shot): Hana wears her olive-green quilted jacket over a white T-shirt and her chunky "
         "sky-blue knit scarf. Sota wears his big dark charcoal hooded parka with black over-ear headphones around his neck. "
         "In the far background, Saki (from Season 1) wears a beige trench coat and a mustard knitted scarf, with her soft "
         "chin-length dark-brown bob; Ren (from Season 1) wears a dark wool overcoat and grey scarf and his thin round gold-wire "
         "glasses. Saki and Ren are small, distant and silent, a background cameo only.")

ARCADE = ("inside the entrance of an old covered shopping arcade (shotengai) in a small seaside town on a rainy day: a high "
          "arched translucent roof lets in soft grey daylight; along both sides, shops with their metal shutters pulled down "
          "(plain, no writing, no graffiti); the floor is worn tiles with wet reflections. Behind the two people, the open end "
          "of the arcade shows a grey street in heavy, steady rain. No signs, no banners, no posters, no readable text anywhere. "
          "FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal medium shot from inside the arcade: both people stand "
          "side by side facing the camera, seen from the waist up, faces large and clear. This exact angle never changes.")

WEAR7 = ("WARDROBE (identical in every shot): Hana, off duty, wears a cream cable-knit sweater under her open olive-green "
         "quilted jacket and her chunky sky-blue knit scarf, hair in her messy half-up ponytail, and holds ONE closed clear "
         "plastic umbrella, dripping. Sota wears his big dark charcoal hooded parka (hood down) with black over-ear headphones "
         "around his neck, hands in his pockets; his shaggy hair a little damp from the rain.")

STOREFRONT = ("inside a small, old neighbourhood bakery just before opening: behind the two people, tall wooden shelves full of "
              "fresh golden bread, baskets of rolls and baguettes; warm pendant lights; on the left a tall shop window with soft "
              "blue-grey morning light. No price tags, no signs, no labels, no readable text anywhere. FIXED CAMERA: a locked-off, "
              "eye-level, STRAIGHT-ON frontal medium shot: both people stand side by side facing the camera, seen from the waist "
              "up, faces large and clear. This exact angle never changes.")

WEAR8 = ("WARDROBE (identical in every shot): Hana wears her white baker's jacket, a beige canvas apron and her sky-blue cotton "
         "bandana, a little flour on her sleeves, holding ONE plain white envelope. Sota wears his big dark charcoal hooded parka "
         "with black over-ear headphones around his neck, hands in his pockets.")

ROOFTOP = ("the flat rooftop of a small, old local FM radio station building in a harbour town at night: a low wooden bench "
           "runs ACROSS the frame in the foreground facing the camera; behind it a low painted metal railing, a small unlit "
           "antenna mast off to one side, and beyond the railing the glittering lights of the town sloping down to a dark "
           "harbour, a few stars in the sky. One small warm lamp on the rooftop. No signs, no lettering, no readable text "
           "anywhere. FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal medium shot: both people sit on the bench "
           "facing the camera, seen from the waist up, faces large and clear. This exact angle never changes.")

WEAR9 = ("WARDROBE (identical in every shot): Hana wears her olive-green quilted jacket over a cream sweater and her chunky "
         "sky-blue knit scarf. Sota wears his big dark charcoal hooded parka with black over-ear headphones around his neck. "
         "ONE small old cream-coloured portable radio with a glowing dial sits on the bench between them the whole time.")

WEAR1 = ("WARDROBE (identical in every shot): Hana wears her olive-green quilted jacket over a white T-shirt, a chunky "
         "sky-blue knit scarf wrapped around her neck, dark jeans and worn boots; a plain canvas tote bag (no print) on her lap. "
         "Sota wears his big dark charcoal hooded parka zipped up, dark trousers and sneakers, black over-ear headphones around "
         "his neck; he looks exhausted after a night of work.")

WEAR10 = ("WARDROBE (identical in every shot): Hana wears her olive-green quilted jacket over a white T-shirt, her chunky "
          "sky-blue knit scarf, dark jeans and worn boots; a plain canvas tote bag (no print) on her lap and a small plain "
          "dark-grey hard-shell suitcase beside her. Sota (looks exactly like the man in the portrait reference: slim face, "
          "shaggy dark-brown hair falling over his forehead, light stubble) wears his big dark charcoal hooded parka ZIPPED UP, "
          "dark trousers and sneakers, black over-ear headphones around his neck, and carries a plain dark-navy canvas "
          "duffel bag (no logo).")

eps = [
 episode(1, "platform", "Ep 1: Good morning, good night", [HANA, SOTA], WEAR1, SEASIDE,
  ("midwinter, 4:58 a.m., still dark: cold air, their breath faintly visible, the amber lamp the only warm light, the sea "
   "very still. MOOD: quiet, funny, tender — two strangers, one at the start of her day and one at the end of his."),
  ("Hana sits on the LEFT end of the bench and Sota on its RIGHT end, both facing the camera, a gap of empty seat between them. "
   "Hana's canvas tote is on her lap, both hands on it, she is alert and wide awake. Sota slumps a little, hands in his parka "
   "pockets, headphones around his neck, eyes heavy with sleep. Their bodies rest on the seat with real weight."),
  [
   {"prompt": ("One continuous take, the frame never moves. Both already seated as in the reference, faces clearly lit by the "
     "amber lamp. [0-3s] Sota, slumped and sleepy, turns his head towards Hana and greets her politely, SPEAKING ALOUD from the "
     "very first second: his lips visibly move in sync with the words. [3-5s] Hana, a little surprised to be spoken to, gives a "
     "small polite nod; her mouth stays closed. [5-8s] Sota squints up at the dark sky, thinks about it, gives a lopsided sleepy "
     "smile and corrects himself quietly, SPEAKING ALOUD, his lips visibly moving. Hana blinks at him, puzzled."),
    "speaker": "Sota only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; Hana says nothing)",
    "line": "おはようございます。 — …いや、おやすみなさい、か。",
    "caption": "\"Good morning.\"\n\"…Actually, good night.\"",
    "caption_parts": [[0.2, 3.4, "\"Good morning.\""], [4.9, 7.9, "\"…Actually, good night.\""]],
    "audio": "Soft waves on the shore, a faint buzz from the lamp, Sota's sleepy voice. No other voices."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. NOBODY SPEAKS in this shot: both "
     "mouths stay gently closed the whole time. [0-3s] Hana keeps looking sideways at Sota, curious, her lips pressed together. "
     "[3-6s] Sota's head slowly droops; he dozes off sitting upright, his chin sinking towards his scarfless collar, the "
     "headphones still around his neck. [6-8s] Hana looks out at the sea, then back at him, and a tiny amused smile appears; "
     "the band of peach light on the horizon grows a little brighter."),
    "mute": True, "voiceover": {"text": "朝の五時に、おやすみなさい…？", "at": 2.4, "voice": "Aoede",
                                "style": "[softly whispering, amused]", "gain": 1.6},
    "caption": "(Good night… at five in the morning?)", "caption_parts": [[2.4, 7.8, "(Good night… at five in the morning?)"]],
    "audio": "Soft waves, a distant railway-crossing bell starting far away, Sota's slow breathing. No voices at all."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. [0-2s] Sota's head nods forward again and he dozes off, chin sinking, eyes closed. [0-4s] Behind them, a short old cream-and-orange two-car local train SLOWLY rolls in from the left along the track right behind the bench, gently braking, its windows glowing warm. ALL ITS DOORS ARE FIRMLY SHUT while it is moving — closed doors, no openings. It comes to a full stop directly behind them at about 4 s and then stays completely still. Only AFTER it has stopped, at about 6 s, the door right behind the bench slides open with a soft hiss, spilling warm light. It moves slowly and smoothly, never fast. Nothing passes in front of the people; the bench and both people stay exactly where they are. [2-5s] Hana glances back at the arriving train, then slides a little along the bench and gently taps Sota's shoulder twice with two fingers. [5-8s] She tells him quietly, SPEAKING ALOUD, her lips visibly moving in sync with her words. Sota startles awake, blinks, and looks at her."),
    "speaker": "Hana (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "電車、来ましたよ。",
    "caption": "\"The train's here.\"", "caption_parts": [[4.8, 7.9, "\"The train's here.\""]],
    "audio": "Train wheels approaching and slowing, a soft brake hiss, then the door sliding open with a chime at about 6 s, Hana's quiet voice, the crossing bell. No other voices."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change; warm light from the stopped train "
     "washes over them; the cream-and-orange train stands completely still behind the bench for the whole shot, its open door glowing. [0-3s] Sota, still half asleep, gives her a small grateful bow of the head and says his "
     "line, SPEAKING ALOUD, lips visibly moving. [3-6s] Hana stifles a laugh, then answers him warmly, SPEAKING ALOUD, her lips "
     "visibly moving. [6-8s] They look at each other for a beat; Sota breaks into a shy, crooked smile. Stillness, hold to the "
     "last frame."),
    "speaker": "Sota, then Hana (both speaking aloud on camera with clearly visible, natural lip movement; each saying exactly these words, nothing added)",
    "line": "どうも。…おやすみなさい。 — …おはようございます。",
    "caption": "\"Thanks. …Good night.\"\n\"…Good morning.\"",
    "caption_parts": [[0.4, 3.0, "\"Thanks. …Good night.\""], [3.3, 5.8, "\"…Good morning.\""], [6.2, 7.9, tag(1)]],
    "audio": "The idling train, doors opening with a soft chime, the sea, the two quiet lines."},
  ], switch=[{"shot": 3, "refs": "refs_s2e01c"}]),
 episode(2, "carriage", "Ep 2: That voice", [HANA, SOTA], WEAR1, CARRIAGE,
  ("midwinter, a few mornings later, about 5:20 a.m., sunrise: the sun is just rising over the sea, flooding the carriage with "
   "low golden light through the windows; warm, quiet, sleepy. MOOD: intimate and quietly funny — a small, secret discovery."),
  ("Hana sits on the LEFT part of the long bench seat facing the camera, holding her phone face-down in both hands on her lap, "
   "one small white wired earbud in her left ear, its thin white cable running down to the phone; her canvas tote beside her. "
   "Sota sits asleep at the RIGHT end of the same bench, a gap of empty seat between them, his head resting against the window "
   "pillar, eyes closed, mouth closed, hands in his parka pockets, headphones around his neck. Golden sunrise light on both."),
  [
   {"prompt": ("One continuous take, the frame never moves; the sea and islands drift slowly past the windows behind them. "
     "[0-3s] Hana sits listening to her earbud, phone face-down in her hands, relaxed, eyes half-closed in the warm light; her "
     "lips stay closed. [3-5s] Her eyes open fully; she goes completely still, listening hard. [5-8s] Very slowly she turns her "
     "head and looks along the bench at the sleeping man at the other end. Sota sleeps on, eyes closed, mouth closed. NOBODY "
     "SPEAKS in this shot."),
    "mute": True, "voiceover": {"text": "…今夜は、ここまで。おやすみなさい。", "at": 0.3, "voice": "Charon",
                                "style": "[warm, low, intimate late-night radio DJ, slightly sleepy]", "gain": 1.4},
    "caption": "\"…That's all for tonight. Good night.\"",
    "caption_parts": [[0.3, 4.6, "\"…That's all for tonight. Good night.\""]],
    "audio": "The soft rhythmic clatter of train wheels, a gentle sway creak, faint tinny radio from her earbud. No voices on screen."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change; the sea drifts slowly past behind them. "
     "NOBODY SPEAKS: both mouths stay closed the whole time. [0-3s] Hana looks down at the phone in her hands, then back at Sota, "
     "her lips pressed together, eyes narrowing in suspicion. [3-6s] She leans a little towards him along the bench, studying his "
     "face. [6-8s] Sota, still asleep, shifts slightly, his head settling against the window pillar again."),
    "mute": True, "voiceover": {"text": "…この声？", "at": 1.0, "voice": "Aoede", "style": "[softly whispering, stunned]", "gain": 1.6},
    "caption": "(…That voice?)", "caption_parts": [[1.0, 6.0, "(…That voice?)"]],
    "audio": "Train wheels, the carriage creaking softly. No voices at all."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change; the scenery outside glides from LEFT to "
     "RIGHT. [0-2s] Hana is still leaning slightly towards Sota, watching him. [2-4s] Sota, fast asleep with his eyes closed, "
     "smiles faintly and mumbles his line in his sleep, SPEAKING ALOUD softly: his lips visibly move in sync with the words, "
     "eyes staying closed. [4-8s] Hana's eyes go wide; she clamps a hand over her mouth to stop herself laughing, her shoulders "
     "shaking silently. Hana makes no sound. Sota sleeps on, mouth closed."),
    "speaker": "Sota (asleep, sleepily mumbling aloud with eyes closed and clearly visible lip movement; saying exactly these words, nothing added; Hana says nothing)",
    "line": "…おやすみなさい…",
    "voiceover": {"text": "おやすみなさい", "at": 2.25, "voice": "Charon", "style": "[sleepy mumble, soft and quick]", "gain": 1.5},
    "caption": "\"…good night…\"", "caption_parts": [[2.1, 4.6, "\"…good night…\""]],
    "audio": "Train wheels, a soft creak, Sota's sleepy mumble, a stifled breath of laughter from Hana."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change; golden light. [0-2s] Hana lowers her hand, "
     "still smiling, and takes the white earbud out of her ear. [2-5s] She looks at the sleeping Sota and whispers to him very "
     "softly, SPEAKING ALOUD, her lips visibly moving in sync with her words; Sota stays asleep, mouth closed. [5-8s] She turns to "
     "face forward with a private, delighted little smile, the sunrise warm on her face. Hold to the last frame."),
    "speaker": "Hana (whispering aloud with clearly visible lip movement; saying exactly these words, nothing added; Sota says nothing)",
    "line": "…おやすみなさい、DJさん。",
    "caption": "\"…Good night, Mr. DJ.\"",
    "caption_parts": [[2.2, 5.6, "\"…Good night, Mr. DJ.\""], [6.2, 7.9, tag(2)]],
    "audio": "Train wheels slowing a little, the carriage creaking, Hana's whisper."},
  ], switch=[{"shot": 1, "refs": "refs_s2e02b"}]),
 episode(3, "bakery", "Ep 3: On air", [HANA], WEAR3, BAKERY,
  ("midwinter, 5:30 a.m., still dark blue outside the small window; inside, the warm orange glow of the oven, a little steam, "
   "flour dust floating in the light. MOOD: cosy, private and funny — she is alone, and the radio is talking about her."),
  ("Hana stands behind the steel worktable facing the camera, both hands pressed into a large ball of pale dough on the "
   "floured table, sleeves pushed up, looking down at her work with a calm, sleepy face. The small cream-coloured radio sits "
   "on the shelf at her right shoulder. She is seen from the waist up, her face large and clear."),
  [
   {"prompt": ("One continuous take, the frame never moves. [0-8s] Hana kneads the dough with steady, practised pushes of the "
     "heels of her hands, flour puffing softly in the warm light; she is half-listening to the little radio on the shelf beside "
     "her, calm and sleepy. At about 5 s her hands slow down and she glances sideways at the radio. Her mouth stays closed: "
     "she does not speak at all. Nobody else is in the room."),
    "mute": True, "voiceover": {"text": "…今朝、始発で、知らない人に、おはようございますって言われまして。", "at": 0.3, "voice": "Charon",
                                "style": "[warm, low, intimate late-night radio DJ, amused, chatting to listeners]", "gain": 1.4},
    "caption": "RADIO: \"This morning on the first train, a stranger said 'good morning' to me.\"",
    "caption_parts": [[0.3, 7.8, "RADIO: \"This morning on the first train,\na stranger said 'good morning' to me.\""]],
    "audio": "The soft thump and slap of dough on steel, the hum of the oven, a faint crackle from the small radio. No human voices."},
   {"prompt": ("Same locked-off view, the framing does not change. [0-2s] Hana's hands stop dead in the dough. [2-5s] She slowly "
     "straightens up and turns her head to stare at the little radio, eyes going wide, her floury hands hovering in the air. "
     "[5-8s] She stays frozen, lips pressed together, a flush creeping into her cheeks. She does not speak at all."),
    "mute": True, "voiceover": {"text": "僕、寝ぼけてて…おやすみなさいって、返しちゃったんです。", "at": 0.4, "voice": "Charon",
                                "style": "[warm, low late-night radio DJ, sheepish, laughing at himself]", "gain": 1.4},
    "caption": "RADIO: \"I was half asleep… so I said 'good night' back.\"",
    "caption_parts": [[0.4, 7.8, "RADIO: \"I was half asleep…\nso I said 'good night' back.\""]],
    "audio": "The oven hum, a faint radio crackle, Hana's small sharp intake of breath. No human voices."},
   {"prompt": ("Same locked-off view, the framing does not change. [0-3s] Hana's hands stop in the dough again and she turns her head to stare at the radio; then she slowly brings both "
     "floury hands up and presses them over her mouth and nose. [3-6s] Above her hands her eyes crinkle: she is smiling hard "
     "behind them, cheeks pink, shoulders lifting with a silent giggle. [6-8s] She turns half away from the radio, embarrassed "
     "and delighted. She makes no sound and does not speak."),
    "mute": True, "voiceover": {"text": "…その人、ちょっと笑ってたな。また、会えるかな。", "at": 0.5, "voice": "Charon",
                                "style": "[warm, low late-night radio DJ, soft and a little shy]", "gain": 1.4},
    "caption": "RADIO: \"She laughed a little. …I hope I see her again.\"",
    "caption_parts": [[0.5, 7.8, "RADIO: \"She laughed a little.\n…I hope I see her again.\""]],
    "audio": "The oven hum, the radio crackle, a muffled breath of laughter. No human voices."},
   {"prompt": ("Same locked-off view, the framing does not change. [0-2s] Hana lowers her hands; there is a faint smudge of flour "
     "on her cheek. She looks at the little radio. [2-5s] She answers it softly, SPEAKING ALOUD, her lips visibly moving in sync "
     "with her words, a small private smile. [5-8s] She turns back to the dough and gives it one firm, happy push with both hands, "
     "still smiling. Hold to the last frame."),
    "speaker": "Hana (speaking aloud softly with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "…会えますよ。明日も、始発で。",
    "caption": "\"You will. Tomorrow, on the first train.\"",
    "caption_parts": [[2.0, 5.6, "\"You will.\nTomorrow, on the first train.\""], [6.2, 7.9, tag(3)]],
    "audio": "The oven hum, Hana's soft voice, the thump of dough on the table."},
  ]),
 episode(4, "booth", "Ep 4: First Train Person", [SOTA], WEAR4, BOOTH,
  ("midwinter, 2:10 a.m.: pitch black outside the small window behind him; inside, only the warm desk lamp and the soft red "
   "glow of the on-air light. MOOD: intimate, late-night, a lonely man talking to the dark, then surprised into joy."),
  ("Sota sits behind the desk facing the camera, over-ear headphones ON his head, leaning towards the microphone on its arm "
   "just in front of his chin (not covering his mouth), holding a small handwritten postcard in his right hand, reading it "
   "with a calm, sleepy, half-smiling face. He is seen from the chest up, his face large and clear."),
  [
   {"prompt": ("One continuous take, the frame never moves. Sota is already holding the postcard up in front of him. [0-4s] From "
     "the very first second he reads into the microphone, SPEAKING ALOUD in a warm, low radio voice: his lips visibly move in "
     "sync with the words. [4-8s] He glances down at the card, a small curious smile, and settles in to read it. Nobody else "
     "is in the room."),
    "speaker": "Sota (speaking aloud on air with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "次のお便り。ラジオネーム、始発の人さん。",
    "revoice": {"texts": ["次のお便り。ラジオネーム、始発の人さん。"], "voice": "Charon",
                "style": "[warm, low, intimate late-night radio DJ, relaxed]", "gain": 1.3},
    "caption": "\"Next message… from 'First Train Person.'\"",
    "caption_parts": [[0.5, 4.4, "\"Next message…\nfrom 'First Train Person.'\""]],
    "audio": "The quiet hum of the booth, the soft rustle of the postcard, Sota's voice close to the microphone."},
   {"prompt": ("Same locked-off view, the framing does not change. [0-6s] Sota reads the postcard aloud into the microphone, "
     "SPEAKING ALOUD, his lips visibly moving in sync with every word, his eyes on the card. [6-8s] He stops, still looking at the "
     "card; his eyebrows rise slowly as the words sink in. His mouth closes."),
    "speaker": "Sota (reading aloud on air with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "五時二分の始発の、DJさんへ。…いびき、かいてますよ。",
    "revoice": {"texts": ["五時二分の始発の、DJさんへ。…いびき、かいてますよ。"], "voice": "Charon",
                "style": "[warm, low late-night radio DJ, reading a listener's postcard aloud]", "gain": 1.3},
    "caption": "\"'To the DJ on the 5:02 first train… you snore.'\"",
    "caption_parts": [[0.6, 6.6, "\"'To the DJ on the 5:02 first train…\nyou snore.'\""]],
    "audio": "The booth hum, Sota's voice, then a beat of total silence."},
   {"prompt": ("Same locked-off view, the framing does not change. [0-2s] Sota's mouth twitches. [2-6s] He bursts out laughing, a "
     "real, helpless laugh, leaning back in his chair and covering his mouth with the back of his hand, shoulders shaking, eyes "
     "squeezed shut. [6-8s] He wipes his eye and tries to compose himself, still grinning. He says no words, only laughter."),
    "mute": False,
    "caption": "(First time he's laughed on air.)", "caption_parts": [[2.4, 6.5, "(The first time he's ever laughed on air.)"]],
    "audio": "Sota's warm, helpless laughter close to the microphone, the chair creaking. No words."},
   {"prompt": ("Same locked-off view, the framing does not change. [0-3s] Still smiling, Sota leans back in to the microphone and "
     "asks, SPEAKING ALOUD, lips visibly moving, sheepish and amused. [3-4s] A short pause; he looks at the postcard. [4-7s] Softly, "
     "SPEAKING ALOUD into the microphone, lips visibly moving, he adds his second line, warm and shy. [7-8s] He smiles at the card. "
     "Hold to the last frame."),
    "speaker": "Sota (speaking aloud on air with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "…俺、いびきかいてます？ — …始発の人。また、明日。",
    "revoice": {"texts": ["…俺、いびきかいてます？", "…始発の人。また、明日。"], "voice": "Charon",
                "style": "[warm, low late-night radio DJ, sheepish, smiling]", "gain": 1.3},
    "caption": "\"…Do I really snore?\"\n\"…First Train Person. See you tomorrow.\"",
    "caption_parts": [[0.7, 3.3, "\"…Do I really snore?\""], [4.2, 7.2, "\"…First Train Person.\nSee you tomorrow.\""], [7.25, 7.95, tag(4)]],
    "audio": "The booth hum, Sota's voice close to the microphone."},
  ]),
 episode(5, "stairs", "Ep 5: Five more minutes", [HANA, SOTA], WEAR5, STAIRS,
  ("midwinter, about 7:00 a.m., sunrise: low golden sun from the left, long soft shadows, cold clear air, their breath faintly "
   "visible, the sky pink and gold. MOOD: tender, sleepy, quietly funny — the first time they've sat together on purpose."),
  ("Hana and Sota sit side by side on the SAME wide stone step, facing the camera, close but not touching, their feet on the "
   "step below. Sota, on the RIGHT, holds a round golden melon pan in both hands with one bite taken out of it. Hana, on the "
   "LEFT, has a small plain brown paper bakery bag on her lap and is watching him with an amused smile. A ginger cat lies "
   "curled up asleep on a step behind them, small in the background."),
  [
   {"prompt": ("One continuous take, the frame never moves. Both already seated as in the reference. [0-3s] Sota takes a big "
     "bite of the melon pan; his eyes widen and he says his line with his mouth half full, SPEAKING ALOUD, his lips visibly moving. "
     "[3-6s] Hana turns to him with a proud little smile and answers, SPEAKING ALOUD, her lips visibly moving in sync. [6-8s] "
     "Sota nods slowly, chewing happily. The cat behind them stays curled up and still."),
    "speaker": "Sota, then Hana (both speaking aloud on camera with clearly visible lip movement; each saying exactly these words, nothing added)",
    "line": "…うまっ。 — でしょ。焼きたて。",
    "revoice": {"texts": ["うまっ！", None], "voice": "Charon", "style": "[low, warm, sleepy voice, genuinely impressed, mouth half full]", "gain": 1.3},
    "caption": "\"…Whoa. That's good.\"\n\"Told you. Fresh out of the oven.\"",
    "caption_parts": [[2.3, 3.2, "\"…Whoa. That's good.\""], [3.3, 6.0, "\"Told you. Fresh out of the oven.\""]],
    "audio": "Morning birds, a distant temple bell, the crunch of melon pan crust, their two quiet lines."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. [0-6s] Sota, holding the melon pan on his "
     "knee, gazes out at the sunrise and talks quietly, SPEAKING ALOUD, his lips visibly moving, his eyelids getting heavier with "
     "every word. Hana listens, watching him, her mouth closed. [6-8s] He blinks slowly, very sleepy. The cat stays still."),
    "speaker": "Sota (speaking aloud with clearly visible lip movement, growing sleepier; saying exactly these words, nothing added; Hana says nothing)",
    "line": "夜の仕事のあとに、朝日って…ちゃんと見たの、久しぶりかも。",
    "revoice": {"texts": ["夜の仕事のあとに、朝日って…ちゃんと見たの、久しぶりかも。"], "voice": "Charon",
                "style": "[low, warm, very sleepy voice, slowing down]", "gain": 1.3},
    "caption": "\"After a night shift… I haven't really watched a sunrise in ages.\"",
    "caption_parts": [[1.1, 6.6, "\"After a night shift…\nI haven't really watched a sunrise in ages.\""]],
    "audio": "Morning birds, the soft wind, Sota's sleepy voice."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. [0-3s] Sota, eyes half closed, murmurs one "
     "more sleepy line, SPEAKING ALOUD softly, his lips moving. [3-7s] Mid-thought his eyes close completely and his head slowly "
     "tips sideways until it comes to rest on Hana's shoulder, the melon pan still in his hands on his lap. [7-8s] Hana freezes, "
     "eyes wide, completely still, lips pressed together. She says nothing."),
    "speaker": "Sota (murmuring aloud sleepily with visible lip movement; saying exactly these words, nothing added; Hana says nothing)",
    "line": "…なんか、あったかくて…",
    "revoice": {"texts": ["…なんか、あったかくて…"], "voice": "Charon", "style": "[almost asleep, soft murmur, trailing off]", "gain": 1.3},
    "caption": "\"…It's kind of… warm…\"", "caption_parts": [[0.8, 3.6, "\"…It's kind of… warm…\""]],
    "audio": "Morning birds, a soft rustle as his head settles, then quiet. No other voices."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. Sota is fast asleep with his head resting on Hana's "
     "shoulder, eyes closed, mouth closed, the melon pan in his lap. [0-3s] Hana, still a little stunned, glances down at him. "
     "[3-6s] Her face softens into a small, warm smile; she carefully settles so he's comfortable and does not move him. [6-8s] She "
     "looks out at the sunrise, smiling, lips closed. Nobody speaks. The cat stays curled up asleep behind them. Hold to the last frame."),
    "mute": True, "voiceover": {"text": "…あと、五分だけ。", "at": 3.6, "voice": "Aoede", "style": "[softly whispering, tender, amused]", "gain": 1.6},
    "caption": "(…Just five more minutes.)",
    "caption_parts": [[3.6, 6.4, "(…Just five more minutes.)"], [6.6, 7.95, tag(5)]],
    "audio": "Morning birds, a distant temple bell, soft wind. No voices at all."},
  ], switch=[{"shot": 3, "refs": "refs_s2e05b"}]),
 episode(6, "ferry", "Ep 6: Easier with a microphone", [HANA, SOTA, SAKI, REN], WEAR6, FERRY,
  ("midwinter, about 7:30 a.m., just after sunrise: low golden sun from the left, glittering calm sea, cold bright air, their "
   "breath faintly visible. MOOD: warm, honest and gently funny — the moment he realises he is talking to her easily."),
  ("Hana and Sota sit side by side on the wooden bench in the foreground, facing the camera, close but not touching: Hana on "
   "the LEFT, Sota on the RIGHT, both seen from the waist up, faces large and clear. Far behind them on the RIGHT, small in "
   "the background at the railing, Saki and Ren stand side by side looking out at the sea, seen in profile, quiet and still."),
  [
   {"prompt": ("One continuous take, the frame never moves. Both already seated. [0-4s] From the very first second Hana turns "
     "to Sota and asks her question, SPEAKING ALOUD, her lips visibly moving in sync with her words; Sota looks out at the sea. "
     "[4-8s] Sota thinks, glancing down at his hands, a small shy smile, saying nothing yet. Far behind them Saki and Ren stand "
     "quietly at the railing in profile and never speak."),
    "speaker": "Hana only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; nobody else speaks)",
    "line": "どうして、夜の仕事なんですか？",
    "caption": "\"Why do you work nights?\"", "caption_parts": [[0.3, 4.0, "\"Why do you work nights?\""]],
    "audio": "The low hum of the ferry engine, gentle waves against the hull, a gull far away, Hana's voice. No other voices."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-6s] Sota answers, SPEAKING ALOUD, his lips visibly "
     "moving in sync with his words, looking out at the sea rather than at her, a little embarrassed. Hana listens, watching him, "
     "her mouth closed. [6-8s] He shrugs slightly. Saki and Ren stay quietly at the railing far behind, never speaking."),
    "speaker": "Sota only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; nobody else speaks)",
    "line": "マイクの方が、楽なんです。…人と話すより。",
    "revoice": {"texts": ["マイクの方が、楽なんです。…人と話すより。"], "voice": "Charon", "style": "[low, warm, shy, a little embarrassed]", "gain": 1.3},
    "caption": "\"A microphone's easier. …Than talking to people.\"",
    "caption_parts": [[0.8, 5.6, "\"A microphone's easier.\n…Than talking to people.\""]],
    "audio": "Ferry engine hum, waves, Sota's quiet voice. No other voices."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-2s] Hana tilts her head and smiles at him. [2-5s] "
     "She says her line, SPEAKING ALOUD, her lips visibly moving, teasing and gentle. [5-8s] Sota freezes, then slowly turns to "
     "look at her, eyes widening as it sinks in, his mouth closed. Saki and Ren stay quietly at the railing far behind."),
    "speaker": "Hana only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; nobody else speaks)",
    "line": "…今、わたしと話してますけど。",
    "caption": "\"…You're talking to me right now, though.\"", "caption_parts": [[2.0, 5.6, "\"…You're talking to me right now, though.\""]],
    "audio": "Ferry engine hum, waves, Hana's voice. No other voices."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-3s] Sota, looking at Hana, breaks into a shy, "
     "surprised laugh and says his line, SPEAKING ALOUD, his lips visibly moving. [3-6s] Hana laughs softly too, silently; they "
     "look at each other. [6-8s] Both turn to look out at the bright sea, smiling. Far behind them, Saki glances over at the "
     "young couple and smiles at Ren. Hold to the last frame."),
    "speaker": "Sota only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; nobody else speaks)",
    "line": "…ほんとだ。",
    "revoice": {"texts": ["…ほんとだ。"], "voice": "Charon", "style": "[low, warm, surprised, starting to laugh]", "gain": 1.3},
    "caption": "\"…You're right.\"", "caption_parts": [[1.3, 3.4, "\"…You're right.\""], [6.6, 7.95, tag(6)]],
    "audio": "Ferry engine hum, waves, Sota's soft laugh and voice, a gull."},
  ]),
 episode(7, "arcade", "Ep 7: In daylight", [HANA, SOTA], WEAR7, ARCADE,
  ("midwinter, a rainy Sunday around noon: soft, even grey daylight, steady rain pouring outside, the arcade dry and quiet, "
   "wet reflections on the tiles. MOOD: awkward, funny and sweet — two dawn people who have never seen each other in daylight."),
  ("Hana and Sota stand side by side under the arcade roof, facing the camera, a small gap between them, both seen from the "
   "waist up, faces large and clear: Hana on the LEFT holding a closed, dripping clear plastic umbrella; Sota on the RIGHT, "
   "hands in his parka pockets, looking unusually wide awake. Behind them, outside the arcade entrance, heavy rain falls "
   "on a bright grey street."),
  [
   {"prompt": ("One continuous take, the frame never moves. Both already standing as in the reference. [0-3s] From the very "
     "first second Sota looks at Hana, blinks in surprise at seeing her in daylight, and says his line, SPEAKING ALOUD, his "
     "lips visibly moving in sync. [3-5s] Hana answers briefly, SPEAKING ALOUD, her lips visibly moving, a shy little laugh. "
     "[5-8s] They both look away, awkward, then glance back. Rain pours behind them."),
    "speaker": "Sota, then Hana (both speaking aloud on camera with clearly visible lip movement; each saying exactly these words, nothing added)",
    "line": "…明るいところで会うの、初めてですね。 — …ですね。",
    "revoice": {"texts": ["…明るいところで会うの、初めてですね。", None], "voice": "Charon", "style": "[low, warm, shy, a little surprised]", "gain": 1.3},
    "caption": "\"…First time we've met in daylight.\"\n\"…Yeah.\"",
    "caption_parts": [[0.7, 3.3, "\"…First time we've met in daylight.\""], [3.4, 5.0, "\"…Yeah.\""]],
    "audio": "Heavy rain on the arcade roof and the street outside, water dripping from the umbrella, their two quiet lines."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-3s] Hana looks him up and down and says her line, "
     "SPEAKING ALOUD, her lips visibly moving, amused. [3-7s] Sota rubs the back of his neck and answers, SPEAKING ALOUD, his "
     "lips visibly moving, deadpan. [7-8s] Hana laughs silently, covering her mouth with her free hand."),
    "speaker": "Hana, then Sota (both speaking aloud on camera with clearly visible lip movement; each saying exactly these words, nothing added)",
    "line": "起きてるの、初めて見ました。 — 起きてる俺、レアですよ。",
    "revoice": {"texts": [None, "起きてる俺、レアですよ。"], "voice": "Charon", "style": "[low, warm, deadpan, dry humour]", "gain": 1.3},
    "caption": "\"I've never seen you awake.\"\n\"Awake me is pretty rare.\"",
    "caption_parts": [[1.1, 3.6, "\"I've never seen you awake.\""], [5.2, 7.9, "\"Awake me is pretty rare.\""]],
    "audio": "Rain on the roof, their voices, a soft laugh."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-2s] Hana stops laughing, takes a breath and looks "
     "down at her umbrella, suddenly nervous. [2-6s] She looks up at him and says her line, SPEAKING ALOUD, her lips visibly "
     "moving, quietly and bravely. [6-8s] Sota goes completely still, staring at her, his mouth closed."),
    "speaker": "Hana only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; Sota says nothing)",
    "line": "…あの。「始発の人」、わたしです。",
    "caption": "\"…Um. 'First Train Person'… that's me.\"",
    "caption_parts": [[0.6, 5.8, "\"…Um. 'First Train Person'…\nthat's me.\""]],
    "audio": "Rain on the roof, Hana's quiet voice, then only rain."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-3s] Sota, stunned, slowly asks his question, "
     "SPEAKING ALOUD, his lips visibly moving. [3-5s] Hana nods firmly and answers, SPEAKING ALOUD, her lips visibly moving, "
     "trying not to laugh. [5-8s] Sota covers his face with one hand, embarrassed, and both of them burst out laughing. Hold "
     "to the last frame."),
    "speaker": "Sota, then Hana (both speaking aloud on camera with clearly visible lip movement; each saying exactly these words, nothing added)",
    "line": "…いびき、ほんとに？ — かいてました。",
    "revoice": {"texts": ["…いびき、ほんとに？", None], "voice": "Charon", "style": "[low, warm, stunned, embarrassed]", "gain": 1.3},
    "caption": "\"…I really snore?\"\n\"You really do.\"",
    "caption_parts": [[0.4, 2.6, "\"…I really snore?\""], [3.3, 5.6, "\"You really do.\""], [6.6, 7.95, tag(7)]],
    "audio": "Rain on the roof, their voices, shared laughter."},
  ]),
 episode(8, "storefront", "Ep 8: You should go", [HANA, SOTA], WEAR8, STOREFRONT,
  ("late winter, about 7:15 a.m., just before opening: soft blue-grey morning light through the shop window mixing with the "
   "warm glow of the bakery lights, shelves full of fresh golden bread. MOOD: bittersweet — good news that feels like a goodbye."),
  ("Hana and Sota stand side by side in front of the wooden bread shelves, facing the camera, a small gap between them, both "
   "seen from the waist up, faces large and clear: Hana on the LEFT holding ONE plain white envelope (no writing, no logo) in "
   "both hands at her chest; Sota on the RIGHT, hands in his parka pockets, looking at her."),
  [
   {"prompt": ("One continuous take, the frame never moves. Both already standing as in the reference. [0-4s] From the very "
     "first second Hana looks at the envelope and tells him her news, SPEAKING ALOUD, her lips visibly moving in sync, nervous "
     "and quiet. [4-8s] Sota's eyebrows rise; he looks from the envelope to her face, surprised, his mouth closed."),
    "speaker": "Hana only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; Sota says nothing)",
    "line": "東京のパン屋さんから、声がかかったんです。",
    "caption": "\"A bakery in Tokyo… offered me a job.\"",
    "caption_parts": [[0.2, 4.2, "\"A bakery in Tokyo…\noffered me a job.\""]],
    "audio": "The soft hum of the bakery fridge, a quiet clock, Hana's voice. No other voices."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-3s] Sota breaks into a warm, genuine smile and says "
     "his line, SPEAKING ALOUD, his lips visibly moving. [3-6s] Hana looks down at the envelope and answers with one hesitant "
     "word, SPEAKING ALOUD, her lips visibly moving. [6-8s] She stays looking down, unsure, holding the envelope tighter."),
    "speaker": "Sota, then Hana (both speaking aloud on camera with clearly visible lip movement; each saying exactly these words, nothing added)",
    "line": "…すごいじゃないですか。 — でも…",
    "revoice": {"texts": ["…すごいじゃないですか。", None], "voice": "Charon", "style": "[low, warm, genuinely happy for her]", "gain": 1.3},
    "caption": "\"…That's amazing.\"\n\"But…\"",
    "caption_parts": [[0.7, 3.4, "\"…That's amazing.\""], [4.8, 6.6, "\"But…\""]],
    "audio": "Fridge hum, their two quiet lines."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-2s] Sota looks at her steadily, his smile kind. "
     "[2-5s] He says his line firmly and gently, SPEAKING ALOUD, his lips visibly moving in sync. [5-8s] Hana slowly lifts her "
     "eyes to him; her lips press together, her eyes glistening slightly. She says nothing."),
    "speaker": "Sota only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; Hana says nothing)",
    "line": "行くべきです。絶対。",
    "revoice": {"texts": ["行くべきです。絶対。"], "voice": "Charon", "style": "[low, warm, firm and kind, hiding his own feelings]", "gain": 1.3},
    "caption": "\"You should go. Definitely.\"", "caption_parts": [[2.2, 5.2, "\"You should go. Definitely.\""]],
    "audio": "Fridge hum, a quiet clock, Sota's voice. No other voices."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. NOBODY SPEAKS: both mouths stay closed. [0-3s] Hana "
     "forces a small smile and nods, lips pressed together. [3-6s] Sota looks away towards the window, his smile slowly fading. "
     "[6-8s] Both stand in silence side by side, not looking at each other. Hold to the last frame."),
    "mute": True, "voiceover": {"text": "…止めて、ほしかったのに。", "at": 2.4, "voice": "Aoede", "style": "[barely audible whisper, close to the mic, sad]", "gain": 1.6},
    "caption": "(…I wanted you to stop me.)",
    "caption_parts": [[2.4, 6.2, "(…I wanted you to stop me.)"], [6.6, 7.95, tag(8)]],
    "audio": "Fridge hum, a quiet clock ticking. No voices at all."},
  ]),
 episode(9, "rooftop", "Ep 9: The last song", [HANA, SOTA], WEAR9, ROOFTOP,
  ("early spring, about 1:00 a.m., a clear cold night: the harbour town's lights glitter below, a few stars, a warm glow "
   "from the small radio's dial and a single rooftop lamp. MOOD: tender, bittersweet, quiet — the night before she leaves."),
  ("Hana and Sota sit side by side on a low wooden bench on the rooftop, facing the camera, close but not touching: Hana on "
   "the LEFT, Sota on the RIGHT, both seen from the waist up, faces large and clear. Between them on the bench sits ONE small "
   "old cream-coloured portable radio with a glowing dial (no text, no logo). Behind them a low railing and the night-time "
   "harbour town lights."),
  [
   {"prompt": ("One continuous take, the frame never moves. Both already seated as in the reference. NOBODY ON SCREEN SPEAKS: "
     "both mouths stay closed. [0-4s] They sit quietly listening to the little radio between them. [4-8s] Hana's face changes; "
     "she turns sharply to look at Sota, surprised and hurt. Sota keeps looking straight ahead at the town lights."),
    "mute": True, "voiceover": {"text": "…今夜で、この番組は、最終回です。", "at": 0.2, "voice": "Charon",
                                "style": "[warm, low, intimate late-night radio DJ, calm, a little wistful]", "gain": 1.4},
    "caption": "RADIO: \"…Tonight is the final episode of this show.\"",
    "caption_parts": [[0.2, 4.6, "RADIO: \"…Tonight is the final episode\nof this show.\""]],
    "audio": "A faint night breeze, distant harbour sounds, a soft crackle from the little radio. No voices on screen."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. [0-3s] Hana, still looking at him, asks "
     "her question, SPEAKING ALOUD, her lips visibly moving in sync. [3-7s] Sota, eyes on the town lights, answers simply, "
     "SPEAKING ALOUD, his lips visibly moving, a small calm smile. [7-8s] Hana stares at him, lips pressed together."),
    "speaker": "Hana, then Sota (both speaking aloud on camera with clearly visible lip movement; each saying exactly these words, nothing added)",
    "line": "最終回って…どうして？ — …夜は、もういいかなって。",
    "caption": "\"The final episode… why?\"\n\"…I think I'm done with nights.\"",
    "caption_parts": [[0.5, 3.4, "\"The final episode… why?\""], [4.8, 7.4, "\"…I think I'm done with nights.\""]],
    "audio": "Night breeze, the radio's soft hiss, their two quiet voices."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. NOBODY ON SCREEN SPEAKS: both mouths stay "
     "closed. [0-4s] They both look down at the little radio between them as it speaks. [4-8s] Hana slowly lifts her eyes to "
     "Sota, her eyes glistening; he keeps looking at the radio, a gentle, sad smile."),
    "mute": True, "voiceover": {"text": "最後の一曲です。…始発で行く人へ。", "at": 0.3, "voice": "Charon",
                                "style": "[warm, low, intimate late-night radio DJ, gentle and tender]", "gain": 1.4},
    "caption": "RADIO: \"One last song. …For the one leaving on the first train.\"",
    "caption_parts": [[0.3, 5.0, "RADIO: \"One last song.\n…For the one leaving on the first train.\""]],
    "audio": "Night breeze, the radio's hiss as a song begins to fade in. No voices on screen."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. [0-3s] Sota turns to Hana with a soft, "
     "brave smile and says his line, SPEAKING ALOUD, his lips visibly moving. [3-8s] Hana's lips press together; she smiles "
     "through tears and slowly leans her head against his shoulder; he stays still. Nobody else speaks. Hold to the last frame."),
    "speaker": "Sota only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; Hana says nothing)",
    "line": "…いってらっしゃい。",
    "voiceover": {"text": "…ずるいよ。", "at": 4.4, "voice": "Aoede", "style": "[barely audible whisper, close to the mic, sad]", "gain": 1.6},
    "caption": "\"…Have a safe trip.\"",
    "caption_parts": [[0.3, 3.0, "\"…Have a safe trip.\""], [4.4, 6.4, "(…That's not fair.)"], [6.6, 7.95, tag(9)]],
    "audio": "Night breeze, the faint song from the radio, Sota's soft voice."},
  ], switch=[{"shot": 4, "refs": "refs_s2e09b"}]),

 episode(10, "platform", "Final episode: Good morning", [HANA, SOTA], WEAR10, SEASIDE,
  ("early spring, 4:58 a.m., the same little station as the first morning but the dawn is softer and lighter: a wide band "
   "of pale peach and pink over the sea, a small cherry tree in pale-pink bloom at the far LEFT edge of the platform, a few "
   "petals drifting slowly through the amber lamplight. The platform is otherwise completely EMPTY: no other people, no "
   "passers-by, nobody at the edges of the frame, ever. MOOD: hushed, hopeful, then quietly joyful — the last morning, and "
   "the first."),
  ("Hana sits ALONE on the LEFT end of the bench facing the camera, her canvas tote on her lap, both hands on it; a small "
   "plain dark-grey hard-shell suitcase (no logo, no tags) stands upright on the ground at the left end of the bench beside "
   "her. The RIGHT half of the bench is completely EMPTY. She looks a little sad, eyes lowered. Pale dawn light and the amber "
   "lamp on her face."),
  [
   {"prompt": ("One continuous take, the frame never moves. Hana sits alone as in the reference; the right half of the bench "
     "stays empty. NOBODY SPEAKS: her mouth stays closed the whole time. [0-3s] Hana slowly turns her head to look at the "
     "empty seat beside her, her eyes lingering there. [3-5s] She lowers her eyes to her hands on the tote, a small, sad, "
     "resigned breath; a cherry petal drifts slowly past her. [5-6.5s] She lifts her gaze to the sea and the dawn, holding "
     "back tears. [6.5-8s] She hears footsteps and slowly turns her head towards the RIGHT edge of the frame, eyes widening."),
    "mute": True, "voiceover": {"text": "…来なかったな。", "at": 1.6, "voice": "Aoede",
                                "style": "[barely audible whisper, close to the mic, sad]", "gain": 1.6},
    "caption": "(…He didn't come.)", "caption_parts": [[1.6, 5.4, "(…He didn't come.)"]],
    "audio": "Soft waves on the shore, birdsong starting, a faint lamp buzz, then hurried footsteps on concrete from the right at about 6 s. No voices at all."},
   {"prompt": ("Same locked-off frontal view, the framing does not change. [0-3s] Sota (exactly the man in the portrait reference) "
     "hurries in from the RIGHT edge of the frame, a little out of breath, a dark-navy canvas duffel bag over his shoulder, "
     "and sits down on the RIGHT end of the bench, setting the bag down at his feet. From the very first frame Hana is "
     "already looking towards the RIGHT edge of the frame where the footsteps come from, exactly as in the start frame — "
     "her head stays turned to the right, following him as he walks in and sits; she never faces the camera. She stares at "
     "him, frozen, her mouth closed. [3-8s] Sota, bright-eyed and awake for once, turns to her with a shy smile and greets her, SPEAKING ALOUD, his "
     "lips visibly moving in sync with the words. Hana keeps staring, lips pressed together, eyes filling."),
    "speaker": "Sota only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; Hana says nothing)",
    "line": "…おはようございます。",
    "caption": "\"…Good morning.\"", "caption_parts": [[4.3, 7.4, "\"…Good morning.\""]],
    "audio": "Footsteps, a bag set down, soft waves, Sota's slightly breathless voice. No other voices."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. [0-3s] Hana looks down at the duffel "
     "bag at his feet, then back at his face and asks, SPEAKING ALOUD, her lips visibly moving, her voice catching. [3-8s] "
     "Sota answers with a small, sure smile, SPEAKING ALOUD, his lips visibly moving in sync. Hana covers her mouth with one "
     "hand, laughing and crying at once."),
    "speaker": "Hana, then Sota (both speaking aloud on camera with clearly visible lip movement; each saying exactly these words, nothing added)",
    "line": "その荷物…？ — 今日からは、朝の人になります。",
    "caption": "\"That bag…?\"\n\"From today, I'm a morning person.\"",
    "caption_parts": [[1.2, 3.2, "\"That bag…?\""], [3.4, 6.6, "\"From today… I'm a morning person.\""]],
    "audio": "Soft waves, birdsong, the distant railway-crossing bell starting, their two quiet voices."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. [0-3s] Behind them, the short old "
     "cream-and-orange two-car local train SLOWLY rolls in along the track right behind the bench, gently braking, its windows "
     "glowing warm, exactly like the train in the reference image. ALL ITS DOORS STAY FIRMLY SHUT for the WHOLE shot — closed "
     "doors, no openings. It comes to a FULL STOP directly behind them at about 3 s, exactly as in the reference image, and "
     "then stays COMPLETELY STILL in frame until the last frame — it does not drive on or leave. Nothing passes in front "
     "of the people. [0-2s] Hana wipes her eyes and glances back at the arriving train. [2-5s] She smiles at Sota and tells "
     "him gently, SPEAKING ALOUD, her lips visibly moving in sync. [5-7s] Sota laughs softly and holds out his hand to her, "
     "palm up. [7-8s] She puts her hand in his; they smile at each other. Petals drift through the warm light. Hold to the "
     "last frame."),
    "speaker": "Hana only (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added; Sota says nothing)",
    "line": "電車、来ましたよ。",
    "caption": "\"The train's here.\"",
    "caption_parts": [[2.8, 5.2, "\"The train's here.\""], [5.6, 7.95, tag(10)]],
    "audio": "Train wheels approaching and slowing, a soft brake hiss as it stops at about 3 s, then the quiet idling train, waves, birdsong, Hana's warm voice. No other voices."},
  ], switch=[{"shot": 2, "refs": "refs_s2e10f"}, {"shot": 3, "refs": "refs_s2e10g"}, {"shot": 4, "refs": "refs_s2e10h"}]),
]

HOOKS = {1: "She's starting her day.\nHe's ending his.", 2: "Her favourite night-radio DJ…\nsounds very familiar.", 3: "The radio DJ is talking about her…\nand he has no idea.", 4: "She wrote to his radio show.\nAnonymously.", 5: "She brought him breakfast.\nHe fell asleep on her.", 6: "He only talks to strangers on the radio.\nUntil her.", 7: "She finally tells him\nwho wrote that postcard.", 8: "Her dream job is in Tokyo.\nHe told her to go.", 9: "His last show.\nHis last song… for her.", 10: "The first train to Tokyo.\nShe thought she'd ride it alone."}
MUSIC_OVERRIDE = {2: ("Light, curious and gently comic: celesta / music-box melody over soft pizzicato strings and a little "
                      "glockenspiel, around 90 BPM, a tiptoeing 'small secret discovery' feeling, warm and sweet, never silly.", 0.24),
                  3: ("Playful jazz-café trio at low volume: brushed drums, walking upright bass, light piano comping with a cheeky little "
                      "melody, around 95 BPM, warm and charming, a secret being told.", 0.30),
                  4: ("Soft, nostalgic Japanese 1980s city-pop instrumental at low energy, like late-night radio: mellow electric piano, "
                      "smooth fretless bass, light clean guitar chords, gentle drum machine, around 85 BPM, warm and dreamy.", 0.30),
                  5: ("Soft koto and felt piano duet with a faint string pad, unhurried and warm, around 66 BPM, a quiet hillside temple at "
                      "dawn, tender and hopeful.", 0.30),
                  6: ("Soft dreamy synth-pop instrumental: shimmering pads, gentle clean guitar arpeggios, light drum machine, around "
                      "90 BPM, sunlit, airy and youthful.", 0.30),
                  7: ("Mellow Japanese city-pop instrumental for a rainy afternoon: electric piano, soft slap bass, clean guitar, "
                      "light drums, around 88 BPM, warm and a little playful.", 0.30),
                  8: ("Soft, sad lo-fi: muted Rhodes chords, gentle tape hiss, slow quiet drums, around 68 BPM, a quiet morning that "
                      "just changed everything.", 0.30),
                  9: ("Slow Japanese 1980s city-pop ballad instrumental, like the last song on a late-night radio show: mellow "
                      "electric piano, soft fretless bass, gentle drum machine, around 72 BPM, nostalgic and tender.", 0.30),
                  10: ("Slow, heartfelt Japanese city-pop ballad instrumental that builds: dreamy electric piano and soft synth pads at "
                       "first, then gentle drums and a warm bass line join, around 76 BPM, nostalgic, tender, then hopeful.", 0.30)}
# Per-episode score (user, 8 Nov): every episode gets music that fits its mood. Put 3-4 candidate styles here,
# queue `refs musicopts episodes/<ep>.json`, let the user pick, then copy music_options/opt_<k>.mp3 to <ep>_music.mp3
# and record the pick in MUSIC_OVERRIDE.
MUSIC_OPTIONS = {3: {
 "A_acoustic": "Warm, bright acoustic guitar and soft ukulele with light hand percussion, around 85 BPM, cosy early-morning bakery, "
               "gently happy and a little bashful.",
 "B_jazzcafe": "Playful jazz-café trio at low volume: brushed drums, walking upright bass, light piano comping with a cheeky little "
               "melody, around 95 BPM, warm and charming, a secret being told.",
 "C_musicbox": "Light, curious and gently comic: celesta / music-box melody over soft pizzicato strings and a little glockenspiel, "
               "around 90 BPM, a tiptoeing 'small secret discovery' feeling, warm and sweet, never silly.",
 "D_piano": "Tender solo felt piano, close and intimate, slowly blooming into a warm, hopeful melody with a soft string pad, "
            "around 68 BPM, the feeling of a quiet heart-flutter at dawn."},
 4: {
 "A_lofi": "Late-night lo-fi: soft Rhodes chords, gentle vinyl crackle, slow lazy boom-bap drums, round warm bass, around 70 BPM, "
           "a lonely 2 a.m. radio booth that slowly warms up.",
 "B_citypop": "Soft, nostalgic Japanese 1980s city-pop instrumental at low energy, like late-night radio: mellow electric piano, smooth "
              "fretless bass, light clean guitar chords, gentle drum machine, around 85 BPM, warm and dreamy.",
 "C_jazzpiano": "Late-night jazz piano trio, very soft: brushed drums, upright bass, a gentle swinging piano melody that turns "
                "playful and warm, around 80 BPM, smoky booth after midnight.",
 "D_guitar": "Warm, sparse electric guitar with soft reverb and a quiet pad, slow and intimate, around 65 BPM, then a small "
             "brightening lift, like someone smiling alone at 2 a.m."},
 5: {
 "A_lullaby": "Gentle acoustic guitar lullaby with soft glockenspiel, slow and warm, around 64 BPM, sleepy and tender like a "
              "sunrise nap, a small smile in it.",
 "B_koto": "Soft koto and felt piano duet with a faint string pad, unhurried and warm, around 66 BPM, a quiet hillside temple at "
           "dawn, tender and hopeful.",
 "C_strings": "Delicate chamber strings and harp in a slow, swaying waltz, around 70 BPM, warm golden morning light, tender with "
              "a hint of playfulness.",
 "D_ukulele": "Light fingerpicked ukulele and soft whistling-like flute melody, gently comic and cosy, around 80 BPM, sweet "
              "and a little shy."},
 6: {
 "A_folk": "Warm acoustic folk guitar with soft mandolin and a light shaker, around 88 BPM, a bright seaside morning crossing, "
           "honest, open and gently happy.",
 "B_pianocello": "Hopeful felt piano with a warm cello line, slowly opening up like the sun on the water, around 72 BPM, tender "
                 "and sincere, a quiet breakthrough.",
 "C_dreampop": "Soft dreamy synth-pop instrumental: shimmering pads, gentle clean guitar arpeggios, light drum machine, around "
               "90 BPM, sunlit, airy and youthful.",
 "D_waltz": "Light accordion and acoustic guitar in a gentle sea-breeze waltz, around 100 BPM, warm, a little playful and "
            "nostalgic, a small ferry on a calm sea."},
 7: {
 "A_pizzicato": "Playful rom-com pizzicato strings with light woodwinds and a bouncy upright bass, around 100 BPM, awkward, "
                "funny and sweet, a small confession.",
 "B_rainguitar": "Soft indie acoustic guitar and light piano with gentle rain-day warmth, around 82 BPM, shy and hopeful.",
 "C_citypoprain": "Mellow Japanese city-pop instrumental for a rainy afternoon: electric piano, soft slap bass, clean guitar, "
                  "light drums, around 88 BPM, warm and a little playful.",
 "D_pianorain": "Gentle felt piano with a soft celesta sparkle, playful then warm, around 76 BPM, a heart skipping a beat on a "
                "rainy day."},
 8: {
 "A_piano": "Melancholy solo felt piano, slow and intimate, around 64 BPM, bittersweet: happy news that feels like a goodbye.",
 "B_strings": "Bittersweet chamber strings, a slow cello melody over soft violins, around 62 BPM, tender and aching.",
 "C_guitar": "Wistful fingerpicked acoustic guitar with a soft pad, around 70 BPM, warm but sad, holding back tears.",
 "D_lofi": "Soft, sad lo-fi: muted Rhodes chords, gentle tape hiss, slow quiet drums, around 68 BPM, a quiet morning that "
           "just changed everything."},
 9: {
 "A_piano": "Tender night piano ballad, slow and intimate, around 62 BPM, the last night before a goodbye, warm and aching.",
 "B_acoustic": "Soft fingerpicked acoustic guitar with a faint string pad under city lights at night, around 66 BPM, bittersweet "
               "and loving.",
 "C_strings": "Slow cinematic strings swelling gently over soft piano, around 60 BPM, a starry rooftop goodbye, emotional but restrained.",
 "D_citypopballad": "Slow Japanese 1980s city-pop ballad instrumental, like the last song on a late-night radio show: mellow "
                    "electric piano, soft fretless bass, gentle drum machine, around 72 BPM, nostalgic and tender."},
 10: {
 "I_plasticlove": "Classic 1980s Japanese city-pop instrumental, golden-era style: "
                  "lush layered electric pianos, tight funky bass, clean guitar cutting, a gentle four-on-the-floor groove, "
                  "warm horn section swells, around 92 BPM, glossy, nostalgic and romantic.",
 "J_nightdrive": "Dreamy, late-80s Japanese city-pop instrumental: glittering DX7 electric piano, gated-reverb drums, a "
                 "melodic fretless bass and a soft synth-brass melody, around 84 BPM, wistful, soft-focus, like neon "
                 "fading into dawn.",
 "K_aor": "Smooth AOR-flavoured Japanese city-pop ballad: clean chorus-guitar arpeggios, warm Rhodes, a soft string pad, "
          "melodic bass and laid-back drums, a lyrical guitar lead in the second half, around 74 BPM, tender and cinematic.",
 "L_breeze": "Light, airy Japanese resort-pop / city-pop instrumental by the sea: marimba and vibraphone accents, bright "
             "electric piano, bouncy bass, soft shaker and drums, a sweet flute-and-sax melody, around 96 BPM, hopeful, "
             "spring morning, a fresh start."}}
S.hooks.update(HOOKS)
S.music_options.update(MUSIC_OPTIONS)
S.music_override.update(MUSIC_OVERRIDE)
# Season 2 is finished (9 Nov): every episode is locked to the JSON its final was rendered from.
# Ep 6 was also hand-edited after generation. To change an episode again, remove its lock line first.
for _n in range(1, 11):
    S.lock(_n)
S.lock(6, "output/lasttrain_s2e06_ferry/episode_locked_v6.json")

if __name__ == "__main__":
    S.main()
