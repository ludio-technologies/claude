#!/usr/bin/env python3
"""Quick Rules carousel for Mafia Shootout: 6 players, 2 Mafia (Leo, Jo)."""
from mafia_kit import *

U = "https://res.cloudinary.com/liars-club/image/upload/"
CITY = art(U + "images/mafia_shootout/banner.png", 700)
HAT, STAR = art(U + "images/mafia_shootout/mafia.png"), art(U + "images/mafia_shootout/townsperson.png")
CHECK, BUFF, VOTE, SHOOT = (74, 140, 205), (60, 165, 105), (208, 160, 40), (205, 60, 60)
ALL = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
DARK = (40, 42, 52)


def glyph(name):
    """The game's own action icon, in white."""
    im = art(U + f"icons/{name}.svg", 200)
    w = Image.new("RGBA", im.size, WHITE + (0,))
    w.putalpha(im.getchannel("A"))
    return w


ACT = [("Check", CHECK, glyph("magnifying"), "-5 HP", "Learn a side"), ("Buff", BUFF, glyph("heart"), "-1 HP", "Give +2 HP"),
       ("Vote", VOTE, glyph("dislike"), "-1 HP", "Deal 2 damage"), ("Shoot", SHOOT, glyph("fire"), "Free", "Deal 4 damage")]


def icon(fr, i, cx, cy, d):
    if d < 8:
        return
    fr.ellipse(cx, cy, d / 2, d / 2, ACT[i][1])
    fr.paste(ACT[i][2], cx, cy, d * 0.56, center=True)


def hp(fr, cx, cy, w, v, show=True):
    """10-step HP bar."""
    fr.rrect(cx - w / 2, cy - 9, w, 18, 9, (16, 18, 24))
    if show:
        c = GREEN if v > 5 else GOLD if v > 2 else RED
        if v > 0.2:
            fr.rrect(cx - w / 2 + 2, cy - 7, max(12, (w - 4) * v / 10), 14, 7, c)
        fr.text(cx + (0.22 if v <= 5 else -0.12) * w, cy, f"{round(v)} HP", font("Black", 13), WHITE if v <= 5 else INK)
    else:
        fr.text(cx, cy, "? HP", font("Black", 13), (150, 156, 168))


def slide1(t):
    fr = Frame()
    board(fr, CITY, 0.5)
    L = layout(ALL, 6, 34, 30, 572, 130, 8)
    for i, n in enumerate(ALL):
        m = n in ("Leo", "Jo")
        x, y, w, h = L[n]
        seen = t > 1.6
        tile(fr, L[n], n, border=(EVIL if m else TOWN) if seen else None, bg=DARK)
        hp(fr, x, 184, w, 10, n == "Sam")
        if seen:
            coin(fr, HAT if m else STAR, x, 238, 66 * back(ease((t - 1.6 - 0.08 * i) / 0.3)))
        else:
            fr.ellipse(x, 238, 33, 33, (70, 76, 92))
            fr.text(x, 238, "?", font("Black", 30), WHITE)
    pill(fr, "Everyone starts with 10 HP", WHITE, 320, 318, window(t, 0.2, 1.6), 20)
    pill(fr, "About a third are secretly Mafia", EVIL, 320, 318, window(t, 2.2, 3.7), 20)
    pill(fr, "You only see your own HP", WHITE, 320, 318, ease((t - 3.7) / 0.3), 20)
    fr.caption("Mafia vs. Town, no day or night", "Only the Mafia know each other. At 0 HP, you're out.")
    return fr


def slide2(t):
    """Four actions and their prices."""
    fr = Frame()
    board(fr, CITY, 0.6)
    on = min(3, int(t / 1.3))
    for i, (name, col, _, cost, what) in enumerate(ACT):
        cx, act = 92 + i * 152, i == on and t < 5.2
        dy = -6 if act else 0
        fr.rrect(cx - 68, 34 + dy, 136, 300, 14, mix(col, (20, 22, 30), 0.7), outline=WHITE if act else col, width=3)
        icon(fr, i, cx, 100 + dy, 84 + (6 * math.sin(t * 6) if act else 0))
        fr.text(cx, 170 + dy, name, font("Black", 27), WHITE)
        pill(fr, cost, (60, 66, 84) if i < 3 else WHITE, cx, 214 + dy, 1, 18)
        fr.text(cx, 264 + dy, what, font("Bold", 18), WHITE)
        if i > 1:
            fr.text(cx, 298 + dy, ("", "", "Public!", "Mafia only")[i], font("Black", 17), mix(col, WHITE, 0.5))
        elif i == 0:
            fr.text(cx, 298 + dy, "in private", font("Bold", 16), SUBTEXT)
        else:
            fr.text(cx, 298 + dy, "to someone else", font("Bold", 16), SUBTEXT)
    fr.caption("Spend HP to act", "You can't spend HP you don't have, and 10 HP is the most.")
    return fr


def slide3(t):
    """One window: Sam (Town) picks Vote, then a target."""
    fr = Frame()
    board(fr, CITY, 0.6)
    if t < 2.8:
        opts = ["Check  -5", "Buff  -1", "Vote  -1"]
        vote(fr, "What will you do this turn? (or wait)", opts, picked=2 if t > 1.7 else None, x=110, y=76, w=420,
             colors={0: mix(CHECK, INK, 0.3), 1: mix(BUFF, INK, 0.3), 2: mix(VOTE, INK, 0.3)})
        Glide(SAM, (-140, 300), [(1.7, vote_row(110, 76, 420, 2))]).draw(fr, t)
    else:
        L = layout(["Priya", "Alex", "Maya", "Leo", "Jo"], 5, 40, 120, 560, 130)
        for n in L:
            tile(fr, L[n], n, bg=DARK, border=GOLD if n == "Leo" and t > 4.2 else None)
        pill(fr, "Choose your target", WHITE, 320, 70, 1, 20)
        pill(fr, "Sam voted against Leo", VOTE, 320, 300, ease((t - 4.5) / 0.3), 20)
        x, y, w, h = L["Leo"]
        Glide(SAM, (-140, 300), [(4.2, (x + 10, y + 20))], (-140, 330), 5.6).draw(fr, t)
    fr.caption("Every few seconds, make a move", "Everyone picks at the same time. Pick nothing and you just wait.")
    return fr


