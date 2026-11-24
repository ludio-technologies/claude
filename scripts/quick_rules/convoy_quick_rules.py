#!/usr/bin/env python3
"""Quick Rules carousel for Convoy."""
from tricks_kit import *

D = BASE + "images/zee_games/convoy/"
A = lambda n: art(D + n + ".png", 300)
WALL = art(D + "wallpaper.png", 700)
BACK, LANE = A("cardback"), A("empty_truck")
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
LX = [70 + 100 * i for i in range(6)]       # six lanes
HAND = ["truck_3", "truck_5", "crew_red_1", "crew_blue_2", "crew_green_4", "crew_yellow_1", "act_draw", "act_discard"]


def tag(fr, s, cx, cy, k=1.0):
    pill(fr, s, NAMES[s], cx, cy, k, 13, ink=WHITE)


def road(fr, trucks, y=76, w=64, glow=()):
    """trucks: {lane: (value, owner)}"""
    for i in range(6):
        if i in trucks:
            v, who = trucks[i]
            card(fr, A(f"truck_{v}"), LX[i], y, w, glow=GOLD if i in glow else None)
            tag(fr, who, LX[i], y + 50)
        else:
            card(fr, LANE, LX[i], y, w, dim=0.5)


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.1)
    seats(fr, [(w, "$0") for w in WHO], active=0)
    road(fr, {0: (4, "Maya")})
    opt = 1 if 0.4 < t < 1.5 else 4 if 1.5 <= t < 2.6 else 6 if 2.6 <= t < 3.7 else 1 if 3.7 <= t < 4.2 else None
    gone = t >= 4.2
    for i, n in enumerate(HAND):
        if not (gone and i == 1):
            card(fr, A(n), 74 + 70 * i, 190 - (8 if i == opt else 0), 60, glow=GOLD if i == opt else None, dim=0.6 if i == 7 else 0)
    pill(fr, "Send out a truck", GOLD, 205, 130, window(t, 0.4, 1.5), 16)
    pill(fr, "Attack a truck", GOLD, 354, 130, window(t, 1.5, 2.6), 16)
    pill(fr, "Draw a card", GOLD, 494, 130, window(t, 2.6, 3.7), 16)
    if gone:
        px, py = fly(t, 4.2, (144, 182), (LX[1], 76), 0.6)
        card(fr, A("truck_5"), px, py, 64)
        if t > 4.8:
            tag(fr, "Sam", LX[1], 126, (t - 4.8) / 0.3)
    cap(fr, "Play one card each turn", "Send out a truck, attack any truck with a crew, or draw.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.1)
    tr = {0: (4, "Maya"), 1: (5, "Sam")}
    if t >= 3.2:
        tr.pop(0)
    if t >= 5.0:
        tr.pop(1)
    who = 1 if t < 1.1 else 2 if t < 2.2 else 3 if t < 4.3 else 0
    road(fr, tr, glow=(0,) if 2.6 < t < 3.2 else (1,) if 4.5 < t < 5.0 else ())
    pile(fr, BACK, 320, 192, 54)
    b = {}
    if 3.6 < t < 4.8:
        b[3] = ("+$4", GREEN, window(t, 3.6, 4.8))
    if t > 5.4:
        b[0] = ("+$5", GREEN, ease((t - 5.4) / 0.3))
    seats(fr, [("Sam", "$5" if t > 5.4 else "$0"), ("Priya", "$0"), ("Alex", "$0"), ("Maya", "$4" if t > 3.6 else "$0")],
          active=who, badges=b)
    for i, t0 in ((1, 0.4), (2, 1.5), (3, 3.75)):
        if t0 <= t < t0 + 0.5:
            card(fr, BACK, *fly(t, t0, (320, 192), (SX[i], 290), 0.5), 50)
    for lane, v, i, t0 in ((0, 4, 3, 3.2), (1, 5, 0, 5.0)):
        if t0 <= t < t0 + 0.45:
            card(fr, A(f"truck_{v}"), *fly(t, t0, (LX[lane], 76), (SX[i], 290), 0.45), 64)
    pill(fr, "Draws", WHITE, 200, 192, window(t, 0.4, 1.1), 15)
    pill(fr, "Draws", WHITE, 440, 192, window(t, 1.5, 2.2), 15)
    pill(fr, "Maya's turn: nobody attacked it!", GOLD, 400, 76, window(t, 2.5, 3.8), 17)
    pill(fr, "Back to Sam: collect it!", GOLD, 430, 76, ease((t - 4.5) / 0.3), 17)
    cap(fr, "Collect when your turn starts", "If you still lead the truck by then, you bank its cargo.")
    return fr


TX, TY = 120, 112


def target(fr):
    card(fr, A("truck_8"), TX, TY, 118)
    tag(fr, "Sam", TX, TY + 94)


def stack(fr, t, cards, y, x0=290):
    """cards: [(time, art, seat)] attackers in one row."""
    for j, (t0, n, i) in enumerate(cards):
        if t >= t0:
            card(fr, A(n), *fly(t, t0, (SX[i], 300), (x0 + 72 * j, y), 0.5), 56)


def rows(fr, red, blue, lead):
    for s, y, who in ((red, 66, "red"), (blue, 190, "blue")):
        if s:
            pill(fr, s, GOLD if lead == who else PANEL, 530, y, 1, 16)


def slide3(t):
    """Sam's $8: Priya red 3, Alex blue 4 (leads), then next round Priya adds red 2 = 5."""
    fr = Frame()
    table(fr, WALL, dark=0.1)
    target(fr)
    act = 1 if t < 1.5 else 2 if t < 2.7 else 3 if t < 3.1 else 0 if t < 3.5 else 1
    seats(fr, [("Sam", "$5"), ("Priya", "$0"), ("Alex", "$0"), ("Maya", "$4")], active=act)
    stack(fr, t, [(0.5, "crew_red_3", 1), (3.8, "crew_red_2", 1)], 66)
    stack(fr, t, [(1.7, "crew_blue_4", 2)], 190)
    rows(fr, "Priya: red 5" if t > 4.4 else "Priya: red 3" if t > 1.0 else "", "Alex: blue 4" if t > 2.2 else "",
         "red" if t > 4.4 or t < 2.2 else "blue")
    pill(fr, "Same color? Add them up!", WHITE, 420, 128, ease((t - 4.4) / 0.3), 16)
    cap(fr, "Hijack with rival crews", "The strongest color leads. Each color has just one player.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, dark=0.1)
    won = t >= 5.0
    act = 2 if t < 1.9 else 3 if t < 2.5 else 0 if t < 3.1 else 1 if t < 3.8 else 2
    seats(fr, [("Sam", "$5"), ("Priya", "$0"), ("Alex", "$8" if t > 5.5 else "$0"), ("Maya", "$4")], active=act, badges=dict([(2, ("+$8", GREEN, ease((t - 5.5) / 0.3)))]))
    if not won:
        target(fr)
        stack(fr, 99, [(0, "crew_red_3", 1), (0, "crew_red_2", 1)], 66)
        stack(fr, t + 9 if t < 0.6 else t, [(0, "crew_blue_4", 2)] + ([(0.6, "boss_blue", 2)] if t >= 0.6 else []), 190)
        boss = t > 1.2
        rows(fr, "Priya: red 5", "Alex: BOSS" if boss else "Alex: blue 4", "blue" if boss else "red")
        pill(fr, "Alex already has blue here", WHITE, 420, 128, window(t, 0.2, 2.6), 16)
    elif t < 5.5:
        card(fr, A("truck_8"), *fly(t, 5.0, (TX, TY), (SX[2], 290), 0.5), 118, scale=lerp(1, 0.5, ease((t - 5.0) / 0.5)))
    pill(fr, "Alex's next turn: collect!", GOLD, 420, 128, ease((t - 3.9) / 0.3), 17)
    cap(fr, "A boss beats every crew", "The police chief does too, but only on your own truck.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.1)
    confetti(fr, t, 4.8)
    seats(fr, [("Sam", "$24"), ("Priya", "$21"), ("Alex", "$26"), ("Maya", "$19" if t > 3.6 else "$23")],
          active=1 if t < 1.5 else None, gold=(2,) if t > 4.6 else (),
          badges={3: ("-$4", RED, window(t, 3.6, 5))} if 3.6 < t < 5 else None)
    card(fr, A("act_discard"), 320, 100, 92)
    fr.text(320, 178, "Priya's last card", font("Bold", 15), WHITE)
    fr.rrect(74, 41, 92, 119, 8, None, outline=mix(BG, WHITE, 0.4), width=2)
    fr.text(120, 100, "Empty", font("Bold", 16), WHITE)
    fr.text(120, 178, "Draw pile", font("Bold", 15), WHITE)
    if 0.4 <= t < 1.2:
        k = ease((t - 0.9) / 0.3)
        card(fr, A("crew_red_1"), *fly(t, 0.4, (SX[1], 300), (320, 100), 0.5), 60, scale=1 - k)
    card(fr, A("truck_4"), 520, 100, 92, scale=back((t - 2.2) / 0.4))
    if t > 2.4:
        fr.text(520, 178, "Left in Maya's hand", font("Bold", 15), WHITE)
    pill(fr, "Priya is out: game over!", GOLD, 320, 216, window(t, 1.4, 9), 17)
    pill(fr, "Maya pays $4", RED, 530, 216, ease((t - 3.2) / 0.3), 17)
    cap(fr, "Most cargo money wins!", "Ends when the pile is empty and someone runs out of cards.")
    return fr


assert max(24, 21, 26, 19) == 26 and 24 + 21 + 26 + 23 + 4 <= 100
SLIDES = [(slide1, 6.0), (slide2, 6.4), (slide3, 6.2), (slide4, 6.8), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("convoy", SLIDES)
