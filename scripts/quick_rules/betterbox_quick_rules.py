#!/usr/bin/env python3
"""Render the Betterbox "Quick Rules" carousel: 6 looping GIFs that teach the game.

    /usr/bin/python3 scripts/quick_rules/betterbox_quick_rules.py            # render GIFs
    /usr/bin/python3 scripts/quick_rules/betterbox_quick_rules.py --sheets   # contact sheets
    /usr/bin/python3 scripts/quick_rules/betterbox_quick_rules.py --upload   # + Cloudinary

Output: scripts/quick_rules/out/betterbox/betterbox_<n>.gif (640x520, 15 fps).

The tiles, keys and the split board are the game's own art (scripts/letterbox/letterbox_art: g_/y_/x_
tiles, k_ keyboard keys and the k_x timeout tile, blank.png, betterbox_board.jpg - byte-identical to
images/zee_games/letterbox/ on Cloudinary).

One game runs through the slides. Secret word PLANT:
    Red  row 1  TRAIL  y x g x y   +1 (A)
    Blue row 1  BONES  x x y x x   +0
    Red  row 2  PLANT  g g g g g   +4 (P L N T; A was already green) +5 solve
"""
import math
from qr_common import *

ART = HERE.parent / "letterbox" / "letterbox_art"

SECRET = "PLANT"
RED_T, BLUE_T = (216, 50, 50), (78, 193, 208)       # team colours (gen_letterbox_assets RED / BLUE)
INK = (18, 18, 20)
CREAM = (245, 243, 236)
TIMER = (241, 156, 90)
# legend colours: the tiles' own, lifted a touch so dark chip text stays readable
CHIP_G, CHIP_Y, CHIP_X = (106, 170, 100), (201, 180, 88), (160, 163, 168)
LIKE_GREEN = (76, 175, 80)


def wordle(guess, secret=SECRET):
    """Exact Wordle colouring (greens first, then yellows consume what is left)."""
    cols = ["x"] * 5
    left = []
    for i, (g, s) in enumerate(zip(guess, secret)):
        if g == s:
            cols[i] = "g"
        else:
            left.append(s)
    for i, g in enumerate(guess):
        if cols[i] != "g" and g in left:
            cols[i] = "y"
            left.remove(g)
    return "".join(cols)


assert wordle("TRAIL") == "yxgxy"
assert wordle("BONES") == "xxyxx"
assert wordle("PLANT") == "ggggg"

# ------------------------------------------------------------------ art

_raw, _sized = {}, {}


def art(name):
    if name not in _raw:
        p = ART / (name + (".jpg" if name.endswith("board") else ".png"))
        _raw[name] = Image.open(p).convert("RGBA")
    return _raw[name]


def sized(name, w, h, alpha=1.0):
    key = (name, S(w), S(h), round(alpha, 2))
    if key not in _sized:
        im = art(name).resize((max(1, S(w)), max(1, S(h))), Image.LANCZOS)
        if name == "betterbox_board":      # round the corners to match the board's own frame
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], S(10), fill=255)
            im.putalpha(m)
        if alpha < 1:
            a = im.getchannel("A").point(lambda v: int(v * alpha))
            im.putalpha(a)
        _sized[key] = im
    return _sized[key]


def put(fr, name, cx, cy, w, h=None, alpha=1.0):
    h = w if h is None else h
    if w < 1 or h < 1:
        return
    im = sized(name, w, h, alpha)
    fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def tile_name(colour, letter):
    return f"{colour}_{letter.lower()}"


# ------------------------------------------------------------------ board

BT, BGAP, PAD, MID = 48, 6, 12, 24
HALF = 5 * BT + 4 * BGAP
BOARD_W = 2 * HALF + MID + 2 * PAD
BOARD_H = 4 * BT + 3 * BGAP + 2 * PAD
BOARD_X = (W - BOARD_W) / 2
BOARD_Y = 72
TURN_Y = BOARD_Y + BOARD_H + 34          # turn banners sit between the board and the caption


def cell(team, row, col):
    x0 = BOARD_X + PAD + (0 if team == "red" else HALF + MID)
    return x0 + col * (BT + BGAP) + BT / 2, BOARD_Y + PAD + row * (BT + BGAP) + BT / 2


