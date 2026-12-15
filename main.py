#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Draws a single editorial cartoon (1024x1024 PNG): a golden retriever
sitting proudly in the middle of an exploded sofa cushion, white fluff
everywhere, wearing the calm expression of a dog who has seen nothing.

Everything is drawn programmatically with PIL at 2x supersampling and
downscaled, so the ink lines stay smooth. Output: /output/entry.png
(falls back to ./entry.png when /output is not writable).
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

W = 1024
S = 2  # supersampling factor
SS = W * S

INK = (51, 32, 15)
WALL = (247, 232, 201)
WALL_RAY = (255, 246, 224)
FLOOR = (216, 158, 102)
FLOOR_LINE = (190, 130, 78)
TEAL = (20, 102, 107)
TEAL_LIGHT = (27, 122, 128)
TEAL_DARK = (15, 90, 96)
TEAL_CAVITY = (8, 63, 68)
TEAL_UNDER = (127, 179, 181)
GOLD = (242, 176, 78)
GOLD_DEEP = (222, 148, 52)
EAR = (201, 123, 45)
EAR_INNER = (232, 164, 90)
CREAM = (253, 236, 200)
CHEST = (251, 227, 185)
RUFF = (250, 214, 150)
BROW = (160, 95, 35)
NOSE = (46, 27, 16)
FLUFF = (255, 255, 255)
FLUFF_SHADE = (214, 228, 240)
FLUFF_LINE = (186, 203, 220)
WOOD = (122, 78, 44)

img = Image.new("RGB", (SS, SS), WALL)
d = ImageDraw.Draw(img, "RGBA")


# ---------------------------------------------------------------- helpers
def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def ell(cx, cy, rx, ry, fill, outline=INK, width=6):
    d.ellipse(
        box(cx - rx, cy - ry, cx + rx, cy + ry),
        fill=fill,
        outline=outline,
        width=int(width * S) if outline else 1,
    )


def rrect(x0, y0, x1, y1, r, fill, outline=INK, width=6):
    d.rounded_rectangle(
        box(x0, y0, x1, y1),
        radius=r * S,
        fill=fill,
        outline=outline,
        width=int(width * S),
    )


def poly(pts, fill, outline=INK, width=6):
    p = [(x * S, y * S) for x, y in pts]
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=int(width * S), joint="curve")


def line(pts, fill=INK, width=5):
    d.line(
        [(x * S, y * S) for x, y in pts],
        fill=fill,
        width=int(width * S),
        joint="curve",
    )


def arc(cx, cy, rx, ry, start, end, fill=INK, width=5):
    d.arc(box(cx - rx, cy - ry, cx + rx, cy + ry), start, end,
          fill=fill, width=int(width * S))


def smooth(pts, samples=14, closed=True):
    """Catmull-Rom spline through control points."""
    if closed:
        ext = [pts[-1]] + list(pts) + [pts[0], pts[1]]
    else:
        ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(ext) - 3):
        p0, p1, p2, p3 = ext[i:i + 4]
        for j in range(samples):
            t = j / samples
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def rell_pts(cx, cy, rx, ry, ang, n=56):
    """Points of a rotated ellipse (ang in degrees)."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def zigzag(p, q, teeth=9, amp=9):
    """Zigzag points from p to q (a torn edge)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length, dx / length
    pts = []
    for i in range(teeth + 1):
        t = i / teeth
        off = amp if i % 2 else -amp
        if i in (0, teeth):
            off = 0
        pts.append((p[0] + dx * t + nx * off, p[1] + dy * t + ny * off))
    return pts


def dashed(p, q, fill, width=4, dash=13, gap=10):
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy) or 1
    ux, uy = dx / length, dy / length
    t = 0.0
    while t < length:
        t2 = min(t + dash, length)
        line([(p[0] + ux * t, p[1] + uy * t),
              (p[0] + ux * t2, p[1] + uy * t2)], fill=fill, width=width)
        t += dash + gap


