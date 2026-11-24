#!/usr/bin/env python3
"""Quick Rules carousel for Nothing but Net."""
from tricks_kit import *

N = BASE + "images/nothing_but_net/"
CARDS = {"And1": "offensive-cards", "Crossover": "offensive-cards2", "Drive": "offensive-cards3", "Dunk": "offensive-cards4",
         "Pass": "offensive-cards5", "Rebound": "offensive-cards6", "Shoot": "offensive-cards7", "Block": "defensive-cards",
         "Deflect": "defensive-cards2", "Foul": "defensive-cards3", "Steal": "defensive-cards4", "Trash Talk": "defensive-cards5",
         "Alley Oop": "special-cards3", "Pump Fake": "special-cards11", "On Fire": "special-cards10"}
C = lambda n: art(N + CARDS[n] + ".png", 260)
BACK = art(N + "OFF_DEF_CardBack.png", 240)
COURT = (74, 60, 48)
OFF, DEF = (64, 150, 190), (216, 50, 50)


def ball(fr, x, y, r=14):
    o = (236, 130, 40)
    fr.ellipse(x, y, r, r, o, outline=(60, 30, 10), width=2)
    for a, b in (((x - r, y), (x + r, y)), ((x, y - r), (x, y + r))):
        fr.d.line([S(a[0]), S(a[1]), S(b[0]), S(b[1])], fill=(60, 30, 10), width=S(1.5))


def players(fr, sc, ball_at, active=None, gold=(), bx=None):
    seats(fr, [("Sam", sc[0]), ("Priya", sc[1])], active=active, gold=gold, y=272, h=86)
    xs = (62, 372)
    x = xs[ball_at] if bx is None else lerp(xs[0], xs[1], bx)
    ball(fr, x, 332)


def put(fr, t, t0, n, p0, p1, w=100, **k):
    if t >= t0:
        if p0[1] > 366:                        # pop in, so nothing crosses the caption
            card(fr, C(n), *p1, w, scale=back((t - t0) / 0.35), **k)
            return
        x, y = fly(t, t0, p0, p1, 0.45)
        card(fr, C(n), x, y, w, **k)


def slide1(t):
    fr = Frame()
    table(fr, color=COURT, h=248)
    for x, s in ((200, "Set up"), (440, "Shoot")):
        fr.text(x, 34, s, font("Black", 17), (235, 225, 210))
    put(fr, t, 0.6, "Drive", (165, 310), (200, 138), 118)
    put(fr, t, 1.9, "Shoot", (165, 310), (440, 138), 118, glow=GOLD if t > 3.0 else None)
    if t > 2.5:
        a = clamp01((t - 2.5) / 0.6)
        if a < 1:
            ball(fr, lerp(380, 560, a), 200 - 250 * a + 160 * a * a, 13)
    pill(fr, "Swish! +2", GREEN, 320, 140, ease((t - 3.1) / 0.3), 17, ink=INK)
    sw = ease((t - 4.2) / 0.5)
    players(fr, (2 if t > 3.2 else 0, 0), 0, active=0 if t < 4.4 else 1, bx=sw)
    cap(fr, "Build the play, then shoot", "Play cards one at a time. After a shot, the ball changes hands.")
    return fr


DUEL = [("Shoot", "Block", "Blocked! Priya's ball", RED), ("Pass", "Steal", "Stolen! Priya's ball", RED),
        ("Drive", "Deflect", "Drive canceled, Sam keeps the ball", OFF)]


