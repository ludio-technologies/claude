#!/usr/bin/env python3
"""Quick Rules carousel for Oxygen (a tether of samples, one shared oxygen tank)."""
from qr_kit import *

P = "https://res.cloudinary.com/liars-club/image/upload/images/zee_games/oxygen/"
BOARD = art(P.replace("upload/", "upload/e_colorize:90,co_rgb:E4EEFA/") + "board.png", 620)
A = lambda n: art(P + n + ".png", 220)
PAWN = {"Priya": (59, 130, 246), "Sam": (255, 77, 77), "Alex": (255, 225, 77)}
NAVY = (11, 29, 58)
CELL = 73


def tier(i):
    return 1 if i <= 8 else 2 if i <= 16 else 3 if i <= 23 else 4


FULL = [tier(i) for i in range(1, 31)]


def pos(k):
    """Centre of board square k (0 oxygen, 1 spacewalk, 2.. = tether spot 1..)."""
    return 64.5 + CELL * (k % 8), 54 + CELL * (k // 8)


def spot(i):
    return pos(i + 1)


def board(fr, rows, ox=25, walk=1, taken=(), tiers=FULL, show=99, stacks=(), hot=False):
    table(fr, BOARD, 20, 14, 600, CELL * rows + 8, dark=0.0)
    card(fr, A(f"ox_{ox}"), *pos(0), 67, glow=(232, 84, 76) if hot else None)
    card(fr, A(f"walk_{walk}"), *pos(1), 67)
    for i in range(1, min(rows * 8 - 2, len(tiers)) + 1):
        if i > show:
            break
        card(fr, A("blank" if i in taken else f"t{tiers[i - 1]}"), *spot(i), 67)
        if i in stacks:
            x, y = spot(i)
            pill(fr, "x3", WHITE, x + 20, y - 22, 1.0, 13)


def pawn(fr, who, x, y, w=60):
    fr.shadow_rrect(x - w / 2, y - w / 2, w, w, 9, PAWN[who], WHITE, 2, drop=2)
    fr.text(x, y, who, font("Black", 18 if w > 50 else 14), NAVY)


def walker(t, path, t0, step=0.3):
    """Position along a list of points, hopping one at a time from t0."""
    k = (t - t0) / step
    if k <= 0:
        return path[0]
    if k >= len(path) - 1:
        return path[-1]
    i = int(k)
    f = ease(k - i)
    return lerp(path[i][0], path[i + 1][0], f), lerp(path[i][1], path[i + 1][1], f) - 10 * math.sin(math.pi * f)


PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)]}


def die(fr, n, cx, cy, w=52):
    fr.shadow_rrect(cx - w / 2, cy - w / 2, w, w, 10, WHITE, drop=3)
    for a, b in PIPS[n]:
        fr.ellipse(cx + a * w * .25, cy + b * w * .25, 5.5, 5.5, NAVY)


def dice(fr, t, t0, a, b, cx, cy):
    if t < t0:
        return
    if t < t0 + 0.6:
        s = int(t * 10)
        a, b = 1 + s % 3, 1 + (s + 1) % 3
    die(fr, a, cx - 32, cy)
    die(fr, b, cx + 32, cy)


def slide1(t):
    fr = Frame()
    n = int((t - 0.3) / 0.07) if t > 0.3 else 0
    board(fr, 4, show=n)
    for j, (s, c, tm) in enumerate((("0-3 points", (160, 172, 196), 2.6), ("4-7", (62, 207, 142), 3.0),
                                    ("8-11", (246, 185, 60), 3.4), ("12-15", (226, 80, 150), 3.8))):
        pill(fr, s, c, (120, 270, 385, 510)[j], 342, ease((t - tm) / 0.3), 19, ink=NAVY)
    fr.caption("Share one oxygen tank", "Samples farther from the station are worth more points.")
    return fr


def base(fr, t, carry):
    """Bottom strip: how many samples each astronaut carries."""
    for j, who in enumerate(("Priya", "Sam", "Alex")):
        y = 206 + 52 * j
        fr.rrect(24, y - 22, 160, 44, 10, PANEL)
        fr.rrect(32, y - 15, 62, 30, 15, PAWN[who])
        fr.text(63, y, who, font("Black", 15), NAVY)
        for c in range(carry.get(who, 0)):
            fr.rrect(104 + 24 * c, y - 10, 20, 20, 5, (79, 209, 224))