def puff(cx, cy, w, h, seed=1, outline_w=4.5):
    """A cloud of cushion fluff: scalloped white blob with soft shading."""
    rnd = random.Random(seed)
    bumps = [(-0.40, 0.10, 0.30), (-0.20, -0.18, 0.40), (0.04, -0.26, 0.46),
             (0.30, -0.12, 0.38), (0.45, 0.10, 0.27), (-0.06, 0.16, 0.42),
             (0.24, 0.18, 0.33), (-0.32, 0.22, 0.29)]
    circles = []
    for dx, dy, r in bumps:
        jx = rnd.uniform(-0.03, 0.03) * w
        jy = rnd.uniform(-0.03, 0.03) * h
        circles.append((cx + dx * w + jx, cy + dy * h + jy, r * h * 0.95))
    # soft drop shade
    for x, y, r in circles:
        ell(x, y + h * 0.08, r, r, FLUFF_SHADE, outline=None)
    # outlined bumps, then refill interiors to erase inner outlines
    for x, y, r in circles:
        ell(x, y, r, r, FLUFF, outline=INK, width=outline_w)
    for x, y, r in circles:
        ell(x, y, max(r - outline_w - 1, 2), max(r - outline_w - 1, 2),
            FLUFF, outline=None)
    # a couple of interior curl lines
    arc(cx - w * 0.16, cy + h * 0.05, w * 0.13, h * 0.20, 20, 160,
        fill=FLUFF_LINE, width=3.5)
    arc(cx + w * 0.20, cy - h * 0.02, w * 0.11, h * 0.17, 200, 330,
        fill=FLUFF_LINE, width=3.5)


def feather(cx, cy, length, ang):
    """One drifting feather / fluff wisp."""
    poly(rell_pts(cx, cy, length, length * 0.34, ang), FLUFF, width=3.5)
    a = math.radians(ang)
    line([(cx - length * 0.8 * math.cos(a), cy - length * 0.8 * math.sin(a)),
          (cx + length * 0.8 * math.cos(a), cy + length * 0.8 * math.sin(a))],
         fill=FLUFF_LINE, width=3)


def scallops(centers, r, fill, outline_w=5):
    """Overlapping circles forming a furry scalloped edge."""
    for x, y in centers:
        ell(x, y, r, r, fill, outline=INK, width=outline_w)
    for x, y in centers:
        ell(x, y, r - outline_w - 1, r - outline_w - 1, fill, outline=None)


# ------------------------------------------------------------------- room
# gentle sunburst on the wall
rays = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
rd = ImageDraw.Draw(rays)
for i in range(24):
    if i % 2:
        continue
    a0 = math.radians(i * 15)
    a1 = math.radians(i * 15 + 15)
    cx, cy, r = 512 * S, 430 * S, 980 * S
    rd.polygon([(cx, cy),
                (cx + r * math.cos(a0), cy + r * math.sin(a0)),
                (cx + r * math.cos(a1), cy + r * math.sin(a1))],
               fill=WALL_RAY + (110,))
img.paste(Image.alpha_composite(img.convert("RGBA"), rays).convert("RGB"),
          (0, 0))
d = ImageDraw.Draw(img, "RGBA")

# floor + baseboard
d.rectangle(box(0, 848, W, W), fill=FLOOR)
line([(0, 848), (W, 848)], width=6)
for fx in (128, 384, 640, 896):
    line([(fx, 856), (fx - 26, W)], fill=FLOOR_LINE, width=4)
line([(0, 936), (W, 936)], fill=FLOOR_LINE, width=3.5)

# crooked picture frame (knocked askew by the blast)
frame = Image.new("RGBA", (250 * S, 196 * S), (0, 0, 0, 0))
fd = ImageDraw.Draw(frame)
fd.rounded_rectangle([4 * S, 4 * S, 246 * S, 192 * S], radius=10 * S,
                     fill=WOOD, outline=INK, width=6 * S)
fd.rectangle([26 * S, 26 * S, 224 * S, 170 * S], fill=(190, 224, 238),
             outline=INK, width=4 * S)
fd.ellipse([168 * S, 42 * S, 208 * S, 82 * S], fill=(250, 205, 90),
           outline=INK, width=4 * S)
fd.polygon([(26 * S, 170 * S), (96 * S, 104 * S), (160 * S, 170 * S)],
           fill=(110, 176, 110))
fd.polygon([(120 * S, 170 * S), (190 * S, 116 * S), (224 * S, 170 * S)],
           fill=(84, 152, 96))
fd.line([(26 * S, 170 * S), (96 * S, 104 * S), (160 * S, 170 * S)],
        fill=INK, width=4 * S, joint="curve")
frame = frame.rotate(9, resample=Image.BICUBIC, expand=True)
img.paste(frame, (30 * S, 78 * S), frame)
d = ImageDraw.Draw(img, "RGBA")

# wall clock, also knocked crooked; fluff on top
ell(874, 166, 58, 58, (255, 252, 244), width=7)
for k in range(12):
    a = math.radians(k * 30 + 12)
    line([(874 + 44 * math.cos(a), 166 + 44 * math.sin(a)),
          (874 + 52 * math.cos(a), 166 + 52 * math.sin(a))], width=4)
