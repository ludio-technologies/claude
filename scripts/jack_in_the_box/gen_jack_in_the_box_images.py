#!/usr/bin/env python3
"""Render and upload the Jack in the Box image assets: 13 card faces (spring,
lock, nope, attack, skip, favour, shuffle, peek, five toys), the DRAW pass
card, cardback, banner (1680x1200, 7:5) and wallpaper (1600x900). Flat-colour
Pillow art, our own toy-box look — no kittens, no copied artwork.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_images.py --local   # render only
  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_images.py           # render + upload
  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_images.py --only banner,cardback

Writes scripts/jack_in_the_box/jack_in_the_box_images.json — alias ->
version-less Cloudinary URL, read by gen_jack_in_the_box_cards.py and
gen_jack_in_the_box.py.
"""
import argparse
import hashlib
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "jack_in_the_box_images.json")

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
FOLDER = "images/zee_games/jack_in_the_box"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

W, H = 580, 750  # 0.773, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)
WHITE = (255, 255, 255)
CREAM = (251, 243, 228)
INK = (42, 42, 58)
BOX_RED = (217, 74, 61)
BOX_RED_DARK = (150, 40, 32)
NAVY = (36, 59, 107)
MUSTARD = (242, 181, 58)
MINT = (92, 200, 168)
SHADOW = (0, 0, 0, 80)

# per-card palette: (background, dark accent, light panel)
KINDS = {
    "spring":  {"title": "SPRING!", "sub": "the box pops open - you are out", "bg": (217, 74, 61), "dark": (130, 30, 24), "light": (250, 200, 190)},
    "lock":    {"title": "LOCK", "sub": "shut the box and slip the Spring back in", "bg": (36, 59, 107), "dark": (18, 30, 60), "light": (175, 195, 235)},
    "nope":    {"title": "NOPE", "sub": "cancel the card someone just played", "bg": (52, 52, 68), "dark": (20, 20, 30), "light": (200, 200, 215)},
    "attack":  {"title": "ATTACK", "sub": "end your turn - next player takes 2 turns", "bg": (240, 120, 40), "dark": (160, 70, 10), "light": (255, 205, 160)},
    "skip":    {"title": "SKIP", "sub": "end your turn without drawing", "bg": (38, 160, 150), "dark": (14, 95, 90), "light": (170, 225, 220)},
    "favour":  {"title": "FAVOR", "sub": "a player of your choice gives you a card", "bg": (222, 88, 150), "dark": (140, 40, 90), "light": (250, 190, 220)},
    "shuffle": {"title": "SHUFFLE", "sub": "shuffle the toy box", "bg": (120, 80, 190), "dark": (70, 40, 130), "light": (205, 185, 240)},
    "peek":    {"title": "PEEK", "sub": "secretly see the top 3 cards", "bg": (60, 90, 170), "dark": (30, 50, 110), "light": (180, 200, 240)},
    "teddy":   {"title": "TEDDY", "sub": "play a pair to steal a card", "toy": True, "bg": (176, 118, 72), "dark": (110, 68, 34), "light": (235, 205, 175)},
    "robot":   {"title": "ROBOT", "sub": "play a pair to steal a card", "toy": True, "bg": (110, 130, 150), "dark": (60, 75, 90), "light": (205, 215, 225)},
    "duck":    {"title": "DUCK", "sub": "play a pair to steal a card", "toy": True, "bg": (242, 190, 50), "dark": (160, 115, 10), "light": (255, 235, 170)},
    "dino":    {"title": "DINO", "sub": "play a pair to steal a card", "toy": True, "bg": (90, 170, 90), "dark": (40, 105, 45), "light": (190, 230, 190)},
    "rocket":  {"title": "ROCKET", "sub": "play a pair to steal a card", "toy": True, "bg": (200, 60, 70), "dark": (120, 25, 35), "light": (250, 185, 190)},
    "draw":    {"title": "DRAW", "sub": "end your turn - take a card from the box", "bg": (251, 243, 228), "dark": (120, 100, 70), "light": (255, 255, 255)},
}


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_size(fnt, text):
    l, t, r, b = fnt.getbbox(text)
    return r - l, b - t, l, t


