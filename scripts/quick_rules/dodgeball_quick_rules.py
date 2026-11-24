#!/usr/bin/env python3
"""Quick Rules carousel for Dodgeball (Dodgeball League reuses these slides)."""
from tricks_kit import *

DB = BASE + "images/discrete_dodgeball/"
J = lambda n, hit=False: art(DB + f"{n}{'x' if hit else ''}.png", 160)
BALL = [art(DB + f"shapes-{i}.png", 160) for i in range(1, 9)]
DIST = lambda n: art(DB + f"throw-{n:02d}.png", 160)
GZ, BZ = art(DB + "green_endzone.png", 120), art(BASE + "v1741586749/images/discrete_dodgeball/blue_endzone.png", 120)
GRN, BLU = (41, 122, 77), (111, 168, 220)
COLS, ROWS = range(-1, 14), range(-1, 9)
CW, CH, X0, Y0 = 40, 34.2, 20, 14
BALLS = [(1, 4), (4, 5), (6, 4), (2, 5), (7, 5), (0, 7), (3, 7), (5, 9), (6, 8), (2, 9)]      # 10 balls for 6 players


def at(rc):
    r, c = rc
    return X0 + (c + 1.5) * CW, Y0 + (r + 1.5) * CH


def court(fr, hot=None):
    for r in ROWS:
        for c in COLS:
            x, y = at((r, c))
            edge = r in (-1, 8)
            fill = (0, 0, 0) if edge else (217, 217, 217) if (r + c) % 2 else (250, 224, 150)
            if hot and (r, c) in hot:
                fill = mix(fill, hot[(r, c)], 0.75)
            if c in (-1, 13) and not edge:
                fr.paste(thumb(BZ if c < 0 else GZ, CW - 2, CH - 2, 4), x, y, CW - 2, CH - 2, center=True)
            else:
                fr.rrect(x - CW / 2 + 1, y - CH / 2 + 1, CW - 2, CH - 2, 4, fill, outline=(70, 70, 80) if edge else None, width=1)


def ball(fr, i, x, y, s=24):
    fr.paste(thumb(BALL[i % 8], s, s, s / 2), x, y, s, s, center=True)


def man(fr, n, x, y, hit=False, has=None, glow=None, z=1.0):
    w, h = (CW - 6) * z, (CH - 4) * z
    if glow:
        fr.rrect(x - w / 2 - 3, y - h / 2 - 3, w + 6, h + 6, 8, glow)
    fr.rrect(x - w / 2 - 1, y - h / 2 - 1, w + 2, h + 2, 7, (20, 24, 30))
    fr.paste(thumb(J(n, hit), CW - 6, CH - 4, 6), x, y, w, h, center=True)
    if has is not None:
        ball(fr, has, x + w / 2 - 2, y - h / 2 + 2, 20)


def path(rc, d, n):
    """Cells a throw passes through, one per step, bouncing off the black rows."""
    (r, c), (dr, dc), out = rc, d, []
    for _ in range(n):
        if not -1 <= r + dr <= 8:
            dr = -dr
        r, c = r + dr, c + dc
        out.append((r, c))
    return out


def along(rc, cells, u):
    """Point u steps along a path."""
    pts = [at(rc)] + [at(p) for p in cells]
    u = max(0, min(u, len(cells)))
    i = min(int(u), len(cells) - 1)
    return lerp(pts[i][0], pts[i + 1][0], u - i), lerp(pts[i][1], pts[i + 1][1], u - i)


def dist_card(fr, n, t, t0, x=60, y=300):
    if t > t0:
        card(fr, DIST(n), x, y, 58, 74, scale=back((t - t0) / 0.3), glow=GOLD)
        pill(fr, "Distance", WHITE, x + 4, y - 52, ease((t - t0 - 0.1) / 0.3), 13)


