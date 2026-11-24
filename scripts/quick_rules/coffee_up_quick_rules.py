#!/usr/bin/env python3
"""Quick Rules carousel for Coffee Up (memorize customers, then serve each other's)."""
from party_kit import *

P = CLOUD + "images/coffee_up/"
WOOD = art(CLOUD + "wood_qbegm0.jpg", 620)


def front(n):
    im = art(P + f"new_cards/CoffeeUpFront{n}.png", 360)
    key = ("cropfront", n)
    if key not in FR:
        FR[key] = im.crop(im.getchannel("A").getbbox())
    return FR[key]


FR = {}
back_ = lambda n: art(P + f"new_cards/CoffeeUpBack{n}.png", 260)
OUT = {k: art(P + f"{k}.png", 300) for k in ("both_correct", "one_correct", "incorrect")}
STAR = art(P + "ToToTam_Coffee_Up_Cards_Front_51.png", 120)
COLIN, CHRIS, STU, ANNA, SPIKE, RAVEN = 13, 14, 15, 16, 17, 18
ORDER = [(COLIN, "Colin, Latte"), (CHRIS, "Chris, Mocha, Extra Chocolate"), (STU, "Stu, Hot Chocolate With Caramel"),
         (ANNA, "Anna, Flat White, 1 Sugar"), (SPIKE, "Spike, Long Black, Extra Shot"), (RAVEN, "Raven, Double Espresso")]
HANDS = [("Priya", [CHRIS, SPIKE]), ("Alex", [STU, RAVEN]), ("Sam", [COLIN, ANNA])]
PURPLE = (128, 0, 128)


def wood(fr, h=348, y=14):
    table(fr, WOOD, 20, y, 600, h, dark=0.15)


def stars(fr, n, cx, cy, size=30, total=5, pulse=0.0):
    """A row of five stars, n of them filled."""
    for i in range(total):
        x = cx + (i - (total - 1) / 2) * size * 1.15
        on = i < n
        k = 1 + 0.5 * pulse if i == n - 1 else 1
        r = size / 2 * k
        pts = []
        for j in range(10):
            a = -math.pi / 2 + j * math.pi / 5
            rr = r if j % 2 == 0 else r * 0.45
            pts.append((S(x + rr * math.cos(a)), S(cy + rr * math.sin(a))))
        fr.d.polygon(pts, fill=(255, 196, 40) if on else (88, 92, 104), outline=(40, 30, 20) if on else None)


def starbar(fr, n, y=34, pulse=0.0):
    fr.rrect(220, y - 21, 200, 42, 21, (30, 32, 40), outline=(90, 94, 110), width=2)
    stars(fr, n, 320, y, 28, pulse=pulse)


def cards6(i):
    return 305 + 122 * (i % 3), 100 + 174 * (i // 3)


def slide1(t):
    fr = Frame()
    wood(fr)
    step = 0.85
    cur = min(5, int((t - 0.3) / step)) if t > 0.3 else -1
    for i, (n, s) in enumerate(ORDER):
        k = clamp01((t - 0.3 - step * i) / 0.3)
        if k > 0.02:
            x, y = fly(t, 0.3 + step * i, (130, 250), cards6(i), 0.35)
            card(fr, front(n), x, y, 108, glow=GOLD if i == cur and t < 5.6 else None)
    cam(fr, "Sam", 48, 176, 160, 150, label="Head Barista", label_col=(176, 90, 190))
    if 0 <= cur and t < 5.5:
        speech(fr, ORDER[cur][1], 128, 108, clamp01((t - 0.3 - step * cur) / 0.2), maxw=160)
    pill(fr, "60 seconds to memorize", GOLD, 128, 108, ease((t - 5.7) / 0.3), 15)
    fr.caption("Memorize your customers", "The Head Barista reads out every name and order.")
    return fr


CX = [124, 320, 516]


def rows(fr, t=99, turn=None, me=2, played=(), glow=None, t0=-1):
    """Each player's customers. Only `me` sees the names and orders of their own."""
    for c, (who, ns) in enumerate(HANDS):
        x0 = CX[c] - 92
        mine = c == me
        fr.rrect(x0, 74, 184, 208, 12, (58, 40, 28) if not mine else (70, 50, 84),
                 outline=GOLD if c == turn else mix((58, 40, 28), WHITE, 0.2), width=3)
        for j, n in enumerate(ns):
            x, y = CX[c] - 45 + 90 * j, 166
            if n in played:
                continue
            sq, showing = flip_at(t, t0, 0.5) if not mine else (1.0, False)
            if t0 < 0 and not mine:
                sq, showing = 1.0, True
            im = back_(n) if showing and not mine else front(n)
            card(fr, im, x, y, 84, 118, flip=sq, glow=GOLD if n == glow else None)
        lab = f"{who}'s customers" if not mine else "Sam's hand"
        pill(fr, lab, NAMES[who], CX[c], 258, 1.0, 15, ink=WHITE)


def slide2(t):
    fr = Frame()
    wood(fr)
    if t < 1.5:
        for i, (n, _) in enumerate(ORDER):
            c = next(k for k, h in enumerate(HANDS) if n in h[1])
            j = HANDS[c][1].index(n)
            x, y = fly(t, 0.6, cards6(i) if i else cards6(0), (CX[c] - 45 + 90 * j, 166), 0.8)
            card(fr, front(n), x, y, lerp(108, 84, ease((t - 0.6) / 0.8)))
    else:
        rows(fr, t, t0=2.2)
    pill(fr, "Priya and Alex: faces only", WHITE, 222, 44, ease((t - 2.9) / 0.3), 17)
    pill(fr, "Full details", GOLD, 516, 44, ease((t - 3.6) / 0.3), 17)
    if t > 1.5:
        pill(fr, "What Sam sees", (30, 32, 40), 320, 326, ease((t - 1.6) / 0.3), 20)
    fr.caption("Then the orders disappear", "You only see names and orders for customers in your hand.")
    return fr


def slide3(t):
    fr = Frame()
    wood(fr)
    gain = t > 5.6
    gone = t > 5.2
    rows(fr, turn=2, glow=STU if 1.2 < t < 5.2 else None, played=(STU,) if gone else ())
    starbar(fr, 4 if gain else 3, 44, pulse=window(t, 5.6, 6.4))
    if t > 3.4:
        x, y = fly(t, 3.4, (320, 166), (182, 322), 0.5)
        card(fr, OUT["both_correct"], x, y, 56)
    if t < 3.6:
        speech(fr, "Stu, Hot Chocolate With Caramel!", 500, 316, clamp01((t - 1.8) / 0.25), tail="up", maxw=230)
    pill(fr, "Alex plays Both Correct", WHITE, 320, 324, ease((t - 3.7) / 0.3), 17)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 340), [(1.2, (290, 196))], (W + 60, 340), 2.6).draw(fr, t)
    fr.caption("Serve someone else's customer", "Click one, then say a name, an order or both out loud.")
    return fr


