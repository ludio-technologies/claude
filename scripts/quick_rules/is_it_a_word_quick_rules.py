#!/usr/bin/env python3
"""Quick Rules carousel for Is it a Word? Four players, so exactly two fake words:
Sam GRAPE (real), Priya BRANDIC (fake), Alex PLINTH (real), Maya VOLDER (fake).
Each word uses at most 3 vowels, 3 common (D G L N R S T) and 3 rare letters."""
from qr_kit import *

BASE = "https://res.cloudinary.com/liars-club/image/upload/"
I = BASE + "images/is_it_a_word/"
L = lambda c: art(I + c.lower() + ".png", 200)
GL = lambda c: art(I + "g_" + c.lower() + ".png", 200)
YL = lambda c: art(I + "y_" + c.lower() + ".png", 200)
BACKS = [art(BASE + f"images/picky_eaters/special/{c}.png", 200) for c in ("red", "green", "blue", "orange")]
WALL = art(BASE + "yellow_background_gxts9c.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
COL = dict(Sam=(210, 43, 43), Priya=(18, 184, 134), Alex=(34, 139, 230), Maya=(253, 126, 20))
WORDS = dict(Sam="GRAPE", Priya="BRANDIC", Alex="PLINTH", Maya="VOLDER")
REAL_C, FAKE_C = (78, 193, 208), (216, 50, 50)
VOW, COM = "AEIOU", "DGLNRST"
kind = lambda c: "v" if c in VOW else "c" if c in COM else "r"
for _w in WORDS.values():
    assert all(sum(kind(c) == k for c in _w) <= 3 for k in "vcr")


def who(n):
    return (n, COL[n])


def build(fr, t, name, letters, word, real, t0, step=0.35):
    """Nine letters in three groups; the word's letters fly up and turn face down."""
    assert sorted(kind(c) for c in letters) == ["c"] * 3 + ["r"] * 3 + ["v"] * 3
    hx = lambda i: 62 + i * 62 + (i // 3) * 10
    used, left = [], list(letters)
    for c in word:
        used.append(next(i for i, x in enumerate(left) if x == c))
        left[used[-1]] = None
    back_t = t0 + len(word) * step + 1.2
    back_im = BACKS[WHO.index(name)]
    for g, s in enumerate(("3 vowels", "3 common", "3 rare")):
        pill(fr, s, WHITE, hx(1 + 3 * g), 236, ease((t - 0.5 - 0.2 * g) / 0.3), 14)
    for i, c in enumerate(letters):
        k = back((t - 0.08 * i) / 0.35)
        if i in used:
            j = used.index(i)
            px, py = fly(t, t0 + j * step, (hx(i), 292), (320 + (j - (len(word) - 1) / 2) * 66, 138), 0.4)
            if t >= t0 + j * step:
                sq, front = flip_at(t, back_t + 0.08 * j)
                card(fr, back_im if front else L(c), px, py, 56, flip=sq)
                continue
        card(fr, L(c), hx(i), 292, 54, scale=k)
    pill(fr, f"{name}'s secret job: {'Real' if real else 'Fake'} Word", REAL_C if real else FAKE_C, 320, 56,
         ease((t - 0.9) / 0.3), 20, ink=INK if real else WHITE)
    return back_t


def slide1(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.06)
    bt = build(fr, t, "Sam", "AEIGRTPHW", "GRAPE", True, 1.8)
    pill(fr, "+5 points for 5 letters", GOLD, 320, 192, ease((t - bt - 0.7) / 0.3), 17)
    fr.caption("Some players make a real word", "Everyone gets 9 letters and a secret job. Longer words score more.")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, h=340, dark=0.06)
    bt = build(fr, t, "Priya", "AIODNRBCW", "BRANDIC", False, 1.7, 0.3)
    pill(fr, "+7 points for 7 letters", GOLD, 320, 192, ease((t - bt - 0.8) / 0.3), 17)
    fr.caption("Others make one up!", "With 4 players, there are always two fake words.")
    return fr


RX, RY, RW = 152, [94, 164, 234, 304], 42


def rows(fr, shown, t=0, flips=None):
    """shown: {name: set of face-up indices}; flips: [(name, index, time)]"""
    for r, n in enumerate(WHO):
        y = RY[r]
        fr.rrect(32, y - 32, 576, 64, 12, (214, 190, 112))
        f = font("Bold", 17)
        fr.rrect(42, y - 15, 92, 30, 15, COL[n])
        fr.text(88, y, n, f, WHITE)
        for j, c in enumerate(WORDS[n]):
            x = RX + 20 + j * 49
            ft = [q for nn, jj, q in (flips or []) if nn == n and jj == j]
            if ft and t >= ft[0]:
                sq, front = flip_at(t, ft[0])
                card(fr, L(c) if front else BACKS[r], x, y, RW, flip=sq, glow=GOLD if front and t < ft[0] + 2 else None)
            else:
                card(fr, L(c) if j in shown.get(n, ()) else BACKS[r], x, y, RW)


def hits(letter, guesser):
    return [(n, j) for n in WHO if n != guesser for j, c in enumerate(WORDS[n]) if c == letter]


assert hits("R", "Sam") == [("Priya", 1), ("Maya", 5)] and hits("L", "Priya") == [("Alex", 1), ("Maya", 2)]


def slide3(t):
    """Sam guesses R (+2), Priya guesses L (+2)."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.06)
    g1, g2 = 0.9, 4.0
    flips = [(n, j, g1 + 0.9 + 0.3 * k) for k, (n, j) in enumerate(hits("R", "Sam"))]
    flips += [(n, j, g2 + 0.9 + 0.3 * k) for k, (n, j) in enumerate(hits("L", "Priya"))]
    rows(fr, {}, t, flips)
    for r, g, c in ((0, g1, "R"), (1, g2, "L")):
        if t >= g:
            card(fr, GL(c), 576, RY[r], 42, scale=back((t - g) / 0.35))
            pill(fr, "+2", GOLD, 524, RY[r], ease((t - g - 1.6) / 0.3), 18)
    pill(fr, "Sam guesses R", WHITE, 320, 38, window(t, g1 + 0.1, g2 - 0.3), 18)
    pill(fr, "Priya guesses L", WHITE, 320, 38, ease((t - g2 - 0.1) / 0.3), 18)
    fr.caption("Take turns guessing letters", "Every match in other players' words flips up, for 1 point each.")
    return fr


def slide4(t):
    """Sam votes for the words that look real."""
    fr = Frame()
    table(fr, WALL, h=340, dark=0.06)
    # letters guessed so far, in turn order; your own letters never flip
    up = {n: {j for j, c in enumerate(WORDS[n]) if any(c == g and n != p for p, g in
              [("Sam", "R"), ("Priya", "L"), ("Alex", "D"), ("Maya", "N"), ("Sam", "I"), ("Priya", "A")])} for n in WHO}
    rows(fr, up)
    k = ease((t - 0.5) / 0.4)
    for n in ("Priya", "Alex", "Maya"):
        y = RY[WHO.index(n)]
        if t >= 2.0 and n == "Priya":
            pill(fr, "Real", REAL_C, 566, y, ease((t - 2.1) / 0.3), 17, ink=INK)
        elif t >= 3.0 and n != "Priya":
            pill(fr, "Fake", FAKE_C, 566, y, ease((t - 3.1) / 0.3), 17)
        else:
            pill(fr, "Real?", WHITE, 566, y, k, 16)
    pill(fr, "Sam picks the words that look real", WHITE, 320, 38, ease((t - 0.3) / 0.3), 18)
    Glide(who("Sam"), (W + 60, 330), [(2.0, (566, RY[1] + 4))], (W + 60, 340), 3.0).draw(fr, t)
    fr.caption("Vote: which words are real?", "Any word you don't pick counts as a vote for Fake.")
    return fr


def slide5(t):
    """PLINTH turns out real: Priya was right, Sam and Maya were fooled."""
    fr = Frame()
    table(fr, WALL, h=228, dark=0.06)
    up = {1: 1, 2: 1, 3: 1}
    for j, c in enumerate("PLINTH"):
        x = 320 + (j - 2.5) * 74
        if j in up:
            card(fr, L(c), x, 106, 64)
        else:
            sq, front = flip_at(t, 1.2 + 0.2 * j)
            card(fr, L(c) if front else BACKS[2], x, 106, 64, flip=sq)
    pill(fr, "Alex's word", COL["Alex"], 320, 38, 1, 17, ink=WHITE)
    pill(fr, "It's REAL!", REAL_C, 320, 204, back((t - 2.6) / 0.3) if t > 2.6 else 0, 24, ink=INK)
    k = ease((t - 3.4) / 0.3)
    k2 = ease((t - 4.4) / 0.3)
    votes = {0: "Voted Fake", 1: "Voted Real", 3: "Voted Fake"}
    seats(fr, [(n, "", votes.get(i, "Fooled two" if k2 else "")) for i, n in enumerate(WHO)], colors=COL)
    if k > 0:
        pill(fr, "+3", GOLD, 93 + 152.5, 312, k, 22)
    if k2 > 0:
        pill(fr, "+6", GOLD, 93 + 305, 312, k2, 22)
    for i in (0, 3):
        pill(fr, "Fooled!", FAKE_C, 93 + 152.5 * i, 312, k2, 15)
    fr.caption("Guess right, or fool the others", "3 points per correct guess, and 3 for each player you fool.")
    return fr


def slide6(t):
    """Discard 3+, refill to 3/3/3; three rounds; most points wins."""
    fr = Frame()
    table(fr, WALL, h=228, dark=0.06)
    confetti(fr, t, 4.6, h=228)
    old, new = "AEIGRTPHW", {1: "O", 5: "S", 8: "M"}
    out, refill = 1.3, 2.4
    for i, c in enumerate(old):
        x = 62 + i * 62 + (i // 3) * 10
        if i in new and t >= out:
            if t < out + 0.6:
                px, py = fly(t, out, (x, 108), (x, -70), 0.5)
                card(fr, L(c), px, py, 54)
            if t >= refill:
                px, py = fly(t, refill + 0.15 * list(new).index(i), (W + 60, 108), (x, 120), 0.5)
                card(fr, L(new[i]), px, py, 54, glow=GOLD if t > refill + 0.5 and t < 4.4 else None)
        else:
            lift = -12 if i in new and t > 0.7 else 0
            card(fr, L(c), x, 120 + lift, 54, glow=GOLD if lift else None)
    pill(fr, "Between rounds: swap 3 or more letters", WHITE, 320, 46, window(t, 0.2, 4.3), 18)
    pill(fr, "Round 3 is over. Priya wins!", GOLD, 320, 46, ease((t - 4.5) / 0.3), 20)
    f = t > 4.3
    seats(fr, [(n, s if f else "", "points" if f else "") for n, s in zip(WHO, (58, 71, 64, 49))], colors=COL, gold=(1,) if t > 4.6 else ())
    if not f:
        for i in range(4):
            fr.text(93 + 152.5 * i, 318, "Round 1 of 3" if t < out else "Round 2 of 3", font("Bold", 17), SUBTEXT)
    fr.caption("Most points after 3 rounds wins", "You always start a round with 3 of each kind of letter.")
    return fr


SLIDES = [(slide1, 6.4), (slide2, 6.8), (slide3, 7.2), (slide4, 5.4), (slide5, 6.4), (slide6, 6.8)]
if __name__ == "__main__":
    kit_cli("is_it_a_word", SLIDES)
