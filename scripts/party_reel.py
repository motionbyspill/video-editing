#!/usr/bin/env python3
"""Beat-synced Femz & Friends party reel.

Look: moves section by section between the three reference grades (LOOKS): cinematic
night teal & orange, muted cool film, and warm muted luxury; rounded film gate on top.
Edit: cuts on a 2-beat grid with cinematic transitions (flash, whip-blur, zoom punch,
dissolves, light leaks) centred on the beat. Animated logo entrance over the riser and a
kinetic-type outro ending on the logo (scripts/motion.py).

Usage:
  python3 scripts/party_reel.py SRC_DIR OUT.mp4 [--work DIR] [--storyboard]

SRC_DIR holds the raw clips and the music; EDL entries name files by filename prefix.
"""
import argparse, glob, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
LOGO = os.path.join(ASSETS, "femz_logo_dark_bg.png")   # cream "& FRIENDS" for dark footage

FPS = 25
W, H = 1080, 1920

# Music: "Ayo (Life Is Real)" DJ Johnny edit, 122.01 BPM. The drop's downbeat is at
# 224.323 s; the bed starts one bar earlier so the logo plays over the riser and the
# first cut lands on the drop.
BPM = 122.01
BEAT = 60 / BPM
UNIT = 2 * BEAT                 # cut grid = every 2 beats (0.98 s)
GRID0 = 4 * BEAT                # reel time of the drop (hook length = 1 bar)
MUSIC = "f5bb"
MUSIC_IN = 224.323 - GRID0      # 222.356 s
FADE_OUT = 1.6

# (clip prefix, in-point seconds, length in grid units). Shot boundaries sit at
# GRID0 + cumulative_units * UNIT; the hook has 0 units, so it ends on the drop.
# "ENDCARD" is the logo card.
EDL = [
    ("76c8", 0.30, 0),   # 0  hook over the riser + logo
    ("38d9", 6.00, 1),   # 1  DROP: "come for the vibes" sign
    ("6da4", 1.50, 1),   # 2  wide: crowd under bunting
    ("a1e5", 3.00, 1),   # 3  event sign
    ("069d", 1.00, 1),   # 4  dancing with sign
    ("ab73", 0.50, 1),   # 5
    ("5384", 9.00, 1),   # 6  neon green
    ("c86b", 0.80, 0.5), # 7  DJ booth  (burst)
    ("7997", 2.70, 0.5), # 8  red neon  (burst)
    ("7997", 3.80, 1),   # 9  green neon
    ("ea5e", 11.0, 1),   # 10
    ("916c", 14.5, 0.5), # 11
    ("cbc1", 8.30, 0.5), # 12
    ("cbc1", 6.70, 1),   # 13 women laughing
    ("76c8", 5.00, 1),   # 14
    ("069d", 5.50, 0.5), # 15
    ("ab73", 9.00, 0.5), # 16
    ("ea5e", 15.8, 1),   # 17
    ("916c", 3.70, 0.5), # 18
    ("5384", 12.5, 0.5), # 19
    ("1ddb", 8.00, 1),   # 20
    ("38d9", 14.5, 1),   # 21
    ("916c", 22.0, 1),   # 22
    ("916c", 18.5, 1),   # 23
    ("ab73", 15.0, 1),   # 24 wide bunting
    ("7997", 6.00, 1),   # 25
    ("cbc1", 1.60, 1),   # 26
    ("ea5e", 18.3, 1),   # 27
    ("76c8", 26.0, 2),   # 28 wide crowd
    ("a1e5", 7.00, 1),   # 29
    ("069d", 6.30, 1),   # 30 "stay for the people"
    ("ENDCARD", 0, 7),   # 31 kinetic-type outro + logo (14 beats, see motion.py)
]

