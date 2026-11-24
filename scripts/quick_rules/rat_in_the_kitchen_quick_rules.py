#!/usr/bin/env python3
"""Quick Rules carousel for Rat in the Kitchen. One 4-player game: 1 Rat, 4 Entrees, 15 Dirty Dishes."""
from tricks_kit import *
from roles_kit import goal, coin

ICON = {k: art(BASE + f"v1690350842/images/cthulhu/icons8-{f}-100.png", 100)
        for k, f in (("rat", "rat"), ("entree", "meal"), ("dish", "dead-food"))}
WALL = art(BASE + "kitchen_background_jb7yuf.jpg", 500)
CHEF, INSP = art(BASE + "v1690351294/chef_aqsu9l.avif", 300), art(BASE + "v1690351295/health_inspector_b2ymir.jpg", 500)
CHEF_C, INSP_C = (147, 151, 153), (41, 122, 77)
WHO = ["Sam", "Priya", "Alex", "Maya"]
CUR = [SAM, PRIYA, ALEX, MAYA]
PX = seat_x(4)


def tile(fr, key, x, y, w=40, flip=1.0, scale=1.0, glow=None):
    """A game card: icon on white, or the kitchen card back."""
    h = w * 1.25
    if key is None:
        card(fr, WALL, x, y, w, h, flip=flip, scale=scale, glow=glow)
        ww, hh = w * scale * abs(flip), h * scale
        if ww > 4:
            fr.rrect(x - ww / 2, y - hh / 2, ww, hh, 6, None, outline=WHITE, width=2)
        return
    ww, hh = w * scale * abs(flip), h * scale
    if ww < 3:
        return
    if glow:
        fr.rrect(x - ww / 2 - 4, y - hh / 2 - 4, ww + 8, hh + 8, 9, glow)
    fr.rrect(x - ww / 2, y - hh / 2, ww, hh, 6, WHITE)
    s = w * 0.78 * scale
    im = ICON[key].resize((max(1, S(s * abs(flip))), max(1, S(s))), Image.LANCZOS)
    fr.im.paste(im, (S(x) - im.width // 2, S(y) - im.height // 2), im)


def spot(i, j, n, y=92):
    """Position of card j of player i's n cards (rows of 3 or 2)."""
    top = 3 if n > 4 else 2
    row, k = (0, j) if j < top else (1, j - top)
    cnt = top if row == 0 else n - top
    return PX[i] + (k - (cnt - 1) / 2) * 42, y + row * 60


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.7)
    goal(fr, CHEF, "Chefs", "Find every Entree in 4 rounds", 44, 28, 552, 86, CHEF_C, ease((t - 0.3) / 0.4), 68)
    goal(fr, INSP, "Inspectors", "Find the Rat, or run out the clock", 44, 126, 552, 86, INSP_C, ease((t - 1.0) / 0.4), 68)
    if t > 1.8:
        fr.text(320, 232, "The deck for 4 players", font("Bold", 15), SUBTEXT)
    for i, (k, s) in enumerate((("entree", "4 Entrees"), ("rat", "1 Rat"), ("dish", "15 Dirty Dishes"))):
        x = 130 + 190 * i
        tile(fr, k, x, 284, 48, scale=back((t - 2.0 - 0.4 * i) / 0.35))
        if t > 2.2 + 0.4 * i:
            fr.text(x, 336, s, font("Bold", 16), WHITE)
    cap(fr, "Chefs vs. Inspectors", "Roles are secret. Nobody knows who their teammates are.")
    return fr


HAND = ["dish", "dish", "entree", "dish", "dish"]


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.6)
    shuffle = t > 2.5
    order = [3, 0, 4, 2, 1]
    for j, k in enumerate(HAND):
        x = 320 + (j - 2) * 104
        q, hid = flip_at(t, 2.2)
        if t >= 2.8:
            kk = ease((t - 2.8) / 1.2)
            x = lerp(x, 320 + (order[j] - 2) * 104, kk)
        y = 170 - (30 * math.sin(math.pi * ease((t - 2.8) / 1.2)) * (1 if j % 2 else -1) if t >= 2.8 else 0)
        tile(fr, None if hid else k, x, y, 84, flip=q if 2.2 <= t < 2.7 else 1, scale=back((t - 0.1 * j) / 0.4))
    pill(fr, "Sam's 5 cards", WHITE, 320, 62, window(t, 0.4, 2.2), 18)
    pill(fr, "Shuffled face down", WHITE, 320, 62, ease((t - 2.8) / 0.3), 18)
    pill(fr, "1 Entree is in here somewhere", GOLD, 320, 290, ease((t - 4.0) / 0.3), 19)
    cap(fr, "Know what you have, not where", "Look at your cards. Then they go face down in front of you.")
    return fr


TURNS = [(1.2, 0, 1, 1, "dish"), (2.7, 1, 2, 3, "entree"), (4.2, 2, 0, 0, "dish"), (5.7, 0, 3, 2, "dish")]
assert all(a[2] == b[1] for a, b in zip(TURNS, TURNS[1:])) and all(x[1] != x[2] for x in TURNS)


