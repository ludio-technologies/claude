#!/usr/bin/env python3
"""Quick Rules carousel for An Apple a Day. Slides 1-3 follow one round; 4 and 5 are later."""
from tricks_kit import *

APPLE, DOC = art(BASE + "images/an_apple_a_day/apple.png", 240), art(BASE + "images/an_apple_a_day/doctor.png", 240)
BACK = art(BASE + "images/llama_party/forest_cardback.webp", 300)
WALL = art(BASE + "orchard_wallpaper_vcwi5b.jpg", 700)
PASS = art(BASE + "images/picky_eaters/special/pass.png", 240)
BID = {n: art(BASE + f"images/discrete_dodgeball/throw-{n:02d}.png", 240) for n in (2, 3)}
WHO = ["Sam", "Priya", "Alex"]
PX = seat_x(3)
CW, CH = 70, 90


def back_card(fr, x, y, w=CW, flip=1.0):
    card(fr, BACK, x, y, w, w * CH / CW, flip=flip)


def slot(i, j, n, y):
    return PX[i] + 84 * (j - (n - 1) / 2), y


def piles(fr, counts, y, w=CW):
    for i, n in enumerate(counts):
        for j in range(n):
            back_card(fr, *slot(i, j, n, y), w)


def slide1(t):
    """Sam's hand, then cards go down one at a time."""
    fr = Frame()
    table(fr, WALL)
    plays = [(2.2, 0), (3.0, 1), (3.8, 2), (4.6, 0), (5.4, 1)]
    gone = [sum(1 for pt, i in plays if t >= pt and i == k) for k in range(3)]
    nxt = turn(t, plays) if t < 5.5 else 2
    seats(fr, [(w, f"{4 - gone[i]} in hand") for i, w in enumerate(WHO)], active=nxt, h=70)
    if t < 2.0:
        for j, im in enumerate([APPLE, APPLE, APPLE, DOC]):
            card(fr, im, 320 + (j - 1.5) * 118, 136, 100, scale=back((t - 0.1 * j) / 0.4))
        pill(fr, "Sam's 4 cards", WHITE, 320, 38, ease((t - 0.5) / 0.3), 16)
    else:
        for pt, i in plays:
            if t >= pt:
                j = sum(1 for p, k in plays if k == i and p < pt)
                x, y = fly(t, pt, (PX[i], 300), slot(i, j, 1 if i == 2 else 2, 130), 0.45)
                back_card(fr, x, y)
        pill(fr, "One card each turn", WHITE, 320, 38, ease((t - 2.2) / 0.3), 16)
    cap(fr, "Place cards face down", "Everyone starts with 3 Apples and 1 Doctor. Take turns.")
    return fr


BIDS = [(0.9, 2, 2), (2.1, 0, 3), (3.3, 1, "pass"), (4.3, 2, "pass")]


def slide2(t):
    """Piles are 2, 2, 1. Alex opens with 2, Sam raises to 3, the others pass."""
    fr = Frame()
    table(fr, WALL)
    piles(fr, (2, 2, 1), 70, 58)
    pl = [(pt, i) for pt, i, _ in BIDS]
    seats(fr, [(w, "2 in hand" if i < 2 else "3 in hand") for i, w in enumerate(WHO)],
          active=turn(t, pl) if t < 4.8 else 0, h=70)
    for pt, i, b in BIDS:
        if t >= pt and not (b == 2 and t >= 4.8):
            x, y = fly(t, pt, (PX[i], 300), (PX[i], 182), 0.45)
            card(fr, PASS if b == "pass" else BID[b], x, y, 70, glow=GOLD if b == 3 and t > 4.9 else None)
    pill(fr, "Sam must flip 3 Apples!", GOLD, 320, 126, ease((t - 5.0) / 0.3), 20)
    cap(fr, "Bid how many you can flip", "On your turn, start the bidding. Then others raise or pass.")
    return fr


def flips(fr, t, counts, fl, y=124):
    """fl: [(time, seat, index, APPLE|DOC)]"""
    for i, n in enumerate(counts):
        for j in range(n):
            x, yy = slot(i, j, n, y)
            hit = [f for f in fl if f[1] == i and f[2] == j]
            q, front = flip_at(t, hit[0][0]) if hit else (1, False)
            if front:
                card(fr, hit[0][3], x, yy, CW, CH, flip=q)
            else:
                back_card(fr, x, yy, flip=q)


F3 = [(0.7, 0, 1, APPLE), (1.7, 0, 0, APPLE), (3.2, 1, 1, APPLE)]


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    flips(fr, t, (2, 2, 1), F3)
    n = sum(1 for f in F3 if t > f[0] + 0.3)
    pill(fr, f"Apples: {n} of 3", WHITE, 320, 42, 1, 17)
    pill(fr, "Sam's own pile first", WHITE, PX[0], 212, window(t, 0.4, 2.7), 15)
    pill(fr, "Then someone else's", WHITE, PX[1], 212, window(t, 2.8, 4.0), 15)
    pill(fr, "Bid made!", GREEN, 320, 212, ease((t - 4.1) / 0.3), 20)
    k = window(t, 4.2, 6.1)
    seats(fr, [("Sam", "1 point" if t > 4.2 else "0 points"), ("Priya", "0 points"), ("Alex", "0 points")],
          active=0, badges={0: ("+1", GREEN, k)} if k else None)
    cap(fr, "Flip your own pile first", "Flip as many Apples as you bid and you score a point.")
    return fr


F4 = [(0.7, 2, 0, APPLE), (2.2, 0, 0, DOC)]


def slide4(t):
    """A later round: Alex bid 2. Own Apple, then Sam's Doctor. 4 cards -> 3."""
    fr = Frame()
    table(fr, WALL)
    flips(fr, t, (1, 2, 1), F4)
    pill(fr, "Alex bid 2", WHITE, 320, 42, 1, 17)
    pill(fr, "A Doctor! The bid fails", RED, 320, 212, ease((t - 2.9) / 0.3), 20)
    k = window(t, 3.8, 5.6)
    seats(fr, [("Sam", "1 point", "4 cards"), ("Priya", "0 points", "4 cards"),
               ("Alex", "0 points", "3 cards" if t > 3.9 else "4 cards")], active=2,
          badges={2: ("-1 card", RED, k)} if k else None)
    cap(fr, "Flip a Doctor and you fail", "You lose a card for the next round.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    confetti(fr, t, 1.9, h=230)
    for j in range(3):
        q, front = flip_at(t, 0.3 + 0.5 * j)
        x = 320 + (j - 1) * 120
        if front:
            card(fr, APPLE, x, 110, 92, flip=q)
        else:
            back_card(fr, x, 110, 92, flip=q)
    pill(fr, "Second successful bid!", GOLD, 320, 208, ease((t - 1.9) / 0.3), 20)
    k = window(t, 1.9, 2.8)
    seats(fr, [("Sam", "2 points" if t > 1.9 else "1 point"), ("Priya", "1 point"), ("Alex", "0 points")],
          active=0, gold=(0,) if t > 2.8 else (), badges={0: ("+1", GREEN, k)} if k else None)
    cap(fr, "First to 2 points wins!", "You also win if everyone else runs out of cards.")
    return fr


SLIDES = [(slide1, 6.4), (slide2, 6.4), (slide3, 6.2), (slide4, 5.6), (slide5, 5.0)]
if __name__ == "__main__":
    kit_cli("an_apple_a_day", SLIDES)
