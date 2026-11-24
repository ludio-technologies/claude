#!/usr/bin/env python3
"""Quick Rules carousel for Who Drew That?"""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "images/zee_games/same_prompt/wallpaper.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
ART = ["pizza", "noodles", "icecream", "taco"]          # what each of them drew
PURPLE = (94, 96, 206)
X4 = [96, 245, 394, 543]
SEAT = [91 + 152.5 * i for i in range(4)]
PROMPT = "Draw your go-to comfort food"


def tbl(fr, h=230):
    table(fr, WALL, dark=0.06, h=h)


def prompt(fr, y=40, k=1.0, size=18):
    pill(fr, PROMPT, PURPLE, 320, y, k, size, WHITE)


def slide1(t):
    fr = Frame()
    tbl(fr, 340)
    prompt(fr, 48, ease(t / 0.3), 22)
    for i in range(4):
        z = back((t - 0.6 - 0.1 * i) / 0.35)
        sheet(fr, X4[i], 208, 136, 200, ART[i], ease((t - 1.2 - 0.2 * i) / 2.4), label=WHO[i], col=NAMES[WHO[i]], scale=max(0, z))
    s = max(0, int(75 - 13 * t))
    timer(fr, "%d:%02d" % divmod(s, 60), 538, 24)
    for i in (0, 3):
        k = ease((t - 1.2 - 0.2 * i) / 2.4)
        if 0 < k < 1:
            x, y = pen_tip(ART[i], X4[i], 197, 117, k)
            pencil(fr, x, y, name(WHO[i]))
    fr.caption("Everyone gets the same prompt", "You have 75 seconds to draw your own answer, in private.")
    return fr


# whose noodles are these? Sam and Maya say Priya; Alex says Sam; Priya (the artist) bluffs too
PICKS = [(0, 1, 1.0), (2, 0, 1.6), (3, 1, 2.2), (1, 3, 2.8)]


def mystery(fr, d, k=1.0):
    sheet(fr, 320, 129, 200, 200, d, 1, scale=k, glow=PURPLE)


def slide2(t):
    fr = Frame()
    tbl(fr)
    mystery(fr, "noodles", back(t / 0.4))
    pill(fr, "Whose drawing is this?", PURPLE, 116, 60, ease((t - 0.2) / 0.3), 15, WHITE)
    timer(fr, "0:%02d" % max(0, int(20 - 3 * t)), 540, 30)
    seats(fr, [(w, "") for w in WHO], h=96)
    pill(fr, "Priya drew it, so that click doesn't count", WHITE, 320, 226, ease((t - 3.2) / 0.3), 15)
    for who, tgt, ct in PICKS:
        dx = {0: -20, 3: 22}.get(who, 0)
        Glide(name(WHO[who]), (-140 if who < 2 else W + 60, 330), [(ct, (SEAT[tgt] + dx, 298))],
              (W + 60, 330), ct + 1.3).draw(fr, t) if t > ct - 0.75 else None
    fr.caption("Click who you think drew it", "The artist clicks too, so nobody gives themselves away.")
    return fr


def slide3(t):
    fr = Frame()
    tbl(fr)
    mystery(fr, "noodles")
    on = t > 1.0
    k = window(t, 1.2, 4.4)
    seats(fr, [(w, 1 if i in (0, 3) and t > 1.4 else 0) for i, w in enumerate(WHO)], h=100,
          badges={i: ("+1", GREEN, k) for i in (0, 3)} if k else None)
    if on:
        for i in (0, 3):
            fr.rrect(20 + 152.5 * i, 256, 142.5, 100, 12, None, outline=GREEN, width=5)
    speech(fr, "Got it!", SEAT[0], 222, window(t, 1.3, 2.9), size=17)
    speech(fr, "Me too!", SEAT[3], 222, window(t, 1.7, 2.9), size=17)
    pill(fr, "The artist stays secret", PURPLE, 116, 60, ease((t - 2.6) / 0.3), 15, WHITE)
    fr.caption("Guessed right? +1 point", "Your box lights up, but nobody is told who drew it yet.")
    return fr


# who recognized each drawing: pizza -> Alex; noodles -> Sam, Maya; ice cream -> nobody; taco -> Sam, Priya, Alex
HITS = [1, 2, 0, 3]
AFTER = [2, 1, 2, 1]        # right guesses: Sam (noodles, taco), Priya (taco), Alex (pizza, taco), Maya (noodles)


def slide4(t):
    fr = Frame()
    tbl(fr)
    for i in range(4):
        sq, front = flip_at(t, 0.4 + 0.45 * i)
        w = 136 * max(0.06, sq)
        full = sq > 0.9
        sheet(fr, X4[i], 129, w, 200, ART[i] if full else None, 1, label=(WHO[i] if front else "?") if full else None,
              col=NAMES[WHO[i]] if front else GRAY)
    k = window(t, 2.8, 5.6)
    sc = [a + (h if t > 3.2 else 0) for a, h in zip(AFTER, HITS)]
    seats(fr, [(w, s, "%d recognized it" % HITS[i] if t > 2.8 and HITS[i] else "nobody did" if t > 2.8 else "") for i, (w, s) in enumerate(zip(WHO, sc))],
          badges={i: ("+%d" % h, GREEN, k) for i, h in enumerate(HITS) if h} if k else None)
    fr.caption("Then the artists are revealed", "Artists get 1 point for each person who knew their drawing.")
    return fr


# totals after each of three rounds (round 1 = slide 4)
TOT = [(3, 3, 2, 4), (6, 5, 6, 9), (9, 7, 9, 13)]


def slide5(t):
    fr = Frame()
    tbl(fr)
    n = min(2, int(max(0, t - 0.2) / 1.2))
    cards = ["Draw your go-to comfort food", "Draw a hobby you gave up", "Draw a food you refuse to eat"]
    for i, c in enumerate(cards):
        x = 122 + 198 * i
        on = i <= n
        z = back((t - 0.2 - 1.2 * i) / 0.35) if i else 1
        fr.rrect(x - 88, 62, 176, 112, 12, (206, 214, 236), outline=PURPLE, width=2)
        if on:
            w, h = 176 * z, 112 * z
            fr.shadow_rrect(x - w / 2, 118 - h / 2, w, h, 12, WHITE, PURPLE, 4)
            if z > 0.8:
                f = font("Bold", 17)
                rows = wrap(fr, c, f, 154)
                for j, r in enumerate(rows):
                    fr.text(x, 118 + (j - (len(rows) - 1) / 2) * 23, r, f, INK)
        pill(fr, "Round %d" % (i + 1), PURPLE if on else GRAY, x, 48, 1, 14, WHITE)
    done = t > 4.0
    seats(fr, [(w, s, "points") for w, s in zip(WHO, TOT[n])], gold=(3,) if done else ())
    if done:
        confetti(fr, t, 4.0, h=230)
    pill(fr, "Maya wins!", GOLD, 320, 212, ease((t - 4.0) / 0.3), 22)
    fr.caption("Most points wins!", "After every 3 rounds, the host can keep playing or end the game.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.4), (slide3, 5.0), (slide4, 6.0), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("who_drew_that", SLIDES)
