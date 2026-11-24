#!/usr/bin/env python3
"""Quick Rules carousel for Fishbowl League: Fishbowl with 4-6 players, 15 cards per team,
teams picked by the host and its own phrase deck."""
from fishbowl_quick_rules import *
from fishbowl_quick_rules import make, play_area, TEAM

BANNER = art(F + "fishbowl_league_banner.png")


def slide0(t):
    fr = Frame()
    play_area(fr)
    card(fr, BANNER, 108, 184, 140)
    who = ["Sam", "Priya", "Alex", "Maya"]
    pick = {"Sam": 1.3, "Priya": 2.1}
    fr.text(400, 40, "Choose Red team", font("Black", 20), (70, 58, 20))
    for i, w in enumerate(who):
        red, done = w in pick and t >= pick[w], t >= 3.0
        col = TEAM["Red"] if red else TEAM["Blue"] if done else None
        x, y = 206 + 204 * (i % 2), 62 + 134 * (i // 2)
        cam(fr, w, x, y, 190, 120, border=col, label="Host" if i == 0 else None, label_col=WHITE)
        if red or done:
            pill(fr, "Red" if red else "Blue", TEAM["Red"] if red else TEAM["Blue"], x + 156, y + 24,
                 ease((t - (pick[w] if red else 3.0)) / 0.3), 15, ink=WHITE if red else INK)
    pill(fr, "Everyone else is Blue", TEAM["Blue"], 400, 336, ease((t - 3.0) / 0.3), 17)
    Glide(("Sam", NAMES["Sam"]), (-140, 300), [(1.3, (300, 120)), (2.1, (500, 120))], (-140, 320), 3.4).draw(fr, t)
    fr.caption("The host picks the teams", "4 to 6 players. The host chooses Red, or picks Random.")
    return fr


G = dict(n=15, cards=dict(a="league/Fishbowl_League-0056", b="league/Fishbowl_League-0073", c="league/Fishbowl_League-0060",
                          d="league/Fishbowl_League-0044", e="league/Fishbowl_League-0052"),
         clue1="A jungle bird with a huge, colorful beak!", ans1="Toucan!", ans3="Stapler!",
         r1="Roll a ball and knock down ten pins", r2="Pins",
         score={"Red": (15, 12, 15), "Blue": (11, 15, 13)})
SLIDES = [(slide0, 5.0)] + make(G)
if __name__ == "__main__":
    kit_cli("fishbowl_league", SLIDES)
