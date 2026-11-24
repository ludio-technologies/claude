#!/usr/bin/env python3
"""Quick Rules carousel for Willpower (4 players: 12 cards each, 3 tricks to break)."""
from tricks_kit import *

WALL = art(BASE + "images/willpower/wallpaper.jpg", 700)
V = lambda s, n: art(BASE + f"images/willpower/{s}_{n}.png", 240)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
VICES = ["sweets", "scroll", "splurge", "lounge", "sips"]
TEAL = (46, 150, 125)
T1 = [(0.5, 0, "sweets", 5), (1.2, 1, "sweets", 11), (1.9, 2, "sweets", 8), (3.0, 3, "sips", 12)]
T2 = [(0.5, 0, "scroll", 9), (1.2, 1, "scroll", 12), (2.4, 2, "lounge", 2), (3.4, 3, "scroll", 4)]
assert won_by(T1, rank=int) == 1 and won_by(T2, "lounge", rank=int) == 2 and seats_around(T1) and seats_around(T2)

# the round behind slides 4-6: who won each trick, in order, and the card that won it
ROUND = [(2, "lounge", 2), (0, "sips", 10), (0, "lounge", 5), (1, "sweets", 12), (0, "scroll", 11),    # Sam breaks
         (1, "splurge", 9), (3, "scroll", 8), (2, "sips", 12), (1, "lounge", 8),                        # Priya breaks
         (3, "sweets", 9), (2, "splurge", 11)]                                                          # Alex breaks
BREAK, seen = {}, [0] * 4
for _i, (_w, *_) in enumerate(ROUND):
    seen[_w] += 1
    if seen[_w] == 3:
        BREAK[_w] = (_i, sum(seen) - 3)
assert BREAK == {0: (4, 2), 1: (8, 6), 2: (10, 8)} and len(set(ROUND)) == len(ROUND)


def names(fr, big=("",) * 4, small=None, **kw):
    seats(fr, [(w, b, small(b) if small else "") for w, b in zip(WHO, big)], **kw)


def tricks(b):
    return "trick" if b == 1 else "tricks"


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.5)
    trick(fr, t, T1, V, 4, 1, 3.8, w=84, y=110)
    pill(fr, "Sweets were led", WHITE, 320, 212, window(t, 0.9, 2.6), 16)
    pill(fr, "Maya has no Sweets...", WHITE, 320, 212, window(t, 2.6, 3.7), 16)
    pill(fr, "Highest Sweets card wins", GOLD, 320, 212, ease((t - 3.8) / 0.3), 18)
    up = t >= 4.2
    names(fr, (0, int(up), 0, 0), tricks, active=turn(t, T1), gold=(1,) if up else ())
    cap(fr, "Follow the vice that was led", "None of it? Play anything. The trick winner leads next.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.5)
    for j, s in enumerate(VICES):
        on = s == "lounge" and t >= 1.8
        k = (t - 0.2 - 0.15 * j) / 0.35
        if k > 0:
            card(fr, V(s, 12), 88 + j * 116, 128 - (8 if on else 0), 92, scale=back(k), glow=GOLD if on else None,
                 dim=0.55 * ease((t - 1.9) / 0.4) if t > 1.9 and not on else 0)
    pill(fr, "Today's craving?", WHITE, 320, 38, 1, 18)
    pill(fr, "Lounge is trump!", TEAL, 320, 220, ease((t - 2.4) / 0.3), 20, ink=WHITE)
    names(fr, ("dealer", "", "", ""), active=0 if t < 2.4 else None, h=80)
    Glide(SAM, (-140, 300), [(1.8, (88 + 3 * 116 + 14, 140))], (-140, 300), 3.0).draw(fr, t)
    cap(fr, "The dealer picks the craving", "From Round 2 on, one vice becomes trump for the round.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, dark=0.5)
    trick(fr, t, T2, V, 4, 2, 4.2, w=84, y=110)
    pill(fr, "Scroll was led", WHITE, 320, 212, window(t, 0.9, 2.0), 16)
    pill(fr, "Alex has no Scroll...", WHITE, 320, 212, window(t, 2.0, 4.0), 16)
    pill(fr, "Lounge is trump, so the 2 wins!", GOLD, 320, 212, ease((t - 4.2) / 0.3), 17)
    up = t >= 4.6
    names(fr, (0, 0, int(up), 0), tricks, active=turn(t, T2), gold=(2,) if up else ())
    cap(fr, "Trump beats everything else", "The highest trump takes the trick, no matter what was led.")
    return fr


def board(fr, t, n, t0=99.0, fresh=1, step=0.6):
    """Everyone's won tricks after `n` tricks; the last `fresh` pop in from t0."""
    cnt = [0] * 4
    for i, (w, s, r) in enumerate(ROUND[:n]):
        k = 1.0
        if i >= n - fresh:
            k = clamp01((t - t0 - step * (i - n + fresh)) / 0.35)
        if k > 0:
            card(fr, V(s, r), SX[w] - 41 + 41 * cnt[w], 84, 54, scale=back(k))
        if k > 0.5:
            cnt[w] += 1
    return cnt


def broke(fr, i, k, pts):
    pill(fr, "Broke!", RED, SX[i], 168, k, 17)
    pill(fr, f"+{pts}", GREEN, SX[i], 208, k, 22)


def slide4(t):
    """Sam takes a third trick: the others have 2, so he scores 2."""
    fr = Frame()
    table(fr, WALL, dark=0.6)
    cnt = board(fr, t, 5, 1.0)
    broke(fr, 0, ease((t - 2.0) / 0.3), BREAK[0][1])
    for i, n in ((1, 1), (2, 1)):
        pill(fr, f"{n} trick", WHITE, SX[i], 168, ease((t - 2.6) / 0.3), 15)
    pill(fr, "3 players: 4 tricks.  6 players: 2 tricks.", WHITE, 400, 214, ease((t - 3.4) / 0.3), 15)
    names(fr, cnt, tricks)
    cap(fr, "Win 3 tricks and you break", "You leave the round, scoring 1 for each trick the others have won.")
    return fr


def slide5(t):
    """Four more tricks, Priya breaks for 6; two more, Alex breaks for 8."""
    fr = Frame()
    table(fr, WALL, dark=0.6)
    if t < 4.0:
        cnt = board(fr, t, 9, 0.5, 4, 0.5)
    else:
        cnt = board(fr, t, 11, 4.0, 2, 0.5)
    broke(fr, 0, 1, 2)
    broke(fr, 1, ease((t - 2.8) / 0.3), 6)
    broke(fr, 2, ease((t - 5.2) / 0.3), 8)
    names(fr, cnt, tricks)
    cap(fr, "Break later, score more", "The longer you hold out, the more tricks the others have won.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, dark=0.6)
    board(fr, t, 11, 0, 0)
    for i in range(3):
        broke(fr, i, 1, BREAK[i][1])
    pill(fr, "Last one left!", WHITE, SX[3], 168, ease((t - 0.8) / 0.3), 16)
    pill(fr, "0", RED, SX[3], 208, ease((t - 1.6) / 0.3), 22)
    up = t >= 2.4
    names(fr, (2, 6, 8, 0) if up else (3, 3, 3, 2), lambda b: "points" if up else "tricks", gold=(2,) if t >= 3.2 else ())
    cap(fr, "But outlast everyone, get nothing", "When the host ends the game, the most points overall wins.")
    return fr


SLIDES = [(slide1, 5.8), (slide2, 5.0), (slide3, 6.2), (slide4, 5.8), (slide5, 7.2), (slide6, 5.0)]
if __name__ == "__main__":
    kit_cli("willpower", SLIDES)
