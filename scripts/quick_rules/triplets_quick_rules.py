#!/usr/bin/env python3
"""Quick Rules carousel for Triplets. One consistent 4-player deal (7 cards each, 8 on the table)."""
from collections import Counter
from tricks_kit import *

Z = BASE + "images/zee_games/triplets/"
N = lambda n: art(Z + f"n{n}.png", 220)
BACK, LO, HI = art(Z + "cardback.png", 220), art(Z + "lo_button.png", 220), art(Z + "hi_button.png", 220)
WHO = ["Sam", "Priya", "Alex", "Maya"]
HANDS = {"Sam": [1, 2, 4, 5, 8, 9, 12], "Priya": [2, 3, 5, 6, 7, 10, 12], "Alex": [1, 3, 4, 7, 8, 10, 11], "Maya": [1, 2, 6, 6, 9, 11, 12]}
TABLE = [8, 3, 10, 5, 11, 7, 4, 9]
assert Counter(sum(HANDS.values(), []) + TABLE) == Counter({n: 3 for n in range(1, 13)})
MINT = (190, 214, 200)
TX = [75 + 70 * i for i in range(8)]
PX = {w: 95 + 150 * i for i, w in enumerate(WHO)}
TY, PY = 56, 172
DARK = (52, 44, 72)


def spot(src):
    """Where a reveal sits: ("t", slot) on the table, or (player, "lo"/"hi")."""
    if src[0] == "t":
        return TX[src[1]], TY
    return PX[src[0]] + (-34 if src[1] == "lo" else 34), PY


def hand(who, gone):
    return [c for c in HANDS[who] if c not in gone]


def value(src, seen, gone):
    """The card a reveal really shows; `seen` = earlier reveals this turn."""
    if src[0] == "t":
        assert TABLE[src[1]] not in gone
        return TABLE[src[1]]
    h = hand(src[0], gone)
    lo, hi = seen.count((src[0], "lo")), seen.count((src[0], "hi"))
    return h[lo] if src[1] == "lo" else h[-1 - hi]


def turn_slide(t, who, plays, counts, gone=(), end=None, rounds=None):
    """plays: [(time, src)]. end = time the revealed cards go back (bust) or leave (triplet)."""
    fr = Frame()
    fr.rrect(20, 14, 600, 346, 16, MINT)
    fr.rrect(20, 240, 600, 120, 16, mix(MINT, DARK, 0.18))
    srcs = [s for _, s in plays]
    vals = [value(s, srcs[:i], gone) for i, s in enumerate(srcs)]
    up = [i for i, (pt, _) in enumerate(plays) if t > pt + 0.15 and not (end and t > end)]
    trip = len(vals) == 3 and len(set(vals)) == 1
    for i, n in enumerate(TABLE):
        if n in gone or trip and end and t > end and ("t", i) in srcs:
            continue
        sq, img, gl = 1, BACK, None
        for j, (pt, s) in enumerate(plays):
            if s == ("t", i):
                sq, f = flip_at(t, pt, 0.35)
                if end and not trip and t > end:
                    sq, b = flip_at(t, end, 0.35)
                    f = not b
                img, gl = (N(n) if f else BACK), (GOLD if f and sq > 0.9 else None)
        card(fr, img, TX[i], TY, 60, flip=sq, glow=gl)
    for w in WHO:
        on = w == who
        fr.rrect(PX[w] - 70, 98, 140, 138, 12, mix(MINT, WHITE, 0.45), outline=RED if on else None, width=4)
        f = font("Black", 16)
        fr.text(PX[w] - 62, 112, w, f, DARK, "lm")
        c = counts[w] + (1 if trip and end and w == who and t > end else 0)
        fr.text(PX[w] + 62, 112, f"Triplets: {c}", font("Black", 13), (30, 95, 115), "rm")
        for k, img in (("lo", LO), ("hi", HI)):
            x, y = spot((w, k))
            shown = [j for j in up if srcs[j] == (w, k)]
            card(fr, N(vals[shown[-1]]) if shown else img, x, y + 2, 60, glow=GOLD if shown else None)
        fr.text(PX[w], 222, "click to ask", font("Bold", 12), mix(DARK, MINT, 0.2))
    for j in up:
        z = back((t - plays[j][0] - 0.15) / 0.3)
        bad = j and vals[j] != vals[0]
        card(fr, N(vals[j]), 170 + 98 * j, 300, 86, scale=z, glow=RED if bad else GREEN if trip and len(up) == 3 else None)
    if trip and end and end < t < end + 0.5:
        for j in range(3):
            x, y = fly(t, end, (170 + 98 * j, 300), (PX[who] + 40, 112), 0.5)
            card(fr, N(vals[j]), x, y, 86, scale=1 - 0.85 * ease((t - end) / 0.5))
    fr.text(40, 300, f"{who}'s", font("Black", 20), DARK, "lm")
    fr.text(40, 324, "turn", font("Black", 20), DARK, "lm")
    stops = [(pt, (spot(s)[0] + 16, spot(s)[1] + 18)) for pt, s in plays]
    g = Glide((who, NAMES[who]), (-140, 200), stops, (W + 70, 200), plays[-1][0] + 0.9)
    return fr, g, vals


