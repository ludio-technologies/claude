#!/usr/bin/env python3
"""Render the Pitfall "Quick Rules" carousel: 5 looping GIFs that teach the game.

    /usr/bin/python3 scripts/quick_rules/pitfall_quick_rules.py            # render
    /usr/bin/python3 scripts/quick_rules/pitfall_quick_rules.py --sheets   # review stills

Output: scripts/quick_rules/out/pitfall/pitfall_<n>.gif (640x520, 15 fps).

Look and wording come from the prod setup (02bfdd55): team colours #D83232 /
#4EC1D0, neutral tan and purple Pitfall tile read off the game's own grid and
cheatsheet art, the purple/red/blue forest backgrounds (images "background",
"red_background", "blue_background"), the owl/bat team art ("Red"/"Blue"), the
clue panel (clue box + number bubbles 0-8 and infinity + orange timer), the
"9 left" / "8 left" counters, and the "Team Red wins!" header.
"""
import math, random, urllib.request
from qr_common import *

ART_URL = "https://res.cloudinary.com/liars-club/image/upload/"
ART = {
    "bg_purple": "images/pitfall/pitfall_purple.jpg",
    "bg_red": "images/pitfall/pitfall_red.png",
    "bg_blue": "images/pitfall/pitfall_blue.png",
    "owl": "red_owl_ansgnc.png",
    "bat": "blue_bat_pshd0l.png",
}
ART_DIR = HERE / "out" / "pitfall" / "_art"

RED = (216, 50, 50)          # #D83232
BLUE = (78, 193, 208)        # #4EC1D0
TAN = (159, 140, 118)        # neutral, from the game's grid art
PURPLE = (122, 70, 137)      # the Pitfall word, from the cheatsheet
HIDDEN = (238, 217, 196)     # unrevealed tile (#eed9c4, the setup's widget colour)
TILE_TXT = (34, 30, 28)
GREEN = (181, 211, 181)      # number bubbles
GREEN_ON = (76, 160, 92)
TIMER = (241, 157, 90)
INK = (30, 30, 34)
COL = {"R": RED, "B": BLUE, "N": TAN, "P": PURPLE}

LEO = ("Leo", (225, 150, 30))   # the Red Guide in slide 2

BOARD = [
    ("SHARK", "R"), ("CASTLE", "B"), ("MOON", "R"), ("LEMON", "B"), ("PIANO", "N"),
    ("WAVE", "N"), ("JUICE", "P"), ("KNIGHT", "R"), ("STAR", "B"), ("HONEY", "R"),
    ("BRIDGE", "B"), ("PEARL", "R"), ("DRAGON", "N"), ("CLOCK", "B"), ("ROCKET", "R"),
    ("GHOST", "N"), ("TRAIN", "B"), ("CROWN", "R"), ("BEAR", "R"), ("GLASS", "B"),
    ("APPLE", "B"), ("PAPER", "N"), ("SPRING", "R"), ("BAT", "N"), ("SNOW", "N"),
]
WORDS = [w for w, _ in BOARD]
KIND = dict(BOARD)
assert sum(k == "R" for _, k in BOARD) == 9 and sum(k == "B" for _, k in BOARD) == 8
assert sum(k == "N" for _, k in BOARD) == 7 and sum(k == "P" for _, k in BOARD) == 1

# layout (1x units)
TW, TH, GX, GY = 112, 40, 8, 8
BX = (W - (5 * TW + 4 * GX)) / 2
BY = 72
ROW_Y = BY + 5 * TH + 4 * GY + 12      # the counters row under the grid
HDR_Y, HDR_H = 12, 48


def slot(word):
    i = WORDS.index(word)
    r, c = divmod(i, 5)
    return BX + c * (TW + GX), BY + r * (TH + GY)


def click_pt(word):
    """top-right corner of the tile: the arrow sits right of the word and its
    name tag lands in the gap below, clear of every word."""
    x, y = slot(word)
    return x + TW - 12, y + 10


# ---------------------------------------------------------------- art

_art = {}


def art(key):
    if key not in _art:
        ART_DIR.mkdir(parents=True, exist_ok=True)
        p = ART_DIR / ART[key].replace("/", "_")
        if not p.exists():
            p.write_bytes(urllib.request.urlopen(ART_URL + ART[key], timeout=60).read())
        _art[key] = Image.open(p).convert("RGBA")
    return _art[key]


