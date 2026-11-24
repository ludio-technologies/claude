#!/usr/bin/env python3
"""Quick Rules carousel for Who Goes There?: 7 players, Leo starts as the Thing, Night 1 turns Priya."""
from mafia_kit import *

U = "https://res.cloudinary.com/liars-club/image/upload/"
GRASS, NIGHT = art(U + "moon_grass_wallpaper_x55nyy.jpg", 700), art(U + "night_gj2zua.jpg", 700)
THING, VILL = art(U + "thing_qcecha.jpg"), art(U + "villager_dzh51h.jpg")
ALL = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo", "Kai"]
SLIME, PURPLE = (150, 205, 60), (92, 36, 128)
DARK = (34, 36, 62)


def idcard(fr, cx, cy, w, thing, sq=1.0, front=True, glow=None, dim=0.0):
    """Identity card: the game's role art, or a question-mark back."""
    if front:
        card(fr, THING if thing else VILL, cx, cy, w, flip=sq, r=10, glow=glow, dim=dim)
    elif sq > 0.04 and w > 4:
        fr.rrect(cx - w * sq / 2, cy - w / 2, w * sq, w, 10, (60, 66, 88), outline=WHITE, width=2)
        if sq > 0.6 and w > 20:
            fr.text(cx, cy, "?", font("Black", round(w * 0.55)), WHITE)


def slide1(t):
    fr = Frame()
    board(fr, GRASS, 0.35)
    xs = layout(ALL, 4, 60, 30, 520, 280, 12)
    for i, n in enumerate(ALL):
        x, y, w, h = xs[n]
        thing = n == "Leo"
        sq, front = flip_at(t, 1.2 + 0.12 * i if not thing else 2.8)
        idcard(fr, x, y - 10, 100, thing, sq, front, glow=EVIL if thing and t > 3.1 else None)
        fr.ellipse(x - 22, y + 56, 9, 9, CAST[n])
        fr.text(x - 8, y + 56, n, font("Bold", 16), WHITE, "lm")
    pill(fr, "1 Thing", EVIL, 500, 332, ease((t - 3.2) / 0.3), 19)
    pill(fr, "6 Villagers", TOWN, 320, 332, ease((t - 2.2) / 0.3), 19)
    fr.caption("One player is secretly a Thing", "Everyone else is a Villager. Find the Thing before it spreads!")
    return fr


def slide2(t):
    """Night 1: Leo converts Priya."""
    fr = Frame()
    board(fr, NIGHT, 0.25)
    turned = t > 2.2
    tile(fr, (140, 150, 170, 170), "Leo", border=EVIL, bg=DARK, icon=THING)
    wob = 5 * math.sin(t * 30) * window(t, 1.5, 2.3, 0.15)
    tile(fr, (490 + wob, 150, 170, 170), "Priya", "open" if turned else "shut", border=EVIL if turned else None, bg=mix(DARK, PURPLE, 0.6) if turned else DARK,
         icon=THING if turned else None, ik=ease((t - 2.2) / 0.3))
    if not turned:
        zzz(fr, 540, 110, t)
    k = ease((t - 0.8) / 0.9)
    if 0 < k < 1:
        coin(fr, THING, lerp(240, 400, k), 150 - 50 * math.sin(math.pi * k), 54, SLIME)
    pill(fr, "Who will you convert?", WHITE, 320, 42, window(t, 0.2, 2.0), 17)
    pill(fr, "You are now a Thing!", EVIL, 490, 268, ease((t - 2.4) / 0.3), 18)
    pill(fr, "Meets teammates tomorrow night", (60, 66, 84), 440, 314, ease((t - 3.4) / 0.3), 16)
    fr.caption("Each night, the Things spread", "Together, they turn one Villager into a brand new Thing.")
    return fr


VOTES = [(0.6, "Sam"), (1.0, "Maya"), (1.4, "Leo"), (1.9, "Kai")]


def slide3(t):
    """Check #1: 4 of 7 point at Alex, a Villager."""
    fr = Frame()
    board(fr, GRASS, 0.4)
    L = layout(ALL, 4, 34, 60, 572, 250, 10)
    for n in ALL:
        vs = [v for vt, v in VOTES if t >= vt] if n == "Alex" else []
        tile(fr, L[n], n, votes=vs if t < 2.7 else (), border=GOLD if len(vs) >= 4 else None, dim=0.55 if t > 2.5 and n != "Alex" else 0)
    pill(fr, "Check #1: who would you like to check?", WHITE, 320, 38, 1, 17)
    x, y, w, h = L["Alex"]
    if t > 2.7:
        sq, front = flip_at(t, 3.0)
        k = ease((t - 2.7) / 0.3)
        idcard(fr, x, y - 14, 92 * k, False, sq, front, glow=TOWN if t > 3.4 else None)
    pill(fr, "4 of 7 is a majority", GOLD, 320, 334, window(t, 1.9, 3.3), 18)
    pill(fr, "Alex is a Villager. Safe!", TOWN, 320, 334, ease((t - 3.4) / 0.3), 19)
    fr.caption("By day, check 2 players", "Point at someone. A majority vote reveals what they are.")
    return fr


