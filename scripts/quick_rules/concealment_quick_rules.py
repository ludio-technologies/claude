#!/usr/bin/env python3
"""Quick Rules carousel for Concealment. 5 players, Maya is the Con Artist, secret word Honey (Food).
Maya is voted out (3 of 5) and guesses Donut, so the Agents win."""
from roles_kit import *

POND, GREENBG = art(CLOUD + "lotus_nsmnez.jpg", 700), art(CLOUD + "abstract_green_qnhzxs.jpg", 700)
AGENT, CON = art(CLOUD + "agent_wxbwkg.jpg"), sq(art(CLOUD + "insider_mdtvh2.jpg"), 0.62, 0.02)
AG, CO = (78, 193, 208), (41, 122, 77)
LIME = (110, 205, 140)
WORDS = ["Apple", "Bacon", "Bagel", "Banana", "Broccoli", "Burger", "Butter", "Cake",
         "Carrot", "Cheese", "Chips", "Coffee", "Corn", "Donut", "Honey", "Lemon"]
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]
CLUES = [("Sam", "Golden"), ("Priya", "Sweet"), ("Alex", "Sticky"), ("Maya", "Tasty"), ("Leo", "Natural")]


def board4(fr, x, y, w, h, size=15, glow=None, fills=None):
    return grid(fr, WORDS, 4, 4, x, y, w, h, gap=7, fills={i: (fills or {}).get(i, (28, 84, 52)) for i in range(16)},
                inks={i: WHITE for i in range(16)}, size=size, glow=glow)


def slide1(t):
    fr = Frame()
    table(fr, GREENBG, h=206, dark=0.3)
    board4(fr, 36, 28, 568, 178, 17, glow={14} if t > 1.6 else None, fills={14: (196, 140, 20)} if t > 1.6 else None)
    for x, im, col, n, l, t0 in [(20, AGENT, AG, "Agents", "Told the word: HONEY", 0.8), (326, CON, LIME, "Con Artist", "Only told it's a FOOD", 2.6)]:
        k = ease((t - t0) / 0.3)
        goal(fr, im, n, l, x, 234, 294, 92, col, k, 66, on=False)
    pill(fr, "One player is the Con Artist", GOLD, 320, 344, ease((t - 3.6) / 0.3), 16)
    fr.caption("Everyone knows the word...", "Except the Con Artist, who has to bluff!")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, POND, h=344, dark=0.5)
    board4(fr, 90, 26, 460, 138, 14)
    L = layout(WHO, 5, x=36, y=238, w=568, h=108, gap=12)
    cur = min(4, int((t - 0.4) / 0.95)) if t > 0.4 else -1
    for i, (n, w) in enumerate(CLUES):
        tile(fr, L[n], n, border=RED if i == cur and t < 5.0 else None)
    for i, (n, w) in enumerate(CLUES):
        speech(fr, w, L[n][0], 204, ease((t - 0.7 - 0.95 * i) / 0.25), size=17)
    fr.caption("Give a one-word clue", "Show you know the word, without giving it away.")
    return fr


VOTES = [(0.6, "Priya", "Maya"), (1.3, "Maya", "Alex"), (2.0, "Sam", "Maya"), (2.8, "Leo", "Maya")]


def slide3(t):
    """Majority of 5 is 3; Leo's vote makes it 3 on Maya, so Alex never gets to vote."""
    fr = Frame()
    table(fr, POND, h=344, dark=0.5)
    L = layout(WHO, 3, x=80, y=30, w=480, h=250, gap=16)
    c = 0
    for n in WHO:
        vs = [v for vt, v, x in VOTES if x == n and t >= vt]
        c = len(vs) if n == "Maya" else c
        up = n == "Maya" and t > 4.2
        tile(fr, L[n], "Maya" if n == "Maya" else n, votes=vs, border=LIME if up else RED if n == "Maya" and t > 3.1 else None,
             icon=CON if up else None, ik=ease((t - 4.2) / 0.3), label="Maya: Con Artist" if up else n)
    if t < 3.1:
        pill(fr, f"{c} of 5 votes on Maya" if c else "Who doesn't know the word?", WHITE, 320, 320, 1, 18)
    pill(fr, "3 of 5 is a majority!", GOLD, 320, 320, ease((t - 3.1) / 0.3), 20)
    fr.caption("Vote out the Con Artist", "You get one minute. The vote ends as soon as a majority agrees.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, GREENBG, h=344, dark=0.3)
    pick, show = t > 2.2, t > 3.2
    fl = {}
    if pick:
        fl[13] = (180, 60, 54) if show else (196, 140, 20)
    if show:
        fl[14] = (196, 140, 20)
    cs = board4(fr, 36, 78, 568, 214, 18, glow={13} if pick and not show else {14} if show else None, fills=fl)
    pill(fr, "Maya, what was the secret word?", WHITE, 320, 48, ease((t - 0.2) / 0.3), 18)
    pill(fr, "Wrong! The Agents win", AG, 320, 324, ease((t - 3.6) / 0.3), 20)
    Glide(("Maya", CAST["Maya"]), (W + 60, 330), [(2.2, (cs[13][0] + 20, cs[13][1] + 4))], (W + 60, 340), 3.0).draw(fr, t)
    fr.caption("Caught? One last chance!", "If the Con Artist guesses the word, they still win.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, POND, h=344, dark=0.55)
    P = [("Not caught", [("Con Artist", "+3")], LIME, 0.3), ("Caught, right guess", [("Con Artist", "+2"), ("Each Agent", "+1")], LIME, 1.6),
         ("Caught, wrong guess", [("Each Agent", "+2")], AG, 2.9)]
    for i, (h, rs, col, t0) in enumerate(P):
        k = ease((t - t0) / 0.3)
        x = 34 + i * 192
        if k <= 0.02:
            continue
        fr.rrect(x, 34, 180, 236, 14, (24, 34, 40), outline=col, width=3)
        fr.text(x + 90, 60, h, fit(fr, h, "Black", 18, 164), mix(col, WHITE, 0.4))
        for j, (n, p) in enumerate(rs):
            im, c = (CON, LIME) if n == "Con Artist" else (AGENT, AG)
            pk = ease((t - t0 - 0.35 - 0.3 * j) / 0.3)
            if len(rs) == 1:
                coin(fr, im, x + 90, 138, 92 * k, c)
                fr.text(x + 90, 204, n, font("Bold", 16), WHITE)
                pill(fr, p, GOLD, x + 90, 238, pk, 21)
            else:
                cy = 116 + 90 * j
                coin(fr, im, x + 50, cy, 56 * k, c)
                pill(fr, p, GOLD, x + 128, cy, pk, 21)
                fr.text(x + 90, cy + 42, n, font("Bold", 15), WHITE)
    pill(fr, "No majority? +1 if you voted for the Con Artist", WHITE, 320, 316, ease((t - 4.2) / 0.3), 18)
    fr.caption("Who scores?", "Con Artists want to slip away. Agents want a wrong guess.")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 6.4), (slide3, 6.2), (slide4, 6.0), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("concealment", SLIDES)
