#!/usr/bin/env python3
"""Quick Rules carousel for Extreme Rainbow Blackjack."""
from qr_kit import *
from rainbow_blackjack_quick_rules import RB, HIT, STAY, WHO, SEAT, deal

X = lambda name: art(RB + f"naughty/{name}.png")
WALL = art(RB + "naughty_wallpaper.png", 700)
S3 = [116.7, 320, 523.3]


def panel(fr, head, line, y=256, h=100):
    fr.rrect(20, y, 600, h, 14, PANEL)
    fr.text(320, y + 33, head, font("Black", 24), GOLD)
    fr.text(320, y + 70, line, fit(fr, line, "Bold", 18, 570), WHITE)


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    bust = t > 3.7
    have = [["6", "11"], ["9", "4"], ["12", "8"]]
    new = {0: ("11", 2.9), 1: ("10", 2.3)}
    for i in range(3):
        n = len(have[i]) + (i in new)
        for j, c in enumerate(have[i]):
            card(fr, X(c), S3[i] + (j - (n - 1) / 2) * 56, 178, 56,
                 dim=0.5 if (i == 2 and t > 2.2) or (i == 0 and bust and c == "6") else 0,
                 glow=RED if i == 0 and bust and c == "11" else None)
        if i in new:
            c, a = new[i]
            deal(fr, t, a, X(c), (S3[i] + 56, 178), 56, glow=RED if i == 0 and bust else None)
        k = window(t, 0.8, 2.2)
        if k > 0:
            card(fr, STAY if i == 2 else HIT, S3[i], 76, 70, scale=back(k))
    if bust:
        pill(fr, "BUST!", RED, S3[0], 76, ease((t - 3.7) / 0.3), 24)
    seats(fr, [("Sam", 0 if t > 4.2 else 17, "this round"), ("Priya", 23 if t > 2.9 else 13, "this round"),
               ("Alex", 20, "Stayed" if t > 2.2 else "this round")])
    fr.caption("Hit, but don't draw a repeat!", "Everyone picks Hit or Stay at once. A repeat number busts you.")
    return fr


def slide2(t):
    """Penalties go to a rival; the halving is applied before the minus."""
    fr = Frame()
    table(fr, WALL)
    for j, c in enumerate(["10", "7", "6"]):
        card(fr, X(c), S3[1] - 106 + 46 * j, 190, 46, scale=back((t - 0.1 * j) / 0.3))
    for nm, frm, a, x in (("minus_8", 0, 0.5, S3[1] + 36), ("divide_2", 2, 3.0, S3[1] + 86)):
        if t < a + 1.2:
            deal(fr, t, a, X(nm), (S3[frm], 100), 84)
        else:
            px, py = fly(t, a + 1.2, (S3[frm], 100), (x, 190), 0.45)
            card(fr, X(nm), px, py, lerp(84, 46, ease((t - a - 1.2) / 0.45)))
    a = 1 if t >= 4.65 else 0
    pr = 23 if t < 2.15 else 15 if t < 4.65 else 3
    sub = "10 + 7 + 6" if t < 2.15 else "23 - 8" if t < 4.65 else "23 ÷ 2 = 11, then - 8"
    k1 = window(t, 2.15, 2.9)
    seats(fr, [("Sam", 14, "this round"), ("Priya", pr, sub), ("Alex", 18, "this round")],
          active=0 if t < 2.3 else 2 if t < 4.8 else None, badges={1: ("-8", RED, k1)} if k1 > 0 else None)
    if t < 2.3:
        pill(fr, "Take that, Priya!", WHITE, S3[0] + 10, 32, window(t, 1.3, 2.2), 15)
    pill(fr, "You too? Ouch!", WHITE, S3[2], 32, window(t, 3.9, 4.8), 15)
    fr.caption("Draw a penalty? Give it away!", "Pick anyone still drawing. Any ÷2 is applied first, rounding down.")
    return fr


