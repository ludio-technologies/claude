#!/usr/bin/env python3
"""Quick Rules carousel for Phantom Ink (Phantom Ink League reuses these pieces)."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
P = BASE + "images/phantom_ink/"
WALL = art(P + "candles_wallpaper.jpg", 700)
Q = lambda n: art(P + f"phantom_ink_questions-{n}.png")
QBACK = art(P + "20210324-question_back.png")
YCLUE, BCLUE = art(P + "Card_Yellow_Clue.png"), art(P + "Card_Blue_Clue.png")
YEYE, BEYE = art(P + "Card_Yellow_EyeClue.png"), art(P + "Card_Blue_EyeClue.png")
NEXT, GUESS, SHH = [art(P + f"ActionCard_{n}_Colored.png") for n in ("AddLetter", "Guess", "Silencio")]
DISC = art(P + "ActionCard_Discard_Colored.png")
SUN, MOON = art(P + "Icon_SunTeam.png"), art(P + "Icon_MoonTeam.png")
YPAPER, BPAPER = [im.crop((20, 20, im.width - 20, im.height // 3)) for im in (YCLUE, BCLUE)]
SC, MC = (191, 155, 48), (104, 92, 190)
CREAM, DARK = (245, 232, 190), (44, 38, 30)


def qcard(fr, im, cx, cy, w, glow=None):
    """A black question card, outlined so it shows on the dark wallpaper."""
    h = w * im.height / im.width
    fr.rrect(cx - w / 2 - 3, cy - h / 2 - 3, w + 6, h + 6, 9, glow or (150, 134, 98))
    card(fr, im, cx, cy, w, glow=glow)


def icon(fr, img, cx, cy, w, col):
    fr.ellipse(cx, cy, w / 2 + 3, w / 2 + 3, col)
    im = thumb(img, w, w, w / 2)
    fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def who(fr, name, role, img, col, cx, cy, w=62):
    icon(fr, img, cx, cy, w, col)
    pill(fr, name, col, cx, cy + w / 2 + 14, 1, 14, ink=WHITE)
    fr.text(cx, cy + w / 2 + 37, role, font("Bold", 14), CREAM)


def tiles(fr, s, n, cx, cy, size=58, paper=YPAPER, bad=None, good=False, pop=1.0, total=None):
    """Letter tiles on the team's paper: first n letters of s shown; bad = wrong index."""
    total = total or len(s)
    gap = size + 8
    for i in range(total):
        x = cx + (i - (total - 1) / 2) * gap
        if i < n:
            k = pop if i == n - 1 else 1
            card(fr, paper, x, cy, size, size * 1.15, scale=max(0.0, back(k)), r=8,
                 glow=RED if i == bad else (GREEN if good else None))
            if k > 0.5:
                fr.text(x, cy, s[i], font("Black", round(size * 0.58)), DARK)
        else:
            fr.rrect(x - size / 2, cy - size * 0.575, size, size * 1.15, 8, None, outline=(120, 108, 84), width=2)


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.68)
    words = ["Compass", "Pillow", "Snowman", "Trumpet", "Anchor", "Cactus"]
    picked = t > 2.2
    cs = grid(fr, words, 2, 3, 150, 40, 340, 130, gap=10, size=20,
              fills={i: GOLD if picked and i == 2 else (CREAM if not picked else (110, 100, 80)) for i in range(6)},
              inks={i: DARK for i in range(6)}, glow=(2,) if picked else None)
    who(fr, "Sam", "Sun Spirit", SUN, SC, 84, 86, 76)
    who(fr, "Leo", "Moon Spirit", MOON, MC, 556, 86, 76)
    who(fr, "Priya", "Sun Medium", SUN, SC, 190, 252)
    who(fr, "Maya", "Moon Medium", MOON, MC, 450, 252)
    speech(fr, "What's the word?", 320, 216, ease((t - 3.0) / 0.25), size=16, tail=None)
    for c, tt, g in [(("Sam", SC), 1.5, (cs[2][0] - 48, cs[2][1] + 22)), (("Leo", MC), 2.0, (cs[2][0] + 36, cs[2][1] + 22))]:
        Glide(c, (-140, 330) if c[0] == "Sam" else (W + 60, 330), [(tt, g)], (-140, 330) if c[0] == "Sam" else (W + 60, 330), 3.0).draw(fr, t)
    fr.caption("The Spirits know the secret word", "They choose it together. Each team's Medium tries to guess it first.")
    return fr


