#!/usr/bin/env python3
"""Quick Rules carousel for Spectrum."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "constructed/spectrum/wallpaper.jpg", 900)
WOOD = art(BASE + "wood_qbegm0.jpg", 700)
HUES = WALL.resize((600, 339)).crop((0, 8, 600, 60))
STRIP = [HUES.crop((60 * i, 0, 60 * i + 60, 52)).resize((1, 1), Image.BOX).getpixel((0, 0))[:3] for i in range(10)][::-1]
R, B = (205, 52, 45), (40, 100, 210)
SAM, PRIYA_, MAYA_ = ("Sam", R), ("Priya", R), ("Maya", B)
X = [104 + 48 * i for i in range(10)]
TGT, GUESS = 3, 4


def bg(fr):
    table(fr, WALL, h=346, dark=0.72)


def bar(fr, y, target=0.0, guess=None, glow=None, left="Hot", right="Cold"):
    """The 1-10 scale. target 0..1 = how far the target marker has popped in."""
    fr.rrect(30, y - 76, 580, 152, 18, (28, 18, 44), outline=(123, 47, 190), width=3)
    fr.text(78, y - 48, left, font("Black", 24), WHITE, "lm")
    fr.text(562, y - 48, right, font("Black", 24), WHITE, "rm")
    fr.d.line([(S(170), S(y - 48)), (S(474), S(y - 48))], fill=(150, 130, 180), width=S(3))
    for sx, d in ((170, 1), (474, -1)):
        fr.d.polygon([(S(sx - 4 * d), S(y - 48)), (S(sx + 9 * d), S(y - 55)), (S(sx + 9 * d), S(y - 41))], fill=(150, 130, 180))
    for i, x in enumerate(X):
        n = i + 1
        fr.rrect(x - 21, y - 26, 42, 62, 8, mix(STRIP[i], WHITE, 0.15), outline=GOLD if glow == n else None, width=4)
        fr.text(x, y + 4, str(n), font("Black", 22), WHITE if sum(STRIP[i]) < 360 else INK)
    if target > 0.02:
        z = back(target)
        x = X[TGT - 1]
        fr.ellipse(x, y - 26, 14 * z, 14 * z, WHITE)
        fr.ellipse(x, y - 26, 10 * z, 10 * z, RED)
        fr.ellipse(x, y - 26, 5 * z, 5 * z, WHITE)
    if guess:
        x = X[guess - 1]
        fr.rrect(x - 24, y - 29, 48, 68, 10, None, outline=WHITE, width=5)
        fr.d.polygon([(S(x - 9), S(y + 56)), (S(x + 9), S(y + 56)), (S(x), S(y + 42))], fill=WHITE)


def tag(fr, name, role, col, x, y):
    fr.rrect(x - 74, y - 28, 148, 56, 14, col, outline=WHITE, width=2)
    fr.text(x, y - 10, name, font("Black", 19), WHITE)
    fr.text(x, y + 13, role, font("Bold", 14), WHITE)


def slide1(t):
    fr = Frame()
    bg(fr)
    tag(fr, "Sam", "Red Psychic", R, 160, 60)
    tag(fr, "Priya, Alex", "Red team", R, 480, 60)
    bar(fr, 200, (t - 1.2) / 0.4, glow=TGT if t > 1.2 else None)
    pill(fr, "Sees the target: 3", GREEN, 160, 108, ease((t - 1.8) / 0.25), 14, ink=INK)
    pill(fr, "Can't see it", RED, 480, 108, ease((t - 2.4) / 0.25), 14, ink=WHITE)
    pill(fr, "1 = far left, 10 = far right", WHITE, 320, 318, 1, 16)
    fr.caption("Only the Psychic sees the target", "Each round has a new spectrum, with a secret spot from 1 to 10.")
    return fr


def slide2(t):
    fr = Frame()
    bg(fr)
    bar(fr, 110, 1)
    tag(fr, "Sam", "Red Psychic", R, 120, 262)
    if t < 2.8:
        typed(fr, "Your clue", "Coffee", t, 0.8, 230, 214, 350, 6)
    else:
        speech(fr, "Coffee", 400, 262, (t - 2.8) / 0.3, size=34, tail=None, maxw=300)
        pill(fr, "Pretty hot!", GOLD, 400, 326, ease((t - 3.4) / 0.3), 18)
    fr.caption("Give one clue", "One word or phrase that hints at where the target sits.")
    return fr


def slide3(t):
    fr = Frame()
    bg(fr)
    g = t > 2.9
    speech(fr, "Coffee", 320, 50, 1, size=28, tail=None)
    bar(fr, 160, 0, GUESS if g else None, glow=GUESS if g else None)
    tag(fr, "Priya", "Red team", R, 130, 308)
    tag(fr, "Alex", "Red team", R, 300, 308)
    speech(fr, "Hot, but not boiling...", 300, 254, window(t, 0.6, 2.6), size=15, tail=None)
    pill(fr, "Red guesses 4", R, 486, 308, ease((t - 3.2) / 0.3), 22, ink=WHITE)
    Glide(PRIYA_, (-140, 330), [(2.8, (X[GUESS - 1] + 8, 178))], (W + 60, 250), 4.0).draw(fr, t)
    fr.caption("Guess where it falls", "Teammates talk it over. The first tap locks it in.")
    return fr


def slide4(t):
    fr = Frame()
    bg(fr)
    pick = t > 2.2
    bar(fr, 110, 0, GUESS)
    fr.text(320, 218, "Blue: is the real target left or right of 4?", font("Black", 20), WHITE)
    for x, s, on in ((200, "Left: Hot", pick), (440, "Right: Cold", False)):
        fr.shadow_rrect(x - 104, 244, 208, 60, 14, B if not pick or on else (34, 48, 84), GOLD if on else WHITE, 4)
        fr.text(x, 274, s, font("Black", 24), WHITE)
    pill(fr, "Blue picks Left", B, 320, 334, ease((t - 2.5) / 0.3), 17, ink=WHITE)
    Glide(MAYA_, (W + 60, 330), [(2.1, (268, 288))], (-140, 300), 3.6).draw(fr, t)
    fr.caption("Then the other team counter-guesses", "Is the real target to the left or right of that guess?")
    return fr


def slide5(t):
    fr = Frame()
    bg(fr)
    rev = t > 0.8
    team_pills(fr, [("Red", 3 if t > 2.4 else 0, R), ("Blue", 1 if t > 3.4 else 0, B)], y=24, h=38)
    bar(fr, 152, (t - 0.8) / 0.4 if rev else 0, GUESS, glow=TGT if rev else None)
    for i, (a, b, c) in enumerate([("Exact", "4", 0), ("Off by 1", "3", 1), ("Off by 2", "2", 0), ("Off by 3+", "0", 0)]):
        x = 96 + 149 * i
        on = c and t > 1.8
        fr.rrect(x - 68, 244, 136, 60, 12, R if on else PANEL, outline=GOLD if on else mix(PANEL, WHITE, 0.3), width=4 if on else 2)
        fr.text(x, 262, a, font("Bold", 16), WHITE)
        fr.text(x, 286, f"{b} points", font("Black", 18), WHITE)
    pill(fr, "Blue was right: +1 bonus point", B, 320, 334, ease((t - 3.2) / 0.3), 17, ink=WHITE)
    fr.caption("Closer guesses score more", "A correct counter-guess earns the other team 1 bonus point.")
    return fr


ROUNDS = [("Sam", R, 3, 1), ("Maya", B, 1, 2), ("Priya", R, 4, 0), ("Leo", B, 0, 4)]


def slide6(t):
    fr = Frame()
    bg(fr)
    n = max(0, min(4, int((t - 0.2) / 0.7) + 1))
    rs, bs = sum(r[2] for r in ROUNDS[:n]), sum(r[3] for r in ROUNDS[:n])
    fr.text(160, 42, "Psychic", font("Bold", 16), SUBTEXT)
    fr.text(370, 42, "Red", font("Black", 18), WHITE)
    fr.text(520, 42, "Blue", font("Black", 18), WHITE)
    for i, (nm, col, a, b) in enumerate(ROUNDS):
        y = 82 + 50 * i
        if i >= n:
            fr.rrect(50, y - 21, 540, 42, 10, (38, 32, 52))
            continue
        fr.rrect(50, y - 21, 540, 42, 10, (56, 48, 76))
        fr.text(78, y, str(i + 1), font("Black", 18), SUBTEXT)
        pill(fr, nm, col, 170, y, 1, 15, ink=WHITE)
        fr.text(370, y, f"+{a}", font("Black", 22), WHITE)
        fr.text(520, y, f"+{b}", font("Black", 22), WHITE)
    win = t > 3.4
    for x, v, col, w in ((370, rs, R, True), (520, bs, B, False)):
        fr.rrect(x - 60, 276, 120, 62, 14, col, outline=GOLD if win and w else None, width=5)
        fr.text(x, 306, str(v), font("Black", 36), WHITE)
    if win:
        crown(fr, 290, 306, 38)
    fr.text(160, 306, "Total", font("Black", 24), WHITE)
    confetti(fr, t, 3.4, n=36, h=346)
    fr.caption("Most points wins!", "Teams take turns. The host picks new Psychics each round.")
    return fr


SLIDES = [(slide1, 4.6), (slide2, 5.0), (slide3, 5.0), (slide4, 4.6), (slide5, 5.6), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("spectrum", SLIDES)
