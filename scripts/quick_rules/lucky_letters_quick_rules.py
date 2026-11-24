#!/usr/bin/env python3
"""Render the Lucky Letters "Quick Rules" carousel: 5 looping GIFs that teach the game.

    /usr/bin/python3 scripts/quick_rules/lucky_letters_quick_rules.py            # render GIFs
    /usr/bin/python3 scripts/quick_rules/lucky_letters_quick_rules.py --sheets   # contact sheets

Output: scripts/quick_rules/out/lucky_letters/lucky_letters_<n>.gif (640x520, 15 fps).

The screen mirrors the live game: team bank pills across the top, the wheel / the clicker's
three action cards on the left, the board (gold category tiles, teal face-down tiles, green
revealed letters) on the right, the letter keyboard underneath. Tile, card and category art is
the game's own (scripts/lucky_letters/lucky_letters_art, letterbox green tiles); the wheel is
redrawn here with the same 24-wedge layout as gen_lucky_letters_assets.draw_wheel so it can spin.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qr_common import *  # noqa: F401,F403

REPO = HERE.parent.parent
ART = REPO / "scripts" / "lucky_letters" / "lucky_letters_art"
LB_ART = REPO / "scripts" / "letterbox" / "letterbox_art"
ARIAL = Path("/System/Library/Fonts/Supplemental")

# the game's palette (gen_lucky_letters_assets.py, game JSON teams)
NAVY = (20, 33, 61)
NAVY_DEEP = (10, 18, 36)
GOLD = (252, 163, 17)
CREAM = (245, 243, 236)
INK = (18, 18, 20)
BOARD_LIGHT = (210, 217, 227)
BOARD_EDGE = (235, 228, 222)
KEY_IDLE, KEY_IN, KEY_OUT = (211, 211, 211), (106, 170, 100), (58, 58, 60)
BUST_RED = (230, 80, 80)

RED_T, BLUE_T, GREEN_T = (216, 50, 50), (78, 193, 208), (59, 165, 92)
TEAMS = [("Red", RED_T), ("Blue", BLUE_T), ("Green", GREEN_T)]
SAM = ("Sam", RED_T)
MAYA = ("Maya", (36, 150, 168))     # Blue's clicker; tag a shade darker so white reads on it
LEO = ("Leo", GREEN_T)

# the 24 wedges, clockwise (same order as the live wheel art)
WHEEL = ["500", "bankrupt", "300", "600", "100", "800", "400", "loseturn", "700", "200", "500", "900",
         "300", "bankrupt", "600", "100", "400", "700", "200", "800", "500", "300", "900", "400"]
CASH_COLOURS = [(214, 60, 60), (240, 140, 30), (230, 200, 40), (60, 170, 90), (50, 130, 200),
                (130, 70, 180), (220, 90, 160), (40, 180, 170), (250, 110, 70)]
STEP = 360 / len(WHEEL)

CATEGORY = "THING"
PHRASE = ["TEDDY", "BEAR"]

# layout (1x)
WX, WY, WR = 150, 168, 88                 # wheel
CARD, CARD_Y = 82, 168
CARD_X = [WX - 91, WX, WX + 91]
CARDS = ["hand_spin", "hand_vowel", "hand_solve"]
PANEL = (296, 62, 328, 198)               # board panel x, y, w, h
BCX = PANEL[0] + PANEL[2] / 2
TILE, TGAP = 50, 6
KROWS = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
KW, KH, KG, KY = 40, 26, 5, [272, 302, 332]

TILES = []                                # (char, x, y) top-left of each phrase tile
for _r, _word in enumerate(PHRASE):
    _rw = len(_word) * TILE + (len(_word) - 1) * TGAP
    for _c, _ch in enumerate(_word):
        TILES.append((_ch, BCX - _rw / 2 + _c * (TILE + TGAP), 124 + _r * (TILE + 12)))


# ------------------------------------------------------------------ helpers

_afont = {}


def afont(name, size):
    key = (name, size)
    if key not in _afont:
        _afont[key] = ImageFont.truetype(str(ARIAL / name), max(4, int(size * SS)))
    return _afont[key]


_img, _sized = {}, {}


def art(path, w, h):
    key = (str(path), S(w), S(h))
    if key not in _sized:
        if path not in _img:
            _img[path] = Image.open(path).convert("RGBA")
        _sized[key] = _img[path].resize((max(1, S(w)), max(1, S(h))), Image.LANCZOS)
    return _sized[key]


def put(fr, path, cx, cy, w, h):
    if w < 1 or h < 1:
        return
    im = art(path, w, h)
    fr.im.paste(im, (int(S(cx) - im.width / 2), int(S(cy) - im.height / 2)), im)


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


class LLFrame(Frame):
    def __init__(self):
        super().__init__(bg=NAVY)

    def cursor(self, x, y, who, pressed=False):
        """Name tag above the arrow when it is low on the canvas, so it never covers the caption."""
        if y < 318:
            return super().cursor(x, y, who, pressed)
        name, col = who
        k = 0.85 if pressed else 1.0
        pts = [(0, 0), (0, 24), (6, 18), (10.5, 27), (14.5, 25), (10, 16.5), (18, 16.5)]
        self.d.polygon([(S(x + px * k), S(y + py * k)) for px, py in pts],
                       fill=col, outline=WHITE, width=S(2))
        f = font("Bold", 13)
        tw = self.textw(name, f)
        self.rrect(x + 16, y - 20, tw + 14, 20, 10, col)
        self.text(x + 23 + tw / 2, y - 10, name, f, WHITE)


def banner_at(fr, s, col, t, cx, cy, text_col=(25, 25, 25), size=24):
    """Frame.banner, but centred at any x."""
    if t <= 0.02:
        return
    k = back(t)
    f = font("Black", max(5, int(size * k)))
    w, h = fr.textw(s, f) + 40 * k, 48 * k * size / 26
    fr.rrect(cx - w / 2, cy - h / 2 + 4, w, h, h / 2, mix(fr.bg, (0, 0, 0), 0.4))
    fr.rrect(cx - w / 2, cy - h / 2, w, h, h / 2, col, outline=WHITE, width=3)
    fr.text(cx, cy, s, f, text_col)


def float_text(fr, s, x, y, t, col=GOLD, size=20, rise=30):
    """A '+$300' that rises (or, with a negative rise, drops) and pops away. t = 0..1."""
    if not 0 < t < 1:
        return
    yy = y - rise * ease(t)
    k = 1.0 if t < 0.8 else max(0.0, 1 - (t - 0.8) / 0.2)
    if k < 0.1:
        return
    fr.d.text((S(x), S(yy)), s, font=font("Black", max(5, int(size * k))), fill=col, anchor="mm",
              stroke_width=S(3), stroke_fill=NAVY_DEEP)


LOSS = (255, 120, 110)


def bank_loss(fr, team, s, t):
    """'-$250' dropping out of a team's pill (below it, so the amount stays readable)."""
    float_text(fr, s, 23 + 202 * team + 150, 58, t, col=LOSS, size=18, rise=-24)


