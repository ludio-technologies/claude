#!/usr/bin/env python3
"""Quick Rules carousel for Galaxy Brain."""
from party_kit import *

G = CLOUD + "images/galaxy_brain/"
SPACE, BLUEBG, JUDGE = art(CLOUD + "space_fqq78q.jpg", 700), art(CLOUD + "blue_b7aj5u.jpg", 500), art(CLOUD + "judge_agd8r1.jpg")
STAGE = [art(G + f"stage_{i}_m.png") for i in (1, 2, 3)]
SLOT = [art(CLOUD + f) for f in ("normal_brain_ndbx9i.png", "big_brain_rfz4tc.png", "galaxy_brain_qoxstd.png")]
NAVY, SKY = (0, 24, 97), (74, 134, 232)
PROMPT = "Bad idea for a parade theme"
MEME = [("Socks", "Maya"), ("Total silence", "Alex"), ("Other parades", "Sam")]
OPTS = ["Normal Brain", "Big Brain", "Galaxy Brain!", "Go Galactic!"]


def meme(fr, x, y, w, h, filled=(), names=(), glow=None, k=1.0, title=True):
    """The Galaxy Brain meme board: brains on the left, the Judge's picks on the right."""
    fr.rrect(x, y, w, h, 12, (70, 180, 245), outline=WHITE, width=3)
    top = 40 if title else 8
    if title:
        fr.text(x + w / 2, y + 22, PROMPT, fit(fr, PROMPT, "Black", 18, w - 20), NAVY)
    rh = (h - top - 4) / 3
    iw = min((rh - 6) * 16 / 9, w * 0.5)
    for i in range(3):
        ry = y + top + i * rh
        im = thumb(STAGE[i], iw, rh - 6, 8)
        fr.im.paste(im, (S(x + 8), S(ry)), im)
        cx0, cw = x + 14 + iw, w - iw - 22
        if i in filled:
            fr.rrect(cx0, ry, cw, rh - 6, 8, WHITE, outline=GOLD if glow == i else None, width=4)
            s, who = MEME[i]
            dy = 10 if i in names else 0
            fr.text(cx0 + cw / 2, ry + (rh - 6) / 2 - dy, s, fit(fr, s, "Black", 20, cw - 14), INK)
            if i in names:
                pill(fr, who, NAMES[who], cx0 + cw / 2, ry + (rh - 6) / 2 + 18, 1, 13, ink=WHITE, outline=None)
        else:
            im = thumb(SLOT[i], cw, rh - 6, 8)
            fr.im.paste(im, (S(cx0), S(ry)), im)


