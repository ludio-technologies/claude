#!/usr/bin/env python3
"""Quick Rules carousel for Greater Fool."""
from tricks_kit import *

WALL = art(BASE + "fall_wallpaper_je5oi8.jpg", 700)
RESERVE = art(BASE + "federal_reserve_pl2u7d.jpg", 300)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4, 164, 456)
POINTS = dict(zip(range(1, 38), [1, 1, 2, 1, 2, 1, 3, 2, 3, 2, 1, 4, 3, 1, 4, 2, 3, 5, 0, 4, 2, 5, 3, 4, 4, 3, 5, 2, 4, 5, 4,
                                 6, 5, 6, 5, 6, 6]))
assert sum(POINTS.values()) == 120
SUIT = {n: s for s, ns in dict(red=[11, 14, 16, 21, 23, 26, 29, 31, 33, 35, 36, 37],
                               blue=[4, 6, 8, 10, 13, 17, 20, 24, 27, 30, 32, 34],
                               yellow=[1, 2, 3, 5, 7, 9, 12, 15, 18, 22, 25, 28]).items() for n in ns}


def N(n, w=260):
    return art(BASE + f"images/greater_fool/{n}.png", w)


def solve(plays, jewel):
    """-> (winning seat, winning card, new jewel, points for the winner)"""
    below = [(n, i) for _, i, n in plays if n < jewel]
    n, i = max(below or [(n, i) for _, i, n in plays])
    total = sum(POINTS[c] for _, _, c in plays)
    return (i, n, n, total - POINTS[n]) if below else (i, n, jewel, total)


A = [(0.5, 0, 29), (1.1, 1, 33), (1.7, 2, 21), (2.3, 3, 23)]
B = [(0.4, 1, 24), (1.0, 2, 17), (1.6, 3, 8), (2.2, 0, 34)]
C_ = [(0.4, 2, 22), (1.0, 3, 12), (1.6, 0, 15), (2.2, 1, 25)]
assert solve(A, 19) == (1, 33, 19, 14)
assert solve(B, 19) == (2, 17, 17, 12)
assert solve(C_, 17) == (0, 15, 15, 13) and POINTS[17] == 3
HAND = [33, 36, 16, 24, 27, 10, 25, 9, 3]      # Priya's nine; gives away 16, 10 and 3
RES = [37, 26, 10, 6]
assert all(len({SUIT[n] for _, _, n in p}) == 1 and seats_around(p) for p in (A, B, C_))
used = [n for p in (A, B, C_) for _, _, n in p] + RES + [16, 3, 36, 27, 9]
assert len(set(used)) == len(used)


def frame(fr, jewel, fool=None, scores=(0, 0, 0, 0), active=None, gold=(), badges=None, t=0, jk=1.0):
    table(fr, WALL, dark=0.65)
    b = dict(badges or {})
    seats(fr, [(w, scores[i], "points") for i, w in enumerate(WHO)], active=active, gold=gold, badges=b, x0=164, w=456)
    fr.rrect(34, 26, 112, 206, 12, (24, 26, 34))
    fr.text(90, 46, "The Jewel", font("Black", 17), WHITE)
    if jewel:
        card(fr, N(jewel), 90, 132, 92, scale=jk)
    if fool is not None:
        fool_tag(fr, fool)


def fool_tag(fr, i, k=1.0):
    pill(fr, "The Fool", RED, SX[i], 240, k, 13, ink=WHITE)


def reserve(fr, n, hot=False):
    card(fr, RESERVE, 86, 298, 108, glow=GOLD if hot else None)
    fr.text(86, 352, f"Reserve: {n}", font("Bold", 14), SUBTEXT)


