#!/usr/bin/env python3
"""Quick Rules carousel for Wisecrack."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
NEON = art(BASE + "neon_wallpaper_kztxzd.jpg", 700)
PINK = art(BASE + "pink_background_itobdl.jpg", 500)
FACE = art(BASE + "laughing_face_gykqkh.jpg", 400)
ROSE, PLUM = (255, 208, 215), (84, 30, 92)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]
PA = "The worst thing to pack for an international trip"
PB = "The reason I'm banned from self-checkout"
PC = "The New Year's resolution I'd keep for exactly three days"
LX, RX = 170, 470


def prompt(fr, s, y=46):
    f = fit(fr, s, "Black", 22, 540)
    w = fr.textw(s, f) + 44
    fr.shadow_rrect(320 - w / 2, y - 23, w, 46, 14, ROSE, INK, 2)
    fr.text(320, y, s, f, INK)


def chip(fr, name, cx, cy, w=84, faded=False):
    c = mix(NAMES[name], (60, 60, 70), 0.75) if faded else NAMES[name]
    fr.shadow_rrect(cx - w / 2, cy - 14, w, 28, 14, c, WHITE if not faded else GRAY, 2)
    fr.text(cx, cy, name, font("Black", 15), WHITE if not faded else (170, 172, 180))


def duel(fr, t, left, right, win=None, names=None, t0=-9):
    for x, s, i in ((LX, left, 0), (RX, right, 1)):
        k = ease((t - t0 - 0.3 * i) / 0.35)
        if k <= 0.05:
            continue
        z = back(k)
        w, h = 250 * z, 108 * z
        fr.shadow_rrect(x - w / 2, 142 - h / 2, w, h, 16, WHITE, GOLD if win == i else None, 6)
        if z > 0.8:
            fr.text(x, 142 if not names else 130, s, fit(fr, s, "Black", 24, 230), INK)
            if names:
                chip(fr, names[i], x, 170)
    if t > t0 + 0.7:
        fr.ellipse(320, 142, 25, 25, PLUM, WHITE, 2)
        fr.text(320, 142, "VS", font("Black", 19), WHITE)


def tally(fr, t, votes):
    """votes: [(time, name, side, 'ok'|'x')] chips fly up from the player row under an answer."""
    cnt = [0, 0]
    for vt, n, side, ok in votes:
        if ok:
            slot = cnt[side]
            cnt[side] += 1
        x0 = 72 + WHO.index(n) * 124
        if t < vt or not ok:
            chip(fr, n, x0, 320, faded=not ok and t >= vt)
            if not ok and t >= vt:
                fr.text(x0, 344, "doesn't count", font("Bold", 13), WHITE)
        else:
            x1 = (LX if side == 0 else RX) + (slot - 1) * 86
            x, y = fly(t, vt, (x0, 320), (x1, 218), 0.5)
            chip(fr, n, x, y, 80)
    return cnt


def slide1(t):
    fr = Frame()
    table(fr, PINK, h=346, dark=0.0)
    for i, (p, rows, a, t0) in enumerate([(PA, None, "A live lobster", 0.8), (PC, None, "No more karaoke", 2.6)]):
        y = 36 + 156 * i
        fr.shadow_rrect(60, y, 520, 138, 16, ROSE, INK, 2)
        fr.ellipse(60 + 34, y + 34, 18, 18, PLUM)
        fr.text(60 + 34, y + 34, str(i + 1), font("Black", 20), WHITE)
        fr.text(338, y + 34, p, fit(fr, p, "Black", 19, 450), INK)
        fr.rrect(90, y + 70, 460, 46, 10, WHITE)
        s = a[:max(0, int((t - t0) * 11))]
        if t >= t0:
            fr.text(320, y + 93, s + ("|" if int(t * 3) % 2 and len(s) < len(a) else ""), font("Black", 21), INK)
        else:
            fr.text(320, y + 93, "Submit your answer", font("Bold", 18), GRAY)
    fr.caption("Answer two prompts", "Each one pits you against another player's answer.")
    return fr


VA = [(1.9, "Maya", 0, True), (2.4, "Sam", 1, True), (2.9, "Leo", 0, True), (3.6, "Priya", 0, False), (3.6, "Alex", 1, False)]


def slide2(t):
    fr = Frame()
    table(fr, NEON, h=346, dark=0.3)
    prompt(fr, PA)
    duel(fr, t, "A live lobster", "40 loose meatballs", t0=0.3)
    tally(fr, t, VA)
    pill(fr, "Who wrote these?", WHITE, 320, 270, window(t, 0.7, 1.9), 16)
    pill(fr, "Priya and Alex wrote these", GOLD, 320, 270, ease((t - 3.7) / 0.3), 16)
    fr.caption("Vote for the funnier answer", "It's anonymous. The two writers' votes don't count.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, NEON, h=346, dark=0.3)
    prompt(fr, PA)
    duel(fr, 9, "A live lobster", "40 loose meatballs", 0, ("Priya", "Alex"))
    for i, n in enumerate(("Maya", "Leo")):
        chip(fr, n, LX - 44 + 88 * i, 218, 80)
    chip(fr, "Sam", RX, 218, 80)
    pill(fr, "2 votes: +20", GREEN, LX, 254, ease((t - 0.8) / 0.3), 18)
    pill(fr, "1 vote: +10", GREEN, RX, 254, ease((t - 1.6) / 0.3), 18)
    seats(fr, [("Sam", 0), ("Priya", 20 if t > 2.4 else 0), ("Alex", 10 if t > 2.4 else 0), ("Maya", 0), ("Leo", 0)],
          y=278, h=76, x0=34, w=572)
    fr.caption("Each vote is 10 points", "You score for every vote, even if your answer loses.")
    return fr


VB = [(0.8, "Sam", 0, True), (1.3, "Priya", 0, True), (1.8, "Alex", 0, True)]


def slide4(t):
    fr = Frame()
    table(fr, NEON, h=346, dark=0.3)
    prompt(fr, PB)
    duel(fr, 9, "I high-fived the scanner", "Too many coupons", 0 if t > 2.4 else None, ("Maya", "Leo") if t > 2.4 else None)
    up = t > 4.2
    if t < 2.4:
        tally(fr, t, VB)
        for n in ("Maya", "Leo"):
            chip(fr, n, 72 + WHO.index(n) * 124, 320, faded=True)
    else:
        for i, n in enumerate(("Sam", "Priya", "Alex")):
            chip(fr, n, LX + (i - 1) * 86, 218, 80)
        seats(fr, [("Sam", 0), ("Priya", 20), ("Alex", 10), ("Maya", 50 if up else 0), ("Leo", 0)], y=278, h=76, x0=34, w=572)
        pill(fr, "3 votes: +30", GREEN, 110, 256, ease((t - 2.8) / 0.3), 17)
        pill(fr, "Bonus: +20", GOLD, 250, 256, ease((t - 3.5) / 0.3), 17)
    fr.caption("Win every vote: 20 bonus points", "Everyone else has to pick your answer.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, NEON, h=346, dark=0.4)
    confetti(fr, t, 3.0, h=330)
    card(fr, FACE, 124, 184, 150, 150, r=20, scale=1 + (0.06 * math.sin(t * 9) if t > 3.0 else 0))
    for i, (n, s) in enumerate([("Maya", 60), ("Priya", 40), ("Alex", 30), ("Sam", 30), ("Leo", 10)]):
        k = ease((t - 0.3 - 0.45 * (4 - i)) / 0.35)
        if k <= 0.02:
            continue
        x, y = lerp(680, 226, k), 36 + i * 56
        fr.shadow_rrect(x, y, 370, 48, 14, ROSE, GOLD if i == 0 and t > 2.8 else INK, 5 if i == 0 and t > 2.8 else 2)
        chip(fr, n, x + 66, y + 24)
        fr.text(x + 340, y + 24, str(s), font("Black", 24), INK, "rm")
        if i == 0 and t > 2.8:
            crown(fr, x + 150, y + 25, 28)
    pill(fr, "Maya wins!", GOLD, 124, 296, ease((t - 3.0) / 0.3), 20)
    fr.caption("Most points wins!", "Play as many rounds as your group wants.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.8), (slide3, 4.8), (slide4, 6.0), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("wisecrack", SLIDES)