def slide1(t):
    fr = Frame()
    court(fr)
    for i, b in enumerate(BALLS):
        if b != (5, 9):
            ball(fr, i, *at(b))
    won = t > 3.6
    runs = [(14, (1, -1), (1, 3)), (12, (3, -1), (3, 5)), (13, (1, 13), (1, 9)), (11, (4, 13), (4, 9)), (9, (7, 13), (7, 8)), (10, (5, -1), (5, 13))]
    for n, p, q in runs:
        x, y = fly(t, 1.8, at(p), at(q), 1.8)
        man(fr, n, x, y, glow=GOLD if n == 10 and won else None)
    if won:
        confetti(fr, t, 3.6, n=40)
    pill(fr, "Green runs right", GRN, 200, 100, window(t, 0.4, 1.9), 17)
    pill(fr, "Blue runs left", BLU, 440, 100, window(t, 0.8, 1.9), 17, ink=INK)
    pill(fr, "Green wins!", GOLD, 320, 236, ease((t - 3.8) / 0.3), 24)
    cap(fr, "Reach your own end zone", "One player getting there wins it. Or hit every opponent!")
    return fr


def slide2(t):
    fr = Frame()
    nb = {(3 + a, 4 + c): GREEN for a in (-1, 0, 1) for c in (-1, 0, 1) if a or c}
    court(fr, nb if 0.7 < t < 2.2 else None)
    took, took2 = t > 2.7, t > 4.2
    for i, b in enumerate(BALLS):
        if b == (2, 5) and took or b == (5, 9) and took2:
            continue
        ball(fr, i, *at(b))
    x, y = fly(t, 2.2, at((3, 4)), at((2, 5)), 0.5)
    man(fr, 14, x, y, has=3 if took else None, glow=GOLD if 0.5 < t < 3.2 else None)
    x, y = fly(t, 3.7, at((5, 10)), at((5, 9)), 0.5)
    man(fr, 13, x, y, has=7 if took2 else None, glow=GOLD if 3.4 < t < 4.6 else None)
    for n, p in ((12, (0, 1)), (10, (6, 1)), (11, (1, 11)), (9, (7, 11))):
        man(fr, n, *at(p))
    Glide(SAM, (-140, 300), [(1.9, at((2, 5)))], (-140, 300), 3.0).draw(fr, t)
    pill(fr, "14 moves first", GRN, 320, 32, window(t, 0.2, 2.6), 17)
    pill(fr, "Picked up a dodgeball!", GOLD, 320, 32, window(t, 2.8, 3.8), 17)
    pill(fr, "Then 13 moves...", BLU, 320, 32, window(t, 3.8, 99), 17, ink=INK)
    cap(fr, "Move 1 space...", "Go any direction. All moves come first, highest number to lowest.")
    return fr


P3 = path((5, 3), (-1, 1), 5)
assert P3[2] == (2, 6) and P3[-1] == (0, 8)


def slide3(t):
    fr = Frame()
    aim = t > 0.9
    court(fr, {(-1, 9): (255, 130, 60)} if aim and t < 4.5 else None)
    u = (t - 2.6) / 0.28
    hit = u > 3
    if aim:
        for c in path((5, 3), (-1, 1), 6)[:-1]:
            x, y = at(c)
            if t < 2.6:
                fr.ellipse(x, y, 5, 5, (255, 130, 60))
    man(fr, 12, *at((5, 3)), has=0 if t < 2.6 else None, glow=GOLD if t < 2.6 else None)
    man(fr, 13, *at((2, 6)), hit=hit, glow=RED if hit and t < 4.6 else None)
    for n, p in ((14, (7, 5)), (10, (2, 1)), (11, (6, 10)), (9, (4, 9))):
        man(fr, n, *at(p))
    if t >= 2.6:
        x, y = along((5, 3), P3, u)
        ball(fr, 0, x, y, 28)
        for i, c in enumerate(P3):
            if u > i + 0.9:
                cx, cy = at(c)
                fr.text(cx + 13, cy - 10, str(i + 1), font("Black", 13), RED)
    dist_card(fr, 5, t, 1.7, 560, 190)
    Glide(SAM, (-140, 300), [(0.9, at((-1, 9)))], (-140, 320), 2.2).draw(fr, t)
    pill(fr, "Pick a spot on the boundary", WHITE, 320, 339, window(t, 0.2, 1.7), 16)
    pill(fr, "13 is hit! The ball keeps going", RED, 320, 339, ease((t - 3.6) / 0.3), 16)
    cap(fr, "...or throw a dodgeball", "Play a Distance card to send it that far. Lowest number throws first.")
    return fr


P4 = path((3, 3), (-1, 1), 7)
assert P4[3] == (-1, 7) and P4[-1] == (2, 10)


