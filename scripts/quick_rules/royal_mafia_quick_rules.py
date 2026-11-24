#!/usr/bin/env python3
"""Quick Rules carousel for Royal Mafia: 8 players, Night 0 bids, Day 1, Night 1.
Jo is Dictator, Leo (Not Mafia) is executed, Nia is Mafia, Alex the Bodyguard, Kai the Warlock."""
from mafia_kit import *

U = "https://res.cloudinary.com/liars-club/image/upload/images/"
ICON = lambda n: art(U + f"mafia_royal/icon_{n}.png")
NIGHT, DAY, END = (art(U + f"mafia_hungarian/background_{n}.png", 700) for n in ("night", "day", "end"))
STAND = art(U + "mafia_hungarian/nominations.png", 700)
BANNER = art(U + "mafia_royal/banner_16x9.png", 700)
WARL, LOVE = (150, 70, 190), (255, 160, 190)
ALL = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo", "Kai", "Nia"]
BID = dict(zip(ALL, (9, 4, 7, 3, 6, 14, 2, 1)))
CASH = {n: 30 - (b if n == "Jo" else (b + 1) // 2) for n, b in BID.items()}
DARK = (30, 36, 52)


def deep(c):
    return mix(c, (14, 14, 20), 0.35)


def slide1(t):
    """Four teams around the game's crest."""
    fr = Frame()
    board(fr, BANNER, 0.15)
    for i, (x, y, ic, name, col) in enumerate(((100, 96, "townsperson", "Town", TOWN), (540, 96, "regular_mafia", "Mafia", EVIL),
                                               (100, 254, "warlock", "Warlock", WARL), (540, 254, "cupid", "Lovers", LOVE))):
        k = ease((t - 0.3 - 0.6 * i) / 0.4)
        if k > 0.05:
            coin(fr, ICON(ic), x, y - 10, 96 * back(k) + 4 * math.sin(3 * t + i) * k, deep(col))
            pill(fr, name, col, x, y + 54, k, 18)
    fr.caption("Up to four teams at court", "Your role is secret. The Mafia mostly know each other.")
    return fr


def slide2(t):
    """Bids as bars: top bid pays in full, the rest half rounded up."""
    fr = Frame()
    board(fr, NIGHT, 0.5)
    grow, paid = ease((t - 0.9) / 0.8), t > 3.1
    for i, n in enumerate(sorted(ALL, key=lambda a: -BID[a])):
        y, top = 44 + i * 41, n == "Jo"
        fr.ellipse(54, y, 17, 17, CAST[n])
        fr.text(80, y, n, font("Bold", 18), WHITE, "lm")
        b = BID[n] if not paid else lerp(BID[n], 30 - CASH[n], ease((t - 3.1) / 0.4))
        fr.rrect(140, y - 13, 18 + b * 20 * grow, 26, 8, GOLD if top else (120, 132, 160))
        if grow > 0.95:
            lab = f"pays ${30 - CASH[n]}" if paid else f"${BID[n]}"
            fr.text(168 + b * 20, y, lab, font("Black", 17), GOLD if top else WHITE, "lm")
        fr.text(596, y, f"${CASH[n] if paid else 30}", font("Black", 19), WHITE, "rm")
        if top and t > 2.0:
            crown(fr, 54, y - 21, 24)
    pill(fr, "Dictator!", WHITE, 290, 44, window(t, 2.0, 3.1), 17)
    fr.caption("Bid to be the Dictator", "The top bidder gets an extra 0.5 votes. Everyone else pays half.")
    return fr


SPOT = [("Sam", 169, 145, "2"), ("Leo", 282, 265, "3.5"), ("Kai", 498, 276, "2")]


def slide3(t):
    """Nominated 3.5 / 2 / 2 (one stray vote for Maya). Executed 5.5 / 2 / 1."""
    fr = Frame()
    board(fr, STAND, 0.15)
    out = t > 4.4
    vote2 = {"Sam": "2", "Leo": "5.5", "Kai": "1"}
    for i, (n, x, top, v) in enumerate(SPOT):
        k = ease((t - 0.2 - 0.15 * i) / 0.4)
        dead = out and n == "Leo"
        drop = -120 * (1 - k)
        face(fr, x, top - 62 + drop, 32, mix(CAST[n], (40, 40, 46), 0.6) if dead else CAST[n], "x" if dead else "open")
        pill(fr, n, CAST[n], x, top + 22, k, 16)
        if 2.8 > t:
            pill(fr, f"{v} votes", WHITE, x, top - 116, ease((t - 0.9) / 0.3), 15)
        if t >= 3.2:
            pill(fr, f"{vote2[n]} vote" + ("s" if vote2[n] != "1" else ""), RED if n == "Leo" else WHITE, x, top - 116, ease((t - 3.2) / 0.3), 16)
    pill(fr, "1. Nominate", (60, 66, 84), 520, 44, 1 if t < 2.9 else 0, 20)
    if t >= 2.9:
        pill(fr, "2. Execute", RED, 520, 44, ease((t - 2.9) / 0.3), 20)
    pill(fr, "Leo was Not Mafia!", TOWN, 480, 110, ease((t - 4.6) / 0.3), 20)
    fr.caption("Put suspects on the stand", "Nominate in secret, hear each defense, then vote to execute.")
    return fr


def slide4(t):
    """The Warlock predicted Leo at night: 1 of 2 points."""
    fr = Frame()
    night = t < 2.2
    board(fr, NIGHT if night else DAY, 0.3 if night else 0.4)
    coin(fr, ICON("warlock"), 130, 150, 130, deep(WARL))
    pill(fr, "Warlock", WARL, 130, 236, 1, 18)
    if night:
        speech(fr, "I predict Leo", 350, 84, ease((t - 0.5) / 0.3), tail=None, size=20, maxw=240)
    tile(fr, (350, 184, 136, 130), "Leo", "open" if not night and t < 2.8 else "shut" if night else "x",
         bg=DARK if night else PANEL, border=WARL, dim=0.4 if t > 2.8 else 0)
    pill(fr, "Executed", RED, 350, 272, ease((t - 2.9) / 0.3), 18)
    for i in range(2):
        on = i == 0 and t > 3.6
        x = 506 + i * 66
        fr.ellipse(x, 172, 27, 27, GOLD if on else (40, 44, 58), outline=WHITE, width=3)
        fr.text(x, 172, "1" if i == 0 else "2", font("Black", 24), INK if on else (130, 136, 150))
    pill(fr, "+1 point", GOLD, 538, 110, ease((t - 3.6) / 0.3), 19)
    pill(fr, "2 points wins!", WARL, 538, 236, ease((t - 4.3) / 0.3), 18)
    fr.caption("The Warlock plays alone", "Each night, the Warlock predicts who will be executed.")
    return fr


def slide5(t):
    """Night 1: the Bodyguard's vest blocks the Mafia's kill on Sam."""
    fr = Frame()
    morning = t > 4.2
    board(fr, DAY if morning else NIGHT, 0.4 if morning else 0.25)
    hit = t > 2.6
    tile(fr, (110, 170, 136, 136), "Alex", border=TOWN, bg=DARK, icon=ICON("bodyguard"))
    tile(fr, (530, 170, 136, 136), "Nia", border=EVIL, bg=DARK, icon=ICON("regular_mafia"))
    tile(fr, (320, 170, 160, 160), "Sam", "open" if morning else "shut", bg=DARK, border=GREEN if t > 1.4 else None)
    arrow(fr, (188, 190), (224, 190), (t - 0.7) / 0.4, TOWN)
    coin(fr, ICON("bodyguard"), 262, 98, 48 * back(ease((t - 1.2) / 0.3)), deep(TOWN))
    if not morning:
        zzz(fr, 366, 120, t)
    arrow(fr, (454, 190), (416, 190), (t - 2.0) / 0.4, GRAY if hit else EVIL)
    pill(fr, "Vest", TOWN, 110, 80, window(t, 0.7, 4.2), 16)
    pill(fr, "Kill", EVIL, 530, 80, window(t, 2.0, 4.2), 16)
    pill(fr, "Blocked!", GREEN, 320, 272, window(t, 2.7, 4.2), 22)
    pill(fr, "Nobody died last night!", GOLD, 320, 306, ease((t - 4.4) / 0.3), 22)
    fr.caption("Night powers collide", "The Mafia choose a victim, but a vest blocks one kill.")
    return fr


WINS = [("townsperson", TOWN, "Town", "Every Mafia is dead"), ("regular_mafia", EVIL, "Mafia", "All other teams are dead"),
        ("warlock", WARL, "Warlock", "Predict 2 executions"), ("cupid", LOVE, "Lovers", "Outlive everyone else")]


def slide6(t):
    """Each team's main way to win."""
    fr = Frame()
    board(fr, END, 0.6)
    confetti(fr, t, 2.4, n=40)
    for i, (ic, col, name, txt) in enumerate(WINS):
        cx, cy, k = 172 + (i % 2) * 296, 102 + (i // 2) * 168, ease((t - 0.3 - i * 0.5) / 0.35)
        if k <= 0.05:
            continue
        z = 0.8 + 0.2 * back(k)
        fr.rrect(cx - 138 * z, cy - 76 * z, 276 * z, 152 * z, 16, mix(col, (20, 22, 30), 0.65), outline=col, width=3)
        coin(fr, ICON(ic), cx - 82, cy - 22, 78 * z, deep(col))
        fr.text(cx - 28, cy - 22, name, font("Black", 27), mix(col, WHITE, 0.4), "lm")
        fr.text(cx, cy + 48, txt, font("Bold", 20), WHITE)
    fr.caption("Every team wins its own way", "Lovers die together, so a pair has to protect each other.")
    return fr


SLIDES = [(slide1, 4.6), (slide2, 5.4), (slide3, 6.2), (slide4, 5.8), (slide5, 6.0), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("royal_mafia", SLIDES)
