#!/usr/bin/env python3
"""Quick Rules carousel for Snekophone."""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "telephone_wallpaper_lu4b7l.jpg", 700)
SNEK = art(BASE + "snake_banner_bvgnrv.jpg")
PTS_AT = [6, 5, 4, 3, 2]                        # what each word on the chain is worth
ORDER = ["red", "blue", "green", "orange", "purple", "brown"]          # the game's passing order
FR = [fruit(c) for c in ORDER]
TC = [TEAMCOL[c] for c in ORDER]
TN = [c.capitalize() for c in ORDER]
# Red starts with "acorn"; Red, Blue, Green, Orange and Purple each add a word; Brown guesses.
WORDS = ["acorn", "squirrel", "tail", "comet", "space", "astronaut"]
SHUF = [3, 1, 5, 0, 4, 2]                       # order on the guessing board; 5 (last) is the black card
LIME = (164, 218, 40)


def tbl(fr, h=340):
    table(fr, WALL, dark=0.35, h=h)


def word(fr, i, cx, cy, w=150, h=54, scale=1.0, outline=None, black=False, size=21):
    word_card(fr, WORDS[i], cx, cy, w, h, (14, 15, 18) if black else WHITE, WHITE if black else INK, scale, size, outline or ((90, 96, 108) if black else None))


def team(fr, i, cx, cy, w=100, k=1.0, short=False):
    card(fr, FR[i], cx, cy, w, w, scale=back(k))
    pill(fr, TN[i] + ("" if short else " team"), TC[i], cx, cy + w / 2 + 16, k, 15, WHITE)


def slide1(t):
    fr = Frame()
    tbl(fr)
    for i in range(6):
        team(fr, i, 70 + 100 * i, 76, 66, ease((t - 0.08 * i) / 0.3), True)
    word(fr, 0, 130, 226, 160, 62, back((t - 0.9) / 0.4), outline=TC[0], size=24)
    pill(fr, "Red's secret word", TC[0], 130, 172, ease((t - 0.7) / 0.3), 15, WHITE)
    typed(fr, "The previous word is acorn. Your next word?", "squirrel", t, 2.0, x=240, y=176, w=364, cps=7)
    pill(fr, "Every team starts with a different word", WHITE, 320, 318, ease((t - 3.4) / 0.3), 16)
    fr.caption("Type a word that connects", "You see one word and have 45 seconds to add another.")
    return fr


PX = [(122, 96), (322, 96), (522, 96), (522, 258), (322, 258), (122, 258)]


def slide2(t):
    fr = Frame()
    table(fr, SNEK, dark=0.3, h=340)
    up = 1 + max(0.0, (t - 0.5) / 0.85)
    n = min(6, int(up))
    for a, b in zip(range(5), range(1, 6)):
        k = clamp01(up - b)
        if k > 0:
            p, q = PX[a], PX[b]
            e = (lerp(p[0], q[0], k), lerp(p[1], q[1], k))
            fr.d.line([(S(p[0]), S(p[1])), (S(e[0]), S(e[1]))], fill=LIME, width=S(16))
    for i in range(6):
        z = 1 if i == 0 else back((up - i - 0.5) / 0.4)
        if z <= 0:
            continue
        x, y = PX[i]
        word(fr, i, x, y, 154, 56, z, outline=LIME, size=24)
        if i == 0:
            pill(fr, "Red's word", TC[0], x, y - 46, 1, 14, WHITE)
        else:
            card(fr, FR[i - 1], x - 74, y - 34, 40, 40, scale=min(1, z))
            pill(fr, TN[i - 1] + " adds", TC[i - 1], x + 14, y - 44, min(1, z), 14, WHITE)
    fr.caption("Pass it on to grow the snake", "After five passes, every chain is six words long.")
    return fr


def slide3(t):
    fr = Frame()
    tbl(fr)
    rows = [("comet", ["star"], "One word only", "shooting star", False),
            ("comet", [], "Not the word you just got", "comet", False),
            ("comet", [], "Just right!", "space", True)]
    pill(fr, "Orange got: comet", TC[3], 320, 48, 1, 18, WHITE)
    for j, (_, _, why, w, ok) in enumerate(rows):
        z = ease((t - 0.4 - 1.2 * j) / 0.3)
        if z <= 0:
            continue
        y = 112 + 88 * j
        word_card(fr, w, 170, y, 220, 60, WHITE, INK, back(z), 23, outline=GREEN if ok else RED)
        pill(fr, why, GREEN if ok else RED, 440, y, ease((t - 0.8 - 1.2 * j) / 0.3), 18)
    fr.caption("Keep it to one new word", "Repeat a word that's already in the chain and yours is dropped.")
    return fr


