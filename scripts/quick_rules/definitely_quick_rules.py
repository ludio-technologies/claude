#!/usr/bin/env python3
"""Quick Rules carousel for Definitely."""
from party_kit import *

B = CLOUD + "images/zee_games/definitely/"
WALL, BOARD = art(B + "wallpaper.jpg", 700), art(B + "board.jpg", 700)
YELLOW, CREAM, DARK, TRUE = (224, 179, 65), (255, 248, 228), (30, 58, 52), (86, 200, 120)
# zarf is the word on the game's banner (it isn't in the prompt bank).
CARDS = [("A small Persian warship", "Sam"), ("A messy knot in a tie", "Priya"),
         ("A holder for a hot coffee cup", "THE TRUTH"), ("A frozen patch of road", "Maya"),
         ("The sound of a stuck zipper", "Alex")]
SIDES = {"Sam": (30, 62), "Priya": (30, 208), "Alex": (502, 62), "Maya": (502, 208)}


def cams(fr, border=None, scores=None, badges=None):
    for n, (x, y) in SIDES.items():
        cam(fr, n, x, y, 108, 100, border=(border or {}).get(n))
        if scores:
            fr.text(x + 54, y + 118, f"{scores[n]} points", font("Black", 16), WHITE)
        if badges and n in badges:
            pill(fr, badges[n][0], badges[n][1], x + 98, y + 4, badges[n][2], 17)


def rows(fr, t, pop=False, shown=(), truth=False, pick=None):
    for i, (s, who) in enumerate(CARDS):
        y = 64 + i * 56
        k = back((t - 0.15 * i) / 0.35) if pop else 1
        if k <= 0.05:
            continue
        real = i == 2 and truth
        w = 340 * k
        fr.shadow_rrect(320 - w / 2, y, w, 48, 9, TRUE if real else CREAM, GOLD if pick == i else None, 4)
        if k < 0.85:
            continue
        fr.ellipse(172, y + 24, 13, 13, DARK)
        fr.text(172, y + 24, str(i + 1), font("Black", 15), WHITE)
        named = i in shown or real
        fr.text(330, y + (16 if named else 24), s, fit(fr, s, "Bold", 18, 270), INK)
        if named:
            f = font("Black", 13)
            tw = fr.textw(who, f) + 18
            c = NAMES.get(who, (20, 110, 60))
            fr.rrect(330 - tw / 2, y + 28, tw, 17, 8, c)
            fr.text(330, y + 36.5, who, f, WHITE)


def head(fr, s="zarf: what does this word mean?"):
    fr.text(320, 40, s, font("Black", 19), YELLOW)


