"""YouTube channel art for The Last Train (Nano Banana 2.1)."""
from env import gcp_project
import sys
import os
import pathlib
import time

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "branding"
LOOK = ("A cinematic still in the warm style of Kodak Portra 400 film: soft grain, amber sodium lamplight, deep soft shadows, "
        "gentle halation, nostalgic and tender, a small old Japanese country station at night with a wooden canopy and a "
        "cherry tree in bloom. Photorealistic. No text, no letters, no logos, no watermark.")
ITEMS = {
 "avatar_couple": ("1:1", ["refs_s1e01c/opening.png"],
   "Square image for a small circular YouTube profile picture: a closer, centred view of the SAME two people from the attached "
   "still — Saki (brown bob, mustard scarf, beige trench) and Ren (gold round glasses, dark coat, grey scarf) — sitting side "
   "by side on the old wooden bench, framed from the knees up, centred and filling the middle of the frame, a warm hanging "
   "lamp glowing above them between their heads and a few cherry blossoms behind. Simple, uncluttered, readable when small."),
 "avatar_bench": ("1:1", ["refs_s1e01/opening.png"],
   "Square image for a small circular YouTube profile picture: the old wooden station bench from the attached still, now "
   "completely EMPTY, centred, under a single warm hanging lamp in a pool of amber light, a few cherry petals on the seat, "
   "darkness and soft blossom bokeh around it. Very simple and iconic, readable when small."),
 "avatar_can": ("1:1", ["refs_s1e01c/opening.png"],
   "Square image for a small circular YouTube profile picture: a close-up of ONE small sealed can of hot tea standing on the "
   "worn honey-coloured wooden slats of the station bench, a single cherry petal resting beside it, warm lamplight from above, "
   "soft blossom bokeh behind. Very simple and iconic, readable when small. The can has no readable text."),
 "banner": ("16:9", ["refs_s1e01c/opening.png"],
   "Wide YouTube channel banner: the same little station at night seen from further back and wider — the long wooden canopy "
   "with a row of warm hanging lamps, the cherry tree in full bloom, the empty tracks, and the SAME two people from the "
   "attached still sitting small on the bench exactly in the CENTRE of the image. Lots of calm dark sky and soft blossom "
   "above and around them; nothing important near the edges. Cinematic, peaceful, nostalgic."),
 "banner_tail_lights": ("16:9", ["branding/banner.png", "branding/avatar_bench.png"],
   "Wide YouTube channel banner: a slightly angled three-quarter view looking down the SAME old wooden country station "
   "platform past midnight in warm amber sodium lamplight. In the horizontal middle strip of the frame (left-of-centre to "
   "centre), the empty honey-coloured wooden bench sits under a warm hanging lamp with a few fallen cherry petals on the "
   "slats and the cherry tree in full bloom behind the fence. Further down the railway tracks on the right side of the "
   "middle band, two small glowing red tail lights of the departed last train recede into the dark night distance, casting "
   "a soft red reflection along the steel rails. Completely empty of people. Lots of calm dark sky above and dark ballast "
   "below so all key visual detail sits inside the central horizontal strip. Cinematic, nostalgic, peaceful."),
 "banner_asymmetrical": ("16:9", ["branding/banner.png", "branding/avatar_bench.png"],
   "Wide YouTube channel banner: the SAME old wooden country station at night seen from across the tracks, but composed "
   "asymmetrically for a title overlay: the weathered wooden platform canopy with warm amber hanging lamps, the empty "
   "honey-coloured wooden bench, and the glowing cherry blossom tree are positioned on the RIGHT half of the central "
   "horizontal band, while the LEFT half of the central horizontal band looks out over calm, dark, uncluttered night sky "
   "and soft distant warm bokeh above the dark tracks, leaving clean dark negative space on the left for typography. "
   "Completely empty of people. No signs or text anywhere."),
 "banner_still_life": ("16:9", ["branding/banner.png", "branding/avatar_can.png"],
   "Wide YouTube channel banner: straight-on architectural wide view of the SAME old wooden country station at night from "
   "across the tracks — the weathered wooden canopy with its row of warm amber hanging lamps, the blooming cherry tree on "
   "the right, a softly glowing drinks vending machine (blurred, no readable text) near the right end of the platform, and "
   "the honey-coloured wooden bench in the exact CENTRE of the frame, completely empty of people except for ONE small warm "
   "can of tea resting on the wooden seat under the central hanging lamp. Remove any station sign on the left so the framing "
   "is clean and uncluttered. Lots of calm dark night sky above and dark tracks below."),
 "banner_s2_couple": ("16:9", ["refs_s2e01/opening.png"],
   "Wide 16:9 cinematic still of the SAME tiny old open-air seaside station before dawn (4:58 a.m.) seen from further back "
   "and wider: the short weathered concrete platform with its small wooden canopy on painted iron posts, ONE old-fashioned "
   "hanging lamp casting a warm amber pool of light, rusted white railings, and beyond the single railway track the calm "
   "Seto Inland Sea with dark island silhouettes under a deep pre-dawn blue sky fading to a thin band of pale peach at the "
   "horizon. In the exact CENTRE of the frame, the SAME two people from the attached still — Hana (olive quilted jacket, "
   "chunky sky-blue knit scarf, canvas tote on lap) on the left end of the honey-coloured wooden bench and Sota (dark "
   "charcoal hooded parka, black over-ear headphones around his neck, hands in pockets) on the right end — sit facing the "
   "camera. Clean, uncluttered, no text or signs anywhere."),
 "banner_s2_empty": ("16:9", ["refs_s2e01/opening.png"],
   "Wide 16:9 cinematic still of the SAME tiny old open-air seaside station before dawn (4:58 a.m.) seen from further back "
   "and wider: the short weathered concrete platform with its small wooden canopy on painted iron posts, ONE old-fashioned "
   "hanging lamp casting a warm amber pool of light, rusted white railings, a small cherry blossom tree in pale bloom near "
   "the left edge of the platform, and beyond the single railway track the calm Seto Inland Sea with dark island silhouettes "
   "under a deep pre-dawn blue sky fading to a thin band of pale peach at the horizon. In the exact CENTRE of the frame sits "
   "the worn honey-coloured wooden bench with dark-green iron armrests, COMPLETELY EMPTY of people, with ONE small plain "
   "brown paper bakery bag resting alone on the wooden slats under the warm amber lamp. Clean, uncluttered, no text or signs."),
 "s2_sota_alone_9x16": ("9:16", ["refs_s2e01/opening.png"],
   "Vertical 9:16 still with the EXACT same camera angle, framing, lighting, bench, canopy lamp, railing, and Seto Inland Sea "
   "background as the attached image, EXCEPT the woman on the left end of the bench is removed so the left side of the worn "
   "honey-coloured wooden bench is completely empty, while the SAME man (Sota: shaggy dark-brown hair, dark charcoal hooded "
   "parka, black over-ear headphones around his neck, hands in pockets) sits alone on the right end of the bench. Photorealistic."),
 "s2_bench_empty_9x16": ("9:16", ["refs_s2e01/opening.png"],
   "Vertical 9:16 still with the EXACT same camera angle, framing, lighting, bench, canopy lamp, railing, and Seto Inland Sea "
   "background as the attached image, EXCEPT both people are gone so the worn honey-coloured wooden bench with dark-green iron "
   "armrests is COMPLETELY EMPTY of people, with ONE small plain brown paper bakery bag resting alone on the wooden slats. Photorealistic."),
 "s2_bench_clean_9x16": ("9:16", ["refs_s2e01/opening.png"],
   "Vertical 9:16 still with the EXACT same camera angle, framing, lighting, bench, canopy lamp, railing, and Seto Inland Sea "
   "background as the attached image, EXCEPT both people and their bags are completely gone so the worn honey-coloured wooden "
   "bench with dark-green iron armrests is 100% EMPTY with nothing on the seat slats. Photorealistic."),
}


def make_youtube_banners():
    import subprocess

    ff = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
    if not pathlib.Path(ff).exists():
        ff = "ffmpeg"

    W, H = 2560, 1440
    SAFE_W, SAFE_H = 1546, 423
    sx0, sy0 = (W - SAFE_W) // 2, (H - SAFE_H) // 2  # 507, 508

    jp_font = "/System/Library/Fonts/ヒラギノ明朝 ProN.ttc"
    en_font = "/System/Library/Fonts/Palatino.ttc"

    # Shift up slightly (keeping true 16:9 aspect ratio) so the bench & lamps sit squarely inside the vertical safe zone (y=508..931)
    crop_tail = f"scale=2844:1600:flags=lanczos,crop={W}:{H}:260:155"
    crop_std = f"scale=2844:1600:flags=lanczos,crop={W}:{H}:142:155"

    jobs = [
        ("banner_tail_lights.png", "youtube_banner_1_tail_lights.png", "banner_1_safearea.jpg", crop_tail),
        ("banner_asymmetrical.png", "youtube_banner_2_typography.png", "banner_2_safearea.jpg",
         (f"{crop_std},"
          f"drawtext=fontfile='{jp_font}':text='終電':fontsize=116:fontcolor=0xF8ECD8@0.96:"
          f"shadowcolor=0x0A0806@0.85:shadowx=3:shadowy=4:x={sx0 + 96}:y={sy0 + 78},"
          f"drawbox=x={sx0 + 100}:y={sy0 + 220}:w=370:h=2:color=0xE6B978@0.82:t=fill,"
          f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=35:fontcolor=0xF2E1C6@0.95:"
          f"shadowcolor=0x0A0806@0.85:shadowx=2:shadowy=2:x={sx0 + 100}:y={sy0 + 242},"
          f"drawtext=fontfile='{en_font}':text='A   Q U I E T   J A P A N E S E   D R A M A':fontsize=20:"
          f"fontcolor=0xD2BEA5@0.85:shadowcolor=0x0A0806@0.8:shadowx=1:shadowy=2:x={sx0 + 102}:y={sy0 + 294}")),
        ("banner_asymmetrical.png", "youtube_banner_2_clean.png", None, crop_std),
        ("banner_still_life.png", "youtube_banner_3_still_life.png", "banner_3_safearea.jpg", crop_std),
    ]

    for src_name, yt_name, prev_name, vf in jobs:
        src = OUT / src_name
        if not src.exists():
            continue
        yt_dest = OUT / yt_name
        if yt_dest.exists() and (not prev_name or (OUT / prev_name).exists()):
            continue
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf", vf, "-frames:v", "1", str(yt_dest)],
                       check=True)
        print(f"  ✓ {yt_dest.relative_to(ROOT)}")

        if prev_name:
            prev_dest = OUT / prev_name
            pvf = f"drawbox=x={sx0}:y={sy0}:w={SAFE_W}:h={SAFE_H}:color=white@0.9:t=5,scale=1280:720:flags=lanczos"
            subprocess.run([ff, "-y", "-v", "error", "-i", str(yt_dest), "-vf", pvf, "-frames:v", "1",
                            "-q:v", "2", str(prev_dest)], check=True)
            print(f"  ✓ {prev_dest.relative_to(ROOT)}")


