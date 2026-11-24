#!/usr/bin/env python3
"""Quick Rules carousel for Spades. Sam + Alex are team One (red), Priya + Maya team Two (blue)."""
from tricks_kit import *

WALL = art(BASE + "red_leaves_wallpaper_xzm0gp.jpg", 700)
BID = lambda n: art(BASE + f"images/spades/{n}.png", 240)
ONE, TWO = (206, 58, 58), (58, 112, 214)
WHO = ["Sam", "Priya", "Alex", "Maya"]
COL = {"Sam": ONE, "Alex": ONE, "Priya": TWO, "Maya": TWO}
SX = seat_x(4)
BIDS = [3, 4, 2, 4]
TEAM_BID = (BIDS[0] + BIDS[2], BIDS[1] + BIDS[3])
WON = [4, 4, 2, 3]
TEAM_WON = (WON[0] + WON[2], WON[1] + WON[3])
assert TEAM_BID == (5, 8) and TEAM_WON == (6, 7) and sum(WON) == 13
T1 = [(0.5, 0, "hearts", "10"), (1.2, 1, "hearts", "K"), (1.9, 2, "hearts", "A"), (2.6, 3, "hearts", "4")]
T2 = [(0.5, 2, "diamonds", "K"), (1.2, 3, "diamonds", "6"), (1.9, 0, "diamonds", "9"), (3.1, 1, "spades", "2")]
assert won_by(T1, "spades") == 2 and won_by(T2, "spades") == 1 and seats_around(T1) and seats_around(T2)


def names(fr, big, small=None, **kw):
    seats(fr, [(w, b, small(b) if small else "") for w, b in zip(WHO, big)], colors=COL, **kw)


def team_bar(fr, left, right, y=24, hot=None):
    for i, (s, c) in enumerate([(left, ONE), (right, TWO)]):
        x = 40 + 290 * i
        fr.rrect(x, y, 270, 42, 21, c, outline=WHITE if hot == i else None, width=3)
        fr.text(x + 135, y + 21, s, fit(fr, s, "Black", 19, 250), WHITE)


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.45)
    n = sum(t >= 0.5 + 0.7 * i for i in range(4))
    names(fr, [""] * 4, active=n if n < 4 else None, h=60)
    for i, b in enumerate(BIDS):
        t0 = 0.5 + 0.7 * i
        if t >= t0:
            x, y = fly(t, t0, (SX[i], 300), (SX[i], 152), 0.45)
            card(fr, BID(b), x, y, 88)
    done = t >= 3.5
    team_bar(fr, "Team One bid: 3 + 2 = 5" if done else "Team One", "Team Two bid: 4 + 4 = 8" if done else "Team Two")
    cap(fr, "Bid how many tricks you'll win", "Partners sit across. Your two bids add up to your team's bid.")
    return fr


