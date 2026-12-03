# Season 6 — 路面電車 THE TRAM (Hong Kong)

> **Concept:** Two tired Japanese expats in Hong Kong — one three years in and sun-tanned from weekend hikes, one still bewildered in his first year — keep crossing paths on late-night commutes, in *cha chaan teng* booths, and under sudden monsoon rain. Warm, wry, nostalgic: *Wong Kar-wai meets quiet Japanese indie drama*.

---

## 1. Season Overview & Pipeline Settings

| Field | Value |
|---|---|
| **Season Code** | `s6` (`seasons/s6_tram.py` → `episodes/lasttrain_s6eNN_<slug>.json`) |
| **Title / Tag Label** | `The Tram` / `路面電車 THE TRAM` |
| **Format** | 10 episodes × ~32 s (4 shots × 8 s, 9:16, 1080p), Japanese audio + burned-in English captions |
| **Anchor Motif** | Hong Kong double-decker tram (*Ding Ding*) in **Ep 1** and **Ep 10**; **Eps 2–9** travel across iconic Hong Kong spots (*cha chaan teng*, rain-soaked arcade overhang, Star Ferry pier, Central–Mid-Levels Escalator, typhoon shelter, laundromat in Black Rain, *tong lau* rooftop, rain-slicked *dai pai dong* alley) |
| **Corner Tag Progression** | `香港 · 6月` (June humidity) → `香港 · 8月` (Typhoon season) → `香港 · 10月` (Crisp autumn breeze) |
| **Film Style (`film`)** | `"warm, wry, nostalgic Japanese live-action TV drama set in Hong Kong"` |

---

## 2. Cast & Visual Consistency Rules

