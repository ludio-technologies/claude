#!/usr/bin/env python3
"""Quick Rules carousel for Lunch Thief. 6 players: Maya is the Lunch Thief, Priya the Snacker. Sam and Maya meet
at 4 a.m., Leo and Priya at 5 a.m. Maya recruits Leo. The vote is 4 to 2 against Maya, so Colleagues score 2 each."""
from roles_kit import *

LT = CLOUD + "images/zee_games/lunch_thief/"
A = {n: art(LT + n + ".png") for n in "banner colleague thief accomplice snacker raider grab fridge_empty sandwich clock_4 clock_5".split()}
WALL = art(LT + "wallpaper.png", 700)
OFF, THI, RAID = (78, 193, 208), (216, 50, 50), (184, 92, 0)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
HOURS = {"Sam": 4, "Priya": 5, "Alex": 1, "Maya": 4, "Leo": 5, "Jo": 2}
PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)],
        3: [(-1, -1), (0, 0), (1, 1)], 6: [(-1, -1), (1, 1), (-1, 1), (1, -1), (-1, 0), (1, 0)]}


def die(fr, n, cx, cy, w, col=WHITE):
    fr.shadow_rrect(cx - w / 2, cy - w / 2, w, w, w * 0.2, col)
    for a, b in PIPS[n]:
        fr.ellipse(cx + a * w * 0.26, cy + b * w * 0.26, w * 0.09, w * 0.09, INK)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.35)
    card(fr, A["banner"], 168, 186, 262, 187, r=14, scale=back(t / 0.4))
    rows = [("thief", "Lunch Thief", "Steal it, don't get caught", THI), ("colleague", "Colleagues", "Catch the thief", OFF),
            ("snacker", "Snacker", "A Colleague who snacks", OFF)]
    for i, (a, n, l, c) in enumerate(rows):
        goal(fr, A[a], n, l, 312, 40 + i * 100, 290, 92, c, (t - 0.6 - 0.8 * i) / 0.35, 66)
    fr.caption("Who stole the sandwich?", "One of you is the Lunch Thief. Everyone else is a Colleague.")
    return fr


def slide2(t):
    """Only Sam's roll is shown: 4."""
    fr = Frame()
    table(fr, WALL, h=344, dark=0.35)
    L = layout(WHO, 3, x=40, y=30, w=340, h=260, gap=12)
    roll = t < 1.6
    for i, n in enumerate(WHO):
        tile(fr, L[n], n, border=GOLD if n == "Sam" and not roll else None)
        x, y = L[n][0] + 38, L[n][1] - 46
        if roll:
            die(fr, 1 + (int(t * 9) + i) % 6, x, y + (3 if int(t * 9) % 2 else -3), 30)
        elif n == "Sam":
            die(fr, 4, x, y, 34, GOLD)
        else:
            word_card(fr, "?", x, y, 30, 30, (70, 78, 98), WHITE, size=19)
    k = ease((t - 2.0) / 0.35)
    if k:
        card(fr, A["clock_4"], 498, 150, 180, 180, scale=k, r=14)
        pill(fr, "Sam's alarm: 4 a.m.", GOLD, 498, 266, ease((t - 2.4) / 0.3), 17)
    pill(fr, "Only you see your own roll", WHITE, 320, 326, ease((t - 3.2) / 0.3), 17)
    fr.caption("Roll for your hour", "Your alarm goes off at that hour, and you visit the kitchen.")
    return fr


