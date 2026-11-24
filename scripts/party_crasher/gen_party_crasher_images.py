#!/usr/bin/env python3
"""Render and upload every Party Crasher image asset (banner, wallpaper, widget
background, END THE PARTY button, guest / crasher avatars).

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/party_crasher/gen_party_crasher_images.py --local   # render only
  /usr/bin/python3 scripts/party_crasher/gen_party_crasher_images.py           # render + upload

Writes scripts/party_crasher/party_crasher_images.json — alias -> version-less
Cloudinary URL, read by gen_party_crasher.py.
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
OUT_JSON = os.path.join(HERE, "party_crasher_images.json")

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
FOLDER = "images/zee_games/party_crasher"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

# Palette — plum night, hot pink, gold, teal, cream
PLUM = (59, 31, 77)
PLUM_DARK = (38, 18, 52)
PLUM_LIGHT = (92, 58, 120)
PINK = (224, 64, 122)
PINK_DARK = (170, 40, 90)
GOLD = (246, 196, 74)
TEAL = (78, 193, 208)
CREAM = (255, 243, 217)
CARD = (255, 251, 240)
WHITE = (255, 255, 255)
INK = (30, 18, 40)
SKIN = (255, 214, 170)

CONFETTI = [PINK, GOLD, TEAL, (140, 220, 130), WHITE]


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def confetti(draw, w, h, n, seed, size=(10, 26), alpha_colors=CONFETTI):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.randint(0, w), rnd.randint(0, h)
        s = rnd.randint(*size)
        c = rnd.choice(alpha_colors)
        shape = rnd.random()
        if shape < 0.4:
            draw.ellipse([x, y, x + s, y + s], fill=c)
        elif shape < 0.8:
            ang = rnd.random() * math.pi
            dx, dy = math.cos(ang) * s, math.sin(ang) * s
            draw.line([(x, y), (x + dx, y + dy)], fill=c, width=max(3, s // 3))
        else:
            draw.polygon([(x, y), (x + s, y + s * 0.3), (x + s * 0.2, y + s)], fill=c)


def balloon(draw, cx, cy, r, color, string_len=120):
    draw.ellipse([cx - r, cy - r * 1.15, cx + r, cy + r * 1.15], fill=color, outline=INK, width=6)
    # highlight
    draw.ellipse([cx - r * 0.55, cy - r * 0.85, cx - r * 0.15, cy - r * 0.35], fill=WHITE)
    # knot + string
    draw.polygon([(cx - 12, cy + r * 1.1), (cx + 12, cy + r * 1.1), (cx, cy + r * 1.35)], fill=color, outline=INK)
    pts = []
    for i in range(12):
        yy = cy + r * 1.35 + i * string_len / 12
        xx = cx + (10 if i % 2 else -10)
        pts.append((xx, yy))
    draw.line(pts, fill=INK, width=4, joint="curve")


def party_hat(draw, cx, top_y, w, h, color, band=GOLD):
    draw.polygon([(cx - w / 2, top_y + h), (cx + w / 2, top_y + h), (cx, top_y)], fill=color, outline=INK)
    draw.line([(cx - w / 2, top_y + h), (cx + w / 2, top_y + h), (cx, top_y), (cx - w / 2, top_y + h)], fill=INK, width=6)
    # stripes
    for k in (0.35, 0.65):
        y = top_y + h * k
        half = (w / 2) * k
        draw.line([(cx - half, y), (cx + half, y)], fill=band, width=10)
    draw.ellipse([cx - 18, top_y - 18, cx + 18, top_y + 18], fill=band, outline=INK, width=5)


def face(draw, cx, cy, r, glasses=False, smile=True):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SKIN, outline=INK, width=8)
    if glasses:
        gw, gh = r * 0.62, r * 0.42
        for sx in (-1, 1):
            x0 = cx + sx * r * 0.42 - gw / 2
            rrect(draw, [x0, cy - r * 0.25 - gh / 2, x0 + gw, cy - r * 0.25 + gh / 2], 14, fill=INK)
        draw.line([(cx - r * 0.12, cy - r * 0.25), (cx + r * 0.12, cy - r * 0.25)], fill=INK, width=8)
    else:
        for sx in (-1, 1):
            ex = cx + sx * r * 0.4
            draw.ellipse([ex - r * 0.1, cy - r * 0.35, ex + r * 0.1, cy - r * 0.15], fill=INK)
    if smile:
        draw.arc([cx - r * 0.5, cy - r * 0.1, cx + r * 0.5, cy + r * 0.6], 20, 160, fill=INK, width=9)
    else:
        draw.line([(cx - r * 0.35, cy + r * 0.35), (cx + r * 0.35, cy + r * 0.3)], fill=INK, width=9)


def render_banner():
    """7:5 (1680x1200) for the games-page tile (192 px tall, 1.18:1 to 1.52:1, object-fit cover). The
    doorway, the crasher and the balloons sit in the safe zone x 170..1510, y 90..1110; only the plum
    wall, confetti, bunting and the floor light reach the edges."""
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), PLUM)
    d = ImageDraw.Draw(img)
    confetti(d, W, H, 380, seed=7, size=(12, 34))
    ox, oy = (W - 1080) // 2, 90  # the door group keeps its square-banner geometry, shifted into the safe zone
    # doorway with light spilling out
    rrect(d, [ox + 330, oy + 150, ox + 750, oy + 980], 30, fill=PLUM_DARK, outline=INK, width=10)
    door = [(ox + 360, oy + 180), (ox + 720, oy + 180), (ox + 720, oy + 960), (ox + 360, oy + 960)]
    d.polygon(door, fill=GOLD)
    d.polygon(door, outline=INK)
    # light beam onto the floor
    d.polygon([(ox + 360, oy + 960), (ox + 720, oy + 960), (ox + 900, H), (ox + 180, H)], fill=(255, 230, 150))
    # silhouette sneaking through the door
    body_c = INK
    d.ellipse([ox + 470, oy + 330, ox + 610, oy + 470], fill=body_c)               # head
    rrect(d, [ox + 455, oy + 470, ox + 625, oy + 760], 60, fill=body_c)            # torso
    d.rectangle([ox + 475, oy + 750, ox + 535, oy + 930], fill=body_c)             # legs
    d.rectangle([ox + 555, oy + 750, ox + 615, oy + 930], fill=body_c)
    # fedora
    d.ellipse([ox + 440, oy + 320, ox + 640, oy + 380], fill=body_c)
    rrect(d, [ox + 480, oy + 250, ox + 600, oy + 350], 20, fill=body_c)
    # sunglasses glint
    for x0 in (492, 552):
        rrect(d, [ox + x0, oy + 380, ox + x0 + 46, oy + 408], 8, fill=GOLD)
    # balloons spread out on both sides of the door
    balloon(d, 300, 430, 95, TEAL, 160)
    balloon(d, 520, 360, 90, PINK, 160)
    balloon(d, 410, 740, 75, (140, 220, 130), 120)
    balloon(d, W - 520, 360, 90, TEAL, 160)
    balloon(d, W - 300, 430, 95, GOLD, 160)
    balloon(d, W - 410, 740, 75, PINK, 120)
    # bunting across the top
    for i in range(13):
        x0 = 20 + i * 130
        c = CONFETTI[i % len(CONFETTI)]
        d.polygon([(x0, 100), (x0 + 110, 100), (x0 + 55, 190)], fill=c, outline=INK)
    d.line([(0, 100), (W, 100)], fill=INK, width=8)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), PLUM_DARK)
    d = ImageDraw.Draw(img)
    # soft radial glow
    for i in range(60, 0, -1):
        t = i / 60
        c = (int(38 + 30 * (1 - t)), int(18 + 20 * (1 - t)), int(52 + 40 * (1 - t)))
        d.ellipse([W / 2 - 900 * t, H / 2 - 520 * t, W / 2 + 900 * t, H / 2 + 520 * t], fill=c)
    dim = [(int(c[0] * 0.55), int(c[1] * 0.55), int(c[2] * 0.55)) for c in CONFETTI]
    confetti(d, W, H, 320, seed=3, size=(8, 22), alpha_colors=dim)
    return img


def render_grid_bg():
    W, H = 1400, 700
    img = Image.new("RGB", (W, H), PLUM)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = (int(59 + 20 * t), int(31 + 12 * t), int(77 + 25 * t))
        d.line([(0, i), (W, i)], fill=c)
    dim = [(int(c[0] * 0.7), int(c[1] * 0.7), int(c[2] * 0.7)) for c in CONFETTI]
    confetti(d, W, H, 140, seed=11, size=(6, 16), alpha_colors=dim)
    return img


def render_end_party():
    W, H = 780, 600
    img = Image.new("RGB", (W, H), PLUM)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, W - 1, H - 1], 40, fill=PLUM, outline=INK, width=8)
    rrect(d, [50, 90, W - 50, H - 90], 50, fill=PINK, outline=INK, width=10)
    rrect(d, [70, 110, W - 70, H - 110], 40, fill=None, outline=WHITE, width=4)
    text_center(d, (W / 2, 235), "END THE", font(FONT_BLACK, 92), WHITE)
    text_center(d, (W / 2, 345), "PARTY", font(FONT_BLACK, 110), WHITE)
    text_center(d, (W / 2, 450), "host only - starts the vote", font(FONT_BOLD, 34), CREAM)
    return img


def render_guest():
    S = 600
    img = Image.new("RGB", (S, S), TEAL)
    d = ImageDraw.Draw(img)
    confetti(d, S, S, 60, seed=5, size=(8, 22))
    face(d, 300, 360, 150)
    party_hat(d, 300, 60, 200, 170, PINK)
    return img


def render_crasher():
    S = 600
    img = Image.new("RGB", (S, S), PLUM)
    d = ImageDraw.Draw(img)
    confetti(d, S, S, 40, seed=9, size=(8, 20))
    face(d, 300, 360, 150, glasses=True, smile=False)
    # fedora
    d.ellipse([110, 200, 490, 270], fill=INK)
    rrect(d, [180, 80, 420, 240], 30, fill=INK)
    d.rectangle([180, 190, 420, 215], fill=PINK)
    return img


RENDERS = {
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "grid_bg": render_grid_bg,
    "end_party": render_end_party,
    "guest": render_guest,
    "crasher": render_crasher,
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
