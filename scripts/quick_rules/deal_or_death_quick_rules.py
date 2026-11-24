#!/usr/bin/env python3
"""Quick Rules carousel for Deal or Death. 7 players (the game's preset: 2 Executives, 3 Shareholders, Anarchist, Intern):
Executives Sam and Priya (12 paperclips each); Shareholders Alex, Maya, Jo; Anarchist Leo; Intern Kai."""
from roles_kit import *

DD = CLOUD + "images/deal_or_death/"
ROOM = art(DD + "banner.jpg", 700)
CARD = {n: art(DD + n + ".png") for n in "executive shareholder anarchist intern entrepreneur consultant".split()}
CLIP = art(DD + "paperclip.png", 120)
BOARDROOM = art(CLOUD + "secret_meeting_wqcyst.jpg", 700)
GREENBG = (0, 81, 59)
COL = {"executive": (216, 50, 50), "shareholder": (190, 110, 50), "anarchist": (244, 187, 68), "intern": (100, 149, 237),
       "entrepreneur": (80, 200, 120), "consultant": (242, 140, 40)}
BOARD = ["Alex", "Maya", "Leo", "Jo", "Kai"]
ROLE = dict(Sam="executive", Priya="executive", Alex="shareholder", Maya="shareholder", Jo="shareholder", Leo="anarchist", Kai="intern")


def back_card(fr, cx, cy, w, flip=1.0):
    card(fr, ROOM, cx, cy, w, w * 700 / 420, flip=flip, glow=WHITE, r=8)


def clips(fr, n, cx, cy, size=20, k=1.0, ink=WHITE):
    """'n' and a paperclip."""
    if k <= 0.05:
        return
    f = font("Black", max(5, int(size * k)))
    w = fr.textw(str(n), f)
    fr.text(cx - size * 0.55, cy, str(n), f, ink)
    fr.paste(CLIP, cx + w / 2 + size * 0.2, cy, size * 1.7 * k, center=True)


def slide1(t):
    fr = Frame()
    table(fr, BOARDROOM, h=344, dark=0.68)
    for i, n in enumerate(["Sam", "Priya"]):
        x = 92 + i * 130
        card(fr, CARD["executive"], x, 140, 112, scale=back((t - 0.2 * i) / 0.4), glow=COL["executive"], r=8)
        head(fr, n, x, 278, 30)
    for i, (n, r) in enumerate([("Alex", "shareholder"), ("Leo", "anarchist"), ("Kai", "intern")]):
        x = 350 + i * 104
        f, front = flip_at(t, 1.4 + 0.8 * i)
        if front:
            card(fr, CARD[r], x, 130, 90, flip=max(f, .05), glow=COL[r], r=8)
        else:
            back_card(fr, x, 130, 90, max(f, .05))
    pill(fr, "Everyone knows", WHITE, 157, 338, ease((t - 0.8) / 0.3), 15)
    pill(fr, "Board Members are secret", WHITE, 454, 338, ease((t - 1.2) / 0.3), 15)
    for i, (s, c, t0) in enumerate([("Shareholders: deal with the winner", (235, 160, 100), 2.0), ("Anarchist: make it a tie", COL["anarchist"], 2.8),
                                    ("Intern: help the Anarchist win", (150, 185, 250), 3.6)]):
        if t > t0:
            fr.text(454, 240 + i * 28, s, font("Black", 17), c)
    fr.caption("Two Executives want control", "Make more Deals with Shareholders than the other Executive!")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, BOARDROOM, h=344, dark=0.68)
    for x, e, b, s1, s2, t0 in [(34, "Sam", "Alex", "3 paperclips?", "Make it 4!", 1.3), (326, "Priya", "Leo", "Are you with me?", "Of course!", 2.2)]:
        fr.rrect(x, 30, 280, 190, 16, (0, 81, 59), outline=COL["executive"], width=3)
        k = ease((t - 0.5) / 0.6)
        for n, hx, sx in [(e, x + 74, x + 74), (b, x + 206, 0)]:
            if n == b:
                cx, cy = lerp([84 + 118 * BOARD.index(b)][0], hx, k), lerp(290, 158, k)
            else:
                cx, cy = hx, 158
            head(fr, n, cx, cy, 36)
        speech(fr, s1, x + 80, 84, ease((t - t0) / 0.3), size=15, maxw=130)
        speech(fr, s2, x + 206, 84, ease((t - t0 - 1.1) / 0.3), size=15, maxw=130)
        fr.rrect(x + 222, 20, 58, 26, 7, (241, 156, 90))
        fr.text(x + 251, 33, timer_str(120 - max(0, t - 1) * 4), font("Black", 15), WHITE)
    fr.text(34, 240, "Networking room", font("Black", 17), mix(GREENBG, WHITE, 0.7), "lm")
    for n in BOARD:
        if n not in ("Alex", "Leo"):
            head(fr, n, 84 + 118 * BOARD.index(n), 290, 34)
    fr.caption("Negotiate one on one", "Executives pick a new Board Member each round. 2 minutes each!")
    return fr