def flip(fr, cx, cy, size, before, after, ft, dur=0.3):
    """Card flip about the horizontal axis: `before` squashes away, `after` opens up."""
    if ft < 0:
        put(fr, before, cx, cy, size)
    elif ft < dur:
        k = math.cos(math.pi * ft / dur)
        put(fr, before if k > 0 else after, cx, cy, size, size * abs(k))
    else:
        put(fr, after, cx, cy, size)


def draw_board(fr, t, guesses, active=None, step=0.12):
    """guesses: {(team, row): (word, flip_start)}; flip_start None = already shown."""
    put(fr, "betterbox_board", W / 2, BOARD_Y + BOARD_H / 2, BOARD_W, BOARD_H)
    if active:
        team, a = active
        if a > 0:
            x0 = BOARD_X + PAD - 6 + (0 if team == "red" else HALF + MID)
            col = mix((60, 60, 60), WHITE, a * (0.75 + 0.25 * math.sin(t * 6)))
            fr.rrect(x0, BOARD_Y + PAD - 6, HALF + 12, BOARD_H - 2 * PAD + 12, 9, None,
                     outline=col, width=2.5)
    for team in ("red", "blue"):
        for row in range(4):
            g = guesses.get((team, row))
            for c in range(5):
                cx, cy = cell(team, row, c)
                if not g:
                    put(fr, "blank", cx, cy, BT)
                    continue
                word, start = g
                cols = "kkkkk" if word == "XXXXX" else wordle(word)
                name = tile_name(cols[c], word[c])
                if start is None:
                    put(fr, name, cx, cy, BT)
                elif word == "XXXXX":        # timeout tiles pop in
                    k = back((t - start - c * 0.09) / 0.3)
                    put(fr, "blank", cx, cy, BT)
                    if t - start - c * 0.09 > 0:
                        put(fr, name, cx, cy, BT * k)
                else:
                    flip(fr, cx, cy, BT, "blank", name, t - start - c * step)


def clock(sec):
    sec = max(0, int(math.ceil(sec)))
    return f"{sec // 60}:{sec % 60:02d}"


def header(fr, t, red, blue, active=None, timer=None, urgent=0.0, bump=(0, 0)):
    """Team score pills at the edges, the hidden word in the middle, a timer by whoever's turn it is."""
    y, h, w = 16, 40, 118
    for team, score, x, col, txt in (("red", red, BOARD_X, RED_T, CREAM),
                                     ("blue", blue, BOARD_X + BOARD_W - w, BLUE_T, INK)):
        on = active == team
        b = bump[0] if team == "red" else bump[1]
        k = 1 + 0.12 * math.sin(math.pi * clamp01(b)) if 0 < b < 1 else 1
        fr.rrect(x, y + 3, w, h, h / 2, mix(BG, (0, 0, 0), 0.35))
        fr.rrect(x, y, w, h, h / 2, col, outline=WHITE if on else None, width=3 if on else 0)
        fr.text(x + 18, y + h / 2, team.upper(), font("Black", 17), txt, "lm")
        fr.text(x + w - 22, y + h / 2, str(score), font("Black", int(24 * k)), txt)
        if on and timer is not None:
            tw = 62
            tx = x + w + 8 if team == "red" else x - 8 - tw
            shake = 3 * math.sin(t * 50) * urgent
            tc = mix(TIMER, (230, 60, 60), urgent)
            fr.rrect(tx + shake, y + 5, tw, h - 10, 8, tc)
            fr.text(tx + tw / 2 + shake, y + h / 2, timer, font("Black", 18), WHITE)
    # the shared secret word: five hidden tiles
    s = 28
    x0 = W / 2 - (5 * s + 4 * 4) / 2
    for i in range(5):
        cx = x0 + i * (s + 4) + s / 2
        put(fr, "blank", cx, y + h / 2, s)
        fr.text(cx, y + h / 2 + 1, "?", font("Black", 16), (170, 170, 180))


def turn_banner(fr, team, a):
    if team == "red":
        fr.banner("Red's turn", RED_T, a, TURN_Y, text_col=CREAM, size=20)
    else:
        fr.banner("Blue's turn", BLUE_T, a, TURN_Y, text_col=INK, size=20)


# ------------------------------------------------------------------ slides

