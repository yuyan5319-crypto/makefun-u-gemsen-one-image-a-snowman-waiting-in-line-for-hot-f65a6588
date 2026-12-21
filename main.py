#!/usr/bin/env python3
"""One Image: A Snowman Waiting in Line for Hot Coffee.

Hand-drawn vector-style scene, rasterised with nothing but the Python
standard library (span-filled shapes at 2x, box-downsampled, PNG written
via zlib).  Writes a 1024x1024 entry.png to $MAKEFUN_OUTPUT_DIR or /output.

The joke in one glance: a snowman stands patiently at the back of a cafe
queue -- two customers ahead of him, a steaming HOT COFFEE counter at the
front -- clasping his twig hands, dreaming of a cup, quietly melting into
a little puddle while he waits.
"""

import math
import os
import struct
import sys
import zlib

S = 2                 # supersampling factor
SIZE = 1024
W = SIZE * S
pix = bytearray(W * W * 3)

# ---------------------------------------------------------------- palette
INK = (38, 50, 56)
TEAL_D = (24, 78, 76)
TEAL = (35, 105, 100)
TEAL_L = (64, 140, 132)
CREAM = (252, 240, 214)
WALL_GLOW = (255, 214, 150)
WOOD = (146, 94, 58)
WOOD_D = (110, 68, 40)
WOOD_L = (178, 122, 78)
SNOW = (253, 253, 255)
SNOW_SH = (196, 222, 240)
SNOW_OUT = (43, 74, 92)
RED = (205, 52, 52)
RED_D = (164, 36, 42)
ORANGE = (240, 124, 36)
ORANGE_D = (205, 92, 24)
PINK = (250, 168, 168)
COFFEE = (96, 58, 36)
COFFEE_D = (66, 38, 24)
GOLD = (250, 196, 84)
PALE = (214, 238, 250)

# ------------------------------------------------------------- raster core
def span(y, x0, x1, c):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W, x1)
    if x1 <= x0:
        return
    i = (y * W + x0) * 3
    pix[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def rect(x, y, w, h, c):
    x0, x1 = int(round(x * S)), int(round((x + w) * S))
    for yy in range(int(round(y * S)), int(round((y + h) * S))):
        span(yy, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    cyS, ryS, cxS, rxS = cy * S, ry * S, cx * S, rx * S
    for yy in range(int(math.floor(cyS - ryS)), int(math.ceil(cyS + ryS))):
        t = (yy + 0.5 - cyS) / ryS
        if abs(t) >= 1.0:
            continue
        half = rxS * math.sqrt(1.0 - t * t)
        span(yy, int(round(cxS - half)), int(round(cxS + half)), c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c)


def polygon(pts, c):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(int(math.floor(min(ys))), int(math.ceil(max(ys)))):
        yc = yy + 0.5
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(round(xs[i])), int(round(xs[i + 1])), c)


def line(x1, y1, x2, y2, w, c):
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * w / 2, dx / n * w / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    circle(x1, y1, w / 2, c)
    circle(x2, y2, w / 2, c)


def polyline(pts, w, c):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, c)


def arc(cx, cy, rx, ry, a0, a1, w, c, steps=40):
    pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
            cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
           for i in range(steps + 1)]
    polyline(pts, w, c)


def bezier(p0, p1, p2, p3, w, c, steps=36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    polyline(pts, w, c)


# ------------------------------------------------------------- tiny font
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    " ": ["00000"] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cx, y, s, scale, c):
    x = cx - text_width(s, scale) / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * scale, y + row * scale, scale, scale, c)
        x += 6 * scale


