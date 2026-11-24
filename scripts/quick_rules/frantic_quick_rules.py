#!/usr/bin/env python3
"""Quick Rules carousel for Frantic."""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "images/frantic/wallpaper.png", 700)
BANNER = art(BASE + "images/frantic/banner_16x9.png")
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]        # Sam guesses, the others draw (4 drawers)
ART = ["light1", "light3", "light4", "light2"]       # what Priya, Alex, Maya and Leo drew
X4 = [96, 245, 394, 543]


def tbl(fr, h=230):
    table(fr, WALL, dark=0.45, h=h)


def back_card(fr, x, y, w, h, scale=1.0):
    card(fr, BANNER, x, y, w, h, scale=scale, r=8)


def shout(fr, s, t, a, b, x=170, y=200):
    speech(fr, s, x, y, window(t, a, b, 0.2), size=19, tail="down", maxw=260)


def slide1(t):
    fr = Frame()
    tbl(fr)
    seats(fr, [("Sam", "Guesser"), ("Priya", "Drawer"), ("Alex", "Drawer"), ("Maya", "Drawer"), ("Leo", "Drawer")], active=0)
    k = ease((t - 2.0) / 2.6)
    for i in range(4):
        z = back((t - 0.8 - 0.12 * i) / 0.35)
        if t < 1.8:
            word_card(fr, "a traffic light", X4[i], 130, 134, 62, WHITE, INK, z, 18)
        else:
            sheet(fr, X4[i], 138, 134, 172, ART[i], k, label=WHO[i + 1], col=NAMES[WHO[i + 1]])
    pill(fr, "Same secret word for all four!", GOLD, 320, 60, window(t, 1.0, 1.8), 18)
    fr.caption("Everyone draws the same word", "Except the guesser, who waits and has no idea what it is.")
    return fr


def slide2(t):
    fr = Frame()
    tbl(fr, 340)
    k = ease(t / 3.4)
    sheet(fr, 320, 196, 250, 280, "light2", k)
    hot = t > 2.4
    timer(fr, "??", 540, 32, hot)
    if t < 3.5:
        x, y = pen_tip("light2", 320, 196, 241, k)
        pencil(fr, x, y, name("Leo"))
    pill(fr, "50 seconds? 70? It changes every round", WHITE, 280, 46, window(t, 0.4, 3.3), 16)
    pill(fr, "Time's up!", RED, 540, 100, ease((t - 3.5) / 0.3), 22)
    fr.caption("Beat a surprise timer", "Drawing time is random, from 50 to 70 seconds. Be quick!")
    return fr


def reveal(fr, t, times, backs=True):
    for i in range(4):
        sq, front = flip_at(t, times[i])
        if front:
            if sq > 0.9:
                sheet(fr, X4[i], 128, 134, 176, ART[i], 1, label=WHO[i + 1], col=NAMES[WHO[i + 1]])
            else:
                sheet(fr, X4[i], 128, 134 * max(.06, sq), 176)
        else:
            card(fr, BANNER, X4[i], 128, 134, 176, flip=sq, r=8)


def slide3(t):
    fr = Frame()
    tbl(fr)
    reveal(fr, t, (0.5, 2.7, 99, 99))
    seats(fr, [(w, "") for w in WHO], h=100, active=0)
    shout(fr, "A phone? A mirror?", t, 1.1, 2.6, 110, 238)
    shout(fr, "A traffic light!", t, 3.3, 9, 110, 238)
    pill(fr, "Correct!", GREEN, 470, 218, ease((t - 4.1) / 0.3), 24)
    fr.caption("One drawing at a time", "Shout any guess you like. The host taps Correct when it's right.")
    return fr


def slide4(t):
    fr = Frame()
    tbl(fr)
    reveal(fr, 9, (0, 0, 99, 99))
    for i, p in enumerate((4, 3, 2, 1)):
        z = ease((t - 0.4 - 0.3 * i) / 0.3)
        pill(fr, "%d" % p, GOLD if i == 1 and t > 2.0 else WHITE, X4[i], 34, z, 22 if i == 1 and t > 2.0 else 18)
    if t > 2.0:
        fr.rrect(X4[1] - 71, 36, 142, 184, 10, None, outline=GOLD, width=4)
        pill(fr, "3", GOLD, X4[1], 34, 1, 22)
    k1, k2 = window(t, 2.4, 5.8), window(t, 3.6, 5.8)
    b = {}
    if k1:
        b[0] = ("+3", GREEN, k1)
    if k2:
        b[2] = ("+2", GREEN, k2)
    seats(fr, [("Sam", 3 if t > 2.6 else 0, "guessed it"), ("Priya", 0), ("Alex", 2 if t > 3.8 else 0, "drew it"), ("Maya", 0), ("Leo", 0)], badges=b)
    fr.caption("Guess early for more points", "The drawer whose picture cracked it gets a 2-point bonus.")
    return fr


def slide5(t):
    fr = Frame()
    tbl(fr)
    for i in range(4):
        x, y = fly(t, 0.5, (X4[i], 128), (205 + 77 * i, 128), 0.6)
        sheet(fr, x, y, 70, 120, ART[i], 1)
    fr.rrect(152, 54, 336, 148, 14, None, outline=GOLD, width=3) if t > 1.1 else None
    pill(fr, "Last look, all together", GOLD, 320, 40, ease((t - 1.1) / 0.3), 16)
    speech(fr, "A traffic light?", 110, 238, ease((t - 2.0) / 0.3), size=18, tail="down")
    k = window(t, 2.8, 5.0)
    seats(fr, [("Sam", 1 if t > 3.0 else 0)] + [(w, 0) for w in WHO[1:]], active=0, badges=dict([(0, ("+1", GREEN, k))]) if k else None)
    fr.caption("Still stuck? One last look", "If no drawing cracks it, the guesser sees them all at once.")
    return fr


# one full rotation: (guesser's points, whose drawing cracked it) for each guesser in turn
SCORES = [(0, 0, 0, 0, 0), (3, 0, 2, 0, 0), (5, 4, 2, 0, 0), (5, 4, 6, 0, 2), (5, 4, 8, 3, 2), (5, 4, 10, 3, 4)]


def slide6(t):
    fr = Frame()
    tbl(fr)
    n = min(5, int(max(0, t - 0.3) / 0.55))
    for i in range(5):
        x = 76 + 122 * i
        fr.ellipse(x, 120, 46, 46, NAMES[WHO[i]] if i < n else PANEL, outline=WHITE, width=3)
        fr.text(x, 108, WHO[i], font("Black", 19), WHITE)
        fr.text(x, 134, "guessed" if i < n else "up soon", font("Bold", 15), WHITE if i < n else SUBTEXT)
    done = t > 3.6
    seats(fr, [(w, f, "points") for w, f in zip(WHO, SCORES[n])], gold=(2,) if done else ())
    if done:
        confetti(fr, t, 3.6, h=230)
    pill(fr, "Alex wins!", GOLD, 320, 208, ease((t - 3.6) / 0.3), 24)
    fr.caption("Most points wins!", "Everyone gets the same number of turns as the guesser.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.0), (slide3, 5.6), (slide4, 6.0), (slide5, 5.2), (slide6, 5.8)]
if __name__ == "__main__":
    kit_cli("frantic", SLIDES)