# start HP, then changes: Sam votes Leo, Leo shoots Alex, Maya buffs Alex; Priya and Jo wait
START = dict(Sam=9, Priya=10, Alex=6, Maya=8, Leo=7, Jo=9)
COST, HIT = dict(Sam=1, Maya=1), dict(Leo=(2, "-2"), Alex=(2, "-4 +2"))


def slide4(t):
    fr = Frame()
    board(fr, CITY, 0.55)
    L = layout(ALL, 3, 120, 32, 400, 274, 26)
    for n in ALL:
        x, y, w, h = L[n]
        m = n == "Leo"
        v = START[n] - COST.get(n, 0) * ease((t - 0.8) / 0.3) - HIT.get(n, (0, ""))[0] * ease((t - 3.0) / 0.4)
        tile(fr, L[n], n, bg=DARK, border=EVIL if m else None)
        hp(fr, x, y + h / 2 - 36, w - 16, v)
        if n in HIT:
            pill(fr, HIT[n][1], RED, x, y - h / 2 - 2, ease((t - 3.0) / 0.3), 16)
        if n in COST:
            pill(fr, "-1", RED, x, y - h / 2 - 2, window(t, 0.8, 3.0), 15)
    for i, (a, n, t0) in enumerate(((2, "Sam", 0.8), (1, "Maya", 1.3), (3, "Leo", 1.8))):
        x, y, w, h = L[n]
        icon(fr, a, x - w / 2 + 4, y - 22, 44 * back(ease((t - t0) / 0.3)))
        tx, ty = {"Sam": ("Leo"), "Maya": ("Alex"), "Leo": ("Alex")}[n], 0
        k = (t - 2.4) / 0.5
        if 0 < k < 1:
            X, Y = L[tx][0], L[tx][1]
            px, py = fly(t, 2.4, (x - w / 2 + 4, y - 22), (X, Y - 10), 0.5, arc=14)
            icon(fr, a, px, py, 38)
    if t > 3.6:
        pill(fr, "Alex: shot for 4, buffed for 2", WHITE, 320, 334, ease((t - 3.6) / 0.3), 17)
    elif t > 0.8:
        pill(fr, "Vote, Buff and Shoot land together", WHITE, 320, 334, ease((t - 0.8) / 0.3), 17)
    fr.caption("Everything lands at once", "Even if you're taken out, your own move still happens.")
    return fr


def slide5(t):
    """Cooldowns in action windows: Vote 3, Buff 9, Shoot 15, Check 25."""
    fr = Frame()
    board(fr, CITY, 0.65)
    turn = min(25, max(0, int((t - 0.8) * 7)))
    for r, (i, cd) in enumerate(((2, 3), (1, 9), (3, 15), (0, 25))):
        y = 62 + r * 76
        icon(fr, i, 70, y, 54)
        fr.text(110, y, ACT[i][0], font("Black", 22), WHITE, "lm")
        left = max(0, cd - turn)
        x0, bw = 200, 14
        for c in range(cd):
            fr.rrect(x0 + c * bw, y - 13, bw - 3, 26, 4, mix(ACT[i][1], (20, 22, 30), 0.75) if c < turn else ACT[i][1])
        if left:
            fr.text(x0 + cd * bw + 12, y, str(left), font("Black", 20), WHITE, "lm")
        else:
            pill(fr, "Ready", GREEN, min(x0 + cd * bw + 48, 566), y, 1, 15)
    fr.caption("Every action has a cooldown", "Usable again this many turns later. The others stay open.")
    return fr


def slide6(t):
    fr = Frame()
    board(fr, CITY, 0.6)
    confetti(fr, t, 2.0)
    for i, (head, col, im, txt, names) in enumerate((("Town wins", TOWN, STAR, "Every Mafia is eliminated", ["Leo", "Jo"]),
                                                     ("Mafia wins", EVIL, HAT, "Every Townsperson is eliminated", ["Sam", "Priya", "Alex", "Maya"]))):
        x0 = 34 + i * 292
        fr.rrect(x0, 28, 280, 316, 16, mix(col, (20, 22, 30), 0.68), outline=col, width=3)
        coin(fr, im, x0 + 140, 92, 92 * back(ease((t - 0.2 - i) / 0.4)))
        pill(fr, head, col, x0 + 140, 168, ease((t - 0.4 - i) / 0.3), 22)
        L = layout(names, 4, x0 + 12, 200, 256, 84, 6)
        for n in names:
            out = t > 1.0 + i
            tile(fr, L[n], n, "x" if out else "open", dim=0.45 if out else 0, bg=DARK)
        fr.text(x0 + 140, 316, txt, fit(fr, txt, "Bold", 19, 262), WHITE)
    fr.caption("Last team standing wins", "If the last Mafia and last Townsperson fall together, Town wins.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.6), (slide3, 5.8), (slide4, 5.4), (slide5, 5.8), (slide6, 5.4)]
if __name__ == "__main__":
    kit_cli("mafia_shootout", SLIDES)
