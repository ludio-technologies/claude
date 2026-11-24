#!/usr/bin/env python3
"""Render and upload every Convoy image asset.

Truck faces (one per cargo value 2-8), rival-crew faces (4 colours x
strengths 1-4), four crew bosses, the police chief, a cardback, two button
cards (Play a card / Discard), a row-label cell, empty-slot art for the truck
and attack cells, a blank transparent cell, the widget board texture, a square
banner and a wallpaper. Flat-colour Pillow art, no third-party IP.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/convoy/gen_convoy_images.py --local    # render only
  /usr/bin/python3 scripts/convoy/gen_convoy_images.py            # render + upload
  /usr/bin/python3 scripts/convoy/gen_convoy_images.py --verify   # sha1 live URLs

Writes scripts/convoy/convoy_images.json (alias -> version-less Cloudinary
URL), read by gen_convoy_cards.py and gen_convoy.py.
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
OUT_JSON = os.path.join(HERE, "convoy_images.json")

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
FOLDER = "images/zee_games/convoy"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

CARD_W, CARD_H = 650, 840  # 0.773, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)

INK = (30, 30, 40)
WHITE = (255, 255, 255)
PAPER = (244, 240, 230)
ASPHALT = (58, 60, 68)
ASPHALT_DARK = (40, 42, 48)
LINE_YELLOW = (240, 196, 48)
CARGO = (236, 200, 120)
CARGO_DARK = (170, 120, 50)
STEEL = (150, 156, 170)
NAVY = (28, 46, 92)
GOLD = (240, 184, 64)

# id, display name, main colour, dark colour
COLOURS = [
    ("red", "Red", (222, 64, 64), (150, 30, 30)),
    ("blue", "Blue", (64, 112, 226), (30, 60, 150)),
    ("green", "Green", (52, 164, 96), (24, 104, 56)),
    ("yellow", "Yellow", (236, 184, 40), (160, 116, 14)),
]
COLOUR_BY_ID = {c[0]: c for c in COLOURS}
TRUCK_VALUES = [2, 3, 4, 5, 6, 7, 8]
# cab colour per value so the tiers read at a glance
TRUCK_COLOURS = {
    2: (120, 170, 200), 3: (96, 160, 140), 4: (110, 140, 210), 5: (200, 130, 90),
    6: (190, 90, 120), 7: (150, 90, 190), 8: (220, 150, 40),
}


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def card_frame(bg, outline=INK):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=bg, outline=outline, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=WHITE, width=4)
    return img, d


# ── glyphs ──────────────────────────────────────────────────────────────────
def draw_truck(d, x, y, w, cab, box_fill=CARGO, box_outline=CARGO_DARK, wheel=INK):
    """Side-view box truck; (x, y) is the bottom-left, w the total width."""
    h = w * 0.55
    box_w = w * 0.66
    # cargo box
    rrect(d, [x, y - h, x + box_w, y - h * 0.22], int(w * 0.04), fill=box_fill, outline=box_outline, width=6)
    # cab
    cab_x0 = x + box_w + w * 0.02
    d.rounded_rectangle([cab_x0, y - h * 0.72, x + w, y - h * 0.22], radius=int(w * 0.05), fill=cab, outline=INK, width=6)
    # windscreen
    d.rounded_rectangle([cab_x0 + w * 0.05, y - h * 0.64, x + w - w * 0.05, y - h * 0.42], radius=int(w * 0.02),
                        fill=(200, 226, 240), outline=INK, width=4)
    # chassis
    d.rectangle([x, y - h * 0.24, x + w, y - h * 0.14], fill=INK)
    # wheels
    for wx in (x + w * 0.16, x + w * 0.42, x + w * 0.84):
        r = w * 0.085
        d.ellipse([wx - r, y - h * 0.18 - r, wx + r, y - h * 0.18 + r], fill=wheel)
        d.ellipse([wx - r * 0.45, y - h * 0.18 - r * 0.45, wx + r * 0.45, y - h * 0.18 + r * 0.45], fill=STEEL)


def draw_mask_head(d, cx, cy, r, colour):
    """Balaclava head: filled circle with a lighter eye slit."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK)
    d.rounded_rectangle([cx - r * 0.72, cy - r * 0.28, cx + r * 0.72, cy + r * 0.1], radius=int(r * 0.15), fill=colour)
    for ex in (cx - r * 0.32, cx + r * 0.32):
        d.ellipse([ex - r * 0.13, cy - r * 0.2, ex + r * 0.13, cy - r * 0.02], fill=INK)


