#!/usr/bin/env python3
"""Quick Rules carousel for Spy Noir. Round 1 (slides 1-4): Sam 4, Priya 7, Alex 1, Maya 6.
Slide 5 is round 2: Sam 1, Priya 8, Alex 4, Maya 6. Slide 6 is a later round."""
from tricks_kit import *

N = BASE + "images/spy_noir/"
ROLE = {k: art(N + f"Role_-_{k}_-_{f}.png", 300) for k, f in ((1, "Thug"), (4, "Femme_Fatale"), (6, "Puppet_Master"), (7, "Ringleader"), (8, "Double_Agent"))}
ACT = {k: art(N + f + "_2.png", 360) for k, f in (("shadow", "Shadow"), ("blackmail", "Blackmail"), ("extort", "Extort"), ("inform", "Inform"), ("bribe", "Bribe"))}
GUN, BACK = art(N + "The_Gun.png", 300), art(N + "Action_card_-_Background.png", 300)
TOP = {"shadow": "14567", "blackmail": "23678", "extort": "23478"}   # ranks on top of each card
TBL = (58, 52, 44)
WHO = ["Sam", "Priya", "Alex", "Maya"]
PX = seat_x(4)


def outlined(fr, im, x, y, w, **kw):
    card(fr, im, x, y, w, **kw)
    if not kw.get("glow"):
        ww, h = w * kw.get("scale", 1) * abs(kw.get("flip", 1)), w * kw.get("scale", 1) * im.height / im.width
        if ww > 4:
            fr.rrect(x - ww / 2, y - h / 2, ww, h, 6, None, outline=(150, 145, 135), width=2)


def red_x(fr, x, y, r, k):
    if k <= 0:
        return
    r *= back(k)
    for s in (-1, 1):
        fr.d.line([(S(x - r), S(y - r * s)), (S(x + r), S(y + r * s))], fill=RED, width=S(9))


def slide1(t):
    fr = Frame()
    table(fr, color=TBL)
    for i, w in enumerate(WHO):
        k = back((t - 0.3 - 0.25 * i) / 0.35)
        if i == 0:
            q, front = flip_at(t, 1.6)
            outlined(fr, ROLE[4] if front else BACK, PX[i], 122, 124, scale=k, flip=q)
        else:
            outlined(fr, BACK, PX[i], 122, 124, scale=k)
    pill(fr, "Only Sam sees this", WHITE, PX[0] + 14, 224, ease((t - 2.4) / 0.3), 14)
    seats(fr, [(w, "Rank 4" if i == 0 and t > 1.9 else "Rank ?") for i, w in enumerate(WHO)], h=80)
    cap(fr, "Get a secret rank, 1 to 8", "Everyone's is different. Find the highest rank that isn't you.")
    return fr


def slide2(t):
    """Priya (7) plays Shadow: used. Alex (1) plays Blackmail: failed."""
    assert "7" in TOP["shadow"] and "1" not in TOP["blackmail"]
    fr = Frame()
    table(fr, color=TBL, h=340)
    for x, who, key, t0, ok, col in ((170, "Priya", "shadow", 0.4, True, NAMES["Priya"]), (470, "Alex", "blackmail", 2.6, False, NAMES["Alex"])):
        if t < t0:
            continue
        xx, y = fly(t, t0, (x, 420), (x, 178), 0.5)
        outlined(fr, ACT[key], xx, y, 158)
        pill(fr, f"{who} has rank {7 if ok else 1}", col, x, 46, ease((t - t0 - 0.2) / 0.3), 16, ink=WHITE)
        if not ok:
            red_x(fr, x, 168, 44, ease((t - t0 - 1.3) / 0.3))
        elif t > t0 + 0.8:                      # ring the row of numbers on top
            fr.rrect(x - 74, y - 113, 136, 30, 8, None, outline=GREEN, width=3)
        if not ok and t > t0 + 0.8:             # ring the numbers down the side
            fr.rrect(x - 83, y + 10, 32, 100, 8, None, outline=RED, width=3)
        pill(fr, "7 is on top: used!" if ok else "1 is on the side: failed", GREEN if ok else RED, x, 322, ease((t - t0 - 1.0) / 0.3), 17)
    fr.rrect(0, CAP_Y - 6, W, H - CAP_Y + 6, 0, BG)
    cap(fr, "Play an action card", "Rank on top? It works. Rank on the side? It fails.")
    return fr


