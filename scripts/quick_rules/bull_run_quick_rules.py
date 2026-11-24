#!/usr/bin/env python3
"""Quick Rules carousel for Bull Run."""
from tricks_kit import *

WALL = art(BASE + "chill_wallpaper_khdkcq.jpg", 700)
COW = art(BASE + "cartoon_cow_te6n4t.jpg", 240)
WHO = ["Sam", "Priya", "Alex", "Maya"]
CW, TOP = 40, 51


def B(n):
    return art(BASE + f"images/take_5_updated/{n}.png", 200)


def pts(n):
    return 7 if n == 55 else 5 if n % 11 == 0 else 3 if n % 10 == 0 else 2 if n % 5 == 0 else 1


def row_for(rows, n):
    """Index of the row card n goes to, or None if it is lower than every row's end."""
    ok = [i for i, r in enumerate(rows) if r[-1] < n]
    return max(ok, key=lambda i: rows[i][-1]) if ok else None


def spot(r, c):
    return 64 + 50 * c, TOP + 56 * r


def board(fr, rows, skip=(), glow=()):
    table(fr, WALL, h=244, dark=0.6)
    for r in range(4):
        fr.rrect(38, TOP - 27 + 56 * r, 304, 53, 8, (62, 56, 92))
    for r, cards in enumerate(rows):
        for c, n in enumerate(cards):
            if (r, c) not in skip:
                card(fr, B(n), *spot(r, c), CW, r=4, glow=GOLD if (r, c) in glow else None)


R0 = [[27], [37], [82], [95]]
PLAY = [31, 55, 89, 40]          # Sam, Priya, Alex, Maya
HX = [398, 456, 514, 572]
HY = 128

# work out slide 2 with the real placing rule
_rows, MOVES = [list(r) for r in R0], []
for n in sorted(PLAY):
    r = row_for(_rows, n)
    MOVES.append((n, PLAY.index(n), r, len(_rows[r])))
    _rows[r].append(n)
assert _rows == [[27, 31], [37, 40, 55], [82, 89], [95]]
R3 = [[27, 31, 33], [37, 40, 55, 60, 61], [82, 89], [95, 98]]
assert all(a == b[:len(a)] for a, b in zip(_rows, R3))
assert row_for(R3, 64) == 1 and len(R3[1]) == 5 and sum(map(pts, R3[1])) == 15
R4 = [R3[0], [64], R3[2] + [90], R3[3] + [99, 102]]
assert row_for([R3[0], [64], R3[2], R3[3]], 90) == 2 and row_for([r[:2] for r in R4], 99) == 3   # the rest of that turn
assert row_for(R4, 12) is None and pts(64) == 1


def tag(fr, i, x, y):
    pill(fr, WHO[i], NAMES[WHO[i]], x, y, 1, 11, ink=WHITE)