def room(fr, x, clock, names, k, t, t0, raider, gone):
    if k <= 0.02:
        return
    fr.rrect(x, 88, 284, 258, 14, (28, 32, 48), outline=GOLD, width=2)
    card(fr, A[clock], x + 62, 150, 92, 92, r=10)
    for j, n in enumerate(names):
        up = n == raider and t > t0
        head(fr, n, x + 152 + j * 84, 146, 34, border=(240, 140, 40) if up else None)
    if gone:
        fr.text(x + 142, 226, "Sandwich gone!", font("Black", 17), (255, 170, 150))
    kk = ease((t - t0) / 0.3)
    if kk:
        card(fr, A["grab"], x + 74, 288, 112, 74, r=8, scale=kk)
        f = font("Black", 17)
        fr.text(x + 144, 274, f"{raider} took", f, WHITE, "lm")
        fr.text(x + 144, 298, "something...", f, WHITE, "lm")


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.35)
    h = min(6, 1 + int(max(0, t - 0.2) / 0.55)) if t < 2.2 else 4 if t < 4.2 else 5
    for i in range(1, 7):
        on = i == h
        fr.rrect(40 + (i - 1) * 95, 30, 86, 40, 10, GOLD if on else (44, 50, 70), outline=WHITE if on else None, width=2)
        fr.text(83 + (i - 1) * 95, 50, f"{i} a.m.", font("Black", 18), INK if on else SUBTEXT)
    if t < 1.9:
        pill(fr, "Asleep... everyone else is hidden", WHITE, 320, 200, ease((t - 0.2) / 0.3), 18)
    room(fr, 30, "clock_4", ["Sam", "Maya"], ease((t - 1.9) / 0.3), t, 3.0, "Maya", False)
    room(fr, 326, "clock_5", ["Leo", "Priya"], ease((t - 4.2) / 0.3), t, 5.2, "Priya", True)
    fr.caption("Meet in the kitchen", "You see who takes something, but not what. Thief or Snacker?")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.35)
    card(fr, A["thief"], 110, 150, 140, 140, r=14, glow=THI)
    pill(fr, "Lunch Thief", THI, 110, 238, 1, 16)
    head(fr, "Maya", 110, 296, 30)
    P = {"Sam": (290, 96), "Priya": (410, 96), "Alex": (530, 96), "Leo": (290, 222), "Jo": (410, 222)}
    got = t > 2.4
    for n, (x, y) in P.items():
        head(fr, n, x, y, 42, border=THI if got and n == "Leo" else None)
    if t > 1.6:
        arrow(fr, (186, 222), (236, 222), (t - 2.3) / 0.3, THI, 6)
    k = ease((t - 2.7) / 0.35)
    if k:
        card(fr, A["accomplice"], 538, 222, 96, 96, r=12, glow=THI, scale=k)
        pill(fr, "Leo is now the Accomplice!", THI, 400, 320, ease((t - 3.0) / 0.3), 18)
    Glide(("Maya", CAST["Maya"]), (W + 60, 340), [(2.2, (P["Leo"][0] + 8, P["Leo"][1] + 4))], (W + 60, 350), 2.9).draw(fr, t)
    fr.caption("The thief recruits a helper", "With 5 or more players, one Accomplice switches sides.")
    return fr


VOTES = [(2.6, "Sam", "Maya"), (2.8, "Priya", "Maya"), (3.0, "Alex", "Maya"), (3.2, "Maya", "Priya"), (3.4, "Leo", "Priya"), (3.6, "Jo", "Maya")]
SAY = [(0.3, "Sam", "Maya took something!"), (0.9, "Maya", "I'm the Snacker!"), (1.5, "Leo", "Priya stole it!")]


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.35)
    L = layout(WHO, 3, x=50, y=74, w=540, h=240, gap=26)
    ic = {"Maya": (A["thief"], THI, 4.8), "Leo": (A["accomplice"], THI, 5.5)}
    for n in WHO:
        vs = [v for vt, v, x in VOTES if x == n and t >= vt]
        im, c, t0 = ic.get(n, (A["snacker"] if n == "Priya" else A["colleague"], OFF, 6.1))
        up = t > t0
        tile(fr, L[n], n, votes=vs, border=c if up else GOLD if n == "Maya" and t > 4.0 else None, icon=im if up else None, ik=ease((t - t0) / 0.3))
    for t0, n, s in SAY:
        k = window(t, t0, 2.5, 0.2)
        speech(fr, s, L[n][0], L[n][1] - L[n][3] / 2 - 10, k, size=15, maxw=190)
    pill(fr, "Vote: who gets searched?", WHITE, 320, 44, window(t, 2.5, 4.0), 18)
    pill(fr, "4 votes: Maya is searched", GOLD, 320, 44, window(t, 4.0, 5.0), 18)
    pill(fr, "Thief caught!", OFF, 320, 44, ease((t - 5.0) / 0.3), 19)
    fr.caption("Morning meeting", "Talk, lie, then vote. The most-voted player gets searched.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.35)
    for x, h, col, rows, t0 in [(34, "Thief searched", OFF, [("colleague", "Every Colleague", "+2"), ("accomplice", "Accomplice", "0")], 0.3),
                                (328, "Thief gets away", THI, [("thief", "Lunch Thief", "+3"), ("accomplice", "Accomplice", "+2")], 2.2)]:
        k = ease((t - t0) / 0.3)
        if k <= 0.02:
            continue
        fr.rrect(x, 34, 278, 258, 16, (28, 32, 48), outline=col, width=3)
        fr.text(x + 139, 62, h, font("Black", 21), mix(col, WHITE, 0.4))
        for j, (a, n, p) in enumerate(rows):
            cy = 130 + j * 100
            card(fr, A[a], x + 60, cy, 84, 84, r=12, scale=k)
            fr.text(x + 116, cy - 18, n, fit(fr, n, "Bold", 17, 150), WHITE, "lm")
            pill(fr, p, GOLD if p != "0" else (90, 96, 112), x + 150, cy + 18, ease((t - t0 - 0.5 - 0.4 * j) / 0.3), 21)
    pill(fr, "With trivia on, the top know-it-all gets +1", WHITE, 320, 324, ease((t - 4.0) / 0.3), 16)
    fr.caption("Who scores?", "New roles every round. The highest total wins!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.4), (slide3, 7.2), (slide4, 5.4), (slide5, 7.6), (slide6, 5.8)]
if __name__ == "__main__":
    kit_cli("lunch_thief", SLIDES)
