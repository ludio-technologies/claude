#!/usr/bin/env python3
"""Render and upload the Odometer image assets: 54 card faces (digits 1-9 in
six colours), banner, wallpaper, cardback. Flat-colour Pillow art, no
third-party IP — the theme is a car's odometer: every card is a digit wheel.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/odometer/gen_odometer_images.py --local   # render only
  /usr/bin/python3 scripts/odometer/gen_odometer_images.py           # render + upload
  /usr/bin/python3 scripts/odometer/gen_odometer_images.py --only banner,cardback

Writes scripts/odometer/odometer_images.json — alias -> version-less
Cloudinary URL, read by gen_odometer_cards.py and gen_odometer.py.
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
OUT_JSON = os.path.join(HERE, "odometer_images.json")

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
FOLDER = "images/zee_games/odometer"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# The six paint jobs. Mirrored in gen_odometer_cards.py (order = colour index).
COLOURS = [
    ("red",    (216, 49, 47),   (250, 222, 220)),
    ("blue",   (47, 111, 216),  (218, 230, 250)),
    ("green",  (46, 158, 91),   (216, 240, 224)),
    ("yellow", (226, 176, 26),  (250, 240, 208)),
    ("purple", (125, 79, 201),  (232, 222, 248)),
    ("orange", (236, 118, 30),  (252, 228, 208)),
]
COLOUR_BY_NAME = {n: (c, t) for n, c, t in COLOURS}

CHARCOAL = (34, 38, 46)
CHARCOAL_LIGHT = (58, 64, 76)
CREAM = (247, 243, 232)
CREAM_DARK = (214, 206, 186)
AMBER = (217, 119, 42)
WHITE = (255, 255, 255)
ROAD = (238, 236, 230)


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def darken(c, f=0.72):
    return tuple(int(v * f) for v in c)


def wheel(draw, box, digit, size, ink=CREAM, body=CHARCOAL, edge=CHARCOAL_LIGHT):
    """One odometer digit wheel: a dark rounded window, a hairline above and
    below (the neighbouring digits peeking in), and the digit itself."""
    x0, y0, x1, y1 = box
    r = int((x1 - x0) * 0.14)
    draw.rounded_rectangle(box, radius=r, fill=body, outline=edge, width=max(3, r // 5))
    inset = int((x1 - x0) * 0.09)
    # the 'axle' shading: two thin bands at the top and bottom of the window
    draw.rectangle([x0 + inset, y0 + inset, x1 - inset, y0 + inset * 1.6], fill=edge)
    draw.rectangle([x0 + inset, y1 - inset * 1.6, x1 - inset, y1 - inset], fill=edge)
    text_center(draw, ((x0 + x1) / 2, (y0 + y1) / 2 + size * 0.02), str(digit), font(size), ink)


def render_card(num, colour, size=(580, 750)):  # 0.773, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)
    # Kept simple (Ankit 2026-10-01): the whole card in its colour, the digit ONCE
    # (in the centred odometer wheel), the colour name ONCE. No corner indices.
    W, H = size
    main, _ = COLOUR_BY_NAME[colour]
    img = Image.new("RGB", (W, H), main)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([22, 22, W - 22, H - 22], radius=34, outline=WHITE, width=8)
    wheel(d, (W / 2 - 150, 150, W / 2 + 150, 510), num, 250)
    text_center(d, (W / 2, H - 125), colour.upper(), font(64), CHARCOAL if colour == "yellow" else WHITE)
    return img


def render_banner():
    """1680x1200 (7:5) for the games page's tile, which is object-fit: cover at ~1.18:1 to ~1.52:1.
    Everything that matters sits in the safe zone x 170..1510, y 90..1110; the background bleeds.
    The square banner's layout scaled up: the bezel on top, trip-meter dots, three cards fanned below."""
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for r, c in ((570, (240, 234, 218)), (460, (234, 226, 206))):
        d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=c)
    # dashboard bezel: the square banner's 840x360 bezel at scale k
    k = 1.3
    bx, by = W / 2 - 420 * k, 120

    def s(v):
        return int(round(v * k))

    d.rounded_rectangle([bx, by, bx + s(840), by + s(360)], radius=s(60), fill=CHARCOAL, outline=AMBER, width=s(14))
    d.rounded_rectangle([bx + s(30), by + s(30), bx + s(810), by + s(330)], radius=s(44), fill=(44, 48, 58))
    # three wheels reading 9 4 2 — the rulebook's own example value
    for i, digit in enumerate((9, 4, 2)):
        x0 = bx + s(80 + i * 240)
        wheel(d, (x0, by + s(60), x0 + s(200), by + s(300)), digit, s(190), ink=CREAM, body=(24, 26, 32), edge=(80, 86, 98))
    # trip-meter dots
    for i in range(5):
        cx = W / 2 + (i - 2) * 100
        cy = by + s(360) + 60
        d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=AMBER if i < 3 else CREAM_DARK)
    # three cards fanned in front: the 9, 4 and 2 of one colour
    for (num, colour), (cx, cy, ang) in zip(((2, "blue"), (4, "blue"), (9, "blue")),
                                             ((W / 2 - 250, 880, 16), (W / 2, 895, 0), (W / 2 + 250, 880, -16))):
        card = render_card(num, colour).convert("RGBA").resize((250, 323), Image.LANCZOS)
        card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
        img.paste(card, (int(cx - card.width / 2), int(cy - card.height / 2)), card)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), ROAD)
    d = ImageDraw.Draw(img)
    # faint lane dashes sweeping across, like a road seen from above
    for row, y in enumerate(range(60, H, 110)):
        off = (row % 2) * 70
        for x in range(-60 + off, W + 140, 140):
            d.rounded_rectangle([x, y, x + 76, y + 14], radius=7, fill=(228, 225, 216))
    # a few soft tyre-track circles
    for (cx, cy, r) in ((260, 200, 150), (1350, 250, 190), (820, 700, 170), (1500, 780, 120)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(230, 227, 219), width=18)
    return img


def render_cardback():
    W, H = 580, 750
    img = Image.new("RGB", (W, H), CHARCOAL)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([22, 22, W - 22, H - 22], radius=40, outline=AMBER, width=10)
    d.rounded_rectangle([46, 46, W - 46, H - 46], radius=30, outline=CHARCOAL_LIGHT, width=4)
    # a little three-wheel odometer reading 0 0 0
    for i in range(3):
        x0 = 95 + i * 110
        wheel(d, (x0, 300, x0 + 90, 430), 0, 84, ink=CREAM, body=(24, 26, 32), edge=(80, 86, 98))
    text_center(d, (W / 2, 500), "ODOMETER", font(46), AMBER)
    for (x, y) in ((92, 96), (W - 92, H - 96)):
        d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=AMBER)
        d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=CHARCOAL)
    return img


RENDERS = {"banner": render_banner, "wallpaper": render_wallpaper, "cardback": render_cardback}
for _c, _, _ in COLOURS:
    for _n in range(1, 10):
        RENDERS[f"o_{_n}_{_c}"] = (lambda nn, cc: (lambda: render_card(nn, cc)))(_n, _c)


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
    tw, th = 160, 240
    cols = 9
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
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            local_sha = hashlib.sha1(open(path, "rb").read()).hexdigest()
            live_sha = sha1_of_url(url)
            ok = local_sha == live_sha
            if not ok:
                mismatches.append(alias)
            print("uploaded", url, "| bytes match:", ok)
        else:
            print("rendered", path, img.size)
    contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, "| sha mismatches:", mismatches or "none")


if __name__ == "__main__":
    main()
