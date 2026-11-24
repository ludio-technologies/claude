#!/usr/bin/env python3
"""Quick Rules carousel for Switcheroo."""
from tricks_kit import *

Z = BASE + "images/zee_games/switcheroo/"
A = lambda n: art(Z + n + ".png", 240)
BACK, WALL = A("cardback"), art(Z + "wallpaper.png", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
DARK = (60, 60, 76)
SW = dict(pink=(233, 74, 139), teal=(23, 162, 160), orange=(246, 140, 38), purple=(120, 76, 190))
TOP = (320, 118)


def board(fr):
    table(fr, WALL, dark=0.06)


def fits(new, top):
    return new.startswith("wild") or new.split("_")[0] == top.split("_")[0] or new.split("_")[1] == top.split("_")[1]


def flyto(fr, t, pt, i, c, to=TOP, w=94):
    if t >= pt:
        x, y = fly(t, pt, (SX[i], 300), to, 0.45)
        card(fr, A(c), x, y, lerp(56, w, ease((t - pt) / 0.45)))


def row(fr, cnt, active, **kw):
    seats(fr, [(w, cnt[i], "card" if cnt[i] == 1 else "cards") for i, w in enumerate(WHO)], active=active, **kw)


P1 = [(0.9, 0, "purple_5", "Same number"), (2.4, 1, "purple_7", "Same color"), (3.9, 2, "teal_7", "Same number")]
assert all(fits(b, a) for a, b in zip(["pink_5", "purple_5", "purple_7"], [p[2] for p in P1]))


def slide1(t):
    fr = Frame()
    board(fr)
    cnt = [7 - sum(p[1] == i and t >= p[0] for p in P1) for i in range(4)]
    nxt = [p[1] for p in P1 if t < p[0] + 0.3]
    row(fr, cnt, nxt[0] if nxt else 3)
    card(fr, A("pink_5"), *TOP, 94)
    for pt, i, c, s in P1:
        flyto(fr, t, pt, i, c)
    for (pt, i, c, s), e in zip(P1, (2.4, 3.9, 99)):
        pill(fr, s, GREEN, 490, 118, window(t, pt + 0.4, e + 0.2), 19)
    pile(fr, BACK, 130, 118, 78)
    cap(fr, "Match the color or number", "Play one card on the pile. First to empty their hand wins!")
    return fr


HAND = ["pink_3", "pink_8", "orange_1", "orange_2", "orange_9", "purple_2", "purple_4"]
assert not any(fits(c, "teal_7") for c in HAND) and fits("teal_1", "teal_7")


def slide2(t):
    fr = Frame()
    board(fr)
    pile(fr, BACK, 210, 92, 74)
    card(fr, A("teal_7"), 320, 92, 74)
    if t > 3.0:
        x, y = fly(t, 3.0, (430, 92), (320, 92), 0.5)
        card(fr, A("teal_1"), x, y, 74)
    elif t > 1.4:
        x, y = fly(t, 1.4, (214, 88), (430, 92), 0.6)
        q, front = flip_at(t, 1.6)
        card(fr, A("teal_1") if front else BACK, x, y, 74, flip=q if t < 2.0 else 1, glow=GOLD if t > 2.2 else None)
    pill(fr, "Nothing fits", RED, 320, 178, window(t, 0.3, 1.8), 17)
    pill(fr, "It fits: play it now!", GREEN, 320, 178, window(t, 2.2, 4.0), 17)
    if t > 4.0:
        fr.text(320, 172, "If it doesn't fit, your turn is over", font("Bold", 18), DARK)
    fr.rrect(20, 256, 600, 100, 12, PANEL)
    fr.rrect(28, 264, 64, 24, 12, NAMES["Maya"])
    fr.text(60, 276, "Maya", font("Bold", 15), WHITE)
    for j, c in enumerate(HAND):
        card(fr, A(c), 136 + 70 * j, 306, 58, dim=0.4 if t > 0.5 else 0)
    cap(fr, "Nothing fits? Draw one", "You must play if you can. Otherwise you draw a card.")
    return fr


def slide3(t):
    fr = Frame()
    board(fr)
    turn = 0 if t < 1.2 else 2 if t < 3.5 else 1
    row(fr, [6 - (t > 0.8), 6, 6 - (t > 3.0), 7], turn)
    pill(fr, "Skipped", RED, SX[1] + 30, 276, window(t, 1.3, 3.0), 11)
    card(fr, A("teal_1"), *TOP, 94)
    flyto(fr, t, 0.8, 0, "teal_skip")
    flyto(fr, t, 3.0, 2, "teal_reverse")
    pill(fr, "Priya misses a turn", SW["teal"], 500, 118, window(t, 1.3, 3.0), 16, ink=WHITE)
    pill(fr, "Order flips: back to Priya", SW["teal"], 500, 118, ease((t - 3.5) / 0.3), 16, ink=WHITE)
    pile(fr, BACK, 130, 118, 78)
    d = -1 if t > 3.5 else 1                  # turn-order arrows along the bottom of the board
    for k in range(6):
        x = 170 + 60 * k + d * ((t * 30) % 30)
        pts = [(x - 7 * d, 210), (x + 7 * d, 218), (x - 7 * d, 226)]
        fr.d.polygon([(S(a), S(b)) for a, b in pts], fill=RED if d < 0 else (150, 150, 170))
    cap(fr, "Skip and Reverse", "Skip: the next player misses a turn. Reverse: the order flips.")
    return fr


assert fits("teal_draw2", "teal_9") and fits("pink_draw2", "teal_draw2")


def slide4(t):
    fr = Frame()
    board(fr)
    turn = 0 if t < 1.2 else 1 if t < 2.8 else 2 if t < 5.2 else 3
    cnt = [5 - (t > 0.8), 4 - (t > 2.4), 3 + (4 if t > 4.8 else 0), 5]
    k = window(t, 4.8, 6.4)
    row(fr, cnt, turn, badges={2: ("+4", RED, k)} if k else None)
    pile(fr, BACK, 130, 118, 78)
    card(fr, A("teal_9"), 320, 118, 94)
    flyto(fr, t, 0.8, 0, "teal_draw2")
    flyto(fr, t, 2.4, 1, "pink_draw2")
    for j in range(4):
        a = 4.0 + 0.15 * j
        if a < t < a + 0.6:
            x, y = fly(t, a, (134, 114), (SX[2], 300), 0.6)
            card(fr, BACK, x, y, 64)
    pill(fr, "Next player: draw 2", ORANGE, 500, 118, window(t, 1.2, 2.6), 16, ink=WHITE)
    pill(fr, "Priya stacks it: draw 4!", ORANGE, 500, 118, window(t, 2.8, 4.0), 16, ink=WHITE)
    pill(fr, "Alex takes 4, no turn", RED, 500, 118, ease((t - 4.0) / 0.3), 16)
    cap(fr, "Draw Two? Stack or take them", "Add your own Draw Two, or draw the whole pile and lose a turn.")
    return fr


ORANGE = (214, 120, 24)


def slide5(t):
    fr = Frame()
    board(fr)
    row(fr, [4 - (t > 4.4), 3, 7, 5 - (t > 0.6)], 3 if t < 3.6 else 0)
    cx = lerp(320, 130, ease((t - 1.2) / 0.4))
    card(fr, A("pink_draw2"), cx, 118, 94)
    if t > 0.6:
        x, y = fly(t, 0.6, (SX[3], 300), (cx, 118), 0.45)
        card(fr, A("wild"), x, y, lerp(56, 94, ease((t - 0.6) / 0.45)))
    for j, c in enumerate(SW):
        z = back((t - 1.5 - 0.1 * j) / 0.35)
        on = c == "orange" and t > 3.0
        if z > 0.05 and t < 4.1:
            card(fr, A("swatch_" + c), 252 + 104 * j, 110, 86, scale=z, glow=GOLD if on else None, dim=0.5 if t > 3.0 and not on else 0)
    if t > 4.4:
        x, y = fly(t, 4.4, (SX[0], 300), (130, 118), 0.5)
        card(fr, A("orange_8"), x, y, lerp(56, 94, ease((t - 4.4) / 0.5)))
    pill(fr, "Maya picks a color", WHITE, 408, 204, window(t, 1.6, 3.2), 17)
    pill(fr, "The color is now orange", ORANGE, 400, 118 if t > 4.1 else 204, ease((t - 3.2) / 0.3), 19, ink=WHITE)
    Glide(("Maya", NAMES["Maya"]), (W + 60, 60), [(3.0, (470, 140))], (W + 60, 60), 4.0).draw(fr, t)
    cap(fr, "Wilds fit anything", "Choose the new color. A Wild Draw Four adds 4 cards, too!")
    return fr


def slide6(t):
    fr = Frame()
    board(fr)
    confetti(fr, t, 4.4, h=230)
    left = {1: ("purple_7", 7), 2: ("pink_skip", 20), 3: ("wild", 50)}
    tot = sum(v for _, v in left.values())
    assert tot == 77
    before = [140, 85, 160, 110]
    for n, (i, (c, v)) in enumerate(left.items()):
        q, front = flip_at(t, 0.5 + 0.3 * n)
        card(fr, A(c) if front else BACK, SX[i], 112, 80, flip=q if 0 < q < 1 else 1)
        pill(fr, f"+{v}", GREEN, SX[i], 198, ease((t - 1.6 - 0.4 * n) / 0.3), 20)
    pill(fr, "Sam is out!", GOLD, SX[0], 90, ease((t - 0.2) / 0.3), 18)
    pill(fr, f"+{tot}", GREEN, SX[0], 150, ease((t - 3.2) / 0.3), 26)
    pts = [before[i] + (tot if i == 0 and t > 3.8 else 0) for i in range(4)]
    assert max(range(4), key=lambda i: before[i] + (tot if i == 0 else 0)) == 0
    seats(fr, [(w, pts[i], "points") for i, w in enumerate(WHO)], gold=(0,) if t > 4.4 else ())
    cap(fr, "First out scores the rest", "Score every card left in other hands. Highest total wins!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.6), (slide3, 5.8), (slide4, 6.6), (slide5, 6.0), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("switcheroo", SLIDES)
