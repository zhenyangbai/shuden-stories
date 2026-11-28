"""Season 1 — 終電 The Last Train (Saki & Ren). Frozen: kept as it was when the season shipped.
Writes episodes/lasttrain_s1eNN_*.json:  python3 seasons/s1_last_train.py
"""
import json, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SAKI = ("SAKI (matches the reference photos of the woman): a Japanese woman of about 28, an office worker; a soft, chin-length "
        "dark-brown bob with wispy curtain bangs, large expressive dark eyes, a tiny mole under her left eye, a gentle oval face, "
        "cheeks easily flushed by the cold; warm, a little shy, quick to smile. Voice: soft, quiet and a little hesitant.")
REN = ("REN (matches the reference photos of the man): a Japanese man of about 30, a barista; slightly longer black hair tucked "
       "behind his ears, thin round gold-wire glasses that he ALWAYS wears in every shot, a soft beard shadow, thoughtful eyes "
       "with a hint of sadness and a small warm smile. Voice: low, calm and warm, few words.")
MIO = ("MIO (matches the reference photos of the long-haired woman): a Japanese woman of about 30, Ren's ex; long, glossy, "
       "wavy chestnut-brown hair worn loose over one shoulder, bold red lipstick, sharp elegant features, a thin gold necklace; "
       "confident, polished and a little cool, with a hint of sadness in her eyes. Voice: cool, poised, slightly teasing.")
LOOK = ("Photorealistic live-action Japanese TV drama, indistinguishable from real footage: shot on a digital cinema camera "
        "with a vintage 35mm prime lens at a wide aperture. Natural skin with pores and subtle imperfections, individual hair "
        "strands, real fabric texture and weight, the look of Kodak Portra 400 film: soft organic grain, gentle halation around "
        "lights, a WARM colour grade — amber and honey lamplight, warm natural skin tones, deep soft shadows with only a hint of "
        "teal — intimate and nostalgic, never cold or clinical; shallow depth of field with creamy bokeh. Naturalistic, understated acting in the style of quiet Japanese independent cinema: small glances, breathing, "
        "blinking, hesitations, nothing theatrical. Real-world physics: people have weight, feet stay planted, bodies settle "
        "into seats, hands hold objects firmly, nothing passes through anything. LOCKED-OFF CAMERA: the frame never moves. "
        "Vertical 9:16 framing. All characters are fictional adults. No readable text anywhere: no signs, posters, menus, "
        "labels, logos, numbers, screens with writing or clock faces — any signage or packaging is soft, blurred and unreadable. ")
MUSIC = ("Sparse, tender solo piano with soft room reverb, slow and melancholic like a Japanese TV drama theme, around "
         "70 BPM, a few gentle notes with long pauses. {extra}")
KEEP = " Keep every character's face, hair, age and outfit IDENTICAL in every shot."
INNER = "{who}'s INNER VOICE (voice-over, lips stay closed)"


def episode(n, slug, title, people, wear, place, season, ref, shots, music_extra="", switch=None, trim_end=0):
    ep = {"title": f"The Last Train — {title}", "resolution": "720p",
          "film": "quiet, romantic Japanese live-action TV drama",
          "refs": f"refs_s1e{n:02d}", "voice": True, "captions": True,
          "character": " ".join(people) + " " + wear + KEEP,
          "style": LOOK + "LOCATION (everything happens here): " + place + " SEASON: " + season,
          "music": MUSIC.format(extra=music_extra).strip(),
          "ref_prompt": ref, "shots": shots}
    if switch:
        ep["refs_switch"] = switch
    if trim_end:
        ep["trim_end"] = trim_end
    return f"lasttrain_s1e{n:02d}_{slug}", ep


def title_cap(n, label):
    return f"THE LAST TRAIN\nEp {n} · {label}" if n < 10 else f"THE LAST TRAIN\nFinal episode · {label}"


PLATFORM = ("a small, empty open-air suburban train platform late at night. The railway tracks run along the LEFT side "
            "of the frame. A single long wooden bench with a green metal frame sits in the middle ground, facing the "
            "tracks. Behind the bench on the right stands a softly glowing drinks vending machine. In the back right, a "
            "staircase leads down off the platform. Cold white fluorescent lights hang from the platform roof; a cherry "
            "tree beyond the fence. FIXED CAMERA: the same medium-wide view from the far end of the platform at eye level, "
            "the bench in the centre, people on the bench seen in three-quarter profile as they face the tracks.")

PLATFORM1 = ("a small, old country-style suburban station past midnight, full of character: a weathered wooden platform canopy "
             "on painted iron posts, hanging old-fashioned lamps with warm amber sodium light pooling on the worn concrete, a few "
             "potted plants and a little wooden notice board (blank, no writing) against a post. An old wooden bench — worn, "
             "honey-coloured wooden slats with a low slatted backrest and simple dark-green iron armrests at each end — runs "
             "ACROSS the frame from left to right in the middle ground, with the railway tracks behind it. People sit ON its flat "
             "seat in front of the backrest, facing the camera, feet on the ground in front of it. Behind the bench: the yellow tactile strip along the "
             "platform edge, the rails glinting amber, a low wooden fence, a quiet residential street with warm lit windows, and a "
             "cherry tree in full bloom glowing under a street lamp. Just to the right of the bench a drinks vending machine adds "
             "a small, soft cool-white accent of light. FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal medium-wide "
             "view from the front of the platform: the bench is perfectly parallel to the bottom of the frame and fills most of "
             "its width, people sitting on it face the camera directly with their knees and feet clearly in front of the seat. "
             "This exact frontal angle never changes.")

RAMEN = ("a tiny, old late-night ramen shop by the station, full of character: a long, straight, worn wooden counter runs ACROSS "
         "the frame from left to right in the foreground, and the customers sit on simple round stools on the far side of it, "
         "facing the camera. Behind them: the shop's front wall with a sliding glass door streaked with rain, a dark navy cloth "
         "curtain (noren) with NO lettering hanging at the entrance on the LEFT, a couple of red paper lanterns with no writing, "
         "worn wooden walls with blank wooden menu plaques (no readable writing), a small shelf with a radio and a cat figurine. "
         "FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON medium shot from behind the counter, where the chef would stand, "
         "looking across the counter at the customers; the counter top and bowls fill the bottom of the frame; the chef is never "
         "visible except his hands when he serves. This exact angle never changes.")

RIVERBANK = ("a wide grassy riverbank embankment in a small Japanese town at night: a gentle slope of soft summer grass, a calm "
             "wide river below on the LEFT, the far bank with a dark line of trees and a few tiny lights; far away to the right, the "
             "festival crowd and food-stall lanterns are only soft blurred warm dots; nobody else is near them. FIXED CAMERA: a "
             "locked-off, eye-level medium shot from the front-right, low on the slope: the two of them sit side by side on the "
             "grass in the centre of the frame, facing the river on the LEFT, seen in three-quarter front view so both faces are "
             "visible; the river and the fireworks fill the upper-left background. This exact angle never changes.")

CAFE = ("a small, warm, sunlit specialty coffee shop on the ground floor of an office building on a weekday morning. A chest-high "
        "light-wood barista counter runs from the bottom-centre of the frame back into the middle of the room, physically dividing "
        "the frame into two clearly separated sides: the BARISTA WORKSPACE on the RIGHT (behind the counter, with a brushed-silver "
        "espresso machine, grinder, and wooden back-wall shelves of plain ceramic cups behind the barista) and the CUSTOMER FLOOR on "
        "the LEFT (in front of the counter, next to big floor-to-ceiling windows letting in low golden autumn morning sunlight and a "
        "couple of potted green plants). The solid wooden counter sits BETWEEN Ren and the customers so Ren's waist and lower body "
        "are hidden behind the counter, while Saki stands on the open customer floor to the left of the counter. In the soft-focus "
        "background on the customer side near the sunny window, there is a single small wooden café table with one chair. "
        "FIXED CAMERA: a locked-off, eye-level medium three-shot looking along the counter: Saki stands in the left foreground on "
        "the customer side facing right across the counter; the wooden counter top is in the middle between them; Ren stands behind "
        "the counter on the right facing left across the counter towards Saki; the small window table is visible between them in "
        "the soft-focus background. This exact angle never changes.")

