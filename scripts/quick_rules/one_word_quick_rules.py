#!/usr/bin/env python3
"""Quick Rules carousel for One Word."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
Z = BASE + "images/zee_games/one_word/"
WALL = art(Z + "wallpaper.jpg", 700)
RAV, BAV = art(Z + "red_avatar.png"), art(Z + "blue_avatar.png")
PASS = art(BASE + "images/picky_eaters/special/pass.png")
R, B, Y = (216, 50, 50), (78, 193, 208), (255, 209, 102)
SAM, MAYA_ = ("Sam", R), ("Maya", (30, 130, 148))


def board(fr):
    table(fr, WALL, h=346, dark=0.45)


def pills(fr, teams, active):
    """team_pills without dimming the other team (its ink would go dark on dark)."""
    team_pills(fr, teams, y=26)
    fr.rrect(20 + 306 * active - 3, 23, 300, 42, 21, None, outline=WHITE, width=4)


def bubble(fr, s, x, y, w, h, col, k, right=False, size=30):
    """The banner's speech-bubble look."""
    if k <= 0.03:
        return
    z = back(k)
    w, h = w * z, h * z
    tx = x + (w * 0.3 if right else -w * 0.3)
    fr.d.polygon([(S(tx - 12), S(y + h / 2 - 3)), (S(tx + 12), S(y + h / 2 - 3)), (S(tx + (14 if right else -14)), S(y + h / 2 + 18))], fill=col)
    fr.rrect(x - w / 2, y - h / 2, w, h, 14, col)
    if z > 0.8:
        fr.text(x, y, s, fit(fr, s, "Black", size, w - 20), WHITE if sum(col) < 430 else INK)


def worth(fr, n, cx, cy, k=1.0):
    r = 27 * back(k) if k > 0 else 0
    if r > 2:
        fr.ellipse(cx, cy, r, r, Y, WHITE, 2)
        fr.text(cx, cy, str(n), font("Black", max(5, int(26 * back(k)))), INK)


def mark(fr, ok, cx, cy, r=14):
    fr.ellipse(cx, cy, r, r, GREEN if ok else RED, WHITE, 2)
    p = [(-6, 0), (-1, 6), (7, -6)] if ok else [(-5, -5), (5, 5), (0, 0), (5, -5), (-5, 5)]
    fr.d.line([(S(cx + a), S(cy + b)) for a, b in p], fill=WHITE, width=S(3))


def av(fr, img, cx, cy, w):
    im = thumb(img, w, w, w / 2)
    fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def slide1(t):
    fr = Frame()
    board(fr)
    av(fr, RAV, 170, 70, 88)
    av(fr, BAV, 470, 70, 88)
    for x, col, who, t0 in [(170, R, "Sam", 1.2), (470, B, "Maya", 1.8)]:
        on = t > t0
        fr.shadow_rrect(x - 62, 132, 124, 52, 14, mix(col, (0, 0, 0), 0.35) if on else col, WHITE, 2)
        fr.text(x, 158, "ME!", font("Black", 26), WHITE)
        if t > t0 + 0.4:
            pill(fr, f"{who} is the Cluegiver", col, x, 218, ease((t - t0 - 0.4) / 0.3), 16, ink=WHITE if col == R else INK)
    flip, front = flip_at(t, 2.8)
    word_card(fr, "PENGUIN" if front else "Password", 320, 296, 250 * flip + 4, 66, fill=WHITE if front else Y, size=30)
    if front:
        fr.text(320, 345, "Only the Cluegivers see it", font("Bold", 16), Y)
    Glide(SAM, (-140, 300), [(1.2, (196, 166))], (-140, 320), 2.4).draw(fr, t)
    Glide(MAYA_, (W + 60, 300), [(1.8, (496, 166))], (W + 60, 320), 2.8).draw(fr, t)
    fr.caption("Both teams chase the same password", "First to press ME! gives your team's clues for that word.")
    return fr


def slide2(t):
    fr = Frame()
    board(fr)
    pills(fr, [("Red", 0, R), ("Blue", 0, B)], 0)
    worth(fr, 10, 560, 112, (t - 0.2) / 0.3)
    fr.text(560, 154, "points", font("Bold", 15), Y)
    av(fr, RAV, 76, 120, 72)
    fr.text(76, 172, "Sam's clue", font("Bold", 15), WHITE)
    bubble(fr, "BIRD", 290, 114, 250, 70, R, (t - 0.8) / 0.35)
    if t < 3.3:
        typed(fr, "Red team: one guess", "Eagle", t, 2.0, 130, 208, 380, 6)
    else:
        word_card(fr, "EAGLE", 320, 246, 240, 66, size=30)
        mark(fr, False, 432, 216, 18)
        pill(fr, "Not it!", RED, 320, 318, ease((t - 3.5) / 0.3), 20)
    fr.caption("One clue, one guess", "The Cluegiver types one word. Teammates talk it over out loud.")
    return fr


