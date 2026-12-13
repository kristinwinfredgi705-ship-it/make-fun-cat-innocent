#!/usr/bin/env python3
"""The Cat Is Innocent -- one code-drawn picture, no embedded images.

An orange tabby sits bolt upright with both front paws raised in surrender,
halo slightly askew, brows knitted in pleading innocence and eyes brimming
-- while muddy pawprints climb the wallpaper from the crooked picture and
march across the rug from the tipped-over flowerpot straight to its own
feet, one paw still smudged with soil and a leaf stuck to its head.

Drawn entirely with Pillow primitives at 2x and downscaled to 1024x1024.
Deterministic: a fixed seed drives every speckle and fur stroke.
Writes /output/entry.png (falling back to entry.png beside this file).
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2                      # supersample factor
W = H = 1024
rng = random.Random(20261213)


def sc(v):
    return int(round(v * S))


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pt(x, y):
    return (sc(x), sc(y))


# ---------------------------------------------------------------- palette
WALL_TOP = (250, 222, 178)
WALL_BOT = (238, 192, 140)
WAINSCOT = (222, 168, 116)
FLOOR_A = (176, 118, 72)
FLOOR_B = (158, 102, 60)
RUG_A = (168, 62, 58)
RUG_B = (196, 92, 72)
RUG_C = (240, 205, 150)
CAT = (244, 158, 64)
CAT_DARK = (214, 112, 38)
CAT_STRIPE = (198, 96, 30)
CREAM = (255, 238, 214)
PINK = (244, 150, 150)
NOSE = (226, 110, 116)
EYE_GREEN = (84, 160, 92)
TERRA = (192, 96, 58)
TERRA_DARK = (156, 70, 40)
TERRA_LIGHT = (216, 128, 84)
SOIL = (84, 56, 36)
SOIL_DARK = (58, 38, 24)
LEAF = (78, 150, 74)
LEAF_DARK = (52, 116, 56)
GOLD = (250, 196, 64)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_gradient(img, y0, y1, top, bottom):
    d = ImageDraw.Draw(img)
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, (y1 - y0))
        d.line([(0, sc(y)), (sc(W), sc(y))], fill=lerp(top, bottom, t), width=S)


def soft_shadow(img, cx, cy, rx, ry, alpha=90):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), fill=(60, 30, 10, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(sc(14)))
    img.alpha_composite(layer)


def paste_rotated(img, layer, cx, cy, angle):
    """Paste `layer` (drawn in unscaled coords, already supersampled)
    centred at (cx, cy) in canvas coords, rotated by angle degrees."""
    rot = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(rot, (int(sc(cx) - rot.width / 2),
                              int(sc(cy) - rot.height / 2)))


# ------------------------------------------------------------------- room
def draw_room(img):
    d = ImageDraw.Draw(img, "RGBA")
    vertical_gradient(img, 0, 690, WALL_TOP, WALL_BOT)
    d = ImageDraw.Draw(img, "RGBA")

    # faint wallpaper stripes + dots
    for x in range(30, W, 64):
        d.line([pt(x, 0), pt(x, 690)], fill=(255, 240, 210, 46), width=sc(10))
    for gx in range(62, W, 64):
        for gy in range(46, 660, 64):
            d.ellipse(box(gx - 3, gy - 3, gx + 3, gy + 3),
                      fill=(210, 150, 96, 60))

    # warm window light slanting in from the upper left
    light = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(light)
    ld.polygon([pt(0, 0), pt(430, 0), pt(760, 690), pt(180, 690)],
               fill=(255, 236, 180, 52))
    ld.polygon([pt(0, 120), pt(240, 0), pt(560, 690), pt(60, 690)],
               fill=(255, 244, 200, 40))
    img.alpha_composite(light.filter(ImageFilter.GaussianBlur(sc(18))))
    d = ImageDraw.Draw(img, "RGBA")
    # dust motes drifting in the light shaft
    for _ in range(46):
        x = rng.uniform(30, 640)
        y = rng.uniform(30, 640)
        if x + y * 0.55 > 760:                    # keep them inside the shaft
            continue
        r = rng.uniform(1.6, 3.6)
        d.ellipse(box(x - r, y - r, x + r, y + r),
                  fill=(255, 246, 214, rng.randint(70, 150)))

    # crooked picture frame, upper right -- knocked askew, of course
    frame = Image.new("RGBA", (sc(300), sc(240)), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame, "RGBA")
    fd.rounded_rectangle(box(6, 6, 294, 234), radius=sc(8),
                         fill=(120, 74, 40), outline=(88, 50, 26), width=sc(5))
    fd.rectangle(box(30, 30, 270, 210), fill=(196, 226, 232))
    fd.ellipse(box(196, 44, 248, 96), fill=(250, 205, 90))          # sun
    fd.polygon([pt(30, 210), pt(110, 116), pt(190, 210)], fill=(110, 168, 110))
    fd.polygon([pt(130, 210), pt(216, 128), pt(270, 210)], fill=(84, 142, 92))
    fd.ellipse(box(58, 58, 118, 82), fill=(255, 255, 255, 220))     # cloud
    fd.ellipse(box(84, 48, 140, 78), fill=(255, 255, 255, 220))
    paste_rotated(img, frame, 812, 168, -7)
    d = ImageDraw.Draw(img, "RGBA")

    # small round wall clock, upper left
    d.ellipse(box(96, 84, 224, 212), fill=(255, 248, 232),
              outline=(120, 74, 40), width=sc(9))
    for a in range(0, 360, 30):
        r0, r1 = 48, 56
        d.line([pt(160 + r0 * math.cos(math.radians(a)),
                   148 + r0 * math.sin(math.radians(a))),
                pt(160 + r1 * math.cos(math.radians(a)),
                   148 + r1 * math.sin(math.radians(a)))],
               fill=(120, 74, 40), width=sc(4))
    d.line([pt(160, 148), pt(160, 108)], fill=(70, 44, 26), width=sc(7))
    d.line([pt(160, 148), pt(192, 162)], fill=(70, 44, 26), width=sc(7))
    d.ellipse(box(152, 140, 168, 156), fill=(70, 44, 26))

    # wainscot + baseboard
    d.rectangle(box(0, 560, W, 690), fill=WAINSCOT)
    d.rectangle(box(0, 560, W, 574), fill=(238, 196, 140))
    for x in range(36, W - 120, 172):
        d.rounded_rectangle(box(x, 592, x + 132, 664), radius=sc(6),
                            outline=(196, 140, 88), width=sc(5))
    d.rectangle(box(0, 674, W, 694), fill=(246, 226, 190))

    # wooden floor with perspective seams and grain
    vertical_gradient(img, 694, H, FLOOR_A, FLOOR_B)
    d = ImageDraw.Draw(img, "RGBA")
    for i, y in enumerate(range(694, H, 56)):
        d.line([pt(0, y), pt(W, y)], fill=(120, 76, 42, 160), width=sc(3))
        seam = (i * 263) % W
        d.line([pt(seam, y), pt(seam - 40, y + 56)],
               fill=(120, 76, 42, 130), width=sc(3))
    for _ in range(130):
        x = rng.uniform(0, W)
        y = rng.uniform(700, H - 6)
        ln = rng.uniform(30, 110)
        d.line([pt(x, y), pt(x + ln, y + rng.uniform(-3, 3))],
               fill=(140, 92, 52, 90), width=sc(2))


def draw_rug(img):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, rx, ry = 500, 878, 452, 128
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), fill=RUG_A)
    d.ellipse(box(cx - rx + 26, cy - ry + 16, cx + rx - 26, cy + ry - 16),
              fill=RUG_B)
    d.ellipse(box(cx - rx + 58, cy - ry + 34, cx + rx - 58, cy + ry - 34),
              outline=RUG_C, width=sc(5))
    d.ellipse(box(cx - rx + 150, cy - ry + 58, cx + rx - 150, cy + ry - 58),
              fill=(178, 74, 64))
    # diamond border
    for i in range(28):
        a = i / 28 * 2 * math.pi
        x = cx + (rx - 42) * math.cos(a)
        y = cy + (ry - 25) * math.sin(a)
        r = 9
        d.polygon([pt(x, y - r), pt(x + r, y), pt(x, y + r), pt(x - r, y)],
                  fill=RUG_C)
    # woven speckle
    for _ in range(900):
        a = rng.uniform(0, 2 * math.pi)
        t = math.sqrt(rng.uniform(0, 1))
        x = cx + (rx - 8) * t * math.cos(a)
        y = cy + (ry - 6) * t * math.sin(a)
        d.ellipse(box(x - 2, y - 1.4, x + 2, y + 1.4),
                  fill=(255, 220, 180, 36))


# ------------------------------------------------------- the crime scene
def leaf_layer(length, width, colour):
    layer = Image.new("RGBA", (sc(length + 8), sc(width + 8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    cx, cy = (length + 8) / 2, (width + 8) / 2
    pts = []
    for i in range(25):
        t = i / 24
        x = cx - length / 2 + length * t
        w = width / 2 * math.sin(math.pi * t) ** 0.8
        pts.append(pt(x, cy - w))
    for i in range(24, -1, -1):
        t = i / 24
        x = cx - length / 2 + length * t
        w = width / 2 * math.sin(math.pi * t) ** 0.8
        pts.append(pt(x, cy + w))
    d.polygon(pts, fill=colour)
    d.line([pt(cx - length / 2 + 4, cy), pt(cx + length / 2 - 4, cy)],
           fill=LEAF_DARK, width=sc(3))
    for i in range(1, 6):
        t = i / 6
        x = cx - length / 2 + length * t
        w = width / 2 * math.sin(math.pi * t) ** 0.8 * 0.8
        d.line([pt(x, cy), pt(x + 12, cy - w)], fill=LEAF_DARK, width=sc(2))
        d.line([pt(x, cy), pt(x + 12, cy + w)], fill=LEAF_DARK, width=sc(2))
    return layer


def flower_layer(r, petal, centre):
    layer = Image.new("RGBA", (sc(r * 2 + 8), sc(r * 2 + 8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    c = r + 4
    for i in range(6):
        a = i / 6 * 2 * math.pi
        x, y = c + r * 0.58 * math.cos(a), c + r * 0.58 * math.sin(a)
        d.ellipse(box(x - r * 0.46, y - r * 0.46, x + r * 0.46, y + r * 0.46),
                  fill=petal)
    d.ellipse(box(c - r * 0.34, c - r * 0.34, c + r * 0.34, c + r * 0.34),
              fill=centre)
    for _ in range(14):
        x = c + rng.uniform(-r * 0.24, r * 0.24)
        y = c + rng.uniform(-r * 0.24, r * 0.24)
        d.ellipse(box(x - 2, y - 2, x + 2, y + 2), fill=(160, 104, 30))
    return layer


def draw_tipped_pot(img):
    # soil spill first, under everything
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, rx, ry) in [(742, 842, 150, 42), (668, 862, 96, 30),
                           (812, 866, 110, 32), (716, 884, 130, 30)]:
        d.ellipse(box(x - rx, y - ry, x + rx, y + ry), fill=SOIL)
    for _ in range(420):
        x = rng.gauss(740, 105)
        y = rng.gauss(862, 26)
        r = rng.uniform(2, 6)
        d.ellipse(box(x - r, y - r * 0.7, x + r, y + r * 0.7),
                  fill=rng.choice([SOIL_DARK, (112, 78, 48), (140, 104, 66)]))

    # the pot itself: drawn upright on its own layer, then knocked over
    pot = Image.new("RGBA", (sc(280), sc(330)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pot, "RGBA")
    # body: tapered trapezoid with a belly
    pd.polygon([pt(52, 78), pt(228, 78), pt(206, 300), pt(74, 300)],
               fill=TERRA)
    pd.polygon([pt(52, 78), pt(112, 78), pt(102, 300), pt(74, 300)],
               fill=TERRA_LIGHT)
    pd.polygon([pt(196, 78), pt(228, 78), pt(206, 300), pt(188, 300)],
               fill=TERRA_DARK)
    # painted bands
    for y, h, col in [(150, 16, (240, 205, 150)), (178, 8, TERRA_DARK),
                      (238, 16, (240, 205, 150))]:
        t0 = (y - 78) / 222
        t1 = (y + h - 78) / 222
        pd.polygon([pt(52 + 22 * t0, y), pt(228 - 22 * t0, y),
                    pt(228 - 22 * t1, y + h), pt(52 + 22 * t1, y + h)],
                   fill=col)
    # rim + dark mouth full of soil
    pd.rounded_rectangle(box(34, 34, 246, 92), radius=sc(14), fill=TERRA_DARK)
    pd.rounded_rectangle(box(34, 34, 246, 62), radius=sc(14), fill=TERRA_LIGHT)
    pd.ellipse(box(52, 40, 228, 84), fill=SOIL_DARK)
    pd.ellipse(box(66, 46, 214, 78), fill=SOIL)
    for _ in range(90):
        x = rng.uniform(70, 210)
        y = rng.uniform(48, 76)
        pd.ellipse(box(x - 3, y - 2, x + 3, y + 2),
                   fill=rng.choice([SOIL_DARK, (130, 94, 58)]))
    # a crack running down the side
    crack = [(150, 92), (138, 130), (156, 168), (140, 210), (152, 252)]
    pd.line([pt(x, y) for x, y in crack], fill=(96, 44, 24), width=sc(4))
    pd.line([pt(156, 168), pt(186, 190)], fill=(96, 44, 24), width=sc(3))
    paste_rotated(img, pot, 838, 782, 102)
    d = ImageDraw.Draw(img, "RGBA")

    # broken shards
    for (x, y, r, ang) in [(636, 812, 34, 20), (700, 796, 24, -30),
                           (606, 858, 26, 55), (918, 902, 30, 10)]:
        shard = Image.new("RGBA", (sc(r * 2 + 6), sc(r * 2 + 6)), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shard, "RGBA")
        c = r + 3
        sd.polygon([pt(c - r, c + r * 0.6), pt(c - r * 0.2, c - r),
                    pt(c + r, c - r * 0.3), pt(c + r * 0.5, c + r * 0.8)],
                   fill=TERRA)
        sd.polygon([pt(c - r, c + r * 0.6), pt(c - r * 0.2, c - r),
                    pt(c + r * 0.1, c + r * 0.2)], fill=TERRA_LIGHT)
        paste_rotated(img, shard, x, y, ang)
    d = ImageDraw.Draw(img, "RGBA")

    # the plant, sprawled out of the mouth across the floor
    stems = [((742, 800), (648, 748)), ((750, 816), (664, 812)),
             ((736, 824), (640, 872)), ((762, 790), (700, 700))]
    for (x0, y0), (x1, y1) in stems:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 26
        pts = []
        for i in range(21):
            t = i / 20
            x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t ** 2 * x1
            y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t ** 2 * y1
            pts.append(pt(x, y))
        d.line(pts, fill=LEAF_DARK, width=sc(7))
    leaves = [(648, 742, 118, 46, 24), (700, 706, 104, 42, -18),
              (662, 812, 112, 44, 6), (646, 876, 108, 42, -24),
              (716, 760, 96, 38, 42), (770, 726, 92, 36, 58)]
    for x, y, ln, wd, ang in leaves:
        paste_rotated(img, leaf_layer(ln, wd, LEAF), x, y, ang)
    for x, y, r, ang in [(626, 730, 34, 12), (688, 688, 30, -20),
                         (622, 884, 30, 30)]:
        paste_rotated(img, flower_layer(r, (246, 150, 170), (250, 205, 90)),
                      x, y, ang)
    # one fallen petal, far from the scene of the crime
    paste_rotated(img, leaf_layer(44, 26, (246, 170, 186)), 540, 918, -32)


def pawprint(img, cx, cy, size, angle, alpha=235, colour=SOIL_DARK):
    layer = Image.new("RGBA", (sc(size * 2.6), sc(size * 2.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    c = size * 1.3
    col = colour + (alpha,)
    # a smaller, separated pad so the print reads as a paw, not a blob
    d.ellipse(box(c - size * 0.40, c + size * 0.10,
                  c + size * 0.40, c + size * 0.68), fill=col)
    for dx, dy, r in [(-0.82, -0.48, 0.21), (-0.30, -0.82, 0.23),
                      (0.30, -0.82, 0.23), (0.82, -0.48, 0.21)]:
        x, y = c + dx * size, c + dy * size
        d.ellipse(box(x - r * size, y - r * size * 1.3,
                      x + r * size, y + r * size * 1.3), fill=col)
    paste_rotated(img, layer, cx, cy, angle)


def draw_pawprint_trail(img):
    # THE clue: muddy prints march along the clean front of the rug from
    # the spilled soil straight to the cat's feet, alternating left/right
    # and getting fresher (darker) as they approach
    trail = [(806, 938, 29, 74, 205), (722, 960, 30, 94, 222),
             (640, 940, 31, 78, 238), (562, 962, 32, 92, 250)]
    for x, y, size, ang, alpha in trail:
        pawprint(img, x, y, size, ang, alpha=alpha, colour=(46, 28, 16))


def draw_wall_clues(img):
    # two faint muddy prints climb the wallpaper under the crooked picture:
    # somebody was up there, whatever they may claim
    pawprint(img, 724, 348, 24, -14, alpha=105, colour=(122, 84, 50))
    pawprint(img, 766, 452, 26, 10, alpha=140, colour=(110, 74, 44))


# ------------------------------------------------------------------- cat
def fur_strokes(img, cx, cy, rx, ry, count, colour, alpha=70):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi)
        t = math.sqrt(rng.uniform(0.15, 0.96))
        x = cx + rx * t * math.cos(a)
        y = cy + ry * t * math.sin(a)
        ln = rng.uniform(10, 22)
        ang = math.radians(rng.uniform(65, 115))
        d.line([pt(x, y), pt(x + ln * math.cos(ang), y + ln * math.sin(ang))],
               fill=colour + (alpha,), width=sc(3))
    img.alpha_composite(layer)


def stripe(img, cx, cy, length, width, angle):
    layer = Image.new("RGBA", (sc(length + 8), sc(width + 8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    c_x, c_y = (length + 8) / 2, (width + 8) / 2
    d.rounded_rectangle(box(c_x - length / 2, c_y - width / 2,
                            c_x + length / 2, c_y + width / 2),
                        radius=sc(width / 2), fill=CAT_STRIPE)
    paste_rotated(img, layer, cx, cy, angle)


def raised_paw(img, shoulder, paw, muddy=False):
    """One front leg raised in surrender, pink pads to the viewer."""
    d = ImageDraw.Draw(img, "RGBA")
    sx, sy = shoulder
    px, py = paw
    # arm as a thick tapered stroke: layered lines, dark edge then fur
    for wdt, col in [(74, CAT_DARK), (62, CAT)]:
        d.line([pt(sx, sy), pt(px, py)], fill=col, width=sc(wdt))
        d.ellipse(box(sx - wdt / 2, sy - wdt / 2, sx + wdt / 2, sy + wdt / 2),
                  fill=col)
    # paw
    d.ellipse(box(px - 52, py - 58, px + 52, py + 58), fill=CAT,
              outline=CAT_DARK, width=sc(5))
    for dx in (-30, 0, 30):                       # toe beans
        d.ellipse(box(px + dx - 13, py - 46, px + dx + 13, py - 16),
                  fill=PINK)
    d.ellipse(box(px - 24, py - 6, px + 24, py + 40), fill=PINK)  # main pad
    if muddy:
        for _ in range(26):
            while True:
                x = px + rng.gauss(0, 20)
                y = py + rng.gauss(6, 24)
                if ((x - px) / 44) ** 2 + ((y - py) / 50) ** 2 < 1:
                    break
            r = rng.uniform(4, 10)
            d.ellipse(box(x - r, y - r * 0.7, x + r, y + r * 0.7),
                      fill=SOIL + (215,))
        # a drip of soil off the lowest toe
        d.ellipse(box(px + 18, py + 52, px + 32, py + 78), fill=SOIL)


def draw_cat(img):
    cx = 392
    soft_shadow(img, cx + 10, 928, 240, 40, alpha=95)

    # tail curling round the side, tip dark with soil
    d = ImageDraw.Draw(img, "RGBA")
    tail_pts = []
    for i in range(41):
        t = i / 40
        a = math.radians(140 - 150 * t)
        x = cx + 196 * math.cos(a) + 30 * t
        y = 800 + 118 * math.sin(a) * -1 + 96 * t
        tail_pts.append((x, y))
    for wdt, col in [(58, CAT_DARK), (46, CAT)]:
        d.line([pt(x, y) for x, y in tail_pts], fill=col, width=sc(wdt),
               joint="curve")
    for i in range(8, 38, 8):                     # tail stripes
        x, y = tail_pts[i]
        d.line([pt(x - 20, y - 8), pt(x + 20, y + 10)],
               fill=CAT_STRIPE, width=sc(11))
    tx, ty = tail_pts[-1]
    d.ellipse(box(tx - 26, ty - 26, tx + 26, ty + 26), fill=CAT)
    d.ellipse(box(tx - 20, ty - 6, tx + 22, ty + 24), fill=SOIL)

    # body: a round, upright, very well-behaved loaf
    d.ellipse(box(cx - 168, 540, cx + 168, 924), fill=CAT,
              outline=CAT_DARK, width=sc(6))
    d.ellipse(box(cx - 104, 620, cx + 104, 918), fill=CREAM)   # belly
    fur_strokes(img, cx, 730, 158, 182, 240, CAT_STRIPE, alpha=52)
    d = ImageDraw.Draw(img, "RGBA")
    # a faint soil smear low on the cream belly -- evidence, again
    for dx, dy, r in [(52, 852, 13), (74, 866, 9), (36, 870, 8), (62, 884, 7)]:
        d.ellipse(box(cx + dx - r, dy - r * 0.6, cx + dx + r, dy + r * 0.6),
                  fill=SOIL + (120,))
    for x, y, ln, ang in [(cx - 140, 660, 62, -32), (cx + 140, 660, 62, 32),
                          (cx - 150, 740, 58, -18), (cx + 150, 740, 58, 18)]:
        stripe(img, x, y, ln, 17, ang)
    d = ImageDraw.Draw(img, "RGBA")

    # hind feet planted neatly in front, toes lined up like an alibi
    for fx in (cx - 108, cx + 108):
        d.ellipse(box(fx - 66, 862, fx + 66, 936), fill=CAT,
                  outline=CAT_DARK, width=sc(5))
        for dx in (-34, 0, 34):
            d.line([pt(fx + dx, 880), pt(fx + dx, 906)],
                   fill=CAT_DARK, width=sc(5))
        d.ellipse(box(fx - 44, 902, fx + 44, 932), fill=CREAM)
    # soil dusting on the right hind foot
    for _ in range(18):
        x = cx + 108 + rng.gauss(0, 34)
        y = 916 + rng.gauss(0, 10)
        r = rng.uniform(3, 8)
        d.ellipse(box(x - r, y - r * 0.6, x + r, y + r * 0.6),
                  fill=SOIL + (200,))

    # both front paws UP -- "wasn't me" (the right one is muddy)
    raised_paw(img, (cx - 128, 636), (cx - 228, 452), muddy=False)
    raised_paw(img, (cx + 128, 636), (cx + 232, 452), muddy=True)
    d = ImageDraw.Draw(img, "RGBA")

    # ears
    for sign in (-1, 1):
        ex = cx + sign * 128
        d.polygon([pt(ex - 66, 300), pt(ex + sign * 34, 158),
                   pt(ex + 78, 282)], fill=CAT, outline=CAT_DARK)
        d.polygon([pt(ex - 34, 288), pt(ex + sign * 26, 196),
                   pt(ex + 46, 276)], fill=PINK)
        # ear tuft
        d.line([pt(ex + sign * 34, 158), pt(ex + sign * 52, 128)],
               fill=CAT_DARK, width=sc(6))
    # head
    d.ellipse(box(cx - 186, 216, cx + 186, 576), fill=CAT,
              outline=CAT_DARK, width=sc(6))
    fur_strokes(img, cx, 396, 176, 170, 200, CAT_STRIPE, alpha=44)
    d = ImageDraw.Draw(img, "RGBA")
    # forehead stripes
    for dx, ln in [(-64, 52), (0, 62), (64, 52)]:
        stripe(img, cx + dx, 262, ln, 16, 90)
    for sign in (-1, 1):                          # cheek stripes
        stripe(img, cx + sign * 152, 420, 54, 15, sign * -14)
        stripe(img, cx + sign * 146, 472, 48, 15, sign * 10)
    d = ImageDraw.Draw(img, "RGBA")

    # cream muzzle
    d.ellipse(box(cx - 104, 428, cx + 104, 566), fill=CREAM)

    # pleading eyebrows: inner ends lifted and knitted, outer ends drooping
    # -- the universal "who, me?" slope
    for sign in (-1, 1):
        x_in, y_in = cx + sign * 26, 308
        x_out, y_out = cx + sign * 138, 352
        mx, my = cx + sign * 84, 316
        pts = []
        for j in range(17):
            t = j / 16
            x = (1 - t) ** 2 * x_in + 2 * (1 - t) * t * mx + t ** 2 * x_out
            y = (1 - t) ** 2 * y_in + 2 * (1 - t) * t * my + t ** 2 * y_out
            pts.append(pt(x, y))
        d.line(pts, fill=CAT_STRIPE, width=sc(11), joint="curve")
        for x, y in (pts[0], pts[-1]):            # round the brow ends
            d.ellipse(box(x / S - 5.5, y / S - 5.5, x / S + 5.5, y / S + 5.5),
                      fill=CAT_STRIPE)

    # enormous blameless eyes, gazing up at the viewer and brimming
    for sign in (-1, 1):
        ex = cx + sign * 84
        ey = 392
        d.ellipse(box(ex - 54, ey - 64, ex + 54, ey + 64), fill=(255, 255, 255),
                  outline=CAT_DARK, width=sc(5))
        # iris and pupil ride high: the pleading upward gaze
        d.ellipse(box(ex - 38, ey - 56, ex + 38, ey + 40), fill=EYE_GREEN)
        d.ellipse(box(ex - 38, ey - 56, ex + 38, ey + 2),
                  fill=(58, 128, 70))
        d.ellipse(box(ex - 17, ey - 42, ex + 17, ey + 26), fill=(24, 24, 28))
        d.ellipse(box(ex - 22, ey - 48, ex + 4, ey - 22),
                  fill=(255, 255, 255))
        d.ellipse(box(ex + 12, ey + 6, ex + 26, ey + 20),
                  fill=(255, 255, 255, 220))
        # a watery shine pooling along the lower lid
        d.arc(box(ex - 44, ey - 30, ex + 44, ey + 58), start=25, end=155,
              fill=(190, 230, 240, 200), width=sc(6))
        # upper lash line with two little flicks at the outer corner
        d.arc(box(ex - 56, ey - 68, ex + 56, ey + 60), start=180, end=360,
              fill=(70, 40, 20), width=sc(8))
        for dx, dy in ((52, -34), (56, -16)):
            d.line([pt(ex + sign * dx, ey + dy),
                    pt(ex + sign * (dx + 14), ey + dy - 8)],
                   fill=(70, 40, 20), width=sc(5))

    # nose + tiny "o" mouth of pure surprise
    d.polygon([pt(cx - 20, 472), pt(cx + 20, 472), pt(cx, 494)], fill=NOSE)
    d.line([pt(cx, 494), pt(cx, 506)], fill=(150, 84, 60), width=sc(5))
    d.ellipse(box(cx - 13, 506, cx + 13, 534), fill=(120, 56, 48),
              outline=(150, 84, 60), width=sc(4))
    d.ellipse(box(cx - 8, 520, cx + 8, 532), fill=(238, 140, 150))
    # a trembling chin: two tiny quiver arcs under the mouth
    for r in (24, 34):
        d.arc(box(cx - r, 528, cx + r, 528 + r), start=35, end=145,
              fill=(196, 130, 84, 170), width=sc(4))

    # blush
    for sign in (-1, 1):
        bx = cx + sign * 140
        d.ellipse(box(bx - 34, 462, bx + 34, 500), fill=PINK + (120,))
    # ...and a smudge of soil across one cheek, unexplained
    for dx, dy, r in [(-150, 452, 9), (-136, 462, 7), (-160, 466, 6),
                      (-144, 476, 5)]:
        d.ellipse(box(cx + dx - r, dy - r * 0.7, cx + dx + r, dy + r * 0.7),
                  fill=SOIL + (165,))

    # whiskers, trembling slightly
    for sign in (-1, 1):
        for i, dy in enumerate((-16, 2, 20)):
            x0 = cx + sign * 62
            y0 = 486 + dy
            x1 = cx + sign * (196 + i * 8)
            y1 = y0 + dy * 1.6 - 6
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 8
            pts = []
            for j in range(17):
                t = j / 16
                x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t ** 2 * x1
                y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t ** 2 * y1
                pts.append(pt(x, y))
            d.line(pts, fill=(255, 252, 244, 235), width=sc(4))

    # a leaf stuck to its head -- it has no idea how that got there
    paste_rotated(img, leaf_layer(96, 40, LEAF), cx + 66, 212, -38)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse(box(cx + 30, 226, cx + 44, 238), fill=SOIL)

    # warm rim light where the window light catches head and shoulder
    d.arc(box(cx - 186, 216, cx + 186, 576), start=150, end=255,
          fill=(255, 226, 160, 190), width=sc(9))
    d.arc(box(cx - 168, 540, cx + 168, 924), start=165, end=235,
          fill=(255, 226, 160, 130), width=sc(8))

    # one nervous sweat drop, flying off despite the innocent act
    sx, sy = cx + 212, 268
    d.polygon([pt(sx, sy - 30), pt(sx - 15, sy + 12), pt(sx + 15, sy + 12)],
              fill=(150, 205, 235, 225))
    d.ellipse(box(sx - 15, sy - 2, sx + 15, sy + 26),
              fill=(150, 205, 235, 225))
    d.ellipse(box(sx - 8, sy + 2, sx + 1, sy + 16),
              fill=(235, 248, 255, 230))

    # the halo: golden, glowing, and just a little bit crooked
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow, "RGBA")
    gd.ellipse(box(cx - 196, 62, cx + 184, 174), fill=GOLD + (70,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(sc(26))))
    halo = Image.new("RGBA", (sc(320), sc(120)), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo, "RGBA")
    hd.ellipse(box(28, 26, 292, 94), outline=GOLD + (110,), width=sc(26))
    hd.ellipse(box(28, 26, 292, 94), outline=GOLD, width=sc(13))
    hd.ellipse(box(28, 26, 292, 94), outline=(255, 232, 150), width=sc(5))
    halo = halo.filter(ImageFilter.GaussianBlur(sc(1.2)))
    paste_rotated(img, halo, cx - 6, 118, -6)

    # little four-point sparkles twinkling off the halo
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, r in [(cx - 178, 92, 15), (cx + 168, 76, 12), (cx + 128, 150, 9),
                    (cx - 140, 156, 9)]:
        wdt = r * 0.30
        d.polygon([pt(x, y - r), pt(x + wdt, y - wdt), pt(x + r, y),
                   pt(x + wdt, y + wdt), pt(x, y + r), pt(x - wdt, y + wdt),
                   pt(x - r, y), pt(x - wdt, y - wdt)],
                  fill=(255, 238, 170, 235))


def main():
    img = Image.new("RGBA", (sc(W), sc(H)), WALL_TOP + (255,))
    draw_room(img)
    draw_wall_clues(img)
    draw_rug(img)
    soft_shadow(img, 800, 896, 210, 36, alpha=80)
    draw_tipped_pot(img)
    draw_pawprint_trail(img)
    draw_cat(img)

    # gentle warm vignette to finish
    vig = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(box(-260, -200, W + 260, H + 240), fill=(0, 0, 0, 0))
    vd.rectangle(box(0, 0, W, H), outline=(90, 44, 16, 90), width=sc(90))
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(sc(60))))

    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    here = os.path.dirname(os.path.abspath(__file__))
    written = []
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        path = "/output/entry.png"
        out.save(path, "PNG", optimize=True)
        written.append(path)
    local = os.path.join(here, "entry.png")
    try:
        out.save(local, "PNG", optimize=True)
        written.append(local)
    except OSError:
        pass
    if not written:                       # last resort: current directory
        out.save("entry.png", "PNG", optimize=True)
        written.append("entry.png")
    print("wrote", ", ".join(written), f"{W}x{H}")


if __name__ == "__main__":
    main()
