#!/usr/bin/env python3
"""Quick Rules carousel for Braggart (4 players: ranks 1-9 of each suit, target 2)."""
from tricks_kit import *

WALL = art(BASE + "images/braggart/wallpaper.png", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
IND = {s: art(BASE + f"images/braggart/{s}_indicator.png", 240) for s in ("brains", "speed", "strength")}
PASS = art(BASE + "images/braggart/pass.png", 240)
LABELS = ["Strongest", "Middle", "Weakest"]
COL = {"brains": (70, 110, 200), "speed": (30, 140, 80), "strength": (190, 50, 50)}


def B(s, n=0):
    return PASS if s == "pass" else art(BASE + f"images/braggart/{s}_{n}.png", 240)


def wins(plays, order):
    live = [p for p in plays if p[2] != "pass"]
    return min(live, key=lambda p: (order.index(p[2]), -p[3]))[1]


O1 = ["brains", "strength", "speed"]
T1 = [(0.6, 0, "speed", 7), (1.3, 1, "speed", 9), (2.4, 2, "strength", 3), (3.4, 3, "speed", 2)]
O2 = ["brains", "speed", "strength"]
T2 = [(0, 2, "brains", 4), (0, 3, "brains", 6), (0, 0, "brains", 2), (0, 1, "brains", 8)]
O3 = ["speed", "strength", "brains"]
T3 = [(0.5, 1, "strength", 5), (1.2, 2, "strength", 8), (3.2, 3, "pass", 0), (4.2, 0, "strength", 1)]
assert wins(T1, O1) == 2 and wins(T2, O2) == 1 and wins(T3, O3) == 2
assert O1[:1] + O1[2:] + ["strength"] == O2 and O2[1:] + ["brains"] == O3
for p in (T1, T2, T3):
    assert seats_around(p)


def ladder(fr, order, y=84, w=72, gap=140, moved=None, k=1.0, cx=320):
    """The three indicators; `moved` = suit arcing from its old slot to Weakest."""
    for j, lab in enumerate(LABELS):
        x = cx + (j - 1) * gap
        fr.text(x, y - w * 0.65 - 15, lab, font("Black", 16), (255, 220, 130) if j == 0 else SUBTEXT)
    final = [s for s in order if s != moved] + ([moved] if moved else [])
    for s in sorted(order, key=lambda s: s == moved):
        a, b = order.index(s), final.index(s) if moved else order.index(s)
        x = lerp(cx + (a - 1) * gap, cx + (b - 1) * gap, ease(k) if moved else 1)
        dy = 40 * math.sin(math.pi * ease(k)) if s == moved else 0
        card(fr, IND[s], x, y + dy, w, glow=GOLD if s == moved and 0 < k < 1 else None)


def mini(fr, order, y=36):
    """One-line strength order across the top of the table."""
    f = font("Black", 15)
    xs = [140, 320, 500]
    for j, s in enumerate(order):
        fr.rrect(xs[j] - 66, y - 14, 132, 28, 14, COL[s])
        fr.text(xs[j], y, s.capitalize(), f, WHITE)
        if j < 2:
            fr.text((xs[j] + xs[j + 1]) / 2, y, ">", font("Black", 22), (200, 206, 220))


def duel(fr, t, t0, win, lose, cx):
    k = (t - t0) / 0.35
    if k <= 0:
        return
    beat = t > t0 + 0.8
    card(fr, B(*win), cx - 58, 268, 88, scale=back(k), glow=GOLD if beat else None)
    card(fr, B(*lose), cx + 58, 268, 88, scale=back(k), dim=0.5 if beat else 0)
    pill(fr, "beats", GOLD, cx, 268, ease((t - t0 - 0.8) / 0.3), 16)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.2)
    ladder(fr, O1, y=104, w=80, gap=160)
    for x in (240, 400):
        fr.text(x, 104, ">", font("Black", 40), (200, 206, 220))
    fr.rrect(60, 184, 520, 2, 1, (80, 86, 110))
    duel(fr, t, 0.8, ("brains", 1), ("strength", 9), 176)
    duel(fr, t, 2.4, ("strength", 2), ("speed", 8), 464)
    cap(fr, "The strongest suit wins", "Any card beats any card of a weaker suit, even a 1 over a 9.")
    return fr


