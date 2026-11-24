#!/usr/bin/env python3
"""Quick Rules carousel for Hungarian Mafia: 8 players, Day 1 then Night 1.
Priya is Dictator. Bids: Sam 8, Priya 12, Alex 5, Maya 3, Leo 10, Jo 6, Kai 1, Nia 4."""
from mafia_kit import *

B = "https://res.cloudinary.com/liars-club/image/upload/images/mafia_hungarian/"
ICON = lambda n: art(B + f"icon_{n}.png")
NIGHT, DAY, END = (art(B + f"background_{n}.png", 700) for n in ("night", "day", "end"))
ALIEN, CULT, LOVE = (50, 205, 50), (255, 191, 0), (255, 160, 190)
ALL = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo", "Kai", "Nia"]
BID = dict(zip(ALL, (8, 12, 5, 3, 10, 6, 1, 4)))
CASH = {n: 30 - (b if n == "Priya" else (b + 1) // 2) for n, b in BID.items()}
DARK = (30, 36, 52)


def slide1(t):
    """Five teams."""
    fr = Frame()
    board(fr, END, 0.6)
    cols = [("Town", TOWN, [("police_officer", "Police Officer"), ("doctor", "Doctor")]),
            ("Mafia", EVIL, [("regular_mafia", "Regular Mafia"), ("flirt", "Flirt")]),
            ("Alien", ALIEN, [("alien", "Alien")]), ("Cult", CULT, [("cult_leader", "Cult Leader")]),
            ("Lovers", LOVE, [("cupid", "Cupid's pair")])]
    for i, (name, col, roles) in enumerate(cols):
        x, k = 88 + i * 116, ease((t - 0.2 - i * 0.45) / 0.4)
        if k <= 0.02:
            continue
        dy = (1 - k) * 30
        fr.rrect(x - 53, 30 + dy, 106, 312, 14, mix(mix(col, (20, 22, 30), 0.7), (30, 34, 44), 1 - k), outline=col, width=3)
        pill(fr, name, col, x, 56 + dy, k, 17)
        for j, (ic, lab) in enumerate(roles):
            y = (136 + j * 130 if len(roles) > 1 else 196) + dy
            d = 72 + 3 * math.sin(t * 3 + i + j)
            coin(fr, ICON(ic), x, y, d, mix(col, (10, 10, 10), 0.35))
            fr.text(x, y + 56, lab, fit(fr, lab, "Bold", 15, 98), WHITE)
    fr.caption("Up to five secret teams", "Some players know their teammates. Others play alone.")
    return fr


def slide2(t):
    """Bids: highest pays in full, the rest pay half rounded up."""
    fr = Frame()
    board(fr, NIGHT, 0.35)
    L = layout(ALL, 4, y=26, h=268)
    show, paid = t > 1.4, t > 3.2
    for n in ALL:
        x, y, w, h = L[n]
        win = n == "Priya" and t > 2.2
        tile(fr, L[n], n, "open", bg=DARK, border=GOLD if win else None, label=f"{n}  ${CASH[n] if paid else 30}")
        if not paid:
            pill(fr, f"${BID[n]}" if show else "?", GOLD if win else WHITE, x + w / 2 - 24, y - h / 2 + 22, ease((t - 0.2) / 0.3), 17)
        else:
            pill(fr, f"-${30 - CASH[n]}", RED, x + w / 2 - 26, y - h / 2 + 22, ease((t - 3.2) / 0.3), 17)
        if win:
            crown(fr, x - w / 2 + 24, y - h / 2 + 22, 28)
    msg = "Priya pays $12. Everyone else pays half" if paid else "Highest bid: Priya is the Dictator!" if t > 2.2 else "Secret bids"
    pill(fr, msg, GOLD if t > 2.2 else WHITE, 320, 324, 1, 18)
    fr.caption("Bid every night for power", "The top bidder becomes the Dictator, with an extra 0.5 votes.")
    return fr


NOM = {"Leo": "3.5", "Kai": "2", "Sam": "1", "Alex": "1", "Priya": "1"}


def slide3(t):
    """Nominations: 3.5 + 2 + 1 + 1 + 1 = 8 votes + the Dictator's 0.5."""
    fr = Frame()
    board(fr, DAY, 0.35)
    L = layout(ALL, 4, y=26, h=268)
    for n in ALL:
        x, y, w, h = L[n]
        up = n in ("Leo", "Kai") and t > 2.9
        tile(fr, L[n], n, border=RED if up else None, dim=0.5 if t > 2.9 and not up else 0)
        if n == "Priya":
            crown(fr, x - w / 2 + 24, y - h / 2 + 22, 28)
        if t < 1.6:
            pill(fr, "Voted", (60, 66, 84), x + w / 2 - 34, y - h / 2 + 20, ease((t - 0.2 - 0.12 * ALL.index(n)) / 0.25), 13)
        elif n in NOM:
            pill(fr, NOM[n], RED if n in ("Leo", "Kai") else WHITE, x + w / 2 - 26, y - h / 2 + 22, ease((t - 1.7) / 0.3), 18)
    if t < 1.6:
        pill(fr, "Everyone votes in secret", WHITE, 320, 324, 1, 18)
    elif t > 2.9:
        pill(fr, "Leo and Kai are nominated", RED, 320, 324, ease((t - 2.9) / 0.3), 18)
    fr.caption("Nominate the suspects", "Each nominee gets a defense. The poorest player speaks first.")
    return fr


def slide4(t):
    """Execution vote: Leo 6.5 (6 voters, Dictator among them), Kai 2."""
    fr = Frame()
    board(fr, END, 0.45)
    out = t > 3.0
    tile(fr, (200, 160, 200, 200), "Leo", "x" if out else "open", border=EVIL if out else None, dim=0.4 if out else 0)
    tile(fr, (440, 160, 200, 200), "Kai")
    if t < 1.2:
        pill(fr, "Who will you execute?", WHITE, 320, 310, 1, 22)
    pill(fr, "6.5 votes", RED, 200, 84, ease((t - 1.4) / 0.3), 19)
    pill(fr, "2 votes", WHITE, 440, 84, ease((t - 1.4) / 0.3), 19)
    pill(fr, "Leo was Mafia!", EVIL, 320, 310, ease((t - 3.2) / 0.3), 26)
    fr.caption("Then vote again to execute", "A two-way tie takes out both. Any bigger tie spares everyone.")
    return fr


def slide5(t):
    """Night 1: Mafia target, Doctor's one save."""
    fr = Frame()
    board(fr, NIGHT, 0.25)
    saved = t > 3.2
    tile(fr, (130, 130, 150, 150), "Nia", border=EVIL, bg=DARK)
    tile(fr, (510, 130, 150, 150), "Alex", "shut", bg=DARK, border=GREEN if saved else EVIL if t > 1.0 else None)
    zzz(fr, 556, 100, t)
    tile(fr, (320, 268, 170, 130), "Maya", border=TOWN, bg=DARK)
    coin(fr, ICON("regular_mafia"), 190, 72, 46, EVIL)
    coin(fr, ICON("doctor"), 390, 222, 46, mix(TOWN, (0, 0, 0), 0.3))
    arrow(fr, (222, 124), (400, 124), (t - 0.6) / 0.5, GRAY if saved else EVIL)
    pill(fr, "Mafia's target", EVIL, 312, 94, window(t, 0.9, 3.3), 15)
    arrow(fr, (414, 252), (482, 216), (t - 2.6) / 0.4, GREEN)
    pill(fr, "Only the Doctor sees it", TOWN, 136, 262, window(t, 1.6, 3.2), 14)
    pill(fr, "Saved!", GREEN, 510, 44, ease((t - 3.2) / 0.3), 20)
    pill(fr, "One save per game", (60, 66, 84), 124, 262, ease((t - 3.8) / 0.3), 15)
    fr.caption("Roles act in private at night", "Check, travel, flirt, recruit or save. No kills on Night 0.")
    return fr


WINS = [("police_officer", TOWN, "Town", "Every Mafia is dead"), ("regular_mafia", EVIL, "Mafia", "All other teams are dead"),
        ("alien", ALIEN, "Alien", "Executed while activated"), ("cult_leader", CULT, "Cult", "Half the survivors, with no Mafia left"),
        ("cupid", LOVE, "Lovers", "Everyone else is dead")]


def slide6(t):
    """Each team's main way to win."""
    fr = Frame()
    board(fr, END, 0.65)
    confetti(fr, t, 2.6, n=40)
    for i, (ic, col, name, txt) in enumerate(WINS):
        y, k = 54 + i * 66, ease((t - 0.3 - i * 0.5) / 0.35)
        if k <= 0.03:
            continue
        dx = (1 - k) * 60
        fr.rrect(50 + dx, y - 28, 540, 56, 14, mix(col, (20, 22, 30), 0.65), outline=col, width=2)
        coin(fr, ICON(ic), 86 + dx, y, 44, mix(col, (10, 10, 10), 0.35))
        fr.text(124 + dx, y, name, font("Black", 22), mix(col, WHITE, 0.35), "lm")
        fr.text(570 + dx, y, txt, font("Bold", 19), WHITE, "rm")
    fr.caption("Every team wins its own way", "An activated Alien must also be exiled before the Town wins.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.8), (slide3, 5.2), (slide4, 5.2), (slide5, 5.8), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("hungarian_mafia", SLIDES)
