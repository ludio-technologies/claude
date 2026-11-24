#!/usr/bin/env python3
"""Quick Rules carousel for Clash on Baker Street. 5 players (cases 2 3 2 3 3):
Maya is a Villain and Leo is Huret; Priya is Sherlock; Sam and Alex are Sleuths (the game's 5-player preset)."""
from roles_kit import *

CB, AV = CLOUD + "images/clash_on_baker_street/", CLOUD + "images/avalon/"
LONDON, NIGHT = art(CB + "victorian_london.jpg", 700), art(CB + "sherlock.jpg", 700)
SLEUTH, VILLAIN = (78, 193, 208), (216, 50, 50)
SHER, WATS = sq(art(CB + "sherlock_silhouette.png"), pad=0), sq(art(CB + "watson_silhouette.png"), .72, 0.08)
MORI, HURET = art(CB + "moriarty_silhouette.jpg"), sq(art(CB + "huret_silhouette.png"), pad=-0.04)
IRENE, VILL = sq(art(CB + "irene_silhouette.jpg")), sq(art(CB + "villain_silhouette.png"))
FILE, REJ = art(CB + "case_file.png"), art(CB + "rejected.jpg")
SOLVED, BOTCHED = art(CB + "solved_1.jpg"), art(CB + "botch_1.jpg")
NUMS = [2, 3, 2, 3, 3]
COIN = {(k, n): art(AV + f"{k}_{n}.png", 120) for k in ("neutral", "good", "evil", "current") for n in (2, 3)}
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo"]


def track(fr, y, res, t=99, cur=None, w=54, gap=92):
    """The 5 case tokens; res = results so far, as 'S'/'B' with reveal times."""
    for i, n in enumerate(NUMS):
        x = 320 + (i - 2) * gap
        k = "neutral"
        if i < len(res) and t >= res[i][1]:
            k = "good" if res[i][0] == "S" else "evil"
        elif i == cur:
            k = "current"
        z = 1 + (0.25 * math.sin(math.pi * clamp01((t - res[i][1]) / 0.35)) if i < len(res) else 0)
        fr.paste(COIN[(k, n)], x, y, w * z * (1.25 if k in ("neutral", "current") else 1), center=True)


def slide1(t):
    fr = Frame()
    table(fr, LONDON, h=344, dark=0.35)
    L = layout(WHO, 5, x=36, y=170, w=568, h=124, gap=12)
    seen = t > 1.2
    for n in WHO:
        v = n in ("Maya", "Leo")
        tile(fr, L[n], n, border=VILLAIN if v and seen else None, icon=VILL if v and seen else None, ik=ease((t - 1.2) / 0.3))
    pill(fr, "Only the Villains know each other", VILLAIN, 320, 328, ease((t - 1.4) / 0.3), 18)
    track(fr, 74, [("S", 2.8), ("B", 3.4), ("S", 4.0), ("S", 4.6)], t)
    pill(fr, "3 solved: Sleuths win!", SLEUTH, 320, 134, ease((t - 4.9) / 0.3), 18)
    fr.caption("Sleuths against Villains", "First to 3 cases: Sleuths need them solved, Villains botched.")
    return fr


V1 = {"Sam": 1, "Maya": 1, "Priya": 0, "Alex": 0, "Leo": 0}
V2 = {"Priya": 1, "Alex": 1, "Sam": 1, "Maya": 0, "Leo": 0}


def slide2(t):
    """Sam proposes Sam + Maya: 2 of 5 accept. Priya is next and proposes Priya + Alex: 3 of 5 accept."""
    fr = Frame()
    table(fr, LONDON, h=344, dark=0.35)
    b = t > 3.5
    u = t - 3.5 if b else t
    who, team, V = ("Priya", ["Priya", "Alex"], V2) if b else ("Sam", ["Sam", "Maya"], V1)
    L = layout(WHO, 5, x=36, y=68, w=568, h=124, gap=12)
    for n in WHO:
        on = n in team and u > 0.5 + 0.3 * team.index(n)
        tile(fr, L[n], n, border=GOLD if on else None)
        if u > 1.3:
            s, c = ("Accept", GREEN) if V[n] else ("Reject", RED)
            pill(fr, s, c, L[n][0], L[n][1] + 84, ease((u - 1.3 - 0.1 * WHO.index(n)) / 0.25), 15)
    pill(fr, f"{who} proposes {team[0]} + {team[1]}" if u > 1.1 else f"{who}'s turn to propose 2 players", WHITE, 320, 42, ease((u - 0.1) / 0.3), 17)
    k = ease((u - 2.2) / 0.3)
    if not b:
        card(fr, REJ, 320, 290, 130, scale=0.2 + 0.8 * k if k else 0)
        pill(fr, "2 of 5", RED, 440, 290, k, 18)
    else:
        card(fr, FILE, 320, 288, 88, scale=0.2 + 0.8 * k if k else 0)
        pill(fr, "3 of 5: accepted!", GREEN, 464, 290, k, 18)
    fr.caption("Propose a team, then vote", "Over half must accept. After 4 rejections, the 5th team is automatic.")
    return fr


ORDER = [("Solve", SLEUTH), ("Botch", VILLAIN), ("Solve", SLEUTH)]


