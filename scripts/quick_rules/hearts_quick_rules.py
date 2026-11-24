#!/usr/bin/env python3
"""Quick Rules carousel for Hearts (reference example for qr_kit)."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
C = lambda suit, rank: art(BASE + f"images/standard_cards/{suit}_{rank}.png")
BACK = art(BASE + "v1694482260/pirate_cardback_cii39m.png")
WALL = art(BASE + "hearts_wallpaper_aurkbq.jpg", 700)
SLOTS = [(125, 122), (255, 122), (385, 122), (515, 122)]
WHO = ["Sam", "Priya", "Alex", "Maya"]
SEAT = [(20 + i * 152.5 + 71, 300) for i in range(4)]


def trick(fr, t, plays, winner=None, win_t=99):
    """plays: [(time, seat, suit, rank)] -> cards fly from seat to the table."""
    for pt, i, suit, rank in plays:
        if t >= pt:
            x, y = fly(t, pt, SEAT[i], SLOTS[i])
            card(fr, C(suit, rank), x, y, 74, glow=GOLD if i == winner and t >= win_t else None)


def turn(t, plays):
    nxt = [i for pt, i, *_ in plays if t < pt]
    return nxt[0] if nxt else None


P2 = [(0.6, 0, "clubs", "5"), (1.4, 1, "clubs", "K"), (2.2, 2, "clubs", "9"), (3.0, 3, "clubs", "J")]
P3 = [(0.5, 1, "diamonds", "8"), (1.2, 2, "diamonds", "Q"), (1.9, 3, "hearts", "4"), (3.4, 0, "diamonds", "3")]


def slide1(t):
    """Everyone passes three cards at the same time."""
    fr = Frame()
    table(fr, WALL)
    give = [("spades", "Q"), ("hearts", "K"), ("clubs", "A")]
    seats(fr, [(w, "13", "cards") for w in WHO])
    for j, (s, r) in enumerate(give):          # Sam's picks, face up
        x, y = fly(t, 1.8, (200 + 120 * j, 112), (70 + 24 * j, 222), 0.5)
        if t < 2.3:
            card(fr, C(s, r), x, y, lerp(84, 46, ease((t - 1.8) / 0.5)), scale=back((t - 0.1 * j) / 0.4))
    if t >= 2.3:                               # then all four trios move one seat over
        for i in range(4):
            for j in range(3):
                x, y = fly(t, 2.9, (SEAT[i][0] - 22 + 22 * j, 205), (SEAT[(i + 1) % 4][0] - 22 + 22 * j, 205), 1.0, arc=50 if i == 3 else 20)
                card(fr, BACK, x, y, 46)
    pill(fr, "Sam picks 3 to pass", WHITE, 320, 196, window(t, 0.6, 1.9))
    pill(fr, "Everyone passes at once", WHITE, 320, 80, ease((t - 2.6) / 0.3), 22)
    fr.caption("Pass 3 cards before each hand", "Who you pass to changes every hand. On hand 4, nobody passes.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    trick(fr, t, P2, 1, 3.9)
    pill(fr, "Clubs were led", WHITE, 320, 32, window(t, 1.0, 3.4), 15)
    pill(fr, "Highest club wins the trick", GOLD, 320, 224, ease((t - 3.9) / 0.3))
    seats(fr, [(w, "") for w in WHO], active=turn(t, P2), gold=(1,) if t >= 4.3 else (), h=70)
    fr.caption("Follow suit if you can", "The highest card in the suit that was led wins, then leads next.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    trick(fr, t, P3, 2, 4.2)
    pill(fr, "No diamonds? Play anything!", WHITE, 320, 222, window(t, 2.2, 3.6))
    pill(fr, "Hearts are broken", RED, 320, 222, ease((t - 4.0) / 0.3))
    seats(fr, [(w, "") for w in WHO], active=turn(t, P3), h=70)
    fr.caption("Hearts must be broken first", "You can't lead a Heart until someone has thrown one away.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    card(fr, C("hearts", "7"), 200, 122, 100, scale=back((t - 0.2) / 0.4))
    card(fr, C("spades", "Q"), 440, 122, 100, scale=back((t - 1.6) / 0.4))
    pill(fr, "+1 point", RED, 200, 222, ease((t - 0.7) / 0.3))
    pill(fr, "+13 points!", RED, 440, 222, ease((t - 2.1) / 0.3))
    s = 14 if t > 3.6 else 13 if t > 3.2 else 0
    k = window(t, 3.2, 5.6)
    seats(fr, [("Sam", 4), ("Priya", s), ("Alex", 0), ("Maya", 2)], badges={1: ("+14", RED, k)} if k else None)
    fr.caption("Points are bad!", "Each Heart you win is 1 point. The Queen of Spades is 13.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    for i in range(13):
        card(fr, C("hearts", "A K Q J 10 9 8 7 6 5 4 3 2".split()[i]), 110 + i * 35, 110, 62, scale=back((t - 0.1 * i) / 0.3))
    card(fr, C("spades", "Q"), 562, 110, 62, scale=back((t - 1.5) / 0.3))
    pill(fr, "Alex took all 26 points!", GOLD, 320, 214, ease((t - 2.2) / 0.3), 20)
    up = t > 3.4
    k = window(t, 3.4, 6.2)
    seats(fr, [("Sam", 30 if up else 4), ("Priya", 40 if up else 14), ("Alex", 0), ("Maya", 28 if up else 2)],
          gold=(2,) if t > 4.2 else (), badges={i: ("+26", RED, k) for i in (0, 1, 3)} if k else None)
    fr.caption("Or shoot the moon!", "Take all 26 and everyone else gets them. Fewest points wins!")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.8), (slide3, 5.8), (slide4, 5.6), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("hearts", SLIDES)