def make_youtube_watermarks():
    import subprocess
    if (OUT / "watermark_options_preview.jpg").exists():
        return

    ff = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
    if not pathlib.Path(ff).exists():
        ff = "ffmpeg"

    jp_font = "/System/Library/Fonts/ヒラギノ明朝 ProN.ttc"
    en_font = "/System/Library/Fonts/Palatino.ttc"

    # Render at 600x600 RGBA and downsample to 150x150 with Lanczos for 4x supersampled anti-aliasing
    # 1. Hanko stamp (vertical 終 / 電 inside a warm vermilion seal, transparent outside)
    w1 = OUT / "youtube_watermark_1_stamp.png"
    vf1 = (
        "format=rgba,"
        # Rounded square seal border (x=110..490, y=50..550) using geq for clean rounded corners
        "geq="
        "r='if(lt(pow(max(abs(X-300)-140,0),2)+pow(max(abs(Y-300)-200,0),2),2500),"
        "if(gt(pow(max(abs(X-300)-118,0),2)+pow(max(abs(Y-300)-178,0),2),2500),218,18),0)':"
        "g='if(lt(pow(max(abs(X-300)-140,0),2)+pow(max(abs(Y-300)-200,0),2),2500),"
        "if(gt(pow(max(abs(X-300)-118,0),2)+pow(max(abs(Y-300)-178,0),2),2500),72,12),0)':"
        "b='if(lt(pow(max(abs(X-300)-140,0),2)+pow(max(abs(Y-300)-200,0),2),2500),"
        "if(gt(pow(max(abs(X-300)-118,0),2)+pow(max(abs(Y-300)-178,0),2),2500),52,10),0)':"
        "a='if(lt(pow(max(abs(X-300)-140,0),2)+pow(max(abs(Y-300)-200,0),2),2500),"
        "if(gt(pow(max(abs(X-300)-118,0),2)+pow(max(abs(Y-300)-178,0),2),2500),235,140),0)',"
        f"drawtext=fontfile='{jp_font}':text='終':fontsize=182:fontcolor=0xF8ECD8@0.96:"
        "shadowcolor=0x000000@0.6:shadowx=3:shadowy=3:x=(w-text_w)/2:y=84,"
        f"drawtext=fontfile='{jp_font}':text='電':fontsize=182:fontcolor=0xF8ECD8@0.96:"
        "shadowcolor=0x000000@0.6:shadowx=3:shadowy=3:x=(w-text_w)/2:y=298,"
        "scale=150:150:flags=lanczos"
    )
    subprocess.run([ff, "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black@0.0:s=600x600:d=1,format=rgba",
                    "-vf", vf1, "-frames:v", "1", str(w1)], check=True)
    print(f"  ✓ {w1.relative_to(ROOT)}")

    # 2. Floating Minimal Typography (終電 + amber line + LAST TRAIN on pure transparent background)
    w2 = OUT / "youtube_watermark_2_minimal_kanji.png"
    vf2 = (
        "format=rgba,"
        f"drawtext=fontfile='{jp_font}':text='終電':fontsize=220:fontcolor=0xF8ECD8@0.96:"
        "shadowcolor=0x080604@0.88:shadowx=5:shadowy=6:x=(w-text_w)/2:y=115,"
        "drawbox=x=85:y=374:w=430:h=6:color=0xE6B978@0.92:t=fill:replace=1,"
        f"drawtext=fontfile='{en_font}':text='L A S T   T R A I N':fontsize=54:fontcolor=0xE6B978@0.96:"
        "shadowcolor=0x080604@0.9:shadowx=3:shadowy=4:x=(w-text_w)/2:y=412,"
        "scale=150:150:flags=lanczos"
    )
    subprocess.run([ff, "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black@0.0:s=600x600:d=1,format=rgba",
                    "-vf", vf2, "-frames:v", "1", str(w2)], check=True)
    print(f"  ✓ {w2.relative_to(ROOT)}")

    # 3. Midnight Station Plaque Badge (rounded dark amber-bordered plaque with 終電 / 00:30 / LAST TRAIN)
    w3 = OUT / "youtube_watermark_3_station_badge.png"
    vf3 = (
        "format=rgba,"
        "geq="
        "r='if(lt(pow(max(abs(X-300)-220,0),2)+pow(max(abs(Y-300)-220,0),2),3600),"
        "if(gt(pow(max(abs(X-300)-204,0),2)+pow(max(abs(Y-300)-204,0),2),3600),230,16),0)':"
        "g='if(lt(pow(max(abs(X-300)-220,0),2)+pow(max(abs(Y-300)-220,0),2),3600),"
        "if(gt(pow(max(abs(X-300)-204,0),2)+pow(max(abs(Y-300)-204,0),2),3600),185,14),0)':"
        "b='if(lt(pow(max(abs(X-300)-220,0),2)+pow(max(abs(Y-300)-220,0),2),3600),"
        "if(gt(pow(max(abs(X-300)-204,0),2)+pow(max(abs(Y-300)-204,0),2),3600),120,12),0)':"
        "a='if(lt(pow(max(abs(X-300)-220,0),2)+pow(max(abs(Y-300)-220,0),2),3600),"
        "if(gt(pow(max(abs(X-300)-204,0),2)+pow(max(abs(Y-300)-204,0),2),3600),235,195),0)',"
        f"drawtext=fontfile='{en_font}':text='0 0 \\: 3 0':fontsize=46:fontcolor=0xE6B978@0.9:"
        "x=(w-text_w)/2:y=96,"
        f"drawtext=fontfile='{jp_font}':text='終電':fontsize=190:fontcolor=0xF8ECD8@0.98:"
        "shadowcolor=0x000000@0.7:shadowx=3:shadowy=4:x=(w-text_w)/2:y=175,"
        "drawbox=x=115:y=398:w=370:h=5:color=0xE6B978@0.75:t=fill,"
        f"drawtext=fontfile='{en_font}':text='L A S T   T R A I N':fontsize=44:fontcolor=0xF2E1C6@0.92:"
        "x=(w-text_w)/2:y=428,"
        "scale=150:150:flags=lanczos"
    )
    subprocess.run([ff, "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black@0.0:s=600x600:d=1,format=rgba",
                    "-vf", vf3, "-frames:v", "1", str(w3)], check=True)
    print(f"  ✓ {w3.relative_to(ROOT)}")

    # 4. Circular Warm Tea Can Icon (from avatar_can.png with warm gold circular rim and transparent outer corners)
    w4 = OUT / "youtube_watermark_4_tea_can.png"
    can_src = OUT / "avatar_can.png"
    if can_src.exists():
        vf4 = (
            "scale=600:600:flags=lanczos,format=rgba,"
            "geq="
            "r='if(lt(hypot(X-300,Y-300),280),if(gt(hypot(X-300,Y-300),264),230,r(X,Y)),0)':"
            "g='if(lt(hypot(X-300,Y-300),280),if(gt(hypot(X-300,Y-300),264),185,g(X,Y)),0)':"
            "b='if(lt(hypot(X-300,Y-300),280),if(gt(hypot(X-300,Y-300),264),120,b(X,Y)),0)':"
            "a='if(lt(hypot(X-300,Y-300),280),255,0)',"
            "scale=150:150:flags=lanczos"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(can_src), "-vf", vf4, "-frames:v", "1", str(w4)],
                       check=True)
        print(f"  ✓ {w4.relative_to(ROOT)}")

    # Create a side-by-side preview card showing all 4 watermarks over a dark station background
    preview = OUT / "watermark_options_preview.jpg"
    bg = OUT / "banner_tail_lights.png"
    if bg.exists() and w4.exists():
        filter_complex = (
            "[0:v]crop=1200:360:150:540,boxblur=8:2,drawbox=x=0:y=0:w=1200:h=360:color=black@0.45:t=fill[bg];"
            "[1:v]scale=180:180:flags=neighbor[m1];"
            "[2:v]scale=180:180:flags=neighbor[m2];"
            "[3:v]scale=180:180:flags=neighbor[m3];"
            "[4:v]scale=180:180:flags=neighbor[m4];"
            "[bg][m1]overlay=65:110[p1];"
            "[p1][m2]overlay=355:110[p2];"
            "[p2][m3]overlay=645:110[p3];"
            "[p3][m4]overlay=935:110,"
            f"drawtext=fontfile='{en_font}':text='1. Hanko Seal':fontsize=24:fontcolor=0xF8ECD8:x=82:y=45,"
            f"drawtext=fontfile='{en_font}':text='2. Floating Kanji':fontsize=24:fontcolor=0xF8ECD8:x=358:y=45,"
            f"drawtext=fontfile='{en_font}':text='3. Station Badge':fontsize=24:fontcolor=0xF8ECD8:x=652:y=45,"
            f"drawtext=fontfile='{en_font}':text='4. Warm Tea Can':fontsize=24:fontcolor=0xF8ECD8:x=942:y=45"
        )
        subprocess.run([
            ff, "-y", "-v", "error",
            "-i", str(bg), "-i", str(w1), "-i", str(w2), "-i", str(w3), "-i", str(w4),
            "-filter_complex", filter_complex, "-frames:v", "1", "-q:v", "2", str(preview)
        ], check=True)
        print(f"  ✓ {preview.relative_to(ROOT)}")