_bg = {}


def backdrop(key):
    """The game's background art, darkened, filling the picture area and fading
    into the flat caption colour."""
    if key not in _bg:
        src = art(key).convert("RGB")
        tw, th = W * SS, (CAP_Y - 2) * SS
        sc = max(tw / src.width, th / src.height)
        im = src.resize((int(src.width * sc) + 1, int(src.height * sc) + 1), Image.LANCZOS)
        ox = (im.width - tw) // 2
        im = im.crop((ox, 0, ox + tw, th))
        im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), 0.38)
        full = Image.new("RGB", (W * SS, H * SS), BG)
        full.paste(im, (0, 0))
        grad = Image.new("L", (1, th))
        fade0 = th - 70 * SS
        for y in range(th):
            grad.putpixel((0, y), 255 if y < fade0 else int(255 * (1 - (y - fade0) / (th - fade0))))
        full.paste(Image.new("RGB", (W * SS, th), BG), (0, 0),
                   Image.eval(grad.resize((W * SS, th)), lambda v: 255 - v))
        full.paste(im, (0, 0), grad.resize((W * SS, th)))
        _bg[key] = full
    return _bg[key]


def make_frame(key, key2=None, k=0.0):
    fr = Frame()
    im = backdrop(key)
    if key2 and k > 0:
        im = Image.blend(im, backdrop(key2), clamp01(k))
    fr.im.paste(im, (0, 0))
    return fr


def icon(fr, key, cx, cy, size):
    fr.paste(art(key), cx, cy, w=size, h=size, center=True)


# ---------------------------------------------------------------- pieces

def tile(fr, word, fill, sx=1.0, sy=1.0, dx=0, dy=0, ring=None, txt=None):
    if sx <= 0.02 or sy <= 0.02:
        return
    if txt is None:
        txt = WHITE if fill == PURPLE else TILE_TXT
    x, y = slot(word)
    cx, cy = x + TW / 2 + dx, y + TH / 2 + dy
    w, h = TW * sx, TH * sy
    fr.rrect(cx - w / 2, cy - h / 2 + 3, w, h, 10 * min(sx, sy), mix(BG, (0, 0, 0), 0.45))
    fr.rrect(cx - w / 2, cy - h / 2, w, h, 10 * min(sx, sy), fill,
             outline=ring, width=3 if ring else 0)
    k = min(sx, sy, 1.0)
    if k > 0.45:   # the word shrinks with the tile so it never spills out mid-flip
        fr.text(cx, cy + 1, word, font("Black", max(5, int(15 * k))), txt)


def flip(fr, word, before, after, p, dx=0, ring=None):
    """p 0..1: the tile turns over and shows its colour on the way back."""
    if p <= 0:
        tile(fr, word, before, dx=dx, ring=ring)
    elif p >= 1:
        tile(fr, word, after, dx=dx, ring=ring)
    else:
        sx = abs(math.cos(math.pi * p))
        lift = 1 + 0.08 * math.sin(math.pi * p)
        tile(fr, word, before if p < 0.5 else after, sx=sx * lift, sy=lift, dx=dx)


def board(fr, revealed, flips=None, dx=0, guide=False, rings=()):
    """revealed: set of words face up. flips: {word: p} mid-flip. guide: every
    tile shows its colour (the Guide's view)."""
    flips = flips or {}
    for w in WORDS:
        ring = WHITE if w in rings else None
        if w in flips:
            flip(fr, w, HIDDEN, COL[KIND[w]], flips[w], dx=dx)
        elif guide or w in revealed:
            tile(fr, w, COL[KIND[w]], dx=dx, ring=ring)
        else:
            tile(fr, w, HIDDEN, dx=dx, ring=ring)


def counters(fr, red_left, blue_left, pulse_red=0.0, pulse_blue=0.0):
    f = font("Bold", 16)
    for n, col, left, pulse in ((red_left, RED, True, pulse_red), (blue_left, BLUE, False, pulse_blue)):
        s = f"{n} left"
        w = fr.textw(s, f) + 22
        k = 1 + 0.18 * math.sin(math.pi * clamp01(pulse))
        ww, hh = w * k, 30 * k
        cx = BX + 6 + w / 2 if left else W - BX - 6 - w / 2
        cy = ROW_Y + 15
        fr.rrect(cx - ww / 2, cy - hh / 2, ww, hh, 8 * k, col)
        fr.text(cx, cy, s, font("Bold", int(16 * k)), INK)


