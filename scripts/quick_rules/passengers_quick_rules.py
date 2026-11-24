#!/usr/bin/env python3
"""Quick Rules carousel for Passengers (scoring follows the live game: the Soul bonus needs matching colors)."""
from tricks_kit import *

D = BASE + "images/passengers/"
A = lambda n: art(D + n + ".png")
P = {"RS1": "Red_Soul_1", "RS2": "Red_Soul_2", "GS1": "Green_Soul_1", "GS2": "Green_Soul_2", "BS1": "Blue_Soul_1",
     "RD1": "Red_Demon_1", "GD1": "Green_Demon_1", "BD1": "Blue_Demon_1", "Y": "Yaesther"}
WALL = art(BASE + "images/passengers/boat_wallpaper.jpg")
BACK = A("Passengers_-_cardback_50x75")
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
SX = seat_x(6)
SOUL, DEMON, YAE = (127, 0, 255), (30, 150, 60), (204, 112, 0)
# round 1 boats in the live game: (gift art, voices)
RAVEN = [("2_Hamsa_Hand", 1), ("3_Lantern", 2), ("6_Scroll", 2), ("0_Canteen", 3)]
WOLF = [("1_Chromatis", 2), ("7_Mask", 2), ("8_Seer_Paw", 1), ("9_Master_Coin", 2)]


def base(fr, h=230):
    table(fr, WALL, dark=0.45, h=h)


def row(fr, vals=None, active=None, **kw):
    seats(fr, [(w, vals[i] if vals else "") for i, w in enumerate(WHO)], active=active, h=kw.pop("h", 70), **kw)


def voices(fr, x, y, n):
    for j in range(n):
        fr.ellipse(x - 8 * (n - 1) + 16 * j, y, 6, 6, (170, 90, 255), outline=WHITE, width=1)


def slide1(t):
    fr = Frame()
    base(fr)
    row(fr)
    roles = ["GS1", "RD1", "RS1", "Y", "BS1", "GD1"]
    for i, r in enumerate(roles):
        sq, front = flip_at(t, 0.5 + 0.18 * i, 0.4)
        late = t > 2.2 and front
        c = SOUL if "S" in r else DEMON if "D" in r else YAE
        card(fr, A(P[r]) if front else BACK, SX[i], 96, 80, flip=sq, glow=c if late else None)
        s = "Soul" if "S" in r else "Demon" if "D" in r else "Yaesther"
        pill(fr, s, c, SX[i], 184, (t - 2.2) / 0.25, 15, ink=WHITE)
    pill(fr, "The Demons know each other", DEMON, 320, 222, (t - 3.2) / 0.25, 16, ink=WHITE)
    cap(fr, "Souls, Demons, and the Yaesther", "Secret teams. Get your kind into the Afterlands to win!")
    return fr


def boats(fr, taken, glow=None):
    for r, (nm, boat) in enumerate((("Raven", RAVEN), ("Wolf", WOLF))):
        y = 64 + 116 * r
        fr.rrect(30, y - 44, 580, 90, 12, mix((20, 24, 40), WHITE, 0.06), outline=mix((20, 24, 40), WHITE, 0.3), width=2)
        fr.text(72, y + 4, nm, font("Black", 18), WHITE)
        for j, (g, v) in enumerate(boat):
            x = 170 + 118 * j
            if (r, j) in taken:
                continue
            card(fr, A(g), x - 14, y + 1, 54, glow=GOLD if glow == (r, j) else None)
            voices(fr, x + 46, y + 1, v)


def slide2(t):
    fr = Frame()
    base(fr)
    row(fr, vals=["2 Voices" if t > 2.4 else "", "", "", "", "", ""], active=0)
    sp = (170 + 118, 65)
    boats(fr, {(0, 1)} if t > 1.6 else set(), glow=(0, 1) if 0.8 < t <= 1.6 else None)
    if 1.6 < t < 2.3:
        card(fr, A("3_Lantern"), *fly(t, 1.6, (sp[0] - 14, 65), (SX[0], 285), 0.6), 54)
    if t >= 2.8:
        card(fr, BACK, *fly(t, 2.8, (SX[0], 300), (sp[0] - 14, 65), 0.6), 54)
    if t >= 3.5:
        pill(fr, "Sam", NAMES["Sam"], sp[0] + 46, 65, (t - 3.5) / 0.25, 13, ink=WHITE)
    pill(fr, "Sam takes the Lantern and 2 Voices", GOLD, 320, 123, window(t, 1.7, 2.9), 15)
    pill(fr, "Then hides a Passenger there", WHITE, 320, 123, (t - 3.0) / 0.25, 15)
    cap(fr, "Pick a spot in either boat", "Take its Gift and Voices, then leave a Passenger face-down.")
    return fr


