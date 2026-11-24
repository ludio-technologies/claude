#!/usr/bin/env python3
"""Quick Rules carousel for Ousted. Slides 1-3 are the opening turns; 4 and 5 are later turns."""
from tricks_kit import *

N = BASE + "images/zee_games/ousted/"
P = {k: art(N + k + ".png", 300) for k in ("cfo", "fixer", "auditor", "headhunter", "counsel", "cardback", "ousted_empty", "b_income", "b_aid", "b_tax",
                                           "b_hit", "b_audit", "b_reshuffle", "b_takeover", "r_allow", "r_challenge", "r_block_counsel")}
WALL = art(N + "wallpaper.png", 700)
TWO, ONE, OUT = (46, 139, 87), (224, 122, 16), (90, 90, 90)      # the game's status badge colors
WHO = ["Sam", "Priya", "Alex", "Maya"]
PX = seat_x(4)


def coins(n):
    return f"{n} coin" + ("" if n == 1 else "s")


def cams(fr, cash, execs, active=None, gold=(), badges=None):
    """Seats with coins big and the exec status under them."""
    seats(fr, [(w, coins(cash[i]) if execs[i] else "Ousted") for i, w in enumerate(WHO)], active=active, gold=gold, badges=badges, h=102)
    for i, e in enumerate(execs):
        s, c = [("Ousted", OUT), ("1 exec left", ONE), ("2 execs", TWO)][e]
        if e:
            fr.rrect(PX[i] - 48, 334, 96, 20, 10, c)
            fr.text(PX[i], 344, s, font("Bold", 14), WHITE)


def resp(fr, t, t0, i, key, y=178, w=62, glow=None):
    """Player i plays a response card."""
    if t >= t0:
        x, yy = fly(t, t0, (PX[i], 300), (PX[i], y), 0.4)
        card(fr, P[key], x, yy, w, glow=glow)


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.2)
    cams(fr, [2] * 4, [2] * 4)
    for i in range(4):
        for j in range(2):
            kk = back((t - 0.15 * (i * 2 + j)) / 0.35)
            q, front = flip_at(t, 2.0 + 0.15 * j) if i == 0 else (1, False)
            card(fr, P[("cfo", "auditor")[j] if front else "cardback"], PX[i] - 35 + 70 * j, 122, 66, scale=kk, flip=q)
    pill(fr, "Only Sam sees these", WHITE, PX[0] + 20, 208, ease((t - 2.6) / 0.3), 14)
    pill(fr, "Lose both and you're ousted", RED, 420, 208, ease((t - 3.4) / 0.3), 17)
    cap(fr, "Two secret execs, two coins", "Knock out everyone else's execs to run the company.")
    return fr


MOVES = ["b_income", "b_aid", "b_tax", "b_hit", "b_audit", "b_reshuffle", "b_takeover"]


def slide2(t):
    """Sam has 2 coins: Hit (3) and Takeover (7) aren't affordable. Sam takes Tax."""
    fr = Frame()
    table(fr, WALL, dark=0.2)
    got = t > 4.2
    cams(fr, [5 if got else 2, 2, 2, 2], [2] * 4, active=0, badges={0: ("+3", GREEN, window(t, 4.2, 5.8))})
    for j, m in enumerate(MOVES):
        on = j == 2 and t > 1.4
        card(fr, P[m], 68 + 84 * j, 76, 78, glow=RED if on else None, dim=0.6 if j in (3, 6) or (t > 1.4 and not on) else 0,
             scale=back((t - 0.06 * j) / 0.3))
    speech(fr, "I have the CFO", PX[0], 176, ease((t - 1.7) / 0.3), size=17)
    for i, t0 in ((1, 2.4), (3, 2.8), (2, 3.2)):
        resp(fr, t, t0, i, "r_allow", 184)
    Glide(SAM, (-140, 300), [(1.3, (68 + 84 * 2 + 10, 96))], (-140, 420), 2.2).draw(fr, t)
    cap(fr, "Pick one move on your turn", "Four moves claim an exec. You don't need to really have it!")
    return fr


