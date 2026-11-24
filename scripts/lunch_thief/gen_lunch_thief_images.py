#!/usr/bin/env python3
"""Render and upload every Lunch Thief image asset: banner, wallpaper, three
role avatars, the four night-state cards, the morning card and six clock icons
for the hour vote.

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/lunch_thief/gen_lunch_thief_images.py --local   # render only
  /usr/bin/python3 scripts/lunch_thief/gen_lunch_thief_images.py           # render + upload

Writes scripts/lunch_thief/lunch_thief_images.json — alias -> version-less
Cloudinary URL, read by gen_lunch_thief.py.
"""
import argparse
import hashlib
import json
import math
import os
import random
import re
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "lunch_thief_images.json")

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
FOLDER = "images/zee_games/lunch_thief"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

# Palette — office kitchen: mint tiles, steel fridge, mustard, ketchup red, night navy
MINT = (214, 240, 228)
MINT_DEEP = (150, 205, 180)
TILE_LINE = (170, 210, 190)
STEEL = (196, 204, 212)
STEEL_DARK = (140, 150, 162)
STEEL_LIGHT = (232, 236, 240)
INK = (30, 34, 44)
NAVY = (20, 32, 64)
NIGHT = (28, 36, 70)
NIGHT_DEEP = (14, 18, 40)
MOON = (255, 240, 180)
MUSTARD = (240, 180, 40)
BREAD = (232, 190, 120)
CRUST = (176, 120, 60)
LETTUCE = (120, 190, 80)
TOMATO = (220, 70, 60)
CHEESE = (255, 210, 80)
RED = (216, 50, 50)
TEAL = (78, 193, 208)
WHITE = (255, 255, 255)
CREAM = (255, 249, 236)
SKIN = (255, 214, 170)
SKIN_2 = (214, 165, 120)
GREY = (154, 165, 177)
SHADOW = (60, 70, 90)
PAPER = (255, 253, 245)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def tiles(draw, w, h, size=90, fill=MINT, line=TILE_LINE):
    draw.rectangle([0, 0, w, h], fill=fill)
    for x in range(0, w + size, size):
        draw.line([(x, 0), (x, h)], fill=line, width=4)
    for y in range(0, h + size, size):
        draw.line([(0, y), (w, y)], fill=line, width=4)


def sandwich(draw, cx, cy, w, bite=False, bg=MINT):
    """A side-on sandwich: bread, lettuce, tomato, cheese, bread. Optional bite (cut in `bg`)."""
    h = w * 0.55
    x0, y0 = cx - w / 2, cy - h / 2
    layers = [(BREAD, 0.0, 0.28), (LETTUCE, 0.26, 0.42), (TOMATO, 0.40, 0.56),
              (CHEESE, 0.54, 0.70), (BREAD, 0.68, 1.0)]
    for col, a, b in layers:
        rrect(draw, [x0, y0 + h * a, x0 + w, y0 + h * b], int(w * 0.06), fill=col, outline=INK, width=5)
    # crust shading on the top slice
    draw.arc([x0, y0, x0 + w, y0 + h * 0.5], 180, 360, fill=CRUST, width=7)
    if bite:
        r = w * 0.2
        draw.ellipse([x0 + w - r * 1.2, y0 - r * 0.3, x0 + w + r * 0.8, y0 + r * 1.7], fill=bg)
        draw.ellipse([x0 + w - r * 0.9, y0 + r * 0.9, x0 + w + r * 0.9, y0 + r * 2.7], fill=bg)


