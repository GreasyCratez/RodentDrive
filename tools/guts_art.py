#!/usr/bin/env python3
"""guts_art.py - the Rodent Drive GUTS page: an art-grade circuit board that somebody has circuit-bent.

Two layers, drawn at 2x and scaled down so every edge is anti-aliased:

  THE BOARD   green solder mask over a copper pour, clearance moats around every trace, gold (ENIG) exposed traces
              to the controls, via stitching, white silkscreen outlines and reference designators, and a rodent
              hidden tone-on-tone in the copper pour (its tail is a real trace that ends in a via).
  THE BEND    what a circuit bender added: hand-soldered jumper wires, a hot-glue blob, kapton tape, a sticker,
              the spare diodes and op-amps taped above the Clip and Op-Amp switches, and thin-marker notes
              (Sedgwick Ave, SIL Open Font License, in tools/fonts/).

Called by make_art.py (make_guts_bg). Geometry is in page pixels (1280 x 628); K scales it to the 2x canvas.
The control slots must match tools/gen_ui.py (SLOT_X, SLOT_Y, SLOT_W, SLOT_H): nothing here may cover a slot
except its own dark panel, so the MPC's labels and values stay readable.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

W, H = 1280, 628
K = 2
SLOT_X = [23, 343, 663, 983]
SLOT_Y = [45, 196, 346, 497]
SLOT_W, SLOT_H = 278, 107

RED = (226, 38, 43)

# ---- palette -------------------------------------------------------------------------------------------------
SUBSTRATE = (10, 40, 26)       # bare FR4 seen through the mask (the moats)
POUR = (22, 70, 45)            # copper pour under green mask
POUR_HI = (30, 86, 55)         # copper trace under mask (catches more light)
GOLD = (206, 164, 84)
GOLD_HI = (246, 218, 148)
GOLD_LO = (138, 100, 46)
SILK = (232, 238, 230)
SILK_DIM = (176, 200, 184)
PANEL = (8, 22, 15)
TAPE = (226, 211, 172)
INK = (26, 24, 30)             # black sharpie
PAINT = (240, 242, 236)        # white paint marker
PAINT_RED = (232, 44, 50)      # red sharpie


def P(v):
    return v * K


def PW(v):
    """A line width on the 2x canvas (Pillow wants an int)."""
    return max(1, int(round(v * K)))


def pts(points):
    return [(P(x), P(y)) for x, y in points]


def sys_font(name, size):
    return ImageFont.truetype(os.path.join(r"C:\Windows\Fonts", name), int(size * K))


def own_font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size * K))


def marker_font(size):
    return own_font("SedgwickAve-Regular.ttf", size)


def tag_font(size):
    return own_font("SedgwickAveDisplay-Regular.ttf", size)


def bezier(p0, p1, p2, p3, n=80):
    out = []
    for i in range(n + 1):
        u = i / n
        a, b, c, d = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def layer():
    return Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))


def over(base, top):
    base.alpha_composite(top)


def shadow_of(lyr, blur=3.0, offset=(2, 3), alpha=0.55):
    """A soft drop shadow of everything opaque in lyr."""
    a = lyr.getchannel("A").point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", lyr.size, (0, 0, 0, 0))
    sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(P(blur)))
    out = layer()
    out.paste(sh, (int(P(offset[0])), int(P(offset[1]))), sh)
    return out


# ================================================================================================================
# The board: copper features are collected first, so the pour can be cut around them (moats), then drawn.
# ================================================================================================================
class Board:
    def __init__(self):
        self.features = []   # (kind, data, exposed)

    def trace(self, points, w=4, exposed=False):
        self.features.append(("trace", (points, w), exposed))

    def pad(self, x, y, r, exposed=True, square=False):
        self.features.append(("pad", (x, y, r, square), exposed))

    def via(self, x, y, r=3.4):
        self.features.append(("via", (x, y, r), True))


def draw_trace(d, points, w, fill):
    d.line(pts(points), fill=fill, width=PW(w), joint="curve")
    for x, y in (points[0], points[-1]):
        d.ellipse([P(x - w / 2), P(y - w / 2), P(x + w / 2), P(y + w / 2)], fill=fill)


RAT_X, RAT_Y, RAT_S = 694, 262, 0.85    # the rodent's box: page position and scale of its 200 x 110 drawing


def R(x, y):
    """Rodent drawing coordinates -> page coordinates."""
    return (RAT_X + x * RAT_S, RAT_Y + y * RAT_S)


def rodent_mask():
    """The rodent in the copper pour, between U1 and the battery: a side-on rat, nose to the left, facing the chip.
    Returns (silhouette mask on the 2x canvas, tail points, whisker strokes, nose point)."""
    m = Image.new("L", (W * K, H * K), 0)
    d = ImageDraw.Draw(m)

    def ell(cx, cy, rx, ry, fill=255):
        (x0, y0), (x1, y1) = R(cx - rx, cy - ry), R(cx + rx, cy + ry)
        d.ellipse([P(x0), P(y0), P(x1), P(y1)], fill=fill)

    ell(120, 60, 62, 36)                                          # body
    ell(152, 62, 42, 38)                                          # haunch
    ell(60, 58, 30, 25)                                           # head
    d.polygon(pts([R(*q) for q in ((62, 36), (30, 46), (10, 62), (5, 67), (12, 72), (34, 78), (64, 82))]), fill=255)
    ell(76, 30, 13, 16)                                           # ear
    ell(80, 94, 12, 5)                                            # front foot
    ell(150, 98, 18, 6)                                           # back foot
    ell(38, 56, 4.5, 4.5, 0)                                      # eye (a hole in the pour)
    ell(76, 31, 6, 9, 0)                                          # inner ear
    tail = bezier(R(186, 70), (858, 332), (860, 404), (800, 408), 50)
    nose = R(5, 67)
    whiskers = [[R(14, 64), R(-8, 54)], [R(14, 67), R(-12, 67)], [R(14, 70), R(-8, 80)]]
    return m, tail, whiskers, nose


def make_board(bd):
    """Lay out the copper: traces from every control to the parts, the signal path, stitching."""
    gold = True
    # control traces (exposed gold, the board's jewellery)
    bd.trace([(162, 165), (162, 248), (184, 270), (226, 270)], 5, gold)                     # Tight -> D1
    bd.trace([(482, 165), (482, 196), (498, 212), (532, 212), (548, 228), (548, 238)], 5, gold)  # Sub Blend -> U1
    bd.trace([(802, 165), (802, 196), (786, 212), (669, 212), (653, 228), (653, 238)], 5, gold)  # Gate -> U1
    bd.trace([(1122, 165), (1122, 250)], 5, gold)                                           # Battery -> 9 V
    bd.trace([(162, 485), (162, 352), (184, 330), (226, 330)], 5, gold)                     # Clip -> D2
    bd.trace([(482, 485), (482, 446), (498, 430), (567, 430), (583, 414), (583, 362)], 5, gold)  # Op-Amp -> U1
    for x, y in ((162, 165), (482, 165), (802, 165), (1122, 165), (162, 485), (482, 485)):
        bd.pad(x, y, 7, True)

    # signal path under the mask
    bd.trace([(374, 270), (432, 270), (450, 288), (450, 296), (458, 304), (526, 304)], 3)      # D1 -> U1 in
    bd.trace([(374, 330), (412, 330), (436, 306)], 3)                                           # D2 joins
    bd.trace([(88, 228), (126, 228), (140, 214), (196, 214)], 3)                               # IN -> C1
    bd.trace([(240, 214), (240, 228), (252, 240)], 3)                                          # C1 -> R1
    bd.trace([(770, 188), (858, 188), (866, 196)], 3)                                          # R4 -> C4
    bd.trace([(690, 188), (680, 188)], 3)
    bd.via(678, 188)
    bd.trace([(548, 372), (548, 392), (532, 408), (420, 408), (404, 392), (404, 380)], 3)      # U1 pin -> C2
    bd.trace([(1130, 350), (1176, 350), (1192, 334), (1192, 326)], 3)                          # battery -> J2

    # via stitching along the board edge (outside every slot)
    for x in range(60, 1240, 26):
        if not any(sx - 6 < x < sx + SLOT_W + 6 for sx in SLOT_X):
            bd.via(x, 30)
    for y in range(176, 470, 26):
        bd.via(10, y)
        bd.via(1270, y)
    for x in range(330, 340, 26):
        bd.via(x, 620)
    for x, y in ((612, 618), (640, 618), (322, 618)):
        bd.via(x, y)


def render_board():
    img = Image.new("RGBA", (W * K, H * K), SUBSTRATE + (255,))
    rng = np.random.default_rng(5)

    bd = Board()
    make_board(bd)
    rat, tail, whiskers, nose = rodent_mask()
    bd.trace(tail, 3, True)
    bd.via(*tail[-1], r=4.6)
    for wsk in whiskers:
        bd.trace(wsk, 1.2, True)

    # ---- copper pour with moats ---------------------------------------------------------------------------------
    pour = Image.new("L", img.size, 0)
    dp = ImageDraw.Draw(pour)
    dp.rounded_rectangle([P(16), P(16), P(W - 16), P(H - 16)], radius=P(14), fill=255)
    clear = 5
    for kind, data, _exp in bd.features:
        if kind == "trace":
            points, w = data
            draw_trace(dp, points, w + 2 * clear, 0)
        elif kind == "pad":
            x, y, r, _sq = data
            dp.ellipse([P(x - r - clear), P(y - r - clear), P(x + r + clear), P(y + r + clear)], fill=0)
        else:
            x, y, r = data
            dp.ellipse([P(x - r - 3), P(y - r - 3), P(x + r + 3), P(y + r + 3)], fill=0)
    # the rodent: a moat around its silhouette, hatched copper inside
    ring = rat.filter(ImageFilter.MaxFilter(P(5) * 2 + 1))
    pour = Image.fromarray(np.where(np.asarray(ring) > 0, 0, np.asarray(pour)).astype(np.uint8))
    hatch = Image.new("L", img.size, 0)
    dh = ImageDraw.Draw(hatch)
    for k in range(-H * K, W * K, P(9)):
        dh.line([k, 0, k + H * K, H * K], fill=255, width=PW(3))
    hatch = Image.fromarray((np.asarray(hatch, np.uint16) * np.asarray(rat, np.uint16) // 255).astype(np.uint8))

    img.paste(POUR + (255,), (0, 0), pour)
    img.paste((40, 108, 68, 255), (0, 0), hatch)

    # mask texture: fine noise and a soft gloss from the top left
    n = rng.normal(0, 1, (H * K, W * K)).astype(np.float32)
    a = np.asarray(img, np.float32)
    yy, xx = np.mgrid[0:H * K, 0:W * K].astype(np.float32)
    gloss = np.exp(-(((xx - W * K * 0.22) / (W * K * 0.55)) ** 2 + ((yy - H * K * 0.05) / (H * K * 0.7)) ** 2)) * 10
    vign = (1.0 - 0.22 * (((xx / (W * K) - 0.5) * 1.6) ** 2 + ((yy / (H * K) - 0.5) * 1.6) ** 2))
    for c, s in enumerate((0.35, 1.0, 0.7)):
        a[..., c] = (a[..., c] + n * 2.2 * s + gloss * s) * vign
    img = Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")
    d = ImageDraw.Draw(img)

    # ---- copper ---------------------------------------------------------------------------------------------------
    for kind, data, exposed in bd.features:
        if kind == "trace":
            points, w = data
            if exposed:
                draw_trace(d, points, w + 1.2, GOLD_LO)
                draw_trace(d, points, w, GOLD)
                hi = [(x - 0.8, y - 0.8) for x, y in points]
                draw_trace(d, hi, max(1.2, w * 0.28), GOLD_HI)
            else:
                draw_trace(d, points, w, POUR_HI)
                draw_trace(d, [(x - 0.5, y - 0.5) for x, y in points], max(1.0, w * 0.3), (44, 112, 72))
        elif kind == "pad":
            x, y, r, _sq = data
            d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=GOLD, outline=GOLD_LO, width=PW(1))
            d.arc([P(x - r + 2), P(y - r + 2), P(x + r - 2), P(y + r - 2)], 200, 290, fill=GOLD_HI, width=PW(1.5))
            d.ellipse([P(x - r * 0.38), P(y - r * 0.38), P(x + r * 0.38), P(y + r * 0.38)], fill=(30, 26, 20))
        else:
            x, y, r = data
            d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=GOLD, outline=GOLD_LO, width=1)
            d.ellipse([P(x - r * 0.45), P(y - r * 0.45), P(x + r * 0.45), P(y + r * 0.45)], fill=(14, 18, 14))
    # the rodent: a gold outline around the hatched silhouette, a gold nose
    edge = np.asarray(rat.filter(ImageFilter.MaxFilter(5)), np.int16) - np.asarray(rat, np.int16)
    edge_img = Image.fromarray(np.clip(edge, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))
    edge_img = edge_img.point(lambda v: min(255, int(v * 1.6)))
    img.paste(GOLD + (255,), (0, 0), edge_img)
    nx, ny = nose
    d.ellipse([P(nx - 3), P(ny - 3), P(nx + 3), P(ny + 3)], fill=GOLD_HI, outline=GOLD_LO)

    # board outline: a hairline bevel just inside the edge
    d.rounded_rectangle([P(4), P(4), P(W - 4), P(H - 4)], radius=P(18), outline=(6, 26, 16), width=PW(3))
    d.rounded_rectangle([P(7), P(7), P(W - 7), P(H - 7)], radius=P(16), outline=(40, 96, 64), width=PW(1))
    return img, d


# ================================================================================================================
# Parts (top view, with a soft shadow each)
# ================================================================================================================
def silk_rect(d, box, r=4, w=1.4):
    d.rounded_rectangle([P(box[0]), P(box[1]), P(box[2]), P(box[3])], radius=P(r), outline=SILK, width=PW(w))


def silk_text(d, xy, text, size=15, fill=SILK, bold=False):
    d.text((P(xy[0]), P(xy[1])), text, font=sys_font("consolab.ttf" if bold else "consola.ttf", size), fill=fill)


def leads(d, a, b, w=2.4):
    d.line(pts([a, b]), fill=(196, 196, 192), width=PW(w))
    d.line(pts([(a[0], a[1] - 0.7), (b[0], b[1] - 0.7)]), fill=(240, 240, 236), width=max(1, int(P(w * 0.3))))


def solder_joint(d, x, y, r=5.5):
    d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=(176, 178, 176), outline=(110, 112, 110), width=PW(1))
    d.ellipse([P(x - r * 0.55), P(y - r * 0.7), P(x + r * 0.05), P(y - r * 0.1)], fill=(236, 238, 236))


def axial(d, x0, x1, y, body, bands=(), length=58, height=18, glass=False):
    cx = (x0 + x1) / 2
    leads(d, (x0, y), (x1, y))
    solder_joint(d, x0, y)
    solder_joint(d, x1, y)
    bx0, bx1 = cx - length / 2, cx + length / 2
    d.rounded_rectangle([P(bx0), P(y - height / 2), P(bx1), P(y + height / 2)], radius=P(height / 2), fill=body,
                        outline=tuple(int(c * 0.55) for c in body), width=PW(1))
    for k, col in enumerate(bands):
        bxx = bx0 + 12 + k * 9 if not glass else bx1 - 14
        d.rectangle([P(bxx), P(y - height / 2 + 1), P(bxx + 5), P(y + height / 2 - 1)], fill=col)
    d.rounded_rectangle([P(bx0 + 6), P(y - height / 2 + 3), P(bx1 - 6), P(y - height / 2 + 6)], radius=P(2),
                        fill=tuple(min(255, int(c * 1.35) + 30) for c in body))


def electrolytic(d, x, y, r, label):
    d.ellipse([P(x - r - 4), P(y - r - 4), P(x + r + 4), P(y + r + 4)], outline=SILK, width=PW(1.4))
    d.text((P(x - r - 14), P(y - r - 6)), "+", font=sys_font("consolab.ttf", 16), fill=SILK)
    d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=(22, 30, 74), outline=(8, 10, 26), width=PW(1))
    d.pieslice([P(x - r), P(y - r), P(x + r), P(y + r)], 20, 80, fill=(112, 132, 196))
    rr = r * 0.66
    d.ellipse([P(x - rr), P(y - rr), P(x + rr), P(y + rr)], fill=(176, 178, 186), outline=(120, 122, 130), width=PW(1))
    for ang in (45, 135):
        a = math.radians(ang)
        dx, dy = math.cos(a) * rr * 0.8, math.sin(a) * rr * 0.8
        d.line(pts([(x - dx, y - dy), (x + dx, y + dy)]), fill=(120, 122, 130), width=PW(1.5))
    d.arc([P(x - rr + 3), P(y - rr + 3), P(x + rr - 3), P(y + rr - 3)], 200, 280, fill=(232, 234, 240), width=PW(2))
    silk_text(d, (x - 14, y + r + 8), label, 14)


def film_box(d, x, y, w, h, label, col=(184, 36, 40)):
    d.rounded_rectangle([P(x - w / 2), P(y - h / 2), P(x + w / 2), P(y + h / 2)], radius=P(4), fill=col,
                        outline=tuple(int(c * 0.5) for c in col), width=PW(1))
    d.rounded_rectangle([P(x - w / 2 + 4), P(y - h / 2 + 3), P(x + w / 2 - 4), P(y - h / 2 + 6)], radius=P(2),
                        fill=tuple(min(255, int(c * 1.3) + 30) for c in col))
    f = sys_font("bahnschrift.ttf", 12)
    tw = d.textlength(label, font=f) / K
    d.text((P(x - tw / 2), P(y - 5)), label, font=f, fill=(250, 236, 226))


def ceramic(d, x, y, r, label):
    d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=(206, 128, 48), outline=(120, 70, 24), width=PW(1))
    d.arc([P(x - r + 3), P(y - r + 3), P(x + r - 3), P(y + r - 3)], 200, 280, fill=(246, 190, 120), width=PW(2))
    f = sys_font("bahnschrift.ttf", 10)
    tw = d.textlength(label, font=f) / K
    d.text((P(x - tw / 2), P(y - 5)), label, font=f, fill=(70, 36, 12))


def dip8(d, cx, cy, w, h, print_lines, socket=True, notch_left=True):
    """An 8-pin DIP from above: legs along the long sides."""
    if socket:
        silk_rect(d, (cx - w / 2 - 12, cy - h / 2 - 22, cx + w / 2 + 12, cy + h / 2 + 22), r=3)
    for k in range(4):
        px = cx - w / 2 + w * (k + 0.5) / 4
        for sgn in (-1, 1):
            y0 = cy + sgn * h / 2
            d.rectangle([P(px - w * 0.045), P(min(y0, y0 + sgn * h * 0.17)), P(px + w * 0.045),
                         P(max(y0, y0 + sgn * h * 0.17))], fill=(196, 196, 192))
    d.rectangle([P(cx - w / 2), P(cy - h / 2), P(cx + w / 2), P(cy + h / 2)], fill=(26, 26, 28), outline=(64, 64, 68), width=PW(1))
    d.line(pts([(cx - w / 2 + 2, cy - h / 2 + 2), (cx + w / 2 - 2, cy - h / 2 + 2)]), fill=(70, 70, 74), width=PW(1))
    nx = cx - w / 2 if notch_left else cx + w / 2
    nr = h * 0.13
    d.ellipse([P(nx - nr), P(cy - nr), P(nx + nr), P(cy + nr)], fill=(12, 12, 14))
    d.ellipse([P(cx - w / 2 + nr * 1.2), P(cy + h / 2 - nr * 2.4), P(cx - w / 2 + nr * 2.2), P(cy + h / 2 - nr * 1.4)],
              fill=(60, 60, 64))
    return print_lines


def chip_print(d, cx, cy, lines, size):
    f = sys_font("consolab.ttf", size)
    total = len(lines) * size * 1.1
    for k, t in enumerate(lines):
        tw = d.textlength(t, font=f) / K
        d.text((P(cx - tw / 2), P(cy - total / 2 + k * size * 1.1)), t, font=f, fill=(196, 196, 190))


def jack(d, x, y, label):
    silk_rect(d, (x - 30, y - 34, x + 30, y + 34), r=6)
    for dx, dy in ((-14, -18), (14, -18), (0, 20)):
        d.rectangle([P(x + dx - 7), P(y + dy - 5), P(x + dx + 7), P(y + dy + 5)], fill=GOLD, outline=GOLD_LO, width=PW(1))
        solder_joint(d, x + dx, y + dy, 4.5)
    silk_text(d, (x - 10, y + 38), label, 15, bold=True)


def parts_layer():
    lyr = layer()
    d = ImageDraw.Draw(lyr)
    # input side
    jack(d, 70, 224, "IN")
    film_box(d, 218, 214, 48, 22, "22n")
    silk_text(d, (248, 206), "C1", 14)
    axial(d, 252, 312, 240, (90, 140, 210), ((150, 90, 30), (20, 20, 20), (220, 120, 30)), length=32, height=14)
    silk_text(d, (318, 232), "R1", 14)
    # clipping diodes D1 / D2: glass 1N914s
    for y, glow in ((270, (214, 120, 70)), (330, (196, 70, 44))):
        axial(d, 230, 370, y, glow, ((26, 26, 26),), length=68, height=24, glass=True)
    silk_text(d, (240, 350), "D1 D2  CLIP", 16)
    # op-amp feedback network
    electrolytic(d, 404, 366, 13, "C2 4u7")
    electrolytic(d, 404, 214, 11, "C3 2u2")
    # U1 in its socket
    dip8(d, 600, 304, 140, 104, None)
    chip_print(d, 604, 300, ["OP-AMP"], 22)
    silk_text(d, (616, 378), "U1  SWAP ME", 16)
    # filter network
    axial(d, 690, 770, 188, (198, 168, 118), ((150, 90, 30), (20, 140, 40), (200, 30, 30)), length=34, height=14)
    silk_text(d, (708, 166), "R4", 14)
    film_box(d, 866, 214, 22, 44, "3n3", col=(214, 168, 40))
    silk_text(d, (880, 218), "C4", 14)
    # output jack
    jack(d, 1205, 290, "OUT")
    # the 9 V battery and its snap wires
    bx, by = 890, 245
    d.rounded_rectangle([P(bx), P(by), P(bx + 240), P(by + 130)], radius=P(10), fill=(24, 24, 26), outline=(80, 80, 84), width=PW(2))
    d.rectangle([P(bx), P(by), P(bx + 70), P(by + 130)], fill=RED)
    d.rectangle([P(bx + 70), P(by), P(bx + 76), P(by + 130)], fill=(160, 24, 28))
    d.text((P(bx + 96), P(by + 28)), "9V", font=sys_font("ariblk.ttf", 52), fill=(238, 236, 230))
    d.rectangle([P(bx - 26), P(by + 30), P(bx), P(by + 56)], fill=(170, 170, 166))
    d.rectangle([P(bx - 22), P(by + 76), P(bx), P(by + 100)], fill=(170, 170, 166))
    d.rounded_rectangle([P(bx + 8), P(by + 6), P(bx + 232), P(by + 12)], radius=P(3), fill=(60, 60, 64))
    silk_text(d, (930, 385), "BATT  (SAG)", 16)
    return lyr


# ================================================================================================================
# The bend: tape, spares, wires, glue, notes
# ================================================================================================================
def rotated_paste(dst, src, center, angle):
    r = src.rotate(angle, resample=Image.BICUBIC, expand=True)
    dst.alpha_composite(r, (int(P(center[0]) - r.width / 2), int(P(center[1]) - r.height / 2)))


def tape_piece(w, h, seed, col=TAPE, alpha=238):
    """Masking tape with torn short ends and a paper texture (local 2x canvas)."""
    rng = np.random.default_rng(seed)
    t = Image.new("RGBA", (P(w) + 2, P(h) + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    left = [(rng.uniform(0, 5), y) for y in np.linspace(0, h, 9)]
    right = [(w - rng.uniform(0, 5), y) for y in np.linspace(h, 0, 9)]
    d.polygon(pts(left + right), fill=col + (alpha,))
    a = np.asarray(t, np.float32)
    n = rng.normal(0, 1, a.shape[:2]).astype(np.float32)
    streak = np.repeat(rng.normal(0, 1, (1, a.shape[1])), a.shape[0], axis=0).astype(np.float32)
    for c in range(3):
        a[..., c] = a[..., c] + n * 5 + streak * 3
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")


def hand_line(d, points, width, col, seed=1, wobble=0.9, n=6):
    """A marker stroke through points with a little hand wobble."""
    rng = np.random.default_rng(seed)
    dense = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        for i in range(n):
            u = i / n
            dense.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u))
    dense.append(points[-1])
    off = np.cumsum(rng.normal(0, wobble * 0.35, (len(dense), 2)), axis=0)
    off -= np.linspace(0, 1, len(dense))[:, None] * off[-1]
    dense = [(x + ox, y + oy) for (x, y), (ox, oy) in zip(dense, off)]
    d.line(pts(dense), fill=col, width=PW(width), joint="curve")
    for x, y in (dense[0], dense[-1]):
        d.ellipse([P(x - width / 2), P(y - width / 2), P(x + width / 2), P(y + width / 2)], fill=col)


def arrow_head(d, tip, frm, col, width=2.2, size=11, seed=2):
    ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
    for s in (-1, 1):
        a = ang + math.pi + s * 0.5
        hand_line(d, [tip, (tip[0] + math.cos(a) * size, tip[1] + math.sin(a) * size)], width, col, seed=seed + s, n=2)


def hand_circle(d, cx, cy, rx, ry, col, width=2.2, seed=3, overshoot=40):
    rng = np.random.default_rng(seed)
    start = rng.uniform(0, 360)
    ptsl = []
    for k in range(0, 360 + overshoot, 6):
        a = math.radians(start + k)
        grow = 1 + 0.06 * k / 360
        ptsl.append((cx + math.cos(a) * rx * grow, cy + math.sin(a) * ry * grow))
    hand_line(d, ptsl, width, col, seed=seed, wobble=0.5, n=1)


def marker_text(dst, xy, text, size, col, angle=0.0, tag=False, anchor="lt"):
    """Thin-marker lettering: rendered on its own layer, tilted, with a faint ink bleed."""
    f = tag_font(size) if tag else marker_font(size)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, r, b = probe.textbbox((0, 0), text, font=f)
    pad = P(10)
    lyr = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(lyr).text((pad - l, pad - t), text, font=f, fill=col + (255,))
    bleed = lyr.filter(ImageFilter.GaussianBlur(P(0.6)))
    bleed.putalpha(bleed.getchannel("A").point(lambda v: int(v * 0.45)))
    out = Image.alpha_composite(bleed, lyr)
    out = out.rotate(angle, resample=Image.BICUBIC, expand=True)
    w, h = out.width / K, out.height / K
    x, y = xy
    if anchor == "mt":
        x -= w / 2
    dst.alpha_composite(out, (int(P(x) - pad), int(P(y) - pad)))
    return w, h


def skull(d, cx, cy, r, col, seed=30):
    """A tiny hand-drawn skull, the punk full stop."""
    hand_circle(d, cx, cy - r * 0.2, r, r * 0.9, col, 1.8, seed=seed, overshoot=10)
    hand_line(d, [(cx - r * 0.6, cy + r * 0.55), (cx - r * 0.55, cy + r * 1.25), (cx + r * 0.55, cy + r * 1.25),
                  (cx + r * 0.6, cy + r * 0.55)], 1.8, col, seed=seed + 1, n=2)
    for ex in (-0.4, 0.4):
        d.ellipse([P(cx + r * ex - r * 0.26), P(cy - r * 0.35), P(cx + r * ex + r * 0.26), P(cy + r * 0.15)], fill=col)
    for tx in (-0.25, 0.0, 0.25):
        hand_line(d, [(cx + r * tx, cy + r * 0.8), (cx + r * tx, cy + r * 1.2)], 1.2, col, seed=seed + 5, n=1)


def glass_diode(d, cx, cy, body, band, length=34, height=13):
    leads(d, (cx - length / 2 - 12, cy), (cx + length / 2 + 12, cy), 2)
    d.rounded_rectangle([P(cx - length / 2), P(cy - height / 2), P(cx + length / 2), P(cy + height / 2)],
                        radius=P(height / 2), fill=body, outline=tuple(int(c * 0.55) for c in body), width=PW(1))
    d.rectangle([P(cx + length / 2 - 9), P(cy - height / 2 + 1), P(cx + length / 2 - 5), P(cy + height / 2 - 1)], fill=band)
    d.rounded_rectangle([P(cx - length / 2 + 5), P(cy - height / 2 + 2), P(cx + length / 2 - 5), P(cy - height / 2 + 4)],
                        radius=P(1), fill=tuple(min(255, int(c * 1.3) + 40) for c in body))


def led(d, cx, cy, r=10):
    leads(d, (cx - 4, cy + r - 2), (cx - 4, cy + r + 14), 2)
    leads(d, (cx + 4, cy + r - 2), (cx + 4, cy + r + 10), 2)
    d.ellipse([P(cx - r - 2), P(cy - r - 2), P(cx + r + 2), P(cy + r + 2)], fill=(150, 16, 22))
    d.ellipse([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], fill=(222, 30, 38))
    d.ellipse([P(cx - r * 0.55), P(cy - r * 0.6), P(cx - r * 0.05), P(cy - r * 0.15)], fill=(255, 170, 170))


def spare_chip(lyr, cx, cy, lines):
    d = ImageDraw.Draw(lyr)
    dip8(d, cx, cy, 52, 30, None, socket=False)
    chip_print(d, cx + 3, cy - 1, lines, 9)


def bend_layer(base):
    """Everything the circuit bender added, composited onto base (2x RGBA)."""
    # ---- tape strips holding the spare parts, one part above each switch button ----------------------------------
    # Clip buttons are centred at x = 67, 129, 191, 253; Op-Amp buttons at 398, 482, 566 (gen_ui SEGMENTS).
    clip_x = [SLOT_X[0] + x + 29 for x in (15, 77, 139, 201)]
    amp_x = [SLOT_X[1] + x + 40 for x in (15, 99, 183)]

    for (x0, x1, seed, ang) in ((30, 296, 11, 0.8), (352, 614, 12, -0.6)):
        t = tape_piece(x1 - x0, 66, seed)
        sh = Image.new("RGBA", t.size, (0, 0, 0, 0))
        sh.putalpha(t.getchannel("A").point(lambda v: int(v * 0.45)))
        sh = sh.filter(ImageFilter.GaussianBlur(P(2.5)))
        rotated_paste(base, sh, ((x0 + x1) / 2 + 2, 457 + 3), ang)
        rotated_paste(base, t, ((x0 + x1) / 2, 457), ang)

    parts = layer()
    d = ImageDraw.Draw(parts)
    glass_diode(d, clip_x[0], 440, (226, 132, 74), (24, 24, 24))           # Si: 1N914, orange glass
    led(d, clip_x[1], 434, 10)                                              # LED
    glass_diode(d, clip_x[2], 440, (204, 196, 150), (200, 40, 40), 30, 12)  # Ge: pale glass, red band
    # Lift: nothing but two snipped leg stubs
    for sx in (-12, 12):
        leads(d, (clip_x[3] + sx - 5, 440), (clip_x[3] + sx + 5, 440), 2)
    spare_chip(parts, amp_x[0], 440, ["LM308N"])
    spare_chip(parts, amp_x[1], 440, ["OP07CP"])
    spare_chip(parts, amp_x[2], 440, ["TL071CP"])
    over(base, shadow_of(parts, 1.6, (1.5, 2), 0.6))
    over(base, parts)

    ink = layer()
    for x, lab in zip(clip_x, ("Si", "LED", "Ge", "LIFT")):
        marker_text(ink, (x, 458), lab, 25, INK, angle=0.8, anchor="mt")
    for x, lab in zip(amp_x, ("LM308", "OP07", "TL071")):
        marker_text(ink, (x, 460), lab, 22, INK, angle=-0.6, anchor="mt")
    di = ImageDraw.Draw(ink)
    # a little "x" over the empty Lift spot, the bender's shorthand for "no part"
    hand_line(di, [(clip_x[3] - 7, 433), (clip_x[3] + 7, 447)], 2, INK, seed=40, n=2)
    hand_line(di, [(clip_x[3] + 7, 433), (clip_x[3] - 7, 447)], 2, INK, seed=41, n=2)
    over(base, ink)

    # ---- jumper wires (bodge wires), hot glue, kapton -------------------------------------------------------------
    wires = layer()
    dw = ImageDraw.Draw(wires)
    jumpers = [
        # sag mod: battery + straight to the op-amp supply pin, the long way round
        ((866, 288), (820, 230), (710, 238), (662, 244), (196, 64, 196)),
        # a second Clip path: from D2's far leg down past the tape, the "lift" bend
        ((372, 330), (380, 372), (350, 400), (318, 398), (240, 200, 40)),
    ]
    for p0, p1, p2, p3, col in jumpers:
        curve = bezier(p0, p1, p2, p3, 70)
        sh = layer()
        ImageDraw.Draw(sh).line(pts([(x + 2, y + 3) for x, y in curve]), fill=(0, 0, 0, 150), width=PW(4), joint="curve")
        over(wires, sh.filter(ImageFilter.GaussianBlur(P(2))))
        dw.line(pts(curve), fill=tuple(int(c * 0.55) for c in col), width=PW(4.4), joint="curve")
        dw.line(pts(curve), fill=col, width=PW(3.4), joint="curve")
        dw.line(pts([(x - 0.7, y - 0.7) for x, y in curve]), fill=tuple(min(255, c + 80) for c in col), width=PW(1))
        for (x, y) in (p0, p3):
            solder_joint(dw, x, y, 5)
    over(base, wires)

    # the yellow wire lands on a mini toggle switch, hot-glued to the board
    sw = layer()
    dsw = ImageDraw.Draw(sw)
    dsw.ellipse([P(282), P(380), P(324), P(416)], fill=(236, 240, 232, 110))            # glue
    hexagon = [(303 + math.cos(math.radians(30 + 60 * k)) * 13, 398 + math.sin(math.radians(30 + 60 * k)) * 13)
               for k in range(6)]
    dsw.polygon(pts(hexagon), fill=(150, 152, 156, 255), outline=(80, 82, 86, 255))
    dsw.ellipse([P(295), P(390), P(311), P(406)], fill=(196, 198, 202, 255), outline=(96, 98, 102, 255))
    dsw.line(pts([(303, 398), (294, 384)]), fill=(70, 72, 76, 255), width=PW(6))
    dsw.line(pts([(303, 398), (294, 384)]), fill=(222, 224, 228, 255), width=PW(4))
    dsw.ellipse([P(290), P(380), P(298), P(388)], fill=(236, 238, 242, 255))
    dsw.arc([P(284), P(382), P(322), P(414)], 200, 300, fill=(255, 255, 255, 190), width=PW(2))
    over(base, shadow_of(sw, 1.5, (1.5, 2), 0.5))
    over(base, sw)

    # hot glue holding the purple wire down
    glue = layer()
    dg = ImageDraw.Draw(glue)
    dg.ellipse([P(732), P(234), P(768), P(258)], fill=(236, 240, 232, 120))
    dg.ellipse([P(738), P(238), P(758), P(248)], fill=(255, 255, 255, 120))
    dg.arc([P(734), P(236), P(766), P(256)], 200, 300, fill=(255, 255, 255, 200), width=PW(2))
    over(base, glue.filter(ImageFilter.GaussianBlur(P(0.6))))

    # kapton tape over the yellow wire
    kap = tape_piece(34, 16, 21, col=(214, 140, 34), alpha=150)
    rotated_paste(base, kap, (366, 378), 62)

    # ---- sticker -------------------------------------------------------------------------------------------------
    st = Image.new("RGBA", (P(108), P(46)), (0, 0, 0, 0))
    ds = ImageDraw.Draw(st)
    ds.rounded_rectangle([0, 0, P(107), P(45)], radius=P(5), fill=(244, 240, 228, 255))
    ds.rounded_rectangle([P(3), P(3), P(104), P(42)], radius=P(4), outline=RED + (255,), width=PW(2))
    f1, f2 = sys_font("ariblk.ttf", 13), sys_font("bahnschrift.ttf", 11)
    for txt, f, yy, col in (("WARRANTY", f2, 6, (40, 40, 40)), ("VOID IF BENT", f1, 18, RED)):
        tw = ds.textlength(txt, font=f)
        ds.text(((P(108) - tw) / 2, P(yy)), txt, font=f, fill=col + (255,))
    a = np.asarray(st, np.float32)
    wear = np.random.default_rng(9).random(a.shape[:2]) < 0.03
    a[..., 3] = np.where(wear & (a[..., 3] > 0), a[..., 3] * 0.3, a[..., 3])
    st = Image.fromarray(np.uint8(a), "RGBA")
    sh = Image.new("RGBA", st.size, (0, 0, 0, 0))
    sh.putalpha(st.getchannel("A").point(lambda v: int(v * 0.5)))
    rotated_paste(base, sh.filter(ImageFilter.GaussianBlur(P(2))), (1196 + 2, 214 + 3), -7)
    rotated_paste(base, st, (1196, 214), -7)

    # ---- thin-marker notes ---------------------------------------------------------------------------------------
    notes = layer()
    dn = ImageDraw.Draw(notes)
    # circle the diodes and the chip, point them at their spares
    hand_circle(dn, 300, 300, 92, 52, PAINT, 2.0, seed=5)
    marker_text(notes, (40, 300), "pick yr", 21, PAINT, angle=6)
    marker_text(notes, (36, 322), "diodes", 21, PAINT, angle=6)
    hand_line(dn, [(70, 352), (66, 380), (78, 404)], 2, PAINT, seed=7)
    arrow_head(dn, (78, 404), (68, 384), PAINT, seed=8)
    marker_text(notes, (446, 330), "pick yr", 21, PAINT, angle=-5)
    marker_text(notes, (452, 352), "chip", 21, PAINT, angle=-5)
    hand_line(dn, [(452, 376), (440, 398), (418, 414)], 2, PAINT, seed=9)
    arrow_head(dn, (418, 414), (436, 402), PAINT, seed=10)
    # one-liners by the controls
    marker_text(notes, (176, 168), "no mud", 20, PAINT, angle=-4)
    marker_text(notes, (494, 166), "808 stays clean!", 20, PAINT, angle=-2)
    marker_text(notes, (818, 168), "shhh...", 20, PAINT, angle=3)
    marker_text(notes, (962, 192), "let it die", 20, PAINT, angle=-3)
    skull(dn, 1074, 204, 11, PAINT, seed=31)
    marker_text(notes, (790, 250), "sag mod", 17, (236, 160, 236), angle=-6)
    # red sharpie: the tag and the doodles
    marker_text(notes, (1142, 368), "bent", 40, PAINT_RED, angle=-8, tag=True)
    for sx, sy in ((128, 182), (1244, 432)):
        star = [(sx + math.cos(math.radians(-90 + k * 144)) * 9, sy + math.sin(math.radians(-90 + k * 144)) * 9)
                for k in range(6)]
        hand_line(dn, star, 2, PAINT_RED, seed=sx, n=2)
    over(base, notes)


# ================================================================================================================
# Panels, legend, the board's own print
# ================================================================================================================
def panels_and_print(img):
    d = ImageDraw.Draw(img)
    for r in (0, 3):
        for c in range(4):
            if r == 3 and c >= 2:
                continue
            x, y = SLOT_X[c], SLOT_Y[r]
            d.rounded_rectangle([P(x), P(y), P(x + SLOT_W), P(y + SLOT_H)], radius=P(10), fill=PANEL,
                                outline=(200, 214, 204), width=PW(1))

    # the board's own legend, under the battery
    f_leg = sys_font("consolab.ttf", 22)
    f_silk = sys_font("consola.ttf", 16)
    d.text((P(700), P(436)), "RODENT DRIVE  REV GC-1", font=f_leg, fill=SILK)
    d.text((P(700), P(466)), "\u00a9 GreasyCratez  \u2022  HAND-WIRED IN THE CRATES", font=f_silk, fill=SILK_DIM)
    marker_text(img, (972, 428), "+ mods", 22, PAINT_RED, angle=-6)

    # parts legend beside the Clip / Op-Amp switches (outside their Q-Link group)
    x, y = SLOT_X[2], SLOT_Y[3]
    d.rounded_rectangle([P(x), P(y), P(SLOT_X[3] + SLOT_W), P(y + SLOT_H)], radius=P(10), fill=PANEL,
                        outline=(200, 214, 204), width=PW(1))
    f_head, f_part = sys_font("consolab.ttf", 18), sys_font("consola.ttf", 18)
    columns = [
        (x + 18, "CLIP  D1 D2", [("Si", "crisp, classic"), ("LED", "open, dynamic"),
                                 ("Ge", "soft, warm, fuzzy"), ("Lift", "no diodes: raw")]),
        (x + 312, "OP-AMP  U1", [("LM308", "gritty, classic"), ("OP07", "darker, smoother"),
                                 ("TL071", "bright, glassy")]),
    ]
    for cx0, head, rows in columns:
        d.text((P(cx0), P(y + 6)), head, font=f_head, fill=SILK)
        for k, (part, what) in enumerate(rows):
            ry = y + 30 + k * 19
            d.text((P(cx0), P(ry)), part, font=f_head, fill=SILK)
            d.text((P(cx0 + 64), P(ry)), what, font=f_part, fill=SILK_DIM)

    # mounting holes: gold-plated rings with screws
    for sx, sy in [(22, 22), (W - 22, 22), (22, H - 22), (W - 22, H - 22)]:
        d.ellipse([P(sx - 15), P(sy - 15), P(sx + 15), P(sy + 15)], fill=GOLD, outline=GOLD_LO, width=PW(1))
        d.ellipse([P(sx - 11), P(sy - 11), P(sx + 11), P(sy + 11)], fill=(150, 150, 154), outline=(70, 70, 74), width=PW(1))
        d.ellipse([P(sx - 8), P(sy - 8), P(sx + 8), P(sy + 8)], fill=(176, 176, 180))
        d.line(pts([(sx - 6, sy - 3), (sx + 6, sy + 3)]), fill=(70, 70, 74), width=PW(2))
        d.line(pts([(sx - 3, sy + 6), (sx + 3, sy - 6)]), fill=(70, 70, 74), width=PW(2))


def crate_icon(d, x, y, s, col):
    x, y, s = P(x), P(y), P(s)
    d.rounded_rectangle([x, y, x + s, y + s * 0.78], radius=P(3), outline=col, width=PW(3))
    for k in range(1, 3):
        yy = y + s * 0.78 * k / 3
        d.line([x + P(3), yy, x + s - P(3), yy], fill=col, width=PW(2))
    d.rounded_rectangle([x + s * 0.3, y + P(6), x + s * 0.7, y + s * 0.2], radius=P(3), outline=col, width=PW(2))
    d.ellipse([x + s * 0.18, y - s * 0.42, x + s * 0.82, y + s * 0.22], outline=col, width=PW(3))
    d.ellipse([x + s * 0.45, y - s * 0.15, x + s * 0.55, y - s * 0.05], fill=col)


def make_guts_bg():
    img, _d = render_board()
    parts = parts_layer()
    over(img, shadow_of(parts, 2.2, (2, 3), 0.55))
    over(img, parts)
    bend_layer(img)
    panels_and_print(img)
    crate_icon(ImageDraw.Draw(img), 640, 452, 36, SILK)
    return img.convert("RGB").resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    make_guts_bg().save(os.path.join(HERE, "..", "build", "guts_test.png"))