def money(v):
    return f"${int(round(v)):,}"


# ------------------------------------------------------------------ pieces

def turn_weights(t, schedule):
    """schedule: [(time, team_index), ...] -> highlight weight per team (0.3s cross-fade)."""
    w = [0.0] * len(TEAMS)
    cur = schedule[0][1]
    w[cur] = 1.0
    for ts, idx in schedule[1:]:
        if t >= ts:
            k = ease((t - ts) / 0.3)
            w[cur], w[idx] = 1 - k, k
            if k >= 1:
                cur = idx
    return w


def team_bar(fr, banks, weights, flash=(0, 0, 0)):
    """Bank pills along the top. banks: numbers; flash: per team 0..1 red flash on the amount."""
    pw, gap, y, h = 190, 12, 10, 40
    x0 = (W - (3 * pw + 2 * gap)) / 2
    for i, ((name, col), bank, a, fl) in enumerate(zip(TEAMS, banks, weights, flash)):
        x = x0 + i * (pw + gap)
        fill = mix(mix(NAVY, col, 0.3), col, a)
        fr.rrect(x, y + 3, pw, h, h / 2, NAVY_DEEP)
        fr.rrect(x, y, pw, h, h / 2, fill, outline=WHITE if a > 0.5 else None, width=3)
        tc = mix(mix(NAVY, WHITE, 0.55), WHITE, a)
        fr.text(x + 22, y + h / 2, "Team " + name, font("Black", 18), tc, "lm")
        fr.text(x + pw - 20, y + h / 2, money(bank), font("Black", 20), mix(tc, (255, 225, 90), fl), "rm")
        if a > 0.05:  # little "your turn" notch under the pill
            cx, ty = x + pw / 2, y + h + 4
            fr.d.polygon([(S(cx - 8), S(ty)), (S(cx + 8), S(ty)), (S(cx), S(ty + 8))],
                         fill=mix(NAVY, WHITE, a))


