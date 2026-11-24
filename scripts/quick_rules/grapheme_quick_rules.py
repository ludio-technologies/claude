#!/usr/bin/env python3
"""Quick Rules carousel for Grapheme. One game (Sam) runs through the slides:
10 points buy T R S N H E I (10). Draws 6 of those 7 + the loaned A, spells TRAINS = 6 + 5 = 11.
Spends the 11 on TH 5 + IN 4 + G 2. Later spells TH-IN-G = 11, keeps R and E."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
G = BASE + "images/grapheme/"
RANK = dict(a=1, b=3, c=3, d=2, e=1, f=4, g=2, h=4, i=1, j=8, k=5, l=1, m=3, n=1, o=1, p=3, q=10, r=1, s=1, t=1, u=1,
            v=4, w=4, x=8, y=4, z=10, th=5, ing=10, st=4)
RANK["in"] = 4
TILE = lambda n: art(G + n + ".png", 220)
DONE, WALL = art(G + "done.png", 220), art(G + "wallpaper.png", 700)
PILES = ["Vowels", "Common", "Uncommon", "Rare", "Digraphs", "Big"]
PX = [66 + i * 84.5 for i in range(7)]
SAM = ("Sam", NAMES["Sam"])

START = [(1, "t"), (0, "e"), (1, "r"), (0, "i"), (1, "s"), (1, "n"), (1, "h")]   # (pile, tile) in buying order
assert sum(RANK[x] for _, x in START) == 10 and len(START) <= 7
assert sum(RANK[x] for x in "trains") + 5 == 11 == RANK["th"] + RANK["in"] + RANK["g"]


def market(fr, tops, cy=84, glow=None, w=64):
    for i, name in enumerate(PILES + ["Done"]):
        im = DONE if i == 6 else TILE(tops[i])
        for j in (2, 1):
            if i < 6:
                card(fr, im, PX[i] + j * 2, cy - j * 2, w)
        card(fr, im, PX[i], cy, w, glow=GOLD if glow == i else None)
        if i < 6:
            fr.text(PX[i], cy + 47, name, font("Bold", 14), WHITE)


def money(fr, s, cx=320, cy=330, label="Sam's points", bump=0):
    fr.rrect(cx - 110, cy - 24, 220, 48, 24, PANEL, outline=GOLD, width=3)
    fr.text(cx - 92, cy, label, font("Bold", 17), WHITE, "lm")
    fr.text(cx + 82, cy, str(s), font("Black", int(26 * (1 + 0.15 * math.sin(math.pi * clamp01(bump))))), GOLD)


def slide1(t):
    """10 points buy the opening deck."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.6)
    t0, step = 0.9, 0.62
    n = sum(t >= t0 + i * step for i in range(7))
    common = [x for p, x in START if p == 1] + ["d"]
    vow = [x for p, x in START if p == 0] + ["o"]
    tops = [vow[sum(p == 0 for p, _ in START[:n])], common[sum(p == 1 for p, _ in START[:n])], "g", "k", "th", "ing"]
    market(fr, tops)
    fr.rrect(50, 164, 540, 108, 14, (24, 26, 32), outline=(107, 75, 42), width=2)
    fr.text(320, 180, "Sam's deck", font("Bold", 15), SUBTEXT)
    for i, (p, x) in enumerate(START):
        bt = t0 + i * step
        if t >= bt:
            px, py = fly(t, bt, (PX[p], 84), (320 + (i - 3) * 72, 230), 0.35)
            card(fr, TILE(x), px, py, 62)
    money(fr, 10 - sum(RANK[x] for _, x in START[:n]), cy=312, bump=(t - t0 - (n - 1) * step) / 0.3 if n else 0)
    g = Glide(SAM, (-140, 200), [(t0 + i * step, (PX[p] + 6, 92)) for i, (p, _) in enumerate(START)], (-140, 230), 5.9)
    g.draw(fr, t)
    fr.caption("Buy your own starting tiles", "Everyone has 10 points to spend. Each tile's number is its price.")
    return fr