def board(fr, t, n, turns):
    for i in range(4):
        for j in range(n):
            x, y = spot(i, j, n)
            hit = [u for u in turns if (u[2], u[3]) == (i, j)]
            q, front = flip_at(t, hit[0][0]) if hit else (1, False)
            tile(fr, hit[0][4] if front else None, x, y, 38, flip=q, glow=GOLD if front and hit[0][4] == "entree" else None)


def slide3(t):
    fr = Frame()
    table(fr, WALL, dark=0.6)
    act = TURNS[0][1]
    for u in TURNS:
        if t > u[0] + 0.7:
            act = u[2]
    board(fr, t, 5, TURNS)
    pill(fr, f"Turn {min(4, 1 + sum(1 for u in TURNS if t > u[0] + 0.7))} of 4", WHITE, 320, 36, 1, 15)
    for pt, a, b, j, k in TURNS:
        if pt + 0.4 < t < pt + 1.4:
            pill(fr, "An Entree!" if k == "entree" else "Dirty Dish", GOLD if k == "entree" else WHITE, PX[b], 220, window(t, pt + 0.4, pt + 1.4), 15)
    seats(fr, [(w, "Next!" if i == act and t > 1.9 else "") for i, w in enumerate(WHO)], active=act, h=80)
    for pt, a, b, j, k in TURNS:
        if pt - 0.9 < t < pt + 0.8:
            x, y = spot(b, j, 5)
            Glide(CUR[a], (x, -70), [(pt, (x + 4, y + 8))], (x, -70), pt + 0.75).draw(fr, t)
    cap(fr, "Flip someone else's card", "Whoever owns the flipped card takes the next turn.")
    return fr


def slide4(t):
    """Round 1 over: 4 flipped cards leave, 16 are reshuffled, 4 each."""
    fr = Frame()
    table(fr, WALL, dark=0.6)
    flipped = [(u[2], u[3], u[4]) for u in TURNS]
    if t < 3.6:
        for i in range(4):
            for j in range(5):
                f = [u for u in flipped if u[:2] == (i, j)]
                x, y = spot(i, j, 5)
                if f:
                    k = ease((t - 0.8) / 0.6)
                    tile(fr, f[0][2], x, y - 30 * k, 38, scale=1 - k)
                else:
                    x, y = fly(t, 2.2, (x, y), (320 + (j - 2) * 2, 124), 0.7)
                    tile(fr, None, x, y, 38)
    else:
        for i in range(4):
            for j in range(4):
                x, y = fly(t, 3.6 + 0.06 * (j * 4 + i), (320, 124), spot(i, j, 4), 0.5)
                tile(fr, None, x, y, 38)
    pill(fr, "Flipped cards are discarded", WHITE, 320, 214, window(t, 0.8, 2.3), 18)
    pill(fr, "Shuffle the rest", WHITE, 320, 214, window(t, 2.4, 3.6), 18)
    pill(fr, "Round 2 of 4", GOLD, 320, 214, ease((t - 4.4) / 0.3), 18)
    n = "4 cards" if t > 4.4 else "" if t > 2.2 else "5 cards" if t < 0.8 else ""
    seats(fr, [(w, n) for w in WHO], active=3, h=80)
    cap(fr, "Deal again, one card fewer", "A round has one turn per player. There are 4 rounds.")
    return fr


def slide5(t):
    fr = Frame()
    for x, col in ((20, CHEF_C), (326, INSP_C)):
        fr.rrect(x, 14, 294, 340, 16, mix(BG, col, 0.22), outline=col, width=3)
    if t > 2.0:
        confetti(fr, t, 2.0, x=24, y=18, w=286, h=332, n=30)
    coin(fr, CHEF, 167, 72, 80, CHEF_C)
    coin(fr, INSP, 473, 72, 80, INSP_C)
    for j in range(4):
        x, y = 167 + (j - 1.5) * 64, 176
        q, front = flip_at(t, 0.3 + 0.4 * j)
        tile(fr, "entree" if front else None, x, y, 56, flip=q)
    q, front = flip_at(t, 2.8)
    tile(fr, "rat" if front else None, 473, 176, 66, flip=q, glow=RED if front else None)
    fr.text(167, 252, "All Entrees flipped", font("Black", 19), WHITE)
    fr.text(473, 252, "The Rat is flipped", font("Black", 19), WHITE)
    pill(fr, "Chefs win!", WHITE, 167, 310, ease((t - 2.0) / 0.3), 22)
    pill(fr, "Inspectors win!", GREEN, 473, 310, ease((t - 3.3) / 0.3), 22)
    cap(fr, "Find the food or the Rat", "If 4 rounds end with Entrees left, the Inspectors win too.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.6), (slide3, 7.2), (slide4, 6.0), (slide5, 5.4)]
if __name__ == "__main__":
    kit_cli("rat_in_the_kitchen", SLIDES)
