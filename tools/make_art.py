#!/usr/bin/env python3
"""make_art.py - draws the Rodent Drive skin artwork into ../assets/.

    python tools/make_art.py            # writes assets/*.png
    python tools/make_art.py --preview  # also writes docs/skin-preview/*.png mock-ups

Outputs (all drawn from scratch here, no third-party artwork):
    assets/knob_rodent.png   77 x 77 x 127-frame film strip: black pedal knob, white pointer, red arc
    assets/pedal_bg.png      1280 x 628 PEDAL page: wrinkle-black enclosure, RODENT logo, badge
    assets/guts_bg.png       1280 x 628 GUTS page: the circuit-bent board inside the pedal (tools/guts_art.py)

Needs Pillow and numpy. Fonts are Windows system fonts (Arial Black, Segoe Script, Consolas,
Bahnschrift); on other systems pass --fonts DIR with equivalents of the same file names. The GUTS
page's marker lettering uses Sedgwick Ave from tools/fonts/ (SIL Open Font License, see OFL.txt).
The slot geometry below must match tools/gen_ui.py (SLOT_X, SLOT_Y, SLOT_W, SLOT_H).
"""

import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
PREVIEW = os.path.join(os.path.dirname(HERE), "docs", "skin-preview")

W, H = 1280, 628
SLOT_X = [23, 343, 663, 983]
SLOT_Y = [45, 196, 346, 497]
SLOT_W, SLOT_H = 278, 107

RED = (226, 38, 43)
WHITE = (238, 236, 230)
SS = 4  # supersampling for anti-aliased shapes

FONT_DIR = r"C:\Windows\Fonts"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


# ----------------------------------------------------------------------------------------------
# Knob film strip
# ----------------------------------------------------------------------------------------------
def make_knob(frames=127, size=77):
    S = size * SS
    c = S / 2
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    sweep, start = 300.0, 120.0  # degrees, PIL angles (0 = 3 o'clock, clockwise)
    for f in range(frames):
        t = f / (frames - 1)
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # value track + red arc (the GreasyCratez touch: the pedal knob wears a ring)
        r_arc = c - 2 * SS
        box = [c - r_arc, c - r_arc, c + r_arc, c + r_arc]
        d.arc(box, start, start + sweep, fill=(52, 50, 50, 255), width=4 * SS)
        if t > 0.002:
            d.arc(box, start, start + sweep * t, fill=RED + (255,), width=4 * SS)
        # knurled black skirt
        r_sk = c - 8 * SS
        d.ellipse([c - r_sk, c - r_sk, c + r_sk, c + r_sk], fill=(14, 14, 14, 255))
        teeth = 36
        rot = math.radians(start + sweep * t)
        for k in range(teeth):
            a = rot + 2 * math.pi * k / teeth
            x0, y0 = c + (r_sk - 3 * SS) * math.cos(a), c + (r_sk - 3 * SS) * math.sin(a)
            x1, y1 = c + r_sk * math.cos(a), c + r_sk * math.sin(a)
            d.line([x0, y0, x1, y1], fill=(46, 46, 46, 255), width=SS)
        # cap with a soft top highlight
        r_cap = r_sk - 5 * SS
        d.ellipse([c - r_cap, c - r_cap, c + r_cap, c + r_cap], fill=(24, 24, 24, 255))
        hl = Image.new("L", (S, S), 0)
        hd = ImageDraw.Draw(hl)
        hd.ellipse([c - r_cap * 0.8, c - r_cap * 0.95, c + r_cap * 0.8, c + r_cap * 0.2], fill=34)
        hl = hl.filter(ImageFilter.GaussianBlur(4 * SS))
        im = Image.composite(Image.new("RGBA", (S, S), (255, 255, 255, 255)), im,
                             ImageChops.multiply(hl, im.getchannel("A")))
        d = ImageDraw.Draw(im)
        # white pointer line, like the classic pedal knob
        ang = math.radians(start + sweep * t)
        p0 = (c + r_cap * 0.25 * math.cos(ang), c + r_cap * 0.25 * math.sin(ang))
        p1 = (c + (r_sk - 1 * SS) * math.cos(ang), c + (r_sk - 1 * SS) * math.sin(ang))
        d.line([p0, p1], fill=WHITE + (255,), width=3 * SS)
        strip.paste(im.resize((size, size), Image.LANCZOS), (0, f * size))
    return strip