def slide2(t):
    fr = Frame()
    table(fr, color=COURT, h=344)
    i = min(2, int(t / 2.3))
    u = t - 2.3 * i
    o, d, s, col = DUEL[i]
    fr.text(190, 40, "Sam: offense", font("Black", 18), (150, 210, 240))
    fr.text(450, 40, "Priya: defense", font("Black", 18), (255, 150, 140))
    put(fr, u, 0.1, o, (190, 420), (190, 166), 132, dim=0.45 if u > 1.2 else 0)
    put(fr, u, 0.8, d, (450, 420), (450, 166), 132, glow=GOLD if u > 1.2 else None)
    pill(fr, s, col, 320, 300, ease((u - 1.25) / 0.25), 18, ink=WHITE if col == RED else INK)
    cap(fr, "Defense can strike back", "You get 10 seconds to answer with a defense card that fits.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, color=COURT, h=344)
    rows = [(0.2, 118, ("Pass", "Shoot"), "3 points", GOLD), (1.8, 336, ("Drive", "Shoot"), "2 tries", GOLD), (3.4, 534, ("Dunk",), "Always +2", GREEN)]
    for t0, x, cs, s, col in rows:
        for j, n in enumerate(cs):
            put(fr, t, t0 + 0.5 * j, n, (x, 430), (x - 26 + 52 * j if len(cs) > 1 else x, 116 + 64 * j if len(cs) > 1 else 148), 116)
        pill(fr, s, col, x, 330, ease((t - t0 - 1.0) / 0.3), 19, ink=INK)
    cap(fr, "Power up your shot", "A plain Shoot is worth 2. Nobody can defend against a Dunk.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, color=COURT, h=344)
    for x0 in (30, 324):
        fr.rrect(x0, 24, 286, 324, 14, (90, 74, 60))
    for t0, x, a, r, s1, s2, c1, c2 in ((0.2, 173, "Shoot", "Rebound", "Miss!", "Keep the ball!", RED, GREEN),
                                        (2.9, 467, "Shoot", "And1", "Swish! +2", "Bonus throw: +1", GREEN, GOLD)):
        put(fr, t, t0, a, (x, 430), (x - 62, 150), 112, dim=0.35 if t > t0 + 1.4 else 0)
        pill(fr, s1, c1, x - 62, 252, ease((t - t0 - 0.6) / 0.3), 16, ink=INK if c1 == GREEN else WHITE)
        put(fr, t, t0 + 1.3, r, (x, 430), (x + 66, 150), 112, glow=GOLD if t > t0 + 1.8 else None)
        pill(fr, s2, c2, x, 316, ease((t - t0 - 1.9) / 0.3), 18, ink=INK)
    cap(fr, "It's not over after the shot", "Rebound a miss to go again, or And1 a make for a bonus throw.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, color=COURT, h=248)
    up = t > 1.0
    if t < 1.9:
        put(fr, t, 0.2, "Dunk", (165, 310), (320, 138), 130, glow=GOLD if up else None)
        pill(fr, "2 + 2 = 4", GOLD, 490, 138, ease((t - 1.0) / 0.3), 22)
    else:
        z = back((t - 1.9) / 0.4)
        picks = [(BACK, "Priya's Tricks"), (C("Pass"), "Offense"), (C("Drive"), "Offense"), (C("Steal"), "Defense"), (C("Trash Talk"), "Defense")]
        for i, (im, s) in enumerate(picks):
            x = 88 + 116 * i
            if i == 3 and t > 4.2:
                xx, yy = fly(t, 4.3, (x, 128), (470, 320), 0.6)
                if t < 4.9:
                    card(fr, im, xx, yy, 96)
            else:
                card(fr, im, x, 128, 96, scale=z, glow=GOLD if i == 3 and t > 3.9 else None)
            fr.text(x, 216, s, font("Bold", 14), WHITE)
    players(fr, (4 if up else 2, 3), 0, active=1 if t > 1.9 else 0)
    pill(fr, "Passed 3!", RED, 250, 300, window(t, 1.2, 4.0), 15)
    pill(fr, "Drafts a card", OFF, 545, 300, window(t, 2.1, 99), 15, ink=INK)
    Glide(PRIYA, (W + 60, 300), [(3.9, (440, 140))], (W + 60, 320), 5.0).draw(fr, t)
    cap(fr, "Every 3 points feeds your rival", "Reach a multiple of 3 and your opponent drafts a new card.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, color=COURT, h=248)
    won = t > 2.6
    if won:
        confetti(fr, t, 2.6, h=248)
    put(fr, t, 0.5, "Dunk", (165, 310), (190, 122), 120, glow=GOLD if t > 1.5 else None)
    pill(fr, "Slam dunk! +2", GREEN, 190, 232, ease((t - 1.5) / 0.3), 17, ink=INK)
    for i, (s, n) in enumerate((("Short", 11), ("Medium", 15), ("Full", 21))):
        x = 356 + 100 * i
        fr.rrect(x - 44, 84, 88, 104, 12, (110, 92, 76), outline=GOLD if i == 0 else None, width=4)
        fr.text(x, 112, s, font("Bold", 17), WHITE)
        fr.text(x, 152, str(n), font("Black", 36), GOLD if i == 0 else WHITE)
    fr.text(456, 60, "Play to...", font("Black", 18), (235, 225, 210))
    players(fr, (11 if t > 1.6 else 9, 8), 0, active=None if won else 0, gold=(0,) if won else ())
    pill(fr, "Sam wins!", GOLD, 456, 222, ease((t - 2.7) / 0.3), 20)
    cap(fr, "First to the target wins", "The host picks the game length before the game starts.")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 6.9), (slide3, 5.8), (slide4, 6.2), (slide5, 6.0), (slide6, 4.8)]
if __name__ == "__main__":
    kit_cli("nothing_but_net", SLIDES)
