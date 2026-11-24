#!/usr/bin/env python3
"""Quick Rules carousel for Groupthink."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
SUNSET = art(BASE + "group_u8ce9t.jpg", 700)
SHEEP = art(BASE + "sheep_rk4hiw.jpg", 500)
APPLE = art(BASE + "unique_zseprf.png", 500)
APPLE = APPLE.crop((int(APPLE.width * .18), int(APPLE.height * .42), int(APPLE.width * .82), APPLE.height))
CREAM = (255, 255, 228)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
ANS = [("Christmas", ["Priya", "Sam", "Maya"]), ("Halloween", ["Alex", "Jo"]), ("Thanksgiving", ["Leo"])]
COLX = [120, 320, 520]
START = [25, 30, 15, 20, 10, 20]


def ask(fr, s, y=44, size=20):
    f = font("Black", size)
    w = fr.textw(s, f) + 46
    fr.shadow_rrect(320 - w / 2, y - 21, w, 42, 12, CREAM, INK, 2)
    fr.text(320, y, s, f, INK)


def chip(fr, name, cx, cy, k=1.0, w=96):
    if k <= 0.05:
        return
    z = back(k)
    fr.shadow_rrect(cx - w * z / 2, cy - 14 * z, w * z, 28 * z, 14 * z, NAMES[name], WHITE, 2)
    if z > 0.8:
        fr.text(cx, cy, name, font("Black", 15), WHITE)


def col(fr, i, label, names, t, t0, glow=None, dim=False, base=232, xs=COLX):
    """An answer with the players who gave it stacked on top, one by one."""
    x, k = xs[i], ease((t - t0) / 0.3)
    if k <= 0.05:
        return
    z = back(k)
    c = mix(CREAM, (90, 90, 90), 0.55) if dim else CREAM
    fr.shadow_rrect(x - 88 * z, base - 20 * z, 176 * z, 40 * z, 10, c, glow or INK, 4 if glow else 2)
    if z > 0.8:
        fr.text(x, base, label, fit(fr, label, "Black", 20, 160), INK)
    for j, n in enumerate(names):
        chip(fr, n, x, base - 40 - 32 * j, ease((t - t0 - 0.35 - 0.3 * j) / 0.25))


def scores(fr, vals, gold=(), badges=None, **kw):
    seats(fr, list(zip(WHO, vals)), y=266, h=86, x0=30, w=580, gold=gold, **kw)
    for i, (s, c, k) in (badges or {}).items():      # above the seat's corner, clear of the name
        pill(fr, s, c, 30 + i * 98.3 + 76, 270, k, 12)


def slide1(t):
    fr = Frame()
    table(fr, SUNSET, h=346, dark=0.4)
    ask(fr, "Name your favorite holiday!", 48, 23)
    typed(fr, "Submit your answer", "Christmas", t, 1.4, 130, 90, 380, 9)
    speech(fr, "What will everyone else say?", 320, 222, ease((t - 0.5) / 0.3), tail="up", maxw=260, size=18)
    for i, w in enumerate(WHO):
        x = 78 + i * 97
        chip(fr, w, x, 312, 1, 86)
        if t > 2.6 + 0.25 * [2, 0, 3, 1, 4, 5][i]:
            fr.ellipse(x, 280, 12, 12, GREEN, WHITE, 2)
            fr.d.line([(S(x - 5), S(280)), (S(x - 1), S(285)), (S(x + 6), S(275))], fill=WHITE, width=S(3))
    fr.caption("Guess the popular answer", "Match the crowd! Spell it the same way or it won't count.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, SUNSET, h=346, dark=0.4)
    ask(fr, "Name your favorite holiday!", 44)
    up = t > 4.2
    for i, (s, ns) in enumerate(ANS):
        col(fr, i, s, ns, t, 0.3 + 1.0 * i, GOLD if i == 0 and t > 3.6 else None, dim=i and t > 3.6)
    k = window(t, 4.2, 6.4)
    v = [s + (10 if up and w in ANS[0][1] else 0) for s, w in zip(START, WHO)]
    scores(fr, v, badges={i: ("+10", GREEN, k) for i in (0, 1, 3)} if k else None)
    pill(fr, "Most popular!", GOLD, 120, 92, ease((t - 3.6) / 0.3), 16)
    fr.caption("Most popular answer: +10", "Everyone who gave it scores 10 points.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, SUNSET, h=346, dark=0.4)
    card(fr, APPLE, 520, 102, 124, 76, scale=ease((t - 0.8) / 0.3))
    ask(fr, "Name your favorite holiday!", 44)
    for i, (s, ns) in enumerate(ANS):
        col(fr, i, s, ns, 9, 0, RED if i == 2 and t > 1.0 else None, dim=i < 2 and t > 1.0)
    up = t > 2.2
    v = [s + (10 if w in ANS[0][1] else 0) for s, w in zip(START, WHO)]
    v[4] -= 5 if up else 0
    k = window(t, 2.2, 4.8)
    pill(fr, "Least popular!", RED, 520, 152, ease((t - 1.0) / 0.3), 16)
    scores(fr, v, badges={4: ("-5", RED, k)} if k else None)
    fr.caption("Least popular answer: -5", "Everyone who gave it loses 5 points. So blend in!")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, SHEEP, h=346, dark=0.35)
    ask(fr, "Which of these people would make the best escape room partner?", 44, 17)
    xs = [190, 450]
    for i, (s, ns) in enumerate([("Maya", ["Sam", "Leo", "Alex"]), ("Alex", ["Priya", "Maya", "Jo"])]):
        col(fr, i, s, ns, t, 0.4 + 0.2 * i, base=236, xs=xs)
    pill(fr, "3 votes each: it's a tie!", WHITE, 320, 284, ease((t - 2.2) / 0.3), 20)
    pill(fr, "Nobody wins or loses points", GOLD, 320, 328, ease((t - 3.0) / 0.3), 18)
    fr.caption("Ties don't count", "Some questions are votes, even about your own group!")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, SUNSET, h=346, dark=0.4)
    confetti(fr, t, 3.4, h=330)
    up = t > 1.2
    vals = [45, 70 if up else 60, 35, 50 if up else 40, 15, 45 if up else 35]
    fr.rrect(40, 30, 560, 220, 16, (28, 34, 52))
    fr.text(548, 46, "70", font("Black", 18), GOLD)
    fr.rrect(546, 58, 4, 184, 2, GOLD)
    k = ease((t - 1.2) / 0.7)
    old = [45, 60, 35, 40, 15, 35]
    for i, w in enumerate(WHO):
        y = 72 + i * 31
        v = lerp(old[i], vals[i], k)
        fr.text(112, y, w, font("Black", 16), WHITE, "rm")
        fr.rrect(124, y - 11, 424 * v / 70, 22, 8, NAMES[w], GOLD if i == 1 and t > 2.4 else None, 3)
        fr.text(124 + 424 * v / 70 - 10, y, str(int(round(v))), font("Black", 15), WHITE, "rm")
    kk = window(t, 1.2, 3.2)
    for i in (1, 3, 5):
        pill(fr, "+10", GREEN, 575, 72 + i * 31, kk, 13)
    if t > 2.4:
        crown(fr, 576, 102) if t > 3.2 else None
    pill(fr, "Priya wins!", GOLD, 320, 302, ease((t - 3.4) / 0.3), 28)
    fr.caption("First to 70 points wins!", "Didn't answer? You can't gain or lose points that question.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 6.6), (slide3, 5.2), (slide4, 5.0), (slide5, 5.6)]
if __name__ == "__main__":
    kit_cli("groupthink", SLIDES)
