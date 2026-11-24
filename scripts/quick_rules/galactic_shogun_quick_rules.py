#!/usr/bin/env python3
"""Quick Rules carousel for Galactic Shogun. One 5-player game (cards per the in-game cheatsheet):
Sam = Ninja, Priya = Shogun, Alex = Ninja, Maya = Ascendant, Leo = Protectorate."""
from tricks_kit import *

G = BASE + "images/galactic_shogun/"
PLAY = {k: art(G + f + ".png", 300) for k, f in (("ouat", "OUAT"), ("katana", "Katana"), ("holo", "Hologram"), ("swap", "Body_Swap"),
                                                ("xray", "X-ray_Vision"), ("thieves", "Planet_of_Thieves"), ("back", "Back_1"))}
ROLE = {k: art(G + f + "_Role.png", 300) for k, f in (("shogun", "Shogun"), ("asc", "Ascendant"), ("prot", "Protectorate"), ("ninja", "Ninja"))}
RC = {k: art(G + f + ".png", 300) for k, f in (("shogun", "Galactic_Shogun"), ("ninja", "Ninja"), ("asc", "Ascendant"), ("prot", "Star_Protectorate"))}
WALL = art(BASE + "space_wallpaper_azttkb.jpg", 700)
REDC, TEAL, LIME = (216, 50, 50), (78, 193, 208), (50, 205, 50)
KATANA = "Laser Katana of Judgement"
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]
PX = seat_x(5)


def edge_card(fr, im, x, y, w, scale=1.0, flip=1.0, glow=None, dim=0.0):
    card(fr, im, x, y, w, scale=scale, flip=flip, glow=glow, dim=dim)
    ww, h = w * scale * abs(flip), w * scale * im.height / im.width
    if not glow and ww > 4:
        fr.rrect(x - ww / 2, y - h / 2, ww, h, 6, None, outline=(120, 124, 138), width=2)


def figure(fr, key, cx, cy, h, scale=1.0):
    im = ROLE[key]
    w = min(h * im.width / im.height, 118)
    fr.paste(im, cx, cy, w, w * im.height / im.width, scale=scale, center=True)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.35)
    rows = [("shogun", REDC, "Galactic Shogun", ["Survive until every", "card is played"]),
            ("prot", REDC, "Star Protectorate", ["Help the Shogun", "win"]),
            ("ninja", TEAL, "Space Ninja", ["Reveal the", "Shogun"]),
            ("asc", LIME, "Ascendant", ["Get revealed", "yourself"])]
    for i, (k, col, name, goal) in enumerate(rows):
        kk = ease((t - 0.3 - 0.7 * i) / 0.35)
        if kk <= 0:
            continue
        x = 32 + 145 * i
        fr.rrect(x, 28, 139, 318, 12, mix((20, 22, 34), col, 0.22), outline=col, width=3)
        figure(fr, k, x + 69.5, 132, 180, scale=back(kk))
        fr.text(x + 69.5, 250, name, fit(fr, name, "Black", 18, 128), mix(col, WHITE, 0.35))
        for j, ln in enumerate(goal):
            fr.text(x + 69.5, 284 + 24 * j, ln, fit(fr, ln, "Bold", 16, 130), WHITE)
    cap(fr, "Everyone has a secret role", "There is one Shogun. Your role decides how you win.")
    return fr


P2 = [(0.7, 0, "ouat"), (1.7, 1, "xray"), (2.7, 2, "swap"), (3.7, 3, "thieves"), (4.7, 4, "xray")]
LABEL = {"ouat": "Once Upon a Time", "xray": "X-ray Vision", "swap": "Body Swap", "thieves": "Planet of Thieves"}


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.3)
    seats(fr, [(w, "3 cards" if t > P2[i][0] + 0.2 else "4 cards") for i, w in enumerate(WHO)], active=turn(t, P2), h=76)
    for pt, i, k in P2:
        if t >= pt:
            x, y = fly(t, pt, (PX[i], 290), (PX[i], 118), 0.45)
            edge_card(fr, PLAY[k], x, y, 98)
        if t > pt + 0.5:
            fr.text(PX[i], 216, LABEL[k], fit(fr, LABEL[k], "Bold", 14, 114), WHITE)
    pill(fr, "Sam goes first", GOLD, PX[0] + 20, 32, window(t, 1.0, 2.2), 14)
    cap(fr, "Play a card, do what it says", "Everyone starts with 4. Once Upon a Time goes first.")
    return fr


