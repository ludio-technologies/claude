#!/usr/bin/env python3
"""Quick Rules carousel for Pickle. Slides 1-4 are one round (Priya's hand), slide 5 the
next round and slide 6 the one after; the totals carry over."""
from qr_kit import *

P = "https://res.cloudinary.com/liars-club/image/upload/images/zee_games/pickle/"
C = lambda n: art(P + f"pickle_{n:02d}.png")
BACK = art(P + "cardback.png")
WHO = ["Sam", "Priya", "Alex", "Maya"]
SEAT = [(20 + i * 152.5 + 71, 290) for i in range(4)]
SLOTS = [(125, 116), (255, 116), (385, 116), (515, 116)]
CLOTH, DARK = (226, 237, 211), (36, 56, 30)


def cloth(fr):
    fr.rrect(20, 14, 600, 230, 16, CLOTH, outline=(79, 140, 58), width=3)


def trick(fr, t, plays, w=84, glow=(), col=GOLD):
    for pt, i, n in plays:
        if t >= pt:
            x, y = fly(t, pt, SEAT[i], SLOTS[i])
            card(fr, C(n), x, y, w, glow=col if i in glow else None)


def nxt(t, plays):
    r = [i for pt, i, _ in plays if t < pt]
    return r[0] if r else None


def totals(fr, vals, **kw):
    seats(fr, [(w, v, "pickles") for w, v in zip(WHO, vals)], **kw)


def slide1(t):
    fr = Frame()
    cloth(fr)
    for j, n in enumerate([2, 4, 5, 7, 9, 10, 12]):
        x, y = fly(t, 0.1 * j, (320, -80), (83 + 79 * j, 112), 0.4)
        card(fr, C(n), x, y, 72)
    pill(fr, "Everyone gets 7 cards", DARK, 320, 206, ease((t - 0.9) / 0.3), 18)
    fr.rrect(20, 256, 600, 100, 14, PANEL)
    for j in range(7):
        a = 0.4 + 0.5 * j
        x, last = 78 + 81 * j, j == 6
        k = ease((t - a) / 0.25)
        if k > 0.05:
            fr.rrect(x - 35, 282 - 14, 70, 76, 12, RED if last else (74, 82, 102), outline=GOLD if last and t > 4.2 else None, width=3)
            fr.text(x, 286, f"Trick {j + 1}", font("Bold", 14), WHITE)
            fr.text(x, 318, "EAT!" if last else "0", font("Black", 22), WHITE)
    fr.caption("Only the last of 7 tricks counts", "Tricks 1 to 6 score nothing. Use them to shed risky cards.")
    return fr


def slide2(t):
    """Sam led a 6: Priya may play 9 or 12 (match or beat) or dump her lowest, the 2."""
    fr = Frame()
    cloth(fr)
    card(fr, C(6), 82, 112, 86, scale=back((t - 0.1) / 0.3))
    pill(fr, "Highest so far", DARK, 108, 206, ease((t - 0.4) / 0.3), 14)
    fr.d.line([(S(200), S(36)), (S(200), S(222))], fill=(160, 185, 140), width=S(2))
    txt = {2: ("Dump lowest", (79, 140, 58), 1.6), 5: ("No", RED, 2.0), 9: ("Beats 6", (79, 140, 58), 2.4), 12: ("Beats 6", (79, 140, 58), 2.8)}
    for j, n in enumerate([2, 5, 9, 12]):
        x = 254 + 101 * j
        tx, col, a = txt[n]
        px, py = x, 120 - (12 if n == 9 and t > 4.2 else 0)
        if n == 9 and t > 4.6:
            px, py = fly(t, 4.6, (x, 108), (143, 120), 0.5)
        card(fr, C(n), px, py, 86, scale=back((t - 0.7 - 0.1 * j) / 0.3), dim=0.5 if n == 5 and t > a else 0,
             glow=GOLD if n == 9 and t > 4.2 else None)
        if n != 9 or t < 4.6:
            pill(fr, tx, col, x, 206, ease((t - a) / 0.25), 14)
    seats(fr, [(w, 3 if w == "Sam" or (w == "Priya" and t > 4.6) else 4, "cards left") for w in WHO], active=1 if t < 5.1 else 2)
    fr.caption("Match or beat the highest card", "Or dump your lowest card instead. You can always do that.")
    return fr