def text_center(draw, xy, text, fnt, fill, shadow=None):
    x, y = xy
    w, h, l, t = text_size(fnt, text)
    pos = (x - w / 2 - l, y - h / 2 - t)
    if shadow:
        draw.text((pos[0] + 4, pos[1] + 6), text, font=fnt, fill=shadow)
    draw.text(pos, text, font=fnt, fill=fill)


def fit_font(text, max_w, start=40, floor=18):
    size = start
    while size > floor:
        w, _, _, _ = text_size(font(size), text)
        if w <= max_w:
            break
        size -= 2
    return font(size)


def card_base(kind):
    c = KINDS[kind]
    img = Image.new("RGBA", (W, H), c["bg"] + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 10, W - 10, H - 10], radius=40, outline=WHITE if kind != "draw" else c["dark"], width=8)
    # icon panel
    d.rounded_rectangle([50, 170, W - 50, H - 190], radius=34, fill=c["light"] + (255,))
    d.rounded_rectangle([50, 170, W - 50, H - 190], radius=34, outline=c["dark"] + (150,), width=4)
    # title
    ink = WHITE if kind != "draw" else c["dark"]
    if c.get("toy"):
        # toys say TOY outright, with the toy's name on a dark pill beside it (Ankit 2026-10-11 mockup)
        big, small = font(84), font(40)
        tw = text_size(big, "TOY")[0]
        nw, nh = text_size(small, c["title"])[:2]
        pw, ph, gap = nw + 44, nh + 30, 18
        x0 = (W - (tw + gap + pw)) / 2
        text_center(d, (x0 + tw / 2, 100), "TOY", big, ink, shadow=c["dark"] + (170,))
        px = x0 + tw + gap
        d.rounded_rectangle([px, 104 - ph / 2, px + pw, 104 + ph / 2], radius=ph / 2.6, fill=c["dark"] + (255,))
        text_center(d, (px + pw / 2, 104), c["title"], small, WHITE)
    else:
        text_center(d, (W / 2, 100), c["title"], fit_font(c["title"], W - 100, 84, 40), ink, shadow=c["dark"] + (170,) if kind != "draw" else None)
    # rule line(s)
    words = c["sub"].split()
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_size(font(33), trial)[0] > W - 80:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    lines.append(cur)
    y = H - 140
    for ln in lines:
        text_center(d, (W / 2, y), ln, font(33), ink if kind != "draw" else c["dark"])
        y += 42
    return img


# ── icons (all drawn around a centre point in the light panel) ───────────────
def icon_box(d, cx, cy, size, fill, dark, lid_open=False):
    """A toy box: cube front + lid."""
    s = size
    d.rounded_rectangle([cx - s, cy - s * 0.4, cx + s, cy + s], radius=int(s * 0.12), fill=fill, outline=dark, width=6)
    # front stripe
    d.rectangle([cx - s * 0.12, cy - s * 0.4, cx + s * 0.12, cy + s], fill=dark)
    if lid_open:
        d.polygon([(cx - s, cy - s * 0.4), (cx - s * 0.75, cy - s * 1.2), (cx + s * 0.85, cy - s * 1.2), (cx + s, cy - s * 0.4)], fill=dark)
    else:
        d.rounded_rectangle([cx - s * 1.08, cy - s * 0.62, cx + s * 1.08, cy - s * 0.3], radius=int(s * 0.08), fill=dark)


def icon_spring(img, cx, cy):
    c = KINDS["spring"]
    d = ImageDraw.Draw(img)
    icon_box(d, cx, cy + 105, 85, c["bg"], c["dark"], lid_open=True)
    # coil
    x0 = cx
    for i in range(4):
        y = cy + 70 - i * 30
        d.arc([x0 - 38, y - 18, x0 + 38, y + 18], start=0, end=180, fill=INK, width=11)
        d.arc([x0 - 38, y - 48, x0 + 38, y - 12], start=180, end=360, fill=INK, width=11)
    # head
    hy = cy - 85
    d.ellipse([cx - 55, hy - 55, cx + 55, hy + 55], fill=CREAM, outline=INK, width=6)
    d.ellipse([cx - 26, hy - 14, cx - 10, hy + 2], fill=INK)
    d.ellipse([cx + 10, hy - 14, cx + 26, hy + 2], fill=INK)
    d.arc([cx - 28, hy - 2, cx + 28, hy + 40], start=10, end=170, fill=INK, width=6)
    # jester hat
    d.polygon([(cx - 62, hy - 34), (cx - 28, hy - 118), (cx, hy - 52), (cx + 28, hy - 118), (cx + 62, hy - 34)], fill=MUSTARD, outline=INK)
    for px, py in ((cx - 28, hy - 118), (cx + 28, hy - 118)):
        d.ellipse([px - 12, py - 12, px + 12, py + 12], fill=BOX_RED)