def slide3(t):
    """Alex (Ninja) plays Body Swap on Maya (Ascendant)."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.3)
    edge_card(fr, PLAY["swap"], 320, 146, 118, scale=back((t - 0.1) / 0.4))
    k = ease((t - 3.0) / 0.9)
    for nm, key, x0, x1, arc in (("Alex", "ninja", 130, 510, 0), ("Maya", "asc", 510, 130, 0)):
        x = lerp(x0, x1, k)
        yy = 172
        edge_card(fr, PLAY["back"] if 2.6 < t < 4.0 else RC[key], x, yy, 122)
    for nm, x in (("Alex", 130), ("Maya", 510)):
        col = NAMES[nm]
        fr.rrect(x - 40, 24, 80, 26, 13, col)
        fr.text(x, 37, nm, font("Bold", 16), WHITE)
    if t < 3.0:
        speech(fr, "Swap roles with Maya? Yes.", 320, 304, ease((t - 1.2) / 0.3), tail=None, maxw=260, size=19)
    pill(fr, "Now the Ascendant", LIME, 130, 304, ease((t - 4.1) / 0.3), 17, ink=INK)
    pill(fr, "Now a Space Ninja", TEAL, 510, 304, ease((t - 4.7) / 0.3), 17, ink=INK)
    cap(fr, "Your role can change!", "Body Swap lets you trade roles without knowing theirs.")
    return fr


def katana_top(fr, t, holo=False):
    kx, ky = fly(t, 0.5, (PX[0], 280), (150, 124), 0.5)
    if t >= 0.5:
        edge_card(fr, PLAY["katana"], kx, ky, 108)
    if t > 1.2:
        kk = ease((t - 1.2) / 0.5)
        fr.d.line([(S(228), S(128)), (S(lerp(228, 396, kk)), S(128))], fill=(255, 90, 90), width=S(5))
        if kk >= 1:
            fr.d.polygon([(S(392), S(114)), (S(392), S(142)), (S(416), S(128))], fill=(255, 90, 90))


def slide4(t):
    fr = Frame()
    table(fr, WALL, dark=0.3)
    won = t > 3.6
    confetti(fr, t, 3.6, h=230)
    seats(fr, [(w, "wins!" if won and i in (0, 3) else "") for i, w in enumerate(WHO)], active=None if won else 0,
          gold=(0, 3) if won else (), h=76)
    q, front = flip_at(t, 2.3)
    edge_card(fr, RC["shogun"] if front else PLAY["back"], 490, 124, 108, flip=q, glow=REDC if t > 2.8 else None)
    katana_top(fr, t)
    pill(fr, "Priya", NAMES["Priya"], 490, 32, 1, 14, ink=WHITE)
    pill(fr, "It's the Shogun! Ninjas win", TEAL, 320, 222, ease((t - 3.2) / 0.3), 19, ink=INK)
    cap(fr, KATANA, "The Shogun or Ascendant must reveal if it targets them.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.3)
    seats(fr, [(w, "") for w in WHO], active=0, h=76)
    edge_card(fr, PLAY["back"], 450, 124, 106)
    q, front = flip_at(t, 2.2)
    edge_card(fr, PLAY["holo"], 562, 124, 96, scale=back((t - 1.8) / 0.4), glow=BLUE if t > 2.4 else None)
    kx, ky = fly(t, 0.5, (PX[0], 280), (130, 124), 0.5)
    if t >= 0.5:
        edge_card(fr, PLAY["katana"], kx, ky, 106)
    if t > 1.2:
        kk = ease((t - 1.2) / 0.5)
        c = (255, 90, 90) if t < 2.6 else (110, 112, 124)
        fr.d.line([(S(204), S(128)), (S(lerp(204, 356, kk)), S(128))], fill=c, width=S(5))
        if kk >= 1:
            fr.d.polygon([(S(352), S(114)), (S(352), S(142)), (S(376), S(128))], fill=c)
    pill(fr, "Priya is the Shogun", NAMES["Priya"], 450, 32, 1, 14, ink=WHITE)
    pill(fr, "Priya says nothing. The game goes on!", WHITE, 320, 222, ease((t - 3.0) / 0.3), 18)
    cap(fr, "Holograms hide the Shogun", "While it's in your hand, the Katana can't make you reveal.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.4)
    cols = [(TEAL, "Katana reveals", "the Shogun", ["ninja"], "Ninjas win"),
            (LIME, "Katana reveals", "the Ascendant", ["asc"], "Ascendant wins alone"),
            (REDC, "Every card", "gets played", ["shogun", "prot"], "Shogun side wins")]
    for i, (c, a, b, figs, w) in enumerate(cols):
        kk = ease((t - 0.3 - 1.2 * i) / 0.35)
        if kk <= 0:
            continue
        x = 34 + 193 * i
        fr.rrect(x, 30, 186, 314, 12, mix((20, 22, 34), c, 0.2), outline=c, width=3)
        fr.text(x + 93, 60, a, font("Black", 18), WHITE)
        fr.text(x + 93, 84, b, font("Black", 18), WHITE)
        for j, f in enumerate(figs):
            figure(fr, f, x + 93 + (j - (len(figs) - 1) / 2) * 84, 190, 170 if len(figs) == 1 else 116, scale=back(kk))
        pill(fr, w, c, x + 93, 310, ease((t - 0.7 - 1.2 * i) / 0.3), 15, ink=WHITE if c == REDC else INK)
    cap(fr, "Three ways it ends", "Star Protectorates win with the Shogun.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 6.0), (slide3, 5.6), (slide4, 5.6), (slide5, 5.2), (slide6, 5.4)]
if __name__ == "__main__":
    kit_cli("galactic_shogun", SLIDES)
