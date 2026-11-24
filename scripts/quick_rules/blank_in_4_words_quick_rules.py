#!/usr/bin/env python3
"""Quick Rules carousel for BLANK in 4 Words."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
YELLOW = art(BASE + "yellow_background_gxts9c.jpg", 700)
BANNER = art(BASE + "bifw_banner_muxw3y.jpg", 500)
PROMPT = "What my pet is plotting"
ROWS = [("Drive", (252, 205, 205)), ("Found", (255, 250, 200)), ("Office", (195, 240, 190))]
# the four speech-bubble colors on the game's banner; answers in anonymous order
TILES = [("Lead the squirrel uprising", (46, 100, 122)), ("Office takeover by noon", (236, 97, 78)),
         ("One wild naptime party", (112, 124, 46)), ("Cheat death nine times", (214, 124, 40))]
OWNER = ["Sam", "Priya", "Maya", "Alex"]
WHO = ["Sam", "Priya", "Alex", "Maya"]
GX, GY, GW, GH = [40, 326], [92, 180], 274, 78


def stage(fr, prompt=True, k=1.0):
    table(fr, YELLOW, h=346, dark=0.0)
    if prompt and k > 0.02:
        z = back(k)
        f = font("Black", max(5, int(23 * z)))
        s = f"Prompt: \"{PROMPT}\""
        w = fr.textw(s, f) + 44 * z
        fr.shadow_rrect(320 - w / 2, 50 - 24 * z, w, 48 * z, 14, WHITE, INK, 2)
        fr.text(320, 50, s, f, INK)


def dots(fr, n, cx, cy):
    p = {1: [(0, 0)], 2: [(-8, 0), (8, 0)], 3: [(0, -6), (-8, 6), (8, 6)]}[n]
    for a, b in p:
        fr.ellipse(cx + a, cy + b, 5, 5, INK)


def slide1(t):
    fr = Frame()
    stage(fr, k=ease((t - 0.2) / 0.3))
    if t > 0.5:
        fr.text(320, 104, "Priya, choose the word you will use:", font("Bold", 18), INK)
    for i, (w, c) in enumerate(ROWS):
        k = ease((t - 0.6 - 0.3 * i) / 0.35)
        if k <= 0:
            continue
        y = 128 + i * 70
        on = i == 2 and t > 3.6
        x = lerp(700, 100, k)
        fr.shadow_rrect(x, y, 440, 58, 14, c, (20, 120, 60) if on else mix(c, INK, 0.35), 4 if on else 2)
        dots(fr, i + 1, x + 44, y + 29)
        fr.text(x + 220, y + 29, w, font("Black", 26), INK)
        fr.text(x + 422, y + 29, f"{i + 1} point" + ("s" if i else ""), font("Bold", 17), INK, "rm")
    Glide(PRIYA, (-140, 300), [(3.6, (395, 302))], (-140, 340), 5.0).draw(fr, t)
    fr.caption("Commit to one of your 3 words", "Trickier words are worth more points.")
    return fr


def slide2(t):
    fr = Frame()
    stage(fr)
    words = ["Office", "takeover", "by", "noon"]
    fr.text(320, 122, "Submit your 4-word answer", font("Bold", 18), INK)
    xs, w = [48, 188, 328, 468], 124
    for i, s in enumerate(words):
        t0 = 0.8 + 0.8 * i
        on = t >= t0
        z = back((t - t0) / 0.35) if on else 1
        c = (195, 240, 190) if i == 0 and on else WHITE if on else (250, 238, 180)
        fr.shadow_rrect(xs[i], 158, w, 70, 14, c, INK if on else mix(YELLOWC, INK, 0.3), 2)
        if on:
            fr.text(xs[i] + w / 2, 193, s, font("Black", max(5, int(24 * z))), INK)
        fr.text(xs[i] + w / 2, 246, str(i + 1), font("Black", 18), mix(YELLOWC, INK, 0.75))
    pill(fr, "Your word is in!", GREEN, 110, 282, window(t, 1.4, 3.4), 16)
    pill(fr, "Exactly 4 words", WHITE, 320, 300, ease((t - 3.7) / 0.3), 22)
    fr.caption("Answer in 4 words", "Your answer has to use the word you picked.")
    return fr


YELLOWC = (252, 228, 140)
VOTES = [(1.6, 0, 1), (2.3, 1, 3), (3.0, 2, 1), (3.7, 3, 1)]   # (time, voter, tile)
CURS = [SAM, PRIYA, ALEX, MAYA]


def tiles(fr, t, win=False, owners=False):
    for i, (s, c) in enumerate(TILES):
        x, y = GX[i % 2], GY[i // 2]
        k = ease((t - 0.2 - 0.15 * i) / 0.3) if not owners else 1
        if k <= 0.05:
            continue
        hot = win and i == 1
        col = c if (not win or hot) else mix(c, YELLOWC, 0.45)
        fr.shadow_rrect(x, y, GW, GH, 16, col, GOLD if hot else None, 5)
        fr.text(x + GW / 2, y + 34 if owners else y + GH / 2, s, fit(fr, s, "Black", 20, GW - 24), WHITE)
        if owners:
            fr.text(x + GW / 2, y + 60, OWNER[i], font("Bold", 16), WHITE)
    return None


def votes(fr, t, n=True):
    for i in range(4):
        c = sum(1 for vt, _, k in VOTES if k == i and t >= vt)
        if c:
            x, y = GX[i % 2] + GW - 8, GY[i // 2] + 4
            fr.ellipse(x, y, 15, 15, WHITE, INK, 2)
            fr.text(x, y, str(c), font("Black", 17), INK)


def slide3(t):
    fr = Frame()
    stage(fr)
    tiles(fr, t)
    votes(fr, t)
    pill(fr, "You can't vote for your own", WHITE, 320, 304, ease((t - 4.2) / 0.3), 18)
    for j, (vt, who, k) in enumerate(VOTES):
        x, y = GX[k % 2] + GW * 0.5 + 22 * j, GY[k // 2] + 58
        Glide(CURS[who], (-140 if who % 2 == 0 else W + 60, 320), [(vt, (x, y))],
              (-140 if who % 2 == 0 else W + 60, 330), vt + 1.0).draw(fr, t)
    fr.caption("Click your favorite answer", "Nobody knows who wrote what. The most votes wins!")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, YELLOW, h=346, dark=0.0)
    confetti(fr, t, 4.5, h=330)
    up = t > 2.6
    fr.shadow_rrect(120, 34, 400, 108, 16, (236, 97, 78), GOLD, 5)
    fr.text(320, 72, "Office takeover by noon", font("Black", 27), WHITE)
    fr.text(320, 110, "3 votes", font("Bold", 18), WHITE)
    pill(fr, "Priya wrote it!", NAMES["Priya"], 180, 148, ease((t - 0.7) / 0.3), 18)
    k = ease((t - 1.5) / 0.35)
    if k > 0.05:
        c = ROWS[2][1]
        h = 46 * back(k)
        fr.shadow_rrect(330, 174 - h / 2, 230, h, 12, c, INK, 2)
        dots(fr, 3, 356, 174)
        fr.text(382, 174, "Office", font("Black", 20), INK, "lm")
        fr.text(546, 174, "3 points", font("Bold", 16), INK, "rm")
    kk = window(t, 2.6, 4.4)
    seats(fr, [("Sam", 2), ("Priya", 4 if up else 1), ("Alex", 3), ("Maya", 0)], y=246, h=96, x0=34, w=572,
          gold=(1,) if t > 4.4 else (), badges={1: ("+3", GREEN, kk)} if kk else None)
    pill(fr, "Priya wins!", GOLD, 320, 222, ease((t - 4.5) / 0.3), 20)

    fr.caption("Win your word's points", "Every 3 rounds, vote to play on. Most points wins the game!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.4), (slide3, 6.2), (slide4, 6.6)]
if __name__ == "__main__":
    kit_cli("blank_in_4_words", SLIDES)
