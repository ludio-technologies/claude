#!/usr/bin/env python3
"""Quick Rules carousel for Pecking Order. Slides 1-3 are one trick (Sam leads, Maya's
47 is second-highest and she takes the 7 spot); slide 4 is a later one that bumps her."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
C = lambda n: art(BASE + f"images/pecking_order/{n}.png")
BACK = art(BASE + "v1694482260/pirate_cardback_cii39m.png")
FARM, WOOD = art(BASE + "farm_hxbism.jpg", 700), art(BASE + "wood_qbegm0.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SEAT = [(20 + i * 152.5 + 71, 300) for i in range(4)]
SLOTS = [(125, 122), (255, 122), (385, 122), (515, 122)]
VALS = [10, 8, 7, 6, 5, 3, 2, 1, -3]
BX = [320 + (j - 4) * 64 for j in range(9)]
BY = 150
PLAYS = [(0.5, 0, 41), (1.2, 1, 12), (1.9, 2, 58), (2.6, 3, 47)]


def board(fr, label=None):
    table(fr, WOOD, dark=0.35)
    for x, v in zip(BX, VALS):
        fr.rrect(x - 28, BY - 37, 56, 74, 8, (74, 52, 36))
        pill(fr, str(v) if v > 0 else str(v), RED if v < 0 else GOLD, x, BY - 58, 1, 16)
    if label:
        fr.text(320, 44, label, font("Black", 20), WHITE)


def placed(fr, n, who, x, y=BY, glow=None, tag=True):
    card(fr, C(n), x, y, 54, glow=glow)
    if tag:
        fr.rrect(x - 27, y + 41, 54, 20, 10, NAMES[who])
        fr.text(x, y + 51, who, font("Bold", 12), WHITE)


def slide1(t):
    fr = Frame()
    table(fr, FARM, dark=0.5)
    hd = [14, 41, 63]
    picked = t > 1.6
    for j, n in enumerate(hd):
        x = 250 + 105 * j
        if j == 1 and t > 2.0:
            px, py = fly(t, 2.0, (x, 112), (x, -90), 0.5)
            card(fr, C(n), px, py, 92)
        else:
            card(fr, C(n), x, 122 - (10 if j == 1 and picked else 0), 92, scale=back((t - 0.1 * j) / 0.3),
                 glow=GOLD if j == 1 and picked else None)
    pile(fr, BACK, 110, 112, 92)
    fr.text(110, 182, f"Sam's pile: {5 if t < 2.8 else 4}", font("Black", 16), WHITE)
    if t >= 2.8:
        x, y = fly(t, 2.8, (110, 112), (355, 122), 0.5)
        sq, front = flip_at(t, 2.95, 0.3)
        card(fr, C(29) if front else BACK, x, y, 92, 119 if front else None, flip=sq)
    pill(fr, "Play one", WHITE, 355, 216, window(t, 0.8, 2.2), 16)
    pill(fr, "then draw a new one", WHITE, 355, 216, ease((t - 3.2) / 0.3), 16)
    seats(fr, [(w, 8 if not (w == "Sam" and t > 2.0) else 7, "cards to play") for w in WHO], active=0 if t < 3.6 else 1)
    Glide(SAM, (-140, 300), [(1.6, (365, 135))], (-140, 300), 2.5).draw(fr, t)
    fr.caption("Play 1 of the 3 cards you can see", "You get 10 cards each round, and they're numbered 1 to 66.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, FARM, dark=0.5)
    nxt = [i for pt, i, _ in PLAYS if t < pt]
    seats(fr, [(w, "") for w in WHO], active=nxt[0] if nxt else None, gold=(3,) if t > 4.6 else (), h=70)
    for pt, i, n in PLAYS:
        if t >= pt:
            x, y = fly(t, pt, SEAT[i], SLOTS[i])
            card(fr, C(n), x, y, 84, glow=GOLD if i == 3 and t > 4.2 else None, dim=0.5 if t > 4.2 and i != 3 else 0)
    pill(fr, "Highest", RED, SLOTS[2][0], 214, ease((t - 3.4) / 0.3), 16)
    pill(fr, "2nd-highest wins!", GOLD, SLOTS[3][0], 214, ease((t - 4.2) / 0.3), 16)
    fr.caption("The second-highest card wins", "Play goes around the table. The winner leads the next trick.")
    return fr


def scores(fr, vals, badges=None, active=None, gold=()):
    seats(fr, list(zip(WHO, vals)), active=active, gold=gold, badges=badges)


def slide3(t):
    fr = Frame()
    board(fr, "Maya won with the 47")
    placed(fr, 30, "Sam", BX[1])
    placed(fr, 33, "Priya", BX[3])
    if t < 2.0:
        x, y = SEAT[3][0] + 41, 310
    else:
        x, y = fly(t, 2.0, (SEAT[3][0] + 41, 310), (BX[2], BY), 0.6)
    up = t > 2.8
    scores(fr, [8, 6, 0, 7 if up else 0], {3: ("+7", GREEN, window(t, 2.8, 5.4))} if up else None, active=3)
    placed(fr, 47, "Maya", x, y, glow=GOLD if t > 2.6 else None, tag=t > 2.6)
    Glide(MAYA, (-140, 300), [(1.8, (BX[2] + 8, BY + 10))], (-140, 120), 2.9).draw(fr, t)
    fr.caption("Put your winning card on the board", "Choose any spot. You score the number of points it shows.")
    return fr


def slide4(t):
    """Sam's 52 takes the 7 spot: 47 drops to 6 (-2), 33 drops to 5 (-2)."""
    fr = Frame()
    a, b, c = 0.8, 1.9, 3.2
    board(fr, "Sam won a trick with the 52")
    placed(fr, 30, "Sam", BX[1])
    x33 = fly(t, c, (BX[3], BY), (BX[4], BY), 0.5, 26)
    x47 = fly(t, b, (BX[2], BY), (BX[3], BY), 0.5, 26)
    placed(fr, 33, "Priya", *x33, glow=RED if c - 0.2 < t < c + 0.8 else None)
    placed(fr, 47, "Maya", *x47, glow=RED if b - 0.2 < t < b + 0.8 else None)
    p = fly(t, a, (SEAT[0][0] + 41, 310), (BX[2], BY), 0.6)
    s1, s2, s3 = t > a + 0.7, t > b + 0.6, t > c + 0.6
    bd = {}
    for i, on, s, col, t0 in ((0, s1, "+7", GREEN, a + 0.7), (3, s2, "-2", RED, b + 0.6), (1, s3, "-2", RED, c + 0.6)):
        if on:
            bd[i] = (s, col, window(t, t0, 6.4))
    scores(fr, [15 if s1 else 8, 4 if s3 else 6, 0, 5 if s2 else 7], bd or None, active=0)
    placed(fr, 52, "Sam", *p, glow=GOLD if t < b else None, tag=s1)
    fr.caption("Knock lower cards down a spot!", "Getting knocked costs 1 point, plus the drop to the next spot.")
    return fr


