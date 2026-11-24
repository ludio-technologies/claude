#!/usr/bin/env python3
"""Quick Rules carousel for Squarefall. The live game's clue prompts pair the OUTER words of each side:
top of A + top of B, bottom of C + D, left of A + C, right of B + D. Round 1 (cards 5, 9, 4, 3):
KNIGHT dragon/castle, ISLAND volcano/turtle, FLUFFY cloud/pillow, ILLUSION mirror/magic. The team leaves
CASTLE turned, so 3 of 4. Round 2 (cards 12, 26, 13, 18) is solved."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
SQ = BASE + "images/squarefall/"
CARD = lambda n, r=0: art(SQ + f"cards/card_{n:03d}_r{r}.png", 260)
CTRL = [art(SQ + f"cards/ctrl_{c}.png", 200) for c in ("rotateCW", "rotateCCW", "swap", "endRound")]
WALL = art(BASE + "yellow_background_gxts9c.jpg", 700)
R1 = dict(A=5, B=9, C=4, D=3)
R2 = dict(A=12, B=26, C=13, D=18)
CL1 = dict(top="KNIGHT", bottom="ISLAND", left="FLUFFY", right="ILLUSION")
CL2 = dict(top="TEETH", bottom="COOKING", left="BONES", right="VISION")
SZ, X0, Y0, OFF = 116, 258, 184, 61
POS = dict(A=(X0 - OFF, Y0 - OFF), B=(X0 + OFF, Y0 - OFF), C=(X0 - OFF, Y0 + OFF), D=(X0 + OFF, Y0 + OFF))
CPOS = dict(top=(X0, 36), bottom=(X0, 331), left=(78, Y0), right=(443, Y0))
KX = lambda i: (568, 66 + 78 * i)
GREEN_, BLUE_, RED_ = (106, 170, 100), (106, 166, 209), (217, 122, 122)
BROWN = (110, 70, 36)


def ring(fr, x, y, col):
    if col:
        fr.rrect(x - SZ / 2 - 2, y - SZ / 2 - 2, SZ + 4, SZ + 4, 7, None, outline=col, width=7)


def turned(fr, im, x, y, rot, scale=1.0):
    """card() leaves an unrotated shadow behind, so paste turning cards directly."""
    th = thumb(im, round(SZ * scale), round(SZ * scale), 4).rotate(-rot, expand=True, resample=Image.BICUBIC)
    fr.im.paste(th, (S(x) - th.width // 2, S(y) - th.height // 2), th)


def grid4(fr, st, glow=None):
    for p, (n, r) in st.items():
        card(fr, CARD(n, r), *POS[p], SZ, r=4)
    for p in st:
        ring(fr, *POS[p], (glow or {}).get(p))


def clues(fr, cl, ks=None):
    for e, s in cl.items():
        k = 1 if ks is None else ks.get(e, 0)
        if k > 0.02:
            pill(fr, s, (255, 250, 238), *CPOS[e], k, 19, ink=BROWN, outline=BROWN)


def edge(fr, e, col=RED):
    """Box the two words this side's clue has to link."""
    pair = dict(top="AB", bottom="CD", left="AC", right="BD")[e]
    dx, dy = dict(top=(0, -39), bottom=(0, 39), left=(-30, 0), right=(30, 0))[e]
    w, h = (90, 28) if dx == 0 else (60, 24)
    for p in pair:
        fr.rrect(POS[p][0] + dx - w / 2, POS[p][1] + dy - h / 2, w, h, 8, None, outline=col, width=3)


def controls(fr, on=None):
    for i, im in enumerate(CTRL):
        card(fr, im, *KX(i), 64, glow=RED if on == i else None)


def base(fr):
    table(fr, WALL, h=340, dark=0.06)


