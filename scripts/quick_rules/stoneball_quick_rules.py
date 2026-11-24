#!/usr/bin/env python3
"""Quick Rules carousel for Stoneball."""
from tricks_kit import *

B = BASE + "images/stoneball/"
IM = {k: art(B + v + ".png", 220) for k, v in dict(c5="hc_5", c10="hc_10", c20="hc_20", m1="marsh_1", m5="marsh_5", mug="mug", heal="first_aid",
                                                  full="full_health", queen="snow_queen", stone="stoneball", snow="snowball").items()}
BACK = art(B + "snowman.jpg", 220)
WALL = art(BASE + "snow_forest_ztscso.jpg", 640)
HEALTHY, ONCE, TWICE, OUT = (0, 163, 108), (255, 165, 0), (210, 43, 43), (12, 12, 14)
POS = {"Sam": (125, 88), "Priya": (515, 88), "Maya": (125, 284), "Alex": (515, 284)}
NW, NH = 176, 112
SKY = (40, 92, 130)


def node(fr, who, img=None, health=HEALTHY, queen=False, dim=False, note=None, glow=None, k=1.0, hot=False):
    x, y = POS[who]
    fr.rrect(x - NW / 2, y - NH / 2, NW, NH, 14, mix(PANEL, SKY, 0.5) if dim else PANEL, outline=GOLD if hot else None, width=4)
    fr.rrect(x - NW / 2 + 10, y - NH / 2 + 12, 82, 28, 14, health)
    fr.text(x - NW / 2 + 51, y - NH / 2 + 26, who, font("Black", 16), INK if health == ONCE else WHITE)
    if queen:
        fr.text(x - NW / 2 + 51, y + 4, "Snow", font("Bold", 14), (170, 225, 255))
        fr.text(x - NW / 2 + 51, y + 21, "Queen", font("Bold", 14), (170, 225, 255))
    if note:
        fr.text(x - NW / 2 + 51, y + 32, note, fit(fr, note, "Bold", 14, 84), WHITE)
    if img is not None:
        card(fr, img, x + 44, y, 64, 84, scale=k, dim=0.5 if dim else 0, glow=glow)


ENDS = {("Sam", "Priya"): ((219, 74), (421, 74)), ("Alex", "Priya"): ((548, 222), (548, 150)), ("Priya", "Maya"): ((421, 118), (219, 254)),
        ("Priya", "Alex"): ((482, 150), (482, 222)), ("Maya", "Sam"): ((125, 222), (125, 150))}


def aim(fr, a, b, k, col=WHITE):
    if k <= 0:
        return
    (x0, y0), (x1, y1) = ENDS[(a, b)]
    k = ease(k)
    x1, y1 = lerp(x0, x1, k), lerp(y0, y1, k)
    ang = math.atan2(y1 - y0, x1 - x0) if k > 0.02 else 0
    fr.d.line([S(x0), S(y0), S(x1), S(y1)], fill=col, width=S(6))
    pts = [(x1 + 15 * math.cos(ang + d) * r, y1 + 15 * math.sin(ang + d) * r) for d, r in ((0, 0.5), (2.5, 1.1), (-2.5, 1.1))]
    fr.d.polygon([(S(px), S(py)) for px, py in pts], fill=col)


def bg(fr):
    table(fr, color=SKY, h=346)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=250, dark=0.35)
    items = ["c5", "c20", "c5", "mug", "queen", "m5", "c10", "mug", "heal"]
    for i, k in enumerate(items):
        x, y = 62 + 64.5 * i, 110
        s = back((t - 0.12 * i) / 0.35)
        tk = {1: (2.4, 1), 3: (3.2, 3), 5: (4.0, 1)}.get(i)
        if tk and t > tk[0]:
            x, y = fly(t, tk[0], (x, y), (20 + 152.5 * tk[1] + 71, 320), 0.6)
            s = 1 - 0.8 * ease((t - tk[0]) / 0.6)
            if t > tk[0] + 0.6:
                continue
        card(fr, IM[k], x, y, 58, scale=s)
    pill(fr, "9 items to fight over each round", WHITE, 320, 222, window(t, 0.8, 99), 16)
    pr = 25 if t > 4.6 else 20 if t > 3.0 else 0
    seats(fr, [("Sam", "Hit!"), ("Priya", pr, "points"), ("Alex", "Ran away"), ("Maya", 4 if t > 3.8 else 0, "points")], y=272, h=86)
    cap(fr, "Win items, make hot chocolate", "Players left standing after each fight take turns claiming them.")
    return fr