def icon_lock(img, cx, cy):
    c = KINDS["lock"]
    d = ImageDraw.Draw(img)
    d.arc([cx - 90, cy - 190, cx + 90, cy - 10], start=180, end=360, fill=c["dark"], width=30)
    d.line([(cx - 76, cy - 100), (cx - 76, cy - 30)], fill=c["dark"], width=30)
    d.line([(cx + 76, cy - 100), (cx + 76, cy - 30)], fill=c["dark"], width=30)
    d.rounded_rectangle([cx - 120, cy - 40, cx + 120, cy + 150], radius=28, fill=c["dark"])
    d.ellipse([cx - 28, cy + 10, cx + 28, cy + 66], fill=MUSTARD)
    d.rectangle([cx - 12, cy + 50, cx + 12, cy + 115], fill=MUSTARD)


def icon_nope(img, cx, cy):
    d = ImageDraw.Draw(img)
    # a palm-out hand: rounded palm + four fingers + thumb
    d.rounded_rectangle([cx - 90, cy - 40, cx + 70, cy + 130], radius=40, fill=CREAM, outline=INK, width=6)
    for i, (fx, top) in enumerate(((-72, -160), (-30, -190), (12, -180), (50, -140))):
        d.rounded_rectangle([cx + fx, cy + top, cx + fx + 36, cy - 10], radius=18, fill=CREAM, outline=INK, width=6)
    d.rounded_rectangle([cx - 150, cy - 20, cx - 70, cy + 40], radius=25, fill=CREAM, outline=INK, width=6)
    d.rounded_rectangle([cx - 88, cy - 30, cx + 68, cy + 128], radius=40, fill=CREAM)
    # red slash circle
    d.ellipse([cx - 165, cy - 215, cx + 165, cy + 115], outline=BOX_RED, width=18)
    d.line([(cx - 118, cy - 168), (cx + 118, cy + 68)], fill=BOX_RED, width=18)


def icon_attack(img, cx, cy):
    c = KINDS["attack"]
    d = ImageDraw.Draw(img)
    # lightning bolt
    d.polygon([(cx + 10, cy - 200), (cx - 90, cy + 10), (cx - 10, cy + 10), (cx - 50, cy + 190),
               (cx + 90, cy - 40), (cx + 10, cy - 40), (cx + 60, cy - 200)], fill=MUSTARD, outline=c["dark"])
    # x2 badge
    d.ellipse([cx + 60, cy + 70, cx + 170, cy + 180], fill=c["dark"])
    text_center(d, (cx + 115, cy + 125), "x2", font(56), WHITE)


def icon_skip(img, cx, cy):
    c = KINDS["skip"]
    d = ImageDraw.Draw(img)
    # small box being hopped over
    icon_box(d, cx, cy + 80, 60, c["bg"], c["dark"])
    box = [cx - 170, cy - 150, cx + 170, cy + 120]
    for a in range(195, 330, 14):
        d.arc(box, start=a, end=a + 8, fill=INK, width=16)
    a = math.radians(338)
    px, py = cx + 170 * math.cos(a), cy - 15 + 135 * math.sin(a)
    d.polygon([(px + 26, py + 30), (px - 30, py - 8), (px + 4, py - 40)], fill=INK)


def icon_favour(img, cx, cy):
    c = KINDS["favour"]
    d = ImageDraw.Draw(img)
    # gift box with ribbon
    d.rounded_rectangle([cx - 120, cy - 40, cx + 120, cy + 150], radius=20, fill=c["bg"], outline=c["dark"], width=6)
    d.rectangle([cx - 140, cy - 90, cx + 140, cy - 30], fill=c["bg"], outline=c["dark"], width=6)
    d.rectangle([cx - 22, cy - 90, cx + 22, cy + 150], fill=CREAM)
    d.rectangle([cx - 140, cy - 70, cx + 140, cy - 50], fill=CREAM)
    for sx in (-1, 1):
        d.ellipse([cx + sx * 70 - 55, cy - 175, cx + sx * 70 + 55, cy - 95], outline=c["dark"], width=14)