ACTS = [("just_one_more", "One More", "They take one more card, then they're forced to stop."),
        ("flip_four", "Hit 4", "They take 4 more cards right now."),
        ("steal", "Steal", "Take one of their number or modifier cards."),
        ("swap", "Swap", "Pick two players. One card from each trades places."),
        ("discard", "Discard", "Throw away one of their cards.")]


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    cur = max(0, min(4, int((t - 0.5) / 1.4)))
    for j, (nm, _, _) in enumerate(ACTS):
        on = j == cur
        card(fr, X(nm), 92 + 114 * j, 128, 108 if on else 92, scale=back((t - 0.08 * j) / 0.3),
             glow=GOLD if on else None, dim=0 if on else 0.4)
    panel(fr, ACTS[cur][1], ACTS[cur][2])
    fr.caption("5 ways to mess with your rivals", "You play an action card on someone the moment you draw it.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    ph = 0 if t < 2.5 else 1 if t < 5.0 else 2
    u = t - 2.5 * ph
    nm = ("0", "7_unlucky", "13_lucky")[ph]
    old = (["9", "11"], ["12", "10", "8"], ["13"])[ph]
    for j, c in enumerate(old):
        if ph == 1 and u > 0.9:
            p = ease((u - 0.9) / 0.5)
            card(fr, X(c), 270 + 100 * j, lerp(128, -90, p), 84)
        else:
            card(fr, X(c), 270 + 100 * j, 128, 84)
    card(fr, X(nm), 110, 128, 116, scale=back((u - 0.15) / 0.35), glow=GOLD)
    if ph == 0:
        card(fr, HIT, 530, 128, 84, scale=back((u - 1.2) / 0.3))
        pill(fr, "20 points become 0", RED, 320, 214, ease((u - 0.7) / 0.25), 16)
    elif ph == 1:
        pill(fr, "Only the 7 is left", RED, 370, 128, ease((u - 1.4) / 0.25), 20)
    else:
        pill(fr, "13 + 13 = 26, no bust!", GREEN, 470, 128, ease((u - 0.8) / 0.25), 18)
    panel(fr, ("The Zero", "Unlucky 7", "Lucky 13")[ph],
          ("Your round is worth 0 unless you get a Rainbow draw, and you can't Stay.",
           "Every other number and modifier card you have is thrown away.",
           "The only 13 you can hold next to an ordinary 13.")[ph])
    fr.caption("Watch out for these numbers", "There's just one Unlucky 7 and one Lucky 13 in the deck.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    for j, c in enumerate(["3", "10"]):
        card(fr, X(c), S3[0] - 60 + 50 * j, 178, 50)
    for j, c in enumerate(["13", "9"]):
        card(fr, X(c), S3[2] - 25 + 50 * j, 178, 50, dim=0.45)
    card(fr, X("5"), S3[1] - 25, 178, 50)
    x, y = fly(t, 3.5, (S3[1] + 25, 178), (S3[0] + 40, 178), 0.6, arc=60)
    if t < 1.6:
        deal(fr, t, 0.3, X("steal"), (S3[0], 84), 76)
    elif t < 4.3:
        card(fr, X("steal"), S3[0], 84, 76, glow=GOLD)
    card(fr, X("12"), x, y, 50, glow=GOLD if 2.9 < t < 4.1 else None)
    pill(fr, "Safe!", GREEN, S3[2], 92, ease((t - 1.7) / 0.3), 22)
    pill(fr, "Still drawing", WHITE, S3[1], 92, window(t, 2.1, 3.6), 16)
    d = t > 4.1
    seats(fr, [("Sam", 25 if d else 13, "this round"), ("Priya", 5 if d else 17, "this round"), ("Alex", 22, "Stayed")], active=0)
    fr.caption("Staying keeps you safe", "Nobody can play a card on you after you Stay or bust.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL)
    got = ["5", "13", "2", "9", "4", "8", "1"]           # 42
    for j, c in enumerate(got):
        deal(fr, t, 0.2 + 0.32 * j, X(c), (83 + 79 * j, 112), 70, glow=GOLD if t > 3.0 else None)
    n = sum(1 for j in range(7) if t > 0.75 + 0.32 * j)
    if t < 3.1:
        pill(fr, f"{n} of 7", WHITE, 320, 206, ease(t / 0.3), 20)
    else:
        pill(fr, "Rainbow draw!  42 + 25 = 67", GOLD, 320, 206, ease((t - 3.1) / 0.3), 20)
    up = t > 4.2
    k = window(t, 4.2, 4.7, 0.2)
    seats(fr, [("Sam", 118, "Busted"), ("Priya", 84, "Busted"), ("Alex", 127, "Busted"), ("Maya", 158 if up else 91)],
          gold=(3,) if t > 4.7 else (), badges={3: ("+67", GREEN, k)} if k > 0 else None)
    confetti(fr, t, 4.7, h=230, n=36)
    fr.caption("7 different numbers: Rainbow draw!", "The round ends and you get 25 extra. First to 150 wins!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 6.2), (slide3, 7.5), (slide4, 7.5), (slide5, 5.4), (slide6, 6.4)]
if __name__ == "__main__":
    kit_cli("extreme_rainbow_blackjack", SLIDES)