def make_instagram_assets():
    import subprocess

    ff = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
    if not pathlib.Path(ff).exists():
        ff = "ffmpeg"

    ig_dir = OUT / "instagram"
    ig_dir.mkdir(exist_ok=True)

    jp_font = "/System/Library/Fonts/ヒラギノ明朝 ProN.ttc"
    en_font = "/System/Library/Fonts/Palatino.ttc"

    # A. 10 Reel / TikTok Covers (1080x1920 9:16, with typography inside the 3:4 center grid crop y=240..1680)
    reel_specs = [
        ("refs_s1e01c/opening.png", "reel_cover_ep01.png", "EPISODE 01", "The Platform", r"Spring · 00\:30"),
        ("refs_s1e02c/opening.png", "reel_cover_ep02.png", "EPISODE 02", "The Ramen Shop", r"Early Summer · 00\:40"),
        ("refs_s1e03/opening.png", "reel_cover_ep03.png", "EPISODE 03", "The Riverbank", r"Midsummer · 20\:30"),
        ("refs_s1e04b/opening.png", "reel_cover_ep04.png", "EPISODE 04", "The Café", r"Autumn · 08\:30"),
        ("refs_s1e05/opening.png", "reel_cover_ep05.png", "EPISODE 05", "The Konbini", r"Late Autumn · 02\:00"),
        ("refs_s1e06/opening.png", "reel_cover_ep06.png", "EPISODE 06", "The Laundromat", r"Early Winter · 01\:15"),
        ("refs_s1e07/opening.png", "reel_cover_ep07.png", "EPISODE 07", "The Izakaya", r"Winter · 23\:45"),
        ("refs_s1e08/opening.png", "reel_cover_ep08.png", "EPISODE 08", "The Shrine", r"New Year · 00\:10"),
        ("refs_s1e09/opening.png", "reel_cover_ep09.png", "EPISODE 09", "The Footbridge", r"Early Spring · 17\:45"),
        ("refs_s1e10/opening.png", "reel_cover_ep10.png", "FINAL EPISODE", "The Last Train", r"Spring · 00\:30"),
    ]
    for src_rel, out_name, ep_num, title, sub in reel_specs:
        src = ROOT / src_rel
        dest = ig_dir / out_name
        if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
            continue
        # Subtle dark gradient band near the bottom of the 3:4 grid safe zone (y=1260..1620) so text is crisp on the grid
        vf = (
            "scale=1080:1920:flags=lanczos,"
            "drawbox=x=0:y=1270:w=1080:h=340:color=0x080604@0.58:t=fill,"
            "drawbox=x=90:y=1270:w=900:h=2:color=0xE6B978@0.75:t=fill,"
            f"drawtext=fontfile='{jp_font}':text='終電':fontsize=46:fontcolor=0xF8ECD8@0.92:"
            "x=95:y=1305,"
            f"drawtext=fontfile='{en_font}':text='{ep_num}':fontsize=28:fontcolor=0xE6B978@0.95:"
            "x=215:y=1318,"
            f"drawtext=fontfile='{en_font}':text='{title}':fontsize=64:fontcolor=0xF8ECD8@0.98:"
            "shadowcolor=0x000000@0.8:shadowx=2:shadowy=3:x=95:y=1380,"
            f"drawtext=fontfile='{en_font}':text='{sub}':fontsize=28:fontcolor=0xD2BEA5@0.88:"
            "x=98:y=1470,"
            "drawbox=x=90:y=1608:w=900:h=2:color=0xE6B978@0.45:t=fill"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf", vf, "-frames:v", "1", str(dest)],
                       check=True)
        print(f"  ✓ {dest.relative_to(ROOT)}")

    # A2. Season 2 (始発 The First Train) Reel / TikTok Covers (1080x1920 9:16)
    s2_reel_specs = [
        ("refs_s2e01/opening.png", "reel_cover_s2_ep01.png",
         "SEASON 2 · EPISODE 01", "Good Morning, Good Night", r"Seaside Station · Midwinter · 04\:58", 54),
        ("refs_s2e01/opening.png", "reel_cover_s2_ep01_seaside.png",
         "SEASON 2 · EPISODE 01", "The Seaside Station", r"Midwinter · 04\:58", 62),
        ("refs_s2e01c/opening.png", "reel_cover_s2_ep01_train.png",
         "SEASON 2 · EPISODE 01", "Good Morning, Good Night", r"Seaside Station · Midwinter · 04\:58", 54),
        ("refs_s2e01c/opening.png", "reel_cover_s2_ep01_train_seaside.png",
         "SEASON 2 · EPISODE 01", "The Seaside Station", r"Midwinter · 04\:58", 62),
        ("refs_s2e02b/opening.png", "reel_cover_s2_ep02.png",
         "SEASON 2 · EPISODE 02", "That Voice", r"Coastal Train · Sunrise · 05\:20", 62),
        ("refs_s2e02b/opening.png", "reel_cover_s2_ep02_carriage.png",
         "SEASON 2 · EPISODE 02", "The Coastal Train", r"Midwinter · Sunrise · 05\:20", 62),
        ("refs_s2e03/opening.png", "reel_cover_s2_ep03.png",
         "SEASON 2 · EPISODE 03", "On Air", r"Bakery · Midwinter · 05\:30", 62),
        ("refs_s2e03/opening.png", "reel_cover_s2_ep03_bakery.png",
         "SEASON 2 · EPISODE 03", "The Bakery", r"Midwinter · 05\:30", 62),
        ("refs_s2e04/opening.png", "reel_cover_s2_ep04.png",
         "SEASON 2 · EPISODE 04", "First Train Person", r"Radio Booth · Midwinter · 02\:10", 60),
        ("refs_s2e04/opening.png", "reel_cover_s2_ep04_booth.png",
         "SEASON 2 · EPISODE 04", "The Radio Booth", r"Midwinter · 02\:10", 62),
        ("refs_s2e05/opening.png", "reel_cover_s2_ep05.png",
         "SEASON 2 · EPISODE 05", "Five More Minutes", r"Temple Stairs · Sunrise · 07\:00", 60),
        ("refs_s2e05/opening.png", "reel_cover_s2_ep05_stairs.png",
         "SEASON 2 · EPISODE 05", "The Temple Stairs", r"Midwinter · Sunrise · 07\:00", 62),
        ("refs_s2e05b/opening.png", "reel_cover_s2_ep05_shoulder.png",
         "SEASON 2 · EPISODE 05", "Five More Minutes", r"Temple Stairs · Sunrise · 07\:00", 60),
        ("refs_s2e05b/opening.png", "reel_cover_s2_ep05_shoulder_stairs.png",
         "SEASON 2 · EPISODE 05", "The Temple Stairs", r"Midwinter · Sunrise · 07\:00", 62),
        ("refs_s2e06/opening.png", "reel_cover_s2_ep06.png",
         "SEASON 2 · EPISODE 06", "Easier with a Microphone", r"Ferry Deck · Midwinter · 07\:30", 52),
        ("refs_s2e06/opening.png", "reel_cover_s2_ep06_ferry.png",
         "SEASON 2 · EPISODE 06", "The Morning Ferry", r"Midwinter · Sunrise · 07\:30", 62),
        ("refs_s2e06/alt1_teasing_smile.png", "reel_cover_s2_ep06_alt1_smile.png",
         "SEASON 2 · EPISODE 06", "The Ferry", r"Midwinter · Sunrise · 07\:30", 62),
        ("refs_s2e06/alt2_surprised_gaze.png", "reel_cover_s2_ep06_alt2_gaze.png",
         "SEASON 2 · EPISODE 06", "The Morning Ferry", r"Midwinter · Sunrise · 07\:30", 62),
        ("refs_s2e06/alt3_shared_laugh.png", "reel_cover_s2_ep06_alt3_laugh.png",
         "SEASON 2 · EPISODE 06", "Easier with a Microphone", r"Ferry Deck · Midwinter · 07\:30", 52),
        ("refs_s2e06/alt3_shared_laugh.png", "reel_cover_s2_ep06_alt3_ferry.png",
         "SEASON 2 · EPISODE 06", "The Morning Ferry", r"Midwinter · Sunrise · 07\:30", 62),
        ("refs_s2e06/alt4_sea_smile.png", "reel_cover_s2_ep06_alt4_sea.png",
         "SEASON 2 · EPISODE 06", "The Ferry Deck", r"Midwinter · Sunrise · 07\:30", 62),
        ("refs_s2e07/opening.png", "reel_cover_s2_ep07.png",
         "SEASON 2 · EPISODE 07", "In Daylight", r"Shopping Arcade · Rainy Sunday · 12\:00", 62),
        ("refs_s2e07/opening.png", "reel_cover_s2_ep07_arcade.png",
         "SEASON 2 · EPISODE 07", "The Shopping Arcade", r"Rainy Sunday · 12\:00", 58),
        ("refs_s2e08/opening.png", "reel_cover_s2_ep08.png",
         "SEASON 2 · EPISODE 08", "You Should Go", r"Bakery · Late Winter · 07\:15", 62),
        ("refs_s2e08/opening.png", "reel_cover_s2_ep08_storefront.png",
         "SEASON 2 · EPISODE 08", "The Storefront", r"Late Winter · 07\:15", 62),
        ("refs_s2e09/opening.png", "reel_cover_s2_ep09.png",
         "SEASON 2 · EPISODE 09", "The Last Song", r"Rooftop · Early Spring · 01\:00", 62),
        ("refs_s2e09/opening.png", "reel_cover_s2_ep09_rooftop.png",
         "SEASON 2 · EPISODE 09", "The Rooftop", r"Early Spring · 01\:00", 62),
        ("refs_s2e09b/opening.png", "reel_cover_s2_ep09_shoulder.png",
         "SEASON 2 · EPISODE 09", "The Last Song", r"Rooftop · Early Spring · 01\:00", 62),
        ("refs_s2e09b/opening.png", "reel_cover_s2_ep09_shoulder_rooftop.png",
         "SEASON 2 · EPISODE 09", "The Rooftop", r"Early Spring · 01\:00", 62),
        ("refs_s2e10/opening.png", "reel_cover_s2_ep10.png",
         "SEASON 2 · FINAL EPISODE", "Good Morning", r"Seaside Station · Early Spring · 04\:58", 62),
        ("refs_s2e10/opening.png", "reel_cover_s2_ep10_first_train.png",
         "SEASON 2 · FINAL EPISODE", "The First Train", r"Early Spring · 04\:58", 62),
        ("refs_s2e10g/opening.png", "reel_cover_s2_ep10_together.png",
         "SEASON 2 · FINAL EPISODE", "Good Morning", r"Seaside Station · Early Spring · 04\:58", 62),
        ("refs_s2e10h/opening.png", "reel_cover_s2_ep10_train.png",
         "SEASON 2 · FINAL EPISODE", "The First Train", r"Early Spring · 04\:58", 62),
    ]
    for src_rel, out_name, ep_num, title, sub, title_fs in s2_reel_specs:
        src = ROOT / src_rel
        if not src.exists():
            continue
        dest = ig_dir / out_name
        if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
            continue
        vf_s2 = (
            "scale=1080:1920:flags=lanczos,"
            "drawbox=x=0:y=1270:w=1080:h=340:color=0x080604@0.60:t=fill,"
            "drawbox=x=90:y=1270:w=900:h=2:color=0xE6B978@0.75:t=fill,"
            f"drawtext=fontfile='{jp_font}':text='始発':fontsize=46:fontcolor=0xF8ECD8@0.94:"
            "x=95:y=1305,"
            f"drawtext=fontfile='{en_font}':text='{ep_num}':fontsize=28:fontcolor=0xE6B978@0.95:"
            "x=215:y=1318,"
            f"drawtext=fontfile='{en_font}':text='{title}':fontsize={title_fs}:fontcolor=0xF8ECD8@0.98:"
            "shadowcolor=0x000000@0.8:shadowx=2:shadowy=3:x=95:y=1384,"
            f"drawtext=fontfile='{en_font}':text='{sub}':fontsize=28:fontcolor=0xD2BEA5@0.88:"
            "x=98:y=1472,"
            "drawbox=x=90:y=1608:w=900:h=2:color=0xE6B978@0.45:t=fill"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf", vf_s2, "-frames:v", "1", str(dest)],
                       check=True)
        print(f"  ✓ {dest.relative_to(ROOT)}")

    # A3. Season 3 (終点 The Terminus) Reel / TikTok Covers (1080x1920 9:16) — same layout as S2
    s3_reel_specs = [
        ("refs_s3e01b/opening.png", "reel_cover_s3_ep01.png",
         "SEASON 3 · EPISODE 01", "The Terminus", r"Deep Winter · 06\:40", 62),
        ("refs_s3e01/opening.png", "reel_cover_s3_ep01_takumi.png",
         "SEASON 3 · EPISODE 01", "The Terminus", r"Deep Winter · 06\:40", 62),
        ("refs_s3e02b/opening.png", "reel_cover_s3_ep02.png",
         "SEASON 3 · EPISODE 02", "The Waiting Room", r"Deep Winter · 07\:00", 62),
        ("refs_s3e02/opening.png", "reel_cover_s3_ep02_rin.png",
         "SEASON 3 · EPISODE 02", "The Waiting Room", r"Deep Winter · 07\:00", 62),
    ]
    for src_rel, out_name, ep_num, title, sub, title_fs in s3_reel_specs:
        src = ROOT / src_rel
        if not src.exists():
            continue
        dest = ig_dir / out_name
        if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
            continue
        vf_s3 = vf_s2_template = (
            "scale=1080:1920:flags=lanczos,"
            "drawbox=x=0:y=1270:w=1080:h=340:color=0x080604@0.60:t=fill,"
            "drawbox=x=90:y=1270:w=900:h=2:color=0xE6B978@0.75:t=fill,"
            f"drawtext=fontfile='{jp_font}':text='終点':fontsize=46:fontcolor=0xF8ECD8@0.94:"
            "x=95:y=1305,"
            f"drawtext=fontfile='{en_font}':text='{ep_num}':fontsize=28:fontcolor=0xE6B978@0.95:"
            "x=215:y=1318,"
            f"drawtext=fontfile='{en_font}':text='{title}':fontsize={title_fs}:fontcolor=0xF8ECD8@0.98:"
            "shadowcolor=0x000000@0.8:shadowx=2:shadowy=3:x=95:y=1384,"
            f"drawtext=fontfile='{en_font}':text='{sub}':fontsize=28:fontcolor=0xD2BEA5@0.88:"
            "x=98:y=1472,"
            "drawbox=x=90:y=1608:w=900:h=2:color=0xE6B978@0.45:t=fill"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf", vf_s3, "-frames:v", "1", str(dest)],
                       check=True)
        print(f"  ✓ {dest.relative_to(ROOT)}")

    # A4. Season 4 (各駅停車 The Local Train) Reel / TikTok Covers (1080x1920 9:16) — same layout as S2/S3
    s4_reel_specs = [
        ("refs_s4e01/opening.png", "reel_cover_s4_ep01.png",
         "SEASON 4 · EPISODE 01", "The Last Car", r"Coastal Train · Late Autumn · 16\:40", 62),
        ("refs_s4e02/opening.png", "reel_cover_s4_ep02.png",
         "SEASON 4 · EPISODE 02", "The Overpass", r"Footbridge · Late Autumn · 17\:10", 62),
        ("refs_s4e03/opening.png", "reel_cover_s4_ep03.png",
         "SEASON 4 · EPISODE 03", "The Flower Shop", r"Flower Shop · Late Autumn · 18\:00", 62),
        ("refs_s4e04/opening.png", "reel_cover_s4_ep04.png",
         "SEASON 4 · EPISODE 04", "The Pier", r"Seawall · Late Autumn · 17\:20", 62),
        ("refs_s4e05/opening.png", "reel_cover_s4_ep05.png",
         "SEASON 4 · EPISODE 05", "The Vending Machine", r"Back Alley · Rainy Night · 19\:30", 62),
        ("refs_s4e06/opening.png", "reel_cover_s4_ep06.png",
         "SEASON 4 · EPISODE 06", "The Unmanned Station", r"Waiting Room · November · 17\:10", 58),
        ("refs_s4e07/opening.png", "reel_cover_s4_ep07.png",
         "SEASON 4 · EPISODE 07", "One Earphone", r"Coastal Train · November · 16\:40", 62),
        ("refs_s4e08/opening.png", "reel_cover_s4_ep08.png",
         "SEASON 4 · EPISODE 08", "The Coastal Cafe", r"Kissaten · Late November · 17\:00", 62),
        ("refs_s4e09/opening.png", "reel_cover_s4_ep09.png",
         "SEASON 4 · EPISODE 09", "The Level Crossing", r"Fumikiri · Late November · 17\:30", 58),
        ("refs_s4e10/opening.png", "reel_cover_s4_ep10.png",
         "SEASON 4 · FINAL EPISODE", "The End of the Line", r"Coastal Train · Golden Hour · 16\:40", 58),
    ]
    for src_rel, out_name, ep_num, title, sub, title_fs in s4_reel_specs:
        src = ROOT / src_rel
        if not src.exists():
            continue
        dest = ig_dir / out_name
        if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
            continue
        vf_s4 = (
            "scale=1080:1920:flags=lanczos,"
            "drawbox=x=0:y=1270:w=1080:h=340:color=0x080604@0.60:t=fill,"
            "drawbox=x=90:y=1270:w=900:h=2:color=0xE6B978@0.75:t=fill,"
            f"drawtext=fontfile='{jp_font}':text='各駅停車':fontsize=46:fontcolor=0xF8ECD8@0.94:"
            "x=95:y=1305,"
            f"drawtext=fontfile='{en_font}':text='{ep_num}':fontsize=28:fontcolor=0xE6B978@0.95:"
            "x=305:y=1318,"
            f"drawtext=fontfile='{en_font}':text='{title}':fontsize={title_fs}:fontcolor=0xF8ECD8@0.98:"
            "shadowcolor=0x000000@0.8:shadowx=2:shadowy=3:x=95:y=1384,"
            f"drawtext=fontfile='{en_font}':text='{sub}':fontsize=28:fontcolor=0xD2BEA5@0.88:"
            "x=98:y=1472,"
            "drawbox=x=90:y=1608:w=900:h=2:color=0xE6B978@0.45:t=fill"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf", vf_s4, "-frames:v", "1", str(dest)],
                       check=True)
        print(f"  ✓ {dest.relative_to(ROOT)}")

    # B. 3-Tile Split Panorama Banner (3 x 1080x1350 4:5 tiles from a 3240x1350 crop of banner_still_life.png)
    pano_src = OUT / "banner_still_life.png"
    if pano_src.exists() and not (ig_dir / "panorama_pin_3_right.png").exists():
        # Scale 16:9 (2560x1440) -> 3240x1822, crop 3240x1350 centered vertically on the station canopy & bench (y=210)
        base_pano = (
            "scale=3240:1822:flags=lanczos,crop=3240:1350:0:210,"
            f"drawtext=fontfile='{jp_font}':text='終電':fontsize=110:fontcolor=0xF8ECD8@0.95:"
            "shadowcolor=0x080604@0.85:shadowx=3:shadowy=4:x=(w-text_w)/2:y=170,"
            "drawbox=x=1420:y=305:w=400:h=2:color=0xE6B978@0.8:t=fill,"
            f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=34:fontcolor=0xF2E1C6@0.94:"
            "shadowcolor=0x080604@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=328"
        )
        for idx, (slug, x_off) in enumerate([("1_left", 0), ("2_center", 1080), ("3_right", 2160)], 1):
            tdest = ig_dir / f"panorama_pin_{slug}.png"
            subprocess.run([ff, "-y", "-v", "error", "-i", str(pano_src),
                            "-vf", f"{base_pano},crop=1080:1350:{x_off}:0",
                            "-frames:v", "1", str(tdest)], check=True)
            print(f"  ✓ {tdest.relative_to(ROOT)}")

    # C. 5 Story Highlight Covers (800x800 square, designed for circular crop)
    # 1. Episodes (Warm tea can on bench)
    # 2. Saki (Candid warm film crop from Ep 2 ramen shop where she smiles warmly)
    # 3. Ren (Warm film crop from Ep 1 platform)
    # 4. Mio (Warm film crop from Ep 5 konbini)
    # 5. Station / World (Empty station bench under amber lamp)
    hl_specs = [
        ("branding/avatar_can.png", "highlight_1_episodes.png", "scale=800:800:flags=lanczos"),
        ("refs_s1e02c/opening.png", "highlight_2_saki.png",
         "crop=w=iw*0.48:h=iw*0.48:x=iw*0.04:y=ih*0.38,scale=800:800:flags=lanczos"),
        ("refs_s1e01/opening.png", "highlight_3_ren.png",
         "crop=w=iw*0.50:h=iw*0.50:x=iw*0.46:y=ih*0.36,scale=800:800:flags=lanczos"),
        ("refs_s1e05/opening.png", "highlight_4_mio.png",
         "crop=w=iw*0.48:h=iw*0.48:x=iw*0.48:y=ih*0.22,scale=800:800:flags=lanczos"),
        ("branding/avatar_bench.png", "highlight_5_station.png", "scale=800:800:flags=lanczos"),
    ]
    for src_rel, out_name, vf in hl_specs:
        src = ROOT / src_rel
        dest = ig_dir / out_name
        if dest.exists():
            continue
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf", vf, "-frames:v", "1", str(dest)],
                       check=True)
        print(f"  ✓ {dest.relative_to(ROOT)}")

    # C2. 5 Vertical 9:16 (1080x1920) Story Intro Cards (so the user can post them as Stories to create the 5 Highlights!)
    story_cards = [
        ("refs_s1e01c/opening.png", "story_card_1_season1.png", "終電", "THE LAST TRAIN",
         "Season 1 · 10 Episodes", "Two strangers. One missed train past midnight."),
        ("refs_s1e02c/opening.png", "story_card_2_saki.png", "紗季", "S A K I",
         "28 · Office Worker", "Always running a little late at the end of a long day."),
        ("refs_s1e01/opening.png", "story_card_3_ren.png", "蓮", "R E N",
         "30 · Barista", "Sits on the platform bench every night—on purpose."),
        ("refs_s1e05/opening.png", "story_card_4_mio.png", "美緒", "M I O",
         "30 · Former Colleague", "Took the last train to Osaka three years ago."),
        ("branding/avatar_bench.png", "story_card_5_station.png", "駅", "T H E   S T A T I O N",
         "00:30 · Past Midnight", "Where every season begins and ends."),
        # Season 2 (始発 The First Train) 5-Card YouTube Post / Story Set + Variants
        ("refs_s2e01/opening.png", "story_card_s2_1_season2.png", "始発", "THE FIRST TRAIN",
         "Season 2 · 10 Episodes", "Two strangers. One seaside platform before dawn."),
        ("refs_s2e01c/opening.png", "story_card_s2_1_season2_train.png", "始発", "THE FIRST TRAIN",
         "Season 2 · 10 Episodes", "Two strangers. One seaside platform before dawn."),
        ("refs_s2e03/opening.png", "story_card_s2_2_hana.png", "花", "H A N A",
         "26 · Bakery Apprentice", "Catches the first train before the sun comes up."),
        ("refs_s2e02b/opening.png", "story_card_s2_2_hana_train.png", "花", "H A N A",
         "26 · Bakery Apprentice", "Catches the first train before the sun comes up."),
        ("branding/s2_sota_alone_9x16.png", "story_card_s2_3_sota.png", "蒼太", "S O T A",
         "31 · Late-Night Radio DJ", "Signs off at four a.m. and rides the first train home."),
        ("refs_s2e04/opening.png", "story_card_s2_3_sota_booth.png", "蒼太", "S O T A",
         "31 · Late-Night Radio DJ", "Signs off at four a.m. and rides the first train home."),
        ("refs_s2e06/opening.png", "story_card_s2_4_saki_ren.png", "再会", "S A K I   &   R E N",
         "From Season 1 · The Morning Ferry", "Still catching the train together—now in the morning light."),
        ("refs_s2e09/opening.png", "story_card_s2_4_radio.png", "放送", "T H E   R A D I O",
         "02:00 · Late-Night FM", "Where everything unsaid is finally spoken aloud."),
        ("branding/s2_bench_clean_9x16.png", "story_card_s2_5_station.png", "駅", "T H E   S T A T I O N",
         "04:58 · Before Dawn", "Where one night ends and another morning begins."),
        ("branding/s2_bench_empty_9x16.png", "story_card_s2_5_station_bag.png", "駅", "T H E   S T A T I O N",
         "04:58 · Before Dawn", "Where one night ends and another morning begins."),
    ]
    yt_jpg_dir = OUT / "youtube_posts_jpg"
    yt_jpg_dir.mkdir(exist_ok=True)
    for src_rel, out_name, jp_txt, en_txt, role_txt, desc_txt in story_cards:
        src = ROOT / src_rel
        if not src.exists():
            continue
        dest = ig_dir / out_name
        jpg_dest = yt_jpg_dir / out_name.replace(".png", ".jpg")
        if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime and jpg_dest.exists():
            continue
        role_esc = role_txt.replace(":", r"\:").replace("'", "’")
        desc_esc = desc_txt.replace(":", r"\:").replace("'", "’")
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "drawbox=x=0:y=1320:w=1080:h=600:color=0x080604@0.68:t=fill,"
            "drawbox=x=90:y=1340:w=900:h=2:color=0xE6B978@0.75:t=fill,"
            f"drawtext=fontfile='{jp_font}':text='{jp_txt}':fontsize=74:fontcolor=0xF8ECD8@0.96:"
            "x=95:y=1375,"
            f"drawtext=fontfile='{en_font}':text='{en_txt}':fontsize=36:fontcolor=0xE6B978@0.95:"
            "x=265:y=1402,"
            f"drawtext=fontfile='{en_font}':text='{role_esc}':fontsize=28:fontcolor=0xD2BEA5@0.9:"
            "x=95:y=1485,"
            f"drawtext=fontfile='{en_font}':text='{desc_esc}':fontsize=30:fontcolor=0xF8ECD8@0.95:"
            "x=95:y=1545"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf", vf, "-frames:v", "1", str(dest)],
                       check=True)
        subprocess.run([ff, "-y", "-v", "error", "-i", str(dest), "-q:v", "2", str(jpg_dest)],
                       check=True)
        print(f"  ✓ {dest.relative_to(ROOT)}")

    # D. Build visual comparison preview boards
    make_season2_posters(ff, ig_dir, jp_font, en_font)
    if (ig_dir / "poster_season1_linkedin_hero_191x1.png").exists():
        return
    # Board 1: Pinned Option A (3 Episode Reel Covers in 3:4 Grid View) vs Pinned Option B (3-Tile Split Panorama)
    board1 = ig_dir / "ig_pinned_options_preview.jpg"
    fc1 = (
        "color=c=0x121212:s=1200x1120:d=1[bg];"
        # Top row: 3 Reel covers cropped to 3:4 grid view (y=240..1680 -> 1080x1440 -> scaled to 340x453)
        "[0:v]crop=1080:1440:0:240,scale=340:453:flags=lanczos[r1];"
        "[1:v]crop=1080:1440:0:240,scale=340:453:flags=lanczos[r2];"
        "[2:v]crop=1080:1440:0:240,scale=340:453:flags=lanczos[r3];"
        # Bottom row: 3 Panorama tiles (1080x1350 -> scaled to 340x425)
        "[3:v]scale=340:425:flags=lanczos[p1];"
        "[4:v]scale=340:425:flags=lanczos[p2];"
        "[5:v]scale=340:425:flags=lanczos[p3];"
        "[bg][r1]overlay=75:80[a1];"
        "[a1][r2]overlay=430:80[a2];"
        "[a2][r3]overlay=785:80[a3];"
        "[a3][p1]overlay=75:630[b1];"
        "[b1][p2]overlay=430:630[b2];"
        "[b2][p3]overlay=785:630,"
        f"drawtext=fontfile='{en_font}':text='Option A (Recommended)\\: Pin Ep 1, 2 & 3 Reels with Cohesive Grid Covers':fontsize=26:fontcolor=0xF8ECD8:x=75:y=32,"
        f"drawtext=fontfile='{en_font}':text='Option B\\: Pin 3-Tile Seamless Station Panorama Across Top Row':fontsize=26:fontcolor=0xF8ECD8:x=75:y=582"
    )
    subprocess.run([
        ff, "-y", "-v", "error",
        "-i", str(ig_dir / "reel_cover_ep01.png"),
        "-i", str(ig_dir / "reel_cover_ep02.png"),
        "-i", str(ig_dir / "reel_cover_ep03.png"),
        "-i", str(ig_dir / "panorama_pin_1_left.png"),
        "-i", str(ig_dir / "panorama_pin_2_center.png"),
        "-i", str(ig_dir / "panorama_pin_3_right.png"),
        "-filter_complex", fc1, "-frames:v", "1", "-q:v", "2", str(board1)
    ], check=True)
    print(f"  ✓ {board1.relative_to(ROOT)}")

    # Board 2: 5 Circular Story Highlight Covers with labels underneath
    board2 = ig_dir / "ig_highlights_preview.jpg"
    circ_geq = (
        "scale=360:360:flags=lanczos,format=rgba,"
        "geq="
        "r='if(lt(hypot(X-180,Y-180),172),if(gt(hypot(X-180,Y-180),164),210,r(X,Y)),0)':"
        "g='if(lt(hypot(X-180,Y-180),172),if(gt(hypot(X-180,Y-180),164),180,g(X,Y)),0)':"
        "b='if(lt(hypot(X-180,Y-180),172),if(gt(hypot(X-180,Y-180),164),135,b(X,Y)),0)':"
        "a='if(lt(hypot(X-180,Y-180),172),255,0)',"
        "scale=170:170:flags=lanczos"
    )
    fc2 = (
        "color=c=0x121212:s=1200x320:d=1[bg];"
        f"[0:v]{circ_geq}[h1];"
        f"[1:v]{circ_geq}[h2];"
        f"[2:v]{circ_geq}[h3];"
        f"[3:v]{circ_geq}[h4];"
        f"[4:v]{circ_geq}[h5];"
        "[bg][h1]overlay=65:50[c1];"
        "[c1][h2]overlay=290:50[c2];"
        "[c2][h3]overlay=515:50[c3];"
        "[c3][h4]overlay=740:50[c4];"
        "[c4][h5]overlay=965:50,"
        f"drawtext=fontfile='{en_font}':text='Season 1':fontsize=24:fontcolor=0xF8ECD8:x=104:y=245,"
        f"drawtext=fontfile='{en_font}':text='Saki':fontsize=24:fontcolor=0xF8ECD8:x=352:y=245,"
        f"drawtext=fontfile='{en_font}':text='Ren':fontsize=24:fontcolor=0xF8ECD8:x=580:y=245,"
        f"drawtext=fontfile='{en_font}':text='Mio':fontsize=24:fontcolor=0xF8ECD8:x=804:y=245,"
        f"drawtext=fontfile='{en_font}':text='Station':fontsize=24:fontcolor=0xF8ECD8:x=1014:y=245"
    )
    subprocess.run([
        ff, "-y", "-v", "error",
        "-i", str(ig_dir / "highlight_1_episodes.png"),
        "-i", str(ig_dir / "highlight_2_saki.png"),
        "-i", str(ig_dir / "highlight_3_ren.png"),
        "-i", str(ig_dir / "highlight_4_mio.png"),
        "-i", str(ig_dir / "highlight_5_station.png"),
        "-filter_complex", fc2, "-frames:v", "1", "-q:v", "2", str(board2)
    ], check=True)
    print(f"  ✓ {board2.relative_to(ROOT)}")

    # Board 3: All 10 Reel / TikTok Covers in a 5x2 contact sheet
    board3 = ig_dir / "ig_all_10_reel_covers_preview.jpg"
    inputs_10 = []
    scale_parts = []
    overlay_parts = ["color=c=0x121212:s=1420x1020:d=1[bg0]"]
    for idx in range(10):
        inputs_10 += ["-i", str(ig_dir / f"reel_cover_ep{idx + 1:02d}.png")]
        scale_parts.append(f"[{idx}:v]scale=250:444:flags=lanczos[c{idx}]")
        col = idx % 5
        row = idx // 5
        x = 35 + col * 275
        y = 40 + row * 480
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        overlay_parts.append(f"[bg{idx}][c{idx}]overlay={x}:{y}{nxt}")
    fc3 = ";".join(scale_parts + overlay_parts)
    subprocess.run([
        ff, "-y", "-v", "error", *inputs_10,
        "-filter_complex", fc3, "-frames:v", "1", "-q:v", "2", str(board3)
    ], check=True)
    print(f"  ✓ {board3.relative_to(ROOT)}")

    # E. Official Season 1 Posters (Design A: Hero Key Visual; Design B: Four-Season Editorial Triptych/Quad)
    # 1. Design A (9:16 1080x1920 & 4:5 1080x1350): Iconic Midnight Bench Key Visual Poster
    p_hero_9x16 = ig_dir / "poster_season1_hero_9x16.png"
    vf_hero_9x16 = (
        "scale=1080:1920:flags=lanczos,"
        # Soft dark top vignette + bottom theatrical billing block
        "drawbox=x=0:y=0:w=1080:h=310:color=0x080604@0.48:t=fill,"
        "drawbox=x=0:y=1310:w=1080:h=610:color=0x080604@0.72:t=fill,"
        # Thin gold outer poster border inside the frame
        "drawbox=x=54:y=54:w=972:h=1812:color=0xE6B978@0.45:t=2,"
        # Top Japanese & English dialogue tagline
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」　「わざとですよ。」':fontsize=28:fontcolor=0xF8ECD8@0.92:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=115,"
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"   —   \"On purpose.\"':fontsize=24:fontcolor=0xE6B978@0.90:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=165,"
        # Main Title Block at bottom
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=136:fontcolor=0xF8ECD8@0.98:"
        "shadowcolor=0x000000@0.85:shadowx=3:shadowy=5:x=(w-text_w)/2:y=1355,"
        "drawbox=x=320:y=1520:w=440:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=42:fontcolor=0xF2E1C6@0.96:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1545,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=24:fontcolor=0xE6B978@0.92:"
        "x=(w-text_w)/2:y=1620,"
        f"drawtext=fontfile='{en_font}':text='Spring   ·   Summer   ·   Autumn   ·   Winter':fontsize=22:fontcolor=0xD2BEA5@0.85:"
        "x=(w-text_w)/2:y=1672,"
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI        蓮 REN        美緒 MIO':fontsize=22:fontcolor=0xD2BEA5@0.82:"
        "x=(w-text_w)/2:y=1765"
    )
    subprocess.run([ff, "-y", "-v", "error", "-i", str(ROOT / "refs_s1e01c/opening.png"),
                    "-vf", vf_hero_9x16, "-frames:v", "1", str(p_hero_9x16)], check=True)
    print(f"  ✓ {p_hero_9x16.relative_to(ROOT)}")

    # 4:5 version (1080x1350) of Hero Poster for Instagram Feed
    p_hero_4x5 = ig_dir / "poster_season1_hero_4x5.png"
    vf_hero_4x5 = (
        "scale=1080:1920:flags=lanczos,crop=1080:1350:0:210,"
        "drawbox=x=0:y=0:w=1080:h=185:color=0x080604@0.48:t=fill,"
        "drawbox=x=0:y=940:w=1080:h=410:color=0x080604@0.74:t=fill,"
        "drawbox=x=46:y=46:w=988:h=1258:color=0xE6B978@0.45:t=2,"
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」　「わざとですよ。」':fontsize=26:fontcolor=0xF8ECD8@0.92:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=78,"
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"   —   \"On purpose.\"':fontsize=22:fontcolor=0xE6B978@0.90:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=122,"
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=112:fontcolor=0xF8ECD8@0.98:"
        "shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=(w-text_w)/2:y=968,"
        "drawbox=x=330:y=1104:w=420:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=38:fontcolor=0xF2E1C6@0.96:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1124,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=22:fontcolor=0xE6B978@0.92:"
        "x=(w-text_w)/2:y=1188,"
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI        蓮 REN        美緒 MIO':fontsize=21:fontcolor=0xD2BEA5@0.82:"
        "x=(w-text_w)/2:y=1242"
    )
    subprocess.run([ff, "-y", "-v", "error", "-i", str(ROOT / "refs_s1e01c/opening.png"),
                    "-vf", vf_hero_4x5, "-frames:v", "1", str(p_hero_4x5)], check=True)
    print(f"  ✓ {p_hero_4x5.relative_to(ROOT)}")

    # 2. Design B (9:16 1080x1920): "Four Seasons of Shūden" Editorial Poster (Spring, Summer, Autumn, Winter)
    p_seasons_9x16 = ig_dir / "poster_season1_four_seasons_9x16.png"
    fc_seasons = (
        "color=c=0x0D0B09:s=1080x1920:d=1[canvas];"
        # 4 seasonal horizontal film strips (940x295 each)
        "[0:v]scale=940:1671:flags=lanczos,crop=940:295:0:580[s1];"
        "[1:v]scale=940:1671:flags=lanczos,crop=940:295:0:500[s2];"
        "[2:v]scale=940:1671:flags=lanczos,crop=940:295:0:395[s3];"
        "[3:v]scale=940:1671:flags=lanczos,crop=940:295:0:600[s4];"
        "[canvas][s1]overlay=70:110[c1];"
        "[c1][s2]overlay=70:425[c2];"
        "[c2][s3]overlay=70:740[c3];"
        "[c3][s4]overlay=70:1055,"
        # Thin gold frames around the 4 seasonal stills + outer border
        "drawbox=x=44:y=44:w=992:h=1832:color=0xE6B978@0.45:t=2,"
        "drawbox=x=70:y=110:w=940:h=295:color=0xE6B978@0.5:t=2,"
        "drawbox=x=70:y=425:w=940:h=295:color=0xE6B978@0.5:t=2,"
        "drawbox=x=70:y=740:w=940:h=295:color=0xE6B978@0.5:t=2,"
        "drawbox=x=70:y=1055:w=940:h=295:color=0xE6B978@0.5:t=2,"
        # Small corner season labels on each strip
        f"drawtext=fontfile='{en_font}':text='SPRING · 00\\:30':fontsize=20:fontcolor=0xF8ECD8@0.9:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=368,"
        f"drawtext=fontfile='{en_font}':text='SUMMER · 20\\:30':fontsize=20:fontcolor=0xF8ECD8@0.9:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=683,"
        f"drawtext=fontfile='{en_font}':text='AUTUMN · 08\\:30':fontsize=20:fontcolor=0xF8ECD8@0.9:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=998,"
        f"drawtext=fontfile='{en_font}':text='WINTER · 00\\:10':fontsize=20:fontcolor=0xF8ECD8@0.9:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=1313,"
        # Editorial Title Block at bottom (y=1380..1870)
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=126:fontcolor=0xF8ECD8@0.98:x=(w-text_w)/2:y=1400,"
        "drawbox=x=320:y=1554:w=440:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=40:fontcolor=0xF2E1C6@0.96:x=(w-text_w)/2:y=1578,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=23:fontcolor=0xE6B978@0.92:x=(w-text_w)/2:y=1648,"
        f"drawtext=fontfile='{jp_font}':text='「今度は、乗り遅れない。」':fontsize=28:fontcolor=0xD2BEA5@0.90:x=(w-text_w)/2:y=1715,"
        f"drawtext=fontfile='{en_font}':text='Two strangers. Four seasons. One last train.':fontsize=23:fontcolor=0xD2BEA5@0.82:x=(w-text_w)/2:y=1768"
    )
    subprocess.run([
        ff, "-y", "-v", "error",
        "-i", str(ROOT / "refs_s1e01c/opening.png"),
        "-i", str(ROOT / "refs_s1e03/opening.png"),
        "-i", str(ROOT / "refs_s1e04b/opening.png"),
        "-i", str(ROOT / "refs_s1e08/opening.png"),
        "-filter_complex", fc_seasons, "-frames:v", "1", str(p_seasons_9x16)
    ], check=True)
    print(f"  ✓ {p_seasons_9x16.relative_to(ROOT)}")

    # Preview comparing the Season 1 Posters side by side
    board4 = ig_dir / "poster_season1_preview.jpg"
    fc4 = (
        "color=c=0x121212:s=1320x820:d=1[bg];"
        "[0:v]scale=380:675:flags=lanczos[p1];"
        "[1:v]scale=440:550:flags=lanczos[p2];"
        "[2:v]scale=380:675:flags=lanczos[p3];"
        "[bg][p1]overlay=40:95[a1];"
        "[a1][p2]overlay=450:155[a2];"
        "[a2][p3]overlay=900:95,"
        f"drawtext=fontfile='{en_font}':text='1. Hero Key Visual (9\\:16)':fontsize=24:fontcolor=0xF8ECD8:x=85:y=42,"
        f"drawtext=fontfile='{en_font}':text='2. Hero Feed Poster (4\\:5)':fontsize=24:fontcolor=0xF8ECD8:x=530:y=95,"
        f"drawtext=fontfile='{en_font}':text='3. Four Seasons Poster (9\\:16)':fontsize=24:fontcolor=0xF8ECD8:x=935:y=42"
    )
    subprocess.run([
        ff, "-y", "-v", "error",
        "-i", str(p_hero_9x16), "-i", str(p_hero_4x5), "-i", str(p_seasons_9x16),
        "-filter_complex", fc4, "-frames:v", "1", "-q:v", "2", str(board4)
    ], check=True)
    print(f"  ✓ {board4.relative_to(ROOT)}")

    # F. Horizontal 16:9 (1920x1080) Posters for LinkedIn Post
    # 1. LinkedIn Option 1: Wide Theatrical Key Visual (Saki & Ren on the midnight station bench + Left Editorial Title Block)
    li_hero = ig_dir / "poster_season1_linkedin_hero_16x9.png"
    # Shift banner.png right by 220px over a dark 1920x1080 canvas so Saki & Ren sit on the right-center and the left side is a clean dark title panel
    fc_li_hero = (
        "color=c=0x090807:s=1920x1080:d=1[bg];"
        "[0:v]scale=2160:1215:flags=lanczos,crop=1920:1080:0:95,format=rgba,"
        "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip((X-420)/380,0,1)'[st];"
        "[bg][st]overlay=230:0,"
        # Thin gold outer poster border
        "drawbox=x=36:y=36:w=1848:h=1008:color=0xE6B978@0.48:t=2,"
        # Left panel typography
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=21:fontcolor=0xE6B978@0.92:x=95:y=165,"
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=142:fontcolor=0xF8ECD8@0.98:shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=90:y=235,"
        "drawbox=x=95:y=412:w=540:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=42:fontcolor=0xF2E1C6@0.96:x=95:y=438,"
        f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=24:fontcolor=0xD2BEA5@0.88:x=97:y=505,"
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」':fontsize=27:fontcolor=0xF8ECD8@0.92:x=95:y=620,"
        f"drawtext=fontfile='{jp_font}':text='「わざとですよ。」':fontsize=27:fontcolor=0xF8ECD8@0.92:x=95:y=664,"
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"  —  \"On purpose.\"':fontsize=22:fontcolor=0xE6B978@0.90:x=97:y=715,"
        "drawbox=x=95:y=815:w=540:h=1:color=0xE6B978@0.35:t=fill,"
        f"drawtext=fontfile='{en_font}':text='Spring  ·  Summer  ·  Autumn  ·  Winter':fontsize=21:fontcolor=0xD2BEA5@0.85:x=97:y=845,"
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI      蓮 REN      美緒 MIO':fontsize=21:fontcolor=0xD2BEA5@0.82:x=97:y=895"
    )
    subprocess.run([ff, "-y", "-v", "error", "-i", str(OUT / "banner_still_life.png"),
                    "-filter_complex", fc_li_hero, "-frames:v", "1", str(li_hero)], check=True)
    print(f"  ✓ {li_hero.relative_to(ROOT)}")

    # 2. LinkedIn Option 1A: Left Theatrical Title Block + Right 5x2 Grid of the 10 Episode Reel Cover Cards (1920x1080)
    li_10grid = ig_dir / "poster_season1_linkedin_10episodes_grid_16x9.png"
    in_10 = []
    sc_10 = []
    ov_10 = ["color=c=0x0E0D0C:s=1920x1080:d=1[bg0]"]
    box_10 = [
        "drawbox=x=32:y=32:w=1856:h=1016:color=0xE6B978@0.42:t=2",
        "drawbox=x=568:y=92:w=1:h=896:color=0xE6B978@0.28:t=fill",
    ]
    pw, ph = 236, 420
    for idx in range(10):
        in_10 += ["-i", str(ig_dir / f"reel_cover_ep{idx + 1:02d}.png")]
        sc_10.append(f"[{idx}:v]scale={pw}:{ph}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 602 + col * (pw + 20)
        y = 104 + row * (ph + 32)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_10.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")

    title_left = [
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=19:fontcolor=0xE6B978@0.92:x=72:y=160",
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=128:fontcolor=0xF8ECD8@0.98:x=68:y=228",
        "drawbox=x=72:y=392:w=450:h=2:color=0xE6B978@0.85:t=fill",
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=36:fontcolor=0xF2E1C6@0.96:x=72:y=418",
        f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=21:fontcolor=0xD2BEA5@0.88:x=74:y=480",
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」':fontsize=24:fontcolor=0xF8ECD8@0.92:x=72:y=595",
        f"drawtext=fontfile='{jp_font}':text='「わざとですよ。」':fontsize=24:fontcolor=0xF8ECD8@0.92:x=72:y=636",
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"  —  \"On purpose.\"':fontsize=20:fontcolor=0xE6B978@0.90:x=74:y=684",
        "drawbox=x=72:y=790:w=450:h=1:color=0xE6B978@0.35:t=fill",
        f"drawtext=fontfile='{en_font}':text='Spring  ·  Summer  ·  Autumn  ·  Winter':fontsize=19:fontcolor=0xD2BEA5@0.85:x=74:y=822",
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI      蓮 REN      美緒 MIO':fontsize=19:fontcolor=0xD2BEA5@0.82:x=74:y=870",
    ]
    fc_10grid = ";".join(sc_10 + ov_10) + "," + ",".join(box_10 + title_left)
    subprocess.run([ff, "-y", "-v", "error", *in_10, "-filter_complex", fc_10grid, "-frames:v", "1", str(li_10grid)],
                   check=True)
    print(f"  ✓ {li_10grid.relative_to(ROOT)}")

    # 3. LinkedIn Option 1B: Centered 5x2 Gallery of the 10 Episode Reel Cover Cards + Top Theatrical Header (1920x1080)
    li_10strip = ig_dir / "poster_season1_linkedin_10episodes_strip_16x9.png"
    sc_st = []
    ov_st = ["color=c=0x11100F:s=1920x1080:d=1[bg0]"]
    box_st = [
        "drawbox=x=32:y=32:w=1856:h=1016:color=0xE6B978@0.42:t=2",
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=56:fontcolor=0xF8ECD8@0.98:x=294:y=56",
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=30:fontcolor=0xF2E1C6@0.96:x=464:y=70",
        "drawbox=x=884:y=64:w=1:h=44:color=0xE6B978@0.45:t=fill",
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=20:fontcolor=0xE6B978@0.92:x=914:y=64",
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」　「わざとですよ。」':fontsize=20:fontcolor=0xD2BEA5@0.88:x=914:y=92",
    ]
    gw, gh = 243, 432
    for idx in range(10):
        sc_st.append(f"[{idx}:v]scale={gw}:{gh}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 294 + col * (gw + 29)
        y = 142 + row * (gh + 28)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_st.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
    fc_10strip = ";".join(sc_st + ov_st) + "," + ",".join(box_st)
    subprocess.run([ff, "-y", "-v", "error", *in_10, "-filter_complex", fc_10strip, "-frames:v", "1", str(li_10strip)],
                   check=True)
    print(f"  ✓ {li_10strip.relative_to(ROOT)}")

    # 4. LinkedIn Post Format A (Tight 4:3 Horizontal — 1800x1350): Edge-to-edge 5x2 Episode Grid + Top Header & Bottom Footer (No wasted side bars)
    li_4x3 = ig_dir / "poster_season1_linkedin_post_4x3.png"
    sc_43 = []
    ov_43 = ["color=c=0x11100F:s=1800x1350:d=1[bg0]"]
    box_43 = [
        "drawbox=x=32:y=32:w=1736:h=1286:color=0xE6B978@0.45:t=2",
        # Top Header (y=58..160)
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=72:fontcolor=0xF8ECD8@0.98:x=85:y=68",
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=34:fontcolor=0xF2E1C6@0.96:x=282:y=86",
        "drawbox=x=765:y=74:w=1:h=58:color=0xE6B978@0.45:t=fill",
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S   ·   A   Q U I E T   J A P A N E S E   D R A M A':fontsize=19:fontcolor=0xE6B978@0.92:x=795:y=76",
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」　「わざとですよ。」  —  \"Do you always miss it?\" \"On purpose.\"':fontsize=18:fontcolor=0xD2BEA5@0.88:x=795:y=110",
        # Bottom Footer (y=1246..1300)
        f"drawtext=fontfile='{en_font}':text='Spring   ·   Summer   ·   Autumn   ·   Winter':fontsize=21:fontcolor=0xD2BEA5@0.86:x=85:y=1258",
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI        蓮 REN        美緒 MIO':fontsize=21:fontcolor=0xD2BEA5@0.86:x=1335:y=1258",
    ]
    cw43, ch43 = 297, 528  # exact 9:16, 5*297 + 4*36 = 1485 + 144 = 1629 -> x margin = (1800-1629)//2 = 85
    for idx in range(10):
        sc_43.append(f"[{idx}:v]scale={cw43}:{ch43}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 85 + col * (cw43 + 36)
        y = 162 + row * (ch43 + 32)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_43.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
    fc_43 = ";".join(sc_43 + ov_43) + "," + ",".join(box_43)
    subprocess.run([ff, "-y", "-v", "error", *in_10, "-filter_complex", fc_43, "-frames:v", "1", str(li_4x3)],
                   check=True)
    print(f"  ✓ {li_4x3.relative_to(ROOT)}")

    # 5. LinkedIn Post Format B (Square 1:1 — 1800x1800): Large Theatrical Title Block + Full-Width 5x2 Episode Grid (Max feed height on LinkedIn)
    li_sq = ig_dir / "poster_season1_linkedin_post_square_1x1.png"
    sc_sq = []
    ov_sq = ["color=c=0x0E0D0C:s=1800x1800:d=1[bg0]"]
    box_sq = [
        "drawbox=x=36:y=36:w=1728:h=1728:color=0xE6B978@0.45:t=2",
        # Centered Theatrical Header Block (y=75..455)
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=22:fontcolor=0xE6B978@0.92:x=(w-text_w)/2:y=78",
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=124:fontcolor=0xF8ECD8@0.98:x=(w-text_w)/2:y=122",
        "drawbox=x=640:y=272:w=520:h=2:color=0xE6B978@0.85:t=fill",
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=42:fontcolor=0xF2E1C6@0.96:x=(w-text_w)/2:y=294",
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」　「わざとですよ。」   —   \"Do you always miss it?\"  \"On purpose.\"':fontsize=23:fontcolor=0xD2BEA5@0.88:x=(w-text_w)/2:y=362",
        # Bottom Footer (y=1678)
        f"drawtext=fontfile='{jp_font}':text='Spring  ·  Summer  ·  Autumn  ·  Winter          |          紗季 SAKI      蓮 REN      美緒 MIO':fontsize=22:fontcolor=0xD2BEA5@0.85:x=(w-text_w)/2:y=1690",
    ]
    cw_sq, ch_sq = 315, 560  # exact 9:16, 5*315 + 4*24 = 1575 + 96 = 1671 -> x = 64
    for idx in range(10):
        sc_sq.append(f"[{idx}:v]scale={cw_sq}:{ch_sq}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 64 + col * (cw_sq + 24)
        y = 435 + row * (ch_sq + 36)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_sq.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
    fc_sq = ";".join(sc_sq + ov_sq) + "," + ",".join(box_sq)
    subprocess.run([ff, "-y", "-v", "error", *in_10, "-filter_complex", fc_sq, "-frames:v", "1", str(li_sq)],
                   check=True)
    print(f"  ✓ {li_sq.relative_to(ROOT)}")

    # 6. LinkedIn Post Format C (Official 1.91:1 Landscape — 2400x1256): Left Title Block + Right 5x2 Episode Grid
    li_191 = ig_dir / "poster_season1_linkedin_post_191x1.png"
    sc_191 = []
    ov_191 = ["color=c=0x0E0D0C:s=2400x1256:d=1[bg0]"]
    box_191 = [
        "drawbox=x=38:y=38:w=2324:h=1180:color=0xE6B978@0.45:t=2",
        "drawbox=x=760:y=98:w=1:h=1060:color=0xE6B978@0.30:t=fill",
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=24:fontcolor=0xE6B978@0.92:x=96:y=185",
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=160:fontcolor=0xF8ECD8@0.98:x=90:y=265",
        "drawbox=x=96:y=468:w=580:h=2:color=0xE6B978@0.85:t=fill",
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=46:fontcolor=0xF2E1C6@0.96:x=96:y=500",
        f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=26:fontcolor=0xD2BEA5@0.88:x=98:y=575",
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」':fontsize=30:fontcolor=0xF8ECD8@0.92:x=96:y=705",
        f"drawtext=fontfile='{jp_font}':text='「わざとですよ。」':fontsize=30:fontcolor=0xF8ECD8@0.92:x=96:y=756",
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"  —  \"On purpose.\"':fontsize=25:fontcolor=0xE6B978@0.90:x=98:y=816",
        "drawbox=x=96:y=935:w=580:h=1:color=0xE6B978@0.35:t=fill",
        f"drawtext=fontfile='{en_font}':text='Spring  ·  Summer  ·  Autumn  ·  Winter':fontsize=24:fontcolor=0xD2BEA5@0.85:x=98:y=972",
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI      蓮 REN      美緒 MIO':fontsize=24:fontcolor=0xD2BEA5@0.82:x=98:y=1030",
    ]
    cw191, ch191 = 279, 496  # exact 9:16, 5*279 + 4*26 = 1395 + 104 = 1499 -> x = 812..2311
    for idx in range(10):
        sc_191.append(f"[{idx}:v]scale={cw191}:{ch191}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 812 + col * (cw191 + 26)
        y = 112 + row * (ch191 + 40)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_191.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
    fc_191 = ";".join(sc_191 + ov_191) + "," + ",".join(box_191)
    subprocess.run([ff, "-y", "-v", "error", *in_10, "-filter_complex", fc_191, "-frames:v", "1", str(li_191)],
                   check=True)
    print(f"  ✓ {li_191.relative_to(ROOT)}")

    # 7. LinkedIn Empty Bench Key Visual — Format A (4:3 Horizontal — 1800x1350)
    li_hero_4x3 = ig_dir / "poster_season1_linkedin_hero_4x3.png"
    vf_hero_4x3 = (
        "scale=2400:1350:flags=lanczos,crop=1800:1350:300:0,"
        # Soft dark top vignette + bottom theatrical billing gradient band
        "drawbox=x=0:y=0:w=1800:h=190:color=0x080604@0.54:t=fill,"
        "drawbox=x=0:y=945:w=1800:h=405:color=0x080604@0.76:t=fill,"
        "drawbox=x=36:y=36:w=1728:h=1278:color=0xE6B978@0.48:t=2,"
        # Top dialogue tagline
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」　「わざとですよ。」':fontsize=28:fontcolor=0xF8ECD8@0.94:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=72,"
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"   —   \"On purpose.\"':fontsize=23:fontcolor=0xE6B978@0.90:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=118,"
        # Bottom Theatrical Title Block
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=118:fontcolor=0xF8ECD8@0.98:"
        "shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=(w-text_w)/2:y=972,"
        "drawbox=x=630:y=1112:w=540:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=40:fontcolor=0xF2E1C6@0.96:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1132,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S   ·   A   Q U I E T   J A P A N E S E   D R A M A':fontsize=21:fontcolor=0xE6B978@0.92:"
        "x=(w-text_w)/2:y=1196,"
        f"drawtext=fontfile='{jp_font}':text='Spring  ·  Summer  ·  Autumn  ·  Winter          |          紗季 SAKI      蓮 REN      美緒 MIO':fontsize=21:fontcolor=0xD2BEA5@0.85:"
        "x=(w-text_w)/2:y=1248"
    )
    subprocess.run([ff, "-y", "-v", "error", "-i", str(OUT / "banner_still_life.png"),
                    "-vf", vf_hero_4x3, "-frames:v", "1", str(li_hero_4x3)], check=True)
    print(f"  ✓ {li_hero_4x3.relative_to(ROOT)}")

    # 8. LinkedIn Empty Bench Key Visual — Format B (Square 1:1 — 1800x1800)
    li_hero_sq = ig_dir / "poster_season1_linkedin_hero_square_1x1.png"
    vf_hero_sq = (
        "scale=3200:1800:flags=lanczos,crop=1800:1800:700:0,"
        "drawbox=x=0:y=0:w=1800:h=240:color=0x080604@0.56:t=fill,"
        "drawbox=x=0:y=1250:w=1800:h=550:color=0x080604@0.78:t=fill,"
        "drawbox=x=40:y=40:w=1720:h=1720:color=0xE6B978@0.48:t=2,"
        # Top dialogue tagline
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」　「わざとですよ。」':fontsize=32:fontcolor=0xF8ECD8@0.94:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=92,"
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"   —   \"On purpose.\"':fontsize=26:fontcolor=0xE6B978@0.90:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=146,"
        # Bottom Theatrical Title Block
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=144:fontcolor=0xF8ECD8@0.98:"
        "shadowcolor=0x000000@0.85:shadowx=3:shadowy=5:x=(w-text_w)/2:y=1290,"
        "drawbox=x=600:y=1462:w=600:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=46:fontcolor=0xF2E1C6@0.96:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1488,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S   ·   A   Q U I E T   J A P A N E S E   D R A M A':fontsize=23:fontcolor=0xE6B978@0.92:"
        "x=(w-text_w)/2:y=1568,"
        f"drawtext=fontfile='{en_font}':text='Spring   ·   Summer   ·   Autumn   ·   Winter':fontsize=22:fontcolor=0xD2BEA5@0.86:"
        "x=(w-text_w)/2:y=1622,"
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI        蓮 REN        美緒 MIO':fontsize=22:fontcolor=0xD2BEA5@0.84:"
        "x=(w-text_w)/2:y=1675"
    )
    subprocess.run([ff, "-y", "-v", "error", "-i", str(OUT / "banner_still_life.png"),
                    "-vf", vf_hero_sq, "-frames:v", "1", str(li_hero_sq)], check=True)
    print(f"  ✓ {li_hero_sq.relative_to(ROOT)}")

    # 9. LinkedIn Empty Bench Key Visual — Format C (Official 1.91:1 Landscape — 2400x1256)
    li_hero_191 = ig_dir / "poster_season1_linkedin_hero_191x1.png"
    fc_hero_191 = (
        "color=c=0x090807:s=2400x1256:d=1[bg];"
        "[0:v]scale=2560:1440:flags=lanczos,crop=2120:1256:220:110,format=rgba,"
        "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip((X-320)/420,0,1)'[st];"
        "[bg][st]overlay=280:0,"
        "drawbox=x=38:y=38:w=2324:h=1180:color=0xE6B978@0.48:t=2,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   1   ·   1 0   E P I S O D E S':fontsize=24:fontcolor=0xE6B978@0.92:x=105:y=185,"
        f"drawtext=fontfile='{jp_font}':text='終 電':fontsize=166:fontcolor=0xF8ECD8@0.98:shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=98:y=265,"
        "drawbox=x=105:y=472:w=620:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   L A S T   T R A I N':fontsize=48:fontcolor=0xF2E1C6@0.96:x=105:y=504,"
        f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=27:fontcolor=0xD2BEA5@0.88:x=108:y=580,"
        f"drawtext=fontfile='{jp_font}':text='「いつも乗り遅れるんですか？」':fontsize=31:fontcolor=0xF8ECD8@0.92:x=105:y=710,"
        f"drawtext=fontfile='{jp_font}':text='「わざとですよ。」':fontsize=31:fontcolor=0xF8ECD8@0.92:x=105:y=762,"
        f"drawtext=fontfile='{en_font}':text='\"Do you always miss it?\"  —  \"On purpose.\"':fontsize=25:fontcolor=0xE6B978@0.90:x=108:y=822,"
        "drawbox=x=105:y=940:w=620:h=1:color=0xE6B978@0.35:t=fill,"
        f"drawtext=fontfile='{en_font}':text='Spring  ·  Summer  ·  Autumn  ·  Winter':fontsize=24:fontcolor=0xD2BEA5@0.85:x=108:y=978,"
        f"drawtext=fontfile='{jp_font}':text='紗季 SAKI      蓮 REN      美緒 MIO':fontsize=24:fontcolor=0xD2BEA5@0.82:x=108:y=1036"
    )
    subprocess.run([ff, "-y", "-v", "error", "-i", str(OUT / "banner_still_life.png"),
                    "-filter_complex", fc_hero_191, "-frames:v", "1", str(li_hero_191)], check=True)
    print(f"  ✓ {li_hero_191.relative_to(ROOT)}")


def make_season2_posters(ff, ig_dir, jp_font, en_font):
    import subprocess

    # Season 2 10-episode card sets:
    # Set A: Location-Style titles (matches Season 1's The Platform, The Ramen Shop, etc.)
    s2_loc_cards = [
        "reel_cover_s2_ep01_seaside.png",
        "reel_cover_s2_ep02_carriage.png",
        "reel_cover_s2_ep03_bakery.png",
        "reel_cover_s2_ep04_booth.png",
        "reel_cover_s2_ep05_stairs.png",
        "reel_cover_s2_ep06_alt2_gaze.png",
        "reel_cover_s2_ep07_arcade.png",
        "reel_cover_s2_ep08_storefront.png",
        "reel_cover_s2_ep09_rooftop.png",
        "reel_cover_s2_ep10_first_train.png",
    ]
    # Set B: Official Episode titles (Good Morning, Good Night; That Voice; On Air; etc.)
    s2_ep_cards = [
        "reel_cover_s2_ep01.png",
        "reel_cover_s2_ep02.png",
        "reel_cover_s2_ep03.png",
        "reel_cover_s2_ep04.png",
        "reel_cover_s2_ep05.png",
        "reel_cover_s2_ep06_alt3_laugh.png",
        "reel_cover_s2_ep07.png",
        "reel_cover_s2_ep08.png",
        "reel_cover_s2_ep09.png",
        "reel_cover_s2_ep10.png",
    ]
    in_loc = []
    for c in s2_loc_cards:
        in_loc += ["-i", str(ig_dir / c)]
    in_ep = []
    for c in s2_ep_cards:
        in_ep += ["-i", str(ig_dir / c)]

    # 1. Season 2 LinkedIn 16:9 Grid (1920x1080) — Location Titles (1A) & Episode Titles (1B)
    for out_name, inputs in [
        ("poster_season2_linkedin_10episodes_grid_16x9.png", in_loc),
        ("poster_season2_linkedin_10episodes_titles_grid_16x9.png", in_ep),
    ]:
        dest = ig_dir / out_name
        sc = []
        ov = ["color=c=0x0E0D0C:s=1920x1080:d=1[bg0]"]
        pw, ph = 236, 420
        for idx in range(10):
            sc.append(f"[{idx}:v]scale={pw}:{ph}:flags=lanczos[p{idx}]")
            col = idx % 5
            row = idx // 5
            x = 602 + col * (pw + 20)
            y = 104 + row * (ph + 32)
            nxt = f"[bg{idx + 1}]" if idx < 9 else ""
            ov.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
        boxes = [
            "drawbox=x=32:y=32:w=1856:h=1016:color=0xE6B978@0.42:t=2",
            "drawbox=x=568:y=92:w=1:h=896:color=0xE6B978@0.28:t=fill",
            f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=19:fontcolor=0xE6B978@0.92:x=72:y=160",
            f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=128:fontcolor=0xF8ECD8@0.98:x=68:y=228",
            "drawbox=x=72:y=392:w=450:h=2:color=0xE6B978@0.85:t=fill",
            f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=35:fontcolor=0xF2E1C6@0.96:x=72:y=418",
            f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=21:fontcolor=0xD2BEA5@0.88:x=74:y=480",
            f"drawtext=fontfile='{jp_font}':text='「おはようございます。」':fontsize=24:fontcolor=0xF8ECD8@0.92:x=72:y=595",
            f"drawtext=fontfile='{jp_font}':text='「…いや、おやすみなさい、か。」':fontsize=24:fontcolor=0xF8ECD8@0.92:x=72:y=636",
            f"drawtext=fontfile='{en_font}':text='\"Good morning.\"  —  \"…Actually, good night.\"':fontsize=19:fontcolor=0xE6B978@0.90:x=74:y=684",
            "drawbox=x=72:y=790:w=450:h=1:color=0xE6B978@0.35:t=fill",
            f"drawtext=fontfile='{en_font}':text='Midwinter  ·  Late Winter  ·  Early Spring':fontsize=19:fontcolor=0xD2BEA5@0.85:x=74:y=822",
            f"drawtext=fontfile='{jp_font}':text='花 HANA        蒼太 SOTA':fontsize=19:fontcolor=0xD2BEA5@0.82:x=74:y=870",
        ]
        fc = ";".join(sc + ov) + "," + ",".join(boxes)
        subprocess.run([ff, "-y", "-v", "error", *inputs, "-filter_complex", fc, "-frames:v", "1", str(dest)],
                       check=True)
        print(f"  ✓ {dest.relative_to(ROOT)}")

    # 2. Season 2 LinkedIn Post Format A (Tight 4:3 Horizontal — 1800x1350): Edge-to-edge 5x2 Episode Grid
    s2_4x3 = ig_dir / "poster_season2_linkedin_post_4x3.png"
    sc_43 = []
    ov_43 = ["color=c=0x11100F:s=1800x1350:d=1[bg0]"]
    box_43 = [
        "drawbox=x=32:y=32:w=1736:h=1286:color=0xE6B978@0.45:t=2",
        f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=72:fontcolor=0xF8ECD8@0.98:x=85:y=68",
        f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=34:fontcolor=0xF2E1C6@0.96:x=282:y=86",
        "drawbox=x=785:y=74:w=1:h=58:color=0xE6B978@0.45:t=fill",
        f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S   ·   A   Q U I E T   J A P A N E S E   D R A M A':fontsize=19:fontcolor=0xE6B978@0.92:x=815:y=76",
        f"drawtext=fontfile='{jp_font}':text='「おはようございます。」 「…いや、おやすみなさい、か。」  —  \"Good morning.\" \"…Actually, good night.\"':fontsize=17:fontcolor=0xD2BEA5@0.88:x=815:y=110",
        f"drawtext=fontfile='{en_font}':text='Midwinter   ·   Late Winter   ·   Early Spring':fontsize=21:fontcolor=0xD2BEA5@0.86:x=85:y=1258",
        f"drawtext=fontfile='{jp_font}':text='花 HANA          蒼太 SOTA':fontsize=21:fontcolor=0xD2BEA5@0.86:x=1425:y=1258",
    ]
    cw43, ch43 = 297, 528
    for idx in range(10):
        sc_43.append(f"[{idx}:v]scale={cw43}:{ch43}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 85 + col * (cw43 + 36)
        y = 162 + row * (ch43 + 32)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_43.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
    fc_43 = ";".join(sc_43 + ov_43) + "," + ",".join(box_43)
    for out_43, inp in [
        ("poster_season2_linkedin_post_4x3.png", in_loc),
        ("poster_season2_linkedin_post_titles_4x3.png", in_ep),
    ]:
        d43 = ig_dir / out_43
        subprocess.run([ff, "-y", "-v", "error", *inp, "-filter_complex", fc_43, "-frames:v", "1", str(d43)],
                       check=True)
        print(f"  ✓ {d43.relative_to(ROOT)}")

    # 3. Season 2 LinkedIn Post Format B (Square 1:1 — 1800x1800): Centered Header + Full-Width 5x2 Episode Grid
    sc_sq = []
    ov_sq = ["color=c=0x0E0D0C:s=1800x1800:d=1[bg0]"]
    box_sq = [
        "drawbox=x=36:y=36:w=1728:h=1728:color=0xE6B978@0.45:t=2",
        f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=22:fontcolor=0xE6B978@0.92:x=(w-text_w)/2:y=78",
        f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=124:fontcolor=0xF8ECD8@0.98:x=(w-text_w)/2:y=122",
        "drawbox=x=640:y=272:w=520:h=2:color=0xE6B978@0.85:t=fill",
        f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=42:fontcolor=0xF2E1C6@0.96:x=(w-text_w)/2:y=294",
        f"drawtext=fontfile='{jp_font}':text='「おはようございます。」　「…いや、おやすみなさい、か。」   —   \"Good morning.\"  \"…Actually, good night.\"':fontsize=22:fontcolor=0xD2BEA5@0.88:x=(w-text_w)/2:y=362",
        f"drawtext=fontfile='{jp_font}':text='Midwinter  ·  Late Winter  ·  Early Spring          |          花 HANA      蒼太 SOTA':fontsize=22:fontcolor=0xD2BEA5@0.85:x=(w-text_w)/2:y=1690",
    ]
    cw_sq, ch_sq = 315, 560
    for idx in range(10):
        sc_sq.append(f"[{idx}:v]scale={cw_sq}:{ch_sq}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 64 + col * (cw_sq + 24)
        y = 435 + row * (ch_sq + 36)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_sq.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
    fc_sq = ";".join(sc_sq + ov_sq) + "," + ",".join(box_sq)
    for out_sq, inp in [
        ("poster_season2_linkedin_post_square_1x1.png", in_loc),
        ("poster_season2_linkedin_post_titles_square_1x1.png", in_ep),
    ]:
        dsq = ig_dir / out_sq
        subprocess.run([ff, "-y", "-v", "error", *inp, "-filter_complex", fc_sq, "-frames:v", "1", str(dsq)],
                       check=True)
        print(f"  ✓ {dsq.relative_to(ROOT)}")

    # 4. Season 2 LinkedIn Post Format C (Official 1.91:1 Landscape — 2400x1256)
    s2_191 = ig_dir / "poster_season2_linkedin_post_191x1.png"
    sc_191 = []
    ov_191 = ["color=c=0x0E0D0C:s=2400x1256:d=1[bg0]"]
    box_191 = [
        "drawbox=x=38:y=38:w=2324:h=1180:color=0xE6B978@0.45:t=2",
        "drawbox=x=760:y=98:w=1:h=1060:color=0xE6B978@0.30:t=fill",
        f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=24:fontcolor=0xE6B978@0.92:x=96:y=185",
        f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=160:fontcolor=0xF8ECD8@0.98:x=90:y=265",
        "drawbox=x=96:y=468:w=580:h=2:color=0xE6B978@0.85:t=fill",
        f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=44:fontcolor=0xF2E1C6@0.96:x=96:y=500",
        f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=26:fontcolor=0xD2BEA5@0.88:x=98:y=575",
        f"drawtext=fontfile='{jp_font}':text='「おはようございます。」':fontsize=30:fontcolor=0xF8ECD8@0.92:x=96:y=705",
        f"drawtext=fontfile='{jp_font}':text='「…いや、おやすみなさい、か。」':fontsize=30:fontcolor=0xF8ECD8@0.92:x=96:y=756",
        f"drawtext=fontfile='{en_font}':text='\"Good morning.\"  —  \"…Actually, good night.\"':fontsize=24:fontcolor=0xE6B978@0.90:x=98:y=816",
        "drawbox=x=96:y=935:w=580:h=1:color=0xE6B978@0.35:t=fill",
        f"drawtext=fontfile='{en_font}':text='Midwinter  ·  Late Winter  ·  Early Spring':fontsize=24:fontcolor=0xD2BEA5@0.85:x=98:y=972",
        f"drawtext=fontfile='{jp_font}':text='花 HANA        蒼太 SOTA':fontsize=24:fontcolor=0xD2BEA5@0.82:x=98:y=1030",
    ]
    cw191, ch191 = 279, 496
    for idx in range(10):
        sc_191.append(f"[{idx}:v]scale={cw191}:{ch191}:flags=lanczos[p{idx}]")
        col = idx % 5
        row = idx // 5
        x = 812 + col * (cw191 + 26)
        y = 112 + row * (ch191 + 40)
        nxt = f"[bg{idx + 1}]" if idx < 9 else ""
        ov_191.append(f"[bg{idx}][p{idx}]overlay={x}:{y}{nxt}")
    fc_191 = ";".join(sc_191 + ov_191) + "," + ",".join(box_191)
    subprocess.run([ff, "-y", "-v", "error", *in_loc, "-filter_complex", fc_191, "-frames:v", "1", str(s2_191)],
                   check=True)
    print(f"  ✓ {s2_191.relative_to(ROOT)}")

    # 5. Season 2 Hero Key Visual Posters (Vertical 9:16 + 4:5 + 4-Strip Editorial, matching Season 1's exact layout)
    for out_9x16, src_9x16, cast_line in [
        ("poster_season2_hero_9x16.png", "refs_s2e01/opening.png", "花 HANA          蒼太 SOTA"),
        ("poster_season2_hero_cast_9x16.png", "refs_s2e01/opening.png", "花 HANA        蒼太 SOTA        紗季 SAKI        蓮 REN"),
        ("poster_season2_hero_train_9x16.png", "refs_s2e01c/opening.png", "花 HANA          蒼太 SOTA"),
        ("poster_season2_hero_spring_9x16.png", "refs_s2e10g/opening.png", "花 HANA          蒼太 SOTA"),
    ]:
        s2_hero_9x16 = ig_dir / out_9x16
        vf_s2_hero_9x16 = (
            "scale=1080:1920:flags=lanczos,"
            "geq="
            "r='r(X,Y)*(1-0.52*clip((360-Y)/360,0,1))':"
            "g='g(X,Y)*(1-0.52*clip((360-Y)/360,0,1))':"
            "b='b(X,Y)*(1-0.52*clip((360-Y)/360,0,1))',"
            "drawbox=x=0:y=1310:w=1080:h=610:color=0x080604@0.72:t=fill,"
            "drawbox=x=54:y=54:w=972:h=1812:color=0xE6B978@0.45:t=2,"
            f"drawtext=fontfile='{jp_font}':text='「おはようございます。」　「…いや、おやすみなさい、か。」':fontsize=27:fontcolor=0xF8ECD8@0.94:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=115,"
            f"drawtext=fontfile='{en_font}':text='\"Good morning.\"   —   \"…Actually, good night.\"':fontsize=24:fontcolor=0xE6B978@0.92:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=165,"
            f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=136:fontcolor=0xF8ECD8@0.98:"
            "shadowcolor=0x000000@0.85:shadowx=3:shadowy=5:x=(w-text_w)/2:y=1355,"
            "drawbox=x=320:y=1520:w=440:h=2:color=0xE6B978@0.85:t=fill,"
            f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=42:fontcolor=0xF2E1C6@0.96:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1545,"
            f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=24:fontcolor=0xE6B978@0.92:"
            "x=(w-text_w)/2:y=1620,"
            f"drawtext=fontfile='{en_font}':text='Midwinter   ·   Late Winter   ·   Early Spring':fontsize=22:fontcolor=0xD2BEA5@0.85:"
            "x=(w-text_w)/2:y=1672,"
            f"drawtext=fontfile='{jp_font}':text='{cast_line}':fontsize=22:fontcolor=0xD2BEA5@0.82:"
            "x=(w-text_w)/2:y=1765"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(ROOT / src_9x16),
                        "-vf", vf_s2_hero_9x16, "-frames:v", "1", str(s2_hero_9x16)], check=True)
        subprocess.run([ff, "-y", "-v", "error", "-i", str(s2_hero_9x16), "-q:v", "2",
                        str(OUT / "youtube_posts_jpg" / out_9x16.replace(".png", ".jpg"))], check=True)
        print(f"  ✓ {s2_hero_9x16.relative_to(ROOT)}")

    # 4:5 Feed Version (1080x1350) of Season 2 Hero Poster
    s2_hero_4x5 = ig_dir / "poster_season2_hero_4x5.png"
    vf_s2_hero_4x5 = (
        "scale=1080:1920:flags=lanczos,crop=1080:1350:0:210,"
        "geq="
        "r='r(X,Y)*(1-0.48*clip((220-Y)/220,0,1))':"
        "g='g(X,Y)*(1-0.48*clip((220-Y)/220,0,1))':"
        "b='b(X,Y)*(1-0.48*clip((220-Y)/220,0,1))',"
        "drawbox=x=0:y=940:w=1080:h=410:color=0x080604@0.74:t=fill,"
        "drawbox=x=46:y=46:w=988:h=1258:color=0xE6B978@0.45:t=2,"
        f"drawtext=fontfile='{jp_font}':text='「おはようございます。」　「…いや、おやすみなさい、か。」':fontsize=25:fontcolor=0xF8ECD8@0.94:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=78,"
        f"drawtext=fontfile='{en_font}':text='\"Good morning.\"   —   \"…Actually, good night.\"':fontsize=22:fontcolor=0xE6B978@0.92:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=122,"
        f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=112:fontcolor=0xF8ECD8@0.98:"
        "shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=(w-text_w)/2:y=968,"
        "drawbox=x=330:y=1104:w=420:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=38:fontcolor=0xF2E1C6@0.96:"
        "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1124,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=22:fontcolor=0xE6B978@0.92:"
        "x=(w-text_w)/2:y=1188,"
        f"drawtext=fontfile='{jp_font}':text='花 HANA          蒼太 SOTA':fontsize=21:fontcolor=0xD2BEA5@0.82:"
        "x=(w-text_w)/2:y=1242"
    )
    subprocess.run([ff, "-y", "-v", "error", "-i", str(ROOT / "refs_s2e01/opening.png"),
                    "-vf", vf_s2_hero_4x5, "-frames:v", "1", str(s2_hero_4x5)], check=True)
    print(f"  ✓ {s2_hero_4x5.relative_to(ROOT)}")

    # 4-Strip Editorial Poster (9:16 1080x1920) for Season 2 matching poster_season1_four_seasons_9x16.png
    s2_seasons_9x16 = ig_dir / "poster_season2_four_seasons_9x16.png"
    fc_s2_seasons = (
        "color=c=0x0D0B09:s=1080x1920:d=1[canvas];"
        "[0:v]scale=940:1671:flags=lanczos,crop=940:295:0:690[s1];"
        "[1:v]scale=940:1671:flags=lanczos,crop=940:295:0:640[s2];"
        "[2:v]scale=940:1671:flags=lanczos,crop=940:295:0:755[s3];"
        "[3:v]scale=940:1671:flags=lanczos,crop=940:295:0:660[s4];"
        "[canvas][s1]overlay=70:110[c1];"
        "[c1][s2]overlay=70:425[c2];"
        "[c2][s3]overlay=70:740[c3];"
        "[c3][s4]overlay=70:1055,"
        "drawbox=x=44:y=44:w=992:h=1832:color=0xE6B978@0.45:t=2,"
        "drawbox=x=70:y=110:w=940:h=295:color=0xE6B978@0.5:t=2,"
        "drawbox=x=70:y=425:w=940:h=295:color=0xE6B978@0.5:t=2,"
        "drawbox=x=70:y=740:w=940:h=295:color=0xE6B978@0.5:t=2,"
        "drawbox=x=70:y=1055:w=940:h=295:color=0xE6B978@0.5:t=2,"
        f"drawtext=fontfile='{en_font}':text='SEASIDE STATION · 04\\:58':fontsize=20:fontcolor=0xF8ECD8@0.92:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=368,"
        f"drawtext=fontfile='{en_font}':text='COASTAL TRAIN · 05\\:20':fontsize=20:fontcolor=0xF8ECD8@0.92:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=683,"
        f"drawtext=fontfile='{en_font}':text='MORNING FERRY · 07\\:30':fontsize=20:fontcolor=0xF8ECD8@0.92:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=998,"
        f"drawtext=fontfile='{en_font}':text='HARBOUR ROOFTOP · 01\\:00':fontsize=20:fontcolor=0xF8ECD8@0.92:shadowcolor=0x000000@0.9:shadowx=2:shadowy=2:x=92:y=1313,"
        f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=126:fontcolor=0xF8ECD8@0.98:x=(w-text_w)/2:y=1400,"
        "drawbox=x=320:y=1554:w=440:h=2:color=0xE6B978@0.85:t=fill,"
        f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=40:fontcolor=0xF2E1C6@0.96:x=(w-text_w)/2:y=1578,"
        f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=23:fontcolor=0xE6B978@0.92:x=(w-text_w)/2:y=1648,"
        f"drawtext=fontfile='{jp_font}':text='「おはようございます。」':fontsize=28:fontcolor=0xD2BEA5@0.90:x=(w-text_w)/2:y=1715,"
        f"drawtext=fontfile='{en_font}':text='Two strangers. Ten mornings. One first train before dawn.':fontsize=23:fontcolor=0xD2BEA5@0.82:x=(w-text_w)/2:y=1768"
    )
    subprocess.run([
        ff, "-y", "-v", "error",
        "-i", str(ROOT / "refs_s2e01/opening.png"),
        "-i", str(ROOT / "refs_s2e02b/opening.png"),
        "-i", str(ROOT / "refs_s2e06/alt2_surprised_gaze.png"),
        "-i", str(ROOT / "refs_s2e09/opening.png"),
        "-filter_complex", fc_s2_seasons, "-frames:v", "1", str(s2_seasons_9x16)
    ], check=True)
    subprocess.run([ff, "-y", "-v", "error", "-i", str(s2_seasons_9x16), "-q:v", "2",
                    str(OUT / "youtube_posts_jpg" / "poster_season2_four_seasons_9x16.jpg")], check=True)
    print(f"  ✓ {s2_seasons_9x16.relative_to(ROOT)}")

    # Season 2 LinkedIn Hero Key Visuals: (A) Characters on Bench (banner_s2_couple.png) & (B) Empty Seaside Station (banner_s2_empty.png)
    for slug, src_path in [
        ("hero", OUT / "banner_s2_couple.png"),
        ("empty_hero", OUT / "banner_s2_empty.png"),
    ]:
        if not src_path.exists():
            continue
        # 16:9 (1920x1080): Left Title Block + Right Seaside Bench Scene
        out_16x9 = ig_dir / f"poster_season2_linkedin_{slug}_16x9.png"
        fc_16x9 = (
            "color=c=0x090807:s=1920x1080:d=1[bg];"
            "[0:v]scale=2160:1215:flags=lanczos,crop=1920:1080:0:95,format=rgba,"
            "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip((X-420)/380,0,1)'[st];"
            "[bg][st]overlay=230:0,"
            "drawbox=x=36:y=36:w=1848:h=1008:color=0xE6B978@0.48:t=2,"
            f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=21:fontcolor=0xE6B978@0.92:x=95:y=165,"
            f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=142:fontcolor=0xF8ECD8@0.98:shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=90:y=235,"
            "drawbox=x=95:y=412:w=540:h=2:color=0xE6B978@0.85:t=fill,"
            f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=40:fontcolor=0xF2E1C6@0.96:x=95:y=438,"
            f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=24:fontcolor=0xD2BEA5@0.88:x=97:y=505,"
            f"drawtext=fontfile='{jp_font}':text='「おはようございます。」':fontsize=27:fontcolor=0xF8ECD8@0.92:x=95:y=620,"
            f"drawtext=fontfile='{jp_font}':text='「…いや、おやすみなさい、か。」':fontsize=27:fontcolor=0xF8ECD8@0.92:x=95:y=664,"
            f"drawtext=fontfile='{en_font}':text='\"Good morning.\"  —  \"…Actually, good night.\"':fontsize=22:fontcolor=0xE6B978@0.90:x=97:y=715,"
            "drawbox=x=95:y=815:w=540:h=1:color=0xE6B978@0.35:t=fill,"
            f"drawtext=fontfile='{en_font}':text='Midwinter  ·  Late Winter  ·  Early Spring':fontsize=21:fontcolor=0xD2BEA5@0.85:x=97:y=845,"
            f"drawtext=fontfile='{jp_font}':text='花 HANA          蒼太 SOTA':fontsize=21:fontcolor=0xD2BEA5@0.82:x=97:y=895"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src_path),
                        "-filter_complex", fc_16x9, "-frames:v", "1", str(out_16x9)], check=True)
        print(f"  ✓ {out_16x9.relative_to(ROOT)}")

        # 4:3 Horizontal (1800x1350)
        out_4x3 = ig_dir / f"poster_season2_linkedin_{slug}_4x3.png"
        vf_4x3 = (
            "scale=2400:1350:flags=lanczos,crop=1800:1350:300:0,"
            "drawbox=x=0:y=0:w=1800:h=190:color=0x080604@0.54:t=fill,"
            "drawbox=x=0:y=945:w=1800:h=405:color=0x080604@0.76:t=fill,"
            "drawbox=x=36:y=36:w=1728:h=1278:color=0xE6B978@0.48:t=2,"
            f"drawtext=fontfile='{jp_font}':text='「おはようございます。」　「…いや、おやすみなさい、か。」':fontsize=28:fontcolor=0xF8ECD8@0.94:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=72,"
            f"drawtext=fontfile='{en_font}':text='\"Good morning.\"   —   \"…Actually, good night.\"':fontsize=23:fontcolor=0xE6B978@0.90:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=118,"
            f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=118:fontcolor=0xF8ECD8@0.98:"
            "shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=(w-text_w)/2:y=972,"
            "drawbox=x=630:y=1112:w=540:h=2:color=0xE6B978@0.85:t=fill,"
            f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=40:fontcolor=0xF2E1C6@0.96:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1132,"
            f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S   ·   A   Q U I E T   J A P A N E S E   D R A M A':fontsize=21:fontcolor=0xE6B978@0.92:"
            "x=(w-text_w)/2:y=1196,"
            f"drawtext=fontfile='{jp_font}':text='Midwinter  ·  Late Winter  ·  Early Spring          |          花 HANA      蒼太 SOTA':fontsize=21:fontcolor=0xD2BEA5@0.85:"
            "x=(w-text_w)/2:y=1248"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src_path),
                        "-vf", vf_4x3, "-frames:v", "1", str(out_4x3)], check=True)
        print(f"  ✓ {out_4x3.relative_to(ROOT)}")

        # Square 1:1 (1800x1800) — Ideal for YouTube Community Post & LinkedIn Feed
        out_sq = ig_dir / f"poster_season2_linkedin_{slug}_square_1x1.png"
        vf_sq = (
            "scale=3200:1800:flags=lanczos,crop=1800:1800:700:0,"
            "drawbox=x=0:y=0:w=1800:h=240:color=0x080604@0.56:t=fill,"
            "drawbox=x=0:y=1250:w=1800:h=550:color=0x080604@0.78:t=fill,"
            "drawbox=x=40:y=40:w=1720:h=1720:color=0xE6B978@0.48:t=2,"
            f"drawtext=fontfile='{jp_font}':text='「おはようございます。」　「…いや、おやすみなさい、か。」':fontsize=31:fontcolor=0xF8ECD8@0.94:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=92,"
            f"drawtext=fontfile='{en_font}':text='\"Good morning.\"   —   \"…Actually, good night.\"':fontsize=25:fontcolor=0xE6B978@0.90:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=2:x=(w-text_w)/2:y=146,"
            f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=144:fontcolor=0xF8ECD8@0.98:"
            "shadowcolor=0x000000@0.85:shadowx=3:shadowy=5:x=(w-text_w)/2:y=1290,"
            "drawbox=x=600:y=1462:w=600:h=2:color=0xE6B978@0.85:t=fill,"
            f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=46:fontcolor=0xF2E1C6@0.96:"
            "shadowcolor=0x000000@0.85:shadowx=2:shadowy=3:x=(w-text_w)/2:y=1488,"
            f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S   ·   A   Q U I E T   J A P A N E S E   D R A M A':fontsize=23:fontcolor=0xE6B978@0.92:"
            "x=(w-text_w)/2:y=1568,"
            f"drawtext=fontfile='{en_font}':text='Midwinter   ·   Late Winter   ·   Early Spring':fontsize=22:fontcolor=0xD2BEA5@0.86:"
            "x=(w-text_w)/2:y=1622,"
            f"drawtext=fontfile='{jp_font}':text='花 HANA          蒼太 SOTA':fontsize=22:fontcolor=0xD2BEA5@0.84:"
            "x=(w-text_w)/2:y=1675"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src_path),
                        "-vf", vf_sq, "-frames:v", "1", str(out_sq)], check=True)
        print(f"  ✓ {out_sq.relative_to(ROOT)}")

        # Official 1.91:1 Landscape (2400x1256)
        out_191 = ig_dir / f"poster_season2_linkedin_{slug}_191x1.png"
        fc_191_hero = (
            "color=c=0x090807:s=2400x1256:d=1[bg];"
            "[0:v]scale=2560:1440:flags=lanczos,crop=2120:1256:220:110,format=rgba,"
            "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip((X-320)/420,0,1)'[st];"
            "[bg][st]overlay=280:0,"
            "drawbox=x=38:y=38:w=2324:h=1180:color=0xE6B978@0.48:t=2,"
            f"drawtext=fontfile='{en_font}':text='S E A S O N   2   ·   1 0   E P I S O D E S':fontsize=24:fontcolor=0xE6B978@0.92:x=105:y=185,"
            f"drawtext=fontfile='{jp_font}':text='始 発':fontsize=166:fontcolor=0xF8ECD8@0.98:shadowcolor=0x000000@0.85:shadowx=3:shadowy=4:x=98:y=265,"
            "drawbox=x=105:y=472:w=620:h=2:color=0xE6B978@0.85:t=fill,"
            f"drawtext=fontfile='{en_font}':text='T H E   F I R S T   T R A I N':fontsize=46:fontcolor=0xF2E1C6@0.96:x=105:y=504,"
            f"drawtext=fontfile='{en_font}':text='A Quiet Vertical Japanese Drama Series':fontsize=27:fontcolor=0xD2BEA5@0.88:x=108:y=580,"
            f"drawtext=fontfile='{jp_font}':text='「おはようございます。」':fontsize=31:fontcolor=0xF8ECD8@0.92:x=105:y=710,"
            f"drawtext=fontfile='{jp_font}':text='「…いや、おやすみなさい、か。」':fontsize=31:fontcolor=0xF8ECD8@0.92:x=105:y=762,"
            f"drawtext=fontfile='{en_font}':text='\"Good morning.\"  —  \"…Actually, good night.\"':fontsize=25:fontcolor=0xE6B978@0.90:x=108:y=822,"
            "drawbox=x=105:y=940:w=620:h=1:color=0xE6B978@0.35:t=fill,"
            f"drawtext=fontfile='{en_font}':text='Midwinter  ·  Late Winter  ·  Early Spring':fontsize=24:fontcolor=0xD2BEA5@0.85:x=108:y=978,"
            f"drawtext=fontfile='{jp_font}':text='花 HANA          蒼太 SOTA':fontsize=24:fontcolor=0xD2BEA5@0.82:x=108:y=1036"
        )
        subprocess.run([ff, "-y", "-v", "error", "-i", str(src_path),
                        "-filter_complex", fc_191_hero, "-frames:v", "1", str(out_191)], check=True)
        print(f"  ✓ {out_191.relative_to(ROOT)}")