def header_bar(fr):
    fr.rrect(BX, HDR_Y + 3, W - 2 * BX, HDR_H, 14, mix(BG, (0, 0, 0), 0.5))
    fr.rrect(BX, HDR_Y, W - 2 * BX, HDR_H, 14, WHITE)


def pips(fr, x, cy, total, used, appear=1.0, extra_at=None):
    """guess pips, left-aligned at x. The last pip pops in at `extra_at` progress."""
    for i in range(total):
        a = appear if (extra_at is None or i < total - 1) else extra_at
        if a <= 0.02:
            continue
        k = back(a)
        on = i >= used
        fr.ellipse(x + 9 + i * 22, cy, 8 * k, 8 * k, GREEN_ON if on else (210, 210, 210),
                   outline=None)


def clue_header(fr, team, clue, number, total, used, t_turn=None):
    """the guessing header: whose turn, the clue, guesses left."""
    header_bar(fr)
    col = RED if team == "R" else BLUE
    icon(fr, "owl" if team == "R" else "bat", BX + 28, HDR_Y + HDR_H / 2, 40)
    fr.text(BX + 52, HDR_Y + HDR_H / 2, "Red's turn" if team == "R" else "Blue's turn",
            font("Black", 17), mix(col, (0, 0, 0), 0.15), "lm")
    if clue:
        s = f"{clue}  {number}"
        f = font("Black", 22)
        w = fr.textw(s, f) + 30
        fr.rrect(W / 2 - w / 2 + 20, HDR_Y + 8, w, HDR_H - 16, (HDR_H - 16) / 2, mix(WHITE, col, 0.25))
        fr.text(W / 2 + 20, HDR_Y + HDR_H / 2 + 1, s, f, INK)
        px = W - BX - 18 - total * 22
        pips(fr, px, HDR_Y + HDR_H / 2, total, used)
    else:
        f = font("Bold", 16)
        fr.text(W / 2 + 20, HDR_Y + HDR_H / 2, "Waiting for the clue…", f, (120, 120, 120))


def status(fr, s, col, p, text_col=INK):
    """feedback pill in the counters row, between the two counters."""
    if p > 0.02:
        fr.banner(s, col, p, ROW_Y + 15, text_col=text_col, size=17)


CONFETTI = [(random.Random(i).uniform(0, W), random.Random(i * 7).uniform(-260, -10),
             random.Random(i * 13).uniform(110, 190),
             random.Random(i * 3).choice([RED, BLUE, HIDDEN, WHITE, TIMER]),
             random.Random(i * 5).uniform(0, 6.28)) for i in range(70)]


def confetti(fr, dt):
    for (cx, cy, v, colc, ph) in CONFETTI:
        y = cy + v * dt * 1.6
        x = cx + 14 * math.sin(ph + dt * 4)
        if HDR_Y + HDR_H + 4 < y < ROW_Y - 2:
            a = ph + dt * 6
            ddx, ddy = 6 * math.cos(a), 3
            fr.d.polygon([(S(x - ddx), S(y - ddy)), (S(x + ddx), S(y - ddy)),
                          (S(x + ddx), S(y + ddy)), (S(x - ddx), S(y + ddy))], fill=colc)


def darken(fr, a):
    """dim the picture area (not the caption), fading out like the backdrop."""
    th = (CAP_Y - 2) * SS
    fade0 = th - 70 * SS
    col = Image.new("L", (1, th))
    for y in range(th):
        col.putpixel((0, y), int(255 * a * (1 if y < fade0 else 1 - (y - fade0) / (th - fade0))))
    mask = Image.new("L", fr.im.size, 0)
    mask.paste(col.resize((W * SS, th)), (0, 0))
    fr.im.paste(Image.new("RGB", fr.im.size, (0, 0, 0)), (0, 0), mask)


def shake(t, at, amp=7, dur=0.5):
    if at <= t < at + dur:
        return amp * math.sin((t - at) * 45) * (1 - (t - at) / dur)
    return 0


# ---------------------------------------------------------------- slides

