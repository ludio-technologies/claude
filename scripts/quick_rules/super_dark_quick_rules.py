#!/usr/bin/env python3
"""Quick Rules carousel for Super Dark: 5 players, 6 candidates, Super PACs Maya and Jo.
Election 1 (goal 10, corrupt 3): Luiza gets 3+2+3+3 = 11 from 4 donors, 3 of it Maya's: corrupted.
Election 2 (goal 7, corrupt 4): Steve already has Jo's 1; Jo adds 1 + Dark 2 = 4."""
from mafia_kit import *

U = "https://res.cloudinary.com/liars-club/image/upload/images/super_dark/"
A = lambda n: art(U + n + ".png")
WALL = art(U + "dark_wallpaper.png", 700)
CANDS = ["Steve_Maraud", "Luiza_Ferreira", "Stella_Sherbet", "Boris_Blush", "Ada_Lapahie", "Maya_Mistry"]
BACK, GOALS = A("Money_Card_Back-2"), [art(U + f"goals_5_{i}.png", 700) for i in range(2)]
WHO, PACS = ["Sam", "Priya", "Alex", "Maya", "Jo"], ("Maya", "Jo")
SX = [20 + i * 122 + 56 for i in range(5)]


def who_row(fr, y, active=None, pacs=False, names=WHO):
    for i, n in enumerate(names):
        p = pacs and n in PACS
        fr.rrect(SX[i] - 54, y - 19, 108, 38, 12, PANEL, outline=EVIL if p else GOLD if i == active else None, width=3)
        fr.ellipse(SX[i] - 34, y, 10, 10, CAST[n])
        fr.text(SX[i] - 18, y, n, font("Bold", 17), WHITE, "lm")


def slide1(t):
    """Roles flip over."""
    fr = Frame()
    board(fr, WALL, 0.2, h=296)
    for i, n in enumerate(WHO):
        sq, front = flip_at(t, 0.6 + 0.35 * i)
        k = ease((t - 0.06 * i) / 0.3)
        card(fr, A("Super_PAC" if n in PACS else "Citizen") if front else BACK, SX[i], 124, 96, scale=k, flip=sq, r=8,
             glow=EVIL if n in PACS and t > 3.0 else None)
    pill(fr, "3 Citizens", TOWN, 190, 268, ease((t - 2.6) / 0.3), 19)
    pill(fr, "2 Super PACs", EVIL, 448, 268, ease((t - 3.0) / 0.3), 19)
    who_row(fr, 334, pacs=t > 3.0)
    fr.caption("Citizens vs. Super PACs", "Super PACs know their teammates. Citizens know nobody.")
    return fr


def slide2(t):
    """Draw 2, talk, then secretly choose a candidate and one card."""
    fr = Frame()
    board(fr, WALL, 0.25)
    pick, paid = t > 3.0, t > 4.2
    for i, c in enumerate(CANDS):
        card(fr, A(c), 74 + i * 98.5, 104, 88, glow=GOLD if pick and i == 1 else None, dim=0.45 if pick and i != 1 else 0, r=6)
    for j, c in enumerate(("3M", "1M")):
        x, y = fly(t, 0.5 + 0.5 * j, (700, 280), (210 + 80 * j, 276))
        if t > 0.5 + 0.5 * j and not (j == 0 and t > 4.4):
            card(fr, A(c), x, y - (10 if paid and j == 0 else 0), 70, r=6, glow=GOLD if paid and j == 0 else None)
    if t > 4.4:
        x, y = fly(t, 4.4, (210, 266), (172, 200), 0.4)
        card(fr, BACK, x, y, 46, r=5)
    for j, (s, t0) in enumerate((("Draw 2 money cards", 0.4), ("Talk for 6 minutes", 1.7), ("Pick in secret", 2.6))):
        k = ease((t - t0) / 0.3)
        pill(fr, f"{j + 1}. {s}", GOLD if t > t0 and (j == 2 or t < (1.7, 2.6)[j]) else WHITE, 470, 226 + j * 46, k, 18)
    Glide(SAM, (-140, 320), [(3.0, (190, 150)), (4.2, (222, 300))], (-140, 340), 5.4).draw(fr, t)
    fr.caption("Each round, fund a candidate", "You can promise anything. Then secretly give one money card.")
    return fr


GIVE = [(0.5, 0, "3M", 3), (1.2, 1, "2M", 5), (1.9, 2, "3M", 8), (2.6, 3, "3M", 11)]


def slide3(t):
    """Luiza: 3 + 2 + 3 + 3 = 11 of 10, four donors. Jo's $1M goes to Steve."""
    fr = Frame()
    board(fr, WALL, 0.25, h=296)
    fr.paste(GOALS[0], 30, 24, 250)
    won = t > 3.3
    card(fr, A("Luiza_Ferreira"), 350, 124, 120, r=8, glow=GREEN if won else None)
    card(fr, A("Steve_Maraud"), 540, 110, 88, r=6, dim=0.35)
    who_row(fr, 334, next((i for pt, i, c, s in GIVE if t < pt), 4 if t < 4.2 else None))
    for pt, i, c, s in GIVE:
        if t >= pt:
            x, y = fly(t, pt, (SX[i], 320), (58 + i * 62, 208))
            card(fr, A(c), x, y, 56, r=5)
    if t > 4.2:
        x, y = fly(t, 4.2, (SX[4], 320), (540, 214))
        card(fr, A("1M"), x, y, 50, r=5)
    total = max([s for pt, i, c, s in GIVE if t >= pt + 0.45] or [0])
    pill(fr, f"${total}M of $10M", GREEN if total >= 10 else WHITE, 350, 270, 1, 18)
    pill(fr, "ELECTED!", GREEN, 350, 222, ease((t - 3.3) / 0.3), 22)
    fr.caption("Reach the goal to get elected", "It takes 3 different donors. Then that candidate's policy kicks in.")
    return fr