def icon_shuffle(img, cx, cy):
    c = KINDS["shuffle"]
    d = ImageDraw.Draw(img)
    for i, ang in enumerate((-18, 8, 26)):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.rounded_rectangle([cx - 70, cy - 120, cx + 70, cy + 90], radius=16, fill=(CREAM if i != 1 else c["light"]) + (255,), outline=c["dark"] + (255,), width=6)
        layer = layer.rotate(ang, center=(cx, cy), resample=Image.BICUBIC)
        img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    # crossing arrows
    d.line([(cx - 150, cy + 150), (cx + 130, cy + 150)], fill=c["dark"], width=14)
    d.polygon([(cx + 165, cy + 150), (cx + 120, cy + 120), (cx + 120, cy + 180)], fill=c["dark"])
    d.line([(cx + 150, cy - 175), (cx - 130, cy - 175)], fill=c["dark"], width=14)
    d.polygon([(cx - 165, cy - 175), (cx - 120, cy - 205), (cx - 120, cy - 145)], fill=c["dark"])


def icon_peek(img, cx, cy):
    c = KINDS["peek"]
    d = ImageDraw.Draw(img)
    # eye
    d.chord([cx - 170, cy - 120, cx + 170, cy + 120], start=200, end=340, fill=WHITE, outline=c["dark"], width=8)
    d.chord([cx - 170, cy - 120, cx + 170, cy + 120], start=20, end=160, fill=WHITE, outline=c["dark"], width=8)
    d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill=c["bg"], outline=c["dark"], width=6)
    d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=INK)
    d.ellipse([cx + 8, cy - 40, cx + 30, cy - 18], fill=WHITE)
    # three little cards below
    for i, dx in enumerate((-95, 0, 95)):
        d.rounded_rectangle([cx + dx - 32, cy + 110, cx + dx + 32, cy + 200], radius=10, fill=CREAM, outline=c["dark"], width=5)
        text_center(d, (cx + dx, cy + 155), str(i + 1), font(40), c["dark"])


def icon_teddy(img, cx, cy):
    c = KINDS["teddy"]
    d = ImageDraw.Draw(img)
    for ex in (-95, 95):
        d.ellipse([cx + ex - 48, cy - 170, cx + ex + 48, cy - 74], fill=c["bg"], outline=c["dark"], width=6)
        d.ellipse([cx + ex - 24, cy - 146, cx + ex + 24, cy - 98], fill=c["light"])
    d.ellipse([cx - 130, cy - 140, cx + 130, cy + 120], fill=c["bg"], outline=c["dark"], width=6)
    d.ellipse([cx - 60, cy, cx + 60, cy + 95], fill=c["light"])
    d.ellipse([cx - 22, cy + 10, cx + 22, cy + 42], fill=INK)
    d.ellipse([cx - 70, cy - 60, cx - 36, cy - 26], fill=INK)
    d.ellipse([cx + 36, cy - 60, cx + 70, cy - 26], fill=INK)
    d.arc([cx - 30, cy + 30, cx + 30, cy + 80], start=10, end=170, fill=INK, width=6)


def icon_robot(img, cx, cy):
    c = KINDS["robot"]
    d = ImageDraw.Draw(img)
    d.line([(cx, cy - 200), (cx, cy - 150)], fill=c["dark"], width=10)
    d.ellipse([cx - 16, cy - 222, cx + 16, cy - 190], fill=BOX_RED)
    d.rounded_rectangle([cx - 120, cy - 150, cx + 120, cy + 30], radius=24, fill=c["light"], outline=c["dark"], width=8)
    for ex in (-55, 55):
        d.ellipse([cx + ex - 32, cy - 105, cx + ex + 32, cy - 41], fill=WHITE, outline=c["dark"], width=6)
        d.ellipse([cx + ex - 14, cy - 87, cx + ex + 14, cy - 59], fill=MINT)
    d.rounded_rectangle([cx - 70, cy - 20, cx + 70, cy + 6], radius=8, fill=c["dark"])
    d.rounded_rectangle([cx - 90, cy + 40, cx + 90, cy + 190], radius=20, fill=c["light"], outline=c["dark"], width=8)
    for i in range(3):
        d.ellipse([cx - 60 + i * 45, cy + 70, cx - 30 + i * 45, cy + 100], fill=(BOX_RED, MUSTARD, MINT)[i])
    for ex in (-1, 1):
        d.rounded_rectangle([cx + ex * 130 - 22, cy + 40, cx + ex * 130 + 22, cy + 160], radius=14, fill=c["dark"])