def slide1(t):
    """The board, the teams and the Guides' secret view."""
    fr = make_frame("bg_purple")
    header_bar(fr)
    icon(fr, "owl", BX + 28, HDR_Y + HDR_H / 2, 40)
    icon(fr, "bat", W - BX - 28, HDR_Y + HDR_H / 2, 40)
    fr.text(BX + 52, HDR_Y + HDR_H / 2, "Red", font("Black", 18), RED, "lm")
    fr.text(W - BX - 52, HDR_Y + HDR_H / 2, "Blue", font("Black", 18), mix(BLUE, (0, 0, 0), 0.2), "rm")
    to_guide, to_team = 1.9, 5.2
    guide_view = to_guide + 0.5 <= t < to_team + 0.3
    fr.text(W / 2, HDR_Y + HDR_H / 2, "What the Guides see" if guide_view else "What your team sees",
            font("Black", 19), INK)
    for i, w in enumerate(WORDS):
        r, c = divmod(i, 5)
        k = back((t - 0.15 - 0.03 * i) / 0.35)
        if k <= 0.02:
            continue
        stagger = 0.04 * (r + c)
        p_in = (t - to_guide - stagger) / 0.35
        p_out = (t - to_team - stagger) / 0.35
        if t < to_team:
            flip(fr, w, HIDDEN, COL[KIND[w]], p_in) if p_in > 0 else tile(fr, w, HIDDEN, sx=k, sy=k)
        else:
            flip(fr, w, COL[KIND[w]], HIDDEN, p_out)
    legend = window(t, to_guide + 0.6, to_team + 0.3, 0.3)
    if legend > 0:
        items = [("Red", RED), ("Blue", BLUE), ("Nobody's", TAN), ("Pitfall", PURPLE)]
        k = int((t - to_guide - 0.6) / 0.65)   # light the chips up in turn
        fr.chips(items, k if 0 <= k < 4 else -1, y=ROW_Y - 2)
    fr.caption("Two teams, one grid of words",
               "Only the two Guides know which word belongs to which team.")
    return fr


def slide2(t):
    """The Guide's clue and number; the team gets one extra guess."""
    fr = make_frame("bg_red")
    typed_at, pick_at, send_at = 0.9, 2.9, 3.8
    clue = "OCEAN"
    targets = ("SHARK", "PEARL")
    revealed = set()
    sent = t >= send_at
    glow = clamp01((t - 1.9) / 0.3) if t < send_at + 4 else 0
    rings = targets if 1.9 <= t and (int((t - 1.9) * 3) % 2 == 0 or t >= pick_at) else ()
    if not sent:
        header_bar(fr)
        # clue box
        fx, fw = BX + 14, 170
        fr.rrect(fx, HDR_Y + 9, fw, HDR_H - 18, 8, WHITE, outline=(214, 120, 110), width=2)
        n = int(clamp01((t - typed_at) / 0.8) * len(clue))
        shown = clue[:n]
        f = font("Bold", 17)
        if shown:
            fr.text(fx + 12, HDR_Y + HDR_H / 2, shown, f, INK, "lm")
        else:
            fr.text(fx + 12, HDR_Y + HDR_H / 2, "Clue", font("Regular", 15), (150, 150, 150), "lm")
        if int(t * 3) % 2 == 0 and t < pick_at:
            cx = fx + 12 + fr.textw(shown, f) + 2
            fr.d.line([(S(cx), S(HDR_Y + 15)), (S(cx), S(HDR_Y + HDR_H - 15))], fill=INK, width=S(1.5))
        # number bubbles 0..8 and infinity
        bx0 = fx + fw + 18
        for i, s in enumerate([str(k) for k in range(9)] + ["∞"]):
            cx = bx0 + 11 + i * 25
            on = s == "2" and t >= pick_at
            r = 11 * (0.85 if on and t - pick_at < 0.12 else 1)
            fr.ellipse(cx, HDR_Y + HDR_H / 2, r, r, GREEN_ON if on else GREEN)
            fr.text(cx, HDR_Y + HDR_H / 2 + (0 if s != "∞" else -1), s, font("Black", 13),
                    WHITE if on else (90, 130, 90))
        tw_ = 70
        fr.rrect(W - BX - 12 - tw_, HDR_Y + 10, tw_, HDR_H - 20, 7, TIMER)
        fr.text(W - BX - 12 - tw_ / 2, HDR_Y + HDR_H / 2, timer_str(300 - t), font("Black", 16), WHITE)
    else:
        clue_header(fr, "R", clue, 2, 3, 0)
        # cover the pips while they pop in one by one
        px = W - BX - 18 - 3 * 22
        fr.rrect(px - 4, HDR_Y + 6, 3 * 22 + 12, HDR_H - 12, 6, WHITE)
        for i in range(3):
            at = send_at + 0.35 + 0.3 * i + (0.5 if i == 2 else 0)
            k = back((t - at) / 0.3)
            if k > 0.02:
                fr.ellipse(px + 9 + i * 22, HDR_Y + HDR_H / 2, 8 * k, 8 * k, GREEN_ON)
    board(fr, revealed, guide=True, rings=rings)
    counters(fr, 9, 8)
    extra = send_at + 1.45
    if t >= extra:
        status(fr, "2 words, so 3 guesses", WHITE, ease((t - extra) / 0.35))
    else:
        f = font("Bold", 14)
        s = "Guide's view"
        w = fr.textw(s, f) + 24
        fr.rrect(W / 2 - w / 2, ROW_Y + 3, w, 24, 12, mix(BG, (0, 0, 0), 0.2))
        fr.text(W / 2, ROW_Y + 15, s, f, SUBTEXT)
    # the Guide clicks "2" (bubble index 2)
    fx, fw = BX + 14, 170
    two = (fx + fw + 18 + 11 + 2 * 25 + 3, HDR_Y + HDR_H / 2 + 3)
    Glide(LEO, (W + 80, 90), [(pick_at, two)],
          exit_to=(W + 90, 70), exit_at=send_at).draw(fr, t)
    fr.caption("The Guide gives a one-word clue",
               "Plus how many words it links. The team gets one extra guess.")
    return fr


