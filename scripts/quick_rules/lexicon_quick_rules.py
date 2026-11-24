#!/usr/bin/env python3
"""Quick Rules carousel for Lexi-con. Five players: Priya is the Master, Alex the Con Artist, Sam, Maya and Leo are Members.
Word BANANA is guessed (+1 each). Sam, Priya and Maya vote for Alex (+1 each), a majority, so the Commons
(with the Master) get +1 more: Sam 3, Priya 3, Maya 3, Leo 2, Alex 1."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
MASTER, CON, COMMONS = art(BASE + "master_tabwxu.webp"), art(BASE + "insider_mdtvh2.jpg"), art(BASE + "commons_i6osix.webp")
CON = CON.crop((0, 60, 274, 420))
BANNER = art(BASE + "lexicon_banner_bobe40.png")
WALL = art(BASE + "spies_background_y6rcht.webp", 700)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]
CX = [20 + i * 122 + 56 for i in range(5)]
BLUE_M, GREEN_C, GRAY_C = (52, 92, 220), (41, 122, 77), (147, 151, 153)


def name_tag(fr, n, x, y):
    f = font("Bold", 16)
    w = fr.textw(n, f) + 22
    fr.rrect(x - w / 2, y - 13, w, 26, 13, NAMES[n])
    fr.text(x, y, n, f, WHITE)


def role_row(fr, t, reveal, y=172, w=106, h=106):
    """reveal: {name: (time, art, label, color)}; unrevealed cards show the game's banner."""
    for i, n in enumerate(WHO):
        sq, front = (1, False)
        if n in reveal:
            sq, front = flip_at(t, reveal[n][0])
        card(fr, reveal[n][1] if front else BANNER, CX[i], y, w, h, flip=sq, r=10)
        name_tag(fr, n, CX[i], y - h / 2 - 22)
        if front:
            pill(fr, reveal[n][2], reveal[n][3], CX[i], y + h / 2 + 20, ease((t - reveal[n][0] - 0.4) / 0.3), 15, ink=WHITE if reveal[n][3] != GRAY_C else INK)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.35)
    role_row(fr, t, {"Priya": (0.9, MASTER, "Master", BLUE_M), "Alex": (2.4, CON, "Con Artist", GRAY_C),
                     "Sam": (3.8, COMMONS, "Member", GREEN_C), "Maya": (3.95, COMMONS, "Member", GREEN_C), "Leo": (4.1, COMMONS, "Member", GREEN_C)})
    pill(fr, "Everyone knows the Master", WHITE, 320, 324, window(t, 1.4, 2.4), 18)
    pill(fr, "One player is secretly the Con Artist", WHITE, 320, 324, window(t, 2.8, 4.2), 18)
    pill(fr, "Everyone else is in the Commons", WHITE, 320, 324, ease((t - 4.6) / 0.3), 18)
    fr.caption("One Master, one Con Artist", "The rest are Members of the Commons. Only the Master is public.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.35)
    pick, show = 1.9, 2.9
    if t < show:
        vote(fr, "Priya is picking the secret word!", ["castle", "banana", "camera", "TYPE MY OWN WORD"], 1 if t > pick else None, y=56)
        Glide(("Priya", NAMES["Priya"]), (W + 60, 300), [(pick, vote_row(120, 56, 400, 1))], (W + 60, 300), show).draw(fr, t)
    else:
        k = back((t - show) / 0.4)
        for im, x, n, lab in ((MASTER, 180, "Priya", "Master"), (CON, 460, "Alex", "Con Artist")):
            card(fr, im, x, 130, 130, 130, scale=k, r=12)
            name_tag(fr, n, x, 216)
            pill(fr, lab, BLUE_M if n == "Priya" else GRAY_C, x, 40, ease((t - show - 0.2) / 0.3), 16, ink=WHITE if n == "Priya" else INK)
            speech(fr, "The word is: banana", x, 274, ease((t - show - 0.6) / 0.3), tail="up")
        pill(fr, "Shhh!", GOLD, 320, 130, ease((t - show - 1.3) / 0.3), 22)
    fr.caption("The Master picks a secret word", "The Con Artist gets to see it too!")
    return fr


QA = [("Sam", "Is it alive?", "No!"), ("Alex", "Can you eat it?", "Yes!"), ("Maya", "Is it a fruit?", "Yes!"), ("Alex", "Is it yellow?", "Yes!"), ("Leo", "Is it a banana?", "Yes!")]


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.35)
    card(fr, MASTER, 526, 120, 130, 130, r=12)
    name_tag(fr, "Priya", 526, 208)
    pill(fr, "Master", BLUE_M, 526, 40, 1, 15, ink=WHITE)
    for i, (n, q, a) in enumerate(QA):
        st = 0.4 + 1.1 * i
        y = 54 + 58 * i
        k = ease((t - st) / 0.3)
        if k <= 0.02:
            continue
        name_tag(fr, n, 84, y)
        speech(fr, q, 222, y, k, tail=None, maxw=240, size=18)
        pill(fr, a, GREEN if a == "Yes!" else RED, 372, y, ease((t - st - 0.45) / 0.25), 18, ink=INK if a == "Yes!" else WHITE)
    pill(fr, "Guessed!", GOLD, 526, 264, ease((t - 6.0) / 0.3), 24)
    left = 300 - int(max(0, t) * 22)
    timer(fr, timer_str(left), x=493, y=312, hot=False)
    fr.caption("Ask yes/no questions", "You get 5 minutes. The Con Artist secretly nudges you along.")
    return fr