def board(fr, t, shown=(), flips=None, pop=None):
    """shown: letters face-up from the start; flips: {tile index: flip time}; pop: appear time."""
    x, y, w, h = PANEL
    fr.rrect(x, y, w, h, 18, BOARD_LIGHT, outline=BOARD_EDGE, width=3)
    flips = flips or {}
    # category row: the game's gold letter tiles
    cs, cg = 32, 5
    cw = len(CATEGORY) * cs + (len(CATEGORY) - 1) * cg
    for i, ch in enumerate(CATEGORY):
        k = 1 if pop is None else back((t - pop - 0.04 * i) / 0.35)
        put(fr, ART / f"ct_{ch.lower()}.png", BCX - cw / 2 + i * (cs + cg) + cs / 2, y + 28, cs * k, cs * k)
    for i, (ch, tx, ty) in enumerate(TILES):
        cx, cy = tx + TILE / 2, ty + TILE / 2
        k = 1 if pop is None else back((t - pop - 0.3 - 0.05 * i) / 0.35)
        if ch in shown:
            put(fr, LB_ART / f"g_{ch.lower()}.png", cx, cy, TILE * k, TILE * k)
        elif i in flips and t >= flips[i]:
            p = (t - flips[i]) / 0.32
            if p >= 1:
                put(fr, LB_ART / f"g_{ch.lower()}.png", cx, cy, TILE, TILE)
            else:
                sx = abs(math.cos(math.pi * p))
                lift = 4 * math.sin(math.pi * p)
                face = ART / "back.png" if p < 0.5 else LB_ART / f"g_{ch.lower()}.png"
                put(fr, face, cx, cy - lift, TILE * sx, TILE * (1 + 0.08 * math.sin(math.pi * p)))
        else:
            put(fr, ART / "back.png", cx, cy, TILE * k, TILE * k)


def key_rect(ch):
    for r, row in enumerate(KROWS):
        if ch in row:
            rw = len(row) * KW + (len(row) - 1) * KG
            return W / 2 - rw / 2 + row.index(ch) * (KW + KG), KY[r], KW, KH


def key_click(ch):
    x, y, w, h = key_rect(ch)
    return x + w * 0.66, y + h * 0.62


def keyboard(fr, t, state=None, taps=()):
    """state: {letter: ('in'|'out', time)}; taps: [(letter, time)] brief press flashes."""
    state = state or {}
    for row in KROWS:
        for ch in row:
            x, y, w, h = key_rect(ch)
            fill, tc = KEY_IDLE, (40, 40, 44)
            if ch in state:
                kind, ts = state[ch]
                k = ease((t - ts) / 0.25)
                fill = mix(KEY_IDLE, KEY_IN if kind == "in" else KEY_OUT, k)
                tc = mix(tc, WHITE if kind == "in" else (150, 150, 155), k)
            sc = 1.0
            for tch, tt in taps:
                if tch == ch and 0 <= t - tt < 0.16:
                    sc = 0.88
                    fill = mix(fill, WHITE, 0.5)
            ww, hh = w * sc, h * sc
            fr.rrect(x + (w - ww) / 2, y + (h - hh) / 2, ww, hh, 5, fill)
            fr.text(x + w / 2, y + h / 2 + 1, ch, font("Black", 15), tc)


def final_rot(k):
    """Wheel rotation (PIL degrees) that centres wedge k under the top pointer."""
    return -90 - STEP / 2 - k * STEP


