#!/usr/bin/env python3
"""Quick Rules carousel for Caption Contraption."""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
BOARD = art(BASE + "yellow_background_gxts9c.jpg")
SAMPLE = art(BASE + "sample_drawing_u6yepl.png").crop((12, 140, 420, 525))   # the game's own example drawing
FRUIT = [fruit(t) for t in ("red", "blue", "green", "purple")]
TEAM = [(216, 50, 50), (52, 112, 214), (46, 150, 82), (134, 76, 190)]
TN = ["Red", "Blue", "Green", "Purple"]
WHO = ["Sam", "Priya", "Alex", "Maya"]
COL = dict(zip(WHO, TEAM))
NAVY = (22, 32, 58)
CAPS = ["robot movie night", "every action movie", "bad seats", "my first date"]   # Priya, REAL, Alex, Maya
CX = [(384, 80), (532, 80), (384, 178), (532, 178)]


def paper(fr, cx, cy, w, h, k=1.0):
    """The sample drawing, wiped on left to right."""
    sheet(fr, cx, cy, w, h)
    s = min((w - 16) / SAMPLE.width, (h - 12) / SAMPLE.height)
    iw, ih = SAMPLE.width * s, SAMPLE.height * s
    im = thumb(SAMPLE, round(iw), round(ih), 0)
    cut = im.crop((0, 0, max(1, int(im.width * clamp01(k))), im.height))
    if k > 0:
        fr.im.paste(cut, (S(cx - iw / 2), S(cy - ih / 2)), cut)
    return cx - iw / 2 + iw * k, cy


def captions(fr, k=1.0, glow=None, t=9, t0=0):
    for i, (s, (x, y)) in enumerate(zip(CAPS, CX)):
        z = back((t - t0 - 0.15 * i) / 0.35) * k
        word_card(fr, s, x, y, 138, 84, NAVY, WHITE, z, 16, outline=GREEN if i == glow else None)


def dot(fr, i, x, y, k):
    if k > 0.05:
        r = 13 * back(k)
        fr.ellipse(x, y, r, r, TEAM[i], outline=WHITE, width=2)
        if k > 0.7:
            fr.text(x, y, WHO[i][0], font("Black", 14), WHITE)


def board(fr, h=230):
    table(fr, BOARD, dark=0.12, h=h)


def players(fr, scores, **kw):
    seats(fr, [(w, s, TN[i] + " team") for i, (w, s) in enumerate(zip(WHO, scores))], colors=COL, **kw)