ORDER = [("0_Canteen", 1), ("1_Chromatis", 2), ("2_Hamsa_Hand", 3), ("3_Lantern", 0), ("7_Mask", 4), ("8_Seer_Paw", 5)]


def slide3(t):
    fr = Frame()
    base(fr)
    cur = min(5, int((t - 0.3) / 0.75)) if t > 0.3 else 0
    row(fr, active=ORDER[cur][1])
    for i, (g, w) in enumerate(ORDER):
        x = 72 + 99 * i
        card(fr, A(g), x, 116 - (8 if i == cur else 0), 92, glow=GOLD if i == cur else None, dim=0.45 if i != cur else 0)
        pill(fr, WHO[w], NAMES[WHO[w]], x, 206, 1, 14, ink=WHITE)
    cap(fr, "Gifts go off, lowest first", "Peek, flip and mask cards to work out who hid what.")
    return fr


V = [2.5, 3, 2, 1, 2, 1]                      # Sam also holds the Master Coin (+0.5)
PICK = "RRWWWR"
R_, W_ = sum(v for v, p in zip(V, PICK) if p == "R"), sum(v for v, p in zip(V, PICK) if p == "W")
assert (R_, W_) == (6.5, 5)


def slide4(t):
    fr = Frame()
    base(fr)
    show = [f"{v:g}" for v in V]
    row(fr, vals=show, h=100)
    for i in range(6):
        if t > 0.8 + 0.3 * i:
            c = (70, 90, 160) if PICK[i] == "R" else (150, 100, 60)
            pill(fr, "Raven" if PICK[i] == "R" else "Wolf", c, SX[i], 345, (t - 0.8 - 0.3 * i) / 0.25, 13, ink=WHITE)
    done = t > 3.2
    if done:
        fr.ellipse(190, 96, 66, 66, GOLD)
    fr.paste(A("Raven_vote"), 190, 96, w=122, center=True)
    fr.paste(A("Wolf_vote"), 450, 96, w=122, center=True)
    if done:
        pill(fr, f"{R_:g} Voices", GOLD, 190, 186, (t - 3.2) / 0.25, 18)
        pill(fr, f"{W_:g} Voices", WHITE, 450, 186, (t - 3.2) / 0.25, 18)
    fr.paste(A("MasterCoin"), 70, 58, w=58, center=True)
    fr.text(70, 100, "Sam: +0.5", font("Bold", 15), WHITE)
    pill(fr, "The Raven boat sails to the Afterlands!", GOLD, 320, 224, (t - 3.9) / 0.25, 16)
    cap(fr, "Vote for a boat", "Your Voices are your votes. The Master Coin adds half a Voice.")
    return fr


AFTER = [["RS1", "RS2", None, "RD1"], [None, "GD1", "GS1", "Y"], ["BD1", None, "GS2", "BS1"]]


def score(g):
    """As the live game scores it."""
    cells = [c for r in g for c in r if c]
    is_s, is_d = (lambda c: c == "Y" or c[1] == "S"), (lambda c: c == "Y" or c[1] == "D")
    col = lambda c: "" if c == "Y" else c[0]
    souls, demons = sum(map(is_s, cells)), sum(map(is_d, cells))
    sb = 0
    for r in g:
        m = max([sum(1 for c in r if c and c != "Y" and c[1] == "S" and c[0] == k) for k in "RGB"])
        sb += m - 1 if m > 1 else 0
    pairs = []
    for ln in [[(r, c) for c in range(4)] for r in range(3)] + [[(r, c) for r in range(3)] for c in range(4)]:
        full = [p for p in ln if g[p[0]][p[1]]]
        for a, b in zip(full, full[1:]):
            x, y = g[a[0]][a[1]], g[b[0]][b[1]]
            if col(x) and col(x) == col(y) and not (is_s(x) and is_s(y)) and not (is_d(x) and is_d(y)):
                pairs.append((a, b))
    return souls, sb, demons, pairs


