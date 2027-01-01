#!/usr/bin/env python3
"""Rodent Drive skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

The GreasyCratez pedal format (Twinz, MoodRing, Vinylz): the pedal drawn upright as it sits on the floor on the left,
and a second panel on the right, both on one screen. Two tabs (function keys) show that screen; each puts the Q-Links
on one of the two panels, one Q-Link column (bank) per vertical strip, read top to bottom.

  PEDAL   the pedal's face: black enclosure, bone print, red accents (the GreasyCratez "true colors", kept clean).
            left    DISTORTION, then the TIGHT mod knob
            middle  FILTER, then the MIX mod knob, the RODENT logo, the LED and the footswitch (STOMP)
            right   VOLUME, then the SUB BLEND mod knob
          The three classic knobs sit across the top as on the pedal; the GreasyCratez mods are the smaller row.
  GUTS    the same screen; the Q-Links drive the board inside the pedal (right panel), the parts you swap:
            left    CLIP: the diode socket D1 D2 (Si / LED / Ge / LIFT)
            middle  OP-AMP: the chip socket U1 (LM308 / OP07 / TL071)
            right   GATE and BATTERY trimmers, and the 9 V battery

One layout table drives both the TUI.json and the preview renders, so the previews show exactly the geometry the MPC
gets (text is approximate: the MPC draws live values in Titillium Web).

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>]
Needs Pillow. Fonts: Barlow Semi Condensed and Sedgwick Ave in tools/fonts/ (SIL Open Font License).
"""
import argparse
import json
import math
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    button_data, knob_overlay_data, overlay_component)

FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")
FONT_MARKER = os.path.join(HERE, "fonts", "SedgwickAve-Regular.ttf")

# ------------------------------------------------------------------------------------------------------------------
# Parameters: a mirror of src/RodentDrive.cpp (checked against build/params.json). Order is permanent.
# ------------------------------------------------------------------------------------------------------------------
PARAMS = ["Volume", "Distortion", "Filter", "Mix", "Clip", "Op-Amp", "Tight", "Sub Blend", "Gate", "Battery", "Stomp"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Clip": ["crisp", "open", "warm", "raw"], "Op-Amp": ["gritty", "smooth", "glassy"]}
BOOLS = ["Stomp"]


def H(name):
    return "Parameter %d" % P[name]


# ------------------------------------------------------------------------------------------------------------------
# Palette: GreasyCratez true colors, done clean (black, bone, red; no texture)
# ------------------------------------------------------------------------------------------------------------------
BONE = (238, 236, 230)
BONE_SOFT = (196, 192, 184)
RED = (226, 38, 43)
RED_DEEP = (150, 18, 24)
BODY_HI = (46, 46, 49)          # black enclosure, light from the top
BODY_LO = (20, 20, 22)
EDGE = (6, 6, 7)
BG_DARK = (12, 12, 13)
CAP_HI, CAP, CAP_LO = (78, 78, 82), (36, 36, 38), (6, 6, 8)      # black knurled knob
PCB_TOP, PCB_BOT = (24, 74, 50), (12, 46, 32)                     # the board inside
PCB_EDGE = (70, 130, 96)
SILK = (232, 238, 230)
COPPER = (206, 168, 84)
W, HT = 1280, 628
SS = 4

# Geometry: two enclosures side by side, three 204 px strips each (the family plan)
FACE_X, PANEL_W, STRIP = 10, 612, 204     # the old upright face (only its Q-Link column list is still used)
MARGIN, GAP = 26, 22                      # wood round the board and the deck; wood between the pedal and the board


def _pedal_right():
    """The pedal's right-most solid pixel on the screen (its side jack), read off the plate."""
    a = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "chassis", "pedal.png")).convert("RGBA").getchannel("A")
    return a.point(lambda v: 255 if v > 200 else 0).getbbox()[2] - 1


GUTS_X, GUTS_Y = _pedal_right() + GAP, MARGIN
GUTS_W, GUTS_H = 1280 - MARGIN - GUTS_X, 628 - 2 * MARGIN
GSTRIP = GUTS_W // 3
KNOB, K1Y = 88, 74              # the three classic knobs
MOD, K2Y = 70, 226              # the GreasyCratez mod knobs
TRIM = 80                       # GUTS trimmers
NAME_DY, PILL_DY, VAL_H = 10, 22, 22
LED, LED_Y = 30, 488
FS, FS_Y = 84, 558
JACK_Y = 470                    # the side jacks, below the logo and clear of the gutter title
GATE_Y, BATT_Y = 98, 264
CARD_W = 176
CLIP_Y0, CLIP_H, CLIP_PITCH = 62, 118, 134
CHIP_Y0, CHIP_H, CHIP_PITCH = 62, 160, 178

CLIP_PARTS = [("Si", "crisp", "classic"), ("LED", "open", "dynamic"), ("Ge", "warm", "soft, fuzzy"), ("LIFT", "raw", "no diodes")]
CHIP_PARTS = [("LM308N", "gritty", "the classic"), ("OP07CP", "smooth", "darker"), ("TL071CP", "glassy", "bright, fast")]


def cx_of(panel_x, col):
    strip = GSTRIP if panel_x == GUTS_X else STRIP
    return panel_x + strip // 2 + strip * col


def font(path, size):
    return ImageFont.truetype(path, size)


def rgba(rgb, a=255):
    return tuple(rgb) + (a,)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def layer(size=(W, HT)):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def tracked(d, xy, text, fnt, fill, track=1.5, anchor="mm", stroke=0):
    """Text with letter spacing. anchor 'mm' = centred on xy, 'lm' = left edge, 'rm' = right edge, 'lt' = top left."""
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    asc, desc = fnt.getmetrics()
    y = xy[1] - (asc + desc) / 2 + desc * 0.35 if anchor[1] == "m" else xy[1]
    for ch, w_ in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)
        x += w_ + track + 2 * stroke
    return total + 2 * stroke * (len(text) - 1)


def rotated_text(text, fnt, fill, track=1.5, pad=4):
    """Text rotated 90 degrees counter-clockwise (reads bottom to top), as an RGBA image."""
    tmp = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widths = [tmp.textlength(ch, font=fnt) for ch in text]
    total = int(sum(widths) + track * (len(text) - 1)) + 2 * pad
    asc, desc = fnt.getmetrics()
    im = Image.new("RGBA", (total, asc + desc + 2 * pad), (0, 0, 0, 0))
    tracked(ImageDraw.Draw(im), (pad, pad), text, fnt, fill, track, anchor="lt")
    return im.rotate(90, expand=True, resample=Image.BICUBIC)


