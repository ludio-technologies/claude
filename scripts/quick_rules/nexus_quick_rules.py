#!/usr/bin/env python3
"""Render the Nexus "Quick Rules" carousel: 5 looping GIFs that teach the game.

    /usr/bin/python3 scripts/quick_rules/nexus_quick_rules.py            # render only
    /usr/bin/python3 scripts/quick_rules/nexus_quick_rules.py --upload   # + Cloudinary

Output: scripts/quick_rules/out/nexus/nexus_<n>.gif (640x520, 15 fps).
Upload: images/quick_rules/nexus/nexus_<n> on the liars-club Cloudinary account,
signed with invalidate=true so the version-less URLs never go stale.

The carousel (admin "Quick Rules") only takes URLs, no captions, so every
explanation is baked into the frame. The stage is 22rem tall with
object-fit: contain, so keep the aspect near 5:4.
"""
import hashlib, json, math, os, random, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "nexus"
FONTS = HERE / "fonts"
W, H, SS, FPS = 640, 520, 2, 15

BG = (34, 38, 47)
WHITE = (255, 255, 255)
TILE_TEXT = (110, 110, 110)
SEL_FILL = (214, 222, 233)
SEL_BORDER = (120, 132, 150)
RED = (240, 128, 118)
BLUE = (128, 186, 245)
YELLOW = (249, 222, 77)
TIMER = (241, 156, 90)
GROUP = {  # colours read off the live game's solved board
    "water": ((248, 222, 77), "Bodies of water"),
    "chris": ((141, 216, 206), "Chris ___"),
    "trees": ((186, 223, 178), "Trees"),
    "poker": ((239, 203, 169), "Poker terms"),
}
WORDS = {
    "water": ["Delta", "Stream", "Ocean", "Lake"],
    "chris": ["Pratt", "Rock", "Pine", "Evans"],
    "trees": ["Fir", "Palm", "Oak", "Mahogany"],
    "poker": ["River", "Pot", "Hand", "Turn"],
}
START = ["Lake", "Oak", "Evans", "Mahogany", "River", "Turn", "Ocean", "Fir",
         "Pratt", "Stream", "Pine", "Palm", "Hand", "Pot", "Rock", "Delta"]
SAM, PRIYA = ("Sam", (232, 93, 63)), ("Priya", (124, 97, 255))

# layout (1x units)
TW, TH, GX, GY = 136, 54, 10, 18
BX = (W - (4 * TW + 3 * GX)) // 2
BY = 82
CAP_Y = 372


def font(weight, size):
    return ImageFont.truetype(str(FONTS / f"Lato-{weight}.ttf"), size * SS)


def S(v):
    return int(round(v * SS))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def back(t):
    t = max(0.0, min(1.0, t))
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(lerp(a, b, t))) for a, b in zip(c1, c2))


def slot(i):
    r, c = divmod(i, 4)
    return BX + c * (TW + GX), BY + r * (TH + GY)


def group_of(word):
    return next(g for g, ws in WORDS.items() if word in ws)


