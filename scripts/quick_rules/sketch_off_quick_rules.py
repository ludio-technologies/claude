#!/usr/bin/env python3
"""Quick Rules carousel for Sketch Off."""
from doodles_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "images/sketch_off/wallpaper.jpg", 700)
RT, BT = (216, 50, 50), (78, 193, 208)
TEAMS = [("Red Team", RT), ("Blue Team", BT)]
COL = dict(Sam=RT, Priya=RT, Alex=BT, Maya=BT)       # Sam and Priya are Red, Alex and Maya are Blue


def tbl(fr, y=58, h=296):
    table(fr, WALL, dark=0.5, y=y, h=h)


def top(fr, r, b, active):
    team_pills(fr, [("Red Team", r, RT), ("Blue Team", b, BT)])
    if active is not None:
        fr.rrect(18 + 306 * active, 12, 298, 40, 20, None, outline=GOLD, width=4)


def me(w):
    return (w, COL[w])


def slide1(t):
    fr = Frame()
    top(fr, 0, 0, 0)
    tbl(fr)
    on = t > 1.6
    popup(fr, "Who's drawing?", ["Red Team, it's your turn!"], ease(t / 0.3), y=78, x=150, w=340)
    fr.shadow_rrect(260, 176, 120, 56, 14, GOLD if on else GREEN, WHITE, 3)
    fr.text(320, 204, "ME!", font("Black", 28), INK)
    seats(fr, [("Sam", "Drawer" if on else ""), ("Priya", ""), ("Alex", ""), ("Maya", "")], colors=COL, y=252, h=90, x0=34, w=572, gold=(), active=0 if on else None)
    Glide(me("Sam"), (-140, 330), [(1.6, (336, 212))], (-140, 420), 3.0).draw(fr, t)
    fr.caption("Volunteer to draw", "Tap ME! to take the turn. Whoever drew last sits this one out.")
    return fr


WORDS = ["volcano", "cactus", "sandwich"]


def slide2(t):
    fr = Frame()
    top(fr, 0, 0, 0)
    tbl(fr)
    for i, w in enumerate(WORDS):
        x = 130 + 190 * i
        pick = i == 1 and t > 2.4
        z = back((t - 0.4 - 0.2 * i) / 0.4) * (1.12 if pick else 1)
        word_card(fr, w, x, 208, 166, 110, (96, 102, 114) if t > 2.4 and i != 1 else WHITE, (170, 174, 182) if t > 2.4 and i != 1 else INK, z, 25,
                  outline=GOLD if pick else None)
    pill(fr, "Only Sam can see these", RT, 320, 100, ease(t / 0.3), 18)
    pill(fr, "About 90 seconds to draw it", WHITE, 320, 316, ease((t - 3.0) / 0.3), 18)
    Glide(me("Sam"), (-140, 330), [(2.4, (345, 232))], (W + 80, 420), 3.6).draw(fr, t)
    fr.caption("Pick 1 of 3 secret words", "Then you get a whiteboard, and the clock starts.")
    return fr


def slide3(t):
    fr = Frame()
    top(fr, 0, 0, 0)
    tbl(fr)
    k = ease((t - 0.3) / 4.0)
    sheet(fr, 320, 206, 260, 268, "cactus", k)
    s = int(88 - 10 * t)
    timer(fr, "%d:%02d" % (s // 60, s % 60), 538, 72)
    if t < 4.4:
        x, y = pen_tip("cactus", 320, 206, 224, k)
        pencil(fr, x, y, me("Sam"))
    speech(fr, "A fork?", 110, 130, window(t, 1.2, 2.6, 0.2), size=19)
    speech(fr, "A hand!", 110, 216, window(t, 2.2, 3.6, 0.2), size=19)
    speech(fr, "Cactus!", 110, 170, ease((t - 4.3) / 0.25), GOLD, size=24)
    pill(fr, "Priya", RT, 110, 284, 1, 15)
    pill(fr, "No talking", WHITE, 540, 150, ease((t - 0.4) / 0.3), 15)
    pill(fr, "No letters", WHITE, 540, 192, ease((t - 0.8) / 0.3), 15)
    pill(fr, "No numbers", WHITE, 540, 234, ease((t - 1.2) / 0.3), 15)
    pill(fr, "No gestures", WHITE, 540, 276, ease((t - 1.6) / 0.3), 15)
    fr.caption("Draw! Your team shouts", "Wrong guesses cost nothing, so shout as many as you like.")
    return fr


def slide4(t):
    fr = Frame()
    up = t > 3.2
    top(fr, 10 if up else 0, 0, 0)
    tbl(fr)
    sheet(fr, 148, 206, 200, 240, "cactus", 1)
    sub = t > 1.2
    if t < 1.7:
        fr.shadow_rrect(370, 180, 130, 54, 12, GOLD if sub else BLUE, WHITE, 3)
        fr.text(435, 207, "Submit", font("Black", 24), INK if sub else WHITE)
        pill(fr, "Cactus!", GOLD, 435, 110, 1, 22)
    else:
        vote(fr, "Did they get it?", ["Yes", "No"], 0 if t > 2.6 else None, ease((t - 1.7) / 0.3), x=276, y=110, w=326, colors=dict([(0, GREEN)]))
        pill(fr, "+10", GOLD, 440, 300, ease((t - 3.2) / 0.3), 26)
    Glide(me("Sam"), (W + 60, 330), [(1.2, (455, 214)), (2.6, vote_row(276, 110, 326, 0))], (W + 80, 420), 4.2).draw(fr, t)
    fr.caption("Got it? 10 points!", "The Drawer stops the clock, then says if the word was guessed.")
    return fr


def slide5(t):
    fr = Frame()
    # Red 3 of 3 guessed, Blue 2 of 3: turns alternate
    hits = [1, 1, 1, 0, 1, 1]
    n = min(6, int(max(0, t - 0.3) / 0.65))
    r, b = 10 * sum(hits[0:n:2]), 10 * sum(hits[1:n:2])
    done = t > 4.8
    top(fr, r, b, (n % 2) if n < 6 else None)
    tbl(fr)
    for row, (nm, col) in enumerate(TEAMS):
        y = 130 + 112 * row
        pill(fr, nm, col, 110, y, 1, 18)
        for j in range(3):
            i = j * 2 + row
            x = 270 + 125 * j
            if i < n:
                ok = hits[i]
                sheet(fr, x, y, 96, 96, (("cactus", "umbrella", "house"), ("rainbow", "icecream", "pizza"))[row][j], 1, width=2.4,
                      scale=back((t - 0.3 - 0.65 * (i + 1)) / 0.3))
                pill(fr, "+10" if ok else "0", GREEN if ok else GRAY, x + 40, y + 40, ease((t - 0.5 - 0.65 * (i + 1)) / 0.25), 14)
            else:
                fr.rrect(x - 48, y - 48, 96, 96, 8, (40, 46, 58), outline=GOLD if i == n else (110, 116, 128), width=3 if i == n else 2)
    if done:
        confetti(fr, t, 4.8, y=58, h=296)
    pill(fr, "Red Team wins!", GOLD, 320, 322, ease((t - 4.8) / 0.3), 22)
    fr.caption("Most points wins!", "Teams take turns, and only the Drawer's own team can score.")
    return fr


SLIDES = [(slide1, 4.6), (slide2, 4.8), (slide3, 5.8), (slide4, 5.2), (slide5, 6.6)]
if __name__ == "__main__":
    kit_cli("sketch_off", SLIDES)
