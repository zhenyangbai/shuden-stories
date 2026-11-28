"""Season N — <JP title> <English title>. Writes episodes/lasttrain_sNeNN_*.json.

Start a new season:
    cp seasons/_template.py seasons/s3_terminus.py      # then fill in the TODOs
    python3 seasons/s3_terminus.py --dry-run             # check it builds
    python3 seasons/s3_terminus.py --only 1              # write ep 1's JSON only

Then, for each episode (see README.md → "Making an episode"):
    refs s3 1                                   reference frame(s) → refs_s3e01/opening.png (+ switch refs)
    episodes/lasttrain_s3e01_<slug>.json --shots 1 --takes 3     … shot by shot, pick a take, copy to shotNN.mp4
    refs musicopts episodes/<ep>.json           4 music options → user picks → S.music_override[n]
    episodes/<ep>.json  then  refs hook episodes/<ep>.json       assemble + hook caption → FINAL
    python3 series.py lock episodes/<ep>.json   and add S.lock(n) below, so later edits to this file can't change it

Note: `refs sN M` in make_refs.py only knows s2 for now; s3 needs the one-line extension noted in README.md.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from series import Season, INNER, PORTRAIT_REF, LIPS_SILENT, NOBODY_ELSE, DOORS_SHUT  # noqa: E402,F401

# ---------------------------------------------------------------------------------------------------------------
# Season settings
# ---------------------------------------------------------------------------------------------------------------
MUSIC = ("TODO default score for the season, e.g. 'Sparse felt piano and soft strings, around 66 BPM, starting almost "
         "inaudibly from the very first second.' {extra}")
S = Season(code="sN",                         # TODO e.g. "s3" → files lasttrain_s3eNN_*, refs refs_s3eNN
           title="TODO English title",         # used in the JSON title: "<title> — Ep 1: …"
           tag_label="TODO 漢字 ENGLISH TITLE",  # end-of-episode caption: "<tag_label> · Ep N" / "· Final episode"
           music=MUSIC,
           music_volume=0.30)                  # the level the user settled on in S2
tag, episode = S.tag, S.episode

# ---------------------------------------------------------------------------------------------------------------
# Cast — one string per character. Start with "NAME (matches the reference photos of …)" so the model ties the
# text to the portrait refs; describe hair, face, signature item; end with "Voice: …" (Omni uses it for on-camera lines).
# Portraits: portraits/final/<name>_{source,front,three_quarter,full}.png (make them with charsheet.py).
# ---------------------------------------------------------------------------------------------------------------
LEAD_A = ("TODO (matches the reference photos of the …): a Japanese … of about …; hair …, face …, signature item …. "
          "Voice: ….")
LEAD_B = ("TODO …")

# Wardrobe per episode (identical in every shot of that episode).
WEAR1 = ("WARDROBE (identical in every shot): TODO …")

# Locations — say what is where, then FIXED CAMERA + framing. No readable text anywhere.
PLACE1 = ("TODO a … : … runs ACROSS the frame …; behind it …. No signs, no lettering, no readable text anywhere. "
          "FIXED CAMERA: a locked-off, eye-level, STRAIGHT-ON frontal medium shot …. This exact angle never changes. "
          + NOBODY_ELSE)

# ---------------------------------------------------------------------------------------------------------------
# Episodes — 4 shots × 8 s. Every shot prompt: one continuous take, [0-3s] style beats, who speaks when.
# Speaking shot keys: "speaker", "line" (Japanese, exact), "caption", "caption_parts" [[start, end, text], …].
# Silent shot: "mute": True (+ optional "voiceover": {"text", "at", "voice": "Aoede", "style", "gain"}).
# Always: "audio": what the shot should sound like ("No other voices.").
# ---------------------------------------------------------------------------------------------------------------
episode(1, "slug", "Ep 1: TODO title", [LEAD_A, LEAD_B], WEAR1, PLACE1,
        "TODO time of day, weather, light. MOOD: ….",
        "TODO opening reference frame: who is where, pose, expression, light.",
        [
            {"prompt": ("One continuous take, the frame never moves. Both already as in the reference. "
                        "[0-3s] TODO … SPEAKING ALOUD, lips visibly moving in sync. [3-8s] … " + LIPS_SILENT),
             "speaker": "TODO (speaking aloud with clearly visible lip movement; saying exactly these words, nothing added)",
             "line": "TODO 日本語のセリフ。",
             "caption": "\"TODO English\"",
             "caption_parts": [[0.3, 3.0, "\"TODO English\""]],
             "audio": "TODO ambience, the line. No other voices."},
            # … shots 2–4; put tag(1) in the last shot's caption_parts, e.g. [6.2, 7.95, tag(1)]
        ],
        # switch=[{"shot": 3, "refs": "refs_sNe01b", "ref_prompt": "TODO the arriving train/person at its END position"}],
        )

# Hook caption shown 0–3.6 s at the top (every episode opens on its hook).
S.hooks.update({1: "TODO hook line one.\nTODO line two."})
# Music candidates for `refs musicopts` (don't name real artists — Lyria refuses), and the user's pick.
S.music_options.update({1: {"A_piano": "TODO …", "B_guitar": "TODO …", "C_strings": "TODO …", "D_citypop": "TODO …"}})
S.music_override.update({})          # e.g. {1: ("the chosen style prompt", 0.30)}
# Finished episodes: lock them so this file can't change their JSON any more.
# S.lock(1)

if __name__ == "__main__":
    S.main()