class Frame:
    def __init__(self):
        self.im = Image.new("RGB", (W * SS, H * SS), BG)
        self.d = ImageDraw.Draw(self.im)

    def rrect(self, x, y, w, h, r, fill, outline=None, width=0):
        self.d.rounded_rectangle([S(x), S(y), S(x + w), S(y + h)], S(r), fill=fill,
                                 outline=outline, width=S(width))

    def text(self, x, y, s, f, fill, anchor="mm"):
        self.d.text((S(x), S(y)), s, font=f, fill=fill, anchor=anchor)

    def header(self, title="Nexus #1", timer="03:59", hint=None):
        self.rrect(BX, 14, W - 2 * BX, 50, 14, WHITE)
        self.text(BX + 22, 39, title, font("Black", 24), (20, 20, 20), "lm")
        if hint and hint[2] > 0:  # (text, colour, appear 0..1): a "thought" pill mid-header
            s, col, a = hint
            k = back(a)
            f = font("Black", max(6, int(19 * k)))
            w = self.d.textlength(s, font=f) / SS + 28 * k
            h = 32 * k
            cx = W / 2 - 6
            self.rrect(cx - w / 2, 39 - h / 2, w, h, h / 2, col, outline=(90, 90, 90), width=2)
            self.text(cx, 39, s, f, (30, 30, 30))
        tw = 84
        tx = W - BX - 18 - tw
        self.rrect(tx, 24, tw, 30, 7, TIMER)
        self.text(tx + tw / 2, 39, timer, font("Black", 20), WHITE)
        # hourglass
        hx, hy = tx - 22, 39
        g = (120, 120, 120)
        self.d.polygon([(S(hx - 7), S(hy - 10)), (S(hx + 7), S(hy - 10)), (S(hx), S(hy))], fill=g)
        self.d.polygon([(S(hx - 7), S(hy + 10)), (S(hx + 7), S(hy + 10)), (S(hx), S(hy))], fill=g)

    def tile(self, word, x, y, fill=WHITE, border=None, scale=1.0, text=TILE_TEXT, dx=0):
        if scale <= 0.02:
            return
        w, h = TW * scale, TH * scale
        cx, cy = x + TW / 2 + dx, y + TH / 2
        # soft shadow
        self.rrect(cx - w / 2, cy - h / 2 + 3, w, h, 12 * scale, mix(BG, (0, 0, 0), 0.35))
        self.rrect(cx - w / 2, cy - h / 2, w, h, 12 * scale, fill,
                   outline=border, width=3 if border else 0)
        self.text(cx, cy + 1, word, font("Bold", max(6, int(20 * scale))), text)

    def label(self, row, name, alpha=1.0):
        if alpha <= 0.02:
            return
        k = back(alpha)
        f = font("Bold", max(5, int(14 * k)))
        tw = self.d.textlength(name, font=f) / SS
        w, h = tw + 26 * k, 24 * k
        cy = BY + row * (TH + GY) - 3
        self.rrect(W / 2 - w / 2, cy - h / 2, w, h, h / 2, WHITE)
        self.text(W / 2, cy, name, f, (40, 40, 40))

    def caption(self, head, sub=None):
        self.text(W / 2, CAP_Y + 22, head, font("Black", 30), WHITE)
        if sub:
            f = font("Bold", 19)
            lines, cur = [], ""
            for word in sub.split():
                trial = (cur + " " + word).strip()
                if self.d.textlength(trial, font=f) / SS > W - 70 and cur:
                    lines.append(cur)
                    cur = word
                else:
                    cur = trial
            lines.append(cur)
            for i, ln in enumerate(lines):
                self.text(W / 2, CAP_Y + 66 + i * 27, ln, f, (196, 202, 214))

    def chips(self, items, active):
        f = font("Black", 17)
        widths = [self.d.textlength(t, font=f) / SS + 30 for t, _ in items]
        gap = 12
        x = W / 2 - (sum(widths) + gap * (len(items) - 1)) / 2
        y = CAP_Y + 60
        for i, ((t, col), w) in enumerate(zip(items, widths)):
            on = i == active
            self.rrect(x, y, w, 34, 17, col if on else mix(BG, col, 0.35),
                       outline=WHITE if on else None, width=2 if on else 0)
            self.text(x + w / 2, y + 17, t, f, (30, 30, 30) if on else mix(BG, WHITE, 0.55))
            x += w + gap

    def banner(self, s, col, t, y=None):
        """pop-in pill over the board; t in [0, 1] = appear progress."""
        if t <= 0:
            return
        k = back(t)
        f = font("Black", max(6, int(26 * k)))
        tw = self.d.textlength(s, font=f) / SS
        w, h = tw + 40 * k, 50 * k
        cy = y if y is not None else BY + 2 * (TH + GY) - GY / 2
        self.rrect(W / 2 - w / 2, cy - h / 2 + 4, w, h, h / 2, mix(BG, (0, 0, 0), 0.4))
        self.rrect(W / 2 - w / 2, cy - h / 2, w, h, h / 2, col, outline=WHITE, width=3)
        self.text(W / 2, cy, s, f, (25, 25, 25))

    def cursor(self, x, y, who, pressed=False):
        name, col = who
        k = 0.85 if pressed else 1.0
        pts = [(0, 0), (0, 24), (6, 18), (10.5, 27), (14.5, 25), (10, 16.5), (18, 16.5)]
        out = [(S(x + px * k), S(y + py * k)) for px, py in pts]
        self.d.polygon(out, fill=col, outline=WHITE, width=S(2))
        f = font("Bold", 13)
        tw = self.d.textlength(name, font=f) / SS
        self.rrect(x + 14, y + 26, tw + 14, 20, 10, col)
        self.text(x + 21 + tw / 2, y + 36, name, f, WHITE)

    def ripple(self, x, y, t):
        if 0 < t < 1:
            r = 6 + 22 * t
            a = 1 - t
            self.d.ellipse([S(x - r), S(y - r), S(x + r), S(y + r)],
                           outline=mix(BG, WHITE, a), width=S(3))

    def out(self):
        return self.im.resize((W, H), Image.LANCZOS)