def icon_duck(img, cx, cy):
    c = KINDS["duck"]
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 150, cy - 30, cx + 110, cy + 150], fill=c["bg"], outline=c["dark"], width=6)
    d.ellipse([cx + 10, cy - 170, cx + 170, cy - 10], fill=c["bg"], outline=c["dark"], width=6)
    d.polygon([(cx + 150, cy - 100), (cx + 230, cy - 80), (cx + 150, cy - 50)], fill=(240, 120, 40), outline=c["dark"])
    d.ellipse([cx + 90, cy - 125, cx + 116, cy - 99], fill=INK)
    d.pieslice([cx - 110, cy - 10, cx + 30, cy + 110], start=200, end=340, fill=c["light"])
    # water
    for wx in range(-190, 200, 60):
        d.arc([cx + wx, cy + 150, cx + wx + 60, cy + 190], start=180, end=360, fill=NAVY, width=8)


def icon_dino(img, cx, cy):
    c = KINDS["dino"]
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 150, cy - 40, cx + 90, cy + 140], fill=c["bg"], outline=c["dark"], width=6)
    d.polygon([(cx - 140, cy + 60), (cx - 215, cy + 125), (cx - 130, cy + 130)], fill=c["bg"], outline=c["dark"])
    d.rounded_rectangle([cx + 40, cy - 190, cx + 130, cy - 20], radius=40, fill=c["bg"], outline=c["dark"], width=6)
    d.ellipse([cx + 30, cy - 220, cx + 180, cy - 110], fill=c["bg"], outline=c["dark"], width=6)
    d.ellipse([cx + 120, cy - 190, cx + 146, cy - 164], fill=INK)
    for sx in range(-120, 60, 45):
        d.polygon([(cx + sx, cy - 30), (cx + sx + 22, cy - 80), (cx + sx + 44, cy - 30)], fill=c["dark"])
    for lx in (-90, -10):
        d.rounded_rectangle([cx + lx, cy + 100, cx + lx + 50, cy + 190], radius=16, fill=c["bg"], outline=c["dark"], width=6)


def icon_rocket(img, cx, cy):
    c = KINDS["rocket"]
    d = ImageDraw.Draw(img)
    # flame
    d.polygon([(cx - 50, cy + 120), (cx, cy + 220), (cx + 50, cy + 120)], fill=MUSTARD)
    d.polygon([(cx - 25, cy + 120), (cx, cy + 180), (cx + 25, cy + 120)], fill=(240, 120, 40))
    # body
    d.rounded_rectangle([cx - 60, cy - 90, cx + 60, cy + 120], radius=30, fill=CREAM, outline=c["dark"], width=6)
    d.polygon([(cx - 60, cy - 70), (cx, cy - 210), (cx + 60, cy - 70)], fill=c["bg"], outline=c["dark"])
    d.polygon([(cx - 60, cy + 30), (cx - 120, cy + 130), (cx - 60, cy + 110)], fill=c["bg"], outline=c["dark"])
    d.polygon([(cx + 60, cy + 30), (cx + 120, cy + 130), (cx + 60, cy + 110)], fill=c["bg"], outline=c["dark"])
    d.ellipse([cx - 32, cy - 40, cx + 32, cy + 24], fill=(60, 90, 170), outline=c["dark"], width=6)


def icon_draw(img, cx, cy):
    c = KINDS["draw"]
    d = ImageDraw.Draw(img)
    icon_box(d, cx, cy + 90, 100, BOX_RED, BOX_RED_DARK)
    # arrow from top down into the box
    d.line([(cx, cy - 210), (cx, cy - 60)], fill=NAVY, width=26)
    d.polygon([(cx - 60, cy - 80), (cx + 60, cy - 80), (cx, cy)], fill=NAVY)


ICONS = {
    "spring": icon_spring, "lock": icon_lock, "nope": icon_nope, "attack": icon_attack, "skip": icon_skip,
    "favour": icon_favour, "shuffle": icon_shuffle, "peek": icon_peek, "teddy": icon_teddy, "robot": icon_robot,
    "duck": icon_duck, "dino": icon_dino, "rocket": icon_rocket, "draw": icon_draw,
}


