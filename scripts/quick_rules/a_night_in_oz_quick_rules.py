#!/usr/bin/env python3
"""Quick Rules carousel for A Night in Oz. 6 players, one story across the slides: Sam starts as a Witch,
Dorothy (Priya) sees that, then Glinda (Alex) swaps with Sam. Sam gets executed as Glinda, so the Witches win."""
from roles_kit import *

OZ = CLOUD + "images/a_night_in_oz/"
WALL, NIGHT, CITY = art(OZ + "oz_wallpaper.jpg", 700), art(CLOUD + "v1632600423/night_gj2zua.jpg", 700), art(OZ + "oz_banner.webp", 700)
GOOD, WITCH, WIZ = (78, 193, 208), (216, 50, 50), (144, 238, 144)
R = {n: sq(art(OZ + f), pad=p) for n, f, p in [
    ("Munchkin", "munchkin.jpg", -0.12), ("Dorothy", "dorothy.jpg", .06), ("Glinda", "glinda.jpg", .06), ("Toto", "toto.jpg", .06),
    ("Cowardly Lion", "lion.jpg", .06), ("Scarecrow", "scarecrow.jpg", .03), ("Tin Man", "tin_man.jpg", .03), ("Witch", "witch.png", .06),
    ("Flying Monkey", "flying_monkey.jpg", .06), ("Wizard of Oz", "wizard_of_oz.jpg", .06)]}
COL = {n: GOOD for n in R}
COL.update({"Witch": WITCH, "Flying Monkey": WITCH, "Wizard of Oz": WIZ})
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
NAVY = (34, 40, 78)


def rc(fr, name, cx, cy, w=62, flip=1.0, rot=0):
    """Role card face up, or face down when name is None."""
    if name:
        card(fr, R[name], cx, cy, w, w * 1.25, glow=COL[name], flip=flip, rot=rot)
    else:
        word_card(fr, "?", cx, cy, max(5, w * abs(flip)), w * 1.25, (46, 52, 110), WHITE, size=26, outline=WHITE)


