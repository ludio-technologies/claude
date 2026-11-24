#!/usr/bin/env python3
"""Quick Rules carousel for Emeralds."""
from tricks_kit import *

WALL = art(BASE + "green_wallpaper_xr6ivy.png", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
COL = {"emerald": (112, 200, 75), "ruby": (255, 92, 92), "topaz": (255, 217, 102), "sapphire": (122, 184, 250)}


def G(s, r):
    return art(BASE + f"images/emeralds/{s}-{r:02d}.png", 260)


P1 = [(0.5, 0, "emerald", 6), (1.1, 1, "emerald", 9), (1.7, 2, "emerald", 3), (2.3, 3, "emerald", 2)]
P3 = [(0.4, 1, "ruby", 5), (0.95, 2, "ruby", 8), (1.5, 3, "sapphire", 4), (2.05, 0, "ruby", 2)]
P4 = [(0.3, 2, "topaz", 7), (0.75, 3, "topaz", 3), (1.2, 0, "topaz", 10), (1.65, 1, "topaz", 1)]
P5 = [(0.4, 0, "sapphire", 9), (0.95, 1, "sapphire", 6), (1.5, 2, "sapphire", 1), (2.05, 3, "sapphire", 8)]
S0, S1, S3, S4, S5 = [0, 0, 0, 0], [0, 20, 0, 0], [0, 20, 10, 5], [15, 5, 10, 5], [20, 5, 10, 5]
PLAYS = [P1, P3, P4, P5]
WINS = [won_by(p, None, int) for p in PLAYS]
assert WINS == [1, 2, 0, 0]
assert all(seats_around(p) for p in PLAYS)
assert [p[0][1] for p in PLAYS[1:]] == WINS[:-1]          # each winner leads the next trick
assert len({(c[2], c[3]) for p in PLAYS for c in p}) == 16 and max(c[3] for p in PLAYS for c in p) <= 10
# scores follow from the suit powers: won-trick suit plus off-suit plays
assert S1 == [0, 20, 0, 0] and S3 == [0, 20, 10, 0 + 5] and S4 == [0 + 15, 20 - 15, 10, 5] and S5[0] == S4[0] + 5


def slide_trick(fr, t, plays, before, after, wt, badge, lock=(), y=116):
    table(fr, WALL, dark=0.5)
    w = won_by(plays, None, int)
    up = t > wt + 0.9
    lk = {i: f"locked at {v}" for i, v in lock}
    k = ease((t - wt - 0.9) / 0.3)
    seats(fr, [(n, (after if up else before)[i], lk.get(i, "points")) for i, n in enumerate(WHO)],
          active=turn(t, plays), badges={i: (s, c, k) for i, s, c in badge} if up else None)
    trick(fr, t, plays, G, winner=w, win_t=wt, w=76, y=y, seat_y=290)


def slide1(t):
    fr = Frame()
    slide_trick(fr, t, P1, S0, S1, 3.0, [(1, "+20", GREEN)])
    pill(fr, "Emerald was led", COL["emerald"], 320, 34, window(t, 0.8, 99), 16, ink=INK)
    pill(fr, "Highest card wins: +20!", GOLD, 320, 218, ease((t - 3.2) / 0.3))
    cap(fr, "Win the trick, use its power", "Follow suit if you can. The highest card in that suit wins.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=330, dark=0.5)
    info = [("emerald", 10, "+20 points", ""), ("ruby", 7, "+10 points", ""),
            ("sapphire", 5, "+5 points", "and lock your score"), ("topaz", 8, "Steal up to 15", "from a player")]
    for i, (s, r, a, b) in enumerate(info):
        x = 98 + 148 * i
        t0 = 0.3 + 0.9 * i
        on = t0 <= t < t0 + 0.9
        card(fr, G(s, r), x, 136, 120, scale=back((t - t0) / 0.4), glow=GOLD if on else None)
        if t > t0 + 0.2:
            pill(fr, s.capitalize(), COL[s], x, 246, ease((t - t0 - 0.2) / 0.3), 18, ink=INK)
            fr.text(x, 290, a, font("Black", 19), WHITE)
            if b:
                fr.text(x, 314, b, font("Bold", 15), WHITE)
    cap(fr, "Every suit has a power", "The suit that was led decides what the winner gets.")
    return fr


def slide3(t):
    fr = Frame()
    slide_trick(fr, t, P3, S1, S3, 2.8, [(2, "+10", GREEN), (3, "+5", GREEN)], lock=[(3, 5)] if t > 3.7 else [])
    pill(fr, "Ruby was led", COL["ruby"], 320, 34, window(t, 0.7, 99), 16, ink=INK)
    pill(fr, "Maya has no Rubies", WHITE, 390, 218, window(t, 1.7, 2.9), 16)
    pill(fr, "Alex gets Ruby's +10, Maya gets Sapphire's +5", GOLD, 320, 218, ease((t - 3.1) / 0.3), 17)
    cap(fr, "Off-suit cards count too!", "Can't follow suit? You still get the power of the suit you play.")
    return fr


def slide4(t):
    fr = Frame()
    up = t > 4.2
    table(fr, WALL, dark=0.5)
    w = 0
    seats(fr, [(n, (S4 if up else S3)[i], "locked at 5" if i == 3 else "points") for i, n in enumerate(WHO)],
          active=turn(t, P4) if t < 1.8 else 0,
          badges={0: ("+15", GREEN, ease((t - 4.2) / 0.3)), 1: ("-15", RED, ease((t - 4.2) / 0.3))} if up else None)
    trick(fr, t, P4, G, winner=w, win_t=2.4, w=76, y=116, seat_y=290)
    pill(fr, "Topaz was led", COL["topaz"], 320, 34, window(t, 0.6, 99), 16, ink=INK)
    pill(fr, "Sam wins the trick and picks Priya", GOLD, 320, 218, ease((t - 2.6) / 0.3), 17)
    Glide(SAM, (-140, 200), [(3.9, (284, 286))], (-140, 240), 5.2).draw(fr, t)
    cap(fr, "Topaz steals points", "Choose one player and take up to 15 of their points.")
    return fr


def slide5(t):
    fr = Frame()
    slide_trick(fr, t, P5, S4, S5, 2.8, [(0, "+5", GREEN)], lock=[(3, 5)] + ([(0, 20)] if t > 3.7 else []))
    pill(fr, "Sapphire was led", COL["sapphire"], 320, 34, window(t, 0.7, 99), 16, ink=INK)
    pill(fr, "Sam can't drop below 20 now", GOLD, 320, 218, ease((t - 3.9) / 0.3), 17)
    cap(fr, "Sapphire locks your score", "Gain 5, and you never drop below that score again.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, dark=0.5)
    confetti(fr, t, 3.2, h=230)
    k = ease((t - 0.4) / 2.2)
    start, end = S5, [85, 60, 110, 75]
    val = [int(round(lerp(a, b, k) / 5) * 5) for a, b in zip(start, end)]
    for i, n in enumerate(WHO):
        x, h = seat_x(4)[i], 125 * val[i] / 120
        fr.rrect(x - 36, 222 - h, 72, h, 8, NAMES[n])
    for i, s in enumerate(["sapphire", "topaz", "emerald", "ruby"]):
        x, h = seat_x(4)[i], 125 * val[i] / 120
        card(fr, G(s, [9, 4, 10, 7][i]), x, 222 - h - 28, 46)
    seats(fr, [(n, val[i], "points") for i, n in enumerate(WHO)], gold=(2,) if t > 3.2 else ())
    assert max(end) == end[2]
    cap(fr, "Most points wins!", "After each round, the host can play another or end the game.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.2), (slide3, 6.0), (slide4, 6.0), (slide5, 5.8), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("emeralds", SLIDES)
