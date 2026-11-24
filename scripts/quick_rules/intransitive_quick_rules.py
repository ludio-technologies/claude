#!/usr/bin/env python3
"""Quick Rules carousel for Intransitive."""
from tricks_kit import *

I = BASE + "images/intransitive/"
P = lambda team, k: art(I + f"piece_{team}_{k}.png", 240)
BLUE_, RED_ = (46, 91, 168), (216, 50, 50)
COL = {"Blue": BLUE_, "Red": RED_}
PAPER, LINE = (243, 238, 232), (40, 40, 40)
START = {"blue": {"R": ["B4", "C3", "D2"], "P": ["B5", "C4", "D3", "E2"], "S": ["C5", "D4", "E3"]},
         "red": {"R": ["F8", "G7", "H6"], "P": ["E8", "F7", "G6", "H5"], "S": ["E7", "F6", "G5"]}}
BX, BY, CS = 24, 16, 37.6
BEATS = {"R": "S", "S": "P", "P": "R"}
WORD = {"R": "Rock", "P": "Paper", "S": "Scissors"}


def sq(c):
    return BX + (ord(c[0]) - 65 + .5) * CS, BY + (9 - int(c[1]) + .5) * CS


def board(fr, hot=None, hot_k=0):
    fr.rrect(BX - 6, BY - 6, 9 * CS + 12, 9 * CS + 12, 8, PAPER)
    for i in range(9):
        for j in range(9):
            c = "ABCDEFGHI"[i] + str(j + 1)
            x, y = sq(c)
            home = {"A1": BLUE_, "I9": RED_}.get(c)
            fill = mix(WHITE, home, 0.28) if home else WHITE
            if hot and c in hot:
                fill = mix(WHITE, hot[c], hot_k)
            fr.d.rectangle([S(x - CS / 2), S(y - CS / 2), S(x + CS / 2), S(y + CS / 2)], fill=fill, outline=LINE, width=S(1))
            if home:
                fr.ellipse(x, y, 10, 10, None, outline=home, width=4)


def piece(fr, team, k, x, y, s=33, glow=None):
    if glow:
        fr.rrect(x - s / 2 - 3, y - s / 2 - 3, s + 6, s + 6, 9, glow)
    fr.paste(P(team, k), x, y, s, s, center=True)


def army(fr, pos, skip=()):
    for team in pos:
        for k, cs in pos[team].items():
            for c in cs:
                if c not in skip:
                    piece(fr, team, k, *sq(c))


def side(fr, active=None, gold=(), score=(0, 0)):
    for i, (nm, who) in enumerate((("Red", "Priya"), ("Blue", "Sam"))):
        seats(fr, [(nm, who, f"Rounds won: {score[1 - i]}")], active=0 if active == nm else None, y=14 + 240 * i, h=100,
              colors=COL, x0=400, w=216, gold=(0,) if nm in gold else ())


def go(fr, t, team, k, t0, a, b, glow=None):
    x, y = fly(t, t0, sq(a), sq(b), 0.5)
    piece(fr, team, k, x, y, glow=glow)


def note(fr, s, col, k, y=183, size=16, ink=None):
    pill(fr, s, col, 508, y, k, size, ink=ink)


def slide1(t):
    fr = Frame()
    board(fr, {"I9": RED_, "A1": BLUE_}, 0.35 + 0.35 * abs(math.sin(t * 2.5)) if t > 2.6 else 0.28)
    for n, (team, k, c) in enumerate((tm, k, c) for tm in START for k in START[tm] for c in START[tm][k]):
        z = back((t - 0.08 * n) / 0.3)
        if t > 0.08 * n:
            piece(fr, team, k, *sq(c), s=33 * max(0.1, z))
    pill(fr, "Blue's goal", BLUE_, sq("G9")[0] - 4, sq("G9")[1], ease((t - 2.6) / 0.3), 15)
    pill(fr, "Red's goal", RED_, sq("C1")[0] + 4, sq("C1")[1], ease((t - 3.4) / 0.3), 15)
    side(fr)
    note(fr, "10 pieces each", WHITE, window(t, 1.6, 99), 152)
    note(fr, "3 rock, 4 paper, 3 scissors", WHITE, window(t, 2.0, 99), 192, 14)
    cap(fr, "Race to the far corner", "Get any piece into your opponent's home corner to win the round.")
    return fr