def slide2(t):
    fr = Frame()
    bg(fr)
    for i, w in enumerate(POS):
        t0 = 1.6 + 0.25 * i
        node(fr, w, BACK if t > t0 else None, k=back((t - t0) / 0.35))
    if t < 1.7:
        for j, (k, s) in enumerate((("snow", "Harmless"), ("stone", "Injures!"))):
            card(fr, IM[k], 270 + 100 * j, 176, 82, scale=back((t - 0.2 * j) / 0.3), glow=GOLD if k == "stone" and t > 1.0 else None)
            pill(fr, s, GREEN if j == 0 else RED, 270 + 100 * j, 252, ease((t - 0.3 - 0.2 * j) / 0.3), 15, ink=INK if j == 0 else WHITE)
    for a, b in (("Sam", "Priya"), ("Priya", "Maya"), ("Alex", "Priya"), ("Maya", "Sam")):
        aim(fr, a, b, (t - 3.3) / 0.7)
    pill(fr, "Everyone aims at once!", GOLD, 320, 34, window(t, 3.2, 99), 16)
    cap(fr, "Load a throw, then aim", "Secretly pick a snowball or stoneball, then choose a target.")
    return fr


def slide3(t):
    fr = Frame()
    bg(fr)
    for w in POS:
        node(fr, w, BACK, queen=w == "Maya", hot=w == "Maya" and t < 3.2 or w == "Priya" and t >= 3.2)
    for a, b in (("Sam", "Priya"), ("Alex", "Priya"), ("Maya", "Sam")):
        aim(fr, a, b, 1)
    if t < 2.8:
        aim(fr, "Priya", "Maya", 1, RED if t > 0.8 else WHITE)
    aim(fr, "Priya", "Alex", (t - 3.8) / 0.6, GOLD)
    pill(fr, "Don't aim at me!", (170, 225, 255), 320, 240, window(t, 1.2, 3.0), 17, ink=INK)
    pill(fr, "Priya, change your target!", GOLD, 320, 186, window(t, 2.9, 99), 17)
    Glide(MAYA, (-140, 300), [(2.4, (520, 96))], (-140, 320), 3.6).draw(fr, t)
    cap(fr, "The Snow Queen can redirect", "Each round, the Snow Queen can make one attacker aim elsewhere.")
    return fr


def slide4(t):
    fr = Frame()
    bg(fr)
    ran = t > 1.6
    rev = t > 3.2
    hit = t > 4.3
    sq, front = flip_at(t, 3.2, 0.4)
    votes = {"Sam": "BRING IT ON", "Priya": "Run Away!", "Maya": "BRING IT ON", "Alex": "BRING IT ON"}
    for i, w in enumerate(POS):
        img = BACK
        if w == "Priya" and rev and front:
            img = IM["snow"]
        if w == "Maya" and rev and front:
            img = IM["stone"]
        node(fr, w, img, dim=w == "Priya" and ran, note=votes[w] if ran and not (w == "Maya") else None, health=ONCE if w == "Sam" and hit else HEALTHY)
        if w == "Maya" and ran:
            fr.text(POS[w][0] - NW / 2 + 51, POS[w][1] + 32, votes[w], fit(fr, votes[w], "Bold", 14, 84), WHITE)
    gone = ran and not rev
    for a, b in (("Sam", "Priya"), ("Alex", "Priya")):
        if not rev:
            aim(fr, a, b, 1, mix(SKY, WHITE, 0.4) if ran else WHITE)
    for a, b, im in (("Priya", "Alex", "snow"), ("Maya", "Sam", "stone")):
        aim(fr, a, b, 1)
        if 3.8 < t < 4.3:
            (x0, y0), (x1, y1) = ENDS[(a, b)]
            x, y = fly(t, 3.8, (x0, y0), (x1, y1), 0.5)
            card(fr, IM[im], x, y, 34, r=17, h=34)
    if 0.2 < t < 1.6:
        vote(fr, "Stay in the fight?", ["BRING IT ON", "Run Away!"], k=ease((t - 0.2) / 0.3), x=220, y=100, w=200,
             colors={0: (30, 130, 80), 1: (170, 50, 50)})
    pill(fr, "Aimed at Priya: not thrown", WHITE, 320, 34, window(t, 1.9, 3.3), 15)
    pill(fr, "Sam is hit: no items", RED, 320, 146, ease((t - 4.4) / 0.3), 17)
    pill(fr, "Snowball: Alex is safe", GREEN, 320, 226, ease((t - 4.9) / 0.3), 16, ink=INK)
    cap(fr, "Stay in the fight, or run?", "Runners are safe but get no items. Stay and dodge the stones!")
    return fr