def main():
    OUT.mkdir(exist_ok=True)
    if "reels" in sys.argv:   # `refs brand reels`: only the episode reel covers (skips key art + banners)
        import subprocess as _sp
        _run = _sp.run

        def _run_if_src(cmd, *a, **k):   # skip covers whose source frame isn't on this Mac (older seasons)
            if "-i" in cmd and not pathlib.Path(cmd[cmd.index("-i") + 1]).exists():
                return None
            return _run(cmd, *a, **k)
        _sp.run = _run_if_src
        try:
            make_instagram_assets()
        finally:
            _sp.run = _run
        print("BRAND_DONE"); return
    missing = [(name, ratio, refs, what) for name, (ratio, refs, what) in ITEMS.items()
               if not (OUT / f"{name}.png").exists()]
    if missing:
        import make_refs as mr
        client = mr.genai.Client(vertexai=True, project=gcp_project(),
                                 location="global")
        for name, ratio, refs, what in missing:
            dest = OUT / f"{name}.png"
            mr.gen(client, [mr.png(ROOT / r) for r in refs] + [f"{what} {LOOK}"], ratio, dest)
            time.sleep(2)
    make_youtube_banners()
    make_youtube_watermarks()
    make_instagram_assets()
    print("BRAND_DONE")


if __name__ == "__main__":
    main()