line([(874, 166), (874 + 30 * math.cos(math.radians(-78)),
                   166 + 30 * math.sin(math.radians(-78)))], width=6)
line([(874, 166), (874 + 42 * math.cos(math.radians(24)),
                   166 + 42 * math.sin(math.radians(24)))], width=5)
ell(874, 166, 6, 6, INK, outline=None)
puff(838, 104, 92, 52, seed=41, outline_w=4)

# ------------------------------------------------------------------- sofa
# shadow + legs
ell(512, 884, 452, 40, (0, 0, 0, 46), outline=None)
for lx in (168, 824):
    poly([(lx, 848), (lx + 34, 848), (lx + 28, 894), (lx + 6, 894)], WOOD,
         width=5)

# backrest
rrect(92, 352, 932, 672, 62, TEAL, width=7)
# back cushions (left and right intact; centre one has a rip)
rrect(150, 394, 382, 644, 42, TEAL_LIGHT, width=6)
rrect(642, 394, 874, 644, 42, TEAL_LIGHT, width=6)
rrect(396, 394, 628, 644, 42, TEAL_LIGHT, width=6)
for x0, x1 in ((150, 382), (642, 874)):
    dashed((x0 + 26, 420), (x1 - 26, 420), TEAL_DARK, width=4)
    dashed((x0 + 26, 618), (x1 - 26, 618), TEAL_DARK, width=4)
# little rips with fluff poking out of the side back cushions
line(zigzag((228, 486), (292, 462), teeth=6, amp=8), fill=CREAM, width=5)
puff(262, 452, 84, 48, seed=7, outline_w=4)
line(zigzag((742, 512), (806, 488), teeth=6, amp=8), fill=CREAM, width=5)
puff(776, 478, 80, 46, seed=8, outline_w=4)

# seat base front
rrect(118, 694, 906, 858, 34, TEAL_DARK, width=7)
line([(150, 806), (874, 806)], fill=TEAL, width=5)
# intact side seat cushions
rrect(192, 622, 404, 720, 30, TEAL_LIGHT, width=6)
rrect(620, 622, 832, 720, 30, TEAL_LIGHT, width=6)
dashed((218, 648), (378, 648), TEAL_DARK, width=4)
dashed((646, 648), (806, 648), TEAL_DARK, width=4)

# the exploded centre cushion: dark cavity + torn zigzag rim
ell(512, 676, 168, 62, TEAL_CAVITY, width=6)
line(zigzag((356, 660), (512, 622), teeth=8, amp=10), fill=CREAM, width=5)
line(zigzag((512, 622), (668, 660), teeth=8, amp=10), fill=CREAM, width=5)

# armrests (in front of backrest sides)
rrect(52, 516, 200, 842, 56, TEAL_DARK, width=7)
rrect(824, 516, 972, 842, 56, TEAL_DARK, width=7)
ell(126, 556, 58, 26, TEAL, outline=None)
ell(898, 556, 58, 26, TEAL, outline=None)
dashed((84, 600), (84, 800), TEAL, width=4)
dashed((940, 600), (940, 800), TEAL, width=4)
# fluff drifts resting on both arms
puff(126, 512, 150, 74, seed=11)
puff(898, 512, 150, 74, seed=12)

# back layer of the great fluff mound the dog sits in
puff(512, 648, 470, 210, seed=21, outline_w=5)
puff(356, 690, 220, 120, seed=22)
puff(668, 690, 220, 120, seed=23)

# torn fabric flaps curling outward over the wreckage (pale underside)
left_flap = smooth([(424, 608), (340, 618), (292, 688), (320, 764),
                    (398, 750), (436, 678)])
poly(left_flap, TEAL_UNDER, width=6)
line(zigzag((424, 616), (408, 740), teeth=8, amp=9), fill=TEAL_DARK, width=4)
dashed((348, 656), (366, 736), TEAL_DARK, width=3.5)
right_flap = smooth([(600, 608), (684, 618), (732, 688), (704, 764),
                     (626, 750), (588, 678)])
poly(right_flap, TEAL_UNDER, width=6)
line(zigzag((600, 616), (616, 740), teeth=8, amp=9), fill=TEAL_DARK, width=4)
dashed((676, 656), (658, 736), TEAL_DARK, width=3.5)

