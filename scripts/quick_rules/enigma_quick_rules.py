#!/usr/bin/env python3
"""Quick Rules carousel for Enigma."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
RBG, BBG = art(BASE + "images/pitfall/pitfall_red.png", 640), art(BASE + "images/pitfall/pitfall_blue.png", 640)
BACK = art(BASE + "images/spycraft/cardback.png")
CODE = {c: art(BASE + f"images/enigma/cards/code_{'_'.join(c)}.png") for c in ("413", "341")}


def on_white(im):
    out = Image.new("RGBA", im.size, (244, 246, 250))
    out.paste(im, (0, 0), im)
    return out


OWL, BAT = on_white(art(BASE + "red_owl_ansgnc.png")), on_white(art(BASE + "blue_bat_pshd0l.png"))
RT, BT = (176, 40, 40), (0, 112, 160)
WORDS = ["Ocean", "Candle", "Piano", "Tiger"]
R1, R2 = ["Stripes", "Salt", "Keys"], ["Concert", "Jungle", "Whale"]
SX = [95 + 150 * i for i in range(4)]


def slots(fr, y, words=None, notes=None, col=RT, h=74, on=(), x=None):
    """Red's four numbered word labels, as one side sees them."""
    x = x or SX
    for i in range(4):
        fr.shadow_rrect(x[i] - 66, y, 132, h, 10, col if words else mix(col, (0, 0, 0), 0.35), GOLD if i + 1 in on else mix(col, WHITE, 0.4), 3)
        fr.rrect(x[i] - 60, y + 6, 24, 24, 12, WHITE)
        fr.text(x[i] - 48, y + 18, str(i + 1), font("Black", 16), INK)
        fr.text(x[i] + 10, y + h / 2 if not notes else y + 20, words[i] if words else "???", font("Black", 22), WHITE)
        for j, s in enumerate((notes or {}).get(i + 1, [])):
            fr.text(x[i], y + 50 + 22 * j, s, font("Bold", 17), GOLD)


def guess(fr, label, code, n, cx, cy, col, av, good=None):
    """A team's three clicked digits."""
    card(fr, av, cx - 104, cy, 46)
    fr.text(cx + 20, cy - 34, label, font("Bold", 16), WHITE)
    for i, d in enumerate(code):
        x = cx - 38 + 54 * i
        fr.rrect(x - 22, cy - 20, 44, 44, 9, col if i < n else PANEL,
                 outline=(GREEN if good else RED) if good is not None else mix(col, WHITE, 0.5), width=4)
        if i < n:
            fr.text(x, cy + 2, d, font("Black", 24), WHITE)


