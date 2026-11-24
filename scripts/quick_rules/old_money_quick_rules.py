#!/usr/bin/env python3
"""Quick Rules carousel for Old Money."""
from tricks_kit import *

D = BASE + "images/zee_games/old_money/"
A = lambda n: art(D + n + ".png", 300)
WALL = art(D + "wallpaper.png", 700)
BACK = A("cardback")
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
LUX = {"lux_8": "Yacht", "lux_6": "Sports Car"}


def base(fr):
    table(fr, WALL, dark=0.0)


def status(fr, vals, active=None, gold=(), badges=None, small=None):
    seats(fr, [(w, v, small[i] if small else "status") for i, (w, v) in enumerate(zip(WHO, vals))], active=active, gold=gold, badges=badges)


def piles(fr, t, plays, backs=(), spent=(), y=176):
    """plays: [(time, seat, value)]; backs [(time, seat)] money returns; spent [(time, seat)] money lost."""
    n, tot = {}, {}
    for t0, i, v in plays:
        out = [b for b, s in backs if s == i and t >= b]
        lost = [b for b, s in spent if s == i and t >= b]
        j = n.get(i, 0)
        n[i] = j + 1
        if t < t0:
            continue
        x0 = SX[i] - 42 + 42 * j if i == 1 and len([p for p in plays if p[1] == 1]) > 1 else SX[i]
        x, yy = fly(t, t0, (SX[i], 300), (x0, y), 0.4)
        if out:
            x, yy = fly(t, out[0], (x0, y), (SX[i], 300), 0.4)
            if t > out[0] + 0.4:
                continue
        if lost:
            x, yy = fly(t, lost[0], (x0, y), (x0, -70), 0.5)
            if t > lost[0] + 0.5:
                continue
        if t > t0 + 0.4 and not out and not lost:
            tot[i] = tot.get(i, 0) + v
        card(fr, A(f"money_{v}"), x, yy, 40)
    for i, v in tot.items():
        pill(fr, f"${v}", GOLD if v == max(tot.values()) else WHITE, SX[i], 222, 1, 15)


def passed(fr, t, t0, i, y=176):
    if t0 <= t:
        card(fr, A("pass"), SX[i], y, 42, scale=back((t - t0) / 0.3))


def lot(fr, name, t, t0=0.1, x=320, y=72, w=80):
    sq, front = flip_at(t, t0, 0.4)
    card(fr, A(name) if front else BACK, x, y, w, flip=sq)


P1 = [(0.9, 0, 4), (1.7, 1, 3), (2.4, 1, 2), (3.2, 2, 6)]


def slide1(t):
    fr = Frame()
    base(fr)
    act = 0 if t < 1.5 else 1 if t < 3.0 else 2 if t < 3.9 else 3
    status(fr, [0, 0, 0, 0], active=act)
    lot(fr, "lux_8", t)
    piles(fr, t, P1)
    passed(fr, t, 4.2, 3)
    pill(fr, "3 + 2 beats 4", WHITE, 500, 70, window(t, 2.6, 3.9), 17)
    pill(fr, "Maya passes", WHITE, 500, 70, window(t, 4.3, 9), 17)
    cap(fr, "Bid for a status card", "Outbid the highest pile with your 11 money cards, or pass.")
    return fr


def slide2(t):
    fr = Frame()
    base(fr)
    won = t > 4.0
    act = 0 if t < 1.0 else 1 if t < 2.0 else 2 if t < 3.0 else 1
    status(fr, [0, 8 if won else 0, 0, 0], active=act, badges={1: ("+8", GREEN, ease((t - 4) / 0.3))} if won else None)
    if t < 4.0:
        lot(fr, "lux_8", 9, 0) if t < 3.5 else card(fr, A("lux_8"), *fly(t, 3.5, (320, 72), (SX[1], 285), 0.5), 80)
    piles(fr, t + 10, [(0, 0, 4), (0, 1, 3), (0, 1, 2), (0, 2, 6), (11.2, 1, 4)], backs=[(10.5, 0), (12.2, 2)], spent=[(13.5, 1)])
    for t0, i in ((0, 3), (0.5, 0), (2.2, 2)):
        passed(fr, t + (9 if i == 3 else 0), t0, i)
    pill(fr, "Passing takes your money back", WHITE, 500, 70, window(t, 0.6, 1.9), 15)
    pill(fr, "Priya wins the Yacht!", GOLD, 500, 60, (t - 3.3) / 0.25, 17)
    pill(fr, "$9 is gone for good", RED, 500, 100, (t - 3.6) / 0.25, 16)
    cap(fr, "Last one in wins it", "Only the winner pays. Money spent never comes back.")
    return fr


