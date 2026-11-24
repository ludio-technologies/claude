#!/usr/bin/env python3
"""Render and upload every Lion's Share image asset.

Flat-colour Pillow art, no third-party IP (hyena/lion heist theme drawn from
primitives). Run with the system python, which has Pillow (homebrew python3
does not):

  /usr/bin/python3 scripts/lions_share/gen_lions_share_images.py --local   # render only
  /usr/bin/python3 scripts/lions_share/gen_lions_share_images.py           # render + upload

Writes scripts/lions_share/lions_share_images.json — alias -> version-less
Cloudinary URL, read by gen_lions_share_cards.py and gen_lions_share.py.

Assets:
  heist_<k>_<n>   48 Heist card faces (8 colours x numbers 1-6)
  heist_back      Heist card back
  tok_<v>         10 money tokens (odd = green, even = purple)
  back_green / back_purple / back_dark   token backs (vault rows / videobox)
  empty_vault / empty_display            empty-slot images for the widget
  hist_empty_<n>  empty history slots 1-6
  den / seven     decorative widget decks (Lion Boss, the 7)
  swatch_<k>      role avatars (one per player colour)
  banner (1080 sq) / wallpaper (1600x900) / felt (widget background)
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
OUT_JSON = os.path.join(HERE, "lions_share_images.json")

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
FOLDER = "images/zee_games/lions_share"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

CARD_W, CARD_H = 650, 840  # 0.773, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)

# Player colours (index = colour id used in card names c<k>_<n>)
COLOURS = [
    ("gold", "Gold", (224, 177, 46)),
    ("ruby", "Ruby", (200, 50, 47)),
    ("emerald", "Emerald", (46, 155, 95)),
    ("sapphire", "Sapphire", (47, 99, 196)),
    ("amber", "Amber", (232, 121, 43)),
    ("violet", "Violet", (123, 79, 191)),
    ("coral", "Coral", (229, 106, 138)),
    ("slate", "Slate", (110, 127, 143)),
]

INK = (32, 24, 18)
SAND = (245, 229, 196)
SAND_DARK = (214, 190, 146)
NIGHT = (34, 40, 52)
NIGHT_2 = (48, 56, 72)
GREEN = (44, 140, 84)
GREEN_DARK = (26, 92, 54)
PURPLE = (112, 66, 168)
PURPLE_DARK = (74, 40, 116)
WHITE = (255, 255, 255)
CREAM = (255, 246, 224)
GOLD = (236, 190, 72)
GOLD_DARK = (176, 128, 30)
RED = (206, 60, 50)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def mix(c, w, t):
    return tuple(int(c[i] * (1 - t) + w[i] * t) for i in range(3))


def paw(d, cx, cy, s, fill):
    """A paw print: one pad + four toes, scaled by s (pad width)."""
    d.ellipse([cx - s * 0.55, cy - s * 0.25, cx + s * 0.55, cy + s * 0.55], fill=fill)
    for dx, dy, r in ((-0.62, -0.62, 0.24), (-0.22, -0.86, 0.26), (0.22, -0.86, 0.26), (0.62, -0.62, 0.24)):
        d.ellipse([cx + s * (dx - r), cy + s * (dy - r), cx + s * (dx + r), cy + s * (dy + r)], fill=fill)


def card_frame(bg, border=INK):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=bg, outline=border, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=mix(bg, WHITE, 0.45), width=4)
    return img, d


def coin(d, cx, cy, r, body, dark, text=None, fnt=None, txt=WHITE):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dark, outline=INK, width=8)
    d.ellipse([cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18], fill=body, outline=dark, width=6)
    if text is not None:
        text_center(d, (cx, cy), text, fnt, txt)


# ── Heist cards ─────────────────────────────────────────────────────────────
def render_heist(k, n):
    key, label, col = COLOURS[k]
    img, d = card_frame(col)
    light = mix(col, WHITE, 0.32)
    # small paw in the top-right corner
    paw(d, CARD_W - 92, 200, 52, light)
    text_center(d, (CARD_W / 2, 86), "HEIST", font(FONT_BLACK, 58), CREAM)
    # no corner numerals: the number is already large in the middle (Ankit 2026-10-01)
    # big numeral
    text_center(d, (CARD_W / 2, CARD_H / 2 - 10), str(n), font(FONT_BLACK, 330), WHITE)
    # colour name
    text_center(d, (CARD_W / 2, CARD_H - 170), label.upper(), font(FONT_BOLD, 54), CREAM)
    # "or play as 7" badge
    bx, by, br = 108, CARD_H - 110, 58
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=CREAM, outline=INK, width=6)
    text_center(d, (bx, by - 4), "7", font(FONT_BLACK, 62), INK)
    text_center(d, (bx + 150, by - 14), "or play", font(FONT_BOLD, 34), CREAM)
    text_center(d, (bx + 150, by + 22), "as a 7", font(FONT_BOLD, 34), CREAM)
    return img


def render_heist_back():
    img, d = card_frame(NIGHT, border=INK)
    for i in range(0, CARD_H, 60):
        d.line([(0, i), (CARD_W, i + 60)], fill=NIGHT_2, width=14)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=None, outline=INK, width=10)
    paw(d, CARD_W / 2, CARD_H / 2 + 40, 170, GOLD)
    text_center(d, (CARD_W / 2, 110), "HEIST", font(FONT_BLACK, 76), GOLD)
    text_center(d, (CARD_W / 2, CARD_H - 110), "THE LION'S SHARE", font(FONT_BOLD, 40), SAND_DARK)
    return img


# ── Tokens ──────────────────────────────────────────────────────────────────
def render_token(v):
    odd = v % 2 == 1
    body, dark = (GREEN, GREEN_DARK) if odd else (PURPLE, PURPLE_DARK)
    img, d = card_frame(SAND)
    text_center(d, (CARD_W / 2, 92), "MONEY", font(FONT_BLACK, 56), INK)
    coin(d, CARD_W / 2, CARD_H / 2 + 20, 235, body, dark)
    text_center(d, (CARD_W / 2, CARD_H / 2 + 10), str(v), font(FONT_BLACK, 250), WHITE)
    text_center(d, (CARD_W / 2, CARD_H - 96), "GREEN - odd" if odd else "PURPLE - even", font(FONT_BOLD, 40), dark)
    return img


def render_back(body, dark, word):
    img, d = card_frame(SAND)
    coin(d, CARD_W / 2, CARD_H / 2 + 20, 235, body, dark)
    paw(d, CARD_W / 2, CARD_H / 2 + 60, 120, mix(body, WHITE, 0.55))
    text_center(d, (CARD_W / 2, CARD_H / 2 - 70), "?", font(FONT_BLACK, 190), WHITE)
    text_center(d, (CARD_W / 2, 92), "MONEY", font(FONT_BLACK, 56), INK)
    text_center(d, (CARD_W / 2, CARD_H - 96), word, font(FONT_BOLD, 40), dark)
    return img


def render_empty(word, sub):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=(58, 66, 80), outline=(90, 100, 118), width=8)
    # dashed circle
    cx, cy, r = CARD_W / 2, CARD_H / 2 + 20, 220
    for k in range(24):
        a0 = k * 15
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 8, fill=(140, 150, 168), width=12)
    text_center(d, (cx, cy - 20), word, font(FONT_BLACK, 70), (200, 208, 222))
    text_center(d, (cx, cy + 60), sub, font(FONT_BOLD, 40), (150, 160, 178))
    return img


def render_hist_empty(n):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=(58, 66, 80), outline=(90, 100, 118), width=8)
    rrect(d, [40, 40, CARD_W - 41, CARD_H - 41], 30, fill=None, outline=(110, 120, 140), width=6)
    text_center(d, (CARD_W / 2, 110), "PLAYED", font(FONT_BLACK, 60), (170, 180, 198))
    text_center(d, (CARD_W / 2, CARD_H / 2 + 10), str(n), font(FONT_BLACK, 330), (120, 130, 150))
    text_center(d, (CARD_W / 2, CARD_H - 110), "cards go here", font(FONT_BOLD, 38), (150, 160, 178))
    return img


def lion_face(d, cx, cy, r):
    # mane
    for k in range(16):
        a = 2 * math.pi * k / 16
        d.ellipse([cx + r * 1.05 * math.cos(a) - r * 0.42, cy + r * 1.05 * math.sin(a) - r * 0.42,
                   cx + r * 1.05 * math.cos(a) + r * 0.42, cy + r * 1.05 * math.sin(a) + r * 0.42],
                  fill=GOLD_DARK, outline=INK, width=4)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD, outline=INK, width=8)
    # ears
    for s in (-1, 1):
        d.ellipse([cx + s * r * 0.72 - r * 0.22, cy - r * 0.78 - r * 0.22, cx + s * r * 0.72 + r * 0.22, cy - r * 0.78 + r * 0.22],
                  fill=GOLD, outline=INK, width=6)
    # eyes
    for s in (-1, 1):
        d.ellipse([cx + s * r * 0.36 - r * 0.11, cy - r * 0.22 - r * 0.11, cx + s * r * 0.36 + r * 0.11, cy - r * 0.22 + r * 0.11], fill=INK)
    # muzzle
    d.ellipse([cx - r * 0.42, cy + r * 0.05, cx + r * 0.42, cy + r * 0.62], fill=CREAM, outline=INK, width=5)
    d.polygon([(cx - r * 0.16, cy + r * 0.14), (cx + r * 0.16, cy + r * 0.14), (cx, cy + r * 0.34)], fill=INK)
    d.line([(cx, cy + r * 0.34), (cx, cy + r * 0.48)], fill=INK, width=6)
    d.arc([cx - r * 0.3, cy + r * 0.3, cx, cy + r * 0.62], 0, 180, fill=INK, width=6)
    d.arc([cx, cy + r * 0.3, cx + r * 0.3, cy + r * 0.62], 0, 180, fill=INK, width=6)


def render_den():
    img, d = card_frame(NIGHT)
    lion_face(d, CARD_W / 2, CARD_H / 2 - 30, 190)
    text_center(d, (CARD_W / 2, 92), "LION BOSS", font(FONT_BLACK, 58), GOLD)
    text_center(d, (CARD_W / 2, CARD_H - 120), "don't get greedy", font(FONT_BOLD, 44), SAND_DARK)
    return img


def render_seven():
    img, d = card_frame(NIGHT)
    text_center(d, (CARD_W / 2, 92), "THE 7", font(FONT_BLACK, 58), GOLD)
    text_center(d, (CARD_W / 2, CARD_H / 2 - 10), "7", font(FONT_BLACK, 360), GOLD)
    text_center(d, (CARD_W / 2, CARD_H - 150), "share or steal", font(FONT_BOLD, 46), SAND_DARK)
    text_center(d, (CARD_W / 2, CARD_H - 95), "no action, just the dilemma", font(FONT_BOLD, 34), SAND_DARK)
    return img


def render_swatch(k):
    key, label, col = COLOURS[k]
    S = 400
    img = Image.new("RGB", (S, S), col)
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, S - 1, S - 1], fill=col, outline=INK, width=10)
    paw(d, S / 2, S / 2 + 30, 95, mix(col, WHITE, 0.7))
    text_center(d, (S / 2, S - 70), label.upper(), font(FONT_BLACK, 44), CREAM)
    return img


def render_banner():
    S = 1080
    img = Image.new("RGB", (S, S), NIGHT)
    d = ImageDraw.Draw(img)
    # savanna horizon
    for i in range(S):
        t = i / S
        c = mix((44, 52, 70), (18, 20, 28), t)
        d.line([(0, i), (S, i)], fill=c)
    d.ellipse([S / 2 - 260, 110, S / 2 + 260, 630], fill=(250, 214, 120))  # moon
    lion_face(d, S / 2, 380, 210)
    # ground
    d.rectangle([0, 700, S, S], fill=(60, 50, 40))
    # coins scattered
    fnt = font(FONT_BLACK, 70)
    for (x, y, v) in ((170, 820, 3), (330, 900, 8), (520, 860, 5), (720, 910, 10), (890, 830, 7)):
        odd = v % 2 == 1
        body, dark = (GREEN, GREEN_DARK) if odd else (PURPLE, PURPLE_DARK)
        coin(d, x, y, 95, body, dark, text=str(v), fnt=fnt)
    # heist cards fanned in the corners
    for (x, y, col, n) in ((90, 620, COLOURS[1][2], 4), (990, 620, COLOURS[3][2], 2)):
        rrect(d, [x - 70, y - 100, x + 70, y + 100], 18, fill=col, outline=INK, width=6)
        text_center(d, (x, y), str(n), font(FONT_BLACK, 110), WHITE)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), NIGHT)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = mix((40, 48, 64), (22, 24, 34), t)
        d.line([(0, i), (W, i)], fill=c)
    # faint paw prints
    for (x, y) in ((200, 200), (1350, 260), (400, 700), (1200, 720), (800, 460)):
        paw(d, x, y, 60, (48, 56, 74))
    return img


def render_felt():
    W, H = 1200, 600
    img = Image.new("RGB", (W, H), (40, 74, 58))
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = mix((44, 84, 64), (30, 58, 46), t)
        d.line([(0, i), (W, i)], fill=c)
    return img


RENDERS = {}
for _k in range(8):
    for _n in range(1, 7):
        RENDERS[f"heist_{_k}_{_n}"] = (lambda k=_k, n=_n: render_heist(k, n))
RENDERS["heist_back"] = render_heist_back
for _v in range(1, 11):
    RENDERS[f"tok_{_v}"] = (lambda v=_v: render_token(v))
RENDERS["back_green"] = lambda: render_back(GREEN, GREEN_DARK, "GREEN - odd")
RENDERS["back_purple"] = lambda: render_back(PURPLE, PURPLE_DARK, "PURPLE - even")
RENDERS["back_dark"] = lambda: render_back((90, 100, 118), (58, 66, 80), "face-down")
RENDERS["empty_vault"] = lambda: render_empty("VAULT", "face-down token")
RENDERS["empty_display"] = lambda: render_empty("DISPLAY", "face-up token")
for _n in range(1, 7):
    RENDERS[f"hist_empty_{_n}"] = (lambda n=_n: render_hist_empty(n))
RENDERS["den"] = render_den
RENDERS["seven"] = render_seven
for _k in range(8):
    RENDERS[f"swatch_{_k}"] = (lambda k=_k: render_swatch(k))
RENDERS["banner"] = render_banner
RENDERS["wallpaper"] = render_wallpaper
RENDERS["felt"] = render_felt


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
    for attempt in range(3):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=120).read())
        except Exception as e:  # noqa
            if attempt == 2:
                raise
            time.sleep(2)


def contact_sheet(paths, out):
    thumbs = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im.thumbnail((150, 210))
        thumbs.append(im)
    cols = 12
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 154, rows * 214), (20, 20, 20))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 154 + 2, (i // cols) * 214 + 2))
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
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            print("uploaded", alias, url)
        else:
            print("rendered", path, img.size)
    contact_sheet(paths, os.path.join(OUT_DIR, "_contact_sheet.jpg"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, len(urls), "urls")


if __name__ == "__main__":
    main()
