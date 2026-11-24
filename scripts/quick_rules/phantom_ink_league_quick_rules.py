#!/usr/bin/env python3
"""Quick Rules carousel for Phantom Ink League (4-6 players; word is random, Sun Spirit picks a team)."""
from phantom_ink_quick_rules import *
from phantom_ink_quick_rules import answer, ask, eye, finish, icon, miss, pill, who

COVER = art(P + "phantom-ink-cover-black.png")


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.68)
    card(fr, COVER, 320, 250, 190, r=10)
    who(fr, "Priya", "Sun Spirit", SUN, SC, 130, 90, 92)
    who(fr, "Leo", "Moon Spirit", MOON, MC, 510, 90, 92)
    flip, front = flip_at(t, 3.0)
    fr.text(320, 46, "Secret word", font("Bold", 17), CREAM)
    if front:
        word_card(fr, "Toaster", 320, 96, 200 * flip + 4, 62, fill=CREAM, size=30)
    else:
        word_card(fr, "?", 320, 96, 200 * flip + 4, 62, fill=(60, 54, 44), ink=CREAM, size=30)
    for i, (n, tt, left) in enumerate([("Sam", 0.8, True), ("Alex", 1.4, True), ("Maya", 2.1, False), ("Jo", 2.1, False)]):
        x = (90 if left else 470) + 80 * (i % 2)
        k = ease((t - tt) / 0.4)
        col = SC if left else MC
        if k > 0:
            fr.rrect(x - 36, 216, 72, 52, 12, PANEL, outline=col, width=3)
            fr.text(x, 242, n, font("Black", 18), WHITE)
        else:
            fr.rrect(x - 36, 216, 72, 52, 12, None, outline=(90, 82, 66), width=2)
    pill(fr, "Picks teammates", SC, 130, 304, ease((t - 0.5) / 0.3), 15, ink=WHITE)
    pill(fr, "Everyone else", MC, 510, 304, ease((t - 1.9) / 0.3), 15, ink=WHITE)
    fr.caption("Both Spirits see the secret word", "First, the Sun Spirit picks teammates. Everyone else joins Moon.")
    return fr


def slide2(t):
    return ask(t, "Sun", "Sam", "Priya", SC, ["033", "014", "030", "026", "005", "024", "035"], (1, 3), 1,
               "The Spirit answers just one. The other team can't see the question.")


def slide3(t):
    return answer(t, "Sun", "Sam", SC, "026", "MORNING", 3, YPAPER, YCLUE, "Morning? Silencio!")


def slide4(t):
    return eye(t, "MORN", "Maya")


def slide5(t):
    return miss(t, "TOWEL", 2, "Maya", 62)


def slide6(t):
    return finish(t, "TOASTER", ("Sam", "Maya"), "If neither Medium gets it within 8 turns, both teams lose.")


SLIDES = [(slide1, 5.2), (slide2, 5.4), (slide3, 5.8), (slide4, 5.0), (slide5, 4.8), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("phantom_ink_league", SLIDES)
