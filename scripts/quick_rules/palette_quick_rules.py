#!/usr/bin/env python3
"""Quick Rules carousel for Palette."""
from party_kit import *

P = CLOUD + "images/zee_games/palette/"
SW = [[art(P + f"sw_{r}_{c}.png", 240) for c in range(12)] for r in range(8)]
PAPER, AMBER = (242, 241, 238), (246, 196, 74)
CW, CH, BX, BY = 36, 38, 30, 34
RC = lambda s: ("ABCDEFGH".index(s[0]), int(s[1:]) - 1)
# Secret D2. First guesses: Sam E1 (1 step), Priya F1 (2 steps), Alex C12 (2 steps, wrapping).
# Second guesses: Sam D2 (exact), Priya E2 (1 step), Alex C2 (1 step).
G1 = [("Sam", "E1", 2.6), ("Priya", "F1", 3.2), ("Alex", "C12", 3.8)]
G2 = [("Sam", "D2", 2.6), ("Priya", "E2", 3.2), ("Alex", "C2", 3.8)]


def at(s):
    r, c = RC(s)
    return BX + c * CW + CW / 2 - 1, BY + r * CH + CH / 2 - 1


def board(fr):
    fr.rrect(20, 24, 12 * CW + 18, 8 * CH + 18, 12, PAPER)
    for r in range(8):
        for c in range(12):
            im = thumb(SW[r][c], CW - 2, CH - 2, 5)
            fr.im.paste(im, (S(BX + c * CW), S(BY + r * CH)), im)


def star(fr, cx, cy, r, col=WHITE):
    p = []
    for i in range(10):
        a, q = -math.pi / 2 + i * math.pi / 5, r if i % 2 == 0 else r * 0.45
        p.append((S(cx + q * math.cos(a)), S(cy + q * math.sin(a))))
    fr.d.polygon(p, fill=col, outline=INK)


def ring_at(fr, s, col=AMBER):
    x, y = at(s)
    fr.rrect(x - CW / 2 - 1, y - CH / 2 - 1, CW, CH, 7, None, outline=col, width=4)


def guesses(fr, t, gs, dx=0):
    for n, s, g in gs:
        x, y = at(s)
        pill(fr, n, NAMES[n], x, y, (t - g) / 0.25, 13, ink=WHITE)


def side(fr, clue=None, k=1.0, label="Cluegiver"):
    cam(fr, "Maya", 488, 40, 122, 108, border=AMBER)
    pill(fr, label, AMBER, 549, 40, 1, 14)
    if clue:
        speech(fr, clue, 549, 188, k, size=20, tail="up", maxw=118)