def slide3(t):
    fr = Frame()
    board(fr)
    won = t > 4.3
    pills(fr, [("Red", 0, R), ("Blue", 9 if won else 0, B)], 1)
    bubble(fr, "BIRD", 180, 108, 190, 58, R, 1, size=26)
    fr.text(180, 160, "Eagle", font("Bold", 18), WHITE)
    mark(fr, False, 224, 160, 11)
    x, y = fly(t, 0.4, (320, 108), (560, 112), 0.6, 20)
    worth(fr, 10 if t < 1.1 else 9, x, y)
    pill(fr, "One point less", Y, 520, 160, window(t, 1.1, 2.4), 15)
    bubble(fr, "TUXEDO", 420, 108, 190, 58, B, (t - 1.8) / 0.35, right=True, size=26)
    if t > 4.0:
        fr.text(412, 160, "Penguin", font("Bold", 18), WHITE)
        mark(fr, True, 462, 160, 11)
    if 2.4 < t < 4.0:
        typed(fr, "Blue team: one guess", "Penguin", t, 2.6, 130, 208, 380, 8)
    if t >= 4.0:
        word_card(fr, "PENGUIN", 320, 250, 250, 70, size=32, outline=B, scale=back((t - 4.0) / 0.3))
        pill(fr, "+9 for Blue", B, 320, 320, ease((t - 4.4) / 0.3), 20)
    fr.caption("Miss? It passes to the other team", "Old clues stay up, so each new clue builds on the last.")
    return fr


LIST = [("ROCKET", 1), ("PILLOW", 1), ("BISHOP", 0), ("GUITAR", 1), ("VOLCANO", 1), ("CANOE", 0), ("PIRATE", 1), ("MUFFIN", 1), ("MARATHON", 0), ("TORNADO", 1)]


def slide4(t):
    fr = Frame()
    board(fr)
    n = max(0, min(10, int((t - 0.8) / 0.42) + (1 if t > 0.8 else 0)))
    got = sum(v for _, v in LIST[:n])
    pills(fr, [("Red", 29 + 2 * got, R), ("Blue", 16, B)], 0)
    timer(fr, timer_str(60 - 5.5 * max(0, min(t, 4.8) - 0.4)), 287, 72, hot=t > 4)
    for i in range(10):
        r, c = divmod(i, 5)
        x, y = 88 + 116 * c, 134 + 60 * r
        w, v = LIST[i]
        if i < n:
            fr.shadow_rrect(x - 54, y - 24, 108, 48, 9, R if v else (70, 50, 58))
            f = fit(fr, w, "Black", 17, 96)
            fr.text(x, y, w, f, WHITE if v else (190, 170, 176))
            if not v:
                tw = fr.textw(w, f) / 2 + 5
                fr.d.line([(S(x - tw), S(y)), (S(x + tw), S(y))], fill=(255, 80, 80), width=S(4))
        else:
            fr.rrect(x - 54, y - 24, 108, 48, 9, (52, 55, 78), outline=(96, 100, 130), width=2)
    nxt = LIST[n][0] if n < 10 else None
    if nxt:
        word_card(fr, nxt, 270, 290, 190, 66, size=26)
        card(fr, PASS, 430, 290, 68, glow=GOLD if not LIST[n][1] else None)
    else:
        pill(fr, "7 guessed: +14 for Red!", R, 320, 290, ease((t - 5.1) / 0.3), 24)
    fr.caption("Hit 25 to start the Lightning Rounds", "Each team gets 10 passwords, 60 seconds, 2 points per word.")
    return fr


def slide5(t):
    fr = Frame()
    board(fr)
    rb, bb = t > 1.2, t > 2.2
    for x, img, n, base, bonus, on, col, t0 in [(178, RAV, "Red", 29, 14, rb, R, 1.2), (462, BAV, "Blue", 16, 18, bb, B, 2.2)]:
        win = n == "Red" and t > 3.2
        ink = WHITE if n == "Red" else INK
        fr.rrect(x - 130, 66, 260, 270, 20, col, outline=GOLD if win else None, width=6)
        av(fr, img, x, 126, 92)
        fr.text(x, 194, str(base + (bonus if on else 0)), font("Black", 54), ink)
        fr.text(x, 246, f"Before lightning: {base}", font("Bold", 18), ink)
        if on:
            fr.text(x, 278, f"{bonus // 2} lightning words: +{bonus}", font("Bold", 18), ink)
        if win:
            crown(fr, x, 44, 52)
    confetti(fr, t, 3.2, n=40, h=346)
    fr.caption("Higher score wins!", "Both teams play a Lightning Round. Equal scores share the win.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.0), (slide3, 5.8), (slide4, 6.6), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("one_word", SLIDES)
