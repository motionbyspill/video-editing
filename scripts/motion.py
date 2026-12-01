"""Frame-by-frame motion graphics for the party reel (PIL + numpy).

- logo_hook_frames: transparent overlay; the logo streaks in with motion blur and an
  ease-out, slowly pushes in, gets a light glint, then zooms through the camera.
- ending_frames: kinetic-type outro on cream ("Come for the vibes" blur-typed per
  letter -> whip out -> "stay for the" -> glitch -> red "people" -> motion-blur smash
  to black) then the logo's cinematic entrance and slow push.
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

def draw_line(text, font, color, cy):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tw = d.textlength(text, font=font)
    asc, desc = font.getmetrics()
    d.text(((W - tw) / 2, cy - (asc + desc) / 2), text, font=font, fill=color)
    return img


def typed_line(text, font, color, cy, f, start, spacing, char_frames=5):
    """Letters fade + de-blur in one by one (left to right)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = d.textlength(text, font=font)
    asc, desc = font.getmetrics()
    x0 = (W - tw) / 2
    k = 0
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        t = (f - start - k * spacing) / char_frames
        k += 1
        if t <= 0:
            continue
        p = ease_out_expo(t)
        x = x0 + d.textlength(text[:i], font=font)
        g = Image.new("RGBA", (int(d.textlength(ch, font=font)) + 60, asc + desc + 60), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((30, 30), ch, font=font, fill=color + (255,))
        if p < 0.999:
            g = g.filter(ImageFilter.GaussianBlur(9 * (1 - p)))
            r, gg, b, a = g.split(); g = Image.merge("RGBA", (r, gg, b, a.point(lambda v: v * p)))
        img.alpha_composite(g, (round(x - 30), round(cy - (asc + desc) / 2 - 30 + 10 * (1 - p))))
    return img


def glitch(img, f, strength=1.0):
    """Horizontal slice displacement + red/cyan channel split."""
    rnd = random.Random(1000 + f)
    a = np.asarray(img).copy()
    y = 0
    while y < H:
        h = rnd.randint(6, 40)
        if rnd.random() < 0.55:
            a[y:y + h] = np.roll(a[y:y + h], int(rnd.randint(-60, 60) * strength), axis=1)
        y += h
    out = a.copy()
    s = int(14 * strength)
    out[..., 0] = np.roll(a[..., 0], s, axis=1)
    out[..., 2] = np.roll(a[..., 2], -s, axis=1)
    out[..., 3] = np.maximum(np.roll(a[..., 3], s, axis=1), np.roll(a[..., 3], -s, axis=1))
    return Image.fromarray(out, "RGBA")


def ending_frames(logo_path, beat_frames, n_total, outdir):
    """Beat-locked outro. beat_frames = frames per beat (float)."""
    os.makedirs(outdir, exist_ok=True)
    B = beat_frames
    f_s2, f_s3, f_s4 = round(4 * B), round(6 * B), round(8 * B)
    small = ImageFont.truetype(FONT_BOLD, 92)
    mid = ImageFont.truetype(FONT_BOLD, 104)
    big = ImageFont.truetype(FONT_BLACK, 210)
    cy = H * 0.47
    l1 = draw_line("Come for the vibes", small, INK + (255,), cy)
    l2 = draw_line("stay for the", mid, INK + (255,), cy)
    l3 = draw_line("people", big, RED + (255,), cy)
    base, core, P = logo_layer(logo_path, 860)
    for f in range(n_total):
        if f < f_s4:
            frame = Image.new("RGBA", (W, H), CREAM + (255,))
            if f < f_s2:                                  # 1. blur-typed line, whip out left
                ex = f_s2 - 6
                if f < ex:
                    frame.alpha_composite(typed_line("Come for the vibes", small, INK, cy, f, 2, 1.5))
                else:
                    q = ease_in_expo((f - ex) / 6)
                    L = motion_blur(l1, 40 + 260 * q)
                    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tmp.alpha_composite(L, (round(-700 * q), 0))
                    r, g, b, a = tmp.split(); tmp = Image.merge("RGBA", (r, g, b, a.point(lambda v: v * (1 - 0.7 * q))))
                    frame.alpha_composite(tmp)
            elif f < f_s3:                                # 2. "stay for the" scales in from blur
                t = f - f_s2
                p = ease_out_expo(t / 6)
                layer = l2
                if f >= f_s3 - 3:                         # glitch into "people"
                    mix = l2 if f < f_s3 - 1 else l3
                    layer = glitch(mix, f, 1.0)
                    frame.alpha_composite(layer)
                else:
                    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    place(tmp, layer, W / 2, H / 2, 1.25 - 0.25 * p, (1 - p) * 120, (1 - p) * 6, min(1, t / 3))
                    frame.alpha_composite(tmp)
            else:                                         # 3. red "people" settles, then smash right
                t = f - f_s3
                sm = f_s4 - 5
                tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                if f < sm:
                    p = ease_out_expo(t / 5)
                    place(tmp, l3, W / 2, H / 2, 1.08 - 0.08 * p + 0.02 * t / (sm - f_s3), 0, 0, 1)
                    if t < 2:
                        tmp = glitch(tmp, f, 0.6)
                    frame.alpha_composite(tmp)
                else:
                    q = ease_in_expo((f - sm) / 5)
                    place(tmp, l3, W / 2 + 900 * q, H / 2, 1.0 + 0.1 * q, 60 + 500 * q, 0, 1 - 0.5 * q)
                    if f >= f_s4 - 2:                     # bg already cut to black under the streak
                        frame = Image.new("RGBA", (W, H), DARK + (255,))
                    frame.alpha_composite(tmp)
        else:                                             # 4. black + logo cinematic entrance
            frame = Image.new("RGBA", (W, H), DARK + (255,))
            t = f - f_s4   # continues the smash: streaks in from the left
            logo_motion(frame, base, core, P, t, n_total - f_s4, H * 0.47, direction=1, enter=15, glint_at=24)
        frame.convert("RGB").save(os.path.join(outdir, f"end_{f:04d}.png"), compress_level=1)
