#!/usr/bin/env python3
"""Quick Rules carousel for Shark!  Slides 1-3 and 5 follow one deck (Swim, Shark, Shark)
around the table: Sam (Leader) -> Priya -> Alex -> Maya -> back to Sam."""
from qr_kit import *

SH = "https://res.cloudinary.com/liars-club/image/upload/images/shark/"
SWIM, BACK = art(SH + "person.png"), art(SH + "card_back.png")
SHARK = [art(SH + f"shark_{i}.png") for i in (1, 4, 2)]
WALL = art(SH + "shark_background.png", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
X = [20 + i * 152.5 + 71 for i in range(4)]
DY, SY = 76, 192            # deck row, swim row


def sea(fr):
    table(fr, WALL, dark=0.25)


def deck_at(fr, x, n, y=DY, w=66):
    for j in range(n):
        card(fr, BACK, x + j * 4 - (n - 1) * 2, y - j * 3, w)
    if n:
        pill(fr, f"{n} left", INK, x, y + 54, 1, 13)


def swim(fr, i, imgs, dx=0.0, dy=0.0, glow=None):
    """The cards in front of player i."""
    n = len(imgs)
    for j, im in enumerate(imgs):
        card(fr, im, X[i] + (j - (n - 1) / 2) * 34 + dx, SY + dy, 50, glow=glow)


def flip_to(fr, t, t0, img, i, dest, glow=None):
    if t < t0:
        return
    x, y = fly(t, t0, (X[i], DY), dest, 0.45)
    sq, front = flip_at(t, t0 + 0.1, 0.35)
    card(fr, img if front else BACK, x, y, lerp(66, 50, ease((t - t0) / 0.45)), flip=sq, glow=glow if t > t0 + 0.5 else None)


def row(fr, counts, active=None, leader=True, small="in hand", gold=(), badges=None):
    seats(fr, [(w, c, small) for w, c in zip(WHO, counts)], active=active, h=100, gold=gold, badges=badges)
    if leader:
        pill(fr, "Leader", BLUE, X[0] + 38, 276, 1, 11)


def slide1(t):
    fr = Frame()
    sea(fr)
    cards = [SWIM, SHARK[0], SWIM, SHARK[1], SWIM]
    pick = {1: (2.0, 0), 4: (1.5, 1), 3: (2.5, 2)}
    for j, im in enumerate(cards):
        x0 = 110 + 105 * j
        if j in pick:
            a = pick[j][0]
            if t >= 3.4:
                continue
            up = a <= t
            sq, back_up = flip_at(t, 2.9, 0.4)
            card(fr, BACK if back_up else im, x0, 122 - (14 if up else 0), 92, scale=back((t - 0.1 * j) / 0.3),
                 glow=GOLD if up else None, flip=sq if t > 2.9 else 1)
        else:
            card(fr, im, x0, 122, 92, scale=back((t - 0.1 * j) / 0.3), dim=0.35 if t > 2.9 else 0)
    if t >= 3.4:
        for j, (k, _) in enumerate(sorted(pick.items())):
            x, y = fly(t, 3.4, (110 + 105 * k, 108), (475 + 4 * j - 4, 112 - 3 * j), 0.5)
            card(fr, BACK, x, y, 92)
        pill(fr, "Facedown deck: 3 cards", WHITE, 475, 212, ease((t - 4.0) / 0.3), 17)
    row(fr, [5 if t < 3.4 else 2, 4, 3, 5], active=0)
    Glide(SAM, (-140, 300), [(1.5, (535, 140)), (2.0, (220, 140)), (2.5, (430, 140))], (-140, 300), 3.3).draw(fr, t)
    fr.caption("The Leader makes a facedown deck", "Use 1 or more cards from your hand. Only you know what's in it!")
    return fr


def slide2(t):
    fr = Frame()
    sea(fr)
    n = 3 if t < 1.6 else 2
    dx = fly(t, 4.2, (X[1], DY), (X[2], DY), 0.6)[0]
    swim(fr, 0, [SWIM])
    swim(fr, 2, [SWIM, SWIM])
    deck_at(fr, dx, n)
    flip_to(fr, t, 1.6, SWIM, 1, (X[1], SY), GREEN)
    k = window(t, 0.3, 1.5)
    pill(fr, "Flip?", WHITE, X[1] - 100, DY - 18, k, 18)
    pill(fr, "or Pass?", WHITE, X[1] + 106, DY - 18, k, 18)
    pill(fr, "Swim! Go again", GREEN, X[1], DY - 46, window(t, 2.4, 3.5), 15)
    pill(fr, "Pass", WHITE, X[1], DY - 46, window(t, 3.6, 4.4), 16)
    row(fr, [2, 4, 3, 5], active=1 if t < 4.4 else 2)
    fr.caption("Flip the top card, or Pass", "Flip a Swim and you go again. Pass sends on the whole deck.")
    return fr


def slide3(t):
    """Alex has two Swims, flips a Shark: all three go to Alex's hand, deck moves on."""
    fr = Frame()
    sea(fr)
    swim(fr, 0, [SWIM])
    swim(fr, 1, [SWIM])
    n = 2 if t < 1.2 else 1
    dx = fly(t, 4.4, (X[2], DY), (X[3], DY), 0.6)[0]
    deck_at(fr, dx, n)
    k = ease((t - 3.0) / 0.6)
    bad = 1.9 < t
    if k < 1:
        for j in range(2):
            card(fr, SWIM, X[2] - 17 + 34 * j - 17 * ease((t - 1.2) / 0.4), SY + 90 * k, 50, scale=1 - 0.6 * k, glow=RED if bad else None)
        if t >= 1.2:
            if k == 0:
                flip_to(fr, t, 1.2, SHARK[0], 2, (X[2] + 34, SY), RED)
            else:
                card(fr, SHARK[0], X[2] + 34, SY + 90 * k, 50, scale=1 - 0.6 * k, glow=RED)
    pill(fr, "Shark!", RED, X[2] - 92, DY, window(t, 1.8, 4.2), 22)
    up = t > 3.5
    row(fr, [2, 4, 6 if up else 3, 5], active=2 if t < 4.6 else 3,
        badges={2: ("+3", RED, window(t, 3.5, 5.6))} if up else None)
    fr.caption("A Shark drags you back!", "All your Swims return to your hand, and your turn is over.")
    return fr


def slide4(t):
    """Left: a Swim outswims one Shark. Right: a third Shark clears all three."""
    fr = Frame()
    sea(fr)
    xs = (170, 470)
    fr.d.line([(S(320), S(34)), (S(320), S(224))], fill=WHITE, width=S(2))
    for side, (nm, start, new, t0) in enumerate((("Priya", [SHARK[0]], SWIM, 0.8), ("Maya", [SHARK[1], SHARK[2]], SHARK[0], 3.4))):
        x = xs[side]
        n = len(start) + 1
        k = ease((t - t0 - 1.4) / 0.6)
        if k < 1:
            for j, im in enumerate(start + [new]):
                px, py = x + (j - (n - 1) / 2) * 92, 118
                if j < len(start):
                    card(fr, im, px, py + 170 * k, 82, scale=1 - 0.7 * k, glow=GREEN if t > t0 + 0.6 else None)
                elif t < t0:
                    card(fr, BACK, px, py, 82)
                else:
                    sq, front = flip_at(t, t0, 0.4)
                    card(fr, im if front else BACK, px, py + 170 * k, 82, scale=1 - 0.7 * k, flip=sq,
                         glow=GREEN if t > t0 + 0.6 else None)
        pill(fr, ("1 Swim beats 1 Shark", "3 Sharks fight and leave")[side], GREEN, x, 212, ease((t - t0 - 0.6) / 0.3), 15)
    seats(fr, [("Priya", 6 if t > 2.6 else 4, "in hand"), ("Maya", 7 if t > 5.2 else 4, "in hand")],
          badges={j: ("+" + s, GREEN, window(t, a, 6.6)) for j, s, a in ((0, "2", 2.6), (1, "3", 5.2)) if t > a} or None)
    fr.caption("Shaking off Sharks", "Those cards go back to your hand, ready for your next deck.")
    return fr


def slide5(t):
    """Maya passes, the deck is back at Leader Sam, who must flip: the last Shark."""
    fr = Frame()
    sea(fr)
    swim(fr, 1, [SWIM])
    dx = fly(t, 1.2, (X[3], DY), (X[0], DY), 0.9)[0]
    deck_at(fr, dx, 1 if t < 3.2 else 0)
    pill(fr, "Pass", WHITE, X[3], DY - 46, window(t, 0.3, 1.2), 16)
    pill(fr, "Sam has to flip!", GOLD, X[0] + 118, DY, window(t, 2.2, 3.5), 16)
    k = ease((t - 4.6) / 0.6)
    if k < 1:
        card(fr, SWIM, X[0] - 17 * ease((t - 3.2) / 0.4), SY + 90 * k, 50, scale=1 - 0.6 * k, glow=RED if t > 3.9 else None)
        if t >= 3.2:
            if k == 0:
                flip_to(fr, t, 3.2, SHARK[1], 0, (X[0] + 17, SY), RED)
            else:
                card(fr, SHARK[1], X[0] + 17, SY + 90 * k, 50, scale=1 - 0.6 * k, glow=RED)
    pill(fr, "Sam's own Shark!", RED, X[0] + 118, DY, ease((t - 3.8) / 0.3), 18)
    up = t > 5.1
    row(fr, [4 if up else 2, 4, 6, 5], active=3 if t < 1.5 else 0)
    fr.caption("If it comes back, the Leader must flip", "So be careful which cards you put in your own deck!")
    return fr


def slide6(t):
    fr = Frame()
    sea(fr)
    for j in range(4):
        x = 125 + 130 * j
        if j < 3:
            card(fr, SWIM, x, 112, 104, scale=back((t - 0.25 * j) / 0.35), glow=GOLD if t > 2.8 else None)
        elif t < 1.8:
            card(fr, BACK, x, 112, 104, scale=back((t - 0.9) / 0.35))
        else:
            sq, front = flip_at(t, 1.8, 0.45)
            card(fr, SWIM if front else BACK, x, 112, 104, flip=sq, glow=GOLD if t > 2.8 else None)
    pill(fr, "Priya reached the island!", GOLD, 320, 214, ease((t - 2.8) / 0.3), 20)
    n = 3 if t < 2.2 else 4
    seats(fr, [("Sam", 1, "Swims"), ("Priya", n, "Swims"), ("Alex", 2, "Swims"), ("Maya", 0, "Swims")],
          active=1 if t < 2.8 else None, gold=(1,) if t > 2.8 else ())
    confetti(fr, t, 3.0, h=230, n=36)
    fr.caption("First to 4 Swims wins!", "Get 4 Swim cards in a row and you've reached the island.")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.6), (slide3, 5.8), (slide4, 6.6), (slide5, 6.2), (slide6, 5.4)]
if __name__ == "__main__":
    kit_cli("shark", SLIDES)
