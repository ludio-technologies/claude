#!/usr/bin/env python3
"""Quick Rules carousel for Topaz 25."""
from tricks_kit import *

WALL = art(BASE + "topaz_wallpaper_akmwvw.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
T5 = art(BASE + "images/topaz_25/topaz-05.png", 260)
COL = {"emerald": (112, 200, 75), "ruby": (255, 92, 92), "topaz": (255, 217, 102), "sapphire": (122, 184, 250)}


def G(s, r):
    return T5 if (s, r) == ("topaz", 5) else art(BASE + f"images/emeralds/{s}-{r:02d}.png", 260)


P1 = [(0.5, 0, "ruby", 7), (1.1, 1, "ruby", 10), (1.7, 2, "ruby", 5), (2.3, 3, "ruby", 1)]
P2 = [(0.5, 1, "sapphire", 6), (1.1, 2, "emerald", 3), (1.7, 3, "sapphire", 11), (2.3, 0, "sapphire", 2)]
P3 = [(2.5, 2, "topaz", 5), (3.1, 3, "topaz", 3), (3.6, 0, "topaz", 9), (4.1, 1, "topaz", 2)]
S0, S1, S2, S3 = (4, 8, 6, 0), (4, 18, 6, 0), (4, 18, 9, 0), (13, 18, 9, 0)
for p, a, b in ((P1, S0, S1), (P2, S1, S2), (P3, S2, S3)):
    w = won_by(p, "emerald", int)
    assert seats_around(p) and tuple(v + (dict((i, r) for _, i, _, r in p)[w] if i == w else 0) for i, v in enumerate(a)) == b
FINAL = (23, 28, 25, 17)
assert won_by(P1, "emerald", int) == P2[0][1] and won_by(P2, "emerald", int) == P3[0][1]
assert all(f >= s for f, s in zip(FINAL, S3))


def points(scores):
    ok = [s for s in scores if s <= 25]
    over = len(scores) - len(ok)
    return tuple(-1 if s > 25 else 3 + over + (s == 25) if s == max(ok) else 2 for s in scores)


assert points(FINAL) == (2, -1, 5, 2)


def play(fr, t, p, before, after, wt):
    w = won_by(p, "emerald", int)
    r = [c[3] for c in p if c[1] == w][0]
    up = t > wt + 0.8
    table(fr, WALL, dark=0.6)
    seats(fr, [(n, (after if up else before)[i], "round score") for i, n in enumerate(WHO)],
          active=None if up else turn(t, p), badges={w: (f"+{r}", GREEN, ease((t - wt - 0.8) / 0.3))} if up else None)
    trick(fr, t, p, G, winner=w, win_t=wt, w=78, y=122, seat_y=290)


def slide1(t):
    fr = Frame()
    play(fr, t, P1, S0, S1, 3.0)
    pill(fr, "Ruby was led", COL["ruby"], 320, 36, window(t, 0.8, 99), 16, ink=INK)
    pill(fr, "Priya wins with a 10: +10", GOLD, 320, 218, ease((t - 3.2) / 0.3), 17)
    cap(fr, "Win tricks to score", "Follow suit if you can. Add the rank of your winning card.")
    return fr


def slide2(t):
    fr = Frame()
    play(fr, t, P2, S1, S2, 3.0)
    pill(fr, "Sapphire was led", COL["sapphire"], 320, 36, window(t, 0.8, 99), 16, ink=INK)
    pill(fr, "Emerald 3 wins, so just +3", GOLD, 320, 218, ease((t - 3.2) / 0.3), 17)
    cap(fr, "Emeralds are always trump", "Only a higher Emerald can beat an Emerald.")
    return fr


HAND = [("topaz", 6), ("ruby", 13), ("ruby", 4), ("emerald", 8), ("topaz", 11)]


def slide3(t):
    fr = Frame()
    if t < 2.5:
        table(fr, WALL, dark=0.6)
        seats(fr, [(n, S2[i], "round score") for i, n in enumerate(WHO)], active=2)
        for j, (s, r) in enumerate(HAND):
            x0 = 136 + 92 * j
            if j == 1:
                sq, front = flip_at(t, 1.3, 0.6)
                card(fr, T5 if front else G(s, r), x0, 122 - (10 if t > 0.5 else 0), 78, flip=sq, glow=GOLD if t > 0.5 else None)
            else:
                card(fr, G(s, r), x0, 122, 78)
        pill(fr, "Alex burns the Ruby 13", GOLD, 320, 214, window(t, 0.5, 2.4), 17)
    else:
        play(fr, t, P3, S2, S3, 4.7)
        pill(fr, "Topaz 5 was led", COL["topaz"], 320, 36, window(t, 2.9, 99), 16, ink=INK)
        pill(fr, "Topaz 9 wins: +9 for Sam", GOLD, 320, 218, ease((t - 4.9) / 0.3), 17)
    cap(fr, "Burn any card as the Topaz 5", "You can if you lead, if Topaz is led, or if you can't follow suit.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, dark=0.75)
    k = ease((t - 0.4) / 1.8)
    for i, n in enumerate(WHO):
        v = lerp(S3[i], FINAL[i], k)
        h = 160 * v / 30
        fr.rrect(SX[i] - 36, 222 - h, 72, h, 8, NAMES[n])
        if t > 2.4:
            s, c = ("Over!", RED) if FINAL[i] > 25 else ("Winner!", GOLD) if FINAL[i] == 25 else ("", None)
            if s:
                pill(fr, s, c, SX[i], 196, ease((t - 2.4) / 0.3), 17)
    y = 222 - 160 * 25 / 30
    fr.d.line([(S(60), S(y)), (S(600), S(y))], fill=WHITE, width=S(3))
    pill(fr, "25", WHITE, 46, y, 1, 16)
    seats(fr, [(n, round(lerp(S3[i], FINAL[i], k)), "round score") for i, n in enumerate(WHO)], gold=(2,) if t > 2.4 else ())
    cap(fr, "Get close to 25, but not over", "The closest score without going over wins the round.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.75)
    pts = points(FINAL)
    rows = [["+2"], ["-1 over 25"], ["+3 winner", "+1 exactly 25", "+1 loser"], ["+2"]]
    for i in range(4):
        x, t0 = SX[i], 0.4 + 0.9 * i
        fr.rrect(x - 68, 34, 136, 190, 12, (34, 28, 24))
        fr.text(x, 62, f"Scored {FINAL[i]}", font("Bold", 18), WHITE)
        if t > t0:
            for j, s in enumerate(rows[i]):
                good = not s.startswith("-")
                pill(fr, s, (GREEN if good else RED), x, 104 + 42 * j, ease((t - t0 - 0.25 * j) / 0.3), 15, ink=INK if good else WHITE)
    tot = [5 + p for p in pts]
    seats(fr, [(n, tot[i] if t > 0.8 + 0.9 * i else 5, "points") for i, n in enumerate(WHO)], gold=(2,) if t > 4.6 else ())
    assert tot == [7, 4, 10, 7]
    cap(fr, "Points after each round", "Everyone starts with 5. The winner also gets 1 per loser.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, dark=0.75)
    confetti(fr, t, 3.2, h=230)
    rs = [(23, 28, 25, 17), (24, 20, 27, 22), (19, 24, 12, 26)]
    tot = [(5,) * 4]
    for r in rs:
        tot.append(tuple(a + b for a, b in zip(tot[-1], points(r))))
    assert tot[1] == (7, 4, 10, 7) and tot[2] == (11, 6, 9, 9) and tot[3] == (13, 10, 11, 8)
    k = min(3, max(0, int((t + 0.4) / 0.95)))
    for i, n in enumerate(WHO):
        fr.rrect(SX[i] - 36, 222 - 11 * tot[k][i], 72, 11 * tot[k][i], 8, NAMES[n])
        pill(fr, f"{points(rs[k - 1])[i]:+d}" if k else "Start", WHITE, SX[i], 205, 1, 14)
    fr.text(320, 40, f"Round {max(1, k)}" if k else "Start", font("Black", 24), WHITE)
    seats(fr, [(n, tot[k][i], "points") for i, n in enumerate(WHO)], gold=(0,) if t > 3.2 else ())
    cap(fr, "Most points wins the game!", "After each round, the host can play another or end the game.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.2), (slide3, 6.8), (slide4, 4.8), (slide5, 6.0), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("topaz_25", SLIDES)
