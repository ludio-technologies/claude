#!/usr/bin/env python3
"""Quick Rules carousel for Rhyme Time."""
from party_kit import *

R = CLOUD + "images/rhyme_time/"
NOTES, BANNER = art(R + "wallpaper.jpg", 700), art(R + "banner_16x9.png", 600)
PURPLE, PRIME = (107, 70, 193), (226, 40, 40)
# Maya is the Prime Rhymer; truck x2, luck x3, puck x1
ANS = [("Sam", "truck"), ("Priya", "luck"), ("Alex", "luck"), ("Maya", "truck"), ("Leo", "puck"), ("Jo", "luck")]
POS = [(38 + (i % 3) * 192, 28 if i < 3 else 250) for i in range(6)]


def ctr(i):
    return POS[i][0] + 90, POS[i][1] + 46


def ring(fr, t, word=True, reveal=True, glow=None, dim=(), prime=None, pts=None, typing=False):
    """Six white cards around the prompt word, on the game's own wallpaper."""
    table(fr, NOTES, 20, 14, 600, 342, dark=0.0)
    if word:
        fr.rrect(190, 132, 260, 62, 31, PURPLE, outline=WHITE, width=3)
        fr.text(320, 162, "duck", font("Black", 40), WHITE)
    for i, (n, w) in enumerate(ANS):
        x, y = POS[i]
        shown = w if reveal else ("..." if typing else "Ready!")
        faded = i in dim
        c = (glow or {}).get(i)
        fr.rrect(x - 4, y - 4, 188, 100, 13, c or (PRIME if i == prime else (205, 205, 220)))
        fr.rrect(x, y, 180, 92, 10, (236, 236, 240) if faded else WHITE)
        fr.text(x + 90, y + 36, shown, font("Black" if reveal else "Bold", 30 if reveal else 20),
                (150, 150, 160) if faded or not reveal else INK)
        f = font("Bold", 15)
        tw = fr.textw(n, f) + 20
        fr.rrect(x + 90 - tw / 2, y + 62, tw, 23, 11, NAMES[n])
        fr.text(x + 90, y + 73.5, n, f, WHITE)
    for i, (s, col, k) in (pts or {}).items():
        x, y = POS[i]
        pill(fr, s, col, x + 156, y + (94 if i < 3 else 0), k, 20)


def slide1(t):
    fr = Frame()
    if t < 1.4:
        table(fr, NOTES, 20, 14, 600, 342, dark=0.0)
        k = back((t - 0.1) / 0.4)
        fr.paste(BANNER, 320, 150, 430, scale=max(0.05, min(k, 1.0)), center=True)
        pill(fr, "duck", PURPLE, 320, 316, (t - 0.5) / 0.3, 34)
    else:
        done = t > 4.0
        ring(fr, t, reveal=False, typing=not done)
        timer(fr, timer_str(30 - (t - 1.4) * 5), 287, 206, hot=t > 3.6)
    fr.caption("Rhyme with the word", "Everyone secretly types one rhyme. You have 30 seconds.")
    return fr


def slide2(t):
    fr = Frame()
    on = t > 1.2
    g = {0: GOLD, 3: GOLD} if on else None
    k = (t - 2.0) / 0.3
    ring(fr, t, glow=g, dim=(1, 2, 4, 5) if on else (), pts={0: ("+3", GOLD, k), 3: ("+3", GOLD, k)})
    pill(fr, "Exactly two!", GOLD, 320, 219, (t - 2.6) / 0.3, 18)
    fr.caption("Match exactly one player: 3 points", "Sam and Maya both said truck, and nobody else did.")
    return fr


def slide3(t):
    fr = Frame()
    a, b = t > 0.8, t > 3.0
    g = {1: BLUE, 2: BLUE, 5: BLUE} if a and not b else {4: (120, 120, 130)} if b else None
    k = (t - 1.4) / 0.3
    pts = {i: ("+1", BLUE, k) for i in (1, 2, 5)}
    pts[4] = ("0", (120, 120, 130), (t - 3.6) / 0.3)
    ring(fr, t, glow=g, dim=(0, 3) if a else (), pts=pts)
    if a and not b:
        pill(fr, "A crowd", BLUE, 320, 219, (t - 1.8) / 0.3, 18)
    pill(fr, "All alone", (120, 120, 130), 320, 219, (t - 3.8) / 0.3, 18)
    fr.caption("Too many matches? Just 1 point", "And if nobody else says your rhyme, you get nothing.")
    return fr


def slide4(t):
    fr = Frame()
    k = (t - 3.4) / 0.3
    ring(fr, t, prime=3, glow={0: GREEN} if t > 2.2 else None, dim=(1, 2, 4, 5) if t > 2.2 else (),
         pts={3: ("+3", GOLD, (t - 1.4) / 0.3), 0: ("+3 +2", GREEN, k) if t > 3.4 else ("+3", GOLD, (t - 1.4) / 0.3)})
    pill(fr, "Prime Rhymer", PRIME, 106, 220, (t - 0.4) / 0.3, 18)
    pill(fr, "Sam matched Maya!", GREEN, 420, 219, (t - 2.2) / 0.3, 17)
    fr.caption("Match the Prime Rhymer: +2", "One player each round has a red border. Matching them is a bonus.")
    return fr


FINAL = [("Sam", 22), ("Priya", 15), ("Alex", 12), ("Maya", 19), ("Leo", 9), ("Jo", 14)]


def slide5(t):
    fr = Frame()
    table(fr, NOTES, 20, 14, 600, 342, dark=0.0)
    confetti(fr, t, 4.0)
    end = t >= 4.0
    cur = int(t / 0.6)
    for i, (n, s) in enumerate(FINAL):
        x, y = 50 + (i % 3) * 186, 30 + (i // 3) * 164
        on = not end and i == cur
        cam(fr, n, x, y, 168, 122, border=PRIME if on else GOLD if end and i == 0 else None)
        if on:
            pill(fr, "Prime Rhymer", PRIME, x + 84, y + 136, 1, 15)
        if end:
            pill(fr, f"{s} points", GOLD if i == 0 else PURPLE, x + 84, y + 136, (t - 4.0) / 0.3, 16)
        if end and i == 0:
            crown(fr, x + 84, y + 10, 40 * back((t - 4.2) / 0.3))
    fr.caption("Everyone gets to be Prime", "Then you vote to keep playing or stop. Most points wins!")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.0), (slide3, 5.6), (slide4, 5.6), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("rhyme_time", SLIDES)
