#!/usr/bin/env python3
"""Quick Rules carousel for Stockings (4 players: cards 1-36, 56 points a round)."""
from tricks_kit import *

WALL = art(BASE + "christmas_wallpaper_wdobiu.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
PTS = dict(zip(range(1, 37), [0, 0, 1, 2, 1, 3, 1, 3, 1, 3, 1, 2, 1, 0, 5, 0, 1, 2, 1, 3, 1, 2, 1, 0, 5, 0, 1, 2, 1, 3, 1, 2, 1, 0, 5, 0]))
K = lambda n: art(BASE + f"images/stockings/{n}.png", 240)


def takes(plays):
    """(seat, points): direction set by the 2nd card; a wrong-way card takes it, else the extreme."""
    ns = [p[2] for p in plays]
    d = 1 if ns[1] > ns[0] else -1
    bad = [p for p in plays[2:] if d * (p[2] - ns[0]) < 0]
    w = min(bad, key=lambda p: d * p[2]) if bad else max(plays, key=lambda p: d * p[2])
    return w[1], sum(PTS[n] for n in ns)


T1 = [(0.5, 0, 17), (1.3, 1, 21), (2.8, 2, 28), (3.5, 3, 30)]
T2 = [(0.5, 3, 20), (1.3, 0, 12), (2.8, 1, 9), (3.5, 2, 6)]
T3 = [(0.4, 2, 13), (1.0, 3, 10), (3.4, 0, 16), (4.3, 1, 4)]
assert (takes(T1), takes(T2), takes(T3)) == ((3, 7), (2, 9), (0, 6))
assert all(seats_around(p) for p in (T1, T2, T3)) and sum(PTS.values()) == 56
S0, S1, S2, S3 = (0, 0, 0, 0), (0, 0, 0, 7), (0, 0, 9, 7), (6, 0, 9, 7)


def names(fr, big, **kw):
    seats(fr, [(w, b, "point" if b == 1 else "points") for w, b in zip(WHO, big)], **kw)


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.45, h=346)
    for j, (n, lab) in enumerate([(14, "0 points"), (3, "1 point"), (12, "2 points"), (20, "3 points"), (25, "5 points")]):
        t0 = 0.3 + 0.7 * j
        x = 88 + 116 * j
        card(fr, K(n), x, 150, 100, scale=back((t - t0) / 0.35))
        pill(fr, lab, GREEN if j == 0 else RED, x, 242, ease((t - t0 - 0.3) / 0.3), 16)
    pill(fr, "You can't lead a 5-pointer", WHITE, 320, 306, ease((t - 4.1) / 0.3), 18)
    cap(fr, "Don't collect stockings!", "Each stocking on a card is 1 point, and points are bad.")
    return fr


def trick_slide(t, plays, up, first, after, seat, rule, take):
    fr = Frame()
    table(fr, WALL, dark=0.45)
    names(fr, after if t >= 4.6 else first, active=turn(t, plays),
          badges={seat: (f"+{takes(plays)[1]}", RED, ease((t - 4.6) / 0.3))} if t >= 4.6 else None)
    trick(fr, t, plays, K, 4, seat, 4.2, w=84, y=106)
    pill(fr, rule, WHITE, 320, 208, window(t, 1.8, 4.1), 17)
    pill(fr, take, GOLD, 320, 208, ease((t - 4.2) / 0.3), 17)
    return fr


def slide2(t):
    fr = trick_slide(t, T1, True, S0, S1, 3, "Higher? Then everyone goes UP from 17", "The highest card takes it all")
    cap(fr, "The second card sets up or down", "Up: everyone after must beat the first card. Highest takes it.")
    return fr


def slide3(t):
    fr = trick_slide(t, T2, False, S1, S2, 2, "Lower? Then everyone goes DOWN from 20", "The lowest card takes it all")
    cap(fr, "Down works the other way", "Everyone after must go lower than the first card. Lowest takes it.")
    return fr


HAND = [16, 18, 25, 27, 29, 33, 34]


def slide4(t):
    """13 then 10 = down. Sam's cards are all above 13, so he takes the trick."""
    fr = Frame()
    table(fr, WALL, dark=0.45, h=176)
    up = t >= 5.2
    seats(fr, [(w, "") for w in WHO], active=turn(t, T3), y=198, h=42,
          badges={0: ("+6", RED, ease((t - 5.2) / 0.3))} if up else None)
    fr.rrect(20, 250, 600, 112, 12, (40, 45, 57))
    fr.text(84, 306, "Sam's hand", font("Bold", 16), SUBTEXT)
    for j, n in enumerate(HAND):
        if n == 16 and t >= 3.4:
            continue
        card(fr, K(n), 172 + j * 68, 306 - (4 if n == 16 and t > 2.8 else 0), 60, glow=GOLD if n == 16 and t > 2.8 else None)
    trick(fr, t, T3, K, 4, 0, 5.0, w=76, y=92, seat_y=240)
    pill(fr, "Down from 13, but Sam has nothing lower", WHITE, 320, 163, window(t, 1.5, 3.4), 16)
    pill(fr, "Can't follow, so Sam takes it", GOLD, 320, 163, ease((t - 5.0) / 0.3), 16)
    cap(fr, "Can't go that way? You take it", "If a few players can't follow, the one furthest off takes the trick.")
    return fr


STEPS = [(0, 7), (2, 8), (1, 3), (0, 6), (3, 5), (1, 5)]        # tricks 4-9
END = [S3[i] + sum(p for w, p in STEPS if w == i) for i in range(4)]
assert sum(END) == 56 and min(END) == END[1]


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.45)
    n = int(clamp01((t - 0.6) / 3.0) * 6 + 1e-6) if t < 3.6 else 6
    sc = [S3[i] + sum(p for w, p in STEPS[:n] if w == i) for i in range(4)]
    for j, m in enumerate((14, 3, 12, 20, 25)):
        card(fr, K(m), 120 + 100 * j, 106 - (12 if n < 6 and j == n % 5 else 0), 84)
    pill(fr, "Round over!" if n == 6 else f"Trick {n + 3} of 9", WHITE, 320, 208, 1, 19)
    last = STEPS[n - 1] if 0 < n and t < 4.0 else None
    names(fr, sc, gold=(1,) if t >= 4.2 else (), badges={last[0]: (f"+{last[1]}", RED, 1)} if last else None)
    pill(fr, "Fewest points!", GOLD, SX[1], 244, ease((t - 4.4) / 0.3), 17)
    cap(fr, "Fewest points wins", "Trick winners lead next. Play all 9 cards, then start a new round.")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 6.0), (slide3, 6.0), (slide4, 6.8), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("stockings", SLIDES)
