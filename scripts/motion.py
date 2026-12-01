"""Frame-by-frame motion graphics for the party reel (PIL + numpy).

- logo_hook_frames: transparent overlay; the logo streaks in with motion blur and an
  ease-out, slowly pushes in, gets a light glint, then zooms through the camera.
- ending_frames: clean kinetic-type outro modelled on the motion-design reference:
  silky amber backdrop with light streaks and a fine-line wave ribbon; words slide in
  out of a motion smear; luminous comet-stroke pills draw around the key words;
  whip-blur exit; logo lockup with the tagline building underneath it.
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
CREAM = (238, 235, 228)
INK = (17, 17, 19)
RED = (214, 46, 52)           # matches the "People" red on the event sign
DARK = (9, 10, 12)
FONT_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FONT_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_SEMI = "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf"
YELLOW = (236, 196, 24)        # logo yellow


def ease_out_expo(t):
    t = min(max(t, 0.0), 1.0)
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def ease_in_expo(t):
    t = min(max(t, 0.0), 1.0)
    return 0.0 if t <= 0 else 2 ** (10 * t - 10)


def motion_blur(img, length, vertical=False):
    """Directional box blur on an RGBA image (premultiplied average of shifted copies)."""
    length = int(abs(length))
    if length < 2:
        return img
    a = np.asarray(img).astype(np.float32)
    rgb, al = a[..., :3] * a[..., 3:4] / 255, a[..., 3:4]
    pad = length
    axis = 0 if vertical else 1
    pw = [(pad, pad), (0, 0), (0, 0)] if vertical else [(0, 0), (pad, pad), (0, 0)]
    rgb = np.pad(rgb, pw); al = np.pad(al, pw)
    n = min(24, length)
    acc_c = np.zeros_like(rgb); acc_a = np.zeros_like(al)
    for i in range(n):
        s = int(round(-length / 2 + length * i / max(n - 1, 1)))
        acc_c += np.roll(rgb, s, axis=axis); acc_a += np.roll(al, s, axis=axis)
    acc_c /= n; acc_a /= n
    out_rgb = np.where(acc_a > 0, acc_c * 255 / np.maximum(acc_a, 1e-3), 0)
    out = np.concatenate([out_rgb, acc_a], -1).clip(0, 255).astype(np.uint8)
    out = Image.fromarray(out, "RGBA")
    if vertical:
        return out.crop((0, pad, out.width, pad + img.height))
    return out.crop((pad, 0, pad + img.width, out.height))


def logo_layer(logo_path, width):
    """Logo with soft warm halo and drop shadow, on a padded transparent canvas."""
    logo = Image.open(logo_path).convert("RGBA")
    lh = round(logo.height * width / logo.width)
    lg = logo.resize((width, lh), Image.LANCZOS)
    P = 90
    c = Image.new("RGBA", (width + 2 * P, lh + 2 * P), (0, 0, 0, 0))
    halo = Image.new("RGBA", c.size, (0, 0, 0, 0)); halo.paste(lg, (P, P), lg)
    r, g, b, a = halo.split()
    halo = Image.merge("RGBA", (r, g, b, a.point(lambda v: v * 0.5))).filter(ImageFilter.GaussianBlur(26))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    sh.paste(Image.new("RGBA", lg.size, (0, 0, 0, 170)), (P, P + 8), lg)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    c = Image.alpha_composite(sh, halo); c.alpha_composite(lg, (P, P))
    return c, lg, P


def glint(layer, core, P, pos):
    """A soft diagonal light sweep across the logo letters; pos 0..1 travels left->right."""
    w, h = layer.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = -0.3 * w + pos * 1.6 * w
    band = np.exp(-(((xx - cx) + 0.45 * (yy - h / 2)) / (w * 0.05)) ** 2)
    mask = np.zeros((h, w), np.float32)
    mask[P:P + core.height, P:P + core.width] = np.asarray(core)[..., 3] / 255.0
    a = np.asarray(layer).astype(np.float32)
    add = (band * mask * 150)[..., None]
    a[..., :3] = np.minimum(255, a[..., :3] + add * np.array([1.0, 0.95, 0.85]))
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def place(canvas, layer, cx, cy, scale, blur_len=0.0, gblur=0.0, alpha=1.0, vertical=False):
    if alpha <= 0.002:
        return
    w, h = layer.size
    L = layer.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.BILINEAR)
    if gblur > 0.3:
        L = L.filter(ImageFilter.GaussianBlur(gblur))
    if blur_len >= 2:
        L = motion_blur(L, blur_len, vertical)
    if alpha < 1:
        r, g, b, a = L.split(); L = Image.merge("RGBA", (r, g, b, a.point(lambda v: v * alpha)))
    canvas.alpha_composite(L, (round(cx - L.width / 2), round(cy - L.height / 2)))


def logo_motion(canvas, base, core, P, f, n_total, cy, direction=1, enter=14, exit_frames=0, glint_at=None):
    """Cinematic entrance: streak in from the side with motion blur + scale settle,
    slow push-in, optional glint, optional zoom-through exit."""
    p = ease_out_expo(f / enter)
    x = W / 2 - direction * (1 - p) * 520
    scale = 1.22 - 0.22 * p + 0.035 * max(0, f - enter) / max(1, n_total - enter)
    blur = (1 - p) * 220
    gb = (1 - p) * 5
    alpha = min(1.0, f / 4)
    layer = base
    if glint_at is not None and glint_at <= f <= glint_at + 14:
        layer = glint(base, core, P, (f - glint_at) / 14)
    if exit_frames and f >= n_total - exit_frames:
        q = ease_in_expo((f - (n_total - exit_frames)) / exit_frames)
        scale *= 1 + 0.9 * q
        gb += 14 * q
        alpha *= 1 - q
    place(canvas, layer, x, cy, scale, blur, gb, alpha)


def logo_hook_frames(logo_path, n, outdir):
    os.makedirs(outdir, exist_ok=True)
    base, core, P = logo_layer(logo_path, 800)
    for f in range(n):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if f >= 2:   # streaks in from the right
            logo_motion(c, base, core, P, f - 2, n - 2, H * 0.42, direction=-1, enter=14,
                        exit_frames=7, glint_at=20)
        c.save(os.path.join(outdir, f"hook_{f:04d}.png"), compress_level=1)


# ---------- kinetic type outro ----------

def ease_in_out(t):
    t = min(max(t, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def backdrop(n_total):
    """Silky dark-amber backdrop: gradient, diagonal sheen streaks and a glowing
    fine-line wave ribbon low in frame. Returns frame(f) -> RGBA with slow parallax."""
    rng = np.random.default_rng(7)
    BW, BH = W + 320, H
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    g = (yy / BH)[..., None]
    col = np.array([9, 8, 8], np.float32) * (1 - g) + np.array([20, 13, 8], np.float32) * g
    col += np.exp(-(((xx - BW * 0.5) / (BW * 0.6)) ** 2 + ((yy - BH * 0.40) / (BH * 0.28)) ** 2))[..., None] \
        * np.array([26, 16, 8])
    for c0, wdt, amp in [(0.10, 0.06, 20), (0.22, 0.010, 30), (0.30, 0.03, 14), (0.58, 0.018, 16), (0.66, 0.006, 26)]:
        d = (yy - BH * c0 + (xx - BW / 2) * 0.20) / (BH * wdt)
        band = np.exp(-d ** 2) * np.clip(1 - np.abs(xx - BW * 0.6) / (BW * 0.75), 0, 1)
        col += band[..., None] * np.array([1.0, 0.74, 0.46]) * amp
    col += rng.uniform(-0.6, 0.6, col.shape)                       # dither against banding
    base = Image.fromarray(col.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # fine-line wave ribbon (drawn at 2x, downscaled for antialiasing)
    RW, RH, SS = BW + 320, 760, 2
    rib = Image.new("RGBA", (RW * SS, RH * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rib)
    xs = np.linspace(0, RW, 400)
    for k in range(42):
        f = k / 41
        y = (300 + 150 * f + 90 * np.sin(2 * np.pi * xs / 1500 + 0.9 + 0.6 * f)
             + 40 * np.sin(2 * np.pi * xs / 640 + 2.0 * f))
        a = (0.15 + 0.85 * math.sin(math.pi * f)) * 120
        pts = [(x * SS, yv * SS) for x, yv in zip(xs, y)]
        dr.line(pts, fill=(255, 176, 88, int(a)), width=SS)
    rib = rib.resize((RW, RH), Image.LANCZOS)
    hmask = np.clip(1 - np.abs(np.linspace(-1, 1, RW)) ** 2.2, 0, 1)
    ra = np.asarray(rib).astype(np.float32); ra[..., 3] *= hmask[None, :]
    rib = Image.fromarray(ra.astype(np.uint8), "RGBA")
    rglow = rib.filter(ImageFilter.GaussianBlur(18))

    def frame(f):
        t = f / max(1, n_total - 1)
        x = round(60 + 200 * t)
        fr = base.crop((x, 0, x + W, H))
        rx = round(80 + 320 * t)                                   # ribbon drifts faster
        r = rib.crop((rx, 0, rx + W, RH)); rg = rglow.crop((rx, 0, rx + W, RH))
        fr.alpha_composite(rg, (0, H - RH + 60)); fr.alpha_composite(rg, (0, H - RH + 60))
        fr.alpha_composite(r, (0, H - RH + 60))
        return fr
    return frame


def layout(words, font, cy, key_gap=40):
    """Centred line -> [(word, x, y_top)]. The last (key) word gets extra space before
    it so its pill outline has room, as in the reference."""
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    sp = d.textlength(" ", font=font)
    widths = [d.textlength(w, font=font) for w in words]
    total = sum(widths) + sp * (len(words) - 1) + key_gap
    x = (W - total) / 2
    asc, desc = font.getmetrics()
    out = []
    for i, (w, ww) in enumerate(zip(words, widths)):
        if i == len(words) - 1:
            x += key_gap
        out.append((w, x, cy - (asc + desc) / 2))
        x += ww + sp
    return out


PADW = 60


def word_img(word, font, color):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    asc, desc = font.getmetrics()
    g = Image.new("RGBA", (int(d.textlength(word, font=font)) + 2 * PADW, asc + desc + 2 * PADW), (0, 0, 0, 0))
    ImageDraw.Draw(g).text((PADW, PADW), word, font=font, fill=color + (255,))
    return g


def fade_alpha(img, a):
    if a >= 0.999:
        return img
    r, g, b, al = img.split()
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: v * a)))


def reveal(canvas, img, x, y, t, slide=40, smear=80, soft=5):
    """Word slides in from the right out of a horizontal motion smear (reference)."""
    if t <= 0:
        return
    p = ease_out_expo(t)
    g = img
    if p < 0.995:
        g = motion_blur(img, smear * (1 - p))
        if soft * (1 - p) > 0.3:
            g = g.filter(ImageFilter.GaussianBlur(soft * (1 - p)))
        g = fade_alpha(g, min(1, p * 1.1))
    canvas.alpha_composite(g, (round(x - PADW + slide * (1 - p)), round(y - PADW)))


def pill_points(box, r, step=1.5):
    """Dense points around a rounded rectangle, clockwise starting at the bottom-left
    straight edge so the comet sweeps under and around the word."""
    x0, y0, x1, y1 = box
    out = []
    def seg(a, b):
        n = max(2, int(math.dist(a, b) / step))
        out.extend((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n))
    def arc(cx, cy, a0, a1):
        n = max(4, int(abs(a1 - a0) * math.pi / 180 * r / step))
        out.extend((cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                    cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n))
    seg((x0 + r, y1), (x1 - r, y1))          # bottom, left -> right
    arc(x1 - r, y0 + r, 90, -90)             # right end, bottom -> top
    seg((x1 - r, y0), (x0 + r, y0))          # top, right -> left
    arc(x0 + r, y0 + r, 270, 90)             # left end, top -> bottom
    return out


def comet_pill(canvas, box, t, color, settle_t=0.0, width=3.8):
    """Luminous outline that sweeps around a word like a comet (bright head, fading
    tail), then settles into a glowing outline brightest on the right/bottom with a
    faint tinted fill. Rendered at 4x and downscaled for clean edges."""
    if t <= 0:
        return
    SS, pad = 4, 44
    x0, y0, x1, y1 = box
    lw, lh = int(x1 - x0 + 2 * pad), int(y1 - y0 + 2 * pad)
    lay = Image.new("RGBA", (lw * SS, lh * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bx = (pad * SS, pad * SS, (x1 - x0 + pad) * SS, (y1 - y0 + pad) * SS)
    r = (bx[3] - bx[1]) / 2
    s = ease_in_out(settle_t)
    fill = None
    if s > 0:   # faint inner fill, kept out of the glow passes
        fill = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        ImageDraw.Draw(fill).rounded_rectangle(bx, radius=r, fill=color + (int(14 * s),))
        fill = fill.resize((lw, lh), Image.LANCZOS)
    pts = pill_points(bx, r, step=1.5 * SS)
    N = len(pts)
    head = ease_out_expo(min(t, 1.0)) * N
    tail = 0.45 * N
    cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
    core = tuple(int(c + (255 - c) * 0.65) for c in color)
    for i in range(min(int(head), N - 1)):
        px, py = pts[i]
        ang = math.atan2(py - cy, (px - cx) * 0.35)                     # aspect-corrected
        prof = 0.18 + 0.82 * max(0.0, math.cos(ang - 0.45)) ** 1.6      # bright right/bottom
        comet = max(0.0, 1 - (head - i) / tail) if t < 1.0 + 1e-6 else 0.0
        a = max(comet, prof * (0.55 + 0.45 * s), 0.12)
        q = (pts[i], pts[i + 1])
        d.line(q, fill=color + (int(255 * a),), width=int(width * SS))
        d.line(q, fill=core + (int(235 * a * a),), width=int(width * SS * 0.42))
    lay = lay.resize((lw, lh), Image.LANCZOS)
    g1 = lay.filter(ImageFilter.GaussianBlur(7)); g2 = lay.filter(ImageFilter.GaussianBlur(20))
    pos = (round(x0 - pad), round(y0 - pad))
    if fill is not None:
        canvas.alpha_composite(fill, pos)
    for g in (g2, g2, g1, g1):          # strong bloom, like the reference's light stroke
        canvas.alpha_composite(g, pos)
    canvas.alpha_composite(lay, pos)


def ending_frames(logo_path, beat_frames, n_total, outdir):
    """Beat-locked outro (16 beats). beat_frames = frames per beat (float).

    b0-b6   "Come for the (vibes.)"  words slide in, comet pill draws on vibes.
    b5.5    whip-blur exit upward
    b6      logo resolves out of a blur, glint
    b8      logo glides up; "Stay for the (people.)" builds underneath, yellow pill
    """
    os.makedirs(outdir, exist_ok=True)
    B = beat_frames
    fb = lambda beats: round(beats * B)
    bg = backdrop(n_total)
    WHITE = (247, 245, 240)
    CREAM = (255, 232, 196)
    f1 = ImageFont.truetype(FONT_SEMI, 98)
    f2 = ImageFont.truetype(FONT_SEMI, 84)
    yA = H * 0.47
    LA = layout(["Come", "for", "the", "vibes."], f1, yA)
    IA = [word_img(w, f1, WHITE) for w, _, _ in LA]
    sA = [fb(0.3), fb(0.6), fb(0.9), fb(1.4)]
    pillA = fb(1.9)
    exA0, exA1 = fb(5.5), fb(6.0)

    base, core, P = logo_layer(logo_path, 800)
    logo_in = fb(6.0)
    glide0, glide1 = fb(8.0), fb(8.0) + 16
    logo_y0, logo_y1 = H * 0.47, H * 0.415
    logo_h = core.height
    yB = logo_y1 + logo_h / 2 + 120
    LB = layout(["Stay", "for", "the", "people."], f2, yB)
    IB = [word_img(w, f2, YELLOW if w == "people." else WHITE) for w, _, _ in LB]
    sB = [fb(8.3), fb(8.6), fb(8.9), fb(9.4)]
    pillB = fb(9.9)

    dd = ImageDraw.Draw(Image.new("L", (1, 1)))

    def pill_box(word, x, ytop, font, padx=26):
        asc, desc = font.getmetrics()
        w = dd.textlength(word, font=font)
        return (x - padx, ytop + asc * 0.16 - 16, x + w + padx - 4, ytop + asc + desc * 0.5 + 14)

    for f in range(n_total):
        frame = bg(f)
        # card A
        if f < exA1:
            txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for (w, x, y), im, st in zip(LA, IA, sA):
                reveal(txt, im, x, y, (f - st) / 9)
            comet_pill(txt, pill_box(*LA[-1], f1), (f - pillA) / 16, CREAM, (f - pillA - 16) / 10)
            if f >= exA0:                                   # whip-blur exit upward
                q = ease_in_expo((f - exA0) / (exA1 - exA0))
                txt = motion_blur(txt, 20 + 260 * q, vertical=True)
                txt = fade_alpha(txt, 1 - q)
                tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tmp.alpha_composite(txt, (0, round(-220 * q)))
                txt = tmp
            frame.alpha_composite(txt)
        # logo lockup
        if f >= logo_in:
            t = f - logo_in
            p = ease_out_expo(t / 18)
            gy = ease_in_out((f - glide0) / (glide1 - glide0))
            cy = logo_y0 + (logo_y1 - logo_y0) * gy
            layer = glint(base, core, P, (t - 20) / 16) if 20 <= t <= 36 else base
            scale = 0.88 + 0.12 * p + 0.025 * t / max(1, n_total - logo_in)
            place(frame, layer, W / 2, cy, scale, 0, 18 * (1 - p), min(1, p * 1.25))
            txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for (w, x, y), im, st in zip(LB, IB, sB):
                reveal(txt, im, x, y, (f - st) / 9)
            comet_pill(txt, pill_box(*LB[-1], f2), (f - pillB) / 16, YELLOW, (f - pillB - 16) / 10)
            frame.alpha_composite(txt)
        frame.convert("RGB").save(os.path.join(outdir, f"end_{f:04d}.png"), compress_level=1)