SS_, SB, DD, PAIRS = score(AFTER)
assert (SS_, SB, DD, len(PAIRS)) == (6, 1, 4, 2) and sum(1 for r in AFTER for c in r if c) == 9


def gx(r, c):
    return 78 + 84 * c, 70 + 102 * r


def afterlands(fr, glow=None, gc=GOLD):
    for r in range(3):
        for c in range(4):
            x, y = gx(r, c)
            if AFTER[r][c]:
                card(fr, A(P[AFTER[r][c]]), x, y, 62, glow=gc if glow and (r, c) in glow else None,
                     dim=0.5 if glow is not None and (r, c) not in glow else 0)
            else:
                fr.rrect(x - 31, y - 46, 62, 92, 7, None, outline=mix(BG, WHITE, 0.25), width=1)


def slide5(t):
    fr = Frame()
    base(fr, h=340)
    souls = {(r, c) for r in range(3) for c in range(4) if AFTER[r][c] and (AFTER[r][c] == "Y" or AFTER[r][c][1] == "S")}
    g = None if t < 0.8 else {(0, 0), (0, 1)} if t > 2.6 else souls
    afterlands(fr, g, SOUL if t <= 2.6 else GOLD)
    pill(fr, "Souls", SOUL, 490, 56, 1, 20, ink=WHITE)
    pill(fr, "6 Souls: +6", WHITE, 490, 116, (t - 1.0) / 0.25, 18)
    pill(fr, "2 Reds in one boat: +1", GOLD, 490, 166, (t - 2.8) / 0.25, 16)
    if t > 3.8:
        fr.text(490, 252, "7", font("Black", 72), WHITE)
    cap(fr, "Souls want matching colors", "1 point per Soul, plus a bonus for same-color Souls in a boat.")
    return fr


def slide6(t):
    fr = Frame()
    base(fr, h=340)
    confetti(fr, t, 5.0, w=370)
    dem = {(r, c) for r in range(3) for c in range(4) if AFTER[r][c] and (AFTER[r][c] == "Y" or AFTER[r][c][1] == "D")}
    pr = {p for q in PAIRS for p in q}
    afterlands(fr, None if t < 0.8 or t > 4.2 else pr if t > 2.4 else dem, DEMON if t <= 2.4 else GOLD)
    if t < 4.2:
        pill(fr, "Demons", DEMON, 490, 56, 1, 20, ink=WHITE)
        pill(fr, "4 Demons: +4", WHITE, 490, 116, (t - 1.0) / 0.25, 18)
        pill(fr, "2 next to a matching Soul: +2", GOLD, 490, 166, (t - 2.6) / 0.25, 14)
        if t > 3.2:
            fr.text(490, 252, "6", font("Black", 72), WHITE)
        pill(fr, "The Yaesther counts as both", YAE, 490, 318, (t - 1.4) / 0.25, 14, ink=WHITE)
    else:
        for i, (s, v, c) in enumerate((("Souls", "7", SOUL), ("Yaesther", "6.5", YAE), ("Demons", "6", DEMON))):
            y = 78 + 92 * i
            fr.rrect(396, y - 36, 200, 72, 14, PANEL, outline=GOLD if i == 0 and t > 4.8 else None, width=3)
            pill(fr, s, c, 462, y, 1, 18, ink=WHITE)
            fr.text(554, y, v, font("Black", 34), GOLD if i == 0 and t > 4.8 else WHITE)
        if t > 4.8:
            crown(fr, 600, 46, 30)
    assert SS_ + SB == 7 > 6.5 > DD + len(PAIRS) == 6
    cap(fr, "Demons hunt matching Souls", "The Yaesther's score is fixed. The top team after 3 boats wins!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.0), (slide3, 5.4), (slide4, 5.4), (slide5, 5.4), (slide6, 6.4)]
if __name__ == "__main__":
    kit_cli("passengers", SLIDES)
