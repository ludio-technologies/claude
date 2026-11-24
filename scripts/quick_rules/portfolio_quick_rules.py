#!/usr/bin/env python3
"""Quick Rules carousel for Portfolio."""
from tricks_kit import *

D = BASE + "images/zee_games/seed_round/"
A = lambda n: art(D + n + ".png", 300)
WALL = art(D + "wallpaper.png", 700)
BACK = A("cardback")
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
MK = {"forge": 450, "volt": 556}


def base(fr):
    table(fr, WALL, dark=0.0)


def coin(fr, x, y, r=12):
    fr.ellipse(x, y, r, r, (245, 185, 60), outline=(120, 85, 10), width=2)
    fr.text(x, y, "$", font("Black", 15), (90, 60, 5))


def coins(fr, x, y, n):
    for j in range(n):
        coin(fr, x - (n - 1) * 13 + 26 * j, y)


def seatrow(fr, vals, active=None, gold=(), badges=None, small=None):
    seats(fr, [(w, f"${v}") + ((small[i],) if small else ()) for i, (w, v) in enumerate(zip(WHO, vals))], active=active, gold=gold, badges=badges)


def market(fr, cards, counts, glow=None, y=104, w=86):
    for n in cards:
        card(fr, A(n), MK[n], y, w, glow=GOLD if n == glow else None)
        coins(fr, MK[n], y + 76, counts[n])
    fr.text(503, 30, "The market", font("Bold", 15), WHITE)


def slide1(t):
    """Sam draws: 1 coin on each of 2 market cards."""
    fr = Frame()
    base(fr)
    paid = t > 2.2
    seatrow(fr, [8 if paid else 10, 10, 10, 10], active=0, badges={0: ("-2", RED, window(t, 2.2, 9))} if paid else None)
    card(fr, A("act_draw"), 74, 112, 92, glow=GOLD if t > 0.7 else None)
    card(fr, A("act_take"), 176, 112, 92, dim=0.5 if t > 0.7 else 0)
    pile(fr, BACK, 310, 104, 80, "Deck")
    c = 1 if paid else 0
    market(fr, ["forge", "volt"], {"forge": c, "volt": c})
    for n in MK:
        if 1.6 <= t < 2.2:
            coin(fr, *fly(t, 1.6, (SX[0], 290), (MK[n], 180), 0.6, 40))
    if 2.7 <= t < 3.4:
        card(fr, BACK, *fly(t, 2.7, (310, 104), (SX[0], 290), 0.6), 64)
    pill(fr, "1 coin on every market card", GOLD, 470, 224, window(t, 1.6, 9), 16)
    pill(fr, "Then take the top card", WHITE, 160, 218, window(t, 2.7, 9), 16)
    cap(fr, "Step 1: get a card", "DRAW from the deck, but first pay a coin per market card.")
    return fr


def slide2(t):
    """Priya draws too (2 each), then Alex takes Volt with its 2 coins."""
    fr = Frame()
    base(fr)
    p = t > 1.3
    got = t > 3.4
    seatrow(fr, [8, 8 if p else 10, 12 if got else 10, 10], active=2 if t > 1.8 else 1,
            badges={2: ("+2", GREEN, ease((t - 3.4) / 0.3))} if got else None)
    c = 2 if p else 1
    card(fr, A("act_draw"), 74, 112, 92, glow=GOLD if t <= 1.8 else None, dim=0.5 if t > 1.8 else 0)
    card(fr, A("act_take"), 176, 112, 92, glow=GOLD if t > 1.8 else None, dim=0.5 if t <= 1.8 else 0)
    pile(fr, BACK, 310, 104, 80, "Deck")
    if t < 2.8:
        market(fr, ["forge", "volt"], {"forge": c, "volt": c}, glow="volt" if t > 2.2 else None)
    else:
        market(fr, ["forge"], {"forge": 2})
        if t < 3.4:
            x, y = fly(t, 2.8, (MK["volt"], 104), (SX[2], 285), 0.6)
            card(fr, A("volt"), x, y, 86, scale=lerp(1, 0.6, ease((t - 2.8) / 0.6)))
            coins(fr, x, y + 50, 2)
    for n in MK:
        if 0.7 <= t < 1.3:
            coin(fr, *fly(t, 0.7, (SX[1], 290), (MK[n], 180), 0.6, 40))
    pill(fr, "Priya draws too", WHITE, 160, 218, window(t, 0.3, 1.8), 16)
    pill(fr, "Alex takes Volt and 2 coins", GOLD, 160, 218, window(t, 2.0, 9), 16)
    cap(fr, "Or TAKE a market card", "It's free, and every coin sitting on it is yours.")
    return fr


