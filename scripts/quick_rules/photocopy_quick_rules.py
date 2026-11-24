#!/usr/bin/env python3
"""Quick Rules carousel for Photocopy."""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "images/zee_games/photocopy/wallpaper.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
CYAN = (0, 150, 182)
COPY = ["copy1", "copy2", "copy3", "copy4", "copy5"]
SECS = [60, 45, 30, 20, 15]
X5 = [84 + 118 * i for i in range(5)]


def tbl(fr, h=340):
    table(fr, WALL, dark=0.06, h=h)


def clock(fr, x, y, sec, hot=False):
    timer(fr, "0:%02d" % sec if sec < 60 else "1:00", x, y, hot)


def slide1(t):
    fr = Frame()
    tbl(fr)
    k = ease((t - 1.4) / 2.6)
    word_card(fr, "a cowboy penguin", 138, 130, 188, 74, WHITE, INK, back((t - 0.2) / 0.4), 20, outline=CYAN)
    pill(fr, "Sam's prompt", NAMES["Sam"], 138, 76, ease(t / 0.3), 15)
    sheet(fr, 420, 188, 300, 296, "copy1", k)
    clock(fr, 520, 46, int(60 - 40 * clamp01((t - 1.2) / 3.6)))
    if 1.2 < t < 4.2:
        x, y = pen_tip("copy1", 420, 188, 255, k)
        pencil(fr, x, y, name("Sam"))
    pill(fr, "Everyone's is different!", WHITE, 138, 250, ease((t - 0.8) / 0.3), 16)
    fr.caption("Draw your creature", "You get a prompt and 60 seconds. Keep it bold and clear.")
    return fr


def slide2(t):
    fr = Frame()
    tbl(fr)
    gone = t > 2.6
    for x, lab in ((175, "Sam's drawing"), (465, "Priya's copy")):
        pill(fr, lab, NAMES[lab.split("'")[0]], x, 42, 1 if x < 300 or t > 2.9 else 0, 16, WHITE)
    sq, hid = flip_at(t, 2.4)
    if hid:
        sheet(fr, 175, 196, 250 * max(.05, sq), 270)
        if sq > 0.9:
            fr.text(175, 196, "Gone!", font("Black", 34), (170, 176, 188))
    else:
        sheet(fr, 175, 196, 250 * max(.05, sq), 270, "copy1" if sq > 0.9 else None, 1)
        secs = max(1, 6 - int(t / 0.4))
        pill(fr, "Priya sees it for %d" % secs, RED, 465, 190, 1, 22)
    if t > 2.9:
        k = ease((t - 3.1) / 2.2)
        sheet(fr, 465, 196, 250, 270, "copy2", k, scale=back((t - 2.8) / 0.3))
        if t < 5.5:
            x, y = pen_tip("copy2", 465, 196, 215, k)
            pencil(fr, x, y, name("Priya"))
    fr.caption("Copy it from memory", "You glimpse the picture for 6 seconds. You never see the prompt.")
    return fr


def chain(fr, shown, y=150, h=170, secs=True, glow=None):
    for i in range(5):
        z = clamp01(shown - i)
        if z > 0:
            sheet(fr, X5[i], y, 102, h, COPY[i], min(1.0, z * 1.2), label=WHO[i], col=NAMES[WHO[i]])
        if secs:
            on = z > 0
            s = "%ds" % SECS[i]
            pill(fr, s, (RED if SECS[i] < 30 else (241, 156, 90)) if on else (200, 206, 214), X5[i], y - h / 2 - 22, 1, 15)
        if i < 4 and shown > i + 1:
            x = X5[i] + 59
            fr.d.polygon([(S(x - 5), S(y - 8)), (S(x + 6), S(y)), (S(x - 5), S(y + 8))], fill=RED)


def slide3(t):
    fr = Frame()
    tbl(fr)
    up = max(0.0, (t - 0.2) / 0.95)
    chain(fr, up, y=200, h=190)
    pill(fr, "Who draws Sam's penguin next?", WHITE, 320, 44, 1, 16) if up < 5 else pill(fr, "It's a traffic cone!", GOLD, 320, 44, ease((up - 5) / 0.3), 18)
    fr.caption("Every copy gets less time", "Up to 5 drawings in a chain: 60, 45, 30, 20, then 15 seconds.")
    return fr


def slide4(t):
    fr = Frame()
    tbl(fr)
    word_card(fr, "a cowboy penguin", 320, 76, 230, 62, WHITE, INK, back(t / 0.4), 22, outline=CYAN)
    for i in range(5):
        z = back((t - 0.9 - 0.6 * i) / 0.35)
        sheet(fr, X5[i], 226, 104, 190, COPY[i], 1, label=WHO[i], col=NAMES[WHO[i]], scale=max(0, z))
    fr.caption("Watch it fall apart", "Each chain is revealed: the prompt, the original, every copy.")
    return fr


ALBUM = [COPY] + [[faded(d, lv) for lv in range(5)] for d in ("octopus", "cat", "bear", "fish", "dog")]
# everyone's vote (voter, album, time); nobody picks their own
VOTES = [(2, 0, 0.9), (1, 0, 1.4), (0, 1, 1.9), (3, 0, 2.3), (4, 1, 2.8), (5, 2, 3.2)]


def slide5(t):
    fr = Frame()
    tbl(fr, 350)
    done = t > 4.0
    for i, n in enumerate(WHO):
        x, y = 121 + 199 * (i % 3), 104 + 172 * (i // 3)
        win = done and i == 0
        fr.shadow_rrect(x - 92, y - 78, 184, 158, 12, (252, 252, 250), GOLD if win else (176, 182, 194), 5 if win else 2)
        for j, (dx, dy) in enumerate(((-58, -48), (0, -48), (58, -48), (-30, 10), (30, 10))):
            doodle(fr, ALBUM[i][j], x + dx, y + dy, 50, 1, 1.8)
        fr.rrect(x - 84, y + 48, 168, 24, 8, NAMES[n])
        fr.text(x - 76, y + 60, n + "'s", font("Bold", 15), WHITE, "lm")
        for j, (w, _, vt) in enumerate([v for v in VOTES if v[1] == i and t >= v[2]]):
            bx, r = x + 68 - 28 * j, 13 * back((t - vt) / 0.3)
            fr.ellipse(bx, y + 60, r, r, NAMES[WHO[w]], outline=WHITE, width=2)
            if r > 10:
                fr.text(bx, y + 60, WHO[w][:2] if w == 5 else WHO[w][0], font("Black", 13), WHITE)
    if done:
        confetti(fr, t, 4.0)
    pill(fr, "Favorite!", GOLD, 121, 30, ease((t - 4.0) / 0.3), 18)
    fr.caption("Vote for your favorite", "You can't pick your own album. No points, just laughs!")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 6.2), (slide3, 6.4), (slide4, 5.6), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("photocopy", SLIDES)
