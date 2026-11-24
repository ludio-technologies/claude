#!/usr/bin/env python3
"""Render and upload every Old Money image asset (11 money faces, pass card,
10 luxury faces, prestige, three disgrace cards, cardback, scoring guide,
banner, wallpaper).

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/old_money/gen_old_money_images.py --local   # render only
  /usr/bin/python3 scripts/old_money/gen_old_money_images.py           # render + upload

Writes scripts/old_money/old_money_images.json — alias -> version-less
Cloudinary URL, read by gen_old_money_cards.py and gen_old_money.py.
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
OUT_JSON = os.path.join(HERE, "old_money_images.json")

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
FOLDER = "images/zee_games/old_money"

SERIF_B = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"
SERIF_I = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"

CARD_W, CARD_H = 650, 840  # 0.773, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)

# Palette: old-money green, gold, ivory, burgundy, slate
GREEN = (18, 66, 48)
GREEN_DARK = (11, 44, 32)
GREEN_LINE = (30, 92, 68)
GOLD = (201, 162, 74)
GOLD_PALE = (236, 220, 170)
IVORY = (247, 240, 222)
IVORY_DARK = (228, 216, 186)
BURGUNDY = (110, 30, 40)
BURGUNDY_DARK = (76, 18, 26)
SLATE = (86, 92, 100)
SLATE_DARK = (58, 62, 70)
INK = (28, 30, 34)
WHITE = (255, 255, 255)

MONEY_VALUES = [1, 2, 3, 4, 6, 8, 10, 12, 15, 20, 25]
LUXURIES = {
    1: "Opera Tickets", 2: "Vintage Cellar", 3: "Racehorse", 4: "Ski Chalet",
    5: "Diamond Necklace", 6: "Sports Car", 7: "Art Collection", 8: "Yacht",
    9: "Penthouse", 10: "Country Estate",
}


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def frame(bg, border, inner):
    img = Image.new("RGB", (CARD_W, CARD_H), bg)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 40, fill=bg, outline=border, width=14)
    rrect(d, [30, 30, CARD_W - 31, CARD_H - 31], 26, fill=None, outline=inner, width=4)
    return img, d


def gem(d, cx, cy, r, fill, outline):
    """A simple cut-gem polygon."""
    top = [(cx - r, cy - r * 0.35), (cx - r * 0.55, cy - r), (cx + r * 0.55, cy - r), (cx + r, cy - r * 0.35)]
    d.polygon(top + [(cx, cy + r)], fill=fill, outline=outline)
    d.line(top + [(cx, cy + r), (cx - r, cy - r * 0.35)], fill=outline, width=6)
    d.line([(cx - r, cy - r * 0.35), (cx + r, cy - r * 0.35)], fill=outline, width=6)
    d.line([(cx - r * 0.55, cy - r), (cx - r * 0.3, cy - r * 0.35), (cx, cy + r)], fill=outline, width=4)
    d.line([(cx + r * 0.55, cy - r), (cx + r * 0.3, cy - r * 0.35), (cx, cy + r)], fill=outline, width=4)


def crown(d, cx, cy, w, h, fill, outline):
    x0, x1 = cx - w / 2, cx + w / 2
    base_y = cy + h / 2
    pts = [(x0, base_y), (x0, cy - h * 0.1), (x0 + w * 0.25, cy + h * 0.1), (cx, cy - h / 2),
           (x1 - w * 0.25, cy + h * 0.1), (x1, cy - h * 0.1), (x1, base_y)]
    d.polygon(pts, fill=fill, outline=outline)
    d.line(pts + [(x0, base_y)], fill=outline, width=6)
    for px, py in ((x0, cy - h * 0.1), (cx, cy - h / 2), (x1, cy - h * 0.1)):
        d.ellipse([px - 16, py - 16, px + 16, py + 16], fill=fill, outline=outline, width=5)
    d.rectangle([x0, base_y - h * 0.16, x1, base_y], fill=fill, outline=outline, width=5)


def top_hat(d, cx, base_y, w, h, fill, band):
    brim_h = h * 0.12
    d.rounded_rectangle([cx - w * 0.5, base_y - brim_h, cx + w * 0.5, base_y], radius=int(brim_h / 2), fill=fill)
    d.rectangle([cx - w * 0.32, base_y - h, cx + w * 0.32, base_y - brim_h + 4], fill=fill)
    d.rectangle([cx - w * 0.32, base_y - h * 0.36, cx + w * 0.32, base_y - h * 0.24], fill=band)


def monocle(d, cx, cy, r, fill, width):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fill, width=width)
    d.ellipse([cx - r + width * 1.6, cy - r + width * 1.6, cx + r - width * 1.6, cy + r - width * 1.6],
              outline=GOLD_PALE, width=4)
    # chain
    pts = []
    for i in range(9):
        t = i / 8
        pts.append((cx + r * 0.7 + t * r * 0.9, cy + r * 0.7 + t * r * 1.4 + math.sin(t * 6) * 14))
    d.line(pts, fill=fill, width=int(width * 0.7), joint="curve")


def corner_marks(d, text, fnt, fill):
    for (x, y) in ((62, 62), (CARD_W - 62, CARD_H - 62)):
        text_center(d, (x, y), text, fnt, fill)


# ── faces ───────────────────────────────────────────────────────────────────
# Money-bag picture: Microsoft Fluent Emoji 3D, MIT licence (github.com/microsoft/fluentui-emoji).
MONEY_BAG = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/Money%20bag/3D/money_bag_3d.png"


def money_bag(size):
    cache = os.path.join(OUT_DIR, "fluent_money_bag.png")
    if not os.path.exists(cache):
        req = urllib.request.Request(MONEY_BAG, headers={"User-Agent": "Mozilla/5.0"})
        open(cache, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(cache).convert("RGBA").resize((size, size), Image.LANCZOS)


def render_money(v):
    """Just the value and a money bag (Ankit 2026-10-05: no words on a money card)."""
    img, d = frame(IVORY, GREEN, GOLD)
    bag = money_bag(300)
    img.paste(bag, (int(CARD_W / 2 - 150), 90), bag)
    text_center(d, (CARD_W / 2, 590), str(v), font(SERIF_B, 260 if v < 10 else 220), GREEN)
    return img


def render_pass():
    """PASS and the one line that matters (Ankit 2026-10-05: no OLD MONEY header)."""
    img, d = frame(BURGUNDY, GOLD, GOLD_PALE)
    d.ellipse([110, 150, CARD_W - 110, 520], fill=BURGUNDY_DARK, outline=GOLD, width=10)
    text_center(d, (CARD_W / 2, 335), "PASS", font(SERIF_B, 130), GOLD_PALE)
    text_center(d, (CARD_W / 2, 640), "all the money you bid", font(SERIF_I, 46), GOLD_PALE)
    text_center(d, (CARD_W / 2, 705), "returns to your hand", font(SERIF_I, 46), GOLD_PALE)
    return img


def render_luxury(v):
    img, d = frame(IVORY, GOLD, GREEN)
    rrect(d, [40, 40, CARD_W - 41, 150], 22, fill=GREEN)
    text_center(d, (CARD_W / 2, 95), "LUXURY", font(SERIF_B, 56), GOLD_PALE)
    hue = (v - 1) / 9
    gem_fill = tuple(int(c) for c in (
        120 + 100 * (1 - hue), 90 + 80 * hue, 150 + 80 * (0.5 - abs(hue - 0.5))))
    gem(d, CARD_W / 2, 330, 120, gem_fill, GREEN)
    text_center(d, (CARD_W / 2, 560), str(v), font(SERIF_B, 190), GREEN)
    text_center(d, (CARD_W / 2, 700), LUXURIES[v], font(SERIF_I, 46), GREEN)
    text_center(d, (CARD_W / 2, 760), f"+{v} status", font(SERIF, 34), SLATE)
    return img


def render_prestige():
    img, d = frame(GREEN, GOLD, GOLD_PALE)
    text_center(d, (CARD_W / 2, 95), "PRESTIGE", font(SERIF_B, 62), GOLD_PALE)
    crown(d, CARD_W / 2, 300, 300, 170, GOLD, GOLD_PALE)
    text_center(d, (CARD_W / 2, 545), "x2", font(SERIF_B, 190), GOLD_PALE)
    text_center(d, (CARD_W / 2, 700), "doubles your status", font(SERIF_I, 42), GOLD_PALE)
    text_center(d, (CARD_W / 2, 760), "green card: 4th one ends the game", font(SERIF, 28), GOLD_PALE)
    return img


def render_fauxpas():
    img, d = frame(BURGUNDY, GOLD, GOLD_PALE)
    text_center(d, (CARD_W / 2, 95), "FAUX PAS", font(SERIF_B, 62), GOLD_PALE)
    # dropped glass: a tipped goblet
    d.polygon([(220, 300), (380, 300), (330, 420), (270, 420)], fill=GOLD_PALE, outline=GOLD)
    d.rectangle([292, 420, 308, 480], fill=GOLD_PALE)
    d.ellipse([250, 470, 350, 500], fill=GOLD_PALE)
    for dx in (-90, -50, 60, 100):
        d.ellipse([300 + dx - 9, 250 - abs(dx) * 0.4 - 9, 300 + dx + 9, 250 - abs(dx) * 0.4 + 9], fill=GOLD_PALE)
    text_center(d, (CARD_W / 2, 590), "discard one", font(SERIF_B, 60), GOLD_PALE)
    text_center(d, (CARD_W / 2, 660), "luxury card", font(SERIF_B, 60), GOLD_PALE)
    text_center(d, (CARD_W / 2, 750), "or the next one you win", font(SERIF_I, 32), GOLD_PALE)
    return img


def render_passe():
    img, d = frame(SLATE, GOLD, GOLD_PALE)
    text_center(d, (CARD_W / 2, 95), "PASSE", font(SERIF_B, 62), GOLD_PALE)
    # a clock face reading late
    d.ellipse([190, 210, 410, 430], fill=SLATE_DARK, outline=GOLD_PALE, width=8)
    d.line([(300, 320), (300, 240)], fill=GOLD_PALE, width=10)
    d.line([(300, 320), (360, 360)], fill=GOLD_PALE, width=10)
    text_center(d, (CARD_W / 2, 570), "-5", font(SERIF_B, 190), GOLD_PALE)
    text_center(d, (CARD_W / 2, 710), "five status points lost", font(SERIF_I, 40), GOLD_PALE)
    text_center(d, (CARD_W / 2, 765), "so last season", font(SERIF, 30), GOLD_PALE)
    return img


def render_scandale():
    img, d = frame(GREEN, GOLD, GOLD_PALE)
    text_center(d, (CARD_W / 2, 95), "SCANDALE", font(SERIF_B, 62), GOLD_PALE)
    # torn newspaper: a jagged rectangle
    pts = [(150, 220), (450, 232), (440, 400), (300, 380), (160, 410)]
    d.polygon(pts, fill=IVORY, outline=GOLD)
    for y in (262, 292, 322, 352):
        d.line([(180, y), (420, y)], fill=SLATE, width=8)
    text_center(d, (CARD_W / 2, 560), "1/2", font(SERIF_B, 170), GOLD_PALE)
    text_center(d, (CARD_W / 2, 700), "halves your status", font(SERIF_I, 42), GOLD_PALE)
    text_center(d, (CARD_W / 2, 760), "green card: 4th one ends the game", font(SERIF, 28), GOLD_PALE)
    return img


def lattice(d, w, h, step, color, width):
    for x in range(-h, w + h, step):
        d.line([(x, 0), (x + h, h)], fill=color, width=width)
        d.line([(x + h, 0), (x, h)], fill=color, width=width)


def render_cardback():
    img = Image.new("RGB", (CARD_W, CARD_H), GREEN_DARK)
    d = ImageDraw.Draw(img)
    lattice(d, CARD_W, CARD_H, 60, GREEN_LINE, 3)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 40, fill=None, outline=GOLD, width=14)
    rrect(d, [30, 30, CARD_W - 31, CARD_H - 31], 26, fill=None, outline=GOLD_PALE, width=4)
    d.ellipse([160, 280, CARD_W - 160, 560], fill=GREEN, outline=GOLD, width=10)
    text_center(d, (CARD_W / 2, 420), "OM", font(SERIF_B, 130), GOLD_PALE)
    return img


def render_guide():
    img, d = frame(IVORY, GREEN, GOLD)
    rrect(d, [40, 40, CARD_W - 41, 140], 22, fill=GREEN)
    text_center(d, (CARD_W / 2, 90), "STATUS", font(SERIF_B, 52), GOLD_PALE)
    lines = [
        ("Luxury 1-10", "+ its value"),
        ("Prestige", "x2 each"),
        ("Passe", "-5"),
        ("Scandale", "halved"),
        ("Faux Pas", "lose a luxury"),
    ]
    y = 200
    for k, v in lines:
        text_center(d, (170, y), k, font(SERIF_B, 36), GREEN)
        text_center(d, (430, y), v, font(SERIF, 36), INK)
        d.line([(60, y + 32), (CARD_W - 60, y + 32)], fill=IVORY_DARK, width=3)
        y += 76
    text_center(d, (CARD_W / 2, 630), "4th green card ends the game", font(SERIF_I, 32), GREEN)
    text_center(d, (CARD_W / 2, 690), "Poorest player is cast out", font(SERIF_B, 34), BURGUNDY)
    text_center(d, (CARD_W / 2, 750), "Highest status wins", font(SERIF_B, 34), GREEN)
    return img


def render_banner():
    """1680x1200 (7:5) for the games page's tile, which is object-fit: cover at ~1.18:1 to ~1.52:1.
    Everything that matters sits in the safe zone x 170..1510, y 90..1110. The gold frames are dropped
    (the tile crop would cut them); the lattice bleeds to every edge. The square banner's layout scaled
    up: top hat + monocle, the title, the tagline."""
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), GREEN_DARK)
    d = ImageDraw.Draw(img)
    lattice(d, W, H, 80, GREEN_LINE, 3)
    top_hat(d, 760, 590, 460, 420, INK, GOLD)
    monocle(d, 1075, 440, 112, GOLD, 26)
    text_center(d, (W / 2, 785), "OLD MONEY", font(SERIF_B, 186), GOLD_PALE)
    text_center(d, (W / 2, 965), "bid for status, but never look poor", font(SERIF_I, 66), GOLD)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), GREEN_DARK)
    d = ImageDraw.Draw(img)
    lattice(d, W, H, 70, (16, 58, 42), 3)
    # soft vignette bands
    for i in range(0, 120):
        c = (11 + i // 12, 44 + i // 10, 32 + i // 12)
        d.line([(0, i), (W, i)], fill=c)
        d.line([(0, H - 1 - i), (W, H - 1 - i)], fill=c)
    return img


RENDERS = {"pass": render_pass, "prestige": render_prestige, "fauxpas": render_fauxpas,
           "passe": render_passe, "scandale": render_scandale, "cardback": render_cardback,
           "guide": render_guide, "banner": render_banner, "wallpaper": render_wallpaper}
for _v in MONEY_VALUES:
    RENDERS[f"money_{_v}"] = (lambda v: (lambda: render_money(v)))(_v)
for _v in range(1, 11):
    RENDERS[f"lux_{_v}"] = (lambda v: (lambda: render_luxury(v)))(_v)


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
    thumbs = [Image.open(p).convert("RGB") for p in paths]
    tw, th = 200, 280
    cols = 8
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), WHITE)
    for i, im in enumerate(thumbs):
        im = im.copy()
        im.thumbnail((tw - 8, th - 8))
        sheet.paste(im, ((i % cols) * tw + 4, (i // cols) * th + 4))
    out = os.path.join(OUT_DIR, "_contact_sheet.png")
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
    contact_sheet(paths)
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
