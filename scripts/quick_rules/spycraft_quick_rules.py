#!/usr/bin/env python3
"""Quick Rules carousel for Spycraft. Slides 1-5 follow one round (Sam Red, Priya Blue, Alex Red, Maya Green)."""
from tricks_kit import *

N = BASE + "images/spycraft/"
P = {k: art(N + k + ".png", 240) for k in ("red", "blue", "green", "peek", "swap", "reveal", "end_round", "cardback")
     + tuple(f"{c}_{p}" for c in ("red", "blue", "green") for p in ("peek_two", "see_role", "block_swap"))}
WALL = art(BASE + "skyline_vzlvcb.jpg", 700)
REDC, BLUEC, GREENC = (255, 71, 76), (61, 133, 198), (106, 168, 79)
G0 = ["red_see_role", "blue_peek_two", "green_block_swap", "green_see_role", "red_peek_two", "blue_see_role",
      "blue_block_swap", "green_peek_two", "red_block_swap"]
assert sorted(G0) == sorted(f"{c}_{p}" for c in ("red", "blue", "green") for p in ("peek_two", "see_role", "block_swap"))
G1 = list(G0)
G1[5], G1[8] = G0[8], G0[5]                    # after Priya's swap
OWN = {4: "Sam", 5: "Priya", 0: "Alex", 2: "Maya"}
CW, CH = 76, 98