# -------------------------------------------------------------------- dog
# tail sweeping out to the right, fluff caught in it
tail_pts = []
for i in range(21):
    t = i / 20
    ang = math.radians(38 - 96 * t)
    cx = 618 + 192 * math.sin(t * math.pi * 0.60)
    cy = 600 + 72 * t - 48 * math.sin(t * math.pi)
    wdt = 41 * (1 - 0.40 * t)
    tail_pts.append((cx, cy, wdt, ang))
left_edge = [(x + w * math.cos(a), y + w * math.sin(a))
             for x, y, w, a in tail_pts]
right_edge = [(x - w * math.cos(a), y - w * math.sin(a))
              for x, y, w, a in reversed(tail_pts)]
poly(smooth(left_edge + right_edge, samples=6), GOLD, width=6)
ell(800, 668, 33, 24, CREAM, width=5)  # pale tail tip

# haunches spread wide in a proud sit
poly(rell_pts(404, 592, 66, 96, -18), GOLD_DEEP, width=6)
poly(rell_pts(620, 592, 66, 96, 18), GOLD_DEEP, width=6)

# torso, chest puffed out
torso = smooth([(512, 348), (598, 392), (630, 502), (638, 614),
                (562, 656), (462, 656), (386, 614), (394, 502), (426, 392)])
poly(torso, GOLD, width=7)
chest = smooth([(512, 404), (568, 450), (580, 550), (550, 638),
                (512, 654), (474, 638), (444, 550), (456, 450)])
poly(chest, CHEST, outline=None)
# chest fur zigzag where cream meets gold
line(zigzag((462, 560), (512, 612), teeth=5, amp=7), fill=GOLD_DEEP, width=4)
line(zigzag((562, 560), (512, 612), teeth=5, amp=7), fill=GOLD_DEEP, width=4)

# front legs planted straight and regal
rrect(448, 512, 494, 672, 21, GOLD, width=6)
rrect(530, 512, 576, 672, 21, GOLD, width=6)
ell(471, 680, 36, 21, CHEST, width=5)
ell(553, 680, 36, 21, CHEST, width=5)
for px in (471, 553):
    line([(px - 13, 666), (px - 13, 682)], width=4)
    line([(px + 13, 666), (px + 13, 682)], width=4)

# neck ruff
ruff_centers = [(512 + 100 * math.cos(math.radians(a)),
                 380 + 48 * math.sin(math.radians(a)))
                for a in (18, 48, 78, 102, 132, 162)]
scallops(ruff_centers, 29, RUFF, outline_w=5)

# ---- head, tilted a few degrees in innocent enquiry
HEAD_C = (512, 302)
HEAD_TILT = math.radians(-5)


def H(x, y):
    dx, dy = x - HEAD_C[0], y - HEAD_C[1]
    ca, sa = math.cos(HEAD_TILT), math.sin(HEAD_TILT)
    return (HEAD_C[0] + dx * ca - dy * sa, HEAD_C[1] + dx * sa + dy * ca)


def hell(x, y, rx, ry, fill, outline=INK, width=6):
    cx, cy = H(x, y)
    poly(rell_pts(cx, cy, rx, ry, math.degrees(HEAD_TILT)), fill,
         outline=outline, width=width)


# floppy ears behind the skull
for ex, ang in ((394, 15), (630, -15)):
    cx, cy = H(ex, 326)
    poly(rell_pts(cx, cy, 47, 102, ang + math.degrees(HEAD_TILT)), EAR,
         width=6)
    cx, cy = H(ex + (8 if ex < 512 else -8), 336)
    poly(rell_pts(cx, cy, 26, 74, ang + math.degrees(HEAD_TILT)), EAR_INNER,
         outline=None)

# skull + cheek fluff
hell(512, 300, 121, 107, GOLD, width=7)
hell(512, 246, 68, 42, (250, 205, 130), outline=None)  # forehead sheen
# faint guilty blush
for bx in (424, 600):
    cx, cy = H(bx, 344)
    poly(rell_pts(cx, cy, 21, 12, math.degrees(HEAD_TILT)),
         (244, 160, 140, 95), outline=None)

# muzzle, nose, smug little smirk
hell(512, 354, 65, 47, CREAM, width=5)
nose = smooth([H(483, 326), H(541, 326), H(533, 352), H(512, 361),
               H(491, 352)])
poly(nose, NOSE, width=5)
cx, cy = H(498, 335)
ell(cx, cy, 11, 6, (255, 255, 255, 200), outline=None)
line(smooth([H(512, 361), H(512, 370)], samples=4, closed=False), width=5)
line(smooth([H(512, 370), H(530, 378), H(549, 373), H(557, 362)],
            samples=8, closed=False), width=5)
