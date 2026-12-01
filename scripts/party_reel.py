#!/usr/bin/env python3
"""Beat-synced party recap reel with the "muted luxury film" grade
(see prompts/lifestyle-recap-edit-and-grade.md), adapted for neon nightlife.

Usage:
  python3 scripts/party_reel.py SRC_DIR OUT.mp4 [--work DIR] [--storyboard]

SRC_DIR holds the raw clips; each EDL entry names a clip by filename prefix.
"""
import argparse, glob, json, math, os, subprocess, sys

FPS = 25
W, H = 1080, 1920

# Music: "Ayo (Life Is Real)" DJ Johnny edit, 122.01 BPM. The drop's downbeat is at
# 224.323 s; the bed starts one bar earlier so the hook plays over the riser and the
# first cut lands on the drop.
BPM = 122.01
BEAT = 60 / BPM
UNIT = 2 * BEAT                 # cut grid = every 2 beats (0.98 s)
GRID0 = 4 * BEAT                # reel time of the drop (hook length = 1 bar)
MUSIC = "f5bb"                  # audio bed (filename prefix in SRC_DIR)
MUSIC_IN = 224.323 - GRID0      # 222.356 s
FADE_OUT = 1.5

# (clip prefix, in-point seconds, length in grid units). Shot boundaries sit at
# GRID0 + cumulative_units * UNIT; the hook has 0 units, so it ends on the drop.
EDL = [
    ("76c8", 0.30, 0),   # hook over the riser: laughing to camera + title
    ("38d9", 6.00, 1),   # DROP: "come for the vibes" sign
    ("6da4", 1.50, 1),   # wide: crowd under bunting
    ("a1e5", 3.00, 1),   # event sign
    ("069d", 1.00, 1),   # dancing with sign
    ("ab73", 0.50, 1),
    ("5384", 9.00, 1),   # neon green
    ("c86b", 0.80, 0.5), # DJ booth  (burst)
    ("7997", 2.70, 0.5), # red neon  (burst)
    ("7997", 3.80, 1),   # green neon
    ("ea5e", 11.0, 1),
    ("916c", 14.5, 0.5),
    ("cbc1", 8.30, 0.5),
    ("cbc1", 6.70, 1),   # women laughing
    ("76c8", 5.00, 1),
    ("069d", 5.50, 0.5),
    ("ab73", 9.00, 0.5),
    ("ea5e", 15.8, 1),
    ("916c", 3.70, 0.5),
    ("5384", 12.5, 0.5),
    ("1ddb", 8.00, 1),
    ("38d9", 14.5, 1),
    ("916c", 22.0, 1),
    ("916c", 18.5, 1),
    ("ab73", 15.0, 1),   # wide bunting
    ("7997", 6.00, 1),
    ("cbc1", 1.60, 1),
    ("ea5e", 18.3, 1),
    ("76c8", 26.0, 2),   # wide crowd
    ("a1e5", 7.00, 1),
    ("069d", 6.30, 2),   # outro: "stay for the people", ends on a bar line
]

TITLE = "SATURDAY NIGHT"
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
TARGET_LUMA = 0.38   # per-shot exposure normalisation target (0-1)
WB_STRENGTH = 0.75   # 0 = keep LED cast, 1 = full grey-world neutralisation
GLOW = 0.10          # halation strength

# Night-adapted "muted luxury film" grade.
GRADE = ",".join([
    "eq=contrast=0.94:saturation=0.66",
    "huesaturation=saturation=-0.25:colors=g+y:strength=1",  # tame neon green/yellow
    "curves=r='0/0.06 0.25/0.24 0.5/0.51 0.8/0.80 1/0.93'"
    ":g='0/0.065 0.25/0.235 0.5/0.49 0.8/0.785 1/0.92'"
    ":b='0/0.095 0.25/0.25 0.5/0.47 0.8/0.76 1/0.90'",
    "colorbalance=bs=0.035:bm=-0.02:rm=0.02:rh=0.025:gh=0.01",
])


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(cmd)}\n{r.stderr[-2000:]}")
    return r


def src(d, prefix):
    m = glob.glob(os.path.join(d, prefix + "*"))
    if len(m) != 1:
        sys.exit(f"clip prefix {prefix!r}: {len(m)} matches")
    return m[0]


