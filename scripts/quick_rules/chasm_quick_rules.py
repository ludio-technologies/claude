#!/usr/bin/env python3
"""Quick Rules carousel for Chasm (2 players)."""
from tricks_kit import *

WALL = art(BASE + "hiking_unw0xm.jpg", 700)
WHO = ["Sam", "Priya"]
SX = [167, 473]
SLOT = [(330, 124), (470, 124)]
TRUMP = ("topaz", 6)


def G(s, r, w=300):
    return art(BASE + f"images/chasm/{s}-{r:02d}.png", w)


def win(plays, trump=TRUMP[0]):
    """plays: [(t, seat, suit, rank)]; a lone 9 counts as trump."""
    lone = sum(p[3] == 9 for p in plays) == 1
    p = [(i, trump if lone and r == 9 else su, r) for _, i, su, r in plays]
    return max(p, key=lambda q: (2 if q[1] == trump else 1 if q[1] == p[0][1] else 0, q[2]))[0]


def tricks_points(n):
    return 6 if n <= 3 else {4: 1, 5: 2, 6: 3}.get(n, 6 if n <= 9 else 0)


T1 = [(0.4, 0, "ruby", 10), (1.1, 1, "ruby", 4)]
T2 = [(3.2, 0, "sapphire", 8), (3.9, 1, "topaz", 2)]
T3 = [(0.5, 1, "ruby", 8), (1.4, 0, "sapphire", 9)]
assert win(T1) == 0 and win(T2) == 1 and win(T3) == 0
assert [tricks_points(n) for n in range(14)] == [6] * 4 + [1, 2, 3] + [6] * 3 + [0] * 4


def trump_card(fr, k=1.0):
    for j in (2, 1, 0):
        fr.shadow_rrect(52 - j * 2, 72 - j * 2, 84, 109, 7, (222, 196, 150), (120, 96, 60), 2, drop=1)
    card(fr, G(*TRUMP), 152, 127, 84, scale=k)
    pill(fr, "Trump: Topaz", (255, 217, 102), 122, 212, 1, 15, ink=INK)


