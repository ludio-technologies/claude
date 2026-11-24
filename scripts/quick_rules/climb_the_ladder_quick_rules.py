#!/usr/bin/env python3
"""Quick Rules carousel for Climb the Ladder."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
L = lambda n: art(BASE + f"images/climb_the_ladder/{n}.png", 160)
WALL = art(BASE + "ladder_wallpaper_binz5j.jpg", 700)
BANNER = art(BASE + "ladder_climb_rtsvsl.jpg", 500)
NAVY = (14, 37, 69)
SKY = (133, 181, 215)
# name, secret number, answer, in the order the Judge (Sam) will click them
PICKS = [("Maya", 1, "A butterfly landing"), ("Sam", 4, "A ticking clock"), ("Priya", 8, "A motorcycle"),
         ("Leo", 6, "A vacuum cleaner"), ("Alex", 10, "A rocket launch")]
SPOT = [3, 0, 4, 2, 1]                       # where each pick sits on the table
POS = [(124, 136), (320, 136), (516, 136), (222, 222), (418, 222)]
ASK = "Describe a sound, from the least loud (1) to the most loud (11)."


def back_drop(fr, dark=0.15):
    table(fr, WALL, h=346, dark=dark)


def question(fr, y=34):
    fr.rrect(56, y - 18, 528, 36, 18, NAVY)
    fr.text(320, y, ASK, font("Bold", 16), WHITE)


def ladder(fr, done, score=None, y=44, pop=None):
    """The game's number row: blue = climbed, red = mistake."""
    prev = -1
    state = {}
    for i in range(done):
        n = PICKS[i][1]
        state[n] = "blue_" if n > prev else "red_"
        prev = n
    fr.rrect(34, y - 25, 572, 50, 14, mix(SKY, WHITE, 0.75))
    for n in range(1, 12):
        x = 60 + (n - 1) * 43
        im = L(f"{state.get(n, '')}{n}")
        z = 1.0 if pop is None or not state or n != PICKS[done - 1][1] else 1 + 0.25 * window(pop, 0, 0.5)
        fr.paste(im, x, y, 46 * z if n in state else 40, center=True)
    if score is not None:
        fr.rrect(530, y - 19, 3, 38, 1, NAVY)
        fr.text(570, y - 10, "SCORE", font("Black", 11), NAVY)
        fr.text(570, y + 9, str(score), font("Black", 24), RED)


def total(done):
    prev, s = -1, 0
    for i in range(done):
        s += PICKS[i][1] > prev
        prev = PICKS[i][1]
    return s


def answers(fr, done, t=9, last=None, t0=0.2):
    for i, (who, n, s) in enumerate(PICKS):
        x, y = POS[SPOT[i]]
        k = ease((t - t0 - 0.12 * i) / 0.3)
        if k <= 0.05:
            continue
        w, h = 184 * back(k), 68 * back(k)
        fr.shadow_rrect(x - w / 2, y - h / 2, w, h, 10, NAVY if i >= done else mix(NAVY, SKY, 0.35),
                        GOLD if last == i else None, 4)
        if k > 0.8:
            if i < done:
                fr.text(x, y - 11, s, fit(fr, s, "Bold", 18, 166), WHITE)
                fr.text(x, y + 14, f"{who} [{n}]", font("Black", 15), GOLD)
            else:
                fr.text(x, y, s, fit(fr, s, "Bold", 18, 166), WHITE)


def judge_tag(fr, x=320, y=312):
    pill(fr, "Sam is the Judge", NAMES["Sam"], x, y, 1, 17)


def slide1(t):
    fr = Frame()
    back_drop(fr)
    question(fr)
    k = ease((t - 0.5) / 0.35)
    if k > 0.05:
        z = back(k)
        fr.shadow_rrect(320 - 190 * z, 92 - 26 * z, 380 * z, 52 * z, 14, WHITE, NAVY, 2)
        if k > 0.8:
            fr.text(300, 92, "Priya, your number is", font("Black", 21), NAVY)
            fr.paste(L("blue_8"), 446, 93, 46, center=True)
    fr.rrect(64, 136, 512, 58, 16, mix(SKY, WHITE, 0.75))
    for n in range(1, 12):
        x = 100 + (n - 1) * 44
        on = n == 8 and t > 1.4
        fr.paste(L(f"blue_{n}" if on else n), x, 165, (46 if on else 40), center=True)
    fr.text(66, 208, "least loud", font("Black", 15), NAVY, "lm")
    fr.text(574, 208, "most loud", font("Black", 15), NAVY, "rm")
    if t > 1.8:
        typed(fr, "Submit input", "A motorcycle", t, 2.3, 130, 232, 380, 10)
    fr.caption("Answer to match your number", "Everyone gets a different secret number from 1 to 11.")
    return fr


def play(t, start, times):
    done = start + sum(t >= x for x in times)
    last = done - 1 if any(t >= x for x in times) else None
    pop = (t - max(x for x in times if t >= x)) if last is not None else None
    return done, last, pop


