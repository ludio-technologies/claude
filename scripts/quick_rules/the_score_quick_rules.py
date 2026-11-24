#!/usr/bin/env python3
"""Quick Rules carousel for The Score (live act rules; only the 18 cards of the live set are used)."""
from party_kit import *

TS = CLOUD + "images/the_score/"
C = lambda n: art(TS + f"{n}.jpg")
REDBG = art(CLOUD + "red_background_zv8hku.jpg", 700)
BACK, WIN = C("cardback"), art(TS + "score_art_2.jpg", 600)
WHO = ["Sam", "Priya", "Alex", "Maya"]
HANDS = {"Sam": ("hacking", "gear", "stealth"), "Priya": ("disguise", "driving", "forgery"),
         "Alex": ("demolition", "fast_talk", "signals"), "Maya": ("break_and_enter", "contacts", "coercion")}
CRIMSON = (206, 16, 44)


def bg(fr, h=340, dark=0.1):
    table(fr, REDBG, 20, 14, 600, h, dark=dark)


def crew(fr, active=None, y=262, h=86, labels=None):
    for i, w in enumerate(WHO):
        cam(fr, w, 32 + 148 * i, y, 132, h, border=RED if w == active else None, label=(labels or {}).get(w), label_col=WHITE)


def slide1(t):
    fr = Frame()
    bg(fr)
    cards = ("disguise", "hacking", "demolition")
    for j, c in enumerate(cards):
        card(fr, C(c), 160 + 160 * j, 122, 136, scale=back((t - 0.15 * j) / 0.4))
    # real item line at the top and location line at the bottom of each card
    if t > 1.2:
        fr.rrect(160 - 71, 24, 142, 30, 6, None, outline=GOLD, width=4)
    if t > 2.2:
        fr.rrect(320 - 71, 190, 142, 30, 6, None, outline=GOLD, width=4)
    pill(fr, "The item", GOLD, 160, 242, window(t, 1.2, 3.2), 15)
    pill(fr, "The place", GOLD, 320, 242, window(t, 2.2, 3.2), 15)
    if t > 3.2:
        popup(fr, "Your crew will be stealing...", "diamonds from a bank vault!", ease((t - 3.2) / 0.3), x=130, y=246, w=380, col=(16, 16, 18))
    fr.caption("Plan your heist together", "Use three cards to decide what to steal, and from where.")
    return fr


