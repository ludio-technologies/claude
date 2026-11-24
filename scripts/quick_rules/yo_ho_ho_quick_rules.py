#!/usr/bin/env python3
"""Quick Rules carousel for Yo Ho Ho."""
from tricks_kit import *

WALL = art(BASE + "pirate_wallpaper_funeoq.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
K = BASE + "v1687931102/images/skull_king/"


def Y(*c):
    return art(K + "_".join(str(x) for x in c) + ".png", 260)


# one 3-card round (Short or Full game): trick 1 is slide 2, trick 2 is slide 4
BIDS, WON = [0, 1, 1, 2], [0, 0, 1, 2]
P1 = [(0.5, 0, "green", 8), (1.1, 1, "green", 3), (1.7, 2, "yellow", 14), (2.3, 3, "black", 1)]
P2 = [(0.4, 3, "pirate", 1), (1.1, 0, "purple", 4), (1.8, 1, "skull_king"), (2.5, 2, "mermaid")]
assert won_by(P1, "black", int) == 3 == P2[0][1] and seats_around(P1) and seats_around(P2) and sum(WON) == 3


def score(bid, won, n):
    if bid == 0:
        return 10 * n if won == 0 else -10 * n
    return 20 * won if bid == won else -10 * abs(bid - won)


PTS = [score(b, w, 3) for b, w in zip(BIDS, WON)]
assert PTS == [30, -10, 20, 40]


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.65)
    show = t > 2.6
    seats(fr, [(w, f"Bid {BIDS[i]}" if show else "?" if t > 1.2 + 0.25 * i else "") for i, w in enumerate(WHO)])
    for j, c in enumerate([("black", 13), ("black", 1), ("pirate", 1)]):
        card(fr, Y(*c), 210 + 110 * j, 116, 90, scale=back((t - 0.2 * j) / 0.4))
    pill(fr, "Maya's hand", WHITE, 320, 204, window(t, 0.6, 2.5), 15)
    pill(fr, "All bids are revealed at once!", GOLD, 320, 204, ease((t - 2.7) / 0.3), 17)
    fr.text(320, 38, "A 3-card round", font("Black", 20), WHITE)
    cap(fr, "Bid how many tricks you'll win", "In a 3-card round, everyone bids from 0 to 3.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.65)
    done = t > 4.0
    seats(fr, [(w, f"Bid {BIDS[i]}", f"won {1 if done and i == 3 else 0}") for i, w in enumerate(WHO)],
          active=turn(t, P1), gold=(3,) if done else ())
    trick(fr, t, P1, Y, winner=3, win_t=3.2, w=78, y=122, seat_y=290)
    pill(fr, "Green was led", (144, 238, 144), 320, 36, window(t, 0.8, 99), 16, ink=INK)
    pill(fr, "Alex has no green", WHITE, 396, 218, window(t, 1.7, 3.1), 15)
    pill(fr, "Black beats every other color!", GOLD, 320, 218, ease((t - 3.2) / 0.3), 17)
    cap(fr, "Follow suit, but Black is trump", "Otherwise, the highest card in the color that was led wins.")
    return fr


LADDER = [(("escape",), "Escape", "loses"), (("green", 14), "Numbers", "1 to 14"), (("mermaid",), "Mermaid", ""),
          (("pirate", 2), "Pirate", ""), (("skull_king",), "Blackbeard", "")]


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.7)
    for j, (c, a, b) in enumerate(LADDER):
        x, t0 = 78 + 121 * j, 0.2 + 0.6 * j
        y = 206 - 26 * j
        card(fr, Y(*c), x, y, 88, scale=back((t - t0) / 0.35), glow=GOLD if t0 <= t < t0 + 0.6 else None)
        if t > t0 + 0.15:
            fr.text(x, y + 72, a, font("Black", 18), WHITE)
        if j and t > t0 + 0.15:
            fr.text(x - 60, y + 13, "<", font("Black", 30), GOLD)
    pill(fr, "Mermaid beats Blackbeard!", GOLD, 190, 60, ease((t - 3.5) / 0.3), 18)
    if t > 4.3:
        card(fr, Y("tigress"), 440, 282, 70, scale=back((t - 4.3) / 0.35))
        fr.text(486, 268, "Anne Bonny", font("Black", 18), WHITE, "lm")
        fr.text(486, 292, "Escape or Pirate", font("Bold", 15), WHITE, "lm")
    cap(fr, "Special cards beat numbers", "Each one beats the cards to its left. Escapes lose to them all.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, dark=0.65)
    done = t > 4.4
    won = [0, 0, 1 if done else 0, 1]
    seats(fr, [(w, f"Bid {BIDS[i]}", f"won {won[i]}") for i, w in enumerate(WHO)],
          active=turn(t, P2), gold=(2,) if done else ())
    trick(fr, t, P2, Y, winner=2, win_t=3.5, w=78, y=122, seat_y=290)
    pill(fr, "Blackbeard beats the Pirate...", WHITE, 320, 218, window(t, 2.2, 3.4), 16)
    pill(fr, "...but the Mermaid wins!", GOLD, 320, 218, ease((t - 3.5) / 0.3), 18)
    cap(fr, "Only the Mermaid beats Blackbeard", "The trick's winner leads the next one.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.75)
    why = [("Bid 0, hit it", "10 x 3 cards"), ("Off by 1", "-10 per trick off"), ("Hit it", "20 x 1 trick"), ("Hit it", "20 x 2 tricks")]
    for i, w in enumerate(WHO):
        x, t0 = SX[i], 0.4 + 0.9 * i
        fr.rrect(x - 68, 34, 136, 190, 12, (22, 30, 38))
        fr.text(x, 62, f"Bid {BIDS[i]}", font("Bold", 20), WHITE)
        fr.text(x, 92, f"Won {WON[i]}", font("Bold", 20), WHITE)
        if t > t0:
            hit = BIDS[i] == WON[i]
            pill(fr, why[i][0], GREEN if hit else RED, x, 140, ease((t - t0) / 0.3), 16, ink=INK if hit else WHITE)
            fr.text(x, 184, why[i][1], font("Bold", 15), WHITE)
    seats(fr, [(w, f"{PTS[i]:+d}" if t > 0.8 + 0.9 * i else "") for i, w in enumerate(WHO)])
    cap(fr, "Hit your bid exactly", "Miss a bid of 0 and you lose 10 for every card you were dealt.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, dark=0.65)
    confetti(fr, t, 3.7, h=230)
    i = min(4, int(t / 0.7))  # default Medium game: 2, 4, 6, 8, 10 cards
    r = [2, 4, 6, 8, 10][i]
    deck = [("green", 5), ("black", 9), ("escape",), ("yellow", 12), ("purple", 7), ("mermaid",), ("green", 13), ("black", 2),
            ("pirate", 3), ("yellow", 6)]
    fr.text(320, 46, f"Round {i + 1} of 5", font("Black", 26), WHITE)
    for j in range(r):
        card(fr, Y(*deck[j]), 320 + (j - (r - 1) / 2) * 56, 128, 52)
    fr.text(320, 210, f"{r} cards each", font("Bold", 18), WHITE)
    end = [130, 210, 90, 160]
    assert max(end) == end[1]
    seats(fr, [(w, end[i], "points") if t > 3.4 else (w, "") for i, w in enumerate(WHO)], gold=(1,) if t > 3.7 else ())
    cap(fr, "Most points after the last round wins", "More cards each round. Default Medium: 2, 4, 6, 8, 10 cards.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 5.4), (slide3, 6.2), (slide4, 5.6), (slide5, 5.6), (slide6, 6.0)]
if __name__ == "__main__":
    kit_cli("yo_ho_ho", SLIDES)