def draw_crown(d, cx, cy, w, fill):
    h = w * 0.6
    pts = [(cx - w / 2, cy + h / 2), (cx - w / 2, cy - h * 0.1), (cx - w * 0.25, cy + h * 0.1),
           (cx, cy - h / 2), (cx + w * 0.25, cy + h * 0.1), (cx + w / 2, cy - h * 0.1), (cx + w / 2, cy + h / 2)]
    d.polygon(pts, fill=fill, outline=INK)
    d.rectangle([cx - w / 2, cy + h * 0.3, cx + w / 2, cy + h / 2], fill=fill, outline=INK, width=4)
    for px in (cx - w * 0.25, cx, cx + w * 0.25):
        d.ellipse([px - w * 0.05, cy + h * 0.32, px + w * 0.05, cy + h * 0.42], fill=INK)


def draw_star(d, cx, cy, r, fill, points=7):
    pts = []
    for i in range(points * 2):
        a = -math.pi / 2 + i * math.pi / points
        rr = r if i % 2 == 0 else r * 0.55
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=INK)


# ── card faces ──────────────────────────────────────────────────────────────
# Pictures: Microsoft Fluent Emoji 3D, MIT licence (github.com/microsoft/fluentui-emoji), via jsDelivr.
FLUENT = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/"
FLUENT_ART = {
    "truck": "Delivery truck/3D/delivery_truck_3d.png",
    "draw": "Inbox tray/3D/inbox_tray_3d.png",
    "discard": "Wastebasket/3D/wastebasket_3d.png",
}


def fluent(key, size):
    import urllib.parse
    cache = os.path.join(OUT_DIR, "fluent")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, key + ".png")
    if not os.path.exists(path):
        req = urllib.request.Request(FLUENT + urllib.parse.quote(FLUENT_ART[key]), headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)


def paste_center(img, art, cx, cy):
    img.paste(art, (int(cx - art.width / 2), int(cy - art.height / 2)), art)


def render_truck(v):
    """Just a truck and its value (Ankit 2026-10-05: no other words on the card)."""
    img, d = card_frame(PAPER)
    paste_center(img, fluent("truck", 440), CARD_W / 2, 300)
    text_center(d, (CARD_W / 2, 650), f"${v}", font(FONT_BLACK, 190), INK)
    return img


def render_action(title, fill, key):
    """A turn action held in the hand (Ankit 2026-10-05: no button row on the board)."""
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=fill, outline=INK, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=WHITE, width=4)
    paste_center(img, fluent(key, 380), CARD_W / 2, 330)
    text_center(d, (CARD_W / 2, 650), title, font(FONT_BLACK, 96), INK)
    return img


def render_truck_old(v):
    img, d = card_frame(PAPER)
    text_center(d, (CARD_W / 2, 92), "DELIVERY TRUCK", font(FONT_BOLD, 40), ASPHALT)
    # road strip
    d.rectangle([40, 560, CARD_W - 40, 620], fill=ASPHALT)
    for x in range(60, CARD_W - 60, 70):
        d.rectangle([x, 586, x + 36, 594], fill=LINE_YELLOW)
    draw_truck(d, 70, 566, 460, TRUCK_COLOURS[v])
    # cargo value on the box
    text_center(d, (70 + 460 * 0.33, 566 - 460 * 0.55 * 0.62), f"${v}", font(FONT_BLACK, 110), INK)
    text_center(d, (CARD_W / 2, 700), f"CARGO WORTH ${v}", font(FONT_BOLD, 42), INK)
    text_center(d, (CARD_W / 2, 770), "bank it to score", font(FONT_BOLD, 30), ASPHALT)
    return img