def slide3(t):
    """Maya spends a token on Kai; Kai still has one, so Kai's is spent on Maya."""
    fr = Frame()
    table(fr, BOARDROOM, h=344, dark=0.68)
    for n, x, o, r, t0 in [("Maya", 150, 490, "intern", 2.0), ("Kai", 490, 150, "shareholder", 3.6)]:
        head(fr, n, x, 92, 46)
    k1, k2 = t > 1.4, t > 3.0
    for x, spent, t0, tx in [(150, k1, 1.4, 490), (490, k2, 3.0, 150)]:
        bx = x - 62 if x < 300 else x + 62
        px, py = fly(t, t0, (bx, 60), (tx, 92), 0.5, arc=40)
        if t < t0 + 0.5:
            fr.ellipse(px, py, 20, 20, GOLD, outline=WHITE, width=2)
            fr.text(px, py, "T", font("Black", 20), INK)
    for x, r, t0 in [(150, "intern", 2.0), (490, "shareholder", 3.6)]:
        f, front = flip_at(t, t0)
        if t > t0 - 0.4:
            if front:
                card(fr, CARD[r], x, 258, 90, flip=max(f, .05), glow=COL[r], r=8)
            else:
                back_card(fr, x, 258, 90, max(f, .05))
    pill(fr, "Maya spends a token", GOLD, 320, 60, window(t, 0.4, 2.8), 16)
    pill(fr, "Revenge disclosure!", GOLD, 320, 60, ease((t - 2.8) / 0.3), 18)
    if t > 2.4:
        for i, r in enumerate(["Kai is", "the Intern"]):
            fr.text(206, 234 + i * 26, r, font("Black", 19), WHITE, "lm")
    if t > 4.0:
        for i, r in enumerate(["Maya is a", "Shareholder"]):
            fr.text(434, 234 + i * 26, r, font("Black", 19), WHITE, "rm")
    fr.caption("Spend your token to see a role", "They see yours too, if they still have a token to spend.")
    return fr


def slide4(t):
    """Sam offers Alex 5 and Leo 3. Alex asked for 4: Deal. Leo asked for 4: no Deal."""
    fr = Frame()
    table(fr, BOARDROOM, h=344, dark=0.68)
    head(fr, "Sam", 92, 150, 44)
    fr.text(92, 222, "Executive", font("Bold", 16), (255, 170, 160))
    for i, (n, off, ask, t0) in enumerate([("Alex", 5, 4, 0.5), ("Leo", 3, 4, 2.6)]):
        y = 94 + i * 162
        head(fr, n, 552, y, 40)
        ok = off >= ask
        for lab, v, x, tt, c in [("Offers", off, 240, t0, (150, 40, 40)), ("Wants", ask, 388, t0 + 0.6, (46, 60, 90))]:
            k = ease((t - tt) / 0.3)
            if k > 0.02:
                fr.rrect(x - 60, y - 44, 120, 84, 12, c, outline=WHITE, width=2)
                fr.text(x, y - 24, lab, font("Bold", 16), WHITE)
                clips(fr, v, x - 6, y + 12, 27, k)
        if t > t0 + 1.2:
            pill(fr, "Deal!" if ok else "No Deal", GREEN if ok else RED, 314, y + 58, ease((t - t0 - 1.2) / 0.3), 18)
    fr.caption("The Board Meeting", "Deals happen when the offer is at least what they asked for.")
    return fr


def slide5(t):
    """Shareholder Deals: Sam gets Alex and Jo, Priya gets Maya. 2-1, so Sam wins."""
    fr = Frame()
    table(fr, BOARDROOM, h=344, dark=0.68)
    confetti(fr, t, 3.0, n=40)
    for e, y, ds in [("Sam", 92, [("Alex", 0.5), ("Jo", 1.7)]), ("Priya", 212, [("Maya", 1.1)])]:
        win = e == "Sam" and t > 2.8
        fr.rrect(36, y - 54, 568, 110, 16, (0, 81, 59), outline=GOLD if win else COL["executive"], width=3)
        head(fr, e, 96, y - 8, 36)
        if win:
            crown(fr, 96, y - 46, 30)
        for j, (n, t0) in enumerate(ds):
            k = ease((t - t0) / 0.35)
            if k > 0.03:
                head(fr, n, 220 + j * 90, y - 8, 32 * k, tag=k > 0.8)
        c = sum(1 for _, t0 in ds if t > t0)
        fr.text(500, y - 8, str(c), font("Black", 40), GOLD if win else WHITE)
        fr.text(500, y + 26, "Shareholder Deal" + ("s" if c != 1 else ""), font("Bold", 15), SUBTEXT)
    if t > 3.0:
        pill(fr, "Sam wins, with Alex and Jo!", GOLD, 320, 290, ease((t - 3.0) / 0.3), 19)
    pill(fr, "Had they tied, the Anarchist would win", COL["anarchist"], 320, 332, ease((t - 4.0) / 0.3), 15)
    fr.caption("Most Shareholder Deals wins", "Shareholders win if they made a Deal with that Executive.")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.8), (slide3, 6.0), (slide4, 6.0), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("deal_or_death", SLIDES)
