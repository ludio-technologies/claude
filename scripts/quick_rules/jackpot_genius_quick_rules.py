#!/usr/bin/env python3
"""Quick Rules carousel for Jackpot Genius (green betting board, three teams)."""
from qr_kit import *

CLOUD = "https://res.cloudinary.com/liars-club/image/upload/"
WALL = art(CLOUD + "bluury_g2d8fc.jpg", 620)
MONEY = art(CLOUD + "Dark-Money_lxws8h.jpg", 620)
FELT, GREY = (40, 100, 46), (205, 205, 205)
_bb = art(CLOUD + "blueberry_lyvnxr.jpg", 300)
BLUEB = _bb.crop((52, 0, 252, 200))
TEAMS = [("Team Red", (238, 62, 52), art(CLOUD + "tomato_sl45qd.jpg", 120)),
         ("Team Blue", (102, 204, 204), BLUEB),
         ("Team Orange", (255, 165, 0), art(CLOUD + "orange_js2cvx.webp", 120))]
R, B, O = (t[1] for t in TEAMS)
Q = "How many bones are in the adult human body?"
ROWS = [("SMALLER", "x6", WHITE), ("150", "x3", O), ("190", "x2", R), ("210", "x3", B)]
BETS = [[O], [B], [R, O], [R, B]]          # who bet $100 on each row


def strip(fr, vals=None, gold=(), badges=None, y=276, h=78):
    """The three teams: avatar, name, one line."""
    for i, (name, col, av) in enumerate(TEAMS):
        x = 20 + 203.5 * i
        win = i in gold
        fr.rrect(x, y, 193, h, 12, PANEL, outline=GOLD if win else None, width=3)
        fr.im.paste(thumb(av, 54, 54, 27), (S(x + 10), S(y + (h - 54) / 2)), thumb(av, 54, 54, 27))
        f = font("Black", 15)
        tw = fr.textw(name, f)
        has = vals and vals[i]
        yy = y + (22 if has else h / 2)
        fr.rrect(x + 74, yy - 13, tw + 20, 26, 13, col)
        fr.text(x + 84 + tw / 2, yy, name, f, INK if i else WHITE)
        if has:
            fr.text(x + 74, y + 55, vals[i], font("Black", 22), GOLD if win else WHITE, "lm")
        if badges and i in badges:
            s, c, k = badges[i]
            pill(fr, s, c, x + 140, y + 6, k, 16)
        if win:
            crown(fr, x + 166, y + 56, 28)


def felt(fr, y=14, h=250):
    fr.rrect(20, y, 600, h, 14, FELT, outline=mix(FELT, WHITE, 0.35), width=2)


def rowy(i):
    return 92 + 45 * i


def rows(fr, chips=None, win=None, bets=None, amounts=False, head=True):
    if head:
        fr.text(320, 38, Q, font("Bold", 18), WHITE)
    for i, (g, mult, col) in enumerate(ROWS):
        y = rowy(i)
        on = win in (None, i)
        if i == win:
            fr.rrect(34, y - 23, 572, 46, 8, GOLD)
        c = (lambda v: v if on else mix(v, FELT, 0.55))
        fr.rrect(40, y - 18, 150, 36, 5, c(col))
        fr.text(115, y, g, font("Black", 19), INK if col != R else WHITE)
        fr.rrect(194, y - 18, 64, 36, 5, c(WHITE))
        fr.text(226, y, mult, font("Black", 19), INK)
        fr.rrect(262, y - 18, 338, 36, 5, c(WHITE))
        if amounts:
            amt = bets[i] if bets else 0
            for dx, s, bc in ((-64, "-", (238, 120, 112)), (64, "+", (110, 205, 140))):
                fr.rrect(431 + dx - 15, y - 13, 30, 26, 7, bc)
                fr.text(431 + dx, y - 1, s, font("Black", 20), INK)
            fr.text(431, y, f"${amt}", font("Black", 19), INK)
        elif chips:
            for j, cc in enumerate(BETS[i]):
                k = clamp01((chips - 0.25 * (i * 2 + j)) / 0.25)
                if k > 0.05:
                    rr = 17 * back(k)
                    x = 300 + 64 * j
                    fr.ellipse(x, y, rr, rr, cc, INK, 1.5)
                    if k > 0.8:
                        fr.text(x, y, "$100", font("Black", 12), INK)