P3 = [(0.8, 1, 1), (1.5, 2, 2), (2.2, 3, 3), (2.9, 0, 4)]


def slide3(t):
    fr = Frame()
    base(fr)
    took = t > 5.0
    act = 1 if t < 1.4 else 2 if t < 2.1 else 3 if t < 2.8 else 0 if t < 3.5 else 1
    lost = t > 4.9
    b = {0: ("-$4", RED, ease((t - 4.9) / 0.3)), 2: ("-$2", RED, ease((t - 4.9) / 0.3)), 3: ("-$3", RED, ease((t - 4.9) / 0.3))} if lost else None
    status(fr, [0, 3 if took else 8, 0, 0], active=act, badges=b)
    if t < 4.4:
        lot(fr, "passe", t)
    elif t < 5.0:
        card(fr, A("passe"), *fly(t, 4.4, (320, 72), (SX[1], 285), 0.5), 80)
    piles(fr, t, P3, backs=[(3.9, 1)], spent=[(4.6, 0), (4.6, 2), (4.6, 3)])
    if t < 4.6:
        passed(fr, t, 3.7, 1)
    pill(fr, "Bid to AVOID it", RED, 130, 60, window(t, 0.5, 3.6), 17)
    pill(fr, "Priya passes and takes it", WHITE, 500, 60, (t - 3.8) / 0.25, 16)
    pill(fr, "Everyone else pays their bid", RED, 500, 100, (t - 4.6) / 0.25, 16)
    cap(fr, "Disgrace runs backward", "The first to pass takes it. Everyone else loses their bids.")
    return fr


def slide4(t):
    fr = Frame()
    base(fr)
    steps = [("lux_8", "8"), ("lux_6", "+ 6"), ("passe", "- 5"), ("prestige", "x 2")]
    run = [8, 14, 9, 18]
    assert (8 + 6 - 5) * 2 == 18
    k = min(3, int((t - 0.3) / 0.9)) if t > 0.3 else -1
    for i, (n, s) in enumerate(steps):
        t0 = 0.3 + 0.9 * i
        if t >= t0:
            x = 92 + 112 * i
            card(fr, A(n), x, 96, 92, scale=back((t - t0) / 0.3))
            pill(fr, s, RED if i == 2 else GREEN, x, 186, (t - t0 - 0.2) / 0.25, 17)
    if k >= 0:
        fr.text(540, 70, "Status", font("Bold", 18), WHITE)
        fr.text(540, 118, str(run[k]), font("Black", 54), GOLD)
    seats(fr, [("Sam", ""), ("Priya", run[k] if k >= 0 else 0), ("Alex", ""), ("Maya", "")])
    cap(fr, "Add up your status", "Prestige doubles it. Passe is -5 and Scandale cuts it in half.")
    return fr


def slide5(t):
    fr = Frame()
    base(fr)
    confetti(fr, t, 5.2)
    green = ["prestige", "prestige", "prestige", "scandale"]
    for i, n in enumerate(green):
        if i < 3:
            card(fr, A(n), 178 + 95 * i, 88, 80)
        else:
            sq, front = flip_at(t, 0.6, 0.4)
            card(fr, A(n) if front else BACK, 178 + 95 * i, 88, 80, flip=sq, glow=GREEN if front and t > 1.0 else None)
    pill(fr, "4th green card: game over!", GREEN, 320, 184, window(t, 1.1, 2.7), 18)
    pill(fr, "Sam has the least money: cast out!", RED, 320, 184, window(t, 3.2, 4.9), 18)
    pill(fr, "Priya has the most status left!", GOLD, 320, 184, (t - 5.1) / 0.25, 18)
    rev = t > 2.7
    stat, money = [34, 18, 12, 14], [4, 21, 35, 16]
    assert min(money) == money[0] and max(stat[1:]) == stat[1] and (10 + 7) * 2 == 34 and 9 + 3 == 12 and (5 + 2) * 2 == 14
    status(fr, stat, gold=(1,) if t > 5.1 else (), small=[f"${m} left" if rev else "$?" for m in money])
    if t > 3.3:
        pill(fr, "Out", RED, SX[0] + 46, 278, (t - 3.3) / 0.25, 14)
    cap(fr, "Poorest is cast out", "Highest status among everyone else wins. Never be the poorest!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.8), (slide3, 6.2), (slide4, 5.2), (slide5, 7.0)]
if __name__ == "__main__":
    kit_cli("old_money", SLIDES)
