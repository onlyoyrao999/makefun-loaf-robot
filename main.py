#!/usr/bin/env python3
"""Loaf Achieved -- a flour-dusted robot hoists its first sourdough.

Stdlib-only 1024x1024 PNG generator (zlib + struct, RGB, no Pillow).
A proud one-eyed kitchen robot in an apron lifts a hilariously
lopsided loaf on a tilted board; flour is speckled over everything.
Writes /output/entry.png when /output exists, else ./entry.png.
"""
import math
import os
import random
import struct
import zlib

SIZE = 1024

# Warm bakery palette, named so the drawing code reads like a recipe.
CREAM = (255, 241, 216)
WALL_HI = (255, 233, 196)
WALL_LO = (240, 196, 148)
TILE_LINE = (238, 199, 156)
WOOD_DARK = (122, 74, 44)
WOOD = (168, 106, 62)
WOOD_LIGHT = (205, 146, 88)
TEAL_DARK = (46, 98, 108)
TEAL = (108, 192, 180)
TEAL_LIGHT = (156, 220, 208)
STEEL = (78, 92, 108)
STEEL_LIGHT = (138, 154, 170)
GOLD = (242, 182, 88)
AMBER = (255, 198, 66)
CORAL = (218, 100, 80)
CRUST_DARK = (128, 68, 34)
CRUST = (204, 136, 70)
CRUST_LIGHT = (236, 176, 98)
CRUMB = (252, 230, 184)
FLOUR = (255, 253, 246)
INK = (84, 58, 46)


