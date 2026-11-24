#!/usr/bin/env python3
"""Quick Rules carousel for Eclipse: 9 players (2 special powers), Wraiths Leo and Nia, Weaver Maya.
Day 1: Sam accuses Kai (4 of 9, survives), Jo accuses Leo (5 of 9, severed), Leo severs Theo (power 1).
Night 1: 7 left, Nia targets Alex, Maya mends (power 2)."""
from mafia_kit import *

U = "https://res.cloudinary.com/liars-club/image/upload/"
WALL, NIGHT = art(U + "pyramids_wallpaper_mefceb.jpg", 700), art(U + "night_gj2zua.jpg", 700)
SUN = art(U + "images/eclipse/banner_16x9.png", 700)
WRAITH, WANDER, WEAVER = (art(U + f"images/eclipse/{n}.png") for n in ("wraith", "wanderer", "weaver"))
PUR, ORA, ROPE = (207, 159, 255), (255, 170, 51), (214, 180, 130)
ALL = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo", "Kai", "Nia", "Theo"]
DARK = (34, 30, 66)


def badge(fr, img, cx, cy, d, col):
    """Role art on a white disc."""
    if d < 6:
        return
    fr.ellipse(cx, cy, d / 2 + 4, d / 2 + 4, col)
    fr.ellipse(cx, cy, d / 2, d / 2, WHITE)
    k = d * 0.74 / max(img.size)
    fr.paste(img, cx, cy, img.width * k, center=True)


def rope(fr, p0, p1, cut=0.0, sag=16, col=ROPE):
    """A sagging rope; cut 0..1 makes the two halves fall away."""
    for a, b, side in ((0, 0.5, 0), (0.5, 1, 1)):
        pts = []
        for i in range(13):
            u = a + (b - a) * i / 12
            x, y = lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u) + sag * 4 * u * (1 - u)
            m = (u if side == 0 else 1 - u) * 2 * cut
            pts.append((S(x + (-14 if side == 0 else 14) * m), S(y + 34 * m)))
        fr.d.line(pts, fill=col, width=S(5), joint="curve")


def slide1(t):
    """Nine players in a ring around the eclipse, roped together."""
    fr = Frame()
    board(fr, SUN, 0.1)
    pos = []
    for i in range(9):
        a = -math.pi / 2 + (i + 0.5) * 2 * math.pi / 9
        pos.append((320 + 250 * math.cos(a), 176 + 118 * math.sin(a)))
    for i in range(9):
        rope(fr, pos[i], pos[(i + 1) % 9], sag=10)
    for i, n in enumerate(ALL):
        x, y = pos[i]
        w = n in ("Leo", "Nia")
        k = ease((t - 2.2 - 0.1 * i) / 0.3)
        if k > 0.05:
            badge(fr, WRAITH if w else WANDER, x, y, 52 * back(k), PUR if w else ORA)
        else:
            fr.ellipse(x, y, 27, 27, CAST[n], outline=WHITE, width=2)
            fr.text(x, y, n, font("Bold", 15), WHITE)
        if k > 0.05:
            pill(fr, n, (44, 40, 60), x, y + 36, 1, 12)
    pill(fr, "Roped together in the dark", WHITE, 320, 176, window(t, 0.3, 2.2), 17)
    pill(fr, "7 Wanderers", ORA, 320, 156, ease((t - 3.0) / 0.3), 19)
    pill(fr, "2 Wraiths", PUR, 320, 200, ease((t - 3.5) / 0.3), 19)
    fr.caption("Wanderers vs. secret Wraiths", "Only the Wraiths know their team. Sever the other side's ropes!")
    return fr


def duel(fr, acc, dfd):
    tile(fr, (170, 150, 150, 150), acc, border=ORA)
    tile(fr, (470, 150, 150, 150), dfd, border=RED)
    pill(fr, "Accuser", ORA, 170, 54, 1, 17)
    pill(fr, "Defendant", RED, 470, 54, 1, 17)


def ballots(fr, t, t0, yes, n, y=284):
    for i in range(n):
        x = 320 + (i - (n - 1) / 2) * 44
        on = i < yes and t > t0 + 0.12 * i
        fr.ellipse(x, y, 15, 15, RED if on else (60, 62, 92), outline=WHITE, width=2)


def slide2(t):
    """Sam accuses Kai: both speak, 4 of 9 is not a strict majority."""
    fr = Frame()
    board(fr, WALL, 0.45)
    duel(fr, "Sam", "Kai")
    arrow(fr, (256, 150), (376, 150), (t - 0.3) / 0.4, RED)
    speech(fr, "You're a Wraith!", 170, 262, window(t, 0.7, 2.0), tail="up")
    speech(fr, "No, I'm not!", 470, 262, window(t, 1.6, 2.8), tail="up")
    if t > 2.8:
        ballots(fr, t, 3.0, 4, 9)
    pill(fr, "4 of 9 votes: Kai survives", GREEN, 320, 330, ease((t - 3.9) / 0.3), 18)
    fr.caption("By day, accuse someone", "Both make their case. It takes a strict majority to sever.")
    return fr


