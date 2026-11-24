#!/usr/bin/env python3
"""Quick Rules carousel for One More Step. Slides 1-4 follow one cave: everyone gets 2,
Alex and Maya leave with 3 each, Priya sneaks off with the relic, Sam gets greedy."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
O = BASE + "images/one_more_step/"
RUBY, RELIC, FIRE, BATS = (art(O + n + ".png") for n in ("ruby", "relic", "fire", "bats"))
STEP, RUN = art(BASE + "icons/footstep.svg"), art(BASE + "icons/run_away.svg")
CAVE = [art(O + f"cave_{i}.png") for i in (1, 2, 3, 4)]
WALL = art(O + "cave_wallpaper_2.jpg", 700)
NUM = lambda n: art(BASE + f"images/numbers/red/icons8-{n}-100.png")
WHO = ["Sam", "Priya", "Alex", "Maya"]
X = [20 + i * 152.5 + 71 for i in range(4)]
MID = (320, 116)
IVORY, GREY = (255, 255, 228), (211, 211, 211)


def icon(fr, img, cx, cy, w, k=1.0):
    """Art with a see-through background (card() would draw a box behind it)."""
    if w * k > 2:
        im = thumb(img, w, r=0)
        if k != 1:
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))))
        fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def cave(fr):
    table(fr, WALL, dark=0.35)


def tile(fr, img, cx, cy, w, k=1.0, bg=IVORY, glow=None, flip=1.0, front=True, label=None):
    """What's in the cave: an icon on a light tile (footstep while face down)."""
    if k < 0.05:
        return
    w, h = w * k * max(0.05, abs(flip)), w * 1.16 * k
    fr.shadow_rrect(cx - w / 2, cy - h / 2, w, h, 12, bg if front else (94, 72, 56), glow, 5)
    iw = w * 0.74
    if abs(flip) > 0.3 and k > 0.4:
        fr.paste(img if front else STEP, cx, cy - (8 if label else 0), iw, iw * img.height / img.width if front else iw, center=True)
        if label and front:
            fr.text(cx, cy + h / 2 - 16, label, font("Black", 15), INK)


def find(fr, t, t0, img, pos=MID, w=124, **kw):
    """Turns over at t0."""
    sq, front = flip_at(t, t0, 0.4)
    tile(fr, img, *pos, w, flip=sq if t >= t0 else 1.0, front=t >= t0 and front, **kw)


def unclaimed(fr, n, k=1.0):
    fr.rrect(32, 170, 148, 62, 12, PANEL, outline=WHITE, width=2)
    icon(fr, NUM(n), 66, 201, 50)
    fr.text(96, 192, "Unclaimed", font("Bold", 14), WHITE, "lm")
    fr.text(96, 210, "pile", font("Bold", 14), WHITE, "lm")


def gem(fr, t, t0, dest, n, dur=0.6):
    """n rubies fly from the treasure to a spot."""
    for j in range(n):
        a = t0 + 0.12 * j
        if a <= t < a + dur:
            x, y = fly(t, a, MID, dest, dur, arc=30)
            icon(fr, RUBY, x, y, 34)


def slide1(t):
    """10 points, 4 players: 2 each, 2 left over."""
    fr = Frame()
    cave(fr)
    got, left = t > 2.5, t > 3.5
    unclaimed(fr, 2 if left else 0)
    find(fr, t, 0.8, RUBY, label="10 points")
    pill(fr, "Treasure!", GOLD, 470, 60, window(t, 1.2, 5.4), 22)
    pill(fr, "2 for each player", WHITE, 470, 112, ease((t - 1.8) / 0.3), 17)
    pill(fr, "2 left over", RED, 470, 160, ease((t - 3.0) / 0.3), 17)
    k = window(t, 2.5, 4.2)
    seats(fr, [(w, 2 if got else 0, "this cave") for w in WHO], badges={i: ("+2", GREEN, k) for i in range(4)} if k > 0 else None)
    for x in X:
        gem(fr, t, 1.9, (x + 42, 305), 2)
    gem(fr, t, 3.0, (66, 200), 2)
    fr.caption("Find treasure and share it", "It's split between everyone in the cave. Any extra goes in a pile.")
    return fr


