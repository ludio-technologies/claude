#!/usr/bin/env python3
"""Quick Rules carousel for Anger Management."""
from tricks_kit import *

ART_ = BASE + "images/anger_management/"
WALL = art(BASE + "blue_background_izlan7.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
TRUMPS = {"red": (234, 67, 53), "green": (52, 168, 83)}


def A(suit, rank=None):
    return art(ART_ + (f"{suit}_{rank}.png" if rank is not None else f"action_{suit}.png"), 240)


def trump(fr, suit, k=1.0):
    pill(fr, f"Trump: {suit.upper()}", TRUMPS[suit], 320, 34, k, 17, ink=WHITE)


def winner(plays, tr):
    cards = [p for p in plays if p[2] in ("red", "green", "yellow", "blue", "purple", "orange")]
    return won_by(cards, tr, int)


P2 = [(0.5, 0, "blue", 9), (1.2, 1, "blue", 12), (1.9, 2, "green", 3), (2.6, 3, "blue", 14)]
P3 = [(0.4, 2, "yellow", 8), (1.0, 3, "yellow", 13), (1.8, 0, "change_trump"), (3.2, 1, "red", 2)]
assert winner(P2, "green") == 2 and seats_around(P2)
assert winner(P3, "green") == 3 and winner(P3, "red") == 1 and seats_around(P3)
BIDS, WON = [2, 1, 1, 0], [2, 2, 1, 0]
PTS = [w + (10 if w == b else -5) for w, b in zip(WON, BIDS)]
assert sum(WON) == 5 and PTS == [12, -3, 11, 10]


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    trump(fr, "green")
    mine = [A("green", 13), A("green", 11), A("red", 4), A("blue", 2), A("bonus")]
    for j, im in enumerate(mine):
        card(fr, im, 120 + 100 * j, 140, 84, scale=back((t - 0.1 * j) / 0.35), glow=GOLD if j < 2 and t > 1.4 else None)
    when = [1.8, 2.8, 3.4, 4.0]
    act = next((i for i in range(4) if t < when[i]), None)
    seats(fr, [(w, f"Bid {BIDS[i]}" if t >= when[i] else "") for i, w in enumerate(WHO)], active=act)
    pill(fr, "Sam's hand", WHITE, 320, 222, ease((t - 0.5) / 0.3), 15)
    cap(fr, "Bid how many tricks you'll win", "Look at your cards, then everyone bids, one at a time.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    trump(fr, "green")
    seats(fr, [(w, "") for w in WHO], active=turn(t, P2), gold=(2,) if t >= 4.0 else (), h=70)
    trick(fr, t, P2, A, winner=2, win_t=3.5, y=124, seat_y=290)
    pill(fr, "Blue was led", BLUE, 320, 208, window(t, 0.9, 3.2), 16, ink=WHITE)
    pill(fr, "Trump beats every other color!", GOLD, 320, 208, ease((t - 3.5) / 0.3))
    cap(fr, "Follow the led color if you can", "The highest card in that color wins, unless trump is played.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    new = t >= 2.6
    trump(fr, "red" if new else "green", 1 if t < 2.6 else 0.5 + (t - 2.6) / 0.4)
    seats(fr, [(w, "") for w in WHO], active=turn(t, P3), gold=(1,) if t >= 4.3 else (), h=70)
    trick(fr, t, P3, A, winner=1, win_t=3.9, y=124, seat_y=290)
    pill(fr, "New random trump!", WHITE, 320, 208, window(t, 2.4, 3.5))
    pill(fr, "Red 2 is trump now, so it wins", GOLD, 320, 208, ease((t - 3.9) / 0.3))
    cap(fr, "Action cards shake things up", "Change Trump picks a new trump color in the middle of a trick.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=340)
    rows = [("no_trump", "Trump is gone"), ("change_trump", "Random new trump"), ("wild", "A 16 in any color"),
            ("bonus", "+5 to the winner"), ("mad", "-5 to the winner")]
    xs = [(130, 88), (320, 88), (510, 88), (225, 258), (415, 258)]
    for i, (c, s) in enumerate(rows):
        x, y = xs[i]
        t0 = 0.2 + 0.75 * i
        on = t0 <= t < t0 + 0.75
        card(fr, A(c), x, y, 84, scale=back((t - t0) / 0.35), glow=GOLD if on else None)
        if t > t0 + 0.2:
            fr.text(x, y + 70, s, font("Bold", 17), WHITE)
    cap(fr, "Meet the five Action cards", "+5 and -5 go to the player who wins that trick.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    for i, w in enumerate(WHO):
        x = seat_x(4)[i]
        t0 = 0.4 + 0.9 * i
        fr.rrect(x - 66, 34, 132, 190, 12, (24, 30, 42))
        fr.text(x, 62, f"Bid {BIDS[i]}", font("Bold", 20), WHITE)
        fr.text(x, 92, f"Won {WON[i]}", font("Bold", 20), WHITE)
        if t > t0:
            hit = WON[i] == BIDS[i]
            fr.text(x, 136, f"+{WON[i]} tricks" if WON[i] != 1 else "+1 trick", font("Bold", 17), SUBTEXT)
            pill(fr, "+10 hit!" if hit else "-5 miss", GREEN if hit else RED, x, 180, ease((t - t0 - 0.2) / 0.3), 17, ink=WHITE if not hit else INK)
    seats(fr, [(w, f"{PTS[i]:+d}" if t > 0.9 + 0.9 * i else "") for i, w in enumerate(WHO)])
    cap(fr, "Hit your bid exactly for +10", "Miss it and lose 5. Each trick you win is +1 either way.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL)
    r = min(4, int(t / 0.7))  # default Medium game: 10, 8, 6, 4, 2 cards
    confetti(fr, t, 3.7, h=230)
    fr.text(320, 46, f"Round {r + 1} of 5", font("Black", 26), WHITE)
    n = [10, 8, 6, 4, 2][r]
    cols = ["red", "orange", "yellow", "green", "blue", "purple", "red", "blue", "green", "orange"]
    ranks = [12, 3, 8, 15, 1, 6, 9, 10, 0, 14]
    for j in range(n):
        card(fr, A(cols[j], ranks[j]), 320 + (j - (n - 1) / 2) * 54, 130, 50)
    fr.text(320, 212, f"{n} cards each" if n > 1 else "1 card each", font("Bold", 18), WHITE)
    end = [74, 41, 88, 60]
    seats(fr, [(w, end[i], "points") if t > 3.4 else (w, "") for i, w in enumerate(WHO)], gold=(2,) if t > 3.8 else ())
    assert max(end) == end[2]
    cap(fr, "Most points after the last round wins", "Fewer cards each round. Default Medium: 10, 8, 6, 4, 2 cards.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.4), (slide3, 5.8), (slide4, 5.4), (slide5, 5.6), (slide6, 6.0)]
if __name__ == "__main__":
    kit_cli("anger_management", SLIDES)
