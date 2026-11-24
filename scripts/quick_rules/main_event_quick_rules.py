#!/usr/bin/env python3
"""Quick Rules carousel for Main Event (checked against the live game JSON)."""
from doodles_kit import *
from party_kit import *

ME = CLOUD + "images/zee_games/main_event/"
WALL = art(ME + "wallpaper.jpg", 700)
BANNER = art(ME + "banner.png", 640)
WOOD = art(CLOUD + "wood_qbegm0.jpg", 500)
NAVY, BELT, CREAM = (30, 33, 64), (217, 67, 47), (255, 247, 230)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]
FLAME = [(O, line((30, 24), (26, 10), (36, 16), (42, 2), (50, 14), (58, 2), (64, 16), (74, 10), (70, 24)))]
DRAW["toast"] = [(N, arc(34, 34, 12, 10, 90, 270) + arc(50, 30, 30, 7, 180, 360) + arc(66, 34, 12, 10, 270, 450) + line((70, 44), (70, 76), (30, 76), (30, 44), (34, 44)))] + FLAME + \
    dots(K, 3, (42, 46), (58, 46)) + [(K, line((36, 38), (45, 42))), (K, line((64, 38), (55, 42))), (K, arc(50, 64, 8, 5, 180, 360)),
                                      (N, line((30, 56), (14, 50))), (R, arc(10, 48, 7)), (N, line((70, 56), (86, 50))), (R, arc(90, 48, 7)),
                                      (N, line((40, 76), (38, 94))), (N, line((60, 76), (62, 94)))]
DRAW["bucket"] = [(B, line((24, 34), (32, 80), (68, 80), (76, 34))), (B, arc(50, 34, 26, 7)), (A, wave(28, 72, 34, 2.5, 3)), (K, arc(50, 34, 28, 26, 180, 360))] + \
    dots(K, 3, (42, 52), (58, 52)) + [(K, arc(50, 62, 8, 6, 0, 180)), (A, line((14, 14), (10, 24), (18, 24), (14, 14))), (A, line((86, 14), (82, 24), (90, 24), (86, 14))),
                                      (B, line((28, 56), (12, 62))), (R, arc(8, 64, 6)), (B, line((72, 56), (88, 62))), (R, arc(92, 64, 6)),
                                      (B, line((40, 80), (38, 95))), (B, line((60, 80), (62, 95)))]


def bg(fr, dark=0.0, h=340):
    table(fr, WALL, 20, 14, 600, h, dark=dark)


def title(fr, s, cx, cy, w, h, k=1.0, head="THE CHAMPION OF", size=22):
    if k <= 0.05:
        return
    z = back(k)
    fr.shadow_rrect(cx - w * z / 2, cy - h * z / 2, w * z, h * z, 10, NAVY, GOLD, 3)
    if z > 0.85:
        f = font("Black", size)
        rows = wrap(fr, s.upper(), f, w - 16)
        y0 = cy - (len(rows) * (size + 4)) / 2 + 2
        fr.text(cx, y0, head, font("Black", 13), GOLD)
        for i, r in enumerate(rows):
            fr.text(cx, y0 + 24 + i * (size + 4), r, f, WHITE)


def canvas(fr, x=110, y=50, w=420, h=244):
    fr.shadow_rrect(x, y, w, h, 10, WHITE, (180, 186, 198), 2)
    fr.rrect(x, y, w / 2, h, 10, CREAM)
    fr.d.line([(S(x + w / 2), S(y + 6)), (S(x + w / 2), S(y + h - 6))], fill=(200, 190, 170), width=S(2))


def fighter(fr, d, cx, cy, size=120, label=None, col=NAVY, glow=None, k=1.0, scale=1.0):
    sheet(fr, cx, cy, size, size * 1.2, d, k, label, col, scale, glow, 2.6)


