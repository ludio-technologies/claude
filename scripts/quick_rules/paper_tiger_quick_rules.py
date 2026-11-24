#!/usr/bin/env python3
"""Quick Rules carousel for Paper Tiger."""
from tricks_kit import *

T = BASE + "images/paper_tiger/updated/"
A = dict(zip("bunny snake fox boar elephant deer gorilla panda wolf tiger".split(),
             [art(T + f"{i}{c}.png", 300) for i, c in enumerate("bsfbedgpwt")]))
RANK = {k: i for i, k in enumerate(A)}
BACK, WALL = art(T + "card_back.png", 300), art(T + "background.jpg", 500)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)


def row(fr, t, active=None, out=(), gold=(), big=None):
    """out = [(seat, time eliminated)]"""
    gone = {i for i, t0 in out if t >= t0}
    seats(fr, [(w, "Out" if i in gone else (big or ["In"] * 4)[i]) for i, w in enumerate(WHO)], active=active, gold=gold,
          colors={WHO[i]: GRAY for i in gone})


def turned(fr, img, t, t0, x, y, w, glow=None):
    q, front = flip_at(t, t0)
    card(fr, img if front else BACK, x, y, w, flip=q, glow=glow if front and q > 0.95 else None)


def slide1(t):
    fr = Frame()
    table(fr, WALL)
    row(fr, t, active=0)
    pile(fr, BACK, 96, 128, 96)
    fr.text(96, 208, "The deck", font("Bold", 15), WHITE)
    if t > 0.2:
        card(fr, A["elephant"], 388, 130, 130, scale=back((t - 0.2) / 0.4))
    if t > 1.3:
        x, y = fly(t, 1.3, (100, 124), (534, 130), 0.6)
        q, front = flip_at(t, 1.5)
        py = y - 10 * ease((t - 3.4) / 0.3)
        card(fr, A["snake"] if front else BACK, x, py, lerp(96, 130, ease((t - 1.3) / 0.6)), flip=q, glow=GOLD if t > 3.4 else None)
    pill(fr, "1. Draw", WHITE, 240, 90, ease((t - 1.2) / 0.3), 20)
    pill(fr, "2. Play one", GOLD, 240, 150, ease((t - 3.0) / 0.3), 20)
    pill(fr, "Sam plays the Snake", GREEN, 230, 206, ease((t - 3.7) / 0.3), 15)
    cap(fr, "Draw one, play one", "You hold 1 animal. Each one does something when played.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    row(fr, t, active=0 if t < 3.6 else 2, out=[(1, 3.2)])
    card(fr, A["snake"], 100, 129, 150)
    speech(fr, "You have the Deer!", 310, 76, ease((t - 0.8) / 0.3), size=19, maxw=230)
    fr.text(310, 132, "Sam guesses", font("Bold", 16), SUBTEXT if t > 0.8 else WHITE)
    turned(fr, A["deer"], t, 2.2, 520, 118, 136, glow=RED)
    fr.text(520, 222, "Priya's animal", font("Bold", 15), WHITE)
    pill(fr, "Correct guess!", GREEN, 310, 176, ease((t - 2.7) / 0.3), 18)
    cap(fr, "The Snake guesses", "Name a player's animal. If you're right, they're out!")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL)
    assert RANK["wolf"] > RANK["gorilla"]
    row(fr, t, active=2 if t < 3.8 else 0, out=[(1, -1), (3, 3.2)])
    card(fr, A["boar"], 100, 129, 150)
    turned(fr, A["wolf"], t, 1.0, 310, 112, 126, glow=GREEN if t > 2.4 else None)
    turned(fr, A["gorilla"], t, 1.6, 530, 112, 126, glow=RED if t > 2.4 else None)
    fr.text(310, 210, "Alex's other card", font("Bold", 15), WHITE)
    fr.text(530, 210, "Maya's animal", font("Bold", 15), WHITE)
    pill(fr, "8 beats 6", GOLD, 420, 112, ease((t - 2.5) / 0.3), 13)
    cap(fr, "The Boar brawls", "Compare animals with another player. The lower rank is out.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    row(fr, t, active=0 if t < 3.6 else 1, out=[(3, 2.9)])
    card(fr, A["deer"], 100, 129, 150)
    turned(fr, A["tiger"], t, 1.6, 490, 126, 146, glow=RED if t > 2.2 else GOLD)
    fr.text(285, 90, "Sam makes Maya", font("Black", 20), WHITE)
    fr.text(285, 122, "discard their card", font("Bold", 17), WHITE)
    pill(fr, "It's the Tiger!", GOLD, 285, 168, ease((t - 2.2) / 0.3), 17)
    pill(fr, "Maya is out", RED, 285, 210, ease((t - 2.9) / 0.3), 17)
    cap(fr, "Keep the Tiger calm", "It's the top animal, but if you play or discard it, you're out.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    confetti(fr, t, 3.8, h=230)
    row(fr, t, out=[(1, -1), (3, -1)], gold=(2,) if t > 3.6 else (), big=["In", "", "+1 point" if t > 3.6 else "In", ""])
    k = ease((t - 0.8) / 0.4)
    fr.text(320, 110, "The deck is empty" if t > 1.2 else "", font("Black", 20), WHITE)
    if k < 0.9:
        card(fr, BACK, 320, 118, 96, scale=1 - k)
    turned(fr, A["elephant"], t, 1.8, SX[0] + 40, 120, 126)
    turned(fr, A["wolf"], t, 2.2, 500, 120, 126, glow=GOLD if t > 2.8 else None)
    fr.text(SX[0] + 40, 220, "Sam: 4" if t > 2.1 else "Sam", font("Black", 17), WHITE)
    fr.text(500, 220, "Alex: 8" if t > 2.5 else "Alex", font("Black", 17), GOLD if t > 2.8 else WHITE)
    pill(fr, "Highest rank wins", GOLD, 316, 160, ease((t - 2.8) / 0.3), 18)
    assert RANK["wolf"] == 8 and RANK["elephant"] == 4
    cap(fr, "Be the last one standing", "Or hold the highest animal when the deck runs out: 1 point!")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.2), (slide3, 5.4), (slide4, 5.2), (slide5, 5.8)]
if __name__ == "__main__":
    kit_cli("paper_tiger", SLIDES)
