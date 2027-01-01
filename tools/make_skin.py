#!/usr/bin/env python3
"""Rodent Drive skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

1.2.0: the pedal as a 3D object (handbook references/pedal-3d-process.md, the route of Junkz and Howlz). tools/chassis/
pedal.png is a path-traced plate of our own model (tools/render_pedal.py, Blender; the print is
tools/face_paint.py): a black enamel box, three knurled knobs, a red status LED, a chrome footswitch, the Greasy.wtf
mark. The plate and anchors.json are checked in, so this script needs only Pillow and numpy. Live on the pedal: the
three knob pointers (film strips drawn in the plate's own perspective), the LED (lit while engaged), the footswitch.

The right panel (612 px, where the board used to be) is the CONTROL DECK that holds the Q-Link columns:
  PEDAL (fnKey 0)  A Distortion / Tight   B Filter / Mix / Engage   C Volume / Sub Blend
  GUTS  (fnKey 1)  the board inside the pedal, unchanged: A clipping diodes, B op-amp, C Gate / Battery
The guts art, cards and layout still come from tools/skin_parts.py (the 1.1.x skin script). Q-Links.json is byte-identical.

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>]
"""

import argparse
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    button_data, knob_overlay_data, overlay_component)
import skin_parts as R  # noqa: E402  the guts board, its cards, the parameter list and the Q-Link columns

FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")
FONT_ARCHIVO = os.path.join(HERE, "fonts", "ArchivoBlack-Regular.ttf")
FONT_NAME = "Titillium Web"

PARAMS, P = R.PARAMS, R.P
H = R.H

W, HT = 1280, 628
SS = 4
PS = 3
INK = (20, 20, 22)
SILVER = (220, 222, 226)
SILVER_DIM = (150, 152, 158)
RED = (232, 54, 46)
VALUE = (236, 238, 242)
KNOB_BASE, KNOB_LIT = (30, 30, 32), (112, 112, 118)
CHASSIS = os.path.join(HERE, "chassis")
with open(os.path.join(CHASSIS, "anchors.json"), encoding="utf-8") as _f:
    ANCH = json.load(_f)
FACE_S = 80

def font(path, size):
    return ImageFont.truetype(path, size)


def mont(size, weight="Medium"):
    f = ImageFont.truetype(FONT_MONT, size)
    f.set_variation_by_name(weight)
    return f


def rgba(rgb, a=255):
    return tuple(rgb) + (a,)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def tracked(d, xy, text, fnt, fill, track=1.5, anchor="mm"):
    """Text with letter spacing. anchor 'mm' = centred on xy."""
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    asc, desc = fnt.getmetrics()
    y = xy[1] - (asc + desc) / 2 + desc * 0.35 if anchor[1] == "m" else xy[1]
    for ch, w_ in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill)
        x += w_ + track
    return total


def downsample(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def linear(w, h, c1, c2, angle_deg=90):
    """Linear gradient; angle 90 = top to bottom, 0 = left to right."""
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    p = xx * dx + yy * dy
    t = (p - p.min()) / max(1e-6, p.max() - p.min())
    c1, c2 = np.array(c1, np.float32), np.array(c2, np.float32)
    arr = c1[None, None, :] + (c2 - c1)[None, None, :] * t[..., None]
    return Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8), "RGB")


def glaze(im, shape, box_or_pts, fill, width=0):
    """Composite a translucent ellipse / line / polygon over an RGBA image; returns the new image."""
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if shape == "ellipse":
        od.ellipse(box_or_pts, fill=fill)
    elif shape == "line":
        od.line(box_or_pts, fill=fill, width=width)
    else:
        od.polygon(box_or_pts, fill=fill)
    return Image.alpha_composite(im, ov)


def hex_points(cx, cy, r, rot=0.0):
    return [(cx + r * math.cos(math.radians(60 * k + rot)), cy + r * math.sin(math.radians(60 * k + rot))) for k in range(6)]


def metal(big, cx, cy, r, base=168, amp=70, lobes=2, rot=-35.0, spin=True, seed=1, tint=(1.0, 1.0, 1.02)):
    """Polished or spun metal disc (RGBA, big x big): brightness swings round the angle (the room reflected in it),
    a lit top-left, fine concentric spin lines."""
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    rr = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    b = base + amp * np.cos(lobes * (ang - math.radians(rot)))
    b += 22 * np.cos(ang - math.radians(-135))                         # top-left light
    if spin:
        rng = np.random.default_rng(seed)
        rings = rng.normal(0, 1, 4096).astype(np.float32)
        idx = np.clip((rr / max(r, 1) * 4000).astype(np.int32), 0, 4095)
        b += 7 * rings[idx]
    b = np.clip(b, 0, 255)
    rgb = np.stack([b * tint[0], b * tint[1], b * tint[2]], -1)
    a = np.clip((r - rr) * 1.5, 0, 1) * 255
    arr = np.concatenate([np.clip(rgb, 0, 255), a[..., None]], -1).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# ------------------------------------------------------------------------------------------------------------------
