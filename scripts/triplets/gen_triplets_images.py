#!/usr/bin/env python3
"""Render and upload every Triplets image asset: 12 card faces (one per number,
each with a baby-animal motif), the cardback, the LOWEST / HIGHEST button
images, banner, wallpaper and the widget table background.

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/triplets/gen_triplets_images.py --local   # render only
  /usr/bin/python3 scripts/triplets/gen_triplets_images.py           # render + upload
  /usr/bin/python3 scripts/triplets/gen_triplets_images.py --sheet   # contact sheet

Writes scripts/triplets/triplets_images.json — alias -> version-less Cloudinary
URL, read by gen_triplets_cards.py and gen_triplets.py.
"""
import argparse
import hashlib
import json
import math
import os
import re
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "triplets_images.json")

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


API_KEY, API_SECRET = _cloudinary_creds()
FOLDER = "images/zee_games/triplets"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

CARD_W, CARD_H = 500, 500          # square (Ankit 2026-09-30); the widget is told ratio "1"

INK = (52, 44, 72)
WHITE = (255, 255, 255)
CREAM = (255, 250, 240)
GOLD = (245, 196, 66)
GOLD_DARK = (196, 140, 20)

# number -> (animal, card background, head colour, ear colour, accent colour)
ANIMALS = {
    1:  ("CHICK",    (255, 244, 200), (255, 220, 70),  (255, 220, 70),  (255, 150, 40)),
    2:  ("DUCKLING", (220, 240, 255), (255, 232, 110), (255, 232, 110), (255, 160, 60)),
    3:  ("PIGLET",   (255, 228, 236), (255, 178, 196), (255, 150, 176), (230, 110, 140)),
    4:  ("LAMB",     (232, 246, 232), (250, 246, 236), (232, 224, 212), (120, 110, 100)),
    5:  ("KITTEN",   (236, 232, 250), (170, 170, 190), (140, 140, 165), (240, 150, 170)),
    6:  ("PUPPY",    (255, 236, 214), (198, 142, 92),  (150, 100, 60),  (60, 40, 30)),
    7:  ("BUNNY",    (255, 246, 214), (240, 240, 245), (255, 200, 215), (240, 150, 170)),
    8:  ("CALF",     (226, 242, 250), (245, 240, 230), (90, 70, 60),    (240, 170, 160)),
    9:  ("FOAL",     (250, 234, 216), (196, 120, 70),  (150, 90, 50),   (70, 45, 30)),
    10: ("FAWN",     (236, 246, 222), (210, 160, 100), (190, 140, 90),  (250, 240, 220)),
    11: ("CUB",      (238, 226, 214), (140, 96, 60),   (110, 74, 44),   (220, 190, 160)),
    12: ("OWLET",    (226, 232, 246), (150, 130, 120), (120, 100, 92),  (255, 200, 80)),
}


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def ell(d, cx, cy, rx, ry, fill, outline=None, width=0):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=width)


# ── baby-animal faces ───────────────────────────────────────────────────────
def eyes(d, cx, cy, dx, r=14, dy=0):
    for s in (-1, 1):
        ell(d, cx + s * dx, cy + dy, r, r, INK)
        ell(d, cx + s * dx + r * 0.35, cy + dy - r * 0.35, r * 0.35, r * 0.35, WHITE)


def cheeks(d, cx, cy, dx, color, r=18):
    for s in (-1, 1):
        ell(d, cx + s * dx, cy, r, r * 0.7, color)