HAND2 = ["s", "e", "t", "n", "i", "r", "a"]
WORD2 = [2, 5, 6, 4, 3, 0]         # TRAINS
assert "".join(HAND2[i] for i in WORD2) == "trains"


def spell(fr, t, hand_, word, t0, step, wy=104, hy=242, w=66, gap=76, gx=None):
    hx = lambda i: 320 + (i - (len(hand_) - 1) / 2) * gap
    wx = lambda j: 320 + (j - (len(word) - 1) / 2) * (gx or 78)
    for i, x in enumerate(hand_):
        j = word.index(i) if i in word else -1
        bt = t0 + j * step
        if j >= 0 and t >= bt:
            px, py = fly(t, bt, (hx(i), hy), (wx(j), wy), 0.4)
        else:
            px, py = hx(i), hy
        card(fr, TILE(x), px, py, w)
    return hx, wx


def slide2(t):
    """Hand of 6 + loaned A: TRAINS."""
    fr = Frame()
    table(fr, WALL, h=284, dark=0.6)
    t0, step = 1.4, 0.4
    hx, _ = spell(fr, t, HAND2, WORD2, t0, step)
    pill(fr, "Sam's hand: 6 tiles", WHITE, 270, 180, window(t, 0.2, 1.6), 15)
    pill(fr, "+ a free A", GOLD, hx(6), 180, window(t, 0.6, 2.2), 15)
    done = t0 + 6 * step + 0.2
    pill(fr, "1+1+1+1+1+1 = 6 points", WHITE, 320, 168, window(t, done, done + 1.3), 18)
    pill(fr, "6 tiles or more: +5 bonus!", GOLD, 320, 168, ease((t - done - 1.4) / 0.3), 18)
    s = 11 if t > done + 1.8 else 6 if t > done + 0.4 else 0
    money(fr, s, cy=334, bump=(t - done - (1.8 if s == 11 else 0.4)) / 0.3)
    fr.caption("Spell one real word", "Everyone spells at once. Score the number on every tile you use.")
    return fr