def render_crew(cid, s):
    """The colour, the crew and a big number - nothing else (Ankit 2026-10-05)."""
    _, name, col, dark = COLOUR_BY_ID[cid]
    img, d = card_frame(col)
    # heads
    r = 62 if s <= 2 else 52
    gap = r * 2.3
    x0 = CARD_W / 2 - (s - 1) * gap / 2
    for i in range(s):
        draw_mask_head(d, x0 + i * gap, 190, r, col)
    # strength plate, much bigger
    rrect(d, [95, 320, CARD_W - 95, 760], 48, fill=WHITE, outline=INK, width=10)
    text_center(d, (CARD_W / 2, 540), str(s), font(FONT_BLACK, 360), dark)
    return img


def render_boss(cid):
    _, name, col, dark = COLOUR_BY_ID[cid]
    img, d = card_frame(dark)
    text_center(d, (CARD_W / 2, 92), f"{name.upper()} BOSS", font(FONT_BOLD, 44), WHITE)
    draw_crown(d, CARD_W / 2, 200, 220, GOLD)
    draw_mask_head(d, CARD_W / 2, 370, 96, col)
    rrect(d, [120, 500, CARD_W - 120, 640], 36, fill=WHITE, outline=INK, width=8)
    text_center(d, (CARD_W / 2, 570), "BOSS", font(FONT_BLACK, 84), dark)
    text_center(d, (CARD_W / 2, 700), "BEATS EVERY CREW", font(FONT_BOLD, 36), WHITE)
    text_center(d, (CARD_W / 2, 760), f"play on your {name} crew", font(FONT_BOLD, 28), WHITE)
    return img


def render_chief():
    img, d = card_frame(NAVY)
    text_center(d, (CARD_W / 2, 92), "POLICE CHIEF", font(FONT_BOLD, 46), WHITE)
    draw_star(d, CARD_W / 2, 300, 150, GOLD)
    d.ellipse([CARD_W / 2 - 60, 240, CARD_W / 2 + 60, 360], fill=NAVY, outline=INK, width=6)
    text_center(d, (CARD_W / 2, 300), "PD", font(FONT_BLACK, 54), WHITE)
    rrect(d, [120, 500, CARD_W - 120, 640], 36, fill=WHITE, outline=INK, width=8)
    text_center(d, (CARD_W / 2, 570), "ESCORT", font(FONT_BLACK, 76), NAVY)
    text_center(d, (CARD_W / 2, 700), "DEFENDS YOUR OWN TRUCK", font(FONT_BOLD, 32), WHITE)
    text_center(d, (CARD_W / 2, 760), "beats every crew and boss", font(FONT_BOLD, 28), WHITE)
    return img


def render_cardback():
    img = Image.new("RGB", (CARD_W, CARD_H), ASPHALT)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=ASPHALT, outline=INK, width=10)
    rrect(d, [40, 40, CARD_W - 40, CARD_H - 40], 30, fill=None, outline=STEEL, width=6)
    for y in range(90, CARD_H - 90, 90):
        d.rectangle([CARD_W / 2 - 14, y, CARD_W / 2 + 14, y + 50], fill=LINE_YELLOW)
    rrect(d, [90, 360, CARD_W - 90, 480], 30, fill=INK, outline=LINE_YELLOW, width=6)
    text_center(d, (CARD_W / 2, 420), "CONVOY", font(FONT_BLACK, 70), LINE_YELLOW)
    return img