def cell(i):
    return 372 + 92 * (i % 3), 76 + 108 * (i // 3)


def contact(fr, key, x, y, flip=1.0, glow=None, w=CW):
    card(fr, P[key or "cardback"], x, y, w, w * CH / CW, flip=flip, glow=glow)


def tag(fr, name, x, y):
    f = font("Black", 13)
    w = fr.textw(name, f) + 16
    fr.rrect(x - w / 2, y - 10, w, 20, 10, NAMES[name], outline=WHITE, width=1.5)
    fr.text(x, y, name, f, WHITE)


def grid9(fr, t, grid, shows=(), glow=(), skip=()):
    """shows: [(cell, t_up, t_down or None)]"""
    for i in range(9):
        if i in skip:
            continue
        x, y = cell(i)
        q, face = 1, None
        for c, up, down in shows:
            if c == i and t >= up:
                q, f = flip_at(t, up)
                face = grid[i] if f else None
                if down and t >= down:
                    q, f = flip_at(t, down)
                    face = None if f else grid[i]
        contact(fr, face, x, y, q, GOLD if i in glow and q == 1 and face else None)
    for i, nm in OWN.items():
        if i not in skip:
            x, y = cell(i)
            tag(fr, nm, x, y + CH / 2 - 4)


def board(fr):
    table(fr, WALL, h=346, dark=0.62)


def side(fr, name, col, line):
    """Left column header: whose turn."""
    fr.rrect(40, 30, 236, 44, 12, PANEL, outline=GOLD, width=2)
    tag(fr, name, 84, 52)
    fr.text(118, 52, line, font("Bold", 17), WHITE, "lm")


def actions(fr, on=None, t=9.0, t0=0.0):
    for j, k in enumerate(("peek", "swap", "reveal")):
        hit = k == on and t > t0
        card(fr, P[k], 76 + 82 * j, 146, 72, 93, glow=GOLD if hit else None, dim=0.6 if on and t > t0 and not hit else 0)


def slide1(t):
    fr = Frame()
    board(fr)
    card(fr, P["red"], 150, 168, 148, 192, scale=back((t - 0.1) / 0.4))
    pill(fr, "Sam's secret role", WHITE, 150, 46, ease((t - 0.4) / 0.3), 16)
    grid9(fr, t, G0, [(4, 2.0, 4.6)])
    pill(fr, "Sam is dealt a contact", WHITE, 150, 300, window(t, 1.2, 2.8), 16)
    pill(fr, "It's Red!", REDC, 150, 300, ease((t - 2.9) / 0.3), 18, ink=WHITE)
    cap(fr, "Find 3 contacts in your color", "There are 3 Red, 3 Blue and 3 Green. You get one to see.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr)
    side(fr, "Sam", SAM, "takes a turn")
    actions(fr, "peek", t, 1.2)
    for j, (k, s, t0) in enumerate((("Peek", "see any hidden contact", 1.4), ("Swap", "trade yours for another", 1.8), ("Reveal", "flip yours, use its power", 2.2))):
        if t > t0:
            fr.text(40, 230 + 38 * j, k, font("Black", 17), GOLD, "lm")
            fr.text(102, 230 + 38 * j, s, font("Bold", 15), WHITE, "lm")
    grid9(fr, t, G0, [(8, 2.8, 4.9)])
    x, y = cell(8)
    pill(fr, "Only Sam sees it", WHITE, 158, 338, window(t, 3.2, 4.9), 14)
    Glide(SAM, (W + 70, 420), [(2.7, (x, y + 10))], (W + 70, 420), 3.6).draw(fr, t)
    cap(fr, "Peek, Swap, or Reveal", "Take one action on your turn.")
    return fr


def slide3(t):
    """Priya swaps the contact in 5 with the one in 8."""
    fr = Frame()
    board(fr)
    side(fr, "Priya", PRIYA, "takes a turn")
    actions(fr, "swap", t, 0.8)
    grid9(fr, t, G1, [(5, 3.6, 5.2)], skip=(5, 8) if t < 3.1 else ())
    a, b = cell(5), cell(8)
    if t < 3.1:
        k = ease((t - 1.8) / 1.2)
        dx = 44 * math.sin(math.pi * k)
        contact(fr, None, a[0] + dx * 0.8, lerp(a[1], b[1], k))
        contact(fr, None, b[0] - dx, lerp(b[1], a[1], k))
        tag(fr, "Priya", a[0], a[1] + CH / 2 - 4)
    pill(fr, "Priya sees the new contact", WHITE, 158, 232, window(t, 3.4, 5.2), 15)
    pill(fr, "Sam's Red moved. Remember it!", REDC, 162, 288, ease((t - 4.2) / 0.3), 15, ink=WHITE)
    cap(fr, "Swap to mix things up", "Trade your contact with any other that's still face down.")
    return fr


def slide4(t):
    """Alex reveals the contact in 0: a see-role power, used on Maya."""
    fr = Frame()
    board(fr)
    side(fr, "Alex", ALEX, "takes a turn")
    actions(fr, "reveal", t, 0.8)
    grid9(fr, t, G1, [(0, 1.5, None)], glow=(0,))
    if t > 2.6:
        fr.text(158, 222, "Power: see anyone's role", font("Bold", 16), GOLD)
        q, front = flip_at(t, 3.2)
        contact(fr, "green" if front else None, 158, 292, q, w=70)
        tag(fr, "Maya", 80, 292)
    pill(fr, "Green!", GREENC, 234, 292, ease((t - 3.8) / 0.3), 15, ink=WHITE)
    cap(fr, "Reveal to use a power", "See a role, peek at 2 contacts, or block all swaps.")
    return fr


def slide5(t):
    """Maya's turn: Sam ends the round and picks 0, 4 and 5."""
    assert all(G1[i].startswith("red") for i in (0, 4, 5))
    fr = Frame()
    board(fr)
    side(fr, "Maya", MAYA, "takes a turn")
    if t < 3.9:
        card(fr, P["end_round"], 158, 190, 120, 155, scale=back((t - 0.6) / 0.4))
        pill(fr, "Sam ends the round!", NAMES["Sam"], 158, 306, ease((t - 1.0) / 0.3), 16, ink=WHITE)
    grid9(fr, t, G1, [(0, -1, None), (4, 2.2, None), (5, 3.1, None)], glow=tuple(i for i, t0 in ((0, 1.6), (4, 2.6), (5, 3.5)) if t > t0))
    if t >= 3.9:
        for j, (nm, p, g) in enumerate((("Sam", 2, 1), ("Alex", 2, 1), ("Priya", 0, 0), ("Maya", 0, 0))):
            k = back((t - 3.9 - 0.1 * j) / 0.3)
            if k <= 0.1:
                continue
            y = 112 + 58 * j
            fr.rrect(50, y - 23, 216, 46, 12, PANEL, outline=GOLD if g else None, width=2)
            tag(fr, nm, 92, y)
            fr.text(250, y, f"+{p}" if g else "0", font("Black", 22), GREEN if g else GRAY, "rm")
    Glide(SAM, (W + 70, 430), [(1.5, (cell(0)[0] + 8, cell(0)[1] - 24)), (2.1, (cell(4)[0] + 8, cell(4)[1] - 24)),
                               (3.0, (cell(5)[0] + 8, cell(5)[1] - 24))], (W + 70, 430), 4.2).draw(fr, t)
    cap(fr, "End the round and pick 3", "All 3 match your color? You and your teammates get 2.")
    return fr


def slide6(t):
    """Round 2, new roles. Maya (Green) guesses wrong."""
    fr = Frame()
    table(fr, WALL, dark=0.62)
    keys = ["green_see_role", "green_peek_two", "blue_block_swap"]
    for j, k in enumerate(keys):
        q, front = flip_at(t, 0.6 + 0.8 * j)
        contact(fr, k if front else None, 320 + (j - 1) * 130, 128, q, w=108, glow=RED if j == 2 and t > 2.7 else None)
    pill(fr, "Maya needs 3 Greens", MAYA[1], 320, 38, 1, 16, ink=WHITE)
    pill(fr, "Not Green!", RED, 320 + 130, 222, ease((t - 2.8) / 0.3), 16)
    up = t > 3.4
    k = window(t, 3.4, 5.6)
    seats(fr, [("Sam", "3 points" if up else "2 points"), ("Priya", "1 point" if up else "0 points"),
               ("Alex", "3 points" if up else "2 points"), ("Maya", "0 points")],
          badges={i: ("+1", GREEN, k) for i in (0, 1, 2)} if k else None)
    cap(fr, "Wrong? Other teams score 1", "First to 5 points wins, or vote to stop after any round.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.8), (slide3, 6.0), (slide4, 5.4), (slide5, 6.2), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("spycraft", SLIDES)