def slide4(t):
    """Check #2 hits Leo, so there is an extra check; Jo is a Villager and the day ends."""
    fr = Frame()
    board(fr, GRASS, 0.4)
    for i, (head, who, thing, t0) in enumerate((("Check #2", "Leo", True, 0.4), ("Extra check!", "Jo", False, 2.6))):
        x = 170 + i * 300
        if t < t0:
            continue
        sq, front = flip_at(t, t0 + 0.7)
        done = t > t0 + 1.2
        idcard(fr, x, 178, 150 * back(ease((t - t0) / 0.3)), thing, sq, front, glow=(EVIL if thing else TOWN) if done else None, dim=0.35 if thing and done else 0)
        pill(fr, head, GOLD if i else WHITE, x, 54, ease((t - t0) / 0.3), 19)
        pill(fr, who, CAST[who], x, 268, ease((t - t0) / 0.3), 16)
        pill(fr, "A Thing! Leo is dead" if thing else "Villager. Night falls", EVIL if thing else TOWN, x, 318, ease((t - t0 - 1.2) / 0.3), 17)
    arrow(fr, (276, 178), (362, 178), (t - 2.2) / 0.4, GOLD, 7)
    fr.caption("Catch a Thing, check again", "On the second check, every Thing you find earns another one.")
    return fr


def slide5(t):
    """Villagers win."""
    fr = Frame()
    for i in range(2):
        fr.rrect(24 + i * 302, 18, 290, 340, 16, mix(TOWN, (20, 22, 30), 0.7), outline=TOWN, width=3)
    confetti(fr, t, 1.8, x=24, w=592, h=336, n=40)
    L = layout(["Leo", "Priya"], 2, 46, 96, 246, 136)
    out = t > 1.0
    for n in L:
        tile(fr, L[n], n, "x" if out else "open", border=EVIL, icon=THING, dim=0.45 if out else 0)
    pill(fr, "Every Thing is dead", TOWN, 169, 290, ease((t - 1.3) / 0.3), 19)
    pill(fr, "or", WHITE, 320, 164, ease((t - 2.0) / 0.3), 18)
    if t > 2.0:
        M = layout(["Maya", "Kai"], 2, 348, 96, 246, 136)
        tile(fr, M["Maya"], "Maya", border=TOWN, icon=VILL)
        tile(fr, M["Kai"], "Kai", border=EVIL, icon=THING)
    pill(fr, "2 left, one a Villager", TOWN, 471, 290, ease((t - 2.5) / 0.3), 19)
    pill(fr, "Villagers win", WHITE, 169, 58, 1, 20)
    pill(fr, "Villagers win", WHITE, 471, 58, ease((t - 2.0) / 0.3), 20)
    fr.caption("Villagers: wipe out the Things", "Surviving until only two players are left works as well.")
    return fr


def slide6(t):
    """Things win: 4 alive, 3 Things (Kai is brand new and still counts)."""
    fr = Frame()
    board(fr, NIGHT, 0.3)
    confetti(fr, t, 3.4, n=40)
    names = ["Leo", "Priya", "Kai", "Maya"]
    L = layout(names, 4, 44, 90, 552, 150, 14)
    for n in names:
        th = n != "Maya"
        tile(fr, L[n], n, border=EVIL if th and t > 0.6 else TOWN if not th else None, bg=DARK,
             icon=THING if th else VILL, ik=ease((t - 0.5) / 0.3))
    pill(fr, "Brand new Things count too", (60, 66, 84), L["Kai"][0], 290, ease((t - 2.2) / 0.3), 15)
    pill(fr, "3 of 4 are Things!", EVIL, 320, 52, ease((t - 3.0) / 0.3), 22)
    fr.caption("Things: take over the village", "They win with 3 of 4 players, 4 of 5 or 6, or 5 of 7.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.4), (slide3, 5.4), (slide4, 5.8), (slide5, 5.2), (slide6, 5.4)]
if __name__ == "__main__":
    kit_cli("who_goes_there", SLIDES)
