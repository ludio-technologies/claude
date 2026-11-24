#!/usr/bin/env python3
"""Quick Rules carousel for Fugitive."""
from tricks_kit import *

F = lambda n: art(BASE + f"images/fugitive/Fugitive-{n}.png", 240)
BACK = art(BASE + "images/fugitive/Fugitive-Back.jpg", 240)
WALL = art(BASE + "blue_wallpaper_nmzeiy.jpg", 700)
FUG, MAR = (216, 50, 50), (78, 193, 208)
COL = {"Fugitive": FUG, "Marshal": MAR}
FOOT = lambda n: 2 if n % 2 == 0 else 1
DECKS = [("4-14", 120), ("15-28", 320), ("29-41", 520)]


def fcard(fr, n, x, y, w, **k):
    """A hideout face up with its number repeated big enough to read."""
    card(fr, F(n), x, y, w, **k)
    if k.get("flip", 1) > 0.9:
        num(fr, n, x, y + w * 0.68)


def who(fr, active=None, gold=(), lines=("Sam", "Priya")):
    seats(fr, [("Fugitive", lines[0]), ("Marshal", lines[1])], active=active, gold=gold, colors=COL, y=284, h=74)


def row_x(n, w=600):
    g = min(78, w / n)
    return [320 + (i - (n - 1) / 2) * g for i in range(n)]


def num(fr, n, x, y, k=1.0):
    pill(fr, str(n), (40, 46, 60), x, y, k, 14)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=256)
    won = t > 4.8
    if won:
        confetti(fr, t, 4.8, h=256)
    who(fr, active=None if won else 1 if 3.0 < t < 3.9 else 0, gold=(0,) if won else ())
    xs = row_x(7, 590)
    path = [0, 2, 5, 8, None, 31, 42]      # a 31 was found, so no manhunt
    for i, n in enumerate(path):
        if n is None:
            fr.text(xs[4], 130, ". . .", font("Black", 34), WHITE)
            continue
        st = 0.2 + 0.55 * i if i < 4 else 2.4 if n == 31 else 4.0
        if t < st:
            continue
        x, y = fly(t, st, (170, 300), (xs[i], 130), 0.45) if i else (xs[0], 130)
        sq, front = flip_at(t, 4.6 if n == 42 else 3.1, 0.4) if i in (5, 6) else (1, i == 0)
        card(fr, F(n) if front else BACK, x, y, 78 if n == 42 and won else 70, flip=sq, glow=GOLD if n == 42 and won else None)
    pill(fr, "Found by the Marshal!", MAR, xs[5] - 30, 196, window(t, 3.3, 4.1), 16, ink=INK)
    pill(fr, "Escaped!", GOLD, xs[6] - 30, 232, ease((t - 5.0) / 0.3), 20)
    cap(fr, "Escape to the 42!", "The Fugitive runs for the 42. The Marshal hunts for hideouts.")
    return fr


PATH = [0, 3, 6, 9, 12, 15]


def board(fr, path, y, w, up=(0,), x=None, labels=True):
    xs = x or row_x(len(path))
    for i, n in enumerate(path):
        card(fr, F(n) if n in up else BACK, xs[i], y, w)
        if labels and n not in up:
            num(fr, n, xs[i], y + w * 0.68 + 14)
    return xs