def fridge(draw, x, y, w, h, open_door=True, shelves=True, contents="full", bg=MINT):
    """A steel fridge, optionally with the door swung open to the right."""
    rrect(draw, [x, y, x + w, y + h], int(w * 0.06), fill=STEEL, outline=INK, width=8)
    if open_door:
        # interior
        rrect(draw, [x + 14, y + 14, x + w - 14, y + h - 14], int(w * 0.04), fill=STEEL_LIGHT, outline=INK, width=5)
        if shelves:
            for k in (0.36, 0.64):
                draw.line([(x + 18, y + h * k), (x + w - 18, y + h * k)], fill=STEEL_DARK, width=7)
        # the door, swung open to the right
        door = [x + w - 6, y, x + w + w * 0.45, y + h]
        rrect(draw, door, int(w * 0.05), fill=STEEL, outline=INK, width=8)
        rrect(draw, [door[0] + 18, y + h * 0.15, door[2] - 18, y + h * 0.3], 10, fill=STEEL_LIGHT, outline=INK, width=4)
        rrect(draw, [door[0] + 18, y + h * 0.5, door[2] - 18, y + h * 0.65], 10, fill=STEEL_LIGHT, outline=INK, width=4)
        # contents
        if contents == "full":
            sandwich(draw, x + w / 2, y + h * 0.5, w * 0.6)
            # a yoghurt and a bottle on the top shelf
            rrect(draw, [x + w * 0.2, y + h * 0.2, x + w * 0.38, y + h * 0.35], 8, fill=WHITE, outline=INK, width=4)
            rrect(draw, [x + w * 0.6, y + h * 0.16, x + w * 0.72, y + h * 0.35], 8, fill=TEAL, outline=INK, width=4)
        elif contents == "empty":
            rrect(draw, [x + w * 0.2, y + h * 0.2, x + w * 0.38, y + h * 0.35], 8, fill=WHITE, outline=INK, width=4)
            rrect(draw, [x + w * 0.6, y + h * 0.16, x + w * 0.72, y + h * 0.35], 8, fill=TEAL, outline=INK, width=4)
            # crumbs where the sandwich was
            rnd = random.Random(7)
            for _ in range(14):
                cx = x + w * 0.25 + rnd.random() * w * 0.5
                cy = y + h * 0.58 + rnd.random() * h * 0.05
                draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=CRUST)
    else:
        draw.line([(x + 14, y + h * 0.4), (x + w - 14, y + h * 0.4)], fill=INK, width=8)
        rrect(draw, [x + w * 0.8, y + h * 0.15, x + w * 0.88, y + h * 0.35], 8, fill=INK)
        rrect(draw, [x + w * 0.8, y + h * 0.48, x + w * 0.88, y + h * 0.75], 8, fill=INK)


