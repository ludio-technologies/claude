#!/usr/bin/env python3
"""Quick Rules carousel for Picky Eaters."""
from tricks_kit import *

D = BASE + "images/picky_eaters/"
F = lambda n: art(D + f"food/{n}.png", 240)
R = lambda n: art(D + f"recipes/{n}.png", 320)
G = lambda n: art(D + f"guests/{n}.png", 420)
I = lambda n: art(D + f"items/{n}.png", 300)
X = lambda n: art(D + f"special/{n}.png", 240)
BACK, GBACK = art(D + "recipe_cardback.png", 240), art(D + "guests_cardback.png", 300)
WALL = art(BASE + "kitchen_background_jb7yuf.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)


def base(fr):
    table(fr, WALL, dark=0.5)


def slide1(t):
    fr = Frame()
    base(fr)
    n = 0 if t < 2.0 else min(5, int((t - 2.0) / 0.4))
    seats(fr, [(w, f"{n} cards") for w in WHO])
    sq, front = flip_at(t, 0.6, 0.5)
    card(fr, G("rosie") if front else GBACK, 170, 128, 116, flip=sq)
    pile(fr, BACK, 440, 122, 84)
    pill(fr, "Rosie is coming to dinner!", GOLD, 440, 36, window(t, 1.2, 9), 16)
    for k in range(5):
        t0 = 1.9 + 0.4 * k
        for i in range(4):
            if t0 <= t < t0 + 0.4:
                card(fr, BACK, *fly(t, t0, (440, 122), (SX[i], 290), 0.4), 44)
    pill(fr, "Hand limit: 10", WHITE, 440, 206, window(t, 4.4, 9), 15)
    cap(fr, "A new guest every round", "Each of the 5 rounds, a guest arrives and everyone draws 5.")
    return fr


def slide2(t):
    fr = Frame()
    base(fr)
    seats(fr, [(w, "") for w in WHO], active=0, h=70)
    opts = [(X("shop"), "Take 1 from the market"), (X("discard_2"), "Discard 2, draw 1"), (R("pizza"), "Serve a recipe"),
            (I("seasoning"), "Play a special item"), (X("pass"), "Sit out until next round")]
    cur = int(t / 1.05) if t < 5.25 else 4
    for i, (im, s) in enumerate(opts):
        card(fr, im, 92 + 114 * i, 112 - (8 if i == cur else 0), 92, h=122, glow=GOLD if i == cur else None, dim=0 if i == cur else 0.35)
    pill(fr, opts[cur][1], GOLD, min(max(92 + 114 * cur, 120), 510), 210, (t - 1.05 * cur) / 0.25, 17)
    cap(fr, "On your turn, do one thing", "Keep taking turns until everybody has passed.")
    return fr


def slide3(t):
    """Sam: bread + cheese. Then Priya: pizza without tomato, 3 discards."""
    fr = Frame()
    base(fr)
    second = t >= 3.4
    u = t - 3.4
    seats(fr, [(w, "") for w in WHO], active=1 if second else 0, h=70)
    if not second:
        on = t > 0.9
        for j, n in enumerate(["bread", "cheese"]):
            x, y = fly(t, 1.5, (110 + 110 * j, 112), (430, 112), 0.6)
            if t < 2.1:
                card(fr, F(n), x, y, 88, scale=1 - 0.7 * ease((t - 1.5) / 0.6), glow=GREEN if on else None)
        card(fr, R("grilled_cheese"), 430, 112, 116, glow=GREEN if t > 2.1 else None)
        pill(fr, "Served!", GREEN, 430, 216, (t - 2.2) / 0.25, 17)
        pill(fr, "Sam has both ingredients", WHITE, 166, 206, window(t, 0.5, 3.4), 16)
    else:
        for j, n in enumerate(["bread", "cheese"]):
            x, y = fly(u, 1.6, (80 + 78 * j, 84), (450, 104), 0.5)
            if u < 2.1:
                card(fr, F(n), x, y, 66, glow=GREEN, scale=1 - 0.7 * ease((u - 1.6) / 0.5))
        if u < 1.8:
            fr.rrect(203, 39, 66, 90, 8, None, outline=RED, width=3)
            fr.text(236, 84, "?", font("Black", 34), RED)
            pill(fr, "No tomato!", RED, 236, 144, u / 0.25, 14)
        pill(fr, "Priya serves it anyway!", GREEN, 170, 112, (u - 2.1) / 0.25, 17)
        for j, n in enumerate(["rice", "fish", "egg"]):
            x, y = 80 + 78 * j, 196
            if u > 1.6:
                x, y = fly(u, 1.6, (x, y), (x, 420), 0.5)
            if y < 400:
                card(fr, F(n), x, y, 46, glow=RED if u > 1.0 else None)
        card(fr, R("pizza"), 450, 104, 108, glow=GREEN if u > 2.1 else None)
        pill(fr, "Discard 3 cards instead", RED, 450, 210, window(u, 0.9, 9), 17)
    cap(fr, "Serve a recipe", "Use up its ingredients. Missing just one? Discard any 3 cards.")
    return fr


def slide4(t):
    fr = Frame()
    base(fr)
    score = 2 + (4 if t > 2.0 else 0) + (-1 if t > 3.2 else 0)
    seats(fr, [("Sam", f"{score} pts" if t > 0.8 else "0 pts")] + [(w, "0 pts") for w in WHO[1:]], active=0)
    card(fr, R("grilled_cheese"), 100, 110, 112)
    pill(fr, "+2", GREEN, 100, 206, (t - 0.8) / 0.25, 20)
    card(fr, G("rosie"), 330, 108, 104, glow=GREEN if 1.5 < t < 3 else None)
    card(fr, G("mia"), 530, 108, 104, glow=RED if t > 2.7 else None)
    pill(fr, "Loves it: +4", GREEN, 330, 216, (t - 1.8) / 0.25, 17)
    pill(fr, "Dislikes it: -1", RED, 530, 216, (t - 3.0) / 0.25, 17)
    if 1.3 < t:
        fr.text(215, 100, "Rosie and Mia", font("Bold", 14), WHITE)
        fr.text(215, 120, "both score it", font("Bold", 14), WHITE)
    pill(fr, "2 + 4 - 1 = 5", GOLD, 215, 160, (t - 3.6) / 0.25, 17)
    cap(fr, "Every guest judges it", "Love +4, like +2, dislike -1, restriction -3. Each recipe is +2.")
    return fr


def slide5(t):
    fr = Frame()
    base(fr)
    hit = t > 2.2
    seats(fr, [("Sam", "1 pt" if t > 3.6 else "5 pts"), ("Priya", "4 pts"), ("Alex", "0 pts"), ("Maya", "0 pts")], active=1,
          badges={0: ("-4", RED, ease((t - 3.6) / 0.3))} if t > 3.6 else None)
    card(fr, R("grilled_cheese"), 120, 108, 112, glow=RED if hit else None)
    pill(fr, "Sam's", NAMES["Sam"], 120, 204, 1, 15, ink=WHITE)
    x, y = (300, 112) if t < 1.6 else fly(t, 1.6, (300, 112), (150, 120), 0.6)
    card(fr, I("seasoning"), x, y, lerp(110, 78, ease((t - 1.6) / 0.6)), scale=back(t / 0.4))
    pill(fr, "Rosie: love becomes like", WHITE, 450, 84, (t - 2.4) / 0.25, 17)
    pill(fr, "Mia: dislike becomes restriction", WHITE, 450, 132, (t - 2.9) / 0.25, 17)
    pill(fr, "2 + 2 - 3 = 1", RED, 450, 184, (t - 3.6) / 0.25, 18)
    cap(fr, "Special items change scores", "Extra Seasoning knocks a rival's recipe down one notch.")
    return fr


def slide6(t):
    fr = Frame()
    base(fr)
    confetti(fr, t, 3.8)
    names = ["rosie", "mia", "victor", "felix", "greg"]
    for i, n in enumerate(names):
        k = (t - 0.2 - 0.35 * i) / 0.35
        card(fr, G(n), 92 + 114 * i, 112, 94, scale=back(k) if k > 0 else 0)
    pill(fr, "Everyone passed. Round 5 is over!", GOLD, 320, 222, window(t, 2.3, 9), 17)
    seats(fr, [("Sam", "19 pts"), ("Priya", "26 pts"), ("Alex", "22 pts"), ("Maya", "17 pts")], gold=(1,) if t > 3.6 else ())
    cap(fr, "Most points after 5 rounds wins!", "Tied? Whoever was later in the starting turn order wins.")
    return fr


assert 2 + 4 - 1 == 5 and 2 + 2 - 3 == 1 and max(19, 26, 22, 17) == 26
SLIDES = [(slide1, 5.6), (slide2, 5.6), (slide3, 6.6), (slide4, 5.6), (slide5, 5.6), (slide6, 5.4)]
if __name__ == "__main__":
    kit_cli("picky_eaters", SLIDES)