line(smooth([H(512, 370), H(498, 376), H(486, 372)],
            samples=8, closed=False), width=5)

# half-mast eyes glancing sideways: the classic denial side-eye
for ex in (460, 564):
    hell(ex, 292, 24, 26, (255, 255, 255), width=5)
    cx, cy = H(ex - 10, 296)
    ell(cx, cy, 11, 12, INK, outline=None)
    ell(cx - 4, cy - 5, 4, 4, (255, 255, 255), outline=None)
    lid = smooth([H(ex - 25, 292), H(ex - 14, 269), H(ex + 14, 269),
                  H(ex + 25, 292), H(ex, 283)])
    poly(lid, GOLD, width=5)
# raised innocent brows (one higher than the other)
line(smooth([H(434, 250), H(458, 239), H(486, 248)], samples=8,
            closed=False), fill=BROW, width=7)
line(smooth([H(538, 242), H(564, 231), H(590, 241)], samples=8,
            closed=False), fill=BROW, width=7)

# a tuft of fluff worn like a hat, more stuck to one ear
hx, hy = H(506, 192)
puff(hx, hy, 168, 92, seed=31)
hx, hy = H(646, 268)
puff(hx, hy, 86, 52, seed=32, outline_w=4)
puff(458, 488, 62, 38, seed=33, outline_w=4)  # fluff on the chest

# front layer of mound: dog is sunk proudly into the wreckage
puff(512, 748, 384, 118, seed=24)
puff(338, 760, 192, 98, seed=25)
puff(686, 760, 192, 98, seed=26)
# hind paws resting on top of the fluff, toes splayed
ell(348, 722, 53, 26, (246, 196, 110), width=6)
ell(676, 722, 53, 26, (246, 196, 110), width=6)
for px in (348, 676):
    line([(px - 18, 706), (px - 18, 724)], width=4)
    line([(px + 14, 706), (px + 14, 724)], width=4)
puff(812, 642, 96, 54, seed=27, outline_w=4)  # fluff caught on the tail

# ------------------------------------------------------- fluff everywhere
# airborne puffs
for cx, cy, w, h, seed in ((186, 316, 128, 72, 51), (852, 330, 118, 66, 52),
                           (268, 168, 96, 56, 53), (706, 140, 104, 58, 54),
                           (150, 668, 110, 62, 55), (880, 664, 112, 62, 56),
                           (330, 452, 88, 50, 57), (700, 448, 90, 50, 58)):
    puff(cx, cy, w, h, seed=seed, outline_w=4)
# drifting feathers
for cx, cy, ln, ang in ((300, 262, 30, -24), (742, 238, 34, 18),
                        (214, 520, 28, 32), (822, 540, 30, -30),
                        (420, 128, 26, 12), (612, 104, 24, -16),
                        (128, 440, 24, -40), (918, 452, 26, 38)):
    feather(cx, cy, ln, ang)
# tiny stray wisps
rnd = random.Random(99)
for _ in range(26):
    x = rnd.uniform(60, 964)
    y = rnd.uniform(70, 800)
    if 380 < x < 644 and 180 < y < 700:
        continue  # keep the dog's silhouette clean
    r = rnd.uniform(5, 11)
    ell(x, y, r, r * 0.8, FLUFF, outline=INK, width=3)

# drifts on the floor
puff(212, 892, 240, 86, seed=61)
puff(812, 898, 250, 88, seed=62)
puff(512, 876, 190, 66, seed=63, outline_w=4)
feather(352, 946, 26, -14)
feather(676, 952, 28, 20)

# little "poof" motion arcs beside the wreckage
for cx, cy, r, a0, a1 in ((282, 584, 44, 120, 215), (742, 584, 44, -35, 60),
                          (306, 500, 34, 130, 210), (718, 500, 34, -30, 50)):
    arc(cx, cy, r, r, a0, a1, width=5)

# ---------------------------------------------------------------- caption
def load_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size * S)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=size * S)
    except TypeError:
        return ImageFont.load_default()


caption = "…what cushion?"
font = load_font(58)
bbox = d.textbbox((0, 0), caption, font=font)
tw = bbox[2] - bbox[0]
d.text(((SS - tw) / 2 - bbox[0], 946 * S), caption, font=font, fill=INK)

# ----------------------------------------------------------------- output
final = img.resize((W, W), Image.LANCZOS)
try:
    os.makedirs("/output", exist_ok=True)
    final.save("/output/entry.png", optimize=True)
except OSError:
    final.save("entry.png", optimize=True)