def slide3(t):
    fr = Frame()
    base(fr)
    b = t > 2.6
    paid = t > 3.5
    seatrow(fr, [8, 8, 12, 9 if paid else 10], active=3 if b else 2, badges={3: ("-1", RED, window(t, 3.5, 9))} if paid else None)
    inv, sell = not b and t > 0.5, t > 4.2
    card(fr, A("act_invest"), 74, 112, 92, glow=GOLD if inv else None, dim=0.5 if b else 0.0)
    card(fr, A("act_sell"), 176, 112, 92, glow=GOLD if sell else None, dim=0 if sell else 0.5)
    fr.rrect(250, 46, 130, 152, 10, mix((30, 34, 52), WHITE, 0.08), outline=mix((30, 34, 52), WHITE, 0.3), width=2)
    fr.text(315, 32, "Alex's portfolio", font("Bold", 15), WHITE)
    if t >= 1.2:
        card(fr, A("orbit"), *fly(t, 1.2, (SX[2], 300), (315, 122), 0.6), 94)
    market(fr, ["forge"], {"forge": 3 if paid else 2})
    if 2.9 <= t < 3.5:
        coin(fr, *fly(t, 2.9, (SX[3], 290), (MK["forge"], 180), 0.6, 40))
    if t >= 4.4:
        card(fr, A("tidal"), *fly(t, 4.4, (SX[3], 300), (MK["volt"], 104), 0.6), 86)
    pill(fr, "Alex invests face-up", WHITE, 130, 216, window(t, 1.2, 2.6), 16)
    pill(fr, "Maya pays and draws", WHITE, 130, 216, window(t, 2.8, 4.1), 16)
    pill(fr, "Then sells into the market", WHITE, 140, 216, window(t, 4.2, 9), 16)
    cap(fr, "Step 2: invest or sell", "You can't sell the startup you just took from the market.")
    return fr


def slide4(t):
    """Orbit: Alex was first (seat), Sam ties at 1 each, then Sam's 2nd takes the seat."""
    fr = Frame()
    base(fr)
    n = 2 if t > 1.2 else 1
    seat = t > 1.6
    seats(fr, [(w, "") for w in WHO], active=0, h=70)
    for who, x, k in (("Sam", 110, n), ("Alex", 260, 1)):
        for j in range(k):
            card(fr, A("orbit"), x - 14 + 28 * j, 108, 82, glow=GOLD if who == ("Sam" if seat else "Alex") else None)
        pill(fr, f"{who}: {k}", NAMES[who], x, 188, 1, 15, ink=WHITE)
    if 0.6 <= t < 1.2:
        card(fr, A("orbit"), *fly(t, 0.6, (SX[0], 300), (124, 108), 0.6), 82)
    crown(fr, *fly(t, 1.5, (260, 38), (110, 38), 0.5, 10), 40)
    pill(fr, "Sam takes the Orbit seat!", GOLD, 180, 224, (t - 2.0) / 0.25, 15)
    card(fr, A("orbit"), 480, 90, 82, scale=back((t - 2.4) / 0.3), dim=0.0)
    if t > 2.7:
        fr.text(480, 28, "Orbit in the market", font("Bold", 15), WHITE)
    pill(fr, "Draw without paying here", GREEN, 480, 168, (t - 2.9) / 0.25, 15)
    pill(fr, "But never take it", RED, 480, 206, (t - 3.7) / 0.25, 15)
    cap(fr, "Grab the board seat", "It goes to whoever holds the most visible shares outright.")
    return fr


def slide5(t):
    fr = Frame()
    base(fr)
    confetti(fr, t, 4.6)
    hold = [4, 2, 1, 0]
    pay, win = t > 2.4, t > 3.6
    vals = [16 if win else 7, 10 if pay else 12, 13 if pay else 14, 11]
    assert (hold[1] + hold[2]) * 3 == 9 and 7 + 9 == 16 == max(16, 10, 13, 11) and sum(hold) <= 10
    b = {}
    if pay:
        b = {1: ("-2", RED, ease((t - 2.4) / 0.3)), 2: ("-1", RED, ease((t - 2.4) / 0.3))}
    if win and t < 4.4:
        b[0] = ("+9", GREEN, ease((t - 3.6) / 0.3))
    seatrow(fr, vals, gold=(0,) if t > 4.4 else (), badges=b)
    for i in range(4):
        for j in range(hold[i]):
            card(fr, A("orbit"), SX[i] - 11 * (hold[i] - 1) + 22 * j, 104, 64, scale=back((t - 0.1 * j) / 0.3), glow=GOLD if i == 0 and t > 1.0 else None)
        fr.text(SX[i], 166, f"{hold[i]} Orbit", font("Bold", 15), WHITE)
    for i, c in ((1, 2), (2, 1)):
        if 2.4 <= t < 3.2:
            for j in range(c):
                coin(fr, *fly(t, 2.4 + 0.12 * j, (SX[i], 280), (SX[0], 210), 0.6, 30))
    pill(fr, "Most Orbit!", GOLD, SX[0], 36, (t - 1.0) / 0.25, 16)
    pill(fr, "3 coins received, worth 3 each: +9", GREEN, 400, 216, (t - 3.4) / 0.25, 17)
    cap(fr, "Deck empty? Payday!", "Most shares collects a coin per rival share. Most coins wins!")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.6), (slide3, 6.8), (slide4, 5.6), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("portfolio", SLIDES)