GRID = [(170 + 160 * (i % 3), 190 + 84 * (i // 3)) for i in range(6)]


def board(fr, t, pick=None, show=False, y0=0):
    for j, w in enumerate(SHUF):
        x, y = GRID[j]
        z = back((t - 0.3 - 0.1 * j) / 0.35)
        word(fr, w, x + 20, y + y0, 142, 66, z, outline=GOLD if pick == w else None, black=w == 5, size=22)
        if show and z > 0.5:
            fr.ellipse(x + 82, y + y0 - 28, 14, 14, GOLD if w == 0 else (90, 100, 120), outline=WHITE, width=2)
            fr.text(x + 82, y + y0 - 28, str(w + 1), font("Black", 16), INK if w == 0 else WHITE)


def slide4(t):
    fr = Frame()
    tbl(fr)
    team(fr, 5, 72, 84, 84)
    pill(fr, "Which word is the first in the sequence?", WHITE, 376, 60, 1, 17)
    pill(fr, "Brown wrote none of these", TC[5], 376, 108, ease((t - 0.8) / 0.3), 15, WHITE)
    board(fr, t, pick=0 if t > 3.6 else None)
    pill(fr, "last word", (14, 15, 18), GRID[2][0] + 20, 150, ease((t - 1.6) / 0.3), 13)
    Glide(("Brown", TC[5]), (-140, 420), [(3.6, (GRID[3][0] + 52, GRID[3][1] + 22))]).draw(fr, t)
    fr.caption("Guess the first word", "The words are shuffled. Your team's first click is the guess.")
    return fr


def slide5(t):
    fr = Frame()
    tbl(fr)
    for i in range(6):
        x = 80 + 96 * i
        z = ease((t - 0.2 - 0.25 * i) / 0.3)
        hot = i == 0 and t > 2.4
        pill(fr, "+%d" % PTS_AT[i] if i < 5 else "last", GOLD if hot else WHITE if i < 5 else (14, 15, 18), x, 62, z, 20 if i < 5 else 14)
        word(fr, i, x, 118, 90, 52, back(z) if z else 0, outline=GOLD if hot else None, black=i == 5, size=19)
    done = t > 2.6
    team(fr, 5, 110, 228, 84)
    pill(fr, "Brown found acorn!", GREEN, 320, 200, ease((t - 2.4) / 0.3), 18)
    pill(fr, "+6 for every player", GOLD, 320, 252, ease((t - 3.0) / 0.3), 20)
    fr.rrect(466, 178, 136, 104, 14, PANEL, outline=GOLD, width=3)
    fr.text(534, 202, "Group score", font("Bold", 16), WHITE)
    fr.text(534, 246, "6" if t > 3.4 else "0", font("Black", 44), GOLD)
    pill(fr, "Whole room scores together", WHITE, 320, 312, ease((t - 4.0) / 0.3), 16)
    fr.caption("Closer to the start scores more", "The first word is worth 6 points, the second 5, and so on.")
    return fr


PTS = [6, 5, 6, 4, 6, 6]


def slide6(t):
    fr = Frame()
    tbl(fr)
    n = min(6, int(max(0, t - 0.3) / 0.6))
    for i in range(6):
        x = 70 + 100 * i
        team(fr, i, x, 78, 70, 1, True)
        j = [5, 0, 1, 2, 3, 4].index(i)
        if j < n:
            pill(fr, "+%d" % PTS[j], GREEN, x, 164, ease((t - 0.3 - 0.6 * (j + 1)) / 0.25), 19)
    s = sum(PTS[:n])
    fr.rrect(70, 206, 500, 40, 20, (24, 30, 42), outline=WHITE, width=2)
    if s:
        fr.rrect(74, 210, max(32, 492 * s / 36), 32, 16, LIME)
    fr.text(320, 226, "%d / 36" % s, font("Black", 22), WHITE if s < 19 else INK)
    if t > 4.6:
        confetti(fr, t, 4.6)
    pill(fr, "Everyone wins!", GOLD, 320, 304, ease((t - 4.6) / 0.3), 24)
    fr.caption("Everyone wins together", "All six teams add to one score, up to 36 points a round.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 6.2), (slide3, 5.2), (slide4, 5.4), (slide5, 5.6), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("snekophone", SLIDES)