def mix(a, b, t):
    """Blend colour a toward colour b by fraction t."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """A tiny RGB raster with the handful of shapes this scene needs."""

    def __init__(self, size=SIZE):
        self.size = size
        self.rows = [bytearray(size * 3) for _ in range(size)]

    def px(self, x, y, colour):
        if 0 <= x < self.size and 0 <= y < self.size:
            i = x * 3
            self.rows[y][i:i + 3] = bytes(colour)

    def blend_px(self, x, y, colour, alpha):
        """Paint with translucency, for shadows and soft glows."""
        if 0 <= x < self.size and 0 <= y < self.size:
            i = x * 3
            row = self.rows[y]
            for c in range(3):
                row[i + c] = int(row[i + c] * (1 - alpha) + colour[c] * alpha)

    def rect(self, x0, y0, x1, y1, colour):
        x0, x1 = max(0, x0), min(self.size, x1)
        if x1 <= x0:
            return
        span = bytes(colour) * (x1 - x0)
        for y in range(max(0, y0), min(self.size, y1)):
            self.rows[y][x0 * 3:x1 * 3] = span

    def ellipse(self, cx, cy, rx, ry, colour, rot=0.0, alpha=1.0):
        reach = int(max(rx, ry)) + 2
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        for y in range(int(cy - reach), int(cy + reach) + 1):
            for x in range(int(cx - reach), int(cx + reach) + 1):
                dx, dy = x - cx, y - cy
                u = dx * cos_r + dy * sin_r
                v = -dx * sin_r + dy * cos_r
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    if alpha >= 1.0:
                        self.px(x, y, colour)
                    else:
                        self.blend_px(x, y, colour, alpha)

    def circle(self, cx, cy, r, colour, alpha=1.0):
        self.ellipse(cx, cy, r, r, colour, alpha=alpha)

    def rounded(self, x0, y0, x1, y1, radius, colour):
        for y in range(y0, y1):
            for x in range(x0, x1):
                qx = min(max(x, x0 + radius), x1 - radius)
                qy = min(max(y, y0 + radius), y1 - radius)
                if (x - qx) ** 2 + (y - qy) ** 2 <= radius * radius:
                    self.px(x, y, colour)

    def line(self, x0, y0, x1, y1, width, colour):
        pad = width // 2 + 2
        dx, dy = x1 - x0, y1 - y0
        length_sq = dx * dx + dy * dy or 1
        for y in range(min(y0, y1) - pad, max(y0, y1) + pad + 1):
            for x in range(min(x0, x1) - pad, max(x0, x1) + pad + 1):
                t = ((x - x0) * dx + (y - y0) * dy) / length_sq
                t = max(0.0, min(1.0, t))
                near_x, near_y = x0 + t * dx, y0 + t * dy
                if (x - near_x) ** 2 + (y - near_y) ** 2 <= (width / 2) ** 2:
                    self.px(x, y, colour)

    def polygon(self, points, colour):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            for x in range(min(xs), max(xs) + 1):
                inside = False
                j = len(points) - 1
                for i in range(len(points)):
                    xi, yi = points[i]
                    xj, yj = points[j]
                    if (yi > y) != (yj > y):
                        cross_x = (xj - xi) * (y - yi) / (yj - yi) + xi
                        if x < cross_x:
                            inside = not inside
                    j = i
                if inside:
                    self.px(x, y, colour)

    def arc(self, cx, cy, rx, ry, start, end, width, colour):
        steps = 96
        previous = None
        for i in range(steps + 1):
            angle = start + (end - start) * i / steps
            point = (int(cx + rx * math.cos(angle)),
                     int(cy + ry * math.sin(angle)))
            if previous is not None:
                self.line(previous[0], previous[1], point[0], point[1],
                          width, colour)
            previous = point

    def sparkle(self, cx, cy, r, colour):
        waist = max(2, r // 4)
        self.polygon([(cx, cy - r), (cx + waist, cy - waist), (cx + r, cy),
                      (cx + waist, cy + waist), (cx, cy + r),
                      (cx - waist, cy + waist), (cx - r, cy),
                      (cx - waist, cy - waist)], colour)

    def speckles(self, rng, box, count, colour, r_lo=2, r_hi=4):
        x0, y0, x1, y1 = box
        for _ in range(count):
            self.circle(rng.randint(x0, x1), rng.randint(y0, y1),
                        rng.randint(r_lo, r_hi), colour)


def write_png(path, canvas):
    """Encode the canvas as a true-colour PNG using only zlib/struct."""
    raw = b"".join(b"\x00" + bytes(row) for row in canvas.rows)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", canvas.size, canvas.size, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
           chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as handle:
        handle.write(png)
    return len(png)


def paint_background(cv):
    """Sunny tiled kitchen: window left, shelf right, wooden counter."""
    for y in range(SIZE):
        cv.rect(0, y, SIZE, y + 1, mix(WALL_HI, WALL_LO, y / SIZE))
    for x in range(0, SIZE, 128):                     # tile grout
        cv.rect(x, 0, x + 3, 792, TILE_LINE)
    for y in range(0, 792, 128):
        cv.rect(0, y, SIZE, y + 3, TILE_LINE)

    # Arched window with a low sun and two lazy clouds.
    cv.rounded(58, 88, 296, 474, 108, WOOD_DARK)
    cv.rounded(80, 110, 274, 452, 90, (255, 246, 196))
    cv.circle(204, 202, 50, AMBER)
    cv.circle(204, 202, 66, (255, 220, 130), alpha=0.45)
    cv.ellipse(138, 332, 80, 34, (255, 255, 242))
    cv.ellipse(226, 368, 72, 30, (255, 255, 242))
    cv.rect(170, 110, 185, 452, WOOD_DARK)            # mullions
    cv.rect(80, 300, 274, 315, WOOD_DARK)
    cv.rect(48, 470, 306, 492, WOOD)                  # sill

    # Slanting shaft of window light across the counter.
    cv.polygon([(112, 492), (292, 492), (648, 820), (318, 820)],
               (253, 226, 172))
    cv.polygon([(186, 492), (256, 492), (548, 820), (414, 820)],
               (255, 236, 192))

    # Bunting strung in both top corners, clear of the loaf.
    flag_colours = [CORAL, GOLD, (94, 164, 150), (248, 156, 138),
                    (150, 196, 140), (240, 150, 110), (120, 170, 200)]
    for origin, flip in ((0, 1), (SIZE, -1)):
        knots = [(origin + flip * i * 34, 16 + int(44 * math.sin(i / 5.2)))
                  for i in range(8)]
        for a, b in zip(knots, knots[1:]):
            cv.line(a[0], a[1], b[0], b[1], 5, (150, 96, 64))
        for (fx, fy), colour in zip(knots[1:], flag_colours):
            cv.polygon([(fx - 17, fy), (fx + 17, fy), (fx, fy + 46)], colour)

    # Potted herb catching the sun on the sill.
    cv.polygon([(96, 446), (152, 446), (142, 492), (106, 492)], CORAL)
    cv.rect(92, 436, 156, 450, (196, 84, 62))
    for hx, hy, hr in [(104, 424, 20), (126, 408, 25), (148, 426, 19),
                       (114, 438, 17), (140, 440, 16)]:
        cv.circle(hx, hy, hr, (92, 164, 92))
        cv.circle(hx - 5, hy - 6, max(4, hr // 2), (136, 200, 122))

    # Shelf of jam jars and hanging pans on the right wall.
    cv.rect(740, 302, 974, 324, WOOD_DARK)
    cv.polygon([(764, 324), (792, 324), (764, 356)], WOOD_DARK)
    cv.polygon([(946, 324), (974, 324), (974, 356)], WOOD_DARK)
    jars = [(766, CORAL, 94), (838, (94, 164, 150), 120), (912, GOLD, 84)]
    for jx, colour, height in jars:
        cv.rounded(jx, 302 - height, jx + 52, 304, 14, colour)
        cv.rounded(jx + 8, 314 - height, jx + 20, 292, 6,
                   mix(colour, FLOUR, 0.45))
        cv.rect(jx - 3, 294 - height, jx + 55, 308 - height, (96, 58, 40))
    cv.line(792, 392, 792, 500, 10, (96, 58, 40))
    cv.circle(792, 534, 39, (176, 96, 62))
    cv.circle(792, 534, 27, (216, 140, 88))
    cv.line(902, 392, 902, 492, 10, (96, 58, 40))
    cv.ellipse(902, 538, 31, 47, (94, 164, 150))
    cv.ellipse(902, 538, 20, 34, (122, 190, 176))

    # Counter top, front boards, and the robot's soft ground shadow.
    cv.rect(0, 792, SIZE, SIZE, (152, 94, 56))
    cv.rect(0, 792, SIZE, 826, (194, 128, 74))
    for x in range(0, SIZE, 170):
        cv.rect(x, 826, x + 4, SIZE, (130, 78, 46))
    cv.ellipse(512, 950, 306, 50, (110, 64, 40), alpha=0.55)


def paint_robot(cv):
    """The baker: mint tin torso, cream head, one proud glowing eye."""
    # Stubby feet planted wide under the effort of the lift.
    for fx in (428, 598):
        cv.ellipse(fx, 940, 80, 27, (58, 72, 88))
        cv.ellipse(fx - 14, 930, 46, 14, STEEL_LIGHT)

    # Torso with a darker rim so it pops against the warm wall.
    cv.rounded(346, 610, 678, 936, 88, TEAL_DARK)
    cv.rounded(361, 625, 663, 921, 77, TEAL)
    cv.ellipse(428, 700, 50, 104, TEAL_LIGHT)          # belly highlight
    cv.ellipse(624, 820, 34, 92, mix(TEAL, TEAL_DARK, 0.35))
    for rivet_y in (668, 884):                          # torso rivets
        cv.circle(386, rivet_y, 8, TEAL_DARK)
        cv.circle(638, rivet_y, 8, TEAL_DARK)

    # Neck, then the big rounded head.
    cv.rect(478, 568, 546, 642, STEEL)
    for ring_y in (586, 606, 626):
        cv.rect(478, ring_y, 546, ring_y + 7, STEEL_LIGHT)
    cv.rounded(330, 370, 694, 608, 94, STEEL)
    cv.rounded(347, 387, 677, 591, 82, CREAM)
    cv.ellipse(420, 448, 58, 84, (255, 250, 234))       # face highlight

    # Brass ear dials with a screw slot each.
    for ear_x in (338, 686):
        cv.circle(ear_x, 492, 43, GOLD)
        cv.circle(ear_x, 492, 25, (198, 114, 62))
        cv.line(ear_x - 15, 492, ear_x + 15, 492, 8, (140, 76, 42))

    # Antenna, its cherry bulb peeking out from behind the loaf.
    cv.line(512, 390, 512, 320, 14, STEEL)
    cv.circle(512, 306, 27, (226, 76, 70))
    cv.circle(512, 306, 40, (255, 150, 130), alpha=0.35)
    cv.circle(502, 296, 8, (255, 196, 176))

    # One enormous amber eye, glowing, squinting with pride.
    cv.ellipse(512, 480, 112, 94, (255, 216, 122), alpha=0.65)  # halo
    cv.ellipse(512, 480, 90, 74, (56, 64, 82))                  # socket
    cv.ellipse(512, 488, 64, 44, AMBER)                         # iris
    cv.ellipse(512, 492, 38, 30, (255, 226, 140))
    cv.circle(512, 492, 16, (72, 44, 30))                       # pupil
    cv.circle(499, 477, 9, FLOUR)                              # sparkle
    cv.circle(526, 504, 5, (255, 244, 200))
    # Heavy upper lid sweeping down: the proud squint itself.
    cv.polygon([(422, 428), (602, 412), (606, 472), (558, 446),
                (512, 459), (462, 448), (418, 474)], CREAM)
    cv.arc(512, 488, 90, 64, math.pi * 1.07, math.pi * 1.93, 13, INK)
    # Raised brow tick, rosy cheeks, small smug smile.
    cv.line(446, 400, 578, 388, 12, (122, 84, 62))
    cv.ellipse(406, 540, 43, 24, (248, 158, 140), alpha=0.85)
    cv.ellipse(620, 540, 43, 24, (248, 158, 140), alpha=0.85)
    cv.arc(512, 530, 54, 36, math.pi * 0.14, math.pi * 0.86, 11,
           (122, 66, 52))
    cv.circle(560, 554, 7, (122, 66, 52))
    for rx, ry in [(386, 426), (638, 426), (386, 558), (638, 558)]:
        cv.circle(rx, ry, 9, (178, 152, 122))

    # Apron over the torso, coral straps and a roomy pocket.
    cv.line(440, 652, 472, 604, 17, CORAL)
    cv.line(584, 652, 552, 604, 17, CORAL)
    cv.polygon([(436, 646), (588, 646), (642, 918), (382, 918)],
               (250, 246, 232))
    cv.polygon([(436, 646), (588, 646), (598, 708), (426, 708)],
               (238, 226, 204))
    cv.line(436, 646, 382, 918, 7, (222, 208, 182))
    cv.line(588, 646, 642, 918, 7, (222, 208, 182))
    cv.circle(512, 744, 21, GOLD)                       # baker badge
    cv.circle(512, 744, 12, (255, 234, 172))
    cv.sparkle(512, 744, 9, CORAL)
    cv.rounded(456, 788, 568, 882, 18, (214, 196, 168))  # pocket
    cv.rounded(465, 797, 559, 873, 14, (244, 238, 220))
    cv.rounded(465, 797, 559, 824, 12, CORAL)
    cv.line(465, 824, 559, 824, 6, (186, 78, 62))


def paint_arms(cv):
    """Both arms hoisted high, grippers braced under the board."""
    grips = [(370, 272, 322), (654, 750, 294)]  # shoulder x, hand x, hand y
    for shoulder_x, hand_x, hand_y in grips:
        cv.line(shoulder_x, 682, hand_x, hand_y + 62, 60, TEAL_DARK)
        cv.line(shoulder_x, 682, hand_x, hand_y + 62, 43, TEAL)
        cv.line(shoulder_x - 8, 668, hand_x - 6, hand_y + 70, 13,
                TEAL_LIGHT)
        cv.circle(shoulder_x, 682, 41, GOLD)            # shoulder joint
        cv.circle(shoulder_x, 682, 21, (198, 114, 62))
        cv.circle(shoulder_x - 7, 674, 7, (255, 230, 170))
        cv.circle(hand_x, hand_y + 50, 35, STEEL)       # gripper palm
        for dx in (-31, 0, 31):                          # three fingers
            cv.line(hand_x, hand_y + 46, hand_x + dx, hand_y - 8, 21,
                    STEEL)
            cv.circle(hand_x + dx, hand_y - 10, 13, STEEL_LIGHT)


def paint_board_and_loaf(cv):
    """Tilted board plus the gloriously lopsided sourdough on it."""
    # Board leaning with the loaf; the grippers hold it from below.
    cv.polygon([(194, 346), (830, 236), (848, 282), (212, 390)], WOOD_DARK)
    cv.polygon([(194, 330), (830, 222), (848, 266), (212, 374)], WOOD_LIGHT)
    cv.polygon([(194, 330), (830, 222), (836, 240), (200, 348)],
               mix(WOOD_LIGHT, FLOUR, 0.25))
    for t in (0.16, 0.4, 0.64, 0.86):                    # grain streaks
        gx = int(194 + (830 - 194) * t)
        gy = int(330 + (222 - 330) * t)
        cv.line(gx - 48, gy + 15, gx + 48, gy - 2, 6, WOOD)
    cv.ellipse(854, 250, 35, 20, WOOD, rot=-0.17)        # handle end
    cv.circle(860, 248, 8, WOOD_DARK)                    # hanging hole

    # Crumbs already escaping off the board's low right end.
    for cx, cy, cr in [(808, 330, 9), (840, 388, 7), (784, 404, 6),
                       (858, 450, 5), (822, 472, 4), (796, 452, 4)]:
        cv.circle(cx, cy, cr, CRUST)
        cv.circle(cx - 2, cy - 2, max(2, cr // 2), CRUST_LIGHT)

    # The loaf: high bulging left side, sagging right, leaning hard.
    tilt = -0.24
    cv.ellipse(512, 256, 274, 128, CRUST_DARK, rot=tilt)   # underside
    cv.ellipse(512, 230, 268, 144, (148, 84, 40), rot=tilt)
    cv.ellipse(512, 214, 256, 134, CRUST, rot=tilt)        # golden body
    cv.ellipse(406, 166, 170, 94, CRUST_LIGHT, rot=tilt)   # high side
    cv.ellipse(650, 252, 134, 67, (190, 118, 58), rot=tilt)  # low side
    # Dough drooping over the board edge like it is melting off.
    cv.ellipse(744, 294, 53, 59, (198, 126, 62), rot=0.35)
    cv.ellipse(731, 273, 35, 39, (224, 160, 86), rot=0.35)
    cv.circle(760, 352, 13, (198, 126, 62))                # dough drip
    cv.circle(756, 347, 5, CRUST_LIGHT)
    cv.ellipse(386, 136, 106, 43, (248, 204, 132), rot=tilt)
    cv.ellipse(354, 124, 53, 20, (255, 226, 170), rot=tilt)

    # Toasted speckles baked into the crust, following the lean.
    rng = random.Random(77)
    for _ in range(110):
        angle = rng.uniform(0, 6.283)
        radius = rng.uniform(0.2, 0.93)
        sx = int(512 + 242 * radius * math.cos(angle))
        sy = int(214 + 120 * radius * math.sin(angle) - 0.24 * (sx - 512))
        cv.circle(sx, sy, rng.randint(2, 4), (172, 104, 52))
    # Pale flour patches still clinging to the top of the crust.
    for fx, fy, frx in [(328, 148, 45), (470, 110, 54), (602, 140, 41)]:
        cv.ellipse(fx, fy, frx, 13, (252, 238, 214), rot=tilt)

    # Three scoring slashes, pale crumb with a shadow lip below each.
    for cx, cy in [(354, 188), (490, 160), (616, 194)]:
        cv.line(cx - 57, cy + 35, cx + 57, cy - 17, 31, (166, 98, 48))
        cv.line(cx - 59, cy + 27, cx + 59, cy - 25, 31, CRUMB)
        cv.line(cx - 59, cy + 27, cx + 59, cy - 25, 13, (255, 245, 216))

    # One cheeky bubble blister and soft loaf-shadow on the head.
    cv.circle(694, 232, 22, (242, 192, 112))
    cv.circle(687, 225, 7, (255, 234, 182))
    cv.ellipse(392, 406, 54, 18, (232, 214, 186), alpha=0.8)
    cv.ellipse(634, 406, 54, 18, (232, 214, 186), alpha=0.8)

    # Left gripper fingertips peeking over the board's front edge.
    for dx in (-35, 0, 35):
        fy = 368 - abs(dx) // 6
        cv.circle(272 + dx, fy, 15, STEEL)
        cv.circle(272 + dx - 4, fy - 5, 6, STEEL_LIGHT)


def paint_flour_and_steam(cv):
    """Steam curls, pride sparkles, and flour absolutely everywhere."""
    # Steam rising off the fresh loaf in three wavy ribbons.
    for base_x in (348, 512, 666):
        points = [(base_x + int(23 * math.sin(i / 9.0)), 106 - i * 2)
                  for i in range(27)]
        for a, b in zip(points, points[1:]):
            cv.line(a[0], a[1], b[0], b[1], 14, (255, 250, 238))
        for a, b in zip(points, points[1:]):
            cv.line(a[0], a[1], b[0], b[1], 6, FLOUR)

    for x, y, r in [(166, 148, 31), (858, 126, 37), (898, 302, 25),
                    (130, 332, 23), (764, 92, 20)]:
        cv.sparkle(x, y, r, AMBER)
        cv.circle(x, y, max(3, r // 6), (255, 240, 190))

    rng = random.Random(20261214)
    # Fine dusting over head, apron and board.
    cv.speckles(rng, (348, 390, 676, 590), 85, FLOUR)
    cv.speckles(rng, (386, 650, 638, 914), 85, FLOUR)
    cv.speckles(rng, (238, 296, 792, 420), 70, FLOUR)
    # Bigger smears, carefully kept off the eye.
    for x, y, rx, ry in [(396, 436, 31, 14), (468, 852, 49, 20),
                         (582, 718, 37, 15), (628, 452, 26, 12)]:
        cv.ellipse(x, y, rx, ry, FLOUR, alpha=0.92)
    # A floury handprint slapped proudly on the apron.
    cv.ellipse(478, 702, 27, 31, FLOUR)
    for fx, fy in [(447, 663), (469, 652), (492, 654), (511, 669)]:
        cv.ellipse(fx, fy, 9, 19, FLOUR)
    cv.ellipse(441, 698, 16, 9, FLOUR, rot=0.7)          # thumb

    # Flour clouds still hanging around head and raised arms.
    for cx, cy in [(314, 422), (708, 406), (298, 562), (726, 542)]:
        for dx, dy, r in [(0, 0, 31), (-29, 9, 23), (29, 11, 25),
                          (-13, -17, 21), (17, -15, 19)]:
            cv.circle(cx + dx, cy + dy, r, (255, 252, 244), alpha=0.9)
    # Dust motes drifting through the window-light shaft.
    for _ in range(80):
        mx, my = rng.randint(150, 580), rng.randint(470, 790)
        if mx < 300 + (my - 460) * 0.9:
            cv.circle(mx, my, rng.randint(2, 3), (255, 246, 220))
    # Floury footprints trailing across the counter.
    for fx, fy, flip in [(148, 904, 1), (224, 948, -1), (808, 914, -1),
                         (884, 956, 1)]:
        cv.ellipse(fx, fy, 31, 13, (255, 246, 230), rot=0.3 * flip)
        for tx in (-18, -6, 6, 18):
            cv.circle(fx + tx, fy - 16, 6, (255, 246, 230))
    # Puffs at the base and a general scatter over the counter.
    for x, y, r in [(298, 932, 45), (726, 936, 51), (512, 958, 62)]:
        cv.ellipse(x, y, r, r // 2, (255, 250, 240), alpha=0.95)
    cv.speckles(rng, (40, 850, 984, 1000), 170, (255, 244, 224), 2, 5)


def main():
    canvas = Canvas()
    paint_background(canvas)
    paint_robot(canvas)
    paint_arms(canvas)
    paint_board_and_loaf(canvas)
    paint_flour_and_steam(canvas)
    paint_finish(canvas)
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    size = write_png(out, canvas)
    print(out, size)


def paint_finish(cv):
    """Foreground props and a warm photographic finish."""
    # Open flour sack slumped at the left of the counter.
    cv.ellipse(142, 982, 96, 26, (110, 64, 40), alpha=0.45)
    cv.polygon([(76, 872), (208, 872), (228, 984), (56, 984)],
               (232, 214, 182))
    cv.polygon([(76, 872), (208, 872), (214, 918), (70, 918)],
               (244, 230, 202))
    cv.ellipse(142, 872, 68, 24, (214, 192, 158))        # sack mouth
    cv.ellipse(142, 866, 54, 19, FLOUR)                  # flour heaped up
    cv.ellipse(126, 856, 30, 13, FLOUR)
    cv.line(84, 936, 200, 936, 7, (198, 172, 134))       # stitched seam
    for stitch_x in range(92, 196, 16):
        cv.line(stitch_x, 928, stitch_x + 7, 944, 4, CORAL)
    cv.sparkle(142, 962, 15, GOLD)                       # sack emblem

    # Rolling pin resting at the right, dusted white from the work.
    cv.ellipse(862, 972, 118, 20, (110, 64, 40), alpha=0.45)
    cv.line(772, 946, 952, 922, 44, WOOD_LIGHT)
    cv.line(772, 938, 952, 914, 15, mix(WOOD_LIGHT, FLOUR, 0.35))
    cv.line(724, 952, 778, 945, 20, WOOD_DARK)           # handles
    cv.line(946, 923, 1000, 916, 20, WOOD_DARK)
    cv.circle(722, 952, 13, WOOD)
    cv.circle(1002, 916, 13, WOOD)
    rng = random.Random(4242)
    cv.speckles(rng, (790, 912, 940, 946), 42, FLOUR, 2, 4)

    # A few wheat stalks leaning by the sack, baker's still life.
    for lean in (-26, 0, 26):
        top_x, top_y = 252 + lean, 806 + abs(lean) // 2
        cv.line(252, 984, top_x, top_y + 58, 7, (196, 152, 76))
        for grain in range(5):
            gy = top_y + grain * 17
            cv.ellipse(top_x - 13, gy, 15, 8, GOLD, rot=-0.6)
            cv.ellipse(top_x + 13, gy, 15, 8, (232, 170, 84), rot=0.6)
        cv.ellipse(top_x, top_y - 8, 10, 20, (248, 196, 104))

    # Soft warm vignette: translucent bands deepening toward the edges.
    for inset in range(0, 72, 8):
        alpha = 0.05 + 0.028 * (72 - inset) / 8
        edge = (120, 66, 36)
        for y in range(inset, inset + 8):
            for x in range(inset, SIZE - inset):
                cv.blend_px(x, y, edge, alpha * 0.35)
        for y in range(SIZE - inset - 8, SIZE - inset):
            for x in range(inset, SIZE - inset):
                cv.blend_px(x, y, edge, alpha)
        for y in range(inset, SIZE - inset):
            for x in range(inset, inset + 8):
                cv.blend_px(x, y, edge, alpha)
            for x in range(SIZE - inset - 8, SIZE - inset):
                cv.blend_px(x, y, edge, alpha)

    # One last drifting sparkle pair to crown the triumph.
    cv.sparkle(512, 64, 24, AMBER)
    cv.circle(512, 64, 5, (255, 244, 200))


if __name__ == "__main__":
    main()
