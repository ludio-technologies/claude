#!/usr/bin/env python3
"""Quick Rules carousel for Bingo. Every ball and card is the game's own art."""
from doodles_kit import arc
from party_kit import *

BI = CLOUD + "images/bingo/"
BALL = lambda n: art(BI + f"{n}.png", 200)
CARDS = {"Priya": art(BI + "1.png", 600), "Alex": art(BI + "2.png", 600), "Maya": art(BI + "3.png", 600)}
WALL = art(CLOUD + "bluury_g2d8fc.jpg", 700)
MARK = (226, 40, 60)
# card 1: B 11 4 1 10 7 | I 25 21 30 22 26 | N 41 44 * 45 39 | G 46 58 54 49 55 | O 73 66 63 72 61
CALLS = ["B11", "N33", "I21", "G49", "O61"]          # N33 is not on Priya's card
CELL = {"B11": (0, 0), "I21": (1, 1), "G49": (3, 3), "O61": (4, 4)}   # (column, row)


def bg(fr, h=340, dark=0.35):
    table(fr, WALL, 20, 14, 600, h, dark=dark)


def cell(cx, cy, size, c, r):
    return cx - size / 2 + size * (0.198 + 0.1505 * c), cy - size / 2 + size * (0.280 + 0.1503 * r)


def bingo_card(fr, img, cx, cy, size, marks=(), outline=None):
    """marks = [(col, row, 0..1 drawn)]"""
    fr.shadow_rrect(cx - size / 2, cy - size / 2, size, size, 8, WHITE, outline, 4)
    fr.paste(thumb(img, size, size, 8), cx - size / 2, cy - size / 2, size, size)
    if outline:
        fr.rrect(cx - size / 2, cy - size / 2, size, size, 8, None, outline=outline, width=4)
    for c, r, k in marks:
        x, y = cell(cx, cy, size, c, r)
        stroke(fr, arc(x, y, size * 0.066, size * 0.066, -90, 280), k, MARK, max(2, size * 0.013))


def ball(fr, n, cx, cy, d, k=1.0):
    if k > 0.05:
        fr.paste(BALL(n), cx, cy, w=d, scale=back(k), center=True)


def slide1(t):
    fr = Frame()
    bg(fr)
    cam(fr, "Sam", 236, 28, 168, 104, border=GOLD, label="Host")
    for i, (w, im) in enumerate(CARDS.items()):
        x = 126 + 194 * i
        k = ease((t - 0.5 - 0.3 * i) / 0.4)
        if k > 0.15:
            bingo_card(fr, im, x, 246, 164 * back(k))
        if k >= 1:
            fr.rrect(x - 38, 324, 76, 26, 13, NAMES[w], outline=WHITE, width=2)
            fr.text(x, 337, w, font("Bold", 15), WHITE)
    if t > 2.2:
        for i in range(3):
            x, y = cell(126 + 194 * i, 246, 164, 2, 2)
            fr.rrect(x - 13, y - 13, 26, 26, 4, None, outline=GOLD, width=4)
    pill(fr, "Free space!", GOLD, 520, 130, ease((t - 2.2) / 0.3), 16)
    fr.caption("Everyone gets a bingo card", "Except the host. The center square is free for everyone.")
    return fr


def row(fr, balls, y=322, x0=120, gap=76, d=58):
    for i, b in enumerate(balls):
        ball(fr, b, x0 + gap * i, y, d)


def slide2(t):
    fr = Frame()
    bg(fr)
    times = [0.2, 1.8, 3.4]
    done = [0.2 + 1.5, 1.8 + 1.5, 99]
    cam(fr, "Sam", 44, 40, 160, 130, border=GOLD, label="Host")
    cur = sum(t >= x for x in times) - 1
    cur = max(cur, 0)
    n = CALLS[cur]
    fr.shadow_rrect(320, 28, 280, 240, 14, (173, 216, 230), WHITE, 2)
    ball(fr, n, 460, 124, 136, ease((t - times[cur]) / 0.3) if t >= times[cur] else 0)
    button(fr, "CONTINUE", 460, 236, 200, 44, (96, 190, 110), pressed=any(0 <= t - x < 0.15 for x in done))
    speech(fr, f"{n[0]}, {n[1:]}!", 124, 214, window(t, times[cur] + 0.5, times[cur] + 1.5) if cur < 2 else ease((t - 3.9) / 0.3), tail="up", size=24)
    row(fr, [CALLS[i] for i in range(2) if t >= done[i]], x0=90)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 320), [(done[0], (500, 240)), (done[1], (500, 240))], (W + 60, 320), 4.4).draw(fr, t)
    fr.caption("The host reads out the balls", "Click CONTINUE for the next one. Called balls stay on screen.")
    return fr


