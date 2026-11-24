#!/usr/bin/env python3
"""Render and upload the My Favourite Things image assets (banner, wallpaper,
cardback). Flat-colour Pillow art, no third-party IP.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/my_favourite_things/gen_mft_images.py --local   # render only
  /usr/bin/python3 scripts/my_favourite_things/gen_mft_images.py           # render + upload

Writes scripts/my_favourite_things/mft_images.json — alias -> version-less
Cloudinary URL, read by gen_mft.py.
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
OUT_JSON = os.path.join(HERE, "mft_images.json")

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
FOLDER = "images/zee_games/my_favourite_things"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# Palette: rose / cream / plum, flat and cohesive
ROSE = (226, 84, 112)
ROSE_DARK = (168, 44, 74)
BLUSH = (255, 214, 224)
CREAM = (255, 247, 235)
CREAM_DARK = (238, 220, 196)
PLUM = (74, 32, 56)
MINT = (198, 236, 214)
SKY = (206, 226, 250)
BUTTER = (255, 240, 190)
INK = (58, 30, 44)
WHITE = (255, 255, 255)


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def heart_polygon(cx, cy, size, steps=120):
    """Classic parametric heart centred on (cx, cy); size ~ half-width."""
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 16, cy - y * size / 16))
    return pts


def draw_heart(draw, cx, cy, size, fill, outline=None, width=0):
    pts = heart_polygon(cx, cy, size)
    draw.polygon(pts, fill=fill)
    if outline and width:
        draw.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def draw_broken_heart(draw, cx, cy, size, fill, crack, outline=None, width=0):
    draw_heart(draw, cx, cy, size, fill, outline, width)
    # zig-zag crack down the middle
    zz = [(cx, cy - size * 0.55), (cx - size * 0.12, cy - size * 0.3), (cx + size * 0.14, cy - size * 0.05),
          (cx - size * 0.1, cy + size * 0.25), (cx + size * 0.08, cy + size * 0.5), (cx, cy + size * 0.8)]
    draw.line(zz, fill=crack, width=max(4, int(size * 0.09)), joint="curve")


def rotated_card(base, cx, cy, w, h, angle, fill, outline, number, num_color, fnt):
    """Paste a rotated rounded card with a big number onto base."""
    pad = 40
    card = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([pad, pad, pad + w, pad + h], radius=int(w * 0.12), fill=fill, outline=outline, width=8)
    text_center(d, (pad + w / 2, pad + h * 0.42), number, fnt, num_color)
    draw_heart(d, pad + w / 2, pad + h * 0.78, w * 0.13, ROSE)
    card = card.rotate(angle, resample=Image.BICUBIC, expand=True)
    base.alpha_composite(card, (int(cx - card.width / 2), int(cy - card.height / 2)))


def render_banner():
    S = 1080
    img = Image.new("RGBA", (S, S), BLUSH + (255,))
    d = ImageDraw.Draw(img)
    # soft rings
    for r, c in ((520, (255, 228, 236)), (400, (255, 238, 243))):
        d.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], fill=c)
    # fan of five numbered cards
    fnt = font(150)
    fills = [CREAM, MINT, SKY, BUTTER, (232, 220, 255)]
    for i, (angle, dx) in enumerate(((28, -300), (14, -150), (0, 0), (-14, 150), (-28, 300))):
        rotated_card(img, S / 2 + dx, 470 - abs(dx) * 0.08, 250, 360, angle, fills[i], INK, str(i + 1), INK, fnt)
    d = ImageDraw.Draw(img)
    # big heart bottom-left, broken heart bottom-right
    draw_heart(d, 250, 860, 120, ROSE, INK, 10)
    draw_broken_heart(d, 830, 860, 120, ROSE, BLUSH, INK, 10)
    return img.convert("RGB")


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    # faint scattered hearts in a staggered grid
    step = 160
    for row, y in enumerate(range(60, H + step, step)):
        for x in range(60 + (row % 2) * step // 2, W + step, step):
            draw_heart(d, x, y, 34, (250, 232, 236))
    return img


def render_cardback():
    W, H = 500, 750
    img = Image.new("RGB", (W, H), ROSE_DARK)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([22, 22, W - 22, H - 22], radius=40, outline=CREAM, width=10)
    d.rounded_rectangle([46, 46, W - 46, H - 46], radius=30, outline=CREAM_DARK, width=4)
    draw_heart(d, W / 2, H / 2 - 20, 150, CREAM)
    draw_heart(d, W / 2, H / 2 - 20, 105, ROSE)
    draw_heart(d, W / 2, H / 2 - 20, 60, CREAM)
    for (x, y) in ((90, 95), (W - 90, H - 95)):
        draw_heart(d, x, y, 22, CREAM)
    return img


RENDERS = {
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "cardback": render_cardback,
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
    return hashlib.sha1(urllib.request.urlopen(req, timeout=60).read()).hexdigest()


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
        meta.add_text("rendered", str(int(time.time())))   # new bytes every run -> CDN purge works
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