def person(draw, cx, cy, r, skin=SKIN, shirt=TEAL, mood="smile", mask=False, shh=False, lanyard=False, hat=None):
    """Bust of a cartoon office worker, head radius r."""
    # shoulders
    draw.chord([cx - r * 1.6, cy + r * 0.8, cx + r * 1.6, cy + r * 3.2], 180, 360, fill=shirt, outline=INK, width=8)
    # collar
    draw.polygon([(cx - r * 0.35, cy + r * 0.95), (cx, cy + r * 1.35), (cx + r * 0.35, cy + r * 0.95)], fill=WHITE, outline=INK)
    if lanyard:
        draw.line([(cx - r * 0.3, cy + r * 1.0), (cx - r * 0.05, cy + r * 1.9)], fill=RED, width=7)
        draw.line([(cx + r * 0.3, cy + r * 1.0), (cx + r * 0.05, cy + r * 1.9)], fill=RED, width=7)
        rrect(draw, [cx - r * 0.3, cy + r * 1.85, cx + r * 0.3, cy + r * 2.35], 8, fill=WHITE, outline=INK, width=5)
        draw.rectangle([cx - r * 0.2, cy + r * 1.95, cx + r * 0.2, cy + r * 2.05], fill=GREY)
        draw.rectangle([cx - r * 0.2, cy + r * 2.12, cx + r * 0.05, cy + r * 2.2], fill=GREY)
    # head
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=skin, outline=INK, width=8)
    # hair
    if hat == "beanie":
        draw.chord([cx - r * 1.02, cy - r * 1.1, cx + r * 1.02, cy + r * 0.1], 180, 360, fill=NAVY, outline=INK, width=8)
        rrect(draw, [cx - r * 1.05, cy - r * 0.42, cx + r * 1.05, cy - r * 0.2], 8, fill=NIGHT, outline=INK, width=5)
    else:
        draw.chord([cx - r, cy - r, cx + r, cy + r * 0.05], 190, 350, fill=INK)
    if mask:
        # burglar eye mask
        for sx in (-1, 1):
            ex = cx + sx * r * 0.42
            draw.ellipse([ex - r * 0.36, cy - r * 0.5, ex + r * 0.36, cy - r * 0.02], fill=INK)
            draw.ellipse([ex - r * 0.14, cy - r * 0.38, ex + r * 0.14, cy - r * 0.14], fill=WHITE)
            draw.ellipse([ex - r * 0.06, cy - r * 0.32, ex + r * 0.06, cy - r * 0.2], fill=INK)
        draw.line([(cx - r * 0.1, cy - r * 0.28), (cx + r * 0.1, cy - r * 0.28)], fill=INK, width=8)
    else:
        for sx in (-1, 1):
            ex = cx + sx * r * 0.4
            draw.ellipse([ex - r * 0.1, cy - r * 0.35, ex + r * 0.1, cy - r * 0.15], fill=INK)
    if shh:
        draw.line([(cx - r * 0.25, cy + r * 0.45), (cx + r * 0.25, cy + r * 0.45)], fill=INK, width=8)
        # index finger to lips
        rrect(draw, [cx - r * 0.1, cy + r * 0.1, cx + r * 0.12, cy + r * 1.1], int(r * 0.1), fill=skin, outline=INK, width=6)
        draw.chord([cx - r * 0.45, cy + r * 0.75, cx + r * 0.45, cy + r * 1.55], 0, 360, fill=skin, outline=INK, width=6)
    elif mood == "smile":
        draw.arc([cx - r * 0.5, cy - r * 0.1, cx + r * 0.5, cy + r * 0.6], 20, 160, fill=INK, width=9)
    elif mood == "grin":
        draw.chord([cx - r * 0.5, cy - r * 0.05, cx + r * 0.5, cy + r * 0.6], 10, 170, fill=INK)
        draw.chord([cx - r * 0.42, cy + 0.02 * r, cx + r * 0.42, cy + r * 0.32], 10, 170, fill=WHITE)
    elif mood == "worried":
        draw.arc([cx - r * 0.4, cy + r * 0.25, cx + r * 0.4, cy + r * 0.7], 200, 340, fill=INK, width=9)


def moon_and_stars(draw, w, h, seed=1):
    rnd = random.Random(seed)
    for _ in range(60):
        x, y = rnd.randint(0, w), rnd.randint(0, int(h * 0.7))
        s = rnd.randint(2, 5)
        draw.ellipse([x - s, y - s, x + s, y + s], fill=MOON)
    cx, cy, r = w * 0.82, h * 0.2, min(w, h) * 0.11
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=MOON, outline=INK, width=6)
    draw.ellipse([cx - r * 0.5, cy - r * 1.15, cx + r * 1.1, cy + r * 0.45], fill=NIGHT)


