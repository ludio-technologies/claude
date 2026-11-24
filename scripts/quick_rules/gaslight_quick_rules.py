#!/usr/bin/env python3
"""Quick Rules carousel for Gaslight. 6 players, 2 Sneaks (Maya, Leo), Priya is the Beacon.
Live scoring: only Travelers who were right score, 10 x the number of right Travelers; every Sneak gets
10 x the number of wrong Travelers. Here 3 of 4 are right: Sam, Priya, Jo +30, Alex 0, Sneaks +10.
Earlier rounds (Sneaks / right): Alex+Leo / Sam Priya Jo; Sam+Priya / Maya Leo; Sam+Jo / Alex Maya;
Priya+Alex / Sam Maya Leo Jo = 110 50 30 80 70 90. Slide 4 is question 5, when the play-again vote comes."""
from roles_kit import *

CAVE, NIGHT = art(CLOUD + "dark_cave_background_bp6ykk.png", 700), art(CLOUD + "night_gj2zua.jpg", 700)
TRAV, SNEAK, BEACON = art(CLOUD + "traveler_fuimtp.jpg"), sq(art(CLOUD + "sneak_kztumo.png"), pad=-0.14), art(CLOUD + "gaslight_banner_r6oytr.jpg")
TC, SC, BC = (205, 127, 50), (60, 179, 113), (70, 120, 245)
CREAM = (255, 240, 219)
WHO = ["Sam", "Priya", "Alex", "Maya", "Leo", "Jo"]
OPTS = ["Playing cards", "Bicycles", "Vacuum cleaners"]


def slide1(t):
    fr = Frame()
    table(fr, NIGHT, h=344, dark=0.3)
    L = layout(WHO, 3, x=50, y=28, w=400, h=250, gap=14)
    for n in WHO:
        s = n in ("Maya", "Leo")
        wake = s and t > 1.0
        tile(fr, L[n], n, "open" if wake else "shut", border=SC if wake else None, icon=SNEAK if wake else None,
             ik=ease((t - 1.0) / 0.3), bg=(30, 34, 58), dim=0 if wake else 0.3)
        if not wake:
            zzz(fr, L[n][0] + 32, L[n][1] - 26, t + WHO.index(n) * .3)
    k = ease((t - 0.3) / 0.3)
    coin(fr, SNEAK, 530, 112, 120 * back(k) if k else 0, SC)
    pill(fr, "Sneak", SC, 530, 188, k, 18, ink=WHITE)
    kk = ease((t - 2.4) / 0.35)
    if kk:
        fr.rrect(462, 214, 136, 66, 12, CREAM, outline=INK, width=3)
        fr.text(530, 234, "The answer is", font("Bold", 15), INK)
        fr.text(530, 258, "Playing cards", font("Black", 18), (30, 120, 70))
    pill(fr, "2 of these 6 players are Sneaks", WHITE, 320, 318, ease((t - 1.3) / 0.3), 18)
    fr.caption("Some of you are Sneaks", "Sneaks know each other, and they know the right answer!")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, CAVE, h=344, dark=0.25)
    L = layout(WHO, 3, x=50, y=28, w=400, h=250, gap=14)
    pick = t > 2.2
    cyc = WHO.index("Priya") if pick else int(t * 5) % 3 * 2 % 6 if t > 0.4 else -1
    for i, n in enumerate(WHO):
        on = pick and n == "Priya"
        tile(fr, L[n], n, border=BC if on else GOLD if i == cyc and n not in ("Maya", "Leo") else None,
             icon=BEACON if on else None, ik=ease((t - 2.2) / 0.3))
    k = ease((t - 2.2) / 0.3)
    coin(fr, BEACON, 530, 130, 132 * back(k) if k else 0, BC)
    pill(fr, "Beacon of Light", BC, 530, 214, k, 16, ink=WHITE)
    pill(fr, "Priya is NOT a Sneak", GOLD, 320, 318, ease((t - 2.8) / 0.3), 20)
    fr.caption("You can trust the Beacon", "Each round, one Traveler is picked. Everyone knows who it is.")
    return fr


def question(fr, y=26, hot=None):
    fr.rrect(50, y, 540, 66, 14, CREAM, outline=INK, width=3)
    fr.text(320, y + 22, "Nintendo was founded in 1889.", font("Bold", 18), INK)
    fr.text(320, y + 46, "What did it originally make?", font("Black", 19), INK)


