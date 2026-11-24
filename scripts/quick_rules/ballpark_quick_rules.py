#!/usr/bin/env python3
"""Quick Rules carousel for Ballpark (pale number board, BIGGER / SMALLER cards on top)."""
from qr_kit import *

CLOUD = "https://res.cloudinary.com/liars-club/image/upload/"
BOARD = art(CLOUD + "c_crop,w_700,h_600,g_center/e_colorize:90,co_rgb:E8EFF7/images/zee_games/ballpark/wallpaper.jpg", 660)
CREAM, NAVY, YEL = (255, 248, 231), (23, 63, 95), (246, 213, 92)
BIG, SMALL = (46, 158, 91), (216, 69, 59)
WHO = ["Sam", "Priya", "Alex", "Maya"]
T101, WTC, PET = "Height of Taipei 101", "Height of One World Trade Center", "Height of the Petronas Towers"
CW, CH = 134, 84


def board(fr, h=242):
    table(fr, BOARD, 20, 14, 600, h, dark=0.0)


def cell(col, row):
    return 20 + 75 + 150 * col, [62, 168][row]


def item(fr, text, col, row=1, num=None, hi=False, k=1.0, fill=CREAM, size=16):
    """One board card with its number label underneath."""
    cx, cy = cell(col, row)
    z = back(k)
    if z < 0.05:
        return
    w, h = CW * z, CH * z
    if hi:
        fr.rrect(cx - w / 2 - 6, cy - h / 2 - 6, w + 12, h + 12, 12, (226, 170, 20))
    fr.shadow_rrect(cx - w / 2, cy - h / 2, w, h, 8, fill, drop=2)
    if z > 0.9:
        f = font("Bold", size)
        rows = wrap(fr, text, f, CW - 14)
        for i, r in enumerate(rows):
            fr.text(cx, cy + (i - (len(rows) - 1) / 2) * (size + 4), r, f, NAVY)
        if num:
            fr.text(cx, cy + CH / 2 + 22, num, font("Black", 21), NAVY)


def buttons(fr, lit=None):
    for col, s, c in ((1, "BIGGER", BIG), (2, "SMALLER", SMALL)):
        cx, cy = cell(col, 0)
        if lit == col:
            fr.rrect(cx - CW / 2 - 6, cy - 35 - 6, CW + 12, 70 + 12, 12, (226, 170, 20))
        fr.shadow_rrect(cx - CW / 2, cy - 35, CW, 70, 8, c, drop=2)
        fr.text(cx, cy, s, font("Black", 23), WHITE)


CURS = [(w, NAMES[w]) for w in WHO]