# Card art (Ankit 2026-10-05: the drawn shapes looked sloppy - build each card around a real picture).
# Microsoft Fluent Emoji 3D, MIT licence (github.com/microsoft/fluentui-emoji), 256x256 PNGs via jsDelivr.
FLUENT = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/"
ART = {
    "spring": "Clown face/3D/clown_face_3d.png",
    "lock": "Locked/3D/locked_3d.png",
    "nope": "Raised hand/Default/3D/raised_hand_3d_default.png",
    "attack": "Boxing glove/3D/boxing_glove_3d.png",
    "skip": "Next track button/3D/next_track_button_3d.png",
    "favour": "Wrapped gift/3D/wrapped_gift_3d.png",
    "shuffle": "Shuffle tracks button/3D/shuffle_tracks_button_3d.png",
    "peek": "Eyes/3D/eyes_3d.png",
    "teddy": "Teddy bear/3D/teddy_bear_3d.png",
    "robot": "Robot/3D/robot_3d.png",
    "duck": "Duck/3D/duck_3d.png",
    "dino": "T-rex/3D/t-rex_3d.png",
    "rocket": "Rocket/3D/rocket_3d.png",
    "draw": "Backhand index pointing down/Default/3D/backhand_index_pointing_down_3d_default.png",
    "nope_btn": "Stop sign/3D/stop_sign_3d.png",
}
KINDS["nope_btn"] = {"title": "NOPE?", "sub": "hold a Nope? click here in time to play it",
                     "bg": (52, 52, 68), "dark": (20, 20, 30), "light": (200, 200, 215)}


def fluent(kind):
    """The kind's picture, downloaded once into out/fluent/."""
    cache = os.path.join(OUT_DIR, "fluent")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, kind + ".png")
    if not os.path.exists(path):
        url = FLUENT + urllib.parse.quote(ART[kind])
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(path).convert("RGBA")


def paste_art(img, kind, cx, cy, size):
    art = fluent(kind).resize((size, size), Image.LANCZOS)
    alpha = art.split()[3]
    shadow = Image.new("RGBA", art.size, (0, 0, 0, 0))
    shadow.putalpha(alpha.point(lambda a: a * 0.28))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(shadow, (int(cx - size / 2 + 6), int(cy - size / 2 + 12)))
    img.alpha_composite(art, (int(cx - size / 2), int(cy - size / 2)))


def render_card(kind):
    img = card_base(kind)
    paste_art(img, kind, W / 2, (170 + H - 190) / 2, 330)
    return img.convert("RGB")


