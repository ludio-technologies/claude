#!/usr/bin/env python3
"""Quick Rules carousel for Which Craft?"""
from tricks_kit import *

D = BASE + "images/which_craft/"
A = lambda n: art(D + n + ".png", 300)
WALL = art(BASE + "spooky_wallpaper_bzu17n.jpg", 700)
BACK = A("cardback")
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]
ROLE = dict(Sam="farmer", Priya="baker", Alex="weaver", Maya="witch", Leo="black_cat")
SX = seat_x(5)
EVIL, TOWN = (216, 50, 50), (78, 193, 208)


def base(fr):
    table(fr, WALL, dark=0.25)


def row(fr, active=None, vals=None, **kw):
    seats(fr, [(w, vals[i] if vals else "") for i, w in enumerate(WHO)], active=active, h=100 if vals else 70, **kw)


def slide1(t):
    fr = Frame()
    base(fr)
    row(fr)
    for i, w in enumerate(WHO):
        sq, front = flip_at(t, 0.5 + 0.2 * i, 0.4)
        late = t > 2.2
        col = (EVIL if w in ("Maya", "Leo") else TOWN) if late and front else None
        card(fr, A(ROLE[w]) if front else BACK, SX[i], 110, 100, flip=sq, glow=col)
    pill(fr, "Village", TOWN, SX[1], 212, (t - 2.3) / 0.25, 18)
    pill(fr, "Witch's team", EVIL, (SX[3] + SX[4]) / 2, 212, (t - 2.6) / 0.25, 18, ink=WHITE)
    cap(fr, "There's a Witch in the Village!", "Roles are secret. Convict the Witch before they curse you all.")
    return fr


def slide2(t):
    """Sam draws 2 and discards 1; then Priya trades with Alex."""
    fr = Frame()
    base(fr)
    second = t >= 3.6
    row(fr, active=1 if second else 0)
    card(fr, A("draw_2_discard_1"), 76, 104, 92, glow=None if second else GOLD, dim=0.5 if second else 0)
    card(fr, A("trade_card"), 182, 104, 92, glow=GOLD if second else None, dim=0 if second else 0.5)
    if not second:
        pile(fr, BACK, 310, 96, 70)
        for j, n in enumerate(["wheat", "horseshoe"]):
            t0 = 0.6 + 0.3 * j
            if t >= t0:
                x, y = fly(t, t0, (310, 96), (430 + 90 * j, 96), 0.5)
                drop = j == 1 and t > 2.2
                if drop:
                    x, y = fly(t, 2.4, (x, y), (x, -110), 0.5)
                card(fr, A(n), x, y, 76, glow=RED if drop else None)
        pill(fr, "Draw 2", WHITE, 130, 206, window(t, 0.5, 2.1), 17)
        pill(fr, "Then discard 1 from your hand", WHITE, 160, 206, window(t, 2.1, 3.6), 16)
    else:
        u = t - 3.6
        a, b = fly(u, 1.2, (340, 96), (530, 96), 0.7, 34), fly(u, 1.2, (530, 96), (340, 96), 0.7, -20)
        card(fr, BACK, *a, 76)
        card(fr, BACK, *b, 76)
        pill(fr, "Priya", NAMES["Priya"], 340, 170, 1, 14, ink=WHITE)
        pill(fr, "Alex", NAMES["Alex"], 530, 170, 1, 14, ink=WHITE)
        pill(fr, "Swap 1 card with anyone", WHITE, 140, 206, u / 0.25, 16)
    cap(fr, "On your turn: draw or trade", "You're hunting for five copies of your own role's item.")
    return fr


def slide3(t):
    fr = Frame()
    base(fr)
    row(fr, active=2)
    show = t > 3.0
    for j, n in enumerate(["wheat"] * 4 + ["coins"]):
        x, y = 66 + 62 * j, 100
        if show:
            y -= 300 * ease((t - 3.0) / 0.5)
        if y > -90:
            card(fr, A(n), x, y, 58, scale=back((t - 0.15 * j) / 0.3), glow=GREEN if t > 1.0 else None)
    if not show:
        pill(fr, "Coins count as any item", WHITE, 190, 176, window(t, 1.0, 3.0), 16)
    if t >= 1.8:
        card(fr, A("reveal_role"), *fly(t, 1.8, (SX[0], 300), (424, 100), 0.5), 84)
    sq, front = flip_at(t, 2.9, 0.4)
    card(fr, A("farmer") if front else BACK, 544, 104, 100, flip=sq, glow=TOWN if front else None)
    pill(fr, "Sam is the Farmer!", TOWN, 520, 206, (t - 3.4) / 0.25, 17)
    pill(fr, "Sam's votes now count double", GOLD, 190, 100, (t - 3.8) / 0.25, 17)
    cap(fr, "Five of your item? Reveal!", "Play Reveal Role on someone else's turn to prove who you are.")
    return fr


