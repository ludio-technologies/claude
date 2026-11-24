#!/usr/bin/env python3
"""Quick Rules carousel for Turing Test."""
from party_kit import *

B = CLOUD + "images/zee_games/turing_test/"
BOARD = art(B + "board.jpg", 700)
HUMAN, GUESSER, ANDROID = art(B + "human.png"), art(B + "guesser.png"), art(B + "android.png")
CYAN, PINK, AMBER, DARK, TILE = (63, 224, 208), (232, 84, 152), (255, 184, 77), (15, 27, 45), (24, 42, 70)
SCALE = "Life events: 1 = not memorable, 10 = unforgettable"
EX = [("Priya", "My wedding day"), ("Alex", "The time I skydived"), ("Maya", "A fun road trip")]
WHO = ["Sam", "Priya", "Alex", "Maya"]       # Sam = Guesser, Maya = Android, code = 9


def bg(fr):
    table(fr, BOARD, 20, 14, 600, 342, dark=0.0)


def scale(fr, y=38):
    fr.text(320, y, SCALE, font("Black", 18), AMBER)


def nums(fr, y, code=None, pick=None, k=1.0, pick_col=WHITE):
    for i in range(10):
        x = 36 + i * 57
        c = i + 1 == code and k > 0
        p = i + 1 == pick
        fr.rrect(x, y, 51, 54, 9, mix(TILE, AMBER, k) if c else TILE, outline=pick_col if p else CYAN, width=5 if p else 2)
        fr.text(x + 25.5, y + 27, str(i + 1), font("Black", 24), INK if c and k > 0.5 else WHITE)


def nx(n):
    return 36 + (n - 1) * 57 + 25


