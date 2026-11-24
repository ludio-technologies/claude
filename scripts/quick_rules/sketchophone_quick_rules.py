#!/usr/bin/env python3
"""Quick Rules carousel for Sketchophone."""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "sketchophone_bplawl.png", 700)
PHONE = art(BASE + "telephone_mmlcen.png")
ORDER = ["red", "blue", "green", "orange", "purple", "brown"]          # the game's passing order
FR = [fruit(c) for c in ORDER]
TC = [TEAMCOL[c] for c in ORDER]
TN = [c.capitalize() for c in ORDER]
# Red's chain: caption, drawing, caption, drawing, caption, drawing
CHAIN = [("c", "a cat riding a skateboard"), ("d", "cat"), ("c", "a fox late for work"), ("d", "dog"),
         ("c", "a traveling salesbear"), ("d", "bear")]


def tbl(fr, h=340):
    table(fr, WALL, dark=0.5, h=h)


def note(fr, s, cx, cy, w, h, i, scale=1.0, size=20):
    """A caption on white, marked with its team's color."""
    w, h = w * scale, h * scale
    if w < 8:
        return
    fr.shadow_rrect(cx - w / 2, cy - h / 2, w, h, 10, WHITE, TC[i], 4)
    f = font("Bold", max(7, round(size * scale)))
    rows = wrap(fr, s, f, w - 18)
    for j, r in enumerate(rows):
        fr.text(cx, cy + (j - (len(rows) - 1) / 2) * size * 1.25 * scale, r, f, INK)


def team(fr, i, cx, cy, w=100, k=1.0):
    card(fr, FR[i], cx, cy, w, w, scale=back(k))
    pill(fr, TN[i] + " team", TC[i], cx, cy + w / 2 + 16, k, 16, WHITE)


def slide1(t):
    fr = Frame()
    tbl(fr)
    team(fr, 0, 120, 150, 130, ease(t / 0.4))
    typed(fr, "Come up with an original caption!", "a cat riding a skateboard", t, 0.9, x=220, y=100, w=380, cps=11)
    timer(fr, "0:%02d" % max(0, int(60 - 9 * t)), 534, 30)
    pill(fr, "All six teams do this at once", WHITE, 410, 250, ease((t - 3.5) / 0.3), 17)
    fr.caption("Write a caption", "Every team makes up something that can be drawn. 60 seconds!")
    return fr


def slide2(t):
    fr = Frame()
    tbl(fr)
    team(fr, 1, 92, 100, 100)
    x, y = fly(t, 0.2, (-120, 226), (110, 226), 0.7)
    note(fr, CHAIN[0][1], x, y, 164, 76, 0, size=19)
    fr.text(110, 280, "from the Red team", font("Bold", 15), WHITE) if t > 0.9 else None
    k = ease((t - 1.2) / 3.0)
    sheet(fr, 410, 184, 340, 300, "cat", k)
    timer(fr, "%d:%02d" % divmod(max(0, int(100 - 14 * max(0, t - 1.2))), 60), 526, 26)
    if 1.1 < t < 4.4:
        px, py = pen_tip("cat", 410, 184, 258, k)
        pencil(fr, px, py, ("Blue", TC[1]))
    fr.caption("The next team draws it", "You get 100 seconds, with pens, shapes and a dozen colors.")
    return fr


def slide3(t):
    fr = Frame()
    tbl(fr)
    team(fr, 2, 548, 100, 100)
    x, y = fly(t, 0.2, (-200, 184), (176, 184), 0.7)
    sheet(fr, x, y, 280, 280, "cat", 1, label="Blue's drawing", col=TC[1])
    typed(fr, "Write a caption for this drawing!", "a fox late for work", t, 1.5, x=334, y=200, w=272, cps=10)
    if t > 3.6:
        pill(fr, "Not quite...", RED, 470, 324, ease((t - 3.6) / 0.3), 18, WHITE)
    fr.caption("Then the next team captions it", "They only see the drawing, never the original caption.")
    return fr


POS = [(320 + 222 * math.cos(math.radians(-120 + 60 * i)), 184 + 118 * math.sin(math.radians(-120 + 60 * i))) for i in range(6)]


def slide4(t):
    fr = Frame()
    tbl(fr)
    up = max(0.0, (t - 0.6) / 0.95)
    cur = min(5, int(up))
    for i in range(6):
        a, b = POS[i], POS[(i + 1) % 6]
        if i < 5:
            fr.d.line([(S(a[0]), S(a[1])), (S(b[0]), S(b[1]))], fill=GOLD if i < cur else (150, 190, 140), width=S(4))
    for i, (x, y) in enumerate(POS):
        card(fr, FR[i], x, y, 64, 64, glow=GOLD if i == cur else None)
        done = i < cur or (i == 5 and up >= 5)
        pill(fr, ("Caption" if i % 2 == 0 else "Drawing"), TC[i] if i <= cur else (120, 130, 120), x, y + 42, 1, 13, WHITE)
    kind, s = CHAIN[cur]
    if kind == "c":
        note(fr, s, 320, 186, 190, 92, cur, back(min(1, (up - cur) / 0.3)) if up < 6 else 1, 20)
    else:
        sheet(fr, 320, 186, 160, 106, s, min(1, (up - cur) / 0.7), glow=TC[cur])
    fr.caption("Caption, draw, caption, draw...", "Six chains go around at once, until every team adds to each one.")
    return fr


def slide5(t):
    fr = Frame()
    tbl(fr)
    for i, (kind, s) in enumerate(CHAIN):
        x, y = 122 + 198 * (i % 3), 104 + 160 * (i // 3)
        z = back((t - 0.4 - 0.75 * i) / 0.35)
        if z <= 0:
            continue
        if kind == "c":
            note(fr, s, x, y, 176, 140, i, z, 21)
        else:
            sheet(fr, x, y, 176, 140, s, 1, scale=z, glow=TC[i])
        if z > 0.8:
            card(fr, FR[i], x - 74, y - 54, 36, 36)
    pill(fr, "Everyone wins!", GOLD, 320, 22, ease((t - 5.4) / 0.3), 17)
    if t > 5.4:
        confetti(fr, t, 5.4)
    fr.caption("See how far it drifted", "Each chain is revealed from start to end. No scoring, just fun!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.4), (slide3, 5.2), (slide4, 6.8), (slide5, 7.0)]
if __name__ == "__main__":
    kit_cli("sketchophone", SLIDES)