eps = [
 episode(1, "platform", "Ep 1: Spring", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki wears a knee-length beige cotton trench coat, unbelted and hanging open, its collar slightly "
   "crumpled from a long day; a navy crew-neck wool sweater; a chunky mustard-yellow knitted scarf; dark grey tapered trousers; scuffed black leather loafers; small silver hoop "
   "earrings. She carries a worn black leather tote bag with soft, creased handles. Her make-up is minimal and faded; a few strands of her "
   "blunt bangs have come loose; her eyes look tired after a long workday. Ren wears a knee-length dark wool overcoat over a charcoal knit sweater, "
   "a long grey knitted scarf hanging loosely around his neck, dark trousers and plain black leather shoes; thin round gold-wire "
   "glasses; slightly longer black hair tucked behind his ears; a soft beard shadow. He seems calm, a little melancholy, like someone who has done this many times."),
  PLATFORM1,
  ("early spring, about 12:30 at night. The air is cold enough that breath faintly mists. The platform is completely empty apart from the two "
   "of them. The light is warm: amber pools from the old hanging platform lamps, a glowing street lamp behind the fence lighting "
   "the cherry tree, and warm windows in the houses beyond; the vending machine on the right adds only a small cool accent. Only now and then does a single real cherry "
   "petal drift down, slowly and irregularly, catching the light; never a shower of petals, never glowing specks or particles. "
   "MOOD: tender, nostalgic and warm despite the cold — the cosy loneliness of a sleeping town; two strangers sharing a small, kind moment at the end of a long day. Saki's cheeks and nose are slightly pink from the cold."),
  "Ren sits alone on the RIGHT half of the long wooden bench, facing the camera, coat collar up, hands deep in his coat pockets, eyes lowered, very still. Saki stands on the platform at the LEFT side of the frame, IN FRONT of the bench on the camera side, a step to the left of the bench's left end, slightly out of breath, her tote bag slipping off her shoulder, looking back over her shoulder at the empty tracks behind the bench. The rest of the bench is empty.",
  [
   {"prompt": ("One continuous take, the frame never moves. "
     "[0-3s] Ren sits ALONE on the RIGHT half of the bench in the warm pool of lamplight, hands resting on his knees, eyes lowered, "
     "perfectly still, a lone figure at the end of the night. Far down the line beyond the end of the platform, two small red "
     "tail lights of the last train glide away into the darkness and disappear; the train body itself is never in the frame. "
     "The left half of the bench is empty. A petal drifts down. "
     "[3-5s] Saki comes RUNNING into the frame from the LEFT edge, along the platform just in front of the bench (on the camera "
     "side), her trench coat flying open, her mustard scarf bouncing, one hand clutching the strap of her tote bag; her shoes "
     "clatter on the concrete. "
     "[5-8s] She stops short just in front of the LEFT end of the bench, too late, chest heaving, and stares down the line where the "
     "lights have vanished; a soft white cloud of breath mist forms in the cold air in front of her face. Her shoulders sag. "
     "Ren does not look up."),
    "caption": title_cap(1, "The platform"),
    "audio": ("The fading rumble of the departed train far away, rails ticking as they cool, then Saki's fast footsteps clattering "
              "on concrete, her heavy breathing slowing down, the steady electric hum of the vending machine, the faint buzz of a fluorescent tube, a distant railway-crossing "
              "bell going quiet. No voices.")},
   {"prompt": ("Same locked-off frontal view; the framing does not change at all. "
     "[0-2s] Saki turns round to face the camera, takes one unhurried step and sits down on the LEFT end of the flat bench seat, facing "
     "the camera, her knees and feet in front of the bench; the old wooden slats visibly take her weight. "
     "[2-4s] She lowers the tote bag onto her lap and rests both hands on top of it, holding its handles. The tote bag stays on her lap "
     "from now on until the end of the episode. A wide, slightly awkward gap of empty bench separates her from Ren. "
     "[4-6s] With her mouth gently but firmly CLOSED, she steals a small sideways glance at Ren, quietly wondering about him — she is "
     "only thinking, not speaking. He is gazing at the empty tracks, hands resting on his knees. "
     "[6-8s] For a brief moment his eyes meet hers; both look away at once, slightly embarrassed, and she looks down at her hands. "
     "NOBODY SPEAKS in this shot: no voices, no whispering, no dialogue; Saki's lips stay pressed together and never move for the "
     "whole shot."),
    "voiceover": {"text": "この人も、乗り遅れた…？", "at": 4.6, "voice": "Leda", "style": "[softly whispering]", "gain": 1.6},
    "caption": "(Did he miss it too…?)", "caption_parts": [[4.6, 7.8, "(Did he miss it too…?)"]],
    "audio": ("A soft footstep on concrete, the creak of the wooden bench taking her weight, the leather tote settling on her lap, the vending "
              "machine hum, a moth tapping against a lamp. No voices at all.")},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. The tote bag stays on Saki's lap. "
     "[0-2s] Ren slips his right hand into his coat pocket and slowly draws it out again. He is holding ONE small, SEALED, "
     "UNOPENED can of hot tea — its pull-tab still closed, the top completely flat and intact. Absolutely no steam, smoke or "
     "vapour comes from the can at any time. He cups it for a moment, warming his fingers. His left hand stays on his knee. "
     "There is only this one can in the whole scene. "
     "[2-4s] He looks down at the can for a moment, as if deciding whether to speak. "
     "[4-6s] Without fuss he leans a little across the gap and holds the can out towards Saki at arm's length, his eyes on the can rather "
     "than on her, and says his line quietly, almost to himself. "
     "[6-8s] Saki looks at the can, then at him, surprised; she hesitates, then takes the sealed can carefully with both hands, "
     "feels its warmth, and gives a small silent nod. She says nothing at all — not a word, not a sound. Ren leans back, both his hands now resting on his knees."),
    "speaker": "Ren (quietly, saying exactly these words, nothing added)", "line": "冷えますね。",
    "caption": "Cold tonight, isn't it.", "caption_parts": [[3.6, 7.8, "Cold tonight, isn't it."]],
    "audio": "Coat fabric rustling, the faint metallic tap of the can, a small surprised breath from Saki, the vending machine hum."},
   {"prompt": ("Same locked-off frontal view, both seated, the framing does not change. The tote bag stays on Saki's lap. Saki holds the "
     "small SEALED can (tab closed, no steam) in both hands for the ENTIRE shot — it never leaves her hands, never disappears, "
     "never changes. Ren's hands stay resting on his knees for the whole shot; he holds nothing. "
     "[0-2s] Saki wraps both hands around the warm sealed can and holds it close to her chest, feeling its warmth; she glances down at it, then "
     "at Ren. "
     "[2-4s] With a small, shy half-smile she asks her question quietly, SPEAKING ALOUD: her lips visibly open and move in "
     "sync with every syllable. "
     "[4-6s] Ren keeps looking at the empty tracks; a faint private smile appears at the corner of his mouth, and he answers simply without "
     "looking at her, SPEAKING ALOUD: his lips visibly move in sync with his words. "
     "[6-8s] Saki's smile fades into quiet surprise. She turns her head and looks at him properly, studying his profile, as if seeing him "
     "for the first time. He keeps gazing at the tracks. A single real petal drifts down between them. Complete stillness; the can is still in her hands. Hold to the "
     "last frame."),
    "speaker": "Saki, then Ren (both speaking aloud on camera with clearly visible, natural lip movement; each saying exactly these words, nothing added)", "line": "いつも乗り遅れるんですか？ — わざとですよ。",
    "caption": "\"Do you always miss it?\"\n\"On purpose.\"", "caption_parts": [[0.5, 4.4, "Do you always miss it?"], [4.6, 7.8, "On purpose."]],
    "audio": "The vending machine hum, a distant railway-crossing bell, the two quiet lines, then near silence."}
  ],
  switch=[{"shot": 2, "refs": "refs_s1e01b",
          "ref_prompt": "Both of them are SITTING ON the flat wooden seat of the SAME backless bench, facing the camera, feet on the ground in front of it: Saki on its LEFT end, her worn black tote on her lap, both hands on its handles; Ren on its RIGHT half, collar up, hands in his coat pockets; a wide gap of empty seat between them. Their bodies rest on the seat with real weight. Nobody is standing, nobody is perched on anything else."},
          {"shot": 4, "refs": "refs_s1e01c"}]),

 episode(2, "ramen", "Ep 2: Early summer", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki wears a light grey linen blazer over a white cotton blouse, a thin mustard-yellow "
   "cardigan draped over her shoulders, dark grey trousers and black loafers; her brown bob is slightly damp from the rain, a few "
   "strands stuck to her cheek; she carries the same worn black leather tote. Ren wears a dark olive-green work jacket over a white "
   "T-shirt, his thin round gold-wire glasses, his longer black hair tucked behind his ears; he looks relaxed, a regular here."),
  RAMEN,
  ("early summer, a warm, rainy night, about 12:40. Rain streams down the glass of the sliding front door behind them; the street "
   "outside is dark and wet, with blurred reflections of a street lamp. Inside it is warm, humid and golden: warm light from paper "
   "lanterns and a bare bulb, soft steam rising from the bowls and drifting through the light. MOOD: cosy, intimate, a little "
   "funny and shy — two people who keep missing the same train, now sharing the only warm place still open."),
  "Saki and Ren sit side by side on stools at the counter, facing the camera, a steaming bowl of ramen in front of each, close but not touching. Saki looks sideways at Ren with a small, embarrassed smile; Ren eats calmly.",
  [
   {"prompt": ("One continuous take, the frame never moves. "
     "[0-3s] Ren sits ALONE at the counter on the RIGHT, facing the camera, eating ramen slowly from a steaming bowl, chopsticks in his "
     "right hand; the stool to his left is empty and there is no bowl in front of it. Behind him, rain streams down the glass door. "
     "[3-5s] Behind him on the LEFT, the dark navy curtain at the entrance parts and Saki ducks in out of the rain, shaking water from "
     "her hair, her tote clutched to her chest. "
     "[5-8s] She looks up, sees Ren at the counter, and freezes in surprise for a beat; then a small embarrassed smile. Ren glances up "
     "at her, recognises her, and gives a tiny nod, chopsticks still in his hand. Nobody speaks."),
    "caption": title_cap(2, "The ramen shop"),
    "audio": ("Heavy rain outside, the slurp of noodles, the bubbling of a stock pot off-screen, the soft swish of the cloth curtain, "
              "Saki's breath as she shakes off the rain. No voices.")},
   {"prompt": ("Same locked-off view across the counter; the framing does not change. "
     "[0-3s] Saki walks to the empty stool on the LEFT, next to Ren, and sits down facing the camera, setting her tote on her lap; she "
     "pushes a damp strand of hair off her cheek. "
     "[3-6s] With her mouth gently but firmly CLOSED, she steals a sideways glance at Ren and lets out a small rueful breath through "
     "her nose — she is only thinking, not speaking. Ren keeps eating, the corner of his mouth twitching in a faint smile. "
     "[6-8s] A pair of hands (the unseen chef, from the bottom of the frame, nearest the camera) silently sets a steaming bowl of ramen "
     "on the counter in front of Saki, and the hands withdraw; the bowl stays there in front of her to the last frame. She bows her "
     "head slightly in thanks. The chef says nothing. NOBODY SPEAKS in this shot: no voices, no whispering; Saki's "
     "lips stay pressed together the whole shot."),
    "mute": True, "voiceover": {"text": "また乗り遅れた。今週、二回目。", "at": 3.2, "voice": "Leda", "style": "[softly whispering, wry]", "gain": 1.6},
    "caption": "(Missed it again. Twice this week.)", "caption_parts": [[3.2, 7.8, "(Missed it again. Twice this week.)"]],
    "audio": "Rain, the stool scraping, the soft thud of a bowl set on wood, a stock pot bubbling. No voices at all."},
   {"prompt": ("Same locked-off view across the counter, both seated facing the camera, a steaming bowl in front of each. "
     "[0-3s] Saki snaps apart her wooden chopsticks, lifts some noodles, blows on them and takes a bite; her eyes close for a moment "
     "at the warmth. "
     "[3-5s] She lowers her chopsticks, hesitates, then turns towards Ren. "
     "[5-8s] She asks her question quietly, SPEAKING ALOUD: her lips visibly move in sync with her words. Ren stops eating, his "
     "chopsticks pausing above the bowl, and looks down into it."),
    "speaker": "Saki (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "どうして、わざと乗り遅れるんですか？",
    "caption": "Why do you miss it on purpose?", "caption_parts": [[4.8, 7.8, "Why do you miss it on purpose?"]],
    "audio": "Wooden chopsticks snapping apart, a soft slurp, rain, the stock pot."},
   {"prompt": ("Same locked-off view across the counter, both seated facing the camera, bowls in front of them; the framing does not "
     "change. "
     "[0-1s] Ren sets his chopsticks down across his bowl. "
     "[1-4s] Still looking down into the steam, he answers quietly, SPEAKING ALOUD with his lips visibly moving in sync; a sad, "
     "gentle half-smile. "
     "[4-8s] Saki slowly turns her head and looks at him properly, her chopsticks forgotten in her hand; he keeps looking into his "
     "bowl. The steam drifts between them. Rain on the glass. Stillness. Hold to the last frame."),
    "speaker": "Ren (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "昔、あの駅で待っててくれた人がいて。",
    "caption": "Someone used to wait for me at that station.", "caption_parts": [[1.0, 7.8, "Someone used to wait for me at that station."]],
    "audio": "Chopsticks laid on the bowl, rain, the stock pot, then near silence."}
  ],
  switch=[{"shot": 2, "refs": "refs_s1e02c"}]),

 episode(3, "fireworks", "Ep 3: Midsummer", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki wears a navy-blue cotton yukata printed with white morning-glory flowers, tied with a "
   "mustard-yellow obi, wooden geta sandals; her brown bob is tucked behind one ear with a small pearl hairpin; her cheeks are "
   "slightly flushed from the summer heat. Ren wears a plain charcoal-grey cotton yukata with a dark sash, his thin round gold-wire "
   "glasses, his longer black hair tucked behind his ears. There is only ONE black smartphone in the scene (lying face-down on the "
   "grass in front of Ren's knee until he picks it up in shot 3, leaving the grass completely empty); whenever its screen shows, "
   "it is only a plain soft glow with no text, no numbers, no images."),
  RIVERBANK,
  ("midsummer night, warm and humid, about 8:30 pm, during the town's fireworks festival. Golden and soft pink fireworks bloom high "
   "over the far bank and reflect in the dark water, briefly lighting their faces with warm flickering light; between bursts, the "
   "soft glow of far-away festival lanterns. Crickets in the grass. MOOD: tender, hopeful, a little nervous — the summer moment "
   "when something could finally be said."),
  "Saki and Ren sit side by side on the grassy riverbank slope, a small gap between them, facing the river on the LEFT of the frame, seen in three-quarter front view; a black smartphone lies face-down on the grass between them; a big golden firework blooms over the river in the upper left, its warm light on their faces.",
  [
   {"prompt": ("One continuous take, the frame never moves. "
     "[0-4s] Saki and Ren sit side by side on the grass slope with a small gap between them, watching the fireworks over the river. "
     "Golden bursts bloom and fade; their faces glow and darken with each one. Saki hugs her knees; Ren leans back on his hands. The "
     "phone lies face-down on the grass between them. "
     "[4-8s] A big golden chrysanthemum firework fills the sky; Saki's eyes widen in wonder and she smiles softly with her lips "
     "CLOSED; Ren glances at her instead of the sky for a moment, then back up. NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: "
     "both of them keep their mouths gently closed the entire time — no talking, no whispering, no lip movement at all; every "
     "reaction is in their eyes and small smiles."),
    "caption": title_cap(3, "The riverbank"),
    "audio": "Deep firework booms echoing over the water, crackling sparkles, crickets, a far-away festival crowd murmur. No voices."},
   {"prompt": ("Same locked-off view, the framing does not change. "
     "[0-3s] Saki steals a glance at Ren's profile in the firework light, then looks down at her hands in her lap, gathering her "
     "courage, her mouth gently CLOSED — she is only thinking, not speaking. "
     "[3-6s] She takes a small breath and smooths the yukata over her knees; a faint nervous smile. "
     "[6-8s] She looks up at him again, about to speak but not yet. Ren keeps watching the fireworks. NOBODY SPEAKS in this shot: "
     "no voices, no whispering; Saki's lips stay pressed together the whole shot. The phone stays face-down on the grass."),
    "mute": True,
    "voiceover": {"text": "今なら、言えるかも。", "at": 3.0, "voice": "Leda", "style": "[softly whispering, nervous]", "gain": 1.7},
    "caption": "(Maybe I can say it now.)", "caption_parts": [[3.0, 7.8, "(Maybe I can say it now.)"]],
    "audio": "Firework booms, crickets, distant crowd. No voices at all."},
   {"prompt": ("Same locked-off view, the framing does not change. "
     "[0-3s] Saki turns her head towards Ren and starts to speak, SPEAKING ALOUD, her lips visibly moving in sync. "
     "[3-5s] The single black phone lying face-down on the grass in front of Ren's knee buzzes loudly; Ren looks down at it. "
     "[5-8s] Ren reaches down with his right hand, picks THAT SAME phone up off the grass (leaving only empty grass where it lay — "
     "NO phone remains on the ground, there is only one phone) and turns it over in his hand; its screen lights his face with a "
     "plain white glow (no text visible). He freezes. Saki stops mid-sentence and looks at the phone in his hand."),
    "speaker": "Saki (speaking aloud, softly, with clearly visible lip movement; saying exactly these words, nothing added)",
    "line": "あの、れんさん…",
    "caption": "Um, Ren…", "caption_parts": [[0.4, 3.2, "Um, Ren…"]],
    "audio": "A firework boom, Saki's soft voice, then a sharp phone vibration buzzing on the grass, crickets."},
   {"prompt": ("Same locked-off view, the framing does not change. "
     "[0-3s] Ren stares at the glowing phone screen in his hand, stunned, and says the name quietly, SPEAKING ALOUD with his lips "
     "visibly moving. ONLY REN SPEAKS in this shot: Saki does NOT speak or mouth any words at all — her lips stay gently CLOSED the "
     "entire shot, her face still in quiet surprise. "
     "[3-6s] Ren gets up from the grass, holding the phone to his ear, and walks away along the slope to the LEFT and out of the frame "
     "without looking back. "
     "[6-8s] Saki is left sitting alone on the grass with her mouth gently closed, staring after him, her hands still in her lap; a "
     "last golden firework blooms and fades above the river. Hold on her alone to the last frame."),
    "speaker": "Ren ONLY (speaking aloud, quietly, with clearly visible lip movement; Saki stays completely silent with her lips closed)",
    "line": "…ミオ？",
    "caption": "…Mio?", "caption_parts": [[0.6, 3.2, "…Mio?"]],
    "audio": "The phone still buzzing then stopping, Ren's quiet voice only (Saki makes no sound), footsteps on grass moving away, one last firework boom fading."}
  ],
  switch=[{"shot": 3, "refs": "refs_s1e03c"}, {"shot": 4, "refs": "refs_s1e03d"}]),

 episode(4, "cafe", "Ep 4: Autumn", [SAKI, REN, MIO],
  ("WARDROBE (identical in every shot): Saki wears a tailored charcoal-grey office blazer over a black crew-neck knit top, dark "
   "trousers, and carries her worn black leather tote bag over her left shoulder; her soft chin-length dark-brown bob with wispy "
   "curtain bangs frames her face; she holds a plain black smartphone in her hand (screen dark or plain soft glow, no text). "
   "Ren wears a black canvas barista apron over a crisp white button-down shirt with sleeves rolled to the elbows, his thin round "
   "gold-wire glasses, his slightly longer black hair tucked behind his ears. Mio wears a tailored camel wool coat over a cream "
   "ribbed turtleneck sweater, a thin gold necklace, bold red lipstick, and her long glossy wavy chestnut-brown hair worn loose "
   "over one shoulder. There are only these THREE people in the café (one Saki, one Ren, one Mio)."),
  CAFE,
  ("early autumn weekday morning, about 8:30 a.m. Low golden morning sunlight streams through the big window on the left, catching "
   "the gentle wisps of steam rising from the espresso machine and casting warm honey light across the wooden counter. "
   "MOOD: bright, quiet morning warmth that turns in an instant from a shy, happy coincidence into breathless tension."),
  ("The chest-high wooden barista counter runs through the middle of the frame BETWEEN Saki on the left and Ren on the right, "
   "clearly separating them. On the RIGHT side, BEHIND the wooden counter (inside the barista workspace, with the silver espresso "
   "machine behind him and the wooden counter in front of his waist), Ren stands in his black barista apron and white shirt, "
   "wearing his thin round gold-wire glasses, looking down in quiet concentration as he pours steamed milk from a small "
   "stainless-steel barista pitcher into a white ceramic cup (no cloth or rag anywhere). On the LEFT side, IN FRONT of the counter "
   "on the customer floor, Saki stands in her grey blazer with her black leather tote on her shoulder, looking down at the black "
   "smartphone in her hands. The small wooden café table and chair by the sunny window in the soft-focus background are COMPLETELY "
   "EMPTY — there are only TWO people in the frame (Saki and Ren)."),
  [
   {"prompt": ("One continuous take, the frame never moves. The small window table in the background is completely empty. "
     "[0-3s] Ren stands ALONE behind the wooden counter on the RIGHT, looking down in quiet concentration as he carefully pours "
     "steamed milk from a small stainless-steel barista pitcher into a white ceramic cup, finishing a latte; the customer floor "
     "to the left of the counter is completely empty. "
     "[3-8s] Saki walks into the frame from the LEFT up to the customer side of the wooden counter, carrying her black leather tote "
     "over her left shoulder, her eyes completely fixated downward on the black smartphone screen in her hands without looking up at "
     "Ren at all. Behind the counter on the right, Ren finishes pouring and sets the stainless-steel milk pitcher and the cup on its "
     "saucer down on the counter, still looking down at his work. Neither of them looks up at the other yet. NOBODY SPEAKS OR MOUTHS "
     "ANY WORDS in this shot: both of them keep their mouths gently closed the entire time — no talking, no whispering, no lip movement at all."),
    "caption": title_cap(4, "The café"),
    "audio": "Soft espresso machine hiss, the gentle pour of steamed milk, Saki's light footsteps walking up to the counter, ceramic cup and metal pitcher set down softly, quiet morning street ambience. No voices."},
   {"prompt": ("Same locked-off view, the framing does not change. There are ONLY TWO people in the café in this shot (Saki and Ren); "
     "the small window table in the background remains completely empty. "
     "[0-2s] Ren looks up from the counter towards his customer at the exact moment Saki lifts her head from her phone and looks straight at Ren; "
     "their eyes lock across the counter, they recognise each other, and both freeze in quiet astonishment. "
     "[2-8s] Once Saki sees Ren, she NEVER looks away and NEVER glances back down at her phone — she keeps her head raised and her eyes locked "
     "directly on Ren's face for the entire rest of the shot right through the final frame. Looking straight into Ren's eyes with wide, surprised eyes, "
     "Saki asks her question softly in disbelief, SPEAKING ALOUD while looking directly at Ren with her lips visibly moving in sync with every "
     "syllable. ONLY SAKI SPEAKS in this shot: Ren does NOT speak or mouth any words — he keeps looking back at Saki with his lips gently closed in a "
     "caught-off-guard, surprised expression right to the last frame."),
    "speaker": "Saki ONLY (looking straight at Ren's face without looking away, speaking aloud softly in surprise with clearly visible lip movement; Ren stays completely silent with his lips closed)",
    "line": "…れんさん？ ここで働いてるんですか？",
    "caption": "…Ren? You work here?", "caption_parts": [[3.2, 7.8, "…Ren? You work here?"]],
    "audio": "A ceramic cup set down on wood, Saki's soft surprised voice only (Ren makes no sound), gentle café ambience."},
   {"prompt": ("Same locked-off view, the framing does not change. There are ONLY TWO people in the café in this shot (Saki and Ren); "
     "the small window table in the background remains completely empty — nobody else is in the frame. "
     "[0-5s] Ren's surprise melts into a small, shy warm smile; keeping his hands resting lightly on the wooden counter by the cup, he answers "
     "quietly, SPEAKING ALOUD with his lips visibly moving in sync with every syllable. ONLY REN SPEAKS in this shot: Saki does NOT speak or mouth "
     "any words — she keeps her lips gently closed in a shy, happy smile, looking at him. "
     "[5-8s] Saki's closed-lip smile widens warmly as she looks across the sunlit counter at Ren, and the two of them share a quiet, happy moment, "
     "both keeping their mouths gently closed after Ren finishes his line."),
    "speaker": "Ren ONLY (speaking aloud, warmly and quietly, with clearly visible lip movement; Saki stays silent with her lips closed)",
    "line": "まいあさですよ。あなたのかいしゃの真下です。",
    "caption": "Every morning. Right below your office.", "caption_parts": [[1.0, 5.8, "Every morning. Right below your office."]],
    "audio": "Ren's calm warm voice only, soft espresso steam, quiet morning café ambience."},
   {"prompt": ("Same locked-off view, the framing does not change. The small window table in the background is COMPLETELY "
     "EMPTY. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Saki (the short-haired woman in the charcoal-grey blazer holding the black smartphone "
     "in the left foreground) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds "
     "(from 0s to 8s); her lips NEVER part, NEVER mouth words, and NEVER move at all. "
     "[0-4s] Mio (the woman with long wavy chestnut-brown hair, bold red lipstick, cream turtleneck and camel wool coat) steps in from the left "
     "and stands on the customer side of the counter right beside Saki, facing Ren across the counter. As Mio approaches and speaks her line aloud "
     "in a cool, poised voice (with ONLY Mio's red-lipsticked lips visibly moving in sync), Ren remains calm, mature and composed behind the counter — "
     "keeping a gentle, polite closed-lip smile while subtly stealing a quick glance at Saki beside Mio. Both Saki and Ren keep their lips completely CLOSED. "
     "[4-8s] Ren does not look stunned or panicked; he stays mature and composed behind the counter with a small, gentle closed-lip smile toward Mio, "
     "while quietly stealing another subtle, concerned glance at Saki to see how she is reacting. Saki (in the grey blazer) looks from Mio to Ren "
     "with her lips firmly CLOSED, her own smile fading slightly as she realises who this woman is. Hold to the last frame."),
    "speaker": "ONLY Mio (the long-haired woman in the camel coat and bold red lipstick, speaking aloud with visible lip movement; the short-haired woman in the grey blazer Saki and the man Ren stay 100% silent with their lips firmly closed and motionless the entire shot)",
    "line": "れん？ まだここで働いてるの？",
    "caption": "Ren? You still work here?", "caption_parts": [[0.8, 4.4, "Ren? You still work here?"]],
    "audio": "Light footsteps stepping up, Mio's clear voice only (Saki and Ren make no sound), a ceramic cup rattling faintly on its saucer, then quiet tension."}
  ],
  switch=[{"shot": 2, "refs": "refs_s1e04b"}, {"shot": 4, "refs": "refs_s1e04d"}]),

 episode(5, "konbini", "Ep 5: Late autumn", [SAKI, MIO],
  ("WARDROBE (identical in every shot): Saki (on the LEFT) wears a classic beige belted trench coat over a dark navy crew-neck knit sweater "
   "and a deep burgundy wool scarf wrapped neatly around her neck; her soft chin-length dark-brown bob with wispy curtain bangs frames her face. "
   "Mio (on the RIGHT) wears her tailored camel wool coat over a cream ribbed turtleneck sweater, a thin gold necklace, bold red lipstick, and "
   "her long glossy wavy chestnut-brown hair worn loose over one shoulder. There are ONLY these TWO people in the convenience store (one Saki, one Mio)."),
  ("inside a small Japanese convenience store (konbini) at 2 a.m. Soft warm-white ceiling lights, a narrow aisle with shelves of snacks on the LEFT "
   "(all packaging soft-focus and completely unreadable with no text), and an OPEN-FRONT heated hot-drinks warmer cabinet on the RIGHT glowing with "
   "warm amber-orange light (no glass door blocking the shelves — the open metal shelves inside hold a single last small plain gold-and-brown metal can "
   "of hot coffee on the middle shelf). At the far end of the aisle in the soft-focus background, the glass front entrance shows the dark, cold late-autumn "
   "street outside at 2 a.m. FIXED CAMERA: a locked-off, eye-level medium two-shot looking down the aisle: Saki stands on the LEFT side in three-quarter "
   "view facing the warmer cabinet on the right; Mio stands beside her on the RIGHT side (slightly further down the aisle next to the open warmer cabinet) "
   "facing Saki and the warmer shelf. This exact camera angle never changes."),
  ("late autumn, 2 a.m., quiet and cold outside; inside the convenience store, the warm amber glow of the hot-drinks cabinet contrasts with the quiet "
   "late-night aisle. MOOD: a tense, unexpected 2 a.m. encounter between two women who love the same man."),
  ("In the convenience store aisle in front of the glowing amber open-front hot-drinks warmer cabinet on the right, Saki (on the left, with her chin-length "
   "dark-brown bob, beige trench coat and burgundy scarf) and Mio (on the right, with her long wavy chestnut-brown hair, bold red lipstick, cream turtleneck "
   "and camel coat) stand side by side, both reaching their right hands into the open warmer shelf toward the same single small metal can of hot coffee, their "
   "fingers just brushing as they turn their heads to look at each other in quiet recognition. Both women have their mouths and lips gently CLOSED."),
  [
   {"prompt": ("One continuous take, the frame never moves. There are ONLY TWO people in the convenience store (Saki on the left in her beige trench coat "
     "and burgundy scarf; Mio on the right in her camel coat and red lipstick). "
     "[0-3s] Saki and Mio stand side by side in front of the glowing amber open-front hot-drinks warmer shelf on the right; both reach their hands into "
     "the open warmer shelf for the same last small metal can of hot coffee at the exact same moment, and their fingers brush against the can and each other. "
     "[3-8s] Both women pause, pull their hands back slightly from the can, and turn their heads to look directly into each other's eyes, freezing in quiet "
     "astonishment as they recognise each other from the café. NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: both Saki and Mio keep their mouths and lips "
     "firmly CLOSED the entire time — no talking, no whispering, no lip movement at all."),
    "caption": title_cap(5, "The konbini"),
    "audio": "The low steady hum of convenience store fridges, the soft metallic brush of fingers against a warm tin can, a quiet intake of breath. No voices."},
   {"prompt": ("Same locked-off view in the convenience store aisle, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Saki (the short-haired "
     "woman in the beige trench coat and burgundy scarf on the left) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED and motionless for the entire "
     "8 seconds (from 0s to 8s); her lips NEVER part or move at all. IMPORTANT: Neither woman reaches for or touches the coffee can in this shot — both women "
     "keep their hands down at their sides for the entire 8 seconds, and the warm metal coffee can stays untouched on the open warmer shelf. "
     "[0-4.5s] Standing with her hands relaxed at her sides and looking straight at Saki, Mio (the long-haired woman in the camel coat and bold red lipstick on the right) "
     "smiles coolly with a poised, knowing expression and speaks her single sentence aloud, with ONLY Mio's red-lipsticked lips visibly moving in sync with every syllable. "
     "[4.5-8s] After Mio finishes her sentence, she immediately closes her lips; both women hold each other's gaze in the quiet aisle with their "
     "hands down at their sides and their lips gently closed right through the final frame."),
    "speaker": "ONLY Mio (the long-haired woman in the camel coat and bold red lipstick on the right, speaking aloud coolly with visible lip movement; the short-haired woman in the beige trench coat and burgundy scarf Saki stays 100% silent with her lips firmly closed and motionless)",
    "line": "れんのカフェの子でしょ。",
    "caption": "You're the girl from Ren's café.", "caption_parts": [[1.1, 3.6, "You're the girl from Ren's café."]],
    "audio": "Mio's cool poised voice only (Saki makes no sound, no chime), steady fridge hum."},
   {"prompt": ("Same locked-off view in the convenience store aisle, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Mio (the long-haired "
     "woman in the camel coat and bold red lipstick on the right) is COMPLETELY SILENT — her red-lipsticked mouth and lips stay firmly CLOSED and motionless "
     "for the entire 8 seconds (from 0s to 8s); her lips NEVER part or move at all. "
     "[0-4.5s] Saki (the short-haired woman in the beige trench coat and burgundy scarf on the left) glances down for a beat, uncomfortable, then looks back "
     "up at Mio and answers quietly and hesitantly, with ONLY Saki's lips visibly moving in sync with every syllable while Mio's lips stay completely closed. "
     "[4.5-8s] Saki closes her lips. Keeping her own mouth firmly closed in a calm, unreadable expression, Mio reaches into the open warmer shelf, picks up "
     "the last warm metal can of coffee, and places it gently into Saki's hand. Both keep their lips closed through the last frame."),
    "speaker": "ONLY Saki (the short-haired woman in the beige trench coat and burgundy scarf on the left, speaking aloud softly and hesitantly with visible lip movement; the long-haired woman in the camel coat and red lipstick Mio stays 100% silent with her lips firmly closed and motionless)",
    "line": "…ただの、友達です。",
    "caption": "…We're just friends.", "caption_parts": [[1.4, 4.4, "…We're just friends."]],
    "audio": "Saki's soft hesitant voice only (Mio makes no sound), the soft clink of the warm metal can placed in Saki's hand, quiet fridge hum."},
   {"prompt": ("Same locked-off view in the convenience store aisle, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Saki (the short-haired "
     "woman in the beige trench coat and burgundy scarf on the left, holding the warm metal can) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED "
     "and motionless for the entire 8 seconds (from 0s to 8s); her lips NEVER part or move at all. "
     "[0-4.5s] Looking at Saki with a quiet, sad little half-smile, ONLY Mio (the long-haired woman in the camel coat and bold red lipstick) speaks her line "
     "aloud in a soft, wistful voice, with ONLY Mio's red-lipsticked lips visibly moving in sync while Saki's lips stay closed. "
     "[4.5-8s] Mio closes her lips, turns away, and walks slowly off down the aisle toward the glass front door in the background, leaving Saki standing ALONE "
     "in the foreground holding the warm can in both hands, staring after her in quiet, stunned sadness. Hold to the last frame."),
    "speaker": "ONLY Mio (the long-haired woman in the camel coat and bold red lipstick, speaking aloud quietly and wistfully with visible lip movement; Saki in the beige trench coat and burgundy scarf stays 100% silent with her lips firmly closed and motionless)",
    "line": "あの人、あのホームで一年、私を待ってたのよ。",
    "caption": "He waited for me on that platform for a year.", "caption_parts": [[0.5, 4.6, "He waited for me on that platform for a year."]],
    "audio": "Mio's quiet wistful voice only (Saki makes no sound), Mio's soft footsteps walking away down the aisle, the steady hum of fridges."}
  ],
  switch=[{"shot": 2, "refs": "refs_s1e05b"}, {"shot": 4, "refs": "refs_s1e05d"}]),

 episode(6, "laundromat", "Ep 6: Early winter", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki (on the LEFT of the wooden bench) wears a warm cream cable-knit cardigan over a simple white crew-neck top "
   "and a long charcoal-grey wool skirt; her soft chin-length dark-brown bob with wispy curtain bangs frames her face. "
   "Ren (on the RIGHT of the wooden bench beside her) wears a classic dark-navy wool duffle coat with wooden toggles over a heather-grey pullover hoodie "
   "and dark trousers, and ALWAYS wears his thin round gold-wire glasses. Both have their mouths gently closed when not speaking. "
   "There are ONLY these TWO people in the laundromat (one Saki, one Ren)."),
  ("inside a small, warm neighborhood Japanese coin laundromat late at night in early winter. Along the RIGHT wall stands a row of large commercial "
   "stainless-steel front-loading drum dryers with round glass porthole doors, warm amber light glowing inside the drums as soft-colored clothes tumble slowly "
   "(all machine control panels blurred and completely unreadable with no text or numbers). Along the LEFT side sits a simple honey-colored wooden waiting bench. "
   "Warm-white ceiling lights with gentle halation; at the far end of the narrow room in the soft-focus background, a large plate-glass street window shows "
   "the dark wet pavement outside with rain streaks and warm amber streetlamp reflections on the glass. FIXED CAMERA: a locked-off, eye-level medium two-shot "
   "looking down the laundromat aisle: Saki (on the left) and Ren (on the right) sit side by side on the wooden bench in three-quarter view, facing slightly right "
   "toward the row of glowing round dryer doors across from them. This exact camera angle never changes."),
  ("early winter night, cold rain streaking down the front window outside; warm, humid, quiet and intimate inside the coin laundromat. "
   "MOOD: quiet confession, vulnerability, and unspoken feelings."),
  ("Inside the warm coin laundromat at night, Saki (on the left, with her chin-length dark-brown bob, cream cable-knit cardigan over a white top, and long grey skirt) "
   "and Ren (on the right beside her, wearing his thin round gold-wire glasses, navy duffle coat with wooden toggles over a grey hoodie) sit side by side on the "
   "wooden waiting bench in three-quarter view, their hands resting in their laps, watching the warm amber glow of clothes tumbling inside the round glass doors "
   "of the front-loading dryers along the right wall. Rain streaks the dark street window in the background. Both Saki and Ren have their mouths and lips gently CLOSED."),
  [
   {"prompt": ("One continuous take, the frame never moves. There are ONLY TWO people in the laundromat (Saki on the left in her cream cable-knit cardigan; "
     "Ren on the right in his navy duffle coat and round gold-wire glasses). "
     "[0-8s] Saki and Ren sit side by side on the wooden bench in quiet companionship, watching the clothes tumble behind the glowing round glass doors of the dryers "
     "along the right wall as rain streaks the window in the background. The orange light of the tumbling clothes reflects softly on their faces and Ren's glasses. "
     "NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: both Saki and Ren keep their mouths and lips firmly CLOSED the entire time — no talking, no whispering, no lip movement at all."),
    "caption": title_cap(6, "The laundromat"),
    "audio": "The steady, rhythmic low rumble and gentle thump of commercial clothes dryers turning, soft winter rain pattering against the street window. No voices."},
   {"prompt": ("Same locked-off view in the laundromat, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Saki (the short-haired woman in the "
     "cream cable-knit cardigan sitting on the left) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds (from 0s to 8s); "
     "her lips NEVER part or move at all. "
     "[0-5s] Keeping his eyes on the tumbling clothes in the dryer across from them, ONLY Ren (the man in the navy duffle coat and round gold-wire glasses on the right) "
     "speaks his single sentence aloud in a low, quiet, reflective voice, with ONLY Ren's lips visibly moving in sync with every syllable while Saki listens silently beside him "
     "with her lips closed. "
     "[5-8s] Ren closes his lips and adds no extra words; both sit quietly watching the dryers turn with their mouths gently closed through the last frame."),
    "speaker": "ONLY Ren (the man in the navy duffle coat and round gold-wire glasses on the right, speaking aloud quietly with visible lip movement; the short-haired woman in the cream cardigan Saki stays 100% silent with her lips firmly closed and motionless)",
    "line": "三年前、みおは最終電車で大阪に行った。",
    "caption": "Three years ago, Mio took the last train to Osaka.", "caption_parts": [[0.5, 5.2, "Three years ago, Mio took the last train to Osaka."]],
    "audio": "Ren's low calm voice only (Saki makes no sound), the steady rumble of the dryers, soft rain on the glass."},
   {"prompt": ("Same locked-off view in the laundromat, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Saki (the short-haired woman in the "
     "cream cable-knit cardigan on the left) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds (from 0s to 8s); "
     "her lips NEVER part or move at all. "
     "[0-5.5s] Ren (in the navy duffle coat and round gold-wire glasses on the right) lowers his head slightly, looking down at his hands with a quiet, wistful expression, "
     "and speaks his single sentence aloud softly (stopping cleanly on '待ってた' with no extra particle after it), with ONLY Ren's lips visibly moving in sync with every syllable. "
     "Beside him on the left, Saki turns her head to look at Ren's profile with quiet empathy, keeping her own lips firmly closed. "
     "[5.5-8s] Ren closes his lips and adds no extra words; Saki keeps looking at him silently with her lips closed as the dryers rumble on."),
    "speaker": "ONLY Ren (the man in the navy duffle coat and round gold-wire glasses on the right, speaking aloud quietly and wistfully with visible lip movement; Saki in the cream cardigan on the left stays 100% silent with her lips firmly closed and motionless)",
    "line": "戻ってくると思って、毎晩、ホームで待ってた。",
    "caption": "I thought she'd come back. So I waited, every night.", "caption_parts": [[2.0, 6.2, "I thought she'd come back. So I waited, every night."]],
    "audio": "Ren's quiet wistful voice only (Saki makes no sound), the steady rumble of dryers, rain pattering outside."},
   {"prompt": ("Same locked-off view in the laundromat, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Ren (the man in the navy duffle coat "
     "and round gold-wire glasses on the right) is COMPLETELY SILENT — his mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds (from 0s to 8s); "
     "his lips NEVER part or move at all. "
     "[0-4s] Looking straight at Ren, ONLY Saki (the short-haired woman in the cream cable-knit cardigan on the left) asks her question softly and earnestly "
     "(stopping cleanly on '乗り遅れるの？' with no extra particle after it), with ONLY Saki's lips visibly moving in sync with every syllable while Ren's lips stay completely closed. "
     "[4-8s] Saki closes her lips. The tumbling dryer across from them clicks to a stop; in the sudden quiet, Ren turns his head to look directly into Saki's eyes "
     "from behind his glasses, holding her gaze in deep, unspoken emotion with his lips gently closed right through the final frame."),
    "speaker": "ONLY Saki (the short-haired woman in the cream cable-knit cardigan on the left, speaking aloud softly and earnestly with visible lip movement; the man in the navy duffle coat and glasses Ren stays 100% silent with his lips firmly closed and motionless)",
    "line": "じゃあ、どうして今も乗り遅れるの？",
    "caption": "Then why do you still miss it?", "caption_parts": [[0.4, 3.8, "Then why do you still miss it?"]],
    "audio": "Saki's soft earnest voice only (Ren makes no sound), a soft mechanical click as the dryer drum stops turning, then quiet rain on the window."}
  ]),

 episode(7, "izakaya", "Ep 7: Winter", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki (on the LEFT at the wooden counter) wears a fitted black ribbed turtleneck sweater and small delicate "
   "silver hoop earrings; her soft chin-length dark-brown bob with wispy curtain bangs frames her face. "
   "Ren (seated on the RIGHT beside her at the wooden counter) wears a warm charcoal-grey crew-neck wool knit sweater and ALWAYS wears his thin round "
   "gold-wire glasses. Both have their mouths gently closed when not speaking. "
   "There are ONLY these TWO people visible in the frame (one Saki, one Ren; no bartender or other patrons visible)."),
  ("inside a tiny, cosy traditional Japanese neighbourhood izakaya late on a midwinter night. In the foreground runs a worn, warm honey-brown hinoki "
   "wooden counter; on the counter in front of Saki and Ren sit two small white ceramic sake cups (ochoko), a small white ceramic sake flask (tokkuri), "
   "and a small ceramic dish of edamame. Above and behind them hang warm-glowing round red-and-amber paper lanterns (completely blank with NO writing or kanji) "
   "and soft-focus wooden shelves of dark glass bottles in the background (all labels completely blurred and unreadable with no text). Soft warm tungsten "
   "and amber lantern light pools over their faces; a wisp of warm steam drifts softly in the air. FIXED CAMERA: a locked-off, eye-level medium two-shot "
   "from the front-left of the counter: Saki sits on the LEFT and Ren sits beside her on the RIGHT in three-quarter view at the wooden counter. "
   "This exact camera angle never changes."),
  ("midwinter night, cold outside, warm, intimate and glowing with amber lantern light inside the tiny izakaya. "
   "MOOD: an overdue confession of love met with heartbreaking news."),
  ("At the worn wooden counter of the cosy neighbourhood izakaya under the warm amber glow of blank round paper lanterns, Saki (on the left, with her "
   "chin-length dark-brown bob, black turtleneck sweater and small silver hoop earrings) and Ren (on the right beside her, wearing his thin round gold-wire "
   "glasses and grey wool sweater) sit side by side in three-quarter view; Saki holds the small white ceramic sake flask (tokkuri) in her right hand, "
   "gently pouring clear sake into the small white ceramic cup (ochoko) held by Ren, while both look down warmly at the cup with their mouths and lips gently CLOSED."),
  [
   {"prompt": ("One continuous take, the frame never moves. There are ONLY TWO people in the frame (Saki on the left in her black turtleneck sweater; "
     "Ren on the right in his grey wool sweater and round gold-wire glasses). "
     "[0-4s] Saki finishes pouring sake from the small white ceramic flask into Ren's small white ceramic cup and sets the flask down on the wooden counter. "
     "[4-8s] Saki picks up her own small white sake cup; she and Ren lift their small cups slightly toward each other in a quiet toast, take a gentle sip, "
     "and lower their cups back toward the wooden counter in warm, quiet companionship. NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: both Saki and Ren "
     "keep their mouths and lips gently CLOSED the entire time — no talking, no whispering, no lip movement at all."),
    "caption": title_cap(7, "The izakaya"),
    "audio": "The gentle trickle of sake pouring into a small ceramic cup, the soft clink of ceramic on the wooden counter, quiet kitchen sizzle in the distance. No voices."},
   {"prompt": ("Same locked-off view at the izakaya counter, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Saki (the short-haired woman "
     "in the black turtleneck sweater on the left) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds (from 0s to 8s); "
     "her lips NEVER part or move at all. IMPORTANT: Neither person pours sake in this shot — both keep their hands resting calmly by their cups on the wooden counter. "
     "[0-5s] Looking down thoughtfully at his small white sake cup on the wooden counter, ONLY Ren (the man in the grey wool sweater and round gold-wire glasses on the right) "
     "speaks his single sentence aloud in a low, quiet, honest voice (stopping cleanly on '待ってたんじゃない' with no extra particle after it), with ONLY Ren's lips visibly "
     "moving in sync with every syllable while Saki turns her head to listen to him with her lips firmly closed. "
     "[5-8s] Ren closes his lips and adds no extra words; Saki looks at him silently in quiet anticipation with her lips closed through the last frame."),
    "speaker": "ONLY Ren (the man in the grey wool sweater and round gold-wire glasses on the right, speaking aloud quietly with visible lip movement; the short-haired woman in the black turtleneck Saki stays 100% silent with her lips firmly closed and motionless)",
    "line": "もう、みおを待ってたんじゃない。",
    "caption": "I stopped waiting for Mio a long time ago.", "caption_parts": [[0.8, 3.8, "I stopped waiting for Mio a long time ago."]],
    "audio": "Ren's low quiet voice only (Saki makes no sound), soft ambient warmth of the quiet izakaya."},
   {"prompt": ("Same locked-off view at the izakaya counter, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Saki (the short-haired woman "
     "in the black turtleneck sweater on the left) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds (from 0s to 8s); "
     "her lips NEVER part or move at all. "
     "[0-5s] Ren (in the grey wool sweater and round gold-wire glasses on the right) turns his head to look straight into Saki's eyes and speaks his confession "
     "plainly, warmly and earnestly (stopping cleanly on 'あなたがいるからだ' with no extra particle after it), with ONLY Ren's lips visibly moving in sync with every syllable. "
     "[5-8s] Ren closes his lips and keeps his eyes locked on Saki. Saki stares back at him with wide, emotional eyes, holding her small cup on the counter with her "
     "lips firmly closed as his words sink in."),
    "speaker": "ONLY Ren (the man in the grey wool sweater and round gold-wire glasses on the right, looking straight at Saki and speaking aloud earnestly with visible lip movement; Saki in the black turtleneck on the left stays 100% silent with her lips firmly closed and motionless)",
    "line": "あのホームに行くのは、あなたがいるからだ。",
    "caption": "I go to that platform because you're there.", "caption_parts": [[1.4, 5.5, "I go to that platform because you're there."]],
    "audio": "Ren's calm earnest voice only (Saki makes no sound), the room falling into a hushed silence."},
   {"prompt": ("Same locked-off view at the izakaya counter, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Ren (the man in the grey wool "
     "sweater and round gold-wire glasses on the right) is COMPLETELY SILENT — his mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds (from 0s to 8s); "
     "his lips NEVER part or move at all. IMPORTANT: Neither person pours sake or moves the sake flask in this shot — both keep their hands resting calmly on the wooden counter. "
     "[0-4.5s] Looking into Ren's eyes with her own eyes glistening with unshed tears and heartbreak, ONLY Saki (the short-haired woman in the black turtleneck sweater "
     "on the left) speaks her single sentence aloud in a soft, trembling voice (stopping cleanly on '転勤になったの' with no extra particle after it), with ONLY Saki's lips "
     "visibly moving in sync with every syllable while Ren's lips stay completely closed. "
     "[4.5-8s] Saki closes her lips and lowers her eyes slightly in sorrow. Beside her, Ren freezes in quiet, devastated stillness, staring at Saki from behind his glasses "
     "with his lips firmly closed right through the final frame."),
    "speaker": "ONLY Saki (the short-haired woman in the black turtleneck sweater on the left, speaking aloud softly and tearfully with visible lip movement; the man in the grey wool sweater and glasses Ren stays 100% silent with his lips firmly closed and motionless)",
    "line": "私…大阪に転勤になったの。",
    "caption": "I've been… transferred. To Osaka.", "caption_parts": [[0.4, 4.6, "I've been… transferred. To Osaka."]],
    "audio": "Saki's soft trembling voice only (Ren makes no sound), a small ceramic cup set down softly on wood, then near silence."}
  ],
  switch={"shot": 2, "refs": "refs_s1e07b"}),

 episode(8, "shrine", "Ep 8: New Year", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki (standing on the LEFT) wears a warm cream-white wool coat and a soft crimson-red knitted scarf wrapped "
   "around her neck; her soft chin-length dark-brown bob with wispy curtain bangs frames her face, her cheeks slightly pink from the winter cold. "
   "Ren (standing on the RIGHT beside her) wears a classic black wool overcoat and a charcoal-grey knitted scarf, and ALWAYS wears his thin round "
   "gold-wire glasses. Both keep their mouths and lips gently closed in every shot. "
   "There are ONLY these TWO people in the frame (one Saki, one Ren; no other visitors visible)."),
  ("outside at a small, quiet neighbourhood Shinto shrine on New Year's night during a gentle snowfall. In the right-front stands a traditional slatted "
   "wooden offering box (saisenbako) beneath the wooden shrine hall eaves, with a thick braided hemp bell rope (suzuo) hanging down in front of the "
   "offering box and a round brass bell at the top. Warm amber light from stone lanterns (toro) and the wooden shrine hall illuminates the softly falling "
   "snow; fresh snow dusts the wooden roof and stone ground; no readable writing, kanji, banners, or plaques anywhere. FIXED CAMERA: a locked-off, "
   "eye-level medium two-shot from the front-left (three-quarter front-profile view): Saki stands on the LEFT and Ren stands beside her on the RIGHT, "
   "side by side facing toward the wooden offering box on the right, so both of their faces and upper bodies are clearly visible in three-quarter view. "
   "This exact camera angle never changes."),
  ("New Year's night, gentle snowfall drifting through warm amber lantern light in the winter hush. "
   "MOOD: sacred winter stillness and quiet snow-covered serenity."),
  ("At the small neighbourhood Shinto shrine on New Year's night in gently falling snow, seen in three-quarter view from the front-left: Saki (on the left, "
   "with her chin-length dark-brown bob, cream-white wool coat, and red knitted scarf) and Ren (on the right beside her, wearing his thin round gold-wire "
   "glasses, black wool coat, and grey scarf) stand side by side in front of the slatted wooden offering box and the thick braided hemp bell rope hanging "
   "down before them, looking calmly toward the shrine under the warm amber glow of stone lanterns, with both of their mouths and lips gently CLOSED."),
  [
   {"prompt": ("One continuous take, the frame never moves. There are ONLY TWO people in the frame (Saki on the left in her white wool coat and red scarf; "
     "Ren on the right in his black wool coat, grey scarf, and round gold-wire glasses). "
     "[0-4s] Standing side by side in front of the wooden offering box in gently falling snow, Saki and Ren each toss a small coin into the slatted wooden "
     "offering box. "
     "[4-8s] Ren reaches out, grasps the thick braided hemp bell rope hanging in front of the offering box, and shakes it gently so the brass shrine bell "
     "rings out above them, then lowers his hand back down as both look up calmly at the shrine. NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: both Saki "
     "and Ren keep their mouths and lips gently CLOSED the entire time — no talking, no whispering, no lip movement at all."),
    "caption": title_cap(8, "The shrine"),
    "audio": "Two coins clattering softly into the slatted wooden offering box, the heavy hemp rope rustling and the clear metallic ring of the brass shrine bell, soft winter snow hush. No voices."},
   {"prompt": ("Same locked-off view at the snowy shrine, the framing does not change. "
     "[0-4.5s] Standing side by side before the wooden offering box in the gently falling snow, Saki (on the left in her white coat and red scarf) and Ren "
     "(on the right in his black coat, grey scarf, and round gold-wire glasses) bow deeply twice in unison toward the shrine, then raise their hands in front "
     "of their chests and clap their hands together twice cleanly. "
     "[4.5-8s] After the second clap, both keep their palms pressed flat together in front of their chests and gently close their eyes, "
     "holding completely still as snowflakes drift down around them through the last frame. NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: both "
     "keep their mouths and lips firmly CLOSED the entire time."),
    "audio": "Coat fabric rustling softly during two bows, two crisp handclaps echoing slightly in the snowy night, then quiet winter stillness. No voices."},
   {"prompt": ("Same locked-off view at the snowy shrine, the framing does not change. "
     "[0-8s] Saki (on the left in her white wool coat and red scarf) and Ren (on the right in his black wool coat, grey scarf, and round gold-wire glasses) "
     "stand side by side completely still like a living photograph in the exact pose of the first frame, with their palms pressed flat together in front of their chests, "
     "their eyes gently closed, and BOTH OF THEIR MOUTHS AND LIPS 100% FIRMLY SEALED SHUT AND COMPLETELY MOTIONLESS from 0s to 8s. Soft snow falls gently around them, "
     "a few snowflakes settling on Saki's dark-brown hair and shoulders. CRITICAL: Neither Saki nor Ren speaks, whispers, mumbles, or moves their lips or jaw at any moment — "
     "their faces and closed lips remain completely still for the entire 8 seconds."),
    "mute": True,
    "voiceover": {"text": "行かないでって、言って。", "at": 2.0, "voice": "Leda", "style": "[sad, gentle]", "gain": 1.8},
    "caption": "(Ask me to stay.)", "caption_parts": [[2.0, 6.2, "(Ask me to stay.)"]],
    "audio": "Soft winter wind and falling snow hush, a single distant deep bronze bell chime resonating softly in the night. Strictly environmental ambience only; zero human voices."},
   {"prompt": ("Same locked-off view at the snowy shrine, the framing does not change. "
     "[0-4.5s] Both Saki (on the left in her white coat and red scarf) and Ren (on the right in his black coat, grey scarf, and round gold-wire glasses) "
     "remain completely still in the exact pose of the first frame with their palms pressed flat together in front of their chests, their eyes gently closed, "
     "and both of their mouths and lips 100% firmly sealed shut and motionless as snow drifts down. "
     "[4.5-8s] Slowly, both open their eyes, lower their hands down, and turn their heads toward each other, sharing a small, tender, wistful closed-lip "
     "smile in the falling snow. Hold on their quiet gaze to the last frame. CRITICAL: Neither Saki nor Ren speaks, whispers, or parts their lips at any moment — "
     "both keep their lips firmly closed for the entire 8 seconds."),
    "mute": True,
    "voiceover": {"text": "彼女が、幸せになりますように。", "at": 0.0, "voice": "Orus", "style": "[sad, gentle]", "gain": 2.4},
    "caption": "(Let her go. Let her be happy.)", "caption_parts": [[1.0, 4.5, "(Let her go. Let her be happy.)"]],
    "audio": "Soft winter snow hush, quiet coat fabric rustle as they lower their hands. Strictly environmental ambience only; zero human voices."}
  ],
  switch=[{"shot": 3, "refs": "refs_s1e08c"}, {"shot": 4, "refs": "refs_s1e08"}]),

 episode(9, "footbridge", "Ep 9: Early spring", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki (standing on the LEFT) wears a classic belted beige trench coat over a navy-blue crew-neck knit sweater, "
   "with a small leather shoulder bag strap over her shoulder; her soft chin-length dark-brown bob with wispy curtain bangs frames her face. "
   "Ren (standing on the RIGHT facing her) wears a tailored charcoal-grey wool overcoat over a dark knit sweater, and ALWAYS wears his thin round "
   "gold-wire glasses. Both keep their mouths and lips gently closed when not speaking. "
   "There are ONLY these TWO people in the frame (one Saki, one Ren; no other pedestrians visible)."),
  ("an old open-air pedestrian footbridge (overpass) spanning across suburban Tokyo railway tracks at early-spring dusk. Weathered grey-blue metal "
   "railings and tall chain-link side fences line both sides of the narrow concrete bridge deck; beyond the fence in the background blooms a white "
   "plum blossom tree (ume) against a warm pink, amber, and soft violet sunset sky over low suburban rooftops and overhead railway catenary wires. "
   "No readable text, signs, or posters anywhere. FIXED CAMERA: a locked-off, eye-level medium two-shot along the middle of the footbridge: Saki stands "
   "on the LEFT facing right-front (three-quarter profile so her face and eyes are clearly visible) and Ren stands on the RIGHT facing left-front "
   "(three-quarter profile so his face and glasses are clearly visible), standing a step apart facing each other with the sunset sky and plum blossoms "
   "softly blurred behind them. This exact camera angle never changes."),
  ("early spring dusk, warm pink-and-amber sunset light, white plum blossoms beyond the footbridge fence, a gentle evening breeze. "
   "MOOD: aching farewell and the heartbreak of letting someone go."),
  ("In the middle of the old pedestrian footbridge over the railway tracks at early-spring sunset, seen in an eye-level medium two-shot: Saki (on the left, "
   "with her chin-length dark-brown bob, wearing a beige trench coat over a navy knit sweater) and Ren (on the right facing her, wearing his thin round "
   "gold-wire glasses and a charcoal-grey wool overcoat) stand a step apart facing each other in three-quarter profile so both of their faces are clearly "
   "visible against the pink-and-amber sunset sky and blooming white plum tree beyond the chain-link fence, with both of their mouths and lips gently CLOSED."),
  [
   {"prompt": ("One continuous take, the frame never moves. There are ONLY TWO people in the frame (Saki on the left in her beige trench coat; "
     "Ren on the right in his charcoal wool overcoat and round gold-wire glasses). "
     "[0-8s] Saki and Ren stand facing each other a step apart in the middle of the pedestrian footbridge in the warm pink-and-amber sunset light as "
     "a train passes on the tracks underneath the bridge, sending a soft evening breeze through their hair and coats and subtle warm reflections across "
     "the chain-link fence. They look into each other's eyes in heavy, unspoken silence, breathing softly. NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: "
     "both Saki and Ren keep their mouths and lips firmly CLOSED the entire time — no talking, no whispering, no lip movement at all."),
    "caption": title_cap(9, "The footbridge"),
    "audio": "A commuter train rumbling steadily underneath the footbridge, soft evening wind brushing past the fence. Strictly environmental ambience only; no voices."},
   {"prompt": ("Same locked-off view on the pedestrian footbridge at sunset, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: "
     "Ren (the man in the charcoal wool overcoat and round gold-wire glasses on the right) is COMPLETELY SILENT — his mouth and lips stay firmly CLOSED "
     "and motionless for the entire 8 seconds (from 0s to 8s); his lips NEVER part or move at all. "
     "[0-5s] Saki (the short-haired woman in the beige trench coat on the left) takes a small step closer to Ren, looking straight up into his eyes "
     "with pleading, tear-bright emotion, and speaks her single line aloud in a soft, trembling voice, with ONLY Saki's lips visibly moving in sync "
     "with every syllable while Ren's lips stay completely closed. "
     "[5-8s] Immediately after finishing her sentence, Saki closes her lips completely and holds Ren's gaze with silent, hopeful longing; Ren looks back "
     "at her in painful, conflicted silence with his lips firmly closed."),
    "speaker": "ONLY Saki (the short-haired woman in the beige trench coat on the left, speaking aloud in a soft trembling voice with visible lip movement; the man in the charcoal coat and glasses Ren on the right stays 100% silent with his lips firmly closed and motionless)",
    "line": "一言でいいから。行くなって、言ってほしい。",
    "caption": "Just one word. Tell me not to go.", "caption_parts": [[0.8, 5.8, "Just one word. Tell me not to go."]],
    "audio": "Saki's soft trembling voice only (Ren makes no sound), gentle evening wind and a faint distant railway crossing chime."},
   {"prompt": ("Same locked-off view on the pedestrian footbridge at sunset, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: "
     "Saki (the short-haired woman in the beige trench coat on the left) is COMPLETELY SILENT — her mouth and lips stay firmly CLOSED and motionless "
     "for the entire 8 seconds (from 0s to 8s); her lips NEVER part or move at all. "
     "[0-4.5s] Ren (in the charcoal wool overcoat and round gold-wire glasses on the right) lowers his eyes for a brief beat, then looks back at Saki, "
     "forcing a small, tender, heartbroken smile, and speaks his short line aloud softly and gently, with ONLY Ren's lips visibly moving in sync with every syllable. "
     "[4.5-8s] Immediately after finishing his line, Ren closes his lips completely and holds his fragile, sad smile. Beside him on the left, Saki's face falls in quiet devastation as she realizes he is "
     "letting her go, her lips remaining firmly closed through the last frame."),
    "speaker": "ONLY Ren (the man in the charcoal wool overcoat and round gold-wire glasses on the right, speaking aloud softly and gently with visible lip movement; Saki in the beige trench coat on the left stays 100% silent with her lips firmly closed and motionless)",
    "line": "…大阪、頑張って。",
    "caption": "…Good luck in Osaka.", "caption_parts": [[2.2, 5.2, "…Good luck in Osaka."]],
    "audio": "Ren's low gentle voice only (Saki makes no sound), soft evening wind across the bridge."},
   {"prompt": ("Same view on the pedestrian footbridge at sunset. CRITICAL LIP-SYNC RULE FOR THIS SHOT: Ren (the man in the charcoal wool overcoat and "
     "round gold-wire glasses on the right) is COMPLETELY SILENT — his mouth and lips stay firmly CLOSED and motionless for the entire 8 seconds (from 0s to 8s). "
     "[0-2.5s] Looking into Ren's eyes one last time with quiet, heartbroken resolve, ONLY Saki (the short-haired woman in the beige trench coat on the left) "
     "whispers her single word aloud softly and closes her lips. "
     "[2.5-5.5s] Saki turns away to the left and walks steadily off to the left, exiting completely out of the left side of the frame without looking back. "
     "[5.5-8s] Ren stands completely alone on the right side of the empty footbridge in the fading sunset light as another train rumbles underneath, "
     "looking after her in silent sorrow with his lips firmly closed as a very slow push-in moves slightly toward him. Hold to the last frame."),
    "speaker": "ONLY Saki (the short-haired woman in the beige trench coat on the left, whispering her single word softly in the first 2 seconds before turning and walking out of frame on the left; Ren on the right stays 100% silent with his lips firmly closed)",
    "line": "…さよなら。",
    "caption": "…Goodbye.", "caption_parts": [[0.4, 2.5, "…Goodbye."]],
    "audio": "Saki's soft whispered goodbye, her footsteps walking away and fading out, then a train rumbling underneath the bridge and evening wind."}
  ],
  switch={"shot": 4, "refs": "refs_s1e09d"}),

 episode(10, "platform_finale", "Final episode: Spring", [SAKI, REN],
  ("WARDROBE (identical in every shot): Saki wears a classic belted beige trench coat over a navy-blue crew-neck knit sweater, with her small "
   "silver-grey hard-shell rolling suitcase beside her (telescopic handle extended); her soft chin-length dark-brown bob with wispy curtain bangs "
   "frames her face. "
   "Ren wears a tailored charcoal-grey wool overcoat over a dark knit sweater and a soft grey wool scarf around his neck, and ALWAYS wears his "
   "thin round gold-wire glasses. Both keep their mouths and lips gently closed when not speaking. "
   "There are ONLY these TWO people on the platform (no other passengers or staff visible)."),
  ("a small, empty open-air suburban Tokyo train platform late at night in spring. Immediately along the LEFT side of the frame stands the last "
   "commuter train (brushed silver-steel carriage with a warm yellow stripe) stopped at the platform with its sliding double doors wide OPEN and "
   "warm honey-amber interior light glowing onto the characters' faces. In the soft-focus background on the right are the weathered wooden platform "
   "bench, a softly glowing white drinks vending machine (all labels blurred with no text), the concrete station staircase leading up onto the platform "
   "in the back-right, and a blooming cherry blossom tree (sakura) beyond the fence with a few pale pink petals drifting slowly through the night air. "
   "No readable signs, numbers, or text anywhere. FIXED CAMERA: a locked-off, eye-level MEDIUM TWO-SHOT (framed from mid-thigh/knees up so the characters "
   "fill 65–75% of the vertical screen height, matching the intimate closeness of the other episodes): the open train door is immediately on the left; "
   "Saki stands in the left-centre foreground in three-quarter front view with the top of her rolling suitcase beside her, and the staircase and cherry "
   "tree are visible in the soft-focus right background. This exact camera angle never changes."),
  ("spring night past midnight, one year later; gentle cherry blossom petals drifting slowly through warm amber train light and cool night air. "
   "MOOD: bittersweet longing turning into breathless, joyful reunion."),
  ("An intimate eye-level medium shot (framed from mid-thigh/knees up so Saki fills about 65–70% of the vertical frame height) on the suburban train "
   "platform late at night in spring: immediately on the left is the wide-open door of the silver-and-yellow commuter train glowing with warm amber "
   "interior light; Saki (with her chin-length dark-brown bob, wearing her beige trench coat over a navy knit sweater) stands in the left-centre "
   "foreground right beside the open train door, her hand resting on the extended handle of her small silver-grey suitcase at the bottom of the frame, "
   "seen in three-quarter front view so her face is large and clearly visible as she looks wistfully toward the right background (where the empty wooden "
   "bench, softly blurred vending machine, staircase, and blooming cherry tree sit in soft focus), with her mouth and lips gently CLOSED."),
  [
   {"prompt": ("One continuous take, the frame never moves. Saki is the ONLY person in the frame (standing in the left-centre foreground in a close medium "
     "shot beside the open door of the last train, filling 65–70% of the vertical frame). "
     "[0-8s] The last train waits on the left with its open door glowing warmly onto Saki's face. Saki stands beside the open train door with her hand on "
     "her suitcase handle, looking wistfully toward the empty staircase in the right background, waiting for someone who hasn't arrived as a few cherry "
     "blossom petals drift slowly past in the night air. NOBODY SPEAKS OR MOUTHS ANY WORDS in this shot: Saki keeps her mouth and lips firmly CLOSED "
     "the entire time — no talking, no whispering, no lip movement at all."),
    "caption": title_cap(10, "The platform"),
    "audio": "The low steady hum of the idling commuter train, a soft gentle night breeze, distant night hush. Strictly environmental ambience only; no voices."},
   {"prompt": ("Same locked-off close medium view on the platform beside the open train door, the framing does not change. Saki is the ONLY person in the frame. "
     "[0-4s] Standing in the left-centre foreground beside the open train door, Saki looks toward the empty staircase in the right background one last time "
     "with quiet, heartbroken resignation, then slowly lowers her eyes in sorrow. "
     "[4-8s] Saki turns her head and shoulders slightly toward the open train door on the left, about to board alone, pausing at the threshold in silent "
     "heartbreak as cherry petals drift down. CRITICAL: Saki's mouth and lips stay 100% firmly CLOSED and motionless from 0s to 8s — she never speaks aloud, "
     "whispers, or moves her lips at any moment."),
    "voiceover": {"text": "…来なかった。", "at": 2.2, "voice": "Leda", "style": "[sad, gentle]", "gain": 2.8},
    "caption": "(…He didn't come.)", "caption_parts": [[2.2, 5.5, "(…He didn't come.)"]],
    "audio": "The soft click of the suitcase handle, the low hum of the idling train, quiet night breeze. Strictly environmental ambience only; zero human voices."},
   {"prompt": ("Same locked-off close medium view on the platform beside the open train door, the framing does not change. "
     "[0-2.5s] The soft electronic train door chime rings as Saki stands in the left foreground beside the open train door, about to step inside. "
     "[2.5-8s] Suddenly, Ren (wearing his charcoal wool overcoat, grey scarf, and thin round gold-wire glasses) comes running urgently from the staircase in "
     "the right background straight into the right-centre foreground and stops right beside Saki in front of the open train door (so both Saki on the left "
     "and Ren on the right fill the close medium two-shot from thighs up), slightly out of breath. Saki turns back toward him with wide, astonished eyes. "
     "Both stand face to face in three-quarter view catching their breath with their mouths closed — nobody speaks any words in this shot."),
    "audio": "A soft electronic train door chime, urgent running footsteps clattering up the stairs and across the concrete platform, stopping beside her, quiet breath. No spoken words."},
   {"prompt": ("Same locked-off close medium two-shot beside the open train door, the framing does not change. CRITICAL LIP-SYNC RULE FOR THIS SHOT: "
     "Saki (the short-haired woman in the beige trench coat on the left) is COMPLETELY SILENT — her mouth and lips stay closed in a tearful, radiant closed-lip smile "
     "for the entire 8 seconds (from 0s to 8s); she NEVER speaks or mouths any words. "
     "[0-4s] Standing right beside Saki in the right-centre foreground at the open train door, ONLY Ren (in his charcoal wool overcoat, grey scarf, and round "
     "gold-wire glasses) looks straight into Saki's eyes with a warm, earnest, breathless smile and speaks his single line aloud clearly and tenderly, with "
     "ONLY Ren's lips visibly moving in sync with every syllable. "
     "[4-8s] Immediately after finishing his line, Ren closes his lips. Saki beams at him through happy tears with her lips closed; Ren gently takes her hand, "
     "and together they turn to the left and step side by side through the open door into the warm-lit train carriage as cherry petals drift past. Hold to the last frame."),
    "speaker": "ONLY Ren (the man in the charcoal wool overcoat, grey scarf, and round gold-wire glasses standing on the right beside Saki at the open train door, speaking aloud warmly and earnestly with visible lip movement; Saki on the left stays 100% silent with her lips closed in a happy tearful smile)",
    "line": "今度は、乗り遅れない。",
    "caption": "This time, I'm not missing it.", "caption_parts": [[0.8, 4.2, "This time, I'm not missing it."]],
    "audio": "Ren's warm earnest voice only (Saki makes no spoken sound), coat fabric rustling softly as he takes her hand and they step onto the train, the low hum of the train."}
  ],
  music_extra="For this finale, let the piano grow warmer and hopeful towards the end.",
  switch={"shot": 3, "refs": "refs_s1e10b",
          "ref_prompt": "Close medium two-shot (framed from mid-thigh/knees up so Saki and Ren fill 65–75% of the vertical screen): Saki (on the left in her beige trench coat) and Ren (on the right in his charcoal overcoat, grey scarf, and round gold-wire glasses) stand face to face right beside the open door of the last train on the left, with the platform bench, staircase, and cherry blossoms softly blurred in the right background."}),
]

