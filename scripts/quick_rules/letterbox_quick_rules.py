#!/usr/bin/env python3
"""Quick Rules carousel for Letterbox (co-op sibling of Betterbox, whose tile and keyboard helpers it reuses).
Secret word CANDY: TRAIN xxyxy, DANCE yggyx, CANDY ggggg on row 3 = 4 points."""
from qr_kit import *
import betterbox_quick_rules as bb
from betterbox_quick_rules import put, flip, tile_name, CHIP_G, CHIP_Y, CHIP_X, LIKE_GREEN, CREAM

SECRET = "CANDY"
wordle = lambda g: bb.wordle(g, SECRET)
assert (wordle("TRAIN"), wordle("DANCE"), wordle("CANDY"), wordle("DADDY")) == ("xxyxy", "yggyx", "ggggg", "xgxgg")
TEAM = (83, 141, 78)
SAM_, PRIYA_, ALEX_ = [(n, NAMES[n]) for n in ("Sam", "Priya", "Alex")]
T, G, BY = 46, 6, 28


def cell(r, c, cx=320):
    return cx + (c - 2) * (T + G), BY + T / 2 + r * (T + G)


def board(fr, t, rows, cx=320):
    """rows: [(word, flip_start or None)]"""
    w, h = 5 * T + 4 * G + 28, 6 * T + 5 * G + 28
    put(fr, "board", cx, BY - 14 + h / 2, w, h)
    for r in range(6):
        for c in range(5):
            x, y = cell(r, c, cx)
            if r < len(rows):
                word, st = rows[r]
                name = tile_name(wordle(word)[c], word[c])
                if st is None:
                    put(fr, name, x, y, T)
                else:
                    flip(fr, x, y, T, "blank", name, t - st - 0.12 * c)
            else:
                put(fr, "blank", x, y, T)


def slide1(t):
    fr = Frame()
    st = 2.8
    board(fr, t, [("TRAIN", st)])
    speech(fr, "Let's start with TRAIN!", 92, 70, window(t, 0.5, 5.2), maxw=130)
    speech(fr, "Ooh, good vowels", 548, 120, window(t, 1.3, 5.2), maxw=130)
    speech(fr, "Do it!", 100, 200, window(t, 2.0, 5.2))
    for (n, col), x, y in ((SAM_, 92, 118), (PRIYA_, 548, 168), (ALEX_, 100, 240)):
        fr.rrect(x - 38, y - 2, 76, 26, 13, col)
        fr.text(x, y + 11, n, font("Bold", 16), WHITE)
    pill(fr, "Guess 1 of 6", WHITE, 548, 40, ease((t - 0.2) / 0.3), 16)
    fr.caption("One secret word, six guesses", "Everyone works together, and there's no timer. Talk it over!")
    return fr


def slide2(t):
    """First to click ME! types; the guess is typed on the keyboard."""
    fr = Frame()
    me, card_out, kb_in = 1.3, 2.5, 2.65
    at = {c: 3.2 + 0.45 * i for i, c in enumerate("TRAIN")}
    enter = 5.7
    ck = 1 - ease((t - card_out) / 0.3)
    if ck > 0.02:
        cx, cy, w, h = 320, 178, 420 * ck, 270 * ck
        fr.shadow_rrect(cx - w / 2, cy - h / 2, w, h, 22 * ck, (48, 53, 65), outline=(80, 86, 100), width=2)
        fr.text(cx, cy - 92 * ck, "The typist", font("Black", max(5, int(28 * ck))), WHITE)
        fr.text(cx, cy - 56 * ck, "Who wants to be the typist?", font("Bold", max(5, int(17 * ck))), SUBTEXT)
        z = ck * (0.94 if 0 <= t - me < 0.15 else 1)
        fr.rrect(cx - 85 * z, cy + 14 * ck - 35 * z, 170 * z, 70 * z, 16 * ck, LIKE_GREEN, outline=WHITE, width=2)
        fr.text(cx, cy + 14 * ck, "ME!", font("Black", max(5, int(34 * z))), WHITE)
        if t < card_out:
            pill(fr, "Sam is the typist", TEAM, cx, cy + 92, (t - me - 0.15) / 0.3, 18, ink=WHITE)
    if t >= kb_in:
        pill(fr, "Sam is typing", TEAM, 320, 38, ease((t - kb_in) / 0.3), 17, ink=WHITE)
        cols = wordle("TRAIN")
        for i, c in enumerate("TRAIN"):
            cx = 320 + (i - 2) * 58
            if t < at[c]:
                put(fr, "blank", cx, bb.FIELD_Y, 50 * back((t - kb_in - 0.04 * i) / 0.3))
            elif t < enter:
                put(fr, tile_name("k", c), cx, bb.FIELD_Y, 50 * (1.12 - 0.12 * ease((t - at[c]) / 0.15)))
            else:
                flip(fr, cx, bb.FIELD_Y, 50, tile_name("k", c), tile_name(cols[i], c), t - enter - 0.1 - 0.12 * i)
        bb.draw_keyboard(fr, t, kb_in, False)
        if t >= enter + 0.8:                       # recolor the keys for this game's own guess
            for c, k in zip("TRAIN", cols):
                x, y, _ = bb.key_pos(c)
                put(fr, tile_name(k, c), x, y, bb.KEY)

    def tgt(ch):
        x, y, _ = bb.key_pos(ch)
        return x + 12, y + 12
    Glide(SAM_, (-140, 330), [(me, (374, 199))] + [(at[c], tgt(c)) for c in "TRAIN"] + [(enter, tgt("<"))], (-170, 360), enter + 1.0).draw(fr, t)
    Glide(PRIYA_, (W + 60, 90), [(me + 0.3, (394, 204))], (W + 80, 120), card_out + 0.2).draw(fr, t)
    fr.caption("The typist types each guess", "First to click ME! is the typist. Guesses must be real words.")
    return fr


