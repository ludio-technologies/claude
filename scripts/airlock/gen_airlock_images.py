#!/usr/bin/env python3
"""Render and upload every Airlock image asset.

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/airlock/gen_airlock_images.py --local   # render only
  /usr/bin/python3 scripts/airlock/gen_airlock_images.py           # render + upload

Assets (Cloudinary images/zee_games/airlock/):
  banner     1080x1080  storefront / welcome banner (airlock door + red button, no text)
  wallpaper  1600x900   call background (deep space, stars)
  panel_bg   1400x700   central widget background (dark hull panel)
  button     600x750    the PUSH THE BUTTON deck (clickable in the widget)
  allclear   600x750    the ALL CLEAR deck (captain ends the discussion)
  human      600x600    human role avatar / notification image
  alien      600x600    alien role avatar / notification image
  no_answer  600x750    card shown when a testee submitted nothing

Writes scripts/airlock/airlock_images.json — alias -> version-less Cloudinary
URL, read by gen_airlock.py.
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
OUT_JSON = os.path.join(HERE, "airlock_images.json")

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
FOLDER = "images/zee_games/airlock"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

# Palette — deep-space navy, hull grey, warning red, alien green, visor cyan
SPACE = (11, 16, 38)
SPACE_LIGHT = (24, 33, 68)
HULL = (72, 80, 98)
HULL_DARK = (44, 50, 64)
HULL_LIGHT = (120, 130, 150)
RED = (226, 54, 54)
RED_DARK = (150, 28, 28)
GREEN = (108, 214, 96)
GREEN_DARK = (58, 140, 52)
CYAN = (78, 193, 208)
AMBER = (255, 190, 60)
CREAM = (240, 244, 255)
WHITE = (255, 255, 255)
INK = (14, 16, 28)
SKIN = (255, 214, 170)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def stars(draw, w, h, n, seed, colors=(WHITE, CREAM, CYAN, AMBER)):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.randint(0, w), rnd.randint(0, h)
        s = rnd.choice([1, 1, 1, 2, 2, 3])
        c = rnd.choice(colors)
        draw.ellipse([x, y, x + s, y + s], fill=c)


def rivets(draw, box, step=60, r=6, fill=HULL_LIGHT):
    x0, y0, x1, y1 = box
    for x in range(int(x0), int(x1) + 1, step):
        for y in (y0, y1):
            draw.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=INK, width=2)
    for y in range(int(y0), int(y1) + 1, step):
        for x in (x0, x1):
            draw.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=INK, width=2)


def big_button(draw, cx, cy, r, lit=True):
    # housing
    draw.ellipse([cx - r * 1.35, cy - r * 1.35, cx + r * 1.35, cy + r * 1.35], fill=HULL_DARK, outline=INK, width=8)
    draw.ellipse([cx - r * 1.2, cy - r * 1.2, cx + r * 1.2, cy + r * 1.2], fill=HULL, outline=INK, width=4)
    # dome
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED_DARK, outline=INK, width=8)
    draw.ellipse([cx - r * 0.92, cy - r * 0.92, cx + r * 0.92, cy + r * 0.92], fill=RED)
    if lit:
        draw.ellipse([cx - r * 0.55, cy - r * 0.8, cx - r * 0.05, cy - r * 0.35], fill=(255, 150, 150))


def render_banner():
    S = 1080
    img = Image.new("RGB", (S, S), SPACE)
    d = ImageDraw.Draw(img)
    stars(d, S, S, 260, seed=1)
    # porthole to space top-left
    d.ellipse([70, 70, 330, 330], fill=HULL, outline=INK, width=10)
    d.ellipse([100, 100, 300, 300], fill=SPACE_LIGHT, outline=INK, width=6)
    stars(d, 200, 200, 30, seed=4)
    # airlock door (two halves, slightly open, green light between)
    rrect(d, [150, 380, 930, 1040], 30, fill=HULL_DARK, outline=INK, width=10)
    rivets(d, (185, 415, 895, 1005), step=70)
    d.rectangle([220, 430, 860, 990], fill=GREEN_DARK)
    d.rectangle([260, 430, 520, 990], fill=HULL, outline=INK, width=8)      # left half
    d.rectangle([560, 430, 820, 990], fill=HULL, outline=INK, width=8)      # right half
    # hazard stripes on door edges
    for i in range(0, 560, 70):
        d.polygon([(482, 430 + i), (520, 430 + i), (520, 430 + i + 35), (482, 430 + i + 35)], fill=AMBER)
        d.polygon([(560, 430 + i + 35), (598, 430 + i + 35), (598, 430 + i + 70), (560, 430 + i + 70)], fill=AMBER)
    # alien silhouette peeking through the gap
    d.ellipse([500, 560, 580, 660], fill=GREEN, outline=INK, width=6)
    d.ellipse([518, 590, 538, 620], fill=INK)
    d.ellipse([546, 590, 566, 620], fill=INK)
    # the button on a pedestal, right
    rrect(d, [780, 120, 1020, 400], 26, fill=HULL, outline=INK, width=8)
    rivets(d, (805, 145, 995, 375), step=46, r=5)
    big_button(d, 900, 240, 70)
    text_center(d, (900, 360), "PUSH", font(FONT_BLACK, 34), CREAM)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), SPACE)
    d = ImageDraw.Draw(img)
    for i in range(70, 0, -1):
        t = i / 70
        c = (int(11 + 16 * (1 - t)), int(16 + 20 * (1 - t)), int(38 + 40 * (1 - t)))
        d.ellipse([W * 0.7 - 1100 * t, H * 0.3 - 620 * t, W * 0.7 + 1100 * t, H * 0.3 + 620 * t], fill=c)
    stars(d, W, H, 520, seed=2)
    # a distant planet, bottom-left
    d.ellipse([-260, 560, 420, 1240], fill=(40, 62, 110), outline=(70, 100, 160), width=6)
    d.ellipse([-200, 620, 300, 1120], fill=(48, 74, 130))
    return img


def render_panel_bg():
    W, H = 1400, 700
    img = Image.new("RGB", (W, H), HULL_DARK)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = (int(44 + 14 * t), int(50 + 14 * t), int(64 + 18 * t))
        d.line([(0, i), (W, i)], fill=c)
    # panel seams
    for x in range(0, W, 280):
        d.line([(x, 0), (x, H)], fill=INK, width=4)
    d.line([(0, 60), (W, 60)], fill=INK, width=4)
    d.line([(0, H - 60), (W, H - 60)], fill=INK, width=4)
    rivets(d, (30, 30, W - 30, H - 30), step=140, r=7, fill=HULL)
    # faint status lights along the top
    for i, c in enumerate([GREEN, GREEN, AMBER, GREEN, RED, GREEN]):
        x = 120 + i * 220
        d.ellipse([x, 18, x + 24, 42], fill=c, outline=INK, width=2)
    return img


def render_button():
    W, H = 600, 750
    img = Image.new("RGB", (W, H), HULL_DARK)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, W - 1, H - 1], 40, fill=HULL_DARK, outline=INK, width=8)
    rivets(d, (40, 40, W - 40, H - 40), step=80, r=7)
    # hazard band
    for i in range(0, W, 60):
        d.polygon([(i, 80), (i + 30, 80), (i + 60, 120), (i + 30, 120)], fill=AMBER)
    big_button(d, W / 2, 360, 135)
    text_center(d, (W / 2, 560), "PUSH THE", font(FONT_BLACK, 56), CREAM)
    text_center(d, (W / 2, 622), "BUTTON", font(FONT_BLACK, 68), RED)
    text_center(d, (W / 2, 680), "one press each - calls an ejection vote", font(FONT_BOLD, 20), HULL_LIGHT)
    return img


def render_allclear():
    W, H = 600, 750
    img = Image.new("RGB", (W, H), HULL_DARK)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, W - 1, H - 1], 40, fill=HULL_DARK, outline=INK, width=8)
    rivets(d, (40, 40, W - 40, H - 40), step=80, r=7)
    rrect(d, [90, 200, W - 90, 520], 40, fill=GREEN_DARK, outline=INK, width=10)
    rrect(d, [110, 220, W - 110, 500], 30, fill=GREEN, outline=None)
    # tick mark
    d.line([(200, 360), (280, 440), (410, 280)], fill=INK, width=30, joint="curve")
    text_center(d, (W / 2, 600), "ALL CLEAR", font(FONT_BLACK, 62), CREAM)
    text_center(d, (W / 2, 665), "captain only - ends the discussion", font(FONT_BOLD, 22), HULL_LIGHT)
    return img


def helmet(draw, cx, cy, r, visor=CYAN):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=INK, width=8)
    draw.ellipse([cx - r * 0.72, cy - r * 0.62, cx + r * 0.72, cy + r * 0.5], fill=visor, outline=INK, width=6)
    # face inside the visor
    draw.ellipse([cx - r * 0.5, cy - r * 0.42, cx + r * 0.5, cy + r * 0.4], fill=SKIN)
    for sx in (-1, 1):
        ex = cx + sx * r * 0.2
        draw.ellipse([ex - r * 0.06, cy - r * 0.15, ex + r * 0.06, cy - r * 0.03], fill=INK)
    draw.arc([cx - r * 0.22, cy, cx + r * 0.22, cy + r * 0.28], 20, 160, fill=INK, width=6)
    # visor glint
    draw.ellipse([cx - r * 0.62, cy - r * 0.55, cx - r * 0.35, cy - r * 0.3], fill=(220, 250, 255))


def render_human():
    S = 600
    img = Image.new("RGB", (S, S), SPACE_LIGHT)
    d = ImageDraw.Draw(img)
    stars(d, S, S, 60, seed=5)
    # suit collar
    rrect(d, [150, 430, 450, 620], 60, fill=WHITE, outline=INK, width=8)
    d.rectangle([250, 470, 350, 520], fill=CYAN, outline=INK, width=4)
    helmet(d, 300, 290, 170)
    return img


def render_alien():
    S = 600
    img = Image.new("RGB", (S, S), (30, 60, 40))
    d = ImageDraw.Draw(img)
    stars(d, S, S, 60, seed=6, colors=(GREEN, WHITE, CREAM))
    # neck + shoulders
    rrect(d, [200, 440, 400, 620], 50, fill=GREEN_DARK, outline=INK, width=8)
    # head: wide top, narrow chin
    d.polygon([(130, 250), (470, 250), (330, 480), (270, 480)], fill=GREEN, outline=INK)
    d.ellipse([130, 110, 470, 390], fill=GREEN, outline=INK, width=8)
    d.line([(132, 250), (270, 478), (330, 478), (468, 250)], fill=INK, width=8, joint="curve")
    # big black eyes
    for sx in (-1, 1):
        ex = 300 + sx * 78
        d.ellipse([ex - 52, 200, ex + 52, 330], fill=INK)
        d.ellipse([ex - 18 + sx * 10, 220, ex + 10 + sx * 10, 255], fill=WHITE)
    d.line([(285, 400), (315, 400)], fill=INK, width=6)
    # antenna
    d.line([(300, 110), (300, 50)], fill=INK, width=8)
    d.ellipse([282, 30, 318, 66], fill=RED, outline=INK, width=4)
    return img


def render_no_answer():
    W, H = 600, 750
    img = Image.new("RGB", (W, H), HULL)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, W - 1, H - 1], 40, fill=HULL, outline=INK, width=8)
    for i in range(0, W, 60):
        d.polygon([(i, 40), (i + 30, 40), (i + 60, 80), (i + 30, 80)], fill=AMBER)
        d.polygon([(i, H - 80), (i + 30, H - 80), (i + 60, H - 40), (i + 30, H - 40)], fill=AMBER)
    text_center(d, (W / 2, 330), "NO", font(FONT_BLACK, 110), CREAM)
    text_center(d, (W / 2, 440), "ANSWER", font(FONT_BLACK, 90), CREAM)
    text_center(d, (W / 2, 540), "nothing was submitted", font(FONT_BOLD, 26), CREAM)
    return img


RENDERS = {
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "panel_bg": render_panel_bg,
    "button": render_button,
    "allclear": render_allclear,
    "human": render_human,
    "alien": render_alien,
    "no_answer": render_no_answer,
}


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))   # perturb bytes -> real re-upload
        img.save(path, pnginfo=meta)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            local_sha = hashlib.sha1(open(path, "rb").read()).hexdigest()
            live_sha = sha1_of_url(url)
            print("  uploaded", url, "| bytes match:", local_sha == live_sha)
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
