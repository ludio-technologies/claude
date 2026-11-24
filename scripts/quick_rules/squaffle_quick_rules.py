#!/usr/bin/env python3
"""Quick Rules carousel for Squaffle. Sam draws K and plays THANKS (27), later QUILT on a 2x space (34).
Priya spends Draw & Play on FLOWER (28). Finish: Sam 155, Priya 176, Alex 99 (every word is summed below)."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
A = BASE + "images/squaffle/"
RANK = dict(a=2, b=8, c=8, d=5, e=2, f=6, g=6, h=7, i=2, j=13, k=8, l=3, m=5, n=5, o=2, p=6, q=15, r=5, s=3, t=3, u=4,
            v=11, w=10, x=12, y=4, z=14, cl=10, er=7, qu=9, th=9)
RANK["in"] = 7
TILE = lambda n: art(A + n + ".png", 220)
BONUS_IM = {b: art(A + f"bonus{b}x.png", 220) for b in (2, 3)}
BACK, WALL = art(A + "cardback.png", 220), art(A + "wallpaper.jpg", 700)
ACTS = [art(A + f"act_{n}.png", 260) for n in ("draw_v", "draw_c", "swap", "play", "drawplay")]
AX = [84 + 118 * i for i in range(5)]
val = lambda tiles: sum(RANK[x] for x in tiles)
assert val(["th", "a", "n", "k", "s"]) == 27 and val(["qu", "i", "l", "t"]) == 17 and val(["f", "l", "o", "w", "er"]) == 28
# (word, tiles, multiplier) in row order
ROWS = {"Sam": [("THANKS", ["th", "a", "n", "k", "s"], 1), ("QUILT", ["qu", "i", "l", "t"], 2), ("GAME", list("game"), 1),
                ("LEMON", list("lemon"), 1), ("TAPS", list("taps"), 3), ("BIRD", list("bird"), 1)],
        "Priya": [("FLOWER", ["f", "l", "o", "w", "er"], 1), ("CORN", list("corn"), 1), ("WAVES", list("waves"), 3),
                  ("TIP", list("tip"), 2), ("MUSIC", list("music"), 1)],
        "Alex": [("PLANT", list("plant"), 1), ("HOTEL", list("hotel"), 2), ("JUDGE", list("judge"), 1), ("YARD", list("yard"), 1)]}
BONUS = {"Sam": {1: 2, 4: 3}, "Priya": {2: 3, 3: 2}, "Alex": {1: 2, 4: 3}}
for _n, _r in ROWS.items():
    for _i, (_w, _t, _m) in enumerate(_r):
        assert "".join(_t).upper() == _w and BONUS[_n].get(_i, 1) == _m
TOTAL = {n: sum(val(t) * m for _, t, m in r) for n, r in ROWS.items()}
assert TOTAL == dict(Sam=155, Priya=176, Alex=99)


def who(n):
    return (n, NAMES[n])


def actions(fr, t, pick=None, pick_t=0, gone=(), y=84, w=96, ret=99):
    for i, im in enumerate(ACTS):
        if i in gone:
            continue
        up = i == pick and pick_t <= t < ret
        card(fr, im, AX[i], y - (10 if up else 0), w, glow=GOLD if up else None, dim=0.5 if pick is not None and t >= pick_t and t < ret and i != pick else 0)


def slide1(t):
    """Draw Other: a K joins Sam's hand; the action card stays Sam's."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.15)
    clk, dr = 1.6, 2.4
    actions(fr, t, 1, clk, ret=4.2)
    start = ["a", "i", "th", "n", "s"]
    n = 6 if t >= dr else 5
    hx = lambda i, m: 270 + (i - (m - 1) / 2) * 74
    for i, x in enumerate(start):
        card(fr, TILE(x), lerp(hx(i, 5), hx(i, 6), ease((t - dr) / 0.4)), 284, 66, scale=back((t - 0.1 * i) / 0.35))
    for j, (lab, px) in enumerate((("Vowels", 490), ("Others", 566))):
        for k in (2, 1, 0):
            card(fr, BACK, px + 2 * k, 190 - 2 * k, 60)
        fr.text(px, 236, lab, font("Bold", 14), WHITE)
    if n == 6:
        px, py = fly(t, dr, (566, 190), (hx(5, 6), 284), 0.6)
        sq, front = flip_at(t, dr + 0.25)
        card(fr, TILE("k") if front else BACK, px, py, 66, flip=sq, glow=GOLD if front and t < dr + 2 else None)
    pill(fr, "Sam's hand", NAMES["Sam"], 120, 220, ease((t - 0.3) / 0.3), 15, ink=WHITE)
    pill(fr, "Sam draws a K!", GOLD, 290, 200, window(t, dr + 0.6, dr + 2.6), 18)
    pill(fr, "The action card comes back", WHITE, 290, 200, ease((t - dr - 2.6) / 0.3), 16)
    Glide(who("Sam"), (-140, 220), [(clk, (AX[1] + 8, 96))], (-140, 260), 3.2).draw(fr, t)
    fr.caption("Play one action card each turn", "Draw a vowel, draw another letter, swap up to 5, or play a word.")
    return fr


