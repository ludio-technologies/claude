#!/usr/bin/env python3
"""Quick Rules carousel for Interference."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(BASE + "soothing_qn4nr4.jpg", 700)
GLITCH = art(BASE + "glitch_sbapb1.png")
SUN, MOON = art(BASE + "images/phantom_ink/Icon_SunTeam.png"), art(BASE + "images/phantom_ink/Icon_MoonTeam.png")
S1, S2, M1, M2 = (214, 60, 52), (222, 128, 24), (48, 100, 200), (44, 140, 76)
CYAN, PINK = (0, 235, 235), (255, 40, 220)
LEVELS = [("Easy", "T", (255, 204, 203)), ("Medium", "W", (255, 254, 200)), ("Hard", "K", (188, 245, 188)), ("Fiendish", "V", (211, 211, 211))]
SAM, PRIYA_, LEO_ = ("Sam", S1), ("Priya", S2), ("Leo", M1)


def badge(fr, img, cx, cy, w):
    im = thumb(img, w, w, w / 2)
    fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def sub(fr, name, col, who, x, y, w=250, h=116, on=False, img=SUN):
    fr.rrect(x, y, w, h, 16, mix(col, (0, 0, 0), 0.25), outline=GOLD if on else mix(col, WHITE, 0.35), width=4)
    badge(fr, img, x + 42, y + 42, 58)
    fr.text(x + 84, y + 30, name, font("Black", 22), WHITE, "lm")
    fr.text(x + 84, y + 58, who, font("Bold", 16), (235, 238, 244), "lm")


def glitchy(fr, s, cx, cy, w, h, k, t, size=28):
    """A clue card with a red/cyan glitch shake, k 0..1."""
    j = 5 * k * math.sin(t * 47)
    if k > 0.05:
        fr.rrect(cx - w / 2 - 6 + j, cy - h / 2 - 4, w, h, 10, CYAN)
        fr.rrect(cx - w / 2 + 6 + j, cy - h / 2 + 4, w, h, 10, PINK)
    word_card(fr, s, cx + j, cy, w, h, size=size)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.6)
    sub(fr, "Sun #1", S1, "Sam and Alex", 44, 26, h=140, on=True)
    sub(fr, "Sun #2", S2, "Priya and Jo", 346, 26, h=140)
    sub(fr, "Moon #1", M1, "Leo and Mia", 44, 208, h=140, img=MOON)
    sub(fr, "Moon #2", M2, "Maya and Ben", 346, 208, h=140, img=MOON)
    word_card(fr, "Castle", 169, 132, 190, 46, size=25, scale=back((t - 0.6) / 0.35))
    if t > 1.4:
        word_card(fr, "Can you guess it?", 471, 132, 190, 46, size=19, scale=back((t - 1.4) / 0.35), fill=mix(S2, WHITE, 0.7))
    pill(fr, "Each subteam has its own secret word", WHITE, 320, 187, ease((t - 2.4) / 0.3), 17)
    for i, (x, n) in enumerate([(169, "Moon #1"), (471, "Moon #2")]):
        if t > 2.8:
            word_card(fr, "Secret word", x, 314, 190, 46, size=18, scale=back((t - 2.8) / 0.35))
    fr.caption("Help your other half guess your word", "Sun and Moon each split into two subteams, called counterparts.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.6)
    word_card(fr, "Castle", 110, 60, 150, 56, size=28)
    fr.text(204, 60, "Pick a letter for your first clue", font("Black", 22), WHITE, "lm")
    for i, (n, l, c) in enumerate(LEVELS):
        x, on = 95 + 150 * i, i == 2 and t > 1.4
        fr.shadow_rrect(x - 64, 108, 128, 122, 12, c if not (t > 1.4 and i != 2) else mix(c, (0, 0, 0), 0.5), GOLD if on else None, 5)
        fr.text(x, 130, n, font("Black", 18), INK)
        fr.text(x, 172, l, font("Black", 46), INK)
        fr.text(x, 214, f"{i + 1} point{'s' if i else ''}", font("Bold", 16), INK)
    if t > 2.0:
        for i, (c, tt) in enumerate([("Knight", 2.0), ("Moat", 3.2), ("Tower", 4.2)]):
            x = 120 + 200 * i
            fr.shadow_rrect(x - 88, 256, 176, 60, 10, WHITE, S1, 3)
            s = c[:max(0, int((t - tt) * 8))]
            fr.text(x, 286, s, font("Black", 26), INK)
            fr.text(x, 336, f"Clue {i + 1}", font("Bold", 15), WHITE)
    Glide(SAM, (-140, 300), [(1.4, (420, 196))], (W + 60, 250), 2.4).draw(fr, t)
    fr.caption("Write three one-word clues", "Clue 1 must start with your letter. Harder letters are worth more.")
    return fr


CX = [120, 320, 520]


def slide3(t):
    fr = Frame()
    table(fr, color=(16, 16, 24), h=346)
    card(fr, GLITCH, 320, 246, 200, r=4)
    fr.text(320, 38, "Moon #1 sees the word and the clues", font("Black", 20), WHITE)
    k = window(t, 2.4, 4.4, 0.3)
    new = t > 3.2
    for i, c in enumerate(["Knight", "Moat", "Tower"]):
        if i == 1:
            glitchy(fr, "Horse" if new else c, CX[i], 102, 170, 74, k, t)
            if 1.5 < t < 2.5:
                fr.rrect(CX[i] - 89, 61, 178, 82, 13, None, outline=GOLD, width=5)
        else:
            word_card(fr, c, CX[i], 102, 170, 74, size=28)
    word_card(fr, "Castle", 106, 260, 130, 56, size=24, fill=(206, 222, 255))
    fr.text(106, 306, "Secret word", font("Bold", 15), SUBTEXT)
    pill(fr, "Moat became Horse!", PINK, 530, 250, ease((t - 3.8) / 0.3), 15, ink=WHITE)
    Glide(LEO_, (-140, 320), [(1.6, (340, 118))], (W + 60, 330), 2.9).draw(fr, t)
    fr.caption("Then the other team interferes", "They swap one of your clues for any other word!")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.6)
    for i, c in enumerate(["Knight", "Horse", "Tower"]):
        word_card(fr, c, CX[i], 60, 170, 66, size=26)
    timer(fr, timer_str(44 - t), 287, 112)
    sub(fr, "Sun #2", S2, "Priya and Jo", 44, 204, 230, 124, on=True)
    sub(fr, "Sun #1", S1, "Sam and Alex", 366, 204, 230, 124)
    word_card(fr, "Castle", 481, 298, 150, 38, size=21)
    speech(fr, "Is it chess?", 160, 168, window(t, 0.8, 2.2), size=19)
    speech(fr, "Horse must be fake... Castle!", 160, 156, ease((t - 2.6) / 0.25), size=19, maxw=180)
    if t > 3.6:
        pill(fr, "Yes!", GREEN, 480, 162, ease((t - 3.6) / 0.3), 26)
    pill(fr, "Not it", RED, 480, 162, window(t, 1.4, 2.4), 20)
    pill(fr, "Sun scores 3 points", GOLD, 159, 300, ease((t - 4.2) / 0.3), 17)
    fr.caption("Guess through the interference", "Yell out guesses before time's up. Your counterpart confirms.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.6)
    fr.text(320, 38, "Guessed it? Your team scores", font("Black", 20), WHITE)
    for i, (n, l, c) in enumerate(LEVELS):
        x = 95 + 150 * i
        on = i == 2 and t > 1.2
        fr.shadow_rrect(x - 64, 60, 128, 78, 12, c, GOLD if on else None, 5)
        fr.text(x, 80, n, font("Black", 17), INK)
        fr.text(x, 112, f"+{i + 1}", font("Black", 32), INK)
    fr.rrect(64, 154, 512, 48, 12, PANEL, outline=RED if t > 2.6 else mix(PANEL, WHITE, 0.3), width=3)
    fr.text(320, 178, "Missed it? The other team scores 1", font("Black", 20), WHITE)
    s, m = (3 if t > 1.2 else 0), (1 if t > 3.0 else 0)
    for n, v, img, c, x, b, tt in [("Sun", s, SUN, (200, 92, 28), 180, "+3", 1.2), ("Moon", m, MOON, (48, 100, 190), 460, "+1", 3.0)]:
        win = n == "Sun" and t > 4.2
        fr.rrect(x - 128, 222, 256, 116, 16, c, outline=GOLD if win else None, width=5)
        badge(fr, img, x - 70, 280, 84)
        fr.text(x + 30, 250, n, font("Black", 22), WHITE)
        fr.text(x + 30, 296, str(v), font("Black", 46), WHITE)
        pill(fr, b, GREEN, x + 92, 284, window(t, tt, tt + 1.4), 18)
        if win:
            crown(fr, x + 92, 252, 36)
    fr.caption("Most points when the game ends wins", "Every subteam takes a turn guessing, then the next round starts.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 6.0), (slide3, 5.4), (slide4, 5.8), (slide5, 5.6)]
if __name__ == "__main__":
    kit_cli("interference", SLIDES)
