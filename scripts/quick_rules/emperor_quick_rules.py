#!/usr/bin/env python3
"""Quick Rules carousel for Emperor."""
from tricks_kit import *

E = BASE + "images/emperor/"
R = lambda n: art(E + (f"r{n}.png" if n != 13 else "jester.png"))
BACK, PASS, WALL = art(E + "cardback.png"), art(E + "pass.png"), art(E + "wallpaper.png", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
TITLES = ["Great Emperor", "Little Emperor", "Little Serf", "Great Serf"]
PASSED = (92, 150, 235)


def fan(fr, imgs, cx, cy, w=54, gap=37, scale=1.0, glow=None):
    for j, im in enumerate(imgs):
        card(fr, im, cx + (j - (len(imgs) - 1) / 2) * gap * scale, cy, w, scale=scale, glow=glow)


def slide1(t):
    """Four hands run down; the order out is next round's order."""
    fr = Frame()
    table(fr, WALL, dark=0.3)
    outs = {1: 1.6, 0: 2.6, 3: 3.6}             # seat: time it plays its last card
    last = 4.2
    n = []
    for i in range(4):
        end = outs.get(i, 9)
        n.append(max(0, min(5, math.ceil((end - t) / 0.4))) if i in outs else (4 if t < 1.0 else 3 if t < 2.0 else 2))
    rank = {1: 0, 0: 1, 3: 2, 2: 3}
    for i in range(4):
        for j in range(n[i]):
            card(fr, BACK, SX[i] + (j - (n[i] - 1) / 2) * 18, 122, 58, glow=(201, 162, 39))
        k = ease((t - outs.get(i, last) - 0.1) / 0.3)
        if n[i] == 0:
            pill(fr, "Out!", GREEN, SX[i], 70, ease((t - outs[i]) / 0.3), 20)
            pill(fr, ["1st", "2nd", "3rd", ""][rank[i]], GOLD, SX[i], 128, k, 26)
    seats(fr, [(w, f"{n[i]} cards", "") if t < outs.get(i, last) + 0.3 else (w, TITLES[rank[i]], "next round")
               for i, w in enumerate(WHO)], gold=(1,) if t > 4.2 else ())
    cap(fr, "Empty your hand first!", "First out is the Great Emperor. Last out is the Great Serf.")
    return fr


# (time, seat, rank) ; rank 0 = pass.  Three of a kind throughout.
P2 = [(0.5, 0, 9), (1.3, 1, 0), (2.1, 2, 6), (2.9, 3, 0), (3.5, 0, 0), (4.4, 1, 4), (5.2, 2, 0), (5.7, 3, 0), (6.2, 0, 0)]
assert all((b[1] - a[1]) % 4 == 1 for a, b in zip(P2, P2[1:]))
_live = [p[2] for p in P2 if p[2]]
assert _live == sorted(_live, reverse=True) and len(set(_live)) == len(_live)


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.3)
    won = t > 6.8
    for pt, i, r in P2:
        if r and t >= pt:
            x, y = fly(t, pt, (SX[i], 300), (SX[i], 122), 0.4)
            fan(fr, [R(r)] * 3, x, y, glow=GOLD if won and i == 1 and r == 4 else None)
    for i in range(4):
        done = [p for p in P2 if p[1] == i and p[0] <= t]
        if done and not done[-1][2] and not won:
            pill(fr, "Passed", PASSED, SX[i], 190, ease((t - done[-1][0]) / 0.25), 15)
    pill(fr, "Back in!", GREEN, SX[1], 190, window(t, 4.5, 6.6), 15)
    pill(fr, "Everyone passed: Priya leads next", GOLD, 320, 218, ease((t - 6.8) / 0.3), 17)
    nxt = [p[1] for p in P2 if t < p[0]]
    seats(fr, [(w, "") for w in WHO], active=nxt[0] if nxt else 1, h=70)
    cap(fr, "Beat it with lower cards", "Play the same number of cards, all of a lower rank, or pass.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, dark=0.3)
    fr.rrect(20, 256, 600, 100, 12, PANEL)
    fan(fr, [R(8)] * 3, 140, 122, 84, 48, scale=back(t / 0.4))
    fr.text(140, 206, "Three 8s", font("Bold", 17), WHITE)
    x, y = fly(t, 1.0, (405, 306), (405, 122), 0.45)
    fan(fr, [R(5)] * 2, x, y, lerp(60, 84, ease((t - 1.0) / 0.45)), 50)
    jx, jy = fly(t, 1.9, (510, 306), (510, 122), 0.5)
    card(fr, R(13), jx, jy, lerp(60, 84, ease((t - 1.9) / 0.5)), glow=GOLD if 2.4 < t < 4.4 else None)
    if t > 1.4:
        fr.text(440, 206, "Two 5s + a Jester = three 5s" if t > 2.4 else "Two 5s", font("Bold", 17), WHITE)
    pill(fr, "Beaten by", GREEN, 284, 122, ease((t - 2.9) / 0.3), 14)
    k = ease((t - 4.4) / 0.3)
    if k > 0.02:
        card(fr, R(13), 120, 306, 62, scale=back(k))
        fr.text(180, 306, "Played alone, a Jester is 13: the worst card", font("Bold", 19), WHITE, "lm")
    elif t < 4.3:
        fr.text(200, 306, "2 Jesters in the deck", font("Bold", 18), SUBTEXT)
    cap(fr, "Jesters are wild", "Add one to your cards to make up the number you need.")
    return fr


def slide4(t):
    """Great Serf -> Great Emperor (two best), Little Serf -> Little Emperor (best)."""
    fr = Frame()
    table(fr, WALL, dark=0.3, h=250)
    up = [(3, 0, 2, -31, 0.9), (3, 0, 3, 31, 0.9), (2, 1, 4, 0, 1.2)]     # serf, emperor, rank, dx, time
    down = [(0, 3, 12, -31, 3.4), (0, 3, 11, 31, 3.4), (1, 2, 12, 0, 3.7)]
    for a, b, r, dx, pt in up + down:
        o = window(t, 0.2, 2.9) if (a, b, r, dx, pt) in up else ease((t - 2.9) / 0.3)
        if o > 0.05:
            x, y = fly(t, pt, (SX[a] + dx, 150), (SX[b] + dx, 150), 0.9, arc=52 if abs(a - b) == 3 else 10)
            card(fr, R(r), x, y, 58, scale=o)
    pill(fr, "Serfs pay their best cards", RED, 320, 40, window(t, 0.2, 2.9), 18)
    pill(fr, "Emperors send back 2 and 1 of their choice", GOLD, 320, 40, ease((t - 3.0) / 0.3), 18)
    seats(fr, [(w, TITLES[i]) for i, w in enumerate(WHO)], y=272, h=86)
    cap(fr, "The bottom pays taxes", "The Great Serf gives up 2 best cards. The Little Serf, 1.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.3, h=200)
    for j in range(2):
        card(fr, R(13), 274 + 92 * j, 112, 78, scale=back((t - 0.2 - 0.25 * j) / 0.4), glow=GOLD if t > 1.0 else None)
    pill(fr, "Dealt both Jesters?", WHITE, 320, 36, window(t, 0.5, 3.3), 17)
    pill(fr, "Revolution: no taxes this round!", GOLD, 320, 190, window(t, 1.7, 3.4), 18)
    pill(fr, "GREATER REVOLUTION!", RED, 320, 190, ease((t - 3.5) / 0.3), 19)
    pill(fr, "Great Serf has both", WHITE, 320, 36, ease((t - 3.5) / 0.3), 17)
    k = ease((t - 4.1) / 1.0)
    sw = 142.5
    for i in range(4):
        fr.rrect(SX[i] - sw / 2, 224, sw, 108, 12, PANEL, outline=GOLD if i == 0 and t > 5.1 else None, width=3)
        fr.text(SX[i], 314, TITLES[i], font("Bold", 16), GOLD if i == 0 else WHITE)
    for i in range(4):
        x = lerp(SX[i], SX[3 - i], k)
        y = 264 + (-20 if i < 2 else 20) * math.sin(math.pi * k)
        f = font("Bold", 17)
        tw = fr.textw(WHO[i], f) + 26
        fr.rrect(x - tw / 2, y - 16, tw, 32, 16, NAMES[WHO[i]])
        fr.text(x, y, WHO[i], f, WHITE)
    if t > 5.2:
        fr.text(320, 352, "Maya is now the Great Emperor!", font("Black", 18), GOLD)
    cap(fr, "Two Jesters: Revolution!", "If the Great Serf holds them, the whole table flips over.")
    return fr


def slide6(t):
    """Four players: 8 for first, then 3, 2, 1."""
    fr = Frame()
    table(fr, WALL, dark=0.3)
    order, pts, before = [1, 0, 3, 2], [8, 3, 2, 1], [10, 6, 8, 4]
    got = dict(zip(order, pts))
    place = {i: n for n, i in enumerate(order)}
    for i in range(4):
        n = place[i]
        s = 0.5 + 0.5 * n
        hgt = [118, 78, 58, 38][n]
        k = ease((t - s) / 0.5)
        fr.rrect(SX[i] - 46, 216 - hgt * k, 92, hgt * k + 4, 6, [GOLD, (205, 190, 225), (190, 160, 205), (160, 130, 180)][n])
        if k > 0.9:
            fr.text(SX[i], 216 - 17, ["1st", "2nd", "3rd", "4th"][n], font("Black", 20), INK)
        pill(fr, f"+{pts[n]}", GREEN, SX[i], 216 - hgt - 24, ease((t - s - 0.4) / 0.3), 22)
    up = t > 3.4
    tot = [before[i] + (got[i] if up else 0) for i in range(4)]
    best = max(range(4), key=lambda i: before[i] + got[i])
    seats(fr, [(w, tot[i], "points") for i, w in enumerate(WHO)], gold=(best,) if t > 4.4 else ())
    cap(fr, "First out scores double", "4 players: 8 for first, then 3, 2, 1. Highest total wins!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 8.2), (slide3, 6.2), (slide4, 5.8), (slide5, 6.8), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("emperor", SLIDES)