def slide1(t):
    fr = Frame()
    board(fr, 340)
    k = ease((t - 1.7) / 2.4)
    x, y = paper(fr, 400, 196, 300, 268, k)
    card(fr, FRUIT[0], 132, 110, 110, scale=back(t / 0.4))
    pill(fr, "Red team", TEAM[0], 132, 186, ease((t - 0.2) / 0.3), 16)
    word_card(fr, "every action movie", 132, 262, 190, 70, NAVY, WHITE, back((t - 0.6) / 0.4), 19)
    fr.text(132, 214, "draws this:", font("Bold", 16), INK) if t > 0.8 else None
    if 1.5 < t < 4.3:
        pencil(fr, x, y + 40 * math.sin(t * 9) * (k < 1), ("Sam", TEAM[0]))
    fr.caption("Draw your silly prompt", "Every team gets a different prompt to draw before time runs out.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr, 340)
    paper(fr, 168, 178, 250, 230)
    pill(fr, "Red's drawing", TEAM[0], 168, 44, 1, 16)
    rows = [(1, CAPS[0], 0.5), (2, CAPS[2], 1.3), (3, CAPS[3], 2.0)]
    for j, (i, s, t0) in enumerate(rows):
        y = 34 + j * 102
        fr.shadow_rrect(316, y, 286, 88, 12, PANEL, TEAM[i], 3)
        card(fr, FRUIT[i], 360, y + 44, 62, 62)
        fr.text(400, y + 22, TN[i] + " team's caption", font("Bold", 15), WHITE, "lm")
        fr.rrect(400, y + 38, 190, 36, 8, WHITE)
        n = max(0, int((t - t0) * 11))
        fr.text(410, y + 56, s[:n] + ("|" if n < len(s) and int(t * 3) % 2 else ""), fit(fr, s, "Bold", 17, 170), INK, "lm")
    pill(fr, "Red can't write one", TEAM[0], 168, 322, ease((t - 3.4) / 0.3), 16)
    fr.caption("Write a fake caption", "Every other team makes one up for the drawing on show.")
    return fr


CLICK = [(1, 1.2, 1), (2, 1.9, 0), (3, 2.6, 1), (0, 3.4, 2)]     # (player, time, caption)


def slide3(t):
    fr = Frame()
    board(fr)
    paper(fr, 160, 113, 220, 172)
    captions(fr, t=t)
    pill(fr, "The real caption is in here too!", GOLD, 160, 224, window(t, 0.3, 3.6), 15)
    seats(fr, [(w,) for w in WHO], colors=COL, h=70)
    for i in range(4):
        voted = t >= [c[1] for c in CLICK if c[0] == i][0]
        fr.text(91 + 152.5 * i, 306, "Voted" if voted else "...", font("Black", 17), GOLD if voted else SUBTEXT)
    fr.rrect(20, 334, 600, 28, 14, mix(fr.bg, TEAM[0], 0.55))
    fr.text(320, 348, "Sam drew it, so Sam picks a favorite fake instead", font("Bold", 16), WHITE)
    for i, ct, c in CLICK:
        x, y = CX[c]
        if ct - 0.8 < t < ct + 0.6:
            Glide((WHO[i], TEAM[i]), (-140, 420), [(ct, (x + 4, y + 18))]).draw(fr, t)
    fr.caption("Which one is real?", "Vote for the real caption. You can't vote for your own fake.")
    return fr


def slide4(t):
    fr = Frame()
    board(fr)
    paper(fr, 160, 113, 220, 172)
    captions(fr, glow=1 if t > 0.8 else None)
    for i, _, c in CLICK:
        x, y = CX[c]
        off = {1: -22, 3: 22}.get(i, 0) if c == 1 else 0
        dot(fr, i, x + off, y + 30, ease((t - 0.2) / 0.3))
    pill(fr, "Real!", GREEN, CX[1][0], 28, ease((t - 0.8) / 0.3), 16)
    sc = [20 if t > 4.2 else 0, 30 if t > 3.0 else 20 if t > 1.8 else 0, 0, 20 if t > 1.8 else 0]
    bad = {}
    for i, s, a, b in ((1, "+20", 1.6, 2.7), (3, "+20", 1.6, 2.7), (1, "+10", 2.8, 4.0), (0, "+20", 4.0, 6.2), (2, "1 like", 5.0, 6.8)):
        if window(t, a, b) > 0:
            bad[i] = (s, RED if s == "1 like" else GREEN, window(t, a, b))
    players(fr, sc, badges=bad)
    note = [("Found the real caption: +20", 1.6, 2.7), ("Alex fell for Priya's fake: +10", 2.8, 3.9),
            ("Two found Sam's caption: +20", 4.0, 5.0), ("Sam's favorite fake gets a like", 5.1, 6.6)]
    for s, a, b in note:
        pill(fr, s, WHITE, 160, 224, window(t, a, b), 14)
    fr.caption("Fool them, or find it", "Real caption: 20 points. Each player you fool: 10 points.")
    return fr


TOTALS = [(20, 30, 0, 20), (50, 50, 20, 20), (70, 80, 40, 20), (70, 110, 60, 40)]


def slide5(t):
    fr = Frame()
    board(fr)
    step = min(3, int(max(0, t - 0.3) / 1.0))
    for i, d in enumerate((None, "cat", "dog", "bear")):
        x = 92 + 152 * i
        if i <= step:
            z = back((t - 0.3 - i) / 0.4) if i else 1
            if d is None:
                paper(fr, x, 130, 134, 136)
            else:
                sheet(fr, x, 130, 134, 136, d, 1, scale=z)
        pill(fr, TN[i] + "'s drawing", TEAM[i], x, 220, 1, 14)
    done = t > 4.4
    players(fr, TOTALS[step], gold=(1,) if done else ())
    if done:
        confetti(fr, t, 4.4, h=230)
    pill(fr, "Priya wins!", GOLD, 320, 38, ease((t - 4.4) / 0.3), 21)
    fr.caption("Most points wins!", "A round ends once every team's drawing has been captioned.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.0), (slide3, 5.2), (slide4, 7.2), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("caption_contraption", SLIDES)
