#!/usr/bin/env python3
"""Quick Rules carousel for Carte Royal Mafia: 4 players, 9 cards each, one full deal.
Sam and Maya hold Mafia cards, Priya the Warlock, Alex neither."""
from mafia_kit import *

U = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(U + "images/carte_royal_mafia/wallpaper_speakeasy.jpg", 700)
BACK = art(U + "v1694482260/pirate_cardback_cii39m.png")
GOLDC, TOWNC = (245, 185, 50), (170, 196, 240)
SPECIAL = dict(M="mafia", W="warlock", P="police_officer", D="dagger")
WHO = ["Sam", "Priya", "Alex", "Maya"]
WARL = (178, 112, 214)
SEATX = [20 + i * 152.5 + 71 for i in range(4)]


def C(code):
    """G13 / T2 / M / W / P / D."""
    name = SPECIAL.get(code) or ("gold_" if code[0] == "G" else "townsperson_") + code[1:]
    return art(U + f"images/carte_royal_mafia/{name}.png")


HANDS = [("Sam", "G2 G6 G13 T3 T5 T9 T14 M D", 7, "Mafia", EVIL),
         ("Priya", "G4 G7 G11 G15 T1 T6 T10 T12 W", 8, "Warlock", WARL),
         ("Alex", "G1 G5 G9 G12 T2 T8 T11 T15 P", None, "Townsperson", TOWN)]


def slide1(t):
    """Your role comes from your hand."""
    fr = Frame()
    board(fr, WALL, 0.45)
    for r, (who, cards, key, role, col) in enumerate(HANDS):
        y, t0 = 72 + r * 114, 1.5 + r * 1.0
        fr.ellipse(62, y - 8, 20, 20, CAST[who])
        fr.text(62, y + 26, who, font("Bold", 16), WHITE)
        for i, c in enumerate(cards.split()):
            k = ease((t - 0.05 * i - 0.1 * r) / 0.3)
            x, up = 126 + i * 40, i == key and t > t0
            if not up:
                card(fr, C(c), x, y, 64, scale=k, dim=0.45 if t > t0 else 0)
        if key is not None and t > t0:
            card(fr, C(cards.split()[key]), 126 + key * 40, y - 4, 70, glow=GOLD)
        pill(fr, role, col, 550, y - 4, ease((t - t0 - 0.2) / 0.3), 17)
        if t > t0 + 0.4:
            fr.text(550, y + 30, ("has a Mafia card", "has the Warlock", "has neither")[r], font("Bold", 15), WHITE)
    fr.caption("Your hand is your secret role", "The Warlock is secretly on Team Mafia. Roles change every round.")
    return fr


SLOTS = [(125, 138), (255, 138), (385, 138), (515, 138)]
PLAYS = [(0.6, 0, "G13"), (1.6, 1, "G4"), (2.5, 2, "T2"), (3.4, 3, "G3")]


def slide2(t):
    """Gold is led, so Townsperson is trump: T2 beats G13."""
    fr = Frame()
    board(fr, WALL, 0.45, h=256)
    win = t > 4.1
    seats(fr, [(w, "") for w in WHO], active=next((i for pt, i, c in PLAYS if t < pt), None), gold=(2,) if win else (), y=282, h=72)
    if t > 1.0:
        pill(fr, "LEAD: Gold", GOLDC, 230, 40, ease((t - 1.0) / 0.3), 16)
        pill(fr, "TRUMP: Townsperson", TOWNC, 410, 40, ease((t - 1.2) / 0.3), 16)
    for pt, i, c in PLAYS:
        if t >= pt:
            x, y = fly(t, pt, (SEATX[i], 310), SLOTS[i])
            card(fr, C(c), x, y, 92, glow=GOLD if i == 2 and win else None, dim=0.4 if win and i != 2 else 0)
    pill(fr, "Alex wins the trick!", GOLD, 320, 236, ease((t - 4.1) / 0.3), 19)
    fr.caption("The other suit is always trump", "Play any card. Any trump beats the lead suit, then highest wins.")
    return fr


def pile_row(fr, t, y, who, cards, want, role, col, t0, total):
    fr.rrect(34, y - 70, 572, 140, 14, mix(col, (18, 20, 28), 0.72), outline=col, width=2)
    fr.ellipse(82, y - 24, 20, 20, CAST[who])
    fr.text(82, y + 12, who, font("Bold", 17), WHITE)
    pill(fr, role, col, 92, y + 44, 1, 14)
    for i, c in enumerate(cards):
        good = c[0] == want
        k = ease((t - t0 - 0.12 * i) / 0.3)
        card(fr, C(c), 190 + i * 84, y, 76, scale=k, dim=0 if good or t < t0 + 1.2 else 0.65, glow=GOLD if good and t > t0 + 1.2 else None)
    pill(fr, total, GOLD, 546, y, ease((t - t0 - 1.6) / 0.3), 20)


