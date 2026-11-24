#!/usr/bin/env python3
"""Quick Rules carousel for Portmanteau."""
from party_kit import *

P = CLOUD + "images/portmanteau/"
I = lambda n: art(P + f"Icons4.29_Data_Set_{n}.jpg")
YEL, CHECK, HAPPY = art(CLOUD + "yellow_background_gxts9c.jpg", 700), art(P + "checkmark.jpg"), art(CLOUD + "sunglasses_r3rwu6.jpg")
NUM = {n: art(P + f"{n}.png") for n in range(3, 9)}
NUMR = {n: art(P + f"{n}R.png") for n in range(3, 9)}
GRID = [I(n) for n in (59, 43, 2, 48, 66, 9, 15, 58, 39)]     # burrito is cell 2, target is cell 6
SECRET, SPK = (2, 6), (220, 60, 50)
BROWN = (92, 62, 10)


def cell(i):
    return 34 + (i % 3) * 110, 24 + (i // 3) * 110


def grid9(fr, red=(), green=(), k=None):
    table(fr, YEL, 20, 14, 600, 342, dark=0.0)
    for i, im in enumerate(GRID):
        x, y = cell(i)
        z = 1 if k is None else back((k - 0.08 * i) / 0.3)
        c = SPK if i in red else GREEN if i in green else (120, 100, 50)
        w = 5 if c != (120, 100, 50) else 2
        fr.rrect(x - w, y - w, 100 + 2 * w, 100 + 2 * w, 13, c)
        fr.rrect(x, y, 100, 100, 10, WHITE)
        if z > 0.05:
            t = thumb(im, 96, 96, 8)
            fr.im.paste(t, (S(x + 2), S(y + 2)), t)


def slide1(t):
    fr = Frame()
    grid9(fr, red=SECRET if t > 1.6 else (), k=t)
    cam(fr, "Alex", 404, 62, 160, 140, border=SPK)
    pill(fr, "SPEAKER", SPK, 484, 62, 1, 17)
    if t > 1.6:
        pill(fr, "Only Alex sees which 2", WHITE, 484, 244, (t - 1.8) / 0.3, 17)
    fr.caption("Two of the nine icons are secret", "Only the Speaker knows which two. Everyone takes a turn.")
    return fr


def word(fr, cx, cy, s, keep, f, k):
    """A word whose kept letters turn red and the rest fade, keep = (start, end)."""
    x = cx - fr.textw(s, f) / 2
    for i, ch in enumerate(s):
        on = keep[0] <= i < keep[1]
        fr.text(x, cy, ch, f, mix(BROWN, SPK, k) if on else mix(BROWN, (226, 205, 140), k), "lm")
        x += fr.textw(ch, f)


def slide2(t):
    fr = Frame()
    table(fr, YEL, 20, 14, 600, 342, dark=0.0)
    f = font("Black", 30)
    k = ease((t - 1.2) / 0.5)
    for im, cx in ((GRID[2], 190), (GRID[6], 450)):
        fr.rrect(cx - 59, 27, 118, 118, 14, SPK)
        tt = thumb(im, 108, 108, 9)
        fr.im.paste(tt, (S(cx - 54), S(32)), tt)
    fr.text(320, 86, "+", font("Black", 48), BROWN)
    word(fr, 190, 178, "BURRITO", (0, 3), f, k)
    word(fr, 450, 178, "TARGET", (3, 6), f, k)
    if t > 2.0:
        z = back((t - 2.0) / 0.4)
        fr.shadow_rrect(320 - 150 * z, 214, 300 * z, 72, 16, WHITE, SPK, 4)
        if z > 0.85:
            ff = font("Black", 44)
            fr.text(320 - fr.textw("BURGET", ff) / 2, 249, "BURGET", ff, SPK, "lm")
    for i in range(6):
        pill(fr, str(i + 1), BROWN, 320 + (i - 2.5) * 34, 318, (t - 3.0 - 0.2 * i) / 0.2, 14)
    pill(fr, "6 letters", BROWN, 500, 318, (t - 4.3) / 0.3, 17)
    fr.caption("Mash two words into one", "The start of one word plus the end of the other, 3 to 8 letters.")
    return fr


def slide3(t):
    fr = Frame()
    got = [i for i, at in ((2, 2.2), (6, 3.8)) if t >= at]
    grid9(fr, green=got)
    speech(fr, "BURGET!", 450, 50, 1, col=SPK, ink=WHITE, size=24, tail=None)
    cam(fr, "Alex", 522, 24, 84, 66, border=SPK)
    for j, (n, s, a) in enumerate([("Sam", "Burrito?", 0.6), ("Maya", "And target!", 2.6), ("Priya", "Yes!", 3.2)]):
        cam(fr, n, 380, 112 + j * 80, 84, 72)
        speech(fr, s, 544, 148 + j * 80, (t - a) / 0.25, size=17, tail=None, maxw=140)
        if t > a + 0.2:
            fr.d.polygon([(S(468), S(150 + j * 80)), (S(502), S(140 + j * 80)), (S(502), S(156 + j * 80))], fill=WHITE)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 300), [(2.2, (336, 108))], (W + 60, 350), 3.4).draw(fr, t)
    Glide(("Maya", NAMES["Maya"]), (W + 60, 300), [(3.8, (116, 328))], (W + 60, 360), 5.2).draw(fr, t)
    fr.caption("Find both icons", "Talk it over! Then 2 chosen players click for the group.")
    return fr


def lengths(fr, t, done, missed=(), glow=None, y=40, k=1.0):
    for i, n in enumerate(range(3, 9)):
        x = 38 + i * 96
        fr.rrect(x - 4, y - 4, 92, 126, 12, GREEN if n in done else SPK if n == glow else (120, 100, 50))
        fr.rrect(x, y, 84, 118, 9, WHITE)
        if n in done:
            fr.paste(CHECK, x + 42, y + 59, 78, center=True)
        else:
            fr.paste(NUMR[n] if n in missed else NUM[n], x + 42, y + 59, 80, center=True)


def slide4(t):
    fr = Frame()
    table(fr, YEL, 20, 14, 600, 342, dark=0.0)
    seq = [(6, 1.0), (4, 1.7), (7, 2.4), (3, 3.1), (8, 3.8), (5, 4.5)]
    done = [n for n, a in seq if t >= a]
    lengths(fr, t, done, y=52)
    if len(done) < 6:
        fr.text(320, 224, "Clue lengths", font("Black", 24), BROWN)
        fr.text(320, 262, "Each works only once", font("Bold", 20), BROWN)
    else:
        tt = thumb(HAPPY, 126, 126, 63)
        fr.im.paste(tt, (S(117), S(199)), tt)
        pill(fr, "Everyone wins!", GREEN, 384, 262, (t - 4.8) / 0.3, 28, ink=INK)
    fr.caption("Check off every length", "A right guess crosses off that clue length. You win as a team.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, YEL, 20, 14, 600, 342, dark=0.0)
    lengths(fr, t, (6, 7), missed=(4,) if t > 1.4 else (), glow=4 if t > 1.0 else None, y=52)
    k2 = (t - 3.4) / 0.3
    pill(fr, "1st miss at 4 letters: careful!", (241, 156, 90), 320, 222, (t - 1.4) / 0.3, 20)
    pill(fr, "2nd miss at 4 letters: everyone loses", SPK, 320, 282, k2, 20)
    fr.caption("Miss the same length twice?", "Then the game is over, and the whole group loses.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 5.6), (slide3, 5.6), (slide4, 6.4), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("portmanteau", SLIDES)