def render_banner():
    S = 1080
    img = Image.new("RGB", (S, S), MINT)
    d = ImageDraw.Draw(img)
    tiles(d, S, S, 108)
    # counter top
    d.rectangle([0, 760, S, S], fill=STEEL_DARK)
    d.rectangle([0, 740, S, 775], fill=STEEL_LIGHT, outline=INK, width=6)
    # fridge on the left, door open, empty shelf
    fridge(d, 90, 300, 300, 470, open_door=True, contents="empty")
    # big sandwich with a bite, held up on the right
    sandwich(d, 760, 520, 340, bite=True)
    # a masked thief peeking from behind the fridge door
    person(d, 620, 420, 95, shirt=NAVY, mask=True, mood="grin", hat="beanie")
    # title plaque
    rrect(d, [110, 60, 970, 280], 44, fill=PAPER, outline=INK, width=10)
    text_center(d, (540, 125), "LUNCH", font(FONT_BLACK, 118), RED)
    text_center(d, (540, 225), "THIEF", font(FONT_BLACK, 118), NAVY)
    # sticky note on the fridge door
    d.polygon([(410, 330), (560, 320), (566, 450), (416, 460)], fill=CHEESE, outline=INK)
    text_center(d, (488, 372), "DO NOT", font(FONT_BOLD, 30), INK)
    text_center(d, (488, 412), "TOUCH!", font(FONT_BOLD, 30), INK)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), NIGHT_DEEP)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = (int(NIGHT_DEEP[0] + (NIGHT[0] - NIGHT_DEEP[0]) * (1 - t)),
             int(NIGHT_DEEP[1] + (NIGHT[1] - NIGHT_DEEP[1]) * (1 - t)),
             int(NIGHT_DEEP[2] + (NIGHT[2] - NIGHT_DEEP[2]) * (1 - t)))
        d.line([(0, i), (W, i)], fill=c)
    # faint tile grid
    for x in range(0, W, 100):
        d.line([(x, 0), (x, H)], fill=(24, 30, 62), width=3)
    for y in range(0, H, 100):
        d.line([(0, y), (W, y)], fill=(24, 30, 62), width=3)
    moon_and_stars(d, W, H, seed=3)
    # the office kitchen silhouette along the bottom
    d.rectangle([0, 720, W, H], fill=(22, 28, 56))
    d.rectangle([0, 700, W, 725], fill=(40, 48, 88))
    rrect(d, [120, 380, 360, 720], 16, fill=(38, 46, 86), outline=(50, 60, 105), width=5)
    d.line([(140, 520), (340, 520)], fill=(50, 60, 105), width=5)
    for x in range(480, 1500, 260):
        rrect(d, [x, 560, x + 200, 720], 12, fill=(38, 46, 86), outline=(50, 60, 105), width=5)
        rrect(d, [x + 40, 470, x + 160, 560], 8, fill=(46, 56, 100), outline=(60, 72, 120), width=4)
    return img


def avatar_base(bg):
    S = 600
    img = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(img)
    return img, d


def render_colleague():
    img, d = avatar_base(MINT_DEEP)
    tiles(d, 600, 600, 100, fill=MINT_DEEP, line=(130, 185, 160))
    person(d, 300, 250, 120, shirt=TEAL, mood="smile", lanyard=True)
    # coffee mug
    rrect(d, [440, 420, 560, 560], 18, fill=WHITE, outline=INK, width=7)
    d.arc([540, 450, 600, 530], 270, 90, fill=INK, width=8)
    for k in range(3):
        d.arc([460 + k * 30, 350, 490 + k * 30, 410], 90, 270, fill=GREY, width=5)
    return img


def render_thief():
    img, d = avatar_base(NIGHT)
    moon_and_stars(d, 600, 600, seed=9)
    person(d, 300, 250, 120, shirt=NAVY, mask=True, mood="grin", hat="beanie")
    sandwich(d, 470, 500, 210, bite=True, bg=NIGHT)
    return img


def render_accomplice():
    img, d = avatar_base(MUSTARD)
    tiles(d, 600, 600, 100, fill=MUSTARD, line=(215, 160, 30))
    person(d, 300, 250, 120, skin=SKIN_2, shirt=RED, shh=True, lanyard=True)
    # half a sandwich slid across
    sandwich(d, 470, 520, 160, bite=True, bg=MUSTARD)
    return img


def card_base(bg):
    W, H = 900, 600
    img = Image.new("RGB", (W, H), bg)
    return img, ImageDraw.Draw(img)


