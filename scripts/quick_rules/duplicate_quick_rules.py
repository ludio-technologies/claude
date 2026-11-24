#!/usr/bin/env python3
"""Quick Rules carousel for Duplicate."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "puzzle_wallpaper_olegp9.jpg", 700)
PLAYER = art(BASE + "card_player_ed7jck.webp")
TEAL = (78, 193, 208)
GIVERS = ["Priya", "Alex", "Maya", "Leo"]
CLUES = ["Sand", "Wave", "Sand", "Towel"]
ALL = ["Sam"] + GIVERS
GX = [95 + 150 * i for i in range(4)]


def person(fr, name, cx, cy, w=96, role=None, gold=False):
    card(fr, PLAYER, cx, cy, w, glow=GOLD if gold else NAMES[name], r=14)
    pill(fr, name, NAMES[name], cx, cy + w / 2 + 2, 1, 15, ink=WHITE)
    if role:
        fr.text(cx, cy + w / 2 + 30, role, font("Bold", 15), GOLD if gold else SUBTEXT)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.45)
    person(fr, "Sam", 125, 130, 120, "Guesser", True)
    flip, front = flip_at(t, 0.8)
    word_card(fr, "Beach" if front else "Secret word", 400, 110, 250 * flip + 4, 106,
              fill=WHITE if front else TEAL, size=38 if front else 26)
    for i, n in enumerate(GIVERS):
        person(fr, n, 262 + 100 * i, 258, 72, None)
    fr.text(412, 334, "Everyone else sees it", font("Bold", 16), GOLD if t > 1.2 else SUBTEXT)
    if t > 1.2:
        k = back((t - 1.2) / 0.3)
        speech(fr, "I can't see it!", 125, 34, k, size=16)
    pill(fr, "Help Sam guess it!", TEAL, 125, 290, ease((t - 2.2) / 0.3), 17, ink=INK)
    fr.caption("Everyone knows the word but one", "You're all on the same side. Help the guesser get it!")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.45)
    word_card(fr, "Beach", 320, 58, 190, 58, size=30)
    for i, n in enumerate(GIVERS):
        x, y = GX[i], 142
        t0 = 0.5 + 0.45 * i
        done = t > t0 + 1.1
        fr.rrect(x - 66, y, 132, 100, 12, PANEL, outline=GREEN if done else mix(PANEL, WHITE, 0.3), width=3)
        fr.text(x, y + 24, "One word", font("Bold", 14), SUBTEXT)
        fr.rrect(x - 54, y + 42, 108, 42, 8, WHITE)
        s = CLUES[i][:max(0, int((t - t0) * 5))]
        fr.text(x, y + 63, s, font("Bold", 22), INK)
        pill(fr, n, NAMES[n], x, 272, 1, 16, ink=WHITE)
    pill(fr, "Secretly, all at once", TEAL, 320, 324, ease((t - 2.9) / 0.3), 18, ink=INK)
    fr.caption("Write a one-word clue", "Be clever! You want a word that nobody else will pick.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.45)
    out = ease((t - 3.2) / 0.6)
    for i, n in enumerate(GIVERS):
        dup = i in (0, 2)
        x, y = GX[i], 110
        flip, front = flip_at(t, 0.3 + 0.3 * i)
        if dup and t > 2.0:
            x += 4 * math.sin(t * 40) * window(t, 2.0, 3.0)
            y += 190 * out
        col = (255, 190, 184) if dup and t > 2.0 else (198, 240, 208) if not dup and t > 4.0 else WHITE
        pill(fr, n, NAMES[n], GX[i], 200, 1, 16, ink=WHITE)
        if dup and out > 0.98:
            continue
        word_card(fr, CLUES[i] if front else "?", x, y, (128 * flip + 4) * (1 - 0.6 * out if dup else 1),
                  96 * (1 - 0.6 * out if dup else 1), fill=col if front else TEAL, size=28 if not dup or out < 0.1 else 14)
        if dup and 2.4 < t < 3.6:
            pill(fr, "Duplicate", RED, x, y - 48, ease((t - 2.4) / 0.3), 15)
    pill(fr, "Two people wrote Sand!", RED, 320, 290, window(t, 2.0, 3.3), 19)
    pill(fr, "Only the unique clues are left", GREEN, 320, 290, ease((t - 4.0) / 0.3), 19)
    for i in (0, 2):
        if out > 0.98:
            fr.rrect(GX[i] - 64, 62, 128, 96, 12, None, outline=(150, 160, 178), width=2)
            fr.text(GX[i], 110, "Removed", font("Bold", 17), WHITE)
    fr.caption("Matching clues are removed", "If two or more players write the same word, it's gone.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.45)
    person(fr, "Sam", 110, 110, 110, "Guesser", True)
    for j, w in enumerate(("Wave", "Towel")):
        word_card(fr, w, 320 + 170 * j, 82, 150, 92, fill=(198, 240, 208), size=32, scale=max(0.0, back((t - 0.3 - 0.4 * j) / 0.35)))
    if t < 3.3:
        typed(fr, "Sam, what's the secret word?", "Beach", t, 1.4, 215, 170, 385, 6)
    else:
        vote(fr, "Did Sam guess Beach correctly?", ["Yes", "No"], 0 if t > 4.2 else None, 1, x=215, y=170, w=385)
        Glide(("Host", (90, 98, 120)), (W + 60, 300), [(4.2, vote_row(215, 170, 385, 0))], (W + 60, 330), 5.2).draw(fr, t)
    fr.caption("Guess from the clues left", "The host confirms whether the guesser got the word.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.45)
    second = t > 3.0
    word_card(fr, "Secret word" if second else "Beach", 320, 110, 220, 70, fill=TEAL if second else WHITE, size=24 if second else 32)
    pill(fr, "Round 2 of 5" if second else "Round 1 of 5", WHITE, 320, 168, 1, 16)
    pill(fr, "Correct! +10 for everyone", GREEN, 320, 40, window(t, 0.6, 2.8), 19)
    for i, n in enumerate(ALL):
        x = 76 + 122 * i
        on = i == (1 if second else 0)
        fr.rrect(x - 54, 210, 108, 136, 14, PANEL, outline=GOLD if on else None, width=3)
        fr.text(x, 230, "Guesser" if on else "", font("Black", 15), GOLD)
        fr.text(x, 274, str(10 if t > 1.2 else 0), font("Black", 38), WHITE)
        pill(fr, n, NAMES[n], x, 322, 1, 15, ink=WHITE)
        if 1.2 < t < 2.8:
            pill(fr, "+10", GREEN, x, 206, ease((t - 1.2) / 0.3), 15)
    pill(fr, "New guesser, new word", GOLD, 320, 40, ease((t - 3.2) / 0.3), 19)
    fr.caption("Guess it and everyone scores 10", "One round per player, so everyone gets a turn to guess.")
    return fr


SLIDES = [(slide1, 4.4), (slide2, 4.8), (slide3, 5.6), (slide4, 5.6), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("duplicate", SLIDES)
