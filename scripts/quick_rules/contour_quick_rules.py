#!/usr/bin/env python3
"""Quick Rules carousel for Contour."""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "sunrise_osdz39.jpg")
MASTER, BRUSH, CON = (art(BASE + u) for u in ("master_tabwxu.webp", "paintbrush_bahwz6.jpg", "insider_mdtvh2.jpg"))
CON = CON.crop((0, 60, 262, 500))
BRUSH = BRUSH.crop((100, 30, 330, 250))
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]                 # Sam = Master, Maya = Con Artist
INKS = [(222, 40, 40), (40, 80, 225), (255, 16, 240), (0, 128, 0), (225, 173, 1)]   # the game's marker order
COL = dict(zip(WHO, INKS))
SEAT = [20 + 122 * i + 56 for i in range(5)]
# one continuous stroke each: hull, mast, sail, Maya's vague squiggle, second sail
STROKES = [[(14, 66), (86, 66), (72, 88), (28, 88), (14, 66)], [(50, 66), (50, 8)], [(54, 14), (84, 58), (54, 58), (54, 14)],
           None, [(46, 20), (20, 58), (46, 58), (46, 20)]]
BOAT = [(INKS[i], line(*p) if p else wave(4, 96, 94, 3, 5)) for i, p in enumerate(STROKES)]


def seats5(fr, big, **kw):
    seats(fr, list(zip(WHO, big)), colors=COL, **kw)