def render_sleeping():
    img, d = card_base(NIGHT)
    moon_and_stars(d, 900, 600, seed=5)
    # desk with a sleeping worker
    d.rectangle([0, 470, 900, 600], fill=(38, 46, 86))
    rrect(d, [120, 380, 780, 480], 18, fill=(70, 50, 40), outline=INK, width=6)
    person(d, 420, 300, 90, shirt=TEAL, mood="smile", lanyard=False)
    # closed eyes over the open ones
    d.ellipse([320, 210, 520, 400], fill=SKIN, outline=INK, width=8)
    d.chord([330, 210, 510, 300], 190, 350, fill=INK)
    for sx in (-1, 1):
        ex = 420 + sx * 36
        d.arc([ex - 14, 270, ex + 14, 300], 0, 180, fill=INK, width=7)
    d.arc([380, 300, 460, 360], 20, 160, fill=INK, width=7)
    for k, (x, y, s) in enumerate([(560, 200, 60), (620, 140, 80), (700, 60, 100)]):
        text_center(d, (x, y), "z", font(FONT_BLACK, s), MOON)
    return img


def render_fridge_full():
    img, d = card_base(MINT)
    tiles(d, 900, 600, 100)
    d.rectangle([0, 520, 900, 600], fill=STEEL_DARK)
    d.rectangle([0, 505, 900, 530], fill=STEEL_LIGHT, outline=INK, width=5)
    fridge(d, 250, 90, 280, 430, open_door=True, contents="full")
    text_center(d, (140, 300), "still", font(FONT_BOLD, 54), NAVY)
    text_center(d, (140, 360), "there", font(FONT_BOLD, 54), NAVY)
    return img


def render_fridge_empty():
    img, d = card_base(MINT)
    tiles(d, 900, 600, 100)
    d.rectangle([0, 520, 900, 600], fill=STEEL_DARK)
    d.rectangle([0, 505, 900, 530], fill=STEEL_LIGHT, outline=INK, width=5)
    fridge(d, 250, 90, 280, 430, open_door=True, contents="empty")
    text_center(d, (140, 330), "GONE", font(FONT_BLACK, 62), RED)
    return img


def render_theft():
    img, d = card_base(MINT)
    tiles(d, 900, 600, 100)
    d.rectangle([0, 520, 900, 600], fill=STEEL_DARK)
    d.rectangle([0, 505, 900, 530], fill=STEEL_LIGHT, outline=INK, width=5)
    fridge(d, 120, 90, 280, 430, open_door=True, contents="empty")
    # masked thief reaching in with the sandwich
    person(d, 700, 300, 100, shirt=NAVY, mask=True, mood="grin", hat="beanie")
    rrect(d, [430, 300, 640, 350], 24, fill=SKIN, outline=INK, width=6)
    sandwich(d, 430, 330, 170)
    text_center(d, (450, 60), "CAUGHT IN THE ACT", font(FONT_BLACK, 44), RED)
    return img


def render_sandwich():
    img, d = card_base(CREAM)
    d.ellipse([150, 60, 750, 540], fill=MINT, outline=MINT_DEEP, width=10)
    sandwich(d, 450, 300, 420)
    return img


def render_clock(hour):
    S = 600
    img = Image.new("RGB", (S, S), NIGHT)
    d = ImageDraw.Draw(img)
    moon_and_stars(d, S, S, seed=20 + hour)
    cx, cy, r = 300, 300, 230
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PAPER, outline=INK, width=12)
    for k in range(12):
        a = k * math.pi / 6
        x1, y1 = cx + math.sin(a) * r * 0.86, cy - math.cos(a) * r * 0.86
        x2, y2 = cx + math.sin(a) * r * 0.74, cy - math.cos(a) * r * 0.74
        d.line([(x1, y1), (x2, y2)], fill=INK, width=10 if k % 3 == 0 else 6)
    # hour hand
    a = hour * math.pi / 6
    d.line([(cx, cy), (cx + math.sin(a) * r * 0.5, cy - math.cos(a) * r * 0.5)], fill=INK, width=22)
    # minute hand at 12
    d.line([(cx, cy), (cx, cy - r * 0.7)], fill=RED, width=14)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=INK)
    # label plaque over the bottom rim so it never collides with the tick marks
    rrect(d, [170, 500, 430, 580], 22, fill=CHEESE, outline=INK, width=8)
    text_center(d, (300, 540), f"{hour} a.m.", font(FONT_BLACK, 50), NAVY)
    return img


