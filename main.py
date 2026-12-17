#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

Pure-stdlib procedural illustration.  A tiny earnest kitchen robot, dusted
in flour and wearing a chef hat askew, proudly presents a sourdough loaf
that is far too big for it and has collapsed lopsidedly on one side.

Design notes (the one clear comic idea):
  * The loaf is bigger than the robot.  Pride vs. result is the joke, and
    it reads at thumbnail size: teal robot, golden loaf, drooping right end.
  * Character charm: huge eyes glancing down at the loaf, raised brows,
    rosy cheeks, a small open "ta-da!" smile, flour on the nose/hat/apron.
  * Comedic timing: steam still rising (it *just* came out), one scoring
    slash sliding off the collapsed side, a mouse applauding the crumb.
  * Visual clarity: warm cream kitchen, one window light source, counter
    as a stage, secondary props kept to the edges and low contrast.

The renderer is hand-written: an RGB framebuffer, anti-aliased ellipse /
capsule / rounded-rect / polygon primitives with radial and linear
gradients, soft shadows, deterministic speckles, and a zlib PNG encoder.
No third-party libraries; output is deterministic and byte-identical.
"""

import math
import os
import random
import struct
import sys
import zlib

W = H = 1024


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


# ---------------------------------------------------------------- palette
CREAM = (252, 231, 196)
WALL_TOP = (253, 224, 178)
WALL_BOT = (244, 190, 138)
TILE = (238, 199, 152)
WOOD = (176, 112, 66)
WOOD_D = (138, 82, 46)
WOOD_L = (205, 142, 88)
INK = (74, 44, 34)            # warm brown outline, never pure black
TEAL = (46, 164, 168)
TEAL_L = (126, 216, 210)
TEAL_D = (26, 110, 122)
FACE = (255, 243, 222)
FACE_SH = (244, 214, 178)
CORAL = (244, 114, 92)
CORAL_D = (214, 82, 70)
PINK = (250, 150, 138)
GOLD = (222, 152, 74)
GOLD_L = (248, 196, 110)
GOLD_D = (176, 104, 48)
CRUST_D = (146, 78, 36)
SCORE = (252, 228, 178)
WHITE = (255, 252, 246)
GREY = (150, 152, 160)


class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    # -- low level ------------------------------------------------------
    def _blend(self, x, y, color, a):
        if a <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        b = self.buf
        if a >= 1.0:
            b[i] = int(color[0]); b[i + 1] = int(color[1]); b[i + 2] = int(color[2])
        else:
            ia = 1.0 - a
            b[i] = int(b[i] * ia + color[0] * a)
            b[i + 1] = int(b[i + 1] * ia + color[1] * a)
            b[i + 2] = int(b[i + 2] * ia + color[2] * a)

    # -- primitives -----------------------------------------------------
    def rect(self, x0, y0, x1, y1, color, alpha=1.0, grad_to=None):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        for y in range(y0, y1):
            c = mix(color, grad_to, (y - y0) / max(1, y1 - y0)) if grad_to else color
            for x in range(x0, x1):
                self._blend(x, y, c, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0,
                grad_to=None, soft=0.0):
        """Anti-aliased (optionally rotated / radial-gradient / soft) ellipse."""
        R = max(rx, ry) + 2
        x0, x1 = max(0, int(cx - R)), min(self.w, int(cx + R) + 1)
        y0, y1 = max(0, int(cy - R)), min(self.h, int(cy + R) + 1)
        cs, sn = math.cos(rot), math.sin(rot)
        edge = min(rx, ry)
        for y in range(y0, y1):
            dy = y - cy
            for x in range(x0, x1):
                dx = x - cx
                u = (dx * cs + dy * sn) / rx
                v = (-dx * sn + dy * cs) / ry
                d2 = u * u + v * v
                if d2 > 1.21:
                    continue
                d = math.sqrt(d2)
                if soft > 0.0:
                    a = alpha * clamp(1.0 - d) ** soft
                else:
                    a = alpha * clamp((1.0 - d) * edge + 0.5)
                if a <= 0.003:
                    continue
                c = mix(color, grad_to, clamp(d)) if grad_to else color
                self._blend(x, y, c, a)

    def ring(self, cx, cy, rx, ry, thick, color, alpha=1.0,
             a0=0.0, a1=math.tau):
        """Elliptical arc stroke (angles in radians, y down)."""
        R = max(rx, ry) + thick
        x0, x1 = max(0, int(cx - R)), min(self.w, int(cx + R) + 1)
        y0, y1 = max(0, int(cy - R)), min(self.h, int(cy + R) + 1)
        for y in range(y0, y1):
            for x in range(x0, x1):
                u = (x - cx) / rx
                v = (y - cy) / ry
                d = math.sqrt(u * u + v * v)
                dist = abs(d - 1.0) * min(rx, ry)
                if dist > thick:
                    continue
                ang = math.atan2(v, u)
                if ang < 0:
                    ang += math.tau
                lo, hi = a0 % math.tau, a1 % math.tau
                inside = (lo <= ang <= hi) if lo <= hi else (ang >= lo or ang <= hi)
                if not inside:
                    continue
                self._blend(x, y, color, alpha * clamp(thick - dist + 0.5))

    def capsule(self, x1, y1, x2, y2, r, color, alpha=1.0):
        """Thick line segment with round caps, anti-aliased."""
        x0 = max(0, int(min(x1, x2) - r - 2)); xh = min(self.w, int(max(x1, x2) + r + 3))
        y0 = max(0, int(min(y1, y2) - r - 2)); yh = min(self.h, int(max(y1, y2) + r + 3))
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy or 1.0
        for y in range(y0, yh):
            for x in range(x0, xh):
                t = clamp(((x - x1) * dx + (y - y1) * dy) / L2)
                px, py = x1 + t * dx - x, y1 + t * dy - y
                dist = math.sqrt(px * px + py * py)
                a = alpha * clamp(r - dist + 0.5)
                if a > 0.003:
                    self._blend(x, y, color, a)

    def polyline(self, pts, r, color, alpha=1.0):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.capsule(x1, y1, x2, y2, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        """Scanline polygon fill."""
        ys = [p[1] for p in pts]
        y0, y1 = max(0, int(min(ys))), min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                if (ya <= yc < yb) or (yb <= yc < ya):
                    nodes.append(xa + (yc - ya) / (yb - ya) * (xb - xa))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = max(0, int(math.ceil(nodes[i])))
                xb = min(self.w - 1, int(math.floor(nodes[i + 1])))
                for x in range(xa, xb + 1):
                    self._blend(x, y, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0, grad_to=None):
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            c = mix(color, grad_to, (y - y0) / max(1, y1 - y0)) if grad_to else color
            for x in range(max(0, int(x0)), min(self.w, int(x1))):
                qx = max(x0 + r - x, x - (x1 - r), 0)
                qy = max(y0 + r - y, y - (y1 - r), 0)
                d = math.sqrt(qx * qx + qy * qy)
                a = alpha * clamp(r - d + 0.5) if (qx or qy) else alpha
                if a > 0.003:
                    self._blend(x, y, c, a)

    def speckles(self, rng, cx, cy, rx, ry, count, color, alpha, rmax=4.0):
        for _ in range(count):
            ang = rng.uniform(0, math.tau)
            rad = math.sqrt(rng.uniform(0, 1))
            x = cx + math.cos(ang) * rad * rx
            y = cy + math.sin(ang) * rad * ry
            r = rng.uniform(1.0, rmax)
            self.ellipse(x, y, r, r * 0.8, color, alpha * rng.uniform(0.4, 1.0))

    # -- output ---------------------------------------------------------
    def png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            row = self.buf[y * stride:(y + 1) * stride]
            raw.append(1)  # Sub filter: gradients compress well
            prev = 0
            # per-channel sub: byte - byte 3 back
            out = bytearray(stride)
            for i, v in enumerate(row):
                out[i] = (v - (row[i - 3] if i >= 3 else 0)) & 0xFF
            raw += out
        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


def bezier(p0, p1, p2, p3, steps=28):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def curve(pts, r, color, alpha, cv):
    cv.polyline(pts, r, color, alpha)


# ------------------------------------------------------------------- scene
def draw(cv):
    rng = random.Random(20261217)

    # ---- kitchen wall, tiles, window light ---------------------------
    cv.rect(0, 0, W, H, WALL_TOP, grad_to=WALL_BOT)
    for gx in range(0, W, 128):                      # faint tile grid
        cv.rect(gx, 0, gx + 3, 800, TILE, 0.55)
    for gy in range(64, 800, 128):
        cv.rect(0, gy, W, gy + 3, TILE, 0.55)

    # arched window, top-left, morning sun
    cv.rrect(56, 64, 316, 420, 90, INK)
    cv.rrect(68, 76, 304, 408, 80, (255, 240, 196), grad_to=(255, 205, 140))
    cv.ellipse(150, 168, 52, 52, (255, 214, 110))
    cv.ellipse(150, 168, 38, 38, (255, 230, 150))
    cv.ellipse(248, 156, 42, 20, WHITE, 0.7)         # clouds
    cv.ellipse(274, 146, 28, 16, WHITE, 0.7)
    cv.ellipse(112, 306, 44, 17, WHITE, 0.45)
    cv.rect(180, 76, 192, 408, INK, 0.85)            # muntins
    cv.rect(68, 238, 304, 250, INK, 0.85)
    cv.rrect(44, 404, 328, 434, 12, WOOD_D)          # sill
    cv.rrect(44, 404, 328, 420, 12, WOOD)
    # potted herb on sill
    cv.polygon([(88, 404), (142, 404), (132, 356), (98, 356)], CORAL_D)
    cv.rrect(92, 348, 138, 366, 6, CORAL)
    for dx, dy, r in [(-16, -34, 22), (14, -44, 26), (0, -62, 24), (-30, -14, 16), (30, -18, 17)]:
        cv.ellipse(115 + dx, 356 + dy, r, r * 0.8, (92, 168, 96))
        cv.ellipse(115 + dx - 5, 356 + dy - 6, r * 0.55, r * 0.4, (128, 196, 116))

    # light beam from window across the scene
    cv.polygon([(300, 120), (760, 560), (980, 800), (320, 420)], (255, 236, 180), 0.16)
    cv.polygon([(300, 260), (620, 640), (760, 800), (320, 420)], (255, 240, 196), 0.12)

    # ---- shelf with jars, top-right (quiet, low contrast) ------------
    cv.rrect(668, 238, 972, 262, 10, WOOD_D)
    cv.rrect(668, 238, 972, 252, 10, WOOD)
    jars = [(700, 150, 64, 88, (250, 214, 150)), (782, 128, 72, 110, (246, 236, 214)),
            (872, 158, 58, 80, (214, 150, 96))]
    for x, y, w, h, c in jars:
        cv.rrect(x, y, x + w, y + h, 14, INK, 0.9)
        cv.rrect(x + 5, y + 5, x + w - 5, y + h - 5, 11, c)
        cv.rrect(x + 8, y - 14, x + w - 8, y + 8, 8, CORAL_D)
        cv.ellipse(x + w / 2, y + h * 0.58, w * 0.3, h * 0.22, WHITE, 0.5)
    # hanging whisk + ladle
    cv.capsule(716, 292, 716, 348, 5, GREY)
    for dx in (-18, -6, 6, 18):
        cv.capsule(716, 348, 716 + dx, 402, 3.5, GREY)
    cv.capsule(806, 292, 806, 372, 5, GREY)
    cv.ellipse(806, 392, 24, 20, GREY)
    cv.ellipse(806, 390, 17, 13, (196, 198, 206))
    cv.capsule(896, 292, 896, 356, 5, WOOD_D)
    cv.ellipse(896, 384, 22, 30, WOOD)
    cv.ellipse(896, 384, 14, 21, WOOD_L)

    # bunting across the top (festive, frames the hat)
    pts = bezier((330, 40), (520, 120), (700, 120), (980, 30), 40)
    cv.polyline(pts, 3, INK, 0.55)
    flag_cols = [CORAL, TEAL, GOLD_L, PINK, TEAL_L]
    for i in range(7):
        t = 0.08 + i * 0.14
        idx = int(t * 40)
        x, y = pts[idx]
        cv.polygon([(x - 26, y), (x + 26, y + 4), (x, y + 52)], flag_cols[i % 5], 0.92)

    # ---- counter (the stage) ------------------------------------------
    cv.rect(0, 796, W, 852, WOOD_L, grad_to=WOOD)
    cv.rect(0, 796, W, 806, (226, 168, 106))
    cv.rect(0, 852, W, H, WOOD_D, grad_to=(104, 60, 34))
    for gx in range(90, W, 170):
        cv.rect(gx, 852, gx + 4, H, (92, 52, 30), 0.7)
    cv.rect(0, 848, W, 856, (92, 52, 30), 0.8)
    for _ in range(26):                              # wood grain
        y = rng.uniform(806, 844)
        x = rng.uniform(0, 900)
        cv.capsule(x, y, x + rng.uniform(50, 130), y, 2, WOOD_D, 0.25)

    # soft shadow pool where robot + loaf sit
    cv.ellipse(560, 848, 400, 42, (90, 48, 26), 0.35, soft=1.4)

    # ============================================================ ROBOT
    # body behind loaf: teal enamel, cream apron
    cv.rrect(292, 500, 576, 838, 92, INK)
    cv.rrect(302, 510, 566, 830, 84, TEAL_L, grad_to=TEAL_D)
    cv.ellipse(380, 590, 90, 120, WHITE, 0.20, soft=1.6)   # enamel shine
    # apron
    cv.polygon([(348, 556), (520, 556), (548, 830), (320, 830)], INK)
    cv.polygon([(358, 566), (510, 566), (536, 824), (332, 824)], WHITE)
    cv.polygon([(358, 566), (510, 566), (522, 700), (346, 700)], (255, 244, 226))
    cv.rrect(398, 716, 472, 786, 14, INK, 0.85)      # apron pocket
    cv.rrect(404, 722, 466, 780, 10, (250, 238, 216))
    # little heart on pocket (drawn, not text)
    cv.ellipse(422, 748, 13, 13, CORAL)
    cv.ellipse(448, 748, 13, 13, CORAL)
    cv.polygon([(410, 754), (460, 754), (435, 784)], CORAL)
    # chest light + buttons peeking above apron
    cv.ellipse(434, 536, 17, 17, INK)
    cv.ellipse(434, 536, 12, 12, (255, 196, 86))
    cv.ellipse(430, 532, 4, 4, WHITE)

    # neck + head
    cv.rrect(398, 478, 470, 536, 16, GREY)
    cv.rect(398, 498, 470, 506, (110, 112, 122))
    # ear discs (coral headphones)
    for ex in (238, 630):
        cv.ellipse(ex, 386, 42, 52, INK)
        cv.ellipse(ex, 386, 34, 44, CORAL, grad_to=CORAL_D)
        cv.ellipse(ex, 386, 17, 24, (255, 196, 150))
    # head shell
    cv.ellipse(434, 372, 196, 172, INK)
    cv.ellipse(434, 372, 186, 162, TEAL_L, grad_to=TEAL)
    # face screen
    cv.ellipse(434, 384, 158, 134, INK)
    cv.ellipse(434, 384, 149, 126, FACE, grad_to=FACE_SH)
    cv.ellipse(372, 316, 86, 52, WHITE, 0.35, rot=-0.4, soft=1.8)

    # ---- chef hat, askew (tilted left, one puff flopping) ------------
    hat = [(330, 238), (392, 168), (470, 146), (548, 178), (566, 244)]
    for (hx, hy, hr) in [(348, 226, 62), (424, 178, 78), (512, 196, 68), (556, 248, 46)]:
        cv.ellipse(hx, hy, hr, hr * 0.86, INK)
    for (hx, hy, hr) in [(348, 226, 54), (424, 178, 70), (512, 196, 60), (556, 248, 39)]:
        cv.ellipse(hx, hy, hr, hr * 0.86, WHITE, grad_to=(238, 226, 210))
        cv.ellipse(hx - hr * 0.3, hy - hr * 0.34, hr * 0.42, hr * 0.3, WHITE, 0.9, soft=1.5)
    # hat band, slanted
    cv.polygon([(300, 262), (574, 216), (584, 282), (312, 332)], INK)
    cv.polygon([(310, 268), (566, 224), (575, 276), (320, 322)], WHITE)
    cv.polygon([(310, 268), (566, 224), (569, 246), (314, 292)], (255, 248, 236))
    cv.capsule(356, 262, 366, 312, 4, (226, 212, 192))   # band folds
    cv.capsule(452, 246, 462, 296, 4, (226, 212, 192))
    # antenna poking out beside hat, flour puff on the tip
    cv.capsule(596, 300, 646, 222, 7, GREY)
    cv.ellipse(652, 212, 20, 20, INK)
    cv.ellipse(652, 212, 15, 15, CORAL)
    cv.ellipse(646, 204, 6, 6, WHITE, 0.9)

    # ---- face: eyes glancing down-right at the loaf ------------------
    # raised brows
    cv.ring(366, 338, 42, 28, 6, INK, a0=math.radians(195), a1=math.radians(340))
    cv.ring(502, 338, 42, 28, 6, INK, a0=math.radians(195), a1=math.radians(340))
    for ex in (366, 502):
        cv.ellipse(ex, 386, 47, 56, INK)
        cv.ellipse(ex, 386, 41, 50, WHITE, grad_to=(238, 232, 224))
        # iris/pupil shifted toward loaf (down-right)
        cv.ellipse(ex + 13, 402, 24, 28, (92, 52, 30))
        cv.ellipse(ex + 13, 402, 15, 18, (40, 24, 20))
        cv.ellipse(ex + 6, 390, 8, 10, WHITE)
        cv.ellipse(ex + 21, 414, 4.5, 5.5, WHITE, 0.9)
    # rosy cheeks
    cv.ellipse(322, 452, 34, 21, PINK, 0.75, soft=1.2)
    cv.ellipse(546, 452, 34, 21, PINK, 0.75, soft=1.2)
    # tiny nose with flour on it
    cv.ellipse(434, 440, 13, 10, (240, 190, 150))
    cv.ellipse(430, 436, 8, 6, WHITE, 0.95)
    # open proud smile ("ta-da!")
    cv.polygon(bezier((386, 462), (410, 512), (458, 512), (482, 462), 24)
               + bezier((482, 462), (458, 478), (410, 478), (386, 462), 24), INK)
    cv.polygon(bezier((394, 466), (414, 502), (454, 502), (474, 466), 24)
               + bezier((474, 466), (454, 478), (414, 478), (394, 466), 24), (122, 52, 44))
    cv.ellipse(434, 492, 26, 12, PINK)               # tongue
    cv.rrect(410, 463, 458, 476, 6, WHITE)           # top teeth

    # flour dusting on hat / head / shoulders
    cv.speckles(rng, 440, 200, 130, 70, 46, WHITE, 0.95, 5)
    cv.speckles(rng, 330, 300, 60, 90, 26, WHITE, 0.8, 4)
    cv.speckles(rng, 434, 640, 120, 150, 40, WHITE, 0.55, 4.5)
    # flour puff clouds drifting (just clapped its hands)
    for (px, py, pr, pa) in [(196, 520, 40, 0.55), (150, 466, 27, 0.45),
                             (706, 424, 32, 0.45), (258, 606, 24, 0.4)]:
        for (ox, oy, orr) in [(0, 0, 1.0), (-0.55, 0.18, 0.62), (0.55, 0.14, 0.66), (0.05, -0.42, 0.6)]:
            cv.ellipse(px + ox * pr, py + oy * pr, pr * orr, pr * orr * 0.78,
                       WHITE, pa, soft=1.15)

    # ---- arms BEHIND the loaf (hands grip in front, below) ----------
    # left arm: shoulder -> elbow out -> forearm under the loaf
    cv.capsule(322, 596, 262, 714, 35, INK)
    cv.capsule(322, 596, 262, 714, 27, TEAL)
    cv.capsule(262, 714, 396, 806, 33, INK)
    cv.capsule(262, 714, 396, 806, 25, TEAL)
    cv.ellipse(262, 714, 30, 30, INK)                # elbow joint
    cv.ellipse(262, 714, 23, 23, CORAL)
    cv.ellipse(256, 706, 8, 8, WHITE, 0.7)
    # right arm stretched far under the drooping end (straining!)
    cv.capsule(548, 590, 690, 712, 33, INK)
    cv.capsule(548, 590, 690, 712, 25, TEAL)
    cv.capsule(690, 712, 836, 826, 31, INK)
    cv.capsule(690, 712, 836, 826, 23, TEAL)

    # ============================================================ LOAF
    # Huge lopsided sourdough: proud dome on the left, a sagging dip,
    # then the collapsed right end spilling down like a melting cheek.
    loaf = []
    loaf += bezier((356, 748), (332, 618), (424, 514), (562, 502), 30)
    loaf += bezier((562, 502), (652, 496), (706, 528), (758, 584), 24)  # sag
    loaf += bezier((758, 584), (856, 640), (912, 724), (896, 810), 24)  # droop
    loaf += bezier((896, 810), (886, 862), (806, 866), (742, 838), 20)
    loaf += bezier((742, 838), (596, 868), (436, 856), (382, 808), 24)
    loaf += bezier((382, 808), (358, 788), (354, 770), (356, 748), 12)
    cv.ellipse(640, 862, 310, 34, (90, 48, 26), 0.4, soft=1.3)
    cv.polygon(loaf, GOLD)
    # crust shading: dark base, warm mid, pale crown (kept inside shape)
    cv.ellipse(620, 806, 272, 90, GOLD_D, 0.8, soft=1.05)
    cv.ellipse(826, 768, 92, 94, CRUST_D, 0.6, soft=1.15)
    cv.ellipse(552, 602, 212, 104, GOLD_L, 0.85, rot=-0.12, soft=1.15)
    cv.ellipse(496, 562, 132, 62, (252, 214, 140), 0.9, rot=-0.15, soft=1.2)
    cv.ellipse(396, 706, 50, 94, GOLD_D, 0.5, soft=1.3)
    cv.ellipse(700, 690, 120, 92, GOLD, 0.55, soft=1.3)
    # fold crease where the droop folds over itself
    cv.polyline(bezier((742, 640), (806, 676), (838, 724), (830, 786), 24),
                5, CRUST_D, 0.38)
    cv.polyline(bezier((726, 628), (792, 664), (826, 714), (818, 778), 24),
                3.5, GOLD_L, 0.45)
    # flour dusting baked onto the crust
    cv.speckles(rng, 572, 582, 186, 68, 70, WHITE, 0.5, 5)
    cv.speckles(rng, 770, 672, 104, 78, 34, WHITE, 0.35, 4)
    cv.speckles(rng, 610, 690, 240, 130, 60, CRUST_D, 0.28, 4)

    def slash(cx, cy, ang, ln, wid):
        """Tapered scoring slash: dark lip, pale opened crumb, highlight."""
        ca, sa = math.cos(ang), math.sin(ang)
        for (off, scale, col, al) in [(4, 1.25, CRUST_D, 0.8), (0, 1.0, SCORE, 1.0),
                                      (-2, 0.38, WHITE, 0.8)]:
            pts = []
            for i in range(17):
                t = i / 16 * 2 - 1
                wdt = wid * scale * math.sqrt(max(0.0, 1 - t * t))
                pts.append((cx + ca * t * ln / 2 - sa * (wdt + off),
                            cy + sa * t * ln / 2 + ca * (wdt + off)))
            for i in range(16, -1, -1):
                t = i / 16 * 2 - 1
                wdt = wid * scale * math.sqrt(max(0.0, 1 - t * t))
                pts.append((cx + ca * t * ln / 2 + sa * (wdt - off),
                            cy + sa * t * ln / 2 - ca * (wdt - off)))
            cv.polygon(pts, col, al)

    # three proud slashes on the dome, fourth sliding off the droop
    slash(468, 572, -0.62, 132, 11)
    slash(594, 548, -0.52, 140, 12)
    slash(704, 584, -0.34, 116, 10)
    slash(840, 702, 1.08, 126, 10)
    # a crack + escaping crumb bits on the droop
    cv.polyline([(752, 734), (782, 752), (776, 776), (804, 790)], 4, CRUST_D, 0.45)
    for (cx, cy, r) in [(692, 782, 9), (734, 810, 7), (652, 816, 6)]:
        cv.ellipse(cx, cy, r, r * 0.8, SCORE)
    cv.polyline(loaf + [loaf[0]], 7, INK)            # silhouette pops

    # ---- mitten hands gripping the bottom edge, floury ---------------
    for (hx, hy, flip) in [(408, 822, 1), (848, 842, -1)]:
        cv.ellipse(hx, hy, 44, 34, INK)
        cv.ellipse(hx, hy, 37, 28, TEAL_L, grad_to=TEAL)
        for fx in (-24, -8, 8, 24):                  # short curled fingers
            cv.capsule(hx + fx, hy - 6, hx + fx * 1.05, hy - 30, 10.5, INK)
            cv.capsule(hx + fx, hy - 6, hx + fx * 1.05, hy - 30, 7.5, TEAL_L)
        cv.capsule(hx - flip * 32, hy + 8, hx - flip * 46, hy - 16, 11, INK)  # thumb
        cv.capsule(hx - flip * 32, hy + 8, hx - flip * 46, hy - 16, 8, TEAL_L)
        cv.speckles(rng, hx, hy - 14, 32, 24, 18, WHITE, 0.9, 3.5)
    # strain lines by the right hand (it's heavy!)
    for (x1, y1, x2, y2) in [(922, 786, 952, 758), (930, 830, 966, 820),
                             (906, 736, 922, 700)]:
        cv.capsule(x1, y1, x2, y2, 5, INK, 0.6)

    # steam curls above the loaf only (never across the face)
    for (sx, sy, ph, hh) in [(694, 482, 0.0, 84), (768, 510, 1.6, 98),
                             (836, 566, 3.1, 84)]:
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((sx + math.sin(ph + t * 5.2) * 17 * (0.4 + t), sy - t * hh))
        cv.polyline(pts, 8, WHITE, 0.42)
        cv.polyline(pts, 4, WHITE, 0.65)

    # presentation sparkles (the proud ta-da beat)
    def sparkle(cx, cy, r, col=(255, 214, 110)):
        pts = []
        for i in range(8):
            ang = i * math.pi / 4 - math.pi / 2
            rad = r if i % 2 == 0 else r * 0.34
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        cv.polygon(pts, col, 0.95)
        cv.ellipse(cx, cy, r * 0.2, r * 0.2, WHITE, 0.95)
    sparkle(316, 540, 22)
    sparkle(930, 640, 25)
    sparkle(884, 512, 16)
    sparkle(262, 640, 14)

    # ---- props on the counter (edges only) ---------------------------
    # flour sack, bottom-left, spilling
    cv.ellipse(150, 856, 104, 26, (90, 48, 26), 0.35, soft=1.4)
    sack = (bezier((78, 852), (62, 760), (86, 700), (128, 682), 20)
            + bezier((128, 682), (168, 664), (214, 690), (226, 748), 20)
            + bezier((226, 748), (236, 806), (224, 852), (196, 856), 16)
            + [(104, 856)])
    cv.polygon(sack, (238, 216, 182))
    cv.ellipse(152, 770, 62, 84, (248, 232, 200), 0.8, soft=1.2)
    cv.polyline(sack + [sack[0]], 6, INK)
    cv.ellipse(152, 688, 52, 20, INK)                # open mouth of sack
    cv.ellipse(152, 686, 45, 15, WHITE)              # flour inside
    cv.ellipse(138, 678, 26, 12, WHITE)
    # wheat stalk emblem on sack
    cv.capsule(152, 830, 152, 748, 4, GOLD_D)
    for i in range(4):
        yy = 820 - i * 20
        cv.ellipse(134, yy, 16, 8, GOLD, rot=-0.6)
        cv.ellipse(170, yy, 16, 8, GOLD, rot=0.6)
    # spilled flour + robot handprint in it
    for (fx, fy, frx, fry) in [(268, 856, 72, 17), (222, 850, 38, 12),
                               (312, 852, 36, 11), (262, 844, 42, 12)]:
        cv.ellipse(fx, fy, frx, fry, WHITE, 0.88)
    cv.ellipse(276, 850, 17, 12, (232, 210, 182))    # palm print
    for fx in (-16, -6, 5, 15):
        cv.ellipse(276 + fx, 832, 5.5, 9, (232, 210, 182))
    # rolling pin, left, dusted
    cv.capsule(64, 946, 246, 920, 26, INK)
    cv.capsule(64, 946, 246, 920, 20, WOOD_L)
    cv.capsule(28, 952, 64, 946, 11, WOOD_D)
    cv.capsule(246, 920, 286, 914, 11, WOOD_D)
    cv.speckles(rng, 156, 932, 82, 14, 30, WHITE, 0.85, 3.5)
    # ---- counter front: crooked chalkboard + hanging towel ----------
    def rot_rect(cx, cy, w, h, ang):
        ca, sa = math.cos(ang), math.sin(ang)
        return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
                for (dx, dy) in [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]]

    bcx, bcy, bang = 452, 932, -0.035
    cv.capsule(bcx - 118, bcy - 58, bcx - 30, 856, 3, INK, 0.7)   # strings
    cv.capsule(bcx + 118, bcy - 64, bcx - 30, 856, 3, INK, 0.7)
    cv.ellipse(bcx - 30, 856, 7, 7, GREY)
    cv.polygon(rot_rect(bcx, bcy, 316, 128, bang), WOOD_D)
    cv.polygon(rot_rect(bcx, bcy, 316, 128, bang), INK, 0.0)
    cv.polyline(rot_rect(bcx, bcy, 316, 128, bang) + [rot_rect(bcx, bcy, 316, 128, bang)[0]], 5, INK)
    cv.polygon(rot_rect(bcx, bcy, 288, 102, bang), (58, 84, 82))
    cv.speckles(rng, bcx, bcy, 130, 42, 40, WHITE, 0.10, 3)       # chalk dust
    # chalk stroke letters: TA-DA!  (the robot's whole speech)
    glyphs = {
        "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
        "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.64), (0.76, 0.64)]],
        "-": [[(0.12, 0.5), (0.88, 0.5)]],
        "D": [[(0, 0), (0, 1)]],
        "!": [[(0.5, 0), (0.5, 0.66)]],
    }
    word, gw, gh, gap = "TA-DA!", 34, 52, 13
    total = len(word) * gw + (len(word) - 1) * gap
    ca, sa = math.cos(bang), math.sin(bang)
    def chalk(x, y):
        dx, dy = x - bcx, y - bcy
        return (bcx + dx * ca - dy * sa, bcy + dx * sa + dy * ca)
    for i, ch in enumerate(word):
        ox = bcx - total / 2 + i * (gw + gap)
        oy = bcy - gh / 2 - 4
        strokes = list(glyphs[ch])
        if ch == "D":
            strokes.append([(0, 0), (0.62, 0.04), (0.94, 0.28), (0.94, 0.72),
                            (0.62, 0.96), (0, 1)])
        for stroke in strokes:
            pts = [chalk(ox + px * gw, oy + py * gh) for (px, py) in stroke]
            cv.polyline(pts, 4.2, WHITE, 0.92)
        if ch == "!":
            dx_, dy_ = chalk(ox + gw / 2, oy + gh * 0.9)
            cv.ellipse(dx_, dy_, 5, 5, WHITE, 0.92)
    # little chalk loaf doodle under the word
    pts = [chalk(bcx - 34 + 68 * t / 20, bcy + 40 - 15 * math.sin(math.pi * t / 20))
           for t in range(21)]
    cv.polyline(pts, 3.2, WHITE, 0.75)
    cv.capsule(*chalk(bcx - 34, bcy + 40), *chalk(bcx + 34, bcy + 40), 3.2, WHITE, 0.75)
    # striped towel hanging right of the board
    towel = [(652, 854), (770, 854), (776, 988), (746, 968), (714, 990),
             (684, 968), (648, 986)]
    cv.polygon(towel, WHITE)
    cv.polyline(towel + [towel[0]], 5, INK)
    for tx in (680, 712, 744):
        cv.capsule(tx, 884, tx + 3, 972, 6, CORAL, 0.8)
    cv.rect(652, 854, 770, 868, CORAL)
    cv.rect(652, 868, 770, 874, CORAL_D)
    cv.speckles(rng, 712, 930, 44, 46, 14, WHITE, 0.5, 3)
    # scattered flour + crumbs across counter
    cv.speckles(rng, 512, 838, 430, 18, 90, WHITE, 0.5, 3.5)
    for _ in range(18):
        x, y = rng.uniform(320, 940), rng.uniform(856, 900)
        cv.ellipse(x, y, rng.uniform(3, 7), rng.uniform(2, 5), GOLD_L, 0.9)

    # ---- tiny mouse applauding a crumb (secondary gag) ---------------
    mx, my = 918, 946
    cv.ellipse(mx, my + 34, 52, 12, (90, 48, 26), 0.35, soft=1.4)
    cv.polyline(bezier((mx + 34, my + 26), (mx + 86, my + 30),
                       (mx + 92, my - 16), (mx + 70, my - 30), 24), 5, PINK)
    cv.ellipse(mx, my, 42, 38, INK)                  # body
    cv.ellipse(mx, my, 36, 32, (176, 172, 184), grad_to=(140, 138, 152))
    cv.ellipse(mx - 8, my + 12, 22, 18, WHITE, 0.75)  # belly
    cv.ellipse(mx - 26, my - 34, 30, 27, INK)        # head
    cv.ellipse(mx - 26, my - 34, 24, 22, (186, 182, 194), grad_to=(148, 146, 160))
    for (exx, eyy) in [(mx - 44, my - 56), (mx - 12, my - 60)]:  # ears
        cv.ellipse(exx, eyy, 15, 15, INK)
        cv.ellipse(exx, eyy, 11, 11, (176, 172, 184))
        cv.ellipse(exx, eyy, 6.5, 6.5, PINK)
    cv.ellipse(mx - 50, my - 26, 9, 8, PINK)         # nose pointing at loaf
    cv.ellipse(mx - 34, my - 40, 6, 7, INK)          # eye
    cv.ellipse(mx - 36, my - 43, 2.2, 2.6, WHITE)
    for wy in (-4, 2):                               # whiskers
        cv.capsule(mx - 52, my - 24 + wy, mx - 82, my - 30 + wy * 2, 2, INK, 0.7)
    # paws raised in applause + the prized crumb
    cv.capsule(mx - 30, my + 6, mx - 56, my - 14, 8, (160, 156, 170))
    cv.capsule(mx - 16, my + 14, mx - 44, my + 2, 8, (160, 156, 170))
    cv.ellipse(mx - 66, my + 26, 15, 12, GOLD_L)
    cv.ellipse(mx - 70, my + 20, 8, 6, SCORE)
    cv.ellipse(mx - 18, my + 36, 16, 8, PINK)        # feet
    cv.ellipse(mx + 18, my + 36, 16, 8, PINK)
    # applause marks
    for (x1, y1, x2, y2) in [(mx - 78, my - 44, mx - 92, my - 62),
                             (mx - 58, my - 58, mx - 62, my - 80)]:
        cv.capsule(x1, y1, x2, y2, 4, INK, 0.6)

    # ---- warm vignette -------------------------------------------------
    for i in range(46):
        a = 0.012 * (46 - i) / 46
        cv.rect(i, i, W - i, i + 1, (120, 64, 34), a)
        cv.rect(i, H - i - 1, W - i, H - i, (120, 64, 34), a)
        cv.rect(i, i, i + 1, H - i, (120, 64, 34), a)
        cv.rect(W - i - 1, i, W - i, H - i, (120, 64, 34), a)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    cv = Canvas()
    draw(cv)
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(cv.png_bytes())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