# Hardware
# ------------------------------------------------------------------------------------------------------------------
def knob_strip(size, base, lit, frames=127, sweep=300.0, pointer=(252, 252, 250)):
    """The pedal's anodised-aluminium knob from above, lit from the top left: a knurled skirt (a fine diamond knurl with
    bright ticks on the lit side), a bevel, a smooth spun top with a concentric sheen and a white line pointer from the
    centre across the rim (the pointer's colour is a parameter: dark on the cream knobs, cream on the dark ones). Height map style: every pixel gets a shade from the light, then a colour from the shade."""
    big = size * SS
    c = big / 2
    R = big * 0.455
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx - c, yy - c
    rr = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    rn = rr / R
    L = np.cos(ang - math.radians(-135))                       # +1 towards the light (top left)
    # skirt
    n_k = 54
    pat = 0.5 * (np.cos(n_k * ang + 24 * rn) + np.cos(n_k * ang - 24 * rn))
    lit_w = np.clip(L * 0.5 + 0.55, 0, 1.2)
    s_sk = 0.78 + 0.26 * L + 0.17 * pat * (0.55 + 0.45 * lit_w)
    s_sk += 0.34 * np.clip(pat - 0.50, 0, 1) * lit_w                       # bright ticks catch the light
    s_sk -= 0.30 * np.clip((rn - 0.93) / 0.07, 0, 1) * (1.15 - 0.6 * lit_w)    # rolled-off outer edge
    # top face
    t = np.clip(rn / 0.80, 0, 1)
    rng = np.random.default_rng(7)
    rings = rng.normal(0, 1, 2048).astype(np.float32)
    ridx = np.clip((rn * 2000).astype(np.int32), 0, 2047)
    s_top = 1.0 + 0.20 * L * t + 0.11 * np.cos(2 * (ang + math.radians(38))) * t ** 2 + 0.018 * rings[ridx]
    s_top += 0.018 * np.cos(rn * 60)
    bevel = np.clip((rn - 0.725) / 0.075, 0, 1)                           # the chamfer between top and skirt
    s_top += bevel * (0.46 * L - 0.04)
    shade = np.where(rn > 0.80, s_sk, s_top)
    shade = np.where(np.abs(rn - 0.80) < 0.012, 0.50, shade)               # the gap line between top and skirt
    base_a = np.array(base, np.float32)
    lit_a = np.array(lit, np.float32)
    dark_a = base_a * 0.18
    sh = shade[..., None]
    col = np.where(sh < 1.0, dark_a + (base_a - dark_a) * np.clip((sh - 0.2) / 0.8, 0, 1),
                   base_a + (lit_a - base_a) * np.clip((sh - 1.0) / 0.45, 0, 1))
    col += np.clip(sh - 1.45, 0, 1) * 160                                  # specular
    a = np.clip((R - rr) * 1.4, 0, 1) * 255
    body = Image.fromarray(np.concatenate([np.clip(col, 0, 255), a[..., None]], -1).astype(np.uint8), "RGBA")
    shadow = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([c - R + big * 0.025, c - R + big * 0.06, c + R + big * 0.045, c + R + big * 0.085],
                                   fill=(30, 24, 16, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(big * 0.03))
    ground = Image.alpha_composite(shadow, body)
    d0 = ImageDraw.Draw(ground)
    d0.ellipse([c - R, c - R, c + R, c + R], outline=tuple(int(v * 0.35) for v in base) + (200,), width=max(1, int(SS * 0.8)))
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    for fi in range(frames):
        v = fi / (frames - 1)
        an = math.radians(-90 - sweep / 2 + sweep * v)
        im = ground.copy()
        ux, uy = math.cos(an), math.sin(an)
        px, py = -uy, ux
        half = big * 0.036

        def quad(r0, r1, hw, ox=0.0, oy=0.0):
            return [(c + ux * r0 + px * hw + ox, c + uy * r0 + py * hw + oy), (c + ux * r1 + px * hw + ox, c + uy * r1 + py * hw + oy),
                    (c + ux * r1 - px * hw + ox, c + uy * r1 - py * hw + oy), (c + ux * r0 - px * hw + ox, c + uy * r0 - py * hw + oy)]
        dd = ImageDraw.Draw(im)
        dd.polygon(quad(R * 0.02, R * 0.90, half + SS * 0.9, SS * 0.7, SS * 0.9), fill=tuple(int(v * 0.30) for v in base) + (150,))   # slot shade
        dd.polygon(quad(R * 0.02, R * 0.90, half), fill=tuple(pointer) + (255,))                                                    # the white pointer
        dd.line([(c + ux * R * 0.04 + px * half * 0.55, c + uy * R * 0.04 + py * half * 0.55),
                 (c + ux * R * 0.88 + px * half * 0.55, c + uy * R * 0.88 + py * half * 0.55)], fill=tuple(min(255, v + 30) for v in pointer) + (255,), width=max(1, SS // 2))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip



def stomp(size, pressed=False):
    """A round chrome footswitch from above, as on the pedal: a washer, a knurled collar, a dark gap, a polished bezel and a
    brushed, slightly domed cap. (The real pedal's collar is a hex nut; the brief asks for round.)"""
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - big * 0.47 + SS * 2, c - big * 0.47 + SS * 5, c + big * 0.47 + SS * 2, c + big * 0.47 + SS * 5],
                               fill=(40, 32, 20, 130))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(big * 0.03)))
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.485, base=160, amp=54, lobes=2, rot=-40, spin=False))   # washer
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.485, c - big * 0.485, c + big * 0.485, c + big * 0.485], outline=(96, 94, 92, 255), width=SS)
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.43, base=196, amp=60, lobes=3, rot=-30, spin=False))     # collar
    d = ImageDraw.Draw(im)
    for k in range(72):                                                                                              # its knurl
        a = 2 * math.pi * k / 72
        lit = math.cos(a + math.radians(135))
        col = (255, 255, 255, int(40 + 90 * max(0.0, lit))) if k % 2 == 0 else (60, 60, 64, int(60 + 60 * max(0.0, -lit)))
        d.line([(c + math.cos(a) * big * 0.395, c + math.sin(a) * big * 0.395), (c + math.cos(a) * big * 0.428, c + math.sin(a) * big * 0.428)],
               fill=col, width=max(1, int(SS * 0.7)))
    d.ellipse([c - big * 0.43, c - big * 0.43, c + big * 0.43, c + big * 0.43], outline=(90, 90, 94, 255), width=SS)
    d.ellipse([c - big * 0.375, c - big * 0.375, c + big * 0.375, c + big * 0.375], fill=(44, 44, 48, 255))          # the gap
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.355, base=158, amp=74, lobes=2, rot=140, spin=False))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.355, c - big * 0.355, c + big * 0.355, c + big * 0.355], outline=(84, 84, 90, 255), width=SS)
    dy = SS * 2 if pressed else 0
    capr = big * (0.285 if not pressed else 0.27)
    d.ellipse([c - capr - SS * 2, c - capr - SS * 2 + dy, c + capr + SS * 2, c + capr + SS * 2 + dy], fill=(80, 80, 86, 255))
    im = Image.alpha_composite(im, metal(big, c, c + dy, capr, base=216, amp=30, lobes=2, rot=-40, spin=True, seed=3))
    sheen = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sheen).ellipse([c - capr * 0.62, c - capr * 0.70 + dy, c + capr * 0.05, c - capr * 0.10 + dy], fill=(255, 255, 255, 70))
    im = Image.alpha_composite(im, sheen.filter(ImageFilter.GaussianBlur(capr * 0.12)))
    return downsample(im, size, size)


