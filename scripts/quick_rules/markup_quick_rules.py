#!/usr/bin/env python3
"""Quick Rules carousel for Markup."""
from tricks_kit import *

M = BASE + "images/markup/"
CH = lambda n: art(M + f"chickens/{n}.png", 240)
CASH = lambda n: art(M + f"{n}.png", 240)
BID = lambda n: art(BASE + f"images/discrete_dodgeball/throw-{n:02d}.png", 240)
PASS = art(BASE + "images/picky_eaters/special/pass.png", 240)
WALL = art(BASE + "cash_stack_o8ycxc.png", 500)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
LOT = [6, 13, 22, 30]
LX = [176, 272, 368, 464]
START = 18                                      # what the game gives each of 3-4 players

# The whole auction: (seat, bid or 0 for pass). Played across slides 2 to 4.
AUCTION = [(0, 3), (1, 5), (2, 0), (3, 7), (0, 0), (1, 8), (3, 0)]


def run_auction():
    """Checks every move is legal and returns {seat: (chicken, price)}."""
    last, top, left, got, seat = {}, 0, sorted(LOT), {}, None
    for i, b in AUCTION:
        if seat is not None:
            j = (seat + 1) % 4
            while j in got:
                j = (j + 1) % 4
            assert i == j, (i, j)
        seat = i
        if b:
            assert b > top
            top = last[i] = b
        else:
            got[i] = (left.pop(0), math.ceil(last.get(i, 0) / 2))
    w = next(i for i in range(4) if i not in got)
    assert left == [max(LOT)] and last[w] == top
    got[w] = (left[0], top)
    return got


GOT = run_auction()
assert GOT == {2: (6, 0), 0: (13, 2), 3: (22, 4), 1: (30, 8)}


def lot(fr, t, taken):
    """Chickens on the table; taken = {chicken: (time, seat)} fly to their buyer."""
    for j, n in enumerate(LOT):
        if n in taken and t >= taken[n][0]:
            t0, i = taken[n]
            x, y = fly(t, t0, (LX[j], 80), (SX[i] + 48, 324), 0.7)
            card(fr, CH(n), x, y, lerp(74, 32, ease((t - t0) / 0.7)))
        else:
            card(fr, CH(n), LX[j], 80, 74)


def bids(fr, t, shown):
    """shown = [(time, seat, bid or 0)]: the newest card per seat is on top."""
    for t0, i, b in shown:
        if t >= t0:
            x, y = fly(t, t0, (SX[i], 300), (SX[i], 192), 0.4) if t0 > 0 else (SX[i], 192)
            card(fr, BID(b) if b else PASS, x, y, 54)


