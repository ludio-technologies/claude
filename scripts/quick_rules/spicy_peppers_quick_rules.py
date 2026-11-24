#!/usr/bin/env python3
"""Quick Rules carousel for Spicy Peppers."""
from tricks_kit import *

T = BASE + "images/no_thanks/"
P = lambda n: art(T + f"{n}.png", 240)
DE, EAT = art(T + "no_thanks.png", 240), art(BASE + "v1674021398/images/no_thanks/yes_please.png", 240)
BACK, WALL = art(T + "spicy_peppers_cardback.jpg", 240), art(BASE + "farmland_scrane.jpg", 500)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
PICK = [DE, DE, EAT, EAT]                       # Alex is the first Eat! in player order
BW = 62


def back_card(fr, x, y, w, flip=1.0, scale=1.0):
    card(fr, BACK, x, y, w, w * 544 / 420, flip=flip, scale=scale)


def row(fr, cnt, active=None, small="Don't Eat! cards", **kw):
    seats(fr, [(w, cnt[i], small) for i, w in enumerate(WHO)], active=active, **kw)


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    row(fr, [11] * 4)
    for j in range(3):
        back_card(fr, 170 + 2 * j, 128 - 2 * j, 106)
    if t > 0.6:
        x, y = fly(t, 0.6, (174, 124), (350, 128), 0.6)
        q, front = flip_at(t, 0.8)
        if front:
            card(fr, P(17), x, y, 118, flip=q)
        else:
            back_card(fr, x, y, 112, flip=q)
    pill(fr, "Worth 17 points", RED, 510, 108, ease((t - 1.7) / 0.3), 20)
    pill(fr, "Points are bad!", GOLD, 510, 156, ease((t - 2.7) / 0.3), 18)
    cap(fr, "Who will eat this pepper?", "Each round, one pepper card is flipped over. Nobody wants it!")
    return fr


def reveal(fr, t, t0):
    for i in range(4):
        if t < 0.5 + 0.12 * i:
            continue
        x, y = fly(t, 0.5 + 0.12 * i, (SX[i], 300), (SX[i], 190), 0.45)
        q, front = flip_at(t, t0 + 0.0 * i)
        if front:
            card(fr, PICK[i], x, y, BW, flip=q)
        else:
            back_card(fr, x, y, BW, flip=q)


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    row(fr, [10 if t > 2.2 and PICK[i] is DE else 11 for i in range(4)])
    card(fr, P(17), 320, 80, 86)
    reveal(fr, t, 1.8)
    pill(fr, "Everyone picks at once", WHITE, 130, 60, window(t, 0.3, 2.0), 15)
    k = ease((t - 2.6) / 0.3)
    pill(fr, "Don't Eat! spends a card", RED, 130, 60, k, 14)
    pill(fr, "Eat! takes the pepper", (40, 160, 60), 510, 60, ease((t - 3.2) / 0.3), 14, ink=WHITE)
    cap(fr, "Eat it, or pay to skip it", "Everyone plays Don't Eat! or Eat! at the same time.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    took = t > 4.0
    row(fr, [10, 10, 13 if took else 11, 11], active=2 if t > 2.2 else None)
    for i in (3,):
        card(fr, PICK[i], SX[i], 190, BW, dim=0.5 if t > 2.4 else 0)
    if t < 4.0:
        card(fr, PICK[2], SX[2], 190, BW, glow=GOLD if t > 1.9 else None)
    for i in (0, 1):
        x, y = fly(t, 3.0 + 0.15 * i, (SX[i], 190), (SX[2], 300), 0.7)
        s = 1 - 0.95 * ease((t - 3.5) / 0.5)
        if s > 0.1:
            card(fr, DE, x, y, BW, scale=s)
    x, y = fly(t, 2.8, (320, 80), (SX[2] + 48, 304), 0.7)
    s = lerp(86, 34, ease((t - 2.8) / 0.7))
    card(fr, P(17), x, y, s)
    for i in range(3):                          # processed in player order
        on = window(t, 0.3 + 0.6 * i, 1.0 + 0.6 * i)
        pill(fr, f"{i + 1}", GOLD, SX[i], 136, on, 18)
    pill(fr, "Alex is the first to Eat!", GOLD, 140, 60, window(t, 2.0, 9), 16)
    pill(fr, "+2 Don't Eat! cards", GREEN, SX[2], 218, ease((t - 4.2) / 0.3), 15)
    pill(fr, "Alex goes first next round", WHITE, 320, 112, ease((t - 4.8) / 0.3), 18)
    cap(fr, "First Eat! takes it all", "It gets the pepper, plus any Don't Eat! cards played before.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    for j, n in enumerate((15, 16, 17)):
        card(fr, P(n), 190 + 130 * j, 122, 108, scale=back((t - 0.5 * j) / 0.4),
             glow=GOLD if j == 0 and t > 2.2 else None, dim=0.6 if j and t > 2.2 else 0)
    pill(fr, "+15", RED, 190, 222, ease((t - 2.4) / 0.3), 22)
    pill(fr, "free", GREEN, 320, 222, ease((t - 2.8) / 0.3), 18)
    pill(fr, "free", GREEN, 450, 222, ease((t - 3.1) / 0.3), 18)
    fr.rrect(20, 256, 600, 100, 12, PANEL)
    fr.text(320, 306, "Only 15 points, not 48!" if t > 3.6 else "A run: 15, 16, 17", font("Black", 28), GOLD if t > 3.6 else WHITE)
    assert 15 + 16 + 17 == 48
    cap(fr, "Runs count only once", "In a run of numbers in a row, only the lowest one counts.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    confetti(fr, t, 4.8, h=230)
    items = [(15, 70), (16, 124), (17, 178), (4, 268)]
    for j, (n, x) in enumerate(items):
        card(fr, P(n), x, 96, 72, scale=back((t - 0.15 * j) / 0.35), dim=0.5 if n in (16, 17) and t > 1.0 else 0)
    for j in range(5):
        card(fr, DE, 400 + 40 * j, 96, 72, scale=back((t - 0.7 - 0.1 * j) / 0.35))
    for s, c, x, t0 in (("+15", RED, 124, 1.4), ("+4", RED, 268, 1.9), ("-5", GREEN, 480, 2.4)):
        pill(fr, s, c, x, 168, ease((t - t0) / 0.3), 20)
    total = 15 + 4 - 5
    pill(fr, f"Alex: 15 + 4 - 5 = {total}", WHITE, 320, 216, ease((t - 3.2) / 0.3), 20)
    pts = [52, 61, total if t > 4.0 else "?", 45]
    assert min(52, 61, total, 45) == total
    row(fr, pts, small="points", gold=(2,) if t > 4.8 else ())
    cap(fr, "Lowest score wins", "Each Don't Eat! card you still hold takes 1 point off.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.6), (slide3, 6.6), (slide4, 5.4), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("spicy_peppers", SLIDES)
