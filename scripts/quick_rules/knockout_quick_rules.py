#!/usr/bin/env python3
"""Quick Rules carousel for Knockout. One 3-player game: Sam CHAIR, Priya MOUSE, Alex FROG.
Sam R (+1 FROG), Priya O (+1 FROG), Alex E (+1 MOUSE). Sam knocks Alex out: F, G (+2, +2 KO: +1 direct, +1 as their own team), goes again; Alex joins Sam's team.
Sam S (+1 MOUSE), Priya A (+1 CHAIR), Sam T (0), Priya I (+1 CHAIR), Sam L (0), then Priya tries to knock out
Sam: C, H (+2) and N, a miss, so Priya is out (Sam is credited with that knockout in the game's own scoring).
Priya out credits Sam: Sam +2, and Alex (on Sam's team) +1. Sam 5+4+4+3 = 16, Priya 5+5+0+2 = 12, Alex 4+1+1+1 = 7."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
I = BASE + "images/is_it_a_word/"
L = lambda c: art(I + c.lower() + ".png", 200)
BACK = dict(Sam=art(BASE + "images/picky_eaters/special/red.png", 200), Priya=art(BASE + "images/knockout/cardback_yellow.png", 200),
            Alex=art(BASE + "images/picky_eaters/special/blue.png", 200))
WALL = art(BASE + "yellow_background_gxts9c.jpg", 700)
GLOVES = art(BASE + "images/knockout/boxing_gloves.jpg", 300)
WHO = ["Sam", "Priya", "Alex"]
COL = dict(Sam=(210, 43, 43), Priya=(250, 176, 5), Alex=(34, 139, 230))
WORDS = dict(Sam="CHAIR", Priya="MOUSE", Alex="FROG")
KGREEN, KGRAY = (106, 170, 100), (58, 58, 60)
OUT_C = (128, 0, 128)
kind = lambda c: "v" if c in "AEIOU" else "c" if c in "DGLNRST" else "r"
for _w in WORDS.values():
    assert all(sum(kind(c) == k for c in _w) <= 3 for k in "vcr")
_fist = ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc", 160)
FIST = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
ImageDraw.Draw(FIST).text((100, 100), "\U0001F44A", font=_fist, embedded_color=True, anchor="mm")
FIST = FIST.crop(FIST.getbbox())


def hits(c, guesser, alive=WHO):
    return [(n, j) for n in alive if n != guesser for j, x in enumerate(WORDS[n]) if x == c]


assert hits("R", "Sam") == [("Alex", 1)] and hits("O", "Priya") == [("Alex", 2)] and hits("E", "Alex") == [("Priya", 4)]
assert hits("S", "Sam", WHO[:2]) == [("Priya", 3)] and not hits("T", "Sam", WHO[:2]) and not hits("L", "Sam", WHO[:2])
assert hits("A", "Priya", WHO[:2]) == [("Sam", 2)] and hits("I", "Priya", WHO[:2]) == [("Sam", 3)] and "N" not in "CHAIR"

RY = [48, 108, 168]


def who(n):
    return (n, COL[n])


def board(fr, t, shown, flips=(), active=None, out=None):
    """shown: {name: set(index)}; flips: [(name, index, time)]; out: {name: time}"""
    table(fr, WALL, h=190, dark=0.06)
    for r, n in enumerate(WHO):
        y = RY[r]
        gone = out and n in out and t >= out[n]
        fr.rrect(32, y - 28, 576, 55, 12, (214, 190, 112), outline=RED if n == active else None, width=3)
        fr.rrect(42, y - 15, 92, 30, 15, OUT_C if gone else COL[n])
        fr.text(88, y, n, font("Bold", 17), INK if n == "Priya" and not gone else WHITE)
        for j, c in enumerate(WORDS[n]):
            x = 176 + j * 46
            ft = [q for nn, jj, q in flips if nn == n and jj == j]
            if ft and t >= ft[0]:
                sq, front = flip_at(t, ft[0])
                card(fr, L(c) if front else BACK[n], x, y, 37, flip=sq, glow=(220, 60, 50) if front and t < ft[0] + 1.6 else None)
            else:
                card(fr, L(c) if j in shown.get(n, ()) else BACK[n], x, y, 37)


KROWS = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM!"]


def key_pos(ch):
    for r, row in enumerate(KROWS):
        if ch in row:
            kw = [66 if k == "!" else 46 for k in row]
            x = 320 - (sum(kw) + 6 * (len(row) - 1)) / 2
            i = row.index(ch)
            return x + sum(kw[:i]) + 6 * i + kw[i] / 2, 234 + r * 48, kw[i]


def keyboard(fr, cols, hot=None):
    for row in KROWS:
        for ch in row:
            x, y, w = key_pos(ch)
            c = cols.get(ch, KGREEN if ch != "!" else (84, 84, 90))
            fr.rrect(x - w / 2, y - 20, w, 41, 7, c, outline=WHITE if ch == hot else None, width=3)
            if ch == "!":
                fr.paste(FIST, x, y, 34, center=True)
            else:
                fr.text(x, y, ch, font("Black", 20), INK if c == COL["Priya"] else WHITE)


def kp(ch):
    x, y, _ = key_pos(ch)
    return x + 4, y + 6


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.06)
    letters, word, t0, step = "AIODGRCHW", "CHAIR", 1.5, 0.35
    assert sorted(kind(c) for c in letters) == ["c"] * 3 + ["r"] * 3 + ["v"] * 3
    hx = lambda i: 62 + i * 62 + (i // 3) * 10
    bt = t0 + 5 * step + 1.1
    for g, s in enumerate(("3 vowels", "3 common", "3 rare")):
        pill(fr, s, WHITE, hx(1 + 3 * g), 236, ease((t - 0.5 - 0.2 * g) / 0.3), 14)
    pill(fr, "Sam's letters", COL["Sam"], 320, 48, ease((t - 0.2) / 0.3), 19, ink=WHITE)
    for i, c in enumerate(letters):
        if c in word and t >= t0 + word.index(c) * step:
            j = word.index(c)
            px, py = fly(t, t0 + j * step, (hx(i), 292), (320 + (j - 2) * 66, 128), 0.4)
            sq, front = flip_at(t, bt + 0.08 * j)
            card(fr, BACK["Sam"] if front else L(c), px, py, 56, flip=sq)
        else:
            card(fr, L(c), hx(i), 292, 54, scale=back((t - 0.08 * i) / 0.35))
    pill(fr, "+5 points for 5 letters", GOLD, 320, 188, ease((t - bt - 0.7) / 0.3), 17)
    fr.caption("Make a secret word", "Everyone gets 9 letters. You can swap any of them before you start.")
    return fr


def slide2(t):
    fr = Frame()
    g = [(0.9, "Sam", "R"), (2.9, "Priya", "O"), (4.9, "Alex", "E")]
    flips = [(n, j, gt + 0.4) for gt, p, c in g for n, j in hits(c, p)]
    nxt = [p for gt, p, c in g if t < gt + 1.3]
    board(fr, t, {}, flips, active=nxt[0] if nxt else None)
    cols = {c: COL[p] for gt, p, c in g if t >= gt}
    keyboard(fr, cols, hot=next((c for gt, p, c in g if gt <= t < gt + 0.5), None))
    for gt, p, c in g:
        pill(fr, f"{p} guesses {c}: +1", WHITE, 500, RY[WHO.index(p)], window(t, gt + 0.2, gt + 2.0), 16)
    Glide(who("Sam"), (-140, 330), [(0.9, kp("R"))], (-140, 330), 2.0).draw(fr, t)
    Glide(who("Priya"), (W + 60, 330), [(2.9, kp("O"))], (W + 60, 330), 4.0).draw(fr, t)
    Glide(who("Alex"), (-140, 330), [(4.9, kp("E"))], (-140, 330), 6.0).draw(fr, t)
    fr.caption("Take turns guessing letters", "Every match in other players' words flips up, for 1 point each.")
    return fr


UP2 = dict(Alex={1, 2}, Priya={4})
COL2 = dict(R=COL["Sam"], O=COL["Priya"], E=COL["Alex"])


def slide3(t):
    fr = Frame()
    press, pick, f1, f2 = 0.9, 2.0, 3.2, 4.2
    flips = [("Alex", 0, f1 + 0.3), ("Alex", 3, f2 + 0.3)]
    board(fr, t, UP2, flips, active="Sam", out={"Alex": 5.1})
    keyboard(fr, COL2, hot="!" if press <= t < pick else "F" if f1 <= t < f1 + .5 else "G" if f2 <= t < f2 + .5 else None)
    pill(fr, "Sam tries to knock out Alex!", WHITE, 480, RY[0], window(t, pick + 0.1, 4.9), 15)
    for q, s in ((f1, "+1"), (f2, "+1")):
        pill(fr, s, GOLD, 400, RY[2], window(t, q + 0.5, q + 1.0), 16)
    pill(fr, "Knocked out!", OUT_C, 440, RY[2], ease((t - 5.1) / 0.3), 18)
    pill(fr, "+2, and Sam goes again!", GOLD, 490, RY[0], ease((t - 5.6) / 0.3), 16)
    Glide(who("Sam"), (W + 60, 330), [(press, kp("!")), (pick, (92, RY[2] + 6)), (f1, kp("F")), (f2, kp("G"))], (-140, 340), 5.2).draw(fr, t)
    fr.caption("Or go for a Knockout", "Guess every hidden letter in one player's word to knock them out.")
    return fr


UP4 = dict(Alex={0, 1, 2, 3}, Priya={3, 4}, Sam={2, 3})
COL4 = dict(R=COL["Sam"], S=COL["Sam"], T=COL["Sam"], L=COL["Sam"], O=COL["Priya"], A=COL["Priya"], I=COL["Priya"], E=KGRAY)


def slide4(t):
    fr = Frame()
    c1, c2, c3, bad = 1.3, 2.4, 3.5, 4.0
    flips = [("Sam", 0, c1 + 0.2), ("Sam", 1, c2 + 0.2)] + [("Priya", j, 4.6 + 0.12 * j) for j in (0, 1, 2)]
    board(fr, t, UP4, flips, active="Priya" if t < bad else None, out={"Alex": -1, "Priya": bad + 0.3})
    keyboard(fr, COL4, hot=next((c for q, c in ((c1, "C"), (c2, "H"), (c3, "N")) if q <= t < q + .5), None))
    pill(fr, "Priya tries to knock out Sam", WHITE, 490, RY[0], window(t, 0.2, c3), 15)
    pill(fr, "CHAIN? Nope!", RED, 490, RY[0], ease((t - c3 - 0.3) / 0.3), 18)
    pill(fr, "Priya is out!", OUT_C, 490, RY[1], ease((t - bad - 0.4) / 0.3), 18)
    # Priya's miss counts as Sam's knockout: Sam +2, and Alex (knocked out by Sam, so on
    # Sam's team) +1. Intended team bonus (Ankit, 2026-11-25); explains the slide-5 table.
    pill(fr, "Sam +2. Alex, on Sam's team, +1", GOLD, 480, RY[2], ease((t - bad - 1.0) / 0.3), 14)
    Glide(who("Priya"), (W + 60, 330), [(c1, kp("C")), (c2, kp("H")), (c3, kp("N"))], (W + 60, 330), 4.6).draw(fr, t)
    fr.caption("One mistake and you're out!", "Miss a letter and your own word is revealed instead.")
    return fr


ROWS = [("Letters in your word", (5, 5, 4)), ("Letters you flipped", (4, 5, 1)), ("Knockout points", (4, 0, 1)), ("Lasting longer", (3, 2, 1))]
TOT = [sum(r[1][i] for r in ROWS) for i in range(3)]
assert TOT == [16, 12, 7]


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.06)
    confetti(fr, t, 4.4)
    cx = [350, 450, 550]
    for i, n in enumerate(WHO):
        fr.rrect(cx[i] - 44, 30, 88, 30, 15, COL[n])
        fr.text(cx[i], 45, n, font("Bold", 17), INK if n == "Priya" else WHITE)
    for r, (s, v) in enumerate(ROWS):
        k = back((t - 0.3 - 0.8 * r) / 0.4)
        y = 94 + 52 * r
        if t < 0.3 + 0.8 * r:
            continue
        fr.rrect(36, y - 21, 568, 42, 10, (214, 190, 112))
        fr.text(52, y, s, font("Bold", 19), INK, "lm")
        for i in range(3):
            fr.text(cx[i], y, f"{v[i]}", font("Black", max(5, int(22 * k))), INK)
    if t > 3.6:
        y = 308
        fr.rrect(36, y - 26, 568, 52, 12, PANEL)
        fr.text(52, y, "Sam wins!" if t > 4.2 else "Total", font("Black", 22), GOLD, "lm")
        for i in range(3):
            fr.text(cx[i], y, str(TOT[i]), font("Black", 26), GOLD if i == 0 and t > 4.2 else WHITE)
        if t > 4.2:
            crown(fr, cx[0] + 34, y - 2)
    fr.caption("Most points wins", "The game ends when one player is left. Lasting longer pays!")
    return fr


SLIDES = [(slide1, 6.0), (slide2, 6.8), (slide3, 7.4), (slide4, 6.4), (slide5, 6.6)]
if __name__ == "__main__":
    kit_cli("knockout", SLIDES)
