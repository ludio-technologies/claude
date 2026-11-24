#!/usr/bin/env python3
"""Quick Rules carousel for Clowns Applaud Insanity (clean cards only)."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
CAI = BASE + "images/clowns_applaud_insanity/"
WALL = art(CAI + "colorful_wallpaper.png", 700)
B6 = art(CAI + "clowns__black_6.png")
CLOWN = B6.crop((56, 462, 118, 524))          # the little clown printed on every card
PICK2 = B6.crop((262, 484, 362, 528))
BLACK = (14, 14, 16)
P1, A1 = "By 2030, _______ will rule the world.", "Cheese enthusiasts."
HAND = ["Po-ta-toes.", "Velcro.", A1, "Camel milk.", "Dongles.",
        "Healing crystals.", "Kpop.", "Lawn darts.", "Competitive quilting.", "Themed restaurants."]
SUBS = ["Animals that don't have bones.", A1, "Fidget spinners."]
WHO = ["Sam", "Priya", "Alex", "Maya"]


def cai(fr, s, cx, cy, w, h, size=16, black=False, glow=False, k=1.0, pick2=False, clown=True):
    """A card in the game's own style: its text top left, its clown bottom left."""
    if k <= 0.05:
        return
    z = back(k)
    w, h, size = w * z, h * z, max(5, int(size * z))
    x, y = cx - w / 2, cy - h / 2
    if glow:
        fr.rrect(x - 5, y - 5, w + 10, h + 10, 13, GOLD)
    fr.shadow_rrect(x, y, w, h, 9, BLACK if black else WHITE)
    f = font("Bold", size)
    rows = wrap(fr, s, f, w - 22 * z)
    top = 11 * z if h > 70 * z else (h - size * 1.28 * len(rows)) / 2
    for i, r in enumerate(rows):
        fr.text(x + 11 * z, y + top + i * size * 1.28, r, f, WHITE if black else INK, "la")
    if clown and z > 0.8:
        face(fr, x + 22, y + h - 20, 13, ring=False)
        if pick2:
            fr.paste(PICK2, x + w - 92, y + h - 40, 80)


def face(fr, cx, cy, r, ring=True):
    fr.ellipse(cx, cy, r + 3, r + 3, BLACK, GOLD if ring else None, 2)
    fr.paste(CLOWN, cx, cy, r * 1.75, center=True)