def downsample(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def radial(size, inner, outer, centre=(0.5, 0.5), power=1.0):
    im = Image.new("RGB", (size, size))
    px = im.load()
    cx, cy = centre[0] * size, centre[1] * size
    r = size / 2
    for y in range(size):
        for x in range(size):
            px[x, y] = mix(inner, outer, min(1.0, math.hypot(x - cx, y - cy) / r) ** power)
    return im


def linear(w, h, c1, c2, angle_deg=90):
    """Linear gradient; angle 90 = top to bottom, 0 = left to right."""
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    proj = [x * dx + y * dy for x, y in ((0, 0), (w, 0), (0, h), (w, h))]
    lo, hi = min(proj), max(proj)
    if abs(dx) < 1e-6:
        col = Image.new("RGB", (1, h))
        for y in range(h):
            col.putpixel((0, y), mix(c1, c2, (y * dy - lo) / (hi - lo)))
        return col.resize((w, h))
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = mix(c1, c2, (x * dx + y * dy - lo) / (hi - lo))
    return im


def circle_mask(size, r, cx=None, cy=None):
    m = Image.new("L", (size, size), 0)
    cx = size / 2 if cx is None else cx
    cy = size / 2 if cy is None else cy
    ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    return m


def chrome(big, r, cx, cy, light=(245, 245, 248), dark=(120, 118, 124)):
    lyr = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    lyr.paste(linear(big, big, light, dark, 60), (0, 0), circle_mask(big, r, cx, cy))
    return lyr


def strip_of(images):
    w, h = images[0].size
    s = Image.new("RGBA", (w, h * len(images)), (0, 0, 0, 0))
    for k, im in enumerate(images):
        s.paste(im, (0, k * h))
    return s


# ------------------------------------------------------------------------------------------------------------------
# Hardware pieces
# ------------------------------------------------------------------------------------------------------------------
def knob_strip(size, line_col, frames=127, sweep=300.0):
    """The pedal's knob: a black knurled cylinder seen from above, a coloured line across its top and down its side."""
    big = size * SS
    c, cy = big / 2, big * 0.48
    base = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = layer((big, big))
    ImageDraw.Draw(sh).ellipse([big * 0.05, big * 0.10, big * 0.97, big * 1.0], fill=(0, 0, 0, 170))
    base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(big * 0.035)))
    rim_r = big * 0.465
    base.paste(linear(big, big, mix(CAP_HI, CAP, 0.3), CAP_LO, 60), (0, 0), circle_mask(big, rim_r, c, cy))
    knurl = layer((big, big))
    dk = ImageDraw.Draw(knurl)
    for k in range(72):
        a = 2 * math.pi * k / 72
        r0, r1 = big * 0.372, rim_r * 0.995
        lit = math.cos(a + 2.3)              # light from the top left
        col = (230, 230, 236, int(26 + 46 * max(0.0, lit))) if k % 2 == 0 else (0, 0, 0, 120)
        dk.line([(c + math.cos(a) * r0, cy + math.sin(a) * r0), (c + math.cos(a) * r1, cy + math.sin(a) * r1)],
                fill=col, width=int(SS * 1.6))
    base = Image.alpha_composite(base, knurl)
    d = ImageDraw.Draw(base)
    d.ellipse([c - rim_r, cy - rim_r, c + rim_r, cy + rim_r], outline=rgba(CAP_LO), width=int(SS * 1.2))
    top_r = big * 0.365
    base.paste(radial(big, CAP_HI, CAP, centre=(0.40, 0.36), power=0.85), (0, 0), circle_mask(big, top_r, c, cy))
    d = ImageDraw.Draw(base)
    d.ellipse([c - top_r, cy - top_r, c + top_r, cy + top_r], outline=rgba(CAP_LO, 220), width=int(SS * 1.0))
    hl = layer((big, big))
    ImageDraw.Draw(hl).arc([c - top_r + SS * 3, cy - top_r + SS * 3, c + top_r - SS * 3, cy + top_r - SS * 3], 190, 300,
                           fill=(255, 255, 255, 60), width=SS * 2)
    base = Image.alpha_composite(base, hl)
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    lw = big * 0.06
    for fi in range(frames):
        ang = math.radians(-90 - sweep / 2 + sweep * fi / (frames - 1))
        im = base.copy()
        dd = ImageDraw.Draw(im)
        p0 = (c + math.cos(ang) * top_r * 0.10, cy + math.sin(ang) * top_r * 0.10)
        p1 = (c + math.cos(ang) * top_r * 0.98, cy + math.sin(ang) * top_r * 0.98)
        p2 = (c + math.cos(ang) * rim_r * 0.99, cy + math.sin(ang) * rim_r * 0.99)
        dd.line([p0, p1], fill=rgba(line_col), width=int(lw))
        dd.line([p1, p2], fill=rgba(mix(line_col, (0, 0, 0), 0.35)), width=int(lw * 0.9))   # down the side
        dd.ellipse([p0[0] - lw / 2, p0[1] - lw / 2, p0[0] + lw / 2, p0[1] + lw / 2], fill=rgba(line_col))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def trimmer_strip(size, frames=127, sweep=270.0):
    """A blue cermet trimmer from above: square body, round rotor with a slot."""
    big = size * SS
    c = big / 2
    base = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = layer((big, big))
    ImageDraw.Draw(sh).rounded_rectangle([big * 0.12, big * 0.15, big * 0.94, big * 0.96], radius=big * 0.06, fill=(0, 0, 0, 150))
    base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(big * 0.03)))
    m = Image.new("L", (big, big), 0)
    ImageDraw.Draw(m).rounded_rectangle([big * 0.09, big * 0.09, big * 0.91, big * 0.91], radius=big * 0.07, fill=255)
    base.paste(linear(big, big, (66, 120, 210), (24, 56, 140), 70), (0, 0), m)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([big * 0.09, big * 0.09, big * 0.91, big * 0.91], radius=big * 0.07, outline=(14, 30, 80, 255), width=SS * 2)
    base = Image.alpha_composite(base, chrome(big, big * 0.30, c, c, (250, 236, 200), (150, 120, 70)))
    d = ImageDraw.Draw(base)
    d.ellipse([c - big * 0.30, c - big * 0.30, c + big * 0.30, c + big * 0.30], outline=(110, 86, 46, 255), width=SS * 2)
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    for fi in range(frames):
        ang = math.radians(-90 - sweep / 2 + sweep * fi / (frames - 1))
        im = base.copy()
        dd = ImageDraw.Draw(im)
        dx, dy = math.cos(ang), math.sin(ang)
        r = big * 0.24
        dd.line([(c - dx * r, c - dy * r), (c + dx * r, c + dy * r)], fill=(70, 52, 24, 255), width=int(big * 0.07))
        dd.ellipse([c + dx * r * 0.7 - big * 0.035, c + dy * r * 0.7 - big * 0.035, c + dx * r * 0.7 + big * 0.035,
                    c + dy * r * 0.7 + big * 0.035], fill=(255, 250, 236, 255))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def stomp(size, pressed=False):
    """3PDT footswitch from above: dark nut, chrome ring, domed chrome cap."""
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = layer((big, big))
    ImageDraw.Draw(sh).ellipse([big * 0.04, big * 0.08, big * 0.98, big * 1.0], fill=(0, 0, 0, 170))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(big * 0.03)))
    d = ImageDraw.Draw(im)
    d.ellipse([big * 0.03, big * 0.03, big * 0.97, big * 0.97], fill=(28, 26, 30, 255))
    im = Image.alpha_composite(im, chrome(big, big * 0.40, c, c, (238, 238, 242), (96, 94, 102)))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.40, c - big * 0.40, c + big * 0.40, c + big * 0.40], outline=(70, 68, 76, 255), width=SS)
    capr = big * (0.27 if not pressed else 0.255)
    im = Image.alpha_composite(im, chrome(big, capr, c, c + (SS * 2 if pressed else 0), (252, 252, 254), (140, 138, 146)))
    d = ImageDraw.Draw(im)
    for k, a in enumerate((0.22, 0.16)):
        d.ellipse([c - big * a, c - big * a, c + big * a, c + big * a], outline=(150, 148, 156, 160 - 40 * k), width=SS)
    d.ellipse([c - big * 0.15, c - big * 0.20, c - big * 0.02, c - big * 0.10], fill=(255, 255, 255, 170))
    return downsample(im, size, size)