def slide1(t):
    fr = Frame()
    base(fr)
    for i, p in enumerate("ABCD"):
        card(fr, CARD(R1[p]), *POS[p], SZ, scale=back((t - 0.15 * i) / 0.35), r=4)
    if t > 1.2:
        edge(fr, "top")
    typed(fr, "Connect DRAGON and CASTLE", "KNIGHT", t, 2.2, x=384, y=70, w=226, cps=7)
    pill(fr, "KNIGHT", (255, 250, 238), *CPOS["top"], (t - 3.5) / 0.3, 19, ink=BROWN, outline=BROWN)
    pill(fr, "Sam is the Guide", NAMES["Sam"], 497, 40, ease((t - 0.3) / 0.3), 17, ink=WHITE)
    pill(fr, "One word only!", WHITE, 497, 200, ease((t - 4.0) / 0.3), 17)
    fr.caption("The Guide links two words", "Write a one-word clue that fits both words on that side.")
    return fr


def slide2(t):
    fr = Frame()
    base(fr)
    grid4(fr, {p: (n, 0) for p, n in R1.items()})
    order = ["bottom", "left", "right"]
    ks = {"top": 1.0}
    for i, e in enumerate(order):
        ks[e] = (t - 1.1 - 1.4 * i) / 0.3
    clues(fr, CL1, ks)
    cur = min(2, int((t - 0.4) / 1.4)) if t > 0.4 else -1
    if cur >= 0 and t < 5.0:
        edge(fr, order[cur])
    words = ["VOLCANO + TURTLE", "CLOUD + PILLOW", "MIRROR + MAGIC"]
    if cur >= 0 and t < 5.0:
        pill(fr, words[cur], GOLD, 536, 120, ease((t - 0.4 - 1.4 * cur) / 0.25), 14)
    pill(fr, "4 clues done!", GOLD, 536, 120, ease((t - 5.0) / 0.3), 18)
    fr.caption("One clue for each side", "No rhymes, translations, or any of the words on the cards.")
    return fr


SHUF = dict(A=(5, 1), B=(3, 0), C=(4, 0), D=(9, 1))     # position: (card, quarter turns clockwise)


def slide3(t):
    """The cards are shuffled and turned; the clues stay put."""
    fr = Frame()
    base(fr)
    clues(fr, CL1)
    home = {n: p for p, n in R1.items()}
    k0 = 1.4
    for p, (n, r) in SHUF.items():
        a, b = POS[home[n]], POS[p]
        if t < k0:
            card(fr, CARD(n), *a, SZ, r=4)
        elif t < k0 + 1.5:
            k = ease((t - k0) / 1.5)
            mid = (X0, Y0)
            x, y = (lerp(a[0], mid[0], k * 2), lerp(a[1], mid[1], k * 2)) if k < 0.5 else (lerp(mid[0], b[0], k * 2 - 1), lerp(mid[1], b[1], k * 2 - 1))
            z = 1 - 0.25 * math.sin(math.pi * k)
            im = CARD(n, r if k > 0.5 else 0)
            turned(fr, im, x, y, 90 * r * (k if k < 0.5 else k - 1), z)
        else:
            card(fr, CARD(n, r), *b, SZ, r=4)
    pill(fr, "Shuffled!", GOLD, 540, 74, ease((t - k0 - 1.4) / 0.3), 19)
    pill(fr, "Some turned!", GOLD, 540, 122, ease((t - k0 - 2.0) / 0.3), 19)
    pill(fr, "Clues stay put", WHITE, 540, 246, ease((t - k0 - 2.6) / 0.3), 17)
    fr.caption("Then the cards get mixed up", "Everyone but the Guide works together to rebuild the grid.")
    return fr


