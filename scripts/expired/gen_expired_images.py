#!/usr/bin/env python3
"""Render and upload every Expired image asset (card faces, cardback, pass
button, banner, wallpaper, widget shelf).

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/expired/gen_expired_images.py --local   # render only
  /usr/bin/python3 scripts/expired/gen_expired_images.py           # render + upload

Writes scripts/expired/expired_images.json — alias -> version-less Cloudinary URL,
read by gen_expired_cards.py and gen_expired.py.
"""
import argparse
import hashlib
import json
import os
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "expired_images.json")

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
FOLDER = "images/zee_games/expired"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

CARD_W, CARD_H = 650, 840          # 0.774, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)

# Palette (flat, cohesive: fridge white / cool blue / cream / sick green)
INK = (18, 38, 58)
FRIDGE_BLUE = (43, 108, 176)
PALE_BLUE = (226, 238, 250)
ICE_BLUE = (150, 205, 240)
CREAM = (255, 244, 214)
CREAM_DARK = (238, 200, 96)
MILK = (250, 250, 247)
MILK_SHADE = (220, 224, 228)
SICK_GREEN = (170, 196, 92)
SICK_DARK = (98, 124, 40)
PALE_GREEN = (226, 238, 200)
RED = (214, 68, 60)
WHITE = (255, 255, 255)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def carton(draw, cx, base_y, w, h, body, shade, stripe, label=None, tilt_lines=False):
    """A gable-top milk carton, centred at cx with its bottom at base_y."""
    x0 = cx - w / 2
    x1 = cx + w / 2
    y1 = base_y
    y0 = base_y - h
    gable_h = h * 0.22
    # front body
    draw.rectangle([x0, y0 + gable_h, x1, y1], fill=body, outline=INK, width=6)
    # side shade strip (fake 3D)
    draw.rectangle([x1 - w * 0.18, y0 + gable_h, x1, y1], fill=shade, outline=INK, width=6)
    # gable top
    draw.polygon([(x0, y0 + gable_h), (cx, y0), (x1, y0 + gable_h)], fill=body, outline=INK)
    draw.line([(x0, y0 + gable_h), (cx, y0), (x1, y0 + gable_h)], fill=INK, width=6)
    # spout ridge
    draw.rectangle([cx - w * 0.08, y0 - 8, cx + w * 0.08, y0 + 10], fill=body, outline=INK, width=5)
    # colour stripe band
    band_y0 = y0 + gable_h + h * 0.28
    band_y1 = band_y0 + h * 0.20
    draw.rectangle([x0 + 6, band_y0, x1 - w * 0.18 - 3, band_y1], fill=stripe)
    if label:
        fnt = font(FONT_BLACK, int(h * 0.11))
        text_center(draw, ((x0 + x1 - w * 0.18) / 2, (band_y0 + band_y1) / 2), label, fnt, WHITE)
    if tilt_lines:
        # stink squiggles above the carton
        for dx in (-w * 0.28, 0, w * 0.28):
            pts = []
            for i in range(7):
                yy = y0 - 20 - i * 12
                xx = cx + dx + (10 if i % 2 else -10)
                pts.append((xx, yy))
            draw.line(pts, fill=SICK_DARK, width=7, joint="curve")


def card_frame(bg):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=bg, outline=INK, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=WHITE, width=4)
    return img, d


def badge(d, cx, cy, r, fill, text, fnt, txt=WHITE):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=INK, width=8)
    text_center(d, (cx, cy), text, fnt, txt)


def render_fresh():
    img, d = card_frame(PALE_BLUE)
    text_center(d, (CARD_W / 2, 92), "FRESH", font(FONT_BLACK, 78), INK)
    carton(d, CARD_W / 2, 610, 250, 380, MILK, MILK_SHADE, FRIDGE_BLUE, label="MILK")
    badge(d, CARD_W - 110, 215, 68, FRIDGE_BLUE, "+1", font(FONT_BLACK, 64))
    text_center(d, (CARD_W / 2, 740), "1 point", font(FONT_BOLD, 46), INK)
    return img


def render_double():
    img, d = card_frame(CREAM)
    text_center(d, (CARD_W / 2, 92), "DOUBLE", font(FONT_BLACK, 74), INK)
    carton(d, CARD_W / 2 - 95, 620, 200, 330, MILK, MILK_SHADE, CREAM_DARK, label="MILK")
    carton(d, CARD_W / 2 + 95, 620, 200, 330, MILK, MILK_SHADE, CREAM_DARK, label="MILK")
    badge(d, CARD_W - 110, 215, 68, CREAM_DARK, "+2", font(FONT_BLACK, 64), txt=INK)
    text_center(d, (CARD_W / 2, 740), "2 points", font(FONT_BOLD, 46), INK)
    return img


