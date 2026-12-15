import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
PX = bytearray(W * H * 3)

INK = (43, 32, 38)
CREAM = (255, 243, 214)
WALL_TOP = (250, 231, 190)
WALL_BOT = (243, 205, 150)
FLOOR = (176, 118, 72)
FLOOR_D = (146, 92, 54)
TEAL = (31, 122, 130)
TEAL_D = (20, 88, 98)
TEAL_L = (64, 160, 166)
GOLD = (232, 164, 62)
GOLD_D = (196, 122, 38)
GOLD_L = (248, 196, 96)
MUZZLE = (252, 226, 170)
PINK = (244, 130, 140)
WHITE = (255, 252, 246)
FLUFF_SH = (214, 205, 196)
RED = (214, 69, 65)
YELLOW = (255, 205, 64)
NAVY = (35, 38, 64)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PX[i] = c[0]
        PX[i + 1] = c[1]
        PX[i + 2] = c[2]


def rect(x0, y0, x1, y1, c):
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    y0 = max(0, int(y0))
    y1 = min(H - 1, int(y1))
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        PX[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx))
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0:
            continue
        dx = rx * math.sqrt(rem)
        rect(cx - dx, y, cx + dx, y, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rellipse(cx, cy, rx, ry, deg, c):
    a = math.radians(deg)
    ca = math.cos(a)
    sa = math.sin(a)
    ext = int(math.sqrt(rx * rx + ry * ry)) + 2
    for y in range(max(0, int(cy - ext)), min(H - 1, int(cy + ext)) + 1):
        for x in range(max(0, int(cx - ext)), min(W - 1, int(cx + ext)) + 1):
            dx = x - cx
            dy = y - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            if (u / rx) * (u / rx) + (v / ry) * (v / ry) <= 1.0:
                put(x, y, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    circle(x0 + r, y0 + r, r, c)
    circle(x1 - r, y0 + r, r, c)
    circle(x0 + r, y1 - r, r, c)
    circle(x1 - r, y1 - r, r, c)


def outlined_rrect(x0, y0, x1, y1, r, fill, lw=7):
    rrect(x0, y0, x1, y1, r, INK)
    rrect(x0 + lw, y0 + lw, x1 - lw, y1 - lw, max(4, r - lw), fill)


def outlined_ellipse(cx, cy, rx, ry, fill, lw=7):
    ellipse(cx, cy, rx, ry, INK)
    ellipse(cx, cy, rx - lw, ry - lw, fill)


def outlined_rellipse(cx, cy, rx, ry, deg, fill, lw=7):
    rellipse(cx, cy, rx, ry, deg, INK)
    rellipse(cx, cy, rx - lw, ry - lw, deg, fill)


def thick_line(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for s in range(steps + 1):
        t = s / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = 90
    prev = None
    for s in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * s / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            thick_line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def polygon(pts, c):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys))) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1], y, c)


def outlined_polygon(pts, fill, lw=6):
    polygon(pts, fill)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        thick_line(x0, y0, x1, y1, lw, INK)


def puff(cx, cy, r, seed=0):
    rnd = random.Random(seed)
    blobs = [(0, 0, 1.0), (-0.75, 0.15, 0.68), (0.75, 0.12, 0.72),
             (-0.4, -0.45, 0.62), (0.42, -0.42, 0.66), (0, 0.42, 0.7)]
    for dx, dy, s in blobs:
        jx = rnd.uniform(-0.08, 0.08)
        jy = rnd.uniform(-0.08, 0.08)
        circle(cx + (dx + jx) * r, cy + (dy + jy) * r + 4, r * s, FLUFF_SH)
    for dx, dy, s in blobs:
        circle(cx + dx * r, cy + dy * r, r * s, WHITE)
    circle(cx - r * 0.25, cy - r * 0.3, r * 0.16, (255, 255, 255))


def burst_star(cx, cy, r, c):
    pts = []
    for i in range(16):
        a = math.pi * i / 8
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    polygon(pts, c)


