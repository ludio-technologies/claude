#!/usr/bin/env python3
"""Quick Rules carousel for Expired."""
from qr_kit import *

E = "https://res.cloudinary.com/liars-club/image/upload/images/zee_games/expired/"
C = {k: art(E + k + ".png") for k in ("fresh", "double", "ice", "expired", "cardback", "pass_icon")}
WHO = ["Sam", "Priya", "Alex", "Maya"]
SEAT = [(20 + i * 152.5 + 71, 300) for i in range(4)]
KITCHEN, NAVY = (200, 219, 238), (18, 38, 58)
FRIDGE, DRAWN, PASS = (190, 112), (320, 112), (450, 112)


def kitchen(fr, h=230):
    fr.rrect(20, 14, 600, h, 16, KITCHEN, outline=(43, 108, 176), width=3)


def border(fr, i, col, n=4, y=256, h=100):
    sw = (600 - 10 * (n - 1)) / n
    fr.rrect(20 + i * (sw + 10), y, sw, h, 12, None, outline=col, width=4)


def label(fr, s, x, y, size=15):
    fr.text(x, y, s, font("Black", size), NAVY)


def draw_from(fr, t, t0, img, dest, w0, w1, hold=0.9):
    """Fridge -> Just drawn (turns face up) -> dest. Nothing is drawn before t0."""
    if t < t0:
        return
    if t < t0 + 0.4 + hold:
        x, y = fly(t, t0, FRIDGE, DRAWN, 0.4)
        sq, front = flip_at(t, t0 + 0.1, 0.3)
        card(fr, img if front else C["cardback"], x, y, w0, flip=sq)
    else:
        k = ease((t - t0 - 0.4 - hold) / 0.4)
        x, y = fly(t, t0 + 0.4 + hold, DRAWN, dest, 0.4)
        if k < 1 or w1 > 30:
            card(fr, img, x, y, lerp(w0, w1, k))


def slide1(t):
    fr = Frame()
    kitchen(fr)
    left = 9 - (t > 1.0) - (t > 3.0)
    pile(fr, C["cardback"], *FRIDGE, 96)
    label(fr, f"Fridge: {left} left", FRIDGE[0], 196)
    fr.rrect(DRAWN[0] - 48, DRAWN[1] - 62, 96, 124, 8, mix(KITCHEN, NAVY, 0.12))
    label(fr, "Just drawn", DRAWN[0], 196)
    card(fr, C["pass_icon"], *PASS, 96)
    label(fr, "Pass", PASS[0], 196)
    who = 0 if t < 2.7 else 1 if t < 4.7 else 2 if t < 5.8 else 3
    draw_from(fr, t, 1.0, C["fresh"], (SEAT[0][0] + 46, 306), 96, 0)
    if t >= 3.0:
        draw_from(fr, t, 3.0, C["double"], (SEAT[1][0] + 46, 306), 96, 0)
    seats(fr, [("Sam", 3 if t > 2.7 else 2, "cartons"), ("Priya", 3 if t > 4.7 else 2, "cartons"),
               ("Alex", 2, "Passed" if t > 5.4 else "cartons"), ("Maya", 2, "cartons")])
    if t > 5.4:
        border(fr, 2, BLUE)
    if who != 2 or t < 5.4:
        border(fr, who, RED)
    Glide(SAM, (-140, 300), [(1.0, (185, 92))], (-140, 300), 1.9).draw(fr, t)
    Glide(PRIYA, (-140, 200), [(3.0, (185, 92))], (-140, 200), 3.9).draw(fr, t)
    Glide(ALEX, (W + 60, 200), [(5.4, (480, 92))], (W + 60, 200), 6.3).draw(fr, t)
    fr.caption("Take a carton, or Pass", "Pass and you keep your cartons, but you're out for the round.")
    return fr


def hand_row(fr, t, names, xs, y, w, t0=0.0, bad=False, ok=()):
    for j, (n, x) in enumerate(zip(names, xs)):
        card(fr, C[n], x, y, w, scale=back((t - t0 - 0.1 * j) / 0.3), dim=0.45 if bad and n != "expired" else 0)


def score_panel(fr, s, big, col):
    fr.rrect(20, 256, 600, 100, 14, PANEL)
    fr.text(320, 284, s, font("Bold", 18), SUBTEXT)
    fr.text(320, 324, big, font("Black", 34), col)


def slide2(t):
    fr = Frame()
    kitchen(fr)
    bad = t > 2.4
    xs = [110, 220, 330, 500]
    hand_row(fr, t, ["fresh", "fresh", "double"], xs, 118, 100, bad=bad)
    if t < 1.5:
        card(fr, C["cardback"], 500, 118, 100, scale=back((t - 0.4) / 0.3))
    else:
        sq, front = flip_at(t, 1.5, 0.4)
        card(fr, C["expired"] if front else C["cardback"], 500, 118, 100, flip=sq, glow=RED if bad else None)
    pill(fr, "Spoiled!", RED, 320, 210, ease((t - 2.5) / 0.3), 22)
    pts = "1 + 1 + 2 = 4" if t < 2.9 else "0"
    score_panel(fr, "Sam's points", pts, WHITE if t < 2.9 else RED)
    fr.caption("One Expired spoils everything", "Your whole hand scores 0 for the round.")
    return fr