def slide4(t):
    """Rotate A back, then swap B and D."""
    fr = Frame()
    base(fr)
    c1, p1, c2, p2, p3 = 0.9, 1.9, 3.4, 4.3, 5.1
    clues(fr, CL1)
    sw = p3 + 0.2
    for p, (n, r) in SHUF.items():
        x, y = POS[p]
        g, rot, rr = None, 0, r
        if p == "A" and t >= p1 + 0.1:
            k = ease((t - p1 - 0.1) / 0.5)
            rot, rr = (-90 * k, 1) if k < 0.5 else (90 * (1 - k), 0)
            g = RED if t < p1 + 1.2 else None
        if p in "BD":
            x, y = fly(t, sw, POS[p], POS["D" if p == "B" else "B"], 0.6)
            g = RED if (p == "B" and p2 <= t < sw + .9) or (p == "D" and p3 <= t < sw + .9) else None
        if rot:
            turned(fr, CARD(n, rr), x, y, rot)
        else:
            card(fr, CARD(n, rr), x, y, SZ, r=4)
            ring(fr, x, y, g)
    on = 1 if c1 <= t < p1 + 0.6 else 2 if c2 <= t < sw + 0.5 else None
    controls(fr, on)
    a = lambda i: (KX(i)[0] + 6, KX(i)[1] + 10)
    c = lambda p: (POS[p][0] + 4, POS[p][1] + 4)
    Glide(("Priya", NAMES["Priya"]), (W + 60, 250), [(c1, a(1)), (p1, c("A"))], (W + 60, 60), 2.9).draw(fr, t)
    Glide(("Alex", NAMES["Alex"]), (W + 60, 330), [(c2, a(2)), (p2, c("B")), (p3, c("D"))], (W + 60, 330), 6.3).draw(fr, t)
    fr.caption("Rotate and swap the cards", "Tap a control, then the card. Match the clues on every side.")
    return fr


BUILT = dict(A=(5, 0), B=(9, 1), C=(4, 0), D=(3, 0))


def legend(fr):
    items = [("Correct", GREEN_), ("Right spot, wrong turn", BLUE_), ("Wrong spot", RED_)]
    f = font("Black", 16)
    ws = [fr.textw(s, f) + 28 for s, _ in items]
    x = 320 - (sum(ws) + 20) / 2
    for (s, c), w in zip(items, ws):
        fr.rrect(x, CAP_Y + 54, w, 32, 16, c)
        fr.text(x + w / 2, CAP_Y + 70, s, f, INK)
        x += w + 10


def slide5(t):
    fr = Frame()
    base(fr)
    clk, rev = 1.2, 3.0
    cols = dict(A=GREEN_, B=BLUE_, C=GREEN_, D=GREEN_)
    grid4(fr, BUILT, {p: c for i, (p, c) in enumerate(cols.items()) if t > rev + 0.5 * i})
    clues(fr, CL1)
    controls(fr, 3 if clk <= t < rev else None)
    Glide(("Priya", NAMES["Priya"]), (W + 60, 200), [(clk, (KX(3)[0] + 6, KX(3)[1] + 8))], (W + 60, 250), rev).draw(fr, t)
    Glide(("Alex", NAMES["Alex"]), (-140, 340), [(2.1, (KX(3)[0] - 16, KX(3)[1] - 2))], (-140, 340), rev + 0.6).draw(fr, t)
    pill(fr, "3 of 4 correct", BLUE_, 458, 290, ease((t - rev - 2.3) / 0.3), 17, ink=INK)
    fr.text(320, CAP_Y + 22, "Hit END ROUND when you're ready", font("Black", 30), WHITE)
    legend(fr)
    return fr


def slide6(t):
    fr = Frame()
    base(fr)
    grid4(fr, {p: (n, 0) for p, n in R2.items()}, {p: GREEN_ for i, p in enumerate("ABCD") if t > 0.9 + 0.5 * i})
    clues(fr, CL2)
    confetti(fr, t, 3.0, x=500, w=118)
    pill(fr, "All 4 green!", GREEN_, 558, 110, ease((t - 2.7) / 0.3), 17, ink=INK)
    pill(fr, "Grid solved! +1", GOLD, 552, 230, ease((t - 3.3) / 0.3), 17)
    fr.caption("Solve the whole grid for a point", "Keep playing as long as you like. How many grids can you solve?")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 6.2), (slide3, 5.6), (slide4, 7.0), (slide5, 6.4), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("squarefall", SLIDES)