def slide2(t):
    fr = Frame()
    opts = ["E4", "F4", "F3", "F2"]
    moved = t > 2.2
    board(fr, {c: GREEN for c in opts}, 0.7 * window(t, 0.9, 2.2))
    army(fr, START, skip=("E3", "E7"))
    go(fr, t, "blue", "S", 2.2, "E3", "F4", glow=GOLD if 0.5 < t < 2.9 else None)
    go(fr, t, "red", "S", 4.2, "E7", "E6", glow=GOLD if 3.5 < t < 4.9 else None)
    side(fr, "Blue" if t < 3.1 else "Red" if t < 5.0 else "Blue")
    Glide(SAM, (-140, 300), [(0.5, sq("E3")), (2.0, sq("F4"))], (-140, 300), 2.8).draw(fr, t)
    Glide(PRIYA, (W + 60, 120), [(3.5, sq("E7")), (4.1, sq("E6"))], (W + 60, 120), 5.0).draw(fr, t)
    note(fr, "Blue goes first", WHITE, window(t, 0.2, 1.9), 183)
    note(fr, "Straight or diagonal", GREEN, window(t, 2.1, 99), 183, ink=INK)
    cap(fr, "Move one piece, one square", "Go in any of the eight directions. You can't pass your turn.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, color=(52, 58, 74), h=344)
    for i, k in enumerate("RSP"):
        y, t0 = 72 + 114 * i, 0.5 + 1.6 * i
        v = BEATS[k]
        hit = t > t0 + 0.5
        fr.rrect(140 - 50, y - 50, 100, 100, 14, (62, 69, 88))
        fr.rrect(290 - 50, y - 50, 100, 100, 14, (62, 69, 88))
        if not hit:
            piece(fr, "red", v, 290, y, 88)
        elif t < t0 + 1.1:
            q = (t - t0 - 0.5) / 0.6
            piece(fr, "red", v, 290 + 60 * q, y, 88 * (1 - q) + 2)
        x, yy = fly(t, t0, (140, y), (290, y), 0.5)
        piece(fr, "blue", k, x, yy, 88, glow=GOLD if 0 < t - t0 < 1.2 else None)
        if t > t0 + 0.4:
            pill(fr, f"{WORD[k]} takes {WORD[v].lower()}", GOLD, 478, y, ease((t - t0 - 0.5) / 0.3), 18)
    cap(fr, "Capture the pieces you beat", "Move onto an enemy piece to take it: rock, paper, scissors rules.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, color=(52, 58, 74), h=344)
    cs = 104
    X = lambda c: 45 + cs * (c + .5)
    Y = lambda r: 30 + cs * (r + .5)
    around = {(0, 0): ("red", "P"), (0, 1): ("red", "R"), (0, 2): ("red", "S"), (2, 1): ("blue", "S"), (2, 2): ("blue", "P")}
    for r in range(3):
        for c in range(3):
            fr.d.rectangle([S(X(c) - cs / 2), S(Y(r) - cs / 2), S(X(c) + cs / 2), S(Y(r) + cs / 2)], fill=WHITE, outline=LINE, width=S(2))
    took = t > 4.9
    for (r, c), (tm, k) in around.items():
        if (r, c) == (0, 2) and took:
            continue
        piece(fr, tm, k, X(c), Y(r), 84)
    xy = fly(t, 4.4, (X(1), Y(1)), (X(2), Y(0)), 0.5)
    piece(fr, "blue", "R", *xy, 84, glow=GOLD)

    def cross(r, c, t0):
        if t0 < t < 4.4:
            q, z = back((t - t0) / 0.3), 8 * back((t - t0) / 0.3)
            x, y = X(c) + 32, Y(r) - 32
            fr.ellipse(x, y, 17 * q, 17 * q, INK, outline=WHITE, width=3)
            for d in (1, -1):
                fr.d.line([S(x - z), S(y - d * z), S(x + z), S(y + d * z)], fill=WHITE, width=S(5))
    cross(0, 0, 0.9), cross(0, 1, 1.7), cross(2, 1, 2.5), cross(2, 2, 2.6)
    for r, c in ((1, 0), (1, 2), (2, 0), (0, 2)):
        if 3.3 < t < 4.4:
            rr = 12 * back((t - 3.3) / 0.3)
            x, y = (X(c) + 32, Y(r) - 32) if (r, c) in around else (X(c), Y(r))
            fr.ellipse(x, y, rr + 4, rr + 4, WHITE)
            fr.ellipse(x, y, rr, rr, GREEN)
    for i, (s, col, t0) in enumerate((("Beats your rock", RED, 0.9), ("Same kind", RED, 1.7), ("Your own pieces", RED, 2.5), ("Open squares and prey", GREEN, 3.3))):
        pill(fr, s, col, 490, 74 + 72 * i, ease((t - t0) / 0.3), 18, ink=INK if col == GREEN else WHITE)
    cap(fr, "Pieces wall each other off", "You can't move onto your own pieces, or any you don't beat.")
    return fr


END = {"blue": {"R": ["C3"], "S": ["D5"]}, "red": {"R": ["H6"], "P": ["D7"]}}


def slide5(t):
    fr = Frame()
    won = t > 3.9
    board(fr, {"I9": GOLD}, 0.9 if won else 0.0) if won else board(fr)
    army(fr, END)
    if t < 2.2:
        go(fr, t, "blue", "P", 0.8, "G7", "H8", glow=GOLD)
    go(fr, t, "red", "S", 2.2, "B6", "B5", glow=GOLD if 1.8 < t < 2.8 else None)
    if t >= 2.2:
        go(fr, t, "blue", "P", 3.4, "H8", "I9", glow=GOLD if t > 3.2 else None)
    side(fr, None if won else "Red" if 1.4 < t < 2.8 else "Blue", gold=("Blue",) if t > 4.2 else (), score=(1 if t > 4.2 else 0, 0))
    note(fr, "Reached the corner!", GOLD, ease((t - 4.0) / 0.3), 165, 17)
    note(fr, "Blue wins the round", GOLD, ease((t - 4.5) / 0.3), 205, 15)
    if won:
        confetti(fr, t, 3.9, x=400, w=216, y=108, h=150, n=24)
    cap(fr, "First one there wins", "No legal move on your turn? You lose. Swap colors each round.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 5.8), (slide3, 6.2), (slide4, 6.0), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("intransitive", SLIDES)