def slide4(t):
    fr = Frame()
    base(fr)
    row(fr, active=0)
    acts = [("forsee", "See the top 3 cards"), ("thieve", "Take a card"), ("search", "See 2 of a player's cards"), ("gift", "Give a card")]
    cur = min(3, int(t / 1.2))
    for i, (n, s) in enumerate(acts):
        card(fr, A(n), 110 + 140 * i, 104 - (6 if i == cur else 0), 106, glow=GOLD if i == cur else None, dim=0 if i == cur else 0.4)
    pill(fr, acts[cur][1], GOLD, min(max(110 + 140 * cur, 120), 520), 214, (t - 1.2 * cur) / 0.25, 17)
    cap(fr, "Action cards play themselves", "Any you hold are played after you act, but you may skip them.")
    return fr


def slide5(t):
    """Yay: Sam x2 + Priya = 3. Nay: Alex + Leo = 2. Maya is accused and not counted."""
    fr = Frame()
    base(fr)
    yay = t > 2.9
    done = t > 4.4
    votes = {0: ("Yay x2", GREEN), 1: ("Yay", GREEN), 2: ("Nay", RED), 4: ("Nay", RED)}
    row(fr, active=4 if t < 1.6 else None, gold=(0, 1, 2) if t > 5.2 else ())
    if t >= 0.4:
        card(fr, A("witch_trial"), *fly(t, 0.4, (SX[0], 300), (90, 100), 0.5), 92)
    sq, front = flip_at(t, 4.6, 0.4)
    card(fr, A("witch") if front else BACK, 320, 104, 104, flip=sq, glow=GOLD if t > 1.6 else None)
    pill(fr, "Accused: Maya", NAMES["Maya"], 320, 202, (t - 1.6) / 0.25, 17, ink=WHITE)
    pill(fr, "Sam interrupts Leo's turn", WHITE, 124, 206, window(t, 0.9, 2.6), 15)
    for i, (s, c) in votes.items():
        if yay:
            pill(fr, s, c, SX[i], 306, (t - 2.9 - 0.2 * i) / 0.25, 15)
    assert 2 + 1 > 1 + 1
    pill(fr, "Yay 3, Nay 2", WHITE, 510, 80, (t - 4.0) / 0.25, 20)
    pill(fr, "Convicted!", GREEN, 510, 126, (t - 4.5) / 0.25, 20)
    pill(fr, "The Village wins!", TOWN, 510, 172, (t - 5.1) / 0.25, 20)
    cap(fr, "Call a Witch Trial", "More Yay than Nay convicts. Play one on someone else's turn.")
    return fr


def slide6(t):
    fr = Frame()
    base(fr)
    row(fr, gold=(3, 4) if t > 5.0 else ())
    card(fr, A("witch"), 88, 106, 100, glow=EVIL)
    for j in range(3):
        card(fr, A("potion"), 190 + 66 * j, 84, 60, scale=back((t - 0.4 - 0.2 * j) / 0.3))
    for j, (r, w) in enumerate([("baker", "Priya"), ("weaver", "Alex")]):
        t0 = 2.0 + 1.1 * j
        x = 440 + 118 * j
        if t < t0:
            fr.rrect(x - 46, 22, 92, 129, 8, None, outline=mix(BG, WHITE, 0.4), width=2)
            fr.text(x, 86, "?", font("Black", 40), mix(BG, WHITE, 0.5))
        else:
            sq, front = flip_at(t, t0, 0.4)
            card(fr, A(r) if front else BACK, x, 86, 92, flip=sq, glow=EVIL if front else None)
        pill(fr, w, NAMES[w], x, 172, 1, 14, ink=WHITE)
    pill(fr, "3 potions: guess 2 roles", EVIL, 256, 160, window(t, 1.0, 9), 16, ink=WHITE)
    pill(fr, "Both right: the Village is cursed!", EVIL, 320, 212, (t - 4.6) / 0.25, 18, ink=WHITE)
    cap(fr, "Five potions and the Witch wins", "Or fewer, plus a guess for each. A wrong verdict wins it too.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 6.4), (slide3, 6.0), (slide4, 5.4), (slide5, 6.8), (slide6, 6.6)]
if __name__ == "__main__":
    kit_cli("which_craft", SLIDES)