def slide3(t):
    """Priya claims the CFO for Tax; Alex challenges; Priya only has Fixer and Headhunter."""
    fr = Frame()
    table(fr, WALL, dark=0.2)
    lost = t > 4.4
    cams(fr, [5, 2, 2, 2], [2, 1 if lost else 2, 2, 2], active=1)
    card(fr, P["b_tax"], PX[1], 76, 74, glow=RED)
    speech(fr, "I have the CFO", PX[1], 162, window(t, 0.3, 2.9), size=17)
    if t < 3.0:
        resp(fr, t, 1.1, 0, "r_allow", 195, 54)
        resp(fr, t, 1.9, 3, "r_allow", 195, 54)
    resp(fr, t, 1.5, 2, "r_challenge", 100, 80, glow=GOLD if t > 2.2 else None)
    pill(fr, "Bluff! Priya has no CFO", RED, 320, 180, ease((t - 3.0) / 0.3), 18)
    fr.text(PX[3], 34, "Ousted pile", font("Bold", 14), SUBTEXT)
    if t > 3.8:
        x, y = fly(t, 3.8, (PX[1], 290), (PX[3], 100), 0.6)
        card(fr, P["headhunter"], x, y, 82)
    else:
        card(fr, P["ousted_empty"], PX[3], 100, 82)
    cap(fr, "Think they're lying? Challenge!", "A caught bluffer loses an exec. If it was true, you do.")
    return fr


def slide4(t):
    """Later: Alex (5 coins) hits Maya. Maya blocks as Counsel; nobody challenges."""
    fr = Frame()
    table(fr, WALL, dark=0.2)
    paid = t > 0.8
    cams(fr, [4, 3, 2 if paid else 5, 4], [2, 1, 2, 2], active=2, badges={2: ("-3", RED, window(t, 0.8, 2.6))})
    card(fr, P["b_hit"], 320, 88, 92, glow=RED if t > 0.6 else None)
    speech(fr, "Fixer! Hit Maya", PX[2] - 10, 194, window(t, 0.9, 3.2), size=17)
    if t < 3.4:
        resp(fr, t, 1.6, 0, "r_allow", 182)
        resp(fr, t, 1.9, 1, "r_allow", 182)
    if t >= 2.3:
        x, y = fly(t, 2.3, (PX[3], 300), (PX[3], 100), 0.45)
        card(fr, P["r_block_counsel"], x, y, 104, glow=GOLD if t > 2.9 else None)
    pill(fr, "Anyone want to challenge the block?", WHITE, 300, 190, window(t, 3.5, 4.8), 16)
    pill(fr, "No one does. The Hit fails!", GOLD, 300, 190, ease((t - 4.9) / 0.3), 18)
    cap(fr, "Some moves can be blocked", "A block is a claim too, so it might be a bluff.")
    return fr


def slide5(t):
    """Endgame: Sam (7 coins) takes over Maya's last exec."""
    fr = Frame()
    table(fr, WALL, dark=0.2)
    hit = t > 2.4
    won = t > 3.2
    confetti(fr, t, 3.2, h=230)
    cams(fr, [0 if t > 1.0 else 7, 0, 0, 3], [1, 0, 0, 0 if hit else 1], active=None if won else 0, gold=(0,) if won else (),
         badges={0: ("-7", RED, window(t, 1.0, 2.6))} if t < 2.6 else None)
    card(fr, P["b_takeover"], 200, 112, 112, glow=RED if t > 0.6 else None, scale=back(t / 0.35))
    q, front = flip_at(t, 2.2)
    card(fr, P["counsel" if front else "cardback"], 440, 112, 112, flip=q, dim=0.35 if t > 2.8 else 0)
    k = ease((t - 1.2) / 0.5)
    if k > 0:
        fr.d.line([(S(268), S(112)), (S(lerp(268, 372, k)), S(112))], fill=RED, width=S(5))
    pill(fr, "Maya", NAMES["Maya"], 440, 28, 1, 14, ink=WHITE)
    pill(fr, "Ousted!", RED, 440, 208, ease((t - 2.6) / 0.3), 18)
    pill(fr, "Sam runs the company!", GOLD, 190, 214, ease((t - 3.2) / 0.3), 18)
    cap(fr, "Last exec standing wins!", "A 7-coin Takeover can't be blocked or challenged.")
    return fr


SLIDES = [(slide1, 5.2), (slide2, 5.8), (slide3, 6.0), (slide4, 6.4), (slide5, 5.4)]
if __name__ == "__main__":
    kit_cli("ousted", SLIDES)
