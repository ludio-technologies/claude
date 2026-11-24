#!/usr/bin/env python3
"""Quick Rules carousel for Hot Streak (two rows of face-down cards, call higher or lower)."""
from qr_kit import *

CLOUD = "https://res.cloudinary.com/liars-club/image/upload/"
P = CLOUD + "images/zee_games/hot_streak/"
TABLE = art(P + "table_light.jpg", 620)
BACKS = {"red": art(P + "cardback_red.png", 200), "blue": art(P + "cardback_blue.png", 200)}
CALL = {k: art(P + f"call_{n}.png", 260) for k, n in (("H", "higher"), ("L", "lower"), ("F", "freeze"))}
TR, TB = (216, 50, 50), (78, 193, 208)
CW = 76
SUIT = {"H": "hearts", "D": "diamonds", "C": "clubs", "S": "spades"}
Q = "Out of 100 American adults, how many own a smartphone?"


def C(code):
    return art(CLOUD + f"images/standard_cards/{SUIT[code[-1]]}_{code[:-1]}.png", 200)


def xy(row, col):
    return 64 + 85.3 * col, [72, 184, 298][row]


def row(fr, t, team, cards, up, flips=(), next_i=None, base=None):
    """cards: codes; up: how many start face up; flips: [(time, index)] turning over."""
    r = 0 if team == "red" else 1
    ft = {i: tm for tm, i in flips}
    for j in range(7):
        x, y = xy(r, j)
        code = cards[j] if j < len(cards) else None
        glow = GOLD if j in (next_i, base) else None
        if j < up:
            card(fr, C(code), x, y, CW, glow=glow)
        elif j in ft and t >= ft[j]:
            sq, front = flip_at(t, ft[j])
            card(fr, C(code) if front else BACKS[team], x, y, CW, flip=sq, glow=glow)
        else:
            card(fr, BACKS[team], x, y, CW, glow=glow)


def calls(fr, show="HL", lit=None):
    for k, col in (("H", 2), ("L", 3), ("F", 4)):
        if k in show:
            x, y = xy(2, col)
            card(fr, CALL[k], x, y, CW, glow=(226, 150, 0) if lit == k else None)


def board(fr):
    table(fr, TABLE, 20, 14, 600, 348, dark=0.03)


def side(fr, s, col, cx=124, y=298, k=1.0, size=16):
    pill(fr, s, col, cx, y, k, size)


R1 = ["5S", "9H", "6C", "JD", "4S", "KH", "8C"]
CALLS1 = ["H", "L", "H", "L", "H", "L"]
B1 = ["6D"]


