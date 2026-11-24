#!/usr/bin/env python3
"""Quick Rules carousel for Evil Santa. 6 players: Sam, Priya, Alex, Maya Reindeers, Leo the Elf, Jo is Santa.
5-6 player Charcoal track: elf, elf, peek | fire, strike, last."""
from roles_kit import *

ES = CLOUD + "images/evil_santa/"
XMAS, NIGHT = art(CLOUD + "christmas_wallpaper_vd6chs.jpg", 700), art(CLOUD + "night_gj2zua.jpg", 700)
REIN, ELVES = (78, 193, 208), (216, 50, 50)
DEER, ELF, SANTA = art(ES + "reindeer_role.png"), art(ES + "elf_role.png"), art(CLOUD + "evil_santa_edoijg.webp")
PRES, COAL = art(ES + "present.png"), sq(art(ES + "charcoal.webp"), pad=0.08)
SLEIGH = art(ES + "delivery.png")
TK = {n: art(ES + n + ".png", 120) for n in ("reindeer reindeer_done reindeer_last reindeer_last_done elf elf_done elf_peek elf_peek_done "
                                             "elf_fire elf_fire_done elf_strike elf_strike_done elf_last elf_last_done elf_check elf_delegate").split()}
DK = {n: art(ES + f"deck_{n}.png", 120) for n in (17, 14)}
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
P_TRACK = ["reindeer"] * 4 + ["reindeer_last"]
C_TRACK = ["elf", "elf", "elf_peek", "elf_fire", "elf_strike", "elf_last"]


def tracks(fr, names, n, y, w=52, x0=320, gap=66, split=None, pop=0):
    """A row of delivery tokens, the first n of them delivered."""
    tot = len(names) - 1 + (0.35 if split else 0)
    for i, nm in enumerate(names):
        x = x0 + (i + (0.35 if split and i >= split else 0) - tot / 2) * gap
        z = 1 + (0.3 * math.sin(math.pi * clamp01(pop)) if i == n - 1 else 0)
        fr.paste(TK[nm + "_done"] if i < n else TK[nm], x, y, w * z, center=True)
        if split and i == split:
            for j in range(7):
                fr.rrect(x - gap * 0.675 - 2, y - 30 + j * 9, 4, 5, 2, (255, 120, 110))


def slide1(t):
    """Six players (a small game): Leo the Elf and Jo, who is Santa, see each other."""
    fr = Frame()
    table(fr, NIGHT, h=344, dark=0.3)
    L = layout(WHO, 3, x=70, y=30, w=500, h=250, gap=16)
    up = t > 1.0
    for n in WHO:
        im, col = (SANTA, ELVES) if n == "Jo" else (ELF, ELVES) if n == "Leo" else (DEER, REIN)
        tile(fr, L[n], n, border=col if up else None, icon=im if up else None, ik=ease((t - 1.0) / 0.3), bg=(30, 34, 58))
    pill(fr, "Everyone gets a secret team", WHITE, 320, 318, window(t, 0.2, 2.4), 18)
    if t > 2.5:
        (lx, ly, w, h), (jx, jy, _, _) = L["Leo"], L["Jo"]
        arrow(fr, (lx + 44, ly - 14), (jx - 62, jy - 14), (t - 2.5) / 0.5, GOLD, 6)
        if t > 3.0:
            arrow(fr, (jx - 44, jy + 14), (lx + 62, ly + 14), (t - 3.0) / 0.5, GOLD, 6)
        pill(fr, "6 players: they see each other", ELVES, 320, 318, ease((t - 2.6) / 0.3), 18)
    fr.caption("Reindeers against Elves", "Elves know Santa. With 7 or more, Santa doesn't know them!")
    return fr


V = {"Sam": 1, "Priya": 1, "Alex": 1, "Maya": 0, "Leo": 1, "Jo": 0}