def face(fr, img, cx, cy, d, col=None, k=1.0):
    d = d * min(1.0, k)
    if d < 6:
        return
    if col:
        fr.ellipse(cx, cy, d / 2 + 4, d / 2 + 4, col)
    tt = thumb(img, round(d), round(d), round(d / 2))
    fr.im.paste(tt, (S(cx) - tt.width // 2, S(cy) - tt.height // 2), tt)


def tag(fr, n, cx, cy):
    f = font("Black", 16)
    tw = fr.textw(n, f) + 22
    fr.rrect(cx - tw / 2, cy - 13, tw, 26, 13, NAMES[n])
    fr.text(cx, cy, n, f, WHITE)


def seat4(fr, y=256, d=86, reveal=False, labels=None):
    """Everyone's role portrait: the Android looks like a Human until revealed."""
    for i, n in enumerate(WHO):
        cx = 98 + i * 148
        face(fr, GUESSER if i == 0 else ANDROID if reveal and i == 3 else HUMAN, cx, y, d, PINK if reveal and i == 3 else None)
        tag(fr, n, cx, y + d / 2 + 16)
        if labels and i in labels:
            s, c, k = labels[i]
            pill(fr, s, c, cx + 50, y - d / 2 + 8, k, 16, ink=INK)


def slide1(t):
    fr = Frame()
    bg(fr)
    scale(fr)
    k = ease((t - 1.0) / 0.4)
    nums(fr, 66, code=9, k=k)
    pill(fr, "THE CODE", AMBER, nx(9), 142, (t - 1.2) / 0.3, 15)
    seat4(fr, y=250, d=92)
    for i in (1, 2, 3):
        pill(fr, "9", AMBER, 98 + i * 148 + 44, 208, (t - 1.8 - 0.2 * i) / 0.3, 18)
    pill(fr, "?", WHITE, 98 + 44, 208, (t - 2.8) / 0.3, 18)
    fr.caption("Crack the secret code", "Everyone but the Guesser sees it. A new Guesser every round.")
    return fr


def slide2(t):
    fr = Frame()
    bg(fr)
    scale(fr, 36)
    pill(fr, "The code is 9, but Sam can't see it", AMBER, 320, 70, 1, 16)
    for i, (n, s) in enumerate(EX):
        y = 96 + i * 84
        t0 = 0.5 + 0.35 * i
        face(fr, HUMAN, 82, y + 38, 74)
        fr.shadow_rrect(138, y, 450, 76, 12, WHITE)
        tag(fr, n, 190, y + 20)
        shown = s[:max(0, int((t - t0) * 9))]
        fr.text(363, y + 48, shown, font("Bold", 23), INK)

    fr.caption("Give a real example", "Type something that fits the code. The Guesser reads them all.")
    return fr


def slide3(t):
    fr = Frame()
    bg(fr)
    flip, front = flip_at(t, 0.9, 0.6)
    d = 190
    im = ANDROID if front else HUMAN
    if flip > 0.05:
        tt = thumb(im, d, d, d // 2)
        tt = tt.resize((max(1, int(tt.width * flip)), tt.height))
        fr.im.paste(tt, (S(146) - tt.width // 2, S(146) - tt.height // 2), tt)
    tag(fr, "Maya", 146, 268)
    text_card(fr, EX[2][1], 284, 44, 300, 74, 24, outline=PINK if t > 1.6 else None)
    for i, (n, s) in enumerate([("9", "The code"), ("6", "Where it points")]):
        a = 2.0 + 1.0 * i
        pill(fr, s + ": " + n, AMBER if i == 0 else PINK, 434, 160 + 46 * i, (t - a) / 0.3, 20, ink=INK if i == 0 else WHITE)
    pill(fr, "Lie a little, but don't get caught!", WHITE, 320, 322, (t - 4.0) / 0.3, 19)
    fr.caption("One Android (two with 8+ players)", "They steer the Guesser away. Even the Guesser can be the Android!")
    return fr


def examples(fr, y=62):
    for i, (n, s) in enumerate(EX):
        x = 34 + i * 194
        text_card(fr, s, x, y, 184, 74, 18, foot=n, foot_col=NAMES[n])


def slide4(t):
    fr = Frame()
    bg(fr)
    confetti(fr, t, 3.0)
    scale(fr)
    examples(fr)
    hit = t >= 2.0
    nums(fr, 152, code=9 if t >= 2.4 else None, pick=9 if hit else None)
    k = (t - 3.0) / 0.3
    seat4(fr, y=270, d=86, reveal=t >= 3.0, labels={0: ("+2", GREEN, k), 1: ("+2", GREEN, k), 2: ("+2", GREEN, k), 3: ("0", GRAY, k)})
    Glide(("Sam", NAMES["Sam"]), (-140, 300), [(2.0, (nx(9) + 12, 196))], (W + 60, 210), 3.2).draw(fr, t)
    fr.caption("Right number: humans score 2", "The Guesser can ask questions first, then clicks one number.")
    return fr


def slide5(t):
    fr = Frame()
    bg(fr)
    scale(fr)
    nums(fr, 62, code=9, pick=6, k=ease((t - 0.8) / 0.3), pick_col=RED)
    pill(fr, "Sam guessed 6", RED, nx(6), 140, 1, 15)
    pill(fr, "It was 9", AMBER, nx(9), 140, (t - 0.9) / 0.3, 15)
    rev = t >= 3.6
    k = (t - 4.0) / 0.3
    seat4(fr, y=248, d=92, reveal=rev, labels={i: ("+1", GREEN, k) for i in range(3)} if rev else None)
    if not rev:
        for i, (n, a, dx) in enumerate([("Sam", 1.8, -34), ("Priya", 2.2, 0), ("Alex", 2.6, 34)]):
            if t >= a:
                z = back((t - a) / 0.25)
                fr.ellipse(542 + dx, 182, 14 * z, 14 * z, NAMES[n], WHITE, 2)

        z = back((t - 2.9) / 0.25) if t >= 2.9 else 0
        if z:
            fr.ellipse(394, 182, 14 * z, 14 * z, NAMES["Maya"], WHITE, 2)
    else:
        pill(fr, "Android caught!", PINK, 542, 180, (t - 3.7) / 0.3, 16, ink=WHITE)
    fr.caption("Wrong number: find the Android", "Catch them and humans score 1. Miss, and the Android scores 2.")
    return fr


def slide6(t):
    fr = Frame()
    bg(fr)
    confetti(fr, t, 3.4)
    step = min(3, int(t / 0.8))
    end = t >= 3.4
    final = [3, 7, 4, 3]
    for i, n in enumerate(WHO):
        cx = 98 + i * 148
        g = i == step and not end
        face(fr, GUESSER if g else HUMAN, cx, 130, 128, AMBER if (g or (end and i == 1)) else None)
        tag(fr, n, cx, 222)
        if end:
            pill(fr, f"{final[i]} points", AMBER if i == 1 else TILE, cx, 270, (t - 3.4) / 0.3, 18)
    if end:
        crown(fr, 246, 54, 50 * back((t - 3.5) / 0.3))
    pill(fr, "A new Android is drawn every round", PINK, 320, 322, (t - 0.8) / 0.3, 17, ink=WHITE)
    fr.caption("Everyone gets to guess", "Then the host can end the game. Most points wins!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.0), (slide3, 5.4), (slide4, 5.4), (slide5, 6.0), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("turing_test", SLIDES)
