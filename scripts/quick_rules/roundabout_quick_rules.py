#!/usr/bin/env python3
"""Quick Rules carousel for Roundabout (4 players, 9 tricks)."""
from tricks_kit import *

WALL = art(BASE + "images/roundabout/roundabout.jpg", 700)
BID = lambda b: art(BASE + f"images/roundabout/bids/bid_{b}.png", 240)
R = lambda s, n: art(BASE + f"images/roundabout/cards/{s}_{n}.png", 240)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
RED_ = (218, 48, 38)
BIDS = ["2_3", "3", "1_2", "1"]
T1 = [(0.5, 0, "green", 6), (1.2, 1, "green", 9), (2.4, 2, "red", 2), (3.4, 3, "green", 3)]
assert won_by(T1, "red", rank=int) == 2 and seats_around(T1)
WON = [2, 3, 3, 1]


def points(bid, won):
    """The live game: hit a hard bid 4, a soft bid 2, else minus the miss. Bids also count +4."""
    ns = [int(x) for x in bid.split("_")]
    ok = [n + d for n in ns for d in (0, 4)]
    return (4 if len(ns) == 1 else 2) if won in ok else -min(abs(won - n) for n in ok)


PTS = [points(b, w) for b, w in zip(BIDS, WON)]
assert sum(WON) == 9 and PTS == [2, 4, -1, 4]


def names(fr, big=("",) * 4, small=None, **kw):
    seats(fr, [(w, b, small(b) if small else "") for w, b in zip(WHO, big)], **kw)


def tricks(b):
    return "trick" if b == 1 else "tricks"


def slide1(t):
    """The seven bid cards; a hard 3 covers 3 or 7, a soft 2-3 covers 2, 3, 6 or 7."""
    fr = Frame()
    table(fr, WALL, h=346, dark=0.6)
    all_ = ["1", "2", "3", "4", "1_2", "2_3", "3_4"]
    first = t < 2.8
    for j, b in enumerate(all_):
        on = b == ("3" if first else "2_3") and t > 0.9
        card(fr, BID(b), 74 + j * 82, 96 - (8 if on else 0), 74, glow=GOLD if on else None,
             dim=0.35 if t > 0.9 and not on else 0)
    for k, b, head, sub in ((window(t, 0.9, 2.8), "3", "Hard bid", "3 tricks, or 7"),
                            (ease((t - 2.8) / 0.3), "2_3", "Soft bid", "2 or 3 tricks, or 6 or 7")):
        if k > 0.05:
            card(fr, BID(b), 190, 254, 112, scale=back(k))
            fr.text(420, 226, head, font("Black", 30), GOLD)
            fr.text(420, 270, sub, font("Bold", 22), WHITE)
    cap(fr, "Bid how many tricks you'll win", "The small red numbers count too: they're your bid plus 4.")
    return fr


def slide2(t):
    """Each number can be bid twice: 2-3, then 3, then 1-2, so Maya has 1 or 4 left."""
    fr = Frame()
    table(fr, WALL, dark=0.6)
    used = []
    n = sum(t >= 0.5 + 1.1 * i for i in range(4))
    names(fr, active=n if n < 4 else None, h=60)
    for i, b in enumerate(BIDS):
        t0 = 0.5 + 1.1 * i
        if t >= t0 + 0.4:
            used += [int(x) for x in b.split("_")]
        if t >= t0:
            x, y = fly(t, t0, (SX[i], 300), (SX[i], 168), 0.45)
            card(fr, BID(b), x, y, 92)
    for j in range(8):
        n = j // 2 + 1
        x, gone = 92 + j * 65, used.count(n) > j % 2
        fr.rrect(x - 24, 30, 48, 48, 12, (40, 44, 52) if gone else WHITE)
        fr.text(x, 54, str(n), font("Black", 26), (92, 98, 110) if gone else INK)
        if gone:
            fr.d.line([(S(x - 16), S(68)), (S(x + 16), S(40))], fill=RED, width=S(4))
    cap(fr, "Each number can be bid twice", "You can only bid if every number on your card is still left.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, dark=0.6)
    trick(fr, t, T1, R, 4, 2, 4.2, w=84, y=110)
    pill(fr, "Green was led", WHITE, 320, 212, window(t, 0.9, 2.0), 16)
    pill(fr, "Alex has no green...", WHITE, 320, 212, window(t, 2.0, 4.0), 16)
    pill(fr, "Red is trump!", RED_, 320, 212, ease((t - 4.2) / 0.3), 18)
    up = t >= 4.6
    names(fr, (0, 0, int(up), 0), tricks, active=turn(t, T1), gold=(2,) if up else ())
    cap(fr, "Follow suit if you can", "The highest card of the led suit wins, unless a red is played.")
    return fr


def slide4(t):
    """Alex's red 2 won, and he takes Priya's green 9 into his hand."""
    fr = Frame()
    table(fr, WALL, dark=0.6)
    taken = t >= 2.0
    for _, i, s, n in T1:
        if i == 1 and taken:
            continue
        card(fr, R(s, n), SX[i], 110, 84, glow=GOLD if i == 2 and not taken else None,
             dim=0.55 * ease((t - 2.2) / 0.4) if taken else 0)
    pill(fr, "Alex won and picks one", WHITE, 320, 212, window(t, 0.4, 2.2), 16)
    got = t >= 2.8
    names(fr, ("8 cards", "8 cards", "9 cards" if got else "8 cards", "8 cards"), active=2 if t < 2.0 else None)
    if taken:
        k = ease((t - 2.0) / 0.7)
        x, y = fly(t, 2.0, (SX[1], 110), (SX[2], 226), 0.7, arc=30)
        if got:
            y = 226
        card(fr, R("green", 9), x, y, lerp(84, 44, k), glow=GOLD)
        pill(fr, "+1", GREEN, SX[2] + 48, 276, ease((t - 2.8) / 0.3), 15)
    Glide(ALEX, (W + 60, 60), [(1.7, (SX[1] + 10, 120))], (W + 60, 60), 3.0).draw(fr, t)
    cap(fr, "Won the trick? Take a card", "Keep one of the other cards played. It goes into your hand!")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.6)
    n = sum(t >= 0.8 + 1.0 * i for i in range(4))
    labels = ["Hard bid hit", "Soft bid hit", "Missed"]
    for i, b in enumerate(BIDS):
        t0 = 0.8 + 1.0 * i
        hit = PTS[i] > 0
        card(fr, BID(b), SX[i], 94, 92, glow=(GREEN if hit else RED) if t >= t0 else None)
        lab = "Missed by 1" if not hit else "Hard bid hit" if PTS[i] == 4 else "Soft bid hit"
        pill(fr, lab, GREEN if hit else RED, SX[i], 184, ease((t - t0) / 0.3), 14)
        pill(fr, f"{PTS[i]:+d}", GREEN if hit else RED, SX[i], 220, ease((t - t0 - 0.2) / 0.3), 18)
    names(fr, WON, tricks, active=n if n < 4 else None, gold=())
    cap(fr, "Hit your bid to score", "Hard bid: 4. Soft bid: 2. Each trick you're off: -1. Most points wins!")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 6.2), (slide3, 6.2), (slide4, 4.8), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("roundabout", SLIDES)