def slide2(t):
    """Sam (Packer) proposes Priya; 4 of 6 accept, a strict majority."""
    fr = Frame()
    table(fr, XMAS, h=344, dark=0.5)
    L = layout(WHO, 6, x=32, y=100, w=576, h=112, gap=8)
    for n in WHO:
        b = GOLD if n == "Sam" else GREEN if n == "Priya" and t > 1.4 else None
        tile(fr, L[n], n, border=b)
        if t > 2.2:
            pill(fr, "Accept" if V[n] else "Reject", GREEN if V[n] else RED, L[n][0], 236, ease((t - 2.2 - 0.12 * WHO.index(n)) / 0.25), 14)
    pill(fr, "Packer", GOLD, L["Sam"][0], 88, ease((t - 0.2) / 0.3), 15)
    pill(fr, "Courier?" if t < 3.6 else "Courier", GREEN, L["Priya"][0], 88, ease((t - 1.4) / 0.3), 15)
    k = ease((t - 3.6) / 0.35)
    if k:
        card(fr, SLEIGH, lerp(760, 250, k), 304, 124, 82)
        pill(fr, "4 of 6: accepted!", GREEN, 430, 304, ease((t - 4.0) / 0.3), 19)
    pill(fr, "Sam picks Priya to deliver", WHITE, 320, 46, ease((t - 0.8) / 0.3), 17)
    Glide(("Sam", CAST["Sam"]), (-140, 340), [(1.4, (L["Priya"][0] + 6, 160))], (-140, 340), 2.1).draw(fr, t)
    fr.caption("The Packer picks a Courier", "Everyone votes. More than half must accept the delivery.")
    return fr


def gift(fr, kind, cx, cy, w=84, **k):
    card(fr, PRES if kind == "P" else COAL, cx, cy, w, w, **k)