def slide1(t):
    fr = Frame()
    board(fr, R0)
    when = [0.6, 1.0, 1.5, 1.9]
    seats(fr, [(w, 10 if t < when[i] else 9, "cards") for i, w in enumerate(WHO)], y=268, h=92)
    for i, n in enumerate(PLAY):
        if t >= when[i]:
            x, y = fly(t, when[i], (seat_x(4)[i], 310), (HX[i], HY), 0.45)
            sq, front = flip_at(t, 3.0)
            card(fr, B(n) if front else COW, x, y, 52, 67, flip=sq if t > 3 else 1)
            if t > when[i] + 0.45:
                tag(fr, i, HX[i], HY + 52)
    pill(fr, "All revealed together!", GOLD, 485, 54, ease((t - 3.3) / 0.3), 17)
    cap(fr, "Everyone secretly picks a card", "You have 10 cards and play one each turn.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr, R0)
    for k, (n, i, r, c) in enumerate(MOVES):
        t0 = 0.6 + 1.0 * k
        x, y = fly(t, t0, (HX[i], HY), spot(r, c), 0.55)
        on = t0 <= t < t0 + 1.0
        s = lerp(52, CW, ease((t - t0) / 0.55))
        card(fr, B(n), x, y, s, r=4, glow=GOLD if on else None)
        if t < t0:
            tag(fr, i, HX[i], HY + 52)
    seats(fr, [(w, "0", "points") for w in WHO], y=268, h=92)
    k = min(3, max(0, int((t - 0.6) / 1.0)))
    if t > 0.6:
        n, i, r, c = MOVES[k]
        before = [x[-1] for x in R0]
        for m in MOVES[:k]:
            before[m[2]] = m[0]
        pill(fr, f"{n} goes after {before[r]}", WHITE, 485, 54, 1 if t < 4.5 else window(t, 0, 9), 17)
    cap(fr, "Lowest card goes first", "Each card joins the row with the closest lower number.")
    return fr




def slide3(t):
    fr = Frame()
    gone = t >= 2.8
    board(fr, R3, skip={(1, c) for c in range(5)} if gone else ())
    seats(fr, [(w, 15 if i == 1 and t > 3.6 else 0, "points") for i, w in enumerate(WHO)], active=1, y=268, h=92,
          badges={1: ("+15", RED, window(t, 3.6, 6.4))} if t > 3.6 else None)
    if t < 2.8:
        fr.rrect(38 + 251, TOP - 27 + 56, 51, 53, 8, None, outline=RED, width=3)
    else:
        for c, n in enumerate(R3[1]):
            x, y = fly(t, 2.8 + 0.06 * c, spot(1, c), (seat_x(4)[1], 310), 0.6)
            if t < 3.4 + 0.06 * c:
                card(fr, B(n), x, y, CW, r=4)
    if t < 2.8:
        x, y = fly(t, 0.8, (485, HY), spot(1, 5), 0.6)
    else:
        x, y = fly(t, 3.4, spot(1, 5), spot(1, 0), 0.5)
    card(fr, B(64), x, y, lerp(56, CW, ease((t - 0.8) / 0.6)), r=4, glow=GOLD)
    if t < 0.8:
        tag(fr, 1, 485, HY + 52)
    pill(fr, "That's the 6th card!", WHITE, 485, 60, window(t, 1.5, 2.9), 17)
    pill(fr, "1 + 3 + 7 + 3 + 1 = 15", WHITE, 485, 110, ease((t - 3.4) / 0.3), 17)
    pill(fr, "64 starts a new row", GOLD, 485, 156, ease((t - 4.2) / 0.3), 17)
    cap(fr, "Sixth card? Take the row!", "Count the bulls on the cards you take. Points are bad!")
    return fr


def slide4(t):
    fr = Frame()
    board(fr, R4, skip={(1, 0)}, glow=())
    seats(fr, [(w, 1 if i == 2 and t > 3.4 else 15 if i == 1 else 0, "points") for i, w in enumerate(WHO)],
          active=2, y=268, h=92, badges={2: ("+1", RED, window(t, 3.4, 6.4))} if t > 3.4 else None)
    if 2.2 < t < 3.6:
        fr.rrect(38, TOP - 27 + 56, 304, 53, 8, None, outline=GOLD, width=3)
    if t < 3.3:
        x, y = fly(t, 2.7, spot(1, 0), (seat_x(4)[2], 310), 0.6)
        card(fr, B(64), x, y, CW, r=4)
    x, y = fly(t, 3.3, (485, HY), spot(1, 0), 0.6)
    card(fr, B(12), x, y, lerp(56, CW, ease((t - 3.3) / 0.6)), r=4, glow=GOLD)
    if t < 3.3:
        tag(fr, 2, 485, HY + 52)
    pill(fr, "12 is lower than every row", WHITE, 485, 54, window(t, 0.5, 2.4), 16)
    pill(fr, "Alex takes just 1 point", GOLD, 485, 54, ease((t - 2.8) / 0.3), 16)
    Glide(ALEX, (W + 60, 200), [(2.5, (200, 114))], (W + 60, 240), 4.6).draw(fr, t)
    cap(fr, "Too low? Pick a row to take", "You choose which row, and your card starts it again.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=244, dark=0.6)
    confetti(fr, t, 3.4, h=240)
    final = [38, 69, 21, 52]
    start = [20, 47, 14, 33]
    k = ease((t - 0.6) / 1.2)
    vals = [round(lerp(a, b, k)) for a, b in zip(start, final)]
    for i, w in enumerate(WHO):
        x = seat_x(4)[i]
        h = 150 * vals[i] / 80
        fr.rrect(x - 34, 214 - h, 68, h, 8, NAMES[w])
    y66 = 214 - 150 * 66 / 80
    fr.d.line([(S(40), S(y66)), (S(600), S(y66))], fill=WHITE, width=S(2))
    pill(fr, "66", WHITE, 594, y66, 1, 15)
    pill(fr, "Priya passed 66: game over!", RED, 320, 44, window(t, 1.9, 3.4), 18)
    pill(fr, "Alex has the fewest!", GOLD, 320, 44, ease((t - 3.4) / 0.3), 18)
    assert min(final) == final[2] and max(final) >= 66 > sorted(final)[-2]
    seats(fr, [(w, vals[i], "points") for i, w in enumerate(WHO)], gold=(2,) if t > 3.4 else (), y=268, h=92)
    cap(fr, "Fewest points wins!", "Ends when someone has 66 or more, or the table votes to stop.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.6), (slide3, 6.2), (slide4, 5.8), (slide5, 5.6)]
if __name__ == "__main__":
    kit_cli("bull_run", SLIDES)