VOTES = [("Sam", "Alex", 0.8), ("Leo", "Sam", 1.5), ("Maya", "Alex", 2.2), ("Alex", "Sam", 2.9), ("Priya", "Alex", 3.7)]
assert sum(v == "Alex" for _, v, _ in VOTES) == 3 > 5 / 2


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.35)
    caught = 4.5
    tg = ["Sam", "Alex", "Maya", "Leo"]
    tx = lambda n: 98 + 148 * tg.index(n)
    for n in tg:
        x = tx(n)
        sq, front = flip_at(t, caught) if n == "Alex" else (1, False)
        card(fr, CON if front else BANNER, x, 132, 122, 122, flip=sq, r=10, glow=RED if n == "Alex" and t > 3.8 else None)
        name_tag(fr, n, x, 46)
        for j, (v, _, vt) in enumerate([q for q in VOTES if q[1] == n]):
            kk = back((t - vt) / 0.3)
            if kk > 0.05:
                f = font("Bold", max(5, round(14 * kk)))
                w = fr.textw(v, f) + 20
                fr.rrect(x - w / 2, 214 + 30 * j, w, 25, 12, NAMES[v], outline=WHITE, width=1)
                fr.text(x, 226.5 + 30 * j, v, f, WHITE)
    pill(fr, "3 of 5 votes: Alex is the Con Artist!", GOLD, 320, 326, ease((t - caught - 0.4) / 0.3), 19)
    fr.caption("Then vote for the Con Artist", "Everyone votes. A majority for one player ends it right away.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.35)
    rows = [("Word guessed, Con Artist caught", "Commons win!", GREEN_C, COMMONS, 0.4), ("Word guessed, Con Artist not caught", "Con Artist wins!", GRAY_C, CON, 1.9),
            ("Word not guessed in time", "Everyone loses!", RED, MASTER, 3.4)]
    for i, (a, b, c, im, st) in enumerate(rows):
        y = 70 + 112 * i
        k = ease((t - st) / 0.35)
        if k <= 0.02:
            continue
        x = lerp(-600, 36, k)
        fr.rrect(x, y - 48, 568, 96, 14, PANEL, outline=c, width=3)
        card(fr, im, x + 62, y, 84, 76, r=8)
        fr.text(x + 120, y - 18, a, font("Bold", 20), WHITE, "lm")
        pill(fr, b, c, x + 120 + 90, y + 20, ease((t - st - 0.5) / 0.3), 18, ink=INK if c == GRAY_C else WHITE)
    fr.caption("Who wins?", "The Con Artist needs the word guessed, but must not get caught.")
    return fr


PTS = [("Word guessed: +1 for everyone", {n: 1 for n in WHO}, 0.6), ("Voted for the Con Artist: +1", {"Sam": 1, "Priya": 1, "Maya": 1}, 2.2),
       ("Most Commons voted right: +1 each", {"Sam": 1, "Priya": 1, "Maya": 1, "Leo": 1}, 3.8)]
TOT = {n: sum(p[1].get(n, 0) for p in PTS) for n in WHO}
assert TOT == dict(Sam=3, Priya=3, Alex=1, Maya=3, Leo=2)


def slide6(t):
    fr = Frame()
    table(fr, WALL, h=206, dark=0.35)
    sc = {n: sum(p[1].get(n, 0) for p in PTS if t >= p[2] + 0.5) for n in WHO}
    cur = max([i for i, p in enumerate(PTS) if t >= p[2]], default=None)
    role = dict(Sam=(COMMONS, "Member"), Priya=(MASTER, "Master"), Alex=(CON, "Con Artist"), Maya=(COMMONS, "Member"), Leo=(COMMONS, "Member"))
    for i, n in enumerate(WHO):
        card(fr, role[n][0], CX[i], 140, 92, 92, r=10)
    if cur is not None:
        pill(fr, PTS[cur][0], GOLD, 320, 50, ease((t - PTS[cur][2]) / 0.3), 20)
        for i, n in enumerate(WHO):
            if PTS[cur][1].get(n):
                pill(fr, "+1", GREEN, CX[i] + 34, 206, window(t, PTS[cur][2] + 0.4, PTS[cur][2] + 1.5), 17, ink=INK)
    seats(fr, [(n, sc[n], role[n][1]) for n in WHO], y=236)
    fr.caption("Score points each round", "Fool the Commons and the Con Artist gets 2 extra points instead.")
    return fr


SLIDES = [(slide1, 6.0), (slide2, 6.0), (slide3, 7.4), (slide4, 6.4), (slide5, 5.8), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("lexicon", SLIDES)
