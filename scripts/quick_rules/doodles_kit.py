"""Simple line drawings for the drawing games: they stand in for what players draw.

    doodle(fr, "pizza", cx, cy, 120, k)   # k 0..1 = how much has been drawn
    sheet(fr, cx, cy, w, h, "pizza", k, label="Sam")

Each drawing is a list of (color, polyline) strokes in a 0..100 box, drawn with
the kit's stroke(). Nothing here is game art.
"""
from qr_kit import *

K, R, G, B = (32, 34, 42), (222, 60, 56), (46, 150, 82), (52, 112, 214)
O, Y, N, P, A = (240, 138, 36), (228, 182, 20), (150, 96, 52), (236, 112, 160), (110, 190, 220)


def arc(cx, cy, rx, ry=None, a0=0, a1=360):
    ry = rx if ry is None else ry
    n = max(10, int(abs(a1 - a0) / 8))
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def line(*pts):
    out = []
    for (a, b), (c, d) in zip(pts, pts[1:]):
        n = max(2, int(math.hypot(c - a, d - b) / 3))
        out += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n + 1)]
    return out


def wave(x0, x1, y, amp, n):
    m = n * 14
    return [(x0 + (x1 - x0) * i / m, y + amp * math.sin(2 * math.pi * n * i / m)) for i in range(m + 1)]


def dots(col, r, *cs):
    return [(col, arc(x, y, r)) for x, y in cs]


def head(cx, cy, r, ears, col):
    """Animal head: pointy (cat), round (bear) or floppy (dog) ears."""
    s = [(col, arc(cx, cy, r, r * .9))]
    for d in (-1, 1):
        if ears == "pointy":
            s.append((col, line((cx + d * r * .9, cy - r * .4), (cx + d * r * .8, cy - r * 1.5), (cx + d * r * .2, cy - r * .9))))
        elif ears == "round":
            s.append((col, arc(cx + d * r * .8, cy - r * .85, r * .4)))
        else:
            s.append((col, arc(cx + d * r * 1.05, cy + r * .15, r * .3, r * .7)))
    s += dots(K, r * .1, (cx - r * .4, cy - r * .15), (cx + r * .4, cy - r * .15))
    s.append((K, arc(cx, cy + r * .25, r * .35, r * .3, 0, 180)))
    return s