def slide1(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 250, dark=0.3)
    fr.shadow_rrect(60, 36, 520, 120, 12, FELT, mix(FELT, WHITE, 0.4), 2)
    fr.text(82, 60, "Submit your guess!", font("Black", 19), WHITE, "lm")
    timer(fr, timer_str(45 - t), 500, 46)
    fr.text(82, 94, Q, font("Bold", 18), WHITE, "lm")
    fr.rrect(80, 112, 380, 34, 7, WHITE)
    s = "190"[:max(0, int((t - 1.2) * 4))]
    fr.text(94, 129, s + ("|" if t < 2.4 and int(t * 3) % 2 else ""), font("Bold", 19), INK, "lm")
    fr.rrect(472, 112, 92, 34, 7, (110, 205, 140))
    fr.text(518, 129, "Submit", font("Black", 16), INK)
    strip(fr)
    for i, (g, tm) in enumerate((("190", 3.2), ("210", 3.7), ("150", 4.2))):
        k = ease((t - tm) / 0.35)
        if k > 0.05:
            z = back(k)
            x = 117 + 203.5 * i
            fr.shadow_rrect(x - 56 * z, 212 - 30 * z, 112 * z, 60 * z, 10, TEAMS[i][1], WHITE, 2)
            if z > 0.9:
                fr.text(x, 212, g, font("Black", 30), INK if i else WHITE)
    Glide(("Sam", R), (W + 60, 340), [(2.7, (520, 132))], (W + 60, 340), 3.8).draw(fr, t)
    fr.caption("Guess the number together", "Your team submits one guess. Every answer is a number.")
    return fr


def slide2(t):
    fr = Frame()
    felt(fr)
    b = [0, 0, 100 if t > 1.8 else 0, 100 if t > 3.2 else 0]
    rows(fr, bets=b, amounts=True, head=t < 3.7)
    strip(fr)
    pill(fr, "Two different guesses", GOLD, 320, 42, ease((t - 3.7) / 0.3), 17)
    Glide(("Sam", R), (W + 60, 340), [(1.8, (497, rowy(2) + 6)), (3.2, (497, rowy(3) + 6))], (W + 60, 340), 4.4).draw(fr, t)
    fr.caption("Bet on two of the guesses", "Think every guess is too high? Bet on SMALLER instead.")
    return fr


def slide3(t):
    fr = Frame()
    felt(fr)
    res = t > 4.4
    rows(fr, chips=t - 0.5, win=2 if res else None, head=t < 2.8)
    strip(fr)
    pill(fr, "Answer: 206", GOLD, 320, 42, ease((t - 2.8) / 0.3), 22)
    pill(fr, "Too high!", RED, 510, rowy(3), ease((t - 3.6) / 0.3), 16)
    pill(fr, "Winner!", GREEN, 510, rowy(2), ease((t - 4.5) / 0.3), 16)
    fr.caption("Closest without going over wins", "210 is nearer to 206, but it's over. So 190 is the winner!")
    return fr


def slide4(t):
    fr = Frame()
    felt(fr)
    rows(fr, chips=99, win=2, head=False)
    pill(fr, "x2 pays $200", GREEN, 480, rowy(2), ease((t - 0.8) / 0.3), 18)
    b = {}
    if t > 1.6:
        b[0] = ("Bet: $200", GREEN, ease((t - 1.6) / 0.3))
        b[2] = ("Bet: $200", GREEN, ease((t - 1.9) / 0.3))
    if t > 3.0:
        b[0] = ("$200 + $300", GOLD, ease((t - 3.0) / 0.3))
    if t > 4.2:
        b[1] = ("Still has $200", WHITE, ease((t - 4.2) / 0.3))
    strip(fr, badges=b)
    pill(fr, "Answer: 206", GOLD, 320, 42, 1.0 if t < 3.0 else 0, 22)
    pill(fr, "Red's guess won: $300 bonus!", GOLD, 320, 42, ease((t - 3.0) / 0.3), 22)
    fr.caption("Get paid for winning bets", "You always get back at least $200, so you can't go broke.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, MONEY, 20, 14, 600, 250, dark=0.25)
    done = t > 2.6
    n = min(7, 1 + int(t / 0.36))
    confetti(fr, t, 2.8, h=250)
    if not done:
        fr.banner(f"Question {n} of 7", WHITE, 1.0, 139, size=34)
    fr.banner("Team Blue wins!", GOLD, (t - 2.8) / 0.4, 139, size=34)
    k = ease(t / 2.4)
    fin = (1900, 2600, 1400)
    vals = ["$" + f"{int((200 + (f - 200) * k) // 100 * 100):,}" for f in fin]
    strip(fr, vals, gold=(1,) if t > 3.0 else ())
    fr.caption("Most money after 7 questions wins", "Every team starts with $200 and gets paid after each question.")
    return fr


SLIDES = [(slide1, 5.8), (slide2, 5.6), (slide3, 6.4), (slide4, 6.2), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("jackpot_genius", SLIDES)
