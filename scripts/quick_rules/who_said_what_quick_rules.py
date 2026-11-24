#!/usr/bin/env python3
"""Quick Rules carousel for Who Said What?"""
from party_kit import *

B = CLOUD + "images/zee_games/who_said_that/"
WALL, BOARD = art(B + "wallpaper.jpg", 700), art(B + "board.jpg", 700)
TEAL, AMBER, DONE = (78, 205, 196), (255, 184, 77), (95, 210, 120)
PROMPT = "Things a cat would say if it could talk"
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]               # turn order
CARDS = [("Pet me. Just once.", "Maya"), ("I meant to fall.", "Alex"), ("That box is mine.", "Sam"),
         ("Dinner was late.", "Leo"), ("I need more naps.", "Priya")]
SPOT = [(36, 54), (230, 54), (424, 54), (133, 142), (327, 142)]
CAM = {n: (28 + i * 118, 244) for i, n in enumerate(WHO)}


def bubbles(fr, t=9, pop=False, matched=(), last=None, pick=None):
    """Answer cards drawn as numbered speech bubbles."""
    for i, (s, who) in enumerate(CARDS):
        x, y = SPOT[i]
        k = back((t - 0.15 * i) / 0.35) if pop else 1
        if k <= 0.05:
            continue
        z = min(k, 1.06)
        col = DONE if i == last else TEAL if i in matched else WHITE
        named = i in matched or i == last
        w, h = 180 * z, 70 * z
        x0, y0 = x + 90 - w / 2, y + 35 - h / 2
        fr.d.polygon([(S(x + 26), S(y + 60)), (S(x + 50), S(y + 60)), (S(x + 24), S(y + 80))], fill=col)
        fr.rrect(x0, y0, w, h, 14, col, outline=GOLD if pick == i else None, width=5)
        if z < 0.85:
            continue
        fr.ellipse(x + 16, y + 16, 11, 11, (45, 42, 74))
        fr.text(x + 16, y + 16, str(i + 1), font("Black", 13), WHITE)
        f = font("Bold", 17)
        rs = wrap(fr, s, f, 146)
        top = y + (35 if not named else 26) - (len(rs) - 1) * 9
        for j, r in enumerate(rs):
            fr.text(x + 98, top + j * 18, r, f, INK)
        if named:
            f2 = font("Black", 13)
            tw = fr.textw(who, f2) + 18
            fr.rrect(x + 98 - tw / 2, y + 50 - 3, tw, 19, 9, NAMES[who])
            fr.text(x + 98, y + 56.5, who, f2, WHITE)


def cams(fr, out=(), turn=None, last=None, score=None, badge=None):
    for n, (x, y) in CAM.items():
        cam(fr, n, x, y, 110, 94, border=DONE if n == last else TEAL if n in out else AMBER if n == turn else None,
            dim=0.0)
        if score is not None:
            fr.ellipse(x + 94, y + 16, 14, 14, (45, 42, 74))
            fr.text(x + 94, y + 16, str(score[n]), font("Black", 16), WHITE)
        if badge and badge[0] == n:
            pill(fr, badge[1], DONE, x + 55, y - 2, badge[2], 17, ink=INK)


def head(fr, s=PROMPT, col=AMBER):
    fr.text(320, 34, s, font("Black", 18), col)


