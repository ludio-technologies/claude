#!/usr/bin/env python3
"""Quick Rules carousel for Categorical."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "cute_wallpaper_u9adrg.webp", 700)
WALL = WALL.crop((int(WALL.width * 0.42), 0, WALL.width, int(WALL.height * 0.86)))


def fruit(u):
    im = art(BASE + u)
    s = int(im.width * 0.8) if "blueberry" in u else min(im.size)
    x0, top = (im.width - s) // 2, 0 if "blueberry" in u else (im.height - s) // 2
    out = Image.new("RGBA", (s, s), WHITE)
    im = im.crop((x0, top, x0 + s, top + s))
    out.paste(im, (0, 0), im)
    return out


TEAMS = [("Red", (205, 52, 45), fruit("tomato_sl45qd.jpg")), ("Blue", (30, 110, 190), fruit("blueberry_lyvnxr.jpg")),
         ("Green", (60, 140, 40), fruit("apple_dfi5yi.webp")), ("Orange", (214, 120, 20), fruit("orange_js2cvx.webp")),
         ("Purple", (110, 75, 200), fruit("plum_o75ko5.jpg")), ("Brown", (130, 85, 65), fruit("coconut_wdjrz8.webp"))]
SCORE = {n: art(BASE + f"images/categorical/{n}.png") for n in (0, 5, 10, 20, 30)}
CATS = ["Country", "Animal", "Food", "Sport", "City"]
ANS = [["Thailand", "Trinidad and Tobago", "Turkey"], ["Tiger", "Turtle", "Toucan"], ["Taco", "Taco", "Tiramisu"],
       ["Tennis", "Triathlon", "Trumpet"], ["Tokyo", "Toronto", "Tampa"]]
SCOL = {0: (205, 70, 64), 5: (255, 235, 59), 10: (147, 196, 125), 20: (164, 198, 236)}
SAM, HOST = ("Sam", TEAMS[0][1]), ("Host", (90, 98, 120))


def letter(fr, cx, cy, s, k=1.0):
    word_card(fr, "T", cx, cy, s, s, fill=GOLD, size=s * 0.66, scale=back(k))


def cell(r, c):
    return 226 + 160 * c, 78 + 51 * r


def board(fr, changed, glow=None):
    """The answer board; changed = {(row, col): score}, everything else sits at 10."""
    letter(fr, 82, 32, 40)
    for c in range(3):
        fr.rrect(150 + 160 * c, 14, 152, 34, 12, TEAMS[c][1])
        fr.text(226 + 160 * c, 31, TEAMS[c][0], font("Black", 18), WHITE)
    for r in range(5):
        fr.text(82, 78 + 51 * r, CATS[r], font("Black", 18), WHITE)
        for c in range(3):
            x, y = cell(r, c)
            v = changed.get((r, c), 10)
            fr.rrect(x - 76, y - 23, 152, 47, 9, WHITE, outline=GOLD if glow == (r, c) else None, width=4)
            fr.text(x, y - 10, ANS[r][c], fit(fr, ANS[r][c], "Bold", 16, 140), INK)
            fr.rrect(x - 19, y + 2, 38, 19, 9, SCOL[v])
            fr.text(x, y + 11, str(v), font("Black", 14), WHITE if v == 0 else INK)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=222)
    letter(fr, 320, 74, 92, (t - 0.2) / 0.4)
    for i, c in enumerate(CATS):
        word_card(fr, c, 90 + 115 * i, 178, 104, 62, size=20, scale=back((t - 0.8 - 0.25 * i) / 0.35))
    for i, (n, col, im) in enumerate(TEAMS):
        k = back((t - 0.3 - 0.12 * i) / 0.35)
        x = 65 + 102 * i
        card(fr, im, x, 288, 78, scale=max(0.0, k), glow=col if k > 0.1 else None, r=12)
        if k > 0.8:
            fr.rrect(x - 40, 334, 80, 24, 12, col)
            fr.text(x, 346, n, font("Bold", 15), WHITE)
    fr.caption("One letter, five categories", "Up to six teams race to find answers that start with the letter.")
    return fr


CUR = Glide(SAM, (-140, 300), [(1.0, (190, 124)), (3.4, (190, 184))], (-140, 300), 4.6)


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=346)
    got = {0: "Thailand"}
    if t > 2.8:
        got[1] = "Tiger"
    if t > 5.0:
        got[2] = "Taco"
    act = 1 if 1.0 <= t <= 2.8 else 2 if 3.4 <= t <= 5.0 else None
    for i, c in enumerate(CATS):
        y = 42 + 60 * i
        fr.rrect(40, y, 250, 50, 10, PANEL, outline=GOLD if act == i else mix(PANEL, WHITE, 0.3), width=3)
        fr.text(56, y + 25, c, font("Black", 18), WHITE, "lm")
        if i in got:
            fr.text(276, y + 25, got[i], font("Bold", 18), GOLD, "rm")
    letter(fr, 450, 92, 80)
    timer(fr, timer_str(88 - t), 520, 34)
    if act is not None:
        typed(fr, CATS[act], ["", "Tiger", "Taco"][act], t, 1.4 if act == 1 else 3.8, 310, 160, 290)
    pill(fr, "Submitted!", GREEN, 455, 208, window(t, 2.85, 3.5) + window(t, 5.05, 6.8))
    pill(fr, "Changed your mind? Submit a new one.", WHITE, 455, 300, ease((t - 5.4) / 0.3), 13)
    CUR.draw(fr, t)
    fr.caption("Pick a category, type an answer", "Each team gets 100 seconds and ten submissions.")
    return fr


def slide3(t):
    fr = Frame()
    ch = {}
    if t > 1.5:
        ch[2, 0] = 5
    if t > 2.5:
        ch[2, 1] = 5
    if t > 4.0:
        ch[3, 2] = 0
    board(fr, ch, (2, 0) if 1.0 < t < 1.9 else (2, 1) if 2.1 < t < 2.9 else (3, 2) if 3.6 < t < 4.6 else None)
    pill(fr, "Same answer? Half points", SCOL[5], 320, 334, window(t, 1.5, 3.6), 19)
    pill(fr, "Not a sport? 0 points", RED, 320, 334, ease((t - 4.1) / 0.3), 19)
    Glide(HOST, (W + 60, 300), [(1.2, (270, 186)), (2.2, (430, 186)), (3.7, (560, 237))], (W + 60, 320), 5.1).draw(fr, t)
    fr.caption("The host scores each answer", "Every answer starts at 10. Repeats and misses lose points.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=346)
    letter(fr, 70, 60, 64)
    fr.text(340, 62, "Country", font("Black", 26), WHITE)
    words = [("Trinidad", 166, True, 210), ("and", 96, False, 351), ("Tobago", 150, True, 484)]
    for i, (w, cw, hit, x) in enumerate(words):
        on = hit and t > 1.2 + 0.5 * i
        word_card(fr, w, x, 140, cw, 70, fill=GOLD if on else WHITE, size=28, scale=back((t - 0.2 - 0.2 * i) / 0.3))
        if hit:
            pill(fr, "+10", GREEN, x, 194, ease((t - 1.2 - 0.5 * i) / 0.3), 17)
    for j, (n, x) in enumerate([(0, 120), (5, 220), (10, 320), (20, 420), (30, 520)]):
        card(fr, SCORE[n], x, 284, 74, dim=0.55 if t > 4 and n != 20 else 0, glow=GOLD if t > 4 and n == 20 else None,
             scale=max(0.0, back((t - 2.6 - 0.08 * j) / 0.3)))
    Glide(HOST, (W + 60, 330), [(4.0, (430, 312))], (W + 60, 330), 5.2).draw(fr, t)
    fr.caption("Score 10 per matching word", "Two words starting with T? That's 20 points!")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=346)
    for c in range(3):
        n, col, im = TEAMS[c]
        x = 130 + 190 * c
        win = c == 1 and t > 3.2
        card(fr, im, x, 110, 110, glow=GOLD if win else col, r=14)
        got = 0
        for r in range(5):
            v = {(2, 0): 5, (2, 1): 5, (3, 2): 0, (0, 1): 20}.get((r, c), 10)
            if t > 0.4 + 0.45 * r:
                got += v
                xx = x - 64 + 32 * r
                fr.rrect(xx - 14, 182, 28, 24, 8, SCOL[v])
                fr.text(xx, 194, str(v), font("Black", 15), WHITE if v == 0 else INK)
        fr.rrect(x - 70, 220, 140, 92, 14, col, outline=GOLD if win else None, width=4)
        fr.text(x, 242, n, font("Bold", 18), WHITE)
        fr.text(x, 280, str(got), font("Black", 40), GOLD if win else WHITE)
        if win:
            crown(fr, x, 36, 44)
    confetti(fr, t, 3.2, n=40, h=346)
    fr.caption("Most points wins!", "Keep scores for another round, or reset with new teams.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 6.6), (slide3, 6.0), (slide4, 5.6), (slide5, 5.6)]
if __name__ == "__main__":
    kit_cli("categorical", SLIDES)
