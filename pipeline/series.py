"""Shared building blocks for every 終電 Last Train Stories season.

A season file (seasons/sN_*.py) describes only what is unique to that season: cast, wardrobes,
locations, episodes, hooks and music. Everything else lives here:

    from series import Season, LOOK, KEEP, INNER

    S = Season(code="s3", title="The Terminus", tag_label="終点 THE TERMINUS",
               music="Sparse piano and soft strings in falling snow. {extra}")
    S.episode(1, "platform", "Ep 1: Ten days left", [TAKUMI, RIN], WEAR1, PLATFORM, "deep winter…", "ref prompt…", [shots…])
    S.hooks[1] = "This station closes in 10 days."
    S.music_options[1] = {"A_piano": "…", "B_strings": "…"}
    S.music_override[1] = ("chosen style…", 0.30)
    S.lock(6)                     # protect a hand-edited episode JSON (see below)
    S.main()                      # python3 seasons/s3_terminus.py [--only N] [--dry-run]

Each episode becomes episodes/lasttrain_<code>eNN_<slug>.json; the `lasttrain_` prefix makes run.sh use drama.py.

Locking: once an episode's JSON has been edited by hand (takes, caption timings, revoice keys…), call
S.lock(n). A locked episode is never rewritten: S.main() restores it from
output/<episode>/episode_locked.json if present, otherwise leaves the current JSON alone.
Lock a finished episode with:  python3 series.py lock episodes/<episode>.json
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent

# The house look shared by every season (from Season 1). Seasons can append to it via `look_extra`.
LOOK = ("Photorealistic live-action Japanese TV drama, indistinguishable from real footage: shot on a digital cinema camera "
        "with a vintage 35mm prime lens at a wide aperture. Natural skin with pores and subtle imperfections, individual hair "
        "strands, real fabric texture and weight, the look of Kodak Portra 400 film: soft organic grain, gentle halation around "
        "lights, a WARM colour grade — amber and honey lamplight, warm natural skin tones, deep soft shadows with only a hint of "
        "teal — intimate and nostalgic, never cold or clinical; shallow depth of field with creamy bokeh. Naturalistic, understated acting in the style of quiet Japanese independent cinema: small glances, breathing, "
        "blinking, hesitations, nothing theatrical. Real-world physics: people have weight, feet stay planted, bodies settle "
        "into seats, hands hold objects firmly, nothing passes through anything. LOCKED-OFF CAMERA: the frame never moves. "
        "Vertical 9:16 framing. All characters are fictional adults. No readable text anywhere: no signs, posters, menus, "
        "labels, logos, numbers, screens with writing or clock faces — any signage or packaging is soft, blurred and unreadable. ")
KEEP = " Keep every character's face, hair, age and outfit IDENTICAL in every shot."
INNER = "{who}'s INNER VOICE (voice-over, lips stay closed)"
FILM = "quiet, romantic Japanese live-action TV drama"
HOOK_WINDOW = (0, 3.6)   # seconds the top hook caption stays on screen

# Prompt snippets that fixed recurring problems in S1/S2 — reuse them in shot and location prompts.
LIPS_SILENT = ("Whoever is not speaking, and the speaker after their line, is SILENT: lips PRESSED TOGETHER, mouth "
               "completely still.")                      # S2 ep 6: stops listeners mouthing words
NOBODY_ELSE = ("The place is otherwise completely EMPTY: no other people, no passers-by, nobody at the edges of the frame, "
               "ever.")                                  # S2 ep 10: an extra drifted in at the frame edge
DOORS_SHUT = ("ALL ITS DOORS STAY FIRMLY SHUT while it moves — closed doors, no openings; it comes to a full stop and then "
              "stays completely still.")                 # S2 eps 1 and 10: trains arrived with doors open
PORTRAIT_REF = "portraits/final/{name}_front.png"         # add to a refs_ folder when a character enters mid-episode


def locked_copy(name):
    return ROOT / "output" / name / "episode_locked.json"


class Season:
    def __init__(self, code, title, tag_label, music, resolution="1080p", music_volume=0.24, film=FILM,
                 look=LOOK, look_extra=""):
        self.code, self.title, self.tag_label = code, title, tag_label
        self.default_music, self.resolution, self.music_volume = music, resolution, music_volume
        self.film, self.look = film, look + look_extra
        self.eps = []              # [(name, json dict)]
        self.hooks = {}            # n -> hook caption text
        self.music_options = {}    # n -> {key: style prompt}   (for `refs musicopts`)
        self.music_override = {}   # n -> (style prompt, volume)  (the user's pick)
        self.locked = {}           # n -> path of the frozen JSON (or None = keep current file)

    # -- building ---------------------------------------------------------------------------
    def tag(self, n, last=10):
        """End-of-episode series caption, e.g. '始発 THE FIRST TRAIN · Ep 3'."""
        return f"{self.tag_label} · Ep {n}" if n < last else f"{self.tag_label} · Final episode"

    def name(self, n, slug):
        return f"lasttrain_{self.code}e{n:02d}_{slug}"

    def episode(self, n, slug, title, people, wear, place, season, ref, shots, music_extra="", switch=None, trim_end=0,
                **extra):
        """Register one episode. `people` = character description strings, `wear` = wardrobe text,
        `place` = location text, `season` = time/light/mood text, `ref` = prompt for the opening reference frame,
        `shots` = list of shot dicts, `switch` = refs_switch entries. Extra keyword args go straight into the JSON."""
        ep = {"title": f"{self.title} — {title}", "resolution": self.resolution, "music_volume": self.music_volume,
              "film": self.film, "refs": f"refs_{self.code}e{n:02d}", "voice": True, "captions": True,
              "character": " ".join(people) + " " + wear + KEEP,
              "style": self.look + "LOCATION (everything happens here): " + place + " SEASON: " + season,
              "music": self.default_music.format(extra=music_extra).strip(),
              "ref_prompt": ref, "shots": shots}
        if switch:
            ep["refs_switch"] = switch
        if trim_end:
            ep["trim_end"] = trim_end
        ep.update(extra)
        self.eps.append((self.name(n, slug), ep))
        return ep

    def lock(self, n, path=None):
        """Never regenerate episode n; restore it from `path` (default output/<episode>/episode_locked.json)."""
        self.locked[n] = path

    # -- writing ----------------------------------------------------------------------------
    def number(self, name):
        return int(name[len(f"lasttrain_{self.code}e"):][:2])

    def build(self):
        out = []
        for name, ep in self.eps:
            n = self.number(name)
            ep = dict(ep)
            # A shot with only "caption_parts" (no "caption"/"line") got no caption cue, so drama.py dropped its
            # parts (inner thoughts, end tags). Give it a caption so the parts are burned in. (Fixed 22 Nov 2026.)
            ep["shots"] = [dict(sh, caption=sh["caption_parts"][0][2])
                           if sh.get("caption_parts") and not (sh.get("caption") or sh.get("line")) else sh
                           for sh in ep["shots"]]
            if n in self.music_options:
                ep["music_options"] = self.music_options[n]
            if n in self.music_override:
                ep["music"], ep["music_volume"] = self.music_override[n]
            if n in self.hooks:
                ep["hook"] = {"text": self.hooks[n], "start": HOOK_WINDOW[0], "end": HOOK_WINDOW[1]}
            out.append((n, name, ep))
        return out

    def write(self, only=None, dry_run=False):
        for n, name, ep in self.build():
            if only and n not in only:
                continue
            dest = ROOT / "episodes" / f"{name}.json"
            if n in self.locked:
                src = pathlib.Path(self.locked[n]) if self.locked[n] else locked_copy(name)
                src = src if src.is_absolute() else ROOT / src
                if src.exists() and not dry_run:
                    dest.write_text(src.read_text())
                print(f"{name}: LOCKED ({'restored from ' + str(src.relative_to(ROOT)) if src.exists() else 'kept as is'})")
                continue
            text = json.dumps(ep, indent=2, ensure_ascii=False)
            if not dry_run:
                dest.write_text(text)
            print(name, len(ep["shots"]), "(dry run)" if dry_run else "")

    def main(self, argv=None):
        argv = sys.argv[1:] if argv is None else argv
        only = {int(a) for a in argv[argv.index("--only") + 1].split(",")} if "--only" in argv else None
        self.write(only=only, dry_run="--dry-run" in argv)


if __name__ == "__main__" and sys.argv[1:2] == ["lock"]:
    # python3 series.py lock episodes/<episode>.json  -> freeze the current JSON as output/<episode>/episode_locked.json
    for p in sys.argv[2:]:
        p = pathlib.Path(p)
        dest = locked_copy(p.stem)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(p.read_text())
        print("locked", p.stem, "->", dest.relative_to(ROOT))