def face(d, n, cx, cy, R):
    """Draw baby animal number n with its head centred at (cx, cy), radius R."""
    animal, _bg, head, ear, accent = ANIMALS[n]
    outline = INK
    W = 6
    if animal == "CHICK":
        ell(d, cx, cy, R * 0.95, R, head, outline, W)
        # tuft
        for dx, h in ((-18, 30), (0, 42), (18, 30)):
            d.line([(cx + dx, cy - R + 8), (cx + dx * 1.6, cy - R - h)], fill=accent, width=8)
        eyes(d, cx, cy - R * 0.1, R * 0.38)
        d.polygon([(cx - 26, cy + R * 0.28), (cx + 26, cy + R * 0.28), (cx, cy + R * 0.58)], fill=accent, outline=outline)
        cheeks(d, cx, cy + R * 0.25, R * 0.72, (255, 190, 150))
    elif animal == "DUCKLING":
        ell(d, cx, cy, R * 0.98, R * 0.92, head, outline, W)
        d.line([(cx - 10, cy - R * 0.9), (cx + 4, cy - R * 1.25)], fill=accent, width=8)
        eyes(d, cx, cy - R * 0.15, R * 0.36)
        # wide bill
        rrect(d, [cx - R * 0.55, cy + R * 0.22, cx + R * 0.55, cy + R * 0.62], 26, accent, outline, W)
        d.line([(cx - R * 0.45, cy + R * 0.42), (cx + R * 0.45, cy + R * 0.42)], fill=outline, width=4)
    elif animal == "PIGLET":
        for s in (-1, 1):
            d.polygon([(cx + s * R * 0.45, cy - R * 0.55), (cx + s * R * 1.05, cy - R * 1.05),
                       (cx + s * R * 0.95, cy - R * 0.2)], fill=ear, outline=outline)
        ell(d, cx, cy, R, R * 0.92, head, outline, W)
        eyes(d, cx, cy - R * 0.2, R * 0.4)
        ell(d, cx, cy + R * 0.32, R * 0.42, R * 0.3, ear, outline, W)
        for s in (-1, 1):
            ell(d, cx + s * R * 0.16, cy + R * 0.32, 9, 12, accent)
        cheeks(d, cx, cy + R * 0.12, R * 0.78, (255, 150, 176))
    elif animal == "LAMB":
        # woolly fringe
        for k in range(9):
            a = math.pi + k * math.pi / 8
            ell(d, cx + R * 1.02 * math.cos(a), cy + R * 0.95 * math.sin(a), R * 0.28, R * 0.28, ear, outline, W)
        for s in (-1, 1):
            ell(d, cx + s * R * 1.05, cy + R * 0.05, R * 0.38, R * 0.2, ear, outline, W)
        ell(d, cx, cy + R * 0.1, R * 0.82, R * 0.9, head, outline, W)
        eyes(d, cx, cy - R * 0.08, R * 0.36)
        ell(d, cx, cy + R * 0.5, 16, 12, accent)
        cheeks(d, cx, cy + R * 0.3, R * 0.6, (255, 200, 200))
    elif animal == "KITTEN":
        for s in (-1, 1):
            d.polygon([(cx + s * R * 0.3, cy - R * 0.7), (cx + s * R * 0.85, cy - R * 1.35),
                       (cx + s * R * 0.98, cy - R * 0.35)], fill=head, outline=outline)
            d.polygon([(cx + s * R * 0.45, cy - R * 0.72), (cx + s * R * 0.8, cy - R * 1.12),
                       (cx + s * R * 0.88, cy - R * 0.5)], fill=accent)
        ell(d, cx, cy, R, R * 0.9, head, outline, W)
        eyes(d, cx, cy - R * 0.12, R * 0.4)
        d.polygon([(cx - 14, cy + R * 0.28), (cx + 14, cy + R * 0.28), (cx, cy + R * 0.42)], fill=accent, outline=outline)
        for s in (-1, 1):
            for k in (-1, 0, 1):
                d.line([(cx + s * R * 0.3, cy + R * 0.42 + k * 12), (cx + s * R * 0.95, cy + R * 0.35 + k * 20)], fill=INK, width=4)
    elif animal == "PUPPY":
        for s in (-1, 1):
            ell(d, cx + s * R * 0.95, cy + R * 0.05, R * 0.32, R * 0.62, ear, outline, W)
        ell(d, cx, cy, R, R * 0.92, head, outline, W)
        # muzzle patch
        ell(d, cx, cy + R * 0.38, R * 0.5, R * 0.36, (240, 220, 190))
        eyes(d, cx, cy - R * 0.15, R * 0.4)
        ell(d, cx, cy + R * 0.22, 22, 16, accent)
        d.line([(cx, cy + R * 0.38), (cx, cy + R * 0.55)], fill=INK, width=5)
        ell(d, cx, cy + R * 0.66, 18, 10, (230, 120, 120))
    elif animal == "BUNNY":
        for s in (-1, 1):
            ell(d, cx + s * R * 0.42, cy - R * 1.15, R * 0.24, R * 0.75, head, outline, W)
            ell(d, cx + s * R * 0.42, cy - R * 1.15, R * 0.12, R * 0.55, ear)
        ell(d, cx, cy, R * 0.92, R * 0.95, head, outline, W)
        eyes(d, cx, cy - R * 0.12, R * 0.38)
        ell(d, cx, cy + R * 0.28, 14, 10, ear)
        for s in (-1, 1):
            ell(d, cx + s * 12, cy + R * 0.5, 12, 15, WHITE, outline, 3)
        cheeks(d, cx, cy + R * 0.2, R * 0.65, accent)
    elif animal == "CALF":
        for s in (-1, 1):
            ell(d, cx + s * R * 0.98, cy - R * 0.15, R * 0.36, R * 0.22, ear, outline, W)
            ell(d, cx + s * R * 0.5, cy - R * 1.02, R * 0.16, R * 0.22, (230, 220, 200), outline, W)
        ell(d, cx, cy, R, R * 0.95, head, outline, W)
        ell(d, cx - R * 0.35, cy - R * 0.4, R * 0.36, R * 0.3, ear)  # patch
        eyes(d, cx, cy - R * 0.12, R * 0.4)
        ell(d, cx, cy + R * 0.45, R * 0.55, R * 0.36, accent, outline, W)
        for s in (-1, 1):
            ell(d, cx + s * R * 0.2, cy + R * 0.45, 11, 14, INK)
    elif animal == "FOAL":
        for s in (-1, 1):
            d.polygon([(cx + s * R * 0.35, cy - R * 0.7), (cx + s * R * 0.6, cy - R * 1.35),
                       (cx + s * R * 0.92, cy - R * 0.5)], fill=head, outline=outline)
        ell(d, cx, cy, R * 0.9, R, head, outline, W)
        # mane + blaze
        for k in range(-2, 3):
            d.line([(cx + k * 12, cy - R * 0.95), (cx + k * 18, cy - R * 1.3)], fill=ear, width=10)
        d.polygon([(cx - 14, cy - R * 0.7), (cx + 14, cy - R * 0.7), (cx + 10, cy + R * 0.3), (cx - 10, cy + R * 0.3)], fill=(245, 235, 220))
        eyes(d, cx, cy - R * 0.15, R * 0.42)
        ell(d, cx, cy + R * 0.55, R * 0.5, R * 0.34, ear, outline, W)
        for s in (-1, 1):
            ell(d, cx + s * R * 0.2, cy + R * 0.55, 10, 13, accent)
    elif animal == "FAWN":
        for s in (-1, 1):
            ell(d, cx + s * R * 0.98, cy - R * 0.55, R * 0.42, R * 0.22, ear, outline, W)
        ell(d, cx, cy, R * 0.9, R, head, outline, W)
        for (px, py) in ((-0.45, -0.55), (0.4, -0.6), (-0.15, -0.85), (0.6, -0.15), (-0.62, -0.1)):
            ell(d, cx + px * R, cy + py * R, 9, 9, accent)
        eyes(d, cx, cy - R * 0.1, R * 0.4)
        ell(d, cx, cy + R * 0.5, R * 0.42, R * 0.3, (235, 205, 165), outline, W)
        ell(d, cx, cy + R * 0.42, 16, 11, INK)
    elif animal == "CUB":
        for s in (-1, 1):
            ell(d, cx + s * R * 0.78, cy - R * 0.72, R * 0.34, R * 0.34, head, outline, W)
            ell(d, cx + s * R * 0.78, cy - R * 0.72, R * 0.16, R * 0.16, accent)
        ell(d, cx, cy, R, R * 0.95, head, outline, W)
        ell(d, cx, cy + R * 0.42, R * 0.5, R * 0.38, accent, outline, W)
        eyes(d, cx, cy - R * 0.15, R * 0.4)
        ell(d, cx, cy + R * 0.3, 22, 16, INK)
        d.line([(cx, cy + R * 0.42), (cx, cy + R * 0.6)], fill=INK, width=5)
    elif animal == "OWLET":
        for s in (-1, 1):
            d.polygon([(cx + s * R * 0.4, cy - R * 0.75), (cx + s * R * 1.0, cy - R * 1.25),
                       (cx + s * R * 0.98, cy - R * 0.3)], fill=head, outline=outline)
        ell(d, cx, cy, R, R * 1.0, head, outline, W)
        # big eye discs
        for s in (-1, 1):
            ell(d, cx + s * R * 0.42, cy - R * 0.1, R * 0.4, R * 0.4, (250, 246, 236), outline, W)
            ell(d, cx + s * R * 0.42, cy - R * 0.1, R * 0.2, R * 0.2, INK)
            ell(d, cx + s * R * 0.42 + 8, cy - R * 0.18, 7, 7, WHITE)
        d.polygon([(cx - 16, cy + R * 0.28), (cx + 16, cy + R * 0.28), (cx, cy + R * 0.55)], fill=accent, outline=outline)
        # belly feathers
        for k in range(3):
            y = cy + R * 0.62 + k * 14
            for s in (-1, 0, 1):
                d.arc([cx + s * 26 - 12, y - 8, cx + s * 26 + 12, y + 8], 0, 180, fill=ear, width=3)