# ------------------------------------------------------------------ props
def draw_cup(cx, cy, w, steam=True):
    """Takeaway coffee cup centred at (cx, cy), w wide, ~1.35w tall."""
    h = w * 1.35
    top, bot = cy - h / 2, cy + h / 2
    if steam:
        for dx in (-w * 0.22, w * 0.05, w * 0.3):
            bezier((cx + dx, top - 14), (cx + dx - 16, top - 44),
                   (cx + dx + 16, top - 66), (cx + dx, top - 96),
                   max(5, w * 0.09), (255, 246, 226))
    polygon([(cx - w / 2, top), (cx + w / 2, top),
             (cx + w * 0.36, bot), (cx - w * 0.36, bot)], SNOW)
    polygon([(cx - w / 2, top), (cx - w * 0.36, bot),
             (cx - w * 0.2, bot), (cx - w * 0.3, top)], SNOW_SH)
    # cardboard sleeve with a heart-ish bean mark
    sy0, sy1 = cy - h * 0.08, cy + h * 0.3
    polygon([(cx - w * 0.455, sy0), (cx + w * 0.455, sy0),
             (cx + w * 0.4, sy1), (cx - w * 0.4, sy1)], (196, 132, 80))
    ellipse(cx, (sy0 + sy1) / 2, w * 0.13, w * 0.17, COFFEE)
    arc(cx, (sy0 + sy1) / 2, w * 0.06, w * 0.16, -70, 70,
        max(3, w * 0.035), CREAM, steps=16)
    rrect(cx - w * 0.56, top - w * 0.14, w * 1.12, w * 0.17, w * 0.07, COFFEE)
    rrect(cx - w * 0.3, top - w * 0.24, w * 0.6, w * 0.13, w * 0.06, COFFEE_D)


def person(x, feet, h, coat, coat_d, skin, hair, style):
    """Simple front-facing customer, eyes glancing right toward the counter."""
    head_r = h * 0.115
    head_cy = feet - h + head_r
    shoulder = head_cy + head_r * 1.25
    hip = feet - h * 0.34
    # legs + shoes
    for dx in (-h * 0.075, h * 0.075):
        rect(x + dx - h * 0.045, hip, h * 0.09, feet - hip - 8, (52, 58, 74))
        ellipse(x + dx + 6, feet - 6, h * 0.075, 9, INK)
    # coat
    polygon([(x - h * 0.17, shoulder), (x + h * 0.17, shoulder),
             (x + h * 0.2, hip + 14), (x - h * 0.2, hip + 14)], coat)
    polygon([(x + h * 0.05, shoulder), (x + h * 0.17, shoulder),
             (x + h * 0.2, hip + 14), (x + h * 0.05, hip + 14)], coat_d)
    line(x, shoulder + 6, x, hip + 10, 5, coat_d)
    for i in range(3):
        circle(x, shoulder + 26 + i * h * 0.11, 5, CREAM)
    # arms
    if style == "cup":      # front of queue: reaching for / holding a cup
        line(x + h * 0.15, shoulder + 16, x + h * 0.3, shoulder + h * 0.2,
             h * 0.075, coat)
        circle(x + h * 0.31, shoulder + h * 0.21, h * 0.04, skin)
        draw_cup(x + h * 0.36, shoulder + h * 0.16, h * 0.13, steam=True)
        line(x - h * 0.15, shoulder + 16, x - h * 0.2, hip - 6,
             h * 0.075, coat)
        circle(x - h * 0.2, hip, h * 0.04, skin)
    elif style == "phone":  # middle of queue: checking the time, impatient
        line(x - h * 0.15, shoulder + 16, x - h * 0.06, shoulder + h * 0.26,
             h * 0.075, coat)
        line(x + h * 0.15, shoulder + 16, x + h * 0.07, shoulder + h * 0.26,
             h * 0.075, coat)
        rrect(x - h * 0.055, shoulder + h * 0.17, h * 0.11, h * 0.17, 6, INK)
        rrect(x - h * 0.04, shoulder + h * 0.19, h * 0.08, h * 0.12, 4,
              (168, 216, 234))
        circle(x - h * 0.05, shoulder + h * 0.3, h * 0.038, skin)
        circle(x + h * 0.06, shoulder + h * 0.3, h * 0.038, skin)
    # head, hair, face
    circle(x, head_cy, head_r, skin)
    arc(x, head_cy - head_r * 0.12, head_r * 0.98, head_r * 0.92,
        180, 360, head_r * 0.52, hair)
    circle(x - head_r * 0.95, head_cy + 4, head_r * 0.3, hair)
    circle(x + head_r * 0.95, head_cy + 4, head_r * 0.3, hair)
    for dx in (head_r * 0.18, head_r * 0.58):
        ellipse(x + dx, head_cy + 4, 5.5, 8, INK)
    arc(x + head_r * 0.34, head_cy + head_r * 0.3, head_r * 0.3,
        head_r * 0.24, 15, 130, 5, (150, 84, 66), steps=20)
    ellipse(x - head_r * 0.55, head_cy + head_r * 0.38, 11, 7, PINK)
    # scarf
    rrect(x - head_r * 0.95, head_cy + head_r * 0.78, head_r * 1.9,
          head_r * 0.55, head_r * 0.26, GOLD if style == "phone" else RED)