def center(i):
    """where a cursor clicks a tile: right of the word so the word stays readable."""
    x, y = slot(i)
    return x + TW / 2 + 42, y + TH / 2 + 4


class Glide:
    """A cursor that glides between tiles and clicks them.
    stops: list of (time_of_click, (x, y)). Moves ~0.55s before each click."""

    def __init__(self, who, start, stops, exit_to=None, exit_at=None):
        self.who, self.start, self.stops = who, start, stops
        self.exit_to, self.exit_at = exit_to, exit_at

    def pos(self, t):
        pts = [(self.stops[0][0] - 0.7, self.start)] + list(self.stops)
        if self.exit_to:
            pts.append((self.exit_at, self.exit_to))
        if t <= pts[0][0]:
            return pts[0][1], False
        for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
            if t < t1:
                move_start = max(t0 + 0.12, t1 - 0.55)
                k = ease((t - move_start) / (t1 - move_start)) if t > move_start else 0
                return (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k)), False
        p = pts[-1][1]
        pressed = any(0 <= t - ct < 0.12 for ct, _ in self.stops)
        return p, pressed

    def draw(self, fr, t):
        (x, y), _ = self.pos(t)
        pressed = any(0 <= t - ct < 0.12 for ct, _ in self.stops)
        for ct, (cx, cy) in self.stops:
            fr.ripple(cx, cy, (t - ct) / 0.45)
        fr.cursor(x - 2, y - 2, self.who, pressed)


def idx(order, word):
    return order.index(word)


def solved_layout(solved, rest_order):
    """solved: list of group keys (top rows). returns word -> slot index."""
    pos = {}
    i = 0
    for g in solved:
        for w in WORDS[g]:
            pos[w] = i
            i += 1
    for w in rest_order:
        if w not in pos:
            pos[w] = i
            i += 1
    return pos


def swap_layout(order, targets):
    """Move each word in `targets` to its slot; whatever sat there takes the
    vacated slot. Only 8 tiles move, so the animation stays readable."""
    pos = {w: i for i, w in enumerate(order)}
    for w, dst in targets.items():
        other = next(o for o, i in pos.items() if i == dst)
        pos[other], pos[w] = pos[w], dst
    return pos