def role(fr, img, x, y, k, label, col, w=96):
    card(fr, img, x, y, w, w * 1.1, scale=back(k))
    pill(fr, label, col, x, y + w * 0.55 + 14, k, 14)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=340)
    role(fr, MASTER, 120, 150, ease(t / 0.4), "Sam is the Master", INKS[0], 150)
    opts = ["emergency", "recreation", "good luck"]
    if t < 2.8:
        vote(fr, "Pick a category", opts, 1 if t > 1.7 else None, ease((t - 0.3) / 0.3), x=236, y=72, w=360)
        x, y = vote_row(236, 72, 360, 1)
        Glide(("Sam", INKS[0]), (W + 60, 300), [(1.7, (x, y))]).draw(fr, t)
    else:
        pill(fr, "Category: recreation", GOLD, 416, 92, ease((t - 2.8) / 0.3), 18)
        typed(fr, "Type a secret word", "sailboat", t, 3.3, x=236, y=136, w=360, cps=9)
    fr.caption("The Master picks a word", "Choose 1 of 3 categories, then type a secret word that fits it.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL)
    for i in range(5):
        x = SEAT[i]
        con = i == 3
        sq, front = flip_at(t, 1.4 + 0.15 * i)
        img = (MASTER if i == 0 else CON if con else BRUSH) if front else BRUSH
        card(fr, img, x, 84, 92, 104, flip=sq, glow=RED if con and t > 2.8 else None, dim=0 if front else 0.75)
        pill(fr, "Master" if i == 0 else "Con Artist" if con else "Artist", RED if con else BLUE if i == 0 else GREEN, x, 152, ease((t - 2.0 - 0.15 * i) / 0.3), 13)
        z = back((t - 3.0 - 0.15 * i) / 0.4)
        word_card(fr, "???" if con else "sailboat", x, 204, 104, 48, (70, 30, 34) if con else WHITE, WHITE if con else INK, z, 19)
    seats5(fr, [""] * 5, h=44)
    k = ease((t - 4.0) / 0.3)
    pill(fr, "Maya only knows: recreation", RED, 320, 332, k, 18)
    fr.caption("Everyone knows it but one", "The Con Artist is told the category, but not the word.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=274)
    up = max(0.0, (t - 0.4) / 1.0)
    cur = min(4, int(up))
    sheet(fr, 320, 151, 330, 252)
    for i in range(5):
        doodle(fr, [BOAT[i]], 320, 151, 232, (up - i) / 0.85, 5)
    seats5(fr, [""] * 5, y=300, h=44, active=cur if up < 5 else None)
    if up < 5 and 0 < (up - cur) / 0.85 < 1:
        x, y = pen_tip([BOAT[cur]], 320, 151, 232, (up - cur) / 0.85)
        pencil(fr, x, y, (WHO[cur], INKS[cur]))
    if 3.0 < up < 4:
        pill(fr, "Just blend in...", RED, 100, 60, ease((up - 3.0) / 0.3), 15)
    fr.caption("One stroke each", "The Master goes first. Each player draws one unbroken line.")
    return fr


VOTES = [(0, 3, 0.8), (2, 4, 1.3), (3, 4, 1.9), (1, 3, 2.5), (4, 3, 3.1)]      # voter, target, time


def slide4(t):
    fr = Frame()
    table(fr, WALL)
    sheet(fr, 320, 112, 240, 168)
    doodle(fr, BOAT, 320, 112, 156, 1, 3.5)
    caught = t > 3.7
    pill(fr, "Maya is voted out!", RED, 320, 218, ease((t - 3.7) / 0.3), 20)
    seats5(fr, [""] * 5, h=92, gold=())
    for tgt in (3, 4):
        got = [v for v in VOTES if v[1] == tgt and t >= v[2]]
        for j, (i, _, vt) in enumerate(got):
            x = SEAT[tgt] - 28 + 28 * j
            z = back((t - vt) / 0.3)
            fr.ellipse(x, 316, 13 * z, 13 * z, INKS[i], outline=WHITE, width=2)
            if z > 0.8:
                fr.text(x, 316, WHO[i][0], font("Black", 14), WHITE)
    if caught:
        fr.rrect(SEAT[3] - 56, 256, 112, 92, 12, None, outline=RED, width=4)
    fr.caption("Vote out the Con Artist", "A majority of votes catches someone. No majority? They escape.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL)
    role(fr, CON, 100, 108, 1, "Con Artist", RED, 120)
    sheet(fr, 500, 112, 196, 150)
    doodle(fr, BOAT, 500, 112, 138, 1, 3.2)
    speech(fr, "Is it a surfboard?", 288, 76, ease((t - 0.8) / 0.3), size=19, tail=None)
    pill(fr, "Nope! It was a sailboat", GREEN, 288, 138, ease((t - 2.0) / 0.3), 16)
    pill(fr, "The Artists win!", GOLD, 288, 190, ease((t - 2.8) / 0.3), 20)
    up = t > 3.6
    sc = (4, 4, 3, 0, 4) if up else (0,) * 5
    k = window(t, 3.6, 6.2)
    seats5(fr, sc, badges=dict((i, ("+%d" % s, GREEN, k)) for i, s in enumerate((4, 4, 3, 0, 4)) if s) if k else None)
    fr.caption("One last guess", "A caught Con Artist who names the word steals the win!")
    return fr


ROWS = [("Not caught by the vote", "+4", RED), ("Caught, but guesses the word", "+3", RED),
        ("You voted for the Con Artist", "+1", GREEN), ("The majority did too", "+1", GREEN), ("And the last guess was wrong", "+2", GREEN)]


def slide6(t):
    fr = Frame()
    table(fr, WALL)
    for x, head, col, rows, t0 in ((34, "Con Artist", RED, ROWS[:2], 0.2), (326, "Master and Artists", GREEN, ROWS[2:], 1.2)):
        fr.shadow_rrect(x, 28, 280, 202, 14, PANEL, col, 3)
        fr.text(x + 140, 52, head, font("Black", 20), WHITE)
        for j, (s, p, c) in enumerate(rows):
            z = ease((t - t0 - 0.5 * j) / 0.3)
            if z > 0.1:
                y = 92 + 48 * j
                fr.rrect(x + 12, y - 19, 256, 38, 9, (62, 70, 88))
                fr.text(x + 22, y, s, fit(fr, s, "Bold", 16, 190), WHITE, "lm")
                pill(fr, p, c, x + 242, y, z, 16)
    done = t > 3.8
    k = window(t, 3.0, 4.6)                    # Priya was this round's Con Artist; Alex voted for someone else
    seats5(fr, (11, 8, 9, 8, 9) if done else (7, 8, 6, 4, 5), gold=(0,) if t > 4.7 else (),
           badges=dict((i, (s, GREEN, k)) for i, s in ((0, "+4"), (2, "+3"), (3, "+4"), (4, "+4"))) if k else None)
    fr.caption("Most points wins!", "Vote to play again after each round. When you stop, top score wins.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 6.0), (slide3, 6.8), (slide4, 5.8), (slide5, 6.4), (slide6, 6.4)]
if __name__ == "__main__":
    kit_cli("contour", SLIDES)