def slide2(t):
    """THANKS = 27; hand drops to 1 and refills to 5."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.15)
    hand_, word = ["a", "i", "th", "n", "s", "k"], [2, 0, 3, 5, 4]
    assert "".join(hand_[i] for i in word) == "thanks"
    t0, st = 1.0, 0.42
    hx = lambda i: 320 + (i - 2.5) * 80
    for i, x in enumerate(hand_):
        if i in word:
            continue
        hz = lerp(hx(i), 160, ease((t - 4.9) / 0.4))
        card(fr, TILE(x), hz, 284, 70)
    for j, i in enumerate(word):
        px, py = fly(t, t0 + j * st, (hx(i), 284), (320 + (j - 2) * 84, 112), 0.4) if t >= t0 + j * st else (hx(i), 284)
        card(fr, TILE(hand_[i]), px, py, 70 if t < t0 + j * st else 74)
    d = t0 + 5 * st + 0.2
    pill(fr, "9 + 2 + 5 + 8 + 3 = 27 points!", GOLD, 320, 190, ease((t - d) / 0.3), 20)
    pill(fr, "Play a word", (56, 128, 64), 320, 40, ease((t - 0.2) / 0.3), 17, ink=WHITE)
    for j in range(4):
        if t >= 5.2 + 0.15 * j:
            px, py = fly(t, 5.2 + 0.15 * j, (W + 60, 284), (240 + 80 * j, 284), 0.45)
            card(fr, BACK, px, py, 70)
    pill(fr, "Fewer than 5 left? Refill to 5", WHITE, 400, 338, ease((t - 4.9) / 0.3), 15)
    fr.caption("Spell a word to score", "Add up the number on every tile. Some tiles hold two letters!")
    return fr


def slide3(t):
    """Draw & Play: draws ER, plays FLOWER, card is gone for good."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.15)
    clk, dr, t0, st = 1.1, 1.9, 3.2, 0.36
    k = ease((t - 5.6) / 0.5)
    for i, im in enumerate(ACTS):
        if i < 4:
            card(fr, im, AX[i], 74, 84, dim=0.5 if clk <= t < 5.6 else 0)
    if k < 1:
        card(fr, ACTS[4], AX[4], 74 - 100 * k, 84, glow=GOLD if t >= clk else None)
    hand_, word = ["i", "o", "f", "l", "w", "er"], [2, 3, 1, 4, 5]
    assert "".join(hand_[i] for i in word) == "flower"
    hx = lambda i: 320 + (i - 2.5) * 80
    for i, x in enumerate(hand_):
        if x == "er" and t < dr:
            continue
        j = word.index(i) if i in word else -1
        if j >= 0 and t >= t0 + j * st:
            px, py = fly(t, t0 + j * st, (hx(i), 300), (320 + (j - 2) * 80, 188), 0.4)
        elif x == "er":
            px, py = fly(t, dr, (W + 60, 190), (hx(i), 300), 0.6)
        else:
            px, py = hx(i), 300
        card(fr, TILE(x), px, py, 68, glow=GOLD if x == "er" and dr + 0.4 < t < t0 else None)
    pill(fr, "Draw...", WHITE, 320, 160, window(t, dr, t0 - 0.2), 19)
    pill(fr, "...and play! 28 points", GOLD, 320, 256, ease((t - t0 - 5 * st - 0.1) / 0.3), 19)
    pill(fr, "Spent!", RED, AX[4], 70, ease((t - 5.9) / 0.3), 19)
    Glide(who("Priya"), (W + 60, 230), [(clk, (AX[4] + 6, 84))], (W + 60, 250), 2.4).draw(fr, t)
    fr.caption("Draw & Play, once per game", "Draw a consonant or combo tile, then play a word right away.")
    return fr


SX, SW = [150 + 84 * i for i in range(6)], 78