def slide3(t):
    """The score is money: 11 buys TH 5, IN 4, G 2."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.6)
    b1, b2, b3, dn = 1.3, 2.7, 4.1, 5.4
    tops = ["o", "d", "g" if t < b3 else "m", "k", "th" if t < b1 else "in" if t < b2 else "ch", "ing"]
    market(fr, tops, glow=6 if t >= dn else None)
    s = 11
    for j, (bt, p, x) in enumerate([(b1, 4, "th"), (b2, 4, "in"), (b3, 2, "g")]):
        if t >= bt:
            s -= RANK[x]
            px, py = fly(t, bt, (PX[p], 84), (230 + 90 * j, 228), 0.45)
            card(fr, TILE(x), px, py, 74)
            pill(fr, f"-{RANK[x]}", RED, 466, 312, window(t, bt + 0.1, bt + 1.1), 18)
    fr.text(320, 170, "Into Sam's deck", font("Bold", 15), SUBTEXT)
    money(fr, s, cy=312)
    g = Glide(SAM, (W + 60, 260), [(b1, (PX[4] + 6, 92)), (b2, (PX[4] + 6, 92)), (b3, (PX[2] + 6, 92)), (dn, (PX[6] + 4, 92))],
              (W + 60, 230), 6.3)
    g.draw(fr, t)
    fr.caption("Your score is also your money", "Buy up to 7 tiles a round. They cost points now, but pay off later.")
    return fr


HAND4 = ["t", "th", "r", "g", "e", "in", "a"]
WORD4 = [1, 5, 3]


def slide4(t):
    """TH + IN + G = 11 with three tiles."""
    fr = Frame()
    table(fr, WALL, h=284, dark=0.6)
    hx, wx = spell(fr, t, HAND4, WORD4, 1.0, 0.7, gx=84)
    for j, x in enumerate(["th", "in", "g"]):
        pill(fr, f"+{RANK[x]}", WHITE, wx(j), 166, ease((t - 1.5 - j * 0.7) / 0.25), 15)
    pill(fr, "THING", GOLD, 500, 104, ease((t - 3.4) / 0.3), 22)
    pill(fr, "Only 3 tiles", WHITE, 130, 104, ease((t - 3.9) / 0.3), 16)
    s = 11 if t > 3.6 else 0
    money(fr, s, cy=334, bump=(t - 3.6) / 0.3)
    fr.caption("Some tiles hold 2 or 3 letters", "They're worth more, but each one counts as a single tile.")
    return fr


def slide5(t):
    """Keep up to 2 leftovers."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.6)
    fr.rrect(50, 200, 240, 134, 14, (24, 26, 32), outline=GOLD, width=2)
    fr.rrect(350, 200, 240, 134, 14, (24, 26, 32), outline=(120, 126, 138), width=2)
    fr.text(170, 218, "Next turn's hand", font("Bold", 15), GOLD)
    fr.text(470, 218, "Discard pile", font("Bold", 15), SUBTEXT)
    left = ["t", "r", "e"]
    k1, k2, go = 1.2, 2.2, 3.2
    to = dict(r=(132, 278), e=(208, 278), t=(470, 278))
    at = dict(r=k1, e=k2, t=go)
    for j, x in enumerate(["th", "in", "g"]):
        px, py = fly(t, go + 0.15 + 0.1 * j, (140 + 74 * j, 110), (470 + (j - 1) * 10, 278), 0.5)
        card(fr, TILE(x), px, py, 64)
    for j, x in enumerate(left):
        px, py = fly(t, at[x], (420 + 74 * j, 110), to[x], 0.45)
        card(fr, TILE(x), px, py, 64, glow=GOLD if x != "t" and t > at[x] + 0.1 and t < go else None)
    if t < go:
        fr.text(214, 54, "Word played", font("Bold", 15), WHITE)
        fr.text(494, 54, "Left over", font("Bold", 15), WHITE)
    pill(fr, "Then draw back up to 6, plus a new A", WHITE, 320, 110, ease((t - 4.3) / 0.3), 18)
    Glide(SAM, (W + 60, 120), [(k1, (498, 118)), (k2, (572, 118))], (W + 60, 160), 3.2).draw(fr, t)
    fr.caption("Keep up to 2 leftover tiles", "The rest, and your word, go to your discard pile.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, h=210, dark=0.6)
    confetti(fr, t, 3.5, h=210)
    rows = [("Sam", 37, 8), ("Priya", 34, 7), ("Alex", 29, 6), ("Maya", 31, 6)]
    words = {"Sam": ["st", "a", "g", "e"], "Priya": ["g", "r", "i", "n", "d"], "Alex": ["h", "a", "t"], "Maya": ["m", "a", "d"]}
    up = t > 1.8
    for i, (n, b, g_) in enumerate(rows):
        pill(fr, f"+{g_}", GREEN, 93 + i * 152.5, 222, window(t, 1.8, 3.2), 18, ink=INK)
        assert sum(RANK[x] for x in words[n]) == g_, (n, sum(RANK[x] for x in words[n]))
        for j, x in enumerate(words[n]):
            m = len(words[n])
            card(fr, TILE(x), 93 + i * 152.5 + (j - (m - 1) / 2) * 27, 150, 27,
                 scale=back((t - 0.4 - 0.12 * i) / 0.4))
    pill(fr, "Race to 40!", GOLD, 320, 56, ease((t - 0.2) / 0.3) if t < 3.1 else 0, 24)
    pill(fr, "Sam has the most. Sam wins!", GOLD, 320, 56, ease((t - 3.3) / 0.3), 22)
    seats(fr, [(n, b + (g_ if up else 0), "points") for n, b, g_ in rows], gold=(0,) if t > 3.3 else ())
    fr.caption("Reach 40 to end the game", "The most points wins. Every 4 rounds, the host may stop sooner.")
    return fr


SLIDES = [(slide1, 6.2), (slide2, 7.2), (slide3, 6.6), (slide4, 5.4), (slide5, 5.8), (slide6, 5.8)]
if __name__ == "__main__":
    kit_cli("grapheme", SLIDES)
