#!/usr/bin/env python3
"""Quick Rules carousel for Cops and Robbers, on the live 6x10 board (5-6 players: 2 Robbers,
35 turns). Moves and targets were checked against eightNeighbors, jackReach2, copReach and
probeTargets in the live JSON."""
from party_kit import *

CN = CLOUD + "images/cnr/"
A = lambda n: art(CN + n + ".png")
YELLOW = art(CLOUD + "yellow_background_gxts9c.jpg", 700)
WATER = "A3 B3 C3 D3 B4 C4 C5 G1 G2 G3 H3 G4 H4".split()
BUILD = "D5 E5 F5 D6 I3 J3 I4 J4 I5 J5 E1 E2 E3".split()
CENTRAL = "E3 F3 D4 E4 F4".split()
STASH = ["B2", "I1", "B6", "H5"]          # Sam's: one per corner of the board
RED_, BLK, BRN, DGR, WAT, BLD = (229, 57, 53), (20, 20, 24), (139, 69, 19), (110, 112, 118), (156, 211, 234), (208, 190, 97)
CS, STEP = 48, 54
ROB = A("robber_red").crop((100, 195, 320, 405))
BADGE = {"Alex": (A("cop_black"), BLK), "Maya": (A("cop_brown"), BRN), "Leo": (A("cop_grey"), DGR)}
BADGE = {k: (im.crop((110, 190, 310, 405)), c) for k, (im, c) in BADGE.items()}


def xy(c):
    return 50 + STEP * (ord(c[0]) - 65) + CS / 2, 22 + STEP * (int(c[1]) - 1) + CS / 2


def cellart(fr, c, x, y, s=CS, dim=0.0):
    col = WAT if c in WATER else BLD if c in BUILD else None
    if col:
        fr.rrect(x - s / 2 - 2, y - s / 2 - 2, s + 4, s + 4, 8, mix(col, fr.bg, dim))
        s -= 5
    im = thumb(A("coord_" + c), s, s, 6)
    if dim:
        im = ImageEnhance.Brightness(im.convert("RGB")).enhance(1 - dim)
    fr.im.paste(im, (S(x - s / 2), S(y - s / 2)), im if im.mode == "RGBA" else None)


def board(fr, skip=()):
    table(fr, YELLOW, 20, 14, 600, 340, dark=0.25)
    for r in range(1, 7):
        for c in "ABCDEFGHIJ":
            cellart(fr, f"{c}{r}", *xy(f"{c}{r}"))


def ring(fr, c, col=GOLD, w=4):
    x, y = xy(c)
    fr.rrect(x - CS / 2 - 2, y - CS / 2 - 2, CS + 4, CS + 4, 8, None, outline=col, width=w)


def robber(fr, x, y, s=40):
    fr.shadow_rrect(x - s / 2, y - s / 2, s, s, 9, (214, 178, 140), RED_, 4)
    fr.paste(ROB, x, y + 1, w=s * 0.74, center=True)


def cop(fr, w, x, y, s=44):
    im, col = BADGE[w]
    fr.shadow_rrect(x - s / 2, y - s / 2, s, s, 8, (232, 225, 208), col, 4)
    fr.paste(im, x, y - s * 0.12, w=s * 0.5, center=True)
    fr.text(x, y + s * 0.31, w[:3], font("Black", 12), col)


def mark(fr, c, eye=False, k=1.0):
    """The 'a Robber was here' label: a red square, with an eye once a Cop has found it."""
    if k <= 0.05:
        return
    x, y = xy(c)
    z = back(k)
    w = (34 if eye else 18) * z
    y += 20
    fr.rrect(x - w / 2, y - 8 * z, w, 16 * z, 5, WHITE)
    fr.rrect(x - 5 * z + (8 if eye else 0), y - 5 * z, 10 * z, 10 * z, 2, RED_)
    if eye and z > 0.8:
        fr.ellipse(x - 8, y, 7, 4.5, None, outline=INK, width=2)
        fr.ellipse(x - 8, y, 2.2, 2.2, INK)


def stash(fr, c, n=None, k=1.0, dim=0.0):
    x, y = xy(c)
    card(fr, A("stash_red"), x, y, CS + 2, scale=back(k) if k < 1 else 1.0, dim=dim, r=6)
    if n and k >= 1:
        fr.ellipse(x + 20, y - 20, 11, 11, WHITE)
        fr.text(x + 20, y - 20, str(n), font("Black", 14), INK)


