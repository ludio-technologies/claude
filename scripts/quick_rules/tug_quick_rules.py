#!/usr/bin/env python3
"""Quick Rules carousel for Tug."""
from tricks_kit import *

T = BASE + "images/tug/"
D = lambda n: art(T + n + ".png", 240)
PAWN = art(BASE + "pawn_phpbiz.png", 160)
REDC, BLUEC = (210, 43, 43), (34, 139, 230)
COL = {"Red": REDC, "Blue": BLUEC}
R5 = ["dog_1_doberman", "dog_1_border", "dog_1_bulldog", "dog_1_beagle", "dog_1_german"]
B5 = ["dog_1_dalmation", "dog_1_french", "dog_1_shitzu", "dog_1_australian", "dog_1_australian2"]
BEIGE = (226, 208, 178)


def cell_x(p):
    """Centre of spot p: 0..8 on the board, -1 and 9 are the players' cameras."""
    return 66 if p < 0 else 574 if p > 8 else 320 + (p - 4) * 47


def track(fr, p, y=74, win=None):
    for side, x, c, who in (("Red", 66, REDC, "Sam"), ("Blue", 574, BLUEC, "Priya")):
        w = 76
        fr.rrect(x - w / 2, y - 46, w, 92, 12, PANEL, outline=GOLD if win == side else c, width=4)
        fr.text(x, y - 28, side, font("Black", 15), c if win != side else GOLD)
        fr.text(x, y + 32, who, font("Bold", 15), WHITE)
    for i in range(9):
        fr.rrect(cell_x(i) - 21, y - 28, 42, 56, 7, BEIGE if i != 4 else mix(BEIGE, (120, 90, 50), 0.35))
    lo = math.floor(p)
    x = lerp(cell_x(lo), cell_x(lo + 1), p - lo)
    im = PAWN.crop((0, 0, 160, 160))
    fr.paste(thumb(im, 38, 38, 19), x, y, 38, 38, center=True)


def go(t, t0, a, b, per=0.4):
    return lerp(a, b, clamp01((t - t0) / (per * max(1, abs(b - a)))))


def bg(fr):
    table(fr, color=(50, 56, 96), h=344)


def row(fr, names, cx, y, w=58, gap=None, **k):
    gap = gap or w + 6
    for i, n in enumerate(names):
        card(fr, D(n), cx + (i - (len(names) - 1) / 2) * gap, y, w, **k)


def slide1(t):
    fr = Frame()
    bg(fr)
    won = t > 3.9
    if won:
        confetti(fr, t, 3.9, h=340)
    p = go(t, 0.7, 4, 6) if t < 1.9 else go(t, 1.9, 6, 5) if t < 2.7 else go(t, 2.7, 5, 9, 0.28)
    track(fr, p, y=150, win="Blue" if won else None)
    pill(fr, "The pawn starts in the middle", WHITE, 320, 64, window(t, 0.1, 1.8), 17)
    pill(fr, "Priya wins!", GOLD, 320, 262, ease((t - 4.1) / 0.3), 24)
    cap(fr, "Pull the pawn to your side", "Get it all the way into your own video box to win.")
    return fr


def slide2(t):
    fr = Frame()
    bg(fr)
    fr.text(320, 46, "Sam's 5 dogs", font("Black", 20), WHITE)
    for i, n in enumerate(R5):
        x0 = 320 + (i - 2) * 92
        tug = i < 3
        if i < 3:
            x1, y1 = 100 + i * 80, 254
            t0 = 2.4
        else:
            x1, y1 = 466 + (i - 3) * 80, 254
            t0 = 3.4
        x, y = fly(t, t0, (x0, 130), (x1, y1), 0.5)
        up = tug and 0.6 + 0.5 * i < t < 2.4
        card(fr, D(n), x, y - (10 if up else 0), 72, scale=1.0, glow=GOLD if up else None)
    pill(fr, "TUG: 3", REDC, 180, 330, ease((t - 2.9) / 0.3), 19)
    pill(fr, "BID: 2", BLUE, 506, 330, ease((t - 3.9) / 0.3), 19, ink=WHITE)
    Glide(SAM, (-140, 300), [(0.6, (146, 140)), (1.1, (238, 140)), (1.6, (330, 140))], (-140, 320), 2.4).draw(fr, t)
    cap(fr, "Split your dogs: tug or bid", "Everyone picks at once. Whatever you don't tug with, you bid with.")
    return fr


TR, TB = R5[:3], B5[:1]
assert len(TR) - len(TB) == 2