def snowman():
    cx = 308
    # melting puddle + drips (the comic stakes)
    ellipse(cx + 6, 918, 222, 36, (140, 196, 228))
    ellipse(cx - 30, 912, 176, 27, PALE)
    ellipse(cx + 150, 930, 62, 14, PALE)
    # body: three snowballs, shaded crescent on the right of each
    for cy, rx, ry in ((762, 178, 162), (592, 136, 124), (398, 114, 106)):
        ellipse(cx + 7, cy + 5, rx + 5, ry + 5, SNOW_OUT)
        ellipse(cx, cy, rx, ry, SNOW)
        # gentle crescent of shade hugging the right edge of each snowball
        ellipse(cx + rx * 0.66, cy + ry * 0.3, rx * 0.3, ry * 0.52,
                (222, 238, 250))
        ellipse(cx + rx * 0.46, cy + ry * 0.28, rx * 0.3, ry * 0.48, SNOW)
    # coal buttons
    for by in (640, 716, 792):
        circle(cx - 58, by, 11, INK)
        circle(cx - 62, by - 4, 3.5, (120, 140, 150))
    # twig arms, hands clasped patiently at his belly, holding his coin
    twig = (104, 70, 44)
    line(cx - 122, 606, cx - 196, 688, 13, twig)
    line(cx - 196, 688, cx - 74, 706, 11, twig)
    line(cx + 122, 606, cx + 190, 676, 13, twig)
    line(cx + 190, 676, cx + 66, 700, 11, twig)
    for sx, sy, ex, ey in ((-74, 706, -44, 688), (-74, 706, -40, 712),
                           (66, 700, 38, 684), (66, 700, 34, 708)):
        line(cx + sx, sy, cx + ex, ey, 7, twig)
    circle(cx - 6, 700, 21, GOLD)
    circle(cx - 6, 700, 21 - 6, (238, 172, 60))
    draw_text(cx - 6, 689, "C", 3.2, (146, 96, 24))
    # scarf: wrap + hanging tail with stripes and fringe
    polygon([(cx + 52, 496), (cx + 118, 512), (cx + 104, 660),
             (cx + 44, 644)], RED)
    for i, yy in enumerate((548, 588, 628)):
        line(cx + 50 - i * 2, yy, cx + 112 - i * 4, yy + 12, 13, CREAM)
    for fx in range(5):
        line(cx + 50 + fx * 13, 648 + fx, cx + 50 + fx * 13, 676 + fx, 6, RED_D)
    rrect(cx - 118, 468, 236, 58, 28, RED)
    for sx in (-78, -26, 26, 78):
        line(cx + sx, 472, cx + sx - 8, 522, 15, CREAM)
    rrect(cx - 118, 468, 236, 16, 8, RED_D)
    # earmuffs
    arc(cx, 392, 118, 108, 185, 355, 13, TEAL_D)
    for mx in (cx - 118, cx + 118):
        circle(mx, 402, 37, TEAL_D)
        circle(mx, 402, 29, TEAL_L)
        circle(mx - 8, 392, 10, (150, 210, 200))
    # face: hopeful eyes glancing right, carrot nose, patient smile
    for ex in (cx + 26, cx + 74):
        ellipse(ex, 382, 11, 15, INK)
        circle(ex + 4, 376, 4, SNOW)
    arc(cx + 26, 356, 17, 11, 195, 340, 6, SNOW_OUT, steps=18)
    arc(cx + 74, 356, 17, 11, 195, 340, 6, SNOW_OUT, steps=18)
    polygon([(cx + 42, 402), (cx + 168, 428), (cx + 40, 434)], ORANGE)
    line(cx + 78, 410, cx + 76, 428, 5, ORANGE_D)
    line(cx + 112, 417, cx + 110, 430, 5, ORANGE_D)
    arc(cx + 44, 438, 34, 24, 18, 128, 7, (150, 84, 66), steps=22)
    ellipse(cx - 52, 430, 24, 14, PINK)
    ellipse(cx + 96, 446, 18, 11, PINK)
    # one brave melt-drip sliding down his cheek
    polygon([(cx - 84, 452), (cx - 72, 452), (cx - 78, 478)], (120, 190, 232))
    circle(cx - 78, 478, 8, (120, 190, 232))
    # dream bubble: the coffee he is waiting for
    for bx, by, br in ((cx + 66, 262, 13), (cx + 38, 228, 19),
                       (cx - 6, 178, 62), (cx - 62, 196, 42),
                       (cx + 52, 196, 44), (cx - 6, 138, 46)):
        circle(bx, by, br + 4, SNOW_OUT)
    for bx, by, br in ((cx + 66, 262, 13), (cx + 38, 228, 19),
                       (cx - 6, 178, 62), (cx - 62, 196, 42),
                       (cx + 52, 196, 44), (cx - 6, 138, 46)):
        circle(bx, by, br, SNOW)
    draw_cup(cx - 6, 188, 74, steam=True)