def names(fr, tricks, active=None, **kw):
    seats(fr, [(w, n, "trick" if n == 1 else "tricks") for w, n in zip(WHO, tricks)], active=active, **kw)


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.2)
    mini(fr, O1)
    trick(fr, t, T1, B, 4, 2, 4.2, w=82, y=122)
    pill(fr, "Speed was led", WHITE, 320, 212, window(t, 0.9, 2.1), 16)
    pill(fr, "Alex has no Speed...", WHITE, 320, 212, window(t, 2.1, 4.0), 16)
    pill(fr, "Strength beats Speed!", GOLD, 320, 212, ease((t - 4.2) / 0.3), 18)
    names(fr, [0, 0, 1 if t >= 4.6 else 0, 0], turn(t, T1), gold=(2,) if t >= 4.6 else ())
    cap(fr, "Follow suit if you can", "Can't follow? A stronger suit steals the trick. Winner leads next.")
    return fr


def slide3(t):
    """Strength won, so it drops. Brains wins the next trick, so it drops too."""
    fr = Frame()
    table(fr, WALL, dark=0.2)
    if t < 3.2:
        ladder(fr, O1, y=100, w=90, gap=165, moved="strength", k=clamp01((t - 1.3) / 0.8))
    else:
        ladder(fr, O2, y=100, w=90, gap=165, moved="brains", k=clamp01((t - 4.5) / 0.8))
    pill(fr, "Strength won the trick", COL["strength"], 320, 212, window(t, 0.3, 2.9), 18, ink=WHITE)
    pill(fr, "Priya's Brains 8 won the next one", COL["brains"], 320, 212, ease((t - 3.3) / 0.3), 18, ink=WHITE)
    one = t >= 3.6
    names(fr, [0, 1 if one else 0, 1, 0], gold=(1,) if one else (2,))
    cap(fr, "The winning suit drops to last", "After every trick, that suit becomes the Weakest.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=176, dark=0.2)
    mini(fr, O3)
    trick(fr, t, T3[:2] + T3[3:], B, 4, 2, 4.9, w=64, y=98, seat_y=240)
    names_y = 198
    a = turn(t, T3)
    fr_names = [(w, "") for w in WHO]
    seats(fr, fr_names, active=a, y=names_y, h=42, gold=(2,) if t >= 4.9 else ())
    fr.rrect(20, 250, 600, 112, 12, (40, 45, 57))
    fr.text(104, 306, "Maya's hand", font("Bold", 17), SUBTEXT)
    for j, (s, n) in enumerate([("strength", 9), ("pass", 0), ("brains", 1), ("speed", 4), ("brains", 5)]):
        if s == "pass" and t >= 3.2:
            continue
        up = s == "pass" and t > 2.5
        legal = s in ("strength", "pass")
        card(fr, B(s, n), 214 + j * 86, 306 - (4 if up else 0), 68, glow=GOLD if up else None,
             dim=0 if legal or t < 1.8 else 0.6)
    if t >= 3.2:
        x, y = fly(t, 3.2, (214 + 86, 302), (SX[3], 98), 0.45)
        card(fr, PASS, x, y, 65)
    pill(fr, "Maya's 9 would beat the 8...", WHITE, 320, 165, window(t, 1.9, 3.2), 16)
    pill(fr, "Dodged it!", GOLD, 540, 166, window(t, 3.7, 5.2), 17)
    pill(fr, "Alex wins with Strength 8", GOLD, 320, 166, ease((t - 5.1) / 0.3), 16)
    cap(fr, "Or play a Pass", "A Pass never wins, and you may play it instead of following suit.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.2)
    rows = [("0 tricks", "2 points", GREEN), ("Exactly 2 (4 players)", "1 point", GOLD), ("Anything else", "0 points", (200, 90, 84))]
    for j, (a, b, c) in enumerate(rows):
        k = ease((t - 0.3 - 0.8 * j) / 0.3)
        if k <= 0:
            continue
        y = 34 + j * 66
        fr.rrect(110, y, 420, 54, 14, (38, 42, 66), outline=c, width=3)
        fr.text(134, y + 27, a, font("Black", 22), WHITE, "lm")
        fr.text(506, y + 27, b, font("Black", 24), c, "rm")
    got = [(0, "+2", GREEN), (2, "+1", GOLD), (4, "0", (200, 90, 84)), (1, "0", (200, 90, 84))]
    badges = {i: (s, c, ease((t - 3.0 - 0.4 * i) / 0.3)) for i, (_, s, c) in enumerate(got) if t > 3.0 + 0.4 * i}
    names(fr, [g[0] for g in got], badges=badges)
    cap(fr, "Win your target, or zero", "Target: 3 with 3 players, 2 with 4, 1 with 5. Most points wins!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 6.4), (slide3, 6.4), (slide4, 6.8), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("braggart", SLIDES)