def slide2(t):
    fr = Frame()
    took = t > 5.0
    board(fr, 2, 25, taken=(3,) + ((6,) if took else ()))
    base(fr, t, {"Priya": 1, "Sam": 1 if t > 5.6 else 0})
    pawn(fr, "Priya", *spot(3))
    start = (66, 258)
    path = [start, spot(1), spot(2), spot(4), spot(5), spot(6)]
    if t > 1.9:
        x, y = walker(t, path, 1.9, 0.36)
        if took:
            sx, sy = fly(t, 5.0, spot(6), (114, 258), 0.6)
            if t < 5.6:
                card(fr, A("t1"), sx, sy, lerp(67, 22, ease((t - 5.0) / 0.6)))
        pawn(fr, "Sam", x, y)
    dice(fr, t, 0.5, 3, 2, 250, 222)
    pill(fr, "5 steps", WHITE, 250, 276, ease((t - 1.3) / 0.3), 18)
    pill(fr, "Jump over Priya", WHITE, 250, 318, window(t, 2.6, 4.2), 15)
    if t > 3.9:
        for j, n in enumerate(("btn_take", "btn_leave")):
            card(fr, A(n), 420 + 128 * j, 252, 112, scale=back(clamp01((t - 3.9) / 0.3)), glow=GOLD if j == 0 and took else None)
    Glide(("Sam", (200, 50, 50)), (W + 60, 340), [(5.0, (440, 284))], (W + 60, 340), 6.0).draw(fr, t)
    fr.caption("Roll, move, take a sample", "Two dice, 1 to 3 each. Spots with astronauts don't count.")
    return fr


def slide3(t):
    fr = Frame()
    ox = 19 if t > 1.0 else 21
    board(fr, 2, ox, taken=(2, 3, 6, 9, 10), hot=0.8 < t < 2.0)
    base(fr, t, {"Priya": 2, "Sam": 2, "Alex": 1})
    pawn(fr, "Priya", *spot(9))
    pawn(fr, "Alex", *spot(4))
    path = [spot(10), spot(11), spot(12)]
    pawn(fr, "Sam", *walker(t, path, 4.6, 0.4))
    for j, (s, sub, tm) in enumerate((("1. Breathe", "2 samples: -2 oxygen", 0.6), ("2. Pick a way", "", 2.0), ("3. Move", "3 + 1 - 2 = 2 steps", 3.4))):
        x = 272 + 142 * j
        if t > tm:
            pill(fr, s, GOLD if t < tm + 1.4 or j == 2 else (200, 206, 216), x, 204, ease((t - tm) / 0.3), 17, ink=INK)
    if t > 0.9:
        fr.text(272, 250, "2 samples", font("Bold", 17), WHITE)
        fr.text(272, 280, "-2 oxygen", font("Black", 22), (255, 120, 112))
    if t > 2.1:
        card(fr, A("btn_dive"), 414, 280, 108, scale=back(clamp01((t - 2.1) / 0.3)), glow=GOLD if t > 2.8 else None)
    dice(fr, t, 3.5, 3, 1, 556, 254)
    if t > 4.1:
        fr.text(556, 306, "4 - 2 samples", font("Bold", 17), WHITE)
        fr.text(556, 334, "= 2 steps", font("Black", 20), GOLD)
    fr.caption("Samples cost oxygen and steps", "Each one you carry uses 1 oxygen and 1 step every turn.")
    return fr


