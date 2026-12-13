#!/usr/bin/env python3
"""The Cat Is Innocent -- one picture drawn entirely by code.

An orange tabby sits bolt upright with both front paws raised in
surrender, halo slightly askew, brows knitted in pleading innocence
and eyes brimming -- beside a tipped-over flowerpot.  Muddy pawprints
march across the rug from the spilled soil straight to its feet and
climb the wallpaper under the crooked picture; one raised paw is
still smudged with soil and a leaf is stuck to its head.  It has no
idea how any of this happened.

Pure standard library only: the scene is rasterised into an RGB frame
buffer with hand-written shape primitives at 2x supersampling,
box-downsampled to 1024x1024, and encoded as PNG by hand
(zlib + struct).  No third-party packages, no embedded image data.
Deterministic: a fixed seed drives every speckle and fur stroke.
Writes /output/entry.png (creating the directory if needed) plus a
copy of entry.png beside this script when that is writable.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor while drawing
rng = random.Random(20261213)

# ---------------------------------------------------------------- palette
WALL_TOP = (250, 224, 182)
WALL_BOT = (239, 195, 143)
WAINSCOT = (223, 170, 118)
PANEL_LINE = (197, 141, 89)
BASEBOARD = (247, 228, 192)
FLOOR_TOP = (178, 120, 74)
FLOOR_BOT = (156, 100, 59)
FLOOR_LINE = (118, 74, 41)
RUG_OUT = (166, 61, 57)
RUG_MID = (197, 93, 73)
RUG_IN = (179, 75, 65)
RUG_TRIM = (241, 206, 151)
CAT = (245, 159, 65)
CAT_EDGE = (213, 111, 37)
CAT_STRIPE = (197, 95, 29)
CREAM = (255, 239, 215)
PINK = (245, 151, 151)
NOSE = (227, 111, 117)
EYE_GREEN = (83, 161, 93)
EYE_DEEP = (57, 127, 69)
INK = (70, 40, 20)
TERRA = (193, 97, 59)
TERRA_DARK = (155, 69, 39)
TERRA_LIGHT = (217, 129, 85)
SOIL = (85, 57, 37)
SOIL_DARK = (57, 37, 23)
LEAF = (79, 151, 75)
LEAF_DARK = (51, 115, 55)
FLOWER = (247, 151, 171)
FLOWER_CORE = (251, 206, 91)
GOLD = (251, 197, 65)
GOLD_PALE = (255, 233, 151)
WOOD_DARK = (119, 73, 39)
WHITE = (255, 255, 255)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rotate_point(x, y, cx, cy, degrees):
    a = math.radians(degrees)
    dx, dy = x - cx, y - cy
    return (cx + dx * math.cos(a) - dy * math.sin(a),
            cy + dx * math.sin(a) + dy * math.cos(a))


def rotate_points(points, cx, cy, degrees):
    return [rotate_point(x, y, cx, cy, degrees) for x, y in points]


# ------------------------------------------------------------- frame buffer
class Canvas:
    """An RGB frame buffer with scanline shape primitives.

    All drawing coordinates are in final-image units (0..SIZE); the
    buffer itself is SS times larger for antialiasing by downsampling.
    """

    def __init__(self):
        self.n = SIZE * SS
        self.buf = bytearray(self.n * self.n * 3)

    def _span(self, y, x0, x1, colour, alpha):
        """Fill device pixels [x0, x1) on device row y."""
        if y < 0 or y >= self.n:
            return
        x0 = max(0, x0)
        x1 = min(self.n, x1)
        if x1 <= x0:
            return
        base = (y * self.n + x0) * 3
        if alpha >= 255:
            self.buf[base:base + (x1 - x0) * 3] = bytes(colour) * (x1 - x0)
        else:
            inv = 255 - alpha
            r, g, b = colour
            buf = self.buf
            for i in range(base, base + (x1 - x0) * 3, 3):
                buf[i] = (r * alpha + buf[i] * inv) // 255
                buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
                buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255

    def rect(self, x0, y0, x1, y1, colour, alpha=255):
        xa, xb = int(round(x0 * SS)), int(round(x1 * SS))
        for y in range(int(round(y0 * SS)), int(round(y1 * SS))):
            self._span(y, xa, xb, colour, alpha)

    def gradient(self, y0, y1, top, bottom):
        rows = int(round((y1 - y0) * SS))
        for i in range(rows):
            y = int(round(y0 * SS)) + i
            self._span(y, 0, self.n, mix(top, bottom, i / max(1, rows - 1)), 255)

    def ellipse(self, cx, cy, rx, ry, colour, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, int(math.floor(cx - dx)), int(math.ceil(cx + dx)),
                       colour, alpha)

    def polygon(self, points, colour, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        edges = list(zip(pts, pts[1:] + pts[:1]))
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
            yc = y + 0.5
            hits = []
            for (x0, y0), (x1, y1) in edges:
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    hits.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self._span(y, int(math.floor(hits[i])),
                           int(math.ceil(hits[i + 1])), colour, alpha)

    def rounded_rect(self, x0, y0, x1, y1, radius, colour, alpha=255):
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
        self.rect(x0 + r, y0, x1 - r, y1, colour, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, colour, alpha)
        for cx in (x0 + r, x1 - r):
            for cy in (y0 + r, y1 - r):
                self.ellipse(cx, cy, r, r, colour, alpha)

    def line(self, p0, p1, width, colour, alpha=255, caps=True):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        if length < 0.01:
            self.ellipse(p0[0], p0[1], width / 2, width / 2, colour, alpha)
            return
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny),
                      (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)],
                     colour, alpha)
        if caps:
            for px, py in (p0, p1):
                self.ellipse(px, py, width / 2, width / 2, colour, alpha)

    def polyline(self, points, width, colour, alpha=255):
        for p0, p1 in zip(points, points[1:]):
            self.line(p0, p1, width, colour, alpha)

    def bezier(self, p0, control, p1, width, colour, alpha=255, steps=24):
        points = []
        for i in range(steps + 1):
            t = i / steps
            u = 1.0 - t
            points.append((u * u * p0[0] + 2 * u * t * control[0] + t * t * p1[0],
                           u * u * p0[1] + 2 * u * t * control[1] + t * t * p1[1]))
        self.polyline(points, width, colour, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, colour,
            alpha=255, tilt=0.0):
        """Thick elliptical arc, stamped with round brush dabs."""
        sweep = math.radians(end_deg - start_deg)
        steps = max(8, int(abs(sweep) * max(rx, ry) / max(2.0, width * 0.4)))
        for i in range(steps + 1):
            a = math.radians(start_deg) + sweep * i / steps
            x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
            if tilt:
                x, y = rotate_point(x, y, cx, cy, tilt)
            self.ellipse(x, y, width / 2, width / 2, colour, alpha)

    def rotated_ellipse(self, cx, cy, rx, ry, degrees, colour, alpha=255):
        points = []
        for i in range(48):
            a = i / 48 * 2 * math.pi
            points.append(rotate_point(cx + rx * math.cos(a),
                                       cy + ry * math.sin(a), cx, cy, degrees))
        self.polygon(points, colour, alpha)

    def speckles(self, cx, cy, rx, ry, count, colours, r_min, r_max,
                 alpha=255):
        for _ in range(count):
            while True:
                x = cx + rng.gauss(0, rx * 0.55)
                y = cy + rng.gauss(0, ry * 0.55)
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1.0:
                    break
            r = rng.uniform(r_min, r_max)
            self.ellipse(x, y, r, r * 0.7, rng.choice(colours), alpha)


# ------------------------------------------------------------------- room
def draw_room(c):
    c.gradient(0, 690, WALL_TOP, WALL_BOT)
    for x in range(30, SIZE, 64):                       # wallpaper stripes
        c.rect(x, 0, x + 10, 690, (255, 240, 210), alpha=46)
    for gx in range(62, SIZE, 64):                      # wallpaper dots
        for gy in range(46, 660, 64):
            c.ellipse(gx, gy, 3, 3, (210, 150, 96), alpha=60)

    # warm window light slanting in from the upper left
    c.polygon([(0, 0), (430, 0), (760, 690), (180, 690)],
              (255, 236, 180), alpha=52)
    c.polygon([(0, 120), (240, 0), (560, 690), (60, 690)],
              (255, 244, 200), alpha=40)
    for _ in range(46):                                 # dust motes
        x, y = rng.uniform(30, 640), rng.uniform(30, 640)
        if x + y * 0.55 > 760:
            continue
        r = rng.uniform(1.6, 3.6)
        c.ellipse(x, y, r, r, (255, 246, 214), alpha=rng.randint(70, 150))

    # crooked picture frame, upper right -- knocked askew, of course
    cx, cy, tilt = 812, 168, -7

    def pic(points):
        return rotate_points([(cx + x, cy + y) for x, y in points],
                             cx, cy, tilt)

    c.polygon(pic([(-144, -114), (144, -114), (144, 114), (-144, 114)]),
              WOOD_DARK)
    c.polygon(pic([(-120, -90), (120, -90), (120, 90), (-120, 90)]),
              (196, 226, 232))
    sx, sy = rotate_point(cx + 72, cy - 50, cx, cy, tilt)     # sun
    c.ellipse(sx, sy, 26, 26, FLOWER_CORE)
    for dx, dy, rx in ((-62, 58, 30), (-36, 48, 28)):         # cloud
        px, py = rotate_point(cx + dx, cy + dy - 110, cx, cy, tilt)
        c.ellipse(px, py, rx, 13, WHITE, alpha=220)
    c.polygon(pic([(-120, 90), (-40, -4), (40, 90)]), (110, 168, 110))
    c.polygon(pic([(-20, 90), (66, 8), (120, 90)]), (84, 142, 92))

    # small round wall clock, upper left
    c.ellipse(160, 148, 64, 64, WOOD_DARK)
    c.ellipse(160, 148, 55, 55, (255, 248, 232))
    for a in range(0, 360, 30):
        rad = math.radians(a)
        c.line((160 + 46 * math.cos(rad), 148 + 46 * math.sin(rad)),
               (160 + 53 * math.cos(rad), 148 + 53 * math.sin(rad)),
               4, WOOD_DARK)
    c.line((160, 148), (160, 110), 7, (70, 44, 26))
    c.line((160, 148), (190, 161), 7, (70, 44, 26))
    c.ellipse(160, 148, 8, 8, (70, 44, 26))

    # wainscot, panels, baseboard
    c.rect(0, 560, SIZE, 690, WAINSCOT)
    c.rect(0, 560, SIZE, 574, (238, 196, 140))
    for x in range(36, SIZE - 120, 172):
        c.rounded_rect(x, 592, x + 132, 664, 6, PANEL_LINE)
        c.rounded_rect(x + 5, 597, x + 127, 659, 5, WAINSCOT)
    c.rect(0, 674, SIZE, 694, BASEBOARD)

    # wooden floor with perspective seams and grain
    c.gradient(694, SIZE, FLOOR_TOP, FLOOR_BOT)
    for i, y in enumerate(range(694, SIZE, 56)):
        c.line((0, y), (SIZE, y), 3, FLOOR_LINE, alpha=160)
        seam = (i * 263) % SIZE
        c.line((seam, y), (seam - 40, y + 56), 3, FLOOR_LINE, alpha=130)
    for _ in range(130):
        x, y = rng.uniform(0, SIZE), rng.uniform(700, SIZE - 6)
        c.line((x, y), (x + rng.uniform(30, 110), y + rng.uniform(-3, 3)),
               2, (140, 92, 52), alpha=90)


def draw_rug(c):
    cx, cy, rx, ry = 500, 878, 452, 128
    c.ellipse(cx, cy, rx, ry, RUG_OUT)
    c.ellipse(cx, cy, rx - 26, ry - 16, RUG_MID)
    c.arc(cx, cy, rx - 58, ry - 34, 0, 360, 5, RUG_TRIM)
    c.ellipse(cx, cy, rx - 150, ry - 58, RUG_IN)
    for i in range(28):                                 # diamond border
        a = i / 28 * 2 * math.pi
        x, y = cx + (rx - 42) * math.cos(a), cy + (ry - 25) * math.sin(a)
        c.polygon([(x, y - 9), (x + 9, y), (x, y + 9), (x - 9, y)], RUG_TRIM)
    for _ in range(500):                                # woven speckle
        a = rng.uniform(0, 2 * math.pi)
        t = math.sqrt(rng.uniform(0, 1))
        c.ellipse(cx + (rx - 8) * t * math.cos(a),
                  cy + (ry - 6) * t * math.sin(a), 2, 1.4,
                  (255, 220, 180), alpha=36)


# ------------------------------------------------------- the crime scene
def draw_leaf(c, cx, cy, length, width, degrees, colour=LEAF):
    points = []
    for i in range(25):
        t = i / 24
        half = width / 2 * math.sin(math.pi * t) ** 0.8
        points.append((-length / 2 + length * t, -half))
    for i in range(24, -1, -1):
        t = i / 24
        half = width / 2 * math.sin(math.pi * t) ** 0.8
        points.append((-length / 2 + length * t, half))
    c.polygon(rotate_points([(cx + x, cy + y) for x, y in points],
                            cx, cy, degrees), colour)
    tip_a = rotate_point(cx - length / 2 + 4, cy, cx, cy, degrees)
    tip_b = rotate_point(cx + length / 2 - 4, cy, cx, cy, degrees)
    c.line(tip_a, tip_b, 3, LEAF_DARK)
    for i in range(1, 6):
        t = i / 6
        x = cx - length / 2 + length * t
        half = width / 2 * math.sin(math.pi * t) ** 0.8 * 0.8
        for sign in (-1, 1):
            c.line(rotate_point(x, cy, cx, cy, degrees),
                   rotate_point(x + 12, cy + sign * half, cx, cy, degrees),
                   2, LEAF_DARK)


def draw_flower(c, cx, cy, r):
    for i in range(6):
        a = i / 6 * 2 * math.pi
        c.ellipse(cx + r * 0.58 * math.cos(a), cy + r * 0.58 * math.sin(a),
                   r * 0.46, r * 0.46, FLOWER)
    c.ellipse(cx, cy, r * 0.34, r * 0.34, FLOWER_CORE)
    c.speckles(cx, cy, r * 0.3, r * 0.3, 14, [(160, 104, 30)], 1.5, 2.5)


def draw_tipped_pot(c):
    # soil spill first, under everything
    for x, y, rx, ry in [(742, 842, 150, 42), (668, 862, 96, 30),
                         (812, 866, 110, 32), (716, 884, 130, 30)]:
        c.ellipse(x, y, rx, ry, SOIL)
    c.speckles(740, 862, 190, 42, 420,
               [SOIL_DARK, (112, 78, 48), (140, 104, 66)], 2, 6)

    # the pot itself, drawn upright in local coords then knocked over
    cx, cy, tilt = 838, 782, 102

    def pot(points):
        return rotate_points([(cx + x, cy + y) for x, y in points],
                             cx, cy, tilt)

    c.polygon(pot([(-88, -87), (88, -87), (66, 135), (-66, 135)]), TERRA)
    c.polygon(pot([(-88, -87), (-28, -87), (-38, 135), (-66, 135)]),
              TERRA_LIGHT)
    c.polygon(pot([(56, -87), (88, -87), (66, 135), (48, 135)]), TERRA_DARK)
    for y, h, colour in [(-15, 16, RUG_TRIM), (13, 8, TERRA_DARK),
                         (73, 16, RUG_TRIM)]:           # painted bands
        t0, t1 = (y + 87) / 222, (y + h + 87) / 222
        c.polygon(pot([(-88 + 22 * t0, y), (88 - 22 * t0, y),
                       (88 - 22 * t1, y + h), (-88 + 22 * t1, y + h)]), colour)
    rim_x, rim_y = rotate_point(cx, cy - 102, cx, cy, tilt)
    c.rotated_ellipse(rim_x, rim_y, 106, 30, tilt, TERRA_DARK)
    c.rotated_ellipse(rim_x, rim_y, 88, 22, tilt, SOIL_DARK)
    c.rotated_ellipse(rim_x, rim_y, 74, 16, tilt, SOIL)
    crack = [(10, -73), (-2, -35), (16, 3), (0, 45), (12, 87)]
    c.polyline([rotate_point(cx + x, cy + y, cx, cy, tilt)
                for x, y in crack], 4, (96, 44, 24))
    c.line(rotate_point(cx + 16, cy + 3, cx, cy, tilt),
           rotate_point(cx + 46, cy + 25, cx, cy, tilt), 3, (96, 44, 24))

    # broken shards
    for x, y, r, ang in [(636, 812, 34, 20), (700, 796, 24, -30),
                         (606, 858, 26, 55), (918, 902, 30, 10)]:
        shard = [(-r, r * 0.6), (-r * 0.2, -r), (r, -r * 0.3), (r * 0.5, r * 0.8)]
        c.polygon(rotate_points([(x + dx, y + dy) for dx, dy in shard],
                                x, y, ang), TERRA)
        facet = [(-r, r * 0.6), (-r * 0.2, -r), (r * 0.1, r * 0.2)]
        c.polygon(rotate_points([(x + dx, y + dy) for dx, dy in facet],
                                x, y, ang), TERRA_LIGHT)

    # the plant, sprawled out of the mouth across the floor
    for (x0, y0), (x1, y1) in [((742, 800), (648, 748)),
                               ((750, 816), (664, 812)),
                               ((736, 824), (640, 872)),
                               ((762, 790), (700, 700))]:
        c.bezier((x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 26), (x1, y1),
                 7, LEAF_DARK)
    for x, y, ln, wd, ang in [(648, 742, 118, 46, 24), (700, 706, 104, 42, -18),
                              (662, 812, 112, 44, 6), (646, 876, 108, 42, -24),
                              (716, 760, 96, 38, 42), (770, 726, 92, 36, 58)]:
        draw_leaf(c, x, y, ln, wd, ang)
    for x, y, r in [(626, 730, 34), (688, 688, 30), (622, 884, 30)]:
        draw_flower(c, x, y, r)
    draw_leaf(c, 540, 918, 44, 26, -32, colour=(246, 170, 186))  # stray petal


def pawprint(c, cx, cy, size, degrees, alpha, colour):
    def place(dx, dy):
        return rotate_point(cx + dx * size, cy + dy * size, cx, cy, degrees)

    px, py = place(0, 0.34)                             # main pad
    c.rotated_ellipse(px, py, size * 0.44, size * 0.33, degrees,
                      colour, alpha=alpha)
    for dx, dy, r in [(-0.66, -0.34, 0.20), (-0.24, -0.62, 0.22),
                      (0.24, -0.62, 0.22), (0.66, -0.34, 0.20)]:
        px, py = place(dx, dy)
        c.rotated_ellipse(px, py, r * size, r * size * 1.3, degrees,
                          colour, alpha=alpha)


def draw_clues(c):
    # two faint muddy prints climb the wallpaper under the crooked picture
    pawprint(c, 724, 348, 24, -14, 105, (122, 84, 50))
    pawprint(c, 766, 452, 26, 10, 140, (110, 74, 44))
    # THE clue: prints march across the rug from the soil to the cat's
    # feet, alternating left/right and fresher (darker) as they approach
    for x, y, size, ang, alpha in [(812, 930, 30, -72, 205),
                                   (726, 952, 31, -88, 222),
                                   (642, 932, 32, -74, 238),
                                   (562, 954, 33, -86, 250)]:
        pawprint(c, x, y, size, ang, alpha, (46, 28, 16))


# ------------------------------------------------------------------- cat
def fur_strokes(c, cx, cy, rx, ry, count):
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi)
        t = math.sqrt(rng.uniform(0.15, 0.96))
        x, y = cx + rx * t * math.cos(a), cy + ry * t * math.sin(a)
        ang = math.radians(rng.uniform(65, 115))
        ln = rng.uniform(10, 22)
        c.line((x, y), (x + ln * math.cos(ang), y + ln * math.sin(ang)),
               3, CAT_STRIPE, alpha=52)


def stripe(c, cx, cy, length, width, degrees):
    c.rotated_ellipse(cx, cy, length / 2, width / 2, degrees, CAT_STRIPE)


def raised_paw(c, shoulder, paw, muddy):
    """One front leg raised in surrender, pink pads to the viewer."""
    c.line(shoulder, paw, 74, CAT_EDGE)
    c.line(shoulder, paw, 62, CAT)
    px, py = paw
    c.ellipse(px, py, 55, 61, CAT_EDGE)
    c.ellipse(px, py, 50, 56, CAT)
    for dx in (-30, 0, 30):                             # toe beans
        c.ellipse(px + dx, py - 31, 13, 15, PINK)
    c.ellipse(px, py + 17, 24, 23, PINK)                # main pad
    if muddy:
        c.speckles(px, py + 6, 44, 50, 20, [SOIL], 3, 7, alpha=190)
        c.ellipse(px + 25, py + 65, 7, 13, SOIL)        # a drip of soil


def draw_cat(c):
    cx = 392
    c.ellipse(cx + 10, 928, 240, 40, (60, 30, 10), alpha=70)   # soft shadow
    c.ellipse(cx + 10, 928, 190, 30, (60, 30, 10), alpha=50)

    # tail curling round the side, tip dark with soil
    tail = []
    for i in range(41):
        t = i / 40
        a = math.radians(140 - 150 * t)
        tail.append((cx + 196 * math.cos(a) + 30 * t,
                     800 - 118 * math.sin(a) + 96 * t))
    c.polyline(tail, 58, CAT_EDGE)
    c.polyline(tail, 46, CAT)
    for i in range(8, 38, 8):                           # tail stripes
        x, y = tail[i]
        c.line((x - 20, y - 8), (x + 20, y + 10), 11, CAT_STRIPE)
    tx, ty = tail[-1]
    c.ellipse(tx, ty, 26, 26, CAT)
    c.ellipse(tx + 1, ty + 9, 21, 15, SOIL)

    # body: a round, upright, very well-behaved loaf
    c.ellipse(cx, 732, 171, 195, CAT_EDGE)
    c.ellipse(cx, 732, 166, 190, CAT)
    fur_strokes(c, cx, 730, 158, 182, 240)
    c.ellipse(cx, 769, 104, 149, CREAM)                 # belly
    c.speckles(cx + 56, 868, 34, 22, 10, [SOIL], 5, 12, alpha=120)
    for x, y, ln, ang in [(cx - 140, 660, 62, -32), (cx + 140, 660, 62, 32),
                          (cx - 150, 740, 58, -18), (cx + 150, 740, 58, 18)]:
        stripe(c, x, y, ln, 17, ang)

    # hind feet planted neatly in front, toes lined up like an alibi
    for fx in (cx - 108, cx + 108):
        c.ellipse(fx, 899, 69, 40, CAT_EDGE)
        c.ellipse(fx, 899, 64, 35, CAT)
        c.ellipse(fx, 917, 44, 15, CREAM)
        for dx in (-34, 0, 34):
            c.line((fx + dx, 880), (fx + dx, 906), 5, CAT_EDGE)
    c.speckles(cx + 108, 916, 52, 16, 12, [SOIL], 2.5, 6, alpha=175)

    # both front paws UP -- "wasn't me" (the right one is muddy)
    raised_paw(c, (cx - 128, 636), (cx - 228, 452), muddy=False)
    raised_paw(c, (cx + 128, 636), (cx + 232, 452), muddy=True)

    # ears
    for sign in (-1, 1):
        ex = cx + sign * 128
        c.polygon([(ex - 66, 300), (ex + sign * 34, 158), (ex + 78, 282)],
                  CAT)
        c.line((ex - 66, 300), (ex + sign * 34, 158), 6, CAT_EDGE)
        c.line((ex + sign * 34, 158), (ex + 78, 282), 6, CAT_EDGE)
        c.polygon([(ex - 34, 288), (ex + sign * 26, 196), (ex + 46, 276)],
                  PINK)
        c.line((ex + sign * 34, 158), (ex + sign * 52, 128), 6, CAT_EDGE)

    # head
    c.ellipse(cx, 396, 189, 183, CAT_EDGE)
    c.ellipse(cx, 396, 184, 178, CAT)
    fur_strokes(c, cx, 396, 176, 170, 200)
    for dx, ln in [(-64, 52), (0, 62), (64, 52)]:       # forehead stripes
        stripe(c, cx + dx, 262, ln, 16, 90)
    for sign in (-1, 1):                                # cheek stripes
        stripe(c, cx + sign * 152, 420, 54, 15, sign * -14)
        stripe(c, cx + sign * 146, 472, 48, 15, sign * 10)
    c.ellipse(cx, 497, 104, 69, CREAM)                  # muzzle

    # pleading eyebrows: inner ends lifted and knitted, outer ends drooping
    for sign in (-1, 1):
        c.bezier((cx + sign * 24, 300), (cx + sign * 84, 312),
                 (cx + sign * 140, 358), 11, CAT_STRIPE)

    # enormous blameless eyes, gazing up at the viewer and brimming
    for sign in (-1, 1):
        ex, ey = cx + sign * 84, 392
        c.ellipse(ex, ey, 57, 67, CAT_EDGE)
        c.ellipse(ex, ey, 52, 62, WHITE)
        c.ellipse(ex, ey - 8, 38, 48, EYE_GREEN)        # iris rides high
        c.ellipse(ex, ey - 30, 36, 26, EYE_DEEP)
        c.ellipse(ex, ey - 8, 17, 34, (24, 24, 28))     # pupil
        c.ellipse(ex - 9, ey - 35, 13, 13, WHITE)       # highlights
        c.ellipse(ex + 19, ey + 13, 7, 7, WHITE, alpha=220)
        c.arc(ex, ey + 14, 44, 44, 25, 155, 6, (190, 230, 240), alpha=200)
        c.arc(ex, ey - 4, 56, 64, 180, 360, 8, INK)     # upper lash line
        for dx, dy in ((52, -34), (56, -16)):           # lash flicks
            c.line((ex + sign * dx, ey + dy),
                   (ex + sign * (dx + 14), ey + dy - 8), 5, INK)

    # nose + tiny "o" mouth of pure surprise
    c.polygon([(cx - 20, 472), (cx + 20, 472), (cx, 494)], NOSE)
    c.line((cx, 494), (cx, 506), 5, (150, 84, 60))
    c.ellipse(cx, 520, 15, 16, (150, 84, 60))
    c.ellipse(cx, 520, 12, 13, (120, 56, 48))
    c.ellipse(cx, 526, 8, 6, (238, 140, 150))
    for r in (24, 34):                                  # trembling chin
        c.arc(cx, 528, r, r * 0.55, 35, 145, 4, (196, 130, 84), alpha=170)

    for sign in (-1, 1):                                # blush
        c.ellipse(cx + sign * 140, 481, 34, 19, PINK, alpha=120)
    c.speckles(cx - 128, 462, 20, 16, 8, [SOIL], 3.5, 8, alpha=165)

    for sign in (-1, 1):                                # whiskers
        for i, dy in enumerate((-16, 2, 20)):
            x0, y0 = cx + sign * 62, 486 + dy
            x1, y1 = cx + sign * (196 + i * 8), y0 + dy * 1.6 - 6
            c.bezier((x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 8), (x1, y1),
                     4, (255, 252, 244), alpha=235)

    # a leaf stuck to its head -- it has no idea how that got there
    draw_leaf(c, cx + 66, 212, 96, 40, -38)
    c.ellipse(cx + 37, 232, 7, 6, SOIL)

    # warm rim light where the window light catches head and shoulder
    c.arc(cx, 396, 186, 180, 150, 255, 9, (255, 226, 160), alpha=190)
    c.arc(cx, 732, 168, 192, 165, 235, 8, (255, 226, 160), alpha=130)

    # one nervous sweat drop, flying off despite the innocent act
    sx, sy = cx + 212, 268
    c.polygon([(sx, sy - 30), (sx - 15, sy + 12), (sx + 15, sy + 12)],
              (150, 205, 235), alpha=225)
    c.ellipse(sx, sy + 12, 15, 14, (150, 205, 235), alpha=225)
    c.ellipse(sx - 4, sy + 9, 5, 7, (235, 248, 255), alpha=230)

    # the halo: golden, glowing, and just a little bit crooked
    c.arc(cx - 6, 118, 132, 34, 0, 360, 40, GOLD, alpha=26, tilt=-6)
    c.arc(cx - 6, 118, 132, 34, 0, 360, 22, GOLD, alpha=110, tilt=-6)
    c.arc(cx - 6, 118, 132, 34, 0, 360, 13, GOLD, tilt=-6)
    c.arc(cx - 6, 118, 132, 34, 0, 360, 5, GOLD_PALE, tilt=-6)
    for x, y, r in [(cx - 178, 92, 15), (cx + 168, 76, 12),
                    (cx + 128, 150, 9), (cx - 140, 156, 9)]:
        w = r * 0.30                                    # four-point sparkle
        c.polygon([(x, y - r), (x + w, y - w), (x + r, y), (x + w, y + w),
                   (x, y + r), (x - w, y + w), (x - r, y), (x - w, y - w)],
                  (255, 238, 170), alpha=235)


# ------------------------------------------------------------ PNG encoding
def downsample(canvas):
    """Box-average the SSx frame buffer down to SIZE x SIZE RGB bytes."""
    n, buf = canvas.n, canvas.buf
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        row0 = (y * SS) * n * 3
        row1 = (y * SS + 1) * n * 3
        base = y * SIZE * 3
        for x in range(SIZE):
            i0 = row0 + x * SS * 3
            i1 = row1 + x * SS * 3
            j = base + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) // 4
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) // 4
    return bytes(out)


def png_bytes(rgb):
    stride = SIZE * 3
    raw = b"".join(b"\x00" + rgb[y * stride:(y + 1) * stride]
                   for y in range(SIZE))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    canvas = Canvas()
    canvas.rect(0, 0, SIZE, SIZE, WALL_TOP)
    draw_room(canvas)
    draw_rug(canvas)
    canvas.ellipse(800, 896, 210, 36, (60, 30, 10), alpha=60)
    canvas.ellipse(800, 896, 160, 26, (60, 30, 10), alpha=45)
    draw_tipped_pot(canvas)
    draw_clues(canvas)
    draw_cat(canvas)

    data = png_bytes(downsample(canvas))
    written = []
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(data)
        written.append("/output/entry.png")
    except OSError:
        pass
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "entry.png")
    try:
        with open(local, "wb") as fh:
            fh.write(data)
        written.append(local)
    except OSError:
        pass
    if not written:
        with open("entry.png", "wb") as fh:
            fh.write(data)
        written.append("entry.png")
    print("wrote", ", ".join(written), "%dx%d" % (SIZE, SIZE),
          "%d bytes" % len(data))


if __name__ == "__main__":
    main()
