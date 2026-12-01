"""Frame-by-frame motion graphics for the party reel (PIL + numpy).

- logo_hook_frames: transparent overlay; the logo streaks in with motion blur and an
  ease-out, slowly pushes in, gets a light glint, then zooms through the camera.
- ending_frames: clean kinetic-type outro on a dark, slowly drifting amber backdrop:
  words rise in out of a blur one at a time, glowing pill outlines draw themselves
  around the key words, the block blurs away upward and the logo resolves in.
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

def backdrop(n_total):
    """Dark warm backdrop with a soft amber light swoosh; returns frame(f) -> RGBA."""
    BW, BH = W + 240, H + 160
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    base = np.zeros((BH, BW, 3), np.float32) + np.array(DARK, np.float32)
    # broad arc of light low in frame (like the reference's light swoosh)
    arc = np.abs((yy - BH * 0.86) - 0.00022 * (xx - BW * 0.35) ** 2) / (BH * 0.035)
    sw = np.exp(-arc ** 2) * np.clip(1 - np.abs(xx - BW * 0.45) / (BW * 0.9), 0, 1)
    glow = np.exp(-(((xx - BW * 0.5) / (BW * 0.55)) ** 2 + ((yy - BH * 0.82) / (BH * 0.22)) ** 2))
    top = np.exp(-(((xx - BW * 0.75) / (BW * 0.5)) ** 2 + ((yy - BH * 0.05) / (BH * 0.25)) ** 2))
    col = base + sw[..., None] * np.array([150, 92, 30]) + glow[..., None] * np.array([46, 26, 10]) \
        + top[..., None] * np.array([28, 18, 10])
    big = Image.fromarray(col.clip(0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(6))

    def frame(f):
        t = f / max(1, n_total - 1)
        x = round(40 + 160 * t); y = round(20 + 60 * t)          # slow drift
        return big.crop((x, y, x + W, y + H)).convert("RGBA")
    return frame


def layout(words, font, cy, key_gap=34):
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


def word_img(word, font, color):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    asc, desc = font.getmetrics()
    g = Image.new("RGBA", (int(d.textlength(word, font=font)) + 80, asc + desc + 80), (0, 0, 0, 0))
    ImageDraw.Draw(g).text((40, 40), word, font=font, fill=color + (255,))
    return g


def fade_alpha(img, a):
    if a >= 0.999:
        return img
    r, g, b, al = img.split()
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: v * a)))


def rise_in(canvas, img, x, y, t, dy=26, blur=11):
    """Word rises into place out of a blur. t: 0..1 progress (eased here)."""
    if t <= 0:
        return
    p = ease_out_expo(t)
    g = img.filter(ImageFilter.GaussianBlur(blur * (1 - p))) if p < 0.995 else img
    canvas.alpha_composite(fade_alpha(g, min(1, p * 1.15)), (round(x - 40), round(y - 40 + dy * (1 - p))))


def pill_points(box, r, n=360):
    """Points around a rounded rectangle, clockwise from top centre."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    segs = [((cx, y0), (x1 - r, y0))]
    pts = []
    def arc(cxa, cya, a0, a1, k=40):
        return [(cxa + r * math.cos(math.radians(a0 + (a1 - a0) * i / k)),
                 cya + r * math.sin(math.radians(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]
    pts += [(cx + (x1 - r - cx) * i / 30, y0) for i in range(31)]
    pts += arc(x1 - r, y0 + r, -90, 90)
    pts += [(x1 - r - (x1 - r - (x0 + r)) * i / 60, y1) for i in range(61)]
    pts += arc(x0 + r, y0 + r, 90, 270)
    pts += [(x0 + r + (cx - (x0 + r)) * i / 30, y0) for i in range(31)]
    return pts


def draw_pill(canvas, box, progress, color, width=4):
    """Glowing outline that draws itself around a word."""
    if progress <= 0:
        return
    pts = pill_points(box, (box[3] - box[1]) / 2)
    k = max(2, int(len(pts) * min(1, progress)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).line(pts[:k], fill=color + (255,), width=width, joint="curve")
    glow = lay.filter(ImageFilter.GaussianBlur(9))
    canvas.alpha_composite(glow); canvas.alpha_composite(glow); canvas.alpha_composite(lay)


def ending_frames(logo_path, beat_frames, n_total, outdir):
    """Beat-locked outro (16 beats). beat_frames = frames per beat (float)."""
    os.makedirs(outdir, exist_ok=True)
    B = beat_frames
    bg = backdrop(n_total)
    font = ImageFont.truetype(FONT_SEMI, 86)
    asc, desc = font.getmetrics()
    y1, y2 = H * 0.445, H * 0.445 + 118
    L1 = layout(["Come", "for", "the", "vibes."], font, y1)
    L2 = layout(["Stay", "for", "the", "people."], font, y2)
    WHITE = (246, 243, 236)
    imgs1 = [word_img(w, font, WHITE) for w, _, _ in L1]
    imgs2 = [word_img(w, font, YELLOW if w == "people." else WHITE) for w, _, _ in L2]
    s1 = [3, 6, 9, 13]                                     # word start frames, line 1
    s2 = [round(4 * B) + k for k in (0, 3, 6, 10)]         # line 2 on beat 4
    pill1 = (s1[-1] + 7, 10)                               # (start, frames)
    pill2 = (s2[-1] + 7, 10)
    exit0, exit_n = round(8 * B) - 8, 8                    # text has blurred away by beat 8
    logo0 = round(8 * B)                                   # logo resolves in on beat 8
    base, core, P = logo_layer(logo_path, 860)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))

    def pill_box(word, x, ytop):
        w = d.textlength(word, font=font)
        return (x - 24, ytop + asc * 0.18 - 14, x + w + 22, ytop + asc + desc * 0.55 + 14)

    for f in range(n_total):
        frame = bg(f)
        if f < exit0 + exit_n:
            txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for (w, x, y), im, st in zip(L1, imgs1, s1):
                rise_in(txt, im, x, y, (f - st) / 7)
            for (w, x, y), im, st in zip(L2, imgs2, s2):
                rise_in(txt, im, x, y, (f - st) / 7)
            draw_pill(txt, pill_box(*L1[-1]), ease_out_expo((f - pill1[0]) / pill1[1]), WHITE, 4)
            draw_pill(txt, pill_box(*L2[-1]), ease_out_expo((f - pill2[0]) / pill2[1]), YELLOW, 4)
            if f >= exit0:                                 # blur away upward
                q = ease_in_expo((f - exit0) / exit_n)
                txt = txt.filter(ImageFilter.GaussianBlur(16 * q))
                txt = fade_alpha(txt, 1 - q)
                tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tmp.alpha_composite(txt, (0, round(-70 * q)))
                txt = tmp
            frame.alpha_composite(txt)
        if f >= logo0:                                     # logo resolves in out of a blur
            t = f - logo0
            p = ease_out_expo(t / 16)
            layer = glint(base, core, P, (t - 22) / 16) if 22 <= t <= 38 else base
            scale = 1.12 - 0.12 * p + 0.035 * t / max(1, n_total - logo0)
            place(frame, layer, W / 2, H * 0.47 + 34 * (1 - p), scale, 0, 16 * (1 - p), min(1, p * 1.2))
        frame.convert("RGB").save(os.path.join(outdir, f"end_{f:04d}.png"), compress_level=1)