def frame(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))



FONT_NAME = "Titillium Web"


def label(kind, colour, height, just="horizontallyCentred verticallyCentred", style="SemiBold", text=None, handle="Data"):
    pairs = [("version", 1),
             ("textStyle", obj(("version", 1),
                               ("font", obj(("version", 1), ("name", FONT_NAME), ("style", style), ("height", float(height)))),
                               ("colour", colour), ("justification", just), ("case", "Original"))),
             ("type", kind), ("handleName", handle)]
    if text is not None:
        pairs.append(("text", text))
    return Obj(pairs)


def focus_child(w, h, accent=(255, 255, 255)):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "18ffffff"), ("outlineColour", argb(accent)),
                                       ("backgroundInset", 2.0), ("outlineThickness", 1.0)),
                 "0 0 %d %d" % (w, h), "No", "Show", "WhenFocussed")


def acts(overlay, qlink=True, double_click=True):
    a = []
    if qlink:
        a.append(action("Mouse Down", "Q-Link", "Data", ""))
    if double_click:
        a.append(action("Double Click", "Show Overlay", "Data", overlay))
    a.append(action("Enter Pressed", "Show Overlay", "Data", overlay))
    return a

def font(path, size):
    return ImageFont.truetype(path, int(round(size)))


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return xx + 0.5, yy + 0.5


def to_img(rgb, alpha=None):
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    if alpha is None:
        return Image.fromarray(a, "RGB")
    return Image.fromarray(np.dstack([a, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)]), "RGBA")