def slide4(t):
    fr = Frame()
    later = t > 3.6
    ox = 7 if later else 16 if t > 0.6 else 18
    taken = (2, 3, 6, 9, 10) + ((14,) if later else ())
    board(fr, 2, ox, taken=taken)
    home = t > 5.0
    base(fr, t, {"Priya": 0 if home else 2, "Sam": 3 if later else 2, "Alex": 1})
    if later:
        pawn(fr, "Sam", *spot(14))
        pawn(fr, "Alex", *spot(11))
    else:
        pawn(fr, "Alex", *spot(6))
        pawn(fr, "Sam", *spot(12))
    st = (270, 268)
    card(fr, A("station"), st[0], st[1], 150, glow=GOLD if home else None)
    if not later:
        pawn(fr, "Priya", *walker(t, [spot(9), spot(8), spot(7)], 2.6, 0.4))
    elif not home:
        pawn(fr, "Priya", *walker(t, [spot(i) for i in range(4, 0, -1)] + [st], 3.8, 0.24))
    if not later:
        card(fr, A("btn_back"), 420, 252, 112, scale=back(clamp01((t - 0.9) / 0.3)), glow=GOLD if t > 1.5 else None)
        if t > 1.8:
            dice(fr, t, 1.8, 2, 2, 554, 236)
            if t > 2.4:
                fr.text(554, 290, "4 - 2 = 2 steps", font("Bold", 17), WHITE)
    elif not home:
        pill(fr, "A few turns later", WHITE, 480, 250, ease((t - 3.7) / 0.3), 18)
    else:
        for j, n in enumerate((2, 6)):
            card(fr, A(f"v{n}"), 420 + 112 * j, 232, 100, scale=back(clamp01((t - 5.2 - 0.4 * j) / 0.35)))
        pill(fr, "Priya banks 8 points!", GOLD, 476, 320, ease((t - 6.2) / 0.3), 19)
    fr.caption("Get home to bank your points", "Turn back once per walk. Values are secret until you bank them.")
    return fr


LEFT2 = [1] * 5 + [2] * 4 + [3] * 6 + [4] * 7 + [2, 3]


def slide5(t):
    fr = Frame()
    if t < 4.0:
        ox = 0 if t > 1.0 else 3
        board(fr, 4, ox, taken=(2, 3, 6, 9, 10, 11, 14, 17), hot=t > 0.8)
        for who, i, ts in (("Sam", 5, (1, 2, 2)), ("Alex", 8, (1, 2, 3))):
            x, y = spot(i)
            pawn(fr, who, x, y)
            for j, tt in enumerate(ts):
                dx = x - 22 + 22 * j
                if t > 2.6:
                    fx, fy = fly(t, 2.6 + 0.12 * j, (dx, y + 24), (pos(31)[0] - 30 * (who == "Sam"), pos(31)[1] + 6), 0.9, arc=-20)
                else:
                    fx, fy = dx, y + 24
                card(fr, A(f"t{tt}"), fx, fy, 24)
        pill(fr, "Oxygen is gone!", RED, 320, 200, window(t, 1.2, 4.2), 26)
    else:
        board(fr, 4, 25, 2, tiers=LEFT2, stacks=(23, 24))
        for i in (23, 24):
            x, y = spot(i)
            fr.rrect(x - 37, y - 37, 74, 74, 10, None, outline=(226, 150, 0), width=4)
        pill(fr, "Next walk: a shorter tether", WHITE, 400, 256, ease((t - 4.4) / 0.3), 18)
        pill(fr, "Sunk in stacks of 3", GOLD, 400, 296, ease((t - 5.0) / 0.3), 18)
    fr.caption("Out of air? You lose it all", "When oxygen hits 0, everyone still outside drops everything.")
    return fr


PTS = [(8, 0, 0), (6, 18, 11), (12, 13, 0)]


def slide6(t):
    fr = Frame()
    table(fr, art(P + "wallpaper.png", 620), 20, 14, 600, 232, dark=0.0)
    confetti(fr, t, 4.2, h=230)
    n = sum(t > 0.6 + 1.1 * i for i in range(3))
    for i in range(3):
        on = i < n
        card(fr, A(f"walk_{i + 1}"), 128 + 192 * i, 112, 148, dim=0.0 if on else 0.65)
        if on:
            for j, (who, p) in enumerate(zip(PAWN, PTS[i])):
                pill(fr, f"+{p}", PAWN[who], 128 + 192 * i + 56 * (j - 1), 212, ease((t - 0.8 - 1.1 * i) / 0.3), 17, ink=NAVY)
    tot = [sum(PTS[i][j] for i in range(n)) for j in range(3)]
    win = t > 4.2
    seats(fr, [(w, tot[j]) for j, w in enumerate(PAWN)], colors={"Priya": (59, 130, 246), "Sam": (220, 60, 60), "Alex": (190, 150, 20)},
          gold=(1,) if win else ())
    if win:
        fr.banner("Sam wins!", GOLD, (t - 4.2) / 0.4, 40, size=26)
    fr.caption("Most points after 3 spacewalks", "The tank refills for each walk. Greed empties it for everyone!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 6.8), (slide3, 6.6), (slide4, 7.8), (slide5, 7.2), (slide6, 6.4)]
if __name__ == "__main__":
    kit_cli("oxygen", SLIDES)