def slide1(t):
    fr = Frame()
    bg(fr)
    canvas(fr)
    fr.text(215, 130, "THE CHAMPION OF", font("Black", 17), NAVY)
    for i, r in enumerate(("BURNING", "TOAST")):
        fr.text(215, 162 + 30 * i, r, font("Black", 27), BELT)
    k = clamp01((t - 0.8) / 3.2)
    doodle(fr, "toast", 425, 172, 190, k, 3.6)
    timer(fr, timer_str(60 - int(t * 1.2)), 287, 308, False)
    pill(fr, "Sam's title", NAMES["Sam"], 215, 72, 1, 15, ink=WHITE)
    if 0.8 < t < 4.0:
        x, y = pen_tip("toast", 425, 172, 190, k)
        pencil(fr, x, y, name("Sam"))
    fr.caption("Draw a champion", "Everyone gets a silly title and 60 seconds to draw its champion.")
    return fr


def slide2(t):
    fr = Frame()
    bg(fr)
    canvas(fr)
    doodle(fr, "toast", 215, 178, 180, 1, 3.4)
    k = clamp01((t - 1.0) / 3.0)
    doodle(fr, "bucket", 425, 172, 190, k, 3.6)
    timer(fr, timer_str(60 - int(t * 1.2)), 287, 308)
    pill(fr, "Sam's champion", NAMES["Sam"], 215, 72, 1, 15, ink=WHITE)
    pill(fr, "Title? It's a secret!", WHITE, 425, 72, window(t, 0.3, 1.8), 15)
    if 1.0 < t < 4.0:
        x, y = pen_tip("bucket", 425, 172, 190, k)
        pencil(fr, x, y, name("Priya"))
    fr.caption("Then draw a challenger", "You see someone's champion, but not the title. Beat it!")
    return fr


def faceoff(fr, t, votes, cy=170, ttl="Burning Toast", glow=None, ds=("toast", "bucket"), labels=("CHAMPION", "CHALLENGER"), head="THE CHAMPION OF", gk=1.0):
    title(fr, ttl, 320, cy - 16, 166, 132, 1.0, head, 20 if len(ttl) < 14 else 18)
    for j in range(2):
        x = (136, 504)[j]
        fighter(fr, ds[j], x, cy, 150, labels[j], (BELT, (40, 96, 190))[j], glow=GOLD if glow == j else None)
    for j in range(2):
        for i, (w, t0) in enumerate(votes[j]):
            if t > t0:
                x = (136, 504)[j] + (i - (len(votes[j]) - 1) / 2) * 64
                fr.rrect(x - 30, cy + 98, 60, 26, 13, NAMES[w], outline=WHITE, width=2)
                fr.text(x, cy + 111, w, font("Bold", 14), WHITE)


V = ([("Alex", 1.6)], [("Maya", 2.2), ("Leo", 2.8)])


def slide3(t):
    fr = Frame()
    bg(fr, 0.2)
    faceoff(fr, t, V, 150, glow=1 if t > 3.8 else None)
    if t > 3.8:
        pill(fr, "by Sam", NAMES["Sam"], 136, 318, ease((t - 4.0) / 0.3), 15, ink=WHITE)
        pill(fr, "by Priya", NAMES["Priya"], 504, 318, ease((t - 4.0) / 0.3), 15, ink=WHITE)
        pill(fr, "Challenger wins 2-1!", GOLD, 320, 252, ease((t - 3.8) / 0.3), 15)
    for w, t0, x in (("Alex", 1.6, 160), ("Maya", 2.2, 480), ("Leo", 2.8, 520)):
        Glide((w, NAMES[w]), (W + 60 if x > 320 else -140, 300), [(t0, (x, 160))], (W + 60 if x > 320 else -140, 330), t0 + 0.9).draw(fr, t)
    fr.caption("The crowd votes", "Everyone except the two artists picks who deserves the title.")
    return fr