def value_noise(w, h, cell, rng, sx=1.0):
    cw = max(1, int(cell * sx))
    small = rng.random((h // cell + 3, w // cw + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w + 2 * cw, h + 2 * cell), Image.BICUBIC)
    return np.asarray(im.crop((cw, cell, cw + w, cell + h)), np.float32) / 255.0


class Print:
    """Everything printed on the deck, drawn at 3x and reduced."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * PS, h * PS), (255, 255, 255, 0))
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, size, fill=SILVER, track=1.0, anchor="mm", path=FONT_SEMI):
        return tracked(self.d, (xy[0] * PS, xy[1] * PS), s, font(path, size * PS), rgba(fill), track * PS, anchor) / PS

    def line(self, pts, width=2.0, fill=SILVER):
        self.d.line([(x * PS, y * PS) for x, y in pts], fill=rgba(fill), width=max(1, int(round(width * PS))))

    def rect(self, box, fill=SILVER, radius=0.0, outline=None, width=1.0):
        b = [v * PS for v in box]
        if outline is not None:
            self.d.rounded_rectangle(b, radius=radius * PS, outline=rgba(outline), width=max(1, int(round(width * PS))))
        else:
            self.d.rounded_rectangle(b, radius=radius * PS, fill=rgba(fill))

    def flat(self):
        return downsample(self.im, self.w, self.h)


def deck_panel(w, h, seed=9):
    """The deck: a black screen-printed plate like the pedal's black fields, a faint brush in the paint, a silver
    double frame and four screws."""
    rng = np.random.default_rng(seed)
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 1.0 + 0.10 * (value_noise(w, h, 1, rng, sx=60.0) - 0.5) + 0.12 * (value_noise(w, h, 80, rng) - 0.5) - 0.18 * v
    col = np.array(INK, np.float32)[None, None, :] * lum[..., None] + np.array([6.0, 6.0, 7.0])
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=16, fill=255)
    im = to_img(col).convert("RGBA")
    im.putalpha(m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=15, outline=(70, 72, 76, 255), width=2)
    d.rounded_rectangle([9, 9, w - 10, h - 10], radius=11, outline=rgba(SILVER_DIM), width=2)
    d.rounded_rectangle([14, 14, w - 15, h - 15], radius=8, outline=rgba(SILVER_DIM, 120), width=1)
    return im


def screw(size):
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    im = Image.alpha_composite(im, metal(big, c, c, big * 0.46, base=150, amp=60, lobes=1, rot=-135, spin=False))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.46, c - big * 0.46, c + big * 0.46, c + big * 0.46], outline=(40, 40, 44, 255), width=SS)
    for a in (35, 125):
        t = math.radians(a)
        d.line([(c - math.cos(t) * big * 0.30, c - math.sin(t) * big * 0.30), (c + math.cos(t) * big * 0.30, c + math.sin(t) * big * 0.30)],
               fill=(36, 36, 40, 255), width=int(big * 0.09))
    return downsample(im, size, size)


def alu_card(w, h, seed=31):
    """A brushed aluminium card (the pedal's metal) with a black hairline frame."""
    rng = np.random.default_rng(seed)
    s = value_noise(w, h, 1, rng, sx=70.0) - 0.5
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 1.0 + 0.09 * s + 0.06 * (value_noise(w, h, 60, rng) - 0.5) - 0.06 * v
    col = np.array(ALU, np.float32)[None, None, :] * lum[..., None]
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=10, fill=255)
    im = to_img(col).convert("RGBA")
    im.putalpha(m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, w - 7, h - 7], radius=7, outline=rgba(INK), width=2)
    return im


def value_slot(w, h):
    """The window a live value sits in: a recessed black slot with a silver lower lip."""
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=5 * SS, fill=(6, 6, 7, 255), outline=(90, 92, 98, 255), width=SS)
    d.line([(6 * SS, h * SS - 2 * SS), (w * SS - 6 * SS, h * SS - 2 * SS)], fill=(150, 152, 158, 120), width=SS)
    d.line([(6 * SS, 2 * SS), (w * SS - 6 * SS, 2 * SS)], fill=(0, 0, 0, 200), width=SS * 2)
    return downsample(big, w, h)


# ------------------------------------------------------------------------------------------------------------------
# Live parts on the rendered pedal (positions from tools/chassis/anchors.json)
# ------------------------------------------------------------------------------------------------------------------
# per knob: the pointer's span on the top (share of the anchor radius), how far down the side it runs (in anchor radii)
POINTER = {"Distortion": (0.12, 0.86, 1.55), "Filter": (0.12, 0.86, 1.55), "Volume": (0.12, 0.86, 1.55)}


def face_origin(name):
    c = ANCH["knobs"][name]["c"]
    return int(round(c[0] - FACE_S / 2.0)), int(round(c[1] - FACE_S / 2.0 + 6))


def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def cap_silhouette(ox, oy):
    """The ONSET cap's outline on the screen (its top and its foot on the GAIN ring), in SS pixels of a face cell at
    (ox, oy): the GAIN pointer is hidden where the cap stands in front of it."""
    on, ga = ANCH["knobs"]["Onset"], ANCH["knobs"]["Gain"]
    c1 = np.array(on["c"])
    x1, y1 = np.array(on["ex"]) - c1, np.array(on["ey"]) - c1
    c2 = np.array(ga["c"])
    k = (np.array(on["ex"])[0] - c1[0]) / (np.array(ga["ex"])[0] - c2[0])
    x2, y2 = (np.array(ga["ex"]) - c2) * k, (np.array(ga["ey"]) - c2) * k
    pts = []
    for i in range(48):
        a = i * math.tau / 48
        for c, ex, ey in ((c1, x1, y1), (c2, x2, y2)):
            v = c + ex * math.sin(a) * 1.02 + ey * math.cos(a) * 1.02
            pts.append((round((v[0] - ox) * SS, 1), round((v[1] - oy) * SS, 1)))
    return hull(pts)


