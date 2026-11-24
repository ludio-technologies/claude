#!/usr/bin/env python3
"""Quick Rules carousel for Nothing to Declare. Slides 2-5 follow round 1: Maya is the Officer,
everyone starts with $50. Slide 6 is the end of the game."""
from tricks_kit import *

N = BASE + "images/zee_games/nothing_to_declare/"
P = {k: art(N + k + ".png", 300) for k in ("bears", "chocolate", "coffee", "syrup", "eggs", "cigars", "lizards", "fireworks", "cardback", "open", "wave",
                                           "declare_bears", "declare_chocolate", "declare_coffee", "declare_syrup", "officer_desk", "bribe_5")}
WALL = art(N + "wallpaper.png", 700)
WORTH = {"bears": 2, "chocolate": 3, "coffee": 3, "syrup": 4, "eggs": 6, "cigars": 7, "lizards": 8, "fireworks": 9}
FINE = {"bears": 2, "chocolate": 3, "coffee": 3, "syrup": 4, "eggs": 4, "cigars": 4, "lizards": 4, "fireworks": 4}
WHO = ["Sam", "Priya", "Alex", "Maya"]
PX = seat_x(4)
OFFICER = (226, 60, 60)


def cams(fr, cash, small=("", "", "", "Officer"), badges=None, officer=3, gold=()):
    seats(fr, [(w, f"${cash[i]}", small[i]) for i, w in enumerate(WHO)], badges=badges, gold=gold)
    if officer is not None:
        fr.rrect(PX[officer] - 71.25, 256, 142.5, 100, 12, None, outline=OFFICER, width=3)


def case_label(fr, s, x, y, col=(214, 170, 44), size=15):
    f = font("Black", size)
    w = fr.textw(s, f) + 20
    fr.rrect(x - w / 2, y - 13, w, 26, 8, col)
    fr.text(x, y, s, f, INK)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.3)
    for r, (lab, col, ks) in enumerate((("Legal", (46, 150, 80), ("bears", "chocolate", "coffee", "syrup")),
                                        ("Contraband", (208, 40, 50), ("eggs", "cigars", "lizards", "fireworks")))):
        y = 104 + 166 * r
        pill(fr, lab, col, 92, y, ease((t - 0.2 - 1.6 * r) / 0.3), 17, ink=WHITE)
        for j, k in enumerate(ks):
            card(fr, P[k], 222 + 112 * j, y, 104, scale=back((t - 0.4 - 1.6 * r - 0.18 * j) / 0.35))
    cap(fr, "Bring goods through Customs", "Souvenirs are safe. Contraband is worth a lot more!")
    return fr


HAND = ["chocolate", "bears", "lizards", "chocolate", "syrup", "eggs"]
PICK = [0, 3, 2]


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.3)
    pill(fr, "Sam's 6 goods", WHITE, 320, 38, 1, 16)
    for j, k in enumerate(HAND):
        x0, y0 = 320 + (j - 2.5) * 97, 140
        if j in PICK:
            n = PICK.index(j)
            t0 = 1.0 + 0.7 * n
            up = t > t0 - 0.4
            x, y = fly(t, t0 + 1.6 - 0.3 * n, (x0, y0 - (10 if up else 0)), (320, 276), 0.5)
            w = lerp(88, 60, ease((t - (t0 + 1.6 - 0.3 * n)) / 0.5))
            if t < t0 + 2.1 - 0.3 * n:
                card(fr, P[k], x, y, w, glow=GOLD if up else None)
        else:
            card(fr, P[k], x0, y0, 88, dim=0.45 if t > 2.6 else 0)
    card(fr, P["cardback"], 320, 278, 88)
    if t > 4.2:
        pill(fr, "3 goods packed", GOLD, 460, 278, ease((t - 4.2) / 0.3), 17)
    cap(fr, "Pack your suitcase", "Swap goods you don't want. Then pack 1 to 5 in secret.")
    return fr


DECL = ["declare_bears", "declare_chocolate", "declare_coffee", "declare_syrup"]


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.3)
    for j, k in enumerate(DECL):
        on = j == 1 and t > 1.4
        card(fr, P[k], 320 + (j - 1.5) * 122, 96, 100, glow=GOLD if on else None, dim=0.5 if t > 1.4 and not on else 0)
    card(fr, P["cardback"], 180, 262, 96)
    if t > 1.7:
        case_label(fr, "Sam: 3 Chocolate", 180, 342 - 6, size=16)
    if t > 2.6:
        fr.text(450, 198, "Really inside", font("Bold", 15), SUBTEXT)
        for j, k in enumerate(("chocolate", "chocolate", "lizards")):
            card(fr, P[k], 372 + 80 * j, 262, 74, scale=back((t - 2.6 - 0.2 * j) / 0.3))
        pill(fr, "Not chocolate!", RED, 532, 330, ease((t - 3.6) / 0.3), 15)
    Glide(SAM, (-140, 200), [(1.3, (320 - 0.5 * 122 + 14, 116))], (-140, 320), 2.3).draw(fr, t)
    cap(fr, "Declare one kind of souvenir", "The number is always true, but the type can be a lie.")
    return fr


