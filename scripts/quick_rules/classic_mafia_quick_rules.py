#!/usr/bin/env python3
"""Quick Rules carousel for Classic Mafia: 9 players, 2 Mafia (Leo, Nia)."""
from mafia_kit import *

B = "https://res.cloudinary.com/liars-club/image/upload/"
DAY, NIGHT = art(B + "villagers_vnhh6v.jpg", 700), art(B + "night_gj2zua.jpg", 700)
GRAVE = art(B + "graveyard_qf01ar.jpg", 700)
R_MAFIA, R_TOWN = art(B + "mafia_icon_qdmab9.jpg"), art(B + "conversation_ed4xvz.jpg")
R_POL, R_BODY = art(B + "investigate_mml3rf.png"), art(B + "protect_xweri2.jpg")
GLASS = art(B + "hourglass_vzpcag.webp")
ALL = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo", "Kai", "Nia", "Theo"]
MAFIA = ("Leo", "Nia")
DARK = (30, 34, 58)


def slide1(t):
    """Everyone gets a secret role; on night 0 the Mafia see each other."""
    fr = Frame()
    night = t > 2.2
    board(fr, NIGHT if night else DAY, 0.35 if night else 0.55)
    L = layout(ALL, 5, y=26, h=240)
    for i, n in enumerate(ALL):
        m = n in MAFIA
        awake = not night or (m and t > 2.9)
        seen = m and t > 3.1
        tile(fr, L[n], n, "open" if awake else "shut", border=EVIL if seen else None,
             icon=R_MAFIA if seen else None, ik=ease((t - 3.1) / 0.3), dim=0 if awake else 0.35, bg=DARK if night else PANEL)
        if not night:
            pill(fr, "?", GOLD, L[n][0] + L[n][2] / 2 - 18, L[n][1] - L[n][3] / 2 + 18, ease((t - 0.2 - 0.08 * i) / 0.3), 15)
        if not awake:
            zzz(fr, L[n][0] + 28, L[n][1] - 22, t + i * .3)
    if night:
        pill(fr, "Only the Mafia see each other", EVIL, 320, 310, ease((t - 3.3) / 0.3), 22)
    else:
        pill(fr, "Everyone gets a secret role", WHITE, 320, 310, ease((t - 0.3) / 0.3), 22)
    fr.caption("Mafia vs. Town", "The Town has to find every Mafia before it's too late.")
    return fr


VOTES = [(0.8, "Alex", "Jo"), (1.2, "Kai", "Maya"), (1.6, "Nia", "Jo"), (2.0, "Theo", "Jo"), (2.4, "Priya", "Jo"), (3.1, "Leo", "Jo")]


def slide2(t):
    """Day: an open vote. 9 players, so 5 votes is a majority."""
    fr = Frame()
    board(fr, DAY, 0.5)
    L = layout(ALL, 5, y=26, h=240)
    out = t > 3.9
    for n in ALL:
        vs = [v for vt, v, target in VOTES if target == n and t >= vt]
        tile(fr, L[n], n, "x" if out and n == "Jo" else "open", border=RED if len(vs) >= 5 else None,
             votes=vs, dim=0.5 if out and n == "Jo" else 0)
    c = sum(1 for vt, v, x in VOTES if x == "Jo" and t >= vt)
    if 0 < c < 5:
        pill(fr, f"{c} of 9 votes on Jo", WHITE, 320, 310, 1, 22)
    pill(fr, "5 of 9 is a majority!", GOLD, 320, 310, window(t, 3.1, 4.4), 22)
    pill(fr, "Jo was Not Mafia. Oops!", TOWN, 320, 310, ease((t - 4.4) / 0.3), 22)
    fr.caption("By day, vote someone out", "Change your vote any time. A majority ends the day at once.")
    return fr


ACTS = [("Mafia", R_MAFIA, EVIL, "Theo", "choose who to kill", ("Target", EVIL)),
        ("Police Officer", R_POL, TOWN, "Leo", "checks for Mafia", ("Mafia!", EVIL)),
        ("Bodyguard", R_BODY, TOWN, "Sam", "protects a player", ("Protected", GREEN))]


