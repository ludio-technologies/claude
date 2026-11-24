#!/usr/bin/env python3
"""Quick Rules carousel for Piranha Puzzle (4x4 Ocean of numbered fish plus a Deep Sea column)."""
from party_kit import *

P = CLOUD + "images/piranha_homework/"
BG_ = art(CLOUD + "blue_background_izlan7.jpg", 620)
F = lambda n: art(P + f"{n}.png", 300)
CW = 60
START = [[5, 12, 10, 3], [1, 16, 14, 7], [8, 6, 15, 2], [9, 4, 13, 11]]
SAM = ("Sam", NAMES["Sam"])
CAN = (80, 200, 255)


def xy(r, c):
    return (62 + 74 * c if c < 4 else 382), 58 + 85.5 * r


def cells(grid):
    return {(r, c): v for r, row in enumerate(grid) for c, v in enumerate(row) if v}


S2 = cells(START)                       # before 16 eats 14
S3 = {k: v for k, v in S2.items() if k != (1, 1)}
S3[(1, 2)] = 16                         # 16 on top of 14
S4 = {k: v for k, v in S3.items() if k != (2, 0)}
S4[(2, 1)] = 8                          # 8 on top of 6
S4[(0, 3)], S4[(3, 3)] = 11, 3          # the 8's power swapped the 3 and the 11
STACK3, STACK4 = {(1, 2)}, {(1, 2), (2, 1)}


def board(fr, st, stacks=(), deep=(17, 18, 19, 20), glow=None, skip=(), k=None):
    table(fr, BG_, 20, 14, 408, 348, dark=0.1)
    fr.rrect(340, 18, 84, 340, 12, (12, 22, 40))
    for (r, c), v in st.items():
        if (r, c) in skip:
            continue
        x, y = xy(r, c)
        z = 1.0 if k is None else back(clamp01((k - 0.07 * (r * 4 + c)) / 0.25))
        if z > 0.05:
            if (r, c) in stacks:
                fr.rrect(x - CW / 2 + 4, y - 39 + 5, CW, 78, 6, (235, 235, 235), outline=(60, 60, 60), width=1)
            card(fr, F(v), x, y, CW, scale=z, glow=(glow or {}).get((r, c)))
    for i, n in enumerate((17, 18, 19, 20)):
        if n in deep:
            z = 1.0 if k is None else back(clamp01((k - 1.4 - 0.1 * i) / 0.25))
            if z > 0.05:
                card(fr, F(n), *xy(i, 4), CW, scale=z, glow=(glow or {}).get(n))


def side(fr, piles=None):
    fr.rrect(440, 14, 180, 348, 14, PANEL)
    if piles:
        fr.text(530, 322, f"{piles} piles", font("Black", 24), GOLD)


def slide1(t):
    fr = Frame()
    board(fr, S2, k=t - 0.2)
    side(fr, 16 if t > 1.6 else None)
    cam(fr, "Sam", 462, 40, 136, 118, border=GOLD if t > 3.6 else None, label="Clicker" if t > 3.6 else None)
    for i, n in enumerate(("Priya", "Alex")):
        cam(fr, n, 462 + 72 * i, 172, 64, 84)
    pill(fr, "The Ocean", WHITE, 173, 169, window(t, 2.0, 4.4), 22)
    pill(fr, "Deep Sea", WHITE, 382, 169, window(t, 2.8, 4.4), 15)
    fr.caption("Eat down to 3 piles of fish", "Talk it over together. The Clicker clicks for the group.")
    return fr


def slide2(t):
    fr = Frame()
    ate = t > 4.0
    gl = {(1, 1): GOLD} if 0.8 < t < 3.6 else {}
    if 1.6 < t < 4.0:
        gl[(1, 2)] = CAN
    if ate:
        gl = {(1, 2): GOLD}
    board(fr, S3 if ate else S2, STACK3 if ate else (), glow=gl, skip=((1, 1),) if t > 3.5 else ())
    side(fr, 15 if ate else 16)
    fr.text(530, 46, "16 can eat:", font("Black", 20), WHITE)
    for i, n in enumerate((15, 14, 13)):
        card(fr, F(n), 478 + 52 * i, 110, 46, scale=back(clamp01((t - 1.2 - 0.25 * i) / 0.25)) if t > 1.2 + 0.25 * i else 0.01, glow=GREEN if n == 14 and t > 2.4 else None)
    if t > 2.0:
        fr.text(530, 176, "1, 2 or 3 smaller", font("Bold", 18), SUBTEXT)
    if t > 2.6:
        fr.text(530, 212, "14 is next to it!", font("Black", 19), GREEN)
    if 3.5 < t <= 4.0:
        x, y = fly(t, 3.5, xy(1, 1), xy(1, 2), 0.45)
        card(fr, F(16), x, y, CW, glow=GOLD)
    pill(fr, "Chomp!", RED, xy(1, 2)[0], xy(1, 2)[1] + 22, window(t, 4.1, 5.6), 18)
    if t > 4.6:
        fr.text(530, 258, "Two piles", font("Black", 18), WHITE)
        fr.text(530, 282, "become one", font("Black", 18), WHITE)
    a, b = xy(1, 1), xy(1, 2)
    Glide(SAM, (-140, 430), [(0.8, (a[0] + 6, a[1] + 20)), (3.2, (b[0] + 6, b[1] + 20))], (W + 60, 430), 4.2).draw(fr, t)
    fr.caption("Eat a smaller neighbor", "Move one space up, down, left or right to eat.")
    return fr


