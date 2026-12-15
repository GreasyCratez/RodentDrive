"""The Rodent Drive face print (1.2.0): the flat artwork that tools/render_pedal.py lays on the 3D box.

    python tools/face_paint.py            writes tools/chassis/face.png (the texture)

A black enamel box with a bone-white screen print, red accents: three knob labels, a red caption, RODENT in heavy
condensed poster letters (Archivo Black, a red shadow behind them) with a rat's tail curling out under the word, the
LED legend, the footswitch ring, our mark and small print at the foot. Everything is drawn from code with fixed seeds.
Nothing is traced or copied. MIT, (c) 2026 GreasyCratez.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_geom as G  # noqa: E402
import gc_mark  # noqa: E402

K = 5                                                # texture pixels per face unit
FONT_BLOCK = os.path.join(HERE, "fonts", "ArchivoBlack-Regular.ttf")
FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")

GROUND = (15, 15, 17)                                # the black enamel (the 3D box uses the same colour)
BONE = (236, 233, 224)
BONE_SOFT = (186, 183, 175)
RED = (224, 40, 44)
RED_DEEP = (120, 16, 20)


def value_noise(w, h, cell, rng):
    small = rng.random((h // cell + 3, w // cell + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC)
    return np.asarray(im.crop((cell, cell, cell + w, cell + h)), np.float32) / 255.0


def font(path, size):
    return ImageFont.truetype(path, int(round(size * K)))


class Canvas:
    def __init__(self):
        w, h = G.FW * K, G.FH * K
        rng = np.random.default_rng(4)
        lum = 0.94 + 0.10 * value_noise(w, h, 7 * K, rng) + 0.03 * value_noise(w, h, 1, rng)
        arr = np.array(GROUND, np.float32)[None, None, :] * lum[..., None]
        self.im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, size, fill=BONE, path=FONT_SEMI, anchor="mm", track=0.0, rot=0.0, sx=1.0):
        """Text centred (anchor 'mm'), left ('lm') or right ('rm') on xy in face units; track adds spacing, rot turns it
        (degrees, anticlockwise), sx squeezes it sideways."""
        fnt = font(path, size)
        probe = ImageDraw.Draw(Image.new("L", (4, 4)))
        ws = [probe.textlength(ch, font=fnt) for ch in s]
        total = sum(ws) + track * K * (len(s) - 1)
        asc, desc = fnt.getmetrics()
        t = Image.new("L", (int(total) + 8 * K, asc + desc + 4 * K), 0)
        td = ImageDraw.Draw(t)
        x = 4 * K
        for ch, w_ in zip(s, ws):
            td.text((x, 2 * K), ch, font=fnt, fill=255)
            x += w_ + track * K
        bb = t.getbbox()
        if bb is None:
            return
        t = t.crop(bb)
        if sx != 1.0:
            t = t.resize((max(1, int(t.width * sx)), t.height), Image.LANCZOS)
        if rot:
            t = t.rotate(rot, Image.BICUBIC, expand=True)
        px_, py_ = xy[0] * K, xy[1] * K
        ox = px_ - t.width / 2 if anchor[0] == "m" else (px_ - t.width if anchor[0] == "r" else px_)
        self.im.paste(Image.new("RGB", t.size, fill), (int(round(ox)), int(round(py_ - t.height / 2))), t)

    def line(self, pts, w=1.0, fill=BONE):
        self.d.line([(x * K, y * K) for x, y in pts], fill=fill, width=max(1, int(round(w * K))), joint="curve")

    def rect(self, box, r=0.0, outline=None, fill=None, w=1.0):
        self.d.rounded_rectangle([v * K for v in box], radius=r * K, outline=outline, fill=fill, width=max(1, int(round(w * K))))

    def disc(self, cx, cy, r, fill):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=fill)

    def ring(self, cx, cy, r, w, fill):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], outline=fill, width=max(1, int(round(w * K))))


def frame(c):
    c.rect([8, 8, G.FW - 8, G.FH - 8], r=14, outline=BONE_SOFT, w=1.0)
    c.rect([12, 12, G.FW - 12, G.FH - 12], r=11, outline=(70, 70, 72), w=0.6)


def knob_labels(c):
    """Names under the knobs (a standing knob hides what is behind it, not what is in front) and ticks round each."""
    names = {"Distortion": "DISTORTION", "Filter": "FILTER", "Volume": "VOLUME"}
    for p, (cx, cy) in G.KNOBS.items():
        c.text((cx, cy + G.KNOB_R + 17), names[p], 13, path=FONT_BLOCK, track=0.8)
        for i in range(11):
            a = math.radians(-150 + 30 * i)
            r0, r1 = G.KNOB_R + 4.5, G.KNOB_R + (10 if i in (0, 10) else 7.5)
            c.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + r1 * math.sin(a), cy - r1 * math.cos(a))],
                   w=1.0, fill=BONE if i in (0, 10) else BONE_SOFT)


def wordmark(c):
    """RODENT: Archivo Black squeezed to poster condensed, a deep red shadow behind it, the tail curling out below."""
    fnt = font(FONT_BLOCK, 130)
    word = "RODENT"
    probe = ImageDraw.Draw(Image.new("L", (4, 4)))
    glyphs = []
    for ch in word:
        t = Image.new("L", (int(probe.textlength(ch, font=fnt)) + 40 * K, int(190 * K)), 0)
        ImageDraw.Draw(t).text((20 * K, 10 * K), ch, font=fnt, fill=255)
        glyphs.append(t.crop(t.getbbox()))
    letter_h = int(74 * K)
    sq, gap = 0.74, int(4.5 * K)
    scaled = [g.resize((max(1, int(g.width * letter_h / g.height * sq)), letter_h), Image.LANCZOS) for g in glyphs]
    total = sum(s.width for s in scaled) + gap * (len(scaled) - 1)
    room = 318 * K
    if total > room:
        f = (room - gap * (len(scaled) - 1)) / (total - gap * (len(scaled) - 1))
        scaled = [s.resize((max(1, int(s.width * f)), s.height), Image.LANCZOS) for s in scaled]
        total = sum(s.width for s in scaled) + gap * (len(scaled) - 1)
    strip = Image.new("L", (int(total), letter_h), 0)
    x = 0
    for s in scaled:
        strip.paste(s, (x, 0))
        x += s.width + gap
    x0 = int((G.FW * K - total) / 2)
    y0 = int(190 * K)
    sh = 3.2 * K
    c.im.paste(Image.new("RGB", strip.size, RED_DEEP), (int(x0 + sh), int(y0 + sh)), strip)
    c.im.paste(Image.new("RGB", strip.size, BONE), (x0, y0), strip)
    # the tail: out from under the last letter, sagging under the word, ending in a curl past the first letter
    xe, xs = (x0 + total) / K - 40, x0 / K + 6
    pts = []
    for i in range(121):
        t = i / 120
        x_ = xe + (xs - xe) * t
        y_ = 284 + math.sin(t * math.pi * 0.85) * 14 + (1 - t) * 3
        pts.append((x_, y_))
    for i, (x_, y_) in enumerate(pts):
        c.disc(x_, y_, 3.0 - 2.1 * i / len(pts) + 0.3, BONE)
    ex, ey = pts[-1]
    for k in range(40):
        a = math.radians(95 + 8 * k)
        rr = 9.5 - 0.18 * k
        c.disc(ex - 9 + rr * math.cos(a) * 0.9, ey - 9 - rr * math.sin(a) * 0.9 + 9, max(0.35, 1.0 - k * 0.018), BONE)
    c.text((G.FW / 2, 172), "DISTORTION  DRIVE", 12.5, fill=RED, path=FONT_BLOCK, track=4.2)


def foot(c):
    fx, fy = G.FS
    c.ring(fx, fy, 44, 1.4, BONE_SOFT)
    c.ring(fx, fy, 48, 0.6, (90, 90, 92))
    lx, ly = G.LED
    c.ring(lx, ly, G.LED_R + 3.5, 0.9, BONE_SOFT)
    c.text((lx + 24, ly), "ON", 10.5, fill=BONE_SOFT, track=1.2, anchor="lm")
    # small print
    c.text((300, 394), "TRUE BYPASS", 9.5, fill=BONE_SOFT, track=1.6)
    c.text((300, 410), "9V  DC", 9.5, fill=BONE_SOFT, track=1.6)
    c.text((70, 428), "CRATE-DUG FILTH", 7.6, fill=BONE_SOFT, track=1.4)
    m = gc_mark.mask(int(78 * K))
    ink = Image.new("RGB", m.size, BONE)
    c.im.paste(ink, (int(30 * K), int(380 * K)), m)
    # jack legends along the side walls
    c.text((19, G.JACK_V), "OUT", 9.5, fill=BONE_SOFT, track=1.2, rot=90)
    c.text((G.FW - 19, G.JACK_V), "IN", 9.5, fill=BONE_SOFT, track=1.2, rot=-90)


def paint():
    c = Canvas()
    frame(c)
    knob_labels(c)
    wordmark(c)
    foot(c)
    return c.im.filter(ImageFilter.GaussianBlur(0.12 * K))


if __name__ == "__main__":
    out_dir = os.path.join(HERE, "chassis")
    os.makedirs(out_dir, exist_ok=True)
    im = paint()
    im.save(os.path.join(out_dir, "face.png"), optimize=True)
    print("face_paint: %dx%d -> %s" % (im.width, im.height, os.path.join(out_dir, "face.png")))