def slide4(t):
    fr = Frame()
    wood(fr, 250)
    for i, (k, s, c, tm) in enumerate((("both_correct", "Gain a star", GREEN, 0.4), ("one_correct", "No change", (90, 160, 240), 1.6),
                                       ("incorrect", "Lose a star", RED, 2.8))):
        x = 130 + 190 * i
        card(fr, OUT[k], x, 118, 130, scale=back(clamp01((t - tm) / 0.35)))
        pill(fr, s, c, x, 228, ease((t - tm - 0.4) / 0.3), 19, ink=WHITE)
    n = 3 + (t > 0.9) - (t > 3.3)
    fr.rrect(150, 278, 340, 74, 14, PANEL)
    fr.text(236, 315, "Your shop", font("Black", 20), WHITE)
    stars(fr, n, 384, 315, 30)
    fr.caption("Reviews change your stars", "A guess counts if it fits anyone in that player's row.")
    return fr


def slide5(t):
    fr = Frame()
    wood(fr)
    yes = t > 2.6
    card(fr, art(P + "DS_Front_RushHour.png", 300), 190, 124, 136, scale=back(clamp01((t - 0.2) / 0.35)), glow=GOLD if yes else None)
    fr.rrect(310, 48, 240, 152, 12, (204, 229, 204))
    fr.text(430, 74, "Enforce daily special?", font("Black", 18), INK)
    for i, o in enumerate(("YES!", "NO")):
        on = i == 0 and yes
        fr.rrect(330, 96 + 50 * i, 200, 42, 9, (211, 211, 211), outline=(226, 150, 0) if on else None, width=4)
        fr.text(430, 117 + 50 * i, o, font("Black", 18), INK)
    for i, who in enumerate(("Priya", "Alex", "Sam")):
        x0 = 120 + 200 * i
        for j in range(3):
            k = 1.0 if j < 2 else ease((t - 3.2 - 0.2 * i) / 0.3)
            if k > 0.02:
                card(fr, back_(13 + i * 3 + j), x0 - 56 + 56 * j, 278, 50, scale=back(k) if j == 2 else 1.0, glow=GOLD if j == 2 else None)
        pill(fr, who, NAMES[who], x0, 334, 1.0, 14, ink=WHITE)
    pill(fr, "Rush Hour: 1 more customer each", GOLD, 430, 218, ease((t - 4.0) / 0.3), 15)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 340), [(2.6, (490, 124))], (W + 60, 200), 3.6).draw(fr, t)
    fr.caption("Daily Specials start on Day 2", "Your group decides whether to play with each one.")
    return fr


DAY_STARS = [4, 3, 2, 3, 1, 2, 2]


def slide6(t):
    fr = Frame()
    wood(fr)
    d = min(7, int((t - 0.3) / 0.6) + 1) if t > 0.3 else 0
    win = t > 5.0
    confetti(fr, t, 5.0, h=340)
    for i in range(7):
        x = 62 + 86 * i
        on = i < d
        fr.rrect(x - 39, 120, 78, 128, 10, (250, 238, 220) if on else (92, 66, 46))
        ink = INK if on else (150, 124, 104)
        fr.text(x, 140, f"Day {i + 1}", font("Black", 17), ink)
        fr.text(x, 182, str(i + 1), font("Black", 34), ink)
        fr.text(x, 210, "customer" if i == 0 else "customers", font("Bold", 13), ink)
        fr.text(x, 230, "per player", font("Bold", 13), ink)
    if d:
        fr.rrect(200, 270, 240, 58, 14, (30, 32, 40))
        stars(fr, DAY_STARS[d - 1], 320, 299, 36)
    if win:
        fr.banner("You win!", GOLD, (t - 5.0) / 0.4, 68, size=30)
    else:
        pill(fr, "Never hit 0 stars!", RED, 320, 68, ease((t - 1.6) / 0.3), 20)
    fr.caption("Stay open for 7 days", "You win or lose together. At 0 stars, your shop closes.")
    return fr


SLIDES = [(slide1, 7.4), (slide2, 5.6), (slide3, 7.2), (slide4, 5.6), (slide5, 6.0), (slide6, 6.8)]
if __name__ == "__main__":
    kit_cli("coffee_up", SLIDES)