def probe(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height", "-of", "json", path])
    s = json.loads(r.stdout)["streams"][0]
    return s["width"], s["height"]


def shot_stats(path, t, dur):
    """Mean luma and mean R, G, B (0-1) over the shot."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-t", f"{dur:.3f}", "-i", path,
                        "-vf", "fps=4,scale=64:-2,format=rgb24", "-f", "rawvideo", "-"],
                       capture_output=True)
    b = r.stdout
    if not b:
        return TARGET_LUMA, (1, 1, 1)
    n = len(b) // 3
    rgb = [sum(b[c::3]) / n / 255 for c in range(3)]
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return lum, rgb


def wb_gains(rgb):
    """Partial grey-world white balance: pull the LED colour cast most of the way
    to a slightly warm neutral (R:G:B = 1.04:1:0.93), keeping luminance."""
    tgt = (1.04, 1.0, 0.93)
    m = sum(rgb) / 3 or 1e-3
    g = [max(0.72, min(1.4, (tgt[c] * m / max(rgb[c], 1e-3)) ** WB_STRENGTH)) for c in range(3)]
    k = 0.2126 * g[0] * rgb[0] + 0.7152 * g[1] * rgb[1] + 0.0722 * g[2] * rgb[2]
    k = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / max(k, 1e-3)
    return [x * k for x in g]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--work", default="work_reel")
    ap.add_argument("--storyboard", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)

    # Shot k ends on grid line sum(units). Grid line n is at GRID0 + n*UNIT for n>=0,
    # hook (shot 0) ends at grid line `units` (so it is 0 -> GRID0 + 1*UNIT).
    ends, n = [], 0.0
    for _, _, u in EDL:
        n += u
        ends.append(round((GRID0 + n * UNIT) * FPS))
    starts = [0] + ends[:-1]

    if a.storyboard:
        from PIL import Image, ImageDraw
        tiles = []
        for i, ((p, t, u), s, e) in enumerate(zip(EDL, starts, ends)):
            f = os.path.join(a.work, f"sb{i:02d}.jpg")
            mid = t + (e - s) / FPS / 2
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{mid:.3f}", "-i", src(a.src, p),
                 "-frames:v", "1", "-vf", "scale=-2:300,crop=168:300", f])
            im = Image.open(f); ImageDraw.Draw(im).text((4, 4), f"{i} {p}@{t}", fill="yellow")
            tiles.append(im)
        cols = 11; rows = math.ceil(len(tiles) / cols)
        sheet = Image.new("RGB", (cols * 168, rows * 300))
        for i, im in enumerate(tiles):
            sheet.paste(im, ((i % cols) * 168, (i // cols) * 300))
        sheet.save(a.out); print("storyboard ->", a.out); return

    # 1. render each shot: normalise exposure, reframe to 9:16, grade
    parts = []
    for i, ((p, t, u), s, e) in enumerate(zip(EDL, starts, ends)):
        path = src(a.src, p); nfr = e - s; dur = nfr / FPS
        w, h = probe(path)
        lum, rgb = shot_stats(path, t, dur)
        gr, gg, gb = wb_gains(rgb)
        gamma = max(0.85, min(1.7, math.log(max(lum, 0.02)) / math.log(TARGET_LUMA)))  # eq gamma>1 brightens
        crop = f"crop=ih*9/16:ih," if w > h else ""
        vf = (f"{crop}hqdn3d=2:2:4:4,scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H},fps={FPS},colorchannelmixer=rr={gr:.3f}:gg={gg:.3f}:bb={gb:.3f},"
              f"eq=gamma={gamma:.3f},{GRADE},setsar=1")
        out = os.path.join(a.work, f"shot{i:02d}.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", path, "-vf", vf,
             "-frames:v", str(nfr), "-an", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
             "-pix_fmt", "yuv420p", out])
        parts.append(out)
        print(f"shot {i:2d} {p}@{t:5.2f} {dur:.2f}s luma {lum:.2f} gamma {gamma:.2f} wb {gr:.2f}/{gg:.2f}/{gb:.2f}")

    lst = os.path.join(a.work, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(x)}'\n" for x in parts)

    # 2. title card PNG (white, soft glow)
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    font = ImageFont.truetype(FONT, 96)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
    bw = d.textlength(TITLE, font=font)
    xy = ((W - bw) / 2, H * 0.40)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(xy, TITLE, font=font, fill=(255, 225, 190, 200))
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((xy[0], xy[1] + 6), TITLE, font=font, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    d.text(xy, TITLE, font=font, fill=(248, 244, 238, 255))
    title = Image.alpha_composite(Image.alpha_composite(shadow, glow), txt)
    tpng = os.path.join(a.work, "title.png"); title.save(tpng)

    # 3. concat + finishing (halation glow, vignette, grain) + title + music bed
    total = ends[-1] / FPS
    hook_end = ends[0] / FPS
    fc = (
        "[0:v]split[a][b];[b]curves=all='0/0 0.75/0 1/1',gblur=sigma=24[gl];"
        f"[a][gl]blend=all_mode=screen:all_opacity={GLOW},"
        "vignette=angle=PI/5:mode=forward,noise=c0s=7:c0f=t+u,format=yuv420p[v0];"
        f"[1:v]format=rgba,fade=t=in:st=0.15:d=0.25:alpha=1,"
        f"fade=t=out:st={hook_end - 0.25:.3f}:d=0.25:alpha=1[t];"
        f"[v0][t]overlay=0:0:enable='lte(t,{hook_end:.3f})'[v];"
        f"[2:a]atrim=start={MUSIC_IN}:duration={total:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=in:d=0.05,afade=t=out:st={total - FADE_OUT:.3f}:d={FADE_OUT},"
        "loudnorm=I=-14:TP=-1.0:LRA=9[a]"
    )
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", tpng,
         "-i", src(a.src, MUSIC), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-t", f"{total:.3f}", "-r", str(FPS), "-c:v", "libx264", "-crf", "19", "-preset", "slow",
         "-profile:v", "high", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
         "-movflags", "+faststart", a.out])
    print(f"done -> {a.out} ({total:.2f}s, {len(EDL)} shots)")


if __name__ == "__main__":
    main()