def slide1(t):
    """One secret word, split board, teams alternate."""
    fr = Frame()
    red_flip, blue_flip, swap = 1.5, 4.5, 3.3
    guesses = {}
    if t >= red_flip:
        guesses[("red", 0)] = ("TRAIL", red_flip)
    if t >= blue_flip:
        guesses[("blue", 0)] = ("BONES", blue_flip)
    team = "red" if t < swap else "blue"
    a = ease((t - 0.3) / 0.3) if team == "red" else ease((t - swap) / 0.3)
    draw_board(fr, t, guesses, active=(team, a))
    timer = clock(60 - max(0, t - 0.3)) if team == "red" else clock(60 - (t - swap))
    red = 1 if t >= red_flip + 2 * 0.12 + 0.15 else 0
    header(fr, t, red, 0, active=team, timer=timer,
           bump=((t - red_flip - 0.39) / 0.3, 0))
    if team == "red":
        turn_banner(fr, "red", ease((t - 0.3) / 0.3) * clamp01((swap - 0.1 - t) / 0.2))
    else:
        turn_banner(fr, "blue", ease((t - swap - 0.1) / 0.3))
    fr.caption("Two teams, one secret word",
               "Teams take turns. Red's guesses fill the left, Blue's the right.")
    return fr


# keyboard geometry (slide 2)
KEY, KGAP, WIDE = 46, 6, 70
KROWS = ["QWERTYUIOP", "ASDFGHJKL", "<ZXCVBNM>"]     # < = ENTER, > = backspace
KY = [164, 216, 268]
FIELD_Y, FIELD_T = 100, 50


def key_pos(ch):
    for r, row in enumerate(KROWS):
        if ch in row:
            widths = [WIDE if k in "<>" else KEY for k in row]
            x = W / 2 - (sum(widths) + KGAP * (len(row) - 1)) / 2
            for k, w in zip(row, widths):
                if k == ch:
                    return x + w / 2, KY[r], w
                x += w + KGAP


def draw_keyboard(fr, t, appear, recolour):
    i = 0
    known = dict(zip("TRAIL", wordle("TRAIL"))) if recolour else {}
    for row in KROWS:
        for ch in row:
            cx, cy, w = key_pos(ch)
            k = back((t - appear - 0.012 * i) / 0.3)
            i += 1
            if k <= 0.02:
                continue
            if ch in "<>":
                fr.rrect(cx - w * k / 2, cy - KEY * k / 2, w * k, KEY * k, 6 * k, (0, 0, 0),
                         outline=(86, 86, 96), width=2)
                if ch == "<":
                    fr.text(cx, cy + 1, "ENTER", font("Black", max(5, int(14 * k))), CREAM)
                else:  # backspace glyph
                    s = 9 * k
                    fr.d.polygon([(S(cx - 1.6 * s), S(cy)), (S(cx - 0.6 * s), S(cy - s)),
                                  (S(cx + 1.4 * s), S(cy - s)), (S(cx + 1.4 * s), S(cy + s)),
                                  (S(cx - 0.6 * s), S(cy + s))], fill=CREAM)
                continue
            col = known.get(ch, "k")
            put(fr, tile_name(col, ch), cx, cy, KEY * k)


