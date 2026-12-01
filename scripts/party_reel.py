#!/usr/bin/env python3
"""Beat-synced Femz & Friends party reel.

Look: vibrant warm night grade matched to the 80e9 (private-jet) reference; rounded
film gate on top. Edit: each of the 14 clips used once, cut on a 2-beat grid; every cut
is a different transition (flash + strobe, whip-blur, zoom punch, vertical whip, wind
streak, glitch, light-leak burn, iris, push, dip, zoom-through), with slow push-ins.
Animated logo over the riser and a clean kinetic-type outro (scripts/motion.py).

Usage:
  python3 scripts/party_reel.py SRC_DIR OUT.mp4 [--work DIR] [--storyboard] [--reuse]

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
# Every source clip is used exactly once. "ENDCARD" is the kinetic-type outro.
EDL = [
    ("76c8", 0.30, 0),   # 0  hook over the riser + logo
    ("38d9", 6.00, 2),   # 1  DROP: "come for the vibes" sign
    ("6da4", 1.50, 2),   # 2  wide: crowd under bunting
    ("a1e5", 3.00, 2),   # 3  event sign in the crowd
    ("069d", 1.00, 2),   # 4  dancing with the sign
    ("ab73", 0.50, 2),   # 5  dancer
    ("5384", 9.00, 2),   # 6  neon
    ("c86b", 0.30, 1),   # 7  DJ booth
    ("7997", 0.40, 3),   # 8  red/pink neon, chain
    ("ea5e", 11.0, 2),   # 9  waving
    ("916c", 14.5, 1),   # 10 braids
    ("cbc1", 6.70, 2),   # 11 laughing
    ("1ddb", 32.5, 2),   # 12 two friends in caps
    ("7ec9", 39.5, 2),   # 13 laughing to camera (landscape, centre crop)
    ("ENDCARD", 0, 8),   # 14 kinetic-type outro + logo (16 beats, see motion.py)
]
assert len({p for p, _, _ in EDL}) == len(EDL), "a clip is used twice"

# Transition INTO shot k: (xfade type, frames). Missing = hard cut. Centred on the beat.
# Every cut is a different move.
TRANS = {
    1:  ("fadewhite", 4),    # flash on the drop (+ strobe, see FX)
    2:  ("hblur", 6),        # whip-blur
    3:  ("zoomin", 6),       # zoom punch
    5:  ("smoothup", 6),     # vertical whip
    6:  ("hrwind", 8),       # light-streak wind
    8:  ("fade", 10),        # light-leak burn (+ leak)
    9:  ("circleopen", 8),   # iris open
    10: ("coverleft", 5),    # push
    11: ("fadeblack", 6),    # quick dip (+ flash)
    12: ("fadegrays", 8),    # colour drains through grey into the next shot
    13: ("smoothright", 6),  # whip right (+ leak)
    14: ("fadeblack", 12),   # dip into the outro
}
# In-shot effects at the cut: "strobe" beat flashes, "flash" one exposure pop,
# "glitch" RGB split; LEAKS adds a warm light-leak flare.
FX = {1: "strobe", 4: "flash", 7: "glitch", 11: "flash"}
LEAKS = {8, 13}
PUSH = 0.07          # slow push-in / pull-out per shot (alternating)

WB_STRENGTH = 0.75   # 0 = keep LED cast, 1 = full grey-world neutralisation
GLOW = 0.12          # halation strength

LOOKS = {
    # 80e9 reference (private-jet night): vibrant warm sodium look. Deep neutral blacks,
    # amber-orange shadows and mids, creamy highlights, rich reds/skin; magentas pulled
    # toward red, neon greens/cyans tamed.
    "jet": dict(target=0.25, wb=(1.06, 1.0, 0.86), grade=",".join([
        "eq=contrast=1.05:saturation=1.08",
        "vibrance=intensity=0.22",
        "huesaturation=hue=18:saturation=0.15:colors=m:strength=1",
        "huesaturation=saturation=-0.35:colors=g+c:strength=1",
        "huesaturation=saturation=0.2:colors=r+y:strength=1",
        "curves=r='0/0.03 0.15/0.165 0.5/0.54 0.85/0.88 1/0.97'"
        ":g='0/0.03 0.15/0.145 0.5/0.49 0.85/0.85 1/0.95'"
        ":b='0/0.03 0.15/0.105 0.5/0.40 0.85/0.83 1/0.93'"])),
}
SECTIONS = [(0, "jet")]


def fx_filters(kind, head):
    """Frame-exact in-shot effects starting at frame `head` (the cut)."""
    pops = lambda f0, amps: [f"eq=brightness={b}:enable='eq(n,{f0 + k})'" for k, b in enumerate(amps)]
    if kind == "flash":
        return pops(head, [0.45, 0.28, 0.14, 0.06])
    if kind == "strobe":   # on each beat of the shot's first bar
        out = []
        for m, amp in zip(range(4), [0.5, 0.32, 0.32, 0.4]):
            out += pops(head + round(m * BEAT * FPS), [amp, amp * 0.45])
        return out
    if kind == "glitch":
        return [f"rgbashift=rh=-22:bh=22:gv=6:enable='between(n,{head},{head + 2})'",
                f"rgbashift=rh=10:bh=-10:enable='between(n,{head + 3},{head + 4})'",
                *pops(head, [0.25, 0.12])]
    return []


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
    ap.add_argument("--reuse", action="store_true",
                    help="reuse shots/graphics already rendered in --work (only re-run the final assembly)")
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

    if not (a.reuse and os.path.isdir(os.path.join(a.work, "end"))):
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
        if a.reuse and os.path.exists(out):
            parts.append(out); continue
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
        z0, z1 = (1.0, 1 + PUSH) if i % 2 == 0 else (1 + PUSH, 1.0)   # push in / pull out
        D = nfr / FPS
        push = (f"scale=w='trunc({W}*({z0}+({z1 - z0:.3f})*t/{D:.3f})/2)*2':h=-2:eval=frame:flags=bicubic,"
                f"crop={W}:{H}")
        fx = ",".join(fx_filters(FX[i], pre[i])) if i in FX else ""
        vf = (f"{crop}hqdn3d=2:2:4:4,scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H},fps={FPS},colorchannelmixer=rr={gr:.3f}:gg={gg:.3f}:bb={gb:.3f},"
              f"eq=gamma={gamma:.3f},{look['grade']},{push}" + (f",{fx}" if fx else "") + ",setsar=1")
        # NB: the per-frame push scale must come after colorchannelmixer (ffmpeg 6.1 crashes otherwise)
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
              f"wb {gr:.2f}/{gg:.2f}/{gb:.2f}" + (f"  <- {TRANS[i][0]} {TRANS[i][1]}f" if i in TRANS else "  <- cut")
              + (f" +{FX[i]}" if i in FX else "") + (" +leak" if i in LEAKS else ""))

    # 2. chain shots: hard cuts via concat, transitions via xfade centred on the beat
    total = ends[-1] / FPS
    hook_end = ends[0] / FPS
    outro_t = starts[-1] / FPS          # lighter grain over the type outro (clean gradients)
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
        f"[a][gl]blend=all_mode=screen:all_opacity={GLOW},"
        "vignette=angle=PI/6:mode=forward,"
        f"noise=c0s=8:c0f=t+u:enable='lt(t,{outro_t:.3f})',noise=c0s=3:c0f=t+u:enable='gte(t,{outro_t:.3f})',"
        "format=yuv420p[v0];"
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
         "-c:v", "libx264", "-crf", "18", "-maxrate", "18M", "-bufsize", "36M", "-preset", "slow", "-tune", "film", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", a.out])
    print(f"done -> {a.out} ({total:.2f}s, {len(EDL)} shots, {len(TRANS)} transitions)")


if __name__ == "__main__":
    main()