def slide1(t):
    fr = Frame()
    board(fr)
    for i, c in enumerate(STASH):
        k = ease((t - 0.3 - 0.25 * i) / 0.35)
        if k > 0.05:
            stash(fr, c, (1 if i == 0 else "?") if t > 2.0 else None, k)
    if t > 2.0:
        ring(fr, "B2")
    pill(fr, "Start", GOLD, *xy("C2"), ease((t - 2.0) / 0.3), 13)
    for i, (w, c) in enumerate((("Alex", "E4"), ("Maya", "F4"), ("Leo", "D4"))):
        k = ease((t - 3.3 - 0.3 * i) / 0.3)
        if k > 0.1:
            x, y = xy(c)
            cop(fr, w, x, y, 44 * back(k))
    if t > 2.9:
        for c in CENTRAL:
            ring(fr, c, (70, 120, 230))
    pill(fr, "Cops start in the middle", (44, 70, 130), xy("E4")[0], 254, ease((t - 4.2) / 0.3), 14, ink=WHITE)
    fr.caption("Robbers: visit your 4 stashes", "One in each corner. Your start is public, the rest are secret.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr)
    stash(fr, "B2", 1)
    near = "A1 B1 C1 A2 C2".split()
    if 0.5 < t < 1.9:
        for c in near:
            ring(fr, c, GREEN)
    x0, y0 = xy("B2")
    if t < 3.0:
        x, y = fly(t, 1.7, xy("B2"), xy("C2"), 0.5)
    else:
        x, y = fly(t, 3.2, xy("C2"), xy("D2"), 0.5)
    robber(fr, x, y, 34)
    if t > 3.4:
        mark(fr, "C2", k=ease((t - 3.5) / 0.3))
    if t > 3.9:
        robber(fr, *xy("D2"), 34)
    cop(fr, "Alex", *xy("E4"))
    cop(fr, "Maya", *xy("F4"))
    cop(fr, "Leo", *xy("D4"))
    pill(fr, "Any cell around you, except water", GREEN, 182, 272, window(t, 0.5, 1.9), 15, ink=WHITE)
    pill(fr, "Only Robbers see the trail", WHITE, 182, 272, ease((t - 3.7) / 0.3), 15)
    Glide(("Sam", NAMES["Sam"]), (-140, 300), [(1.6, (xy("C2")[0] + 8, y0 + 10)), (3.1, (xy("D2")[0] + 8, y0 + 10))], (-140, 320), 4.2).draw(fr, t)
    fr.caption("Robbers move in secret", "Move 1 cell each turn, leaving a trail that Cops can't see.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, YELLOW, 20, 14, 600, 340, dark=0.25)
    cols = [("special_getaway", 120, "Up to 2 cells", [("D2", 66, 258), ("E2", 120, 258), ("F2", 174, 258)], 0, 2),
            ("special_backstreet", 320, "Anywhere in a block", [("E1", 266, 258), ("E2", 320, 258), ("E3", 374, 258)], 0, 2),
            ("special_speedboat", 520, "Enter the water", [("F2", 493, 258), ("G2", 547, 258)], 0, 1)]
    for i, (im, x, s, cells, a, b) in enumerate(cols):
        t0 = 0.2 + 1.5 * i
        k = ease((t - t0) / 0.35)
        if k <= 0.05:
            continue
        fr.rrect(x - 92, 26, 184, 314, 14, (255, 250, 232), outline=(120, 100, 40), width=2)
        card(fr, A(im), x, 118, 150, scale=back(k), r=10)
        for c, cx, cy in cells:
            cellart(fr, c, cx, cy)
        p, q = cells[a], cells[b]
        x1, y1 = fly(t, t0 + 0.7, p[1:], q[1:], 0.6, arc=26)
        robber(fr, x1, y1, 36)
        fr.text(x, 314, s, fit(fr, s, "Black", 17, 172), INK)
    fr.caption("Special Movement cards", "Play one for a trickier move. You can only use each card once.")
    return fr


def cop_cards(fr, t, pick, t0):
    """Alex's hand, bottom right of the board."""
    fr.rrect(404, 252, 206, 96, 12, (44, 48, 60), outline=WHITE, width=2)
    fr.text(507, 264, "Alex's cards", font("Bold", 12), WHITE)
    for j, n in enumerate(("action_investigate", "action_bust")):
        card(fr, A(n), 456 + 102 * j, 310, 70, glow=GOLD if j == pick and t > t0 else None, r=6)


def slide4(t):
    fr = Frame()
    board(fr)
    stash(fr, "B2", 1)
    cop(fr, "Maya", *xy("F4"))
    cop(fr, "Leo", *xy("D4"))
    if 0.4 < t < 1.6:
        for c in "E2 E3 F3 D4 F4 E5 E6 D5 F5".split():
            if c not in ("D4", "F4"):
                ring(fr, c, GREEN)
    x, y = fly(t, 1.5, xy("E4"), xy("E2"), 0.6)
    cop(fr, "Alex", x, y)
    cop_cards(fr, t, 0, 2.6)
    if t > 3.3:
        ring(fr, "D2")
    mark(fr, "D2", True, ease((t - 3.7) / 0.3))
    pill(fr, "A Robber was here!", RED_, 190, 148, ease((t - 4.0) / 0.3), 16, ink=WHITE)
    pill(fr, "Up to 2 cells", GREEN, xy("E4")[0] + 110, 152, window(t, 0.4, 1.6), 14, ink=WHITE)
    Glide(("Alex", NAMES["Alex"]), (W + 60, 330), [(1.4, (xy("E2")[0] + 4, xy("E2")[1] + 6)), (2.6, (462, 316)), (3.4, (xy("D2")[0] + 4, xy("D2")[1] - 8))], (-140, 60), 4.6).draw(fr, t)
    fr.caption("Cops: move, then act", "Investigate a cell next to you to see which Robbers visited it.")
    return fr


def slide5(t):
    fr = Frame()
    board(fr)
    stash(fr, "B2", 1)
    cop(fr, "Maya", *xy("F4"))
    cop(fr, "Leo", *xy("D4"))
    mark(fr, "D2", True)
    x, y = fly(t, 0.8, xy("E2"), xy("F3"), 0.6)
    cop(fr, "Alex", x, y)
    cop_cards(fr, t, 1, 1.9)
    if t > 2.7:
        ring(fr, "F2", RED_, 5)
    if t > 3.2:
        rx, ry = xy("F2")
        robber(fr, rx, ry, 40 * back((t - 3.2) / 0.3))
    popup(fr, "Officer Inkwell arrested", "the Tomato Tornado!", ease((t - 3.7) / 0.3), x=40, y=244, w=340, col=(28, 58, 94))
    Glide(("Alex", NAMES["Alex"]), (W + 60, 330), [(0.7, (xy("F3")[0] + 4, xy("F3")[1] + 6)), (1.9, (564, 316)), (2.8, (xy("F2")[0] + 4, xy("F2")[1] + 4))], (W + 60, 60), 4.2).draw(fr, t)
    fr.caption("Or try a Bust", "If a Robber is on the cell you pick, they're arrested!")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, YELLOW, 20, 14, 600, 340, dark=0.25)
    for x, col, name in ((170, (42, 24, 16), "Robbers win"), (470, (13, 27, 61), "Cops win")):
        fr.rrect(x - 138, 28, 276, 312, 16, col, outline=GOLD, width=2)
        fr.text(x, 56, name, font("Black", 24), GOLD)
    for i in range(4):
        k = ease((t - 0.3 - 0.4 * i) / 0.3)
        if k > 0.05:
            cx, cy = 118 + 104 * (i % 2), 124 + 96 * (i // 2)
            card(fr, A("stash_red"), cx, cy, 84, scale=back(k), r=8)
            fr.ellipse(cx + 38, cy - 36, 14, 14, WHITE)
            fr.text(cx + 38, cy - 36, str(i + 1), font("Black", 17), INK)
    if t > 2.0:
        fr.text(170, 290, "Any one Robber", font("Black", 18), WHITE)
        fr.text(170, 314, "hits all 4 stashes", font("Black", 18), WHITE)
    k = ease((t - 2.5) / 0.3)
    if k > 0.05:
        card(fr, A("action_bust"), 470, 126, 100, scale=back(k), r=8)
        fr.text(470, 194, "Every Robber is busted", font("Black", 18), WHITE)
    if t > 3.4:
        fr.text(470, 222, "or", font("Bold", 16), SUBTEXT)
        n = max(0, 3 - int((t - 3.6) / 0.45)) if t > 3.6 else 3
        fr.ellipse(470, 262, 25, 25, WHITE, outline=RED_ if n == 0 else GOLD, width=4)
        fr.text(470, 262, str(n), font("Black", 24), RED_ if n == 0 else INK)
        fr.text(470, 312, "Turns run out", font("Black", 18), WHITE)
    fr.caption("Who wins?", "You get 30, 35 or 40 turns, depending on the number of players.")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.2), (slide3, 5.8), (slide4, 5.4), (slide5, 5.4), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("cops_and_robbers", SLIDES)