def timer_str(sec):
    sec = max(0, int(sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


# ---------------------------------------------------------------- slides

def slide1(t):
    """16 words, 4 hidden groups of 4."""
    fr = Frame()
    hint = None
    if 2.0 <= t < 3.8:
        hint, ht = "water", t - 2.0
    elif 4.0 <= t < 5.8:
        hint, ht = "chris", t - 4.0
    hdr = None
    if hint:
        p = min(1, ht / 0.3) * min(1, (1.8 - ht) / 0.3)
        name = {"water": "Bodies of water?", "chris": "Chris ___?"}[hint]
        hdr = (name, mix(WHITE, GROUP[hint][0], 0.8), min(1, ht / 0.35) if p > 0.05 else 0)
    fr.header(timer=timer_str(240 - max(0, t - 1.2)), hint=hdr)
    for i, w in enumerate(START):
        x, y = slot(i)
        k = back((t - 0.05 * i) / 0.35)
        border, fill = None, WHITE
        if hint and w in WORDS[hint]:
            p = min(1, ht / 0.3) * min(1, (1.8 - ht) / 0.3)
            fill = mix(WHITE, GROUP[hint][0], 0.55 * p)
            border = mix(WHITE, (90, 90, 90), p)
        fr.tile(w, x, y, fill=fill, border=border, scale=k)
    fr.caption("Find 4 hidden groups of 4",
               "16 words, and each one belongs to exactly one group.")
    return fr


def slide2(t):
    """Everyone plays at once; anyone can click."""
    fr = Frame()
    fr.header(timer=timer_str(231 - t))
    clicks = {"Delta": 1.0, "Lake": 1.6, "Ocean": 2.3, "Stream": 2.9}
    for i, w in enumerate(START):
        x, y = slot(i)
        on = w in clicks and t >= clicks[w]
        sc = 1.0
        if w in clicks and 0 <= t - clicks[w] < 0.18:
            sc = 0.92
        fr.tile(w, x, y, fill=SEL_FILL if on else WHITE, border=SEL_BORDER if on else None,
                scale=sc, text=(60, 60, 70) if on else TILE_TEXT)
    sam = Glide(SAM, (-140, 380), [(1.0, center(idx(START, "Delta"))), (2.3, center(idx(START, "Ocean")))])
    pri = Glide(PRIYA, (W + 60, 70), [(1.6, center(idx(START, "Lake"))), (2.9, center(idx(START, "Stream")))])
    sam.draw(fr, t)
    pri.draw(fr, t)
    fr.caption("Solve it together",
               "Anyone can click a word. You'll see everyone's cursor.")
    return fr


def slide3(t):
    """Correct group colours in and jumps to the top."""
    fr = Frame()
    fr.header(timer=timer_str(226 - t))
    picked = ["Delta", "Lake", "Ocean"]
    click_t = 0.9
    after = swap_layout(START, {"Lake": 0, "Delta": 1, "Ocean": 2, "Stream": 3})
    col = ease((t - 1.3) / 0.4)
    # displaced words first, the locking group last so it rides on top
    for w in sorted(START, key=lambda w: w in WORDS["water"]):
        i = START.index(w)
        x0, y0 = slot(i)
        x1, y1 = slot(after[w])
        move = ease((t - (1.5 if w in WORDS["water"] else 1.75)) / 0.6)
        x, y = lerp(x0, x1, move), lerp(y0, y1, move)
        if w in WORDS["water"]:
            selected = w in picked or t >= click_t
            pulse = 1 + 0.06 * math.sin(max(0, t - 1.1) * 18) * (1 - ease((t - 1.1) / 0.5)) if 1.1 <= t < 1.6 else 1
            fill = mix(SEL_FILL if selected else WHITE, GROUP["water"][0], col)
            border = SEL_BORDER if selected and col < 0.5 else None
            txt = mix((60, 60, 70), TILE_TEXT, col) if selected else TILE_TEXT
            sc = 0.92 if 0 <= t - click_t < 0.18 else pulse
            fr.tile(w, x, y, fill=fill, border=border, scale=sc, text=txt)
        else:
            fr.tile(w, x, y)
    fr.label(0, GROUP["water"][1], ease((t - 2.5) / 0.3))
    pri = Glide(PRIYA, (W + 60, 300), [(click_t, center(idx(START, "Stream")))],
                exit_to=(W + 80, 330), exit_at=2.2)
    pri.draw(fr, t)
    fr.caption("Get one right and it locks in",
               "The four words color in and move up to the top of the grid.")
    return fr


ATTEMPTS = [  # (words, who, result colour, chip index, banner)
    (["Oak", "Ocean", "Evans", "Fir"], SAM, RED, 0, "Not a group"),
    (["Pratt", "Rock", "Pine", "Palm"], PRIYA, BLUE, 1, "One away!"),
    (["Oak", "Ocean", "Evans", "Fir"], SAM, YELLOW, 2, "Already tried"),
]
REST4 = ["Lake", "Oak", "Evans", "Mahogany", "Ocean", "Fir", "Pratt", "Stream",
         "Pine", "Palm", "Rock", "Delta"]


def slide4(t):
    """Wrong guesses: red / blue / yellow."""
    fr = Frame()
    fr.header(timer=timer_str(180 - t))
    layout = solved_layout(["poker"], REST4)
    seg = 3.0
    k = min(int(t // seg), len(ATTEMPTS) - 1)
    lt = t - k * seg
    words, who, colr, chip, msg = ATTEMPTS[k]
    clicks = [0.55 + 0.32 * j for j in range(4)]
    flash_at = clicks[-1] + 0.25
    clear_at = 2.6
    for w, i in layout.items():
        x, y = slot(i)
        if w in WORDS["poker"]:
            fr.tile(w, x, y, fill=GROUP["poker"][0])
            continue
        if w in words:
            j = words.index(w)
            if lt < clicks[j] or lt >= clear_at:
                fr.tile(w, x, y)
                continue
            if lt < flash_at:
                sc = 0.92 if lt - clicks[j] < 0.15 else 1
                fr.tile(w, x, y, fill=SEL_FILL, border=SEL_BORDER, scale=sc, text=(60, 60, 70))
            else:
                p = ease((lt - flash_at) / 0.2)
                shake = 6 * math.sin((lt - flash_at) * 40) * max(0, 1 - (lt - flash_at) / 0.5) if colr == RED else 0
                fr.tile(w, x, y, fill=mix(SEL_FILL, colr, p), border=None, dx=shake, text=(50, 50, 50))
        else:
            fr.tile(w, x, y)
    fr.label(0, GROUP["poker"][1])
    cur = Glide(who, (-140, 300) if who is SAM else (W + 60, 60),
               [(k * seg + c, center(layout[w])) for c, w in zip(clicks, words)])
    cur.draw(fr, t)
    fr.banner(msg, colr, ease((lt - flash_at - 0.1) / 0.3) if lt < clear_at else 0)
    fr.text(W / 2, CAP_Y + 22, "Wrong guesses give you clues", font("Black", 30), WHITE)
    fr.chips([("Wrong", RED), ("One away", BLUE), ("Tried already", YELLOW)],
             chip if lt >= flash_at else -1)
    return fr


REST5 = ["Oak", "Mahogany", "River", "Turn", "Fir", "Palm", "Hand", "Pot"]
CONFETTI = [(random.Random(i).uniform(0, W), random.Random(i * 7).uniform(-260, -10),
             random.Random(i * 13).uniform(110, 190), random.Random(i * 3).choice(
                 [g[0] for g in GROUP.values()] + [WHITE, TIMER]),
             random.Random(i * 5).uniform(0, 6.28)) for i in range(70)]


def slide5(t):
    """Beat the clock; host picks difficulty; next puzzle."""
    fr = Frame()
    click = [0.7, 1.05, 1.4, 1.75]
    tree_words = ["Fir", "Palm", "Oak", "Mahogany"]
    lock_trees = 2.0
    lock_poker = 3.0
    done = t >= lock_poker + 0.4
    fr.header(timer=timer_str(12 - min(t, lock_poker + 0.4)))
    before = solved_layout(["water", "chris"], REST5)
    order = sorted(before, key=before.get)
    mid = swap_layout(order, {"Fir": 10, "Palm": 11})  # Oak, Mahogany already on row 3
    pc = ease((t - lock_poker) / 0.35)
    for w in sorted(order, key=lambda w: group_of(w) == "trees"):
        g = group_of(w)
        x0, y0 = slot(before[w])
        x1, y1 = slot(mid[w])
        m1 = ease((t - lock_trees - (0.2 if g == "trees" else 0.45)) / 0.6)
        x, y = lerp(x0, x1, m1), lerp(y0, y1, m1)
        if g in ("water", "chris"):
            fr.tile(w, x, y, fill=GROUP[g][0])
        elif g == "trees":
            j = tree_words.index(w)
            if t < click[j]:
                fr.tile(w, x, y)
            else:
                c = ease((t - lock_trees) / 0.35)
                sc = 0.92 if t - click[j] < 0.15 else 1
                fr.tile(w, x, y, fill=mix(SEL_FILL, GROUP["trees"][0], c),
                        border=SEL_BORDER if c < 0.5 else None, scale=sc,
                        text=mix((60, 60, 70), TILE_TEXT, c))
        else:
            fr.tile(w, x, y, fill=mix(WHITE, GROUP["poker"][0], pc))
    fr.label(0, GROUP["water"][1])
    fr.label(1, GROUP["chris"][1])
    fr.label(2, GROUP["trees"][1], ease((t - lock_trees - 0.8) / 0.3))
    fr.label(3, GROUP["poker"][1], ease((t - lock_poker - 0.1) / 0.3))
    Glide(SAM, (-140, 420), [(c, center(before[w])) for c, w in zip(click, tree_words)],
          exit_to=(-160, 460), exit_at=2.7).draw(fr, t)
    if done:
        dt = t - lock_poker - 0.4
        for (cx, cy, v, colc, ph) in CONFETTI:
            y = cy + v * dt * 1.6
            x = cx + 14 * math.sin(ph + dt * 4)
            if -10 < y < CAP_Y - 6:
                a = ph + dt * 6
                dx, dy = 6 * math.cos(a), 3
                fr.d.polygon([(S(x - dx), S(y - dy)), (S(x + dx), S(y - dy)),
                              (S(x + dx), S(y + dy)), (S(x - dx), S(y + dy))], fill=colc)
        fr.banner("Solved!", WHITE, ease(dt / 0.35), y=BY + 2 * (TH + GY) - GY / 2)
    fr.caption("Solve all 4 before time runs out",
               "Then on to the next puzzle. The host picks Easy, Medium or Hard.")
    return fr


SLIDES = [  # (fn, seconds)
    (slide1, 6.4),
    (slide2, 5.0),
    (slide3, 4.8),
    (slide4, 9.0),
    (slide5, 6.2),
]


def render(n, fn, secs):
    tmp = OUT / f"_frames{n}"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    count = int(secs * FPS)
    for f in range(count):
        fn(f / FPS).out().save(tmp / f"f{f:04d}.png")
    gif = OUT / f"nexus_{n}.gif"
    pal = tmp / "pal.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i",
                    str(tmp / "f%04d.png"), "-vf", "palettegen=max_colors=128:stats_mode=full",
                    str(pal)], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i",
                    str(tmp / "f%04d.png"), "-i", str(pal), "-lavfi",
                    "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", str(gif)], check=True)
    # keep one still per slide for review
    fn(secs * 0.8).out().save(OUT / f"still_{n}.png")
    shutil.rmtree(tmp)
    return gif


def _cloudinary_creds():
    k, s = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if k and s:
        return k, s
    c = json.load(open(Path.home() / ".config/cloudinary/credentials.json"))
    return c["api_key"], c["api_secret"]


def upload(path, folder, public_id):
    api_key, secret = _cloudinary_creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"folder={folder}&invalidate=true&overwrite=true&public_id={public_id}"
                       f"&timestamp={ts}{secret}".encode()).hexdigest()
    b = "----NexusQuickRules"
    parts = []
    for k, v in [("api_key", api_key), ("timestamp", ts), ("folder", folder),
                 ("public_id", public_id), ("overwrite", "true"), ("invalidate", "true"),
                 ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(), f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode(),
                  f"{v}\r\n".encode()]
    parts += [f"--{b}\r\n".encode(),
              f'Content-Disposition: form-data; name="file"; filename="{public_id}.gif"\r\n'.encode(),
              b"Content-Type: image/gif\r\n\r\n", path.read_bytes(), b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/liars-club/image/upload",
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=180).read())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    gifs = []
    for n, (fn, secs) in enumerate(SLIDES, 1):
        if only and n not in only:
            continue
        g = render(n, fn, secs)
        print(f"{g.name}: {g.stat().st_size / 1e6:.2f} MB")
        gifs.append(g)
    if "--upload" in sys.argv:
        urls = []
        for g in gifs:
            r = upload(g, "images/quick_rules/nexus", g.stem)
            url = r["secure_url"].split("/upload/")[0] + "/upload/" + r["public_id"] + ".gif"
            print(r["public_id"], r["bytes"], url)
            urls.append(url)
        (OUT / "urls.json").write_text(json.dumps(urls, indent=2))


if __name__ == "__main__":
    main()