def slide4(t):
    """Maya waves Sam's suitcase through for a $5 bribe."""
    fr = Frame()
    table(fr, WALL, dark=0.3)
    paid = t > 3.6
    k = window(t, 3.6, 6.2)
    cams(fr, [45 if paid else 50, 50, 50, 55 if paid else 50], ("1 smuggled" if t > 5.0 else "", "", "", "Officer"),
         badges={0: ("-$5", RED, k), 3: ("+$5", GREEN, k)} if k else None)
    if t < 3.8:
        card(fr, P["cardback"], 320, 106, 92)
        case_label(fr, "Sam: 3 Chocolate", 320, 188)
    else:
        for j, g in enumerate(("chocolate", "chocolate", None)):
            q, front = flip_at(t, 3.9 + 0.25 * j) if g else (1, False)
            x = 320 + (j - 1) * 84
            card(fr, P[g] if front else P["cardback"], x, 106, 76, flip=q, glow=None)
        if t > 4.8:
            pill(fr, "To Sam's stand", GREEN, 264, 184, ease((t - 4.8) / 0.3), 14)
            pill(fr, "Smuggled!", GOLD, 412, 184, ease((t - 5.0) / 0.3), 14)
    if t > 0.8:
        x, y = fly(t, 0.8, (PX[0], 300), (PX[0] + 4, 118), 0.45)
        card(fr, P["bribe_5"], x, y, 100)
    if t > 2.4:
        x, y = fly(t, 2.4, (PX[3], 300), (PX[3] - 4, 118), 0.45)
        card(fr, P["wave"], x, y, 100, glow=GREEN if t > 2.9 else None)
    cap(fr, "Offer the Officer a bribe", "Waved through? They keep the bribe and it all gets in.")
    return fr


def slide5(t):
    """Opened: Priya honest (3 Coffee): Maya pays 3 x $3. Alex lied (2 Maple Syrup): Fireworks fine $4."""
    a, b = 3 * FINE["coffee"], FINE["fireworks"]
    assert (a, b) == (9, 4)
    fr = Frame()
    table(fr, WALL, dark=0.3)
    fr.d.line([(S(320), S(28)), (S(320), S(230))], fill=mix(BG, WHITE, 0.3), width=S(2))
    p1, p2 = t > 2.2, t > 5.2
    cash = [45, 59 if p1 else 50, 46 if p2 else 50, 50 if p2 else 46 if p1 else 55]
    k1, k2 = window(t, 2.2, 4.0), window(t, 5.2, 7.2)
    bd = {1: ("+$9", GREEN, k1), 3: ("-$9", RED, k1)} if k1 else {2: ("-$4", RED, k2), 3: ("+$4", GREEN, k2)} if k2 else None
    cams(fr, cash, ("1 smuggled", "", "", "Officer"), badges=bd)
    case_label(fr, "Priya: 3 Coffee", 170, 38)
    for j in range(3):
        q, front = flip_at(t, 0.8 + 0.2 * j)
        card(fr, P["coffee" if front else "cardback"], 170 + (j - 1) * 88, 118, 82, flip=q)
    pill(fr, "Honest! Maya pays $9", GREEN, 170, 208, ease((t - 1.9) / 0.3), 16)
    if t > 3.0:
        case_label(fr, "Alex: 2 Maple Syrup", 470, 38)
        for j, g in enumerate(("syrup", "fireworks")):
            q, front = flip_at(t, 3.6 + 0.25 * j)
            card(fr, P[g if front else "cardback"], 470 + (j - 0.5) * 100, 118, 82, flip=q,
                 glow=RED if j and t > 4.4 else None, dim=0.45 if j and t > 5.2 else 0)
        pill(fr, "A lie! Alex pays $4", RED, 470, 208, ease((t - 4.6) / 0.3), 16)
    cap(fr, "Or they open it up!", "Honest bags get paid. Lies get confiscated and fined.")
    return fr


def slide6(t):
    goods = 4 * WORTH["chocolate"] + WORTH["lizards"]
    cash, bonus = 58, 15
    total = cash + goods + bonus
    assert (goods, total) == (20, 93)
    fr = Frame()
    table(fr, WALL, dark=0.3)
    won = t > 3.8
    confetti(fr, t, 3.8, h=230)
    for j in range(5):
        x = 84 + 62 * j
        if j < 4:
            card(fr, P["chocolate"], x, 92, 74)
        else:
            q, front = flip_at(t, 1.0)
            card(fr, P["lizards" if front else "cardback"], x + 24, 92, 84, flip=q, glow=GOLD if t > 1.5 else None)
    fr.text(200, 30, "Sam's stand", font("Bold", 15), SUBTEXT)
    rows = [("Cash", f"${cash}", 0.4), ("Goods", f"${goods}", 1.6), ("Most Chocolate", f"${bonus}", 2.4), ("Total", f"${total}", 3.2)]
    for j, (a, b, t0) in enumerate(rows):
        if t > t0:
            y = 44 + 48 * j
            c = GOLD if j == 3 else WHITE
            fr.rrect(404, y - 18, 200, 38, 10, PANEL)
            fr.text(418, y + 1, a, font("Bold", 17), c, "lm")
            fr.text(592, y + 1, b, font("Black", 20), c, "rm")
    pill(fr, "Smuggled goods are revealed", WHITE, 206, 196, ease((t - 1.0) / 0.3), 16)
    seats(fr, [("Sam", f"${total}" if t > 3.2 else "?"), ("Priya", "$85" if t > 3.2 else "?"), ("Alex", "$71" if t > 3.2 else "?"), ("Maya", "$78" if t > 3.2 else "?")],
          gold=(0,) if won else ())
    cap(fr, "Most money wins!", "The Officer changes each round. Cash, goods and bonuses count.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.6), (slide3, 5.6), (slide4, 6.4), (slide5, 7.2), (slide6, 6.0)]
if __name__ == "__main__":
    kit_cli("nothing_to_declare", SLIDES)