def face_pointer_strip(name, frames=127, sweep=300.0):
    """The white line on a rendered knob: along its top, then down its side where that side faces the camera. The
    knob's plane comes from projected points, so the line turns in the plate's own perspective."""
    a_ = ANCH["knobs"][name]
    c = np.array(a_["c"])
    ex, ey, ez = np.array(a_["ex"]) - c, np.array(a_["ey"]) - c, np.array(a_["ez"]) - c
    ox, oy = face_origin(name)
    r0, r1, drop = POINTER[name]
    strip = Image.new("RGBA", (FACE_S, FACE_S * frames), (0, 0, 0, 0))
    white = (248, 248, 246, 255)
    mask = None
    if False:
        mask = Image.new("L", (FACE_S * SS, FACE_S * SS), 255)
        ImageDraw.Draw(mask).polygon(cap_silhouette(ox, oy), fill=0)

    def px(rho, ang, down=0.0):
        v = c + ex * (rho * math.sin(ang)) + ey * (rho * math.cos(ang)) + ez * down
        return ((v[0] - ox) * SS, (v[1] - oy) * SS)

    wd = (3.0 if name != "Gain" else 3.4) * SS
    for fi in range(frames):
        ang = math.radians(-sweep / 2 + sweep * fi / (frames - 1))
        im = Image.new("RGBA", (FACE_S * SS, FACE_S * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        top = [px(r0, ang), px(r1, ang)]
        d.line(top, fill=white, width=int(wd))
        for q in top:
            d.ellipse([q[0] - wd / 2, q[1] - wd / 2, q[0] + wd / 2, q[1] + wd / 2], fill=white)
        facing = -math.cos(ang)
        if facing > 0.02:
            al = int(255 * min(1.0, facing / 0.30))
            side = [px(1.0, ang, 0.06), px(1.02, ang, drop * 0.4), px(1.02, ang, drop)]
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).line(side, fill=(206, 206, 204, al), width=int(wd * 0.85), joint="curve")
            im.alpha_composite(lay)
        if mask is not None:
            im.putalpha(ImageChops.multiply(im.getchannel("A"), mask))
        strip.paste(downsample(im, FACE_S, FACE_S), (0, fi * FACE_S))
    return strip



# ------------------------------------------------------------------------------------------------------------------
# Live parts on the rendered pedal (positions from tools/chassis/anchors.json)
# ------------------------------------------------------------------------------------------------------------------
FACE_KNOBS = ("Distortion", "Filter", "Volume")


def led_box():
    c, r = ANCH["led"]["c"], ANCH["led"]["r"]
    s = int(r * 6)
    return int(c[0] - s / 2), int(c[1] - s / 2), s, s


def led_img(on):
    """The status LED, lit while the pedal is engaged (dark: nothing is drawn, the plate's own unlit lens shows)."""
    x0, y0, w, h = led_box()
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if not on:
        return im
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    c, r = ANCH["led"]["c"], ANCH["led"]["r"] * SS
    cx, cy = (c[0] - x0) * SS, (c[1] - y0) * SS
    glow = Image.new("RGBA", big.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.5], fill=(255, 40, 30, 150))
    big.alpha_composite(glow.filter(ImageFilter.GaussianBlur(r * 0.9)))
    d = ImageDraw.Draw(big)
    d.ellipse([cx - r, cy - r * 0.92, cx + r, cy + r * 0.92], fill=rgba((236, 36, 30)))
    d.ellipse([cx - r * 0.55, cy - r * 0.5, cx + r * 0.55, cy + r * 0.5], fill=rgba((255, 150, 130)))
    d.ellipse([cx - r * 0.55, cy - r * 0.62, cx - r * 0.05, cy - r * 0.22], fill=(255, 255, 255, 160))
    return downsample(big, w, h)


def fs_box():
    f = ANCH["footswitch"]
    x0, x1 = int(f["left"][0]) - 2, int(f["right"][0]) + 3
    y0, y1 = int(f["top"][1]) - 2, int(f["bottom"][1]) + 3
    return x0, y0, x1 - x0, y1 - y0


# ------------------------------------------------------------------------------------------------------------------
# The control deck
# ------------------------------------------------------------------------------------------------------------------
PX, PY, PW, PH = R.GUTS_X, R.GUTS_Y, R.GUTS_W, R.GUTS_H     # the deck beside the pedal, wood all round
COL_X0, COL_PITCH = PX + 10, (PW - 14) // 3
CELL_W, QPAD = 164, 6
ROWS, CELL_H, DKNOB = (116, 258, 400), 140, 72
NAME_Y, VAL_Y = 92, 106
VAL_W, VAL_H = 132, 24
DECK_COLS = R.FACE_COLS                     # [Distortion, Tight], [Filter, Mix, Stomp], [Volume, Sub Blend]
NAMES = {"Distortion": "DISTORTION", "Tight": "TIGHT", "Filter": "FILTER", "Mix": "MIX", "Stomp": "ENGAGE",
         "Volume": "VOLUME", "Sub Blend": "SUB BLEND"}