def slide3(t):
    fr = Frame()
    cloth(fr)
    plays = [(0.0, 0, 6), (0.0, 1, 9), (0.7, 2, 3), (1.7, 3, 9)]
    if t < 0.7:
        plays = plays[:2]
        for _, i, n in plays:
            card(fr, C(n), *SLOTS[i], 84)
    else:
        for i, n in ((0, 6), (1, 9)):
            card(fr, C(n), *SLOTS[i], 84, glow=BLUE if i == 1 and 2.5 < t < 3.6 else None)
        trick(fr, t, plays[2:], glow=(3,) if t > 2.5 else ())
    pill(fr, "Dumps a 3", DARK, SLOTS[2][0], 204, window(t, 1.2, 2.6), 14)
    pill(fr, "It's a tie...", BLUE, SLOTS[1][0], 204, window(t, 2.6, 5.4), 14)
    pill(fr, "Later card wins!", GOLD, SLOTS[3][0], 204, ease((t - 3.4) / 0.3), 14)
    a = 2 if t < 0.7 else 3 if t < 1.7 else None
    seats(fr, [(w, n, "cards left") for w, n in zip(WHO, (3, 3, 4 if t < 0.7 else 3, 4 if t < 1.7 else 3))],
          active=a, gold=(3,) if t > 3.8 else ())
    fr.caption("Highest card wins the trick", "If it's tied, the later card wins. The winner leads next.")
    return fr


P4 = [(0.2, 3, 8), (1.5, 0, 5), (2.1, 1, 12), (2.7, 2, 11)]


def slide4(t):
    fr = Frame()
    cloth(fr)
    pill(fr, "Trick 7", RED, 320, 36, ease(t / 0.3), 17)
    trick(fr, t, P4, glow=(1,) if t > 3.5 else (), col=RED)
    pill(fr, "Highest!", RED, SLOTS[1][0], 204, ease((t - 3.5) / 0.3), 16)
    up = t > 4.3
    k = window(t, 4.3, 5.8)
    totals(fr, [6, 12 if up else 0, 9, 4], active=nxt(t, P4), badges={1: ("+12", RED, k)} if up else None)
    fr.caption("Win the last trick, eat the pickles", "Your winning card's number is added to your score. That's bad!")
    return fr


P5 = [(0.2, 1, 5), (1.5, 2, 11), (2.1, 3, 8), (2.7, 0, 1)]


def slide5(t):
    """A 1 in the last trick: everyone eats their own card."""
    fr = Frame()
    cloth(fr)
    pill(fr, "Trick 7", RED, 320, 36, ease(t / 0.3), 17)
    trick(fr, t, P5, glow=(0,) if t > 3.3 else (), col=GREEN)
    pill(fr, "A 1!", GREEN, SLOTS[0][0], 204, window(t, 3.2, 4.0), 17)
    up = t > 4.2
    for i, n in ((0, 1), (1, 5), (2, 11), (3, 8)):
        pill(fr, f"eats {n}", RED if i else GREEN, SLOTS[i][0], 204, ease((t - 4.1) / 0.3), 16)
    vals = [7, 17, 20, 12] if up else [6, 12, 9, 4]
    k = window(t, 4.2, 6.2)
    totals(fr, vals, active=nxt(t, P5), badges={i: (f"+{n}", RED, k) for i, n in ((0, 1), (1, 5), (2, 11), (3, 8))} if up else None)
    fr.caption("Unless someone plays a 1!", "Then everyone eats their own card. The 1 only costs its owner 1.")
    return fr


def slide6(t):
    fr = Frame()
    cloth(fr)
    end = t > 3.4
    card(fr, C(10), 320, 116, 96, scale=back((t - 0.2) / 0.3), glow=RED if t > 0.8 else None)
    pill(fr, "Alex wins the last trick", RED, 320, 210, window(t, 0.6, 2.2), 16)
    pill(fr, "Alex has passed 21 pickles", WHITE, 320, 210, window(t, 2.3, 3.5), 16)
    pill(fr, "The host ends the game", GOLD, 320, 210, ease((t - 3.5) / 0.3), 16)
    up = t > 1.2
    k = window(t, 1.2, 3.4)
    totals(fr, [7, 17, 30 if up else 20, 12], gold=(0,) if t > 4.2 else (), badges={2: ("+10", RED, k)} if up and k > 0 else None)
    confetti(fr, t, 4.2, h=230, n=36)
    fr.caption("Fewest pickles wins!", "After each round, the host decides whether to play on.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.8), (slide3, 5.4), (slide4, 5.8), (slide5, 6.2), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("pickle", SLIDES)