def slide4(t):
    """Maya's 3 of the 11 meets the corruption goal of 3."""
    fr = Frame()
    board(fr, WALL, 0.25)
    card(fr, A("Luiza_Ferreira"), 110, 146, 140, r=9)
    pill(fr, "Elected", GREEN, 110, 286, 1, 17)
    for j, (n, c) in enumerate((("Sam", "3M"), ("Priya", "2M"), ("Alex", "3M"), ("Maya", "3M"))):
        p = n == "Maya" and t > 1.2
        card(fr, A(c), 234 + j * 72, 112, 62, r=5, glow=EVIL if p else None, dim=0.6 if t > 1.2 and not p else 0)
        fr.text(234 + j * 72, 182, n, font("Bold", 16), EVIL if p else WHITE)
    pill(fr, "Super PAC money: $3M", EVIL, 330, 224, ease((t - 1.4) / 0.3), 18)
    pill(fr, "$3M is enough to corrupt", WHITE, 330, 272, ease((t - 2.2) / 0.3), 17)
    sq, front = flip_at(t, 3.0)
    card(fr, A("Corrupted_Vote") if front else BACK, 548, 146, 120, r=8, flip=sq, glow=EVIL if t > 3.5 else None)
    pill(fr, "Super PACs +1", EVIL, 536, 286, ease((t - 3.7) / 0.3), 19)
    fr.text(320, 334, "Below the goal, the candidate resists: Citizens +1", font("Bold", 19), WHITE)
    fr.caption("Elected, but corrupted?", "Super PAC money and all Dark Money count toward corruption.")
    return fr


def slide5(t):
    """Jo stacks a Dark $2M: 1 + 1 + 2 = 4 of 4."""
    fr = Frame()
    board(fr, WALL, 0.25)
    fr.paste(GOALS[1], 30, 24, 250)
    card(fr, A("Steve_Maraud"), 540, 130, 120, r=8)
    tile(fr, (110, 240, 136, 140), "Jo", border=EVIL if t > 2.8 else None)
    card(fr, A("1M"), 278, 226, 66, r=5)
    fr.text(278, 296, "last round", font("Bold", 14), SUBTEXT)
    if t > 0.5:
        x, y = fly(t, 0.5, (110, 240), (352, 226))
        card(fr, A("1M"), x, y, 66, r=5)
    if t > 1.8:
        x, y = fly(t, 1.8, (110, 240), (430, 226), 0.6)
        card(fr, A("Dark_2M"), x, y, 70, r=5, glow=EVIL)
    v = 4 if t > 2.4 else 2 if t > 1.0 else 1
    pill(fr, f"Corruption: ${v}M of $4M", EVIL if v == 4 else WHITE, 474, 322, 1, 17)
    pill(fr, "Stack Dark Money", EVIL, 384, 148, ease((t - 1.8) / 0.3), 16)
    pill(fr, "Jo is a Super PAC!", EVIL, 124, 332, ease((t - 2.9) / 0.3), 17)
    fr.caption("Super PACs can stack Dark Money", "It piles corruption on top of a donation, but reveals your side.")
    return fr


def slide6(t):
    """First to 3 of 6 candidates."""
    fr = Frame()
    board(fr, WALL, 0.25)
    confetti(fr, t, 3.8, n=40)
    res = {1: ("C", 0.4), 0: ("C", 1.0), 3: ("R", 1.6), 5: ("R", 2.2), 2: ("R", 2.9)}
    for i, c in enumerate(CANDS):
        x = 74 + i * 98.5
        r = res.get(i)
        on = r and t > r[1]
        card(fr, A(c), x, 110, 90, r=6, dim=0 if on or t < 0.4 else 0.4, glow=(EVIL if r[0] == "C" else TOWN) if on else None)
        if r and t > r[1]:
            pill(fr, "Corrupt" if r[0] == "C" else "Resisted", EVIL if r[0] == "C" else TOWN, x, 204, ease((t - r[1]) / 0.3), 13)
    cit = sum(1 for r in res.values() if r[0] == "R" and t > r[1])
    pac = sum(1 for r in res.values() if r[0] == "C" and t > r[1])
    for i, (nm, v, col) in enumerate((("Citizens", cit, TOWN), ("Super PACs", pac, EVIL))):
        x0 = 44 + i * 284
        win = v == 3 and t > 3.2
        fr.rrect(x0, 244, 268, 92, 16, mix(col, (20, 22, 30), 0.65), outline=GOLD if win else col, width=4 if win else 2)
        fr.text(x0 + 24, 290, nm, font("Black", 26), WHITE, "lm")
        fr.text(x0 + 232, 290, str(v), font("Black", 46), GOLD if win else WHITE)
        if win:
            crown(fr, x0 + 188, 288, 32)
    fr.caption("Win half the candidates", "Super PACs also win if every player runs out of money.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 5.8), (slide3, 5.6), (slide4, 5.4), (slide5, 5.4), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("super_dark", SLIDES)