def render_button(title, sub, fill, glyph):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=fill, outline=INK, width=10)
    cx, cy = CARD_W / 2, 320
    d.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=WHITE, outline=INK, width=8)
    if glyph == "hand":
        # fan of three small cards
        for i, a in enumerate((-18, 0, 18)):
            card = Image.new("RGBA", (120, 170), (0, 0, 0, 0))
            cd = ImageDraw.Draw(card)
            cd.rounded_rectangle([0, 0, 119, 169], radius=14, fill=(PAPER if i != 1 else CARGO), outline=INK, width=6)
            card = card.rotate(-a, expand=True, resample=Image.BICUBIC)
            img.paste(card, (int(cx - card.width / 2 + a * 2.2), int(cy - card.height / 2 + abs(a))), card)
    else:
        # bin
        d.rectangle([cx - 80, cy - 40, cx + 80, cy + 100], fill=STEEL, outline=INK, width=6)
        d.rectangle([cx - 100, cy - 70, cx + 100, cy - 40], fill=INK)
        d.rectangle([cx - 30, cy - 95, cx + 30, cy - 70], fill=INK)
        for lx in (cx - 40, cx, cx + 40):
            d.line([(lx, cy - 20), (lx, cy + 80)], fill=INK, width=6)
    text_center(d, (CARD_W / 2, 590), title, font(FONT_BLACK, 64), INK)
    text_center(d, (CARD_W / 2, 690), sub, font(FONT_BOLD, 36), INK)
    return img


def render_btn_play():
    return render_button("PLAY", "a card from your hand", (200, 232, 210), "hand")


def render_btn_discard():
    return render_button("DISCARD", "a crew, boss or chief", (238, 210, 200), "bin")


def render_driver():
    """Row-label cell: a steering wheel and the word ROAD (the label shows the player name)."""
    img = Image.new("RGB", (CARD_W, CARD_H), PAPER)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=(232, 228, 216), outline=(200, 196, 186), width=8)
    cx, cy = CARD_W / 2, 360
    d.ellipse([cx - 170, cy - 170, cx + 170, cy + 170], fill=INK)
    d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], fill=(232, 228, 216))
    d.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], fill=INK)
    for a in (90, 210, 330):
        ex = cx + 130 * math.cos(math.radians(a))
        ey = cy + 130 * math.sin(math.radians(a))
        d.line([(cx, cy), (ex, ey)], fill=INK, width=34)
    text_center(d, (cx, 660), "ON THE ROAD", font(FONT_BLACK, 52), ASPHALT)
    text_center(d, (cx, 740), "trucks in play", font(FONT_BOLD, 30), ASPHALT)
    return img


def render_empty_truck():
    img = Image.new("RGB", (CARD_W, CARD_H), PAPER)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=PAPER, outline=(200, 196, 186), width=8)
    d.rectangle([40, 380, CARD_W - 40, 460], fill=(214, 210, 200))
    for x in range(60, CARD_W - 60, 70):
        d.rectangle([x, 416, x + 36, 424], fill=(236, 226, 190))
    text_center(d, (CARD_W / 2, 640), "EMPTY LANE", font(FONT_BOLD, 44), (190, 186, 176))
    return img


def render_empty_atk():
    img = Image.new("RGB", (CARD_W, CARD_H), PAPER)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=(238, 234, 226), outline=(200, 196, 186), width=8)
    draw_mask_head(d, CARD_W / 2, 380, 110, (214, 210, 200))
    text_center(d, (CARD_W / 2, 640), "NO ATTACKERS", font(FONT_BOLD, 40), (190, 186, 176))
    return img


def render_blank():
    return Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))


def render_board():
    W, H = 1600, 1000
    img = Image.new("RGB", (W, H), ASPHALT)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(62 - 18 * t), int(64 - 18 * t), int(72 - 18 * t)))
    # faint lane markings
    for y in range(110, H, 110):
        for x in range(0, W, 120):
            d.rectangle([x, y, x + 60, y + 6], fill=(84, 84, 80))
    return img


