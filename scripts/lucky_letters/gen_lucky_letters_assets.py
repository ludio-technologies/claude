#!/usr/bin/env python3
"""Generate and upload Lucky Letters' art (retheme of Wheel of Fortune).

Everything is flat colour drawn with Pillow - no third-party imagery:
  banner (1680x1200, 7:5), wallpaper (1920x1080), board (widget background),
  back    - the face-down tile that hides a letter (deck cardback)
  space   - the empty cell image (non-letter positions)
  clear   - fully transparent (unused header-row slots)
  act_spin / act_vowel / act_solve - the three clickable action tiles (row 0)
  cat_<key> x10 - one tile per puzzle category (row 0, col 0)
  wedge_<key> x11 - the wheel with the landed wedge on top (100..900,
                    bankrupt, loseturn); shown as the spin card and on the board
  avatar  - the "Spinning" role avatar

Revealed letters REUSE Letterbox's green tiles
(images/zee_games/letterbox/g_a.png .. g_z.png) - nothing letter-shaped is
rendered here.

Uploaded to Cloudinary under images/zee_games/lucky_letters/ with the signed
upload + invalidate=true (memory: ludio-cloudinary-assets); every upload is
verified by comparing the sha1 of the version-less URL with the versioned
origin URL. Writes scripts/lucky_letters/lucky_letters_assets.json
(alias -> version-less url) which gen_lucky_letters.py reads.

  /usr/bin/python3 scripts/lucky_letters/gen_lucky_letters_assets.py           # generate + upload
  /usr/bin/python3 scripts/lucky_letters/gen_lucky_letters_assets.py --local   # write files only

(/usr/bin/python3 is the interpreter with Pillow on this machine.)
"""
import argparse
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.request
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
except ImportError:
    sys.exit("Pillow missing - run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "lucky_letters_art")
OUT_JSON = os.path.join(HERE, "lucky_letters_assets.json")

CLOUD = "liars-club"
def _cloudinary_creds():
    """Cloudinary API key + secret: $CLOUDINARY_API_KEY / $CLOUDINARY_API_SECRET, else
    ~/.config/cloudinary/credentials.json ({"api_key": ..., "api_secret": ...}). Never commit them."""
    import json, os
    key, secret = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if key and secret:
        return key, secret
    with open(os.path.expanduser("~/.config/cloudinary/credentials.json")) as f:
        c = json.load(f)
    return c["api_key"], c["api_secret"]


KEY, SECRET = _cloudinary_creds()
FOLDER = "images/zee_games/lucky_letters"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD
LETTERBOX_TILES = BASE + "/images/zee_games/letterbox"     # g_a.png .. g_z.png reused

NAVY = (20, 33, 61)          # #14213D board / modal background
NAVY_DEEP = (10, 18, 36)
GOLD = (252, 163, 17)        # #FCA311 accent / border
CREAM = (245, 243, 236)
INK = (18, 18, 20)
SLATE = (46, 58, 89)         # empty cell
TEAL = (30, 120, 140)        # hidden-letter tile
TEAL_EDGE = (60, 170, 190)
GREEN = (83, 141, 78)        # Letterbox's green, for the banner sample row
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# the 24 wedges, clockwise; keys are what the game JSON uses
WHEEL = ["500", "bankrupt", "300", "600", "100", "800", "400", "loseturn", "700", "200", "500", "900",
         "300", "bankrupt", "600", "100", "400", "700", "200", "800", "500", "300", "900", "400"]
CASH_COLOURS = [(214, 60, 60), (240, 140, 30), (230, 200, 40), (60, 170, 90), (50, 130, 200),
                (130, 70, 180), (220, 90, 160), (40, 180, 170), (250, 110, 70)]
CATEGORIES = {
    "phrase": "Phrase", "thing": "Thing", "place": "Place", "person": "Person",
    "food_drink": "Food & Drink", "living_thing": "Living Thing", "event": "Event",
    "occupation": "Occupation", "title": "Title", "in_the_house": "In the House",   # was "Around the House" (16)
}
# the board's category row (Ankit 2026-10-21): every category name must fit the 13 columns
CATEGORY_ROW_COLS = 13
assert all(len(label) <= CATEGORY_ROW_COLS for label in CATEGORIES.values())
CAT_CHARS = {c: c for c in "abcdefghijklmnopqrstuvwxyz"} | {"amp": "&"}   # tile alias suffix -> character
FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    box = draw.textbbox((0, 0), text, font=f)
    w = box[2] - box[0]
    h = box[3] - box[1]
    draw.text((x - w / 2 - box[0], y - h / 2 - box[1]), text, font=f, fill=fill)


def fit_font(draw, text, name, max_w, start, min_size=24):
    size = start
    while size > min_size:
        f = font(name, size)
        box = draw.textbbox((0, 0), text, font=f)
        if box[2] - box[0] <= max_w:
            return f
        size -= 2
    return font(name, min_size)


def rounded(size, fill, outline=None, width=0, pad_frac=0.03, radius_frac=0.08):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(size * pad_frac)
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=int(size * radius_frac),
                        fill=fill, outline=outline, width=width)
    return im