def slide3(t):
    fr = Frame()
    kitchen(fr)
    fixed = t > 2.6
    xs = [110, 220, 350, 500]
    hand_row(fr, t, ["fresh", "double"], xs, 118, 100)
    card(fr, C["expired"], xs[2], 118, 100, scale=back((t - 0.2) / 0.3), glow=None if fixed else RED, dim=0.45 if fixed else 0)
    if t < 1.6:
        card(fr, C["cardback"], 500, 118, 100, scale=back((t - 0.4) / 0.3))
    else:
        sq, front = flip_at(t, 1.6, 0.4)
        x = lerp(500, 440, ease((t - 2.2) / 0.4))
        card(fr, C["ice"] if front else C["cardback"], x, 118, 100, flip=sq, glow=GREEN if fixed else None)
    pill(fr, "Canceled!", GREEN, 395, 206, ease((t - 2.7) / 0.3), 20)
    score_panel(fr, "Priya's points", "0" if t < 3.1 else "1 + 2 = 3", RED if t < 3.1 else GREEN)
    fr.caption("Ice saves you", "Each Ice cancels one Expired. Two Expired need two Ice.")
    return fr


def slide4(t):
    fr = Frame()
    kitchen(fr)
    kinds = [("fresh", 8), ("double", 2), ("ice", 4), ("expired", 4)]
    gone = ease((t - 2.6) / 0.6)
    for j, (n, c) in enumerate(kinds):
        x = 92 + 152 * j
        for m in range(2, -1, -1):
            card(fr, C[n], x + 4 * m - 4, 108 - 4 * m + 4, 100, scale=back((t - 0.35 * j) / 0.35))
        pill(fr, f"x{c}", NAVY, x, 206, ease((t - 0.2 - 0.35 * j) / 0.25), 20)
    fr.rrect(20, 256, 600, 100, 14, PANEL)
    pile(fr, C["cardback"], 110, 306, 60)
    x, y = lerp(112, 330, gone), 306 - 20 * math.sin(math.pi * gone)
    if t > 2.6:
        card(fr, C["cardback"], x, y, 60, dim=0.5 * gone)
    n = 18 if t < 2.7 else 17
    fr.text(160, 306, f"{n} in the fridge", font("Black", 19), WHITE, "lm")
    if t > 3.2:
        fr.text(374, 306, "1 buried: nobody sees it", font("Bold", 18), GOLD, "lm")
    fr.caption("Count what's left in the fridge", "One carton is buried each round, so you're never quite sure.")
    return fr


def slide5(t):
    """Sam 0 (spoiled), Priya 2, Alex 4, Maya 4 with more Ice."""
    fr = Frame()
    kitchen(fr)
    hands = [["fresh", "expired"], ["fresh", "fresh", "expired", "ice"], ["fresh"] * 4, ["double", "double", "ice"]]
    pts = ["Spoiled: 0", "2 points", "4 points", "4 points"]
    for i, hd in enumerate(hands):
        x0 = SEAT[i][0]
        gap = min(36, 72 / (len(hd) - 1))
        for j, n in enumerate(hd):
            card(fr, C[n], x0 + (j - (len(hd) - 1) / 2) * gap, 100, 56, scale=back((t - 0.5 * i - 0.1 * j) / 0.3),
                 glow=GOLD if n == "ice" and i == 3 and t > 3.4 else None, dim=0.4 if i == 0 and t > 2.6 else 0)
        pill(fr, pts[i], RED if i == 0 else NAVY, x0, 184, ease((t - 0.5 * i - 0.6) / 0.25), 14)
    pill(fr, "Tied! Maya has more Ice", GOLD, 320, 222, ease((t - 3.2) / 0.3), 16)
    up = t > 4.4
    k = window(t, 4.4, 6.5)
    seats(fr, [("Sam", 1, "round wins"), ("Priya", 0, "round wins"), ("Alex", 1, "round wins"), ("Maya", 2 if up else 1, "round wins")],
          badges={3: ("+1", GREEN, k)} if up else None, active=3 if up else None)
    fr.caption("Most points wins the round", "Ties go to whoever has more Ice. Most round wins takes the game!")
    return fr


SLIDES = [(slide1, 7.0), (slide2, 5.0), (slide3, 5.2), (slide4, 5.4), (slide5, 6.4)]
if __name__ == "__main__":
    kit_cli("expired", SLIDES)