def slide1(t):
    fr = Frame()
    table(fr, SPACE, 20, 14, 600, 342, dark=0.45)
    fr.rrect(40, 66, 210, 216, 14, WHITE)
    fr.paste(JUDGE, 145, 174, 196, center=True)
    pill(fr, "Priya is the Judge", GOLD, 145, 310, (t - 0.4) / 0.3, 18)
    vote(fr, "Choose a prompt", [PROMPT, "Unlikely statue subjects", "Custom Prompt"], 0 if t >= 2.6 else None,
         ease((t - 0.8) / 0.3), x=272, y=86, w=330)
    Glide(("Priya", NAMES["Priya"]), (W + 60, 300), [(2.6, (578, 164))], (W + 60, 340), 4.2).draw(fr, t)
    fr.caption("The Judge picks a prompt", "A new Judge every round. Everyone else is a Thinker.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, SPACE, 20, 14, 600, 342, dark=0.45)
    if t < 2.8:
        typed(fr, PROMPT, "Total silence", t, 0.6, x=120, y=126, w=400, cps=9)
        pill(fr, "Alex writes an answer", NAMES["Alex"], 320, 80, 1, 18, ink=WHITE)
        pill(fr, "Submitted", GREEN, 320, 250, (t - 2.2) / 0.25, 16)
    else:
        pill(fr, "Where will the Judge put it?", NAMES["Alex"], 320, 48, 1, 18, ink=WHITE)
        vote(fr, "Alex predicts", OPTS, 1 if t >= 4.2 else None, 1, x=250, y=84, w=350)
        for i in range(3):
            im = thumb(STAGE[i], 130, 73, 8)
            fr.im.paste(im, (S(70), S(94 + i * 82)), im)
            if i == 1 and t >= 4.2:
                fr.rrect(68, 92 + i * 82, 134, 77, 9, None, outline=GOLD, width=4)
        Glide(("Alex", NAMES["Alex"]), (W + 60, 300), [(4.2, vote_row(250, 84, 350, 1))]).draw(fr, t)
    fr.caption("Answer, then predict", "Guess which level of the meme your answer will land in.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, SPACE, 20, 14, 600, 342, dark=0.45)
    ans = [("Other parades", 2, 4.2), ("Rain", None, 9), ("Socks", 0, 1.4), ("Total silence", 1, 2.8)]
    filled = [i for s, i, at in ans if i is not None and t >= at + 0.5]
    meme(fr, 40, 26, 340, 318, filled)
    fr.text(502, 50, "No names shown", font("Black", 17), WHITE)
    iw = min(((318 - 44) / 3 - 6) * 16 / 9, 170)
    for j, (s, i, at) in enumerate(ans):
        home = (502, 100 + j * 64)
        if i is None or t < at:
            text_card(fr, s, home[0] - 92, home[1] - 24, 184, 48, 18, k=(t - 0.1 * j) / 0.3)
    for j, (s, i, at) in enumerate(ans):
        if i is not None and at <= t < at + 0.5:
            x, y = fly(t, at, (502, 100 + j * 64), (40 + 14 + iw + (340 - iw - 22) / 2, 26 + 40 + i * (274 / 3) + 42), 0.5)
            text_card(fr, s, x - 80, y - 24, 160, 48, 18, outline=GOLD)
    Glide(("Priya", NAMES["Priya"]), (W + 60, 200), [(1.4, (560, 236)), (2.8, (560, 300)), (4.2, (560, 108))], (W + 60, 60), 5.2).draw(fr, t)
    fr.caption("The Judge builds the meme", "One answer each for Normal Brain, Big Brain and Galaxy Brain.")
    return fr


def row(fr, y, name, left, right, pts, k, col=GREEN):
    if k <= 0.05:
        return
    fr.shadow_rrect(348, y, 256, 92, 12, (16, 34, 92), SKY, 2)
    f = font("Black", 17)
    tw = fr.textw(name, f) + 22
    fr.rrect(358, y + 10, tw, 27, 13, NAMES[name])
    fr.text(358 + tw / 2, y + 23.5, name, f, WHITE)
    fr.text(358, y + 54, left, fit(fr, left, "Bold", 16, 160), SUBTEXT, "lm")
    fr.text(358, y + 76, right, fit(fr, right, "Bold", 16, 160), SUBTEXT, "lm")
    pill(fr, pts, col, 560, y + 24, (k - 0.6) / 0.4, 18)


def slide4(t):
    fr = Frame()
    table(fr, SPACE, 20, 14, 600, 342, dark=0.45)
    meme(fr, 36, 26, 296, 318, (0, 1, 2), (0, 1, 2), glow=1 if 0.5 < t < 2.2 else 0 if 2.2 <= t < 3.8 else None)
    row(fr, 30, "Alex", "Predicted: Big Brain", "Landed: Big Brain", "+1 +2", (t - 0.5) / 1.0)
    row(fr, 138, "Maya", "Predicted: Galaxy Brain", "Landed: Normal Brain", "+1", (t - 2.2) / 1.0)
    row(fr, 246, "Leo", "Predicted: Normal Brain", "Not in the meme", "0", (t - 3.8) / 1.0, (110, 116, 130))
    fr.caption("+1 for the meme, +2 for the spot", "Score for being picked, and more if you predicted your level.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, SPACE, 20, 14, 600, 342, dark=0.2)
    confetti(fr, t, 3.8)
    z = 1 + 0.04 * ease(t / 5)
    card(fr, STAGE[2], 190, 170, 290, scale=z, glow=GOLD if t > 1.4 else None)
    text_card(fr, MEME[2][0], 90, 262, 200, 62, 24, outline=GOLD)
    cam(fr, "Sam", 452, 30, 110, 100, border=GOLD if t > 0.8 else None)
    pill(fr, "Go Galactic!", GOLD, 507, 152, (t - 0.6) / 0.3, 20)
    for i, (s, at) in enumerate([("+1 in the meme", 1.6), ("+2 right prediction", 2.3), ("+3 went galactic", 3.0)]):
        pill(fr, s, GREEN, 494, 196 + i * 40, (t - at) / 0.3, 17)
    pill(fr, "6 points!", WHITE, 494, 326, (t - 3.8) / 0.3, 24)
    fr.caption("Go Galactic for +3 more", "Bet on being the Galaxy Brain. Once, until everyone has judged.")
    return fr


def slide6(t):
    fr = Frame()
    table(fr, SPACE, 20, 14, 600, 226, dark=0.45)
    confetti(fr, t, 3.6, h=226)
    fr.rrect(44, 36, 150, 160, 12, WHITE)
    fr.paste(JUDGE, 119, 104, 140, center=True)
    fr.text(119, 178, "Priya, the Judge", fit(fr, "Priya, the Judge", "Black", 16, 138), INK)
    for j, (n, s, at) in enumerate([("Alex", "Alex was right: +1", 0.8), ("Sam", "Sam was right: +1", 1.6)]):
        pill(fr, s, GREEN, 410, 66 + 52 * j, (t - at) / 0.3, 21)
    pill(fr, "Highest score wins!", GOLD, 410, 182, (t - 3.6) / 0.3, 22)
    p = 5 if t < 1.1 else 6 if t < 1.9 else 7
    k = window(t, 1.1, 3.4)
    seats(fr, [("Priya", p), ("Sam", 11), ("Alex", 8), ("Maya", 6), ("Leo", 4)], active=0 if t < 3.6 else None,
          gold=(1,) if t > 3.6 else (), badges={0: ("+1", GREEN, k)} if k and t < 3.4 else None)
    fr.caption("Judges score too", "The Judge gets +1 for every Thinker who predicted correctly.")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 5.6), (slide3, 5.6), (slide4, 5.8), (slide5, 5.6), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("galaxy_brain", SLIDES)