# ------------------------------------------------------------------ tiles
def back_tile(size=400):
    """Hidden letter: teal tile with a soft inner frame."""
    im = rounded(size, TEAL, TEAL_EDGE, int(size * 0.025))
    d = ImageDraw.Draw(im)
    inset = int(size * 0.16)
    d.rounded_rectangle((inset, inset, size - inset, size - inset), radius=int(size * 0.05),
                        outline=(80, 190, 205), width=int(size * 0.012))
    return im


def space_tile(size=400):
    """Empty cell: barely-there slate square so the board reads as a grid."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(size * 0.06)
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=int(size * 0.08),
                        fill=(*SLATE, 90), outline=(*SLATE, 160), width=int(size * 0.012))
    return im


def clear_tile(size=400):
    """Fully transparent: the header row's unused slots."""
    return Image.new("RGBA", (size, size), (0, 0, 0, 0))


def draw_wheel(d, cx, cy, r, top_key=None, top_index=None, ring=True):
    """24-wedge wheel. If top_index is given that wedge is centred at 12 o'clock."""
    n = len(WHEEL)
    step = 360.0 / n
    # rotate so wedge top_index is centred at -90 degrees (PIL angles: 0 = 3 o'clock, clockwise)
    offset = -90 - step / 2 - (top_index or 0) * step
    cash_i = 0
    for i, key in enumerate(WHEEL):
        a0 = offset + i * step
        a1 = a0 + step
        if key == "bankrupt":
            col = INK
        elif key == "loseturn":
            col = CREAM
        else:
            col = CASH_COLOURS[cash_i % len(CASH_COLOURS)]
            cash_i += 1
        d.pieslice((cx - r, cy - r, cx + r, cy + r), a0, a1, fill=col, outline=NAVY_DEEP, width=int(max(2, r // 90)))
        # wedge label
        mid = math.radians((a0 + a1) / 2)
        tx = cx + math.cos(mid) * r * 0.70
        ty = cy + math.sin(mid) * r * 0.70
        label = {"bankrupt": "BUST", "loseturn": "LOSE"}.get(key, key)
        fcol = CREAM if key != "loseturn" else INK
        centered(d, (tx, ty), label, font("Arial Bold.ttf", max(9, int(r * 0.065))), fcol)
    if ring:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=GOLD, width=int(max(3, r // 40)))
    hub = r * 0.30
    d.ellipse((cx - hub, cy - hub, cx + hub, cy + hub), fill=NAVY, outline=GOLD, width=int(max(3, r // 60)))


def wedge_card(key, size=800):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(size * 0.02)
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=int(size * 0.07), fill=NAVY)
    cx, cy, r = size / 2, size * 0.54, size * 0.40
    idx = WHEEL.index(key)
    draw_wheel(d, cx, cy, r, top_index=idx)
    # pointer
    pw = size * 0.05
    d.polygon([(cx - pw, cy - r - size * 0.07), (cx + pw, cy - r - size * 0.07), (cx, cy - r + size * 0.03)],
              fill=GOLD, outline=CREAM)
    # centre text
    if key == "bankrupt":
        text, sub, col = "BANKRUPT", "bank wiped", (230, 80, 80)
    elif key == "loseturn":
        text, sub, col = "LOSE A", "TURN", CREAM
    else:
        text, sub, col = key, "per letter", GOLD
    f = fit_font(d, text, "Arial Black.ttf", r * 0.5, int(r * 0.24), 20)
    centered(d, (cx, cy - r * 0.04), text, f, col)
    centered(d, (cx, cy + r * 0.11), sub, font("Arial Bold.ttf", int(r * 0.075)), CREAM)
    return im


def act_spin(size=400):
    im = rounded(size, GOLD)
    d = ImageDraw.Draw(im)
    draw_wheel(d, size / 2, size * 0.44, size * 0.30, top_index=0, ring=False)
    centered(d, (size / 2, size * 0.86), "SPIN", font("Arial Black.ttf", int(size * 0.17)), NAVY)
    return im


def act_vowel(size=400):
    im = rounded(size, (60, 170, 90))
    d = ImageDraw.Draw(im)
    centered(d, (size / 2, size * 0.36), "A E I O U", font("Arial Black.ttf", int(size * 0.15)), CREAM)
    centered(d, (size / 2, size * 0.64), "VOWEL", font("Arial Black.ttf", int(size * 0.15)), NAVY)
    centered(d, (size / 2, size * 0.84), "costs 250", font("Arial Bold.ttf", int(size * 0.09)), CREAM)
    return im


def act_solve(size=400):
    im = rounded(size, (214, 60, 60))
    d = ImageDraw.Draw(im)
    centered(d, (size / 2, size * 0.42), "SOLVE", font("Arial Black.ttf", int(size * 0.20)), CREAM)
    centered(d, (size / 2, size * 0.68), "the puzzle", font("Arial Bold.ttf", int(size * 0.10)), CREAM)
    return im


# ---- hand cards (the lucky_letters_actions deck, 2026-10-02): playing-card shape, navy with a gold
# frame, an icon in a coloured medallion, a title and a one-line subtitle
# SQUARE (Ankit 2026-10-02): the hand shows these cards square, so the old 484x680 portrait art came out
# squashed. Drawn square under new aliases (hand_*); the old action_* files stay for the prod deck until it moves.
CARD_W, CARD_H = 600, 600
ACT_GREEN = (46, 158, 91)
ACT_CORAL = (226, 87, 76)


def action_card(accent, title, sub, icon):
    im = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, CARD_W - 1, CARD_H - 1), radius=40, fill=NAVY, outline=GOLD, width=12)
    d.rounded_rectangle((28, 28, CARD_W - 29, CARD_H - 29), radius=26, outline=(*GOLD, 140), width=3)
    cx, cy, r = CARD_W / 2, 228, 138
    d.ellipse((cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10), fill=NAVY_DEEP)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=accent, outline=CREAM, width=8)
    icon(d, cx, cy, r)
    f = fit_font(d, title, "Arial Black.ttf", CARD_W - 120, 84, 40)
    centered(d, (cx, 440), title, f, CREAM)
    centered(d, (cx, 515), sub, font("Arial Bold.ttf", 42), GOLD)
    return im


def icon_wheel(d, cx, cy, r):
    draw_wheel(d, cx, cy + 10, r * 0.78, top_index=0, ring=True)
    pw = r * 0.13
    top = cy + 10 - r * 0.78
    d.polygon([(cx - pw, top - r * 0.16), (cx + pw, top - r * 0.16), (cx, top + r * 0.12)], fill=GOLD, outline=CREAM)


def icon_vowel(d, cx, cy, r):
    s = r * 1.05                                   # a letter tile with an "A", and a $250 price tag
    d.rounded_rectangle((cx - s / 2 - 18, cy - s / 2 - 8, cx + s / 2 - 18, cy + s / 2 - 8), radius=18,
                        fill=CREAM, outline=NAVY_DEEP, width=6)
    centered(d, (cx - 18, cy - 8), "A", font("Arial Black.ttf", int(s * 0.72)), NAVY)
    tx, ty = cx + r * 0.42, cy + r * 0.50
    d.rounded_rectangle((tx - 62, ty - 30, tx + 62, ty + 30), radius=14, fill=GOLD, outline=NAVY_DEEP, width=5)
    d.ellipse((tx - 50, ty - 6, tx - 38, ty + 6), fill=NAVY_DEEP)
    centered(d, (tx + 10, ty), "$250", font("Arial Black.ttf", 30), NAVY)


def icon_bulb(d, cx, cy, r):
    br = r * 0.50                                   # a lit bulb with rays
    by = cy - r * 0.12
    for k in range(8):
        a = math.radians(-90 + (k - 3.5) * 26)
        if abs(k - 3.5) > 3:
            continue
        x1, y1 = cx + math.cos(a) * (br + 18), by + math.sin(a) * (br + 18)
        x2, y2 = cx + math.cos(a) * (br + 50), by + math.sin(a) * (br + 50)
        d.line([(x1, y1), (x2, y2)], fill=CREAM, width=10)
    d.ellipse((cx - br, by - br, cx + br, by + br), fill=(255, 226, 120), outline=NAVY_DEEP, width=6)
    d.polygon([(cx - br * 0.55, by + br * 0.70), (cx + br * 0.55, by + br * 0.70),
               (cx + br * 0.40, by + br * 1.15), (cx - br * 0.40, by + br * 1.15)], fill=(255, 226, 120))
    for i in range(3):
        y = by + br * 1.18 + i * 17
        d.rounded_rectangle((cx - br * 0.45, y, cx + br * 0.45, y + 13), radius=6, fill=CREAM, outline=NAVY_DEEP, width=3)
    d.line([(cx - br * 0.2, by + br * 0.65), (cx - br * 0.2, by + br * 0.05), (cx, by + br * 0.25),
            (cx + br * 0.2, by + br * 0.05), (cx + br * 0.2, by + br * 0.65)], fill=(214, 140, 30), width=6)


ACTION_CARDS = {   # alias -> (deck card name, label, card args)
    "hand_spin": ("act_spin", "Spin the wheel", (GOLD, "SPIN", "the wheel", icon_wheel)),
    "hand_vowel": ("act_vowel", "Buy a vowel", (ACT_GREEN, "VOWEL", "buy one for $250", icon_vowel)),
    "hand_solve": ("act_solve", "Solve the puzzle", (ACT_CORAL, "SOLVE", "the puzzle", icon_bulb)),
}


def category_tile(label, size=400):
    im = rounded(size, NAVY, GOLD, int(size * 0.03))
    d = ImageDraw.Draw(im)
    centered(d, (size / 2, size * 0.22), "CATEGORY", font("Arial Bold.ttf", int(size * 0.09)), GOLD)
    words = label.split()
    # up to two lines
    lines = [label] if len(label) <= 9 or len(words) == 1 else [" ".join(words[:len(words) // 2]), " ".join(words[len(words) // 2:])]
    if len(words) == 3:
        # "Around / the House"; a short first word goes with the second: "In the / House"
        lines = [" ".join(words[:2]), words[2]] if len(words[0]) <= 3 else [words[0], " ".join(words[1:])]
    y = size * 0.55 if len(lines) == 1 else size * 0.47
    for line in lines:
        f = fit_font(d, line, "Arial Black.ttf", size * 0.86, int(size * 0.17), 26)
        centered(d, (size / 2, y), line, f, CREAM)
        y += size * 0.19
    return im


def category_letter_tile(ch, size=400):
    """A tile of the board's category row: Letterbox's letter-tile shape (gen_letterbox_assets.tile) in Lucky
    Letters' gold with a navy letter, so the category reads apart from the green phrase letters."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(size * 0.03)
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=int(size * 0.08), fill=GOLD)
    centered(d, (size / 2, size / 2), ch.upper(), font("Arial Black.ttf", int(size * 0.62)), NAVY)
    return im


# ---- ringed board tiles (2026-11-26, player feedback "looks janky"): every board createCard has
# background #14213D, and a face-up card fills its WHOLE cell, so the transparent margins of ct_<x> and
# Letterbox's g_<x> showed as a navy block behind the category row and behind revealed letters. Empty cells
# (space.png) and hidden letters (back.png) don't get that fill: the engine paints the cell WHITE under them
# (space.png over white = rgb(181,185,196), the gray measured in the screenshot).
# So these tiles are fully OPAQUE and redraw what that cell looked like before - white, then the gray slot
# (category) or the blue hidden tile (revealed letter) - with the letter tile inset on top, leaving a thin
# ring of the slot showing (Ankit approved the mockup).
CELL_WHITE = (255, 255, 255)
RING_LETTER_FRAC = 0.82   # letter tile image size / cell; from the approved mockup (68.5 px in an 83.5 px cell)


def ringed(slot, letter, size=400):
    im = Image.new("RGBA", (size, size), CELL_WHITE + (255,))
    im.alpha_composite(slot.resize((size, size), Image.LANCZOS))
    s = int(round(size * RING_LETTER_FRAC))
    o = (size - s) // 2
    im.alpha_composite(letter.convert("RGBA").resize((s, s), Image.LANCZOS), (o, o))
    return im.convert("RGB")   # opaque by construction: nothing left for the navy card background to show


def ringed_category_tile(ch):
    """rc_<x>: gold category letter on the gray empty-cell slot."""
    return ringed(space_tile(1200), category_letter_tile(ch, 1200))


def ringed_green_tile(letter):
    """rg_<x>: Letterbox's green g_<x> (fetched, not redrawn) on the blue hidden-letter tile."""
    g = Image.open(io.BytesIO(fetch("%s/g_%s.png" % (LETTERBOX_TILES, letter)))).convert("RGBA")
    return ringed(back_tile(1200), g)


def avatar():
    W = H = 400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, W - 6, H - 6), fill=GOLD)
    draw_wheel(d, W / 2, H / 2, 150, top_index=0)
    return im


# ------------------------------------------------------------------ big art
def banner():
    """1680x1200 (7:5) for the games page's tile, which is object-fit: cover at ~1.18:1 to ~1.52:1.
    Everything that matters sits in the safe zone x 170..1510, y 90..1110 (visible at every tile width);
    no edge frame, the background bleeds. Title across the top, the wheel on the left, the sample board +
    category on the right, the tagline pill along the bottom."""
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 54):
        d.line([(0, y), (W, y)], fill=(26, 40, 70), width=1)
    centered(d, (W / 2, 175), "LUCKY LETTERS", fit_font(d, "LUCKY LETTERS", "Arial Black.ttf", 1280, 140), CREAM)
    centered(d, (W / 2, 282), "Spin. Call a letter. Solve the phrase.", font("Arial Bold.ttf", 50), (200, 205, 220))
    # wheel on the left
    wx, wy, wr = 440, 680, 245
    draw_wheel(d, wx, wy, wr, top_index=0)
    pw = 28
    d.polygon([(wx - pw, wy - wr - 52), (wx + pw, wy - wr - 52), (wx, wy - wr + 20)], fill=GOLD, outline=CREAM)
    centered(d, (wx, wy), "500", font("Arial Black.ttf", 64), GOLD)
    # sample board on the right: "PIECE OF CAKE" with some letters hidden
    size, gap = 104, 12
    rows = [("PIECE", "gxgxg"), ("OF", "xg"), ("CAKE", "gxgg")]
    bcx = 1150
    bx = bcx - (5 * size + 4 * gap) // 2
    y = 455
    for word, mask in rows:
        x = bx
        for ch, m in zip(word, mask):
            if m == "g":
                t = rounded(size, GREEN)
                td = ImageDraw.Draw(t)
                centered(td, (size / 2, size / 2), ch, font("Arial Black.ttf", int(size * 0.62)), CREAM)
            else:
                t = back_tile(size)
            im.paste(t, (x, y), t)
            x += size + gap
        y += size + gap
    centered(d, (bcx, y + 36), "Category: Food & Drink", font("Arial Bold.ttf", 44), GOLD)
    d.rounded_rectangle((290, 980, W - 290, 1075), radius=34, fill=GOLD)
    tag = "Consonants pay. Vowels cost. Bankrupt hurts."
    centered(d, (W / 2, 1027), tag, fit_font(d, tag, "Arial Bold.ttf", 1020, 50), NAVY)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), NAVY_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(NAVY[i] * (1 - t) + NAVY_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    ghost = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    # faint wheels in two corners
    for (cx, cy, r) in ((-60, H + 40, 520), (W + 40, -40, 460)):
        n = 24
        step = 360 / n
        for i in range(n):
            col = (*GOLD, 26) if i % 2 else (*CREAM, 14)
            gd.pieslice((cx - r, cy - r, cx + r, cy + r), i * step, (i + 1) * step, fill=col)
    im.paste(ghost, (0, 0), ghost)
    return im


def board():
    W, H = 2600, 800     # ~13:4 like the widget
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, W - 10, H - 10), radius=40, outline=GOLD, width=8)
    return im


BOARD_LIGHT = (210, 217, 227)    # what e_colorize:90,co_rgb:E8EDF6 makes of board(): the widget's old look
BOARD_EDGE = (235, 228, 222)
LABEL_Y = 0.28                   # category label centre, as a fraction of the board height (trial and error)


def board_category(label):
    """The central widget's background for one category (Ankit 2026-10-05: players forget the category, so it
    sits on the board for the whole puzzle). Drawn light so the widget keeps textColor black.
    The engine fills the widget with the image and crops the overflow (cover), and the widget is about 1.6:1, so the
    image is drawn at that shape. Ankit's 2026-10-05 screenshot, as fractions of the widget height: the prompt bar
    covers the top ~8%, the 3 tile rows sit at ~38-71%. The category goes in the empty band between them
    (LABEL_Y), just the name - no "Category:"."""
    W, H = 1600, 1000
    im = Image.new("RGB", (W, H), BOARD_LIGHT)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, W - 8, H - 8), radius=30, outline=BOARD_EDGE, width=6)
    text = label.upper()
    f = fit_font(d, text, "Arial Black.ttf", W * 0.6, 84, 40)
    box = d.textbbox((0, 0), text, font=f)
    tw = box[2] - box[0]
    cy = H * LABEL_Y
    pill = (W / 2 - tw / 2 - 50, cy - 62, W / 2 + tw / 2 + 50, cy + 62)
    d.rounded_rectangle(pill, radius=62, fill=NAVY, outline=GOLD, width=5)
    centered(d, (W / 2, cy), text, f, CREAM)
    return im