def ask(t, team, medium, spirit, col, hand_ids, pick, keep, sub):
    """The Medium offers two questions, the Spirit keeps one."""
    fr = Frame()
    table(fr, WALL, h=346, dark=0.68)
    xs = [320 + (i - 3) * 78 for i in range(7)]
    spots = [(230, 122), (410, 122)]
    picks = [(pick[0], 0.9), (pick[1], 1.7)]
    for i, q in enumerate(hand_ids):
        if i not in pick or t < dict(picks)[i]:
            qcard(fr, Q(q), xs[i], 300, 60)
    for j, (i, pt) in enumerate(picks):
        if t >= pt:
            x, y = fly(t, pt, (xs[i], 300), spots[j], 0.5)
            w = lerp(60, 122, ease((t - pt) / 0.5))
            lost = j != keep and t > 3.6
            if lost:
                x, y = fly(t, 3.6, spots[j], (560 if j else 80, 202), 0.6)
                w = lerp(122, 40, ease((t - 3.6) / 0.6))
            qcard(fr, QBACK if lost and t > 4.0 else Q(hand_ids[i]), x, y, w, glow=GOLD if j == keep and t > 3.3 else None)
    who(fr, medium, f"{team} Medium", SUN if team == "Sun" else MOON, col, 80, 82)
    who(fr, spirit, f"{team} Spirit", SUN if team == "Sun" else MOON, col, 560, 82)
    pill(fr, "I'll answer this one!", GOLD, spots[keep][0], 228, ease((t - 3.5) / 0.3), 17)
    Glide((medium, col), (-140, 300), [(0.9, (xs[pick[0]] + 6, 310)), (1.7, (xs[pick[1]] + 6, 310))], (-140, 330), 2.6).draw(fr, t)
    Glide((spirit, col), (W + 60, 200), [(3.3, (spots[keep][0] + 24, 170))], (W + 60, 200), 4.4).draw(fr, t)
    fr.caption("Ask your Spirit two questions", sub)
    return fr


def slide2(t):
    return ask(t, "Sun", "Priya", "Sam", SC, ["001", "042", "006", "021", "031", "014", "026"], (1, 4), 0,
               "The Spirit answers just one. The other team can't see the question.")


def answer(t, team, medium, col, q, word, n, paper, clue, stop):
    """Next Letter, Next Letter, Silencio."""
    fr = Frame()
    table(fr, WALL, h=346, dark=0.68)
    qcard(fr, Q(q), 96, 118, 122)
    card(fr, clue, 236, 118, 96)
    times = [0.5] + [1.5 + 1.1 * i for i in range(n - 1)]
    shown = sum(t > x for x in times)
    pop = clamp01((t - times[max(0, shown - 1)]) / 0.3)
    end = times[-1] + 1.4
    tiles(fr, word, shown, 452, 118, 60, paper, pop=pop, total=n)
    hx = [250, 390]
    press = [x - 0.2 for x in times[1:]]
    lit = any(0 <= t - p < 0.5 for p in press)
    card(fr, NEXT, hx[0], 282, 82, glow=GOLD if lit else None, dim=0.5 if t > end else 0)
    card(fr, SHH, hx[1], 282, 82, glow=GOLD if t > end else None)
    who(fr, medium, f"{team} Medium", SUN if team == "Sun" else MOON, col, 80, 256)
    pill(fr, stop, WHITE, 452, 184, ease((t - end - 0.2) / 0.3), 16)
    Glide((medium, col), (-140, 330), [(p, (hx[0] + 12, 306)) for p in press] + [(end, (hx[1] + 12, 306))], (W + 60, 330), end + 1.4).draw(fr, t)
    fr.caption("Answers appear one letter at a time", "Stop with Silencio once you get it, so the other team learns less!")
    return fr


