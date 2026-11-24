#!/usr/bin/env python3
"""Quick Rules carousel for Pageant."""
from tricks_kit import *

D = BASE + "images/pageant/"
COL = dict(E="emerald", C="crimson", V="violet", S="sapphire", R="rose", A="amber")
HEARTS = dict(C=(214, 60, 60), A=(240, 150, 30), E=(50, 170, 90), S=(60, 120, 220), V=(140, 80, 220), R=(235, 90, 160))
P = lambda c: art(D + COL[c[0]] + "_" + c[1:] + ".png", 240)
WALL = art(D + "wallpaper.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
LINE = ["E6", "C1", "V8", "S9", "R4", "A2", "A10"]
LX = [70 + 72 * i for i in range(8)]


def collects(line, played):
    n = int(played[1:])
    return [c for c in line[:max(0, len(line) - n)] if c[0] == played[0] or int(c[1:]) <= n]


assert collects(LINE[:6], "A10") == [] and collects(LINE, "S3") == ["C1", "S9"]


def base(fr):
    table(fr, WALL, dark=0.35)


def slide1(t):
    fr = Frame()
    base(fr)
    seats(fr, [("Sam", "5 cards" if t < 1.6 or t > 4.6 else "4 cards")] + [(w, "5 cards") for w in WHO[1:]], active=0)
    for i, c in enumerate(LINE[:6]):
        card(fr, P(c), LX[i] + 36, 76, 62)
    hand_ = ["A10", "C5", "E8", "V3", "R0"]
    for i, c in enumerate(hand_):
        if i == 0 and t >= 1.6:
            continue
        up = i == 0 and t > 0.9
        card(fr, P(c), 200 + 60 * i, 190 - (8 if up else 0), 48, glow=GOLD if up else None)
    if t >= 1.6:
        x, y = fly(t, 1.6, (200, 182), (LX[6] + 36, 76), 0.6)
        card(fr, P("A10"), x, y, lerp(48, 62, ease((t - 1.6) / 0.6)))
    pill(fr, "A 10 keeps the last 10 in line safe", GOLD, 320, 138, window(t, 2.5, 4.2), 16)
    if t >= 4.2:
        card(fr, P("S1"), *fly(t, 4.2, (540, 190), (200, 190), 0.5), 48)
    pill(fr, "Draw", WHITE, 200, 232, window(t, 4.6, 9), 13)
    cap(fr, "Add a contestant to the line", "Then draw back up to 5. Anyone you collect costs you points!")
    return fr


def slide2(t):
    fr = Frame()
    base(fr)
    seats(fr, [(w, "") for w in WHO], active=1, h=70)
    for i, c in enumerate(LINE):
        safe = i >= 4 and t > 2.0 + 0.4 * (6 - i)
        card(fr, P(c), LX[i], 108, 62, glow=GREEN if safe else None)
        if safe:
            pill(fr, str(7 - i), GREEN, LX[i], 172, (t - 2.0 - 0.4 * (6 - i)) / 0.25, 16)
    if t >= 0.6:
        card(fr, P("S3"), *fly(t, 0.6, (SX[1], 300), (LX[7], 108), 0.6), 62, glow=GOLD if t > 1.2 else None)
    pill(fr, "Priya plays a 3", WHITE, 130, 206, window(t, 0.6, 9), 16)
    pill(fr, "The last 3 are safe", GREEN, 430, 206, ease((t - 3.4) / 0.3), 17)
    cap(fr, "Your number keeps some safe", "A 3 protects the last 3 in line, a 5 the last 5, and so on.")
    return fr


def slide3(t):
    fr = Frame()
    base(fr)
    seats(fr, [(w, "") for w in WHO], active=1, h=70)
    lines = {0: (None, 1.0, "Stays"), 1: ("C1", 1.0, "3 or less"), 2: (None, 1.0, "Stays"), 3: ("S9", 1.9, "Same color")}
    gone = t >= 4.0
    for i, c in enumerate(LINE + ["S3"]):
        out = i in (1, 3)
        if out and gone:
            continue
        mark = out and t > lines[i][1]
        x = LX[i]
        if t > 4.7:                                 # close ranks
            left = [j for j in range(8) if j not in (1, 3)].index(i)
            x = lerp(LX[i], LX[left], ease((t - 4.7) / 0.5))
        card(fr, P(c), x, 108, 62, glow=RED if mark else GREEN if 4 <= i < 7 and not gone else GOLD if i == 7 and not gone else None,
             dim=0.45 if 4 <= i < 7 and not gone else 0)
    for i in (1, 3):
        pill(fr, lines[i][2], RED, LX[i], 180, 0 if gone else (t - lines[i][1]) / 0.25, 15)
        if gone and t < 4.6:
            card(fr, P(LINE[i]), *fly(t, 4.0, (LX[i], 108), (SX[1], 285), 0.6), 62)
    pill(fr, "Safe", GREEN, LX[5], 180, 0 if gone else 1, 15)
    pill(fr, "Priya takes 2 contestants", RED, 320, 206, ease((t - 4.7) / 0.3), 17)
    cap(fr, "The rest may join your troupe", "Same color as your card, or a number no higher than yours.")
    return fr


def dots(fr, cx, cy, letters, total=6):
    for j, c in enumerate("CAESVR"):
        on = c in letters
        fr.ellipse(cx - 50 + 20 * j, cy, 8, 8, HEARTS[c] if on else None, outline=HEARTS[c], width=2)


def slide4(t):
    fr = Frame()
    base(fr)
    done = t > 1.0
    seats(fr, [(w, "") for w in WHO], active=2 if t < 2.2 else 3 if t < 2.9 else 0 if t < 3.6 else 1 if t < 4.3 else None)
    sets = ["CESR" if t > 6.6 else "CES", "CSVR", "CAESVR" if done else "CAESV", "AER"]
    for i in range(4):
        dots(fr, SX[i], 320, sets[i])
    if 0.4 <= t < 1.0:
        card(fr, P("R4"), *fly(t, 0.4, (320, 108), (SX[2], 300), 0.6), 62)
    elif t < 0.4:
        card(fr, P("R4"), 320, 108, 62, glow=RED)
    pill(fr, "Alex has all 6 colors!", GOLD, 320, 108, window(t, 1.0, 2.4), 22)
    pill(fr, "One last turn each, no drawing", WHITE, 320, 108, window(t, 2.4, 4.5), 20)
    if t > 4.5:
        hand_ = ["V7", "A9", "S2", "R1"]
        for i, c in enumerate(hand_):
            x, y = 170 + 100 * i, 106
            if i < 2 and t > 5.6:
                x, y = fly(t, 5.6, (x, y), (x, -90), 0.5)
            elif i >= 2 and t > 6.3:
                x, y = fly(t, 6.3, (x, y), (SX[0] - 88 + 56 * i, 200), 0.5)
            card(fr, P(c), x, y, lerp(70, 48, ease((t - 6.3) / 0.5)) if i >= 2 else 70, glow=RED if i < 2 and t > 5.0 else None, scale=back((t - 4.5) / 0.3))
        pill(fr, "Discard 2", RED, 220, 190, window(t, 4.9, 5.7), 16)
        pill(fr, "The other 2 join Sam's troupe", WHITE, 430, 190, window(t, 5.7, 9), 16)
    cap(fr, "All 6 colors? Last turns!", "Or when the pile runs out. Then discard 2, and the rest count.")
    return fr


TROUPE = ["R9", "R7", "R4", "V5", "E2"]


def slide5(t):
    fr = Frame()
    base(fr)
    confetti(fr, t, 4.6)
    n = max(0, min(3, int((t - 1.6) / 0.6) + 1)) if t > 1.6 else 0
    vals = [int(c[1:]) for c in TROUPE]
    tot = sum(1 if i < n else v for i, v in enumerate(vals))
    assert sum(vals) == 27 and 3 + 5 + 2 == 10
    seats(fr, [("Sam", "14 pts"), ("Priya", "17 pts"), ("Alex", "21 pts"), ("Maya", f"{tot} pts")], gold=(3,) if t > 4.4 else ())
    for i, c in enumerate(TROUPE):
        x = 130 + 95 * i
        card(fr, P(c), x, 96, 76, dim=0.6 if i < n else 0)
        pill(fr, "1" if i < n else c[1:], GREEN if i < n else WHITE, x, 170, 1, 17)
    pill(fr, "Maya has the most Rose: 1 point each", GREEN, 320, 216, ease((t - 1.0) / 0.3), 17)
    cap(fr, "Fewest points wins!", "But cards in a color you have the most of cost just 1.")
    return fr


SLIDES = [(slide1, 5.8), (slide2, 5.4), (slide3, 6.4), (slide4, 7.6), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("pageant", SLIDES)