def slide2(t):
    """Draw a card, then play a hideout up to 3 higher than the last."""
    fr = Frame()
    table(fr, WALL, h=256)
    who(fr, active=0, lines=("Sam", "only sees card backs"))
    xs = board(fr, PATH, 66, 56, x=row_x(7, 560)[:6])
    x6 = row_x(7, 560)[6]
    if t < 1.9:
        for lab, dx in DECKS:
            pile(fr, BACK, dx, 188, 50)
            fr.text(dx + 62, 188, lab, font("Black", 18), WHITE)
        if t > 1.0:
            x, y = fly(t, 1.0, (320, 188), (170, 310), 0.6)
            card(fr, BACK, x, y, 50)
        pill(fr, "Draw from any hideout deck", WHITE, 320, 250, window(t, 0.2, 1.9), 15)
    else:
        hand_ = [16, 17, 18, 22]
        for i, n in enumerate(hand_):
            if n == 17 and t > 3.6:
                continue
            ok = 16 <= n <= 18
            card(fr, F(n), 185 + 90 * i, 182, 66, scale=back((t - 1.9 - 0.1 * i) / 0.35), glow=GREEN if ok and t > 2.5 else None,
                 dim=0.6 if not ok and t > 2.5 else 0)
            num(fr, n, 185 + 90 * i, 226, ease((t - 2.2) / 0.3))
        pill(fr, "16, 17 or 18", GREEN, 275, 253, window(t, 2.6, 5.4), 15, ink=INK)
        if t > 3.6:
            x, y = fly(t, 3.6, (275, 188), (x6, 66), 0.6)
            sq, fr_ = flip_at(t, 3.6, 0.5)
            card(fr, BACK if fr_ else F(17), x, y, 60, flip=sq)
            if t > 4.3:
                num(fr, 17, x6, 66 + 52)
    cap(fr, "Draw, then play a hideout", "Go up to 3 higher, face down. Or pass to draw one more card.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=256)
    who(fr, active=0)
    assert FOOT(8) + FOOT(10) == 22 - (15 + 3)
    card(fr, F(15), 110, 110, 92)
    num(fr, "Last hideout", 110, 192)
    for i, n in enumerate((16, 17, 18)):
        pill(fr, str(n), GREEN, 196 + 44 * i, 110, ease((t - 0.3 - 0.15 * i) / 0.3), 16, ink=INK)
    for i, n in enumerate((19, 20, 21)):
        pill(fr, str(n), (90, 96, 110), 328 + 44 * i, 110, ease((t - 0.9 - 0.15 * i) / 0.3), 16)
    card(fr, F(22), 540, 110, 92, scale=back((t - 1.4) / 0.35), glow=GOLD if t > 4.2 else None)
    num(fr, "Wants to play", 540, 192, ease((t - 1.6) / 0.3))
    pill(fr, "4 too far!", RED, 324, 58, window(t, 1.6, 3.2), 17)
    for j, n in enumerate((8, 10)):
        st = 2.4 + 0.9 * j
        if t > st:
            x, y = fly(t, st, (170, 320), (290 + 110 * j, 194), 0.5)
            fcard(fr, n, x, y, 66)
            pill(fr, "+2", GOLD, 340 + 110 * j, 170, ease((t - st - 0.5) / 0.3), 17)
    pill(fr, "Sprint of 4: made it!", GOLD, 324, 58, ease((t - 4.3) / 0.3), 18)
    cap(fr, "Sprint to go further", "Discard cards under the hideout. Each footprint on them adds 1.")
    return fr


P4 = PATH + [22]


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=256)
    who(fr, active=1)
    xs = row_x(7, 580)
    late = t > 5.2
    for i, n in enumerate(P4):
        hit = n in (6, 9)
        sq, front = flip_at(t, 3.4, 0.4) if hit else (1, i == 0)
        card(fr, F(n) if front else BACK, xs[i], 76, 66, flip=sq, glow=GREEN if hit and 3.8 < t < 5.0 else None)
        if front and sq > 0.95:
            num(fr, n, xs[i], 121)
    if t < 1.7:
        for (lab, dx) in DECKS:
            pile(fr, BACK, dx, 196, 50)
            fr.text(dx + 62, 196, lab, font("Black", 18), WHITE)
        if t > 0.6:
            x, y = fly(t, 0.6, (320, 196), (320, 176), 0.3)
            sq, front = flip_at(t, 0.7, 0.35)
            card(fr, F(19) if front else BACK, x, y, 70, flip=sq)
            if front and sq > 0.95:
                num(fr, 19, x, y + 40)
        pill(fr, "Draws the 19: not a hideout!", WHITE, 320, 252, window(t, 0.9, 1.75, 0.15), 15)
    elif not late:
        for j, n in enumerate((6, 9)):
            if t > 1.8 + 0.5 * j:
                x, y = fly(t, 1.8 + 0.5 * j, (470, 310), (270 + 100 * j, 180), 0.4)
                fcard(fr, n, x, y, 62)
        pill(fr, "Both right: flip them!", GREEN, 320, 255, ease((t - 3.2) / 0.3), 16, ink=INK)
    else:
        for j, n in enumerate((11, 12)):
            if t > 5.4 + 0.5 * j:
                x, y = fly(t, 5.4 + 0.5 * j, (470, 310), (270 + 100 * j, 180), 0.4)
                fcard(fr, n, x, y, 62, dim=0.5 if t > 6.9 else 0)
                if t > 6.9:
                    fr.text(x, y - 8, "X", font("Black", 60), RED)
        pill(fr, "A later guess", WHITE, 100, 190, window(t, 5.3, 99), 15)
        pill(fr, "The 11 is wrong: none flip!", RED, 320, 255, ease((t - 6.8) / 0.3), 16)
    cap(fr, "The Marshal draws, then guesses", "Guess one or more. They flip only if every guess is right.")
    return fr


P5 = P4 + [29, 36, 42]


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=256)
    won = t > 5.3
    if won:
        confetti(fr, t, 5.3, h=256)
    who(fr, active=1 if not won else None, gold=(0,) if won else ())
    xs = row_x(10, 588)
    for i, n in enumerate(P5):
        if n == 42 and t < 0.4:
            continue
        x, y = fly(t, 0.4, (170, 310), (xs[i], 76), 0.45) if n == 42 else (xs[i], 76)
        sq, front = flip_at(t, {29: 3.1, 42: 5.4}[n], 0.4) if n in (29, 42) else (1, i < 7)
        card(fr, F(n) if front else BACK, x, y, 53, flip=sq, glow=GOLD if n == 42 and won else GREEN if n == 29 and t > 3.5 else None)
        if front and sq > 0.95:
            num(fr, n, x, 110)
    pill(fr, "Highest found: 22", MAR, xs[6] - 70, 142, window(t, 0.9, 5.2), 14, ink=INK)
    pill(fr, "The 42!", FUG, xs[9], 142, window(t, 0.9, 5.2), 14)
    if 1.9 < t:
        x, y = fly(t, 1.9, (470, 310), (270, 202), 0.4)
        fcard(fr, 29, x, y, 66, glow=GREEN if t > 3.1 else None)
    if 4.0 < t:
        x, y = fly(t, 4.0, (470, 310), (370, 202), 0.4)
        fcard(fr, 35, x, y, 66, dim=0.5 if t > 4.8 else 0)
        if t > 4.8:
            fr.text(x, y - 8, "X", font("Black", 56), RED)
    pill(fr, "Manhunt!", RED, 120, 198, ease((t - 1.3) / 0.3), 20)
    pill(fr, "Escaped!", GOLD, 515, 198, ease((t - 5.5) / 0.3), 20)
    cap(fr, "Last chance: the manhunt", "No 30+ found? Guess the rest one by one, with no mistakes!")
    return fr


SLIDES = [(slide1, 6.2), (slide2, 6.0), (slide3, 6.0), (slide4, 8.4), (slide5, 7.2)]
if __name__ == "__main__":
    kit_cli("fugitive", SLIDES)