FONT = {
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    "h": ["10000", "10000", "10110", "11001", "10001", "10001", "10001"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "t": ["00100", "00100", "01110", "00100", "00100", "00101", "00010"],
    "c": ["00000", "00000", "01110", "10001", "10000", "10001", "01110"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(text, cx, cy, scale, c):
    cw = 6 * scale
    total = cw * len(text) - scale
    x = cx - total / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale, y + gy * scale,
                         x + gx * scale + scale - 1,
                         y + gy * scale + scale - 1, c)
        x += cw


def draw_room():
    for y in range(0, 812):
        t = y / 812
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        rect(0, y, W - 1, y, c)
    rect(0, 812, W - 1, 899, FLOOR)
    for x in range(-80, W + 80, 150):
        thick_line(x, 899, x + 60, 812, 5, FLOOR_D)
    rect(0, 806, W - 1, 814, FLOOR_D)
    ellipse(512, 862, 430, 44, (196, 84, 76))
    ellipse(512, 862, 392, 34, (222, 112, 96))
    ellipse(512, 862, 330, 24, (196, 84, 76))
    # tilted picture frame, knocked crooked by the blast
    frame = [(96, 92), (268, 66), (292, 208), (120, 234)]
    outlined_polygon(frame, CREAM, 8)
    inner = [(122, 108), (250, 88), (268, 194), (140, 214)]
    polygon(inner, (168, 216, 228))
    circle(228, 122, 20, YELLOW)
    polygon([(132, 206), (188, 138), (226, 184), (252, 150), (262, 198)], TEAL)
    # wall clock, also crooked
    outlined_ellipse(862, 140, 62, 62, WHITE, 8)
    thick_line(862, 140, 862, 102, 8, INK)
    thick_line(862, 140, 892, 156, 8, INK)
    circle(862, 140, 8, RED)


def draw_sofa():
    # legs
    rect(168, 796, 196, 852, INK)
    rect(828, 796, 856, 852, INK)
    # backrest
    outlined_rrect(128, 286, 896, 668, 72, TEAL, 8)
    rrect(164, 322, 860, 640, 56, TEAL_L)
    rrect(164, 322, 860, 430, 56, (84, 178, 182))
    # back cushion seams
    thick_line(512, 330, 512, 632, 7, TEAL_D)
    for bx in (330, 694):
        for by in (410, 530):
            circle(bx, by, 13, TEAL_D)
            circle(bx - 3, by - 3, 5, TEAL_L)
    # seat base
    outlined_rrect(118, 640, 906, 812, 42, TEAL_D, 8)
    rrect(146, 664, 878, 724, 30, TEAL)
    # armrests
    outlined_rrect(72, 470, 238, 792, 62, TEAL, 8)
    outlined_rrect(786, 470, 952, 792, 62, TEAL, 8)
    ellipse(155, 512, 66, 34, TEAL_L)
    ellipse(869, 512, 66, 34, TEAL_L)
    # exploded left cushion: torn shell + stuffing volcano
    torn_l = [(238, 690), (300, 646), (348, 682), (398, 640),
              (438, 686), (470, 656), (478, 724), (240, 732)]
    outlined_polygon(torn_l, RED, 7)
    puff(356, 648, 62, 11)
    puff(282, 676, 44, 12)
    puff(436, 670, 46, 13)
    # exploded right cushion
    torn_r = [(552, 656), (592, 688), (632, 642), (680, 684),
              (726, 648), (786, 692), (788, 732), (550, 724)]
    outlined_polygon(torn_r, RED, 7)
    puff(668, 646, 62, 21)
    puff(592, 674, 44, 22)
    puff(744, 672, 46, 23)
    # burst stars behind the blast zones
    burst_star(238, 560, 52, YELLOW)
    burst_star(792, 548, 58, YELLOW)
    burst_star(150, 352, 36, YELLOW)
    burst_star(884, 344, 40, YELLOW)
    # torn red cushion fabric scraps still flying through the air
    scrap_a = [(206, 614), (268, 588), (252, 640), (292, 656), (224, 668)]
    outlined_polygon(scrap_a, RED, 6)
    scrap_b = [(756, 600), (822, 578), (806, 632), (846, 650), (772, 660)]
    outlined_polygon(scrap_b, RED, 6)
    scrap_c = [(300, 252), (352, 232), (342, 276), (372, 292), (314, 300)]
    outlined_polygon(scrap_c, RED, 6)
    scrap_d = [(664, 238), (718, 220), (706, 264), (738, 282), (678, 288)]
    outlined_polygon(scrap_d, RED, 6)
    scrap_e = [(118, 724), (172, 706), (162, 748), (192, 762), (130, 770)]
    outlined_polygon(scrap_e, RED, 6)
    scrap_f = [(842, 716), (898, 700), (888, 742), (918, 756), (854, 764)]
    outlined_polygon(scrap_f, RED, 6)


def draw_dog():
    # wagging tail peeking out, totally unbothered
    outlined_rellipse(706, 712, 118, 40, -30, GOLD_D, 7)
    outlined_rellipse(730, 690, 62, 30, -30, GOLD_L, 5)
    # hind paws splayed on the ruined seat
    outlined_ellipse(348, 776, 78, 38, GOLD, 7)
    outlined_ellipse(676, 776, 78, 38, GOLD, 7)
    for px in (322, 352, 650, 680):
        thick_line(px, 752, px, 782, 6, GOLD_D)
    # proud upright body
    outlined_ellipse(512, 618, 172, 192, GOLD, 8)
    ellipse(512, 652, 96, 136, MUZZLE)
    ellipse(512, 620, 70, 104, (255, 238, 198))
    # front legs planted like he owns the place
    outlined_rrect(404, 636, 474, 792, 32, GOLD, 7)
    outlined_rrect(550, 636, 620, 792, 32, GOLD, 7)
    outlined_ellipse(439, 786, 48, 28, GOLD_L, 6)
    outlined_ellipse(585, 786, 48, 28, GOLD_L, 6)
    for px in (424, 454, 570, 600):
        thick_line(px, 768, px, 792, 6, GOLD_D)
    # red collar with a shiny tag
    arc(512, 486, 132, 92, 28, 152, 30, RED)
    arc(512, 486, 132, 92, 28, 152, 30, RED)
    circle(512, 590, 24, INK)
    circle(512, 590, 18, YELLOW)
    circle(506, 584, 6, WHITE)
    # floppy ears
    outlined_rellipse(336, 428, 64, 134, 16, GOLD_D, 8)
    outlined_rellipse(688, 428, 64, 134, -16, GOLD_D, 8)
    rellipse(344, 446, 34, 96, 16, (172, 102, 30))
    rellipse(680, 446, 34, 96, -16, (172, 102, 30))
    # big innocent head
    outlined_ellipse(512, 374, 192, 168, GOLD, 8)
    ellipse(512, 330, 150, 104, GOLD_L)
    ellipse(512, 374, 192, 168, GOLD)
    outlined_ellipse(512, 374, 192, 168, GOLD, 8)
    ellipse(448, 300, 92, 52, GOLD_L)
    # forehead tuft
    tuft = [(452, 232), (486, 196), (508, 230), (540, 192),
            (556, 232), (584, 208), (576, 252), (458, 256)]
    polygon(tuft, GOLD_L)
    # muzzle
    outlined_ellipse(512, 458, 102, 68, MUZZLE, 6)
    outlined_ellipse(512, 428, 38, 27, INK, 4)
    ellipse(498, 418, 13, 8, (120, 110, 118))
    thick_line(512, 452, 512, 474, 7, INK)
    # smug little smirk, shifted to one side
    arc(534, 462, 54, 36, 18, 128, 9, INK)
    arc(486, 462, 40, 30, 62, 150, 9, INK)
    # cheeks
    ellipse(392, 452, 34, 20, PINK)
    ellipse(632, 452, 34, 20, PINK)
    # eyes glancing sideways: "who, me?"
    for ex in (440, 584):
        outlined_ellipse(ex, 362, 37, 33, WHITE, 6)
        circle(ex - 15, 368, 15, INK)
        circle(ex - 20, 362, 5, WHITE)
        # heavy half-lid for maximum smugness
        ellipse(ex, 336, 38, 20, GOLD)
        arc(ex, 356, 38, 30, 195, 345, 9, INK)
    # raised innocent brows
    thick_line(398, 300, 472, 284, 11, GOLD_D)
    thick_line(552, 284, 626, 300, 11, GOLD_D)
    # a few stray stuffing bits stuck to the fur
    puff(402, 560, 20, 31)
    puff(636, 596, 17, 32)
    puff(512, 238, 30, 33)


def draw_fluff_storm():
    rnd = random.Random(20261215)
    spots = [(120, 300, 34), (196, 196, 28), (330, 120, 36), (512, 92, 30),
             (700, 118, 38), (852, 262, 32), (922, 420, 36), (96, 452, 30),
             (150, 640, 40), (884, 640, 42), (262, 806, 38), (762, 812, 40),
             (96, 806, 34), (934, 806, 34), (420, 140, 24), (616, 156, 26),
             (238, 420, 26), (796, 428, 28), (180, 540, 30), (852, 540, 30)]
    for i, (x, y, r) in enumerate(spots):
        puff(x, y, r, 100 + i)
    # small airborne bits everywhere
    for i in range(90):
        x = rnd.uniform(24, 1000)
        y = rnd.uniform(24, 880)
        if 360 < x < 664 and 210 < y < 540:
            continue
        r = rnd.uniform(6, 16)
        circle(x, y + 3, r, FLUFF_SH)
        circle(x, y, r, WHITE)
    # drifting feather-like wisps
    for i in range(26):
        x = rnd.uniform(40, 984)
        y = rnd.uniform(60, 850)
        if 370 < x < 654 and 220 < y < 530:
            continue
        a = rnd.uniform(0, 360)
        rellipse(x, y, rnd.uniform(16, 30), 6, a, WHITE)
    # foreground piles on the floor
    puff(150, 858, 52, 201)
    puff(250, 876, 40, 202)
    puff(874, 858, 52, 203)
    puff(776, 878, 40, 204)
    puff(512, 884, 34, 205)


def draw_caption():
    rect(0, 900, W - 1, H - 1, NAVY)
    rect(0, 900, W - 1, 908, YELLOW)
    draw_text("...what cushion?", 512, 968, 10, CREAM)


def chunk(kind, data):
    body = kind + data
    return (struct.pack(">I", len(data)) + body +
            struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(PX[y * stride:(y + 1) * stride])
    png = bytearray()
    png.extend(b"\x89PNG\r\n\x1a\n")
    png.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)))
    png.extend(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
    png.extend(chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(bytes(png))


def main():
    draw_room()
    draw_sofa()
    draw_dog()
    draw_fluff_storm()
    draw_caption()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