for name, ep in eps:
    if name.endswith("e10_platform_finale"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.24
    if name.endswith("e09_footbridge"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.24
    if name.endswith("e08_shrine"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.24
    if name.endswith("e07_izakaya"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.24
    if name.endswith("e06_laundromat"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.24
    if name.endswith("e05_konbini"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.24
    if name.endswith("e04_cafe"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.24
    if name.endswith("e03_fireworks"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.26
    if name.endswith("e02_ramen"):
        ep["resolution"] = "1080p"
        ep["music_volume"] = 0.16
    if name.endswith("e01_platform"):
        ep["music_volume"] = 0.16
        ep["resolution"] = "1080p"
        ep["music"] = ("Very sparse, intimate solo felt piano, close-miked with soft hammer and pedal noise and a little room tone, slow and "
                       "tender, around 60 BPM, a few quiet notes with long silences, starting almost inaudibly from the very first second and growing only slightly, never entering suddenly, "
                       "ending on a soft unresolved chord.")
    # Season 1 shipped and some JSONs were hand-edited afterwards (e.g. ep 10's voice-over was removed), so this
    # script never overwrites an existing file unless you pass --force.
    if os.path.exists(f"episodes/{name}.json") and "--force" not in sys.argv:
        print(name, "exists, kept (use --force to regenerate)")
        continue
    open(f"episodes/{name}.json", "w").write(json.dumps(ep, indent=2, ensure_ascii=False))
    print(name, len(ep["shots"]))