def two(fr, t, plays, w, wt, gone=None):
    for pt, i, s, r in plays:
        if t < pt or (gone and t >= gone + 0.5):
            continue
        x, y = fly(t, pt, (SX[i], 300), SLOT[i], 0.45)
        z = 1
        if gone and t >= gone:
            x, y = fly(t, gone, SLOT[i], (SX[w], 296), 0.5)
            z = 1 - 0.9 * ease((t - gone) / 0.5)
        card(fr, G(s, r), x, y, 100, scale=z, glow=GOLD if i == w and t >= wt and z == 1 else None)


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    n = min(13, int(t / 0.14))
    seats(fr, [(w, n, "cards") for w in WHO])
    for j in (2, 1, 0):
        fr.shadow_rrect(212 - j * 2, 62 - j * 2, 100, 130, 8, (222, 196, 150), (120, 96, 60), 2, drop=1)
    for i in range(26):
        t0 = 0.07 * i
        if t0 <= t < t0 + 0.35:
            x, y = fly(t, t0, (262, 127), (SX[i % 2], 276), 0.35)
            fr.rrect(x - 15, y - 20, 30, 40, 5, (222, 196, 150), (120, 96, 60), 2)
    if t > 2.1:
        sq, front = flip_at(t, 2.1, 0.5)
        x, _ = fly(t, 2.1, (262, 127), (380, 127), 0.5)
        if front:
            card(fr, G(*TRUMP), x, 127, 100, flip=sq)
    pill(fr, "Topaz is trump!", (255, 217, 102), 320, 222, ease((t - 2.8) / 0.3), 19, ink=INK)
    cap(fr, "Get 13 cards each", "The next card is flipped over, and its suit is the trump suit.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    trump_card(fr)
    act = turn(t, T1 + T2)
    done = 0 if 1.7 <= t < 2.9 else 1 if t > 4.6 else None
    seats(fr, [(w, "") for w in WHO], active=act if done is None else None, gold=(done,) if done is not None else (), h=80)
    pill(fr, "Highest Ruby wins", WHITE, 400, 218, window(t, 1.5, 2.6), 17)
    two(fr, t, T1, 0, 1.7, 2.5)
    two(fr, t, T2, 1, 4.6)
    pill(fr, "Trump beats every other suit", GOLD, 400, 218, ease((t - 4.6) / 0.3), 17)
    cap(fr, "Follow suit if you can", "Win the trick and you lead the next one.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=348, dark=0.7)
    info = [("ruby", 1, "Lose, but lead next"), ("sapphire", 3, "Swap the trump card"), ("topaz", 5, "Draw 1, discard 1"),
            ("ruby", 7, "Worth +1 point"), ("sapphire", 9, "Alone, it's trump"), ("topaz", 11, "Forces a high card")]
    for i, (s, r, txt) in enumerate(info):
        x, y = 125 + 195 * (i % 3), 86 + 174 * (i // 3)
        t0 = 0.2 + 0.6 * i
        on = t0 <= t < t0 + 0.6
        card(fr, G(s, r), x, y, 92, scale=back((t - t0) / 0.35), glow=GOLD if on else None)
        if t > t0 + 0.15:
            fr.text(x, y + 76, txt, font("Bold", 17), WHITE)
    cap(fr, "Odd cards have special powers", "Each one happens the moment you play it.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    trump_card(fr)
    done = t > 3.0
    seats(fr, [(w, "") for w in WHO], active=None if done else turn(t, T3), gold=(0,) if done else (), h=80)
    two(fr, t, T3, 0, 3.0)
    pill(fr, "Priya led Ruby", WHITE, 400, 218, window(t, 0.9, 2.1), 17)
    pill(fr, "The only 9 counts as trump!", GOLD, 400, 218, ease((t - 2.4) / 0.3), 17)
    cap(fr, "A lone 9 becomes trump", "Sam had no Rubies, so this Sapphire 9 wins the trick.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.7)
    stops = [(0.0, 6), (1.4, 9), (2.8, 10), (9, 10)]
    p = [n for t0, n in stops if t >= t0][-1]
    s = 13 - p
    cols = {6: GREEN, 1: RED, 2: GOLD, 3: GOLD, 0: RED}
    for n in range(14):
        x = 47 + 42 * n
        v = tricks_points(n)
        on = n in (p, s)
        fr.rrect(x - 18, 120 - 12 * v, 36, 34 + 12 * v, 6, cols[v] if on else mix(cols[v], BG, 0.65),
                 outline=WHITE if on else None, width=2)
        fr.text(x, 137, f"+{v}" if v else "0", font("Black", 17), INK if on else WHITE)
        fr.text(x, 174, str(n), font("Bold", 16), WHITE)
    for who, n in ((0, s), (1, p)):
        pill(fr, WHO[who], NAMES[WHO[who]], 47 + 42 * n, 204, 1, 13, ink=WHITE)
    fr.text(320, 230, "Tricks won", font("Bold", 14), SUBTEXT)
    seats(fr, [(w, f"+{tricks_points(n)}" if tricks_points(n) else "0", f"{n} tricks") for w, n in zip(WHO, (s, p))])
    cap(fr, "Aim for 0-3 or 7-9 tricks", "Both score 6 points. Ten or more tricks scores nothing!")
    return fr


R = [(8, 5), (10, 3), (9, 4), (7, 6)]              # tricks won: Sam, Priya
SEVENS = [(1, 2), (0, 3), (3, 0), (2, 1)]          # 7s won: there are only three
assert all(sum(x) == 13 for x in R) and all(sum(x) <= 3 for x in SEVENS)
TOT = [(0, 0)]
for (x, y), (p, q) in zip(R, SEVENS):
    TOT.append((TOT[-1][0] + tricks_points(x) + p, TOT[-1][1] + tricks_points(y) + q))
assert TOT[-1][0] >= 21 > TOT[-2][0] and TOT[-1][1] < 21 and TOT[-2][1] < 21, TOT


def slide6(t):
    fr = Frame()
    table(fr, WALL, dark=0.7)
    confetti(fr, t, 3.9, h=230)
    k = min(4, max(0, int((t - 0.2) / 0.85)))
    for i in range(2):
        y = 74 + 78 * i
        fr.rrect(130, y - 22, 440, 44, 10, (30, 36, 46))
        v0, v1 = TOT[max(0, k - 1)][i], TOT[k][i]
        v = lerp(v0, v1, ease((t - 0.2 - 0.85 * k) / 0.4)) if k else 0
        if v > 0.3:
            fr.rrect(130, y - 22, max(20, 440 * min(v, 24) / 24), 44, 10, NAMES[WHO[i]])
        fr.text(84, y, WHO[i], font("Black", 20), WHITE)
        fr.text(148, y, str(round(v)), font("Black", 22), WHITE, "lm")
    x21 = 130 + 440 * 21 / 24
    fr.d.line([(S(x21), S(40)), (S(x21), S(186))], fill=GOLD, width=S(3))
    pill(fr, "21", GOLD, x21, 32, 1, 15)
    fr.text(320, 216, f"After round {k}" if k else "Start", font("Bold", 18), WHITE)
    seats(fr, [(w, TOT[k][i], "points") for i, w in enumerate(WHO)], gold=(0,) if t > 3.9 else ())
    cap(fr, "Race to 21 points!", "Keep playing rounds. When someone gets there, most points wins.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 5.8), (slide3, 5.4), (slide4, 5.2), (slide5, 4.8), (slide6, 5.8)]
if __name__ == "__main__":
    kit_cli("chasm", SLIDES)