def slide3(t):
    """Hot potato: Sam has 90 seconds, then Jo accuses Leo and 5 of 9 sever Leo."""
    fr = Frame()
    board(fr, WALL, 0.45)
    if t < 2.6:
        shake = 3 * math.sin(t * 22) * (1 if t > 0.8 else 0)
        tile(fr, (320 + shake, 162, 170, 170), "Sam", border=RED)
        pill(fr, "The vote failed. Sam is on the hot seat!", ORA, 320, 50, ease((t - 0.2) / 0.3), 18)
        fr.rrect(268, 270, 104, 46, 12, RED)
        fr.text(320, 293, timer_str(90 - t * 18), font("Black", 28), WHITE)
        pill(fr, "Severed at 0:00", (60, 66, 84), 490, 293, ease((t - 0.8) / 0.3), 16)
    else:
        duel(fr, "Jo", "Leo")
        arrow(fr, (256, 150), (376, 150), (t - 2.8) / 0.4, RED)
        pill(fr, "New accusation: Sam is off the hook", GREEN, 320, 252, window(t, 2.9, 4.0), 17)
        if t > 4.0:
            ballots(fr, t, 4.1, 5, 9, 262)
        pill(fr, "5 of 9 votes: Leo is severed!", RED, 320, 318, ease((t - 5.0) / 0.3), 19)
    fr.caption("Then it's a hot potato", "Fail, and you're severed in 90 seconds unless someone else accuses.")
    return fr


def powers(fr, n, y=44, k=1.0):
    pill(fr, f"Special powers used: {n} of 2", (60, 66, 84), 320, y, k, 17)


def slide4(t):
    """Leo, a Wraith, severs Theo on the way out."""
    fr = Frame()
    board(fr, WALL, 0.45)
    cut = ease((t - 2.4) / 0.6)
    rope(fr, (250, 172), (390, 172), cut, 20)
    tile(fr, (170, 172, 160, 160), "Leo", "x", border=PUR, dim=0.35)
    tile(fr, (470, 172, 160, 160), "Theo", "x" if cut > 0.8 else "open", dim=0.35 if cut > 0.8 else 0, border=RED if t > 1.4 else None)
    badge(fr, WRAITH, 240, 104, 52 * back(ease((t - 0.4) / 0.3)), PUR)
    powers(fr, 1 if t > 2.6 else 0)
    pill(fr, "Leo severs Theo too!", RED, 320, 284, ease((t - 1.4) / 0.3), 20)
    pill(fr, "Theo's role stays hidden", (60, 66, 84), 320, 330, ease((t - 3.2) / 0.3), 16)
    fr.caption("Wraiths and the Weaver bite back", "When severed, they cut one more rope, while powers last.")
    return fr


def slide5(t):
    """Night 1: Nia targets Alex, Maya the Weaver mends."""
    fr = Frame()
    board(fr, NIGHT, 0.25)
    cut = ease((t - 1.0) / 0.4) * (1 - ease((t - 2.8) / 0.5))
    mended = t > 3.3
    rope(fr, (166, 140), (262, 140), cut, 14, GREEN if mended else ROPE)
    rope(fr, (378, 140), (474, 140), 0, 14)
    tile(fr, (100, 140, 120, 120), "Priya", "shut", bg=DARK, dim=0.25)
    tile(fr, (540, 140, 120, 120), "Jo", "shut", bg=DARK, dim=0.25)
    tile(fr, (320, 140, 124, 124), "Alex", "shut", bg=DARK, border=GREEN if mended else RED if t > 1.0 else None)
    badge(fr, WRAITH, 130, 280, 78, PUR)
    badge(fr, WEAVER, 510, 280, 78, ORA)
    arrow(fr, (184, 262), (268, 214), (t - 0.4) / 0.5, PUR)
    arrow(fr, (456, 262), (372, 214), (t - 2.2) / 0.5, ORA)
    pill(fr, "Wraiths", PUR, 130, 336, 1, 15)
    pill(fr, "Weaver", ORA, 510, 336, 1, 15)
    pill(fr, "Alex is mended!", GREEN, 320, 262, ease((t - 3.4) / 0.3), 19)
    powers(fr, 2 if mended else 1)
    pill(fr, "None left!", RED, 320, 312, ease((t - 4.2) / 0.3), 17)
    fr.caption("At night, the Wraiths strike", "The Weaver sees the target and can mend that rope once.")
    return fr


def slide6(t):
    fr = Frame()
    board(fr, SUN, 0.5)
    confetti(fr, t, 2.2, n=40)
    data = ((ORA, WANDER, "Wanderers win", "All Wraiths are severed", ["Leo", "Nia"]),
            (PUR, WRAITH, "Wraiths win", "They hold half the votes", ["Nia", "Maya"]))
    for i, (col, im, head, txt, names) in enumerate(data):
        x0, t0 = 34 + i * 292, 0.3 + i * 1.3
        fr.rrect(x0, 28, 280, 316, 16, mix(col, (20, 22, 30), 0.72), outline=col, width=3)
        badge(fr, im, x0 + 140, 92, 88 * back(ease((t - t0) / 0.4)), col)
        pill(fr, head, col, x0 + 140, 162, ease((t - t0 - 0.2) / 0.3), 20)
        L = layout(names, 2, x0 + 50, 190, 180, 92, 12)
        for n in names:
            out = i == 0 and t > t0 + 0.6
            tile(fr, L[n], n, "x" if out else "open", dim=0.4 if out else 0, border=PUR if n in ("Leo", "Nia") else ORA)
        fr.text(x0 + 140, 316, txt, font("Bold", 19), WHITE)
    fr.caption("Sever every rope on the other side", "With 3 left, a Wanderer who accuses a Wanderer loses the game.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.4), (slide3, 6.4), (slide4, 5.2), (slide5, 5.8), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("eclipse", SLIDES)
