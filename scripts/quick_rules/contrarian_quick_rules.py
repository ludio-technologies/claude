#!/usr/bin/env python3
"""Quick Rules carousel for Con-trarian. Five players: Priya is the Master, Alex the Con Artist, Maya the Tracker,
Sam and Leo are Members. Word COOKIE. Slide 4: guessed, and Alex picks the wrong Tracker, so the Commons win.
Slide 5 is the other branch: time runs out and the table votes for the Con Artist (3 of 5 find Alex)."""
from qr_kit import *
from lexicon_quick_rules import name_tag, MASTER, CON, COMMONS, CX, WHO, BLUE_M, GREEN_C, GRAY_C

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
PURPLE = (128, 0, 128)
_tr = art(BASE + "tracker_zuvrgt.png")
TRACKER = Image.new("RGBA", _tr.size, (236, 222, 246, 255))
TRACKER.paste(_tr, (0, 0), _tr)
_b = art(BASE + "contrarian_banner_sr9dl6.webp")
BACK = _b.crop((70, 0, 70 + _b.height, _b.height))
WALL = art(BASE + "contrarian_wallpaper_lkxovv.webp", 700)
ROLE = dict(Priya=(MASTER, "Master", BLUE_M), Alex=(CON, "Con Artist", GRAY_C), Maya=(TRACKER, "Tracker", PURPLE),
            Sam=(COMMONS, "Member", GREEN_C), Leo=(COMMONS, "Member", GREEN_C))
ink_of = lambda c: INK if c == GRAY_C else WHITE


def person(fr, t, n, x, y, sz, rev=None, glow=None, label=True):
    sq, front = flip_at(t, rev) if rev is not None else (1, False)
    im, lab, col = ROLE[n]
    card(fr, im if front else BACK, x, y, sz, sz, flip=sq, r=10, glow=glow)
    name_tag(fr, n, x, y - sz / 2 - 22)
    if front and label:
        pill(fr, lab, col, x, y + sz / 2 + 20, ease((t - rev - 0.4) / 0.3), 15, ink=ink_of(col))


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.1)
    at = dict(Priya=0.8, Alex=2.2, Maya=3.6, Sam=5.0, Leo=5.15)
    for i, n in enumerate(WHO):
        person(fr, t, n, CX[i], 160, 106, at[n])
    for a, b, s in ((1.2, 2.2, "Everyone knows the Master"), (2.6, 3.6, "The Con Artist tries to stop you"),
                    (4.0, 5.0, "The Tracker secretly helps you"), (5.4, 99, "Members just want to guess the word")):
        pill(fr, s, WHITE, 320, 308, window(t, a, b), 18)
    fr.caption("Four kinds of roles", "The Con Artist and the Tracker keep their roles secret.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.1)
    pick, show = 1.9, 2.9
    if t < show:
        vote(fr, "Priya is picking the secret word!", ["pirate", "camera", "cookie", "TYPE MY OWN WORD"], 2 if t > pick else None, y=56)
        Glide(("Priya", NAMES["Priya"]), (W + 60, 300), [(pick, vote_row(120, 56, 400, 2))], (W + 60, 300), show).draw(fr, t)
    else:
        k = back((t - show) / 0.4)
        for n, x in (("Priya", 124), ("Alex", 320), ("Maya", 516)):
            im, lab, col = ROLE[n]
            card(fr, im, x, 138, 120, 120, scale=k, r=12)
            name_tag(fr, n, x, 220)
            pill(fr, lab, col, x, 48, ease((t - show - 0.2) / 0.3), 16, ink=ink_of(col))
            speech(fr, "The word is: cookie", x, 280, ease((t - show - 0.6) / 0.3), tail="up", size=16)
    fr.caption("The Master picks a secret word", "The Con Artist and the Tracker both get to see it.")
    return fr


QA = [("Sam", "Can you eat it?", "Yes!", None), ("Alex", "Is it a vegetable?", "No!", "Con Artist"), ("Maya", "Is it a dessert?", "Yes!", "Tracker"),
      ("Alex", "Is it frozen?", "No!", "Con Artist"), ("Leo", "Is it a cookie?", "Yes!", None)]


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.1)
    card(fr, MASTER, 540, 120, 120, 120, r=12)
    name_tag(fr, "Priya", 540, 202)
    pill(fr, "Master", BLUE_M, 540, 42, 1, 15, ink=WHITE)
    for i, (n, q, a, r) in enumerate(QA):
        st, y = 0.4 + 1.2 * i, 54 + 60 * i
        k = ease((t - st) / 0.3)
        if k <= 0.02:
            continue
        name_tag(fr, n, 64, y)
        speech(fr, q, 196, y, k, tail=None, maxw=240, size=17)
        pill(fr, a, GREEN if a == "Yes!" else RED, 326, y, ease((t - st - 0.45) / 0.25), 17, ink=INK if a == "Yes!" else WHITE)
        if r:
            pill(fr, "Throws you off" if r == "Con Artist" else "Steers you right", GRAY_C if r == "Con Artist" else PURPLE, 420, y + 1,
                 ease((t - st - 0.8) / 0.25), 13, ink=ink_of(GRAY_C if r == "Con Artist" else PURPLE))
    pill(fr, "Guessed!", GOLD, 540, 262, ease((t - 6.3) / 0.3), 23)
    timer(fr, timer_str(300 - int(max(0, t) * 22)), x=507, y=306)
    fr.caption("Ask yes/no questions", "You get 5 minutes to guess the word. Who's really helping?")
    return fr


