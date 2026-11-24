#!/usr/bin/env python3
"""Quick Rules carousel for Handshake."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
FUN = art(BASE + "fun_background_rsgkhl.png", 700)
WOOD = art(BASE + "wood_qbegm0.jpg", 640)
SHAKE = art(BASE + "handshake_hswciy.png")
_w = SHAKE.width
SHAKE = SHAKE.crop((int(_w * .165), int(SHAKE.height * .165), int(_w * .835), int(SHAKE.height * .835)))
GREEN_BOX = (41, 122, 77)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
WORD = {"Sam": "cake", "Priya": "party", "Alex": "cake", "Maya": "party", "Leo": "suit", "Jo": "cake"}
BEFORE = {"Sam": 4, "Priya": 1, "Alex": 4, "Maya": 4, "Leo": 1, "Jo": 4}
CELL = {w: (122 + 198 * (i % 3), 92 + 96 * (i // 3)) for i, w in enumerate(WHO)}


def icon(fr, cx, cy, r, k=1.0):
    if k <= 0.05:
        return
    r *= back(k)
    fr.ellipse(cx, cy, r, r, WHITE)
    fr.paste(thumb(SHAKE, 2 * (r - 3), 2 * (r - 3), r - 3), cx - r + 3, cy - r + 3, 2 * (r - 3))


def prompt(fr, s, cy, size=26):
    f = font("Black", size)
    w = fr.textw(s, f) + 60
    fr.shadow_rrect(320 - w / 2, cy - size, w, size * 2, 14, GREEN_BOX, WHITE, 3)
    fr.text(320, cy, s, f, WHITE)


def cards(fr, t, t0=-9, glow=(), dim=(), gcol=GOLD):
    table(fr, WOOD, x=20, y=14, w=600, h=230, dark=0.35)
    fr.text(44, 33, "Birthday _____", font("Black", 20), WHITE, "lm")
    for i, w in enumerate(WHO):
        x, y = CELL[w]
        k = ease((t - t0 - 0.25 * i) / 0.3)
        c = mix(WHITE, (70, 60, 50), 0.5) if w in dim else WHITE
        if k <= 0.05:
            continue
        z = back(k)
        fr.shadow_rrect(x - 80 * z, y - 33 * z, 160 * z, 66 * z, 9, c, gcol if w in glow else None, 5)
        if z > 0.8:
            fr.text(x, y, WORD[w], font("Black", 25), INK)
        fr.text(x, y + 46, w, font("Bold", 14), WHITE)


def scores(fr, t, gains, at, base=BEFORE, gold=()):
    up = t >= at
    seats(fr, [(w, base[w] + (gains.get(w, 0) if up else 0)) for w in WHO], y=258, h=92, gold=gold)
    k = window(t, at, at + 1.8)
    for i, w in enumerate(WHO):
        if w in gains:
            g = gains[w]
            pill(fr, f"+{g}" if g else "+0", GREEN if g else GRAY, 20 + i * 101.7 + 78, 262, k, 12)


def slide1(t):
    fr = Frame()
    table(fr, FUN, h=346, dark=0.0)
    prompt(fr, "Birthday _____", 92, 28)
    for i, (a, b, c) in enumerate([("cake?", "too popular", BLUE), ("suit?", "too rare", GRAY), ("party?", "just right", GREEN)]):
        k = ease((t - 0.5 - 0.7 * i) / 0.3)
        if k > 0.05:
            z, x = back(k), 150 + 170 * i
            fr.shadow_rrect(x - 75 * z, 168 - 31 * z, 150 * z, 62 * z, 14, c)
            if z > 0.8:
                fr.text(x, 156, a, font("Black", 21), INK)
                fr.text(x, 181, b, font("Bold", 16), INK)
    fr.shadow_rrect(170, 214, 300, 92, 14, GREEN_BOX, WHITE, 3)
    fr.text(320, 234, "Fill in the blank", font("Black", 17), WHITE)
    fr.rrect(190, 252, 260, 40, 10, WHITE)
    s = "party"[:max(0, int((t - 2.9) * 6))]
    fr.text(320, 272, s + ("|" if int(t * 3) % 2 and len(s) < 5 else ""), font("Black", 22), INK)
    icon(fr, 540, 260, 36, ease((t - 4.1) / 0.3))
    fr.caption("Fill in the blank", "Try to match exactly ONE other player's answer.")
    return fr


def slide2(t):
    fr = Frame()
    on = t > 2.6
    cards(fr, t, 0.2, glow=("Priya", "Maya") if on else (), dim=("Sam", "Alex", "Leo", "Jo") if on else ())
    scores(fr, t, {"Priya": 3, "Maya": 3}, 4.0)
    k = ease((t - 3.0) / 0.4)
    icon(fr, 221, 140, 34, k)
    pill(fr, "A perfect pair!", GOLD, 516, 33, ease((t - 3.3) / 0.3), 16)
    fr.caption("Match exactly one: 3 points", "You and your partner both score.")
    return fr


def slide3(t):
    fr = Frame()
    first = t < 3.4
    after = dict(BEFORE, Priya=4, Maya=7)
    a = ("Sam", "Alex", "Jo")
    if first:
        cards(fr, 9, glow=a if t > 0.6 else (), dim=[w for w in WHO if w not in a] if t > 0.6 else (), gcol=BLUE)
        scores(fr, t, dict.fromkeys(a, 1), 1.6, after)
        pill(fr, "Three matches: too many!", BLUE, 494, 33, ease((t - 0.9) / 0.3), 15)
    else:
        cards(fr, 9, glow=("Leo",), dim=[w for w in WHO if w != "Leo"], gcol=GRAY)
        scores(fr, t, {"Leo": 0}, 4.2, dict(after, Sam=5, Alex=5, Jo=5))
        pill(fr, "No match!", GRAY, 516, 33, ease((t - 3.6) / 0.3), 16)
    fr.caption("3 or more the same: 1 point each", "And if nobody matches your answer, you get nothing.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, FUN, h=346, dark=0.0)
    confetti(fr, t, 3.2, h=330)
    final = [("Maya", 10), ("Sam", 8), ("Alex", 6), ("Jo", 6), ("Priya", 4), ("Leo", 2)]
    for i, (w, s) in enumerate(final):
        k = ease((t - 0.3 - 0.3 * (5 - i)) / 0.5)
        x = 100 + i * 88
        h = 30 + 16 * s * k
        fr.rrect(x - 36, 302 - h, 72, h, 8, NAMES[w], GOLD if i == 0 and t > 2.8 else None, 4)
        fr.text(x, 287, w, font("Black", 17), WHITE)
        if k > 0.9:
            fr.text(x, 302 - h + 18, str(s), font("Black", 22), WHITE)
    if t > 2.8:
        crown(fr, 100, 93, 32)
    pill(fr, "Maya wins!", GOLD, 330, 92, ease((t - 3.2) / 0.3), 28)
    icon(fr, 510, 130, 44, ease((t - 3.5) / 0.3))
    fr.caption("Most points wins!", "Keep playing for as long as your group wants.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 6.0), (slide3, 6.4), (slide4, 5.4)]
if __name__ == "__main__":
    kit_cli("handshake", SLIDES)