# Transition INTO shot k: (xfade type, frames). Missing = hard cut. Centred on the beat.
TRANS = {
    1:  ("fadewhite", 4),   # flash on the drop
    3:  ("hblur", 6),       # whip
    5:  ("zoomin", 6),      # punch-in
    10: ("hblur", 6),
    14: ("fade", 8),        # dissolve
    18: ("smoothleft", 6),  # whip slide
    21: ("zoomin", 6),
    23: ("hblur", 6),
    24: ("fade", 10),
    26: ("fadewhite", 4),
    28: ("fade", 10),
    29: ("hblur", 6),
    30: ("fade", 8),
    31: ("fadewhite", 4),   # flash into the cream type card
}
LEAKS = {1, 13, 24, 28}     # warm light leak flaring over the head of these shots

WB_STRENGTH = 0.75   # 0 = keep LED cast, 1 = full grey-world neutralisation
GLOW = 0.12          # halation strength

# The grade moves between the three reference looks, section by section.
LOOKS = {
    # fce2 reference: cinematic night teal & orange. Deep blacks, teal-blue shadows,
    # warm mids, amber highlights rolled off hard; neon greens/magentas tamed.
    "night": dict(target=0.33, wb=(1.04, 1.0, 0.93), grade=",".join([
        "eq=contrast=1.0:saturation=0.88",
        "huesaturation=saturation=-0.3:colors=g+m:strength=1",
        "curves=r='0/0.025 0.12/0.075 0.35/0.30 0.65/0.63 1/0.91'"
        ":g='0/0.035 0.12/0.105 0.35/0.32 0.65/0.59 1/0.86'"
        ":b='0/0.05 0.12/0.145 0.35/0.345 0.65/0.53 1/0.75'",
        "colorbalance=rs=-0.04:bs=0.045:gs=0.01:rm=0.04:bm=-0.04:rh=0.04:bh=-0.05"])),
    # 4f99 reference (ski trip): muted cool film. Lifted blacks, low saturation,
    # cool shadows, soft rolled-off whites.
    "film": dict(target=0.37, wb=(1.0, 1.0, 1.0), grade=",".join([
        "eq=contrast=0.92:saturation=0.62",
        "huesaturation=saturation=-0.25:colors=g+y:strength=1",
        "curves=r='0/0.07 0.5/0.50 1/0.92':g='0/0.075 0.5/0.49 1/0.915':b='0/0.10 0.5/0.485 1/0.91'",
        "colorbalance=bs=0.05:bm=-0.01:rh=0.02"])),
    # bb71 reference (luxury lifestyle): warm muted. Lifted blacks, amber mids,
    # creamy highlights.
    "lux": dict(target=0.36, wb=(1.08, 1.0, 0.86), grade=",".join([
        "eq=contrast=0.95:saturation=0.74",
        "huesaturation=saturation=-0.25:colors=g+m:strength=1",
        "curves=r='0/0.06 0.5/0.53 1/0.94':g='0/0.06 0.5/0.48 1/0.90':b='0/0.07 0.5/0.42 1/0.82'",
        "colorbalance=rm=0.03:bm=-0.03:rh=0.02"])),
}
SECTIONS = [(0, "night"), (7, "film"), (14, "lux"), (21, "night"), (24, "film"), (28, "lux")]


def look_of(i):
    return LOOKS[[name for first, name in SECTIONS if first <= i][-1]]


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
        return 0.3, (1, 1, 1)
    n = len(b) // 3
    rgb = [sum(b[c::3]) / n / 255 for c in range(3)]
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return lum, rgb


def wb_gains(rgb, tgt):
    """Partial grey-world white balance: pull the LED colour cast most of the way
    to the look's neutral (e.g. R:G:B = 1.04:1:0.93), keeping luminance."""
    m = sum(rgb) / 3 or 1e-3
    g = [max(0.72, min(1.4, (tgt[c] * m / max(rgb[c], 1e-3)) ** WB_STRENGTH)) for c in range(3)]
    k = 0.2126 * g[0] * rgb[0] + 0.7152 * g[1] * rgb[1] + 0.0722 * g[2] * rgb[2]
    k = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / max(k, 1e-3)
    return [x * k for x in g]