class Spin:
    """A wheel that spins between rests. segs: [(t_start, t_stop, wedge_index)].
    Ease-out cubic: flung fast, then glides to a stop."""

    def __init__(self, start_k, segs, turns=2):
        self.start = final_rot(start_k)
        self.segs = []
        a = self.start
        for t0, t1, k in segs:
            f = final_rot(k)
            b = f + 360 * math.ceil((a + 360 * turns - f) / 360)
            self.segs.append((t0, t1, a, b, k))
            a = b

    def rot(self, t):
        a = self.start
        for t0, t1, a0, b, k in self.segs:
            if t < t0:
                return a0
            if t < t1:
                return lerp(a0, b, ease_out((t - t0) / (t1 - t0)))
            a = b
        return a

    def speed(self, t):
        """Degrees per frame right now."""
        return abs(self.rot(t + 1 / FPS) - self.rot(t))

    def landed(self, t):
        """(wedge key, seconds since it stopped) for the latest finished spin, else (None, 0)."""
        out = (None, 0)
        for t0, t1, a0, b, k in self.segs:
            if t >= t1:
                out = (WHEEL[k], t - t1)
            elif t >= t0:
                out = (None, 0)
        return out


def wheel(fr, rot, scale=1.0, hub=None, glow=0.0, labels=True):
    r = WR * scale
    if r < 3:
        return
    cx, cy = WX, WY
    box = [S(cx - r), S(cy - r), S(cx + r), S(cy + r)]
    fr.d.ellipse([S(cx - r - 6), S(cy - r - 6), S(cx + r + 6), S(cy + r + 6)], fill=GOLD)
    cash_i = 0
    lf = afont("Arial Bold.ttf", max(4, r * 0.085))
    for i, key in enumerate(WHEEL):
        a0 = rot + i * STEP
        if key == "bankrupt":
            col = INK
        elif key == "loseturn":
            col = CREAM
        else:
            col = CASH_COLOURS[cash_i % len(CASH_COLOURS)]
            cash_i += 1
        fr.d.pieslice(box, a0, a0 + STEP, fill=col, outline=NAVY_DEEP if labels else None,
                      width=S(1) if labels else 0)
        if not labels:  # a fast-spinning wheel's labels are a blur anyway
            continue
        mid = math.radians(a0 + STEP / 2)
        label = {"bankrupt": "BUST", "loseturn": "LOSE"}.get(key, key)
        fr.d.text((S(cx + math.cos(mid) * r * 0.72), S(cy + math.sin(mid) * r * 0.72)), label, font=lf,
                  fill=INK if key == "loseturn" else CREAM, anchor="mm")
    if glow > 0:  # outline the wedge under the pointer
        fr.d.pieslice(box, -90 - STEP / 2, -90 + STEP / 2, outline=mix(NAVY, WHITE, glow), width=S(3))
    hr = r * 0.34
    fr.ellipse(cx, cy, hr, hr, NAVY, outline=GOLD, width=2)
    if hub and scale > 0.6:
        s, col = hub
        fr.text(cx, cy, s, font("Black", 19 if len(s) <= 4 else 15), col)
    # pointer
    pw, top = 11, cy - r - 12
    fr.d.polygon([(S(cx - pw), S(top)), (S(cx + pw), S(top)), (S(cx), S(top + 22))],
                 fill=GOLD, outline=CREAM, width=S(2))


def wheel_from_spin(fr, sp, t, scale=1.0):
    key, since = sp.landed(t)
    hub, glow = None, 0.0
    if key:
        glow = clamp01(since / 0.2)
        if key.isdigit():
            hub = ("$" + key, GOLD)
    wheel(fr, sp.rot(t), scale, hub, glow, labels=sp.speed(t) < 12)
    return key, since


def hand(fr, scales, lifts=(0, 0, 0)):
    for i, name in enumerate(CARDS):
        s = scales[i]
        if s > 0.03:
            put(fr, ART / f"{name}.png", CARD_X[i], CARD_Y - lifts[i], CARD * s, CARD * s)


def card_click(i):
    return CARD_X[i] + 14, CARD_Y + 18


# ------------------------------------------------------------------ slides

TEAM_CARDS = [("Red", RED_T, "Sam, Priya", SAM, 1.3),
              ("Blue", BLUE_T, "Maya, Alex", MAYA, 2.1),
              ("Green", GREEN_T, "Leo, Jo", LEO, 2.9)]