def slide2(t):
    fr = Frame()
    back_drop(fr)
    tm = [2.2, 4.0]
    done, last, pop = play(t, 0, tm)
    ladder(fr, done, total(done), pop=pop)
    answers(fr, done, t, last)
    if t < 2.2:
        judge_tag(fr)
    for i, x in enumerate(tm):
        pill(fr, f"{PICKS[i][1]}! +1 point", GREEN, 320, 312, window(t, x + 0.2, x + 1.7))
    Glide(SAM, (-140, 300), [(x, (POS[SPOT[i]][0] + 74, POS[SPOT[i]][1] + 6)) for i, x in enumerate(tm)],
          (-140, 330), 5.4).draw(fr, t)
    fr.caption("The Judge ranks the answers", "One volunteer clicks them from lowest to highest.")
    return fr


def tile(fr, name, x, y, w=104, h=52, hot=False):
    fr.shadow_rrect(x - w / 2, y - h / 2, w, h, 12, NAMES[name], GOLD if hot else None, 3)
    fr.text(x, y, name, font("Black", 18), WHITE)


def slide3(t):
    fr = Frame()
    back_drop(fr, 0.3)
    done = 2 + (t >= 2.0)
    ladder(fr, done, total(done), pop=t - 2.0 if t >= 2.0 else None)
    for x, s in ((34, "Ranking"), (326, "Waiting")):
        fr.rrect(x, 80, 280, 160, 16, mix(SKY, NAVY, 0.55), WHITE, 2)
        fr.text(x + 140, 100, s, font("Black", 18), WHITE)
    tile(fr, "Sam", 104, 144)
    fr.text(104, 182, "Judge", font("Bold", 14), WHITE)
    tile(fr, "Maya", 246, 144)
    tile(fr, "Leo", 538, 144)
    tile(fr, "Alex", 468, 208)
    x, y = fly(t, 2.8, (396, 144), (246, 208), 0.8, arc=0)
    s = PICKS[2][2]
    fr.shadow_rrect(220, 258, 200, 66, 10, NAVY if t < 2.0 else mix(NAVY, SKY, 0.35), GOLD if t >= 2.0 else None, 4)
    fr.text(320, 291 if t < 2.0 else 280, s, font("Bold", 18), WHITE)
    if t >= 2.0:
        fr.text(320, 305, "Priya [8]", font("Black", 15), GOLD)
    tile(fr, "Priya", x, y, hot=t > 2.6)
    speech(fr, "I can help now!", 112, 216, ease((t - 4.0) / 0.3), tail=None, maxw=110, size=15)
    Glide(SAM, (-140, 300), [(2.0, (388, 306))], (-140, 340), 3.4).draw(fr, t)
    fr.caption("Clicked players join the Judge", "Once your answer is clicked, help rank what's left.")
    return fr


def slide4(t):
    fr = Frame()
    back_drop(fr)
    tm = [1.6, 4.0]
    done, last, pop = play(t, 3, tm)
    ladder(fr, done, total(done), pop=pop)
    answers(fr, done, 9, last)
    pill(fr, "6 is lower than 8: no point", RED, 320, 312, window(t, 1.8, 3.6))
    pill(fr, "10 is higher: +1 point", GREEN, 320, 312, ease((t - 4.2) / 0.3))
    Glide(SAM, (-140, 300), [(x, (POS[SPOT[3 + i]][0] + 74, POS[SPOT[3 + i]][1] + 6)) for i, x in enumerate(tm)],
          (-140, 330), 5.2).draw(fr, t)
    fr.caption("Climb up to score", "Each higher number earns a point. A lower one earns nothing.")
    return fr


def slide5(t):
    fr = Frame()
    back_drop(fr)
    confetti(fr, t, 3.0, h=330)
    card(fr, BANNER, 120, 184, 150, 250, r=12)
    for i, (r, s, n) in enumerate([("Round 1", 4, "Sam"), ("Round 2", 3, "Alex"), ("Round 3", 5, "Priya")]):
        k = ease((t - 0.4 - 0.8 * i) / 0.35)
        if k <= 0.05:
            continue
        x, y = lerp(720, 222, k), 60 + i * 80
        hot = i == 2 and t > 3.0
        fr.shadow_rrect(x, y, 370, 66, 14, WHITE, GOLD if hot else NAVY, 5 if hot else 2)
        fr.text(x + 20, y + 24, r, font("Black", 20), NAVY, "lm")
        fr.text(x + 20, y + 48, f"Judge: {n}", font("Bold", 14), (90, 100, 120), "lm")
        fr.text(x + 348, y + 33, f"{s} of 5", font("Black", 26), RED if not hot else (190, 130, 0), "rm")
    pill(fr, "New best!", GOLD, 407, 316, ease((t - 3.0) / 0.3), 20)
    fr.caption("Beat your best as a group", "The score resets each round. Play as many as you like!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 6.0), (slide3, 5.6), (slide4, 6.0), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("climb_the_ladder", SLIDES)