def slide2(t):
    fr = Frame()
    bg(fr)
    for i, w in enumerate(WHO):
        cam(fr, w, 30 + 488 * (i % 2), 24 + 164 * (i // 2), 92, 156)
    pile(fr, BACK, 320, 184, 56, n=4) if t < 2.8 else None
    for i, w in enumerate(WHO):
        x, y = 30 + 194 * (i % 2), 24 + 164 * (i // 2)
        for j, c in enumerate(HANDS[w]):
            t0 = 0.4 + 0.18 * (j * 4 + i)
            if t >= t0:
                px, py = fly(t, t0, (320, 184), (x + 132 + 61 * j, y + 78), 0.4)
                fl, front = flip_at(t, t0 + 0.2, 0.25)
                card(fr, C(c) if front else BACK, px, py, 57, flip=max(fl, 0.05))
    pill(fr, "3 Talents each", GOLD, 320, 184, ease((t - 3.6) / 0.3), 20)
    fr.caption("Get your Talents", "12 of the 18 cards are split between the crew.")
    return fr


def flow(fr, act, deck_n, cur=None, t=0, t0=0, from_back=True):
    """Act | Current Card | Deck, as on the live board."""
    card(fr, C(act), 160, 124, 138)
    if deck_n:
        pile(fr, BACK, 480, 124, 132)
        fr.ellipse(548, 32, 16, 16, WHITE)
        fr.text(548, 32, str(deck_n), font("Black", 15), INK)
    if cur and t >= t0:
        x, y = fly(t, t0, (480, 124), (320, 124), 0.5)
        fl, front = flip_at(t, t0 + 0.1, 0.4)
        card(fr, C(cur) if front else BACK, x, y, 138, flip=max(fl, 0.05))


def slide3(t):
    fr = Frame()
    bg(fr)
    flow(fr, "act_1", 18 if t < 0.8 else 17, "hacking", t, 0.8)
    on = t > 1.8
    crew(fr, "Sam" if on else None)
    pill(fr, "Sam has Hacking!", GOLD, 110, 240, window(t, 1.8, 3.0), 15)
    speech(fr, "I'll loop the cameras so nobody sees us!", 176, 236, ease((t - 3.1) / 0.3), size=16, maxw=400)
    fr.caption("Flip a card, tell the story", "Is it your Talent? Say how it helps with the heist.")
    return fr


def slide4(t):
    fr = Frame()
    bg(fr)
    flow(fr, "act_2", 13 if t < 0.8 else 12, "technician", t, 0.8)
    n = {"Sam": 2, "Priya": 1, "Alex": 0, "Maya": 1}
    on = t > 2.6
    labels = {w: f"spoke {n[w]}x" for w in WHO} if 1.6 < t < 3.3 else None
    crew(fr, "Alex" if on else None, labels=labels)
    pill(fr, "Nobody has it!", WHITE, 320, 224, window(t, 1.5, 3.2), 15)
    speech(fr, "Their technician locks every door!", 394, 236, ease((t - 3.3) / 0.3), size=16, maxw=400)
    fr.caption("Nobody's Talent?", "Whoever has spoken the least takes over the story.")
    return fr


def slide5(t):
    fr = Frame()
    bg(fr, dark=0.45)
    has = ("helps", "almost helps", "helps", "almost helps", "helps")
    no = ("can't be used", "works against you", "can't be used", "works against you", "works against you")
    fr.text(80, 212, "You have", font("Black", 15), WHITE)
    fr.text(80, 231, "the Talent", font("Black", 15), WHITE)
    fr.text(80, 291, "Nobody", font("Black", 15), WHITE)
    fr.text(80, 310, "has it", font("Black", 15), WHITE)
    for i in range(5):
        t0 = 0.2 + 0.7 * i
        x = 180 + 94 * i
        card(fr, C(f"act_{i + 1}"), x, 104, 84, scale=back((t - t0) / 0.3) if t > t0 else 0.01)
        for s, y, good in ((has[i], 222, has[i] == "helps"), (no[i], 300, None)):
            if t > t0 + 0.25:
                col = GREEN if good else (236, 178, 70) if good is False else (206, 210, 220) if "can't" in s else (240, 120, 110)
                fr.rrect(x - 43, y - 29, 86, 58, 8, col)
                rows = wrap(fr, s, font("Black", 14), 72)
                for q, r in enumerate(rows):
                    fr.text(x, y + (q - (len(rows) - 1) / 2) * 17, r, font("Black", 14), INK)
    fr.caption("Every Act has a twist", "The Act tells you how the Talent plays out in your story.")
    return fr


def slide6(t):
    fr = Frame()
    bg(fr)
    pill(fr, "This is the final card!", WHITE, 480, 238, window(t, 0.1, 1.8), 16)
    if t < 3.4:
        card(fr, C("act_5"), 160, 124, 138)
    if t < 0.9:
        card(fr, BACK, 480, 130, 132) if t < 0.9 else None
    if t >= 0.9 and t < 3.4:
        x, y = fly(t, 0.9, (480, 124), (320, 124), 0.5)
        fl, front = flip_at(t, 1.0, 0.4)
        card(fr, C("disguise") if front else BACK, x, y, 138, flip=max(fl, 0.05))
    crew(fr, "Priya" if t > 1.9 else None)
    pill(fr, "Priya has Disguise!", GOLD, 480, 120, window(t, 1.9, 3.4), 16)
    if t >= 3.4:
        confetti(fr, t, 3.4, h=340)
        fr.shadow_rrect(150, 24, 340, 214, 14, (16, 16, 18), CRIMSON, 3)
        fr.paste(WIN, 196, 36, w=248)
        fr.text(320, 208, "Your crew wins!", font("Black", 25), WHITE)
        crew(fr, "Priya")
    fr.caption("The last card decides it", "Somebody's Talent? You win! If not, the heist falls apart.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.0), (slide3, 5.6), (slide4, 5.8), (slide5, 6.2), (slide6, 6.0)]
if __name__ == "__main__":
    kit_cli("the_score", SLIDES)