def make_assets(work, n_hook, n_end):
    """Light leak, rounded film gate mask, logo layers."""
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np
    # warm light leak: soft amber/red bloom from the upper-right edge
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.sqrt(((xx - W * 1.05) / (W * 0.75)) ** 2 + ((yy - H * 0.22) / (H * 0.45)) ** 2)
    a = np.clip(1 - d, 0, 1) ** 1.6
    leak = np.dstack([np.full_like(a, 255), 140 + 60 * a, 60 + 40 * a, a * 230]).astype(np.uint8)
    Image.fromarray(leak, "RGBA").save(os.path.join(work, "leak.png"))
    # film gate: black frame with rounded corners (reference look)
    gate = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((14, 14, W - 15, H - 15), radius=46, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.2))
    gate.putalpha(Image.eval(m, lambda v: 255 - v))
    gate.save(os.path.join(work, "gate.png"))
    # animated logo (hook overlay) + kinetic-type outro
    import motion
    motion.logo_hook_frames(LOGO, n_hook, os.path.join(work, "hook"))
    motion.ending_frames(LOGO, BEAT * FPS, n_end, os.path.join(work, "end"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--work", default="work_reel")
    ap.add_argument("--storyboard", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)

    ends, n = [], 0.0
    for _, _, u in EDL:
        n += u
        ends.append(round((GRID0 + n * UNIT) * FPS))
    starts = [0] + ends[:-1]

    if a.storyboard:
        from PIL import Image, ImageDraw
        tiles = []
        for i, ((p, t, u), s, e) in enumerate(zip(EDL, starts, ends)):
            if p == "ENDCARD":
                continue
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

    make_assets(a.work, ends[0] - starts[0], ends[-1] - starts[-1])

    # Handles: a transition of d frames into shot k takes d//2 extra tail frames from
    # shot k-1 and d - d//2 extra head frames from shot k, so it is centred on the cut.
    pre = [0] * len(EDL); post = [0] * len(EDL)
    for k, (_, d) in TRANS.items():
        post[k - 1] = d // 2; pre[k] = d - d // 2

    # 1. render each shot (with handles): WB + exposure normalise, reframe 9:16, grade
    parts = []
    for i, ((p, t, u), s, e) in enumerate(zip(EDL, starts, ends)):
        nfr = (e - s) + pre[i] + post[i]
        out = os.path.join(a.work, f"shot{i:02d}.mp4")
        enc = ["-frames:v", str(nfr), "-an", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
               "-pix_fmt", "yuv420p", out]
        if p == "ENDCARD":
            run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i",
                 os.path.join(a.work, "end", "end_%04d.png"),
                 "-vf", f"tpad=start={pre[i]}:start_mode=clone,setsar=1,format=yuv420p", *enc])
            parts.append(out); print(f"shot {i:2d} ENDCARD {nfr / FPS:.2f}s"); continue
        path = src(a.src, p)
        tin = t - pre[i] / FPS
        if tin < 0:
            sys.exit(f"shot {i}: in-point too early for a {pre[i]}-frame head handle")
        w, h = probe(path)
        lum, rgb = shot_stats(path, t, (e - s) / FPS)
        look = look_of(i)
        gr, gg, gb = wb_gains(rgb, look["wb"])
        gamma = max(0.85, min(1.7, math.log(max(lum, 0.02)) / math.log(look["target"])))  # >1 brightens
        crop = "crop=ih*9/16:ih," if w > h else ""
        vf = (f"{crop}hqdn3d=2:2:4:4,scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H},fps={FPS},colorchannelmixer=rr={gr:.3f}:gg={gg:.3f}:bb={gb:.3f},"
              f"eq=gamma={gamma:.3f},{look['grade']},setsar=1")
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{tin:.3f}", "-i", path]
        if i in LEAKS:   # flare in over the cut, decay over ~0.6 s
            c0 = pre[i] / FPS
            cmd += ["-loop", "1", "-framerate", str(FPS), "-i", os.path.join(a.work, "leak.png"),
                    "-filter_complex",
                    f"[0:v]{vf}[v];[1:v]format=rgba,fade=t=in:st={max(0, c0 - 0.12):.3f}:d=0.12:alpha=1,"
                    f"fade=t=out:st={c0 + 0.08:.3f}:d=0.55:alpha=1[l];[v][l]overlay=0:0:shortest=1"]
        else:
            cmd += ["-vf", vf]
        run(cmd + enc)
        parts.append(out)
        print(f"shot {i:2d} {[n for f0, n in SECTIONS if f0 <= i][-1]:5s} {p}@{t:5.2f} {(e - s) / FPS:.2f}s luma {lum:.2f} gamma {gamma:.2f} "
              f"wb {gr:.2f}/{gg:.2f}/{gb:.2f}" + (f"  <- {TRANS[i][0]} {TRANS[i][1]}f" if i in TRANS else ""))

    # 2. chain shots: hard cuts via concat, transitions via xfade centred on the beat
    total = ends[-1] / FPS
    hook_end = ends[0] / FPS
    # keep the cream kinetic-type card clean (no glow/vignette), like the reference
    type_t0 = (starts[-1] - pre[-1]) / FPS
    type_t1 = starts[-1] / FPS + 8 * BEAT
    no_fx = f"not(between(t,{type_t0:.3f},{type_t1:.3f}))"
    inputs, fc = [], []
    for x in parts:
        inputs += ["-i", x]
    for k in range(len(parts)):   # common timebase so concat and xfade can be mixed
        fc.append(f"[{k}:v]settb=1/{FPS * 1000},setpts=N/({FPS}*TB)[s{k}]")
    cur, cur_len = "[s0]", (ends[0] - starts[0] + post[0])   # frames in the chain so far
    for k in range(1, len(parts)):
        lab = f"[c{k}]"
        nk = (ends[k] - starts[k]) + pre[k] + post[k]
        if k in TRANS:
            typ, d = TRANS[k]
            fc.append(f"{cur}[s{k}]xfade=transition={typ}:duration={d / FPS:.3f}:"
                      f"offset={(cur_len - d) / FPS:.3f}{lab}")
            cur_len += nk - d
        else:
            fc.append(f"{cur}[s{k}]concat=n=2:v=1:a=0,settb=1/{FPS * 1000}{lab}")
            cur_len += nk
        cur = lab
    assert cur_len == ends[-1], (cur_len, ends[-1])

    n_in = len(parts)
    li, gi, mi = n_in, n_in + 1, n_in + 2
    inputs += ["-framerate", str(FPS), "-i", os.path.join(a.work, "hook", "hook_%04d.png"),
               "-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", os.path.join(a.work, "gate.png"),
               "-i", src(a.src, MUSIC)]
    fc.append(
        f"{cur}split[a][b];[b]curves=all='0/0 0.72/0 1/1',gblur=sigma=26,"
        "colorchannelmixer=rr=1.0:gg=0.78:bb=0.5[gl];"
        f"[a][gl]blend=all_mode=screen:all_opacity={GLOW}:enable='{no_fx}',"
        f"vignette=angle=PI/6:mode=forward:enable='{no_fx}',noise=c0s=8:c0f=t+u,format=yuv420p[v0];"
        f"[{li}:v]format=rgba[t];[v0][t]overlay=0:0:eof_action=pass[v1];"
        f"[{gi}:v]format=rgba[g];[v1][g]overlay=0:0,format=yuv420p[v];"
        f"[{mi}:a]atrim=start={MUSIC_IN:.3f}:duration={total:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=in:d=0.05,afade=t=out:st={total - FADE_OUT:.3f}:d={FADE_OUT},"
        "loudnorm=I=-14:TP=-1.0:LRA=9[a]"
    )
    fcs = os.path.join(a.work, "graph.txt")
    with open(fcs, "w") as f:
        f.write(";\n".join(fc))
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex_script", fcs,
         "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}", "-r", str(FPS),
         "-c:v", "libx264", "-crf", "19", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", a.out])
    print(f"done -> {a.out} ({total:.2f}s, {len(EDL)} shots, {len(TRANS)} transitions)")


if __name__ == "__main__":
    main()