### Lead A — **AOI (葵)**
- **Background:** ~28, Japanese expat (3rd year in Hong Kong), marketing/PR coordinator in Causeway Bay. Loves weekend hikes (Dragon's Back) and Repulse Bay swims — seasoned enough to know every *cha chaan teng* hack, secretly a little lonely.
- **Appearance (Prompt Anchor):**
  > `AOI (matches the reference photos of the tan woman with black glasses): a Japanese woman of about 28 with warm sun-tanned skin, shoulder-length dark-brown hair loosely clipped half-up with a matte tortoiseshell claw clip (loose strands around her face), and distinctive THICK BLACK-RIMMED ACETATE GLASSES that she ALWAYS wears in every shot (except briefly when wiping them in Ep 6); bright observant dark eyes, a wry, quick half-smile. Voice: warm, dry, slightly brisk when teasing, softens when sincere.`
- **Wardrobe Vibe:** Light breathable Hong Kong summer-to-autumn layers — sleeveless linen blouses, relaxed cotton overshirts (for freezing HK air-con), canvas tote.

### Lead B — **KOHEI (航平)**
- **Background:** ~30, Japanese expat (1st year in Hong Kong), transferred by a Japanese trading/logistics firm in Sheung Wan. Polite, deadpan, perpetually defeated by Hong Kong's speed, freezing AC, and Cantonese tones.
- **Appearance (Prompt Anchor):**
  > `KOHEI (matches the reference photos of the man with small eyes): a Japanese man of about 30, NOT VERY TALL, with small, narrow, warm single-lid eyes that crinkle into crescent lines when he smiles, neat short black hair slightly tousled by the humidity, a gentle understated face with faint stubble, relaxed modest build. Voice: soft, slightly hesitant, deadpan-polite, dry self-deprecating humour.`
- **Wardrobe Vibe:** Slightly rumpled short-sleeve pale-blue or white oxford shirt (top button undone after work), dark chinos, carrying a plain dark shoulder bag or small foldable umbrella.

### Critical `SCALE` Rule (Append to every `WEAR` block)
> `SIZE AND SCALE: Kohei is not very tall (modest build, around 167 cm), but he is still slightly taller than Aoi — standing side by side at the same distance from the camera, the top of Aoi's head reaches roughly Kohei's eyebrows/temple (about 6–8 cm shorter than him). Never make Kohei tower over Aoi, and never make Aoi taller than Kohei.`

---

## 3. Visual Look, HK Neon Signage & Music Direction

### Visual Look (`look` override for `Season`)
Built on `series.py`'s Kodak Portra 400 35mm warm aesthetic, tuned for Hong Kong nights & twilight — **overriding** the default `no readable text` rule so Hong Kong's iconic streetscape feels genuinely alive:
- Warm amber sodium streetlamps, humid emerald/amber/magenta neon reflections glowing on wet glass and asphalt.
- Warm fluorescent/tungsten interior glow for the *cha chaan teng* and tram upper deck.
- **Authentic Hong Kong Neon Signage:** Unlike S1–S5, **Hong Kong neon signs and storefronts CAN feature readable Traditional Chinese text** (e.g., `押`, `冰室`, `茶餐廳`, `酒家`, `大押`, `海鮮`, `香港`) glowing naturally in warm red, emerald green, and amber neon in the midground/background — kept authentic, crisp in Traditional Chinese characters, and naturally softened by 35mm shallow depth of field. Avoid gibberish or broken English logos on foreground props unless intentionally styled.

### Music Direction (Lyria-safe, no real artist names)
- **Default Season Score (`MUSIC`):**
  > `"Nostalgic 1990s Hong Kong late-night indie jazz-pop instrumental: warm detuned electric piano, a dreamy chorus-soaked clean electric guitar melody, soft muted bass, gentle brushed snare, subtle vinyl warmth, around 78 BPM, humid, wry, intimate and wistful. {extra}"`
- **Episode Variation Palette:**
  - *Tram / Escalator / Rain episodes (1, 3, 5, 7, 10):* Rhodes + muted electric guitar + gentle rhythmic pulse/shaker.
  - *Cha Chaan Teng / Street food (2, 9):* Slightly bouncier 86 BPM lo-fi Cantonese-lounge vibe (warm organ/electric piano, light rimshot).
  - *Harbour / Typhoon Shelter / Rooftop (4, 6, 8):* Sparse, atmospheric 68 BPM clean guitar + soft warm synth pad + distant sea-breeze feel.

---

## 4. The 10-Episode Arc

Each episode follows the Shuden Stories 4-shot × 8 s (32 s) locked-off camera structure, alternating concise Japanese dialogue, silent atmospheric beats, and occasional inner-voice VO (`Aoede` for Aoi, `Puck` for Kohei).

---

### Ep 1 — The Ding Ding (`dingding`)
- **Corner Tag:** `香港 · 6月`
- **Hook (0–3.6 s):** `"2,800 km from Tokyo.\nSame tired sigh."`
- **Location:** Upper deck of an old green-and-cream wooden Hong Kong tram at night. Two wooden bench seats facing forward/slightly angled in a tight frontal two-shot; rain-streaked windows behind them showing glowing Traditional Chinese Hong Kong neon signs (`押`, `酒家`, `茶餐廳`) in warm amber and emerald drifting slowly past.
- **Story (4 shots):**
  1. **[Shot 1 — Kohei speaks]** Both exhausted after overtime, sitting near each other on the nearly empty upper deck. Kohei rubs his arms in the freezing Hong Kong AC and mutters to himself in Japanese: *"…なんで香港、こんなに寒いんだ。"* (`"…Why is Hong Kong always this freezing?"`)
  2. **[Shot 2 — Aoi speaks]** Aoi, sitting one seat over, blinks behind her black glasses — surprised to hear Japanese — then gives a wry smile and says: *"冷房は強めが礼儀らしいよ。"* (`"Apparently, freezing AC is good manners here."`)
  3. **[Shot 3 — Silent + Tram Beat]** Kohei freezes, embarrassed he was overheard, then his small eyes crinkle into a sheepish laugh. The tram slows with a soft metallic *ding-ding* as blurred neon washes across their faces. Aoi silently reaches into her tote and hands him a spare thin cardigan/handkerchief (or simply laughs and looks out the window).
  4. **[Shot 4 — Aoi speaks]** Aoi adjusts her black glasses and asks lightly: *"…東京から？"* (`"…From Tokyo?"`) Kohei nods, visibly relieved, smiling back as the tram glides on.

---

### Ep 2 — Iced Lemon Tea (`lemontea`)
- **Corner Tag:** `香港 · 6月`
- **Hook:** `"He still doesn't know\nhow to order here."`
- **Location:** Retro Hong Kong *cha chaan teng* corner booth at night — pale mint-green wall tiles, worn wooden table, warm overhead fluorescent light, two tall clear glasses of iced lemon tea packed with thick yellow lemon slices and long metal spoons (no text/menus). Tight frontal two-shot across/beside the booth.
- **Story (4 shots):**
  1. **[Shot 1 — Kohei speaks]** Kohei takes a tentative sip of his iced lemon tea, grimaces slightly, and says deadpan: *"…なんか、ただの薄い紅茶なんですけど。"* (`"…It just tastes like weak tea."`)
  2. **[Shot 2 — Aoi speaks]** Aoi grins, picks up his long spoon, and firmly demonstrates jabbing and crushing the lemon slices at the bottom of the glass: *"潰すの。思いっきり。"* (`"You crush it. Really go for it."`)
  3. **[Shot 3 — Silent]** Kohei tries copying her, stabs a lemon slice too hard, and a tiny splash hits the lens of Aoi's black glasses. Both freeze — then Aoi bursts out laughing silently and wipes her glasses with a napkin while Kohei looks mortified.
  4. **[Shot 4 — Kohei speaks]** Kohei takes another sip; his small eyes widen in genuine surprise: *"…あ、うまい。"* (`"…Oh, that's actually good."`) Aoi smirks proudly.

---

### Ep 3 — Signal 3 (`signal3`)
- **Corner Tag:** `香港 · 7月`
- **Hook:** `"Her umbrella broke.\nHis is way too small."`
- **Location:** Covered old Hong Kong street arcade overhang (*tong lau* veranda) in Sheung Wan at night during a warm summer downpour. Wet concrete reflecting blurred neon; heavy rain streaking just beyond the overhang. Locked-off frontal two-shot.
- **Story (4 shots):**
  1. **[Shot 1 — Aoi speaks]** They stand close together under Kohei's comically tiny foldable umbrella at the edge of the rain; Aoi glances up at the canopy and teases: *"その傘、子ども用？"* (`"Is this umbrella for kids?"`)
  2. **[Shot 2 — Kohei speaks]** Kohei glances slightly down at her — he's only a little taller than her, not tall by any stretch — and deadpans: *"僕、背が低いんで。普段は足りるんです。"* (`"I'm not tall. Usually it's enough."`)
  3. **[Shot 3 — Silent]** A sudden gust of warm rain blows mist across them. Because he's only slightly taller, Aoi easily reaches up to steady the handle alongside his hand to tilt it against the wind, bumping his shoulder. Kohei glances at their hands, flustered, lips closed.
  4. **[Shot 4 — Aoi speaks]** Aoi suppresses a smile, looking out at the rain: *"…まあ、ちょうどいいか。"* (`"…Well, I guess it's just right."`) Kohei's small eyes crinkle shyly.

---

### Ep 4 — The Pier (`pier`)
- **Corner Tag:** `香港 · 7月`
- **Hook:** `"Eight minutes across.\nJust enough to breathe."`
- **Location:** Star Ferry Pier wooden railing at deep blue dusk overlooking Victoria Harbour — the blurred skyline lights shimmering on dark water behind them, warm sea breeze moving Aoi's loose hair strands.
- **Story (4 shots):**
  1. **[Shot 1 — Silent + Kohei VO]** Kohei leans heavily on the railing, tie/collar loose, utterly drained. *Kohei (inner voice, Puck):* *"今日、英語も広東語も、全部ダメだった。"* (`"My English, my Cantonese — everything fell apart today."`)
  2. **[Shot 2 — Aoi speaks]** Aoi steps up beside him, gently taps a plain cold beverage can against his cheek, and says softly: *"今日は、英語禁止ね。"* (`"No English allowed tonight."`)
  3. **[Shot 3 — Silent]** Kohei lets out a long, quiet breath, takes the can, and leans back beside her. A distant ferry horn echoes softly across the harbour as the water lights shimmer.
  4. **[Shot 4 — Kohei speaks]** Without looking away from the harbour, Kohei says quietly: *"…葵さん、ありがとう。"* (`"…Thanks, Aoi."`) Aoi smiles softly, looking out over the water.

---

### Ep 5 — The Escalator (`escalator`)
- **Corner Tag:** `香港 · 8月`
- **Hook:** `"One step higher.\nSuddenly he's tall."`
- **Location:** Riding up the **Central–Mid-Levels Escalator** at night under its curved overhead canopy and warm fluorescent tube glow. Locked-off frontal medium two-shot travelling smoothly with them: stainless-steel sides and black rubber handrails framing them, while warm amber, emerald, and red Traditional Chinese Hong Kong neon signs (`酒吧`, `茶餐廳`, `大押`) and wet trees drift gently downward/backward outside the glass side panels. Kohei stands one escalator step ahead/above Aoi, making him noticeably taller than usual.
- **Story (4 shots):**
  1. **[Shot 1 — Kohei speaks]** Riding up in tired Friday-night silence, Kohei notices he's suddenly a whole head taller than Aoi from one step above. His small eyes crinkle with quiet amusement and he says deadpan: *"…あ、景色がいいですね。"* (`"…Oh, the view's pretty nice from up here."`)
  2. **[Shot 2 — Aoi speaks]** Aoi blinks up at him through her black glasses, immediately catching on, and gives a wry, unimpressed half-smile: *"一段上なだけで、調子に乗らないで。"* (`"Don't let one step go to your head."`)
  3. **[Shot 3 — Silent + Aoi VO]** Kohei chuckles silently, looking a little pleased with himself as glowing SoHo neon drifts past the glass behind them. Aoi casually steps up onto his exact escalator step so they're back to their usual close height, shoulder-to-shoulder. *Aoi (inner voice, Aoede):* *"…でも、これくらいの高さのほうが落ち着く。"* (`"…Still, I like this height better."`)
  4. **[Shot 4 — Kohei speaks]** Surprised by how close she suddenly is on the narrow step, Kohei stiffens slightly, glances sideways at her, and mutters softly: *"…やっぱり、こっちのほうがいいです。"* (`"…Actually, this is better."`) Aoi grins, looking straight ahead as the escalator glides upward.

---

### Ep 6 — Typhoon Shelter (`shelter`)
- **Corner Tag:** `香港 · 8月`
- **Hook:** `"The city only slows down\nbefore a storm."`
- **Location:** Causeway Bay / Aberdeen typhoon shelter seawall at eerie golden-violet twilight before a storm. Calm dark water and softly blurred moored sampans behind them, warm humid stillness.
- **Story (4 shots):**
  1. **[Shot 1 — Silent]** Humid mist fogs up Aoi's black glasses. She sighs, takes them off to wipe them with the hem of her shirt, squinting slightly at the twilight horizon.
  2. **[Shot 2 — Kohei speaks]** Kohei turns, catches her without her glasses for the first time, freezes for a beat, and blurts out softly: *"…眼鏡なくても、きれいですね。"* (`"…You look pretty without your glasses too."`)
  3. **[Shot 3 — Silent]** Kohei immediately realizes what he just said, panics, and stares rigidly straight ahead, ears turning red. Aoi blinks in surprise, then hides a shy smile as she puts her black glasses back on.
  4. **[Shot 4 — Aoi speaks]** Pushing her glasses up her nose, Aoi teases softly: *"…今、聞こえなかったことにする？"* (`"…Should I pretend I didn't hear that?"`) Kohei shakes his head quickly, tiny shy smile.

---

### Ep 7 — Black Rain (`blackrain`)
- **Corner Tag:** `香港 · 9月`
- **Hook:** `"The whole city stopped.\nSo did we."`
- **Location:** Inside a tiny, dim-lit Hong Kong street-level laundromat / covered arcade doorway during a Black Rainstorm warning. Sheets of heavy rain pouring down outside the glass door, warm tungsten light inside, blurred neon reflections.
- **Story (4 shots):**
  1. **[Shot 1 — Silent]** Rain hammers outside. Kohei's phone lights up in his hand; he reads something silently, his expression quietly falling, and puts the phone back in his pocket.
  2. **[Shot 2 — Aoi speaks]** Watching his face, Aoi asks gently: *"…東京から？"* (`"…From Tokyo?"`)
  3. **[Shot 3 — Silent + Kohei VO]** Kohei doesn't answer right away, just nods faintly and stares at the rain. *Kohei (inner voice, Puck):* *"春に異動かもしれないなんて、まだ言えない。"* (`"I can't tell her yet… that they might transfer me back in spring."`)
  4. **[Shot 4 — Silent]** Sensing the weight, Aoi says nothing — she simply shifts closer and rests her shoulder lightly against his as the storm pours outside. Kohei closes his eyes for a second, grateful.

---

### Ep 8 — The Rooftop (`rooftop`)
- **Corner Tag:** `香港 · 9月`
- **Hook:** `"Two years.\nThat's all they gave him."`
- **Location:** Old Hong Kong *tong lau* rooftop at night — weathered low concrete parapet, distant softly glowing apartment windows and harbour haze, warm string-light/ambient city glow. Both sit on low plastic stools.
- **Story (4 shots):**
  1. **[Shot 1 — Kohei speaks]** Holding a plain cold can, Kohei finally looks down and says quietly: *"来年の春、東京に戻されるかもしれない。"* (`"Next spring… they might send me back to Tokyo."`)
  2. **[Shot 2 — Aoi speaks]** Aoi pauses for a beat, adjusts her black glasses to stay composed, and says with a light, slightly brittle smile: *"そっか。…まあ、香港、疲れるもんね。"* (`"I see. …Well, Hong Kong is exhausting, isn't it."`)
  3. **[Shot 3 — Silent + Aoi VO]** Both look out over the glowing city in silence; the humid wind ruffles Aoi's hair. *Aoi (inner voice, Aoede):* *"嘘。…まだ行かないで。"* (`"Liar. …Don't go yet."`)
  4. **[Shot 4 — Kohei speaks]** Kohei turns to look steadily at her profile and says softly: *"…僕は、まだいたいです。"* (`"…I still want to stay."`) Aoi's breath catches; she looks back at him.

---

### Ep 9 — After the Rain (`alley`)
- **Corner Tag:** `香港 · 10月`
- **Hook:** `"He practiced one phrase\nall week."`
- **Location:** Quiet back-alley *dai pai dong* table after a light October rain — wet flagstones reflecting warm amber and emerald bokeh, steam rising gently from a plain claypot on the table, two plain bowls.
- **Story (4 shots):**
  1. **[Shot 1 — Kohei speaks]** Trying to show off, Kohei leans slightly off-camera toward the stall uncle and calls out a hilariously butchered Cantonese *"M-goi!"* — then immediately winces: *"…あ、また通じなかった。"* (`"…Ah, they didn't understand me again."`)
  2. **[Shot 2 — Silent]** Aoi laughs genuinely, wiping a tear under her black glasses, then serves him a spoonful from the steaming pot. The steam lightly fogs her lenses; she laughs again.
  3. **[Shot 3 — Kohei speaks]** Kohei waits for her laugh to settle, looks straight at her eye-to-eye, and says clearly and quietly: *"香港、延長願い出しました。"* (`"I asked to extend my stay in Hong Kong."`)
  4. **[Shot 4 — Aoi speaks]** Aoi freezes, her smile turning warm and unguarded behind her slightly misty glasses: *"…ばかだね。"* (`"…You're an idiot."`) Kohei's small eyes crinkle into his biggest, happiest smile of the season.

---

### Ep 10 — Last Ding Ding (`lasttram`)
- **Corner Tag:** `香港 · 10月`
- **Hook:** `"Same tram.\nDifferent city now."`
- **Location:** Returns to **Ep 1's exact upper-deck wooden tram** at night — same locked-off frontal two-shot, same blurred amber and emerald Hong Kong neon outside — except now the wooden window is cracked open to the crisp October breeze instead of freezing AC.
- **Story (4 shots):**
  1. **[Shot 1 — Silent]** Side by side on the wooden tram bench, autumn breeze lifting Aoi's hair. Neither of them is shivering or sighing anymore.
  2. **[Shot 2 — Aoi speaks]** Aoi glances sideways at him with a teasing, affectionate smile: *"もう、日本に帰りたくない？"* (`"Not homesick for Japan anymore?"`)
  3. **[Shot 3 — Kohei speaks]** Kohei looks at her, small eyes crinkling warmly, and answers softly: *"…今は、ここがいいです。"* (`"…Right now, I like it here."`)
  4. **[Shot 4 — Silent + Finale Tag]** The tram bell rings softly (*ding-ding*) as warm neon blurs past the open window. Aoi gently leans her head onto Kohei's shoulder — fitting effortlessly since they're nearly the same height — and both smile quietly into the Hong Kong night. End caption: `路面電車 THE TRAM · Final episode`.

---

## 5. Next Production Steps (When Ready)

1. **Cast & Candidate Portraits (`portraits/s6/`):** Write a quick generator script (like `characters.py`) to produce 4 Nano Banana 2.1 candidates each for **Aoi** (tan skin, thick black glasses) and **Kohei** (small eyes, modest height/build), pick the best pair, and run `charsheet.py` to create `portraits/final/{aoi,kohei}_{source,front,three_quarter,full}.png`.
2. **Wire Season 6 into `make_refs.py`:** Add `Aoi` and `Kohei` to `FACES` in `make_refs.py` and enable `refs s6 M`.
3. **Create `seasons/s6_tram.py`:** Implement Ep 1 (`lasttrain_s6e01_dingding.json`) with full shot prompts, `SCALE`, `LIPS_SILENT`, `NOBODY_ELSE`, hooks, and 4–5 Lyria music options, then generate `refs_s6e01/opening.png` and render Ep 1 shot-by-shot!
