#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller.

Pure-standard-library procedural illustration.  Renders at 2x and box-
downsamples for clean anti-aliased edges, then writes a 1024x1024 PNG
to /output/entry.png (falling back to ./entry.png when /output is not
writable, e.g. for a local preview).
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2                      # supersample factor
W = SIZE * SS
H = SIZE * SS


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---- palette -------------------------------------------------------------
INK      = C("#274156")   # soft slate outline
SKY_TOP  = C("#3fa9e0")
SKY_LOW  = C("#bfeaf7")
SEA_TOP  = C("#1b9aaa")
SEA_LOW  = C("#57c8c0")
FOAM     = C("#ffffff")
SAND_TOP = C("#fbe3ae")
SAND_LOW = C("#f6c97b")
SUN      = C("#ffd93b")
SUN_CORE = C("#fff3a6")
SUN_RAY  = C("#ffb703")
SNOW     = C("#ffffff")
SNOW_SH  = C("#cfe8f5")
SNOW_DEEP= C("#a8d4ec")
CARROT   = C("#f77f00")
CARROT_D = C("#d95d00")
CHEEK    = C("#ffb3c1")
RED      = C("#e63946")
RED_D    = C("#c1121f")
CREAM    = C("#fff6e5")
MINT     = C("#8fe3c0")
PINK     = C("#ff8fab")
CHOC     = C("#8a5a3b")
WAFFLE   = C("#e0a458")
WAFFLE_D = C("#b97a35")
TWIG     = C("#7a4a21")
SWEAT    = C("#4cc9f0")
GREEN    = C("#2a9d5c")
GREEN_D  = C("#1e7a45")
TEAL_D   = C("#14707e")


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    # -- low level span fill (device pixels) --
    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = color
            px = self.px
            for i in range(base, base + n * 3, 3):
                px[i]     = int(r * a + px[i] * ia)
                px[i + 1] = int(g * a + px[i + 1] * ia)
                px[i + 2] = int(b * a + px[i + 2] * ia)

    def rect(self, x, y, w, h, color, alpha=255):
        x0, y0 = round(x * SS), round(y * SS)
        x1, y1 = round((x + w) * SS) - 1, round((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for yy in range(y0, y1 + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, round(cx - dx), round(cx + dx), color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for yy in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if y1p == y2p:
                    continue
                if (y1p <= yy < y2p) or (y2p <= yy < y1p):
                    xs.append(x1 + (yy - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, round(xs[i]), round(xs[i + 1]), color, alpha)

    def rrect(self, x, y, w, h, r, color, alpha=255):
        self.rect(x + r, y, w - 2 * r, h, color, alpha)
        self.rect(x, y + r, w, h - 2 * r, color, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color, alpha)

    def polyline(self, pts, width, color, alpha=255):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255):
        steps = max(8, int(abs(a1 - a0) * 40))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def outline_ellipse(self, cx, cy, rx, ry, width, color):
        self.arc(cx, cy, rx, ry, 0, 2 * math.pi, width, color)

    def teardrop(self, cx, cy, r, color, alpha=255):
        """A sweat / melt droplet: round bottom, pointy top."""
        self.circle(cx, cy + r * 0.35, r, color, alpha)
        self.poly([(cx - r * 0.82, cy + r * 0.45),
                   (cx + r * 0.82, cy + r * 0.45),
                   (cx, cy - r * 1.7)], color, alpha)
        self.circle(cx - r * 0.35, cy + r * 0.25, r * 0.28, FOAM, 200)


cv = Canvas()


# ---- background: sky, sun, sea, sand -------------------------------------
def background():
    for y in range(0, 470):
        cv.rect(0, y, SIZE, 1, mix(SKY_TOP, SKY_LOW, y / 470))
    # sun with chunky rays, top right -- the villain of the piece
    sx, sy = 862, 148
    for k in range(12):
        a = k * math.pi / 6 + 0.13
        inner, outer = 108, 152 if k % 2 == 0 else 134
        cv.line(sx + inner * math.cos(a), sy + inner * math.sin(a),
                sx + outer * math.cos(a), sy + outer * math.sin(a),
                17, SUN_RAY)
    cv.circle(sx, sy, 102, SUN)
    cv.circle(sx, sy, 84, SUN_CORE)
    # sun's smug little face
    cv.arc(sx - 30, sy - 8, 15, 11, math.pi * 1.08, math.pi * 1.92, 7, CARROT_D)
    cv.arc(sx + 32, sy - 8, 15, 11, math.pi * 1.08, math.pi * 1.92, 7, CARROT_D)
    cv.arc(sx, sy + 12, 30, 22, math.pi * 0.15, math.pi * 0.85, 7, CARROT_D)
    cv.ellipse(sx - 52, sy + 22, 15, 9, CHEEK, 170)
    cv.ellipse(sx + 54, sy + 22, 15, 9, CHEEK, 170)

    # clouds
    for cx, cy, s in ((170, 128, 1.0), (520, 84, 0.72), (700, 268, 0.55)):
        for dx, dy, r in ((-58, 10, 40), (0, -12, 54), (58, 8, 42), (0, 16, 48)):
            cv.circle(cx + dx * s, cy + dy * s, r * s, FOAM, 235)

    # seagulls
    for gx, gy, s in ((300, 210, 1.0), (392, 168, 0.75), (640, 150, 0.85)):
        cv.arc(gx - 20 * s, gy, 21 * s, 13 * s, math.pi * 1.15, math.pi * 1.95, 5, INK)
        cv.arc(gx + 20 * s, gy, 21 * s, 13 * s, math.pi * 1.05, math.pi * 1.85, 5, INK)

    # sea
    for y in range(430, 650):
        cv.rect(0, y, SIZE, 1, mix(SEA_TOP, SEA_LOW, (y - 430) / 220))
    # sparkle dashes on the water
    rng = random.Random(308)
    for _ in range(46):
        x = rng.uniform(10, 1000)
        y = rng.uniform(452, 610)
        ln = rng.uniform(16, 44)
        cv.line(x, y, x + ln, y, 5, FOAM, 150)
    # rolling wave crests
    for wy, amp, alpha in ((486, 12, 190), (548, 14, 160)):
        pts = [(x, wy + amp * math.sin(x / 68.0)) for x in range(-10, 1035, 14)]
        cv.polyline(pts, 7, FOAM, alpha)

    # sand with a curved shoreline
    shore = [(x, 618 + 34 * math.sin(x / 300.0 + 0.6)) for x in range(0, 1025, 16)]
    cv.poly(shore + [(1024, 1024), (0, 1024)], SAND_TOP)
    for y in range(760, 1024):
        t = (y - 760) / 264
        # lower sand band, drawn under the shoreline curve's lower part
        cv.rect(0, y, SIZE, 1, mix(SAND_TOP, SAND_LOW, t))
    # foam edge along the shore
    cv.polyline(shore, 13, FOAM, 235)
    foam2 = [(x, y + 26) for x, y in shore]
    cv.polyline(foam2, 6, FOAM, 130)
    # sand speckles
    for _ in range(260):
        x = rng.uniform(6, 1018)
        y = rng.uniform(668, 1016)
        cv.circle(x, y, rng.uniform(1.6, 3.4), C("#e8b96a"), 160)


def palm_fronds():
    """A few palm leaves leaning in from the top-left corner."""
    for ang, ln, col in ((0.25, 300, GREEN), (0.62, 330, GREEN_D),
                         (1.0, 300, GREEN), (-0.12, 260, GREEN_D)):
        pts = []
        for i in range(21):
            t = i / 20
            x = -30 + ln * t * math.cos(ang)
            y = -36 + ln * t * math.sin(ang) + 130 * t * t
            pts.append((x, y))
        cv.polyline(pts, 15, col)
        # leaflets
        for i in range(3, 20, 2):
            x, y = pts[i]
            cv.line(x, y, x + 12, y + 24, 6, col)
            cv.line(x, y, x - 15, y + 20, 6, col)


# ---- ice-cream cart (right side) ------------------------------------------
def cart():
    # soft ground shadow
    cv.ellipse(838, 868, 196, 30, C("#d99a4e"), 120)
    # poles
    cv.rect(700, 452, 13, 330, TEAL_D)
    cv.rect(964, 452, 13, 330, TEAL_D)
    # awning: striped, scalloped edge
    ax, ay, aw = 668, 372, 340
    cv.poly([(ax, ay + 78), (ax + 34, ay), (ax + aw - 34, ay), (ax + aw, ay + 78)],
            CREAM)
    stripes = 7
    for i in range(stripes):
        if i % 2 == 0:
            x0 = ax + aw * i / stripes
            x1 = ax + aw * (i + 1) / stripes
            top0 = x0 + 34 * (1 - i / stripes) if i == 0 else x0
            cv.poly([(x0, ay + 78), (x0 + (34 if i == 0 else 6), ay),
                     (x1 - (34 if i == stripes - 1 else 6), ay),
                     (x1, ay + 78)], RED)
    cv.polyline([(ax, ay + 78), (ax + 34, ay), (ax + aw - 34, ay),
                 (ax + aw, ay + 78)], 7, RED_D)
    for i in range(8):  # scallops
        cx = ax + aw * (i + 0.5) / 8
        cv.ellipse(cx, ay + 80, aw / 16, 17, RED if i % 2 == 0 else CREAM)
        cv.arc(cx, ay + 80, aw / 16, 17, 0, math.pi, 4, RED_D)
    # ice-cream medallion on the awning (icon only, no words)
    cv.circle(838, 414, 37, CREAM)
    cv.outline_ellipse(838, 414, 37, 37, 5, RED_D)
    cv.poly([(824, 420), (852, 420), (838, 448)], WAFFLE)
    cv.circle(838, 408, 17, PINK)
    cv.circle(838, 390, 5, RED)

    # counter body
    cv.rrect(688, 596, 304, 196, 18, INK)
    cv.rrect(696, 604, 288, 180, 14, CREAM)
    # red side panels
    cv.rrect(696, 700, 288, 84, 14, RED)
    cv.rect(696, 700, 288, 16, RED)
    for i in range(5):
        cv.circle(742 + i * 50, 744, 13, CREAM, 235)
    # glass display with three tubs
    cv.rrect(712, 618, 256, 76, 12, C("#dff6fb"))
    for i, col in enumerate((PINK, MINT, CHOC)):
        cx = 758 + i * 82
        cv.ellipse(cx, 662, 36, 26, col)
        cv.circle(cx - 14, 646, 13, col)
        cv.circle(cx + 13, 644, 15, col)
        cv.circle(cx - 6, 640, 5, FOAM, 190)
    cv.line(728, 686, 792, 626, 9, FOAM, 130)   # glass glint
    # counter top slab
    cv.rrect(678, 578, 324, 30, 12, TEAL_D)
    # spare cones in a holder on the counter
    for i in range(3):
        cx = 726 + i * 30
        cv.poly([(cx - 13, 540), (cx + 13, 540), (cx, 584)], WAFFLE)
        cv.line(cx - 9, 552, cx + 7, 566, 3, WAFFLE_D)
        cv.line(cx + 9, 552, cx - 7, 566, 3, WAFFLE_D)
    cv.rrect(706, 572, 86, 14, 6, CHOC)
    # a sundae cup waiting on the counter
    cv.poly([(918, 540), (966, 540), (956, 578), (928, 578)], C("#bde8f5"))
    cv.circle(942, 532, 27, MINT)
    cv.circle(942, 506, 8, RED)
    cv.line(942, 506, 954, 488, 4, TWIG)
    # wheels + legs
    for wx in (748, 932):
        cv.circle(wx, 828, 44, INK)
        cv.circle(wx, 828, 32, CREAM)
        cv.circle(wx, 828, 11, RED)
        for k in range(6):
            a = k * math.pi / 3
            cv.line(wx, 828, wx + 29 * math.cos(a), 828 + 29 * math.sin(a),
                    5, TEAL_D)
    cv.line(688, 640, 648, 700, 11, TEAL_D)     # push handle
    cv.circle(646, 702, 10, RED)


# ---- the snowman ------------------------------------------------------------
def snowman():
    cx = 402
    # melting puddle first (he is standing in himself)
    cv.ellipse(cx + 6, 852, 272, 58, C("#d99a4e"), 110)
    cv.ellipse(cx, 838, 262, 60, SNOW_DEEP)
    cv.ellipse(cx - 8, 830, 246, 54, SNOW)
    cv.ellipse(cx - 120, 852, 66, 20, SNOW)
    cv.ellipse(cx + 168, 856, 84, 22, SNOW)
    cv.ellipse(cx + 40, 866, 110, 20, SNOW_SH, 160)
    for dx, dy, r in ((-238, 826, 17), (238, 820, 14), (120, 884, 12),
                      (-150, 886, 10)):
        cv.ellipse(cx + dx, dy, r, r * 0.55, SNOW)

    # body: big slumping belly, shaded crescent on the sunny side
    cv.ellipse(cx, 648, 196, 182, INK)
    cv.ellipse(cx, 644, 190, 176, SNOW_SH)
    cv.ellipse(cx - 14, 638, 182, 170, SNOW)
    # melt drips running down the belly
    for dx, ln in ((-150, 74), (152, 96), (96, 58)):
        x = cx + dx
        cv.rrect(x - 11, 700, 22, ln, 11, SNOW)
        cv.circle(x, 706 + ln, 13, SNOW)
    # head
    hx, hy, hr = cx - 6, 392, 146
    cv.circle(hx, hy, hr + 5, INK)
    cv.circle(hx, hy, hr, SNOW_SH)
    cv.circle(hx - 12, hy - 8, hr - 6, SNOW)

    # twig arms (behind apron edges, in front of body sides)
    # left arm reaches up and grips the customer's cone
    cv.polyline([(cx - 168, 596), (cx - 238, 552), (cx - 282, 462)], 15, TWIG)
    cv.circle(cx - 282, 462, 13, TWIG)
    # right arm frantically fanning himself
    cv.polyline([(cx + 168, 596), (cx + 248, 548), (cx + 282, 478)], 15, TWIG)
    for fx, fy in ((306, 458), (284, 446), (262, 456)):
        cv.line(cx + 282, 478, cx + fx, fy, 8, TWIG)

    # apron with a soft rounded hem
    cv.poly([(cx - 108, 556), (cx + 108, 556), (cx + 134, 762),
             (cx - 134, 762)], INK)
    cv.ellipse(cx, 762, 134, 40, INK)
    cv.poly([(cx - 100, 562), (cx + 100, 562), (cx + 126, 758),
             (cx - 126, 758)], C("#e8fbf3"))
    cv.ellipse(cx, 758, 126, 34, C("#e8fbf3"))
    for i in range(-2, 3):   # mint pinstripes
        x = cx + i * 46
        cv.line(x, 570, x + i * 7, 772, 9, MINT, 170)
    cv.arc(cx, 758, 118, 28, math.pi * 0.12, math.pi * 0.88, 4, MINT)
    # round name badge (icon only -- first day on the job!)
    cv.circle(cx - 72, 616, 27, SUN)
    cv.outline_ellipse(cx - 72, 616, 27, 27, 4, CARROT_D)
    cv.poly([(cx - 82, 620), (cx - 62, 620), (cx - 72, 638)], WAFFLE)
    cv.circle(cx - 72, 612, 12, PINK)
    cv.rrect(cx - 54, 684, 108, 76, 12, GREEN)         # pocket
    cv.rrect(cx - 48, 690, 96, 64, 10, FOAM)
    # a spare mini cone peeking from the pocket
    cv.poly([(cx - 17, 706), (cx + 17, 706), (cx, 746)], WAFFLE)
    cv.circle(cx, 698, 20, PINK)
    cv.circle(cx - 7, 690, 6, FOAM, 200)
    # apron neck strap + big red bow tie
    cv.line(cx - 100, 562, cx - 46, 512, 10, GREEN)
    cv.line(cx + 100, 562, cx + 46, 512, 10, GREEN)
    cv.poly([(cx, 528), (cx - 62, 500), (cx - 62, 556)], RED)
    cv.poly([(cx, 528), (cx + 62, 500), (cx + 62, 556)], RED)
    cv.poly([(cx, 528), (cx - 62, 500), (cx - 62, 556)], RED_D, 0)
    cv.circle(cx, 528, 17, RED_D)
    cv.circle(cx - 34, 520, 6, FOAM, 160)
    cv.circle(cx + 36, 520, 6, FOAM, 160)
    # coal buttons peeking above the apron
    cv.circle(cx - 66, 548, 11, INK)
    cv.circle(cx + 66, 548, 11, INK)

    # ---- face: brave, professional, absolutely not melting ----
    # rosy cheeks
    cv.ellipse(hx - 92, hy + 52, 34, 21, CHEEK, 205)
    cv.ellipse(hx + 96, hy + 52, 34, 21, CHEEK, 205)
    # eyes: big, glossy, glancing up at the sun
    for ex in (hx - 54, hx + 58):
        cv.ellipse(ex, hy - 18, 21, 27, INK)
        cv.circle(ex + 7, hy - 30, 8, FOAM)
        cv.circle(ex - 6, hy - 6, 4, FOAM)
    # worried raised brows
    cv.arc(hx - 56, hy - 58, 30, 17, math.pi * 1.12, math.pi * 1.88, 8, INK)
    cv.arc(hx + 60, hy - 62, 30, 17, math.pi * 1.12, math.pi * 1.88, 8, INK)
    # carrot nose, pointing proudly sideways
    cv.poly([(hx - 4, hy + 6), (hx + 138, hy + 40), (hx - 2, hy + 44)], CARROT)
    cv.polyline([(hx - 4, hy + 6), (hx + 138, hy + 40), (hx - 2, hy + 44)],
                5, CARROT_D)
    for t in (0.3, 0.55, 0.78):
        x = hx + 138 * t
        cv.line(x, hy + 14 + 22 * t, x - 6, hy + 38 - 2 * t, 5, CARROT_D)
    # gritted "everything is fine" grin
    mx, my = hx - 38, hy + 78
    cv.rrect(mx - 56, my - 20, 112, 42, 20, INK)
    cv.rrect(mx - 50, my - 15, 100, 32, 15, FOAM)
    for i in range(-2, 3):
        cv.line(mx + i * 20, my - 14, mx + i * 20, my + 16, 4, SNOW_DEEP)
    cv.line(mx - 50, my + 1, mx + 50, my + 1, 4, SNOW_DEEP)

    # soda-jerk paper hat, slightly askew, already going soggy
    cv.poly([(hx - 104, hy - 104), (hx + 118, hy - 128),
             (hx + 96, hy - 196), (hx - 78, hy - 178)], INK)
    cv.poly([(hx - 96, hy - 106), (hx + 110, hy - 129),
             (hx + 89, hy - 190), (hx - 71, hy - 172)], CREAM)
    for i in range(4):
        x0 = hx - 70 + i * 46
        cv.poly([(x0, hy - 112 - i * 5), (x0 + 20, hy - 114 - i * 5),
                 (x0 + 14, hy - 178 - i * 4), (x0 - 4, hy - 175 - i * 4)], RED)
    cv.ellipse(hx + 6, hy - 104, 122, 24, CREAM)       # brim band
    cv.arc(hx + 6, hy - 104, 122, 24, 0, math.pi, 6, RED_D)
    # one soggy corner flopping down
    cv.poly([(hx + 88, hy - 192), (hx + 132, hy - 182), (hx + 118, hy - 138),
             (hx + 92, hy - 146)], CREAM)
    cv.polyline([(hx + 88, hy - 192), (hx + 132, hy - 182),
                 (hx + 118, hy - 138)], 4, SNOW_DEEP)

    # melt drip sliding down his forehead -- he ignores it completely
    dx = hx - 92
    for dy, r in ((-116, 15), (-92, 17), (-66, 15), (-42, 17)):
        cv.circle(dx + (6 if dy == -66 else 0), hy + dy, r, SNOW_SH)
    cv.circle(dx, hy - 20, 16, SNOW_SH)
    cv.teardrop(dx, hy + 16, 11, SWEAT)
    # a second drip escaping from under the hat on the sunny side
    cv.teardrop(hx + 124, hy - 58, 12, SWEAT)
    # falling droplets
    cv.teardrop(hx - 168, hy - 30, 15, SWEAT)
    cv.teardrop(hx + 178, hy - 66, 17, SWEAT)
    cv.teardrop(hx + 196, hy + 44, 13, SWEAT)
    cv.teardrop(hx - 150, hy + 96, 12, SWEAT)
    cv.teardrop(cx + 212, 640, 14, SWEAT)
    # sweat beads on the forehead
    for bx, by in ((-30, -96), (26, -104), (74, -88)):
        cv.teardrop(hx + bx, hy + by, 10, SWEAT)

    return hx, hy


def held_cone():
    """The triple-scoop cone he is proudly serving -- also melting."""
    gx, gy = 120, 470          # grip point (twig hand)
    cv.poly([(gx - 46, gy - 96), (gx + 46, gy - 96), (gx, gy + 66)], WAFFLE)
    cv.polyline([(gx - 46, gy - 96), (gx + 46, gy - 96), (gx, gy + 66)],
                5, WAFFLE_D)
    for i in range(-2, 3):
        cv.line(gx + i * 18 - 14, gy - 88, gx + i * 7, gy + 34, 3, WAFFLE_D, 150)
        cv.line(gx + i * 18 + 14, gy - 88, gx + i * 7, gy + 34, 3, WAFFLE_D, 150)
    # twig fingers wrapped around the cone
    for fy in (gy - 26, gy - 4, gy + 18):
        cv.line(gx - 30, fy, gx + 26, fy - 10, 9, TWIG)
    # scoops
    cv.circle(gx, gy - 108, 54, MINT)
    cv.circle(gx - 30, gy - 84, 24, MINT)
    cv.circle(gx + 32, gy - 84, 24, MINT)
    cv.circle(gx, gy - 168, 46, PINK)
    cv.circle(gx - 26, gy - 146, 20, PINK)
    cv.circle(gx + 27, gy - 146, 20, PINK)
    cv.circle(gx, gy - 220, 36, CREAM)
    cv.circle(gx - 20, gy - 202, 16, CREAM)
    cv.circle(gx + 21, gy - 202, 16, CREAM)
    cv.circle(gx, gy - 258, 11, RED)                    # cherry
    cv.line(gx, gy - 258, gx + 16, gy - 282, 5, TWIG)
    cv.circle(gx - 14, gy - 232, 8, FOAM, 200)
    # pink melt running down the cone onto his twig fingers
    cv.rrect(gx + 24, gy - 150, 17, 74, 8, PINK)
    cv.circle(gx + 32, gy - 72, 11, PINK)
    cv.teardrop(gx + 58, gy - 30, 11, PINK)
    # sparkle of professional pride
    for sx, sy, s in ((gx - 84, gy - 216, 16), (gx + 88, gy - 176, 12)):
        cv.poly([(sx, sy - s), (sx + s * 0.28, sy - s * 0.28),
                 (sx + s, sy), (sx + s * 0.28, sy + s * 0.28),
                 (sx, sy + s), (sx - s * 0.28, sy + s * 0.28),
                 (sx - s, sy), (sx - s * 0.28, sy - s * 0.28)], SUN)


def fan():
    """Paper fan in his right twig hand, working overtime."""
    fx, fy = 684, 478
    for i in range(7):
        a = math.radians(-158 + i * 17)
        x2, y2 = fx + 118 * math.cos(a), fy + 118 * math.sin(a)
        col = RED if i % 2 == 0 else CREAM
        a2 = math.radians(-158 + (i + 1) * 17)
        cv.poly([(fx, fy), (x2, y2),
                 (fx + 118 * math.cos(a2), fy + 118 * math.sin(a2))], col)
    cv.arc(fx, fy, 118, 118, math.radians(-158), math.radians(-39), 6, RED_D)
    for i in range(8):
        a = math.radians(-158 + i * 17)
        cv.line(fx, fy, fx + 118 * math.cos(a), fy + 118 * math.sin(a),
                4, WAFFLE_D)
    cv.circle(fx, fy, 13, CHOC)


def props():
    # thermometer stuck in the sand: the red is winning
    tx, ty = 618, 742
    cv.line(tx + 26, ty + 150, tx - 6, ty, 30, INK)
    cv.line(tx + 26, ty + 150, tx - 6, ty, 22, FOAM)
    cv.line(tx + 14, ty + 96, tx - 2, ty + 22, 10, RED)
    cv.circle(tx + 28, ty + 152, 27, INK)
    cv.circle(tx + 28, ty + 152, 21, RED)
    cv.circle(tx + 20, ty + 144, 6, FOAM, 200)
    for i in range(4):
        t = i / 3
        x = tx + 8 - 12 * t
        y = ty + 84 - 62 * t
        cv.line(x, y, x + 16, y - 4, 4, INK)
    # beach bucket + spade, bottom left
    bx, by = 118, 856
    cv.ellipse(bx + 4, by + 96, 86, 16, C("#d99a4e"), 120)
    cv.poly([(bx - 62, by), (bx + 62, by), (bx + 46, by + 92),
             (bx - 46, by + 92)], RED)
    cv.poly([(bx - 62, by), (bx - 14, by), (bx - 24, by + 92),
             (bx - 46, by + 92)], RED_D, 90)
    cv.ellipse(bx, by, 62, 15, RED_D)
    cv.ellipse(bx, by - 2, 52, 11, SAND_TOP)
    cv.arc(bx, by - 4, 58, 44, math.pi, 2 * math.pi, 8, SUN)
    cv.circle(bx, by + 46, 17, CREAM)
    cv.poly([(bx - 10, by + 48), (bx + 10, by + 48), (bx, by + 66)], WAFFLE)
    cv.circle(bx, by + 40, 11, PINK)
    # spade leaning on the bucket
    cv.line(bx + 64, by + 86, bx + 100, by + 16, 10, SUN)
    cv.poly([(bx + 82, by + 22), (bx + 122, by - 2), (bx + 128, by + 34),
             (bx + 100, by + 52)], TEAL_D)
    cv.circle(bx + 104, by + 8, 10, SUN)
    # starfish + shells
    sx, sy = 286, 940
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 40 if k % 2 == 0 else 17
        pts.append((sx + r * math.cos(a), sy + r * math.sin(a)))
    cv.poly(pts, C("#ff9f68"))
    cv.circle(sx, sy, 7, CARROT_D)
    for dx, dy in ((-18, -12), (16, -14), (0, 20), (-24, 10), (24, 12)):
        cv.circle(sx + dx, sy + dy, 4, CARROT_D)
    for shx, shy, col in ((520, 952, PINK), (896, 946, C("#cdb4f0")),
                          (700, 966, CREAM)):
        cv.ellipse(shx, shy, 30, 20, col)
        for i in range(-2, 3):
            cv.line(shx, shy + 16, shx + i * 13, shy - 14, 4, INK, 90)
    # beach ball tucked by the cart wheel
    cv.circle(946, 918, 50, INK)
    cv.circle(946, 918, 46, FOAM)
    cv.poly([(946, 872), (986, 896), (984, 948), (946, 964)], RED)
    cv.poly([(946, 872), (910, 898), (916, 950), (946, 964)], SUN)
    cv.circle(946, 896, 12, TEAL_D)


def render():
    background()
    palm_fronds()
    cart()
    snowman()
    held_cone()
    fan()
    props()
    return downsample()


def downsample():
    """2x2 box downsample to 1024x1024 RGB bytes."""
    src = cv.px
    out = bytearray(SIZE * SIZE * 3)
    row = W * 3
    for y in range(SIZE):
        s0 = (2 * y) * row
        s1 = s0 + row
        d = y * SIZE * 3
        for x in range(SIZE):
            i = x * 6
            j = d + x * 3
            out[j]     = (src[s0 + i] + src[s0 + i + 3] +
                          src[s1 + i] + src[s1 + i + 3]) >> 2
            out[j + 1] = (src[s0 + i + 1] + src[s0 + i + 4] +
                          src[s1 + i + 1] + src[s1 + i + 4]) >> 2
            out[j + 2] = (src[s0 + i + 2] + src[s0 + i + 5] +
                          src[s1 + i + 2] + src[s1 + i + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    rgb = render()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        n = write_png(out, rgb)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        n = write_png(out, rgb)
    print(f"wrote {out} ({SIZE}x{SIZE}, {n} bytes)")


if __name__ == "__main__":
    main()
