#!/usr/bin/env python3
"""Quick Rules carousel for A Day in Oz: 6 players (Dorothy, Glinda, 2 Witches, Wizard, Munchkin)."""
from roles_kit import *

OZ = CLOUD + "images/a_night_in_oz/"
WALL = art(OZ + "oz_wallpaper.jpg", 700)
GOOD, WITCH, MUNCH, WIZ = (78, 193, 208), (216, 50, 50), (154, 165, 177), (144, 238, 144)
DO, GL = sq(art(OZ + "dorothy.jpg")), sq(art(OZ + "glinda.jpg"))
WI, MU, WZ = sq(art(OZ + "witch.png")), sq(art(OZ + "munchkin.jpg"), pad=-0.12), sq(art(OZ + "wizard_of_oz.jpg"))
ROLE = {"Dorothy": (DO, GOOD), "Glinda": (GL, GOOD), "Witch": (WI, WITCH), "Munchkin": (MU, MUNCH), "Wizard of Oz": (WZ, WIZ)}
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.5)
    rows = [("Dorothy", "Don't get zapped"), ("Glinda", "Keep Dorothy safe"), ("Witch", "Get Dorothy zapped"),
            ("Munchkin", "Don't get zapped"), ("Wizard of Oz", "Get zapped by anyone!")]
    pos = [(36, 44), (328, 44), (36, 136), (328, 136), (182, 228)]
    for i, ((n, g), (x, y)) in enumerate(zip(rows, pos)):
        im, col = ROLE[n]
        goal(fr, im, n, g, x, y, 276, 80, col, (t - 0.25 - 0.6 * i) / 0.35, 58, on=n == "Wizard of Oz" and t > 3.4)
    pill(fr, "Each round you get a secret role", WHITE, 320, 333, ease((t - 3.4) / 0.3), 17)
    fr.caption("Zap Dorothy, or save Dorothy", "Everyone has a secret goal. The Wizard wants to be zapped!")
    return fr


P = dict(zip(WHO, [(320, 310), (104, 284), (104, 128), (320, 92), (536, 128), (536, 284)]))  # clockwise
SPOT = dict(zip(WHO, [(320, 242), (182, 270), (182, 128), (320, 172), (458, 128), (458, 270)]))


def rolecard(fr, name, cx, cy, w=46, k=1.0):
    if name is None:
        word_card(fr, "?", cx, cy, w, w * 1.2, (46, 158, 91), WHITE, size=26, outline=WHITE)
    else:
        card(fr, ROLE[name][0], cx, cy, w, w * 1.2, glow=ROLE[name][1], scale=k)


def slide2(t):
    """Sam's view: dealt Dorothy, passes it left (clockwise), gets the Wizard from Jo, then shuffles with
    both neighbors (Witch, Wizard, Dorothy) and draws the Witch. Matches the roles on slide 4."""
    fr = Frame()
    table(fr, WALL, h=344, dark=0.5)
    sh = 3.2
    trio = ["Jo", "Sam", "Priya"]
    for n in WHO:
        head(fr, n, *P[n], 32, border=GOLD if t > sh - 0.2 and n in trio else None)
    spot = SPOT
    for i, n in enumerate(WHO):
        if t < sh + 0.1:
            x, y = fly(t, 1.7, spot[n], spot[WHO[(i + 1) % 6]], 0.8)
            show = "Dorothy" if n == "Sam" and 0.4 < t < 1.6 else "Wizard of Oz" if n == "Jo" and t > 2.5 else None
            rolecard(fr, show, x, y)
        elif n in trio:
            j = trio.index(n)
            if t < sh + 1.6:
                a = t * 5 + j * 2.094
                tx, ty = 320 + 70 * math.cos(a), 214 + 22 * math.sin(a)
                k = ease((t - sh - 0.1) / 0.4)
                rolecard(fr, None, lerp(spot[n][0], tx, k), lerp(spot[n][1], ty, k))
            else:
                x, y = fly(t, sh + 1.6, (320, 214), spot[n], 0.4)
                rolecard(fr, "Witch" if n == "Sam" and t > sh + 2.1 else None, x, y)
        else:
            rolecard(fr, None, *spot[n])
    pill(fr, "1. See your role", WHITE, 320, 40, window(t, 0.2, 1.6), 18)
    pill(fr, "2. Pass it to your left", WHITE, 320, 40, window(t, 1.6, sh), 18)
    pill(fr, "3. Shuffle with both neighbors", WHITE, 320, 40, ease((t - sh) / 0.3), 18)
    fr.caption("The roles get scrambled", "Only you see your card. The last role you get is yours.")
    return fr


CLAIMS = [(0.6, "Priya", 0), (1.2, "Maya", 2), (1.8, "Jo", 2), (2.4, "Leo", 3), (3.0, "Alex", 1), (3.8, "Sam", 0)]