def led_img(size, col):
    """LED: chrome bezel and a lens (None = dark)."""
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    if col:
        glow = layer((big, big))
        ImageDraw.Draw(glow).ellipse([c - big * 0.48, c - big * 0.48, c + big * 0.48, c + big * 0.48], fill=rgba(col, 150))
        im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(big * 0.10)))
    im = Image.alpha_composite(im, chrome(big, big * 0.27, c, c, (240, 240, 244), (100, 98, 106)))
    d = ImageDraw.Draw(im)
    d.ellipse([c - big * 0.17, c - big * 0.17, c + big * 0.17, c + big * 0.17], fill=rgba(col if col else (70, 20, 22)))
    if col:
        d.ellipse([c - big * 0.09, c - big * 0.09, c + big * 0.09, c + big * 0.09], fill=rgba(mix(col, (255, 255, 255), 0.6)))
    d.ellipse([c - big * 0.10, c - big * 0.13, c - big * 0.01, c - big * 0.06], fill=(255, 255, 255, 150))
    return downsample(im, size, size)


# --- parts on the GUTS cards (drawn at SS scale into a card) --------------------------------------------------------
def draw_glass_diode(d, cx, cy, s, body, band):
    """An axial glass diode lying left to right, centred on (cx, cy); s = SS."""
    d.line([(cx - 44 * s, cy), (cx + 44 * s, cy)], fill=(190, 190, 196, 255), width=int(2.2 * s))
    d.rounded_rectangle([cx - 17 * s, cy - 6 * s, cx + 17 * s, cy + 6 * s], radius=6 * s, fill=rgba(body))
    d.rectangle([cx + 7 * s, cy - 6 * s, cx + 11 * s, cy + 6 * s], fill=rgba(band))
    d.line([(cx - 12 * s, cy - 3 * s), (cx + 2 * s, cy - 3 * s)], fill=(255, 255, 255, 110), width=int(1.6 * s))


def draw_led_part(d, cx, cy, s, on):
    """A 5 mm red LED seen from above."""
    col = (230, 40, 40) if on else (176, 30, 34)
    d.ellipse([cx - 12 * s, cy - 12 * s, cx + 12 * s, cy + 12 * s], fill=rgba(mix(col, (0, 0, 0), 0.35)))
    d.ellipse([cx - 10 * s, cy - 10 * s, cx + 10 * s, cy + 10 * s], fill=rgba(col))
    d.ellipse([cx - 6 * s, cy - 7 * s, cx - 1 * s, cy - 2 * s], fill=(255, 220, 220, 200))


def draw_dip_chip(d, cx, cy, s, marking, fnt, text_col):
    """An 8-pin DIP chip seen from above, legs out to the sides of its long edges (top and bottom)."""
    bw, bh = 104, 44
    for k in range(4):
        x = cx - bw * s / 2 + (14 + k * 25) * s
        for sgn in (-1, 1):
            y0 = cy + sgn * (bh / 2) * s
            d.rectangle([x - 4 * s, min(y0, y0 + sgn * 12 * s), x + 4 * s, max(y0, y0 + sgn * 12 * s)], fill=(200, 200, 206, 255))
    d.rounded_rectangle([cx - bw * s / 2, cy - bh * s / 2, cx + bw * s / 2, cy + bh * s / 2], radius=3 * s, fill=(26, 26, 28, 255),
                        outline=(70, 70, 74, 255), width=s)
    d.pieslice([cx - bw * s / 2 - 7 * s, cy - 7 * s, cx - bw * s / 2 + 7 * s, cy + 7 * s], 270, 90, fill=(60, 60, 64, 255))
    d.ellipse([cx - bw * s / 2 + 12 * s, cy + 8 * s, cx - bw * s / 2 + 18 * s, cy + 14 * s], fill=(60, 60, 64, 255))
    tracked(d, (cx + 4 * s, cy), marking, fnt, text_col, track=s * 0.8)


def card_frame(d, w, h, on, s):
    r = 14 * s
    if on:
        d.rounded_rectangle([s, s, w * s - s, h * s - s], radius=r, fill=rgba(RED, 240), outline=rgba(mix(RED, BONE, 0.4)), width=int(s * 2))
    else:
        d.rounded_rectangle([s, s, w * s - s, h * s - s], radius=r, fill=(0, 0, 0, 70), outline=rgba(SILK, 120), width=int(s * 2))