# ── cards ───────────────────────────────────────────────────────────────────
def card_frame(bg, gold=False):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 40, fill=bg, outline=INK, width=8)
    if gold:
        rrect(d, [16, 16, CARD_W - 17, CARD_H - 17], 30, fill=None, outline=GOLD, width=10)
        rrect(d, [30, 30, CARD_W - 31, CARD_H - 31], 24, fill=None, outline=GOLD_DARK, width=3)
    else:
        rrect(d, [22, 22, CARD_W - 23, CARD_H - 23], 30, fill=None, outline=WHITE, width=4)
    return img, d


def render_number(n):
    animal, bg, head, ear, accent = ANIMALS[n]
    img, d = card_frame(bg, gold=(n == 7))
    num = str(n)
    # the big number is the only rank on the card (no corner indices)
    big = font(FONT_BLACK, 130 if n < 10 else 112)
    text_center(d, (CARD_W / 2, 98), num, big, INK)
    # animal (head sized so bunny ears / chick tufts clear the number)
    face(d, n, CARD_W / 2, 298 if n == 7 else 312, 70)
    text_center(d, (CARD_W / 2, 404 if n == 7 else 440), animal, font(FONT_BOLD, 36), INK)
    if n == 7:
        # little crown beside the 7 -- the instant-win triplet
        cx, cy = CARD_W / 2 + 118, 78
        d.polygon([(cx - 34, cy + 17), (cx - 34, cy - 9), (cx - 17, cy + 4), (cx, cy - 19),
                   (cx + 17, cy + 4), (cx + 34, cy - 9), (cx + 34, cy + 17)], fill=GOLD, outline=INK)
        d.line([(cx - 34, cy + 17), (cx + 34, cy + 17)], fill=INK, width=3)
        text_center(d, (CARD_W / 2, 438), "instant win!", font(FONT_BOLD, 26), GOLD_DARK)
    return img