def slide3(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.5)
    fr.rrect(60, 58, 520, 244, 16, (234, 246, 234), outline=(46, 158, 91), width=4)
    fr.text(320, 86, "Who do you claim to be?", font("Black", 21), (20, 69, 47))
    opts = [("Dorothy", DO), ("Glinda", GL), ("Munchkin", MU), ("No comment", None)]
    for i, (o, im) in enumerate(opts):
        x = 78 + i * 122
        hot = i == 0 and t > 4.2
        fr.rrect(x, 112, 114, 172, 12, WHITE, outline=RED if hot else (46, 158, 91), width=3)
        fr.text(x + 57, 132, o, fit(fr, o, "Black", 17, 104), (20, 69, 47))
        if im:
            fr.paste(im, x + 31, 148, 52, 52)
        else:
            fr.text(x + 57, 174, "...", font("Black", 34), (120, 130, 125))
        for j, (ct, n, c) in enumerate([c for c in CLAIMS if c[2] == i and t >= c[0]]):
            fr.rrect(x + 10, 208 + j * 34, 94, 26, 13, CAST[n])
            fr.text(x + 57, 221 + j * 34, n, font("Bold", 14), WHITE)
    timer(fr, timer_str(172 - t), 540, 22)
    pill(fr, "Two Dorothys? Someone is fibbing!", RED, 320, 330, ease((t - 4.2) / 0.3), 19)
    fr.caption("Talk for three minutes", "Claim a role on the board. Change it any time. You can lie!")
    return fr


L = layout(["Sam", "Alex", "Priya", "Leo", "Maya", "Jo"], 3, x=50, y=30, w=540, h=314, gap=46)
MY = {"Sam": "Witch", "Priya": "Dorothy", "Alex": "Glinda", "Maya": "Witch", "Leo": "Munchkin", "Jo": "Wizard of Oz"}
SHOW = {"Alex": 1.5, "Sam": 2.9, "Maya": 2.9, "Priya": 4.3, "Leo": 5.5, "Jo": 5.5}


def slide4(t):
    """Glinda (Alex) zaps the Witch Sam, so Sam never casts; Maya (Witch) zaps Leo; Dorothy zaps Maya."""
    fr = Frame()
    table(fr, WALL, h=344, dark=0.5)
    for n in WHO:
        im, col = ROLE[MY[n]]
        up = t >= SHOW[n]
        tile(fr, L[n], MY[n] if up else n, border=col if up else None, icon=im if up else None,
             ik=ease((t - SHOW[n]) / 0.3), dim=0.45 if n == "Sam" and t > 2.2 else 0, col=CAST[n],
             label=f"{n}: {MY[n]}" if up else n)
    (ax, ay, w, h), (sx, sy, _, _) = L["Alex"], L["Sam"]
    (mx, my, _, _), (lx, ly, _, _), (px, py, _, _) = L["Maya"], L["Leo"], L["Priya"]
    arrow(fr, (ax - 50, ay + 10), (sx + 74, sy + 10), (t - 1.8) / 0.4, GOOD, 6)
    arrow(fr, (mx - 46, my + 8), (lx + 74, ly + 8), (t - 3.2) / 0.4, WITCH, 6)
    arrow(fr, (px - 46, py + 40), (mx + 78, my - 14), (t - 4.6) / 0.4, GOOD, 6)
    pill(fr, "Magic lost!", INK, sx, sy + 26, ease((t - 2.2) / 0.3), 17)
    s = ["3", "2", "1", "ZAP!"]
    if t < 1.4:
        pill(fr, s[min(3, int(t / 0.35))], GOLD, 320, 187, 1, 23)
    pill(fr, "Dorothy is safe!", GOLD, 320, 187, ease((t - 5.9) / 0.3), 21)
    fr.caption("3, 2, 1, ZAP!", "Glinda's magic lands first. Zapped by Glinda? You can't cast.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.5)
    cols = [("Dorothy is safe", GOOD, [("Dorothy", "+2"), ("Glinda", "+2")], 0.3),
            ("Dorothy is zapped", WITCH, [("Witch", "+2")], 1.8),
            ("Wizard is zapped", WIZ, [("Wizard of Oz", "+2")], 3.2)]
    for i, (h, col, rs, t0) in enumerate(cols):
        x = 34 + i * 192
        k = ease((t - t0) / 0.35)
        if k <= 0.02:
            continue
        fr.rrect(x, 34, 180, 232, 14, (30, 34, 46), outline=col, width=3)
        fr.text(x + 90, 58, h, fit(fr, h, "Black", 18, 166), mix(col, WHITE, 0.4))
        for j, (n, p) in enumerate(rs):
            lab = {"Glinda": "Every Glinda", "Witch": "Every Witch"}.get(n, n)
            if len(rs) == 2:
                cy = 116 + j * 94
                coin(fr, ROLE[n][0], x + 52, cy, 56 * k, col)
                pill(fr, p, GOLD, x + 126, cy, ease((t - t0 - 0.4) / 0.3), 22)
                fr.text(x + 90, cy + 42, lab, font("Bold", 15), WHITE)
            else:
                coin(fr, ROLE[n][0], x + 90, 138, 96 * k, col)
                fr.text(x + 90, 203, lab, font("Bold", 16), WHITE)
                pill(fr, p, GOLD, x + 90, 236, ease((t - t0 - 0.4) / 0.3), 22)
    pill(fr, "Nobody else scores!", WIZ, 34 + 2 * 192 + 90, 290, ease((t - 4.0) / 0.3), 15, ink=INK)
    k = ease((t - 4.7) / 0.3)
    if k > 0.02:
        coin(fr, MU, 66, 312, 48 * k, MUNCH)
        fr.text(102, 312, "Munchkin nobody zapped: +1", font("Black", 18), WHITE, "lm")
    fr.caption("Who scores?", "The Wizard's win beats everyone's. Most points overall wins!")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 6.6), (slide3, 6.0), (slide4, 7.6), (slide5, 6.6)]
if __name__ == "__main__":
    kit_cli("a_day_in_oz", SLIDES)