def slide1(t):
    fr = Frame()
    board(fr)
    buttons(fr)
    item(fr, T101, 0, num="508 m", hi=t > 0.9)
    item(fr, WTC, 1, num="?", hi=t > 0.9, k=ease((t - 0.4) / 0.4))
    seats(fr, [(w, "0") for w in WHO])
    pill(fr, "Bigger or smaller than 508 m?", WHITE, 470, 180, window(t, 1.4, 6.0), 17)
    stops = [(1, 2.2, (0, 18)), (1, 3.1, (0, 18)), (2, 4.0, (0, 18)), (1, 4.9, (0, 18))]
    for who, (c, tm, (dx, dy)) in zip(CURS, stops):
        x, y = cell(c, 0)
        Glide(who, (W + 60, 340), [(tm, (x + dx, y + dy))], (W + 60, 250), tm + 0.75).draw(fr, t)
    fr.caption("Bigger or smaller?", "Two things, one number. Everyone clicks at the same time.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr)
    shown, nxt = t > 0.9, t > 2.6
    res2 = t > 4.4
    buttons(fr, lit=(2 if res2 else None) if nxt else (1 if shown else None))
    item(fr, T101, 0, num="508 m", hi=not nxt)
    item(fr, WTC, 1, num="541.3 m" if shown else "?", hi=True)
    item(fr, PET, 2, num="451.9 m" if res2 else "?", hi=True, k=ease((t - 2.6) / 0.4))
    pill(fr, "Next pair", NAVY, 545, 168, window(t, 2.8, 4.3), 17)
    good1, good2 = (0, 1, 3), (0, 1, 2)
    sc = [(shown and i in good1) + (res2 and i in good2) for i in range(4)]
    k1, k2 = window(t, 1.0, 2.6), window(t, 4.5, 6.2)
    b = {i: ("+1", GREEN, k1) for i in good1} if k1 else {i: ("+1", GREEN, k2) for i in good2} if k2 else None
    seats(fr, [(w, sc[i]) for i, w in enumerate(WHO)], badges=b)
    fr.caption("Then the chain rolls on", "Each new thing becomes the known one. A round has 10 pairs.")
    return fr


ROWS = {"Priya": [1, 1, 1, 1, 1], "Maya": [1, 0, 1, 1, 1]}
EXTRA = {3: 1, 5: 2}


def slide3(t):
    fr = Frame()
    board(fr)
    step = min(5, int((t - 0.6) / 0.85) + 1) if t > 0.6 else 0
    for j in range(5):
        fr.text(164 + 81 * j, 40, f"Pair {j + 1}", font("Bold", 15), NAVY)
    for r, (who, hits) in enumerate(ROWS.items()):
        y = 88 + 92 * r
        fr.rrect(32, y - 18, 84, 36, 18, NAMES[who])
        fr.text(74, y, who, font("Black", 17), WHITE)
        run = score = 0
        for j, ok in enumerate(hits):
            if j >= step:
                break
            run = run + 1 if ok else 0
            x = 164 + 81 * j
            pts = (1 + EXTRA.get(run, 0)) if ok else 0
            score += pts
            fr.ellipse(x, y, 25, 25, BIG if ok else SMALL, WHITE, 2)
            fr.text(x, y, f"+{pts}" if ok else "0", font("Black", 20), WHITE)
            if pts > 1:
                fr.text(x, y + 38, f"{run} in a row!", font("Black", 15), (176, 100, 0))
        fr.text(576, y - 8, str(score), font("Black", 34), NAVY)
        fr.text(576, y + 22, f"streak {run}", font("Bold", 14), NAVY)
    pill(fr, "3 in a row: 1 more", GOLD, 180, 300, ease((t - 2.5) / 0.3), 20)
    pill(fr, "5 in a row: 2 more", GOLD, 460, 300, ease((t - 4.2) / 0.3), 20)
    fr.caption("Build a streak", "A right call is 1 point. A miss or no click resets your streak.")
    return fr


GUESS = [("Sam", 120), ("Priya", 160), ("Alex", 250), ("Maya", 90)]


def slide4(t):
    fr = Frame()
    board(fr)
    cx, cy = 320, 56
    reveal = t > 4.4
    fr.shadow_rrect(cx - 170, cy - 32, 340, 64, 8, YEL, drop=2)
    fr.text(cx, cy, "Height of the Washington Monument", font("Bold", 18), NAVY)
    fr.text(cx, cy + 54, "169.046 m" if reveal else "?", font("Black", 24), NAVY)
    if t < 2.4:
        typed(fr, "Your best estimate, in meters?", "160", t, 0.7, 150, 140, 340, cps=3)
    else:
        for i, (w, g) in enumerate(GUESS):
            k = ease((t - 2.4 - 0.3 * i) / 0.3)
            if k > 0.02:
                x = cell(i, 1)[0]
                win = reveal and i == 1
                z = back(k)
                if win:
                    fr.rrect(x - 68, 190 - 44, 136, 88, 12, (226, 170, 20))
                fr.shadow_rrect(x - 62 * z, 190 - 38 * z, 124 * z, 76 * z, 8, CREAM, drop=2)
                if z > 0.9:
                    fr.text(x, 178, str(g), font("Black", 28), NAVY)
                    fr.text(x, 208, w, font("Black", 16), mix(NAMES[w], (0, 0, 0), 0.25))
    up = t > 5.2
    seats(fr, [("Sam", 8), ("Priya", 13 if up else 10), ("Alex", 11), ("Maya", 7)],
          badges={1: ("+3", GREEN, window(t, 5.2, 7.0))} if up else None)
    fr.caption("End with the Fermi finale", "Type a number with nothing to compare. Closest takes 3 points.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, color=NAVY, h=232)
    bn = art(CLOUD + "images/zee_games/ballpark/banner.png", 620)
    card(fr, bn, 320, 130, 212 * bn.width / bn.height, 212, dim=0.0 if t > 3 else 0.6)
    opts = ["Reset scores", "Keep scores", "I'M SO DONE"]
    seats(fr, [("Sam", 8), ("Priya", 13), ("Alex", 11), ("Maya", 7)], gold=(1,) if t > 3.2 else ())
    if t < 3.0:
        vote(fr, "PLAY AGAIN?", opts, 2 if t > 2.2 else None, x=130, y=32, w=380)
        Glide(("Sam (host)", NAMES["Sam"]), (W + 60, 340), [(2.2, vote_row(130, 32, 380, 2))]).draw(fr, t)
    else:
        confetti(fr, t, 3.0, h=220)
        fr.banner("Priya wins!", GOLD, (t - 3.1) / 0.4, 218, size=24)
    fr.caption("Most points wins", "After each round, the host keeps going or ends the game.")
    return fr


SLIDES = [(slide1, 6.0), (slide2, 6.4), (slide3, 6.8), (slide4, 7.0), (slide5, 5.4)]
if __name__ == "__main__":
    kit_cli("ballpark", SLIDES)