COL_TITLES = ("DRIVE", "TONE + SWITCH", "LEVEL")
STATE = ("ENGAGED", "BYPASSED")


def col_x(c):
    return COL_X0 + c * COL_PITCH + (COL_PITCH - 10 - CELL_W) // 2


def deck_widgets():
    wg = []
    for c, params in enumerate(DECK_COLS):
        for r, p in enumerate(params):
            x, y = col_x(c), ROWS[r]
            if p == "Stomp":
                wg.append(dict(kind="button", param=p, x=x, y=y, cw=CELL_W, ch=CELL_H, on="deck_engage_on.png", off="deck_engage_off.png",
                               tag="deck", col=c))
            else:
                strip = "knob_deck.png" if p in ("Distortion", "Filter", "Volume") else "knob_mod.png"
                wg.append(dict(kind="knob", param=p, x=x, y=y, cw=CELL_W, ch=CELL_H, kx=(CELL_W - DKNOB) // 2, ky=4, size=DKNOB,
                               strip=strip, val_y=VAL_Y, name_y=NAME_Y, col=c))
    return wg


def face_widgets():
    wg = []
    for p in FACE_KNOBS:
        x, y = face_origin(p)
        wg.append(dict(kind="face", param=p, x=x, y=y, cw=FACE_S, ch=FACE_S, strip="face_%s.png" % p.lower()))
    x, y, w, h = led_box()
    wg.append(dict(kind="button", param="Stomp", x=x, y=y, cw=w, ch=h, on="led_on.png", off="led_off.png", tag="led"))
    x, y, w, h = fs_box()
    wg.append(dict(kind="button", param="Stomp", x=x, y=y, cw=w, ch=h, on="stomp_clear.png", off="stomp_clear.png", tag="footswitch"))
    return wg


def face_origin(name):
    c = ANCH["knobs"][name]["c"]
    return int(round(c[0] - FACE_S / 2.0)), int(round(c[1] - FACE_S / 2.0 + 6))


def deck_qrects():
    rects = []
    for c in range(3):
        boxes = [(wd["x"], wd["y"], wd["cw"], wd["ch"]) for wd in deck_widgets() if wd["col"] == c]
        l = min(b[0] for b in boxes) - QPAD
        t = min(b[1] for b in boxes) - QPAD
        r = max(b[0] + b[2] for b in boxes) + QPAD
        btm = max(b[1] + b[3] for b in boxes) + QPAD
        rects.append("%d %d %d %d" % (l, t, r - l, btm - t))
    return rects


DECK_NOTE = {0: ("TIGHT, MIX and SUB", "BLEND are ours: they", "are not on the pedal."),
             2: ("Press GUTS to swap", "the clipping diodes", "and the op-amp chip.")}


def desk():
    """Behind everything: the butcher-block desk, lit like the pedal (render_pedal.py --desk), and the pedal on it."""
    im = Image.open(os.path.join(CHASSIS, "desk.png")).convert("RGBA")
    plate = Image.open(os.path.join(CHASSIS, "pedal.png")).convert("RGBA")
    if im.size != (W, HT) or plate.size != (W, HT):
        raise ValueError("tools/chassis/desk.png and pedal.png must be %dx%d" % (W, HT))
    im.alpha_composite(plate)
    return im


def lay_shadow(im, a, x, y):
    """A sheet lying on the desk: a tight contact shadow and a wider soft one, thrown right and down like the pedal's."""
    for dx, dy, blur, alpha in ((2, 3, 2.5, 150), (7, 10, 13, 115)):
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.paste((18, 10, 4, alpha), (x + dx, y + dy), a)
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))