def slide2(t):
    """Secret choice; Alex and Maya leave and split the pile of 2."""
    fr = Frame()
    cave(fr)
    show = t > 2.2
    out = t > 3.6
    unclaimed(fr, 0 if t > 3.9 else 2)
    pick = [0, 0, 1, 1]
    if not show:
        vote(fr, "One more step, or run away?", ["Take one more step", "Run away"], 0 if t > 1.5 else None, ease(t / 0.3), x=196, y=36, w=408)
    else:
        for i, x in enumerate(X):
            run = pick[i]
            k = back((t - 2.2 - 0.12 * i) / 0.35)
            tile(fr, RUN if run else STEP, x, 88, 92, k, bg=(203, 236, 181) if run else IVORY, glow=GREEN if run and t > 3.0 else None)
        pill(fr, "They split the pile: 1 each", GREEN, 472, 200, ease((t - 3.1) / 0.3), 16)
    ks = window(t, 3.9, 5.6)
    seats(fr, [("Sam", 2, "in the cave"), ("Priya", 2, "in the cave"), ("Alex", 3 if t > 3.9 else 2, "Safe!" if out else "in the cave"),
               ("Maya", 3 if t > 3.9 else 2, "Safe!" if out else "in the cave")],
          badges={i: ("+1", GREEN, ks) for i in (2, 3)} if ks > 0 else None,
          gold=())
    for x in X[2:]:
        if 3.2 <= t < 3.9:
            px, py = fly(t, 3.2, (66, 200), (x + 42, 305), 0.7, arc=30)
            icon(fr, RUBY, px, py, 34)
    if not show:
        Glide(SAM, (-140, 300), [(1.5, (530, 112))], (W + 60, 300), 2.2).draw(fr, t)
    fr.caption("Take one more step, or run away?", "Everyone picks in secret. If you run, you keep your points.")
    return fr


def slide3(t):
    """The relic needs a lone runner: Priya."""
    fr = Frame()
    cave(fr)
    unclaimed(fr, 0)
    if t < 3.6:
        find(fr, t, 0.6, RELIC, label="Relic: 5")
    for i, x, img, bg in ((0, 470, STEP, IVORY), (1, 560, RUN, (203, 236, 181))):
        k = back((t - 1.9 - 0.15 * i) / 0.35)
        tile(fr, img, x, 100, 74, k, bg=bg)
        if t > 2.2:
            pill(fr, WHO[i], NAMES[WHO[i]], x, 166, ease((t - 2.2) / 0.2), 14)
    pill(fr, "Only Priya ran!", GREEN, 515, 212, ease((t - 2.9) / 0.3), 18)
    up = t > 4.2
    seats(fr, [("Sam", 2, "in the cave"), ("Priya", 7 if up else 2, "Safe!" if up else "in the cave"), ("Alex", 3, "Safe!"), ("Maya", 3, "Safe!")],
          badges={1: ("+5", GREEN, window(t, 4.2, 5.8))} if up else None)
    if 3.6 <= t < 4.2:
        x, y = fly(t, 3.6, MID, (X[1] + 46, 312), 0.6)
        icon(fr, RELIC, x, y, 90, lerp(1, 0.45, ease((t - 3.6) / 0.6)))
    fr.caption("Grab a relic if you run alone", "It's worth 5, but only if you're the one player who runs that turn.")
    return fr


def slide4(t):
    """Fire, then 9 more points for Sam alone, then fire again."""
    fr = Frame()
    cave(fr)
    unclaimed(fr, 0)
    boom = t > 4.2
    tr = lambda img, x, a, **kw: find(fr, t, a, img, (x, 108), 112, **kw)
    tr(FIRE, 250, 0.4, bg=GREY, glow=RED if boom else None, label="Fire")
    if t > 1.2:
        tr(RUBY, 385, 1.7, label="9 points")
    if t > 2.9:
        tr(FIRE, 520, 3.4, bg=GREY, glow=RED if boom else None, label="Fire")
    pill(fr, "First trap: careful!", WHITE, 385, 208, window(t, 0.8, 1.9), 16)
    pill(fr, "All 9 for Sam!", GREEN, 385, 208, window(t, 2.1, 3.3), 16)
    pill(fr, "The cave collapses!", RED, 385, 208, ease((t - 4.1) / 0.3), 20)
    s = 2 if t < 2.4 else 11 if t < 4.7 else 0
    b = None
    if 2.4 < t < 3.6:
        b = {0: ("+9", GREEN, window(t, 2.4, 3.6))}
    elif t > 4.7:
        b = {0: ("-11", RED, window(t, 4.7, 6.2))}
    seats(fr, [("Sam", s, "in the cave" if t < 4.7 else "Lost it all"), ("Priya", 7, "Safe!"), ("Alex", 3, "Safe!"), ("Maya", 3, "Safe!")], badges=b)
    fr.caption("Same trap twice? Cave collapse!", "Anyone still inside loses all their points from that cave.")
    return fr


TOT = [(0, 7, 3, 3), (9, 7, 10, 6), (9, 15, 14, 6), (18, 15, 21, 12)]


def slide5(t):
    fr = Frame()
    cave(fr)
    n = max(0, min(3, int((t - 0.2) / 0.95)))
    for j in range(4):
        x = 110 + 140 * j
        k = back((t - 0.2 - 0.95 * j) / 0.35)
        if t > 0.2 + 0.95 * j:
            icon(fr, CAVE[j], x, 106, 116, k)
    done = t > 4.2
    pill(fr, "4 caves explored!", GOLD, 320, 212, ease((t - 3.8) / 0.3), 19)
    seats(fr, [(w, v, "points") for w, v in zip(WHO, TOT[n])], gold=(2,) if done else ())
    confetti(fr, t, 4.2, h=230, n=36)
    fr.caption("Explore 4 caves", "Keep your points from every cave you escape. Most points wins!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.8), (slide3, 5.8), (slide4, 6.4), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("one_more_step", SLIDES)