def snowflake(d, cx, cy, r, fill, width):
    import math
    for k in range(6):
        a = math.pi / 3 * k
        x = cx + r * math.cos(a)
        y = cy + r * math.sin(a)
        d.line([(cx, cy), (x, y)], fill=fill, width=width)
        # little branches
        bx = cx + r * 0.62 * math.cos(a)
        by = cy + r * 0.62 * math.sin(a)
        for s in (-1, 1):
            a2 = a + s * math.pi / 5
            d.line([(bx, by), (bx + r * 0.28 * math.cos(a2), by + r * 0.28 * math.sin(a2))], fill=fill, width=width)


def render_ice():
    img, d = card_frame(ICE_BLUE)
    text_center(d, (CARD_W / 2, 92), "ICE", font(FONT_BLACK, 82), INK)
    # two stacked ice cubes
    for (x, y, s) in ((170, 330, 220), (300, 420, 220)):
        rrect(d, [x, y, x + s, y + s], 28, fill=(222, 244, 255), outline=INK, width=8)
        d.polygon([(x + 20, y + 20), (x + s * 0.45, y + 20), (x + 20, y + s * 0.45)], fill=WHITE)
    snowflake(d, 300, 300, 70, FRIDGE_BLUE, 12)
    text_center(d, (CARD_W / 2, 715), "0 points", font(FONT_BOLD, 44), INK)
    text_center(d, (CARD_W / 2, 770), "cancels one Expired", font(FONT_BOLD, 40), FRIDGE_BLUE)
    return img


def render_expired():
    img, d = card_frame(PALE_GREEN)
    text_center(d, (CARD_W / 2, 92), "EXPIRED", font(FONT_BLACK, 74), SICK_DARK)
    carton(d, CARD_W / 2, 640, 250, 370, SICK_GREEN, (140, 166, 70), SICK_DARK, label="MILK", tilt_lines=True)
    # big red X badge
    cx, cy, r = CARD_W - 110, 215, 68
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=INK, width=8)
    d.line([(cx - 36, cy - 36), (cx + 36, cy + 36)], fill=WHITE, width=18)
    d.line([(cx - 36, cy + 36), (cx + 36, cy - 36)], fill=WHITE, width=18)
    text_center(d, (CARD_W / 2, 760), "spoils your fridge", font(FONT_BOLD, 42), SICK_DARK)
    return img


def render_cardback():
    img = Image.new("RGB", (CARD_W, CARD_H), FRIDGE_BLUE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=FRIDGE_BLUE, outline=INK, width=10)
    # fridge door panels
    rrect(d, [60, 60, CARD_W - 60, 300], 26, fill=(64, 132, 200), outline=INK, width=6)
    rrect(d, [60, 340, CARD_W - 60, CARD_H - 60], 26, fill=(64, 132, 200), outline=INK, width=6)
    # handles
    rrect(d, [CARD_W - 120, 110, CARD_W - 90, 260], 14, fill=MILK, outline=INK, width=5)
    rrect(d, [CARD_W - 120, 390, CARD_W - 90, 620], 14, fill=MILK, outline=INK, width=5)
    text_center(d, (CARD_W / 2 - 20, 520), "?", font(FONT_BLACK, 200), MILK)
    return img