SAY = [(0.8, "Leo", "My grandma had a Nintendo bike!", 118), (2.2, "Maya", "Yes! I saw one in a museum.", 108), (3.8, "Priya", "I think it was cards...", 84)]


def slide3(t):
    fr = Frame()
    table(fr, CAVE, h=344, dark=0.25)
    question(fr)
    timer(fr, timer_str(96 - t), 524, 100)
    for i, o in enumerate(OPTS):
        fr.rrect(50 + i * 184, 138, 172, 44, 12, WHITE, outline=INK, width=2)
        fr.text(136 + i * 184, 160, o, font("Black", 17), INK)
    for i, n in enumerate(["Leo", "Sam", "Priya", "Alex", "Maya", "Jo"]):
        x = 74 + i * 98
        head(fr, n, x, 310, 34, border=BC if n == "Priya" else None)
        for t0, w, s, mw in SAY:
            if w == n:
                speech(fr, s, x, 238, ease((t - t0) / 0.3), size=15, maxw=mw)
    fr.caption("Argue about the answer", "You get 135 seconds. The Sneaks want you to pick a wrong one!")
    return fr


G = {"Sam": 0, "Priya": 0, "Jo": 0, "Alex": 1, "Maya": 1, "Leo": 1}


def slide4(t):
    fr = Frame()
    table(fr, CAVE, h=344, dark=0.25)
    question(fr)
    show, sc = t > 2.0, t > 3.2
    for i, o in enumerate(OPTS):
        x = 50 + i * 184
        good = show and i == 0
        fr.rrect(x, 104, 172, 168, 14, (208, 240, 215) if good else WHITE, outline=(30, 150, 80) if good else INK, width=4 if good else 2)
        fr.text(x + 86, 126, o, font("Black", 17), INK)
        for j, n in enumerate([m for m in WHO if G[m] == i]):
            k = ease((t - 0.8) / 0.3)
            if k:
                s = n in ("Maya", "Leo")
                fr.rrect(x + 22, 144 + j * 40, 128 * k, 32, 16, CAST[n])
                if k > 0.9:
                    fr.text(x + 86, 160 + j * 40, n + (" (Sneak)" if s and sc else ""), font("Black", 15), WHITE)
    for x, im, col, s, t0 in [(150, TRAV, TC, "3 right: +30 each", 3.4), (456, SNEAK, SC, "1 wrong: Sneaks +10", 4.8)]:
        k = ease((t - t0) / 0.3)
        if k:
            coin(fr, im, x - 88, 320, 54 * k, col)
            pill(fr, s, col, x + 44, 320, k, 18, ink=WHITE)
    pill(fr, "Correct!", GREEN, 136, 274, ease((t - 2.0) / 0.3), 15)
    for n, j, i in [("Sam", 0, 0), ("Priya", 1, 0), ("Jo", 2, 0), ("Maya", 1, 1), ("Leo", 2, 1)]:
        pill(fr, ["+30", "+10"][i], GOLD, 206 + 184 * i, 160 + j * 40, ease((t - [3.7, 5.1][i]) / 0.3), 13)
    fr.caption("Travelers score together", "Right Travelers get 10 per right Traveler. Sneaks, per wrong one.")
    return fr


B4 = [110, 50, 30, 80, 70, 90]
ADD = [30, 30, 0, 10, 10, 30]


def slide5(t):
    fr = Frame()
    table(fr, CAVE, h=230, dark=0.15)
    k = ease((t - 1.6) / 1.2)
    confetti(fr, t, 3.2, h=222, n=40)
    top = max(b + a for b, a in zip(B4, ADD))
    for i, n in enumerate(WHO):
        v = lerp(B4[i], B4[i] + ADD[i], k)
        x, h = 46 + i * 94, 12 + v * 1.0
        fr.rrect(x, 232 - h, 78, h, 8, CAST[n])
        fr.text(x + 39, 220 - h, str(int(round(v / 10) * 10)), font("Black", 20), GOLD if B4[i] + ADD[i] == top and t > 3 else WHITE)
    seats(fr, [(n, "") for n in WHO], y=254, h=44, gold=(0,) if t > 3 else ())
    pill(fr, "After question 5", WHITE, 540, 40, 1, 14)
    pill(fr, "Sam wins!", GOLD, 320, 332, ease((t - 3.2) / 0.3), 20)
    fr.caption("New roles every round", "Every 5 questions, vote to play on. The most points wins!")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.2), (slide3, 6.4), (slide4, 6.8), (slide5, 5.4)]
if __name__ == "__main__":
    kit_cli("gaslight", SLIDES)