# -------------------------------------------------------------------- upload
def sign(params):
    src = "&".join("%s=%s" % (k, params[k]) for k in sorted(params)) + SECRET
    return hashlib.sha1(src.encode()).hexdigest()


def upload(data, public_id, filename, content_type):
    ts = str(int(time.time()))
    params = {"folder": FOLDER, "invalidate": "true", "overwrite": "true",
              "public_id": public_id, "timestamp": ts}
    fields = dict(params)
    fields["signature"] = sign(params)
    fields["api_key"] = KEY
    boundary = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        body += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n'
                 % (boundary, k, v)).encode()
    body += ('--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\n'
             "Content-Type: %s\r\n\r\n" % (boundary, filename, content_type)).encode()
    body += data + b"\r\n" + ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/image/upload" % CLOUD,
                                 data=body, method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def png_bytes(im):
    b = io.BytesIO()
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(int(time.time())))     # perturbs bytes -> never de-duplicated
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def jpg_bytes(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--only", nargs="*", help="aliases to (re)generate and upload; default all. "
                                              "A trailing * matches a prefix, e.g. --only 'rc_*' 'rg_*'")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    files["banner"] = ("banner.png", png_bytes(banner()), "image/png")
    files["wallpaper"] = ("wallpaper.jpg", jpg_bytes(wallpaper()), "image/jpeg")
    files["board"] = ("board.jpg", jpg_bytes(board()), "image/jpeg")
    # (the per-category board backgrounds, board_<key> / board_category(), were dropped 2026-10-21 for the
    # category row of ct_<x> tiles - the old images stay on Cloudinary, unused)
    for suffix, ch in CAT_CHARS.items():
        files["ct_" + suffix] = ("ct_%s.png" % suffix, png_bytes(category_letter_tile(ch)), "image/png")
    for suffix, ch in CAT_CHARS.items():
        files["rc_" + suffix] = ("rc_%s.png" % suffix, png_bytes(ringed_category_tile(ch)), "image/png")
    for c in "abcdefghijklmnopqrstuvwxyz":
        files["rg_" + c] = ("rg_%s.png" % c, png_bytes(ringed_green_tile(c)), "image/png")
    files["back"] = ("back.png", png_bytes(back_tile()), "image/png")
    files["space"] = ("space.png", png_bytes(space_tile()), "image/png")
    files["clear"] = ("clear.png", png_bytes(clear_tile()), "image/png")
    files["act_spin"] = ("act_spin.png", png_bytes(act_spin()), "image/png")
    files["act_vowel"] = ("act_vowel.png", png_bytes(act_vowel()), "image/png")
    files["act_solve"] = ("act_solve.png", png_bytes(act_solve()), "image/png")
    files["avatar"] = ("avatar.png", png_bytes(avatar()), "image/png")
    for key, label in CATEGORIES.items():
        files["cat_" + key] = ("cat_%s.png" % key, png_bytes(category_tile(label)), "image/png")
    for key in sorted(set(WHEEL)):
        files["wedge_" + key] = ("wedge_%s.png" % key, png_bytes(wedge_card(key)), "image/png")
    for alias, spec in ACTION_CARDS.items():
        files[alias] = (alias + ".png", png_bytes(action_card(*spec[2])), "image/png")
    if args.only:
        want = lambda k: any(k == p or (p.endswith("*") and k.startswith(p[:-1])) for p in args.only)
        files = {k: v for k, v in files.items() if want(k)}

    # contact sheet for a human eyeball
    tiles = [k for k in files if k not in ("banner", "wallpaper", "board") and not k.startswith("board_")]
    cols = 8
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 210, rows * 210), NAVY_DEEP)
    for i, k in enumerate(tiles):
        im = Image.open(io.BytesIO(files[k][1])).convert("RGBA").resize((200, 200))
        sheet.paste(im, ((i % cols) * 210 + 5, (i // cols) * 210 + 5), im)
    if tiles:
        sheet.save(os.path.join(ART, "contact_sheet.png"))

    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
    print("wrote %d files to %s" % (len(files), os.path.relpath(ART)))
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    bad = []
    for alias, (fname, data, ctype) in files.items():
        res = upload(data, alias, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, alias, ext)      # version-less
        live = fetch(url)
        origin = fetch(res["secure_url"])
        ok = hashlib.sha1(live).hexdigest() == hashlib.sha1(origin).hexdigest()
        if not ok:
            bad.append(alias)
        out[alias] = {"url": url, "bytes": len(data),
                      "sha1_upload": hashlib.sha1(data).hexdigest()[:12],
                      "sha1_live": hashlib.sha1(live).hexdigest()[:12],
                      "sha1_origin": hashlib.sha1(origin).hexdigest()[:12],
                      "secure_url": res["secure_url"]}
        print("%-22s -> %s  (%s, live==origin: %s)" % (alias, url, res.get("format"), ok))
    out["_letterbox_tiles"] = {"url": LETTERBOX_TILES, "note": "g_<letter>.png reused for revealed letters"}
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON, "| stale live copies:", bad or "none")


if __name__ == "__main__":
    main()