def slide3(t):
    """Case 2 (3 players): Sam, Alex and Maya. Maya is a Villain and plays Botch."""
    fr = Frame()
    table(fr, LONDON, h=344, dark=0.35)
    team = ["Sam", "Alex", "Maya"]
    for i, n in enumerate(team):
        x = 110 + i * 120
        head(fr, n, x, 76, 38, border=GOLD)
        x2, y2 = fly(t, 0.8 + 0.3 * i, (x, 110), (x, 226), 0.4)
        if 0.8 + 0.3 * i < t < 2.2:
            word_card(fr, "?", x2, y2, 84, 112, (28, 40, 70), WHITE, size=34, outline=WHITE)
    if t >= 2.2:
        a = clamp01((t - 2.2) / 1.0)
        for i, (s, c) in enumerate(ORDER):
            x = 230 + (i - 1) * 120 * math.cos(2 * math.pi * a)
            f, front = flip_at(t, 3.4 + 0.5 * i)
            word_card(fr, s if front else "?", x, 226 + (i - 1) * 16 * math.sin(2 * math.pi * a), max(5, 84 * f), 112, c if front else (28, 40, 70),
                      (INK if c == SLEUTH else WHITE) if front else WHITE, size=20 if front else 34, outline=WHITE)
    pill(fr, "Cards get shuffled", WHITE, 230, 320, window(t, 2.2, 3.4), 16)
    k = ease((t - 5.0) / 0.3)
    if k:
        card(fr, BOTCHED, 516, 170, 130, scale=0.3 + 0.7 * k)
        pill(fr, "Case botched!", VILLAIN, 516, 300, k, 18)
        pill(fr, "1 Botch, 2 Solves", WHITE, 230, 320, k, 16)
    fr.caption("One Botch ruins the case", "Sleuths always Solve. With 7+ players, case 4 needs 2 Botches.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, NIGHT, h=344, dark=0.45)
    P = [("Sherlock", SHER, SLEUTH, "Knows the Villains,", "but not Moriarty"), ("Watson", WATS, SLEUTH, "Sees Sherlock and Irene,", "not which is which"),
         ("Moriarty", MORI, VILLAIN, "The Villain Sherlock", "can't see"), ("Irene", IRENE, VILLAIN, "Looks like Sherlock", "to Watson")]
    for i, (n, im, col, a, b) in enumerate(P):
        k = ease((t - 0.25 - 0.9 * [0, 2, 1, 3][i]) / 0.3)
        x, y = 36 + (i % 2) * 290, 34 + (i // 2) * 156
        if k <= 0.02:
            continue
        fr.rrect(x, y, 278, 142, 14, (18, 24, 38), outline=col, width=3)
        coin(fr, im, x + 54, y + 72, 84 * k, col)
        fr.text(x + 108, y + 40, n, font("Black", 22), mix(col, WHITE, 0.35), "lm")
        fr.text(x + 108, y + 76, a, fit(fr, a, "Bold", 16, 164), WHITE, "lm")
        fr.text(x + 108, y + 99, b, fit(fr, b, "Bold", 16, 164), WHITE, "lm")
    fr.caption("Want more? Add special roles", "Sherlock must help the Sleuths without being found out.")
    return fr


def slide5(t):
    """Cases: solved, botched, solved, solved. Huret (Leo) shoots at Priya, who is Sherlock."""
    fr = Frame()
    table(fr, NIGHT, h=344, dark=0.45)
    track(fr, 62, [("S", 0), ("B", 0), ("S", 0), ("S", 0.6)], t, w=46)
    L = layout(WHO, 5, x=36, y=146, w=568, h=124, gap=12)
    hit = t > 4.2
    for n in WHO:
        v = n in ("Maya", "Leo")
        ic = {"Maya": VILL, "Leo": HURET}.get(n)
        if hit and n == "Priya":
            ic = SHER
        up = (v and t > 1.8) or (hit and n == "Priya")
        tile(fr, L[n], n, "open", border=(VILLAIN if v else SLEUTH) if up else GOLD if n == "Priya" and t > 3.1 else None,
             icon=ic if up else None, label={"Leo": "Leo: Huret"}.get(n, n) if up and v else "Priya: Sherlock" if up and n == "Priya" else n)
    pill(fr, "3 cases solved!", SLEUTH, 320, 112, window(t, 0.7, 2.0), 18)
    pill(fr, "Huret, who is Sherlock?", WHITE, 320, 112, ease((t - 2.0) / 0.3), 18)
    g = Glide(("Leo", CAST["Leo"]), (W + 60, 300), [(3.1, (L["Priya"][0] + 10, L["Priya"][1] + 6))], (W + 60, 330), 3.9)
    pill(fr, "Correct! The Villains steal the win", VILLAIN, 320, 312, ease((t - 4.5) / 0.3), 20)
    g.draw(fr, t)
    fr.caption("Protect Sherlock!", "With 3 cases solved, Huret gets one shot at finding Sherlock.")
    return fr


SLIDES = [(slide1, 6.2), (slide2, 7.4), (slide3, 6.8), (slide4, 5.6), (slide5, 6.6)]
if __name__ == "__main__":
    kit_cli("clash_on_baker_street", SLIDES)
