#!/usr/bin/env python3
"""Quick Rules carousel for Runner Up."""
from tricks_kit import *

U = BASE + "images/runner_up/"
WALL = art(BASE + "track_c6vhzi.jpg", 500)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)


def K(suit, n):
    return art(U + f"{suit}_{'n' if n < 0 else ''}{abs(n)}.png", 240)


def second(plays):
    """Seat with the second-highest lead-suit card (0 and 10 always match)."""
    led = next(p[2] for p in plays if p[2] != "wild")
    on = sorted((p for p in plays if p[2] in (led, "wild")), key=lambda p: -p[3])
    return on[1][1]


def kept(plays):
    led = next(p[2] for p in plays if p[2] != "wild")
    w = second(plays)
    return [p for p in plays if p[1] == w or p[2] not in (led, "wild")]


def ranks(fr, t, t0, order, labels, y=58):
    """Pop-in place labels above cards: [(seat, text, color)]."""
    for k, (i, s, c) in enumerate(labels):
        pill(fr, s, c, SX[i], y, ease((t - t0 - 0.5 * k) / 0.3), 16)


P1 = [(0.5, 0, "blue", 4), (1.2, 1, "blue", 9), (1.9, 2, "blue", 2), (2.6, 3, "blue", 7)]
P2 = [(0.5, 3, "red", 3), (1.2, 0, "red", 8), (1.9, 1, "green", 5), (2.6, 2, "red", 6)]
P3 = [(0.5, 2, "yellow", 5), (1.3, 3, "wild", 10), (2.1, 0, "yellow", 8), (2.8, 1, "yellow", 2)]
assert all(seats_around(p) for p in (P1, P2, P3))
assert (second(P1), second(P2), second(P3)) == (3, 2, 0)
# the winner of each trick leads the next one
assert P2[0][1] == 3 and P3[0][1] == 2


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    seats(fr, [(w, "") for w in WHO], active=turn(t, P1), gold=(3,) if t > 4.8 else (), h=70)
    trick(fr, t, P1, K, winner=3, win_t=4.2, w=78, y=132)
    pill(fr, "Highest", GRAY, SX[1], 52, ease((t - 3.4) / 0.3), 15)
    pill(fr, "2nd highest!", GOLD, SX[3], 52, ease((t - 4.2) / 0.3), 16)
    pill(fr, "Maya wins the trick", GOLD, 320, 222, ease((t - 4.8) / 0.3), 17)
    cap(fr, "Second place wins!", "Match the first card's color. The 2nd-highest takes the trick.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    ks = kept(P2)
    assert sorted((p[2], p[3]) for p in ks) == [("green", 5), ("red", 6)]
    total = sum(p[3] for p in ks)
    up = t > 5.4
    had = [0, 0, 0, 7]                        # Maya kept the blue 7 from the last trick
    seats(fr, [(w, had[i] + (total if up and i == 2 else 0), "points") for i, w in enumerate(WHO)],
          active=turn(t, P2) if t < 3.0 else None, gold=(2,) if up else ())
    for pt, i, s, n in P2:
        if t < pt:
            continue
        x, y = fly(t, pt, (SX[i], 300), (SX[i], 120), 0.45)
        keep = (pt, i, s, n) in ks
        if keep and t > 4.8:
            continue
        card(fr, K(s, n), x, y, 78, glow=GOLD if keep and t > 3.9 else None, dim=0.6 if not keep and t > 3.9 else 0)
    pill(fr, "Off-color", WHITE, SX[1], 190, window(t, 2.4, 4.6), 15)
    pill(fr, "2nd highest", GOLD, SX[2], 40, window(t, 3.4, 4.8), 15)

    if t > 4.8:
        for j, (pt, i, s, n) in enumerate(ks):
            x, y = fly(t, 4.8, (SX[i], 120), (SX[2] - 36 + 72 * j, 150), 0.5)
            card(fr, K(s, n), x, y, 66, glow=GOLD)
    pill(fr, f"6 + 5 = +{total}", GREEN, SX[2], 220, ease((t - 5.4) / 0.3), 18)
    cap(fr, "Keep your card and any strays", "The winner also takes every card that didn't match the color.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    seats(fr, [(w, "") for w in WHO], active=turn(t, P3), gold=(0,) if t > 4.8 else (), h=70)
    trick(fr, t, P3, K, winner=0, win_t=4.2, w=78, y=132)
    pill(fr, "Always fits", WHITE, SX[3], 52, window(t, 1.7, 3.4), 15)
    pill(fr, "Never wins", RED, SX[3], 52, ease((t - 3.5) / 0.3), 15)
    pill(fr, "2nd highest", GOLD, SX[0], 52, ease((t - 4.2) / 0.3), 16)
    pill(fr, "Sam wins: 10, then 8", GOLD, 320, 222, ease((t - 4.8) / 0.3), 17)
    cap(fr, "0 and 10 fit any color", "The 10 is always highest, so it can never come in second.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    fr.text(320, 40, "Alex's collected cards", font("Black", 20), WHITE)
    gone = ease((t - 2.8) / 0.4)
    cards = [("red", 6, 200), ("green", 5, 320)]
    for s, n, x in cards:
        if n == 6:
            if gone < 0.95:
                card(fr, K(s, n), x + 60 * 0, 136, 92, scale=1 - gone, glow=RED if t > 1.9 else None)
        else:
            card(fr, K(s, n), x, 136, 92)
    if t > 0.8 and gone < 0.95:
        x, y = fly(t, 0.8, (W + 80, 136), (440, 136), 0.6)
        card(fr, K("blue", 6), x, y, 92, scale=1 - gone, glow=RED if t > 1.9 else None)
    pill(fr, "Two 6s!", RED, 320, 222, window(t, 1.7, 3.2), 20)
    pill(fr, "They cancel out", GOLD, 320, 222, ease((t - 3.3) / 0.3), 20)
    tot = 11 if t < 1.4 else 17 if t < 3.2 else 5
    assert 6 + 5 == 11 and 11 + 6 == 17 and 17 - 12 == 5
    fr.rrect(20, 256, 600, 100, 12, PANEL)
    fr.text(320, 306, f"Alex: {tot} points", font("Black", 30), GOLD if t > 3.2 else WHITE)
    cap(fr, "Pairs annihilate", "Two cards with the same number both leave your collection.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    confetti(fr, t, 3.6, h=230)
    pts = [31, 24, 27, 12]
    assert max(p for p in pts if p <= 30) == 27
    y0, k = 238, 4.6
    for i, p in enumerate(pts):
        v = p * ease((t - 0.3 - 0.2 * i) / 1.0)
        over = p > 30 and t > 2.2
        fr.rrect(SX[i] - 46, y0 - v * k, 92, v * k, 8, RED if over else GREEN if i == 2 and t > 3.4 else NAMES[WHO[i]])
    y30 = y0 - 30 * k
    for j in range(38):
        fr.d.line([(S(34 + j * 15.2), S(y30)), (S(42 + j * 15.2), S(y30))], fill=WHITE, width=S(2))
    fr.text(54, y30 - 14, "30", font("Black", 18), WHITE)
    pill(fr, "Over!", RED, SX[0], 60, ease((t - 2.2) / 0.3), 18)
    pill(fr, "Highest of 30 or less", GOLD, SX[2], 60, ease((t - 3.4) / 0.3), 16)
    seats(fr, [(w, pts[i], "points") for i, w in enumerate(WHO)], gold=(2,) if t > 3.6 else ())
    cap(fr, "Don't go over 30", "Over 30 ends the game after that round. Highest at 30 or less wins!")
    return fr


SLIDES = [(slide1, 6.2), (slide2, 6.8), (slide3, 6.2), (slide4, 5.4), (slide5, 5.6)]
if __name__ == "__main__":
    kit_cli("runner_up", SLIDES)
