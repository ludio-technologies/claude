#!/usr/bin/env python3
"""Quick Rules carousel for ROLF."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
FUN = art(BASE + "fun_background_rsgkhl.png", 700)
BANNER = art(BASE + "images/rolf/rolf_banner.png", 600)
SIDE = art(BASE + "images/rolf/195-rolf-back.png", 480)      # the two prompts
LETTER = art(BASE + "images/rolf/195-rolf-front.png", 480)   # big B, BOX
_q = BANNER.width / 4
LETTERS = [BANNER.crop((int(i * _q), 0, int((i + 1) * _q), BANNER.height)) for i in range(4)]
NAVY, PINK, SKY = (0, 43, 92), (214, 0, 86), (44, 140, 192)
BUTTER = (254, 232, 147)
PROMPT = "Think outside the _______."
SUBS = [("burrito", "Alex", SKY), ("bathtub", "Priya", PINK), ("bagel", "Maya", NAVY)]
WHO = ["Sam", "Priya", "Alex", "Maya"]


def stage(fr):
    table(fr, FUN, h=346, dark=0.0)


def prompt(fr, s=PROMPT, y=50, size=25):
    f = font("Black", size)
    w = fr.textw(s, f) + 50
    fr.shadow_rrect(320 - w / 2, y - 25, w, 50, 12, (226, 228, 230), NAVY, 3)
    fr.text(320, y, s, f, NAVY)


def people(fr, vals, gold=(), badges=None, judge=None):
    seats(fr, [(w, vals[i], "Judge" if i == judge else "") for i, w in enumerate(WHO)], y=254, h=94, x0=34, w=572,
          active=judge, gold=gold, badges=badges)


def slide1(t):
    fr = Frame()
    stage(fr)
    on = t > 3.0
    w = 218
    h = w * SIDE.height / SIDE.width
    k, front = flip_at(t, 0.3, 0.5)
    card(fr, SIDE if front else LETTER, 160, 187, w, flip=k, r=12)
    if on:
        fr.rrect(160 - w * .45, 187 - h / 2 + h * .03, w * .9, h * .385, 8, None, outline=GOLD, width=6)
    if t > 1.0:
        vote(fr, "Sam, choose a prompt!", ["Think outside the ____", "... inscription on Pandora's ____"], picked=0 if on else None,
             x=292, y=110, w=310, colors={0: NAVY, 1: NAVY})
    pill(fr, "Sam is the Judge", NAMES["Sam"], 447, 78, ease((t - 0.6) / 0.3), 16)
    Glide(SAM, (W + 60, 300), [(3.0, (560, 188))], (W + 60, 320), 4.4).draw(fr, t)
    fr.caption("The Judge picks a prompt", "Every card has two. Everyone else fills in the blank.")
    return fr


def slide2(t):
    fr = Frame()
    stage(fr)
    k, front = flip_at(t, 0.3, 0.5)
    card(fr, LETTER if front else SIDE, 150, 187, 190, flip=k, r=12)
    f = font("Black", 20)
    fr.shadow_rrect(280, 52, 320, 46, 12, (226, 228, 230), NAVY, 3)
    fr.text(440, 75, PROMPT, f, NAVY)
    for i, (s, t0, c) in enumerate([("Must start with B", 1.0, (40, 150, 85)), ("Can't be BOX", 1.8, (205, 50, 50))]):
        kk = ease((t - t0) / 0.3)
        if kk > 0.05:
            z = back(kk)
            fr.shadow_rrect(440 - 120 * z, 134 + 52 * i - 20 * z, 240 * z, 40 * z, 20 * z, c, WHITE, 2)
            if z > 0.8:
                fr.text(440, 134 + 52 * i, s, font("Black", 20), WHITE)
    fr.shadow_rrect(290, 220, 300, 86, 14, BUTTER, INK, 2)
    fr.text(440, 240, "Submit your answer", font("Bold", 17), INK)
    fr.rrect(308, 256, 264, 40, 10, WHITE)
    s = "bathtub"[:max(0, int((t - 2.8) * 7))]
    fr.text(440, 276, s + ("|" if int(t * 3) % 2 and len(s) < 7 else ""), font("Black", 22), INK)
    fr.caption("Match the first letter", "But you can't use the word that completes the real phrase!")
    return fr


def subs(fr, t, t0=-9, win=False, names=False):
    for i, (s, who, c) in enumerate(SUBS):
        x, k = 130 + 190 * i, ease((t - t0 - 0.35 * i) / 0.3)
        if k <= 0.05:
            continue
        z = back(k)
        hot = win and i == 1
        fill = c if not win or hot else mix(c, (250, 248, 238), 0.55)
        fr.shadow_rrect(x - 84 * z, 148 - 52 * z, 168 * z, 104 * z, 14, fill, GOLD if hot else WHITE, 6 if hot else 3)
        if z > 0.8:
            fr.text(x, 148, s, font("Black", 28), WHITE)


def slide3(t):
    fr = Frame()
    stage(fr)
    prompt(fr)
    subs(fr, t, 0.4, t > 3.4)
    people(fr, ["Judge"] + ["Answered" if t > 0.6 + 0.35 * i else "..." for i in (1, 0, 2)], judge=None)
    pill(fr, "Who wrote which?", WHITE, 320, 222, window(t, 1.8, 3.4), 15)
    pill(fr, "Sam's favorite!", GOLD, 320, 222, ease((t - 3.6) / 0.3), 17)
    Glide(SAM, (-140, 300), [(3.4, (370, 176))], (-140, 330), 5.0).draw(fr, t)
    fr.caption("The Judge picks a favorite", "The Judge doesn't know who wrote which answer.")
    return fr


def slide4(t):
    fr = Frame()
    stage(fr)
    prompt(fr, "Think outside the bathtub.", 78, 30)
    pill(fr, "Priya wrote it!", NAMES["Priya"], 320, 138, ease((t - 0.6) / 0.3), 20)
    up = t > 1.5
    k = window(t, 1.5, 3.0)
    moved = t > 3.2
    people(fr, [1, 2 if up else 1, 2, 0], badges={1: ("+1", GREEN, k)} if k else None, judge=1 if moved else 0)
    pill(fr, "Priya is the next Judge", GOLD, 320, 196, ease((t - 3.4) / 0.3), 20)
    fr.caption("The favorite scores 1 point", "Then the Judge rotates for the next round.")
    return fr


def slide5(t):
    fr = Frame()
    stage(fr)
    confetti(fr, t, 2.8, h=330)
    for i in range(4):                           # the four letters of the game's banner
        k = ease((t - 0.2 - 0.2 * i) / 0.35)
        card(fr, LETTERS[i], 170 + 100 * i, 120, 84, scale=back(k)) if k > 0.05 else None
    done = t > 1.8
    k = window(t, 1.8, 3.2)
    people(fr, [3, 5 if done else 4, 3, 2], gold=(1,) if t > 2.8 else (), badges={1: ("+1", GREEN, k)} if k and t < 2.8 else None)
    pill(fr, "Priya wins!", GOLD, 320, 214, ease((t - 2.9) / 0.3), 24)
    fr.caption("Most points wins!", "A new card and a new Judge every round.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.4), (slide3, 5.6), (slide4, 5.2), (slide5, 5.0)]
if __name__ == "__main__":
    kit_cli("rolf", SLIDES)