def slide3(t):
    """Priya's used cards: Shadow 14567, then Extort 23478 -> 47. Sam holds the 4."""
    both = "".join(c for c in TOP["shadow"] if c in TOP["extort"])
    assert both == "47"
    fr = Frame()
    table(fr, color=TBL, h=340)
    outlined(fr, ACT["shadow"], 130, 172, 150)
    two = t > 1.2
    if two:
        x, y = fly(t, 1.2, (330, 420), (330, 172), 0.5)
        outlined(fr, ACT["extort"], x, y, 150)
    pill(fr, "Priya used both", NAMES["Priya"], 230, 42, ease((t - 0.2) / 0.3) if two else 0, 16, ink=WHITE)
    if not two:
        pill(fr, "Priya used Shadow", NAMES["Priya"], 230, 42, 1, 16, ink=WHITE)
    fr.text(522, 92, "Priya could be", font("Bold", 18), SUBTEXT)
    lab = " ".join(TOP["shadow"]) if t < 2.0 else " ".join(both) if t < 4.0 else "7"
    f = font("Black", 34 if len(lab) > 5 else 44)
    fr.text(522, 132, lab, f, GOLD)
    if t > 2.9:
        outlined(fr, ROLE[4], 522, 238, 96, scale=back((t - 2.9) / 0.35))
    pill(fr, "Sam is the 4, so Priya is 7!", WHITE, 470, 326, ease((t - 4.0) / 0.3), 16)
    fr.rrect(0, CAP_Y - 6, W, H - CAP_Y + 6, 0, BG)
    cap(fr, "Every card is a clue", "Each card that works or fails narrows down a player's rank.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, color=TBL)
    seats(fr, [("Sam", "1 point" if t > 4.2 else "0 points"), ("Priya", "0 points"), ("Alex", "Their turn" if t < 1.9 else "0 points"), ("Maya", "0 points")],
          active=2, badges={0: ("+1", GREEN, window(t, 4.2, 6.2))})
    if t < 1.9:
        timer(fr, f"0:{10 - int(max(0, t)):02d}", 520, 30, hot=True)
    pill(fr, "Lap 2: Alex's turn just started", WHITE, 210, 60, window(t, 0.2, 1.9), 16)
    x, y = fly(t, 1.4, (PX[0], 280), (210, 122), 0.5)
    if t > 1.4:
        outlined(fr, GUN, x, y, 108)
    q, front = flip_at(t, 2.6)
    if True:  # Priya is a target from the start
        outlined(fr, ROLE[7] if front else BACK, 430, 122, 108, flip=q, glow=GOLD if t > 3.2 else None)
        pill(fr, "Priya", NAMES["Priya"], 430, 32, 1, 14, ink=WHITE)
    if t > 2.1:
        k = ease((t - 2.1) / 0.3)
        fr.d.line([(S(276), S(122)), (S(lerp(276, 364, k)), S(122))], fill=WHITE, width=S(4))
    pill(fr, "Highest rank in the game!", GREEN, 320, 224, ease((t - 3.4) / 0.3), 18)
    cap(fr, "Use your Gun to end the round", "Not on the first lap. Then on your turn, or 10 s into another's.")
    return fr


def slide5(t):
    """Round 2. Alex shoots Maya (6), but Priya has the 8."""
    fr = Frame()
    table(fr, color=TBL)
    R2 = [1, 8, 4, 6]
    up = t > 4.0
    k = window(t, 4.0, 6.0)
    sc = [2, 1, 0, 1] if up else [1, 0, 0, 0]
    for i, r in enumerate(R2):
        q, front = flip_at(t, 1.2 if i == 3 else 2.4)
        outlined(fr, ROLE[r] if front else BACK, PX[i], 118, 104, flip=q,
                 glow=GOLD if i == 1 and t > 3.0 else RED if i == 3 and t > 1.8 else None)
    pill(fr, "Alex shoots Maya", WHITE, 320, 32, window(t, 0.3, 2.6), 16)
    pill(fr, "Wrong! Priya is higher", RED, 320, 218, ease((t - 3.2) / 0.3), 18)
    seats(fr, [(w, f"{sc[i]} point" + ("" if sc[i] == 1 else "s")) for i, w in enumerate(WHO)],
          badges={i: ("+1", GREEN, k) for i in (0, 1, 3)} if k else None)
    cap(fr, "A miss helps everyone else", "Hit and you score 1. Miss and all the others score 1.")
    return fr


def slide6(t):
    """Later round: Sam goes from 2 to 4 with a hit plus Inform."""
    fr = Frame()
    table(fr, color=TBL)
    confetti(fr, t, 3.0, h=230)
    outlined(fr, GUN, 220, 112, 112, scale=back((t - 0.2) / 0.35))
    outlined(fr, ACT["inform"], 420, 112, 112, scale=back((t - 1.2) / 0.35))
    pill(fr, "Hit: +1", GREEN, 220, 216, ease((t - 0.7) / 0.3), 17)
    pill(fr, "Inform in hand: +1", GREEN, 420, 216, ease((t - 1.8) / 0.3), 17)
    s = 4 if t > 2.4 else 2
    won = t > 3.0
    seats(fr, [("Sam", f"{s} points"), ("Priya", "2 points"), ("Alex", "1 point"), ("Maya", "1 point")],
          gold=(0,) if won else (), badges={0: ("+2", GREEN, window(t, 2.4, 3.0))} if 2.4 < t < 3.0 else None)
    cap(fr, "First to 4 points wins!", "It's 5 points with 3 players, and 3 with 5 or 6 players.")
    return fr


SLIDES = [(slide1, 4.6), (slide2, 6.2), (slide3, 6.2), (slide4, 6.0), (slide5, 6.0), (slide6, 5.2)]
if __name__ == "__main__":
    kit_cli("spy_noir", SLIDES)
