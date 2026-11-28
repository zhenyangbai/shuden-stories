"""Season 3 concept casting — Nano Banana. Two concepts, two leads each, 4 candidates each.
Writes portraits/s3/<concept>_<name>_<n>.png. Queue: refs s3cast"""
from env import gcp_project
import pathlib, time
import characters as ch
import make_refs as mr

OUT = pathlib.Path(__file__).parent / "portraits" / "s3"
KAMAKURA = ("Setting: a tiny old seaside station on a coastal tram line in summer, the sea glittering behind a low wall, "
            "hydrangeas, bright late-afternoon sun. No readable text or signs anywhere.")
LOSTOFFICE = ("Setting: a small wooden lost-property counter inside an old seaside station in summer: shelves of labelled-less "
              "boxes, umbrellas, a straw hat, a ceiling fan, sun through the window. No readable text or signs anywhere.")
HOKKAIDO = ("Setting: a tiny wooden terminus station at the end of a single snowy track in rural Hokkaido, deep snow, a "
            "pot-bellied stove glowing inside, soft blue winter light. No readable text or signs anywhere.")
PEOPLE = {
 # ---- 忘れ物 LOST & FOUND (summer, Kamakura) ----
 "lost_aya": [
  "AYA, a Japanese woman of about 28, the lost-property clerk: neat chin-length black bob, straight serious brows, a small "
  "mole on her chin, a composed face that is trying hard not to smile. A crisp white short-sleeved station-staff blouse, a "
  "navy vest, a SUNFLOWER-YELLOW pencil tucked behind her ear (her signature). She is writing a tag for a forgotten straw hat. "
  + LOSTOFFICE,
  "AYA, a Japanese woman of about 28, the lost-property clerk: long dark hair in a low, tidy braid over one shoulder, round "
  "wire glasses, a calm, bookish face with a dry little smile. A white short-sleeved station-staff blouse, navy vest, a "
  "SUNFLOWER-YELLOW hair tie (her signature). She holds up a lost wind chime, unimpressed. " + LOSTOFFICE,
  "AYA, a Japanese woman of about 28, the lost-property clerk: wavy shoulder-length dark-brown hair pinned back on one side "
  "with a SUNFLOWER-YELLOW clip (her signature), sun-kissed skin, freckles, sharp clever eyes, arms folded. A white "
  "short-sleeved station-staff blouse and navy vest. She stands outside on the platform at the end of her shift. " + KAMAKURA,
  "AYA, a Japanese woman of about 28, the lost-property clerk: very short black hair, small gold hoops, a strong straight "
  "nose, a guarded but kind face. A white short-sleeved station-staff blouse, navy vest, a SUNFLOWER-YELLOW enamel pin on "
  "the vest (her signature, no letters). She leans on the counter with her chin on her hand, waiting. " + LOSTOFFICE,
 ],
 "lost_haru": [
  "HARU, a Japanese man of about 30 who keeps 'losing' things on purpose: sun-bleached messy dark hair, a deep summer tan, "
  "a big boyish grin with a chipped front tooth, laugh lines. A faded TEAL linen shirt (his signature), sleeves rolled up, "
  "a surfboard-repair wax smudge on his forearm. He leans in at the counter, pretending to look innocent. " + LOSTOFFICE,
  "HARU, a Japanese man of about 30: shaggy black hair under a battered straw hat, gentle droopy eyes, light stubble, a shy "
  "crooked smile. A faded TEAL short-sleeved shirt (his signature), an old film camera on a strap. He stands on the station "
  "platform squinting into the sun. " + KAMAKURA,
  "HARU, a Japanese man of about 30: short tousled dark hair, round tortoiseshell glasses, a lean thoughtful face, paint on "
  "his fingers (he paints wind chimes for a living). A faded TEAL work shirt (his signature). He scratches the back of his "
  "neck, embarrassed, as if caught. " + LOSTOFFICE,
  "HARU, a Japanese man of about 30: wavy chin-length dark hair tucked behind his ears, a sunburnt nose, warm bright eyes, "
  "a relaxed easy smile. A faded TEAL Hawaiian-style shirt with a small plain pattern (his signature), a towel round his "
  "neck. He sits on the low sea wall by the station eating a popsicle. " + KAMAKURA,
 ],
 # ---- 終点 THE TERMINUS (winter, Hokkaido) ----
 "term_takumi": [
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny terminus that closes in 10 days: short neat black hair, "
  "a weathered, wind-reddened face, steady quiet eyes, a reserved half-smile. A heavy navy station-attendant greatcoat with "
  "brass buttons (no logos), a navy cap with a plain badge, and a hand-knitted RUST-ORANGE scarf (his signature). He is "
  "shovelling snow off the tiny platform. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: a broad gentle face, thick eyebrows, short hair with early grey at the temples, a "
  "kind, slow smile. A navy attendant's coat (no logos), fingerless gloves, a RUST-ORANGE knitted earflap hat (his "
  "signature). He holds a steaming enamel mug inside the little waiting room by the stove. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: lean and tall, a long serious face with a sharp jaw, black hair slightly too long "
  "under a navy cap, melancholy eyes. A navy attendant greatcoat (no logos) and a RUST-ORANGE scarf (his signature). He "
  "stands alone at the end of the snowy track, looking at where the rails disappear. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: round wire glasses misted at the edges, a soft round face, short tidy hair, a shy, "
  "bashful expression. A navy attendant coat (no logos) and a RUST-ORANGE knitted scarf (his signature), a ring of old "
  "keys on his belt. He is turning the hand-written timetable board over, a little sadly. " + HOKKAIDO,
 ],
 "term_rin": [
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: a sharp black "
  "asymmetric bob, dark eyeliner, cool focused eyes, a rare small smile. A long black puffer coat, a CHERRY-RED knit beanie "
  "(her signature), a professional camera raised halfway. She stands on the snowy platform. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: long straight dark hair spilling out of a CHERRY-RED knit beanie (her signature), "
  "rosy cold cheeks, big expressive eyes, a warm lopsided grin. An oversized grey down jacket, a camera on a strap. She "
  "warms her hands at the stove inside the tiny waiting room. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: a messy low bun with loose strands, freckles across her nose, a slightly tired, "
  "searching expression. A camel duffle coat and a CHERRY-RED scarf (her signature), a vintage film camera. She looks out "
  "through a frosted window at the falling snow. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: short curly dark-brown hair under a CHERRY-RED beret (her signature), small gold "
  "studs, a bright, curious, teasing face. A long olive wool coat, a camera bag across her body. She crouches in the snow "
  "photographing the end-of-line buffer stop, laughing. " + HOKKAIDO,
 ],
 # ---- 終点 round 2 (9 Nov evening): new looks ----
 "r2_takumi": [
  "TAKUMI, a Japanese man of about 34, the last station attendant: a stocky, broad-shouldered build, a square kind face with "
  "a short neat beard, warm crinkled eyes, short hair under a navy cap. A heavy navy attendant greatcoat (no logos) and a "
  "RUST-ORANGE scarf (his signature). He laughs softly while brushing snow off the station bench. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: a gaunt, handsome face with high cheekbones, dark shadows under tired eyes, black hair "
  "neatly combed back, clean-shaven, a quiet stoic expression. A navy attendant greatcoat (no logos), a RUST-ORANGE scarf "
  "(his signature), white cotton gloves. He stands very straight on the platform, watching the empty track. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: shaggy black hair escaping from a RUST-ORANGE knitted beanie (his signature), a boyish "
  "face that looks younger than his age, a faint scar on one eyebrow, shy downcast eyes. A navy attendant coat (no logos) "
  "over a thick cream sweater. He sits on the waiting-room bench by the stove, mending a glove. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: wavy dark hair to his collar under a navy cap, thick dark eyebrows, a strong nose, "
  "light stubble, a guarded but gentle look. A navy attendant greatcoat (no logos), a RUST-ORANGE scarf (his signature), a "
  "brass hand lantern in one hand. He stands at the platform edge at blue dusk, the station lamp just lit. " + HOKKAIDO,
 ],
 "r2_rin": [
  "RIN, a Japanese woman of about 29, a photographer from Tokyo: a long sleek black ponytail, sharp cat-like eyes, a small "
  "nose stud, a cool, unimpressed expression that cracks into a smile. A long black wool coat and a CHERRY-RED scarf (her "
  "signature), a vintage film camera. She stands on the snowy platform, checking the light. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: a soft round face, short layered brown hair with wispy bangs, big gentle eyes, "
  "rosy cheeks from the cold, a warm shy smile. A cream wool coat, a CHERRY-RED knitted mitten-and-scarf set (her signature), "
  "a film camera. She cups her hands around a steaming can of coffee by the waiting-room stove. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: a tall, angular face with a sharp jaw, chin-length straight black hair tucked behind "
  "her ears, thick black-rimmed glasses, a direct, curious gaze. A charcoal parka with a fur-trimmed hood and a CHERRY-RED "
  "beanie (her signature), a camera to her eye. She kneels in deep snow photographing the end of the rails. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: wild curly black hair pulled into a big loose ponytail, a few freckles, a wide "
  "expressive mouth, laughing eyes with a hint of sadness. An oversized vintage navy duffle coat and a CHERRY-RED scarf (her "
  "signature), a film camera on a strap. She looks back over her shoulder on the snowy platform, caught mid-laugh. " + HOKKAIDO,
 ],
 # ---- 終点 round 3 (9 Nov night): more new looks ----
 "r3_takumi": [
  "TAKUMI, a Japanese man of about 34, the last station attendant: shoulder-length black hair tied back in a low knot under a "
  "navy cap, a calm narrow face, soft monolid eyes, a faint warm smile. A heavy navy attendant greatcoat (no logos) and a "
  "RUST-ORANGE scarf (his signature). He pours hot water from a kettle into a cup by the waiting-room stove. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: a rugged outdoorsy face, wind-burnt cheeks, short cropped black hair, a crooked nose "
  "from an old break, a slow lopsided grin. A navy attendant greatcoat (no logos), a RUST-ORANGE knitted earflap hat (his "
  "signature), thick work gloves. He drags a snow sled loaded with firewood along the platform. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: a refined, gentle face with soft features, neat side-parted black hair, thin silver "
  "round glasses, a reserved, polite half-smile. A navy attendant greatcoat with brass buttons (no logos), a RUST-ORANGE "
  "scarf (his signature). He stands in the tiny ticket window, framed by the wooden hatch. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34: tousled black hair with a heavy fringe falling over his eyebrows, deep-set dark eyes, "
  "a light shadow of stubble, a brooding, quietly intense look that softens at the edges. A navy attendant greatcoat (no "
  "logos) with the collar turned up and a RUST-ORANGE scarf (his signature). He leans against the station wall in falling "
  "snow, breath misting. " + HOKKAIDO,
 ],
 "r3_rin": [
  "RIN, a Japanese woman of about 29, a photographer from Tokyo: a short tousled pixie cut, bold dark brows, small silver "
  "ear cuffs, a mischievous, challenging grin. A black leather jacket over a thick hoodie (underdressed for Hokkaido) and a "
  "CHERRY-RED scarf (her signature), a film camera. She stamps her feet in the snow on the platform, freezing but laughing. "
  + HOKKAIDO,
  "RIN, a Japanese woman of about 29: long straight black hair with blunt bangs, pale skin, dark calm eyes, a quiet, "
  "observant, slightly melancholy face. A long grey wool coat and a CHERRY-RED scarf (her signature), a film camera held "
  "low. She stands at the frosted waiting-room window, looking out. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: an ash-brown wavy lob, a heart-shaped face, a dimple when she smiles, bright friendly "
  "eyes. A puffy cream down jacket and a CHERRY-RED knit headband-and-scarf (her signature), a film camera. She holds up a "
  "just-developed instant photo to compare it with the real station behind her. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29: thick dark hair in two low loose braids under a CHERRY-RED knitted hood-scarf (her "
  "signature), a strong-featured face with high cheekbones, a direct, warm, slightly guarded look. A worn olive field parka, a "
  "film camera on a strap. She walks along the snowy track toward the camera, boots sinking into the snow. " + HOKKAIDO,
 ],
 # ---- 終点 round 4 (10 Nov): 10 looks each ----
 "r4_takumi": [
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: short neat black hair, a calm oval face, gentle single-lidded eyes, a quiet warm half-smile. A heavy navy attendant greatcoat (no logos), a navy cap, a RUST-ORANGE scarf (his signature). He sweeps snow off the platform edge with a broom. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a lean face with hollow cheeks, messy black hair falling over his forehead, tired kind eyes, light stubble. A navy attendant greatcoat (no logos) with the collar up, a RUST-ORANGE scarf (his signature). He leans on the platform railing, breath misting. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a sturdy build, a round friendly face, short buzzed hair, rosy wind-burnt cheeks, an easy grin. A navy attendant coat (no logos), a RUST-ORANGE knitted beanie (his signature). He carries an armful of firewood toward the waiting room. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a tall, graceful man with a long elegant face, straight nose, side-swept black hair, a serious, thoughtful look. A navy attendant greatcoat with brass buttons (no logos), a RUST-ORANGE scarf (his signature). He checks a pocket watch on the empty platform. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a soft boyish face that looks younger than 34, dark wavy hair under a navy cap, dimples, shy bright eyes. A navy attendant greatcoat (no logos), a RUST-ORANGE scarf (his signature). He smiles awkwardly at someone off-camera, holding a snow shovel. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a weathered outdoorsman's face, short black hair with a few grey strands, a neatly trimmed short beard, deep-set calm eyes. A navy attendant greatcoat (no logos), a RUST-ORANGE scarf (his signature). He stands by the glowing pot-bellied stove, warming his hands. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a sharp-featured face with high cheekbones, black hair slightly long and tucked behind his ears, rectangular black-framed glasses, a reserved, intelligent look. A navy attendant coat (no logos), a RUST-ORANGE scarf (his signature). He writes in a ledger at the tiny ticket window. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a broad gentle face, thick straight eyebrows, short tousled hair, a faint scar on his chin, a slow kind smile. A navy attendant greatcoat (no logos), a RUST-ORANGE knitted earflap hat (his signature). He lights a brass hand lantern at blue dusk on the platform. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a slim, quiet-looking man with a narrow face, neat short hair, a clean-shaven jaw, melancholy dark eyes. A navy attendant greatcoat (no logos), a navy cap, a RUST-ORANGE scarf (his signature). He stands alone at the buffer stop where the snowy rails end. " + HOKKAIDO,
  "TAKUMI, a Japanese man of about 34, the last attendant of a tiny Hokkaido terminus that closes in 10 days: a ruggedly handsome face, tousled black hair, a strong jaw with stubble, warm crinkled eyes, a guarded smile. A navy attendant greatcoat (no logos), a RUST-ORANGE scarf (his signature), fingerless gloves. He sits on the waiting-room bench by the stove with a steaming mug. " + HOKKAIDO,
 ],
 "r4_rin": [
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: a sleek black shoulder-length bob, sharp dark eyes, a cool confident face that hides a smile. A long camel wool coat and a CHERRY-RED scarf (her signature), a vintage film camera raised to her eye. She stands on the snowy platform. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: long wavy dark-brown hair, rosy cold cheeks, big warm eyes, an open laughing face. An oversized cream down jacket and a CHERRY-RED knit beanie (her signature), a film camera on a strap. She catches snowflakes on the platform, laughing. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: a short choppy black haircut with uneven bangs, small silver hoops, a mischievous, restless face. A black parka and a CHERRY-RED scarf (her signature), a film camera. She crouches low in the snow to frame a shot of the station. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: long straight black hair in a low ponytail, a calm, delicate face, quiet observant eyes. A charcoal wool coat and a CHERRY-RED scarf (her signature), a film camera held low. She looks out through the frosted waiting-room window. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: a messy dark-brown top-knot with loose strands, a few freckles, a tired but curious face, a crooked smile. A navy duffle coat and a CHERRY-RED knitted scarf (her signature), a film camera. She warms her hands at the pot-bellied stove. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: chin-length wavy black hair, round tortoiseshell glasses, a bright, bookish, friendly face. A long olive parka and a CHERRY-RED beret (her signature), a film camera bag across her body. She checks her light meter on the platform. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: thick dark hair in a loose side braid, a strong-featured face with high cheekbones, a direct, slightly guarded gaze. A worn brown leather jacket over a thick sweater and a CHERRY-RED scarf (her signature), a film camera. She walks along the snowy track toward the camera. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: a soft round face, short layered brown hair with wispy bangs, gentle eyes, a shy warm smile. A puffy cream coat and a CHERRY-RED knitted hat-and-scarf (her signature), a film camera. She sits on the waiting-room bench holding a steaming can of coffee. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: long black hair half tied up, a heart-shaped face, a dimple on one side, bright teasing eyes. A long grey wool coat and a CHERRY-RED scarf (her signature), a film camera. She looks back over her shoulder on the snowy platform, mid-laugh. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter: a sharp pixie cut, bold straight brows, a small nose stud, a cool, challenging expression that softens into curiosity. A black wool peacoat and a CHERRY-RED scarf (her signature), a film camera to her eye. She stands at the end of the rails at the buffer stop. " + HOKKAIDO,
 ],
 # ---- 終点 round 5 (10 Nov): Rin with glasses ----
 "r5_rin": [
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: round thin gold wire-rimmed glasses, a sleek black shoulder-length bob, calm dark eyes, a cool face with a hidden smile. A long camel wool coat and a CHERRY-RED scarf (her signature), a vintage film camera. She stands on the snowy platform. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: thick black rectangular glasses, long straight black hair with blunt bangs, a serious, focused face. A charcoal parka and a CHERRY-RED scarf (her signature), a film camera raised to her eye. She frames a shot of the station. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: large round tortoiseshell glasses, long wavy dark-brown hair, rosy cheeks, a warm open laugh. An oversized cream down jacket and a CHERRY-RED knit beanie (her signature), a film camera on a strap. She laughs on the platform as snow falls. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: clear oval acetate glasses, a messy low bun with loose strands, a few freckles, a tired, searching face. A navy duffle coat and a CHERRY-RED knitted scarf (her signature), a film camera. She looks out through the frosted waiting-room window. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: thin black cat-eye glasses, a sharp chin-length black bob, red lipstick, a stylish, confident, slightly teasing look. A black wool peacoat and a CHERRY-RED scarf (her signature), a film camera. She leans against the station wall. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: small round black metal glasses, short tousled pixie-cut hair, small silver earrings, a curious, playful expression. A long olive parka and a CHERRY-RED beret (her signature), a film camera bag across her body. She crouches in the snow photographing the rails. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: slightly oversized square clear-frame glasses, a soft round face, short layered brown hair with wispy bangs, a shy gentle smile. A puffy cream coat and a CHERRY-RED knitted hat-and-scarf (her signature), a film camera. She holds a steaming can of coffee by the pot-bellied stove. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: half-rim silver glasses, long dark hair in a low side braid, a strong-featured face, a direct, slightly guarded gaze. A worn brown leather jacket over a thick sweater and a CHERRY-RED scarf (her signature), a film camera. She walks along the snowy track toward the camera. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: round honey-coloured acetate glasses fogged at the edges from the cold, a wavy ash-brown lob, a dimple, a bright friendly smile. A grey wool coat and a CHERRY-RED scarf (her signature), a film camera. She wipes her glasses on her scarf, laughing, on the platform. " + HOKKAIDO,
  "RIN, a Japanese woman of about 29, a photographer from Tokyo shooting the station's final winter, who ALWAYS wears glasses: bold black browline glasses, thick dark hair in a high ponytail, a sharp, intelligent, quietly intense face. A long black puffer coat and a CHERRY-RED scarf (her signature), a film camera with a light meter. She checks the light at the end of the rails by the buffer stop. " + HOKKAIDO,
 ],
 # ---- 終点 round 6 (11 Nov): younger, youthful rewrite (Takumi 24, Rin 22) ----
 "r6_takumi": [
  'TAKUMI, a strikingly handsome Japanese man of 24, the rookie last attendant of a tiny Hokkaido terminus that closes in 10 days, like a young Japanese film actor: ' + 'soft, slightly long black hair with a natural centre part falling over his brows, clean-shaven, a fine jaw, gentle dark eyes, a shy boyish smile. A navy attendant greatcoat (no logos) over a grey hoodie, a MUSTARD-YELLOW knit beanie (his signature). He brushes snow off the platform bench and glances up, caught off guard.' + " " + HOKKAIDO,
  'TAKUMI, a strikingly handsome Japanese man of 24, the rookie last attendant of a tiny Hokkaido terminus that closes in 10 days, like a young Japanese film actor: ' + 'tousled wavy black hair, a clear-skinned oval face, double-lidded warm eyes, a small dimple, tall and slim. A navy attendant greatcoat (no logos), a MUSTARD-YELLOW knit scarf (his signature). He pours steaming tea from a steel thermos by the glowing pot-bellied stove, smiling to himself.' + " " + HOKKAIDO,
  'TAKUMI, a strikingly handsome Japanese man of 24, the rookie last attendant of a tiny Hokkaido terminus that closes in 10 days, like a young Japanese film actor: ' + 'a sleek modern two-block cut with black hair swept off his forehead, sharp cheekbones, a clean jaw, calm intense eyes that soften when he smiles. A navy attendant greatcoat (no logos) with the collar turned up, a MUSTARD-YELLOW knit beanie (his signature). He stands on the snowy platform, breath misting.' + " " + HOKKAIDO,
  'TAKUMI, a strikingly handsome Japanese man of 24, the rookie last attendant of a tiny Hokkaido terminus that closes in 10 days, like a young Japanese film actor: ' + 'fluffy black hair with soft curtain bangs, a sweet, youthful, clean-shaven face, bright eyes, a wide genuine grin. A grey hoodie under an open navy attendant coat (no logos), a MUSTARD-YELLOW knit beanie (his signature), white earbuds round his neck. He laughs on the platform, snow on his shoulders.' + " " + HOKKAIDO,
  'TAKUMI, a strikingly handsome Japanese man of 24, the rookie last attendant of a tiny Hokkaido terminus that closes in 10 days, like a young Japanese film actor: ' + 'medium-length black hair tucked behind one ear, a refined handsome face, a straight nose, a faint shadow of stubble, quiet thoughtful eyes, a reserved half-smile. A navy attendant greatcoat (no logos), a MUSTARD-YELLOW knit scarf (his signature). He leans in the doorway of the tiny waiting room.' + " " + HOKKAIDO,
  'TAKUMI, a strikingly handsome Japanese man of 24, the rookie last attendant of a tiny Hokkaido terminus that closes in 10 days, like a young Japanese film actor: ' + 'short textured black hair, a fresh athletic look, warm brown eyes, a kind easy smile, broad shoulders. A navy attendant greatcoat (no logos), fingerless gloves, a MUSTARD-YELLOW knit beanie (his signature). He carries a snow shovel along the platform and looks back over his shoulder.' + " " + HOKKAIDO,
 ],
 "r6_rin": [
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress: " + 'shoulder-length dark-brown hair with wispy see-through bangs, rosy cold cheeks, big bright eyes, a playful teasing smile. An oversized cream puffer jacket, CHERRY-RED knit mittens on a string (her signature), a vintage film camera. She lowers the camera on the snowy platform and grins.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress: " + 'long glossy black hair with soft face-framing layers, a delicate heart-shaped face, clear skin, a sweet shy smile. A cream wool duffle coat, a CHERRY-RED knit scarf and mittens (her signature), a vintage film camera on a strap. She warms her hands at the pot-bellied stove.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress: " + 'a soft chin-length bob with airy bangs, a small face, sparkling eyes, a mischievous little grin. A white oversized puffer, a CHERRY-RED knit beanie and mittens (her signature), a vintage film camera raised halfway. She crouches in the snow framing the station.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress: " + 'long wavy light-brown hair loose over a chunky knit, rosy cheeks, gentle doe eyes, a warm open laugh. A camel coat, CHERRY-RED knit mittens on a string (her signature), a vintage film camera. She catches snowflakes on her mitten on the platform, laughing.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress: " + 'dark hair in a messy half-up bun with loose strands and see-through bangs, a fresh natural face, a cute dimple, curious bright eyes. A cream puffer jacket, a CHERRY-RED knit scarf (her signature), a vintage film camera. She looks back over her shoulder at someone, smiling.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress: " + 'a sleek black lob tucked behind her ears, small gold studs, elegant features, a cool confident look that breaks into a bright smile. A long cream wool coat, CHERRY-RED knit mittens (her signature), a vintage film camera. She sits on the platform bench with the camera in her lap.' + " " + HOKKAIDO,
 ],
 # ---- 終点 round 7 (11 Nov): Rin with earmuffs ----
 "r7_rin": [
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress, ALWAYS wearing fluffy faux-fur EARMUFFS over her ears: " + 'CHERRY-RED fluffy earmuffs (her signature), shoulder-length dark-brown hair with wispy see-through bangs, rosy cold cheeks, big bright eyes, a playful teasing smile. An oversized cream puffer jacket, cherry-red knit mittens on a string, a vintage film camera with no visible brand. She lowers the camera on the snowy platform and grins.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress, ALWAYS wearing fluffy faux-fur EARMUFFS over her ears: " + 'WHITE fluffy earmuffs, long glossy black hair with soft face-framing layers, a delicate face, a sweet shy smile. A cream wool duffle coat, a CHERRY-RED knit scarf (her signature), a vintage film camera with no visible brand. She warms her hands at the glowing pot-bellied stove.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress, ALWAYS wearing fluffy faux-fur EARMUFFS over her ears: " + 'CHERRY-RED fluffy earmuffs (her signature), a soft chin-length bob with airy bangs, a small face, sparkling eyes, a mischievous little grin. A white oversized puffer, matching cherry-red mittens, a vintage film camera with no visible brand raised halfway. She crouches in the snow framing the station.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress, ALWAYS wearing fluffy faux-fur EARMUFFS over her ears: " + 'CREAM fluffy earmuffs, dark hair in a messy half-up bun with loose strands and see-through bangs, a fresh natural face, a cute dimple, curious bright eyes. A cream puffer jacket, a CHERRY-RED knit scarf (her signature), a vintage film camera with no visible brand. She looks back over her shoulder at someone, smiling.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress, ALWAYS wearing fluffy faux-fur EARMUFFS over her ears: " + 'CHERRY-RED fluffy earmuffs (her signature), long straight dark-brown hair with see-through bangs, rosy cheeks, gentle doe eyes, a warm open laugh. A camel wool coat over a chunky cream knit, cherry-red mittens on a string, a vintage film camera with no visible brand. She catches snowflakes on her mitten on the platform, laughing.' + " " + HOKKAIDO,
  "RIN, a beautiful Japanese woman of 22, a Tokyo university photography student shooting the station's final days, like a young Japanese film actress, ALWAYS wearing fluffy faux-fur EARMUFFS over her ears: " + 'CHERRY-RED fluffy earmuffs (her signature), a low loose ponytail with wispy bangs and face-framing strands, a fresh youthful face, bright eyes, a shy lopsided smile. An oversized cream puffer jacket, cherry-red knit mittens, a vintage film camera with no visible brand. She sits on the snowy platform bench, hugging the camera to her chest.' + " " + HOKKAIDO,
 ],
}


def main():
    client = mr.genai.Client(vertexai=True, project=gcp_project(),
                             location="global")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, variants in PEOPLE.items():
        for n, who in enumerate(variants, 1):
            dest = OUT / f"{name}_{n}.png"
            if dest.exists():
                print(f"{dest.name}: exists, keeping"); continue
            try:
                mr.gen(client, [f"{who}\n\n{ch.LOOK}"], "3:4", dest)
            except Exception as e:
                print(f"{dest.name}: FAILED {e!r}")
            time.sleep(2)
    print("S3CAST_DONE")


if __name__ == "__main__":
    main()
