#!/usr/bin/env python3
"""Quick Rules carousel for Coalition."""
from tricks_kit import *

WALL = art(BASE + "feudal_wxfexb.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]
SX = seat_x(5)
RED_, YEL, ORA = (204, 0, 0), (255, 242, 110), (255, 153, 0)      # 5 players use cards 1-44 (8 each)


def N(n):
    return art(BASE + f"images/coalition/{n}.png", 240)


def suit(n):
    return (n - 1) // 11


def winner(ns):
    """Coalition's rule: most-played suit that isn't canceled, then highest card."""
    cancel = {suit(n) for n in ns if n % 11 == 0 or n == 84}
    live = [n for n in ns if suit(n) not in cancel] or ns
    top = max(sum(suit(m) == suit(n) for m in live) for n in live)
    return max(n for n in live if sum(suit(m) == suit(n) for m in live) == top)


A = [(0.5, 0, 14), (1.1, 1, 18), (1.7, 2, 20), (2.3, 3, 37), (2.9, 4, 41)]      # Sam leads, Alex wins
B = [(0.5, 3, 26), (1.1, 4, 30), (1.7, 0, 9), (2.3, 1, 4), (2.9, 2, 42)]       # Maya leads, Leo wins
D = [(0.5, 2, 13), (1.1, 3, 36), (1.7, 4, 16), (2.3, 0, 22), (3.3, 1, 40)]      # Alex leads, Priya wins
for plays, w in ((A, 20), (B, 30), (D, 40)):
    assert winner([p[2] for p in plays]) == w and seats_around(plays, 5)


def names(fr, active=None, big=None, **kw):
    seats(fr, [(w, "" if big is None else big[i], "" if big is None else "points") for i, w in enumerate(WHO)],
          active=active, **kw)


def slide1(t):
    """Sam led red, Maya added yellow. Leo holds both, so white and orange are out."""
    fr = Frame()
    table(fr, WALL, h=176)
    for i, n in enumerate([14, 18, 20, 37]):
        card(fr, N(n), SX[i], 84, 76)
    names(fr, active=4 if t < 3.6 else None, y=200, h=44)
    fr.rrect(20, 254, 600, 108, 12, (40, 45, 57))
    fr.text(86, 308, "Leo's hand", font("Bold", 17), SUBTEXT)
    for j, n in enumerate([16, 35, 41, 8, 30]):
        if n == 41 and t >= 3.0:
            continue
        legal = n in (16, 35, 41)
        card(fr, N(n), 194 + j * 88, 310 - (5 if legal and t > 1.2 else 0), 68, dim=0.0 if legal or t < 1.2 else 0.65,
             glow=GOLD if n == 41 and t > 2.3 else None)
    pill(fr, "Leo has red and yellow", WHITE, 320, 166, window(t, 0.9, 2.2), 17)
    pill(fr, "Leo can't play white or orange", WHITE, 320, 166, window(t, 2.2, 4.4), 17)
    if t >= 3.0:
        x, y = fly(t, 3.0, (194 + 2 * 88, 305), (SX[4], 84), 0.5)
        card(fr, N(41), x, y, lerp(68, 76, ease((t - 3.0) / 0.5)))
    cap(fr, "Match a suit on the table", "If you have any suit already in the trick, you must play one.")
    return fr


def counts(fr, rows, k, y=212):
    """[(label, fill)] pills in a row: how many of each suit."""
    for j, (s, c) in enumerate(rows):
        pill(fr, s, c, 320 + (j - (len(rows) - 1) / 2) * 120, y, k, 17)


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    trick(fr, t, A, N, 5, 2, 4.4, w=80, y=106)
    counts(fr, [("3 red", RED_), ("2 yellow", YEL)], window(t, 3.6, 6.2, 0.3))
    pill(fr, "Alex picks Maya to lead next", WHITE, 320, 212, ease((t - 6.2) / 0.3), 17)
    up = t >= 5.0
    names(fr, turn(t, A), [10, 0, 20 if up else 10, 10, 0],
          badges={2: ("+10", RED, ease((t - 5.0) / 0.3))} if up else None)
    cap(fr, "Most-played suit, highest card", "Red won 3 to 2, so Alex's 20 takes the trick. That's bad!")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    trick(fr, t, B, N, 5, 4, 4.4, w=80, y=106)
    counts(fr, [("2 orange", ORA), ("2 white", WHITE), ("1 yellow", YEL)], ease((t - 3.6) / 0.3))
    up = t >= 5.0
    names(fr, turn(t, B), [10, 0, 20, 10, 10 if up else 0],
          badges={4: ("+10", RED, ease((t - 5.0) / 0.3))} if up else None)
    cap(fr, "Tied suits? Highest card wins", "Only the tied suits count, so Leo's 30 beats Alex's lone 42.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    trick(fr, t, D, N, 5, 1, 5.0, w=80, y=106)
    if t >= 3.0:                                    # every red card is knocked out
        for i, n in ((2, 13), (4, 16), (0, 22)):
            card(fr, N(n), SX[i], 106, 80, dim=0.6 * ease((t - 3.0) / 0.4) if n != 22 else 0,
                 glow=RED if n == 22 else None)
    pill(fr, "22 cancels red!", RED, 320, 212, window(t, 2.9, 4.3), 20)
    pill(fr, "Yellow is the most-played suit left", YEL, 320, 212, ease((t - 4.4) / 0.3), 18)
    up = t >= 5.5
    names(fr, turn(t, D), [10, 10 if up else 0, 20, 10, 10],
          badges={1: ("+10", RED, ease((t - 5.5) / 0.3))} if up else None)
    cap(fr, "CANCEL cards knock out a suit", "Each suit's highest card means that suit can't win the trick.")
    return fr


ROUNDS = [[20, 10, 20, 10, 20], [20, 20, 10, 10, 20], [10, 20, 30, 10, 10]]
TOTAL = [sum(r[i] for r in ROUNDS) for i in range(5)]
assert all(sum(r) == 80 for r in ROUNDS) and min(TOTAL) == TOTAL[3] == 30


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.7)
    for j, r in enumerate(ROUNDS):
        y, k = 66 + j * 66, ease((t - 0.4 - 1.2 * j) / 0.3)
        if k <= 0:
            continue
        fr.rrect(30, y - 30, 580, 60, 10, (28, 34, 44))
        fr.text(320, y - 17, f"Round {j + 1}", font("Bold", 14), SUBTEXT)
        for i, v in enumerate(r):
            fr.text(SX[i], y + 8, f"+{v}", font("Black", 24), mix((28, 34, 44), (255, 170, 160), k))
    n = min(3, max(0, int((t - 0.6) / 1.2) + 1)) if t >= 0.6 else 0
    names(fr, None, [sum(r[i] for r in ROUNDS[:n]) for i in range(5)], gold=(3,) if t >= 4.2 else ())
    pill(fr, "Maya wins!", GOLD, SX[3], 244, ease((t - 4.4) / 0.3), 20)
    cap(fr, "Fewest points wins", "10 points a trick. Classic mode adds up 3 rounds; Brawl, just 1.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 7.6), (slide3, 6.4), (slide4, 7.0), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("coalition", SLIDES)