def slide3(t):
    fr = Frame()
    bg(fr)
    track(fr, go(t, 3.0, 4, 2, 0.5), y=74)
    for names, cx, t0 in ((TR, 170, 0.4), (TB, 470, 0.4)):
        for i, n in enumerate(names):
            x = cx + (i - (len(names) - 1) / 2) * 78
            sq, front = flip_at(t, 0.9, 0.4)
            card(fr, D(n) if front else art(T + "cardback.webp", 240), x, 208, 70, 96, flip=sq, scale=back((t - 0.1 * i) / 0.3))
    pill(fr, "Sam tugs 3", REDC, 170, 290, ease((t - 1.5) / 0.3), 18)
    pill(fr, "Priya tugs 1", BLUEC, 470, 290, ease((t - 1.8) / 0.3), 18, ink=WHITE)
    pill(fr, "3 - 1 = 2 spaces!", GOLD, 320, 330, ease((t - 2.6) / 0.3), 19)
    cap(fr, "Tug: higher total pulls", "The pawn moves by the difference between the two totals.")
    return fr


def slide4(t):
    fr = Frame()
    bg(fr)
    hus = "dog_2_husky"
    for names, cx in ((R5[3:], 110), (B5[1:] if t < 3.4 else B5[1:4], 480)):
        for i, n in enumerate(names):
            x = cx + (i - (len(names) - 1) / 2) * 62
            card(fr, D(n), x, 252, 58, scale=back((t - 0.1 * i) / 0.3))
    pill(fr, "Sam bids 2", REDC, 110, 326, ease((t - 0.8) / 0.3), 17)
    pill(fr, "Priya bids 4", BLUEC, 480, 326, ease((t - 1.2) / 0.3), 17, ink=WHITE)
    fr.text(320, 34, "Top of the deck", font("Black", 17), WHITE)
    card(fr, art(T + "cardback.webp", 240), 416, 112, 70, 96)
    card(fr, D("bone"), 320, 112, 70, 96) if t > 2.3 else None
    x, y = fly(t, 2.2, (320, 112), (500, 154), 0.6)
    card(fr, D(hus), x, y, 70, 96, glow=GOLD if t > 1.8 else None)
    if t > 3.4:
        x, y = fly(t, 3.4, (480 + 1.5 * 62, 252), (120, 112), 0.7)
        card(fr, D(B5[4]), x, y, 58)
    pill(fr, "Wins the card!", GOLD, 520, 88, window(t, 2.8, 4.2), 16)
    pill(fr, "Discards 1", GRAY, 120, 182, ease((t - 4.1) / 0.3), 16, ink=INK)
    cap(fr, "Bid: higher total wins a card", "Take it, then discard one. If tied, whoever is losing the tug wins.")
    return fr


def slide5(t):
    fr = Frame()
    bg(fr)
    for i, (s1, s2) in enumerate((("Pawn in", "your box"), ("Both Bones", "in your hand"), ("Deck runs out?", "Didn't win the 3"))):
        x, t0 = 120 + 200 * i, 0.3 + 1.5 * i
        z = back((t - t0) / 0.35)
        if t < t0:
            continue
        fr.rrect(x - 90 * z, 180 - 148 * z, 180 * z, 296 * z, 14, PANEL, outline=GOLD, width=3)
        if z < 0.9:
            continue
        if i == 0:
            fr.rrect(x - 62, 74, 124, 104, 12, (30, 35, 46), outline=BLUEC, width=4)
            px = fly(t, t0 + 0.5, (x - 40, 126), (x, 126), 0.6)
            fr.paste(thumb(PAWN, 62, 62, 31), px[0], px[1], 62, 62, center=True)
        elif i == 1:
            card(fr, D("bone"), x - 40, 126, 72, scale=back((t - t0 - 0.2) / 0.3))
            card(fr, D("bone"), x + 40, 126, 72, scale=back((t - t0 - 0.6) / 0.3))
        else:
            card(fr, D("dog_3_spaniel"), x, 126, 84, scale=back((t - t0 - 0.2) / 0.3))
            if t > t0 + 0.8:
                k = 34 * back((t - t0 - 0.8) / 0.3)
                pill(fr, "Won this? You lose!", RED, x, 208, ease((t - t0 - 0.8) / 0.3), 14)
        fr.text(x, 252, s1, font("Black", 21), GOLD)
        fr.text(x, 282, s2, font("Bold", 18), WHITE)
    cap(fr, "Three ways to win", "Bones are worth 0, but holding both wins on the spot.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.4), (slide3, 5.2), (slide4, 5.6), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("tug", SLIDES)
