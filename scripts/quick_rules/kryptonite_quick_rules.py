#!/usr/bin/env python3
"""Quick Rules carousel for Kryptonite."""
from tricks_kit import *

WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
K = BASE + "images/zee_games/kryptonite/"
BACK = art(K + "cardback.png", 240)
TBL = (30, 70, 48)
COL = {"green": (47, 168, 79), "blue": (54, 110, 220), "red": (218, 66, 56), "purple": (140, 66, 172)}


def X(c, n):
    return art(K + f"{c}_{n}.png", 260)


def winner(plays):
    led = plays[0][2]
    tr = [p for p in plays if p[2] != led and p[3] > 0]
    return max(tr or plays, key=lambda p: p[3])[1]


P2 = [(0.5, 0, "red", 11), (1.2, 1, "blue", 4), (1.9, 2, "green", 7), (2.6, 3, "red", 9)]
P3 = [(0.4, 2, "blue", 3), (1.0, 3, "blue", 8), (1.6, 0, "blue", 10), (2.2, 1, "blue", 2)]
assert winner(P2) == 2 and winner(P3) == 0 and all(seats_around(p) for p in (P2, P3)) and P3[0][1] == 2
HAND = [("green", 3), ("green", 1), ("blue", 4), ("blue", 2), ("blue", 9), ("red", 8), ("red", 5), ("purple", 11), ("purple", 6)]
SAFE = [("blue", 7), ("blue", 11), ("red", 2), ("red", 6), ("purple", 1), ("purple", 8), ("purple", 11)]
PAIN = [("green", 2), ("green", 3)]          # captured green 2, plus the weakness card itself
PTS = len(SAFE) - sum(n for _, n in PAIN)
assert PTS == 2 and (len(SAFE) + len(PAIN) - 1) % 4 == 0


def led(fr, c, k):
    pill(fr, f"{c.upper()} was led", COL[c], 320, 34, k, 16, ink=WHITE)


def slide1(t):
    fr = Frame()
    table(fr, color=TBL)
    when = [2.3, 2.2, 2.8, 3.2]
    seats(fr, [(w, "") for w in WHO])
    for j, (c, n) in enumerate(HAND):
        x0, y0 = 60 + 65 * j, 116
        if j == 0:
            x, y = fly(t, 2.2, (x0, y0 - (12 if t > 1.0 else 0)), (SX[1], 318), 0.6)
            sq, front = flip_at(t, 2.2, 0.5)
            w = lerp(60, 40, ease((t - 2.2) / 0.6))
            if t < 2.2:
                card(fr, X(c, n), x, y, w, glow=GOLD if t > 1.0 else None)
            else:
                card(fr, BACK if front else X(c, n), x, y, w, flip=sq)
        else:
            card(fr, X(c, n), x0, y0, 60)
    for i in (0, 2, 3):
        if t > when[i]:
            card(fr, BACK, SX[i], 318, 40, scale=back((t - when[i]) / 0.4))
    pill(fr, "Priya picks green", COL["green"], 320, 196, window(t, 1.0, 2.6), 17, ink=WHITE)
    pill(fr, "Nobody else knows the color!", GOLD, 320, 196, ease((t - 3.5) / 0.3), 17)
    fr.text(320, 226, "Part of Priya's 15 cards", font("Bold", 14), SUBTEXT)
    cap(fr, "Secretly pick your kryptonite", "Play one card face-down. Its color will hurt you this round.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, color=TBL)
    done = t > 4.2
    seats(fr, [(w, "") for w in WHO], active=turn(t, P2), gold=(2,) if done else (), h=80)
    trick(fr, t, P2, X, winner=2, win_t=3.4, w=78, y=120, seat_y=290)
    led(fr, "red", window(t, 0.9, 99))
    for i in (1, 2):
        pill(fr, "trump", WHITE, SX[i], 186, ease((t - 3.0) / 0.3), 13)
    for i in (0, 3):
        pill(fr, "weak", GRAY, SX[i], 186, ease((t - 3.0) / 0.3), 13, ink=INK)
    pill(fr, "Highest trump wins!", GOLD, 320, 222, ease((t - 3.5) / 0.3), 17)
    cap(fr, "The color led is the weakest", "Play any card. Every other color is trump, and the highest wins.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, color=TBL)
    done = t > 4.0
    seats(fr, [(w, "") for w in WHO], active=turn(t, P3), gold=(0,) if done else (), h=80)
    trick(fr, t, P3, X, winner=0, win_t=3.0, w=78, y=120, seat_y=290, gone=4.2)
    led(fr, "blue", window(t, 0.7, 99))
    pill(fr, "Sam wins all 4 cards and leads next", GOLD, 320, 212, ease((t - 3.1) / 0.3), 17)
    cap(fr, "No trump? Highest card wins", "That only happens when every card matches the color led.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, color=TBL, h=340)
    fr.text(320, 38, "Priya's captured cards", font("Black", 20), WHITE)
    for j, (c, n) in enumerate(SAFE):
        card(fr, X(c, n), 80 + 46 * j, 112, 62, scale=back((t - 0.2 - 0.12 * j) / 0.3))
    for j, (c, n) in enumerate(PAIN):
        sq, front = flip_at(t, 2.4) if j else (1, True)
        if t > 1.4:
            card(fr, X(c, n) if front else BACK, 90 + 120 * j, 244, 66, flip=sq, scale=back((t - 1.4) / 0.3))
            fr.text(90 + 120 * j, 302, "weakness card" if j else "captured", font("Bold", 15), WHITE)
    pill(fr, "7 safe cards: +7", WHITE, 510, 112, ease((t - 1.2) / 0.3), 18)
    pill(fr, "Green costs 2 + 3: -5", RED, 420, 244, ease((t - 3.0) / 0.3), 18, ink=WHITE)
    pill(fr, "Round score: +2", GOLD, 420, 312, ease((t - 3.9) / 0.3), 20)
    cap(fr, "Safe cards +1, kryptonite hurts", "Lose the number on every card in your kryptonite color.")
    return fr


R = [(7, 2, -4, 9), (5, 11, 6, -3)]
CAPT = [(16, 8, 20, 12), (16, 16, 12, 12)]
assert R[0][1] == PTS and all(sum(c) == 56 for c in CAPT) and all(s <= c for r, c in zip(R, CAPT) for s, c in zip(r, c))
TOT = [(0,) * 4, R[0], tuple(a + b for a, b in zip(*R))]
assert max(TOT[2]) == TOT[2][1] == 13


def slide5(t):
    fr = Frame()
    table(fr, color=TBL)
    confetti(fr, t, 3.4, h=230)
    k = 0 if t < 0.8 else 1 if t < 2.2 else 2
    for r in range(2):
        y = 76 + 92 * r
        fr.rrect(34, y - 36, 572, 72, 12, (20, 46, 32))
        fr.text(320, y - 22, f"Round {r + 1}", font("Bold", 14), SUBTEXT)
        if k > r:
            for i in range(4):
                v = R[r][i]
                fr.text(SX[i], y + 8, f"{v:+d}", font("Black", 30), (255, 130, 120) if v < 0 else WHITE)
    seats(fr, [(w, TOT[k][i], "total") for i, w in enumerate(WHO)], gold=(1,) if t > 3.4 else ())
    cap(fr, "Most points wins!", "After each round, the host can play another or end the game.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.6), (slide3, 5.4), (slide4, 5.8), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("kryptonite", SLIDES)