SEATS = [(G, line((8, 92), (8, 82), (22, 82), (22, 92)))]
DRAW = {
    "pizza": [(N, line((18, 26), (50, 92), (82, 26))), (O, arc(50, 30, 34, 15, 192, 348)), (O, line((20, 30), (80, 30)))]
    + dots(R, 5, (40, 42), (59, 46), (50, 62)),
    "noodles": [(B, arc(50, 52, 38, 38, 0, 180)), (B, line((12, 52), (88, 52))), (B, line((38, 92), (62, 92))),
                (Y, wave(18, 82, 44, 5, 3)), (Y, wave(22, 78, 35, 4, 3)), (N, line((58, 38), (92, 8))), (N, line((66, 40), (98, 16)))],
    "icecream": [(N, line((32, 48), (50, 94), (68, 48), (32, 48))), (P, arc(50, 46, 24, 24, 180, 360)),
                 (N, line((40, 50), (56, 78))), (N, line((60, 50), (44, 78))), (R, arc(50, 16, 6))],
    "taco": [(Y, arc(50, 72, 40, 46, 180, 360)), (Y, line((10, 72), (90, 72))), (G, wave(14, 86, 24, 4, 5)), (R, wave(22, 78, 17, 3, 3))]
    + dots(N, 2.5, (34, 56), (50, 46), (66, 58)),
    # a cowboy penguin, copied from memory again and again
    "copy1": [(K, arc(50, 62, 25, 30)), (K, arc(50, 68, 15, 21)), (N, arc(50, 33, 30, 6)), (N, line((34, 31), (36, 12), (50, 17), (64, 12), (66, 31))),
              (O, line((43, 50), (57, 50), (50, 58), (43, 50))), (K, line((26, 58), (12, 74))), (K, line((74, 58), (88, 74))),
              (O, arc(40, 94, 9, 4)), (O, arc(60, 94, 9, 4)), (R, line((33, 72), (45, 66), (55, 66), (67, 72)))]
    + dots(K, 2.6, (41, 44), (59, 44)),
    "copy2": [(K, arc(50, 62, 24, 31)), (N, arc(50, 33, 28, 5)), (N, line((36, 31), (39, 12), (61, 12), (64, 31))),
              (O, line((43, 52), (57, 52), (50, 60), (43, 52))), (K, line((27, 60), (14, 70))), (K, line((73, 60), (86, 70))),
              (O, line((34, 94), (66, 94))), (R, line((29, 72), (71, 72)))] + dots(K, 2.6, (42, 45), (58, 45)),
    "copy3": [(K, line((40, 30), (24, 92), (76, 92), (60, 30))), (N, line((26, 32), (74, 32))), (N, line((38, 31), (42, 12), (58, 12), (62, 31))),
              (O, line((44, 52), (56, 52), (50, 60), (44, 52))), (O, line((18, 94), (82, 94))), (R, line((30, 72), (70, 72)))]
    + dots(K, 2.6, (44, 44), (56, 44)),
    "copy4": [(K, line((43, 14), (24, 88), (76, 88), (57, 14), (43, 14))), (N, line((36, 36), (64, 36))), (O, line((14, 90), (86, 90))),
              (R, line((29, 70), (71, 70)))] + dots(K, 2.6, (46, 48), (54, 48)),
    "copy5": [(O, line((44, 12), (26, 86), (74, 86), (56, 12), (44, 12))), (R, line((38, 38), (62, 38))), (R, line((32, 64), (68, 64))),
              (O, line((12, 88), (88, 88), (88, 95), (12, 95), (12, 88)))],
    # four drawings of one traffic light
    "light1": [(K, line((38, 14), (62, 14), (62, 64), (38, 64), (38, 14))), (K, line((50, 64), (50, 96)))],
    "light2": [(K, line((32, 8), (68, 8), (68, 78), (32, 78), (32, 8))), (R, arc(50, 21, 8)), (Y, arc(50, 43, 8)), (G, arc(50, 65, 8)),
               (K, line((50, 78), (50, 97)))],
    "light3": [(K, line((82, 96), (82, 12), (26, 12))), (K, line((16, 12), (36, 12), (36, 54), (16, 54), (16, 12))),
               (R, arc(26, 21, 4)), (Y, arc(26, 33, 4)), (G, arc(26, 45, 4)), (K, line((62, 96), (98, 96)))],
    "light4": [(R, arc(50, 20, 12)), (Y, arc(50, 50, 12)), (G, arc(50, 80, 12)), (K, line((33, 4), (67, 4), (67, 96), (33, 96), (33, 4)))],
    "cactus": [(G, line((40, 72), (40, 22)) + arc(50, 22, 10, 12, 180, 360) + line((60, 22), (60, 72))),
               (G, line((40, 52), (22, 52), (22, 34)) + arc(26, 34, 4, 5, 180, 360) + line((30, 34), (30, 44), (40, 44))),
               (G, line((60, 44), (70, 44), (70, 28)) + arc(74, 28, 4, 5, 180, 360) + line((78, 28), (78, 52), (60, 52))),
               (N, line((30, 72), (70, 72), (64, 96), (36, 96), (30, 72)))]
    + [(G, line((x, y), (x + 3, y + 4))) for x, y in ((46, 30), (53, 40), (46, 52), (53, 62))],
    "cat": head(34, 34, 17, "pointy", O) + [(O, arc(54, 58, 22, 13)), (O, line((74, 52), (88, 38), (84, 24))), (O, line((40, 68), (40, 80))),
                                            (O, line((66, 68), (66, 80))), (B, line((10, 76), (18, 81), (84, 81), (92, 76)))]
    + dots(K, 5, (28, 88), (74, 88)),
    "dog": head(32, 30, 16, "floppy", N) + [(N, arc(50, 56, 20, 12)), (N, line((68, 50), (82, 40))), (N, line((38, 66), (22, 84))),
                                            (N, line((60, 66), (74, 84))), (K, line((70, 68), (92, 68), (92, 84), (70, 84), (70, 68))),
                                            (K, arc(81, 67, 5, 5, 180, 360)), (A, line((86, 20), (98, 20))), (A, line((84, 28), (96, 28)))],
    "bear": head(50, 24, 16, "round", N) + [(N, arc(50, 58, 20, 22)), (K, line((4, 62), (28, 62), (28, 80), (4, 80), (4, 62))), (K, arc(16, 61, 5, 5, 180, 360)),
                                            (R, line((72, 62), (96, 62), (96, 80), (72, 80), (72, 62))), (R, arc(84, 61, 5, 5, 180, 360)),
                                            (N, line((32, 52), (20, 58))), (N, line((68, 52), (80, 58))), (N, line((42, 79), (40, 94))), (N, line((58, 79), (60, 94)))],
    "rainbow": [(c, arc(50, 78, 40 - 8 * i, 44 - 8 * i, 180, 360)) for i, c in enumerate((R, O, Y, G, B))],
    "umbrella": [(B, arc(50, 46, 38, 34, 180, 360)), (B, line((12, 46), (88, 46))), (K, line((50, 46), (50, 86)) + arc(43, 86, 7, 8, 0, 180))],
    "octopus": [(P, arc(50, 36, 24, 26, 150, 390)), (K, line((34, 34), (66, 34))), (K, arc(40, 37, 7, 6, 0, 180)), (K, arc(60, 37, 7, 6, 0, 180))]
    + [(P, [(x + 4 * math.sin(i / 3 + j), 48 + 3.2 * i) for i in range(14)]) for j, x in enumerate((28, 40, 52, 64, 74))]
    + [(R, arc(84, 66, 8, 10)), (R, line((86, 58), (94, 30)))],
    "fish": [(B, arc(46, 58, 30, 20)), (B, line((74, 56), (94, 40), (94, 74), (74, 60))), (Y, line((28, 38), (26, 18), (36, 28), (44, 14), (52, 28), (62, 18), (60, 38))),
             (K, arc(30, 56, 3)), (K, arc(26, 64, 8, 6, 20, 120)), (B, arc(50, 60, 8, 8, -90, 90))],
    "house": [(N, line((22, 92), (22, 48), (78, 48), (78, 92), (22, 92))), (R, line((14, 50), (50, 14), (86, 50))), (K, line((44, 92), (44, 68), (58, 68), (58, 92)))],
}


