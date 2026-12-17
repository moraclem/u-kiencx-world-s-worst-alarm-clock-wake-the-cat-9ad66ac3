#!/usr/bin/env python3
"""World's worst alarm clock: a giant orange cat uses it as a pillow.

Pure standard library. Draws one 1024x1024 PNG with a tiny software
rasteriser (ellipses, polygons, thick strokes, layered shading and
hand-placed texture) and writes it to /output/entry.png, falling back
to ./output/entry.png when /output is not writable. No text anywhere
in the picture: the clock face carries tick marks only.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024
rng = random.Random(20261217)

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def put(x, y, rgb, alpha=1.0):
    x = int(round(x))
    y = int(round(y))
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = rgb
        else:
            a = alpha
            buf[i] = int(buf[i] * (1 - a) + rgb[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + rgb[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + rgb[2] * a)


def mix(c1, c2, t):
    return tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))


def shade(rgb, f):
    return tuple(max(0, min(255, int(v * f))) for v in rgb)


# ---------------------------------------------------------------- shapes
def ellipse(cx, cy, rx, ry, rgb, alpha=1.0, angle=0.0, clip=None):
    ca, sa = math.cos(angle), math.sin(angle)
    ext = max(rx, ry) + 2
    irx, iry = 1.0 / rx, 1.0 / ry
    for y in range(int(cy - ext), int(cy + ext) + 1):
        if not 0 <= y < H:
            continue
        dy = y - cy
        for x in range(int(cx - ext), int(cx + ext) + 1):
            if not 0 <= x < W:
                continue
            dx = x - cx
            lx = (dx * ca + dy * sa) * irx
            ly = (-dx * sa + dy * ca) * iry
            if lx * lx + ly * ly <= 1.0:
                if clip is None or clip(x, y):
                    put(x, y, rgb, alpha)


def ellipse_grad(cx, cy, rx, ry, top, bottom, alpha=1.0, angle=0.0, clip=None):
    ca, sa = math.cos(angle), math.sin(angle)
    ext = max(rx, ry) + 2
    irx, iry = 1.0 / rx, 1.0 / ry
    dr = bottom[0] - top[0]
    dg = bottom[1] - top[1]
    db = bottom[2] - top[2]
    for y in range(int(cy - ext), int(cy + ext) + 1):
        if not 0 <= y < H:
            continue
        dy = y - cy
        for x in range(int(cx - ext), int(cx + ext) + 1):
            if not 0 <= x < W:
                continue
            dx = x - cx
            lx = (dx * ca + dy * sa) * irx
            ly = (-dx * sa + dy * ca) * iry
            if lx * lx + ly * ly <= 1.0:
                if clip is None or clip(x, y):
                    t = (ly + 1) * 0.5
                    put(x, y, (int(top[0] + dr * t), int(top[1] + dg * t),
                               int(top[2] + db * t)), alpha)


def ellipse_outline(cx, cy, rx, ry, width, rgb, alpha=1.0, angle=0.0,
                    a0=0.0, a1=math.tau, clip=None):
    steps = max(60, int(max(rx, ry) * abs(a1 - a0) * 1.6))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        lx, ly = rx * math.cos(a), ry * math.sin(a)
        ca, sa = math.cos(angle), math.sin(angle)
        x = cx + lx * ca - ly * sa
        y = cy + lx * sa + ly * ca
        dot(x, y, width / 2, rgb, alpha, clip)


def dot(x, y, r, rgb, alpha=1.0, clip=None):
    r = max(r, 0.6)
    r2 = r * r
    for yy in range(int(y - r - 1), int(y + r + 2)):
        if not 0 <= yy < H:
            continue
        dyy = yy - y
        for xx in range(int(x - r - 1), int(x + r + 2)):
            if not 0 <= xx < W:
                continue
            dxx = xx - x
            if dxx * dxx + dyy * dyy <= r2:
                if clip is None or clip(xx, yy):
                    put(xx, yy, rgb, alpha)


def line(x1, y1, x2, y2, width, rgb, alpha=1.0, clip=None):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 1.8))
    for i in range(steps + 1):
        t = i / steps
        dot(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb, alpha, clip)


def bezier(p0, p1, p2, p3, width, rgb, alpha=1.0, clip=None, taper=1.0):
    steps = 140
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        w = width * (1 - (1 - taper) * t)
        dot(x, y, w / 2, rgb, alpha, clip)


def polygon(points, rgb, alpha=1.0, clip=None):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                if clip is None or clip(x, y):
                    put(x, y, rgb, alpha)


def polygon_outline(points, width, rgb, alpha=1.0, clip=None):
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        line(x1, y1, x2, y2, width, rgb, alpha, clip)


def inside_ellipse(cx, cy, rx, ry, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)

    def test(x, y):
        dx, dy = x - cx, y - cy
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        return (lx / rx) ** 2 + (ly / ry) ** 2 <= 1.0

    return test


# ---------------------------------------------------------------- palette
INK = (58, 32, 22)
TEAL_TOP = (16, 52, 64)
TEAL_BOT = (38, 105, 112)
FLOOR_TOP = (146, 92, 58)
FLOOR_BOT = (104, 60, 36)
RUG_RED = (128, 42, 52)
RUG_CREAM = (232, 204, 164)
CAT = (240, 138, 46)
CAT_LIGHT = (252, 178, 92)
CAT_PALE = (255, 220, 170)
CAT_DARK = (196, 94, 26)
CAT_STRIPE = (176, 76, 20)
PINK = (244, 150, 160)
PINK_DEEP = (224, 104, 122)
CLOCK_RED = (206, 44, 44)
CLOCK_RED_D = (150, 26, 32)
FACE = (255, 244, 214)
GOLD = (246, 190, 74)
GOLD_D = (196, 132, 34)
SWEAT = (120, 205, 240)


# ---------------------------------------------------------------- room
def draw_room():
    # vertical gradient with gentle side light, filled in 8px bands
    for y in range(H):
        if y < 768:
            c = mix(TEAL_TOP, TEAL_BOT, y / 768)
        else:
            c = mix(FLOOR_TOP, FLOOR_BOT, (y - 768) / 256)
        row = y * W * 3
        for x0 in range(0, W, 8):
            f = 1.06 - 0.16 * ((x0 + 4) / W)
            px = bytes((min(255, int(c[0] * f)), min(255, int(c[1] * f)),
                        min(255, int(c[2] * f))))
            buf[row + x0 * 3:row + (x0 + 8) * 3] = px * 8
    # wallpaper diamonds, faint
    for gy in range(46, 740, 92):
        for gx in range(46, 1024, 92):
            ox = 46 if (gy // 92) % 2 else 0
            cx = gx + ox
            if cx > 1000:
                continue
            polygon([(cx, gy - 13), (cx + 13, gy), (cx, gy + 13), (cx - 13, gy)],
                    (255, 255, 255), alpha=0.055)
            dot(cx, gy, 3, (255, 255, 255), alpha=0.10)
    # soft pool of morning light, upper left
    ellipse(170, 130, 380, 280, (255, 226, 160), alpha=0.05)
    ellipse(170, 130, 240, 170, (255, 232, 180), alpha=0.05)
    # baseboard
    for y in range(742, 772):
        for x in range(W):
            put(x, y, (24, 66, 72) if y < 766 else (14, 40, 46))
    line(0, 742, W, 742, 4, (120, 180, 178), alpha=0.5)
    # floor planks with grain
    for i, y in enumerate(range(800, 1024, 44)):
        line(0, y, W, y + 6, 4, (70, 40, 24), alpha=0.65)
    for x in range(-200, 1200, 190):
        line(x, 768, x - 90, 1024, 4, (70, 40, 24), alpha=0.45)
    for _ in range(1400):
        x = rng.uniform(0, W)
        y = rng.uniform(776, 1018)
        ln = rng.uniform(14, 60)
        line(x, y, x + ln, y + rng.uniform(-2, 2), 2,
             shade(FLOOR_TOP, rng.uniform(0.72, 1.18)), alpha=0.35)


def draw_rug():
    ellipse(520, 884, 492, 138, shade(RUG_RED, 0.62))
    ellipse_grad(520, 872, 486, 132, shade(RUG_RED, 1.14), shade(RUG_RED, 0.8))
    ellipse(520, 872, 428, 108, RUG_CREAM)
    ellipse_grad(520, 872, 392, 94, shade(RUG_RED, 1.1), shade(RUG_RED, 0.85))
    ellipse(520, 872, 300, 68, (168, 74, 62))
    # woven diamonds on the cream ring
    ring = inside_ellipse(520, 872, 428, 108)
    inner = inside_ellipse(520, 872, 392, 94)
    for a_deg in range(0, 360, 12):
        a = math.radians(a_deg)
        cx = 520 + 410 * math.cos(a)
        cy = 872 + 101 * math.sin(a)
        polygon([(cx, cy - 9), (cx + 12, cy), (cx, cy + 9), (cx - 12, cy)],
                 RUG_RED, alpha=0.8, clip=lambda x, y: ring(x, y) and not inner(x, y))
    # stipple weave over the whole rug
    rug_clip = inside_ellipse(520, 872, 486, 132)
    for _ in range(8600):
        x = rng.uniform(40, 1000)
        y = rng.uniform(742, 1002)
        if rug_clip(x, y):
            dot(x, y, rng.uniform(1.2, 2.4),
                (255, 235, 200) if rng.random() < 0.5 else (70, 22, 30),
                alpha=0.16)
    # short irregular fringe tufts along the front edge
    for x in range(70, 970, 34):
        line(x, 992, x + rng.uniform(-7, 7), 1008 + rng.uniform(0, 8), 5,
             RUG_CREAM, alpha=0.7)


# ---------------------------------------------------------------- cat body
BODY = (668, 600, 368, 286)
HEAD = (548, 408, 292, 244)


def fur_texture(clip, count, tones, length=(8, 18), alpha=0.17):
    for _ in range(count):
        x = rng.uniform(60, 1010)
        y = rng.uniform(120, 920)
        if not clip(x, y):
            continue
        ang = rng.uniform(0.5, 1.1) + (0.5 if x > 560 else -0.2)
        ln = rng.uniform(*length)
        line(x, y, x + ln * math.cos(ang), y + ln * math.sin(ang),
             rng.uniform(2.2, 3.6), rng.choice(tones), alpha=alpha, clip=clip)


def draw_cat_body():
    cx, cy, rx, ry = BODY
    # ground shadow
    ellipse(600, 892, 430, 96, (30, 16, 14), alpha=0.34)
    ellipse(600, 884, 380, 78, (30, 16, 14), alpha=0.30)
    # loaf
    ellipse_grad(cx, cy, rx, ry, CAT_LIGHT, CAT_DARK)
    clip = inside_ellipse(cx, cy, rx - 6, ry - 6)
    # warm light on the upper-left flank, shade low right
    ellipse(cx - 150, cy - 130, 250, 160, (255, 214, 150), alpha=0.35, clip=clip)
    ellipse(cx + 190, cy + 150, 260, 170, (140, 62, 14), alpha=0.30, clip=clip)
    # tabby stripes sweeping over the back
    for i, off in enumerate(range(-250, 300, 78)):
        bezier((cx + off, cy - ry + 26 + abs(off) * 0.28),
               (cx + off - 34, cy - 110),
               (cx + off + 40, cy + 60),
               (cx + off - 8, cy + 190),
               30 - (i % 3) * 5, CAT_STRIPE, alpha=0.55, clip=clip, taper=0.55)
    fur_texture(clip, 2500, [CAT_LIGHT, CAT_DARK, CAT_PALE, CAT_STRIPE])
    ellipse_outline(cx, cy, rx, ry, 11, INK, alpha=0.9)
    # haunch curve and a tucked hind paw with toe lines
    ellipse_outline(838, 700, 150, 128, 8, CAT_STRIPE, alpha=0.6,
                    a0=math.radians(-70), a1=math.radians(150))
    ellipse_grad(806, 838, 118, 52, CAT_LIGHT, CAT, angle=math.radians(-8))
    ellipse_outline(806, 838, 118, 52, 9, INK, alpha=0.9, angle=math.radians(-8))
    for dx in (-52, -6, 40):
        ellipse_outline(806 + dx, 824, 17, 21, 6, INK, alpha=0.55,
                        a0=math.radians(195), a1=math.radians(345))


def draw_tail():
    # tail curls along the front of the rug, tip tucked by the clock
    path = [(936, 742), (980, 842), (880, 928), (700, 946), (560, 918), (470, 884)]
    for i in range(len(path) - 1):
        p0 = path[i]
        p3 = path[i + 1]
        p1 = (p0[0] + (p3[0] - p0[0]) * 0.4, p0[1] + (p3[1] - p0[1]) * 0.1)
        p2 = (p0[0] + (p3[0] - p0[0]) * 0.7, p0[1] + (p3[1] - p0[1]) * 0.9)
        bezier(p0, p1, p2, p3, 74, INK, alpha=0.9)
    for i in range(len(path) - 1):
        p0 = path[i]
        p3 = path[i + 1]
        p1 = (p0[0] + (p3[0] - p0[0]) * 0.4, p0[1] + (p3[1] - p0[1]) * 0.1)
        p2 = (p0[0] + (p3[0] - p0[0]) * 0.7, p0[1] + (p3[1] - p0[1]) * 0.9)
        bezier(p0, p1, p2, p3, 60, CAT)
        bezier((p0[0], p0[1] - 12), (p1[0], p1[1] - 12),
               (p2[0], p2[1] - 12), (p3[0], p3[1] - 12), 20, CAT_LIGHT, alpha=0.8)
    # tail rings
    for (x, y, a) in [(962, 806, 0.4), (912, 884, 1.0), (792, 928, 1.45),
                      (648, 932, 1.5), (528, 902, 1.25)]:
        line(x - 30 * math.cos(a), y - 30 * math.sin(a),
             x + 30 * math.cos(a), y + 30 * math.sin(a), 20, CAT_STRIPE, alpha=0.75)
    ellipse(462, 880, 44, 34, CAT_LIGHT)
    line(448, 852, 440, 906, 15, CAT_STRIPE, alpha=0.7)
    ellipse_outline(462, 880, 44, 34, 8, INK, alpha=0.85)


# ---------------------------------------------------------------- clock
CLOCK_C = (262, 706)
CLOCK_TILT = math.radians(-13)
CLOCK_SQUASH = 0.90


def cp(lx, ly):
    """Clock-local point -> canvas point (tilted, squashed by the cheek)."""
    ly = ly * CLOCK_SQUASH
    ca, sa = math.cos(CLOCK_TILT), math.sin(CLOCK_TILT)
    return (CLOCK_C[0] + lx * ca - ly * sa,
            CLOCK_C[1] + lx * sa + ly * ca)


def clock_ellipse(lx, ly, rx, ry, rgb, alpha=1.0):
    x, y = cp(lx, ly)
    ellipse(x, y, rx, ry * CLOCK_SQUASH, rgb, alpha=alpha, angle=CLOCK_TILT)


def clock_line(p1, p2, width, rgb, alpha=1.0):
    a, b = cp(*p1), cp(*p2)
    line(a[0], a[1], b[0], b[1], width, rgb, alpha=alpha)


def draw_clock_legs_and_bells():
    # kicking legs first, feet flailing outward
    clock_line((-78, 128), (-150, 196), 17, INK)
    clock_line((-150, 196), (-196, 168), 15, INK)
    fx, fy = cp(-206, 162)
    ellipse(fx, fy, 40, 22, CLOCK_RED, angle=math.radians(-32))
    ellipse_outline(fx, fy, 40, 22, 8, INK, alpha=0.9, angle=math.radians(-32))
    clock_line((78, 128), (142, 204), 17, INK)
    clock_line((142, 204), (196, 196), 15, INK)
    fx, fy = cp(208, 194)
    ellipse(fx, fy, 40, 22, CLOCK_RED, angle=math.radians(14))
    ellipse_outline(fx, fy, 40, 22, 8, INK, alpha=0.9, angle=math.radians(14))
    # kick motion arcs by the feet
    for (lx, ly, a0) in [(-238, 150, 2.4), (240, 210, -0.4)]:
        x, y = cp(lx, ly)
        ellipse_outline(x, y, 44, 34, 7, (255, 240, 210), alpha=0.75,
                        a0=a0, a1=a0 + 1.5)
    # bell struts
    clock_line((-84, -112), (-106, -172), 15, INK)
    clock_line((84, -112), (106, -176), 15, INK)
    # bells: left one will be smothered by the paw, right one rings free
    # (the free bell is redrawn in front of the cheek later)
    for (lx, ly, tilt) in [(-118, -198, -0.6), (118, -202, 0.55)]:
        x, y = cp(lx, ly)
        ellipse_grad(x, y, 66, 46, (255, 226, 140), GOLD_D,
                     angle=CLOCK_TILT + tilt)
        ellipse_outline(x, y, 66, 46, 9, INK, alpha=0.9, angle=CLOCK_TILT + tilt)
        hx, hy = cp(lx - 24, ly - 16)
        ellipse(hx, hy, 26, 13, (255, 252, 230), alpha=0.85,
                angle=CLOCK_TILT + tilt)
        # brushed-metal bands
        for off in (-30, -6, 18):
            bx, by = cp(lx + off, ly + 4)
            line(bx - 8, by - 30, bx + 10, by + 30, 5, GOLD_D, alpha=0.45)
    # hammer between the bells, leaning away from the paw
    clock_line((0, -140), (30, -198), 13, INK)
    hx, hy = cp(36, -204)
    dot(hx, hy, 17, CLOCK_RED)
    dot(hx, hy, 17, INK, alpha=0.0)
    ellipse_outline(hx, hy, 17, 17, 6, INK, alpha=0.9)
    # snooze button, pressed flat (the second paw lands on it later)
    bx, by = cp(-6, -158)
    ellipse(bx, by, 44, 17, CLOCK_RED_D, angle=CLOCK_TILT)
    ellipse(bx, by - 5, 44, 15, CLOCK_RED, angle=CLOCK_TILT)
    ellipse_outline(bx, by - 5, 44, 15, 7, INK, alpha=0.9, angle=CLOCK_TILT)


def draw_clock_body():
    cx, cy = CLOCK_C
    # vibration ghost rims
    for off, a in [(-16, 0.20), (15, 0.16)]:
        ellipse(cx + off, cy + 4, 172, 156, (255, 120, 110), alpha=a,
                angle=CLOCK_TILT)
    ellipse_grad(cx, cy, 174, 158, (240, 84, 72), CLOCK_RED_D, angle=CLOCK_TILT)
    rim_clip = inside_ellipse(cx, cy, 168, 152, CLOCK_TILT)
    # rim shading: light upper-left, deep shade where the cheek presses
    ellipse(cx - 80, cy - 84, 110, 74, (255, 170, 150), alpha=0.5, clip=rim_clip)
    ellipse(cx + 96, cy - 96, 110, 70, (96, 14, 22), alpha=0.45, clip=rim_clip)
    for _ in range(700):
        x = rng.uniform(cx - 175, cx + 175)
        y = rng.uniform(cy - 160, cy + 160)
        if rim_clip(x, y):
            dot(x, y, rng.uniform(1.2, 2.4), (255, 200, 180)
                if rng.random() < 0.5 else (90, 12, 20), alpha=0.14)
    ellipse_outline(cx, cy, 174, 158, 12, INK, alpha=0.95, angle=CLOCK_TILT)
    # face
    ellipse_grad(cx, cy, 142, 128, (255, 250, 232), (246, 222, 178),
                 angle=CLOCK_TILT)
    face_clip = inside_ellipse(cx, cy, 138, 124, CLOCK_TILT)
    ellipse(cx - 56, cy - 58, 84, 56, (255, 255, 250), alpha=0.55, clip=face_clip)
    ellipse(cx + 70, cy + 74, 90, 60, (214, 176, 128), alpha=0.35, clip=face_clip)
    ellipse_outline(cx, cy, 142, 128, 9, INK, alpha=0.9, angle=CLOCK_TILT)
    # tick marks only -- no numerals, ever
    for k in range(12):
        a = k * math.tau / 12
        r1 = 104 if k % 3 == 0 else 112
        wdt = 11 if k % 3 == 0 else 7
        p1 = (r1 * math.sin(a), -r1 * math.cos(a))
        p2 = (124 * math.sin(a), -124 * math.cos(a))
        clock_line(p1, p2, wdt, INK)
    # hands: long hand up, short hand straining toward the cat
    clock_line((0, 0), (10, -92), 13, INK)
    clock_line((0, 0), (66, -40), 16, INK)
    hx, hy = cp(0, 0)
    dot(hx, hy, 15, CLOCK_RED)
    ellipse_outline(hx, hy, 15, 15, 6, INK, alpha=0.9)


def draw_clock_face_panic():
    # wide panicked eyes looking up at the cat
    for lx in (-52, 54):
        ex, ey = cp(lx, -52)
        ellipse(ex, ey, 30, 36, (255, 255, 255), angle=CLOCK_TILT)
        ellipse_outline(ex, ey, 30, 36, 7, INK, alpha=0.95, angle=CLOCK_TILT)
        px, py = cp(lx + 9, -66)
        dot(px, py, 13, INK)
        dot(px + 5, py - 5, 4.5, (255, 255, 255))
    # raised, angled brows
    clock_line((-86, -98), (-30, -112), 11, INK)
    clock_line((88, -104), (34, -116), 11, INK)
    # screaming open mouth
    mx, my = cp(2, 68)
    ellipse(mx, my, 38, 44, (112, 26, 34), angle=CLOCK_TILT)
    ellipse_outline(mx, my, 38, 44, 8, INK, alpha=0.95, angle=CLOCK_TILT)
    tx, ty = cp(2, 92)
    ellipse(tx, ty, 24, 16, PINK_DEEP, angle=CLOCK_TILT)
    # two small top teeth
    for dx in (-13, 13):
        tx2, ty2 = cp(2 + dx, 34)
        polygon([(tx2 - 9, ty2), (tx2 + 9, ty2), (tx2 + 6, ty2 + 15),
                 (tx2 - 6, ty2 + 15)], (255, 255, 255))
    # strained cheek lines
    clock_line((-96, 34), (-74, 58), 7, INK, alpha=0.55)
    clock_line((100, 28), (80, 54), 7, INK, alpha=0.55)


def draw_clock_arms_and_sweat():
    # one arm flails out to the left (the reaching arm is drawn with the
    # free bell, in front of the cheek, so it stays visible)
    ax, ay = cp(-160, 44)
    bezier((ax, ay), (ax - 52, ay - 34), (ax - 78, ay + 22), (ax - 104, ay - 16),
           15, INK)
    for da in (-0.8, -0.2, 0.4):
        line(ax - 104, ay - 16, ax - 104 + 30 * math.sin(da + 2.6),
             ay - 16 - 30 * math.cos(da), 9, INK)
    dot(ax - 104, ay - 16, 11, INK)
    # sweat drops flying off the clock
    drops = [(-196, -96, -0.7), (-216, 6, -1.0), (-168, -210, -0.4),
             (-70, -300, -0.2), (30, -318, 0.15)]
    for (lx, ly, lean) in drops:
        x, y = cp(lx, ly)
        polygon([(x, y - 26), (x + 15, y + 12), (x - 15, y + 12)], SWEAT)
        ellipse(x, y + 8, 15, 14, SWEAT)
        ellipse(x - 5, y + 2, 5, 7, (235, 250, 255), alpha=0.9)
        line(x - lean * 30, y - 40, x - lean * 52, y - 62, 6, SWEAT, alpha=0.7)


# ---------------------------------------------------------------- cat head
def draw_cat_head():
    cx, cy, rx, ry = HEAD
    # upright left ear
    ear_l = [(330, 330), (306, 148), (452, 218), (470, 322)]
    polygon(ear_l, CAT)
    polygon([(348, 300), (340, 196), (428, 244)], PINK)
    polygon_outline(ear_l, 11, INK, alpha=0.9)
    # right ear folded flat over the side of the head -- soundproofing
    ear_r = [(700, 196), (856, 268), (842, 452), (742, 430), (706, 320)]
    polygon(ear_r, CAT_DARK)
    polygon([(730, 252), (816, 300), (806, 414), (748, 396)], PINK)
    polygon_outline(ear_r, 11, INK, alpha=0.9)
    for i in range(5):
        line(724 + i * 24, 268 + i * 8, 716 + i * 24, 392, 5, CAT_STRIPE,
             alpha=0.5)
    # head
    ellipse_grad(cx, cy, rx, ry, CAT_LIGHT, CAT_DARK)
    clip = inside_ellipse(cx, cy, rx - 6, ry - 6)
    ellipse(cx - 110, cy - 110, 200, 140, (255, 216, 154), alpha=0.4, clip=clip)
    ellipse(cx + 150, cy + 120, 200, 150, (140, 62, 14), alpha=0.28, clip=clip)
    # forehead tabby M stripes
    for dx, ln in [(-96, 74), (-34, 96), (34, 96), (96, 74)]:
        bezier((cx + dx, cy - ry + 30), (cx + dx - 8, cy - ry + 30 + ln * 0.5),
               (cx + dx + 8, cy - ry + 30 + ln * 0.8), (cx + dx, cy - ry + 34 + ln),
               24, CAT_STRIPE, alpha=0.6, clip=clip, taper=0.5)
    # cheek stripes
    for side in (-1, 1):
        for i, dy in enumerate((-6, 44, 92)):
            bezier((cx + side * (rx - 18), cy + dy),
                   (cx + side * (rx - 90), cy + dy + 14),
                   (cx + side * (rx - 130), cy + dy + 6),
                   (cx + side * (rx - 168), cy + dy + 22),
                   20 - i * 3, CAT_STRIPE, alpha=0.55, clip=clip, taper=0.45)
    fur_texture(clip, 2200, [CAT_LIGHT, CAT_DARK, CAT_PALE, CAT_STRIPE],
                length=(7, 15))
    ellipse_outline(cx, cy, rx, ry, 12, INK, alpha=0.92)
    # cheek fluff tufts
    for side in (-1, 1):
        for i, dy in enumerate((70, 126, 178)):
            bx = cx + side * (rx - 26)
            polygon([(bx, cy + dy - 26), (bx + side * 58, cy + dy + 6),
                     (bx, cy + dy + 34)], CAT)
            line(bx, cy + dy - 26, bx + side * 58, cy + dy + 6, 8, INK, alpha=0.8)
            line(bx + side * 58, cy + dy + 6, bx, cy + dy + 34, 8, INK, alpha=0.8)
    # pale muzzle, blissfully squashed where it meets the clock
    ellipse(492, 548, 150, 96, CAT_PALE, alpha=0.95)
    ellipse(492, 548, 150, 96, CAT_PALE, alpha=0.0)
    # closed eyes: serene downward arcs, lashes
    for ex in (408, 646):
        ellipse_outline(ex, 428, 62, 40, 13, INK,
                        a0=math.radians(18), a1=math.radians(162))
        for da in (0.35, 0.0, -0.35):
            lx = ex + (58 if ex < cx else -58) * math.cos(da)
            line(lx, 452, lx + (16 if ex < cx else -16), 468, 8, INK)
    # nose and blissful smile with a tiny tongue tip
    polygon([(498, 512), (552, 512), (525, 544)], PINK_DEEP)
    polygon_outline([(498, 512), (552, 512), (525, 544)], 7, INK, alpha=0.85)
    ellipse(516, 520, 10, 6, (255, 210, 218), alpha=0.9)
    bezier((525, 544), (512, 578), (468, 588), (436, 566), 10, INK)
    bezier((525, 544), (540, 578), (584, 588), (614, 564), 10, INK)
    ellipse(525, 584, 22, 15, PINK)
    ellipse_outline(525, 584, 22, 15, 6, INK, alpha=0.8)
    # rosy bliss cheeks
    ellipse(372, 528, 52, 30, PINK, alpha=0.45)
    ellipse(682, 528, 52, 30, PINK, alpha=0.45)
    # (whiskers are drawn after the paws so both sides stay visible)


def draw_paws():
    # gold crescent of the left bell peeking out from under the paw
    ellipse_grad(112, 548, 60, 42, (255, 226, 140), GOLD_D,
                 angle=math.radians(-38))
    ellipse_outline(112, 548, 60, 42, 9, INK, alpha=0.9,
                    angle=math.radians(-38))
    ellipse(88, 528, 24, 12, (255, 252, 230), alpha=0.85,
            angle=math.radians(-38))
    # long foreleg draped over the left bell, smothering it
    bezier((408, 592), (310, 548), (212, 552), (142, 596), 96, INK, alpha=0.9)
    bezier((408, 592), (310, 548), (212, 552), (142, 596), 82, CAT)
    bezier((396, 566), (306, 528), (220, 532), (158, 572), 30, CAT_LIGHT,
            alpha=0.85)
    for t in (0.3, 0.55, 0.8):
        x = 408 + (142 - 408) * t
        y = 592 + (596 - 592) * t - 30 * math.sin(t * math.pi)
        line(x - 14, y - 30, x + 18, y + 28, 16, CAT_STRIPE, alpha=0.5)
    # big soft paw pad squashing the bell flat
    ellipse_grad(128, 606, 78, 56, CAT_LIGHT, CAT, angle=math.radians(-14))
    ellipse_outline(128, 606, 78, 56, 10, INK, alpha=0.92,
                    angle=math.radians(-14))
    for (dx, dy) in [(-42, -30), (-4, -40), (34, -32)]:
        ellipse(128 + dx, 606 + dy, 17, 13, PINK)
        ellipse_outline(128 + dx, 606 + dy, 17, 13, 5, INK, alpha=0.7)
    ellipse(128, 620, 30, 21, PINK)
    ellipse_outline(128, 620, 30, 21, 6, INK, alpha=0.7)
    # red snooze button peeking out, pressed flat under the second paw
    ellipse(202, 560, 42, 15, CLOCK_RED, angle=math.radians(-13))
    ellipse_outline(202, 560, 42, 15, 7, INK, alpha=0.9,
                    angle=math.radians(-13))
    # second foreleg reaching in to hold the snooze button down
    bezier((512, 648), (436, 592), (344, 562), (272, 570), 78, INK, alpha=0.9)
    bezier((512, 648), (436, 592), (344, 562), (272, 570), 66, CAT)
    bezier((500, 626), (432, 574), (348, 546), (282, 554), 24, CAT_LIGHT,
            alpha=0.85)
    ellipse_grad(244, 578, 60, 44, CAT_LIGHT, CAT, angle=math.radians(-10))
    ellipse_outline(244, 578, 60, 44, 10, INK, alpha=0.92,
                    angle=math.radians(-10))
    for (dx, dy) in [(-30, -23), (2, -30), (32, -23)]:
        ellipse(244 + dx, 578 + dy, 14, 11, PINK)
        ellipse_outline(244 + dx, 578 + dy, 14, 11, 5, INK, alpha=0.7)
    ellipse(244, 590, 24, 17, PINK)
    ellipse_outline(244, 590, 24, 17, 6, INK, alpha=0.7)
    # little pressure lines where paws and cheek squash their targets
    for (x, y) in [(62, 520), (196, 522), (300, 528), (420, 578)]:
        line(x, y, x + rng.uniform(-8, 8), y - 26, 6, (255, 240, 210),
             alpha=0.8)


def draw_free_bell_and_arm():
    # the right bell rings free beside the cat's cheek, in front of it,
    # so the alarm reads at thumbnail size; the clock's thin arm
    # stretches up toward it and falls short
    bezier((416, 700), (456, 624), (428, 572), (394, 552), 17, INK)
    for da in (-0.7, -0.15, 0.45):
        line(394, 552, 394 + 30 * math.sin(da - 0.5), 552 - 30 * math.cos(da),
             9, INK)
    dot(394, 552, 11, INK)
    # strut from the rim up to the bell
    line(348, 576, 334, 538, 14, INK)
    # bell body with brushed bands and a hard highlight
    ellipse_grad(328, 512, 62, 44, (255, 228, 144), GOLD_D,
                 angle=math.radians(28))
    ellipse_outline(328, 512, 62, 44, 9, INK, alpha=0.92,
                    angle=math.radians(28))
    for off in (-30, -6, 18):
        line(328 + off - 10, 478, 328 + off + 12, 544, 5, GOLD_D, alpha=0.45)
    ellipse(304, 490, 25, 12, (255, 252, 230), alpha=0.9,
            angle=math.radians(28))
    # hammer ball caught mid-swing against the bell
    line(298, 558, 284, 512, 12, INK)
    dot(282, 504, 15, CLOCK_RED)
    ellipse_outline(282, 504, 15, 15, 6, INK, alpha=0.9)
    # ringing arcs hugging the top of the free bell
    for r in (50, 76, 102):
        ellipse_outline(332, 500, r, r * 0.8, 7, (255, 226, 140), alpha=0.8,
                        a0=math.radians(-128), a1=math.radians(-52))


def draw_whiskers():
    # whiskers drooping with sleep, drawn last so both sides show
    for side in (-1, 1):
        reach = 0.6 if side < 0 else 1.0  # left whiskers tuck behind the bell
        for i, dy in enumerate((-14, 12, 38)):
            x0 = 525 + side * 84
            bezier((x0, 536 + dy),
                   (x0 + side * 118 * reach, 534 + dy + i * 8),
                   (x0 + side * 204 * reach, 560 + dy + i * 15),
                   (x0 + side * 272 * reach, 598 + dy + i * 19),
                   6, (255, 248, 232), alpha=0.88, taper=0.4)


def draw_finish():
    # crescent moon and a few stars: still night, far too early to wake
    ellipse(118, 112, 46, 46, (255, 240, 196), alpha=0.92)
    ellipse(140, 102, 39, 39, (27, 72, 80), alpha=1.0)
    for (x, y, r) in [(226, 74, 13), (292, 138, 10), (84, 216, 10),
                      (908, 96, 12), (962, 176, 9)]:
        polygon([(x, y - r), (x + r * 0.28, y - r * 0.28), (x + r, y),
                 (x + r * 0.28, y + r * 0.28), (x, y + r),
                 (x - r * 0.28, y + r * 0.28), (x - r, y),
                 (x - r * 0.28, y - r * 0.28)], (255, 240, 196), alpha=0.85)
    # vignette, applied in 3px blocks
    for y in range(0, H, 3):
        for x in range(0, W, 3):
            d = math.hypot(x - 512, y - 512) / 724
            if d > 0.72:
                a = (d - 0.72) * 0.55
                for yy in range(y, min(y + 3, H)):
                    for xx in range(x, min(x + 3, W)):
                        put(xx, yy, (8, 20, 26), alpha=a)


# ---------------------------------------------------------------- png out
def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(1)  # Sub filter: keeps gradients/texture compact
        row = buf[y * stride:(y + 1) * stride]
        prev = 0
        out = bytearray(stride)
        for i in range(stride):
            left = row[i - 3] if i >= 3 else 0
            out[i] = (row[i] - left) & 0xFF
        raw.extend(out)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw_room()
    draw_rug()
    draw_cat_body()
    draw_tail()
    draw_clock_legs_and_bells()
    draw_clock_body()
    draw_clock_arms_and_sweat()
    draw_cat_head()
    draw_clock_face_panic()
    draw_paws()
    draw_free_bell_and_arm()
    draw_whiskers()
    draw_finish()
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png("/output/entry.png")
        print("wrote /output/entry.png", size, "bytes")
    except OSError:
        os.makedirs("output", exist_ok=True)
        size = write_png(os.path.join("output", "entry.png"))
        print("wrote output/entry.png", size, "bytes")


if __name__ == "__main__":
    main()