def trick4(fr, t, plays, win, wt, jewel_t=None, gone=None):
    for pt, i, n in plays:
        if t < pt:
            continue
        x, y = fly(t, pt, (SX[i], 300), (SX[i], 116), 0.45)
        w, s = 74, 1.0
        if jewel_t and i == win and t >= jewel_t:
            continue
        if gone and t >= gone:
            x, y = fly(t, gone, (SX[i], 116), (SX[win], 290), 0.5)
            s = 1 - 0.9 * ease((t - gone) / 0.5)
            if t > gone + 0.5:
                continue
        card(fr, N(n), x, y, w, scale=s, glow=GOLD if i == win and t >= wt and s == 1 else None)


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.65)
    seats(fr, [(w, 9, "cards") for w in WHO], x0=164, w=456)
    reserve(fr, 4 if t > 3.7 else 0)
    to = {5: (86, 298), 8: (SX[0], 300), 2: (SX[2], 300)}
    for j, n in enumerate(HAND):
        x0 = 320 + (j - 4) * 62
        if j in to:
            t0 = {5: 1.6, 8: 2.3, 2: 3.0}[j]
            x, y = fly(t, t0, (x0, 116 - (14 if t > 0.8 else 0)), to[j], 0.6)
            s = 1 - 0.95 * ease((t - t0) / 0.6)
            if t < t0 + 0.6:
                card(fr, N(n), x, y, 58, scale=s, glow=GOLD if t > 0.8 else None)
        else:
            card(fr, N(n), x0, 116, 58)
    pill(fr, "Priya gives away 3 cards", WHITE, 320, 208, window(t, 0.6, 3.6), 17)
    pill(fr, "Everyone does the same", GOLD, 320, 208, ease((t - 3.7) / 0.3), 17)
    cap(fr, "Give away three cards", "One to the Reserve, and one to the player on each side.")
    return fr


def slide2(t):
    fr = Frame()
    up = t > 4.2
    frame(fr, 19, None, (0, 14, 0, 0) if up else (0,) * 4, active=turn(t, A), gold=(1,) if up else ())
    reserve(fr, 4)
    trick4(fr, t, A, 1, 3.0)
    pill(fr, "All above the Jewel (19)", WHITE, 390, 36, window(t, 2.5, 99), 16)
    pill(fr, "Highest card wins: 4 + 5 + 2 + 3 = 14", GOLD, 390, 206, ease((t - 3.2) / 0.3), 16)
    cap(fr, "Win tricks for points", "Follow suit if you can. Dots on the cards are points.")
    return fr


def slide3(t):
    fr = Frame()
    up = t > 4.0
    frame(fr, None if up else 19, 2 if t > 4.6 else None,
          (0, 14, 12, 0) if t > 4.6 else (0, 14, 0, 0), active=turn(t, B))
    reserve(fr, 4)
    trick4(fr, t, B, 2, 2.9, jewel_t=4.0)
    for i, n in ((2, 17), (3, 8)):
        if t > 2.5 and (n == 8 or not up):
            pill(fr, "below", WHITE, SX[i], 176, 1, 13)
    pill(fr, "Highest card under 19 wins!", GOLD, 390, 36, ease((t - 2.9) / 0.3), 16)
    if up:
        x, y = fly(t, 4.0, (SX[2], 116), (90, 132), 0.6)
        card(fr, N(17), x, y, lerp(74, 92, ease((t - 4) / 0.6)), glow=GOLD)
    pill(fr, "17 is the new Jewel: Alex gets 4 + 2 + 6", WHITE, 390, 206, ease((t - 4.7) / 0.3), 15)
    cap(fr, "Go under the Jewel and it's yours", "The new Jewel's owner is the Fool. Its points have to wait.")
    return fr


