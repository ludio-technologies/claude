#!/usr/bin/env python3
"""Quick Rules carousel for Parrot Party."""
from tricks_kit import *

N = {i: art(BASE + f"images/llama_party/{i}.png", 240) for i in range(1, 7)}
N[7] = art(BASE + "v1680504109/images/llama_party/parrot.jpg", 240)
DRAW = art(BASE + "v1680504109/images/llama_party/draw_card.png", 240)
SIT = art(BASE + "v1680504109/images/llama_party/sit_out.webp", 240)
BACK = art(BASE + "images/llama_party/forest_cardback.webp", 240)
WALL = art(BASE + "rainforest_qo89ve.jpg", 500)
WHO = ["Sam", "Priya", "Alex"]
SX = seat_x(3)
PURPLE = (150, 80, 190)


def legal(new, top):
    return new == top or new == top % 7 + 1


def name(v):
    return "Parrot" if v == 7 else str(v)


def play(fr, t, start, plays, counts, pills):
    """Cards fly onto the discard pile; plays = [(time, seat, card)] with every play legal."""
    top = start
    cnt = list(counts)
    nxt = [p[1] for p in plays if t < p[0] + 0.5]
    for pt, i, v in plays:
        assert legal(v, top), (v, top)
        top = v
        if t >= pt:
            cnt[i] -= 1
    seats(fr, [(w, cnt[i], "cards") for i, w in enumerate(WHO)], active=nxt[0] if nxt else (plays[-1][1] + 1) % 3)
    card(fr, N[start], 320, 128, 104)
    for (pt, i, v), s in zip(plays, pills):
        if t >= pt:
            x, y = fly(t, pt, (SX[i], 300), (320, 128), 0.5)
            card(fr, N[v], x, y, lerp(64, 104, ease((t - pt) / 0.5)))
    ends = [p[0] for p in plays[1:]] + [99]
    for (pt, i, v), e, s in zip(plays, ends, pills):
        pill(fr, s, WHITE, 490, 128, window(t, pt + 0.5, e + 0.2), 18)


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    play(fr, t, 3, [(1.0, 0, 3), (2.5, 1, 4), (4.0, 2, 4)], (6, 6, 6), ["Same number", "One higher", "Same number"])
    fr.text(150, 128, "Discard pile", font("Bold", 18), WHITE)
    cap(fr, "Same number, or one higher", "Play a card that fits. Get rid of as many as you can!")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    seq = [5, 6, 7, 1, 2]
    for j, v in enumerate(seq):
        card(fr, N[v], 52 + 46 * j, 50, 36)
    play(fr, t, 6, [(0.8, 0, 7), (2.3, 1, 7), (3.8, 2, 1)], (4, 4, 4), ["After 6: Parrot!", "Same again", "After Parrot: 1"])
    cap(fr, "Parrots come after 6", "After a Parrot, play another Parrot or start over at 1.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    active = 0 if t < 2.4 else 1 if t < 4.0 else 2
    cnt = [4 if t > 2.0 else 3, 3, 3]
    cols = dict(Priya=PURPLE) if t > 3.6 else None
    seats(fr, [("Sam", cnt[0], "cards"), ("Priya", "Sitting out" if t > 3.6 else 3, "" if t > 3.6 else "cards"), ("Alex", 3, "cards")],
          active=active, colors=cols)
    card(fr, N[1], 320, 110, 88)
    for j in range(3):
        card(fr, BACK, 120 + 2 * j, 100 - 2 * j, 110)
    fr.text(120, 156, "The Deck", font("Bold", 16), WHITE)
    if 0.6 < t < 3.0:
        x, y = fly(t, 0.6, (SX[0], 300), (218, 128), 0.45)
        card(fr, DRAW, x, y, 68, scale=1 - ease((t - 2.6) / 0.4))
    if 1.5 < t < 2.1:
        x, y = fly(t, 1.5, (120, 98), (SX[0], 300), 0.6)
        card(fr, BACK, x, y, 80, scale=1 - 0.4 * ease((t - 1.5) / 0.6))
    if t > 2.8:
        x, y = fly(t, 2.8, (SX[1], 300), (460, 110), 0.5)
        card(fr, SIT, x, y, 88)
    pill(fr, "Draw 1 card", GOLD, 320, 208, window(t, 1.0, 2.6), 18)
    pill(fr, "Priya is done for this round", PURPLE, 320, 208, ease((t - 3.6) / 0.3), 18, ink=WHITE)
    cap(fr, "Not playing? Draw or sit out", "If you sit out, you can't play again until the next round.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    hd, keep = [1, 1, 2, 7, 7], (0, 2, 3)
    fr.text(320, 40, "Sam's leftover cards", font("Black", 20), WHITE)
    show = t > 1.6
    for j, v in enumerate(hd):
        x = 112 + 104 * j
        card(fr, N[v], x, 124, 80, scale=back((t - 0.12 * j) / 0.35), dim=0.65 if show and j not in keep else 0,
             glow=GOLD if show and j in keep else None)
        if j in keep:
            pill(fr, f"+{10 if v == 7 else v}", RED, x, 206, ease((t - 1.8 - 0.3 * keep.index(j)) / 0.3), 20)
        else:
            pill(fr, "copy", GRAY, x, 206, ease((t - 1.6) / 0.3), 15)
    assert sum(10 if v == 7 else v for v in set(hd)) == 13
    fr.rrect(20, 256, 600, 100, 12, PANEL)
    fr.text(320, 306, "1 + 2 + 10 = 13 points" if t > 3.2 else "Each number counts only once", font("Black", 28), GOLD if t > 3.2 else WHITE)
    cap(fr, "Leftover cards score points", "Points are bad, and a Parrot costs 10! Copies are free.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    seats(fr, [("Sam", 5, "cards"), ("Priya", "Sitting out"), ("Alex", 0 if t > 0.9 else 1, "cards" if t > 0.9 else "card")],
          active=2, gold=(2,) if t > 1.6 else (), colors=dict(Priya=PURPLE))
    card(fr, N[2], 120, 124, 88)
    if t > 0.8:
        x, y = fly(t, 0.8, (SX[2], 300), (120, 124), 0.5)
        card(fr, N[3], x, y, lerp(60, 88, ease((t - 0.8) / 0.5)))
    assert legal(3, 2)
    pill(fr, "Alex is out: round over!", GOLD, 420, 44, ease((t - 1.5) / 0.3), 18)
    if t > 2.2:
        fr.text(420, 92, "Alex's score", font("Bold", 18), WHITE)
        a = ease((t - 3.0) / 0.4)
        fr.text(lerp(420, 350, a), 140, "27", font("Black", 46), mix(WHITE, GRAY, a))
        if a > 0.6:
            fr.text(420, 144, "to", font("Bold", 20), WHITE)
            fr.text(492, 140, "17", font("Black", 50), GREEN)
    if t > 4.0:
        fr.text(420, 200, "A 4 would become a 3", font("Bold", 18), SUBTEXT)
    cap(fr, "Run out? Your score drops", "Going out lowers the first digit of your score by 1.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL)
    confetti(fr, t, 3.4, h=230)
    before, add = [29, 22, 27], [13, 10, -10]

    up = t > 2.0
    for i in range(3):
        tot = before[i] + add[i]
        v = lerp(before[i], tot, ease((t - 1.4) / 0.6))
        hgt = v * 3.2
        fr.rrect(SX[i] - 50, 238 - hgt, 100, hgt, 8, RED if v >= 40 else GREEN if i == 2 and t > 3.2 else NAMES[WHO[i]])
        pill(fr, f"+{add[i]}" if add[i] > 0 else "-10", RED if add[i] > 0 else GREEN, SX[i], 212, window(t, 0.5, 2.2), 18)
    y40 = 238 - 40 * 3.2
    for k in range(38):
        fr.d.line([(S(34 + k * 15.2), S(y40)), (S(42 + k * 15.2), S(y40))], fill=WHITE, width=S(2))
    fr.text(50, y40 - 14, "40", font("Black", 17), WHITE)
    pill(fr, "Sam reached 42: game over", RED, 320, 44, ease((t - 2.3) / 0.3), 18)
    seats(fr, [(w, before[i] + (add[i] if up else 0), "points") for i, w in enumerate(WHO)], gold=(2,) if t > 3.4 else ())
    assert min(range(3), key=lambda i: before[i] + add[i]) == 2 and before[0] + add[0] > 40
    cap(fr, "At 40 or more, the game ends", "The player with the lowest score wins!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.6), (slide3, 5.8), (slide4, 5.2), (slide5, 5.6), (slide6, 5.4)]
if __name__ == "__main__":
    kit_cli("parrot_party", SLIDES)