def slide3(t):
    """Night: Mafia, Police Officer and Bodyguard act at the same time."""
    fr = Frame()
    board(fr, NIGHT, 0.3)
    for i, (role, im, col, target, txt, tag) in enumerate(ACTS):
        y = 70 + i * 116
        chip(fr, im, None, 84, y, 78, col, ease((t - 0.2 - i * 0.1) / 0.35))
        if t > 0.5:
            fr.rrect(136, y - 36, 222, 72, 14, (24, 28, 56))
            fr.text(152, y - 14, role, font("Black", 21), mix(col, WHITE, 0.4), "lm")
            fr.text(152, y + 14, txt, font("Bold", 18), WHITE, "lm")
        arrow(fr, (366, y), (398, y), (t - 1.2) / 0.35, col)
        if t > 1.6:
            tile(fr, (470, y, 112, 102), target, "shut", border=col, bg=DARK)
            pill(fr, tag[0], tag[1], 572, y, ease((t - 2.4 - i * 0.5) / 0.3), 14)
    fr.caption("At night, secret roles act", "Everyone with a night action takes it at the same time.")
    return fr


def slide4(t):
    """Morning: only the side is revealed, not the role."""
    fr = Frame()
    board(fr, GRAVE, 0.25)
    out = t > 1.2
    tile(fr, (320, 160, 190, 170), "Theo", "x" if out else "open", dim=0.35 if out else 0)
    pill(fr, "Theo died last night", WHITE, 320, 46, ease((t - 0.7) / 0.3), 20)
    pill(fr, "Not Mafia", TOWN, 320, 284, ease((t - 1.9) / 0.35), 28)
    fr.caption("In the morning, see who died", "You learn if they were Mafia or not, but not their exact role.")
    return fr


SLEEP = [(0.8, "Alex"), (1.1, "Maya"), (1.4, "Nia"), (1.7, "Sam")]


def slide5(t):
    """One clock for the whole game; it pauses at night. 7 alive, so 4 votes to sleep."""
    fr = Frame()
    night = t > 2.5
    board(fr, NIGHT if night else DAY, 0.3 if night else 0.55)
    fr.rrect(60, 46, 210, 280, 18, WHITE)
    im = thumb(GLASS, 150, 150, 8)
    fr.im.paste(im, (S(165) - im.width // 2, S(142) - im.height // 2), im)
    fr.text(165, 256, timer_str(668 - int(min(t, 2.5) * 2)), font("Black", 44), (120, 126, 140) if night else RED)
    fr.text(165, 298, "Paused at night" if night else "Clock running", font("Bold", 18), INK)
    cnt = sum(1 for a, b in SLEEP if t >= a)
    fr.shadow_rrect(310, 70, 270, 130, 16, (211, 211, 211))
    fr.text(445, 104, "SLEEP", font("Black", 32), INK)
    for i in range(cnt):
        fr.ellipse(445 + (i - 1.5) * 46, 160, 18, 18, WHITE)
        face(fr, 445 + (i - 1.5) * 46, 158, 11, CAST[SLEEP[i][1]], "shut")
    pill(fr, "4 of 7 voted to SLEEP", GOLD, 445, 240, ease((t - 1.8) / 0.3), 18)
    pill(fr, "Night falls. Nobody is out", (70, 84, 150), 445, 292, ease((t - 2.8) / 0.3), 18)
    fr.caption("One timer for the whole game", "Voting to sleep saves time. If it runs out, the Mafia win!")
    return fr


def slide6(t):
    """Win conditions."""
    fr = Frame()
    for i, col in enumerate((TOWN, EVIL)):
        fr.rrect(24 + i * 302, 20, 290, 338, 16, mix(col, (20, 22, 30), 0.65), outline=col, width=3)
    confetti(fr, t, 1.4, x=24, w=592, h=336, n=40)
    L = layout(["Leo", "Nia"], 2, 48, 100, 242, 130)
    out = t > 1.1
    for n in L:
        tile(fr, L[n], n, "x" if out else "open", border=EVIL, dim=0.45 if out else 0, icon=R_MAFIA)
    pill(fr, "Town wins", TOWN, 169, 60, 1, 24)
    pill(fr, "Every Mafia is out", WHITE, 169, 268, ease((t - 1.3) / 0.3), 19)
    M = layout(["Leo", "Nia", "Sam", "Maya"], 4, 340, 106, 262, 112, 8)
    for n in M:
        m = n in MAFIA
        tile(fr, M[n], n, border=(EVIL if m else TOWN) if t > 2.2 else None)
    pill(fr, "Mafia win", EVIL, 471, 60, 1, 24)
    pill(fr, "Mafia are half of those alive", WHITE, 471, 268, ease((t - 2.4) / 0.3), 17)
    pill(fr, "or the timer runs out", (60, 66, 84), 471, 318, ease((t - 3.2) / 0.3), 17)
    fr.caption("How each team wins", "Argue, bluff and vote. Trust almost nobody.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 6.0), (slide3, 5.4), (slide4, 4.4), (slide5, 5.2), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("classic_mafia", SLIDES)
