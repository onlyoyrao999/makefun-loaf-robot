#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot's first sourdough (stdlib only).

Pure-Python PNG (zlib + struct, RGB rows, no Pillow): a tiny earnest
kitchen robot in an apron, one glowing eye squinting with pride, both
arms hoisting a hilariously lopsided loaf leaning sideways, flour
speckled over everything, warm kitchen behind. Writes a 1024x1024 PNG
to /output/entry.png (fallback ./entry.png).
"""
import math
import os
import random
import struct
import zlib

W = H = 1024


class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(H)]

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = x * 3
            self.rows[y][i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                self.set(x, y, color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        r = int(max(rx, ry)) + 2
        c, s = math.cos(rot), math.sin(rot)
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                dx, dy = x - cx, y - cy
                u, v = dx * c + dy * s, -dx * s + dy * c
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1:
                    self.set(x, y, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rounded(self, x0, y0, x1, y1, rad, color):
        for y in range(y0, y1):
            for x in range(x0, x1):
                qx = min(max(x, x0 + rad), x1 - rad)
                qy = min(max(y, y0 + rad), y1 - rad)
                if (x - qx) ** 2 + (y - qy) ** 2 <= rad * rad:
                    self.set(x, y, color)

    def line(self, x0, y0, x1, y1, width, color):
        r = width // 2 + 2
        for y in range(min(y0, y1) - r, max(y0, y1) + r + 1):
            for x in range(min(x0, x1) - r, max(x0, x1) + r + 1):
                dx, dy = x1 - x0, y1 - y0
                t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy or 1)))
                px, py = x0 + t * dx, y0 + t * dy
                if (x - px) ** 2 + (y - py) ** 2 <= (width / 2) ** 2:
                    self.set(x, y, color)

    def polygon(self, pts, color):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            for x in range(min(xs), max(xs) + 1):
                inside = False
                j = len(pts) - 1
                for i in range(len(pts)):
                    xi, yi = pts[i]; xj, yj = pts[j]
                    if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                        inside = not inside
                    j = i
                if inside:
                    self.set(x, y, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def write_png(path, rows):
    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def background(cv):
    # Warm gradient wall.
    for y in range(H):
        t = y / H
        col = (int(255 - 28 * t), int(231 - 62 * t), int(190 - 78 * t))
        cv.rect(0, y, W, y + 1, col)
    # Faint kitchen tiles.
    for x in range(0, W, 128):
        cv.rect(x, 0, x + 3, 790, (246, 205, 160))
    for y in range(0, 790, 128):
        cv.rect(0, y, W, y + 3, (246, 205, 160))
    # Sunny arched window, left.
    cv.rounded(62, 92, 292, 470, 105, (139, 92, 58))
    cv.rounded(82, 112, 272, 450, 88, (255, 244, 190))
    cv.circle(205, 205, 48, (255, 196, 64))
    cv.ellipse(140, 330, 78, 34, (255, 255, 240))
    cv.ellipse(225, 365, 70, 30, (255, 255, 240))
    cv.rect(170, 112, 184, 450, (139, 92, 58))
    cv.rect(82, 300, 272, 314, (139, 92, 58))
    # Sun shaft slanting in from the window (pale, behind everything else).
    cv.polygon([(120, 460), (280, 460), (620, 800), (330, 800)],
               (252, 222, 168))
    cv.polygon([(180, 460), (250, 460), (540, 800), (420, 800)],
               (254, 232, 186))
    # Festive bunting in the top corners, clear of the loaf.
    for bx, flip in [(0, 1), (1024, -1)]:
        pts = [(bx + flip * i * 34, 18 + int(46 * math.sin(i / 5.2)))
               for i in range(8)]
        for a, b in zip(pts, pts[1:]):
            cv.line(a[0], a[1], b[0], b[1], 5, (150, 96, 64))
        flag_cols = [(214, 96, 77), (240, 178, 84), (94, 164, 150),
                     (248, 156, 138), (150, 196, 140), (240, 150, 110),
                     (120, 170, 200)]
        for (fx, fy), col in zip(pts[1:], flag_cols):
            cv.polygon([(fx - 17, fy), (fx + 17, fy), (fx, fy + 46)], col)
    # Potted herb on the windowsill.
    cv.polygon([(96, 452), (150, 452), (140, 500), (106, 500)],
               (196, 96, 62))
    for hx, hy, hr in [(104, 438, 20), (126, 424, 24), (148, 440, 19),
                       (116, 452, 17), (140, 454, 16)]:
        cv.circle(hx, hy, hr, (96, 168, 96))
        cv.circle(hx - 5, hy - 6, hr // 2, (134, 198, 120))
    # Shelf with jars, right.
    cv.rect(742, 300, 972, 322, (139, 92, 58))
    for x, col, h in [(765, (214, 96, 77), 92), (835, (94, 164, 150), 118), (910, (240, 178, 84), 82)]:
        cv.rounded(x, 300 - h, x + 52, 302, 14, col)
        cv.rect(x - 3, 292 - h, x + 55, 306 - h, (96, 58, 40))
    # Hanging utensils.
    cv.line(790, 392, 790, 500, 10, (96, 58, 40))
    cv.circle(790, 532, 38, (176, 96, 62))
    cv.circle(790, 532, 27, (214, 138, 86))
    cv.line(900, 392, 900, 492, 10, (96, 58, 40))
    cv.ellipse(900, 535, 30, 46, (94, 164, 150))
    # Counter and shadow.
    cv.rect(0, 790, W, H, (154, 96, 58))
    cv.rect(0, 790, W, 824, (190, 124, 72))
    for x in range(0, W, 170):
        cv.rect(x, 824, x + 4, H, (132, 80, 48))
    cv.ellipse(512, 948, 300, 48, (116, 68, 42))


def main():
    cv = Canvas()
    background(cv)
    # --- Robot body (behind loaf, arms drawn later over it) ---
    # Feet / base
    cv.ellipse(430, 938, 78, 26, (64, 78, 92))
    cv.ellipse(600, 938, 78, 26, (64, 78, 92))
    # Body: earnest mint-teal tin torso with dark outline feel.
    cv.rounded(348, 612, 676, 934, 86, (52, 104, 112))
    cv.rounded(362, 626, 662, 920, 76, (112, 196, 184))
    cv.ellipse(430, 690, 52, 96, (150, 218, 205))  # highlight
    # Neck and head.
    cv.rect(478, 572, 546, 640, (82, 96, 110))
    cv.rounded(332, 372, 692, 606, 92, (72, 86, 100))
    cv.rounded(348, 388, 676, 590, 80, (255, 240, 214))
    # Ear dials.
    cv.circle(340, 492, 42, (240, 178, 84))
    cv.circle(340, 492, 24, (196, 112, 62))
    cv.circle(684, 492, 42, (240, 178, 84))
    cv.circle(684, 492, 24, (196, 112, 62))
    # Antenna with a proud cherry-red bulb (partly behind loaf).
    cv.line(512, 388, 512, 322, 14, (72, 86, 100))
    cv.circle(512, 308, 26, (224, 76, 70))
    cv.circle(503, 299, 8, (255, 190, 170))
    # --- Face: ONE big glowing eye, squinting with pride ---
    cv.ellipse(512, 478, 104, 88, (255, 214, 120))   # glow halo
    cv.ellipse(512, 478, 88, 72, (58, 66, 84))       # dark socket
    cv.ellipse(512, 486, 62, 42, (255, 196, 64))     # amber iris
    cv.ellipse(512, 490, 30, 26, (255, 232, 150))
    cv.circle(512, 490, 15, (70, 44, 30))            # pupil
    cv.circle(500, 476, 9, (255, 255, 255))          # sparkle
    # Proud squint: heavy upper lid sweeping down over the eye.
    cv.polygon([(424, 430), (600, 414), (604, 470), (560, 446),
                (512, 458), (462, 448), (420, 472)], (255, 240, 214))
    cv.arc(512, 486, 88, 62, math.pi * 1.08, math.pi * 1.92, 13, (72, 58, 52))
    # Raised proud brow tick + rosy cheeks + small smug smile.
    cv.line(448, 398, 576, 386, 12, (120, 84, 62))
    cv.ellipse(408, 538, 42, 24, (248, 156, 138))
    cv.ellipse(618, 538, 42, 24, (248, 156, 138))
    cv.arc(512, 532, 52, 34, math.pi * 0.15, math.pi * 0.85, 11, (120, 66, 52))
    cv.circle(558, 552, 7, (120, 66, 52))
    # Head rivets.
    for x, y in [(386, 426), (638, 426), (386, 556), (638, 556)]:
        cv.circle(x, y, 9, (176, 150, 120))
    # --- Apron ---
    cv.polygon([(438, 648), (586, 648), (640, 916), (384, 916)], (250, 246, 232))
    cv.polygon([(438, 648), (586, 648), (596, 706), (428, 706)], (238, 226, 204))
    cv.line(438, 648, 470, 606, 16, (214, 96, 77))   # straps
    cv.line(586, 648, 554, 606, 16, (214, 96, 77))
    cv.rounded(458, 788, 566, 880, 18, (214, 196, 168))  # pocket outline
    cv.rounded(466, 796, 558, 872, 14, (244, 238, 220))
    cv.rounded(466, 796, 558, 822, 12, (214, 96, 77))
    cv.circle(512, 742, 20, (240, 178, 84))          # apron badge
    cv.circle(512, 742, 11, (255, 232, 170))
    # --- Arms hoisting upward (drawn over body, under loaf) ---
    for sx, ex, ey in [(372, 272, 322), (652, 748, 296)]:
        cv.line(sx, 680, ex, ey + 60, 58, (52, 104, 112))
        cv.line(sx, 680, ex, ey + 60, 42, (112, 196, 184))
        cv.circle(sx, 680, 40, (240, 178, 84))       # shoulder joint
        cv.circle(sx, 680, 20, (196, 112, 62))
        # Three-finger gripper hands reaching under the loaf.
        cv.circle(ex, ey + 48, 34, (82, 96, 110))
        for dx in (-30, 0, 30):
            cv.line(ex, ey + 44, ex + dx, ey - 6, 20, (82, 96, 110))
            cv.circle(ex + dx, ey - 8, 13, (110, 126, 142))
    # --- Tilted wooden board the loaf is about to slide off ---
    # Board leans with the loaf; grippers (drawn above) hold it from below.
    cv.polygon([(196, 344), (828, 238), (846, 282), (214, 388)],
               (120, 72, 42))                       # board edge / shadow side
    cv.polygon([(196, 330), (828, 224), (846, 268), (214, 374)],
               (196, 138, 84))                      # board top
    for t in (0.18, 0.42, 0.66, 0.88):              # wood grain streaks
        gx = int(196 + (828 - 196) * t)
        gy = int(330 + (224 - 330) * t)
        cv.line(gx - 46, gy + 14, gx + 46, gy - 2, 6, (170, 112, 64))
    cv.ellipse(852, 252, 34, 20, (170, 112, 64), rot=-0.17)  # handle end
    cv.circle(858, 250, 8, (120, 72, 42))           # hanging hole
    # Crumbs already escaping off the low (right) end of the board.
    for cx, cy, cr in [(806, 330, 9), (838, 386, 7), (782, 402, 6),
                       (856, 448, 5), (820, 470, 4)]:
        cv.circle(cx, cy, cr, (206, 138, 72))
        cv.circle(cx - 2, cy - 2, max(2, cr // 2), (240, 190, 110))
    # --- The hilariously lopsided sourdough, leaning sideways ---
    tilt = -0.24  # whole loaf leans left
    cv.ellipse(512, 252, 272, 128, (124, 66, 32), rot=tilt)      # dark underside
    cv.ellipse(512, 228, 266, 142, (146, 84, 40), rot=tilt)      # crust edge
    cv.ellipse(512, 214, 254, 132, (206, 138, 72), rot=tilt)     # golden body
    cv.ellipse(408, 168, 168, 92, (232, 172, 96), rot=tilt)      # bulging high side
    cv.ellipse(648, 252, 132, 66, (188, 116, 58), rot=tilt)      # sagging low side
    # The low side droops over the board edge like it is melting off.
    cv.ellipse(742, 292, 52, 58, (196, 124, 62), rot=0.35)
    cv.ellipse(730, 272, 34, 38, (222, 158, 86), rot=0.35)
    cv.circle(758, 348, 13, (196, 124, 62))                      # dough drip
    cv.ellipse(388, 138, 104, 42, (248, 202, 130), rot=tilt)     # highlight
    cv.ellipse(356, 126, 52, 20, (255, 224, 168), rot=tilt)      # hot highlight
    # Toasted speckles and a dusting of flour baked onto the crust.
    crust_rng = random.Random(77)
    for _ in range(90):
        a = crust_rng.uniform(0, 6.283)
        rr = crust_rng.uniform(0.25, 0.92)
        sx = int(512 + 240 * rr * math.cos(a))
        sy = int(214 + 118 * rr * math.sin(a) - 0.24 * (sx - 512))
        cv.circle(sx, sy, crust_rng.randint(2, 4), (172, 104, 52))
    for fx, fy, frx in [(330, 150, 44), (470, 112, 52), (600, 140, 40)]:
        cv.ellipse(fx, fy, frx, 13, (252, 238, 214), rot=tilt)
    # Scoring slashes (pale, following the lean) with a shadow lip below.
    for cx, cy in [(355, 188), (490, 162), (615, 194)]:
        cv.line(cx - 56, cy + 34, cx + 56, cy - 18, 30, (166, 98, 48))
        cv.line(cx - 58, cy + 26, cx + 58, cy - 26, 30, (250, 226, 180))
        cv.line(cx - 58, cy + 26, cx + 58, cy - 26, 13, (255, 244, 214))
    # Soft shadow the loaf casts across the top of the robot's head.
    cv.ellipse(392, 404, 52, 18, (232, 214, 186))
    cv.ellipse(632, 404, 52, 18, (232, 214, 186))
    # Gripper fingertips peeking over the board's front edge (left hand;
    # the right hand is hidden behind the loaf's drooping low side).
    for hx, hy in [(272, 366)]:
        for dx in (-34, 0, 34):
            cv.circle(hx + dx, hy - abs(dx) // 6, 15, (82, 96, 110))
            cv.circle(hx + dx - 4, hy - abs(dx) // 6 - 5, 6, (140, 156, 172))
    # One cheeky bubble blister on the crust.
    cv.circle(692, 232, 22, (240, 190, 110))
    cv.circle(685, 225, 7, (255, 232, 180))
    # Steam curls rising off the loaf.
    for bx in (350, 512, 664):
        pts = [(bx + int(22 * math.sin(i / 9.0)), 104 - i * 2) for i in range(26)]
        for a, b in zip(pts, pts[1:]):
            cv.line(a[0], a[1], b[0], b[1], 13, (255, 250, 238))
    # Pride sparkles around the loaf.
    for x, y, r in [(168, 150, 30), (856, 128, 36), (896, 300, 24), (132, 330, 22)]:
        cv.polygon([(x, y - r), (x + r // 4, y - r // 4), (x + r, y),
                    (x + r // 4, y + r // 4), (x, y + r), (x - r // 4, y + r // 4),
                    (x - r, y), (x - r // 4, y - r // 4)], (255, 196, 64))
    # --- Flour dusting: speckles everywhere it shouldn't be ---
    rng = random.Random(20261214)
    zones = [(348, 388, 676, 590), (384, 648, 640, 916), (240, 300, 790, 420)]
    for x0, y0, x1, y1 in zones:
        for _ in range(80):
            x, y = rng.randint(x0, x1), rng.randint(y0, y1)
            cv.circle(x, y, rng.randint(2, 4), (255, 255, 250))
    # Bigger flour smears on apron and head edge (kept off the eye).
    for x, y, rx, ry in [(398, 438, 30, 14),
                         (470, 850, 48, 20), (580, 720, 36, 15)]:
        cv.ellipse(x, y, rx, ry, (255, 255, 250))
    # A flour handprint slapped on the apron: palm plus four fingers.
    cv.ellipse(478, 700, 26, 30, (255, 255, 250))
    for fx, fy in [(448, 662), (470, 652), (492, 654), (510, 668)]:
        cv.ellipse(fx, fy, 9, 18, (255, 255, 250))
    cv.ellipse(442, 696, 16, 9, (255, 255, 250), rot=0.7)   # thumb
    # Flour clouds still hanging around the head and raised arms.
    for cx, cy in [(316, 420), (706, 404), (300, 560), (724, 540)]:
        for dx, dy, r in [(0, 0, 30), (-28, 8, 22), (28, 10, 24),
                          (-12, -16, 20), (16, -14, 18)]:
            cv.circle(cx + dx, cy + dy, r, (255, 252, 244))
    # Dust motes drifting in the window light shaft.
    for _ in range(70):
        mx = rng.randint(150, 560)
        my = rng.randint(470, 780)
        if mx < 300 + (my - 460) * 0.9:
            cv.circle(mx, my, rng.randint(2, 3), (255, 246, 220))
    # Floury footprints trailing across the counter.
    for fx, fy, flip in [(150, 902, 1), (226, 946, -1), (806, 912, -1),
                         (882, 954, 1)]:
        cv.ellipse(fx, fy, 30, 13, (255, 246, 230), rot=0.3 * flip)
        for tx in (-18, -6, 6, 18):
            cv.circle(fx + tx, fy - 16, 6, (255, 246, 230))
    # Flour puffs at the base + scattered on the counter.
    for x, y, r in [(300, 930, 44), (724, 934, 50), (512, 956, 60)]:
        cv.ellipse(x, y, r, r // 2, (255, 250, 240))
    for _ in range(160):
        cv.circle(rng.randint(40, 984), rng.randint(850, 1000),
                  rng.randint(2, 5), (255, 244, 224))
    rows = cv.rows
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    write_png(out, rows)
    print(out)


if __name__ == "__main__":
    main()