def slide3(t):
    """Guessing: right colour keeps going, anything else ends the turn."""
    c1, c2, c3 = 1.0, 2.7, 4.4
    end = c3 + 1.5
    blue = ease((t - end) / 0.6)
    fr = make_frame("bg_red", "bg_blue", blue)
    flips = {}
    revealed = set()
    for w, at in (("SHARK", c1), ("PEARL", c2), ("WAVE", c3)):
        p = (t - at - 0.05) / 0.45
        if p >= 1:
            revealed.add(w)
        elif p > 0:
            flips[w] = p
    dx = shake(t, c3 + 0.5)
    board(fr, revealed, flips, dx=0)
    if dx and "WAVE" in revealed:
        tile(fr, "WAVE", TAN, dx=dx)
    used = sum(t >= at + 0.5 for at in (c1, c2, c3))
    if t < end:
        clue_header(fr, "R", "OCEAN", 2, 3, used)
    else:
        clue_header(fr, "B", None, 0, 0, 0)
    red_left = 9 - sum(t >= at + 0.5 for at in (c1, c2))
    counters(fr, red_left, 8, pulse_red=max((t - c1 - 0.5) / 0.35 if t < c2 else 0,
                                            (t - c2 - 0.5) / 0.35 if t >= c2 else 0))
    status(fr, "Red word! Keep going", WHITE, window(t, c1 + 0.55, c2 - 0.2, 0.2))
    status(fr, "Red word! Keep going", WHITE, window(t, c2 + 0.55, c3 - 0.2, 0.2))
    status(fr, "Nobody's word. Turn over!", TAN, window(t, c3 + 0.6, 7.6, 0.25), text_col=WHITE)
    Glide(SAM, (-140, 300), [(c1, click_pt("SHARK")), (c3, click_pt("WAVE"))],
          exit_to=(-220, 200), exit_at=c3 + 1.2).draw(fr, t)
    Glide(PRIYA, (W + 60, 140), [(c2, click_pt("PEARL"))],
          exit_to=(W + 80, 120), exit_at=c2 + 1.0).draw(fr, t)
    fr.caption("Click a word to guess it",
               "Your team's color? Keep going. Anything else ends your turn.")
    return fr


S4_DONE = {"SHARK", "PEARL", "WAVE", "CASTLE", "TRAIN", "KNIGHT", "PAPER", "HONEY"}


