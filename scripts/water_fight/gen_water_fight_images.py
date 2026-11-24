#!/usr/bin/env python3
"""Render and upload every Water Fight image asset (banner, wallpaper, five role
avatars, the SQUIRT countdown card).

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/water_fight/gen_water_fight_images.py --local   # render only
  /usr/bin/python3 scripts/water_fight/gen_water_fight_images.py           # render + upload

Writes scripts/water_fight/water_fight_images.json — alias -> version-less
Cloudinary URL, read by gen_water_fight.py.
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
OUT_JSON = os.path.join(HERE, "water_fight_images.json")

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
FOLDER = "images/zee_games/water_fight"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

# Palette — summer camp: lake blue, sky, sun yellow, pine green, sand, red
SKY = (176, 226, 255)
SKY_DEEP = (96, 180, 235)
LAKE = (32, 128, 200)
LAKE_DARK = (18, 80, 140)
NAVY = (11, 61, 92)
SUN = (255, 179, 0)
SUN_LIGHT = (255, 214, 90)
PINE = (44, 120, 72)
PINE_DARK = (28, 82, 50)
SAND = (243, 222, 170)
RED = (216, 50, 50)
RED_DARK = (150, 30, 30)
WHITE = (255, 255, 255)
CREAM = (255, 249, 230)
INK = (22, 34, 48)
SKIN = (255, 214, 170)
GREY = (154, 165, 177)
GREY_DARK = (96, 108, 122)
SPLASH = (120, 200, 255)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def droplets(draw, w, h, n, seed, size=(8, 22), colors=(SPLASH, WHITE, LAKE)):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.randint(0, w), rnd.randint(0, h)
        s = rnd.randint(*size)
        c = rnd.choice(colors)
        # teardrop: circle + triangle on top
        draw.ellipse([x - s / 2, y, x + s / 2, y + s], fill=c)
        draw.polygon([(x - s / 2, y + s * 0.45), (x + s / 2, y + s * 0.45), (x, y - s * 0.7)], fill=c)


def sun(draw, cx, cy, r, rays=12):
    for i in range(rays):
        a = i * 2 * math.pi / rays
        x1, y1 = cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r * 1.25
        x2, y2 = cx + math.cos(a) * r * 1.75, cy + math.sin(a) * r * 1.75
        draw.line([(x1, y1), (x2, y2)], fill=SUN, width=max(6, r // 8))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SUN_LIGHT, outline=SUN, width=max(6, r // 10))


def pine_tree(draw, cx, base_y, h, color=PINE, dark=PINE_DARK):
    w = h * 0.7
    draw.rectangle([cx - w * 0.08, base_y - h * 0.18, cx + w * 0.08, base_y], fill=(110, 70, 40))
    for k, (yy, ww) in enumerate([(0.15, 1.0), (0.42, 0.8), (0.66, 0.58)]):
        top = base_y - h * (yy + 0.34)
        bot = base_y - h * yy
        draw.polygon([(cx - w * ww / 2, bot), (cx + w * ww / 2, bot), (cx, top)],
                     fill=dark if k % 2 else color, outline=INK)


def face(draw, cx, cy, r, mood="smile", glasses=False, wet=False):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SKIN, outline=INK, width=8)
    if glasses:
        gw, gh = r * 0.6, r * 0.4
        for sx in (-1, 1):
            x0 = cx + sx * r * 0.42 - gw / 2
            rrect(draw, [x0, cy - r * 0.25 - gh / 2, x0 + gw, cy - r * 0.25 + gh / 2], 14, fill=INK)
        draw.line([(cx - r * 0.12, cy - r * 0.25), (cx + r * 0.12, cy - r * 0.25)], fill=INK, width=8)
    else:
        for sx in (-1, 1):
            ex = cx + sx * r * 0.4
            if mood == "sad":
                draw.arc([ex - r * 0.14, cy - r * 0.38, ex + r * 0.14, cy - r * 0.1], 200, 340, fill=INK, width=8)
            else:
                draw.ellipse([ex - r * 0.1, cy - r * 0.35, ex + r * 0.1, cy - r * 0.15], fill=INK)
    if mood == "smile":
        draw.arc([cx - r * 0.5, cy - r * 0.1, cx + r * 0.5, cy + r * 0.6], 20, 160, fill=INK, width=9)
    elif mood == "grin":
        draw.chord([cx - r * 0.5, cy - r * 0.05, cx + r * 0.5, cy + r * 0.6], 10, 170, fill=INK)
        draw.chord([cx - r * 0.42, cy + 0.02 * r, cx + r * 0.42, cy + r * 0.32], 10, 170, fill=WHITE)
    elif mood == "sad":
        draw.arc([cx - r * 0.45, cy + r * 0.2, cx + r * 0.45, cy + r * 0.75], 200, 340, fill=INK, width=9)
    elif mood == "flat":
        draw.line([(cx - r * 0.35, cy + r * 0.35), (cx + r * 0.35, cy + r * 0.35)], fill=INK, width=9)
    if wet:
        for dx, dy in [(-0.7, -0.2), (0.75, 0.1), (-0.3, 0.9), (0.45, 0.85)]:
            x, y = cx + dx * r, cy + dy * r
            draw.ellipse([x - 12, y, x + 12, y + 24], fill=SPLASH)
            draw.polygon([(x - 12, y + 11), (x + 12, y + 11), (x, y - 16)], fill=SPLASH)


def water_gun(draw, x, y, scale=1.0, color=SUN, accent=LAKE):
    s = scale
    # barrel
    rrect(draw, [x, y, x + 260 * s, y + 70 * s], 30 * s, fill=color, outline=INK, width=7)
    # tank
    draw.ellipse([x + 60 * s, y - 80 * s, x + 200 * s, y + 20 * s], fill=accent, outline=INK, width=7)
    # grip
    rrect(draw, [x + 150 * s, y + 55 * s, x + 215 * s, y + 190 * s], 20 * s, fill=color, outline=INK, width=7)
    # trigger
    draw.arc([x + 105 * s, y + 60 * s, x + 160 * s, y + 130 * s], 0, 180, fill=INK, width=8)
    # nozzle + stream
    rrect(draw, [x + 250 * s, y + 20 * s, x + 300 * s, y + 50 * s], 10 * s, fill=accent, outline=INK, width=6)
    for i in range(5):
        xx = x + (320 + i * 45) * s
        draw.ellipse([xx, y + 22 * s - i * 3, xx + 26 * s, y + 46 * s + i * 3], fill=SPLASH)


def render_banner():
    S = 1080
    img = Image.new("RGB", (S, S), SKY)
    d = ImageDraw.Draw(img)
    # sky gradient
    for i in range(0, 640):
        t = i / 640
        c = (int(SKY[0] + (SKY_DEEP[0] - SKY[0]) * t), int(SKY[1] + (SKY_DEEP[1] - SKY[1]) * t),
             int(SKY[2] + (SKY_DEEP[2] - SKY[2]) * t))
        d.line([(0, i), (S, i)], fill=c)
    sun(d, 880, 170, 95)
    # distant pines
    for k, x in enumerate(range(-20, S + 60, 120)):
        pine_tree(d, x, 700, 240 + (k % 3) * 40)
    # lake
    d.rectangle([0, 700, S, S], fill=LAKE)
    for i in range(700, S, 34):
        d.line([(0, i), (S, i)], fill=LAKE_DARK, width=3)
    # sandy shore strip
    d.polygon([(0, 700), (S, 700), (S, 740), (0, 760)], fill=SAND)
    # big splash burst in the middle
    d.ellipse([310, 560, 770, 900], fill=SPLASH, outline=WHITE, width=10)
    droplets(d, S, S, 90, seed=3, size=(14, 40), colors=(SPLASH, WHITE))
    # two water guns crossing
    water_gun(d, 90, 480, 1.25, SUN, LAKE)
    gun2 = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    g2 = ImageDraw.Draw(gun2)
    water_gun(g2, 90, 480, 1.25, RED, PINE)
    gun2 = gun2.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(gun2, (0, 90), gun2)
    # title plaque
    rrect(d, [120, 60, 960, 300], 50, fill=CREAM, outline=INK, width=10)
    text_center(d, (540, 135), "WATER", font(FONT_BLACK, 120), NAVY)
    text_center(d, (540, 245), "FIGHT", font(FONT_BLACK, 120), LAKE)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), LAKE_DARK)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = (int(18 + 20 * (1 - t)), int(80 + 40 * (1 - t)), int(140 + 50 * (1 - t)))
        d.line([(0, i), (W, i)], fill=c)
    # soft ripples
    for k in range(0, H, 60):
        d.arc([-200, k - 40, W + 200, k + 80], 0, 180, fill=(30, 100, 165), width=4)
    dim = [(60, 130, 190), (40, 110, 175), (90, 160, 215)]
    droplets(d, W, H, 160, seed=5, size=(8, 20), colors=dim)
    return img


def avatar_base(bg):
    S = 600
    img = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(img)
    return img, d


def render_counsellor():
    img, d = avatar_base(SUN_LIGHT)
    droplets(d, 600, 600, 30, seed=11, size=(8, 20), colors=(WHITE, SUN))
    # cap
    face(d, 300, 360, 150, mood="smile")
    d.chord([150, 150, 450, 330], 180, 360, fill=PINE, outline=INK, width=8)
    d.rectangle([150, 235, 450, 262], fill=PINE_DARK, outline=INK, width=6)
    rrect(d, [430, 230, 560, 270], 12, fill=PINE, outline=INK, width=6)
    # whistle on a lanyard
    d.line([(300, 512), (300, 560)], fill=RED, width=8)
    rrect(d, [270, 540, 360, 590], 16, fill=SUN, outline=INK, width=6)
    d.ellipse([255, 545, 300, 590], fill=SUN, outline=INK, width=6)
    return img


def render_lifeguard():
    img, d = avatar_base(RED)
    droplets(d, 600, 600, 30, seed=12, size=(8, 20), colors=(WHITE, SPLASH))
    # rescue ring behind head
    d.ellipse([70, 130, 530, 590], fill=WHITE, outline=INK, width=8)
    for a in (45, 135, 225, 315):
        d.pieslice([70, 130, 530, 590], a - 22, a + 22, fill=RED, outline=INK, width=6)
    d.ellipse([150, 210, 450, 510], fill=RED, outline=INK, width=8)
    face(d, 300, 360, 130, mood="smile", glasses=True)
    # white cross badge
    rrect(d, [430, 40, 560, 170], 20, fill=WHITE, outline=INK, width=6)
    d.rectangle([482, 60, 508, 150], fill=RED)
    d.rectangle([450, 92, 540, 118], fill=RED)
    return img


def render_prankster():
    img, d = avatar_base(PINE)
    droplets(d, 600, 600, 30, seed=13, size=(8, 20), colors=(SPLASH, WHITE))
    face(d, 300, 360, 150, mood="grin")
    # backwards cap
    d.chord([150, 150, 450, 330], 180, 360, fill=RED, outline=INK, width=8)
    d.rectangle([150, 235, 450, 262], fill=RED_DARK, outline=INK, width=6)
    rrect(d, [40, 230, 170, 270], 12, fill=RED, outline=INK, width=6)
    # water balloon in hand
    d.ellipse([430, 420, 570, 580], fill=SPLASH, outline=INK, width=7)
    d.ellipse([470, 450, 505, 485], fill=WHITE)
    d.polygon([(488, 415), (512, 415), (500, 435)], fill=INK)
    return img


def render_camper():
    img, d = avatar_base(SAND)
    droplets(d, 600, 600, 18, seed=14, size=(8, 18), colors=(WHITE, SPLASH))
    # tent behind
    d.polygon([(40, 560), (300, 120), (560, 560)], fill=SUN, outline=INK)
    d.polygon([(300, 120), (400, 560), (200, 560)], fill=SUN_LIGHT, outline=INK)
    face(d, 300, 400, 130, mood="flat")
    # bucket hat
    d.chord([170, 220, 430, 360], 180, 360, fill=PINE, outline=INK, width=8)
    d.rectangle([140, 285, 460, 312], fill=PINE_DARK, outline=INK, width=6)
    # marshmallow on a stick
    d.line([(470, 590), (540, 430)], fill=(110, 70, 40), width=10)
    rrect(d, [510, 395, 575, 450], 14, fill=WHITE, outline=INK, width=6)
    return img


def render_wet_blanket():
    img, d = avatar_base(GREY)
    # rain cloud
    for cx, cy, r in [(220, 110, 70), (310, 80, 90), (410, 110, 70)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREY_DARK, outline=INK, width=7)
    d.rectangle([150, 110, 480, 170], fill=GREY_DARK)
    d.line([(150, 170), (480, 170)], fill=INK, width=7)
    droplets(d, 600, 600, 26, seed=15, size=(14, 30), colors=(SPLASH, LAKE))
    face(d, 300, 380, 150, mood="sad", wet=True)
    # soggy blanket wrapped round shoulders
    d.chord([120, 470, 480, 640], 180, 360, fill=LAKE_DARK, outline=INK, width=8)
    d.rectangle([120, 555, 480, 600], fill=LAKE_DARK)
    for x in range(140, 480, 60):
        d.line([(x, 600), (x + 20, 600)], fill=INK, width=8)
    return img


def render_squirt():
    W, H = 900, 600
    img = Image.new("RGB", (W, H), LAKE)
    d = ImageDraw.Draw(img)
    droplets(d, W, H, 120, seed=21, size=(12, 40), colors=(SPLASH, WHITE))
    d.ellipse([150, 60, 750, 540], fill=SPLASH, outline=WHITE, width=12)
    text_center(d, (450, 240), "3... 2... 1...", font(FONT_BOLD, 80), NAVY)
    text_center(d, (450, 370), "SQUIRT!", font(FONT_BLACK, 140), RED)
    return img


RENDERS = {
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "counsellor": render_counsellor,
    "lifeguard": render_lifeguard,
    "prankster": render_prankster,
    "camper": render_camper,
    "wet_blanket": render_wet_blanket,
    "squirt": render_squirt,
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