def slide2(t):
    """The typist: first to click ME!, then types a real word on the keyboard."""
    fr = Frame()
    me_click, card_out, kb_in = 1.4, 2.6, 2.75
    typed = {"T": 3.4, "R": 3.85, "A": 4.3, "I": 4.75, "L": 5.2}
    enter = 5.8
    # --- phase 1: pick a typist
    ck = 1 - ease((t - card_out) / 0.3)
    if ck > 0.02:
        cx, cy, cw, ch = W / 2, 178, 420 * ck, 270 * ck
        fr.shadow_rrect(cx - cw / 2, cy - ch / 2, cw, ch, 22 * ck, (48, 53, 65),
                        outline=(80, 86, 100), width=2)
        fr.text(cx, cy - 92 * ck, "Pick Red's typist", font("Black", max(5, int(28 * ck))), WHITE)
        fr.text(cx, cy - 56 * ck, "First to click types the guesses.",
                font("Bold", max(5, int(17 * ck))), SUBTEXT)
        pressed = 0 <= t - me_click < 0.15
        bw, bh = 170 * ck * (0.94 if pressed else 1), 70 * ck * (0.94 if pressed else 1)
        by = cy + 14 * ck
        fr.rrect(cx - bw / 2, by - bh / 2 + 4, bw, bh, 16 * ck, (40, 100, 44))
        fr.rrect(cx - bw / 2, by - bh / 2, bw, bh, 16 * ck, LIKE_GREEN, outline=WHITE, width=2)
        fr.text(cx, by, "ME!", font("Black", max(5, int(34 * ck * (0.94 if pressed else 1)))), WHITE)
        if t >= me_click + 0.15:
            k = back((t - me_click - 0.15) / 0.3) * ck
            f = font("Black", max(5, int(18 * k)))
            s = "Sam types for Red"
            w2 = fr.textw(s, f) + 30 * k
            fr.rrect(cx - w2 / 2, cy + 88 * ck - 17 * k, w2, 34 * k, 17 * k, RED_T)
            fr.text(cx, cy + 88 * ck, s, f, CREAM)
    # --- phase 2: the keyboard
    tag = ease((t - kb_in) / 0.3)
    fr.banner("Sam is typing for Red", RED_T, tag, 34, text_col=CREAM, size=17)
    if t >= kb_in:
        cols = wordle("TRAIL")
        for i in range(5):
            cx = W / 2 + (i - 2) * (FIELD_T + 8)
            letter = "TRAIL"[i]
            k = back((t - kb_in - 0.04 * i) / 0.3)
            if t < typed[letter]:
                put(fr, "blank", cx, FIELD_Y, FIELD_T * k)
            elif t < enter:
                kk = 1.12 - 0.12 * ease((t - typed[letter]) / 0.15)
                put(fr, tile_name("k", letter), cx, FIELD_Y, FIELD_T * kk)
            else:
                flip(fr, cx, FIELD_Y, FIELD_T, tile_name("k", letter), tile_name(cols[i], letter),
                     t - enter - 0.1 - 0.12 * i)
        draw_keyboard(fr, t, kb_in, t >= enter + 0.8)

    def tgt(ch):
        x, y, w = key_pos(ch)
        return x + 15, y + 13
    stops = [(me_click, (W / 2 + 54, 199))] + [(typed[c], tgt(c)) for c in "TRAIL"] + [(enter, tgt("<"))]
    Glide(SAM, (-140, 330), stops, exit_to=(-170, 360), exit_at=enter + 1.0).draw(fr, t)
    Glide(PRIYA, (W + 60, 90), [(me_click + 0.25, (W / 2 + 70, 200))],
          exit_to=(W + 80, 120), exit_at=card_out + 0.2).draw(fr, t)
    fr.caption("The typist types each guess",
               "First to click ME! is the typist. Talk it over, then type a real word.")
    return fr


EXPLAIN = {
    "g": ("{} is in the word, in the right spot", CHIP_G),
    "y": ("{} is in the word, but somewhere else", CHIP_Y),
    "x": ("{} is not in the word", CHIP_X),
}


def slide3(t):
    """Reading the tiles: green / yellow / gray, one tile at a time."""
    fr = Frame()
    guess, cols = "TRAIL", wordle("TRAIL")
    flips = [0.8 + 1.15 * i for i in range(5)]
    # the secret word, peeked for the viewer
    fr.text(W / 2, 30, "THE SECRET WORD (hidden in the game)", font("Black", 14), (150, 156, 170))
    s, sy = 50, 76
    ring = {}
    for i, ch in enumerate(guess):
        if t >= flips[i] + 0.25 and cols[i] != "x":
            ring[SECRET.index(ch)] = (cols[i], t - flips[i] - 0.25)
    for j, ch in enumerate(SECRET):
        cx = W / 2 + (j - 2) * (s + 8)
        if j in ring:
            c, rt = ring[j]
            k = back(rt / 0.3)
            col = CHIP_G if c == "g" else CHIP_Y
            fr.rrect(cx - s / 2 - 3.5 * k, sy - s / 2 - 3.5 * k, s + 7 * k, s + 7 * k, 9, None,
                     outline=col, width=4)
        put(fr, "blank", cx, sy, s)
        fr.text(cx, sy + 1, ch, font("Black", 28), (200, 200, 210))
    # the guess, big
    T3, gy = 84, 188
    for i, ch in enumerate(guess):
        cx = W / 2 + (i - 2) * (T3 + 10)
        flip(fr, cx, gy, T3, tile_name("k", ch), tile_name(cols[i], ch), t - flips[i], dur=0.36)
    # what the last tile means
    cur = max([i for i in range(5) if t >= flips[i] + 0.2], default=-1)
    if cur >= 0:
        txt, col = EXPLAIN[cols[cur]]
        k = back((t - flips[cur] - 0.2) / 0.3)
        f = font("Black", max(5, int(21 * k)))
        msg = txt.format(guess[cur])
        w2 = fr.textw(msg, f) + 36 * k
        fr.rrect(W / 2 - w2 / 2, 296 - 20 * k, w2, 40 * k, 20 * k, col)
        fr.text(W / 2, 296, msg, f, (25, 25, 25))
        # point at the tile
        cx = W / 2 + (cur - 2) * (T3 + 10)
        fr.d.polygon([(S(cx), S(gy + T3 / 2 + 8)), (S(cx - 9), S(gy + T3 / 2 + 20)),
                      (S(cx + 9), S(gy + T3 / 2 + 20))], fill=col)
    fr.text(W / 2, CAP_Y + 22, "Read the colors", font("Black", 30), WHITE)
    chip = {"g": 0, "y": 1, "x": 2}[cols[cur]] if cur >= 0 else -1
    fr.chips([("Right spot", CHIP_G), ("Wrong spot", CHIP_Y), ("Not in word", CHIP_X)], chip)
    return fr