def row(fr, n, y, words, h=64, t=0, pop=None, active=False):
    """One player's six spaces."""
    fr.rrect(28, y - h / 2 - 6, 584, h + 12, 12, (232, 220, 192), outline=RED if active else None, width=3)
    fr.rrect(36, y - 14, 68, 28, 14, NAMES[n])
    fr.text(70, y, n, font("Bold", 15), WHITE)
    for i in range(6):
        b = BONUS[n].get(i)
        fr.rrect(SX[i] - SW / 2, y - h / 2, SW, h, 8, (196, 178, 140) if not b else (214, 150, 60) if b == 2 else (190, 84, 60))
        if i < len(words):
            w_, s = words[i]
            z = 1 if pop is None or i != len(words) - 1 else back((t - pop) / 0.35)
            if z > 0.05:
                word_card(fr, "", SX[i], y, SW - 6, h - 6, (250, 243, 226), scale=z)
                fr.text(SX[i], y - 11, w_, fit(fr, w_, "Bold", 14 * z, SW - 14), (60, 44, 26))
                fr.text(SX[i], y + 13, str(s), font("Black", max(5, round(18 * z))), (150, 70, 20))
                if b and z > 0.9:
                    fr.text(SX[i] + SW / 2 - 6, y + h / 2 - 11, f"{b}x", font("Black", 11), (150, 70, 20), "rm")
        elif b:
            card(fr, BONUS_IM[b], SX[i], y, min(SW, h) - 6)


done = lambda n, k: [(w, val(tl) * m) for w, tl, m in ROWS[n][:k]]


def slide4(t):
    """QUILT on the 2x space: 17 doubled."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.15)
    land = 3.6
    row(fr, "Sam", 74, done("Sam", 2 if t >= land + 0.5 else 1), h=78, t=t, pop=land + 0.5 if t >= land + 0.5 else None)
    for j, x in enumerate(["qu", "i", "l", "t"]):
        p0 = (320 + (j - 1.5) * 84, 196)
        if t < land + 0.5:
            px, py = fly(t, land, p0, (SX[1], 74), 0.5)
            card(fr, TILE(x), px, py, lerp(74, 40, ease((t - land) / 0.5)), scale=back((t - 0.4 - 0.2 * j) / 0.35))
    pill(fr, "9 + 2 + 3 + 3 = 17", WHITE, 320, 268, window(t, 1.6, land), 20)
    pill(fr, "On a 2x space: 17 x 2 = 34!", GOLD, 320, 210, ease((t - land - 0.8) / 0.3), 22)
    s = 61 if t > land + 1.2 else 27
    fr.rrect(220, 294, 200, 44, 22, PANEL, outline=GOLD, width=3)
    fr.text(240, 316, "Sam's score", font("Bold", 17), WHITE, "lm")
    fr.text(394, 316, str(s), font("Black", 24), GOLD)
    fr.caption("Aim big words at 2x and 3x", "Words fill your row left to right, so you can plan ahead.")
    return fr


def slide5(t):
    """Sam's 6th word; Priya and Alex get one last turn; Priya wins anyway."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.15)
    a, b, c, fin = 0.9, 2.9, 4.3, 5.6
    counts = dict(Sam=6 if t >= a else 5, Priya=5 if t >= b else 4, Alex=4 if t >= c else 3)
    pops = dict(Sam=a, Priya=b, Alex=c)
    for i, n in enumerate(ROWS):
        act = (n == "Sam" and t < 1.8) or (n == "Priya" and 2.4 <= t < 3.9) or (n == "Alex" and 3.9 <= t < 5.4)
        row(fr, n, 94 + 84 * i, done(n, counts[n]), h=60, t=t, pop=pops[n] if t >= pops[n] else None, active=act)
    pill(fr, "Sam's 6th word!", GOLD, 320, 38, window(t, a + 0.1, 2.3), 20)
    pill(fr, "Everyone else gets one last word", WHITE, 320, 38, window(t, 2.3, fin - 0.1), 19)
    if t >= fin:
        pill(fr, "Priya wins!", GOLD, 320, 38, ease((t - fin) / 0.3), 20)
    fr.rrect(28, 304, 584, 40, 12, PANEL)
    for i, n in enumerate(ROWS):
        x = 125 + 195 * i
        s = sum(v for _, v in done(n, counts[n] if t >= pops[n] + 0.3 or counts[n] < len(ROWS[n]) else counts[n] - 1))
        win = t >= fin and n == "Priya"
        fr.text(x - 8, 324, n, font("Bold", 18), GOLD if win else WHITE, "rm")
        fr.text(x + 8, 324, str(s), font("Black", 24), GOLD if win else WHITE, "lm")
        if win:
            crown(fr, x + 72, 322)
    fr.caption("The 6th word starts the end", "Everyone else plays one final word. The most points wins!")
    return fr


SLIDES = [(slide1, 6.2), (slide2, 6.8), (slide3, 7.2), (slide4, 6.2), (slide5, 7.0)]
if __name__ == "__main__":
    kit_cli("squaffle", SLIDES)