def slide1(t):
    fr = Frame()
    if t < 2.8:
        fr.rrect(20, 24, 450, 322, 12, PAPER)
        for i, s in enumerate(["F5", "D2", "G8", "B10"]):
            r, c = RC(s)
            x, y = 110 + (i % 2) * 140, 54 + (i // 2) * 136
            k = back((t - 0.15 * i) / 0.35)
            on = s == "D2" and t > 1.8
            if on:
                fr.rrect(x - 5, y - 5, 130, 130, 18, AMBER)
            if k > 0.05:
                fr.paste(SW[r][c], x + 60, y + 60, 120, scale=min(k, 1.0), center=True)
            if on:
                star(fr, x + 60, y + 52, 26)
        side(fr)
        Glide(("Maya", NAMES["Maya"]), (W + 60, 300), [(1.8, (268, 146))]).draw(fr, t)
    else:
        board(fr)
        side(fr)
        x, y = at("D2")
        ring_at(fr, "D2")
        star(fr, x, y, 15 * back((t - 2.9) / 0.35))
        speech(fr, "Only Maya sees the star", 549, 190, (t - 3.3) / 0.3, size=17, tail=None, maxw=112)
    fr.caption("Pick a secret color", "The cluegiver chooses from 4 swatches and gets a private star.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr)
    side(fr, "sunset", (t - 0.7) / 0.3)
    fr.text(549, 258, "One word", font("Black", 18), WHITE)
    guesses(fr, t, G1)
    for (n, s, g), st in zip(G1, [(-140, 300), (-140, 340), (W + 60, 250)]):
        x, y = at(s)
        Glide((n, NAMES[n]), st, [(g, (x + 12, y + 10))], (W + 60, 330) if n == "Alex" else (-140, 350), g + 0.7).draw(fr, t)
    fr.caption("Give a one-word clue", "No color names, no light or dark. Everyone clicks their guess.")
    return fr


def slide3(t):
    fr = Frame()
    board(fr)
    side(fr, "ripe mango", (t - 0.7) / 0.3)
    fr.text(549, 258, "Two words", font("Black", 18), WHITE)
    if t < 1.9:
        guesses(fr, 9, G1)
    guesses(fr, t, G2)
    for (n, s, g), st in zip(G2, [(-140, 300), (-140, 340), (W + 60, 250)]):
        x, y = at(s)
        Glide((n, NAMES[n]), st, [(g, (x + 12, y + 10))], (W + 60, 330) if n == "Alex" else (-140, 350), g + 0.7).draw(fr, t)
    fr.caption("Then a two-word clue", "If nobody has found it, everyone gets one more guess.")
    return fr


def slide4(t):
    """5 x 5 window around D2: column 12 wraps round to sit beside column 1."""
    fr = Frame()
    fr.rrect(150, 18, 340, 340, 14, PAPER)
    rows, cols = range(1, 6), [11, 0, 1, 2, 3]
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            x, y = 158 + j * 65, 26 + i * 65
            im = thumb(SW[r][c], 62, 62, 8)
            fr.im.paste(im, (S(x), S(y)), im)
            d = max(abs(i - 2), abs(j - 2))
            k = back((t - 0.6 - d * 0.9) / 0.35)
            if t > 0.6 + d * 0.9:
                fr.ellipse(x + 28, y + 26, 17 * k, 17 * k, [AMBER, WHITE, (205, 210, 220)][d])
                if k > 0.7:
                    fr.text(x + 28, y + 26, str(3 - d), font("Black", 22), INK)
            if d == 0:
                fr.rrect(x - 3, y - 3, 68, 68, 10, None, outline=AMBER, width=5)
    pill(fr, "Exact: 3", AMBER, 84, 90, (t - 0.6) / 0.3, 17)
    pill(fr, "1 step: 2", WHITE, 84, 180, (t - 1.5) / 0.3, 17)
    pill(fr, "2 steps: 1", (205, 210, 220), 84, 270, (t - 2.4) / 0.3, 17)
    if t > 3.4:
        pill(fr, "12 is next to 1", GREEN, 564, 180, (t - 3.4) / 0.3, 15)
        fr.rrect(155, 20, 66, 334, 10, None, outline=GREEN, width=4)
    fr.caption("The closer, the more you score", "Diagonals count as one step, and the sides wrap around.")
    return fr


def slide5(t):
    fr = Frame()
    fr.rrect(20, 14, 600, 206, 14, PAPER)
    confetti(fr, t, 4.6, h=206)
    r, c = RC("D2")
    fr.rrect(40, 43, 148, 148, 22, AMBER)
    fr.paste(SW[r][c], 46, 49, 136)
    star(fr, 114, 108, 28)
    fr.text(400, 46, "Round over: it was D2!", font("Black", 24), INK)
    lines = [("Within one step: 4 guesses", 0.8), ("Maya, the cluegiver: +4", 1.8)]
    for i, (s, a) in enumerate(lines):
        pill(fr, s, [WHITE, AMBER][i], 400, 100 + 44 * i, (t - a) / 0.3, 19)
    pill(fr, "Most points wins!", GREEN, 400, 190, (t - 4.6) / 0.3, 19, ink=INK)
    p = [5, 3, 3, 4]                              # the round: 2+3, 1+2, 1+2, 1+3
    base = [6, 4, 7, 8]
    on = [t > 3.0, t > 3.0, t > 3.0, t > 2.2]
    k = window(t, 2.2, 4.4)
    names = ["Sam", "Priya", "Alex", "Maya"]
    seats(fr, [(n, base[i] + (p[i] if on[i] else 0)) for i, n in enumerate(names)], y=234, h=118,
          active=3 if t < 4.6 else None, gold=(3,) if t > 4.6 else (),
          badges={i: (f"+{p[i]}", GREEN, 1) for i in range(4) if on[i]} if t < 4.6 else None)
    fr.caption("Good clues score too", "The cluegiver gets +1 for every guess within one step.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.6), (slide3, 5.6), (slide4, 5.4), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("palette", SLIDES)