def ring(fr, cx, cy, col, t0, t, size=BT):
    p = 0.5 + 0.5 * math.sin((t - t0) * 7)
    fr.rrect(cx - size / 2 - 5, cy - size / 2 - 5, size + 10, size + 10, 9, None,
             outline=mix(col, WHITE, p), width=3.5)


def slide4(t):
    """Stealing: Red reads Blue's row as well as its own, then solves."""
    fr = Frame()
    solve = 4.6
    guesses = {("red", 0): ("TRAIL", None), ("blue", 0): ("BONES", None)}
    if t >= solve:
        guesses[("red", 1)] = ("PLANT", solve)
    draw_board(fr, t, guesses, active=("red", 1))
    solved = t >= solve + 4 * 0.12 + 0.3
    header(fr, t, 10 if solved else 1, 0, active="red", timer=clock(41 - t),
           bump=((t - solve - 0.78) / 0.3, 0))
    # 1. Blue's yellow N: ring it, then carry it down a row and across into Red's next row
    n_src, n_dst = cell("blue", 0, 2), cell("red", 1, 3)
    fly = 2.0
    if 0.6 <= t < fly + 0.1:
        ring(fr, *n_src, CHIP_Y, 0.6, t)
    if 0.8 <= t < 2.6:
        fr.banner("Blue's N is in the word", BLUE_T, ease((t - 0.8) / 0.3) * clamp01((2.6 - t) / 0.2),
                  TURN_Y, text_col=INK, size=20)
    # planned letters for Red's row 2 (neutral typed tiles) until the real row flips in
    plan = {}
    if t >= fly:
        k = ease((t - fly) / 0.9)
        k1, k2 = clamp01(k / 0.3), clamp01((k - 0.3) / 0.7)
        x = lerp(n_src[0], n_dst[0], ease(k2))
        y = lerp(n_src[1], n_dst[1], ease(k1))
        plan[3] = ("y_n", x, y, 1.0) if k < 1 else ("k_n", x, y, 0.8)   # a copy of Blue's tile in flight
    # 2. Red's own clues: A stays put, L and T move
    own = [(2, "A", 0, 3.0, CHIP_G), (1, "L", 4, 3.35, CHIP_Y), (4, "T", 0, 3.7, CHIP_Y)]
    for col, letter, src_col, st, rc in own:
        if st - 0.4 <= t < st + 0.35:
            ring(fr, *cell("red", 0, src_col), rc, st - 0.4, t)
        if t >= st:
            x, y = cell("red", 1, col)
            plan[col] = ("k_" + letter.lower(), x, y, 0.8 * clamp01((t - st) / 0.15))
    if 2.9 <= t < solve:
        fr.banner("Plus Red's own A, L and T", RED_T, ease((t - 2.9) / 0.3) * clamp01((solve - t) / 0.2),
                  TURN_Y, text_col=CREAM, size=20)
    for col, (name, x, y, a) in plan.items():
        if t < solve + col * 0.12 and a > 0.02:
            put(fr, name, x, y, BT * (1 + 0.12 * (1 - clamp01(a / 0.8))), alpha=a)
    if t >= solve + 0.8:
        fr.banner("Red solved it: PLANT", RED_T, ease((t - solve - 0.8) / 0.3), TURN_Y,
                  text_col=CREAM, size=20)
    fr.caption("Steal the other team's clues",
               "Both halves are open, so their colors help you too.")
    return fr