def deck_page():
    """The PEDAL tab: the rendered pedal on the left, the deck on the right."""
    im = desk()
    panel = deck_panel(PW, PH)
    lay_shadow(im, panel.getchannel("A"), PX, PY)
    im.alpha_composite(panel, (PX, PY))
    sc = screw(14)
    for sx, sy in ((PX + 20, PY + 20), (PX + PW - 20, PY + 20), (PX + 20, PY + PH - 20), (PX + PW - 20, PY + PH - 20)):
        im.alpha_composite(sc, (sx - 7, sy - 7))
    p = Print(W, HT)
    for wd in deck_widgets():
        if wd["kind"] == "knob":
            im.alpha_composite(value_slot(VAL_W, VAL_H), (wd["x"] + (CELL_W - VAL_W) // 2, wd["y"] + wd["val_y"]))
            name_y = wd["y"] + wd["name_y"]
        else:
            name_y = wd["y"] + NAME_Y
        p.text((wd["x"] + CELL_W / 2, name_y), NAMES[wd["param"]], 16, SILVER, track=1.6, path=FONT_ARCHIVO)
    p.text((COL_X0 + 16, PY + 38), "THE PEDAL", 26, SILVER, track=2.0, anchor="lm", path=FONT_ARCHIVO)
    p.text((COL_X0 + 3 * COL_PITCH - 14, PY + 40), "Q-LINK COLUMNS", 15, SILVER_DIM, track=1.8, anchor="rm", path=FONT_SEMI)
    p.line([(COL_X0 + 8, PY + 56), (COL_X0 + 3 * COL_PITCH - 14, PY + 56)], width=1.2, fill=SILVER_DIM)
    for c, t in enumerate(COL_TITLES):
        p.text((col_x(c) + CELL_W / 2, PY + 68), t, 15, RED, track=1.8, path=FONT_SEMI)
    for c, lines in DECK_NOTE.items():
        for i, t in enumerate(lines):
            p.text((col_x(c) + CELL_W / 2, ROWS[2] + 56 + i * 22), t, 15, SILVER_DIM, track=0.9, path=FONT_SEMI)
    p.text((COL_X0 + 16, PY + PH - 30), "GREASYCRATEZ", 15, SILVER_DIM, track=2.6, anchor="lm", path=FONT_SEMI)
    im.alpha_composite(p.flat())
    return im


def guts_page():
    """The GUTS tab: the same pedal, the board inside it on the right (skin_parts draws the board)."""
    im = desk()
    m = Image.new("L", (PW, PH), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, PW - 1, PH - 1], radius=16, fill=255)
    lay_shadow(im, m, PX, PY)
    R.draw_guts(im, True)
    pill = Image.new("RGBA", (96 * R.SS, R.VAL_H * R.SS), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([0, 0, 96 * R.SS - 1, R.VAL_H * R.SS - 1], radius=R.VAL_H * R.SS // 2, fill=(0, 0, 0, 120))
    pill = downsample(pill, 96, R.VAL_H)
    for wd in R.guts_widgets():
        if wd["kind"] == "knob":
            im.alpha_composite(pill, (wd["cx"] - 48, wd["cy"] - wd["size"] // 2 + wd["size"] + wd["pill"]))
    return im


def switch_img(on):
    """The ENGAGE cell: the footswitch from above, its state in a value slot under the printed name."""
    im = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    im.alpha_composite(stomp(80, pressed=on), ((CELL_W - 80) // 2, 2))
    im.alpha_composite(value_slot(VAL_W, VAL_H), ((CELL_W - VAL_W) // 2, VAL_Y))
    p = Print(CELL_W, CELL_H)
    p.text((CELL_W / 2, VAL_Y + VAL_H / 2), STATE[0 if on else 1], 17, (255, 96, 80) if on else SILVER_DIM, track=1.4, path=FONT_SEMI)
    im.alpha_composite(p.flat())
    return im


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
def knob_cell_def(wd):
    w, h = wd["cw"], wd["ch"]
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(wd["strip"], 127), "%d %d %d %d" % (wd["kx"], wd["ky"], wd["size"], wd["size"]),
                      "No", "Show", "Always"),
                entry("value", "Label", label("Value", argb(VALUE), 18.0), "%d %d %d %d" % ((w - VAL_W) // 2, wd["val_y"] - 1, VAL_W, VAL_H),
                      "No", "Show", "Always")]
    return component_definition(acts("knob overlay"), children, "00000000")


def face_def(wd):
    w, h = wd["cw"], wd["ch"]
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(wd["strip"], 127), "0 0 %d %d" % (w, h), "No", "Show", "Always")]
    return component_definition(acts("knob overlay"), children, "00000000")


def cell_name(wd):
    return "face_%s" % wd["strip"].split(".")[0] if wd["kind"] == "face" else "deck_%s_%d_%d" % (wd["strip"].split(".")[0], wd["ch"], wd["val_y"])


def children_for(widgets, cell_defs):
    ch = []
    for wd in widgets:
        p = wd["param"]
        remap = [("Data", H(p))]
        bounds = "%d %d %d %d" % (wd["x"], wd["y"], wd["cw"], wd["ch"])
        if wd["kind"] == "button":
            ch.append(entry("%s %s" % (p, wd["tag"]), "Button", button_data(wd["on"], wd["off"], 1, 1), bounds, "No", "Hide", "Always",
                            remap=remap))
        else:
            name = cell_name(wd)
            if name not in cell_defs:
                cell_defs[name] = knob_cell_def(wd) if wd["kind"] == "knob" else face_def(wd)
            ch.append(entry(p + (" pedal" if wd["kind"] == "face" else ""), name, obj(("version", 1), ("handleName", "Data")),
                            bounds, "Yes", "Hide", "Always", remap=remap))
    return ch


def build_tui():
    cell_defs = {}
    bgc = "ff5e4330"
    deck_ch = children_for(face_widgets() + deck_widgets(), cell_defs)
    guts_ch = children_for(face_widgets(), cell_defs)
    for wd in R.guts_widgets():
        if wd["kind"] == "knob":
            cell_defs.setdefault(R.cell_name(wd), R.knob_cell_def(wd, R.BONE))
    guts_ch += R.children_for(R.guts_widgets())
    tabs = []
    for name, fk, ch, bg, rects in (("PEDAL", 0, deck_ch, "bg_pedal.png", deck_qrects()),
                                    ("GUTS", 1, guts_ch, "bg_guts.png", R.GUTS_QRECTS)):
        tabs.append(obj(("version", 1), ("tabName", name), ("fnKeyIndex", fk), ("fnKeySubIndex", 0),
                        ("componentDefinition", component_definition([], ch, bgc, bg_image=bg)),
                        ("qlinkBoundsData", rects)))
    defs = list(cell_defs.items())
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc)))
    replacements = [obj(("key", H(n)), ("value", list(chs))) for n, chs in R.CHOICES.items()]
    replacements += [obj(("key", H(n)), ("value", ["Off", "On"])) for n in R.BOOLS]
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


# ------------------------------------------------------------------------------------------------------------------
# Layout check and previews
# ------------------------------------------------------------------------------------------------------------------
def check_layout():
    errors = []
    boxes = [(wd["param"] + " " + wd.get("tag", wd["kind"]), wd["x"], wd["y"], wd["cw"], wd["ch"]) for wd in deck_widgets()]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                errors.append("%s overlaps %s" % (a[0], b[0]))
    for (n, x, y, w, h) in boxes:
        if x < PX or y < PY or x + w > PX + PW or y + h > PY + PH:
            errors.append("%s is off the deck" % n)
    plate_right = ANCH["box"][2]
    if plate_right > PX - 20:
        errors.append("the pedal reaches x=%d, the deck starts at %d" % (plate_right, PX))
    if errors:
        sys.exit("make_skin: layout check failed:\n  " + "\n  ".join(errors))


def norm_of(p):
    return float(R.DEMO_NORM.get(p, 0))


def render_preview(bg, assets, tab, qrects=()):
    im = bg.copy().convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    vf = font(FONT_SEMI, 18)
    widgets = face_widgets() + (deck_widgets() if tab == "pedal" else [])
    for wd in widgets:
        p, k = wd["param"], wd["kind"]
        if k == "face":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(norm_of(p) * 126)), 127), (wd["x"], wd["y"]))
        elif k == "knob":
            im.alpha_composite(frame(assets[wd["strip"]], int(round(norm_of(p) * 126)), 127), (wd["x"] + wd["kx"], wd["y"] + wd["ky"]))
            tracked(d, (wd["x"] + wd["cw"] / 2.0, wd["y"] + wd["val_y"] + VAL_H / 2.0), R.DEMO_TEXT[p], vf, rgba(VALUE), track=0.3)
        else:
            im.alpha_composite(assets[wd["on"] if norm_of(p) >= 0.5 else wd["off"]], (wd["x"], wd["y"]))
    if tab == "guts":
        im = R.render_preview(im, R.guts_widgets(), assets, qrects)
        return im
    for qr in qrects:
        x, y, w, h = map(int, qr.split())
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    a = ap.parse_args()
    R.check_params(a.params)
    R.check_layout()
    check_layout()
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    for p in FACE_KNOBS:
        save("face_%s.png" % p.lower(), face_pointer_strip(p))
    save("led_on.png", led_img(True))
    save("led_off.png", led_img(False))
    x, y, w, h = fs_box()
    save("stomp_clear.png", Image.new("RGBA", (w, h), (0, 0, 0, 0)))
    save("knob_deck.png", knob_strip(DKNOB, KNOB_BASE, KNOB_LIT))
    save("knob_mod.png", knob_strip(DKNOB, KNOB_BASE, KNOB_LIT, pointer=(236, 70, 62)))
    save("deck_engage_on.png", switch_img(True))
    save("deck_engage_off.png", switch_img(False))
    save("trim.png", R.trimmer_strip(R.TRIM))
    for k in range(4):
        save("clip_%d_on.png" % k, R.clip_card(k, True))
        save("clip_%d_off.png" % k, R.clip_card(k, False))
    for k in range(3):
        save("chip_%d_on.png" % k, R.chip_card(k, True))
        save("chip_%d_off.png" % k, R.chip_card(k, False))
    bg_pedal, bg_guts = deck_page(), guts_page()
    bg_pedal.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    bg_guts.convert("RGB").save(os.path.join(a.out, "bg_guts.png"), optimize=True)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui()) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(R.build_qlinks()) + "\n")
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for old in os.listdir(a.preview):
            if old.startswith("Rodent Drive - ") and old.endswith(".png"):
                os.remove(os.path.join(a.preview, old))
        render_preview(bg_pedal, assets, "pedal", deck_qrects()).convert("RGB").save(os.path.join(a.preview, "Rodent Drive - PEDAL.png"))
        render_preview(bg_pedal, assets, "pedal").convert("RGB").save(os.path.join(a.preview, "Rodent Drive - PEDAL (clean).png"))
        render_preview(bg_guts, assets, "guts", R.GUTS_QRECTS[:1]).convert("RGB").save(os.path.join(a.preview, "Rodent Drive - GUTS.png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
