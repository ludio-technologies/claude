#!/usr/bin/env python3
"""Quick Rules carousel for Grunt! Live game: the Bard holds an easy card, a hard card and Pass."""
from party_kit import *

GR = CLOUD + "images/grunt/"
C = lambda n: art(GR + f"cards/{n}.png")
WALL = art(GR + "wallpaper.jpg", 700)
BANNER = art(GR + "banner.png")
PASS, EASY, HARD = C("pass"), art(GR + "easy_cardback.png"), art(GR + "hard_cardback.png")
REDC, BLUEC = (216, 50, 50), (78, 193, 208)
TIGER, PENGUIN, ELEPHANT, OCTOPUS, MELON = (C(f"easy_{n}") for n in ("026", "027", "029", "028", "022"))
TROJAN, EIFFEL, QUANTUM, DREAM, DOTS = (C(f"hard_{n}") for n in ("020", "010", "005", "050", "120"))
HX = (240, 356, 472)


def base(fr, red, blue, active="Red Clan"):
    table(fr, WALL, 20, 58, 600, 296, dark=0.62)
    team_pills(fr, [("Red Clan", red, REDC), ("Blue Clan", blue, BLUEC)])
    if active:
        fr.rrect(20 if active == "Red Clan" else 326, 14, 294, 36, 18, None, outline=WHITE, width=3)


def bards(fr, y=72, guess="Priya", bard="Sam", col=REDC, h=122):
    cam(fr, bard, 34, y + 6, 136, h, border=col, label="Red Bard" if col == REDC else "Blue Bard", label_col=col)
    cam(fr, guess, 34, y + 142, 136, h + 8, border=col)


def cards3(fr, t, easy, hard, gl=None, t0=0.0, y=152, hide=(), w=104):
    for j, im in enumerate((easy, hard, PASS)):
        if j not in hide:
            card(fr, im, HX[j], y, w, scale=back((t - t0 - 0.1 * j) / 0.3) if t > t0 else 0.01, glow=GOLD if j == gl else None)



def slide1(t):
    fr = Frame()
    base(fr, 1 if t > 4.2 else 0, 0)
    bards(fr)
    cards3(fr, t, TIGER, EIFFEL, gl=0 if t > 3.6 else None)
    speech(fr, "Big cat with black stripes!", 330, 256, ease((t - 1.0) / 0.3), tail=None, size=20, maxw=280)
    speech(fr, "Tiger!", 240, 314, ease((t - 2.6) / 0.3), tail=None, size=20)
    pill(fr, "+1", GREEN, 336, 314, ease((t - 4.2) / 0.3), 24, ink=WHITE)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 300), [(3.8, (262, 190))], (W + 60, 330), 5.0).draw(fr, t)
    fr.caption("Use one-syllable words only", "The Bard describes a word and the clan shouts out guesses.")
    return fr


def slide2(t):
    fr = Frame()
    base(fr, 4 if t > 4.0 else 1, 0)
    bards(fr)
    e, h = ELEPHANT, TROJAN
    if t < 4.0:
        cards3(fr, t, e, h, gl=1 if t > 3.5 else None)
    elif t < 5.0:
        x, y = fly(t, 4.0, (HX[1], 152), (HX[1], 300), 0.5)
        card(fr, h, x, y, lerp(104, 62, ease((t - 4.0) / 0.5)))
        x, y = fly(t, 4.0, (HX[0], 152), (HX[2], 300), 0.5)
        card(fr, e, x, y, lerp(104, 62, ease((t - 4.0) / 0.5)))
    if t >= 5.0:
        card(fr, h, HX[1], 300, 62)
        card(fr, e, HX[2], 300, 62)
        cards3(fr, t, OCTOPUS, QUANTUM, t0=5.0)
    if t >= 4.5:
        pill(fr, "Guessed", GREEN, 280, 300, ease((t - 4.5) / 0.3), 15, ink=WHITE)
        pill(fr, "Skipped", GRAY, 552, 300, ease((t - 4.5) / 0.3), 15, ink=INK)
    speech(fr, "Gift made of wood. Men hid in it!", 368, 252, window(t, 1.0, 4.0), tail=None, size=18, maxw=330)
    speech(fr, "Trojan horse!", 280, 314, window(t, 2.4, 4.0), tail=None, size=18)
    pill(fr, "+3", GREEN, HX[1], 152, window(t, 4.0, 5.0), 24, ink=WHITE)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 300), [(3.8, (376, 190))], (W + 60, 330), 4.8).draw(fr, t)
    fr.caption("Easy or hard? Your call", "Easy cards are 1 point. Hard cards are 3. The other is skipped.")
    return fr