def slide4(t):
    fr = Frame()
    bg(fr, 0.2)
    fighter(fr, "bucket", 146, 150, 150, "CHALLENGER", (40, 96, 190), glow=GOLD)
    pill(fr, "by Priya", NAMES["Priya"], 146, 270, 1, 16, ink=WHITE)
    rows = [("2 votes", "+2", 0.6, GREEN), ("Underdog bonus", "+2", 1.6, (236, 112, 160))]
    for i, (a, b, t0, c) in enumerate(rows):
        if t > t0:
            y = 80 + 66 * i
            fr.rrect(270, y - 24, 320, 50, 12, NAVY, outline=WHITE, width=2)
            fr.text(290, y, a, font("Bold", 21), WHITE, "lm")
            fr.text(568, y, b, font("Black", 26), c, "rm")
    if t > 2.6:
        fr.rrect(270, 196, 320, 58, 12, GOLD)
        fr.text(290, 225, "Priya scores", font("Black", 22), INK, "lm")
        fr.text(568, 225, "4", font("Black", 32), INK, "rm")
    pill(fr, "A tie goes to the challenger", WHITE, 430, 296, ease((t - 3.4) / 0.3), 16)
    fr.caption("1 point per vote you win", "Challengers draw blind, so beating a champion earns +2.")
    return fr


def slide5(t):
    fr = Frame()
    bg(fr, 0.2)
    if t < 3.2:
        title(fr, "Overwatering Plants", 320, 84, 290, 92, ease((t - 0.2) / 0.3), "TAG-TEAM BOUT!", 22)
        for who, x, ds, pick in (("Sam", 170, ("cactus", "cat", "octopus", "toast"), 0), ("Priya", 470, ("bear", "fish", "dog", "bucket"), 3)):
            fr.rrect(x - 140, 146, 280, 190, 14, mix(NAVY, NAMES[who], 0.22), outline=NAMES[who], width=3)
            pill(fr, f"{who}'s bench", NAMES[who], x, 164, 1, 15, ink=WHITE)
            for j, d in enumerate(ds):
                on = j == pick and t > (1.2 if who == "Sam" else 1.9)
                fighter(fr, d, x + (j - 1.5) * 66, 246 - (8 if on else 0), 62, glow=GOLD if on else None)
        pill(fr, "Tag in!", GOLD, 76, 312, ease((t - 1.2) / 0.3), 14)
        pill(fr, "Keep in!", GOLD, 560, 312, ease((t - 1.9) / 0.3), 14)
    else:
        faceoff(fr, t, ([("Alex", 3.9)], [("Maya", 4.2), ("Leo", 4.5)]), 150, "Overwatering Plants", 1 if t > 5.0 else None, ("cactus", "bucket"),
                ("Sam's pick", "Priya's pick"), "TAG-TEAM BOUT!")
        pill(fr, "2 votes + 2 for keeping = 4", GOLD, 440, 322, ease((t - 5.0) / 0.3), 16)
    fr.caption("Every second round: tag-team bouts", "Play an old fighter, or keep yours in for +2 if it wins.")
    return fr


def slide6(t):
    fr = Frame()
    bg(fr, 0.1, 232)
    if t > 3.2:
        confetti(fr, t, 3.2, h=232)
    fr.paste(BANNER, 44, 40, w=220)
    vote(fr, "Play again?", ["Reset scores", "Keep scores", "I'M SO DONE"], 2 if t > 2.4 else None, ease((t - 0.3) / 0.3), x=290, y=28, w=306)
    pill(fr, "Priya wins!", GOLD, 154, 218, ease((t - 3.2) / 0.3), 20)
    seats(fr, [("Sam", 7), ("Priya", 12), ("Alex", 9), ("Maya", 5), ("Leo", 10)], gold=(1,) if t > 3.2 else ())
    vx, vy = vote_row(290, 28, 306, 2)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 330), [(2.4, (vx, vy - 8))], (W + 60, 340), 3.6).draw(fr, t)
    fr.caption("Most points wins", "Every two rounds, the host can play on or end the game.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.2), (slide3, 5.6), (slide4, 5.0), (slide5, 6.6), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("main_event", SLIDES)
