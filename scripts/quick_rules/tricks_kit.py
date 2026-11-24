"""Shared helpers for the trick-taking / standard-card Quick Rules carousels.

`trick()` draws cards flying from seats to the table, `turn()` says whose border is
lit, `won_by()` works out the real winner (used in asserts, so an example can't lie),
and `cap()` refuses a sub-line that would wrap.
"""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
RANKS = "2 3 4 5 6 7 8 9 10 J Q K A".split()


def C(suit, rank):
    return art(BASE + f"images/standard_cards/{suit}_{rank}.png", 240)


def cap(fr, head, sub):
    assert fr.textw(sub, font("Bold", 19)) <= W - 70, ("sub wraps", sub)
    assert fr.textw(head, font("Black", 30)) <= W - 40, ("head too wide", head)
    fr.caption(head, sub)


def seat_x(n, x0=20, w=600):
    sw = (w - 10 * (n - 1)) / n
    return [x0 + i * (sw + 10) + sw / 2 for i in range(n)]


def slots(n, y=118):
    return [(x, y) for x in seat_x(n)]


def trick(fr, t, plays, img, n=4, winner=None, win_t=99, w=74, y=118, seat_y=300, gone=None):
    """plays: [(time, seat, *card)]; img(*card) -> image. After win_t the winner's card
    glows; from `gone` (seconds) all cards fly to the winner's seat."""
    sl, sx = slots(n, y), seat_x(n)
    for pt, i, *c in plays:
        if t < pt:
            continue
        x, yy = fly(t, pt, (sx[i], seat_y), sl[i], 0.45)
        s = 1.0
        if gone is not None and t >= gone:
            x, yy = fly(t, gone, sl[i], (sx[winner], seat_y - 10), 0.55)
            s = 1 - 0.9 * ease((t - gone) / 0.55)
            if t >= gone + 0.55:
                continue
        card(fr, img(*c), x, yy, w, scale=s, glow=GOLD if i == winner and win_t <= t and s == 1 else None)


def turn(t, plays):
    nxt = [i for pt, i, *_ in plays if t < pt + 0.1]
    return nxt[0] if nxt else None


def won_by(plays, trump=None, rank=RANKS.index):
    """Seat that wins [(time, seat, suit, rank)] under normal trick rules."""
    led = plays[0][2]

    def key(p):
        s, r = p[2], p[3]
        return (2 if s == trump else 1 if s == led else 0, rank(r) if s in (trump, led) else -1)
    return max(plays, key=key)[1]


def seats_around(plays, n=4):
    """True when plays go round the table in seat order."""
    order = [p[1] for p in plays]
    return all((a + 1) % n == b for a, b in zip(order, order[1:])) and len(set(order)) == len(order)