def slide1(t):
    fr = Frame()
    table(fr, RBG, 20, 14, 600, 168, dark=0.35)
    table(fr, BBG, 20, 192, 600, 168, dark=0.35)
    card(fr, OWL, 66, 52, 56)
    card(fr, BAT, 66, 230, 56)
    fr.text(110, 50, "What the Red team sees", font("Black", 20), WHITE, "lm")
    fr.text(110, 228, "What the Blue team sees", font("Black", 20), WHITE, "lm")
    for i in range(4):
        k = clamp01((t - 0.4 - 0.4 * i) / 0.3)
        if k > 0:
            slots(fr, 92, [w if j == i or t > 0.4 + 0.4 * j else "" for j, w in enumerate(WORDS)], on=(i + 1,) if k < 1 else ())
        else:
            break
    slots(fr, 270)
    pill(fr, "Blue has four secret words of its own, too", WHITE, 320, 188, ease((t - 2.6) / 0.3), 17)
    fr.caption("Your team shares four secret words", "The other team sees only the numbers, never the words.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, RBG, h=346, dark=0.4)
    fr.rrect(198, 52, 402, 190, 14, (40, 14, 18))
    flip, front = flip_at(t, 0.4)
    card(fr, CODE["413"] if front else BACK, 108, 158, 136, flip=flip, glow=GOLD if front else None)
    pill(fr, "Sam's secret code", WHITE, 108, 36, 1, 15)
    fr.text(410, 32, "Sam is the Encryptor", font("Black", 20), WHITE)
    for i, (d, c) in enumerate(zip("413", R1)):
        t0 = 1.0 + 0.9 * i
        y = 88 + 59 * i
        if t < t0:
            break
        fr.rrect(220, y - 22, 44, 44, 10, RT, outline=WHITE, width=2)
        fr.text(242, y, d, font("Black", 24), WHITE)
        fr.text(336, y, WORDS[int(d) - 1], font("Bold", 20), SUBTEXT)
        fr.text(406, y, "→", font("Bold", 20), SUBTEXT)
        speech(fr, c, 502, y, (t - t0 - 0.3) / 0.3, size=21, tail=None)
    slots(fr, 276, WORDS, on=[int(d) for i, d in enumerate("413") if 1.0 + 0.9 * i < t < 1.9 + 0.9 * i])
    fr.caption("The Encryptor gives three clues", "One word for each digit of the secret code, in order.")
    return fr


def decode(fr, t, clues, gred, gblue, notes, t0=0.8):
    for i, c in enumerate(clues):
        word_card(fr, c, 155 + 165 * i, 44, 150, 46, size=21)
        fr.text(155 + 165 * i, 78, f"Clue {i + 1}", font("Bold", 13), SUBTEXT)
    nb = sum(t > t0 + 0.45 * i for i in range(3))
    nr = sum(t > t0 + 1.35 + 0.45 * i for i in range(3))
    done = t > t0 + 2.4
    guess(fr, "Blue's guess", gblue, nb, 180, 146, BT, BAT, gblue == gred if done else None)
    guess(fr, "Red's guess", gred, nr, 480, 146, RT, OWL, True if done else None)


def slide3(t):
    fr = Frame()
    table(fr, RBG, h=346, dark=0.6)
    decode(fr, t, R1, "413", "423", None)
    flip, front = flip_at(t, 3.2)
    card(fr, CODE["413"] if front else BACK, 320, 262, 104, flip=flip, glow=GOLD if front and t > 3.6 else None)
    pill(fr, "Blue got it wrong", RED, 130, 226, ease((t - 3.8) / 0.3), 17)
    pill(fr, "Red got it right", GREEN, 510, 226, ease((t - 3.8) / 0.3), 17)
    pill(fr, "Code stays safe!", WHITE, 510, 280, ease((t - 4.3) / 0.3), 17)
    fr.caption("Both teams try to crack the code", "The other team guesses first, starting in round 2. Then yours.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, BBG, h=346, dark=0.6)
    decode(fr, t, R2, "341", "341", None, 1.8)
    fr.text(320, 208, "Some of Red's old clues, by number", font("Black", 17), WHITE)
    cur = int(t > 1.8) + int(t > 2.25) + int(t > 2.7)
    slots(fr, 224, None, {1: ["Salt"], 3: ["Keys"], 4: ["Stripes"]}, h=70,
          on=(int("341"[cur - 1]),) if 0 < cur and t < 3.15 else ())
    pill(fr, "Blue broke the code!", GOLD, 320, 328, ease((t - 4.4) / 0.3), 22)
    fr.caption("Old clues give you away", "Each code is revealed, so clues pile up. Don't be too obvious!")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, RBG, 20, 14, 600, 346, dark=0.6)
    rows = [("Break", "You crack the other team's code", GREEN, 44), ("Botch", "You get your own team's code wrong", RED, 128)]
    for i, (n, s, c, y) in enumerate(rows):
        k = ease((t - 0.2 - 1.0 * i) / 0.3)
        if k > 0:
            fr.rrect(44, y, 552, 70, 14, PANEL, outline=c, width=3)
            fr.text(64, y + 35, n, font("Black", 28), c, "lm")
            fr.text(176, y + 35, s, font("Bold", 19), WHITE, "lm")
    up = t > 3.2
    for i, (n, c, av, b, x) in enumerate([("Red", RT, OWL, 0, 178), ("Blue", BT, BAT, 2 if up else 1, 462)]):
        win = i == 1 and t > 3.6
        fr.rrect(x - 134, 222, 268, 120, 16, c, outline=GOLD if win else None, width=5)
        card(fr, av, x - 84, 282, 80)
        fr.text(x + 40, 248, n, font("Black", 24), WHITE)
        fr.text(x + 40, 283, f"{b} Breaks" if b != 1 else "1 Break", font("Black", 21), GOLD if b == 2 else WHITE)
        fr.text(x + 40, 314, "0 Botches", font("Bold", 19), WHITE)
        if win:
            crown(fr, x - 84, 226, 40)
    confetti(fr, t, 3.6, n=40, h=346)
    fr.caption("Two Breaks win. Two Botches lose.", "Play up to four rounds. It's possible to tie and share the win.")
    return fr


SLIDES = [(slide1, 4.6), (slide2, 5.4), (slide3, 5.8), (slide4, 6.2), (slide5, 5.6)]
if __name__ == "__main__":
    kit_cli("enigma", SLIDES)