def slide4(t):
    fr = Frame()
    up = t > 3.8
    sc = (13, 14, 15, 0) if t > 4.4 else (0, 14, 12, 0)
    bd = {0: ("+13", GREEN, ease((t - 4.4) / 0.3)), 2: ("+3", GREEN, ease((t - 4.4) / 0.3))} if t > 4.4 else None
    frame(fr, None if up else 17, 2 if t < 4.4 else 0, sc, active=turn(t, C_), badges=bd)
    reserve(fr, 4)
    trick4(fr, t, C_, 0, 2.9, jewel_t=3.8)
    pill(fr, "15 is the highest card under 17", GOLD, 390, 36, ease((t - 2.8) / 0.3), 16)
    if up:
        x, y = fly(t, 3.8, (SX[0], 116), (90, 132), 0.6)
        card(fr, N(15), x, y, lerp(74, 92, ease((t - 3.8) / 0.6)), glow=GOLD)
        x, y = fly(t, 3.8, (90, 132), (SX[2], 290), 0.6)
        if t < 4.4:
            card(fr, N(17), x, y, lerp(92, 30, ease((t - 3.8) / 0.6)))
    pill(fr, "Sam is the Fool! Alex cashes in the old Jewel", WHITE, 400, 206, ease((t - 4.5) / 0.3), 15)
    cap(fr, "Pass the Jewel to a greater fool", "The old Fool collects the old Jewel's points.")
    return fr


PRE = [31, 24, 29, 21]          # everything but the Reserve (12) and the last Jewel (a 3)
RP = sum(POINTS[n] for n in RES)
assert RP == 12 and sum(PRE) == 120 - RP - POINTS[7] and POINTS[7] == 3 and PRE[0] - 3 * RP == -5


def slide5(t):
    fr = Frame()
    up = t > 3.6
    frame(fr, 7, 0, (-5, 24, 29, 21) if up else PRE, badges={0: ("-36", RED, ease((t - 3.6) / 0.3))} if up else None)
    reserve(fr, 4, hot=t < 1.0)
    for j, n in enumerate(RES):
        t0 = 0.6 + 0.35 * j
        x, y = fly(t, t0, (86, 298), (216 + 112 * j, 106), 0.5)
        if t > t0:
            sq, front = flip_at(t, t0 + 0.2)
            if front:
                card(fr, N(n), x, y, 70, flip=sq)
        if t > t0 + 0.7:
            pill(fr, str(POINTS[n]), WHITE, 216 + 112 * j, 166, 1, 14)
    pill(fr, "6 + 3 + 2 + 1 = 12, times 3", RED, 390, 206, ease((t - 2.8) / 0.3), 16, ink=WHITE)
    cap(fr, "Don't be the Fool at the end!", "The last Fool loses 3 times the points in the Reserve.")
    return fr


ROUNDS = [((-5, 24, 29, 21), 36), ((35, 30, 20 - 30, 23), 30), ((30, 22, 25, 28 - 42), 42)]
TOT = [tuple(sum(r[0][i] for r in ROUNDS[:k]) for i in range(4)) for k in range(4)]
assert all(sum(r) + p <= 120 - p / 3 for r, p in ROUNDS) and TOT[3] == (60, 76, 44, 30) and max(TOT[3]) == TOT[3][1]


def slide6(t):
    fr = Frame()
    table(fr, WALL, dark=0.65)
    confetti(fr, t, 3.4, h=230)
    xs = SX
    for r in range(3):
        y = 72 + 62 * r
        on = t > 0.4 + 0.9 * r
        fr.rrect(34, y - 26, 572, 52, 10, (24, 26, 34) if on else (40, 42, 50))
        fr.text(86, y, f"Round {r + 1}", font("Bold", 18), WHITE)
        if on:
            for i in range(4):
                v = ROUNDS[r][0][i]
                fr.text(xs[i], y, f"{v:+d}", font("Black", 22), (255, 130, 120) if v < 0 else WHITE)
    k = sum(t > 0.6 + 0.9 * r for r in range(3))
    seats(fr, [(w, TOT[k][i], "points") for i, w in enumerate(WHO)], gold=(1,) if t > 3.4 else (), x0=164, w=456)
    card(fr, N(7), 86, 306, 74)
    cap(fr, "Most points after 3 rounds wins", "Collect points, but don't get stuck with the Jewel!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.6), (slide3, 6.6), (slide4, 6.6), (slide5, 5.6), (slide6, 5.4)]
if __name__ == "__main__":
    kit_cli("greater_fool", SLIDES)