def slide1(t):
    """Teams, the hidden phrase and its category, the clicker."""
    fr = LLFrame()
    team_bar(fr, [0, 0, 0], [0.0, 0.0, 0.0])
    board(fr, t, pop=0.1)
    # point out the category and the hidden phrase once the clickers are picked
    banner_at(fr, "Category", WHITE, ease((t - 3.5) / 0.3), PANEL[0] + 39, 90, size=9)
    banner_at(fr, "Hidden phrase", WHITE, ease((t - 3.9) / 0.3), BCX, PANEL[1] + PANEL[3] - 12, size=14)
    keyboard(fr, t)
    for i, (name, col, players, who, ct) in enumerate(TEAM_CARDS):
        x, y, w, h = 14, 66 + i * 64, 272, 56
        fr.rrect(x, y, w, h, 12, (30, 48, 86))
        fr.rrect(x, y, 10, h, 5, col)
        fr.text(x + 24, y + 19, "Team " + name, font("Black", 18), WHITE, "lm")
        fr.text(x + 24, y + 40, players, font("Bold", 15), SUBTEXT, "lm")
        bx, by, bw, bh = x + w - 84, y + 12, 72, 32
        if t < ct:
            fr.rrect(bx, by, bw, bh, 16, GOLD)
            fr.text(bx + bw / 2, by + bh / 2, "ME!", font("Black", 18), NAVY)
        else:
            k = back((t - ct) / 0.3)
            ww = bw * k
            fr.rrect(bx + bw / 2 - ww / 2, by, ww, bh, 16, who[1], outline=WHITE, width=2)
            if k > 0.5:
                fr.text(bx + bw / 2, by + bh / 2, who[0], font("Black", 17), WHITE)
    # cursors last, so a panel never hides a name tag
    for i, (name, col, players, who, ct) in enumerate(TEAM_CARDS):
        y = 66 + i * 64
        Glide(who, (-140, y + 40), [(ct, (264, y + 34))],
              exit_to=(-150, y + 70), exit_at=ct + 1.6).draw(fr, t)
    fr.caption("Teams race to solve a hidden phrase",
               "Each team's first player to press ME! becomes its clicker.")
    return fr


S2_SPIN = Spin(0, [(1.55, 3.9, 2)])   # lands on $300
S2_D = [i for i, (ch, _, _) in enumerate(TILES) if ch == "D"]


def slide2(t):
    """Spin, call a consonant, each copy pays."""
    fr = LLFrame()
    click_card, click_key = 1.0, 4.9
    flips = {S2_D[0]: 5.25, S2_D[1]: 5.6}
    bank = sum(300 for i, ft in flips.items() if t >= ft + 0.16)
    team_bar(fr, [bank, 400, 200], [1, 0, 0])
    board(fr, t, flips=flips)
    keyboard(fr, t, {"D": ("in", click_key)} if t >= click_key else {}, [("D", click_key)])
    out = ease((t - 1.15) / 0.25)
    press = 0.9 if 0 <= t - click_card < 0.15 else 1
    if out < 1:
        hand(fr, [(1 - out) * press, 1 - out, 1 - out])
    if t >= 1.4:
        wheel_from_spin(fr, S2_SPIN, t, scale=0.25 + 0.75 * back((t - 1.4) / 0.35))
    for i, ft in flips.items():
        ch, tx, ty = TILES[i]
        float_text(fr, "+$300", tx + TILE / 2, ty + 14, (t - ft - 0.15) / 1.1, size=22, rise=34)
    Glide(SAM, (-140, 300), [(click_card, card_click(0)), (click_key, key_click("D"))],
          exit_to=(-160, 340), exit_at=7.2).draw(fr, t)
    fr.caption("Spin, then call a consonant",
               "Each copy pays your team the wedge value, and you go again.")
    return fr


S3_E = [i for i, (ch, _, _) in enumerate(TILES) if ch == "E"]


def slide3(t):
    """Buy a vowel."""
    fr = LLFrame()
    click_card, pay, click_key = 1.0, 1.35, 2.7
    flips = {S3_E[0]: 3.05, S3_E[1]: 3.35}
    back_at = 4.4
    bank = 600 if t < pay else 350
    team_bar(fr, [bank, 400, 200], [1, 0, 0], flash=(clamp01(1 - abs(t - pay - 0.1) / 0.3), 0, 0))
    board(fr, t, shown="D", flips=flips)
    st = {"D": ("in", -1)}
    if t >= click_key:
        st["E"] = ("in", click_key)
    keyboard(fr, t, st, [("E", click_key)])
    # the VOWEL card steps forward, the others step aside; after the vowel they all come back
    go = ease((t - 1.2) / 0.3) * (1 - ease((t - back_at) / 0.35))
    press = 0.9 if 0 <= t - click_card < 0.15 else 1
    hand(fr, [1 - go, (1 + 0.55 * go) * press, 1 - go])
    bank_loss(fr, 0, "-$250", (t - pay) / 1.1)
    banner_at(fr, "Still your turn!", WHITE, ease((t - 4.5) / 0.3), WX, 98, size=18)
    Glide(SAM, (-140, 300), [(click_card, card_click(1)), (click_key, key_click("E"))],
          exit_to=(-160, 330), exit_at=5.6).draw(fr, t)
    fr.caption("Buy a vowel for $250",
               "It comes out of your bank. A vowel in the phrase keeps your turn.")
    return fr


