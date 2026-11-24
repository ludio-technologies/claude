#!/usr/bin/env python3
"""Quick Rules carousel for Dodgeball League: 3 vs 3 with captains, same court rules."""
import dodgeball_quick_rules as d
from dodgeball_quick_rules import *

CAP = {"Sam": GRN, "Priya": BLU}


def slide0(t):
    """First to click ME! captains a team, then Green's captain picks two teammates."""
    fr = Frame()
    table(fr, color=(70, 74, 84), h=344)
    first = t < 2.0
    who = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
    col = {}
    if t > 1.2:
        col["Sam"] = GRN
    if t > 2.7:
        col["Priya"] = BLU
    for n, t0 in (("Maya", 4.1), ("Leo", 4.7)):
        if t > t0:
            col[n] = GRN
    if t > 5.4:
        col["Alex"] = col["Jo"] = BLU
    for i, n in enumerate(who):
        x, y = 118 + 202 * (i % 3), 222 + 84 * (i // 3)
        c = col.get(n, (100, 106, 120))
        fr.rrect(x - 88, y - 32, 176, 64, 14, c, outline=GOLD if n in ("Sam", "Priya") and n in col else None, width=4)
        fr.text(x, y - (9 if n in CAP and n in col else 0), n, font("Black", 22), INK if c == BLU else WHITE)
        if n in CAP and n in col:
            fr.text(x, y + 15, "Captain", font("Bold", 15), INK if c == BLU else WHITE)
    if t < 1.5 or 1.6 < t < 3.0:
        vote(fr, "Who is the Green Captain?" if t < 1.5 else "Who is the Blue Captain?", ["ME!"], picked=0 if 1.0 < t < 1.5 or t > 2.5 else None,
             x=150, y=40, w=340, colors={0: GRN if t < 1.5 else (60, 110, 170)})
    else:
        pill(fr, "Sam, choose your teammates!", WHITE, 320, 96, window(t, 3.2, 5.4), 19, ink=INK)
        pill(fr, "3 vs 3!", GOLD, 320, 96, ease((t - 5.5) / 0.3), 26)
    if t < 2.4:
        Glide(SAM, (-140, 120), [(1.0, (440, 118))], (-140, 120), 2.0).draw(fr, t)
    else:
        Glide(SAM, (-140, 320), [(4.0, (178, 312)), (4.6, (382, 312))], (-140, 340), 5.6).draw(fr, t)
    Glide(PRIYA, (W + 60, 120), [(2.5, (440, 118))], (W + 60, 200), 3.4).draw(fr, t)
    cap(fr, "Two captains, teams of three", "The Green captain picks two teammates. Everyone else is Blue.")
    return fr


SLIDES = [(slide0, 6.6)] + d.SLIDES[:5]
if __name__ == "__main__":
    kit_cli("dodgeball_league", SLIDES)