def slide1(t):
    fr = Frame()
    table(fr, CITY, h=344, dark=0.5)
    cols = [("Munchkins", GOOD, ["Munchkin", "Dorothy", "Glinda", "Toto", "Scarecrow", "Tin Man"], "Find a Witch", 0.2),
            ("Witches", WITCH, ["Witch", "Flying Monkey"], "Don't get caught", 1.5),
            ("Wizard of Oz", WIZ, ["Wizard of Oz"], "Get executed!", 2.8)]
    for i, (n, col, rs, g, t0) in enumerate(cols):
        x = 34 + i * 192
        k = ease((t - t0) / 0.3)
        if k <= 0.02:
            continue
        fr.rrect(x, 40, 180, 292, 14, (30, 34, 46), outline=col, width=3)
        pill(fr, n, col, x + 90, 68, k, 19)
        for j, r in enumerate(rs):
            rk = ease((t - t0 - 0.25 - 0.1 * j) / 0.25)
            if len(rs) == 6:
                chip(fr, R[r], None, x + 50 + (j % 2) * 80, 122 + (j // 2) * 64, 52, col, rk)
            elif len(rs) == 2:
                chip(fr, R[r], None, x + 90, 134 + j * 96, 78, col, rk)
            else:
                chip(fr, R[r], None, x + 90, 180, 116, col, rk)
        fr.text(x + 90, 308, g, font("Black", 19), WHITE if i < 2 else mix(WIZ, WHITE, 0.3))
    fr.caption("Find the Witches!", "Everyone gets a secret role. Three more lie in the center.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, NIGHT, h=344, dark=0.35)
    P = [("Dorothy", "Look at a player's role", 36, 30), ("Glinda", "Swap, then look", 328, 30),
         ("Toto", "Swap two other players", 36, 196), ("Cowardly Lion", "Swap with the center, blind", 328, 196)]
    for i, (n, g, x, y) in enumerate(P):
        t0 = 0.2 + 1.5 * i
        k = ease((t - t0) / 0.3)
        if k <= 0.02:
            continue
        fr.rrect(x, y, 276, 150, 14, NAVY, outline=GOOD, width=3)
        coin(fr, R[n], x + 36, y + 34, 46 * k, GOOD)
        fr.text(x + 68, y + 24, n, font("Black", 18), mix(GOOD, WHITE, 0.4), "lm")
        fr.text(x + 68, y + 46, g, fit(fr, g, "Bold", 16, 200), WHITE, "lm")
        a, b, cy = (x + 90, y + 106), (x + 186, y + 106), y + 106
        m = ease((t - t0 - 0.5) / 0.6)
        if i == 0:
            f, front = flip_at(t, t0 + 0.5)
            rc(fr, "Witch" if front else None, x + 138, cy, 54, flip=max(f, 0.05))
        else:
            ya, yb = -14 * math.sin(math.pi * m), 14 * math.sin(math.pi * m)
            f, front = flip_at(t, t0 + 1.2) if i == 1 else (1, False)
            rc(fr, "Witch" if front else None, lerp(b[0], a[0], m), cy + ya, 50, flip=max(f, 0.05))
            rc(fr, None, lerp(a[0], b[0], m), cy + yb, 50)
            l, r = [("", ""), ("Glinda", "Player"), ("Player", "Player"), ("Lion", "Center")][i]
            fr.text(x + 34, cy, l, font("Bold", 13), SUBTEXT)
            fr.text(x + 242, cy, r, font("Bold", 13), SUBTEXT)
    fr.caption("At night, roles act in secret", "Some peek, some swap. The center cards can move too.")
    return fr


def slide3(t):
    """Dorothy looks at Sam (Witch), then Glinda (Alex) swaps with Sam. Glinda learns the new role, Sam doesn't."""
    fr = Frame()
    table(fr, NIGHT, h=344, dark=0.35)
    m = ease((t - 2.2) / 0.9)
    for x, n in [(150, "Sam"), (490, "Alex")]:
        head(fr, n, x, 84, 42, eyes="open" if n == "Alex" and t > 3.6 else "shut")
        if not (n == "Alex" and t > 3.6):
            zzz(fr, x + 52, 70, t)
    up, dn = 46 * math.sin(math.pi * m), -46 * math.sin(math.pi * m)
    rc(fr, "Glinda", lerp(490, 150, m), 222 + up, 96)
    rc(fr, "Witch", lerp(150, 490, m), 222 + dn, 96)
    pill(fr, "Glinda swaps roles with Sam", WHITE, 320, 222, window(t, 0.6, 2.2), 17)
    pill(fr, "Now on the Munchkins' team", GOOD, 150, 312, ease((t - 3.3) / 0.3), 15)
    pill(fr, "Now a Witch!", WITCH, 490, 312, ease((t - 3.3) / 0.3), 15)
    pill(fr, "Sam has no idea!", GOLD, 320, 40, ease((t - 4.4) / 0.3), 19)
    fr.caption("Your role might change", "You win with your final role, even if you don't know it.")
    return fr


SAYS = [(0.4, "Priya", "I'm Dorothy. Sam is a Witch!"), (1.6, "Sam", "No, I'm a Munchkin!"),
        (2.8, "Alex", "I'm Glinda. I swapped with Jo.")]
D = dict(zip(WHO, [(116 + 204 * (i % 3), 136 + 128 * (i // 3)) for i in range(6)]))


def slide4(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.5)
    for n in WHO:
        head(fr, n, *D[n], 40)
    for t0, n, s in SAYS:
        speech(fr, s, D[n][0], 56, ease((t - t0) / 0.3), size=15, maxw=122)
    k = 0
    for i, n in enumerate(["Maya", "Priya", "Leo", "Jo"]):
        if t > 3.7 + 0.35 * i:
            k = i + 1
            pill(fr, "Ready", GREEN, D[n][0] + 66, D[n][1] - 8, ease((t - 3.7 - 0.35 * i) / 0.25), 13)
    if 0 < k:
        pill(fr, f"{k} of 6 ready" + (": time to vote!" if k == 4 else ""), GOLD if k == 4 else WHITE, 320, 336, 1, 15)
    fr.caption("By day, compare stories", "Talk for up to 10 minutes. Anyone can bluff about the night.")
    return fr


VOTES = [(0.5, "Priya", "Sam"), (0.7, "Maya", "Sam"), (1.0, "Sam", "Priya"), (1.2, "Alex", "Sam"), (1.5, "Jo", "Priya"), (1.8, "Leo", "Sam")]


def slide5(t):
    """4 votes on Sam, 2 on Priya. Sam's final role is Glinda; Alex (Witch) survives."""
    fr = Frame()
    table(fr, WALL, h=344, dark=0.5)
    L = layout(WHO, 3, x=50, y=30, w=540, h=270, gap=18)
    fin = {"Sam": "Glinda", "Priya": "Dorothy", "Alex": "Witch", "Maya": "Munchkin", "Leo": "Wizard of Oz", "Jo": "Flying Monkey"}
    for n in WHO:
        up = t > (3.6 if n == "Sam" else 4.6)
        vs = [v for vt, v, x in VOTES if x == n and t >= 2.4]
        tile(fr, L[n], n, "x" if n == "Sam" and t > 3.1 else "open", border=COL[fin[n]] if up else RED if n == "Sam" and t > 3.0 else None,
             votes=vs, icon=R[fin[n]] if up else None, label=f"{n}: {fin[n]}" if up else n, dim=0.25 if n == "Sam" and t > 3.1 else 0)
    for vt, v, _ in VOTES:
        if vt <= t < 2.4:
            pill(fr, "Voted", WHITE, L[v][0] + 46, L[v][1] - 48, ease((t - vt) / 0.25), 12)
    pill(fr, "Most votes: Sam is executed", WHITE, 320, 330, window(t, 2.9, 4.4), 18)
    pill(fr, "Alex was the Witch! Witches win", WITCH, 320, 330, ease((t - 4.8) / 0.3), 18)
    fr.caption("Then vote in private", "Most votes is executed; ties all go. One vote each? Nobody goes.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, CITY, h=344, dark=0.5)
    rows = [("Witch", "A Witch is executed", "Munchkins win", GOOD), ("Munchkin", "No Witch is executed", "Witches win", WITCH),
            ("Wizard of Oz", "The Wizard is executed", "Wizard wins alone", WIZ)]
    for i, (r, a, b, col) in enumerate(rows):
        t0, y = 0.3 + 1.4 * i, 36 + i * 104
        k = ease((t - t0) / 0.3)
        if k <= 0.02:
            continue
        fr.rrect(40, y, 560, 90, 16, (30, 34, 46), outline=col, width=3)
        coin(fr, R[r], 94, y + 45, 66 * k, COL[r])
        fr.text(142, y + 45, a, font("Black", 19), WHITE, "lm")
        arrow(fr, (374, y + 45), (404, y + 45), (t - t0 - 0.3) / 0.3, WHITE, 4)
        pill(fr, b, col, 506, y + 45, ease((t - t0 - 0.5) / 0.3), 17)
    if t > 4.6:
        fr.rrect(37, 241, 566, 96, 18, None, outline=GOLD, width=4)
    fr.caption("Who wins?", "The Wizard's win beats everyone else's. Final roles count!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 7.6), (slide3, 6.4), (slide4, 6.6), (slide5, 7.0), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("a_night_in_oz", SLIDES)