# three misses in a row: Red calls a letter that isn't there, Blue hits Bankrupt, Green Lose a Turn
S4_SPIN = Spin(2, [(0.35, 1.75, 0), (3.85, 5.15, 13), (6.65, 7.95, 7)], turns=1)
S4_MISS_KEY = 2.35
S4_PASS = [(0, 0), (3.2, 1), (6.05, 2), (8.75, 0)]
CHIPS = [("Letter not there", (175, 175, 182)), ("Bankrupt", BUST_RED), ("Lose a Turn", CREAM)]


def slide4(t):
    fr = LLFrame()
    weights = turn_weights(t, S4_PASS)
    bust = 5.35
    team_bar(fr, [350, 400 if t < bust else 0, 200], weights,
             flash=(0, clamp01(1 - abs(t - bust - 0.1) / 0.35), 0))
    board(fr, t, shown="DE")
    st = {"D": ("in", -1), "E": ("in", -1)}
    if t >= S4_MISS_KEY:
        st["S"] = ("out", S4_MISS_KEY)
    keyboard(fr, t, st, [("S", S4_MISS_KEY)])
    key, since = wheel_from_spin(fr, S4_SPIN, t)
    chip = -1
    if t >= S4_MISS_KEY + 0.25 and t < 3.4:
        chip = 0
        banner_at(fr, "No S!", KEY_OUT, ease((t - S4_MISS_KEY - 0.25) / 0.3) * (t < 3.25),
                  BCX, PANEL[1] + PANEL[3] / 2 + 4, text_col=WHITE)
    if key == "bankrupt":
        chip = 1
        banner_at(fr, "BANKRUPT", INK, ease((since - 0.1) / 0.3) * (since < 1.2), WX, WY, text_col=BUST_RED)
        bank_loss(fr, 1, "-$400", (t - bust) / 1.1)
    elif key == "loseturn":
        chip = 2
        banner_at(fr, "LOSE A TURN", CREAM, ease((since - 0.1) / 0.3) * (since < 1.2), WX, WY, size=21)
    elif key == "500" and t < S4_MISS_KEY + 0.25:
        pass
    Glide(SAM, (-140, 300), [(S4_MISS_KEY, key_click("S"))], exit_to=(-160, 330), exit_at=3.4).draw(fr, t)
    fr.text(W / 2, CAP_Y + 22, "Ways to lose your turn", font("Black", 30), WHITE)
    fr.chips(CHIPS, chip)
    return fr


S5_TYPE0, S5_TYPED = 2.0, "TEDDY BEAR"
S5_ENTER = S5_TYPE0 + 0.13 * len(S5_TYPED) + 0.3
S5_SHOWN = "TDER"
S5_HIDDEN = [i for i, (ch, _, _) in enumerate(TILES) if ch not in S5_SHOWN]
CONFETTI = [(random.Random(i).uniform(18, 282), random.Random(i * 7).uniform(-160, 60),
             random.Random(i * 13).uniform(90, 150),
             random.Random(i * 3).choice([GOLD, RED_T, CREAM, (230, 200, 40), WHITE]),
             random.Random(i * 5).uniform(0, 6.28)) for i in range(40)]