def slide4(t):
    """The Pitfall word ends the game."""
    c1, c2 = 1.0, 2.8
    fr = make_frame("bg_blue")
    revealed = set(S4_DONE)
    flips = {}
    for w, at in (("LEMON", c1), ("JUICE", c2)):
        p = (t - at - 0.05) / 0.45
        if p >= 1:
            revealed.add(w)
        elif p > 0:
            flips[w] = p
    dx = shake(t, c2 + 0.5, amp=9, dur=0.7)
    board(fr, revealed, flips, dx=dx)
    used = (t >= c1 + 0.5) + (t >= c2 + 0.5)
    clue_header(fr, "B", "FRUIT", 2, 3, used)
    counters(fr, 5, 6 - (t >= c1 + 0.5), pulse_blue=(t - c1 - 0.5) / 0.35)
    status(fr, "Blue word! Keep going", WHITE, window(t, c1 + 0.55, c2 - 0.2, 0.2))
    Glide(MAYA, (W + 60, 60), [(c1, click_pt("LEMON"))], exit_to=(W + 80, 40),
          exit_at=c1 + 1.0).draw(fr, t)
    Glide(ALEX, (-140, 200), [(c2, click_pt("JUICE"))], exit_to=(-160, 230),
          exit_at=c2 + 1.3).draw(fr, t)
    # game over: dim the board, then the two banners
    dim = ease((t - c2 - 0.9) / 0.4)
    if dim > 0:
        darken(fr, 0.5 * dim)
        tile(fr, "JUICE", PURPLE, ring=WHITE)
    pit = ease((t - c2 - 0.6) / 0.3)
    win = ease((t - c2 - 1.9) / 0.3)
    # both banners sit below the purple tile so it stays in view
    fr.banner("Pitfall!", PURPLE, pit, BY + 3 * (TH + GY) - GY / 2, text_col=WHITE, size=30)
    fr.banner("Team Red wins!", RED, win, BY + 4 * (TH + GY) + TH / 2 + 6, text_col=WHITE, size=26)
    fr.caption("Watch out for the Pitfall word",
               "Guess it and the game ends. The other team wins!")
    return fr


S5_DONE = set(WORDS) - {"MOON", "STAR", "CLOCK", "APPLE", "BAT", "SNOW", "JUICE", "GLASS"}


def slide5(t):
    """All your words uncovered = you win, whoever uncovered them."""
    c1, c2 = 1.0, 2.8
    fr = make_frame("bg_blue")
    revealed = set(S5_DONE)
    flips = {}
    for w, at in (("STAR", c1), ("MOON", c2)):
        p = (t - at - 0.05) / 0.45
        if p >= 1:
            revealed.add(w)
        elif p > 0:
            flips[w] = p
    rings = ("MOON",) if t >= c2 + 0.5 else ()
    board(fr, revealed, flips, rings=rings)
    used = (t >= c1 + 0.5) + (t >= c2 + 0.5)
    clue_header(fr, "B", "NIGHT", 2, 3, used)
    red_left = 1 - (t >= c2 + 0.5)
    blue_left = 4 - (t >= c1 + 0.5)
    counters(fr, red_left, blue_left, pulse_red=(t - c2 - 0.5) / 0.35,
             pulse_blue=(t - c1 - 0.5) / 0.35)
    status(fr, "Blue word! Keep going", WHITE, window(t, c1 + 0.55, c2 - 0.2, 0.2))
    status(fr, "Red's last word!", RED, window(t, c2 + 0.6, 9, 0.2), text_col=WHITE)
    Glide(MAYA, (W + 60, 60), [(c1, click_pt("STAR"))], exit_to=(W + 80, 40),
          exit_at=c1 + 1.0).draw(fr, t)
    Glide(ALEX, (-140, 200), [(c2, click_pt("MOON"))], exit_to=(-160, 120),
          exit_at=c2 + 1.3).draw(fr, t)
    win_at = c2 + 1.4
    if t >= win_at:
        dt = t - win_at
        darken(fr, 0.45 * ease(dt / 0.4))
        tile(fr, "MOON", RED, ring=WHITE)
        counters(fr, 0, blue_left)
        status(fr, "Red's last word!", RED, 1, text_col=WHITE)
        confetti(fr, dt)
        fr.banner("Team Red wins!", RED, ease(dt / 0.35), BY + 2.5 * (TH + GY) - GY / 2,
                  text_col=WHITE, size=30)
    fr.caption("Uncover all your words to win",
               "Even if the other team finds them for you!")
    return fr


SLIDES = [  # (fn, seconds)
    (slide1, 7.0),
    (slide2, 7.6),
    (slide3, 8.0),
    (slide4, 7.0),
    (slide5, 6.6),
]

if __name__ == "__main__":
    main_cli("pitfall", SLIDES)