def doodle(fr, d, cx, cy, size, k=1.0, width=3.0):
    """d = a DRAW name or a list of strokes; drawn stroke by stroke as k goes 0 -> 1."""
    st = DRAW[d] if isinstance(d, str) else d
    z = size / 100
    total = sum(len(p) for _, p in st)
    left = clamp01(k) * total
    for col, p in st:
        if left <= 0:
            break
        pts = [(cx + (x - 50) * z, cy + (y - 50) * z) for x, y in p]
        stroke(fr, pts, left / len(p), col, width)
        left -= len(p)


def pen_tip(d, cx, cy, size, k):
    """Where the pen is when doodle(..., k) is being drawn."""
    st = DRAW[d] if isinstance(d, str) else d
    pts = [q for _, p in st for q in p]
    x, y = pts[min(len(pts) - 1, int(clamp01(k) * len(pts)))]
    return cx + (x - 50) * size / 100, cy + (y - 50) * size / 100


def sheet(fr, cx, cy, w, h, d=None, k=1.0, label=None, col=None, scale=1.0, glow=None, width=3.0):
    """White drawing card centred at (cx, cy); label goes on a strip at the bottom."""
    w, h = w * scale, h * scale
    if w < 6:
        return
    fr.shadow_rrect(cx - w / 2, cy - h / 2, w, h, 8, (252, 252, 250), glow or (176, 182, 194), 4 if glow else 2)
    bar = 22 * scale if label else 0
    if d:
        doodle(fr, d, cx, cy - bar / 2, min(w, h - bar) * 0.86, k, width)
    if label:
        fr.rrect(cx - w / 2 + 6, cy + h / 2 - bar - 4, w - 12, bar, 6, col or PANEL)
        fr.text(cx, cy + h / 2 - bar / 2 - 4, label, fit(fr, label, "Bold", 14 * scale, w - 22), WHITE)


def pencil(fr, x, y, who):
    """A player's cursor, tip on the paper."""
    fr.cursor(x, y, who)


def name(n):
    return (n, NAMES[n])


FRUITS = dict(red="tomato_sl45qd.jpg", blue="blueberry_lyvnxr.jpg", green="apple_dfi5yi.webp", orange="orange_js2cvx.webp",
              purple="plum_o75ko5.jpg", brown="coconut_wdjrz8.webp")
TEAMCOL = dict(red=(216, 50, 50), blue=(52, 112, 214), green=(46, 150, 82), orange=(232, 126, 30),
               purple=(134, 76, 190), brown=(140, 92, 56))


def fruit(team):
    """The team role avatar, whole, on a white square."""
    im = art("https://res.cloudinary.com/liars-club/image/upload/" + FRUITS[team])
    if team == "blue":      # its file has a gray page with the berry at the top: trim and whiten that
        im = im.crop((62, 0, 358, 290))
        im.putdata([(255, 255, 255, 255) if max(p[:3]) - min(p[:3]) < 14 and 100 < p[0] < 150 else p for p in im.getdata()])
    im = im.crop(im.getbbox())
    n = max(im.size)
    out = Image.new("RGBA", (n, n), (255, 255, 255, 255))
    out.paste(im, ((n - im.width) // 2, (n - im.height) // 2), im)
    return out


def faded(d, level):
    """The same drawing after `level` memory copies: wobblier, with details lost."""
    rnd, out = random.Random(level * 7 + len(d)), []
    st = DRAW[d]
    keep = max(3, len(st) - level * max(1, len(st) // 7))
    for col, p in st[:keep]:
        a, b, dx, dy = rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(-1, 1), rnd.uniform(-1, 1)
        out.append((col, [(x + level * (1.3 * dx + .9 * math.sin(y / 9 + a)), y + level * (1.3 * dy + .9 * math.sin(x / 9 + b))) for x, y in p]))
    return out