def slide4(t):
    """Guessed: the Con Artist picks Leo, but Maya is the Tracker."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.1)
    clk, rev = 2.2, 3.4
    card(fr, CON, 110, 146, 130, 130, r=12)
    name_tag(fr, "Alex", 110, 56)
    pill(fr, "Con Artist", GRAY_C, 110, 234, 1, 16, ink=INK)
    if t < rev + 0.8:
        speech(fr, "Who is the Tracker?", 110, 290, window(t, 0.4, rev + 0.6), tail="up", size=16)
    for n, x in (("Sam", 290), ("Maya", 420), ("Leo", 550)):
        person(fr, t, n, x, 146, 106, rev if n == "Maya" else (rev - 0.5 if n == "Leo" else None), glow=RED if n == "Leo" and t >= clk else None)
    pill(fr, "Wrong! Maya was the Tracker", GOLD, 420, 270, ease((t - rev - 0.6) / 0.3), 18)
    pill(fr, "The Commons win!", GREEN_C, 420, 318, ease((t - rev - 1.2) / 0.3), 20, ink=WHITE)
    Glide(("Alex", NAMES["Alex"]), (W + 60, 300), [(clk, (560, 160))], (W + 60, 320), 3.1).draw(fr, t)
    fr.caption("Guessed? Find the Tracker", "The Con Artist gets 1 minute to guess who the Tracker is.")
    return fr


VOTES = [("Leo", "Alex", 1.6), ("Alex", "Sam", 2.2), ("Maya", "Alex", 2.8), ("Priya", "Sam", 3.3), ("Sam", "Alex", 3.9)]
assert sum(v == "Alex" for _, v, _ in VOTES) == 3 > 5 / 2


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.1)
    rev = 4.6
    tg = ["Sam", "Alex", "Maya", "Leo"]
    for i, n in enumerate(tg):
        x = 98 + 148 * i
        person(fr, t, n, x, 144, 108, rev if n == "Alex" else None, glow=RED if n == "Alex" and t > 4.0 else None, label=False)
        for j, (v, _, vt) in enumerate([q for q in VOTES if q[1] == n]):
            kk = back((t - vt) / 0.3)
            if kk > 0.05:
                f = font("Bold", max(5, round(14 * kk)))
                w = fr.textw(v, f) + 20
                fr.rrect(x - w / 2, 212 + 30 * j, w, 25, 12, NAMES[v], outline=WHITE, width=1)
                fr.text(x, 224.5 + 30 * j, v, f, WHITE)
    pill(fr, "Time's up!", RED, 320, 262, window(t, 0.3, 1.6), 22)
    pill(fr, "Alex is the Con Artist. The Commons win!", GOLD, 320, 324, ease((t - rev - 0.5) / 0.3), 19)
    fr.caption("Out of time? Find the Con Artist", "Everyone votes. A majority for one player ends it right away.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.1)
    rows = [("Word guessed, Tracker hidden", "Commons win!", GREEN_C, COMMONS, 0.3), ("Word guessed, Tracker found", "Con Artist wins!", GRAY_C, CON, 1.5),
            ("Not guessed, Con Artist caught", "Commons win!", GREEN_C, COMMONS, 2.7), ("Not guessed, Con Artist hidden", "Con Artist wins!", GRAY_C, CON, 3.9)]
    for i, (a, b, c, im, st) in enumerate(rows):
        y = 58 + 84 * i
        k = ease((t - st) / 0.35)
        if k <= 0.02:
            continue
        x = lerp(-600, 34, k)
        fr.rrect(x, y - 36, 572, 72, 14, PANEL, outline=c, width=3)
        card(fr, im, x + 48, y, 68, 58, r=8)
        fr.text(x + 96, y, a, font("Bold", 18), WHITE, "lm")
        pill(fr, b, c, x + 472, y, ease((t - st - 0.5) / 0.3), 16, ink=ink_of(c))
    fr.caption("Who wins?", "Either side can still turn it around at the end!")
    return fr


SLIDES = [(slide1, 6.8), (slide2, 5.8), (slide3, 7.6), (slide4, 6.0), (slide5, 6.6), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("contrarian", SLIDES)