def slide1(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 342, dark=0.0)
    cats = [("Words", "What does it mean?"), ("People", "Who were they?"), ("Initials", "What do they stand for?"),
            ("Movies", "What is it about?"), ("Laws", "What does it forbid?")]
    for i, (c, q) in enumerate(cats):
        k = back((t - 0.25 * i) / 0.35)
        if k <= 0.05:
            continue
        x, y = [(40, 34), (230, 34), (420, 34), (135, 132), (325, 132)][i]
        on = t > 2.4 and i == 0
        fr.shadow_rrect(x + 90 - 90 * k, y, 180 * k, 84, 10, CREAM, GOLD if on else None, 5)
        if k > 0.85:
            fr.text(x + 90, y + 30, c, font("Black", 24), DARK)
            fr.text(x + 90, y + 60, q, fit(fr, q, "Bold", 16, 168), (90, 96, 90))
    if t > 2.9:
        k = back((t - 2.9) / 0.35)
        fr.shadow_rrect(320 - 150 * k, 236, 300 * k, 104, 12, CREAM, YELLOW, 4)
        if k > 0.85:
            fr.text(320, 272, "zarf", font("Black", 40), DARK)
            fr.text(320, 316, "What does this word mean?", font("Bold", 18), (90, 96, 90))
    fr.caption("Every prompt is real", "Nobody is told the answer. The game keeps it secret.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 342, dark=0.0)
    timer(fr, timer_str(60 - t * 4), 540, 26)
    who = [("Sam", 0, 0.5), ("Priya", 1, 0.9), ("Alex", 4, 0.7), ("Maya", 3, 1.1)]
    for j, (n, ci, t0) in enumerate(who):
        x, y = 44 + (j % 2) * 284, 74 + (j // 2) * 138
        fr.shadow_rrect(x, y, 268, 120, 14, PANEL, mix(PANEL, WHITE, 0.3), 2)
        f = font("Bold", 16)
        tw = fr.textw(n, f) + 22
        fr.rrect(x + 14, y + 12, tw, 26, 13, NAMES[n])
        fr.text(x + 14 + tw / 2, y + 25, n, f, WHITE)
        fr.rrect(x + 14, y + 50, 240, 52, 10, CREAM)
        s = CARDS[ci][0][:max(0, int((t - t0) * 10))]
        fr.text(x + 134, y + 76, s, fit(fr, CARDS[ci][0], "Bold", 18, 220), INK)
        if t > t0 + len(CARDS[ci][0]) / 10 + 0.3:
            pill(fr, "Submitted", GREEN, x + 210, y + 25, (t - t0 - len(CARDS[ci][0]) / 10 - 0.3) / 0.25, 14)
    fr.text(300, 42, "zarf: what does this word mean?", font("Black", 20), YELLOW)
    fr.caption("Write a convincing fake", "You have 60 seconds to make up an answer that sounds real.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, BOARD, 20, 14, 600, 342, dark=0.0)
    if 1.6 < t < 3.0:
        fr.text(320, 40, "Your own bluff scores nothing", font("Black", 19), WHITE)
    else:
        head(fr)
    cams(fr)
    rows(fr, t, pop=True, pick=0 if t >= 3.4 else None)
    pill(fr, "Voted", WHITE, 84, 324, (t - 3.5) / 0.25, 14)
    for n, d in (("Maya", 2.2), ("Sam", 2.8), ("Alex", 4.0)):
        x, y = SIDES[n]
        pill(fr, "Voted", WHITE, x + 54, y + 116, (t - d) / 0.25, 14)
    if t < 2.6:                                  # Priya looks at their own card, without clicking
        k = ease((t - 1.0) / 0.6)
        fr.cursor(lerp(-140, 452, k), lerp(150, 148, k), ("Priya", NAMES["Priya"]))
    else:
        Glide(("Priya", NAMES["Priya"]), (452, 148), [(3.4, (452, 92))], (W + 60, 200), 4.6).draw(fr, t)
    fr.caption("Spot the real answer", "It hides among the fakes. Votes stay secret until the reveal.")
    return fr


S0 = {"Sam": 3, "Priya": 4, "Alex": 3, "Maya": 2}


def slide4(t):
    fr = Frame()
    table(fr, BOARD, 20, 14, 600, 342, dark=0.0)
    head(fr, "Round 3: who got fooled?")
    up = t >= 2.4
    sc = dict(S0, Sam=3 + (1 if t >= 1.7 else 0) + (1 if up else 0))
    rows(fr, t, shown=(0,) if t >= 0.6 else (), pick=0)
    cams(fr, {"Sam": GOLD} if t > 1.0 else None, sc)
    arrow(fr, (42, 206), (42, 164), (t - 1.0) / 0.5, NAMES["Priya"], 7)
    arrow(fr, (500, 116), (142, 116), (t - 1.8) / 0.6, NAMES["Alex"], 6)
    pill(fr, "+1", GREEN, 128, 66, window(t, 1.6, 2.2), 18)
    pill(fr, "+1", GREEN, 128, 66, (t - 2.4) / 0.3, 18)
    fr.caption("Fool someone: +1 point", "You score again for every player who picks your bluff.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, BOARD, 20, 14, 600, 342, dark=0.0)
    confetti(fr, t, 3.6)
    head(fr, "Round 3: the truth")
    up = t >= 1.9
    sc = dict(S0, Sam=7 if up else 5, Maya=4 if up else 2)
    k = window(t, 1.9, 5.8)
    cams(fr, {"Sam": TRUE, "Maya": TRUE} if t > 1.4 else None, sc,
         {"Sam": ("+2", GREEN, k), "Maya": ("+2", GREEN, k)} if t > 1.9 and t < 3.6 else None)
    rows(fr, t, shown=(0, 1, 3, 4), truth=t >= 0.8)
    if t >= 1.2:
        arrow(fr, (110, 164), (148, 196), (t - 1.2) / 0.4, NAMES["Sam"], 6)
        arrow(fr, (520, 206), (492, 198), (t - 1.2) / 0.4, NAMES["Maya"], 6)
    if t > 3.6:
        crown(fr, 84, 58, 40 * back((t - 3.6) / 0.3))
    fr.caption("Find the truth: +2 points", "Every 3 rounds the host can end it. Most points wins!")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.4), (slide3, 5.4), (slide4, 5.0), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("definitely", SLIDES)
