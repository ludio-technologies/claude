#!/usr/bin/env python3
"""Quick Rules carousel for Venn."""
from PIL import ImageChops

from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
V = BASE + "images/venn/"
WALL = art(BASE + "knowledge_wallpaper_nhn2a5.jpg", 700)
ITEM = {n: art(V + f"Venn-0{i}.png").crop((45, 66, 375, 258)) for n, i in
        [("Sofa", "60"), ("Igloo", "43"), ("Wardrobe", "02"), ("Volcano", "01"), ("Kitten", "45"), ("Easel", "36"), ("Lemon", "46"), ("Moon", "53"), ("Pillow", "55")]}
OK, NO = art(V + "correct.png"), art(V + "incorrect.png")
RT, BT, GT = (216, 50, 50), (78, 193, 208), (80, 200, 120)
SAM, PRIYA_ = ("Sam", (40, 140, 76)), ("Priya", RT)
R = 94
OFF = {"A": (0, -50), "B": (-56, 46), "C": (56, 46)}
REG = {"A": (0, -96), "B": (-96, 72), "C": (96, 72), "AB": (-56, -8), "AC": (56, -8), "BC": (0, 88), "ABC": (0, 14), "NONE": (-128, -112)}
COLS = {(1, 0, 0): (236, 40, 40), (0, 1, 0): (250, 226, 40), (0, 0, 1): (40, 70, 236), (1, 1, 0): (255, 165, 20),
        (1, 0, 1): (136, 30, 150), (0, 1, 1): (24, 140, 50), (1, 1, 1): (24, 24, 28)}


def make_venn():
    """The cheat sheet's diagram, drawn once: 8 regions from 3 circles."""
    w, h = 320, 300
    ms = []
    for k in "ABC":
        m = Image.new("L", (w * SS, h * SS), 0)
        cx, cy = w / 2 + OFF[k][0], h / 2 + OFF[k][1]
        ImageDraw.Draw(m).ellipse([S(cx - R), S(cy - R), S(cx + R), S(cy + R)], fill=255)
        ms.append(m)
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    for key, col in COLS.items():
        mask = Image.new("L", im.size, 255)
        for on, m in zip(key, ms):
            mask = ImageChops.darker(mask, m if on else ImageChops.invert(m))
        im.paste(col + (255,), (0, 0), mask)
    d = ImageDraw.Draw(im)
    for k in "ABC":
        cx, cy = w / 2 + OFF[k][0], h / 2 + OFF[k][1]
        d.ellipse([S(cx - R), S(cy - R), S(cx + R), S(cy + R)], outline=(255, 255, 255, 255), width=S(2))
    return im


VENN = make_venn()


def venn(fr, cx, cy, letters=True):
    fr.im.paste(VENN, (S(cx - 160), S(cy - 150)), VENN)
    if letters:
        for k, (dx, dy) in (("A", (84, -124)), ("B", (-128, 124)), ("C", (128, 124)), ("None", (-128, -142))):
            fr.text(cx + dx, cy + dy, k, font("Black", 18 if len(k) == 1 else 14), WHITE)


def spot(cx, cy, k):
    return cx + REG[k][0], cy + REG[k][1]


def item(fr, n, x, y, w, glow=None, scale=1.0):
    fr.rrect(x - w * scale / 2 - 2, y - w * scale * 0.291 - 2, w * scale + 4, w * scale * 0.582 + 4, 8, glow or WHITE)
    card(fr, ITEM[n], x, y, w, scale=scale, r=6)