def slide3(t):
    """Alex's trick: G13 (4) + G4 (1) + G3 (0). Sam's trick: T9 (2) + T6 (1)."""
    fr = Frame()
    board(fr, WALL, 0.6)
    pile_row(fr, t, 98, "Alex", ["G13", "G4", "T2", "G3"], "G", "Townsperson", TOWN, 0.2, "5 points")
    pile_row(fr, t, 260, "Sam", ["G5", "G8", "T9", "T6"], "T", "Mafia", EVIL, 2.2, "3 points")
    fr.caption("Score the icons you capture", "Town and Warlock score Gold. Mafia score Townsperson icons.")
    return fr


SP = [("M", EVIL, "Previous card +1", "If led: trump 16"), ("W", WARL, "Lead 16", ""),
      ("P", (110, 170, 225), "Trump 16", "With Mafia: lead 0"), ("D", (110, 220, 200), "Trump 0", "")]


def slide4(t):
    """Special cards."""
    fr = Frame()
    board(fr, WALL, 0.55)
    for i, (c, col, a, b) in enumerate(SP):
        x, t0 = 92 + i * 152, 0.2 + 0.9 * i
        sq, front = flip_at(t, t0)
        card(fr, C(c) if front else BACK, x, 132, 130, h=195, flip=sq, r=9)
        pill(fr, a, col, x, 258, ease((t - t0 - 0.4) / 0.3), 15)
        if b and t > t0 + 0.8:
            fr.text(x, 296, b, font("Bold", 15), WHITE)
    pill(fr, "Playing a Mafia card reveals you!", EVIL, 320, 332, ease((t - 4.3) / 0.3), 17)
    fr.caption("Special cards bend the rules", "With 3 players, one Mafia and the Police Officer sit out.")
    return fr


def slide5(t):
    """Halving."""
    fr = Frame()
    for i, (who, role, col, c, a, b, unit) in enumerate((("Alex", "Townsperson", TOWN, "M", 10, 5, "points"), ("Sam", "Mafia", EVIL, "D", 12, 6, "points"))):
        x0, t0 = 24 + i * 302, 0.4 + i * 1.9
        fr.rrect(x0, 16, 290, 342, 16, mix(col, (18, 20, 28), 0.72), outline=col, width=3)
        fr.ellipse(x0 + 60, 52, 18, 18, CAST[who])
        fr.text(x0 + 88, 52, who, font("Black", 20), WHITE, "lm")
        pill(fr, role, col, x0 + 208, 52, 1, 16)
        k = ease((t - t0) / 0.5)
        half = t > t0 + 0.9
        fr.text(x0 + 208, 156, str(b if half else a), font("Black", 66), RED if half else WHITE)
        fr.text(x0 + 208, 208, unit, font("Bold", 20), SUBTEXT)
        if k > 0:
            card(fr, C(c), x0 + 92, 182, 132, r=9, scale=back(k), glow=RED if half else None)
        pill(fr, "Halved!", RED, x0 + 208, 260, ease((t - t0 - 0.9) / 0.3), 20)
        fr.text(x0 + 145, 322, ("Captured a Mafia card", "Captured a Dagger")[i], font("Bold", 19), WHITE)
    fr.caption("Watch what you capture!", "Warlocks are halved by Mafia cards too. One is enough.")
    return fr


ROUND = dict(Sam=(20, 6, "Mafia", EVIL), Priya=(11, 14, "Warlock", WARL), Alex=(24, 5, "Townsperson", TOWN), Maya=(15, 8, "Mafia", EVIL))


def slide6(t):
    """Totals are individual: Sam 26, Priya 25, Alex 29, Maya 23."""
    fr = Frame()
    board(fr, WALL, 0.55, h=204)
    confetti(fr, t, 4.0, h=200, n=40)
    up = t > 2.8
    for i, n in enumerate(WHO):
        old, add, role, col = ROUND[n]
        x = SEATX[i]
        sq, front = flip_at(t, 0.5 + 0.35 * i)
        card(fr, C({"Mafia": "M", "Warlock": "W", "Townsperson": "T10"}[role]) if front else BACK, x, 94, 88, h=132, flip=sq)
        pill(fr, role, col, x, 182, ease((t - 0.9 - 0.35 * i) / 0.3), 15)
    k = window(t, 2.8, 5.6)
    seats(fr, [(n, ROUND[n][0] + (ROUND[n][1] if up else 0)) for n in WHO], y=236, h=120, gold=(2,) if t > 4.0 else (),
          badges=None if t > 4.0 else {i: (f"+{ROUND[n][1]}", GOLD, k) for i, n in enumerate(WHO)})
    fr.caption("The highest total wins", "Each round adds to your own total, whatever role you had.")
    return fr


SLIDES = [(slide1, 5.8), (slide2, 6.0), (slide3, 5.8), (slide4, 6.0), (slide5, 5.4), (slide6, 5.8)]
if __name__ == "__main__":
    kit_cli("carte_royal_mafia", SLIDES)