def slide3(t):
    return answer(t, "Sun", "Priya", SC, "042", "MELTS", 3, YPAPER, YCLUE, "Melts? Silencio!")


def eye(t, letters, medium):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.68)
    card(fr, BEYE, 110, 122, 116, scale=back((t - 0.2) / 0.4))
    fr.text(410, 52, "Sun's answer from earlier", font("Black", 19), CREAM)
    k = clamp01((t - 2.4) / 0.4)
    tiles(fr, letters, 3 + (t > 2.4), 410, 122, 70, YPAPER, pop=k if t > 2.4 else 1)
    pill(fr, "One more letter!", GOLD, 410, 194, ease((t - 2.8) / 0.3), 18)
    who(fr, medium, "Moon Medium", MOON, MC, 110, 272)
    fr.text(410, 248, "Then take your turn as usual", font("Black", 19), CREAM)
    for x, im in ((366, QBACK), (454, GUESS)):
        qcard(fr, im, x, 304, 50, glow=CREAM if t > 3.4 else None)
    Glide((medium, MC), (-140, 330), [(2.2, (436, 150))], (W + 60, 330), 3.6).draw(fr, t)
    fr.caption("Eye spaces reveal an extra letter", "Pick any past answer, from either Spirit, to see one more letter.")
    return fr


def miss(t, guess, bad, medium, size=44):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.68)
    card(fr, GUESS, 92, 110, 108, glow=GOLD)
    who(fr, medium, "Moon Medium", MOON, MC, 92, 250)
    fr.text(388, 56, f"Moon guesses {guess}", font("Black", 22), CREAM)
    n = max(0, min(bad + 1, int((t - 0.8) / 0.6) + (1 if t > 0.8 else 0)))
    end = 0.8 + 0.6 * bad
    tiles(fr, guess, n, 388, 130, size, BPAPER, bad=bad if t > end + 0.3 else None,
          pop=clamp01((t - 0.8 - 0.6 * (n - 1)) / 0.3))
    pill(fr, f"{guess[bad]} is wrong. Turn over!", RED, 388, 206, ease((t - end - 0.4) / 0.3), 20)
    pill(fr, f"But everyone saw {'-'.join(guess[:bad])}", WHITE, 388, 270, ease((t - end - 1.2) / 0.3), 18)
    fr.caption("Or guess the word", "Your guess shows letter by letter until one is wrong.")
    return fr


def finish(t, word, names, sub):
    fr = Frame()
    table(fr, WALL, h=346, dark=0.68)
    n = max(0, min(len(word), int((t - 0.5) / 0.35) + (1 if t > 0.5 else 0)))
    won = t > 0.5 + 0.35 * len(word) + 0.2
    tiles(fr, word, n, 320, 92, 62, YPAPER, good=won, pop=clamp01((t - 0.5 - 0.35 * (n - 1)) / 0.3))
    for nm, role, img, col, x, win in [(names[0], "Sun Medium", SUN, SC, 170, won), (names[1], "Moon Medium", MOON, MC, 470, False)]:
        who(fr, nm, role, img, col, x, 222, 96)
        if win:
            crown(fr, x, 154, 46)
    pill(fr, "Sun wins!", GOLD, 320, 232, ease((t - 0.7 - 0.35 * len(word)) / 0.3), 26)
    confetti(fr, t, 0.8 + 0.35 * len(word), n=40, h=346)
    fr.caption("First to guess the whole word wins!", sub)
    return fr


def slide6(t):
    return finish(t, "SNOWMAN", ("Priya", "Maya"), "If nobody gets it within 8 turns, both teams lose.")


def slide4(t):
    return eye(t, "MELT", "Maya")


def slide5(t):
    return miss(t, "SNOWBALL", 4, "Maya")


SLIDES = [(slide1, 4.8), (slide2, 5.4), (slide3, 5.8), (slide4, 5.0), (slide5, 5.8), (slide6, 5.6)]
if __name__ == "__main__":
    kit_cli("phantom_ink", SLIDES)