def yogurt(d, cx, cy, s):
    """A yogurt pot with a spoon in it."""
    d.line([(cx + s * 0.15, cy - s * 0.2), (cx + s * 0.55, cy - s * 0.95)], fill=GREY, width=10)
    d.ellipse([cx + s * 0.45, cy - s * 1.1, cx + s * 0.7, cy - s * 0.85], fill=GREY, outline=INK, width=4)
    d.polygon([(cx - s * 0.5, cy - s * 0.3), (cx + s * 0.5, cy - s * 0.3), (cx + s * 0.38, cy + s * 0.5),
               (cx - s * 0.38, cy + s * 0.5)], fill=WHITE, outline=INK)
    d.ellipse([cx - s * 0.5, cy - s * 0.42, cx + s * 0.5, cy - s * 0.18], fill=CREAM, outline=INK, width=5)
    d.rectangle([cx - s * 0.42, cy, cx + s * 0.42, cy + s * 0.16], fill=TOMATO)


def render_snacker():
    img, d = avatar_base(TEAL)
    tiles(d, 600, 600, 100, fill=TEAL, line=(60, 170, 185))
    person(d, 300, 250, 120, skin=SKIN_2, shirt=MUSTARD, mood="grin", lanyard=True)
    yogurt(d, 480, 500, 110)
    return img


def render_grab():
    """Somebody took SOMETHING. Deliberately ambiguous: the thief and the Snacker look the same."""
    img, d = card_base(MINT)
    tiles(d, 900, 600, 100)
    d.rectangle([0, 520, 900, 600], fill=STEEL_DARK)
    d.rectangle([0, 505, 900, 530], fill=STEEL_LIGHT, outline=INK, width=5)
    fridge(d, 120, 90, 280, 430, open_door=True, contents=None)
    person(d, 700, 300, 100, shirt=GREY, mood="smile")
    # a closed paper bag: could be a sandwich, could be a yogurt
    d.polygon([(470, 300), (610, 300), (600, 470), (480, 470)], fill=BREAD, outline=INK)
    d.line([(470, 300), (610, 300)], fill=CRUST, width=10)
    text_center(d, (540, 390), "?", font(FONT_BLACK, 110), INK)
    text_center(d, (450, 60), "SOMETHING WAS TAKEN", font(FONT_BLACK, 44), NAVY)
    return img


RENDERS = {
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "snacker": render_snacker,
    "grab": render_grab,
    "colleague": render_colleague,
    "thief": render_thief,
    "accomplice": render_accomplice,
    "sleeping": render_sleeping,
    "fridge_full": render_fridge_full,
    "fridge_empty": render_fridge_empty,
    "theft": render_theft,
    "sandwich": render_sandwich,
}
for _h in range(1, 7):
    RENDERS[f"clock_{_h}"] = (lambda h: (lambda: render_clock(h)))(_h)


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


def sha1_of_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return hashlib.sha1(urllib.request.urlopen(req, timeout=120).read()).hexdigest()


def contact_sheet(paths):
    thumbs = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im.thumbnail((300, 300))
        thumbs.append(im)
    cols = 4
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 310, rows * 310), WHITE)
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % cols) * 310 + 5, (i // cols) * 310 + 5))
    out = os.path.join(OUT_DIR, "contact_sheet.png")
    sheet.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    rendered = []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))   # perturb bytes -> real re-upload
        img.save(path, pnginfo=meta)
        rendered.append(path)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            local_sha = hashlib.sha1(open(path, "rb").read()).hexdigest()
            live_sha = sha1_of_url(url)
            print("  uploaded", url, "| bytes match:", local_sha == live_sha)
    print("contact sheet:", contact_sheet(rendered))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