# ----------------------------------------------------------------------------------------------
# Shared texture helpers
# ----------------------------------------------------------------------------------------------
def wrinkle_black(seed=7):
    """Wrinkle-finish black enclosure paint."""
    rng = np.random.default_rng(seed)
    base = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    img = Image.fromarray(np.uint8(np.clip(128 + base * 40, 0, 255))).resize((W, H), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    fine = Image.fromarray(np.uint8(np.clip(128 + rng.normal(0, 1, (H, W)) * 18, 0, 255)))
    a = (np.asarray(img, np.float32) - 128) * 0.10 + (np.asarray(fine, np.float32) - 128) * 0.06
    rgb = np.stack([19 + a, 19 + a, 20 + a], axis=-1)
    return Image.fromarray(np.uint8(np.clip(rgb, 0, 255)), "RGB")


def grease_smudges(img, seed=3):
    """A few faint greasy fingerprints: the GreasyCratez wear-and-tear."""
    rng = np.random.default_rng(seed)
    layer = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(layer)
    for x, y, rx, ry in [(190, 410, 120, 70), (1080, 330, 90, 120), (720, 560, 160, 40), (420, 175, 70, 40)]:
        for _ in range(26):
            ox, oy = rng.normal(0, rx * 0.35), rng.normal(0, ry * 0.35)
            r = rng.uniform(6, 18)
            d.ellipse([x + ox - r, y + oy - r * 0.6, x + ox + r, y + oy + r * 0.6], fill=int(rng.uniform(8, 20)))
    layer = layer.filter(ImageFilter.GaussianBlur(9))
    sheen = Image.new("RGB", (W, H), (70, 64, 52))
    return Image.composite(sheen, img, layer)


def screw(d, x, y, r=11):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(92, 92, 96), outline=(40, 40, 42), width=2)
    d.ellipse([x - r + 3, y - r + 3, x + r - 3, y + r - 3], fill=(120, 120, 126))
    d.line([x - r + 4, y, x + r - 4, y], fill=(48, 48, 52), width=3)
    d.line([x, y - r + 4, x, y + r - 4], fill=(48, 48, 52), width=3)