def slide1(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 342, dark=0.0)
    head(fr)
    if t < 2.6:
        fr.shadow_rrect(110, 80, 420, 110, 14, PANEL, mix(PANEL, WHITE, 0.3), 2)
        fr.text(320, 108, "Your answer", font("Black", 20), WHITE)
        fr.rrect(130, 130, 380, 44, 10, WHITE)
        s = CARDS[2][0]
        shown = s[:max(0, int((t - 0.5) * 12))]
        fr.text(320, 152, shown + ("|" if int(t * 3) % 2 and len(shown) < len(s) else ""), font("Bold", 20), INK)
    else:
        bubbles(fr, t - 2.6, pop=True)
    for i, (n, (x, y)) in enumerate(CAM.items()):
        cam(fr, n, x, y, 110, 94)
        if t < 2.6:
            pill(fr, "Submitted", DONE, x + 55, y - 2, (t - 1.2 - [1.2, 0.3, 0.6, 0.9, 0.0][i]) / 0.2, 13, ink=INK)
    fr.caption("Answer in secret", "Everyone types one answer. They land on the board, shuffled.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, BOARD, 20, 14, 600, 342, dark=0.0)
    ok = t >= 3.0
    head(fr, "Sam's turn" if not ok else "Correct! Alex wrote it", AMBER if not ok else TEAL)
    bubbles(fr, pick=1 if 1.2 <= t < 3.0 else None, matched=(1,) if ok else ())
    cams(fr, out=("Alex",) if ok else (), turn="Sam", badge=("Sam", "+1", (t - 3.3) / 0.3) if ok else None)
    x, y = CAM["Alex"]
    Glide(("Sam", NAMES["Sam"]), (-140, 250), [(1.2, (396, 112)), (2.6, (x + 18, y + 70))], (W + 60, 330), 4.2).draw(fr, t)
    fr.caption("Guess who wrote what", "Click an answer, then its author's camera. Right guess: +1.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, BOARD, 20, 14, 600, 342, dark=0.0)
    bad, nxt = t >= 2.8, t >= 4.2
    head(fr, "Priya's turn" if not bad else "Nope! No points" if not nxt else "Maya's turn",
         AMBER if not bad or nxt else (255, 110, 110))
    bubbles(fr, pick=0 if 1.0 <= t < 2.8 else None, matched=(1,))
    cams(fr, out=("Alex",), turn="Priya" if not nxt else "Maya")
    xA, yA = CAM["Alex"]
    pill(fr, "Out", TEAL, xA + 55, yA - 2, (t - 3.6) / 0.3, 15, ink=INK)
    x, y = CAM["Leo"]
    Glide(("Priya", NAMES["Priya"]), (-140, 250), [(1.0, (202, 112)), (2.4, (x + 18, y + 70))], (W + 60, 330), 3.6).draw(fr, t)
    fr.caption("One guess, then pass the turn", "If your answer gets matched to you, you stop guessing this round.")
    return fr


def slide4(t):
    """Maya gets Sam (3), Leo gets Maya (1), Priya gets Leo (4): only Priya is left."""
    fr = Frame()
    table(fr, BOARD, 20, 14, 600, 342, dark=0.0)
    steps = [(0.8, 2, "Sam", "Maya"), (1.8, 0, "Maya", "Leo"), (2.8, 3, "Leo", "Priya")]
    matched, out, score = [1], ["Alex"], {"Sam": 1, "Priya": 0, "Alex": 0, "Maya": 0, "Leo": 0}
    for a, i, n, g in steps:
        if t >= a:
            matched.append(i)
            out.append(n)
            score[g] += 1
    turn = "Maya" if t < 0.8 else "Leo" if t < 1.8 else "Priya" if t < 2.8 else None
    end = t >= 3.6
    if t >= 4.0:
        score["Priya"] += 2
    confetti(fr, t, 4.0)
    head(fr, f"{turn}'s turn" if turn else "Only one answer left!", AMBER if turn else DONE)
    bubbles(fr, matched=matched, last=4 if end else None)
    b = None
    for a, i, n, g in steps:
        if a <= t < a + 0.8:
            b = (g, "+1", (t - a) / 0.2)
    if t >= 4.0:
        b = ("Priya", "+2", (t - 4.0) / 0.3)
    cams(fr, out=out, turn=turn, last="Priya" if end else None, score=score, badge=b)
    fr.caption("Last one hidden: +2 points", "If nobody has worked out which answer is yours, you score big.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 342, dark=0.0)
    confetti(fr, t, 3.4)
    pts = [("Priya", 9), ("Sam", 7), ("Leo", 6), ("Maya", 5), ("Alex", 3)]     # 5 rounds x 6 points
    for i, (n, p) in enumerate(pts):
        y = 34 + i * 63
        k = ease((t - 0.4 - 0.3 * (4 - i)) / 0.6)
        cam(fr, n, 44, y, 62, 54, border=GOLD if i == 0 and t > 3.2 else None)
        w = 430 * p / 9 * k
        fr.rrect(122, y + 8, max(44, w), 38, 12, GOLD if i == 0 and t > 3.2 else TEAL)
        if k > 0.5:
            fr.text(122 + max(44, w) - 24, y + 27, str(p), font("Black", 22), INK)
    if t > 3.2:
        crown(fr, 582, 60, 44 * back((t - 3.2) / 0.3))
    fr.caption("Most points wins", "Everyone gets to go first. Then the host can end the game.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.0), (slide3, 5.4), (slide4, 6.0), (slide5, 5.4)]
if __name__ == "__main__":
    kit_cli("who_said_what", SLIDES)