def slide3(t):
    fr = Frame()
    ate = t > 1.6
    swapped = t > 5.4
    if swapped:
        st = S4
    elif ate:
        st = dict(S4)
        st[(0, 3)], st[(3, 3)] = 3, 11
    else:
        st = S3
    gl = {(0, 3): GOLD, (3, 3): GOLD} if 3.6 < t else {}
    skip = ((0, 3), (3, 3)) if 4.6 < t < 5.4 else ((2, 0),) if 1.1 < t <= 1.6 else ()
    board(fr, st, STACK4 if ate else STACK3, glow=gl, skip=skip)
    side(fr, 14 if ate else 15)
    if 1.1 < t <= 1.6:
        x, y = fly(t, 1.1, xy(2, 0), xy(2, 1), 0.45)
        card(fr, F(8), x, y, CW, glow=GOLD)
    pill(fr, "Chomp!", RED, xy(2, 1)[0], xy(2, 1)[1] + 22, window(t, 1.7, 2.8), 18)
    if ate:
        k = ease((t - 2.0) / 0.5)
        x, y = lerp(xy(2, 1)[0], 530, k), lerp(xy(2, 1)[1], 150, k)
        if t > 2.0:
            card(fr, F(8), x, y, lerp(CW, 150, k))
    pill(fr, "8's power!", GOLD, 530, 280, ease((t - 2.6) / 0.3), 19)
    if 4.6 < t < 5.4:
        for a, b, n in (((0, 3), (3, 3), 3), ((3, 3), (0, 3), 11)):
            x, y = fly(t, 4.6, xy(*a), xy(*b), 0.75)
            card(fr, F(n), x + (30 if n == 11 else -30) * math.sin(math.pi * clamp01((t - 4.6) / 0.75)), y, CW, glow=GOLD)
    a, b = xy(0, 3), xy(3, 3)
    Glide(SAM, (-140, 430), [(3.5, (a[0] + 4, a[1] + 20)), (4.3, (b[0] + 4, b[1] + 16))], (W + 60, 430), 5.4).draw(fr, t)
    fr.caption("Then its power fires", "Use the power of the card that ate. Some change your next turn.")
    return fr


def slide4(t):
    fr = Frame()
    used = t > 1.3
    moved = t > 4.2
    st = dict(S4)
    if moved:
        del st[(3, 0)]
        st[(1, 1)] = 9
    gl = {}
    if not used:
        gl[17] = CAN
    if 2.6 < t < 4.2:
        gl[(3, 0)] = GOLD
    if moved:
        gl[(1, 1)] = GOLD
    board(fr, st, STACK4, deep=(18, 19, 20) if used else (17, 18, 19, 20), glow=gl, skip=((3, 0),) if 3.7 < t <= 4.2 else ())
    side(fr, 14)
    if used:
        k = ease((t - 1.3) / 0.5)
        card(fr, F(17), lerp(382, 530, k), lerp(58, 140, k), lerp(CW, 150, k))
    if 3.7 < t <= 4.2:
        x, y = fly(t, 3.7, xy(3, 0), xy(1, 1), 0.5)
        card(fr, F(9), x, y, CW, glow=GOLD)
    if moved:
        fr.text(530, 258, "Now 12 can", font("Black", 19), GREEN)
        fr.text(530, 282, "eat the 9!", font("Black", 19), GREEN)
        ax, ay = xy(0, 1)
        arrow(fr, (ax, ay + 24), (ax, ay + 72), ease((t - 4.9) / 0.4), col=GREEN, width=6)
    elif used:
        fr.text(530, 258, "Used up after", font("Bold", 18), SUBTEXT)
        fr.text(530, 282, "one use", font("Bold", 18), SUBTEXT)
    d, a, b = xy(0, 4), xy(3, 0), xy(1, 1)
    Glide(SAM, (W + 60, 430), [(1.2, (d[0] + 4, d[1] + 20)), (2.6, (a[0] + 4, a[1] + 16)), (3.5, b)], (-140, 430), 4.8).draw(fr, t)
    fr.caption("Stuck? Use the Deep Sea", "Each of these powers works once, at any time.")
    return fr


END = {(0, 1): 16, (2, 2): 13, (3, 0): 12}


def slide5(t):
    fr = Frame()
    done = t > 2.0
    board(fr, END, set(END), deep=(20,), glow={20: GOLD} if done else {20: CAN})
    side(fr)
    rows = [("1 pile", "A+", GREEN), ("2 piles", "A", GREEN), ("3 piles", "A-", GREEN), ("4 or more", "Lose", RED)]
    for i, (a, b, c) in enumerate(rows):
        y = 58 + 76 * i
        hit = i == 2 and t > 3.0
        fr.rrect(450, y - 32, 160, 64, 10, (66, 74, 94) if not hit else (110, 90, 24), outline=GOLD if hit else None, width=3)
        fr.text(462, y, a, font("Bold", 18), WHITE, "lm")
        fr.text(600, y, b, font("Black", 26 if len(b) < 3 else 20), GOLD if hit else c, "rm")
    if t > 3.4:
        confetti(fr, t, 3.4, x=20, w=310, h=340)
    for (r, c), v in END.items():
        card(fr, F(v), *xy(r, c), CW, glow=GOLD if t > 2.4 else None)
    pill(fr, "3 piles: you win with an A-!", GOLD, 180, 154, ease((t - 3.2) / 0.3), 19)
    d = xy(3, 4)
    Glide(SAM, (W + 60, 430), [(2.0, (d[0] + 4, d[1] + 16))], (W + 60, 430), 3.2).draw(fr, t)
    fr.caption("Click the 20 to end the game", "Finish with 3 piles or fewer in the Ocean to win.")
    return fr


SLIDES = [(slide1, 6.0), (slide2, 6.6), (slide3, 7.0), (slide4, 6.6), (slide5, 5.8)]
if __name__ == "__main__":
    kit_cli("piranha_puzzle", SLIDES)