def tricks(b):
    return "trick" if b == 1 else "tricks"


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.45)
    trick(fr, t, T1, C, 4, 2, 3.5, w=84, y=110)
    pill(fr, "Hearts were led", WHITE, 320, 214, window(t, 0.9, 3.1), 16)
    pill(fr, "Highest heart wins", GOLD, 320, 214, ease((t - 3.5) / 0.3), 18)
    up = t >= 3.9
    names(fr, [0, 0, int(up), 0], tricks, active=turn(t, T1), gold=(2,) if up else ())
    cap(fr, "Follow suit if you can", "The highest card in the lead suit wins, and the winner leads next.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, dark=0.45)
    trick(fr, t, T2, C, 4, 1, 3.9, w=84, y=110)
    pill(fr, "Priya has no diamonds...", WHITE, 320, 214, window(t, 2.1, 3.6), 16)
    pill(fr, "Spades are broken!", GOLD, 320, 214, ease((t - 3.9) / 0.3), 18)
    up = t >= 4.3
    names(fr, [0, int(up), 1, 0], tricks, active=turn(t, T2), gold=(1,) if up else ())
    cap(fr, "Spades beat everything", "But you can't lead a spade until spades have been broken.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, dark=0.6, h=346)
    for i, (nm, c, bid, won) in enumerate([("Team One", ONE, 5, 6), ("Team Two", TWO, 8, 7)]):
        x, t0 = 40 + 290 * i, 0.4 + 2.4 * i
        made = won >= bid
        fr.rrect(x, 32, 270, 310, 16, (30, 32, 42), outline=c, width=3)
        fr.rrect(x, 32, 270, 46, 16, c)
        fr.text(x + 135, 55, nm, font("Black", 22), WHITE)
        fr.text(x + 40, 110, "Bid", font("Bold", 20), SUBTEXT, "lm")
        fr.text(x + 230, 110, str(bid), font("Black", 28), WHITE, "rm")
        if t > t0:
            fr.text(x + 40, 152, "Tricks won", font("Bold", 20), SUBTEXT, "lm")
            fr.text(x + 230, 152, str(won), font("Black", 28), WHITE, "rm")
        if t > t0 + 0.7:
            fr.rrect(x + 30, 180, 210, 2, 1, (80, 86, 100))
            rows = [("5 bids x 10", "+50"), ("1 extra (a bag)", "+1")] if made else [("Missed the bid!", ""), ("8 bids x 10", "-80")]
            for j, (a, b) in enumerate(rows):
                fr.text(x + 40, 208 + 34 * j, a, font("Bold", 18), SUBTEXT if b else (255, 150, 140), "lm")
                fr.text(x + 230, 208 + 34 * j, b, font("Black", 20), WHITE, "rm")
        pill(fr, "+51" if made else "-80", GREEN if made else RED, x + 135, 300, ease((t - t0 - 1.5) / 0.3), 28)
    cap(fr, "Make your bid to score", "Extra tricks are bags, worth 1 point. Every 10 bags costs you 100!")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.5, h=346)
    card(fr, BID(0), 150, 180, 150, scale=back((t - 0.2) / 0.4), glow=GOLD)
    for j, (a, b, c) in enumerate([("Win 0 tricks", "+100", GREEN), ("Win even 1 trick", "-100", RED)]):
        k = ease((t - 1.2 - 1.2 * j) / 0.3)
        if k > 0:
            y = 78 + 112 * j
            fr.rrect(280, y, 310, 92, 16, (30, 32, 42), outline=c, width=3)
            fr.text(304, y + 46, a, font("Black", 22), WHITE, "lm")
            fr.text(568, y + 46, b, font("Black", 32), c, "rm")
    pill(fr, "A nil bidder's tricks don't help the team bid", WHITE, 360, 312, ease((t - 3.4) / 0.3), 16)
    cap(fr, "Feeling brave? Bid nil", "A bid of 0 is scored on its own, for 100 points either way.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, WALL, dark=0.5, h=346)
    fr.text(320, 48, "The host picks the target", font("Black", 22), WHITE)
    for j, n in enumerate((70, 250, 500)):
        on = n == 250 and t >= 1.2
        x = 130 + 190 * j
        fr.shadow_rrect(x - 75, 72, 150, 60, 14, (60, 66, 84), GOLD if on else (100, 106, 124), 4 if on else 2)
        fr.text(x, 102, str(n), font("Black", 30), GOLD if on else WHITE)
    up = t >= 2.8
    for i, (nm, a, b, c) in enumerate([("Team One", 205, 256, ONE), ("Team Two", 240, 160, TWO)]):
        x, win = 40 + 290 * i, i == 0 and t >= 3.6
        fr.rrect(x, 160, 270, 120, 16, mix((30, 32, 42), c, 0.35), outline=GOLD if win else c, width=4 if win else 3)
        fr.text(x + 135, 186, nm, font("Black", 20), WHITE)
        fr.text(x + 135, 234, str(b if up else a), font("Black", 46), GOLD if win else WHITE)
        pill(fr, f"{b - a:+d}", GREEN if b > a else RED, x + 232, 234, ease((t - 2.8) / 0.3), 17)
        if win:
            crown(fr, x + 236, 186, 30)
    pill(fr, "Team One passed 250 and wins!", GOLD, 320, 314, ease((t - 3.7) / 0.3), 20)
    Glide(("Host", GRAY), (W + 60, 250), [(1.2, (330, 116))], (W + 60, 250), 2.2).draw(fr, t)
    cap(fr, "Reach the target to win", "It also ends if a team falls below the floor. Most points wins.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.4), (slide3, 5.8), (slide4, 6.4), (slide5, 5.4), (slide6, 6.0)]
if __name__ == "__main__":
    kit_cli("spades", SLIDES)