def purse(fr, cash, active=None, **kw):
    seats(fr, [(w, f"${cash[i]}") for i, w in enumerate(WHO)], active=active, **kw)


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    purse(fr, [START] * 4)
    for j, n in enumerate(LOT):
        k = back((t - 0.3 - 0.35 * j) / 0.4)
        card(fr, CH(n), 110 + 140 * j, 120, 108, scale=k, glow=GOLD if n == 30 and t > 2.6 else None)
    pill(fr, "Most valuable", GOLD, 530, 216, ease((t - 2.6) / 0.3), 15)
    pill(fr, "One chicken per player", WHITE, 250, 216, ease((t - 1.9) / 0.3), 16)
    cap(fr, "First half: buy chickens", "They're numbered 1 to 30. A higher number is worth more.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    ts = [0.6, 1.8, 3.0, 5.0]
    act = 0 if t < 0.9 else 1 if t < 2.1 else 2 if t < 4.3 else 3 if t < 5.4 else 0
    purse(fr, [START] * 4, act)
    lot(fr, t, {6: (3.5, 2)})
    bids(fr, t, [(tt, *a) for tt, a in zip(ts, AUCTION[:4])])
    pill(fr, "Never bid? Passing is free", GREEN, SX[2] - 20, 141, window(t, 3.5, 5.2), 13)
    cap(fr, "Bid higher, or pass", "If you pass, you take the lowest chicken on the table.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    cash = [START - (GOT[0][1] if t > 1.5 else 0), START, START, START - (GOT[3][1] if t > 4.7 else 0)]
    act = 0 if t < 1.9 else 1 if t < 3.2 else 3 if t < 5.0 else None
    b = {}
    if window(t, 1.5, 3.0):
        b[0] = ("-$2", RED, window(t, 1.5, 3.0))
    if window(t, 4.7, 6.4):
        b[3] = ("-$4", RED, window(t, 4.7, 6.4))
    purse(fr, cash, act, badges=b or None)
    lot(fr, t, {6: (-9, 2), 13: (1.0, 0), 22: (4.2, 3)})
    bids(fr, t, [(-9, 0, 3), (-9, 1, 5), (-9, 2, 0), (-9, 3, 7), (0.5, 0, 0), (2.5, 1, 8), (3.7, 3, 0)])
    pill(fr, "Sam bid 3: pays 2", WHITE, SX[0], 140, window(t, 0.9, 2.6), 13)
    pill(fr, "Maya bid 7: pays 4", WHITE, SX[3] + 4, 140, ease((t - 4.0) / 0.3), 13)
    cap(fr, "Passing costs half your bid", "Pay half of your own last bid, rounded up, to the bank.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    paid = t > 2.2
    cash = [START - GOT[i][1] for i in range(4)]
    if not paid:
        cash[1] = START
    purse(fr, cash, 1 if not paid else None, gold=(1,) if t > 2.8 else ())
    lot(fr, t, {6: (-9, 2), 13: (-9, 0), 22: (-9, 3), 30: (1.4, 1)})
    bids(fr, t, [(-9, 0, 0), (-9, 1, 8), (-9, 2, 0), (-9, 3, 0)])
    pill(fr, "Last one in!", GOLD, SX[1], 136, window(t, 0.4, 1.8), 16)
    pill(fr, "Priya pays all $8", RED, SX[1], 136, ease((t - 2.0) / 0.3), 15)
    cap(fr, "The last bidder wins the best", "The winner pays their full bid. Repeat until all are bought.")
    return fr


SELL = [0, 5, 9, 14]
SOLD = {i: GOT[i][0] for i in range(4)}
PAY = {i: c for i, c in zip(sorted(SOLD, key=SOLD.get), SELL)}
assert PAY == {2: 0, 0: 5, 3: 9, 1: 14}


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    cash = [START - GOT[i][1] for i in range(4)]
    purse(fr, cash)
    for i in range(4):
        x, y = fly(t, 0.4, (SX[i], 300), (SX[i], 182), 0.5)
        if t > 0.4:
            q, front = flip_at(t, 1.8)
            if front:
                card(fr, CH(SOLD[i]), x, y, 66, flip=q)
            else:
                card(fr, BACK, x, y, 66, 86, flip=q)
    for j, i in enumerate(sorted(PAY, key=PAY.get)):
        t0 = 2.8 + 0.8 * j
        x, y = fly(t, t0, (LX[j], 76), (SX[i] + 38, 120), 0.6)
        card(fr, CASH(PAY[i]), x, y, lerp(72, 48, ease((t - t0) / 0.6)))
    pill(fr, "Pick one", WHITE, 80, 76, window(t, 0.5, 1.8), 16)
    pill(fr, "Reveal!", GOLD, 80, 76, window(t, 1.8, 3.2), 16)
    cap(fr, "Second half: sell them", "Best chicken gets the most cash. Worst chicken gets the least.")
    return fr


BACK = art(BASE + "markup_h0erup.png", 240)


# One legal split of the 28 money cards used at four players.
HANDS = [[15, 13, 10, 7, 6, 5, 2], [14, 14, 13, 11, 6, 4, 2], [11, 10, 9, 8, 8, 3, 0], [12, 12, 9, 7, 5, 4, 3]]


def slide6(t):
    fr = Frame()
    table(fr, WALL)
    confetti(fr, t, 4.2, h=230)
    left = [3, 1, 9, 4]
    cards = [sum(h) for h in HANDS]
    assert cards == [58, 64, 49, 52] and all(PAY[i] in HANDS[i] for i in range(4))
    assert all(sum(h.count(v) for h in HANDS) <= 2 for v in range(16))
    tot = [a + b for a, b in zip(left, cards)]
    assert tot.index(max(tot)) == 1
    for i in range(4):
        for j, v in enumerate(HANDS[i]):
            r, c = divmod(j, 4)
            card(fr, CASH(v), SX[i] + (c - (1.5 if r == 0 else 1)) * 32, 50 + 60 * r, 30, scale=back((t - 0.1 - 0.1 * i) / 0.3), r=3)
        pill(fr, f"Cards: ${cards[i]}", GOLD, SX[i], 164, ease((t - 1.0 - 0.15 * i) / 0.3), 15)
        pill(fr, f"+ ${left[i]} unspent", GREEN, SX[i], 210, ease((t - 2.1 - 0.15 * i) / 0.3), 15)
    seats(fr, [(w, f"${tot[i]}" if t > 3.4 else "?") for i, w in enumerate(WHO)], gold=(1,) if t > 4.2 else ())
    cap(fr, "Richest player wins!", "Add up your money cards and any cash you didn't spend.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 6.4), (slide3, 6.6), (slide4, 4.8), (slide5, 7.0), (slide6, 6.0)]
if __name__ == "__main__":
    kit_cli("markup", SLIDES)