def slide1(t):
    fr = Frame()
    board(fr)
    flips = [(1.0 + 0.8 * i, i + 1) for i in range(6)]
    i = int((t - 0.6) / 0.8) if t > 0.6 else -1
    cur = i if 0 <= i < 6 else None
    row(fr, t, "red", R1, 1, flips, next_i=cur + 1 if cur is not None else None)
    row(fr, t, "blue", B1, 1)
    calls(fr, lit=CALLS1[cur] if cur is not None else None)
    side(fr, "Red's row", TR, 110)
    if cur is not None:
        side(fr, f"Card {cur + 2} of 7", WHITE, 500)
    pill(fr, "Red clears the row!", GOLD, 320, 184, ease((t - 5.9) / 0.35), 26)
    fr.caption("Clear your row of cards", "Call each card higher or lower than the last. Aces are high.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr)
    fr.shadow_rrect(44, 38, 200, 278, 12, (255, 248, 238), drop=3)
    f = font("Bold", 24)
    rows = wrap(fr, Q, f, 170)
    for i, r in enumerate(rows):
        fr.text(144, 177 + (i - (len(rows) - 1) / 2) * 33, r, f, INK)
    lit = t > 3.6
    card(fr, CALL["H"], 320, 130, 108, glow=(226, 150, 0) if lit else None)
    card(fr, CALL["L"], 442, 130, 108)
    k = ease((t - 1.2) / 0.35)
    if k > 0.05:
        z = back(k)
        fr.shadow_rrect(556 - 50 * z, 130 - 72 * z, 100 * z, 144 * z, 10, TB, WHITE, 3)
        if z > 0.9:
            fr.text(556, 106, "Blue says", font("Bold", 17), INK)
            fr.text(556, 142, "80", font("Black", 40), INK)
    pill(fr, "Real answer: 91", WHITE, 535, 226, ease((t - 4.4) / 0.3), 17)
    pill(fr, "1. One team types a number", TB, 420, 270, ease((t - 0.4) / 0.3) * (t < 2.4), 19, ink=INK)
    pill(fr, "2. The other calls it", TR, 420, 270, ease((t - 2.4) / 0.3) * (t < 5.0), 19)
    pill(fr, "Red was right: Red takes control!", GOLD, 420, 280, ease((t - 5.0) / 0.3), 19)
    Glide(("Sam", TR), (W + 60, 340), [(3.6, (330, 182))], (W + 60, 320), 4.6).draw(fr, t)
    fr.caption("Win the question first", "Answers run from 0 to 100. An exact number wins control.")
    return fr


R3 = ["8C", "QD", "5S", "3H"]


def slide3(t):
    fr = Frame()
    board(fr)
    flips = [(1.2, 1), (2.5, 2), (3.8, 3)]
    swept = t > 5.0
    nxt = None if t > 3.8 else 3 if t > 2.5 else 2 if t > 1.2 else 1
    if not swept:
        row(fr, t, "red", R3, 1, flips, next_i=nxt)
    else:
        row(fr, t, "red", R3, 1, base=0)
        for j in (1, 2, 3):
            x0, y0 = xy(0, j)
            x, y = fly(t, 5.0 + 0.08 * j, (x0, y0), (x0 + 40, -90), 0.45)
            if y > -80:
                card(fr, C(R3[j]), x, y, CW)
    row(fr, t, "blue", B1, 1, base=0 if t > 6.2 else None)
    blue = t > 6.2
    lit = None if t > 4.6 else "H" if t > 3.2 else "L" if t > 1.9 else "H" if t > 0.6 else None
    calls(fr, lit=lit)
    side(fr, "Blue's turn" if blue else "Red's turn", TB if blue else TR, 110)
    for tm, j, s, c in ((1.6, 1, "Right!", GREEN), (2.9, 2, "Right!", GREEN), (4.2, 3, "Miss!", RED)):
        x, y = xy(0, j)
        pill(fr, s, c, x, y + 36, window(t, tm, 5.0, 0.2), 15)
    pill(fr, "The other team gets one turn", WHITE, 440, 184, window(t, 6.2, 9), 18)
    fr.caption("A miss sends you back", "You lose every card you turned. The same rank is a miss too!")
    return fr


B4 = ["6D", "3C", "10H"]


def slide4(t):
    fr = Frame()
    board(fr)
    flips = [(1.0, 1), (2.6, 2)]
    frozen = t > 4.1
    nxt = None if t > 2.6 else 2 if t > 1.3 else 1
    row(fr, t, "red", ["8C"], 1)
    row(fr, t, "blue", B4, 1, flips, next_i=None if frozen else nxt, base=2 if frozen else None)
    lit = "F" if t > 4.1 else "H" if 2.2 < t < 3.2 else "L" if 0.6 < t < 1.4 else None
    calls(fr, "HLF" if t > 1.7 else "HL", lit)
    side(fr, "Blue's turn", TB, 110)
    x, y = xy(1, 2)
    pill(fr, "New base card", GOLD, x, y + 48, ease((t - 4.4) / 0.3), 16)
    pill(fr, "Safe! Now a new question", WHITE, 470, 72, ease((t - 5.0) / 0.3), 18)
    fx, fy = xy(2, 4)
    Glide(("Priya", TB), (W + 60, 340), [(4.1, (fx + 10, fy + 10))], (W + 60, 340), 5.2).draw(fr, t)
    fr.caption("Or freeze to keep your cards", "After one right call, you can stop. The other team doesn't play.")
    return fr


R5 = ["8C", "JD", "6S", "10S", "7D"]


def slide5(t):
    fr = Frame()
    board(fr)
    confetti(fr, t, 4.3, h=340)
    row(fr, t, "red", R5, 4, [(3.0, 4)], next_i=4)
    row(fr, t, "blue", B4, 3)
    calls(fr, "HL", "H" if t > 2.3 else None)
    side(fr, "Question 4 of 4", (58, 44, 70), 110, k=1.0, size=16)
    fx, fy = xy(2, 4)
    if t > 0.6:
        card(fr, CALL["F"], fx, fy, CW, dim=0.5)
        a = ease((t - 0.6) / 0.3) * 30
        for s in (1, -1):
            fr.d.line([(S(fx - a), S(fy - s * a)), (S(fx + a), S(fy + s * a))], fill=RED, width=S(8))
    x, y = xy(0, 4)
    pill(fr, "Miss!", RED, x, y + 36, ease((t - 3.5) / 0.25), 16)

    pill(fr, "Blue wins the round!", GOLD, 320, 184, ease((t - 4.3) / 0.35), 26)
    hx, hy = xy(2, 2)
    Glide(("Sam", TR), (W + 60, 340), [(2.3, (hx + 10, hy + 12))], (W + 60, 340), 3.4).draw(fr, t)
    fr.caption("The last question is sudden death", "No freezing, and any miss gives the round to the other team.")
    return fr


ROUNDS = [(7, "blue", 1.0), (7, "red", 2.6), (5, "red", 4.2)]


def slide6(t):
    fr = Frame()
    red = sum(1 for _, w, tm in ROUNDS if w == "red" and t > tm)
    blue = sum(1 for _, w, tm in ROUNDS if w == "blue" and t > tm)
    team_pills(fr, [("Team Red", red, TR), ("Team Blue", blue, TB)], active=0 if t > 4.8 else None)
    table(fr, TABLE, 20, 62, 600, 300, dark=0.03)
    confetti(fr, t, 4.8, y=62, h=290)
    for i, (n, w, tm) in enumerate(ROUNDS):
        y = 112 + 100 * i
        on = t > tm - 1.0
        fr.text(40, y, f"Round {i + 1}", font("Black", 22), INK if on else (170, 168, 162), "lm")
        if on:
            for j in range(n):
                k = clamp01((t - tm + 0.9 - 0.1 * j) / 0.15)
                card(fr, BACKS[w], 168 + 50 * j, y, 44, scale=max(0.05, k))
        pill(fr, "Blue" if w == "blue" else "Red", TB if w == "blue" else TR, 566, y, ease((t - tm) / 0.3), 20)

    pill(fr, "Team Red wins the match!", GOLD, 320, 212, ease((t - 5.0) / 0.35), 26)
    fr.caption("Win two of three rounds", "Each round you win is a point for everyone on your team.")
    return fr


SLIDES = [(slide1, 7.4), (slide2, 7.2), (slide3, 8.2), (slide4, 7.0), (slide5, 6.4), (slide6, 7.0)]
if __name__ == "__main__":
    kit_cli("hot_streak", SLIDES)