def render_pass():
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=(245, 236, 236), outline=INK, width=10)
    # open palm "stop" symbol: an octagon sign
    cx, cy, r = CARD_W / 2, 360, 200
    import math
    pts = [(cx + r * math.cos(math.pi / 8 + k * math.pi / 4), cy + r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    d.polygon(pts, fill=RED, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=8)
    text_center(d, (cx, cy), "PASS", font(FONT_BLACK, 96), WHITE)
    text_center(d, (CARD_W / 2, 660), "I'm done", font(FONT_BOLD, 50), INK)
    text_center(d, (CARD_W / 2, 725), "for this round", font(FONT_BOLD, 50), INK)
    return img


def render_banner():
    # 7:5 (1680x1200) for the games-page tile, which is object-fit: cover at
    # 1.18:1-1.52:1. The open fridge (square-banner geometry), its door swung
    # open on the left and a counter on the right with a turned carton all sit
    # inside the safe zone x 170..1510, y 90..1110; only the pale wall bleeds.
    # The scene is drawn on a 1080-tall transparent layer and pasted oy down.
    W, H, S = 1680, 1200, 1080
    oy = 60
    hx = 455                   # door hinge = fridge body's left edge
    ox = hx - 150              # the fridge keeps its square-banner geometry, shifted
    img = Image.new("RGB", (W, H), PALE_BLUE)
    layer = Image.new("RGBA", (W, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # open door, hinged on the fridge's left edge, seen at an angle
    door = [(hx, 60), (hx - 265, 125), (hx - 265, S - 125), (hx, S - 60)]
    d.polygon(door, fill=FRIDGE_BLUE)
    d.line(door + [door[0]], fill=INK, width=14, joint="curve")
    inner = [(hx - 36, 118), (hx - 230, 165), (hx - 230, S - 165), (hx - 36, S - 118)]
    d.polygon(inner, fill=(205, 226, 246))
    d.line(inner + [inner[0]], fill=INK, width=8, joint="curve")
    # door bins, each holding a small carton
    for y in (430, 760):
        carton(d, hx - 133, y, 90, 150, MILK, MILK_SHADE, FRIDGE_BLUE if y == 430 else CREAM_DARK, label="MILK")
        d.polygon([(hx - 50, y - 36), (hx - 215, y - 16), (hx - 215, y + 28), (hx - 50, y + 12)],
                  fill=(190, 212, 232), outline=INK, width=5)
    # open fridge body
    rrect(d, [ox + 150, 60, ox + S - 150, S - 60], 60, fill=FRIDGE_BLUE, outline=INK, width=14)
    rrect(d, [ox + 200, 110, ox + S - 200, S - 110], 40, fill=(236, 246, 255), outline=INK, width=10)
    # shelves
    for y in (430, 730):
        d.rectangle([ox + 200, y, ox + S - 200, y + 18], fill=(190, 212, 232), outline=INK, width=4)
    # cartons on shelves
    carton(d, ox + 330, 428, 150, 240, MILK, MILK_SHADE, FRIDGE_BLUE, label="MILK")
    carton(d, ox + 520, 428, 150, 240, MILK, MILK_SHADE, FRIDGE_BLUE, label="MILK")
    carton(d, ox + 720, 428, 150, 240, SICK_GREEN, (140, 166, 70), SICK_DARK, label="MILK", tilt_lines=True)
    carton(d, ox + 360, 728, 150, 240, MILK, MILK_SHADE, CREAM_DARK, label="MILK")
    # ice cubes
    for (x, y, s) in ((500, 600, 110), (590, 645, 85)):
        rrect(d, [ox + x, y, ox + x + s, y + s], 18, fill=(222, 244, 255), outline=INK, width=6)
    carton(d, ox + 790, 728, 150, 240, MILK, MILK_SHADE, FRIDGE_BLUE, label="MILK")
    # bottom drawer
    rrect(d, [ox + 200, 780, ox + S - 200, S - 110], 30, fill=(205, 226, 246), outline=INK, width=8)
    rrect(d, [ox + 470, 850, ox + S - 470, 880], 12, fill=MILK, outline=INK, width=4)
    # kitchen counter on the right, a turned carton left out on it
    cx0, cx1 = ox + S - 130, 1490
    rrect(d, [cx0 + 18, 760, cx1 - 18, S - 60], 24, fill=(205, 226, 246), outline=INK, width=8)
    rrect(d, [cx0, 730, cx1, 772], 14, fill=MILK, outline=INK, width=8)
    rrect(d, [(cx0 + cx1) / 2 - 50, 830, (cx0 + cx1) / 2 + 50, 856], 10, fill=MILK, outline=INK, width=4)
    carton(d, (cx0 + cx1) / 2, 730, 150, 240, SICK_GREEN, (140, 166, 70), SICK_DARK, label="MILK", tilt_lines=True)
    img.paste(layer, (0, oy), layer)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), (222, 234, 244))
    d = ImageDraw.Draw(img)
    # soft kitchen tiles
    tile = 100
    for y in range(0, H, tile):
        for x in range(0, W, tile):
            shade = (214, 228, 240) if ((x // tile + y // tile) % 2 == 0) else (222, 234, 244)
            d.rectangle([x, y, x + tile - 4, y + tile - 4], fill=shade)
    return img


def render_shelf():
    W, H = 1200, 600
    img = Image.new("RGB", (W, H), (236, 246, 255))
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = (int(236 - 20 * t), int(246 - 18 * t), int(255 - 10 * t))
        d.line([(0, i), (W, i)], fill=c)
    d.rectangle([0, H - 40, W, H - 24], fill=(190, 212, 232))
    return img


RENDERS = {
    "fresh": render_fresh,
    "double": render_double,
    "ice": render_ice,
    "expired": render_expired,
    "cardback": render_cardback,
    "pass_icon": render_pass,
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "shelf": render_shelf,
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
    res = json.loads(urllib.request.urlopen(req, timeout=120).read())
    return res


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
        # stamp a rendered-at chunk so re-uploads always change bytes (cache purge)
        from PIL import PngImagePlugin
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))
        img.save(path, pnginfo=meta)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = res["secure_url"]
            import re
            url = re.sub(r"/v\d+/", "/", url)
            urls[alias] = url
            print("  uploaded", url)
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