def slide4(t):
    fr = Frame()
    court(fr, {(-1, 7): (255, 130, 60)} if t < 3.6 else None)
    u = (t - 1.6) / 0.32
    man(fr, 12, *at((3, 3)), has=0 if t < 1.6 else None, glow=GOLD if t < 1.6 else None)
    got = u >= 7
    man(fr, 14, *at((2, 10)), has=0 if got else None, glow=GOLD if got else None)
    for n, p in ((10, (6, 2)), (13, (5, 7)), (11, (6, 11)), (9, (7, 9))):
        man(fr, n, *at(p))
    if 1.6 <= t and not got:
        x, y = along((3, 3), P4, u)
        ball(fr, 0, x, y, 28)
        for i, c in enumerate(P4):
            if u > i + 0.9:
                cx, cy = at(c)
                fr.ellipse(cx, cy, 5, 5, (255, 130, 60))
    dist_card(fr, 9, t, 0.5, 80, 280)
    pill(fr, "Bounce!", WHITE, at((-1, 7))[0], 122, window(t, 2.9, 4.0), 17)
    pill(fr, "14 catches it!", GOLD, 440, 170, ease((t - 4.0) / 0.3), 18)
    cap(fr, "Balls bounce off the boundary", "A teammate in the way catches the ball and keeps it.")
    return fr


P5 = path((3, 0), (1, 1), 2)
assert P5[-1] == (5, 2)


def slide5(t):
    fr = Frame()
    court(fr, {(3, -1): RED} if 0.6 < t < 2.4 else None)
    u = (t - 3.8) / 0.3
    h10 = u > 2
    man(fr, 13, *at((3, 0)), hit=True, has=2 if t < 3.8 else None, glow=GOLD if t < 3.8 else None)
    man(fr, 10, *at((5, 2)), hit=h10, glow=RED if h10 else None)
    for n, p in ((14, (2, 10)), (12, (1, 9)), (11, (6, 9)), (9, (3, 7))):
        man(fr, n, *at(p))
    if 0.8 < t < 2.4:
        x, y = at((3, -1))
        k = 11 * back((t - 0.8) / 0.3)
        for d in (1, -1):
            fr.d.line([S(x - k), S(y - d * k), S(x + k), S(y + d * k)], fill=RED, width=S(6))
    if t >= 3.8:
        x, y = along((3, 0), P5, u)
        ball(fr, 2, x + (15 if u >= 2 else 0), y - (13 if u >= 2 else 0), 28 if u < 2 else 20)
    dist_card(fr, 2, t, 2.9, 280, 280)
    pill(fr, "13* was hit: can't score", RED, 230, 106, window(t, 0.7, 2.5), 17)
    pill(fr, "But can still throw!", GOLD, 250, 106, window(t, 2.7, 99), 17)
    cap(fr, "Hit? Keep playing!", "Hit players still move and throw, but can't enter their end zone.")
    return fr


P6 = path((2, 11), (1, -1), 3)
assert P6[-1] == (5, 8)


def slide6(t):
    fr = Frame()
    court(fr)
    u = (t - 1.2) / 0.35
    won = u > 3
    man(fr, 14, *at((2, 11)), has=1 if t < 1.2 else None, glow=GOLD if t < 1.2 else None)
    for n, p in ((12, (0, 4)), (10, (6, 4))):
        man(fr, n, *at(p), hit=n == 10)
    for n, p in ((13, (3, 1)), (9, (7, 3)), (11, (5, 8))):
        man(fr, n, *at(p), hit=n != 11 or won, glow=RED if n == 11 and won and t < 3.2 else None)
    if t >= 1.2:
        x, y = along((2, 11), P6, u)
        ball(fr, 1, x + (15 if won else 0), y - (13 if won else 0), 28 if not won else 20)
    if won:
        confetti(fr, t, 2.3, n=40)
    dist_card(fr, 3, t, 0.4, 560, 250)
    pill(fr, "All 3 Blue players are hit", RED, 300, 32, ease((t - 2.5) / 0.3), 18)
    pill(fr, "Green wins!", GOLD, 300, 166, ease((t - 3.3) / 0.3), 24)
    cap(fr, "Or hit every opponent", "Knock out the whole other team to win on the spot.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.4), (slide3, 5.4), (slide4, 5.4), (slide5, 5.6), (slide6, 5.0)]
if __name__ == "__main__":
    kit_cli("dodgeball", SLIDES)