def people(fr, scores, clown=None, gold=(), badges=None, small=None):
    small = small or {}
    seats(fr, [(w, scores[i] if scores else "", small.get(i, "Clown" if i == clown else "")) for i, w in enumerate(WHO)],
          y=256, h=96, gold=gold, badges=badges, x0=32, w=576)
    if clown is not None:
        face(fr, 32 + clown * 146.5 + 112, 279, 17)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.35)
    cai(fr, P1, 140, 108, 200, 160, 21, True, k=ease((t - 0.2) / 0.3))
    pill(fr, "Prompt card", WHITE, 140, 208, ease((t - 0.7) / 0.3), 14)
    picked = t > 3.2
    if picked:
        x, y = fly(t, 3.2, (322, 264), (410, 108), 0.5)
    for i, s in enumerate(HAND):
        cx, cy = 88 + (i % 5) * 117, 264 + (i // 5) * 52
        if i == 2:
            if not picked:
                cai(fr, s, cx, cy, 111, 46, 14, k=ease((t - 0.8) / 0.3), clown=False, glow=t > 3.0)
            continue
        cai(fr, s, cx, cy, 111, 46, 14, k=ease((t - 0.6 - 0.08 * i) / 0.3), clown=False)
    if picked:
        k = ease((t - 3.2) / 0.5)
        cai(fr, A1, x, y, lerp(111, 190, k), lerp(46, 160, k), round(lerp(14, 21, k)), glow=True, clown=k > 0.9)
    pill(fr, "Your answer cards", WHITE, 320, 216, window(t, 1.6, 3.2), 14)
    Glide(PRIYA, (-140, 300), [(3.0, (330, 274))], (W + 60, 330), 3.8).draw(fr, t)
    fr.caption("Pick your funniest answer", "You start with 10 cards. Use one to fill in the blank.")
    return fr


def trio(fr, t, t0=-9, win=False):
    for i, s in enumerate(SUBS):
        x, y = fly(t, t0 + 0.35 * i, (740, 130), (258 + i * 145, 130), 0.5)
        cai(fr, s, x, y, 134, 170, 18, glow=win and i == 1)


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.35)
    cai(fr, P1, 100, 130, 140, 170, 19, True)
    people(fr, ["Clown"] + ["Played" if t > 0.8 + 0.35 * i else "..." for i in range(3)], 0, small={0: " "})
    trio(fr, t, 0.3, t > 3.6)
    pill(fr, "Whose is whose?", WHITE, 403, 232, window(t, 1.7, 3.6), 15)
    pill(fr, "Sam's favorite!", GOLD, 403, 232, ease((t - 3.8) / 0.3), 17)
    Glide(SAM, (-140, 300), [(3.6, (410, 150))], (W + 60, 330), 5.0).draw(fr, t)
    fr.caption("The Clown picks a favorite", "The Clown can't see who played which card.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.35)
    cai(fr, P1, 180, 130, 160, 170, 20, True)
    cai(fr, A1, 360, 130, 160, 170, 20, glow=True)
    pill(fr, "Priya's card!", NAMES["Priya"], 530, 100, ease((t - 0.6) / 0.3), 18)
    k = window(t, 1.4, 3.2)
    up = t > 1.4
    people(fr, [1, 2 if up else 1, 1, 0], badges={1: ("+1", GREEN, k)} if k else None,
           small={0: "Clown"} if t < 3.6 else {1: "Clown"})
    x, y = fly(t, 3.2, (144, 279), (290.5, 279), 0.7, arc=30)
    face(fr, x, y, 17)
    pill(fr, "New Clown!", GOLD, 530, 160, ease((t - 4.1) / 0.3), 18)
    fr.caption("The favorite scores 1 point", "Draw back up to 10 cards. The Clown moves to the next player.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.35)
    cai(fr, "Tired of _______? Try revolutionary new _______!", 160, 128, 230, 190, 24, True, k=ease((t - 0.2) / 0.3), pick2=True)
    for i, (s, t0) in enumerate([("Punctual public transit.", 1.4), ("Sled dogs.", 2.2)]):
        x, y = fly(t, t0, (740, 140 + 20 * i), (366 + 160 * i, 128), 0.5)
        if t > t0:
            cai(fr, s, x, y, 148, 190, 20)
            pill(fr, "1st blank" if i == 0 else "2nd blank", GOLD, x, 222, ease((t - t0 - 0.6) / 0.3), 14)
    k = ease((t - 3.4) / 0.35)
    if k > 0.05:
        s = ["Tired of punctual public transit?", "Try revolutionary new sled dogs!"]
        h = 88 * back(k)
        fr.shadow_rrect(70, 296 - h / 2, 500, h, 16, BLACK, GOLD, 3)
        if k > 0.8:
            for i, r in enumerate(s):
                fr.text(320, 280 + 32 * i, r, font("Black", 23), WHITE)
    fr.caption("Some prompts need two cards", "Pick one answer card for each blank.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.35)
    confetti(fr, t, 3.4, h=330)

    for i, s in enumerate(["Keep playing", "Stop here"]):
        x = 60 + 270 * i
        on = i == 1 and t > 2.4
        fr.shadow_rrect(x, 110, 250, 64, 14, WHITE if not on else (255, 236, 170), GOLD if on else None, 4)
        fr.text(x + 125, 142, s, font("Black", 23), INK)
    n = sum(t > q for q in (0.8, 1.6, 2.4))
    if n:
        fr.ellipse(576, 112, 16, 16, RED, WHITE, 2)
        fr.text(576, 112, str(n), font("Black", 17), WHITE)
    pill(fr, "Would you like to keep playing?", BLACK, 320, 62, 1, 20)
    people(fr, [2, 5, 3, 2], gold=(1,) if t > 3.4 else ())
    pill(fr, "Priya wins!", GOLD, 320, 216, ease((t - 3.4) / 0.3), 24)
    for who, q, x0 in ((SAM, 0.8, -140), (ALEX, 1.6, W + 60), (MAYA, 2.4, W + 60)):
        Glide(who, (x0, 240), [(q, (510 + 22 * q, 154))], (x0, 250), q + 0.9).draw(fr, t)
    fr.caption("Most points wins!", "Every 3 rounds, vote to keep playing or stop.")
    return fr


SLIDES = [(slide1, 5.8), (slide2, 5.6), (slide3, 5.6), (slide4, 5.6), (slide5, 5.8)]
if __name__ == "__main__":
    kit_cli("clowns_applaud_insanity", SLIDES)
