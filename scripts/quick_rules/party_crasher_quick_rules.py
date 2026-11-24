#!/usr/bin/env python3
"""Quick Rules carousel for Party Crasher. 5 players, Alex is the Crasher, the party is the Submarine.
Slide 3 (calls it early, right) and slides 4-5 (caught, guesses wrong) are two different ways a round can end."""
from roles_kit import *

PC = CLOUD + "images/zee_games/party_crasher/"
WALL, BAN = art(PC + "wallpaper.png", 700), art(PC + "banner.png")
GUEST, CRASH = art(PC + "guest.png"), art(PC + "crasher.png")
GC, CC = (78, 193, 208), (224, 64, 122)
CREAM, PURPLE = (255, 246, 230), (59, 31, 77)
PARTIES = ["", "Airport", "Casino", "Submarine", "Space station", "Pirate ship", "Circus", "Bank", "Zoo", "Gym", "Theater", "Farm",
           "Courtroom", "Baby shower", "Book club", "Poker night", "Housewarming", "Movie studio", "Cruise ship", "Art museum"]
SUB, SHIP = 3, 18
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]


def menu(fr, x, y, w, h, size=14, marks=None, vote=False):
    """The 4x5 grid: dark host card top left, then the 19 parties."""
    fl = {i: CREAM for i in range(20)}
    fl.update(marks or {})
    fl[0] = PURPLE
    ink = {i: WHITE if i in (marks or {}) else PURPLE for i in range(20)}
    cs = grid(fr, PARTIES, 4, 5, x, y, w, h, gap=6, fills=fl, inks=ink, size=size, glow=set(marks or ()))
    return cs


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.3)
    guest = t < 2.9
    menu(fr, 36, 28, 568, 186, 14, {SUB: CC} if 1.2 < t < 2.9 else None)
    k = ease((t - 0.4) / 0.3) if guest else ease((t - 2.9) / 0.3)
    im, col, a, b = (GUEST, GC, "4 Guests", "This party is: Submarine") if guest else (CRASH, CC, "1 Crasher", "You don't know the party!")
    if k > 0.02:
        fr.rrect(120, 228, 400, 116, 16, CREAM, outline=col, width=4)
        coin(fr, im, 186, 286, 88 * back(k), col)
        fr.text(246, 270, a, font("Black", 23), mix(col, (0, 0, 0), 0.35), "lm")
        fr.text(246, 302, b, font("Bold", 18), PURPLE, "lm")
    fr.caption("Where's the party?", "Guests see it marked in the grid. The Crasher sees nothing.")
    return fr


TALK = [(0.4, "Sam", "Is it loud in here?"), (1.5, "Maya", "It hums a lot."), (2.6, "Priya", "Are you dressed up?"), (3.8, "Alex", "Sure! I wore fancy shoes.")]
X = {n: 92 + 114 * i for i, n in enumerate(WHO)}


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.3)
    L = layout(WHO, 5, x=36, y=204, w=568, h=130, gap=12)
    for n in WHO:
        tile(fr, L[n], n, label="Alex" if n == "Alex" else n)
    card(fr, BAN, 320, 84, 186, 124, r=12)
    timer(fr, timer_str(402 - t), 540, 26)
    for i, (t0, n, s) in enumerate(TALK):
        speech(fr, s, L[n][0], 178, window(t, t0, 2.5 if i < 2 else 9, 0.2), size=15, maxw=70 if n == "Sam" else 86)
    pill(fr, "Hmm...", CC, L["Alex"][0], L["Alex"][1] + 42, ease((t - 4.6) / 0.3), 15)
    fr.caption("Ask each other questions", "Guests prove they belong. The Crasher bluffs and listens.")
    return fr


def slide3(t):
    """The Crasher may click a party at any moment; Alex is right, so +2."""
    fr = Frame()
    table(fr, WALL, h=344, dark=0.3)
    pick, show = t > 1.8, t > 2.8
    cs = menu(fr, 36, 86, 568, 206, 15, {SUB: (60, 170, 100) if show else CC} if pick else None)
    coin(fr, CRASH, 190, 52, 52, CC)
    fr.text(228, 52, "Alex calls it early!", font("Black", 22), WHITE, "lm")
    pill(fr, "Right! The Crasher scores +2", GOLD, 320, 324, ease((t - 3.0) / 0.3), 19)
    Glide(("Alex", CAST["Alex"]), (W + 60, 330), [(1.8, (cs[SUB][0] + 26, cs[SUB][1] + 6))], (W + 60, 340), 2.6).draw(fr, t)
    fr.caption("Crashers can guess any time", "It ends the round at once. A wrong guess gives Guests +1 each.")
    return fr


R = ring(WHO, 320, 186, 220, 112, 270)
VOTES = [(0.8, "Sam", "Alex"), (1.4, "Alex", "Leo"), (2.0, "Maya", "Alex"), (2.8, "Priya", "Alex")]


def slide4(t):
    """3 of 5 votes on Alex is a majority."""
    fr = Frame()
    table(fr, WALL, h=344, dark=0.3)
    for vt, a, b in VOTES:
        (x0, y0), (x1, y1) = R[a], R[b]
        d = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        arrow(fr, (x0 + ux * 46, y0 + uy * 46), (x1 - ux * 60, y1 - uy * 60), (t - vt) / 0.4, CAST[a], 6)
    up = t > 4.0
    for n in WHO:
        head(fr, n, *R[n], 40, border=CC if n == "Alex" and t > 3.2 else None)
    if up:
        coin(fr, CRASH, R["Alex"][0] + 66, R["Alex"][1] + 8, 48 * ease((t - 4.0) / 0.3), CC)
    pill(fr, "3 of 5: caught!", GOLD, 320, 334, ease((t - 3.2) / 0.3), 20)
    fr.caption("Vote for the Crasher", "No majority, or a wrong pick? The Crasher gets away: +2.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, h=344, dark=0.3)
    pick, show = t > 1.6, t > 2.6
    m = {}
    if pick:
        m[SHIP] = (190, 60, 60) if show else CC
    if show:
        m[SUB] = (60, 170, 100)
    cs = menu(fr, 36, 70, 568, 170, 14, m)
    pill(fr, "Alex, which party is this?", WHITE, 320, 44, ease((t - 0.2) / 0.3), 18)
    for i, n in enumerate(WHO):
        x = 84 + 118 * i
        head(fr, n, x, 294, 32)
        if n != "Alex":
            pill(fr, "+1", GOLD, x + 42, 272, ease((t - 3.4 - 0.15 * i) / 0.3), 17)
        elif show:
            pill(fr, "Wrong!", RED, x + 4, 258, ease((t - 2.8) / 0.3), 14)
    Glide(("Alex", CAST["Alex"]), (W + 60, 330), [(1.6, (cs[SHIP][0] + 26, cs[SHIP][1] + 4))], (W + 60, 340), 2.4).draw(fr, t)
    fr.caption("Caught? One last guess", "Name the party and the Crasher still gets +2. Most points wins!")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 6.2), (slide3, 5.4), (slide4, 5.6), (slide5, 5.8)]
if __name__ == "__main__":
    kit_cli("party_crasher", SLIDES)
