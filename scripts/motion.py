"""Frame-by-frame motion graphics for the party reel (PIL + numpy).

- logo_hook_frames: transparent overlay; the logo streaks in with motion blur and an
  ease-out, slowly pushes in, gets a light glint, then zooms through the camera.
- ending_frames: kinetic-type outro in the event sign's own typography (wide-tracked
  Montserrat ExtraBold caps + Kaushan Script, like "Femz" and the sign's "Vibes" /
  "People") on a silky amber backdrop: caps track in, script words write on with a
  bloom, a glowing brush underline draws itself, a glint sweeps across; zoom-through
  exit into the logo lockup with the tagline building underneath.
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
_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts")
FONT_CAPS = os.path.join(_FONTS, "Montserrat-ExtraBold.woff")      # SIL OFL 1.1
FONT_SCRIPT = os.path.join(_FONTS, "KaushanScript-Regular.woff")   # SIL OFL 1.1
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


def fade_alpha(img, a):
    if a >= 0.999:
        return img
    r, g, b, al = img.split()
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: v * max(0.0, a))))


class Caps:
    """Wide-tracked caps line with a cinematic tracking-in: letters start spread out and
    blurred, pull together to their final spacing and fade in from the centre outward."""

    def __init__(self, text, font, color, track, cy):
        self.font, self.cy = font, cy
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        asc, desc = font.getmetrics()
        self.h = asc + desc
        self.chars = []
        for ch in text:
            adv = d.textlength(ch, font=font)
            g = None
            if ch != " ":
                g = Image.new("RGBA", (int(adv) + 40, self.h + 40), (0, 0, 0, 0))
                ImageDraw.Draw(g).text((20, 20), ch, font=font, fill=color + (255,))
            self.chars.append((ch, adv, g))
        self.track = track

    def positions(self, track):
        total = sum(a for _, a, _ in self.chars) + track * (len(self.chars) - 1)
        x, out = (W - total) / 2, []
        for ch, adv, g in self.chars:
            out.append(x); x += adv + track
        return out

    def draw(self, canvas, t, spread=3.2, dur=16):
        """t: frames since start."""
        if t <= 0:
            return
        p = ease_out_expo(t / dur)
        xs = self.positions(self.track * (1 + spread * (1 - p)))
        n = len(self.chars); mid = (n - 1) / 2
        for i, ((ch, adv, g), x) in enumerate(zip(self.chars, xs)):
            if g is None:
                continue
            q = ease_out_expo((t - abs(i - mid) * 0.7) / 10)
            if q <= 0:
                continue
            gi = g.filter(ImageFilter.GaussianBlur(7 * (1 - q))) if q < 0.99 else g
            canvas.alpha_composite(fade_alpha(gi, q), (round(x - 20), round(self.cy - self.h / 2 - 20)))


class Script:
    """Script word that writes on left->right behind a soft-edged mask, blooms as the
    stroke completes, gets a glowing brush underline drawn under it and a glint."""

    def __init__(self, word, font, color, cy, pad=80):
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        l, t, r, b = d.textbbox((0, 0), word, font=font)
        self.w, self.h, self.pad = r - l, b - t, pad
        img = Image.new("RGBA", (self.w + 2 * pad, self.h + 2 * pad), (0, 0, 0, 0))
        ImageDraw.Draw(img).text((pad - l, pad - t), word, font=font, fill=color + (255,))
        self.img, self.color = img, color
        self.glow = img.filter(ImageFilter.GaussianBlur(16))
        self.alpha = np.asarray(img)[..., 3].astype(np.float32) / 255
        self.x0 = (W - self.w) / 2 - pad
        self.y0 = cy - self.h / 2 - pad
        self.cy = cy
        asc, _ = font.getmetrics()
        self.baseline = self.y0 + pad - t + asc          # underline hangs off the baseline
        self.size = font.size

    def draw(self, canvas, t, dur=15, under_at=12, under_dur=12, glint_at=26):
        if t <= 0:
            return
        iw, ih = self.img.size
        # write-on mask (slightly slanted edge, like the script's lean)
        p = ease_in_out(t / dur)
        feather = 70.0
        head = -feather + p * (iw + 2 * feather)
        xx = np.arange(iw, dtype=np.float32)[None, :] + (np.arange(ih, dtype=np.float32)[:, None] - ih / 2) * 0.25
        m = np.clip((head - xx) / feather, 0, 1)
        a = np.asarray(self.img).astype(np.float32)
        a[..., 3] *= m
        # glint: bright diagonal band sweeping across the letters
        if glint_at <= t <= glint_at + 14:
            g = (t - glint_at) / 14
            cx = -0.2 * iw + g * 1.4 * iw
            band = np.exp(-((xx - cx) / (iw * 0.06)) ** 2)
            a[..., :3] = np.minimum(255, a[..., :3] + (band * self.alpha * 170)[..., None])
        word = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
        # bloom flares as the write completes, then settles
        bloom = 0.45 + 0.9 * math.exp(-((t - dur) / 6) ** 2)
        ga = np.asarray(self.glow).astype(np.float32); ga[..., 3] *= m * min(1, bloom)
        glow = Image.fromarray(ga.clip(0, 255).astype(np.uint8), "RGBA")
        pos = (round(self.x0), round(self.y0))
        canvas.alpha_composite(glow, pos)
        if bloom > 1:
            canvas.alpha_composite(fade_alpha(glow, bloom - 1), pos)
        canvas.alpha_composite(word, pos)
        if t >= under_at:
            self.underline(canvas, (t - under_at) / under_dur)

    def underline(self, canvas, prog):
        """Tapered brush swoosh under the word, drawn on like a comet, with bloom."""
        if prog <= 0:
            return
        SS = 4
        Wd = self.w * 0.92
        lw, lh = int(Wd + 120), 120
        lay = Image.new("RGBA", (lw * SS, lh * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        n = 220
        head = ease_out_expo(min(prog, 1.0)) * n
        core = tuple(int(c + (255 - c) * 0.6) for c in self.color)
        prev = None
        for i in range(int(head)):
            u = i / (n - 1)
            x = 60 + u * Wd
            y = 52 + 26 * math.sin(math.pi * u) - 30 * u ** 3          # dips then flicks up
            wdt = (2.0 + 9.0 * math.sin(math.pi * min(1, u * 1.15)) ** 0.8) * SS
            comet = max(0.0, 1 - (head - i) / (0.5 * n)) if prog < 1 else 0.0
            a = max(0.75, comet)
            if prev is not None:
                d.line([prev, (x * SS, y * SS)], fill=self.color + (int(255 * a),), width=int(wdt))
                d.line([prev, (x * SS, y * SS)], fill=core + (int(200 * a),), width=max(1, int(wdt * 0.35)))
            prev = (x * SS, y * SS)
        lay = lay.resize((lw, lh), Image.LANCZOS)
        pos = (round(W / 2 - Wd / 2 - 60), round(self.baseline - 30 + 0.06 * self.size))
        g1 = lay.filter(ImageFilter.GaussianBlur(6)); g2 = lay.filter(ImageFilter.GaussianBlur(18))
        for g in (g2, g1):
            canvas.alpha_composite(g, pos)
        canvas.alpha_composite(lay, pos)


def zoom_through(layer, q, cx=W / 2, cy=H / 2):
    """Push the layer toward camera with blur and fade (q: 0..1)."""
    if q <= 0:
        return layer
    sc = 1 + 0.35 * q
    L = layer.resize((round(W * sc), round(H * sc)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(14 * q))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(fade_alpha(L, 1 - q), (round(cx - cx * sc), round(cy - cy * sc)))
    return out


def ending_frames(logo_path, beat_frames, n_total, outdir):
    """Beat-locked outro (16 beats). beat_frames = frames per beat (float).

    b0.2  COME FOR THE tracks in      b1.2  "Vibes" writes on, underline, glint
    b5.4  zoom-through exit            b6    logo resolves out of a blur, glint
    b8    logo glides up; STAY FOR THE tracks in; b9 "People" writes on, underline
    """
    os.makedirs(outdir, exist_ok=True)
    B = beat_frames
    fb = lambda beats: round(beats * B)
    bg = backdrop(n_total)
    CREAM = (246, 240, 228)
    caps_f = ImageFont.truetype(FONT_CAPS, 58)
    scr_A = ImageFont.truetype(FONT_SCRIPT, 250)
    scr_B = ImageFont.truetype(FONT_SCRIPT, 215)

    capsA = Caps("COME FOR THE", caps_f, CREAM, 16, H * 0.405)
    vibes = Script("Vibes", scr_A, YELLOW, H * 0.405 + 175)
    tA_caps, tA_scr = fb(0.2), fb(1.2)
    exA0, exA1 = fb(5.4), fb(6.0)

    base, core, P = logo_layer(logo_path, 760)
    logo_in = fb(6.0)
    glide0, glide1 = fb(8.0), fb(8.0) + 16
    logo_y0, logo_y1 = H * 0.46, H * 0.355
    capsB = Caps("STAY FOR THE", caps_f, CREAM, 16, logo_y1 + core.height / 2 + 120)
    people = Script("People", scr_B, YELLOW, logo_y1 + core.height / 2 + 290)
    tB_caps, tB_scr = fb(8.3), fb(9.2)

    for f in range(n_total):
        frame = bg(f)
        if f < exA1:                                       # card A
            txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            capsA.draw(txt, f - tA_caps)
            vibes.draw(txt, f - tA_scr)
            if f >= exA0:
                txt = zoom_through(txt, ease_in_expo((f - exA0) / (exA1 - exA0)), W / 2, H * 0.45)
            frame.alpha_composite(txt)
        if f >= logo_in:                                   # logo lockup
            t = f - logo_in
            p = ease_out_expo(t / 18)
            gy = ease_in_out((f - glide0) / (glide1 - glide0))
            cy = logo_y0 + (logo_y1 - logo_y0) * gy
            layer = glint(base, core, P, (t - 20) / 16) if 20 <= t <= 36 else base
            scale = 0.9 + 0.1 * p + 0.02 * t / max(1, n_total - logo_in)
            place(frame, layer, W / 2, cy, scale, 0, 18 * (1 - p), min(1, p * 1.25))
            txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            capsB.draw(txt, f - tB_caps)
            people.draw(txt, f - tB_scr)
            frame.alpha_composite(txt)
        frame.convert("RGB").save(os.path.join(outdir, f"end_{f:04d}.png"), compress_level=1)