def slide5(t):
    fr = LLFrame()
    click_card = 1.0
    flips = {i: S5_ENTER + 0.3 + 0.2 * j for j, i in enumerate(S5_HIDDEN)}
    solved = S5_ENTER + 1.2
    wipe = solved + 0.6
    banks = [950, 300 if t < wipe else 0, 200 if t < wipe else 0]
    team_bar(fr, banks, [1, 0, 0], flash=(clamp01(1 - abs(t - solved - 0.1) / 0.4),
                                          clamp01(1 - abs(t - wipe - 0.1) / 0.35),
                                          clamp01(1 - abs(t - wipe - 0.1) / 0.35)))
    board(fr, t, shown=S5_SHOWN, flips=flips)
    st = {c: ("in", -1) for c in S5_SHOWN}
    st["S"] = ("out", -1)
    taps = [(ch, S5_TYPE0 + 0.13 * j) for j, ch in enumerate(S5_TYPED) if ch != " "]
    keyboard(fr, t, st, taps)
    out = ease((t - 1.15) / 0.25)
    press = 0.9 if 0 <= t - click_card < 0.15 else 1
    if out < 1:
        hand(fr, [1 - out, 1 - out, (1 - out) * press])
    # breakout room: the team talks, the clicker types; it closes once the puzzle is solved
    k = back((t - 1.4) / 0.35) * (1 - ease((t - solved) / 0.3))
    if k > 0.05:
        x, y, w, h = 14, 66, 272, 190
        cx, cy = x + w / 2, y + h / 2
        ww, hh = w * k, h * k
        fr.rrect(cx - ww / 2, cy - hh / 2, ww, hh, 14, (30, 48, 86), outline=RED_T, width=3)
        if k > 0.8:
            fr.text(cx, y + 24, "Team Red's breakout room", font("Black", 17), WHITE)
            for j, (nm, ax) in enumerate((("Sam", cx - 52), ("Priya", cx + 52))):
                fr.ellipse(ax, y + 70, 22, 22, RED_T, outline=WHITE, width=2)
                fr.text(ax, y + 71, nm[0], font("Black", 20), WHITE)
                fr.text(ax, y + 106, nm, font("Bold", 14), SUBTEXT)
            # speech dots between them while they talk
            if t < S5_TYPE0:
                for d in range(3):
                    on = int((t * 4) % 3) == d
                    fr.ellipse(cx - 12 + d * 12, y + 70, 4, 4, WHITE if on else (90, 105, 140))
            n = int(clamp01((t - S5_TYPE0) / (0.13 * len(S5_TYPED))) * len(S5_TYPED) + 1e-6)
            typed = S5_TYPED[:n] if t >= S5_TYPE0 else ""
            ok = t >= S5_ENTER
            box_fill = mix(WHITE, KEY_IN, ease((t - S5_ENTER) / 0.2))
            fr.rrect(x + 18, y + 128, w - 36, 42, 10, box_fill)
            fr.text(cx, y + 150, typed if typed else " ", font("Black", 22), WHITE if ok else NAVY)
            if not ok and int(t * 3) % 2 == 0:
                tx = cx + fr.textw(typed, font("Black", 22)) / 2 + 3
                fr.rrect(tx, y + 138, 2.5, 24, 1, NAVY)
    if t >= solved + 0.25:
        dt = t - solved - 0.25
        for (px, py, v, col, ph) in CONFETTI:
            yy = py + v * dt
            xx = px + 10 * math.sin(ph + dt * 4)
            if 64 < yy < 262:
                a = ph + dt * 6
                dx = 5 * math.cos(a)
                fr.d.polygon([(S(xx - dx), S(yy - 2.5)), (S(xx + dx), S(yy - 2.5)),
                              (S(xx + dx), S(yy + 2.5)), (S(xx - dx), S(yy + 2.5))], fill=col)
        banner_at(fr, "Solved!", WHITE, ease(dt / 0.35), WX, WY - 30, size=24)
        banner_at(fr, "Red banks $950", GOLD, ease((dt - 0.3) / 0.35), WX, WY + 26, size=20)
    for i, amt in ((1, 300), (2, 200)):
        bank_loss(fr, i, f"-${amt}", (t - wipe) / 1.1)
    Glide(SAM, (-140, 300), [(click_card, card_click(2))], exit_to=(-160, 330), exit_at=1.9).draw(fr, t)
    fr.caption("Solve it to bank your money",
               "Your team banks its money (at least $500). The rest lose theirs.")
    return fr


SLIDES = [  # (fn, seconds)
    (slide1, 5.6),
    (slide2, 8.0),
    (slide3, 6.4),
    (slide4, 9.4),
    (slide5, 8.6),
]

if __name__ == "__main__":
    main_cli("lucky_letters", SLIDES)