def scene():
    # cafe wall: warm teal gradient with a soft glow behind the counter
    for y in range(0, 800):
        t = y / 800
        c = tuple(int(TEAL_D[i] + (TEAL_L[i] - TEAL_D[i]) * t)
                  for i in range(3))
        rect(0, y, SIZE, 1, c)
    ellipse(880, 330, 330, 300, (52, 124, 114))
    ellipse(880, 330, 240, 215, (66, 138, 124))
    # window with falling snow, far left
    rrect(34, 86, 218, 308, 26, WOOD_D)
    rrect(50, 102, 186, 276, 18, (168, 208, 234))
    rect(50, 306, 186, 72, SNOW)
    ellipse(112, 310, 58, 20, SNOW)
    ellipse(192, 316, 44, 16, SNOW)
    rect(136, 102, 12, 276, WOOD_D)
    rect(50, 232, 186, 12, WOOD_D)
    for i in range(46):
        sx = 62 + (i * 67) % 164
        sy = 116 + (i * 89) % 240
        circle(sx, sy, 4 + (i % 3), SNOW)
    # string lights across the top
    for x0 in (0, 340, 680):
        bezier((x0, 26), (x0 + 110, 86), (x0 + 230, 86), (x0 + 340, 26),
               4, INK)
        for i in range(1, 8):
            t = i / 8
            bx = x0 + 340 * t
            by = 26 + 118 * t * (1 - t)
            circle(bx, by + 13, 13, (255, 226, 150))
            circle(bx, by + 13, 8, GOLD)
    # menu board: the destination
    rrect(706, 84, 292, 238, 18, WOOD_D)
    rrect(720, 98, 264, 210, 12, (44, 52, 56))
    draw_text(852, 112, "HOT", 10, GOLD)
    draw_text(852, 196, "COFFEE", 7.4, CREAM)
    draw_text(852, 272, "PLEASE WAIT", 3.4, (168, 216, 200))
    # wall clock between window and menu: he has been waiting a while
    circle(612, 196, 56, WOOD_D)
    circle(612, 196, 47, CREAM)
    for i in range(12):
        a = math.radians(i * 30)
        circle(612 + 38 * math.sin(a), 196 - 38 * math.cos(a), 3.5, INK)
    line(612, 196, 612, 164, 7, INK)          # minute hand straight up
    line(612, 196, 640, 210, 7, RED)          # hour hand creeping on
    circle(612, 196, 6, RED)
    # floor: warm planks
    rect(0, 800, SIZE, 224, WOOD)
    for i in range(7):
        rect(0, 800 + i * 34, SIZE, 5, WOOD_D)
    for i in range(9):
        line(i * 140 - 60, 1024, i * 110 + 90, 800, 5, WOOD_D)
    rect(0, 792, SIZE, 12, WOOD_D)
    # queue footprints trailing from the snowman to the counter
    for i, (fx, fy) in enumerate(((470, 936), (548, 922), (618, 906),
                                  (672, 892))):
        ellipse(fx, fy, 17, 8, (96, 62, 38))
        ellipse(fx + 26, fy - 14, 17, 8, (96, 62, 38))
    # counter (right), barista behind it
    circle(946, 452, 44, (244, 196, 158))                    # barista head
    arc(946, 444, 44, 42, 180, 360, 26, COFFEE_D)
    circle(946, 402, 17, COFFEE_D)                            # bun
    for ex in (928, 962):
        ellipse(ex, 456, 5, 7.5, INK)
    arc(945, 468, 15, 11, 15, 140, 5, (150, 84, 66), steps=18)
    ellipse(914, 472, 11, 7, PINK)
    polygon([(896, 500), (996, 500), (1006, 580), (886, 580)], (84, 140, 150))
    polygon([(918, 506), (974, 506), (980, 580), (912, 580)], CREAM)  # apron
    line(902, 522, 842, 566, 24, (84, 140, 150))              # arm to the cup
    circle(838, 568, 13, (244, 196, 158))
    rect(692, 578, 332, 330, WOOD)
    for px in (716, 812, 908):
        rrect(px, 624, 80, 240, 10, WOOD_D)
        rrect(px + 9, 633, 62, 222, 8, WOOD_L)
    rrect(672, 548, 352, 40, 12, WOOD_D)
    rrect(672, 548, 352, 15, 7, WOOD_L)
    # the prize: a big steaming cup on the counter
    draw_cup(806, 492, 86, steam=True)
    # pastry dome beside it
    ellipse(962, 548, 52, 12, WOOD_D)
    arc(962, 548, 48, 44, 180, 360, 7, (196, 228, 240))
    ellipse(946, 536, 22, 13, (222, 164, 96))
    ellipse(978, 538, 18, 11, (196, 132, 80))
    # the queue itself: two customers ahead, snowman patiently last
    person(662, 862, 392, (232, 164, 52), (198, 132, 36),
           (150, 96, 66), (40, 32, 28), "cup")
    person(548, 892, 428, (128, 92, 168), (102, 70, 140),
           (244, 196, 158), (120, 72, 40), "phone")
    snowman()
    # queue rope in the foreground, guiding the eye along the line
    for px, py in ((84, 968), (486, 952), (716, 934)):
        ellipse(px, py + 34, 30, 9, INK)
        rect(px - 6, py - 74, 12, 112, GOLD)
        circle(px, py - 82, 13, GOLD)
        circle(px - 4, py - 86, 4, (255, 240, 190))
    bezier((84, 892), (220, 946), (350, 946), (486, 878), 13, RED)
    bezier((486, 878), (570, 922), (646, 918), (716, 862), 13, RED)
    bezier((84, 892), (220, 946), (350, 946), (486, 878), 5, RED_D)
    bezier((486, 878), (570, 922), (646, 918), (716, 862), 5, RED_D)


# ------------------------------------------------------------------- output
def write_png(path):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((pix[i0 + ch] + pix[i0 + 3 + ch] +
                            pix[i1 + ch] + pix[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    scene()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    # self-check against the gate: whole PNG, 1024x1024, at most 1 MiB
    with open(path, "rb") as fh:
        head = fh.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    w, h = struct.unpack(">II", head[16:24])
    assert (w, h) == (SIZE, SIZE), f"wrong size {w}x{h}"
    assert 0 < size <= 1_048_576, f"file too large: {size}"
    print(f"wrote {path}: {w}x{h}, {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