ZERO = {w: 0 for w in WHO}


def slide1(t):
    fr = Frame()
    fr.rrect(20, 14, 600, 346, 16, MINT)
    for j in range(12):
        n = j + 1
        x, y = 74 + 98.5 * (j % 6), 76 + 96 * (j // 6)
        card(fr, N(n), x, y, 84, scale=back((t - 0.1 * j) / 0.3), dim=0 if t < 2.2 or n == 5 else 0.35)
    for j in range(3):
        x, y = fly(t, 2.4 + 0.5 * j, (74 + 98.5 * 4, 76), (220 + 100 * j, 296), 0.5)
        if t > 2.4 + 0.5 * j:
            card(fr, N(5), x, y, 92, glow=GOLD if t > 4.1 else None)
    pill(fr, "3 of each", WHITE, 92, 296, ease((t - 1.4) / 0.3), 18)
    pill(fr, "Triplet!", GOLD, 548, 296, ease((t - 4.2) / 0.3), 22)
    cap(fr, "Collect three of a kind", "Cards are numbered 1 to 12, with three of each number.")
    return fr


P2 = [(1.0, ("Maya", "lo")), (2.4, ("Sam", "lo")), (3.8, ("Alex", "lo"))]


def slide2(t):
    fr, g, v = turn_slide(t, "Sam", P2, ZERO, end=5.6)
    assert v == [1, 1, 1]
    pill(fr, "Match! Go again", GREEN, 526, 300, window(t, 2.9, 3.9), 15, ink=INK) if t < 3.9 else None
    pill(fr, "Triplet!", GOLD, 520, 300, ease((t - 4.4) / 0.3), 20)
    g.draw(fr, t)
    cap(fr, "Reveal up to three cards", "Ask anyone (even yourself) for their lowest or highest card.")
    return fr


AFTER1 = {1}
P3 = [(1.0, ("t", 7)), (2.4, ("Sam", "hi"))]


def slide3(t):
    fr, g, v = turn_slide(t, "Priya", P3, dict(ZERO, Sam=1), gone=AFTER1, end=4.8)
    assert v == [9, 12]
    pill(fr, "No match: turn over", RED, 510, 284, window(t, 2.9, 4.9), 16)
    pill(fr, "5 seconds to memorize!", WHITE, 510, 324, window(t, 3.5, 4.9), 15)
    pill(fr, "Cards go back", WHITE, 320, 300, ease((t - 5.1) / 0.3), 18)
    g.draw(fr, t)
    cap(fr, "Or flip a card on the table", "No match? Your turn ends and the cards go back where they were.")
    return fr


LATER = {1, 2, 3, 4, 5}
P4 = [(1.0, ("Maya", "lo")), (2.4, ("Maya", "lo")), (3.8, ("Priya", "lo"))]
C4 = {"Sam": 1, "Priya": 2, "Alex": 2, "Maya": 0}
assert sum(C4.values()) == len(LATER)


def slide4(t):
    fr, g, v = turn_slide(t, "Maya", P4, C4, gone=LATER, end=5.6)
    assert v == [6, 6, 6]
    pill(fr, "Next lowest: another 6!", GREEN, 520, 300, window(t, 2.8, 3.9), 14, ink=INK) if t < 3.9 else None
    pill(fr, "Triplet!", GOLD, 520, 300, ease((t - 4.4) / 0.3), 20)
    g.draw(fr, t)
    cap(fr, "Ask again for the next card", "Hands stay sorted, so every card shown is a clue to the rest.")
    return fr


P5 = [(0.8, ("t", 5)), (2.0, ("Priya", "lo")), (3.2, ("Alex", "lo"))]


def slide5(t):
    fr, g, v = turn_slide(t, "Sam", P5, dict(C4, Maya=1), gone=LATER | {6}, end=99)
    assert v == [7, 7, 7]
    if t > 4.0:
        confetti(fr, t, 4.0, y=240, h=118, n=30)
    pill(fr, "The 7s!", GOLD, 520, 284, ease((t - 3.8) / 0.3), 20)
    pill(fr, "Sam wins the round", GOLD, 520, 328, ease((t - 4.4) / 0.3), 16)
    g.draw(fr, t)
    cap(fr, "Three Triplets, or the 7s", "First to three wins the round, but the 7s win it instantly!")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 6.2), (slide3, 6.0), (slide4, 6.2), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("triplets", SLIDES)
