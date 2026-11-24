#!/usr/bin/env python3
"""Quick Rules carousel for Buffalo."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
O = lambda n: art(BASE + f"images/buffalo/buffalo__orange_{n}.png")
B = lambda n: art(BASE + f"images/buffalo/buffalo__blue_{n}.png")
BACK = art(BASE + "images/llama_party/forest_cardback.webp")
WALL = art(BASE + "buffalo_wallpaper_lwnftt.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
CW, CH, LX, RX, CY = 120, 166, 245, 395, 112


ORANGE = (255, 140, 0)


def board(fr, t, scores, gain=None, at=99, gold=(), pair=()):
    """scores are the totals before player `gain` scores at time `at`.
    pair = the round's 2 contestants (orange highlight): only they can claim the point."""
    s = list(scores)
    if gain is not None and t >= at:
        s[gain] += 1
    k = window(t, at, at + 1.6)
    table(fr, WALL, h=346, dark=0.5)
    if gold:
        confetti(fr, t, at + 1.5, h=330)
    seats(fr, list(zip(WHO, s)), y=262, h=88, gold=gold, badges={gain: ("+1", GREEN, k)} if k and not gold else None,
          x0=32, w=576)
    for i in pair:
        if i not in gold:
            fr.rrect(32 + i * 146.5 - 2, 260, 140.5, 92, 13, None, outline=ORANGE, width=4)


def flip(fr, t, t0, img, cx, glow=None):
    k, front = flip_at(t, t0)
    card(fr, img if front else BACK, cx, CY, CW, CH, flip=k, glow=glow)


def say(fr, t, i, s, t0, t1=99, col=WHITE):
    speech(fr, s, 32 + i * 146.5 + 68, 230, window(t, t0, t1, 0.2), col=col, maxw=136)


def slide1(t):
    fr = Frame()
    board(fr, t, [0, 0, 0, 0], pair=(1, 2))
    flip(fr, t, 0.5, O(1), LX)
    flip(fr, t, 1.1, B(1), RX)
    pill(fr, "DESCRIPTOR", (247, 148, 30), 100, CY, ease((t - 1.0) / 0.3), 15)
    pill(fr, "CATEGORY", (140, 216, 248), 540, CY, ease((t - 1.6) / 0.3), 15)
    say(fr, t, 1, "Harry Potter!", 2.6)
    fr.caption("Name someone who fits both!", "The two players in orange race to shout a person or character.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr, t, [1, 2, 1, 2], 1, 4.2, pair=(1, 3))
    flip(fr, t, 0.3, O(3), LX)
    flip(fr, t, 0.6, B(9), RX, GOLD if t > 4.0 else None)
    say(fr, t, 1, "Ursula!", 1.5, col=(255, 236, 170))
    say(fr, t, 3, "Scar!", 2.1, 4.0)
    say(fr, t, 0, "Yep!", 2.8, 4.0)
    say(fr, t, 2, "Counts!", 3.0, 4.0)
    Glide(PRIYA, (-140, 200), [(4.0, (RX + 4, CY + 40))], (-140, 300), 5.6).draw(fr, t)
    fr.caption("First of the two to shout scores", "If the group agrees, they click either card for the point.")
    return fr


def slide3(t):
    fr = Frame()
    if t < 3.4:
        board(fr, t, [1, 3, 1, 2], 2, 2.5, pair=(0, 2))
        flip(fr, t, 0.2, O(10), LX, GOLD if t > 1.2 else None)
        flip(fr, t, 0.5, B(13), RX)
        pill(fr, "Wild!", (250, 236, 60), 540, CY, ease((t - 0.9) / 0.3))
        say(fr, t, 2, "The Rock!", 1.6)
    else:
        board(fr, t, [1, 3, 2, 2], 0, 5.8, pair=(0, 3))
        flip(fr, t, 3.4, O(5), LX)
        flip(fr, t, 3.7, B(22), RX)
        pill(fr, "Wild!", (250, 236, 60), 100, CY, ease((t - 3.9) / 0.3))
        pill(fr, "Wild!", (250, 236, 60), 540, CY, ease((t - 4.1) / 0.3))
        say(fr, t, 0, "Potato!", 4.8)
    fr.caption("A buffalo is a wildcard", "Match the other card. If both are wild, shout anything!")
    return fr


def slide4(t):
    fr = Frame()
    board(fr, t, [2, 3, 2, 2], 1, 2.8, gold=(1,) if t > 4.2 else (), pair=(1, 2))
    flip(fr, t, 0.2, O(6), LX)
    flip(fr, t, 0.4, B(4), RX, GOLD if t > 2.6 else None)
    timer(fr, timer_str(30 - min(t, 2.6) * 2), 540, 28)
    pill(fr, "Round 10", WHITE, 90, 42, 1, 16)
    say(fr, t, 1, "Einstein!", 1.3, 4.2)
    Glide(PRIYA, (-140, 200), [(2.6, (RX + 4, CY + 40))], (-140, 300), 4.0).draw(fr, t)
    pill(fr, "Priya wins!", GOLD, 320, 224, ease((t - 4.3) / 0.3), 24)

    fr.caption("Most points wins!", "Rounds last 30 seconds. Every 10, vote to play on or stop.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 6.2), (slide3, 6.8), (slide4, 6.6)]
if __name__ == "__main__":
    kit_cli("buffalo", SLIDES)