SCORE_STEP = 0.55


def slide5(t):
    """Scoring: +1 for each new green, +5 for the solve."""
    fr = Frame()
    start = 0.9
    guesses = {("red", 0): ("TRAIL", None), ("blue", 0): ("BONES", None),
               ("red", 1): ("PLANT", start)}
    draw_board(fr, t, guesses, step=SCORE_STEP)
    new_green = [True, True, False, True, True]          # A was already green on row 1
    red = 1
    badges = []
    for i in range(5):
        bt = start + i * SCORE_STEP + 0.3
        if t >= bt:
            if new_green[i]:
                red += 1
            badges.append((i, bt))
    solve_t = start + 4 * SCORE_STEP + 0.9
    if t >= solve_t + 0.15:
        red += 5
    last = max([bt for i, bt in badges if new_green[i]], default=-9)
    bump = max(clamp01((t - last) / 0.3) if t - last < 0.3 else 0,
               clamp01((t - solve_t - 0.15) / 0.3) if 0 < t - solve_t - 0.15 < 0.3 else 0)
    header(fr, t, red, 0, active="red", timer=clock(37), bump=(bump, 0))
    for i, bt in badges:
        cx, cy = cell("red", 1, i)
        k = back((t - bt) / 0.3)
        bx, by = cx, cy + BT / 2 + BGAP / 2 + 12      # just under the tile, on the empty row
        if new_green[i]:
            fr.ellipse(bx, by + 2, 15 * k, 15 * k, mix(BG, (0, 0, 0), 0.4))
            fr.ellipse(bx, by, 15 * k, 15 * k, CHIP_G, outline=WHITE, width=2)
            fr.text(bx, by, "+1", font("Black", max(5, int(14 * k))), WHITE)
        else:
            fr.ellipse(bx, by, 15 * k, 15 * k, (110, 112, 118), outline=WHITE, width=2)
            fr.text(bx, by, "0", font("Black", max(5, int(14 * k))), WHITE)
    # the A that was found earlier: point back at it
    a_t = start + 2 * SCORE_STEP + 0.3
    if a_t <= t < solve_t:
        ax, ay = cell("red", 0, 2)
        p = 0.5 + 0.5 * math.sin((t - a_t) * 8)
        fr.rrect(ax - BT / 2 - 5, ay - BT / 2 - 5, BT + 10, BT + 10, 9, None,
                 outline=mix(CHIP_G, WHITE, p), width=3.5)
        fr.banner("A was already green: no point", (150, 152, 158), ease((t - a_t) / 0.3)
                  * clamp01((solve_t - 0.1 - t) / 0.2), TURN_Y, size=19)
    fr.banner("Solved! +5", CHIP_G, ease((t - solve_t) / 0.3), TURN_Y, size=22)
    fr.caption("New greens score points",
               "+1 for each new green letter, +5 for solving. Most points wins.")
    return fr


def slide6(t):
    """60 seconds a turn; time out and your row is XXXXX."""
    fr = Frame()
    out = 4.0
    passed = out + 1.1
    guesses = {("red", 0): ("TRAIL", None)}
    if t >= out:
        guesses[("blue", 0)] = ("XXXXX", out + 0.1)
    team = "blue" if t < passed else "red"
    a = 1 if team == "blue" else ease((t - passed) / 0.3)
    draw_board(fr, t, guesses, active=(team, a))
    if team == "blue":
        timer = clock(4.0 - t)
        urgent = clamp01((t - 2.0) / 1.0) if t < out + 0.6 else 0
    else:
        timer, urgent = clock(60), 0
    header(fr, t, 1, 0, active=team, timer=timer, urgent=urgent)
    if out <= t < passed:
        fr.banner("Time's up!", (230, 70, 70), ease((t - out) / 0.3), TURN_Y, text_col=WHITE, size=20)
    if t >= passed:
        turn_banner(fr, "red", ease((t - passed) / 0.3))
    fr.caption("60 seconds a turn",
               "Out of time? Your row fills with XXXXX and the turn passes.")
    return fr


SLIDES = [  # (fn, seconds)
    (slide1, 7.0),
    (slide2, 8.0),
    (slide3, 7.6),
    (slide4, 7.4),
    (slide5, 7.2),
    (slide6, 6.8),
]

if __name__ == "__main__":
    main_cli("betterbox", SLIDES)