def worn_print(mask, seed=11, amount=0.22):
    """Scuff a white print mask so it looks like years of gig wear."""
    rng = np.random.default_rng(seed)
    n = rng.random((H // 6, W // 6)).astype(np.float32)
    noise = Image.fromarray(np.uint8(n * 255)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    m = np.asarray(mask, np.float32) / 255.0
    wear = np.asarray(noise, np.float32) / 255.0
    m = m * np.clip((wear - amount) * 8.0, 0.0, 1.0)
    return Image.fromarray(np.uint8(np.clip(m * 255, 0, 255)))


def crate_icon(d, x, y, s, col):
    """A record crate: the GreasyCratez mark."""
    d.rounded_rectangle([x, y, x + s, y + s * 0.78], radius=3, outline=col, width=3)
    for k in range(1, 3):
        yy = y + s * 0.78 * k / 3
        d.line([x + 3, yy, x + s - 3, yy], fill=col, width=2)
    d.rounded_rectangle([x + s * 0.3, y + 6, x + s * 0.7, y + s * 0.2], radius=3, outline=col, width=2)
    # a record peeking out
    d.ellipse([x + s * 0.18, y - s * 0.42, x + s * 0.82, y + s * 0.22], outline=col, width=3)
    d.ellipse([x + s * 0.45, y - s * 0.15, x + s * 0.55, y - s * 0.05], fill=col)


# ----------------------------------------------------------------------------------------------
# PEDAL page
# ----------------------------------------------------------------------------------------------
def make_pedal_bg():
    img = wrinkle_black()
    img = grease_smudges(img)
    d = ImageDraw.Draw(img)

    # enclosure edge bevel
    d.rounded_rectangle([3, 3, W - 4, H - 4], radius=26, outline=(54, 54, 56), width=3)
    d.rounded_rectangle([8, 8, W - 9, H - 9], radius=22, outline=(8, 8, 8), width=2)
    for x, y in [(22, 22), (W - 22, 22), (22, H - 22), (W - 22, H - 22)]:
        screw(d, x, y)

    # thin white rule under the knob row, broken at the Q-Link group gap
    d.line([40, 170, W - 40, 170], fill=(70, 70, 70), width=1)

    # ---- the logo ----------------------------------------------------------------------------
    S = SS
    big = Image.new("L", (W * S, H * S), 0)
    bd = ImageDraw.Draw(big)
    f_logo = font("ariblk.ttf", 150 * S)
    text = "RODENT"
    # tracked lettering
    track = -6 * S
    widths = [bd.textlength(ch, font=f_logo) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = (W * S - total) / 2
    y = 228 * S
    letter_boxes = []
    for ch, w in zip(text, widths):
        bd.text((x, y), ch, font=f_logo, fill=255)
        letter_boxes.append((x, w))
        x += w + track
    # the tail: leaves the foot of the T, sweeps under the word and curls up at the R
    tx = letter_boxes[-1][0] + letter_boxes[-1][1] * 0.55
    ty = y + 176 * S
    pts = []
    p0, p1, p2, p3 = (tx, ty), (tx + 40 * S, ty + 46 * S), (W * S * 0.35, ty + 56 * S), (letter_boxes[0][0] + 10 * S, ty + 14 * S)
    for i in range(121):
        u = i / 120
        bx = (1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u * u * p2[0] + u ** 3 * p3[0]
        by = (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u * u * p2[1] + u ** 3 * p3[1]
        pts.append((bx, by, u))
    for (ax, ay, u), (cx, cy, _) in zip(pts, pts[1:]):
        wdt = max(1, int((13 - 11 * u) * S))
        bd.line([ax, ay, cx, cy], fill=255, width=wdt)
        bd.ellipse([cx - wdt / 2, cy - wdt / 2, cx + wdt / 2, cy + wdt / 2], fill=255)
    # curl at the end of the tail
    cx, cy, _ = pts[-1]
    bd.arc([cx - 26 * S, cy - 40 * S, cx + 14 * S, cy], 90, 300, fill=255, width=3 * S)
    logo = big.resize((W, H), Image.LANCZOS)
    logo = worn_print(logo, amount=0.10)
    img.paste(Image.new("RGB", (W, H), WHITE), (0, 0), logo)

    d = ImageDraw.Draw(img)
    # "D R I V E" in red under the logo, letter-spaced
    f_sub = font("bahnschrift.ttf", 28)
    sub = "D  I  S  T  O  R  T  I  O  N     D  R  I  V  E"
    sw = d.textlength(sub, font=f_sub)
    d.text(((W - sw) / 2, 192), sub, font=f_sub, fill=RED)

    # badge, bottom left (outside the Stomp Q-Link group)
    crate_icon(d, 46, 528, 46, (200, 198, 192))
    d.text((108, 508), "GreasyCratez", font=font("segoescb.ttf", 40), fill=WHITE)
    d.text((112, 566), "CRATE-DUG FILTH  \u2022  MADE FOR MPC", font=font("bahnschrift.ttf", 20), fill=(140, 138, 134))

    # small "IN / OUT" jack legends on the sides, like the real box
    f_j = font("bahnschrift.ttf", 16)
    d.text((W - 52, 300), "IN", font=f_j, fill=(120, 120, 120))
    d.text((22, 300), "OUT", font=f_j, fill=(120, 120, 120))
    return img


# ----------------------------------------------------------------------------------------------
# GUTS page (inside the pedal): the circuit-bent board lives in guts_art.py
# ----------------------------------------------------------------------------------------------
def make_guts_bg():
    sys.path.insert(0, HERE)
    import guts_art
    return guts_art.make_guts_bg()


# ----------------------------------------------------------------------------------------------
# Mock-up preview (approximates what the MPC draws over the background)
# ----------------------------------------------------------------------------------------------
def preview(bg, controls, knob_strip, out):
    img = bg.convert("RGBA")
    d = ImageDraw.Draw(img)
    f_name, f_val = font("bahnschrift.ttf", 24), font("bahnschrift.ttf", 28)
    for (r, c), (kind, name, value, frac) in controls.items():
        x, y = SLOT_X[c], SLOT_Y[r]
        if kind == "knob":
            fi = int(round(frac * 126))
            img.alpha_composite(knob_strip.crop((0, fi * 77, 77, fi * 77 + 77)), (x + 15, y + 15))
            d.text((x + 104, y + 12), name, font=f_name, fill=(150, 150, 150))
            d.text((x + 104, y + 50), value, font=f_val, fill=(255, 255, 255))
        elif kind == "fader":
            d.text((x + 15, y + 8), name, font=f_name, fill=(150, 150, 150))
            d.text((x + 263 - d.textlength(value, font=f_val), y + 6), value, font=f_val, fill=(255, 255, 255))
            d.rounded_rectangle([x + 15, y + 68, x + 263, y + 74], radius=3, fill=(60, 60, 60))
            d.rounded_rectangle([x + 15, y + 68, x + 15 + 248 * frac, y + 74], radius=3, fill=RED)
            d.rounded_rectangle([x + 15 + 248 * frac - 9, y + 54, x + 15 + 248 * frac + 9, y + 90], radius=3, fill=(220, 220, 220))
        elif kind == "toggle":
            d.text((x + 15, y + 12), name, font=f_name, fill=(150, 150, 150))
            d.text((x + 15, y + 52), value, font=f_val, fill=(255, 255, 255))
            d.rounded_rectangle([x + 196, y + 38, x + 260, y + 70], radius=16, fill=RED)
            d.ellipse([x + 230, y + 40, x + 258, y + 68], fill=(230, 230, 230))
        elif kind == "seg":
            d.text((x + 15, y + 8), name, font=f_name, fill=(150, 150, 150))
            n = len(value)
            wseg = {2: 122, 3: 80, 4: 58}[n]
            xs = {2: [15, 141], 3: [15, 99, 183], 4: [15, 77, 139, 201]}[n]
            for k, (lab, sx) in enumerate(zip(value, xs)):
                on = k == frac
                d.rounded_rectangle([x + sx, y + 54, x + sx + wseg, y + 94], radius=5, fill=RED if on else (50, 50, 52))
                tw = d.textlength(lab, font=font("bahnschrift.ttf", 20))
                d.text((x + sx + (wseg - tw) / 2, y + 63), lab, font=font("bahnschrift.ttf", 20), fill=(255, 255, 255))
    full = Image.new("RGBA", (W, 800), (20, 20, 20, 255))
    full.alpha_composite(img, (0, 60))
    dd = ImageDraw.Draw(full)
    dd.text((24, 16), "GreasyCratez  Rodent Drive", font=font("bahnschrift.ttf", 28), fill=(220, 220, 220))
    for k, lab in enumerate(["PEDAL", "GUTS"]):
        dd.rounded_rectangle([24 + k * 200, 708, 204 + k * 200, 780], radius=6, fill=(60, 60, 62))
        dd.text((70 + k * 200, 728), lab, font=font("bahnschrift.ttf", 26), fill=(240, 240, 240))
    full.convert("RGB").save(out)


def main():
    global FONT_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--fonts", default=FONT_DIR)
    a = ap.parse_args()
    FONT_DIR = a.fonts
    os.makedirs(ASSETS, exist_ok=True)

    knob = make_knob()
    knob.save(os.path.join(ASSETS, "knob_rodent.png"), optimize=True)
    pedal = make_pedal_bg()
    pedal.save(os.path.join(ASSETS, "pedal_bg.png"), optimize=True)
    guts = make_guts_bg()
    guts.save(os.path.join(ASSETS, "guts_bg.png"), optimize=True)
    print("wrote", ASSETS)

    if a.preview:
        preview(pedal, {
            (0, 0): ("knob", "Distortion", "50 %", 0.5),
            (0, 1): ("knob", "Filter", "35 %", 0.35),
            (0, 2): ("knob", "Volume", "0.0 dB", 0.75),
            (0, 3): ("fader", "Mix", "100 %", 1.0),
            (3, 3): ("toggle", "Stomp", "On", 1),
        }, knob, os.path.join(PREVIEW, "Rodent Drive - PEDAL.png"))
        preview(guts, {
            (0, 0): ("knob", "Tight", "20 Hz", 0.0),
            (0, 1): ("fader", "Sub Blend", "0 %", 0.0),
            (0, 2): ("knob", "Gate", "Off", 0.0),
            (0, 3): ("knob", "Battery", "100 %", 1.0),
            (3, 0): ("seg", "Clip", ["crisp", "open", "warm", "raw"], 0),
            (3, 1): ("seg", "Op-Amp", ["gritty", "smooth", "glassy"], 0),
        }, knob, os.path.join(PREVIEW, "Rodent Drive - GUTS.png"))
        print("wrote previews to", PREVIEW)


if __name__ == "__main__":
    sys.exit(main())