def render_cardback():
    img = Image.new("RGBA", (W, H), NAVY + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([18, 18, W - 18, H - 18], radius=40, outline=CREAM, width=10)
    d.rounded_rectangle([42, 42, W - 42, H - 42], radius=30, outline=(90, 110, 160), width=4)
    # polka dots
    for y in range(90, H - 80, 70):
        for x in range(90, W - 80, 70):
            if (x // 70 + y // 70) % 2 == 0:
                d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(60, 85, 140))
    paste_art(img, "spring", W / 2, H / 2 + 10, 240)
    d.rounded_rectangle([W / 2 - 150, H / 2 + 160, W / 2 + 150, H / 2 + 215], radius=20, fill=CREAM)
    text_center(d, (W / 2, H / 2 + 187), "JACK IN THE BOX", font(34), NAVY)
    return img.convert("RGB")


def render_banner():
    """Built from the card art (Ankit 2026-10-05: improve it with the card pictures): the title, the clown
    jack springing out of a red box, a fan of real cards below, and toys floating around.
    7:5, 1680x1200: the games-page tile is object-fit: cover at 1.18:1 to 1.52:1, so the title, art and the
    cream frame all sit inside the safe zone x 170..1510, y 90..1110; only the polka dots bleed to the edges."""
    SW, SH = 1680, 1200
    img = Image.new("RGBA", (SW, SH), NAVY + (255,))
    d = ImageDraw.Draw(img)
    # polka dots, like the cardback
    for y in range(40, SH, 72):
        for x in range(24, SW, 72):
            if (x // 72 + y // 72) % 2 == 0:
                d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(52, 76, 128, 255))
    d.rounded_rectangle([170, 90, 1510, 1110], radius=52, outline=CREAM + (255,), width=12)
    # title
    text_center(d, (SW / 2, 172), "JACK IN THE BOX", fit_font("JACK IN THE BOX", 1180, 118, 60), CREAM,
                shadow=(15, 25, 50, 200))
    # the box (bottom of the scene) with the lid flung open
    bx, by, bw = SW / 2, 674, 170
    d.polygon([(bx - bw, by - 40), (bx - bw - 60, by - 150), (bx + bw - 70, by - 165), (bx + bw, by - 40)],
              fill=BOX_RED_DARK + (255,), outline=INK + (255,))
    # the spring (a coil from the box up to the jack)
    for i in range(6):
        y = by - 70 - i * 34
        d.arc([bx - 46, y - 20, bx + 46, y + 20], start=0, end=180, fill=MUSTARD + (255,), width=14)
        d.arc([bx - 46, y - 54, bx + 46, y - 14], start=180, end=360, fill=(200, 140, 30, 255), width=14)
    paste_art(img, "spring", bx, by - 322, 236)                       # the clown jack
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([bx - bw, by - 50, bx + bw, by + 150], radius=26, fill=BOX_RED + (255,),
                        outline=BOX_RED_DARK + (255,), width=10)
    d.rectangle([bx - 26, by - 50, bx + 26, by + 150], fill=MUSTARD + (255,))
    # toys floating around the jack
    for kind, (tx, ty), size in (("teddy", (335, 450), 170), ("rocket", (1345, 425), 170),
                                 ("duck", (515, 665), 130), ("dino", (1165, 665), 140), ("robot", (330, 210), 0)):
        if size:
            paste_art(img, kind, tx, ty, size)
    # a fan of real cards along the bottom
    fan = [("skip", -21), ("nope", -14), ("attack", -7), ("spring", 0), ("lock", 7), ("favour", 14),
           ("shuffle", 21)]
    mid = len(fan) // 2
    for i, (kind, ang) in enumerate(fan):
        face = render_card(kind).convert("RGBA").resize((160, 207), Image.LANCZOS)
        layer = Image.new("RGBA", (220, 267), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([38, 40, 198, 247], radius=20, fill=SHADOW)
        layer.alpha_composite(face, (30, 30))
        layer = layer.rotate(-ang, resample=Image.BICUBIC, expand=True)
        fx = SW / 2 + (i - mid) * 165
        fy = 905 + abs(i - mid) * 9
        img.alpha_composite(layer, (int(fx - layer.width / 2), int(fy - layer.height / 2)))
    return img.convert("RGB")


def render_wallpaper():
    WW, HH = 1600, 900
    img = Image.new("RGBA", (WW, HH), (246, 238, 222, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, HH + 80, 80):
        for x in range(0, WW + 80, 80):
            if (x // 80 + y // 80) % 2 == 0:
                d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(232, 220, 198, 255))
    # faint boxes
    for (bx, by) in ((200, 700), (1400, 200), (1350, 760), (250, 180), (800, 820)):
        icon_box(d, bx, by, 60, (238, 226, 206), (226, 210, 186))
    return img.convert("RGB")


RENDERS = {"banner": render_banner, "wallpaper": render_wallpaper, "cardback": render_cardback}
for _k in KINDS:
    RENDERS[_k] = (lambda kk: (lambda: render_card(kk)))(_k)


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
    return hashlib.sha1(urllib.request.urlopen(req, timeout=60).read()).hexdigest()


def contact_sheet(paths, out):
    tiles = [Image.open(p).convert("RGB") for p in paths]
    tw, th = 200, 300
    cols = 6
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), WHITE)
    for i, t in enumerate(tiles):
        t = t.copy()
        t.thumbnail((tw, th))
        sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
    sheet.save(out)
    print("contact sheet", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    rendered = []
    mismatches = []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))   # new bytes every run -> CDN purge works
        img.save(path, pnginfo=meta)
        rendered.append(path)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            local_sha = hashlib.sha1(open(path, "rb").read()).hexdigest()
            live_sha = sha1_of_url(url)
            ok = local_sha == live_sha
            if not ok:
                mismatches.append(alias)
            print("  uploaded", url, "| bytes match:", ok)
    contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, "| sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
