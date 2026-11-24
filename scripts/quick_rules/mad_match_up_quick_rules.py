#!/usr/bin/env python3
"""Quick Rules carousel for Mad Match Up."""
from tricks_kit import *

D = BASE + "images/mad_match_up/"
SUIT = dict(F="fire", W="water", L="leaf", M="mountain", S="star", D="wind")
K = lambda c: art(D + SUIT[c] + "_monkey.jpg", 160)
LOC = lambda c: art(D + SUIT[c] + ".jpg", 160)
TGT = art(D + "fire_target.jpg", 300)
SWING = art(BASE + "v1729224385/images/mad_match_up/swing.jpg", 300)
WALL = art(D + "jungle_wallpaper.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
ROWS = "FWLM"
CW = 54
PX, PY = 496, 22                                 # player column
SIDE = [(555, PY + 41 + 85 * i) for i in range(4)]


def xy(r, c):
    """c 0 = location, 1.. = monkeys"""
    return 62 + 66 * c, 58 + 85 * r


def matchups(b, n=4):
    """Every line of n same / n different suits on the board (rows of letters)."""
    out = []
    for r, row in enumerate(b):
        for i in range(len(row) - n + 1):
            w = row[i:i + n]
            if len(set(w)) in (1, n):
                out.append((r, i, len(set(w))))
    for c in range(max(map(len, b))):
        col = [row[c] for row in b if len(row) > c]
        if len(col) == n and len(set(col)) in (1, n):
            out.append(("col", c, len(set(col))))
    return out


def base(fr):
    table(fr, WALL, dark=0.3, h=350)


def side(fr, counts, active=None, gold=(), badges=None, mark=None):
    for i, w in enumerate(WHO):
        y = PY + 85 * i
        on = i == active or i in gold
        fr.rrect(PX, y, 114, 78, 12, PANEL, outline=GOLD if on else None, width=3)
        f = font("Bold", 14)
        tw = fr.textw(w, f)
        fr.rrect(PX + 8, y + 7, tw + 16, 22, 11, NAMES[w])
        fr.text(PX + 16 + tw / 2, y + 18, w, f, WHITE)
        if counts:
            s = f"{counts[i]} card" + ("" if counts[i] == 1 else "s")
            fr.text(PX + 57, y + 53, s, font("Black", 20), GOLD if i in gold else WHITE)
        if i in gold:
            crown(fr, PX + 94, y + 18)
        if badges and i in badges:
            pill(fr, badges[i][0], badges[i][1], PX + 92, y + 18, badges[i][2], 12)


def board(fr, b, glow=(), glow_c=GOLD, skip=(), locglow=()):
    for r in range(4):
        x, y = xy(r, 0)
        card(fr, LOC(ROWS[r]), x, y, CW, glow=glow_c if r in locglow else None)
        for c, m in enumerate(b[r]):
            if (r, c) in skip:
                continue
            x, y = xy(r, c + 1)
            card(fr, TGT if m == "T" else K(m), x, y, CW, glow=glow_c if (r, c) in glow else None)


B1 = ["W", "LS", "", "M"]
B2 = ["WD", "SSS", "W", "L"]
B3 = ["WD", "LS", "F", ""]
B4 = ["SD", "WWW", "S", "L"]
B5 = ["FWF", "LS", "", "M"]
assert not matchups(B1) and not matchups(B2) and not matchups(B3) and not matchups(B4)
assert not matchups(["WSS"] + B1[1:])
assert matchups(["WD", "SSSS", "W", "L"]) == [(1, 0, 1)]
assert matchups(["WD", "LS", "F", "M"]) == [("col", 0, 4)]
assert matchups(["SD", "WWWW", "S", "L"]) == [(1, 0, 1)]


def slide1(t):
    fr = Frame()
    base(fr)
    n = 5 if t > 4.0 else 4 if t > 1.2 else 6
    side(fr, [n, 6, 6, 6], active=0)
    board(fr, B1)
    for j in range(2):
        if t >= 1.2 + 0.15 * j:
            card(fr, K("S"), *fly(t, 1.2 + 0.15 * j, SIDE[0], xy(0, 2 + j), 0.6), CW, glow=GOLD if 2 < t < 3.4 else None)
    pill(fr, "2 of the same Monkey", GOLD, 240, 228, window(t, 2.0, 3.6), 16)
    if 3.5 <= t < 4.0:
        card(fr, art(D + "mmu_banner.jpg", 160), *fly(t, 3.5, (395, 228), SIDE[0], 0.5), 46)
    card(fr, art(D + "mmu_banner.jpg", 160), 395, 228, CW)
    fr.text(395, 280, "Deck", font("Bold", 14), WHITE)
    cap(fr, "Play to the end of any row", "One card, or two of the same Monkey. Then draw a card.")
    return fr


def slide2(t):
    fr = Frame()
    base(fr)
    second = t >= 3.4
    u = t - 3.4 if second else t
    side(fr, None, active=2 if second else 1)
    b, cell, m, who = (B3, (3, 1), "M", 2) if second else (B2, (1, 4), "S", 1)
    done = u > 1.4
    line = [(0, 0), (1, 0), (2, 0)] if second else [(1, 0), (1, 1), (1, 2)]
    board(fr, b, glow=line if done else ())
    if u >= 0.6:
        card(fr, K(m), *fly(u, 0.6, SIDE[who], xy(*cell), 0.6), CW, glow=GOLD if done else None)
    if second:
        pill(fr, "All different: Mad Matchup!", GOLD, 320, 228, (u - 1.5) / 0.25, 18)
    else:
        pill(fr, "All the same: Matchup!", GOLD, 320, 228, (u - 1.5) / 0.25, 18)
    cap(fr, "Line up a row or column", "Four the same, or four all different, ends round 1.")
    return fr


def slide3(t):
    fr = Frame()
    base(fr)
    confetti(fr, t, 2.8, w=470)
    done = t > 1.4
    side(fr, None, active=3, gold=(3,) if t > 2.6 else ())
    board(fr, B4, glow=[(1, 0), (1, 1), (1, 2)] if done else (), locglow=(1,) if t > 1.9 else ())
    if t >= 0.6:
        card(fr, K("W"), *fly(t, 0.6, SIDE[3], xy(1, 4), 0.6), CW, glow=GOLD if done else None)
    pill(fr, "Water Matchup on the Water row!", BLUE, 310, 228, (t - 2.0) / 0.25, 17, ink=WHITE)
    cap(fr, "Match the location? You win!", "A Location Matchup ends the whole game on the spot.")
    return fr


def slide4(t):
    """Sam's Fire Target on row 0 takes both Fires for Priya; then Alex swings."""
    fr = Frame()
    base(fr)
    second = t >= 4.2
    if not second:
        got = t > 2.9
        side(fr, [5 if t > 0.5 else 6, 7 if got else 5, 6, 6], active=0, badges={1: ("+2", RED, ease((t - 2.9) / 0.3))} if got else None)
        b = list(B5)
        fl = t >= 2.3
        if t > 3.2:
            b[0] = "WT"
            board(fr, b)
        else:
            board(fr, b, glow=[(0, 0), (0, 2)] if t > 1.4 else (), glow_c=RED, skip=((0, 0), (0, 2)) if fl else ())
            if 0.5 <= t:
                card(fr, TGT, *fly(t, 0.5, SIDE[0], xy(0, 4), 0.6), CW)
            if fl:
                for c in (0, 2):
                    if t < 2.9:
                        card(fr, K("F"), *fly(t, 2.3, xy(0, c + 1), SIDE[1], 0.6), CW)
        pill(fr, "Fire Target: the next player takes every Fire here", RED, 288, 228, window(t, 1.2, 4.2), 14)
    else:
        u = t - 4.2
        side(fr, [6, 7, 5 if u > 0.4 else 6, 6], active=2)
        b = ["WT", "LS", "", "M"]
        mv = u >= 1.6
        board(fr, b, glow=[(1, 1)] if u > 1.0 else (), skip=((1, 1),) if mv else ())
        if u >= 0.4 and not mv:
            card(fr, SWING, 395, 228, 80, scale=back((u - 0.4) / 0.3))
        if mv:
            card(fr, K("S"), *fly(u, 1.6, xy(1, 2), xy(3, 2), 0.6, 20), CW, glow=GOLD)
        pill(fr, "Alex swings the Star to another row", GOLD, 280, 228, window(u, 1.7, 9), 15)
    cap(fr, "Special cards", "Targets send cards to a rival. Swings move or swap any card.")
    return fr


def slide5(t):
    fr = Frame()
    base(fr)
    gone, dealt = t > 1.3, t > 3.0
    b = ["WD", "SSSS", "W", "LDF"]              # Priya's Matchup; 6 other cards
    assert sum(map(len, b)) - 4 == 6
    rest = [(r, c) for r in (0, 2, 3) for c in range(len(b[r]))]
    to = [0, 2, 3, 0, 2, 3]
    add = 2 if dealt else 0
    side(fr, [5 + add, 4, 6 + add, 5 + add], gold=(),
         badges={i: ("+2", RED, ease((t - 3.0) / 0.3)) for i in (0, 2, 3)} if dealt else None)
    board(fr, b, glow=[(1, c) for c in range(4)], skip=set([(1, c) for c in range(4)] if gone else []) | set(rest if t > 2.2 else []))
    if t > 2.2:
        for j, (r, c) in enumerate(rest):
            t0 = 2.2 + 0.05 * j
            if t < t0 + 0.55:
                card(fr, K(b[r][c]), *fly(t, t0, xy(r, c + 1), SIDE[to[j]], 0.55), CW)
    pill(fr, "Priya's Matchup leaves the game", GOLD, 300, 228, window(t, 0.2, 2.2), 16)
    pill(fr, "Everyone else splits the other cards", RED, 300, 228, window(t, 2.9, 9), 16)
    cap(fr, "End the round, dodge the cards", "The rest of the board is dealt to everyone but you.")
    return fr


def slide6(t):
    fr = Frame()
    base(fr)
    confetti(fr, t, 3.4, w=470)
    side(fr, [7, 3, 9, 6], gold=(1,) if t > 3.2 else ())
    order = "FWLMSD"
    for i in range(3):
        y = 72 + 108 * i
        if t > 0.2 + 0.7 * i:
            fr.text(42, y - 11, f"Round {i + 1}", font("Black", 19), WHITE, "lm")
            fr.text(42, y + 13, f"Line up {4 + i}", font("Bold", 15), SUBTEXT, "lm")
        for j in range(4 + i):
            card(fr, LOC(order[j]), 156 + 56 * j, y, 48, scale=back((t - 0.2 - 0.7 * i - 0.06 * j) / 0.3) if t > 0.2 + 0.7 * i + 0.06 * j else 0)
    cap(fr, "Fewest cards after 3 rounds wins!", "Or sooner, if a player or the deck runs out of cards.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 6.4), (slide3, 5.0), (slide4, 7.6), (slide5, 5.0), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("mad_match_up", SLIDES)