def slide3(t):
    fr = Frame()
    base(fr, 3 if t > 2.6 else 4, 0)
    bards(fr)
    if t < 2.6:
        cards3(fr, t, OCTOPUS, QUANTUM, gl=2 if t > 2.3 else None)
    else:
        for j, im in enumerate((OCTOPUS, QUANTUM)):
            x, y = fly(t, 2.6, (HX[j], 152), (330 + 66 * j, 300), 0.5)
            card(fr, im, x, y, lerp(104, 62, ease((t - 2.6) / 0.5)))
        pill(fr, "Both skipped", GRAY, 510, 300, ease((t - 3.1) / 0.3), 15, ink=INK)
    if t >= 3.6:
        cards3(fr, t, MELON, DREAM, t0=3.6)
    speech(fr, "Um...", 208, 252, ease((t - 0.9) / 0.25) if t < 2.4 else 0, tail=None, size=20)
    pill(fr, "-1", RED, HX[2], 152, window(t, 2.6, 3.7), 26, ink=WHITE)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 300), [(2.5, (496, 200))], (W + 60, 330), 3.8).draw(fr, t)
    fr.caption("Stuck? Pass for -1", "Both cards are skipped and the Bard gets two new ones.")
    return fr


def slide4(t):
    fr = Frame()
    base(fr, 2 if t > 4.2 else 3, 0)
    bards(fr)
    if t < 4.2:
        cards3(fr, t, PENGUIN, DOTS, gl=2 if t > 3.9 else None, y=144, w=94)
    else:
        cards3(fr, t, C("easy_034"), C("hard_003"), t0=4.6, y=144, w=94) if t > 4.6 else None
        pill(fr, "-1", RED, HX[2], 152, window(t, 4.2, 5.2), 26, ink=WHITE)
    speech(fr, "A frozen bird...", 258, 248, ease((t - 0.8) / 0.3) if t < 4.2 else 0, tail=None, size=20, maxw=240)
    cam(fr, "Alex", 372, 250, 116, 98, border=BLUEC)
    cam(fr, "Maya", 496, 250, 116, 98, border=BLUEC)
    if t < 4.2:
        pill(fr, "2 syllables: fro-zen", WHITE, 264, 292, ease((t - 1.7) / 0.3), 14)
    k = ease((t - 2.4) / 0.3) if t < 4.2 else 0
    speech(fr, "BAD!", 430, 236, k, size=24, col=RED, ink=WHITE)
    speech(fr, "BAD!", 554, 236, ease((t - 2.6) / 0.3) if t < 4.2 else 0, size=24, col=RED, ink=WHITE)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 300), [(4.1, (490, 186))], (W + 60, 330), 5.2).draw(fr, t)
    fr.caption("Too long? \"BAD!\"", "If the other clan catches a longer word, pass for -1.")
    return fr


def slide5(t):
    fr = Frame()
    red = 0 if t < 0.3 else min(14, int((t - 0.3) * 12))
    blue = 0 if t < 2.0 else min(11, int((t - 2.0) * 10))
    bl = t >= 1.8
    base(fr, red, blue, None if t > 3.4 else "Blue Clan" if bl else "Red Clan")
    if t > 4.6:
        confetti(fr, t, 4.6, y=58, h=296)
    for j, (nm, b, col, w) in enumerate((("Red", "Red Bard", REDC, "Sam"), ("Blue", "Blue Bard", BLUEC, "Alex"))):
        x = 36 + 106 * j
        on = (j == 1) == bl and t < 3.4
        cam(fr, w, x, 92, 98, 108, border=col if on else None, label=b, label_col=col, dim=0 if on or t >= 3.4 else 0.4)
    fr.paste(BANNER, 88, 226, w=104)
    sec = 90 - int((t - 0.1) * 52) if not bl else 90 - int((t - 1.8) * 56)
    if t < 3.4:
        pile(fr, EASY, 330, 180, 96)
        pile(fr, HARD, 460, 180, 96)
        timer(fr, timer_str(max(0, sec)), 362, 282)
    else:
        vote(fr, "How should we proceed?", ["Reset scores", "Keep scores", "I'M SO DONE"], 2 if t > 4.3 else None, ease((t - 3.4) / 0.3), x=264, y=92, w=330)
    pill(fr, "Red Clan wins!", GOLD, 429, 326, ease((t - 4.8) / 0.3), 20)
    if 3.4 < t:
        vx, vy = vote_row(264, 92, 330, 2)
        Glide(("Sam", NAMES["Sam"]), (-140, 340), [(4.3, (vx, vy - 10))], (-140, 360), 5.4).draw(fr, t)
    fr.caption("90 seconds each", "Then the host plays on or ends the game. Most points wins!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 6.4), (slide3, 5.2), (slide4, 6.0), (slide5, 6.8)]
if __name__ == "__main__":
    kit_cli("grunt", SLIDES)