EXPLAIN = dict(g=("{} is in the right spot", CHIP_G), y=("{} is in the word, but somewhere else", CHIP_Y), x=("{} is not in the word", CHIP_X))


def reading(fr, t, guess, notes, gap=1.15):
    """The hidden word on top, the guess flipping under it, one note per tile."""
    cols = wordle(guess)
    fr.text(320, 32, "THE SECRET WORD (hidden in the game)", font("Black", 14), (150, 156, 170))
    for j, ch in enumerate(SECRET):
        cx = 320 + (j - 2) * 58
        put(fr, "blank", cx, 76, 50)
        fr.text(cx, 77, ch, font("Black", 28), (200, 200, 210))
    fl = [0.8 + gap * i for i in range(5)]
    cur = max([i for i in range(5) if t >= fl[i] + 0.2], default=-1)
    for i, ch in enumerate(guess):
        cx = 320 + (i - 2) * 94
        flip(fr, cx, 186, 84, tile_name("k", ch), tile_name(cols[i], ch), t - fl[i], dur=0.36)
    if cur >= 0:
        s, col = notes[cur] if notes else (EXPLAIN[cols[cur]][0].format(guess[cur]), EXPLAIN[cols[cur]][1])
        cx = 320 + (cur - 2) * 94
        fr.d.polygon([(S(cx), S(236)), (S(cx - 9), S(248)), (S(cx + 9), S(248))], fill=col)
        pill(fr, s, col, 320, 298, (t - fl[cur] - 0.2) / 0.3, 20, ink=INK)
    return cols[cur] if cur >= 0 else None


def slide3(t):
    fr = Frame()
    c = reading(fr, t, "DANCE", None)
    fr.text(320, CAP_Y + 22, "Read the colors", font("Black", 30), WHITE)
    fr.chips([("Right spot", CHIP_G), ("Wrong spot", CHIP_Y), ("Not in word", CHIP_X)], "gyx".index(c) if c else -1)
    return fr


def slide4(t):
    fr = Frame()
    no = ("The word has only one D, so this is gray", CHIP_X)
    reading(fr, t, "DADDY", [no, ("A is in the right spot", CHIP_G), no, ("Here's the one real D!", CHIP_G), ("Y is in the right spot", CHIP_G)])
    fr.caption("Repeated letters", "Extra copies of a letter turn gray if the word has no more.")
    return fr


def slide5(t):
    """Solved on row 3: 4 points."""
    fr = Frame()
    st = 2.6
    confetti(fr, t, st + 1.0, x=495, w=135)
    board(fr, t, [("TRAIN", None), ("DANCE", 0.9), ("CANDY", st)], cx=220)
    for r in range(6):
        y = cell(r, 0)[1]
        on = r == 2 and t > st + 0.9
        fr.text(428, y, f"{6 - r} point{'s' if r < 5 else ''}", font("Black", 24 if on else 19),
                GOLD if on else WHITE if r >= (1 if t < 2.0 else 2) else (110, 116, 128), "mm")
    if t > st + 0.9:
        pill(fr, "Solved! +4", GOLD, 552, cell(2, 0)[1], (t - st - 0.9) / 0.3, 20)
    fr.caption("Solve it early for more points", "Everyone scores together. Miss all six and you get nothing.")
    return fr


def slide6(t):
    fr = Frame()
    bb_rows = [("TRAIN", None), ("DANCE", None), ("CANDY", None)]
    clk, out = 1.4, 2.2
    if t < out:
        board(fr, t, bb_rows)
        fr.text(88, 180, "The host clicks", font("Bold", 18), WHITE)
        fr.text(88, 204, "the top-left tile", font("Bold", 18), WHITE)
        Glide(("Priya", NAMES["Priya"]), (-140, 80), [(clk, (cell(0, 0)[0] + 4, cell(0, 0)[1] + 4))]).draw(fr, t)
    else:
        picked = 1 if t > 4.0 else None
        vote(fr, "Would you like to play another round?", ["Reset scores", "Keep scores", "I'M SO DONE"], picked, y=60)
        pill(fr, "Score so far: 4", GOLD, 320, 310, ease((t - 2.6) / 0.3) if t < 4.6 else 0, 18)
        pill(fr, "Next word! Score so far: 4", GOLD, 320, 310, ease((t - 4.7) / 0.3), 18)
        Glide(("Priya", NAMES["Priya"]), (-140, 100), [(4.0, vote_row(120, 60, 400, 1))], (W + 60, 250), 5.2).draw(fr, t)
    fr.caption("Keep playing for a higher score", "After each word, the host picks: keep the score, reset it, or stop.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 7.4), (slide3, 7.2), (slide4, 7.4), (slide5, 5.8), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("letterbox", SLIDES)