def slide3(t):
    """Packer draws Charcoal, Present, Charcoal, discards a Charcoal; Courier delivers the Present. Deck 17 -> 14."""
    fr = Frame()
    table(fr, XMAS, h=344, dark=0.5)
    head(fr, "Sam", 80, 74, 34, border=GOLD)
    head(fr, "Priya", 80, 208, 34, border=GREEN)
    fr.text(128, 64, "Packer", font("Black", 18), GOLD, "lm")
    fr.text(128, 198, "Courier", font("Black", 18), GREEN, "lm")
    fr.paste(DK[17 if t < 0.6 else 14], 566, 74, 54, center=True)
    fr.text(566, 114, "Gift deck", font("Bold", 14), SUBTEXT)
    for i, kd in enumerate("CPC"):
        x = 262 + i * 104
        px, py = fly(t, 0.6 + 0.2 * i, (566, 74), (x, 84), 0.4)
        if t < 0.6 + 0.2 * i:
            continue
        if i == 2 and t > 2.2:                 # discarded
            dx, dy = fly(t, 2.2, (x, 84), (566, 190), 0.5)
            if t < 2.9:
                gift(fr, kd, dx, dy, 84, dim=0.45)
            continue
        if t > 3.0:                            # passed to the Courier
            px, py = fly(t, 3.0 + 0.15 * i, (x, 84), (x, 216), 0.5)
        if i == 0 and t > 4.6:
            dx, dy = fly(t, 4.6, (x, 216), (566, 190), 0.5)
            if t < 5.3:
                gift(fr, kd, dx, dy, 84, dim=0.45)
            continue
        gift(fr, kd, px, py, 84, glow=GOLD if i == 1 and t > 4.6 else None)
    if t > 2.2:
        fr.text(566, 180, "Discards", font("Bold", 14), SUBTEXT)
        fr.text(566, 202, "2 gifts" if t > 5.1 else "1 gift" if t > 2.7 else "", font("Black", 18), WHITE)
    fr.text(128, 88, "discards 1", font("Bold", 15), WHITE if t > 1.6 else SUBTEXT, "lm")
    fr.text(128, 222, "delivers 1", font("Bold", 15), WHITE if t > 3.8 else SUBTEXT, "lm")
    tracks(fr, P_TRACK, 1 if t > 5.4 else 0, 316, 44, 250, 60, pop=(t - 5.4) / 0.4)
    pill(fr, "Present delivered!", REIN, 492, 316, ease((t - 5.5) / 0.3), 17)
    fr.caption("Pass the gifts in secret", "Only the delivered gift is public. Anyone can lie about the rest.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, XMAS, h=344, dark=0.5)
    np, nc = min(5, max(0, int((t - 0.4) / 0.4))), min(6, max(0, int((t - 3.2) / 0.35)))
    for y, im, col, s, names, n, sp in [(34, DEER, REIN, "Reindeers: 5 Presents", P_TRACK, np, None),
                                        (192, ELF, ELVES, "Elves: 6 Charcoals", C_TRACK, nc, 3)]:
        fr.rrect(36, y, 568, 144, 16, (30, 34, 46), outline=col, width=3)
        coin(fr, im, 92, y + 72, 78, col)
        fr.text(370, y + 28, s, font("Black", 21), mix(col, WHITE, 0.4))
        tracks(fr, names, n, y + 88, 56, 370, 68, sp)
    if np == 5:
        pill(fr, "Reindeers win!", GOLD, 370, 178, window(t, 2.4, 3.4), 18)
    pill(fr, "Elves win!", GOLD, 370, 336, ease((t - 5.4) / 0.3), 18)
    fr.caption("Presents or Charcoal?", "Reindeers want Presents. Elves want to deliver Charcoal.")
    return fr


def slide5(t):
    """3 Charcoals are down, so accepting Jo (Santa) as Courier ends the game. 4 of 6 accept."""
    fr = Frame()
    table(fr, XMAS, h=344, dark=0.5)
    tracks(fr, C_TRACK, 3, 64, 54, 320, 74, 3)
    L = layout(WHO, 6, x=32, y=136, w=576, h=112, gap=8)
    W2 = {"Sam": 0, "Priya": 1, "Alex": 1, "Maya": 0, "Leo": 1, "Jo": 1}
    up = t > 3.6
    for n in WHO:
        b = GOLD if n == "Alex" else ELVES if up and n == "Jo" else GREEN if n == "Jo" and t > 0.8 else None
        tile(fr, L[n], "Jo: Santa" if False else n, border=b, icon=SANTA if up and n == "Jo" else None, ik=ease((t - 3.6) / 0.3),
             label="Santa!" if up and n == "Jo" else n)
        if t > 1.6:
            pill(fr, "Accept" if W2[n] else "Reject", GREEN if W2[n] else RED, L[n][0], 270, ease((t - 1.6 - 0.12 * WHO.index(n)) / 0.25), 14)
    pill(fr, "Packer", GOLD, L["Alex"][0], 124, ease((t - 0.2) / 0.3), 14)
    pill(fr, "Courier", GREEN, L["Jo"][0], 124, ease((t - 0.8) / 0.3), 14)
    pill(fr, "Santa is the Courier. Elves win!", ELVES, 320, 322, ease((t - 4.0) / 0.3), 20)
    fr.caption("Beware of Santa!", "After 3 Charcoals, accepting Santa as Courier means Elves win.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, XMAS, h=344, dark=0.5)
    P = [("elf_peek", "Peek at 3 gifts"), ("elf_check", "Find out a player's team"), ("elf_delegate", "Choose the next Packer"), ("elf_fire", "Fire a player")]
    for i, (im, s) in enumerate(P):
        k = ease((t - 0.2 - 0.5 * i) / 0.3)
        x, y = 36 + (i % 2) * 290, 34 + (i // 2) * 118
        if k <= 0.02:
            continue
        hot = i == 3 and t > 2.8
        fr.rrect(x, y, 278, 104, 14, (30, 34, 46), outline=GOLD if hot else ELVES, width=3)
        fr.paste(TK[im], x + 52, y + 52, 72 * k, center=True)
        f = font("Black", 18)
        for j, r in enumerate(wrap(fr, s, f, 128)):
            fr.text(x + 104, y + 52 + (j - (len(wrap(fr, s, f, 128)) - 1) / 2) * 25, r, f, WHITE, "lm")
    k = ease((t - 2.9) / 0.3)
    if k:
        coin(fr, SANTA, 130, 310, 64 * k, GOLD)
        pill(fr, "Fire Santa and the Reindeers win!", REIN, 370, 310, k, 20)
    fr.caption("Charcoal gives the Packer power", "Some Charcoals unlock a one-time ability, used right away.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.8), (slide3, 7.4), (slide4, 6.8), (slide5, 6.2), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("evil_santa", SLIDES)