CX, CY = 188, 188
HAND = [(418 + 112 * (i % 2), 110 + 82 * (i // 2)) for i in range(4)]


def hand4(fr, names, label):
    fr.rrect(374, 32, 200, 28, 14, RT)
    fr.text(474, 46, label, font("Bold", 16), WHITE)
    for (hx, hy), n in zip(HAND, names):
        if n:
            item(fr, n, hx, hy, 98)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.7)
    venn(fr, 176, 188)
    cats = [("A", "Context", "Most people have it at home", (222, 40, 40), WHITE), ("B", "Word property", "Starts with a vowel or 'y'", (250, 226, 40), INK),
            ("C", "Attribute", "Made of wood", (40, 70, 236), WHITE)]
    for i, (k, n, s, c, ink) in enumerate(cats):
        kk = ease((t - 0.8 - 0.8 * i) / 0.4)
        y = 66 + 84 * i
        fr.rrect(352, y - 34, 252, 70, 12, c if kk > 0 else (54, 50, 46), outline=WHITE, width=2)
        fr.text(478, y - 14, n, font("Bold", 16), ink if kk > 0 else SUBTEXT)
        if kk > 0:
            fr.text(478, y + 14, s, fit(fr, s, "Black", 18, 236), ink)
        else:
            fr.text(478, y + 14, "?", font("Black", 20), SUBTEXT)
    pill(fr, "Only Sam, the Guide, sees these", GT, 478, 324, ease((t - 3.2) / 0.3), 15, ink=INK)
    fr.caption("Three secret categories", "The Guide picks them. The Red and Blue teams work them out.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.7)
    venn(fr, CX, CY)
    move = t > 2.8
    hand4(fr, [None if t > 1.3 else "Sofa", "Igloo", "Wardrobe", "Volcano"], "Red's items")
    if t > 1.3:
        x, y = fly(t, 2.8, HAND[0], spot(CX, CY, "A"), 0.6, 20)
        item(fr, "Sofa", x, y, lerp(98, 72, ease((t - 2.8) / 0.6)), glow=GOLD)
    pill(fr, "Priya is Red's Clicker", RT, 474, 300, 1, 16)
    Glide(PRIYA_, (W + 60, 320), [(1.3, (HAND[0][0] + 20, HAND[0][1] + 16)), (2.7, (CX + 26, CY - 78))], (-140, 330), 4.2).draw(fr, t)
    fr.caption("Pick an item, then pick its spot", "Each team starts with four item cards and takes turns placing them.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.7)
    venn(fr, CX, CY)
    good = t > 1.6
    item(fr, "Sofa", *spot(CX, CY, "A"), 72, glow=GREEN if good else GOLD)
    hand4(fr, [None, "Igloo", "Wardrobe", "Volcano"], "Red's items: 3")
    if good:
        card(fr, OK, 474, 290, 138, scale=back((t - 1.7) / 0.35) if t < 3.2 else max(0.0, 1 - (t - 3.2) / 0.2), r=8)
    pill(fr, "Red plays again!", RT, 474, 290, ease((t - 3.3) / 0.3), 20)
    pill(fr, "At home? Yes. Vowel? No. Wood? No.", GT, 188, 338, ease((t - 2.2) / 0.3), 15, ink=INK)
    Glide(SAM, (-140, 300), [(1.5, (CX + 24, CY - 66))], (-140, 330), 2.9).draw(fr, t)
    fr.caption("Right spot? Go again!", "The Guide clicks the correct spot for every item you place.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.7)
    venn(fr, CX, CY)
    ax, ay = spot(CX, CY, "A")
    item(fr, "Sofa", ax, ay - 10, 72, glow=GREEN)
    x, y = fly(t, 2.2, spot(CX, CY, "NONE"), spot(CX, CY, "B"), 0.7, 0)
    bad = t > 2.0
    item(fr, "Igloo", x, y, 72, glow=RED if bad and t < 3.0 else GREEN if bad else GOLD)
    new = t > 4.0
    hand4(fr, ["Kitten" if new else None, None, "Wardrobe", "Volcano"], "Red's items: 3" if new else "Red's items: 2")
    if bad:
        k = back((t - 2.0) / 0.35) if t < 3.4 else max(0.0, 1 - (t - 3.4) / 0.2)
        card(fr, NO, 474, 290, 138, scale=k, r=8)
    pill(fr, "+1 card", RED, 524, 110, window(t, 4.1, 6.2), 15)
    pill(fr, "Blue's turn", BT, 474, 290, ease((t - 4.6) / 0.3), 20)
    Glide(SAM, (-140, 300), [(2.0, (CX - 70, CY + 96))], (-140, 330), 3.4).draw(fr, t)
    fr.caption("Wrong? Draw another card", "The Guide moves your item to where it belongs. That's a clue!")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.7)
    venn(fr, CX, CY)
    ax, ay = spot(CX, CY, "A")
    item(fr, "Sofa", ax, ay - 10, 72)
    item(fr, "Igloo", *spot(CX, CY, "B"), 72)
    item(fr, "Kitten", CX - 122, CY - 110, 68)
    item(fr, "Easel", CX, CY + 92, 60)
    gone = t > 1.0
    if gone:
        x, y = fly(t, 1.0, (424, 112), spot(CX, CY, "AC"), 0.7, 20)
        item(fr, "Wardrobe", x, y, lerp(98, 72, ease((t - 1.0) / 0.7)), glow=GREEN if t > 2.0 else GOLD)
    win = t > 2.6
    for nm, col, y, n in [("Red", RT, 110, 1 if gone else 2), ("Blue", BT, 262, 3)]:
        ink = WHITE if nm == "Red" else INK
        fr.rrect(362, y - 76, 238, 132, 16, mix(col, (0, 0, 0), 0.55), outline=GOLD if win and nm == "Red" else col, width=4)
        fr.rrect(376, y - 66, 150, 26, 13, col)
        fr.text(451, y - 53, f"{nm}: {n} item{'s' if n > 1 else ''}", font("Black", 16), ink)
        for i in range(3):
            x = 412 + 70 * i
            if nm == "Blue":
                item(fr, ["Lemon", "Moon", "Pillow"][i], x, y + 6, 64)
    if not gone:
        item(fr, "Wardrobe", 424, 112, 98)
    item(fr, "Volcano", 536, 112, 98)
    if win:
        crown(fr, 566, 58, 36)
    pill(fr, "Red wins!", GOLD, 420, 112, ease((t - 2.7) / 0.3), 18)
    confetti(fr, t, 2.8, n=40, h=346)
    fr.caption("First team down to one card wins!", "But if neither team gets there within 50 turns, both teams lose.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 5.0), (slide3, 5.0), (slide4, 6.0), (slide5, 5.0)]
if __name__ == "__main__":
    kit_cli("venn", SLIDES)