def render_cardback():
    img = Image.new("RGB", (CARD_W, CARD_H), (72, 120, 130))
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 40, fill=(72, 120, 130), outline=INK, width=8)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 28, fill=(92, 148, 158), outline=CREAM, width=5)
    # repeating trios of dots
    step = 74
    for y in range(80, CARD_H - 60, step):
        for x in range(70, CARD_W - 40, step):
            for k, (dx, dy) in enumerate(((-14, 8), (0, -12), (14, 8))):
                ell(d, x + dx, y + dy, 8, 8, CREAM if (x // step + y // step) % 2 == 0 else (200, 226, 230))
    # centre badge
    ell(d, CARD_W / 2, CARD_H / 2, 105, 105, (72, 120, 130), CREAM, 6)
    text_center(d, (CARD_W / 2, CARD_H / 2 - 6), "?", font(FONT_BLACK, 130), CREAM)
    return img


def render_button(kind):
    """The LOWEST / HIGHEST click targets (shown as the empty-deck image)."""
    lo = kind == "lo"
    bg = (222, 236, 255) if lo else (255, 230, 220)
    col = (46, 110, 200) if lo else (214, 84, 60)
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 40, fill=bg, outline=col, width=10)
    rrect(d, [24, 24, CARD_W - 25, CARD_H - 25], 30, fill=None, outline=WHITE, width=4)
    # arrow
    cx = CARD_W / 2
    if lo:
        d.polygon([(cx - 60, 120), (cx + 60, 120), (cx, 200)], fill=col, outline=INK)
        d.rectangle([cx - 24, 55, cx + 24, 124], fill=col, outline=INK, width=4)
    else:
        d.polygon([(cx - 60, 135), (cx + 60, 135), (cx, 55)], fill=col, outline=INK)
        d.rectangle([cx - 24, 131, cx + 24, 200], fill=col, outline=INK, width=4)
    text_center(d, (cx, 290), "LOWEST" if lo else "HIGHEST", font(FONT_BLACK, 64), col)
    text_center(d, (cx, 360), "card", font(FONT_BOLD, 42), INK)
    text_center(d, (cx, 425), "click to ask", font(FONT_BOLD, 30), (110, 110, 130))
    return img


def render_banner():
    # 7:5 (1680x1200) for the games page tile (object-fit: cover, 1.18-1.52:1):
    # the three bunny 7s stay inside the safe zone x 170..1510, y 90..1110
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), (250, 240, 225))
    d = ImageDraw.Draw(img)
    # soft dots
    for y in range(60, H, 120):
        for x in range(60, W, 120):
            ell(d, x, y, 14, 14, (240, 226, 206))
    # rounded mask so the card corners don't show white over the dots
    S = 500
    mask = Image.new("L", (CARD_W, CARD_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, CARD_W - 1, CARD_H - 1], radius=40, fill=255)
    for ang in (-14, 14, 0):               # centre card last, on top
        c = render_number(7).convert("RGBA")
        c.putalpha(mask)
        c = c.resize((S, S), Image.LANCZOS)
        c = c.rotate(-ang, resample=Image.BICUBIC, expand=True)
        cx = W / 2 + ang * 26
        cy = H / 2 + abs(ang) * 2
        img.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)), c)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), (236, 242, 236))
    d = ImageDraw.Draw(img)
    for y in range(-40, H + 80, 110):
        for x in range(-40, W + 80, 110):
            off = 55 if (y // 110) % 2 else 0
            ell(d, x + off, y, 22, 22, (224, 234, 226))
    return img


def render_table():
    W, H = 1200, 700
    img = Image.new("RGB", (W, H), (214, 232, 218))
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = (int(214 - 18 * t), int(232 - 16 * t), int(218 - 14 * t))
        d.line([(0, i), (W, i)], fill=c)
    return img


RENDERS = {f"n{n}": (lambda n=n: render_number(n)) for n in range(1, 13)}
RENDERS.update({
    "cardback": render_cardback,
    "lo_button": lambda: render_button("lo"),
    "hi_button": lambda: render_button("hi"),
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "table": render_table,
})


def upload(path, public_id):
    ts = str(int(time.time()))
    sig = hashlib.sha1(
        f"folder={FOLDER}&invalidate=true&overwrite=true&public_id={public_id}"
        f"&timestamp={ts}{API_SECRET}".encode()).hexdigest()
    b = "----CloudinaryBoundary12345"
    data = open(path, "rb").read()
    parts = []
    for n, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", FOLDER),
                 ("public_id", public_id), ("overwrite", "true"),
                 ("invalidate", "true"), ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(),
                  f'Content-Disposition: form-data; name="{n}"\r\n\r\n'.encode(),
                  f"{v}\r\n".encode()]
    parts += [f"--{b}\r\n".encode(),
              f'Content-Disposition: form-data; name="file"; filename="{public_id}.png"\r\n'.encode(),
              b"Content-Type: image/png\r\n\r\n", data, b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.cloudinary.com/v1_1/{CLOUD}/image/upload",
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def contact_sheet(paths):
    thumbs = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im.thumbnail((200, 320))
        thumbs.append(im)
    cols = 6
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 210, rows * 330), (40, 40, 40))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 210 + 5, (i // cols) * 330 + 5))
    out = os.path.join(OUT_DIR, "_sheet.png")
    sheet.save(out)
    print("sheet", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--sheet", action="store_true", help="also write a contact sheet")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    paths = []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))
        img.save(path, pnginfo=meta)
        paths.append(path)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            print("  uploaded", url)
    if args.sheet:
        contact_sheet(paths)
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
