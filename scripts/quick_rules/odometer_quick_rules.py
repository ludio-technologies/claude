#!/usr/bin/env python3
"""Quick Rules carousel for Odometer."""
from tricks_kit import *

O = BASE + "images/zee_games/odometer/"
WALL = art(O + "wallpaper.png", 700)
BACK = art(O + "cardback.png", 240)
SUITS = dict(r="red", b="blue", g="green", y="yellow", p="purple", o="orange")
WHO = ["Sam", "Priya", "Alex"]
SX = seat_x(3)
DARK = (60, 64, 74)


def D(c):
    """'7r' -> the red 7."""
    return art(O + f"o_{c[0]}_{SUITS[c[1]]}.png", 240)


def value(cards):
    return int("".join(sorted((c[0] for c in cards), reverse=True)))


def beats(new, old):
    """The rulebook's test for a legal play."""
    one = len({c[0] for c in new}) == 1 or len({c[1] for c in new}) == 1
    return one and len(new) in (len(old), len(old) + 1) and value(new) > value(old)


OPTIONS = [(["7r"], True, "Same size"), (["8r", "2r"], True, "One more, one color"),
           (["3p", "3y"], True, "One more, one number"), (["8r", "3p"], False, "No shared color")]
LEAD, PRIYA, ALEX = ["5b"], ["8r", "2r"], ["4p", "4y", "4o"]
assert all(beats(c, LEAD) == ok for c, ok, _ in OPTIONS)
assert beats(PRIYA, LEAD) and beats(ALEX, PRIYA)


def board(fr, h=230):
    table(fr, WALL, h=h, dark=0.06)


def row(fr, cards, cx, cy, w, gap, **kw):
    for j, c in enumerate(cards):
        card(fr, D(c), cx + (j - (len(cards) - 1) / 2) * gap, cy, w, **kw)