def clip_card(k, on, w=CARD_W, h=CLIP_H):
    """A diode socket option: the part pair drawn, its name and what it sounds like."""
    s = SS
    big = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    card_frame(d, w, h, on, s)
    part, word, note = CLIP_PARTS[k]
    cx = w * s / 2
    if part == "Si":
        for y in (22, 44):
            draw_glass_diode(d, cx, y * s, s, (236, 120, 52), (30, 20, 16))
    elif part == "Ge":
        for y in (22, 44):
            draw_glass_diode(d, cx, y * s, s, (214, 196, 140), (40, 40, 40))
    elif part == "LED":
        for x in (-22, 22):
            draw_led_part(d, cx + x * s, 33 * s, s, on)
    else:   # LIFT: empty pads, the legs pulled out
        for x in (-30, 30):
            for y in (22, 44):
                d.ellipse([cx + (x - 5) * s, (y - 5) * s, cx + (x + 5) * s, (y + 5) * s], outline=rgba(SILK, 200), width=int(1.8 * s))
        d.line([(cx - 12 * s, 21 * s), (cx + 12 * s, 45 * s)], fill=rgba(SILK, 220), width=int(2.4 * s))
        d.line([(cx + 12 * s, 21 * s), (cx - 12 * s, 45 * s)], fill=rgba(SILK, 220), width=int(2.4 * s))
    fg = BONE
    sub = rgba(BONE, 225) if on else rgba(SILK, 170)
    tracked(d, (cx, 78 * s), "%s  -  %s" % (part, word.upper()), font(FONT_SEMI, 21 * s), rgba(fg), track=s * 1.5)
    tracked(d, (cx, 100 * s), note, font(FONT_MED, 14 * s), sub, track=s * 0.8)
    return downsample(big, w, h)


def chip_card(k, on, w=CARD_W, h=CHIP_H):
    """An op-amp option: the chip in its socket, the sound word, a note."""
    s = SS
    big = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    card_frame(d, w, h, on, s)
    marking, word, note = CHIP_PARTS[k]
    cx = w * s / 2
    # the socket under the chip
    d.rounded_rectangle([cx - 62 * s, 24 * s, cx + 62 * s, 88 * s], radius=4 * s, fill=(10, 10, 12, 160),
                        outline=rgba(SILK, 90), width=s)
    draw_dip_chip(d, cx, 56 * s, s, marking, font(FONT_SEMI, 15 * s), (214, 214, 220, 255))
    sub = rgba(BONE, 225) if on else rgba(SILK, 170)
    tracked(d, (cx, 114 * s), word.upper(), font(FONT_SEMI, 23 * s), rgba(BONE), track=s * 2.5)
    tracked(d, (cx, 138 * s), note, font(FONT_MED, 14 * s), sub, track=s * 0.8)
    return downsample(big, w, h)


# ------------------------------------------------------------------------------------------------------------------
# Backgrounds
# ------------------------------------------------------------------------------------------------------------------
def enclosure(im, x0, y0, w, h, top, bot, outline, radius=30, shadow=True):
    sh = layer(im.size)
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 3, y0 + 6, x0 + w + 3, y0 + h + 6], radius=radius, fill=(0, 0, 0, 150))
    if shadow:
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    body = linear(w, h, top, bot, 90).convert("RGBA")
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    im.paste(body, (x0, y0), m)
    ln = layer(im.size)
    d = ImageDraw.Draw(ln)
    d.rounded_rectangle([x0, y0, x0 + w - 1, y0 + h - 1], radius=radius, outline=rgba(outline, 230), width=2)
    d.rounded_rectangle([x0 + 3, y0 + 3, x0 + w - 4, y0 + h - 4], radius=radius - 3, outline=(255, 255, 255, 30), width=1)
    im.alpha_composite(ln)


def side_jack(im, x, y, left):
    """A jack nut sticking out of the enclosure's side."""
    d = ImageDraw.Draw(im)
    x0, x1 = (x - 12, x + 2) if left else (x - 2, x + 12)
    d.rounded_rectangle([x0, y - 22, x1, y + 22], radius=3, fill=(150, 150, 156, 255), outline=(70, 70, 76, 255))
    d.line([(x0 + 3, y - 18), (x0 + 3, y + 18)], fill=(220, 220, 226, 255), width=2)


_GREASY = None


def greasy_alpha(w=None, h=None):
    """The Greasy.wtf logo (dripping Greasy script and the .wtf crate) as an L mask, w pixels wide or h tall. It comes
    from greasy_wtf.png beside this file, so the panel shows through the crate's lattice."""
    global _GREASY
    if _GREASY is None:
        _GREASY = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "greasy_wtf.png")).convert("L")
    if h is None:
        h = w * _GREASY.height / _GREASY.width
    h = max(1, int(round(h)))
    w = max(1, int(round(_GREASY.width * h / _GREASY.height)))
    return _GREASY.resize((w, h), Image.LANCZOS)