def render_banner():
    # 7:5 (1680x1200) for the games-page tile, which is object-fit: cover at
    # 1.18:1-1.52:1. Trucks, crews and star sit inside the safe zone
    # x 170..1510, y 90..1110; only sky, road and lane dashes bleed.
    W, S = 1680, 1200
    img = Image.new("RGB", (W, S), (24, 30, 52))
    d = ImageDraw.Draw(img)
    # dusk sky gradient
    for i in range(S):
        t = i / S
        d.line([(0, i), (W, i)], fill=(int(24 + 60 * t), int(30 + 40 * t), int(52 + 60 * t)))
    # road
    d.polygon([(0, 800), (W, 800), (W, S), (0, S)], fill=ASPHALT)
    for x in range(40, W, 140):
        d.rectangle([x, 1050, x + 70, 1066], fill=LINE_YELLOW)
    # convoy of three trucks, receding (biggest last so it sits in front)
    for x, base, w, v in ((180, 850, 230, 3), (440, 905, 360, 5), (840, 1000, 665, 8)):
        draw_truck(d, x, base, w, TRUCK_COLOURS[v])
        text_center(d, (x + w * 0.33, base - w * 0.55 * 0.62), "$%d" % v, font(FONT_BLACK, int(w * 0.24)), INK)
    # masked crews watching from the sky
    for k, (cid, name, col, dark) in enumerate(COLOURS):
        draw_mask_head(d, 290 + k * 275, 250, 95, col)
    # chief star
    draw_star(d, 1370, 420, 115, GOLD)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), (26, 30, 48))
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(22 + 20 * t), int(26 + 18 * t), int(44 + 24 * t)))
    # distant highway with soft lights
    d.polygon([(0, 700), (W, 700), (W, H), (0, H)], fill=(38, 40, 50))
    for x in range(0, W, 160):
        d.rectangle([x, 796, x + 80, 804], fill=(120, 104, 40))
    for x in range(80, W, 320):
        d.ellipse([x - 6, 640, x + 6, 652], fill=(240, 220, 150))
        d.line([(x, 652), (x, 700)], fill=(70, 72, 84), width=4)
    return img


RENDERS = {
    "chief": render_chief,
    "cardback": render_cardback,
    "btn_play": render_btn_play,
    "btn_discard": render_btn_discard,
    "act_draw": lambda: render_action("DRAW", (200, 225, 245), "draw"),
    "act_discard": lambda: render_action("DISCARD", (238, 210, 200), "discard"),
    "driver": render_driver,
    "empty_truck": render_empty_truck,
    "empty_atk": render_empty_atk,
    "blank": render_blank,
    "board": render_board,
    "banner": render_banner,
    "wallpaper": render_wallpaper,
}
for _v in TRUCK_VALUES:
    RENDERS[f"truck_{_v}"] = (lambda v=_v: render_truck(v))
for _cid, _name, _col, _dark in COLOURS:
    RENDERS[f"boss_{_cid}"] = (lambda c=_cid: render_boss(c))
    for _s in range(1, 5):
        RENDERS[f"crew_{_cid}_{_s}"] = (lambda c=_cid, s=_s: render_crew(c, s))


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


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def contact_sheet(aliases):
    """Small grid of every render so the art can be eyeballed in one image."""
    thumbs = []
    for a in aliases:
        p = os.path.join(OUT_DIR, a + ".png")
        if os.path.exists(p):
            im = Image.open(p).convert("RGBA")
            im.thumbnail((150, 210))
            thumbs.append((a, im))
    cols = 8
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 160, rows * 240), (90, 90, 90))
    d = ImageDraw.Draw(sheet)
    for i, (a, im) in enumerate(thumbs):
        x, y = (i % cols) * 160 + 5, (i // cols) * 240 + 5
        sheet.paste(im, (x, y), im)
        d.text((x, y + 212), a[:18], fill=WHITE)
    out = os.path.join(OUT_DIR, "_contact_sheet.png")
    sheet.save(out)
    print("contact sheet", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--verify", action="store_true", help="sha1-compare local renders with live URLs")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}

    if args.verify:
        ok = True
        for alias, url in urls.items():
            local = open(os.path.join(OUT_DIR, alias + ".png"), "rb").read()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            live = urllib.request.urlopen(req, timeout=60).read()
            same = sha1(local) == sha1(live)
            ok = ok and same
            print(("OK  " if same else "DIFF"), alias, url)
        print("all match:", ok)
        return

    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))  # new bytes every run -> CDN purge works
        img.save(path, pnginfo=meta)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            print("  uploaded", url)
    contact_sheet(list(RENDERS))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