def slide1(t):
    fr = Frame()
    board(fr)
    hd = ["9y", "6p", "5b", "4r", "4b", "4g", "3g", "2o", "1o"]
    n = min(9, int((t - 0.1) / 0.09) + 1)
    for j, c in enumerate(hd[:n]):
        x = 82 + 59.5 * j
        if c == "5b" and t > 2.4:
            continue
        card(fr, D(c), x, 186 - (12 if c == "5b" and t > 1.8 else 0), 52, glow=GOLD if c == "5b" and t > 1.8 else None)
    pill(fr, "9 cards each", WHITE, 320, 60, window(t, 0.5, 2.2), 20)
    played = t > 2.9
    seats(fr, [("Sam", 8 if played else 9, "cards"), ("Priya", 9, "cards"), ("Alex", 9, "cards")], active=1 if t > 3.6 else 0)
    if t > 2.4:
        x, y = fly(t, 2.4, (82 + 59.5 * 2, 174), (320, 84), 0.5)
        card(fr, D("5b"), x, y, lerp(52, 84, ease((t - 2.4) / 0.5)))
    pill(fr, "The first player leads 1 card", (217, 119, 42), 510, 60, ease((t - 3.0) / 0.3), 14, ink=WHITE)
    cap(fr, "Be first to empty your hand", "The leader plays one card. Then go around the table.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr, 340)
    fr.text(96, 44, "Table", font("Black", 19), DARK)
    card(fr, D("5b"), 96, 160, 108)
    fr.text(96, 252, "Worth 5", font("Bold", 17), DARK)
    for i, (cs, ok, why) in enumerate(OPTIONS):
        t0 = 0.6 + 1.2 * i
        if t < t0:
            continue
        x, y = 280 + 215 * (i % 2), 88 + 164 * (i // 2)
        k = back((t - t0) / 0.35)
        row(fr, cs, x, y, 64, 74, scale=k)
        j = ease((t - t0 - 0.4) / 0.3)
        pill(fr, f"{value(cs)} beats 5" if ok else "Not a set", GREEN if ok else RED, x, y + 59, j, 15)
        if j > 0.9:
            fr.text(x, y + 84, why, font("Bold", 15), DARK)
    cap(fr, "Beat the table, or pass", "Same number of cards or one more: all one number or color.")
    return fr


def slide3(t):
    """Priya's 82 is beaten by Alex's 444; Alex takes the red 8 and the red 2 is scrapped."""
    fr = Frame()
    board(fr)
    seats(fr, [("Sam", 8, "cards"), ("Priya", 8, "cards"), ("Alex", 7 if t > 4.6 else 6 if t > 1.1 else 9, "cards")], active=2 if t < 5.2 else 0)
    k = ease((t - 4.9) / 0.4)                 # old set leaves, the new one becomes the table
    fr.text(58, 72, "Table" if t < 3.0 or t > 5.2 else "", font("Black", 17), DARK)
    for j, c in enumerate(["8r", "2r"]):
        x, y = 150 + 76 * j, 124
        if c == "8r" and t > 4.0:
            continue
        if c == "2r" and t > 4.4:
            s = 1 - ease((t - 4.4) / 0.4)
            if s > 0.1:
                card(fr, D(c), x, y, 70, scale=s)
            continue
        card(fr, D(c), x, y, 70, glow=GOLD if c == "8r" and t > 3.5 else None)
    if t < 4.2:
        fr.text(188, 188, "82 (not 28)", font("Black", 18), DARK)
    if t > 0.6:
        x, y = fly(t, 0.6, (SX[2], 300), (460, 124), 0.5)
        row(fr, ALEX, lerp(x, 320, k), y, 70, 76)
    if t > 1.2:
        fr.text(lerp(460, 320, k), 188, "444", font("Black", 18), DARK)
    if t > 4.0:
        x, y = fly(t, 4.0, (150, 124), (SX[2] + 60, 300), 0.6)
        if t < 4.7:
            card(fr, D("8r"), x, y, 70, scale=1 - 0.4 * ease((t - 4.0) / 0.6))
    pill(fr, "444 beats 82", GREEN, 320, 36, window(t, 1.4, 3.0), 18)
    pill(fr, "Alex takes 1 card from the beaten set", GOLD, 320, 36, window(t, 3.0, 5.0), 17)
    pill(fr, "The rest is scrapped", WHITE, 188, 218, window(t, 4.2, 5.4), 14)
    Glide(("Alex", NAMES["Alex"]), (W + 60, 60), [(3.6, (158, 140))], (W + 60, 60), 4.9).draw(fr, t)
    cap(fr, "Beat a set? Take a card", "One card from the beaten set joins your hand.")
    return fr


def slide4(t):
    fr = Frame()
    board(fr)
    clear = ease((t - 2.8) / 0.5)
    if clear < 0.95:
        row(fr, ALEX, 320, 120, 78, 88, scale=1 - clear)
    led = t > 4.5
    act = 0 if t < 1.0 else 1 if t < 2.0 else 2 if t < 4.6 else 0
    pa = {}
    if 1.0 < t < 3.6:
        pa[0] = ("Passed", GRAY, ease((t - 1.0) / 0.25))
    if 2.0 < t < 3.6:
        pa[1] = ("Passed", GRAY, ease((t - 2.0) / 0.25))
    seats(fr, [("Sam", 8, "cards"), ("Priya", 8, "cards"), ("Alex", 6 if led else 7, "cards")], active=act)
    for i, (s, c, kk) in pa.items():
        pill(fr, s, c, SX[i] + 50, 278, kk, 14)
    if t > 4.0:
        x, y = fly(t, 4.0, (SX[2], 300), (320, 120), 0.5)
        card(fr, D("9g"), x, y, 84)
    pill(fr, "Everyone else passed: clear the table", WHITE, 320, 36, window(t, 2.5, 3.8), 17)
    pill(fr, "Alex leads 1 card", GOLD, 320, 36, ease((t - 3.9) / 0.3), 18)
    cap(fr, "Nobody beats you? Lead again", "Passing is safe: you can still play on your next turn.")
    return fr


def slide5(t):
    fr = Frame()
    board(fr)
    hd = ["9b", "7b", "1b"]
    seats(fr, [("Sam", 3, "cards"), ("Priya", 1, "card"), ("Alex", 0 if t > 2.8 else 3, "cards")], active=2, gold=(2,) if t > 3.2 else ())
    for j, c in enumerate(hd):
        x, y = fly(t, 2.2 + 0.1 * j, (SX[2] - 54 + 54 * j, 206), (232 + 88 * j, 114), 0.5)
        s = lerp(50, 80, ease((t - 2.2 - 0.1 * j) / 0.5))
        card(fr, D(c), x, y, s)
    pill(fr, "Alex leads with only blue cards left", (74, 130, 220), 320, 40, window(t, 0.4, 2.2), 17, ink=WHITE)
    pill(fr, "Alex is out!", GOLD, 320, 208, ease((t - 3.2) / 0.3), 22)
    cap(fr, "All one color? Play it all", "A leader whose hand is one color or number can go out at once.")
    return fr


def slide6(t):
    fr = Frame()
    board(fr)
    left = {0: ["6o", "3g", "1o"], 1: ["5y"]}
    add, before = [3, 1, 0], [4, 6, 5]
    assert all(len(left.get(i, [])) == add[i] for i in range(3))
    for i, cs in left.items():
        for j, c in enumerate(cs):
            q, front = flip_at(t, 0.4 + 0.3 * i + 0.15 * j)
            card(fr, D(c) if front else BACK, SX[i] + (j - (len(cs) - 1) / 2) * 60, 110, 56, flip=q if 0 < q < 1 else 1)
        pill(fr, f"+{add[i]}", RED, SX[i], 190, ease((t - 2.0 - 0.4 * i) / 0.3), 22)
    pill(fr, "Out!", GREEN, SX[2], 110, ease((t - 0.2) / 0.3), 22)
    pill(fr, "+0", GREEN, SX[2], 190, ease((t - 2.8) / 0.3), 22)
    tot = [before[i] + (add[i] if t > 3.4 else 0) for i in range(3)]
    seats(fr, [(w, tot[i], "points") for i, w in enumerate(WHO)], gold=(2,) if t > 4.2 else ())
    assert min(range(3), key=lambda i: before[i] + add[i]) == 2
    cap(fr, "Points are penalties", "Each card left in your hand is 1 point. Fewest points wins!")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 7.0), (slide3, 6.6), (slide4, 6.0), (slide5, 5.2), (slide6, 5.8)]
if __name__ == "__main__":
    kit_cli("odometer", SLIDES)