def greasy_mark(im, x, y, h, col, a=255, anchor="lt"):
    """Our mark, the Greasy.wtf logo, h pixels tall in one ink col, laid on im (RGB or RGBA). anchor is two letters,
    l/m/r then t/m/b, for the point x, y. Returns the box it took (x0, y0, w, h)."""
    m = greasy_alpha(h=h)
    w, h = m.size
    if a < 255:
        m = m.point(lambda v: v * a // 255)
    x0 = int(round(x - {"l": 0, "m": w / 2, "r": w}[anchor[0]]))
    y0 = int(round(y - {"t": 0, "m": h / 2, "b": h}[anchor[1]]))
    if im.mode == "RGBA":
        lay = Image.new("RGBA", (w, h), tuple(col[:3]) + (0,))
        lay.putalpha(m)
        im.alpha_composite(lay, (x0, y0))
    else:
        im.paste(tuple(col[:3]), (x0, y0, x0 + w, y0 + h), m)
    return x0, y0, w, h


def draw_logo(im, cx, cy):
    """RODENT in heavy bone letters with a rat tail curling out under the word; red caption above."""
    big = layer((560 * SS, 170 * SS))
    d = ImageDraw.Draw(big)
    f = font(FONT_SEMI, 112 * SS)
    tw = tracked(d, (280 * SS, 70 * SS), "RODENT", f, rgba(BONE), track=SS * 5, stroke=int(2.6 * SS))
    # the tail: out from under the T, sagging left under the word, ending in a small curl past the R
    x_end, x_start = 280 * SS + tw / 2 - 30 * SS, 280 * SS - tw / 2 - 6 * SS
    pts = []
    for i in range(81):
        t = i / 80
        x = x_end + (x_start - x_end) * t
        y = 124 * SS + math.sin(t * math.pi * 0.7) * 20 * SS
        pts.append((x, y))
    for i in range(len(pts) - 1):
        wdt = int(SS * (7.0 - 5.0 * i / len(pts)))
        d.line([pts[i], pts[i + 1]], fill=rgba(BONE), width=wdt)
    ex, ey = pts[-1]
    d.arc([ex - 11 * SS, ey - 22 * SS, ex + 11 * SS, ey], 90, 340, fill=rgba(BONE), width=int(2.2 * SS))   # curls up
    small = downsample(big, 560, 170)
    im.alpha_composite(small, (int(cx - 280), int(cy - 78)))


def draw_face(im):
    side_jack(im, FACE_X, JACK_Y, True)
    side_jack(im, FACE_X + PANEL_W, JACK_Y, False)
    enclosure(im, FACE_X, 8, PANEL_W, HT - 16, BODY_HI, BODY_LO, EDGE)
    ink = layer()
    d = ImageDraw.Draw(ink)
    lab = font(FONT_SEMI, 21)
    for c, n in enumerate(("DISTORTION", "FILTER", "VOLUME")):
        tracked(d, (cx_of(FACE_X, c), K1Y + KNOB // 2 + NAME_DY), n, lab, rgba(BONE), track=2.5)
    labm = font(FONT_SEMI, 16)
    for c, n in enumerate(("TIGHT", "MIX", "SUB BLEND")):
        tracked(d, (cx_of(FACE_X, c), K2Y + MOD // 2 + NAME_DY), n, labm, rgba(BONE_SOFT), track=2)
    # a hairline and a small red caption between the classic knobs and the mods
    y = (K1Y + KNOB // 2 + PILL_DY + VAL_H + K2Y - MOD // 2) // 2 + 1
    for x0, x1 in ((FACE_X + 40, FACE_X + PANEL_W // 2 - 40), (FACE_X + PANEL_W // 2 + 40, FACE_X + PANEL_W - 40)):
        d.line([(x0, y), (x1, y)], fill=rgba(BONE, 40), width=1)
    tracked(d, (FACE_X + PANEL_W // 2, y), "+ MODS", font(FONT_SEMI, 12), rgba(RED), track=3)
    # jack labels, the caption over the logo
    tiny = font(FONT_SEMI, 12)
    tracked(d, (FACE_X + 22, JACK_Y), "OUT", tiny, rgba(BONE_SOFT), track=2, anchor="lm")
    tracked(d, (FACE_X + PANEL_W - 22, JACK_Y), "IN", tiny, rgba(BONE_SOFT), track=2, anchor="rm")
    mid = cx_of(FACE_X, 1)
    tracked(d, (mid, 336), "DISTORTION  DRIVE", font(FONT_SEMI, 17), rgba(RED), track=7)
    im.alpha_composite(ink)
    draw_logo(im, mid, 402)
    ink = layer()
    d = ImageDraw.Draw(ink)
    # the signature (bottom left) and the small print (bottom right)
    lx = cx_of(FACE_X, 0)
    greasy_mark(ink, lx - 76, FS_Y - 8, 32, BONE, anchor="lm")
    tracked(d, (lx - 74, FS_Y + 21), "CRATE-DUG FILTH", font(FONT_SEMI, 11), rgba(BONE_SOFT), track=2, anchor="lm")
    rx = cx_of(FACE_X, 2)
    tracked(d, (rx, FS_Y - 8), "TRUE BYPASS", font(FONT_SEMI, 12), rgba(BONE_SOFT), track=3)
    tracked(d, (rx, FS_Y + 12), "9V  DC", font(FONT_SEMI, 12), rgba(BONE_SOFT), track=3)
    tracked(d, (mid + 26, LED_Y), "ON", tiny, rgba(BONE_SOFT), track=2, anchor="lm")
    im.alpha_composite(ink)


def draw_battery(d, x, y, w, h):
    """A 9 V battery lying on the board (red and black, snap at the left)."""
    d.rounded_rectangle([x + 4, y + 6, x + w + 4, y + h + 6], radius=8, fill=(0, 0, 0, 110))
    d.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=(22, 22, 24, 255), outline=(70, 70, 74, 255), width=2)
    d.rectangle([x + 2, y + 2, x + int(w * 0.34), y + h - 2], fill=rgba(RED))
    d.rectangle([x + int(w * 0.34) - 6, y + 2, x + int(w * 0.34), y + h - 2], fill=rgba(RED_DEEP))
    for k, yy in enumerate((y + h * 0.28, y + h * 0.62)):
        d.rounded_rectangle([x - 14, yy - 7, x, yy + 7], radius=3, fill=(176, 176, 182, 255), outline=(90, 90, 96, 255))
    tracked(d, (x + w * 0.67, y + h / 2), "9V", font(FONT_SEMI, 38), rgba(BONE), track=1)


def trace(d, pts, width=4, alpha=150):
    d.line(pts, fill=rgba(COPPER, alpha), width=width, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=rgba(COPPER, alpha + 40))
        d.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=rgba(PCB_BOT))


def draw_guts(im, active):
    enclosure(im, GUTS_X, GUTS_Y, GUTS_W, GUTS_H, PCB_TOP, PCB_BOT, PCB_EDGE, radius=16, shadow=False)
    ink = layer()
    d = ImageDraw.Draw(ink)
    # the title down the board's left edge (reads bottom to top)
    title = rotated_text("INSIDE  +  GUTS", font(FONT_SEMI, 17), rgba(BONE if active else (150, 150, 150)), track=4)
    ink.alpha_composite(title, (GUTS_X + 13 - title.width // 2, HT // 2 - title.height // 2))
    d = ImageDraw.Draw(ink)
    # mounting holes
    for x, y in ((GUTS_X + 20, GUTS_Y + 18), (GUTS_X + GUTS_W - 20, GUTS_Y + 18), (GUTS_X + 20, HT - GUTS_Y - 18),
                 (GUTS_X + GUTS_W - 20, HT - GUTS_Y - 18)):
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=rgba(COPPER, 220))
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=rgba(BG_DARK))
    # a few quiet traces between the sockets, in the gaps between the strips
    for c in (1, 2):
        x = GUTS_X + GSTRIP * c
        trace(d, [(x - 4, 82), (x - 4, 160), (x + 4, 170), (x + 4, 300)])
        trace(d, [(x + 2, 360), (x + 2, 470), (x - 6, 480), (x - 6, 560)])
    # silkscreen headers
    silk = font(FONT_SEMI, 15)
    tracked(d, (cx_of(GUTS_X, 0), 44), "D1  D2   CLIP", silk, rgba(SILK), track=2.5)
    tracked(d, (cx_of(GUTS_X, 1), 44), "U1   OP-AMP", silk, rgba(SILK), track=2.5)
    rx = cx_of(GUTS_X, 2)
    for y, n in ((GATE_Y, "GATE"), (BATT_Y, "BATTERY")):
        tracked(d, (rx, y + TRIM // 2 + NAME_DY), n, font(FONT_SEMI, 18), rgba(SILK), track=2.5)
    tracked(d, (rx, GATE_Y - TRIM // 2 - 14), "R4  TRIM", font(FONT_SEMI, 12), rgba(SILK, 170), track=2)
    tracked(d, (rx, BATT_Y - TRIM // 2 - 12), "SAG", font(FONT_SEMI, 12), rgba(SILK, 170), track=2)
    # the battery the BATTERY trimmer drains, and the board's legend
    draw_battery(d, rx - 64, 398, 136, 70)
    tracked(d, (rx, 482), "BATT  (SAG)", font(FONT_SEMI, 12), rgba(SILK, 190), track=2)
    d.text((rx - 70, 364), "let it die", font=font(FONT_MARKER, 20), fill=rgba(BONE))
    tracked(d, (rx, 516), "RODENT DRIVE", font(FONT_SEMI, 15), rgba(SILK), track=2)
    tracked(d, (rx, 535), "REV GC-1  + MODS", font(FONT_SEMI, 12), rgba(SILK, 190), track=2)
    # the warranty sticker
    sx, sy = rx - 58, 549
    d.rounded_rectangle([sx, sy, sx + 116, sy + 34], radius=4, fill=(236, 232, 224, 255), outline=rgba(RED), width=2)
    tracked(d, (sx + 58, sy + 11), "WARRANTY", font(FONT_SEMI, 10), rgba(RED_DEEP), track=1.5)
    tracked(d, (sx + 58, sy + 24), "VOID IF BENT", font(FONT_SEMI, 13), rgba(RED), track=1.5)
    im.alpha_composite(ink)


def draw_screen(active_guts):
    im = Image.new("RGBA", (W, HT), rgba(BG_DARK))
    im.alpha_composite(linear(W, HT, (26, 26, 28), (8, 8, 9), 90).convert("RGBA"))
    draw_face(im)
    draw_guts(im, active_guts)
    return im


# ------------------------------------------------------------------------------------------------------------------
# Layout table: every live control, shared by TUI.json and the previews
# ------------------------------------------------------------------------------------------------------------------
def face_widgets():
    wg = []
    for c, p in enumerate(("Distortion", "Filter", "Volume")):
        wg.append(dict(kind="knob", param=p, cx=cx_of(FACE_X, c), cy=K1Y, size=KNOB, strip="knob_big.png", pill=PILL_DY))
    for c, p in enumerate(("Tight", "Mix", "Sub Blend")):
        wg.append(dict(kind="knob", param=p, cx=cx_of(FACE_X, c), cy=K2Y, size=MOD, strip="knob_mod.png", pill=PILL_DY))
    mid = cx_of(FACE_X, 1)
    wg.append(dict(kind="led", param="Stomp", cx=mid, cy=LED_Y, size=LED, strip="led.png", frames=2))
    wg.append(dict(kind="stomp", param="Stomp", cx=mid, cy=FS_Y, size=FS))
    return wg


def guts_widgets():
    wg = []
    x0 = cx_of(GUTS_X, 0) - CARD_W // 2
    for k in range(4):
        wg.append(dict(kind="radio", param="Clip", idx=k, n=4, x=x0, y=CLIP_Y0 + k * CLIP_PITCH, w=CARD_W, h=CLIP_H,
                       img="clip_%d" % k))
    x1 = cx_of(GUTS_X, 1) - CARD_W // 2
    for k in range(3):
        wg.append(dict(kind="radio", param="Op-Amp", idx=k, n=3, x=x1, y=CHIP_Y0 + k * CHIP_PITCH, w=CARD_W, h=CHIP_H,
                       img="chip_%d" % k))
    rx = cx_of(GUTS_X, 2)
    wg.append(dict(kind="knob", param="Gate", cx=rx, cy=GATE_Y, size=TRIM, strip="trim.png", pill=PILL_DY))
    wg.append(dict(kind="knob", param="Battery", cx=rx, cy=BATT_Y, size=TRIM, strip="trim.png", pill=PILL_DY))
    return wg


def screen_widgets():
    return face_widgets() + guts_widgets()


# Q-Link banks: one column of the screen each, top to bottom (house rule since 2026-12-05)
FACE_COLS = [["Distortion", "Tight"], ["Filter", "Mix", "Stomp"], ["Volume", "Sub Blend"]]
GUTS_COLS = [["Clip"], ["Op-Amp"], ["Gate", "Battery"]]
PROGRAM_COLS = [["Distortion", "Tight", "Clip", "Gate"], ["Filter", "Mix", "Op-Amp", "Battery"], ["Volume", "Sub Blend", "Stomp"]]


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
FONT_NAME = "Titillium Web"


def value_label(colour, height):
    return Obj([("version", 1),
                ("textStyle", obj(("version", 1),
                                  ("font", obj(("version", 1), ("name", FONT_NAME), ("style", "SemiBold"), ("height", float(height)))),
                                  ("colour", colour), ("justification", "horizontallyCentred verticallyCentred"),
                                  ("case", "Original"))),
                ("type", "Value"), ("handleName", "Data")])


def focus_child(w, h):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "18ffffff"), ("outlineColour", "ffffffff"),
                                       ("backgroundInset", 2.0), ("outlineThickness", 1.0)),
                 "0 0 %d %d" % (w, h), "No", "Show", "WhenFocussed")


def knob_acts():
    return [action("Mouse Down", "Q-Link", "Data", ""), action("Double Click", "Show Overlay", "Data", "knob overlay"),
            action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]


def cell_name(wd):
    return "knob_%s_%d_%d" % (wd["strip"].split(".")[0], wd["size"], wd["pill"])


def cell_size(wd):
    return max(wd["size"] + 40, 140), wd["size"] + wd["pill"] + VAL_H


def knob_cell_def(wd, vcol):
    w, h = cell_size(wd)
    size = wd["size"]
    kx = (w - size) // 2
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(wd["strip"], 127), "%d 0 %d %d" % (kx, size, size), "No", "Show", "Always"),
                entry("value", "Label", value_label(argb(vcol), 20.0), "%d %d %d %d" % ((w - 96) // 2, size + wd["pill"] - 1, 96, VAL_H),
                      "No", "Show", "Always")]
    return component_definition(knob_acts(), children, "00000000")


def children_for(widgets):
    ch = []
    for wd in widgets:
        p = wd["param"]
        remap = [("Data", H(p))]
        k = wd["kind"]
        if k == "knob":
            cw, chh = cell_size(wd)
            ch.append(entry(p, cell_name(wd), obj(("version", 1), ("handleName", "Data")),
                            "%d %d %d %d" % (wd["cx"] - cw // 2, wd["cy"] - wd["size"] // 2, cw, chh), "Yes", "Hide", "Always", remap=remap))
        elif k == "radio":
            ch.append(entry("%s %d" % (p, wd["idx"]), "Button", button_data(wd["img"] + "_on.png", wd["img"] + "_off.png", wd["idx"], wd["n"]),
                            "%d %d %d %d" % (wd["x"], wd["y"], wd["w"], wd["h"]), "No", "Hide", "Always", remap=remap))
        elif k == "stomp":
            s = wd["size"]
            ch.append(entry(p, "Button", button_data("stomp_on.png", "stomp_off.png", 1, 1),
                            "%d %d %d %d" % (wd["cx"] - s // 2, wd["cy"] - s // 2, s, s), "No", "Hide", "Always", remap=remap))
        elif k == "led":
            s = wd["size"]
            strip = obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", wd["strip"]),
                        ("numFrames", wd["frames"]), ("handleName", "Data"))
            ch.append(entry(p + " led", "Image", strip, "%d %d %d %d" % (wd["cx"] - s // 2, wd["cy"] - s // 2, s, s),
                            "No", "Hide", "Always", remap=remap))
    return ch


def boxes(widgets):
    out = []
    for wd in widgets:
        k = wd["kind"]
        if k == "knob":
            cw, chh = cell_size(wd)
            out.append((wd["param"], k, wd["cx"] - cw // 2, wd["cy"] - wd["size"] // 2, cw, chh))
        elif k == "radio":
            out.append((wd["param"], k, wd["x"], wd["y"], wd["w"], wd["h"]))
        elif k in ("stomp", "led"):
            s = wd["size"]
            out.append((wd["param"], k, wd["cx"] - s // 2, wd["cy"] - s // 2, s, s))
    return out


def column_qrects(panel_x, cols, widgets, gap=10, width=196):
    """One tall frame per column: the strip's width, fitted top and bottom around that column's controls."""
    bx = boxes(widgets)
    rects = []
    for c, params in enumerate(cols):
        ys = [(y, y + h) for (p, k, x, y, w, h) in bx if p in params]
        top, bot = min(a for a, _ in ys) - gap, max(b for _, b in ys) + gap
        cx = cx_of(panel_x, c)
        rects.append("%d %d %d %d" % (cx - width // 2, max(0, top), width, min(HT, bot) - max(0, top)))
    return rects


FACE_QRECTS = column_qrects(FACE_X, FACE_COLS, face_widgets())
GUTS_QRECTS = column_qrects(GUTS_X, GUTS_COLS, guts_widgets(), width=CARD_W + 16)


def build_tui(cell_defs):
    defs = list(cell_defs.items())
    bgc = argb(BG_DARK)
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc)))
    tabs = []
    for name, fk, bg, rects in (("PEDAL", 0, "bg_pedal.png", FACE_QRECTS), ("GUTS", 1, "bg_guts.png", GUTS_QRECTS)):
        tabs.append(obj(("version", 1), ("tabName", name), ("fnKeyIndex", fk), ("fnKeySubIndex", 0),
                        ("componentDefinition", component_definition([], children_for(screen_widgets()), bgc, bg_image=bg)),
                        ("qlinkBoundsData", rects)))
    replacements = [obj(("key", H(n)), ("value", list(ch))) for n, ch in CHOICES.items()]
    replacements += [obj(("key", H(n)), ("value", ["Off", "On"])) for n in BOOLS]
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


def qmap_cols(cols):
    """Column banks: column c, top to bottom, is Q-Links 13+c, 9+c, 5+c, 1+c (the Key 61's four knobs per bank)."""
    m = {}
    for c, params in enumerate(cols):
        for r, p in enumerate(params):
            m[13 + c - 4 * r] = P[p]
    return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))


def build_qlinks():
    entries = [obj(("Tab", 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap_cols(FACE_COLS))),
               obj(("Tab", 2), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap_cols(GUTS_COLS)))]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))),
               ("Program Mode Q-Links", qmap_cols(PROGRAM_COLS)))


# ------------------------------------------------------------------------------------------------------------------
# Layout check: nothing off the page, no overlaps, every control inside its own frame and no frame cutting another
# ------------------------------------------------------------------------------------------------------------------
def check_layout():
    errors = []
    seen = set()
    for cols in (FACE_COLS, GUTS_COLS):
        for col in cols:
            for p in col:
                if p in seen:
                    errors.append("%s is in two Q-Link columns" % p)
                seen.add(p)
    missing = [p for p in PARAMS if p not in seen]
    if missing:
        errors.append("not on a Q-Link: %s" % ", ".join(missing))
    bx = boxes(guts_widgets())
    for (p, k, x, y, w, h) in bx:
        if x < 0 or y < 0 or x + w > W or y + h > HT:
            errors.append("%s (%s) is off the page" % (p, k))
    for i in range(len(bx)):
        for j in range(i + 1, len(bx)):
            a, b = bx[i], bx[j]
            if a[2] < b[2] + b[4] and b[2] < a[2] + a[4] and a[3] < b[3] + b[5] and b[3] < a[3] + a[5]:
                errors.append("%s (%s) overlaps %s (%s)" % (a[0], a[1], b[0], b[1]))
    for name, rects, cols in (("GUTS", GUTS_QRECTS, GUTS_COLS),):
        for rect, col in zip(rects, cols):
            rx, ry, rw, rh = map(int, rect.split())
            for (p, k, x, y, w, h) in bx:
                inside = rx <= x and x + w <= rx + rw and ry <= y and y + h <= ry + rh
                touches = x < rx + rw and rx < x + w and y < ry + rh and ry < y + h
                if p in col and not inside:
                    errors.append("%s: %s (%s) is not inside its Q-Link frame" % (name, p, k))
                if p not in col and touches:
                    errors.append("%s: the Q-Link frame of %s cuts %s (%s)" % (name, col[0], p, k))
    if errors:
        sys.exit("make_skin: layout check failed:\n  " + "\n  ".join(errors))


# ------------------------------------------------------------------------------------------------------------------
# Previews (the "Classic Rodent" program)
# ------------------------------------------------------------------------------------------------------------------
DEMO_NORM = {"Volume": 0.75, "Distortion": 0.5, "Filter": 0.35, "Mix": 1.0, "Clip": 0, "Op-Amp": 0, "Tight": 0.0,
             "Sub Blend": 0.0, "Gate": 0.0, "Battery": 1.0, "Stomp": 1}
DEMO_TEXT = {"Volume": "0.0 dB", "Distortion": "50 %", "Filter": "35 %", "Mix": "100 %", "Tight": "20 Hz",
             "Sub Blend": "0 %", "Gate": "Off", "Battery": "100 %"}


def frame(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))


def render_preview(bg, widgets, assets, qrects=()):
    im = bg.copy().convert("RGBA")
    ov = layer()
    d = ImageDraw.Draw(ov)
    vf = font(FONT_SEMI, 17)
    for wd in widgets:
        p, k = wd["param"], wd["kind"]
        if k == "knob":
            s = wd["size"]
            im.alpha_composite(frame(assets[wd["strip"]], int(round(DEMO_NORM[p] * 126)), 127), (wd["cx"] - s // 2, wd["cy"] - s // 2))
            tracked(d, (wd["cx"], wd["cy"] - s // 2 + s + wd["pill"] + VAL_H / 2), DEMO_TEXT[p], vf, rgba(BONE), track=0.5)
        elif k == "radio":
            on = DEMO_NORM[p] == wd["idx"]
            im.alpha_composite(assets[wd["img"] + ("_on.png" if on else "_off.png")], (wd["x"], wd["y"]))
        elif k == "stomp":
            s = wd["size"]
            im.alpha_composite(assets["stomp_on.png" if DEMO_NORM[p] else "stomp_off.png"], (wd["cx"] - s // 2, wd["cy"] - s // 2))
        elif k == "led":
            s = wd["size"]
            im.alpha_composite(frame(assets[wd["strip"]], int(DEMO_NORM[p]), wd["frames"]), (wd["cx"] - s // 2, wd["cy"] - s // 2))
    for qr in qrects:
        x, y, w, h = map(int, qr.split())
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    im.alpha_composite(ov)
    return im


# ------------------------------------------------------------------------------------------------------------------
def check_params(params_json):
    with open(params_json, encoding="utf-8") as f:
        params = json.load(f)["params"]
    names = [p["name"] for p in params]
    if names != PARAMS:
        for i, (a, b) in enumerate(zip(names, PARAMS)):
            if a != b:
                sys.exit('make_skin: parameter %d is "%s", the skin expects "%s"' % (i, a, b))
        sys.exit("make_skin: the plugin has %d parameters, the skin expects %d" % (len(names), len(PARAMS)))
    for p in params:
        if p["name"] in CHOICES and p.get("choices") and p["choices"] != CHOICES[p["name"]]:
            sys.exit("make_skin: choices of %s differ: %s" % (p["name"], p["choices"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    a = ap.parse_args()
    check_params(a.params)
    check_layout()
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    save("knob_big.png", knob_strip(KNOB, BONE))
    save("knob_mod.png", knob_strip(MOD, RED))
    save("trim.png", trimmer_strip(TRIM))
    save("stomp_off.png", stomp(FS))
    save("stomp_on.png", stomp(FS, pressed=True))
    save("led.png", strip_of([led_img(LED, None), led_img(LED, RED)]))
    for k in range(4):
        save("clip_%d_on.png" % k, clip_card(k, True))
        save("clip_%d_off.png" % k, clip_card(k, False))
    for k in range(3):
        save("chip_%d_on.png" % k, chip_card(k, True))
        save("chip_%d_off.png" % k, chip_card(k, False))
    big = Image.new("RGBA", (96 * SS, VAL_H * SS), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle([0, 0, 96 * SS - 1, VAL_H * SS - 1], radius=VAL_H * SS // 2, fill=(0, 0, 0, 120))
    pill = downsample(big, 96, VAL_H)

    bgs = {"pedal": draw_screen(False), "guts": draw_screen(True)}
    # value pills are printed into the backgrounds (an Image widget under a value label was not drawn on the MPC)
    for im in bgs.values():
        for wd in screen_widgets():
            if wd["kind"] == "knob":
                im.alpha_composite(pill, (wd["cx"] - 48, wd["cy"] - wd["size"] // 2 + wd["size"] + wd["pill"]))
    for key, im in bgs.items():
        im.convert("RGB").save(os.path.join(a.out, "bg_%s.png" % key), optimize=True)

    cell_defs = {}
    for wd in screen_widgets():
        if wd["kind"] == "knob":
            cell_defs.setdefault(cell_name(wd), knob_cell_def(wd, BONE))
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui(cell_defs)) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")

    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for old in os.listdir(a.preview):
            if old.startswith("Rodent Drive - ") and old.endswith(".png"):
                os.remove(os.path.join(a.preview, old))
        render_preview(bgs["pedal"], screen_widgets(), assets).convert("RGB").save(
            os.path.join(a.preview, "Rodent Drive - PEDAL.png"))
        render_preview(bgs["pedal"], screen_widgets(), assets, FACE_QRECTS[1:2]).convert("RGB").save(
            os.path.join(a.preview, "Rodent Drive - PEDAL q-links.png"))
        render_preview(bgs["guts"], screen_widgets(), assets, GUTS_QRECTS[:1]).convert("RGB").save(
            os.path.join(a.preview, "Rodent Drive - GUTS.png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
