#!/usr/bin/env python3
"""Quick Rules carousel for Hot Take."""
from party_kit import *

B = CLOUD + "images/zee_games/hot_take/"
WALL, BACK = art(B + "wallpaper.jpg", 700), art(B + "cardback.png")
A = lambda n: art(B + f"award_{n:02d}.png")
BOLD, TECH, WATCH, BIG, GALAXY, CHAOS, BIT = A(1), A(2), A(3), A(8), A(14), A(10), A(12)
ORANGE = (255, 122, 61)
Q = "Is a hot dog a sandwich?\nDefend your answer."
SIDE = [("Sam", 254), ("Alex", 380), ("Maya", 506)]      # everyone but the speaker, across the bottom
SEAT = (20, 14, 200, 342)


def stage(fr, speaker="Priya"):
    """The hot seat on the left, like the live game."""
    table(fr, WALL, 20, 14, 600, 342, dark=0.0)
    cam(fr, speaker, 34, 62, 176, 190, border=ORANGE)
    pill(fr, "HOT SEAT", ORANGE, 122, 62, 1, 16, ink=INK)


def question(fr, k=1.0):
    text_card(fr, Q, 232, 34, 372, 84, 21, head="THE QUESTION", head_col=ORANGE, k=k)


def crowd(fr, y=252, h=92, dim=0.0):
    for n, x in SIDE:
        cam(fr, n, x, y, 100, h, dim=dim)


def slide1(t):
    fr = Frame()
    stage(fr)
    question(fr, (t - 0.4) / 0.4)
    crowd(fr)
    speech(fr, "Yes! It's bread with stuff inside.", 350, 172, (t - 1.5) / 0.3, size=19, tail=None, maxw=190)
    if t > 1.5:
        fr.d.polygon([(S(220), S(176)), (S(252), S(162)), (S(252), S(184))], fill=WHITE)
    timer(fr, timer_str(75 - max(0, t - 1.2) * 2), 89, 270)
    fr.caption("Take the hot seat", "You get 75 seconds to answer out loud and defend it. No typing.")
    return fr


def slide2(t):
    fr = Frame()
    stage(fr)
    question(fr)
    crowd(fr)
    speech(fr, "So is a taco one too?", 296, 196, window(t, 0.5, 4.4), size=16, maxw=90)
    speech(fr, "No chance!", 430, 204, window(t, 1.3, 4.4), size=16, maxw=100)
    speech(fr, "And a burrito?", 556, 196, window(t, 2.1, 4.4), size=16, maxw=90)
    timer(fr, timer_str(48 - t * 2), 89, 262)
    button(fr, "I'VE SAID MY PIECE", 122, 322, 180, 40, (211, 211, 211), INK, 4.2 < t < 4.4)
    pill(fr, "Done!", GREEN, 430, 188, (t - 4.5) / 0.3, 20)
    Glide(("Priya", NAMES["Priya"]), (-140, 340), [(4.2, (150, 328))]).draw(fr, t)
    fr.caption("The table argues back", "Heckle, argue and ask follow-ups until the speaker is done.")
    return fr


HAND = [TECH, GALAXY, BIT, WATCH, BOLD]


def slide3(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 342, dark=0.0)
    fr.text(320, 42, "Sam's secret hand", font("Black", 20), WHITE)
    spots = [(130, 120), (320, 120), (510, 120), (225, 236), (415, 236)]
    lift = [i for i, at in ((1, 2.0), (4, 3.2)) if t >= at]
    for i, im in enumerate(HAND):
        x, y = spots[i]
        card(fr, im, x, y - (6 if i in lift else 0), 176, scale=back((t - 0.12 * i) / 0.35), glow=GOLD if i in lift else None)
    n = len(lift)
    given = clamp01((t - 4.5) / 0.3)
    if not given:
        button(fr, "CONFIRM", 320, 322, 160, 40, GREEN if n else GRAY, INK, 4.3 < t < 4.5)
    pill(fr, f"{n} of 2", WHITE, 470, 322, 1.0 if n else 0, 17)
    pill(fr, "For Priya", ORANGE, 170, 322, 1, 17, ink=INK)
    pill(fr, "Given!", GREEN, 320, 322, given, 20)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 300), [(2.0, (262, 132)), (3.2, (452, 246)), (4.3, (340, 324))], (W + 60, 360), 5.2).draw(fr, t)
    fr.caption("Give up to two awards", "Everyone else holds five award cards. Pick what fits, or give none.")
    return fr


GIVE = [(BOLD, 304, 0.0), (GALAXY, 304, 0.2), (TECH, 430, 0.8)]


def slide4(t):
    fr = Frame()
    stage(fr)
    crowd(fr)
    got = sum(t >= 2.6 + 0.5 * i for i in range(3))
    pill(fr, "No awards", (90, 96, 112), 556, 226, (t - 1.4) / 0.3, 15)
    pill(fr, f"Awards: {got}", GOLD, 122, 284, 1.0 if got else 0, 18)
    for i, (im, x, d) in enumerate(GIVE):
        src = (x, 214 - (44 if i == 1 else 0))
        x2, y2 = fly(t, 2.1 + 0.5 * i, src, (304 + 120 * i + 6, 86), 0.5)

        card(fr, im, x2, y2, 112, scale=back((t - 0.4 - d) / 0.35))
    if t > 4.0:
        arrow(fr, (300, 250), (212, 190), (t - 4.0) / 0.4, NAMES["Sam"])
        arrow(fr, (424, 250), (212, 220), (t - 4.2) / 0.4, NAMES["Alex"])
    if t > 2.2:
        fr.text(424, 40, "Priya's awards", font("Black", 19), WHITE)
    fr.caption("The speaker collects them all", "Arrows show who gave what. Givers draw back up to five cards.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 342, dark=0.0)
    order = ["Priya", "Sam", "Alex", "Maya"]
    tops, counts = [GALAXY, CHAOS, BIG, BIT], [3, 4, 2, 5]
    step = min(3, int(t / 1.0))
    for i, n in enumerate(order):
        x = 34 + i * 146
        on = i == step and t < 4.0
        cam(fr, n, x, 64, 134, 128, border=ORANGE if on else None)
        if on:
            pill(fr, "HOT SEAT", ORANGE, x + 67, 64, 1, 14, ink=INK)
        if t >= i + 0.55:
            k = back((t - i - 0.55) / 0.3)
            pile(fr, tops[i], x + 65, 242, 118 * k)
            pill(fr, f"Awards: {counts[i]}", GOLD, x + 67, 298, 1, 15)
    pill(fr, "No points. Just bragging rights!", WHITE, 320, 333, (t - 4.2) / 0.3, 18)
    confetti(fr, t, 4.2, h=40)
    fr.caption("There is no winner", "The hot seat moves every round, until the host ends the game.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.8), (slide3, 5.6), (slide4, 5.6), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("hot_take", SLIDES)