def slide5(t):
    fr = Frame()
    end = t > 3.6
    board(fr, "The round is over" if not end else "After 3 rounds")
    cards = [(61, "Sam"), (55, "Priya"), (51, "Maya"), (49, "Priya"), (46, "Sam"), (44, "Maya"), (38, "Maya"), (34, "Sam"), (28, "Maya")]
    for j, (n, w) in enumerate(cards):
        if t > 0.1 * j and not end:
            placed(fr, n, w, BX[j])
    if not end and t > 0.9:
        placed(fr, 21, "Maya", BX[8], BY + 24)
    up = t > 2.1
    if not end:
        pill(fr, "Alex has no cards up there!", RED, SEAT[2][0] - 60, 228, window(t, 1.2, 3.6), 15)
        scores(fr, [14, 10, -10 if up else 0, 5], {2: ("-10", RED, window(t, 2.1, 3.6))} if up else None, active=None)
    else:
        pill(fr, "Most points wins!", GOLD, 320, BY, ease((t - 3.8) / 0.3), 26)
        scores(fr, [31, 38, 12, 22], gold=(1,) if t > 4.2 else ())
        confetti(fr, t, 4.2, h=230, n=36)
    fr.caption("No cards on the board? Lose 10!", "Add it all up. Most points after 3 rounds wins the game.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.8), (slide3, 5.4), (slide4, 6.4), (slide5, 6.6)]
if __name__ == "__main__":
    kit_cli("pecking_order", SLIDES)