def slide5(t):
    fr = Frame()
    bg(fr)
    steps = [(0.2, HEALTHY, "Healthy", "40"), (1.3, ONCE, "Hit once", "40"), (2.4, TWICE, "Hit twice", "40"), (3.5, OUT, "Passed out!", "20")]
    for i, (t0, c, s, pts) in enumerate(steps):
        x = 98 + 148 * i
        if t < t0:
            continue
        z = back((t - t0) / 0.35)
        fr.rrect(x - 66 * z, 170 - 76 * z, 132 * z, 152 * z, 14, PANEL, outline=c if c != OUT else WHITE, width=3)
        if z < 0.9:
            continue
        fr.rrect(x - 48, 112, 96, 32, 16, c)
        fr.text(x, 128, "Sam", font("Black", 18), INK if c == ONCE else WHITE)
        fr.text(x, 178, pts, font("Black", 40), RED if i == 3 else WHITE)
        fr.text(x, 222, s, font("Bold", 16), WHITE)
        if i:
            card(fr, IM["stone"], x - 74, 66, 44, scale=back((t - t0) / 0.3))
    pill(fr, "Half your points!", RED, 98 + 148 * 3, 272, ease((t - 4.1) / 0.3), 16)
    pill(fr, "Then back to Healthy", HEALTHY, 98 + 148 * 2.8, 316, ease((t - 4.8) / 0.3), 16)
    card(fr, IM["heal"], 90, 296, 54, scale=back((t - 2.9) / 0.3))
    card(fr, IM["full"], 154, 296, 54, scale=back((t - 3.1) / 0.3))
    pill(fr, "Healing items", WHITE, 262, 296, ease((t - 3.2) / 0.3), 15)
    cap(fr, "Three stoneballs knock you out", "Your name's color shows how hurt you are.")
    return fr


def slide6(t):
    fr = Frame()
    bg(fr)
    assert 4 + 8 + 18 == 30
    for i, v in enumerate((4, 8, 18)):
        x, t0 = 80 + 96 * i, 0.3 + 0.7 * i
        card(fr, IM["mug"], x, 106, 78, scale=back((t - t0) / 0.3))
        pill(fr, f"+{v}", GOLD, x, 182, ease((t - t0 - 0.3) / 0.3), 18)
    pill(fr, "3 mugs = 30 points", GOLD, 176, 232, ease((t - 2.4) / 0.3), 18)
    for i, k in enumerate(("m1", "m5", "m1")):
        card(fr, IM[k], 384 + 82 * i, 106, 70, scale=back((t - 2.9 - 0.25 * i) / 0.3))
    pill(fr, "Most marshmallow cards: +40", WHITE, 466, 182, ease((t - 3.8) / 0.3), 16)
    fr.text(466, 222, "(if nobody ties you)", font("Bold", 15), (215, 230, 240)) if t > 3.9 else None
    k = window(t, 4.6, 5.8)
    seats(fr, [("Sam", 96), ("Priya", 92 if t < 4.8 else 132), ("Alex", 85), ("Maya", 104)], y=262, h=90, gold=(1,) if t > 5.8 else (),
          badges={1: ("+40", GREEN, k)} if k else None, x0=30, w=580)
    cap(fr, "Mugs and marshmallows add up", "Most points after the last round wins (5 rounds or 8).")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.4), (slide3, 5.6), (slide4, 6.6), (slide5, 5.8), (slide6, 7.0)]
if __name__ == "__main__":
    kit_cli("stoneball", SLIDES)
