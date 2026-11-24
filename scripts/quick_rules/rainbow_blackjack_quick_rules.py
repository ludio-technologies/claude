#!/usr/bin/env python3
"""Quick Rules carousel for Rainbow Blackjack."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
RB = BASE + "images/rainbow_blackjack/"
N = lambda name: art(RB + f"nice/{name}.png")
HIT, STAY = art(RB + "hit.png"), art(RB + "stay.png")
BACK = art(BASE + "rainbow_diekwt.png")
WALL = art(RB + "nice_wallpaper.png", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SEAT = [(20 + i * 152.5 + 71, 300) for i in range(4)]
DECK = (320, -60)
RATIO = 544 / 420


def deal(fr, t, t0, img, dest, w, start=DECK, **kw):
    """A card comes in face down from the deck and turns over."""
    if t < t0:
        return
    x, y = fly(t, t0, start, dest, 0.4)
    sq, front = flip_at(t, t0 + 0.35, 0.3)
    card(fr, img if front else BACK, x, y, w, w * RATIO, flip=sq, **kw)


def slide1(t):
    """Everyone chooses at once; hitters get a card."""
    fr = Frame()
    table(fr, WALL)
    have = [["5", "8"], ["9", "2"], ["11", "12"], ["4", "7"]]
    new = {0: "3", 1: "10", 3: "6"}
    tot = [13, 11, 23, 11]
    show = []
    for i, w in enumerate(WHO):
        up = i in new and t > 3.4 + 0.45 * list(new).index(i)
        show.append((w, tot[i] + (int(new[i]) if up else 0), "Stayed" if i == 2 and t > 2.6 else ""))
    seats(fr, show)
    for i in range(4):
        x0 = SEAT[i][0]
        cards = have[i] + ([new[i]] if i in new else [])
        gone = i == 2 and t > 2.8
        for j, c in enumerate(cards):
            x = x0 + (j - 1) * 40 if i != 2 else x0 + (j - 0.5) * 40
            if j < 2:
                card(fr, N(c), x, 184, 54, dim=0.5 if gone else 0)
            else:
                deal(fr, t, 2.8 + 0.45 * list(new).index(i), N(c), (x, 184), 54)
        k = window(t, 0.9, 2.7)
        if k > 0:
            card(fr, STAY if i == 2 else HIT, x0, 84, 66, scale=back(k))
    pill(fr, "Hit or Stay?", WHITE, 320, 84, window(t, 0.0, 0.85, 0.15), 24)
    pill(fr, "Hit = take another card", GOLD, 320, 84, ease((t - 2.9) / 0.3), 20)
    fr.caption("Hit for more, or Stay", "Everyone chooses at once. Your number cards are your points.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    bust = t > 2.6
    for j, c in enumerate(["4", "9", "11"]):
        card(fr, N(c), 125 + 115 * j, 116, 92, scale=back((t - 0.1 * j) / 0.35),
             dim=0.6 if bust and t > 3.2 and c != "9" else 0, glow=RED if bust and c == "9" else None)
    if t < 1.5:
        card(fr, HIT, 500, 116, 92, scale=back((t - 0.6) / 0.3))
    deal(fr, t, 1.7, N("9"), (500, 116), 92, glow=RED if bust else None)
    if bust:
        fr.banner("BUST!", RED, (t - 2.7) / 0.35, 212, WHITE, 28)
    seats(fr, [("Sam", 0 if t > 3.4 else 24, "this round"), ("Priya", 21, "this round"), ("Alex", 23, "Stayed"),
               ("Maya", 17, "this round")], active=0, badges={0: ("-24", RED, window(t, 3.4, 5.4))} if t > 3.4 else None)
    fr.caption("Draw a repeat and you bust!", "You lose all your points from this round.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    for j, c in enumerate(["7", "9", "4"]):
        card(fr, N(c), 90 + 88 * j, 116, 76, scale=back((t - 0.1 * j) / 0.35))
    deal(fr, t, 1.3, N("times_2"), (390, 116), 92)
    deal(fr, t, 2.9, N("plus_6"), (520, 116), 92)
    pill(fr, "7 + 9 + 4", WHITE, 178, 206, ease((t - 0.5) / 0.3))
    pill(fr, "double it", GREEN, 390, 206, ease((t - 2.0) / 0.3))
    pill(fr, "then add 6", GREEN, 520, 206, ease((t - 3.6) / 0.3))
    steps = [("20", 0.5), ("20 x 2 = 40", 2.0), ("40 + 6 = 46", 3.6)]
    cur = [s for s, a in steps if t >= a]
    fr.rrect(20, 256, 600, 100, 14, PANEL)
    fr.text(320, 284, "Sam's points this round", font("Bold", 17), SUBTEXT)
    if cur:
        fr.text(320, 324, cur[-1], font("Black", 34), GOLD if len(cur) == 3 else WHITE)
    fr.caption("Bonus cards boost your score", "Multiply first, then add. They don't count as number cards.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    info = [("stop", "Stop", 0.3, 120), ("flip", "Hit 3", 2.1, 320), ("second_chance", "Extra Life", 4.2, 520)]
    texts = ["Make someone Stay", "Someone must Hit 3 times", "Saves you from a bust"]
    for j, (nm, _, t0, x) in enumerate(info):
        on = t0 <= t < (info[j + 1][2] if j < 2 else 99)
        card(fr, N(nm), x, 112, 104, scale=back((t - 0.12 * j) / 0.35), glow=GOLD if on else None, dim=0 if on else 0.45)
        if t >= t0 + 0.2:
            pill(fr, texts[j], WHITE if on else (170, 176, 190), x, 214, ease((t - t0 - 0.2) / 0.25), 14)
    alex = 9 + sum(v for v, a in ((3, 3.3), (8, 3.6), (1, 3.9)) if t > a)
    seats(fr, [("Sam", 22, "Saved!" if t > 5.3 else ""), ("Priya", 19, "Stayed" if t > 1.3 else ""),
               ("Alex", alex, "Hit 3 times" if t > 3.9 else "")], active=0)
    sx = [20 + i * 203.3 + 96.7 for i in range(3)]
    for j, (c, a) in enumerate((("3", 2.9), ("8", 3.2), ("1", 3.5))):
        if a <= t < a + 1.1:
            x, y = fly(t, a, (320, 140), (sx[2] + 6 + 34 * j, 284), 0.4)
            card(fr, N(c), x, y, 29)
    if 0.7 <= t < 1.7:
        x, y = fly(t, 0.7, (120, 130), (sx[1] + 66, 306), 0.5)
        card(fr, N("stop"), x, y, 46)
    if 4.7 <= t < 5.4:                          # the repeat that would have bust Sam
        card(fr, N("12"), sx[0] + 38, 306, 40, scale=back((t - 4.7) / 0.25))
        card(fr, N("12"), sx[0] + 76, 306, 40, scale=back((t - 4.9) / 0.25), glow=RED)
    fr.caption("Action cards change everything", "Draw Stop or Hit 3 and you choose who gets it.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    got = ["2", "10", "5", "1", "8", "3", "6"]           # 35
    for j, c in enumerate(got):
        deal(fr, t, 0.2 + 0.32 * j, N(c), (83 + 79 * j, 112), 70, glow=GOLD if t > 3.0 else None)
    n = sum(1 for j in range(7) if t > 0.75 + 0.32 * j)
    if t < 3.1:
        pill(fr, f"{n} of 7", WHITE, 320, 206, ease(t / 0.3), 20)
    else:
        pill(fr, "Rainbow draw!  35 + 25 = 60", GOLD, 320, 206, ease((t - 3.1) / 0.3), 20)
    up = t > 4.2
    seats(fr, [("Sam", 171, "Busted"), ("Priya", 208 if up else 148), ("Alex", 120, "Busted"), ("Maya", 163, "Busted")],
          gold=(1,) if t > 4.7 else (), badges={1: ("+60", GREEN, window(t, 4.2, 4.7, 0.2))} if up and t < 4.7 else None)
    confetti(fr, t, 4.7, h=230, n=36)
    fr.caption("7 different numbers: Rainbow draw!", "The round ends and you get 25 extra. First to 200 wins!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.2), (slide3, 5.6), (slide4, 6.4), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("rainbow_blackjack", SLIDES)
