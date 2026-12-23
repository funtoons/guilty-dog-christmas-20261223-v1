#!/usr/bin/env python3
"""Caught Red-Pawed: a guilty dog pretending to wait politely for Christmas dinner.

Stdlib only. Draws flat-vector shapes into a 2x supersampled buffer,
box-downscales to 1024x1024 and writes /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024
BW = BH = W * S
buf = bytearray(BW * BH * 3)

# palette
CREAM   = (250, 238, 214)
WALL    = (247, 226, 190)
WALL_D  = (238, 210, 166)
FLOOR   = (146, 92, 58)
FLOOR_D = (124, 76, 46)
GREEN   = (24, 92, 58)
GREEN_D = (16, 66, 42)
GREEN_L = (38, 120, 74)
RED     = (178, 34, 44)
RED_D   = (138, 24, 34)
RED_L   = (205, 58, 62)
GOLD    = (222, 158, 62)
GOLD_D  = (196, 128, 44)
GOLD_L  = (240, 186, 96)
BROWN   = (112, 66, 36)
BROWN_D = (82, 46, 24)
MUZZLE  = (250, 226, 182)
WHITE   = (255, 252, 244)
INK     = (43, 30, 24)
GRAVY   = (122, 62, 30)
GRAVY_L = (150, 84, 40)
SILVER  = (196, 202, 210)
SILVER_D= (150, 158, 170)
PINK    = (238, 130, 140)
PEA     = (84, 168, 74)
CARROT  = (236, 122, 40)
BONE    = (252, 246, 226)
PUDDING = (92, 52, 34)
SKY     = (28, 52, 92)


def put(x, y, c):
    if 0 <= x < BW and 0 <= y < BH:
        i = (y * BW + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    y = int(round(y))
    if y < 0 or y >= BH:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(BW - 1, int(round(x1)))
    if x1 < x0:
        return
    i = (y * BW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        span(y, cx - dx, cx + dx, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, rx, ry, thick, c):
    cx, cy, rx, ry, thick = cx * S, cy * S, rx * S, ry * S, thick * S
    y0, y1 = int(cy - ry), int(cy + ry)
    irx, iry = rx - thick, ry - thick
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        ti = (y - cy) / iry if iry > 0 else 2
        if abs(ti) < 1:
            dxi = irx * math.sqrt(max(0.0, 1 - ti * ti))
            span(y, cx - dx, cx - dxi, c)
            span(y, cx + dxi, cx + dx, c)
        else:
            span(y, cx - dx, cx + dx, c)


def poly(points, c):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def line(x1, y1, x2, y2, thick, c):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, c)


def arc(cx, cy, rx, ry, a0, a1, thick, c):
    steps = max(8, int(abs(a1 - a0) * 60))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), thick / 2, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c)


def splat(cx, cy, r, c):
    circle(cx, cy, r, c)
    for a, d, rr in ((0.3, 1.25, 0.42), (1.6, 1.35, 0.34), (2.9, 1.2, 0.46),
                     (4.2, 1.4, 0.3), (5.4, 1.25, 0.38)):
        circle(cx + r * d * math.cos(a), cy + r * d * 0.55 * math.sin(a), r * rr, c)


def pawprint(cx, cy, s, c, flip=1):
    ellipse(cx, cy, 13 * s, 10 * s, c)
    for dx, dy in ((-16, -12), (-6, -17), (5, -17), (15, -11)):
        ellipse(cx + dx * s * flip, cy + dy * s, 5.5 * s, 7 * s, c)


# tiny 5x7 bitmap font for the speech bubble
FONT = {
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    ',': ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    '?': ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def text(s, x, y, px, c):
    cx = x
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == '1':
                    rect(cx + col * px, y + row * px, px, px, c)
        cx += 6 * px


def draw():
    # ---- room ----
    rect(0, 0, 1024, 1024, WALL)
    for i in range(9):  # subtle wallpaper stripes
        rect(40 + i * 118, 0, 46, 760, WALL_D)
    rect(0, 742, 1024, 282, FLOOR)
    for i in range(6):
        line(0, 780 + i * 44, 1024, 780 + i * 44, 4, FLOOR_D)
    rect(0, 730, 1024, 16, BROWN_D)

    # window with night sky, top right
    rrect(796, 56, 196, 236, 14, BROWN_D)
    rrect(812, 72, 164, 204, 8, SKY)
    circle(930, 122, 26, (250, 240, 200))
    circle(918, 114, 22, SKY)
    for sx, sy in ((840, 104), (876, 150), (848, 206), (946, 196), (902, 244), (838, 252)):
        circle(sx, sy, 4, WHITE)
    rect(888, 72, 8, 204, BROWN_D)
    rect(812, 168, 164, 8, BROWN_D)
    poly([(796, 56), (850, 56), (826, 292), (796, 292)], RED_D)
    poly([(992, 56), (938, 56), (962, 292), (992, 292)], RED_D)

    # garland with lights across the top
    for i in range(28):
        x = 14 + i * 37
        y = 30 + 26 * math.sin(i / 27 * math.pi)
        circle(x, y, 17, GREEN if i % 2 else GREEN_D)
    for i, c in enumerate((RED_L, GOLD_L, (90, 170, 240), PINK, (150, 230, 150)) * 6):
        x = 32 + i * 34
        y = 44 + 26 * math.sin(i / 28 * math.pi)
        circle(x, y, 8, c)
        circle(x - 2, y - 2, 3, WHITE)

    # ---- Christmas tree, left (slightly ransacked) ----
    rect(118, 664, 34, 62, BROWN_D)
    for cx, cy, w, h in ((135, 560, 250, 190), (135, 440, 205, 180), (135, 330, 155, 165)):
        poly([(cx - w / 2, cy + h / 2), (cx + w / 2, cy + h / 2), (cx, cy - h / 2)], GREEN)
        poly([(cx - w / 2, cy + h / 2), (cx, cy + h / 2), (cx, cy - h / 2)], GREEN_D)
    # star, knocked crooked
    sx, sy = 152, 228
    star = []
    for i in range(10):
        a = -math.pi / 2 + 0.5 + i * math.pi / 5
        r = 34 if i % 2 == 0 else 15
        star.append((sx + r * math.cos(a), sy + r * math.sin(a)))
    poly(star, GOLD_L)
    for bx, by, c in ((100, 350, RED_L), (168, 392, GOLD_L), (82, 452, (90, 170, 240)),
                      (190, 478, PINK), (118, 528, GOLD_L), (206, 566, RED_L),
                      (58, 586, PINK), (150, 616, (90, 170, 240))):
        circle(bx, by, 13, c)
        circle(bx - 4, by - 4, 4, WHITE)
    arc(135, 470, 86, 26, 0.15, math.pi - 0.15, 6, GOLD_L)
    arc(135, 590, 112, 30, 0.15, math.pi - 0.15, 6, GOLD_L)
    # fallen bauble + tinsel trail from tree toward the table
    circle(268, 742, 15, RED_L)
    circle(263, 737, 5, WHITE)
    for i in range(9):
        circle(292 + i * 26, 756 - 10 * math.sin(i * 1.1), 6, GOLD_L if i % 2 else PINK)

    # ---- chair back behind the dog ----
    rrect(330, 196, 364, 470, 46, BROWN_D)
    rrect(352, 218, 320, 426, 36, (140, 84, 48))
    for gx in (412, 512, 612):
        rect(gx - 7, 236, 14, 390, BROWN_D)
    circle(512, 196, 26, GOLD)
    circle(352, 216, 18, GOLD)
    circle(672, 216, 18, GOLD)

    # ---- the dog ----
    # body
    ellipse(512, 668, 196, 190, GOLD)
    ellipse(512, 700, 150, 150, GOLD_L)
    # hidden drumstick peeking out behind his back, right side
    ellipse(738, 556, 56, 44, (168, 92, 44))
    ellipse(720, 542, 32, 24, (196, 118, 58))
    line(778, 584, 828, 626, 17, BONE)
    circle(834, 632, 16, BONE)
    circle(818, 646, 15, BONE)
    # ears, drooping low (guilty)
    ellipse(344, 420, 62, 148, BROWN)
    ellipse(680, 420, 62, 148, BROWN)
    ellipse(352, 440, 36, 112, BROWN_D)
    ellipse(672, 440, 36, 112, BROWN_D)
    # head
    ellipse(512, 392, 186, 172, GOLD)
    ellipse(512, 330, 150, 112, GOLD_L)
    # crooked Santa hat
    poly([(404, 262), (560, 214), (688, 150), (620, 262)], RED)
    poly([(620, 262), (688, 150), (724, 196), (668, 282)], RED_D)
    circle(722, 202, 30, WHITE)
    rrect(392, 238, 248, 52, 24, WHITE)
    # tinsel tangled round one ear
    for i in range(7):
        a = i / 6 * math.pi * 1.5 + 0.4
        circle(672 + 52 * math.cos(a), 512 + 30 * math.sin(a), 9,
               GOLD_L if i % 2 else PINK)
    # muzzle
    ellipse(512, 486, 112, 82, MUZZLE)
    ellipse(512, 452, 58, 34, INK)          # nose
    ellipse(492, 440, 18, 10, (110, 92, 84))
    line(512, 482, 512, 506, 6, BROWN_D)
    # gravy smeared on one cheek and dripping off the chin
    splat(588, 496, 21, GRAVY)
    ellipse(470, 552, 34, 15, GRAVY)
    line(458, 552, 452, 590, 10, GRAVY)
    line(548, 548, 554, 580, 8, GRAVY_L)
    # nervous toothy grin
    rrect(452, 506, 120, 40, 16, WHITE)
    for tx in (476, 500, 524, 548):
        line(tx, 510, tx, 542, 4, SILVER_D)
    line(454, 526, 570, 526, 4, SILVER_D)
    arc(512, 506, 62, 22, 0.15, math.pi - 0.15, 6, BROWN_D)
    line(452, 506, 572, 506, 6, BROWN_D)
    # eyes: huge, pupils slid hard to the side
    for ex in (436, 588):
        ellipse(ex, 382, 44, 50, WHITE)
        circle(ex - 22, 376, 19, INK)
        circle(ex - 28, 368, 6, WHITE)
    # raised, uneven brows
    arc(436, 330, 46, 26, math.pi * 1.12, math.pi * 1.88, 11, BROWN_D)
    arc(588, 318, 46, 26, math.pi * 1.12, math.pi * 1.88, 11, BROWN_D)
    # blush of shame
    ellipse(392, 468, 30, 17, PINK)
    ellipse(632, 468, 30, 17, PINK)
    # sweat drops
    for dx, dy in ((322, 330), (706, 318), (338, 392)):
        poly([(dx, dy - 22), (dx - 11, dy + 8), (dx + 11, dy + 8)], (120, 196, 240))
        circle(dx, dy + 8, 11, (120, 196, 240))

    # napkin bib, formally tucked in, gravy-spotted
    poly([(428, 576), (596, 576), (560, 772), (464, 772)], WHITE)
    poly([(428, 576), (512, 576), (488, 772), (464, 772)], (240, 232, 214))
    splat(488, 622, 22, GRAVY)
    splat(552, 652, 15, GRAVY_L)
    splat(464, 664, 11, RED)
    # bow tie above the bib
    poly([(512, 566), (452, 538), (452, 594)], RED)
    poly([(512, 566), (572, 538), (572, 594)], RED)
    circle(512, 566, 15, RED_D)

    # ---- table ----
    poly([(70, 1024), (150, 700), (874, 700), (954, 1024)], RED)
    poly([(70, 1024), (150, 700), (512, 700), (512, 1024)], RED_D)
    ellipse(512, 704, 372, 62, WHITE)                    # tabletop cloth
    ellipse(512, 698, 372, 58, CREAM)
    for i in range(11):                                  # cloth fringe folds
        x = 150 + i * 72
        line(x, 726, x - 26, 1024, 7, RED_D if i % 2 else RED_L)

    # gravy paw prints marching across the cloth to the dog
    pawprint(238, 946, 1.25, GRAVY)
    pawprint(330, 884, 1.15, GRAVY, flip=-1)
    pawprint(420, 946, 1.25, GRAVY)
    pawprint(300, 790, 0.95, GRAVY_L, flip=-1)
    pawprint(700, 920, 1.2, GRAVY, flip=-1)
    pawprint(792, 852, 1.05, GRAVY)

    # ---- ruined dinner on the table ----
    # the empty platter with a picked-clean turkey skeleton
    ellipse(512, 742, 196, 52, SILVER)
    ellipse(512, 734, 178, 44, WHITE)
    ellipse(512, 730, 150, 34, (244, 236, 216))
    ellipse(512, 734, 132, 28, GRAVY)          # gravy pool under the bones
    ellipse(512, 730, 110, 22, GRAVY_L)
    # ribcage arcs, outlined so they read against the platter
    for i, rx in enumerate((104, 86, 68, 50)):
        arc(512, 728, rx, 52 - i * 5, math.pi * 1.02, math.pi * 1.98, 15, BROWN_D)
    for i, rx in enumerate((104, 86, 68, 50)):
        arc(512, 728, rx, 52 - i * 5, math.pi * 1.02, math.pi * 1.98, 9, BONE)
    line(408, 728, 616, 728, 16, BROWN_D)
    line(408, 728, 616, 728, 10, BONE)
    # leftover drumstick bones sticking up
    for x1, y1, x2, y2 in ((438, 720, 400, 656), (592, 720, 632, 658)):
        line(x1, y1, x2, y2, 20, BROWN_D)
        line(x1, y1, x2, y2, 13, BONE)
        circle(x2 - 4, y2 - 6, 15, BROWN_D)
        circle(x2 + 12, y2 - 12, 14, BROWN_D)
        circle(x2 - 4, y2 - 6, 10, BONE)
        circle(x2 + 12, y2 - 12, 9, BONE)
    # a single sad sprout left behind
    circle(512, 668, 15, PEA)
    arc(512, 668, 15, 15, 0.4, 2.6, 4, GREEN_D)

    # tipped gravy boat, spilling
    ellipse(252, 724, 62, 30, WHITE)
    ellipse(252, 718, 48, 21, GRAVY)
    poly([(300, 706), (356, 728), (306, 740)], WHITE)
    splat(372, 744, 26, GRAVY)
    line(356, 736, 420, 756, 13, GRAVY)
    # overturned peas bowl
    ellipse(761, 686, 52, 34, (70, 120, 180))
    ellipse(761, 672, 52, 16, (96, 148, 205))
    ellipse(761, 670, 40, 11, PEA)
    for px, py in ((700, 726), (736, 742), (776, 730), (820, 748), (668, 748),
                   (806, 716), (752, 762), (712, 768)):
        circle(px, py, 11, PEA)
        circle(px - 3, py - 3, 3, (170, 230, 150))
    # squashed Christmas pudding with holly
    ellipse(168, 788, 66, 34, PUDDING)
    ellipse(168, 772, 52, 24, WHITE)
    line(140, 792, 128, 824, 12, PUDDING)
    line(196, 792, 210, 820, 12, PUDDING)
    for hx, hy in ((150, 756), (186, 756)):
        ellipse(hx, hy, 17, 9, GREEN)
    circle(168, 752, 9, RED_L)
    circle(184, 762, 8, RED_L)
    # cranberry splat + broken plate shards
    splat(856, 796, 30, RED)
    poly([(120, 876), (196, 856), (172, 902)], WHITE)
    poly([(212, 884), (268, 900), (224, 924)], WHITE)
    line(140, 880, 176, 884, 4, SILVER_D)
    # tipped wine glass
    poly([(856, 668), (904, 668), (892, 716), (868, 716)], (190, 220, 235))
    ellipse(880, 692, 19, 22, RED)
    line(880, 716, 880, 744, 7, SILVER)
    ellipse(880, 748, 26, 7, SILVER)
    splat(838, 752, 18, RED)
    # carrots scattered
    for cx, cy, a in ((330, 812, 0.5), (646, 806, -0.4), (880, 884, 0.9)):
        dx, dy = 34 * math.cos(a), 34 * math.sin(a)
        poly([(cx - 11, cy), (cx + 11, cy), (cx + dx, cy + dy)], CARROT)
        circle(cx, cy - 8, 9, PEA)

    # ---- paws up on the table, fork and knife held ready ----
    # left arm + fork
    line(392, 640, 300, 726, 62, GOLD)
    ellipse(292, 736, 46, 34, GOLD_L)
    for tx in (-16, 0, 16):
        ellipse(292 + tx, 712, 11, 13, GOLD_L)
    line(292, 736, 292, 640, 13, SILVER_D)
    for fx in (272, 286, 300, 314):
        line(fx, 640, fx, 592, 7, SILVER)
    line(270, 640, 316, 640, 9, SILVER)
    # right arm + knife
    line(632, 640, 724, 726, 62, GOLD)
    ellipse(732, 736, 46, 34, GOLD_L)
    for tx in (-16, 0, 16):
        ellipse(732 + tx, 712, 11, 13, GOLD_L)
    line(732, 736, 732, 652, 13, BROWN_D)
    poly([(724, 652), (744, 652), (744, 576), (724, 600)], SILVER)

    # speech bubble
    ellipse(798, 352, 168, 96, WHITE)
    poly([(688, 400), (640, 460), (730, 428)], WHITE)
    ring(798, 352, 168, 96, 7, INK)
    text("WHO,", 702, 292, 8, INK)
    text("ME?", 726, 358, 8, INK)


def write_png(path):
    draw()
    # box downscale 2x
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * BW * 3
        row1 = (2 * y + 1) * BW * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch] + 2) // 4)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    write_png("/output/entry.png")