def slide3(t):
    fr = Frame()
    bg(fr)
    size, cx, cy = 320, 200, 184
    call = [0.2, 1.9, 3.0]
    k1, k3 = clamp01((t - 0.9) / 0.7), clamp01((t - 3.7) / 0.7)
    bingo_card(fr, CARDS["Priya"], cx, cy, size, [(0, 0, k1), (1, 1, k3)])
    for i, b in enumerate(CALLS[:3]):
        if t >= call[i]:
            x = 420 + 72 * i
            ball(fr, b, x, 110, 66, ease((t - call[i]) / 0.3))
    pill(fr, "Priya's card", NAMES["Priya"], 492, 46, 1, 17, ink=WHITE)
    pill(fr, "Not on this card", WHITE, 492, 176, window(t, 2.1, 3.0), 16)
    timer(fr, timer_str(90 - int(t)), 459, 296)
    if t < 5.0:
        pts = []
        for tk, (c, r), k in ((0.9, (0, 0), k1), (3.7, (1, 1), k3)):
            x, y = cell(cx, cy, size, c, r)
            pts.append((x, y, tk, k))
        for x, y, tk, k in pts:
            if tk - 0.3 < t < tk + 0.9:
                a = math.radians(-90 + 370 * k)
                fr.cursor(x + size * 0.066 * math.cos(a), y + size * 0.066 * math.sin(a), ("Priya", NAMES["Priya"]))
    fr.caption("Circle what you hear", "Draw on your card. There are 90 seconds in each round.")
    return fr


LINES = {"Row": [(c, 1) for c in range(5)], "Column": [(4, r) for r in range(5)], "Diagonal": [(i, 4 - i) for i in range(5)]}


def slide4(t):
    fr = Frame()
    bg(fr)
    for i, (nm, cells) in enumerate(LINES.items()):
        t0 = 0.3 + 1.1 * i
        x = 126 + 194 * i
        marks = [(c, r, clamp01((t - t0 - 0.12 * j) / 0.25)) for j, (c, r) in enumerate(cells) if (c, r) != (2, 2)]
        bingo_card(fr, list(CARDS.values())[i], x, 140, 178, marks, GOLD if t > t0 + 0.8 else None)
        pill(fr, nm, GOLD, x, 252, ease((t - t0 - 0.8) / 0.3), 17)
    speech(fr, "BINGO!", 320, 308, ease((t - 4.0) / 0.3), tail=None, size=34, col=MARK, ink=WHITE)
    fr.caption("Five in a line? Shout BINGO!", "It can be any row, column or diagonal.")
    return fr


def slide5(t):
    fr = Frame()
    bg(fr)
    if t > 3.4:
        confetti(fr, t, 3.4)
    won = t > 2.2
    bingo_card(fr, CARDS["Priya"], 176, 184, 290, [(*CELL[c], 1.0) for c in CELL], GOLD if won else None)
    row(fr, CALLS, 44, 366, 52, 48)
    fr.shadow_rrect(336, 82, 272, 176, 14, (173, 216, 230), WHITE, 2)
    fr.text(472, 108, "Sam, is this bingo", font("Black", 19), INK)
    fr.text(472, 132, "card correct?", font("Black", 19), INK)
    for i, (s, c) in enumerate((("Correct!", (96, 190, 110)), ("Incorrect", (226, 120, 112)))):
        button(fr, s, 472, 176 + 48 * i, 216, 40, c, pressed=i == 0 and 2.2 <= t < 2.4)
    if t > 2.2:
        fr.rrect(364, 156, 216, 40, 10, None, outline=GOLD, width=4)
    pill(fr, "Priya wins the round!", GOLD, 472, 306, ease((t - 3.0) / 0.3), 19)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 330), [(2.2, (536, 182))], (W + 60, 340), 3.6).draw(fr, t)
    fr.caption("The host checks your card", "A correct card wins. If it's wrong, the calling goes on.")
    return fr


SLIDES = [(slide1, 4.6), (slide2, 5.2), (slide3, 5.6), (slide4, 5.4), (slide5, 5.6)]
if __name__ == "__main__":
    kit_cli("bingo", SLIDES)
