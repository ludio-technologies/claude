#!/usr/bin/env python3
"""Generate and upload Big Catch's art: banner (1080x1080), wallpaper
(1920x1080), the card back and the 13 card faces (600x960): -10, -5, 0, 1, 2,
3, 4, 5, 10, 15, 20, the Mystery Crate ("?") and The One That Got Away ("x0").

All flat colour, drawn here with Pillow - no third-party imagery. Uploaded to
Cloudinary under images/zee_games/big_catch/ with the signed upload +
invalidate (memory ludio-cloudinary-assets). Writes
scripts/big_catch/big_catch_assets.json (alias -> version-less url) which
gen_big_catch_cards.py and gen_big_catch.py read.

  /usr/bin/python3 scripts/big_catch/gen_big_catch_assets.py           # generate + upload
  /usr/bin/python3 scripts/big_catch/gen_big_catch_assets.py --local   # write files only

(/usr/bin/python3 is the interpreter with Pillow on this machine.)
"""
import argparse
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.request
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
except ImportError:
    sys.exit("Pillow missing - run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "bc_art")
OUT_JSON = os.path.join(HERE, "big_catch_assets.json")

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


KEY, SECRET = _cloudinary_creds()
FOLDER = "images/zee_games/big_catch"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# palette (visualSettings: deep sea background, cream text, brass border)
SEA = (12, 54, 82)            # #0C3652
SEA_DEEP = (6, 30, 48)
SEA_LIGHT = (28, 96, 132)
FOAM = (214, 236, 244)
CREAM = (248, 241, 225)       # #F8F1E1
BRASS = (222, 170, 72)        # #DEAA48
HULL = (58, 38, 28)
HULL_LIGHT = (110, 70, 48)
CHALK = (250, 250, 245)
RED = (196, 60, 52)
GREEN = (72, 160, 110)
INK = (18, 24, 30)
NET = (150, 120, 70)

FONT_DIR = "/System/Library/Fonts/Supplemental"

# card faces: alias -> (label, kind)
FACES = [
    ("c_m10", "-10", "neg"), ("c_m5", "-5", "neg"), ("c_0", "0", "num"),
    ("c_1", "1", "num"), ("c_2", "2", "num"), ("c_3", "3", "num"), ("c_4", "4", "num"),
    ("c_5", "5", "num"), ("c_10", "10", "num"), ("c_15", "15", "num"), ("c_20", "20", "num"),
    ("c_q", "?", "q"), ("c_max0", "x0", "max0"),
]


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def vgradient(im, top, bottom):
    W, H = im.size
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / max(H - 1, 1)
        c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)


def waves(draw, W, y0, rows, color, amp=14, step=90, width=6):
    """Rows of gentle arcs - a calm sea."""
    for r in range(rows):
        y = y0 + r * (amp * 3)
        off = (step // 2) * (r % 2)
        for x in range(-step + off, W + step, step):
            draw.arc((x, y - amp, x + step, y + amp), 180, 360, fill=color, width=width)


def fish(draw, cx, cy, size, body, eye=INK, flip=False):
    """A flat side-on fish: ellipse body, triangle tail, dot eye."""
    s = size
    sign = -1 if flip else 1
    draw.ellipse((cx - s, cy - s * 0.5, cx + s, cy + s * 0.5), fill=body)
    tx = cx - sign * s * 0.85
    draw.polygon([(tx, cy), (tx - sign * s * 0.6, cy - s * 0.45), (tx - sign * s * 0.6, cy + s * 0.45)], fill=body)
    ex = cx + sign * s * 0.5
    draw.ellipse((ex - s * 0.1, cy - s * 0.18, ex + s * 0.1, cy + s * 0.02), fill=eye)


def boat(draw, cx, cy, w, hull=HULL, sail=CREAM, mast=HULL_LIGHT, chalk=None):
    """A little fishing boat: hull trapezoid, mast, sail, chalked number on the hull."""
    h = w * 0.28
    draw.polygon([(cx - w / 2, cy), (cx + w / 2, cy), (cx + w * 0.38, cy + h), (cx - w * 0.38, cy + h)], fill=hull)
    draw.line([(cx - w / 2, cy), (cx + w / 2, cy)], fill=HULL_LIGHT, width=int(w * 0.03))
    draw.rectangle((cx - w * 0.02, cy - w * 0.62, cx + w * 0.02, cy), fill=mast)
    draw.polygon([(cx + w * 0.03, cy - w * 0.6), (cx + w * 0.36, cy - w * 0.08), (cx + w * 0.03, cy - w * 0.08)], fill=sail)
    draw.polygon([(cx - w * 0.03, cy - w * 0.5), (cx - w * 0.26, cy - w * 0.08), (cx - w * 0.03, cy - w * 0.08)], fill=sail)
    if chalk is not None:
        f = font("Arial Bold.ttf", int(h * 0.82))
        centered(draw, (cx, cy + h * 0.04), chalk, f, CHALK)


def anchor(draw, cx, cy, s, color, width):
    draw.ellipse((cx - s * 0.12, cy - s * 0.62, cx + s * 0.12, cy - s * 0.38), outline=color, width=width)
    draw.line([(cx, cy - s * 0.38), (cx, cy + s * 0.45)], fill=color, width=width)
    draw.line([(cx - s * 0.3, cy - s * 0.15), (cx + s * 0.3, cy - s * 0.15)], fill=color, width=width)
    draw.arc((cx - s * 0.5, cy - s * 0.2, cx + s * 0.5, cy + s * 0.6), 20, 160, fill=color, width=width)


def crate(draw, cx, cy, s, wood=NET, dark=HULL):
    draw.rounded_rectangle((cx - s, cy - s, cx + s, cy + s), radius=int(s * 0.1), fill=wood, outline=dark, width=int(s * 0.08))
    draw.line([(cx - s, cy - s), (cx + s, cy + s)], fill=dark, width=int(s * 0.07))
    draw.line([(cx - s, cy + s), (cx + s, cy - s)], fill=dark, width=int(s * 0.07))
    draw.line([(cx - s, cy), (cx + s, cy)], fill=dark, width=int(s * 0.05))


# ------------------------------------------------------------------ pieces
def banner():
    W = H = 1080
    im = Image.new("RGB", (W, H), SEA)
    vgradient(im, SEA_LIGHT, SEA_DEEP)
    d = ImageDraw.Draw(im)
    # sky band
    d.rectangle((0, 0, W, 540), fill=(232, 226, 205))
    d.rectangle((0, 505, W, 540), fill=(200, 210, 200))
    centered(d, (W / 2, 40), "BIG", font("Arial Black.ttf", 150), SEA)
    centered(d, (W / 2, 178), "CATCH", font("Arial Black.ttf", 150), BRASS)
    waves(d, W, 590, 8, (46, 122, 158), amp=16, step=110, width=7)
    # three boats on the horizon, each with a chalked catch - the middle one unknown
    boat(d, 240, 540, 250, chalk="15")
    boat(d, 540, 548, 290, chalk="?")
    boat(d, 840, 540, 250, chalk="-5")
    d.rounded_rectangle((28, 28, W - 28, H - 28), radius=48, outline=BRASS, width=10)
    for k, (x, y, s) in enumerate([(200, 760, 60), (520, 820, 80), (850, 770, 55), (380, 900, 45), (700, 930, 50)]):
        fish(d, x, y, s, BRASS if k % 2 else FOAM, flip=(k % 2 == 1))
    centered(d, (W / 2, 985), "Everyone sees your catch. Except you.", font("Arial Bold.ttf", 40), CREAM)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), SEA_DEEP)
    vgradient(im, SEA, SEA_DEEP)
    d = ImageDraw.Draw(im)
    waves(d, W, 120, 12, (22, 74, 106), amp=18, step=160, width=5)
    # a few faint fish low on the screen, out of the way of the video boxes
    for k, (x, y, s) in enumerate([(220, 960, 40), (700, 1000, 34), (1250, 970, 44), (1700, 1010, 36)]):
        fish(d, x, y, s, (30, 92, 126), eye=(20, 60, 84), flip=(k % 2 == 1))
    return im


def card_frame(kind):
    W, H = 742, 960
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    top = {"neg": (120, 40, 36), "num": SEA_LIGHT, "q": (96, 72, 40), "max0": (40, 96, 92)}[kind]
    bot = {"neg": (70, 20, 20), "num": SEA_DEEP, "q": (56, 40, 20), "max0": (14, 52, 50)}[kind]
    inner = Image.new("RGB", (W - 40, H - 40), top)
    vgradient(inner, top, bot)
    im.paste(inner, (20, 20))
    d.rounded_rectangle((8, 8, W - 8, H - 8), radius=44, outline=BRASS, width=14)
    waves(d, W, 700, 4, tuple(min(255, c + 24) for c in bot), amp=12, step=100, width=5)
    return im, d


def face_number(label, kind):
    im, d = card_frame(kind)
    W, H = im.size
    # a chalkboard-style float with the number
    d.ellipse((90, 170, W - 90, 590), fill=CREAM, outline=BRASS, width=10)
    f = font("Arial Black.ttf", 250 if len(label) < 3 else 200)
    centered(d, (W / 2, 250 if len(label) < 3 else 290), label, f, RED if kind == "neg" else SEA)
    n = int(label)
    caption = "fish" if n not in (-10, -5) else ("capsized" if n == -10 else "hole in the net")
    if n == 0:
        caption = "empty net"
    centered(d, (W / 2, 640), caption.upper(), font("Arial Bold.ttf", 44), CREAM)
    # little fish row for small positives
    if 0 < n <= 5:
        for k in range(n):
            fish(d, 120 + k * (360 / max(n - 1, 1)) if n > 1 else W / 2, 820, 26, BRASS)
    elif n >= 10:
        for k in range(3):
            fish(d, 180 + k * 120, 820, 30, BRASS)
    elif n < 0:
        d.line([(150, 790), (450, 850)], fill=RED, width=12)
        d.line([(150, 850), (450, 790)], fill=RED, width=12)
    return im


def face_question():
    im, d = card_frame("q")
    W, H = im.size
    crate(d, W / 2, 380, 170)
    centered(d, (W / 2, 245), "?", font("Arial Black.ttf", 230), CREAM)
    centered(d, (W / 2, 620), "MYSTERY CRATE", font("Arial Bold.ttf", 46), CREAM)
    centered(d, (W / 2, 690), "draws a new card at the reveal", font("Arial.ttf", 30), FOAM)
    return im


def face_max0():
    im, d = card_frame("max0")
    W, H = im.size
    # a splash and a fish tail leaving the frame
    d.ellipse((120, 300, 480, 560), fill=SEA_LIGHT)
    for k in range(7):
        a = math.radians(200 + k * 20)
        d.line([(300, 430), (300 + 220 * math.cos(a), 430 + 220 * math.sin(a))], fill=FOAM, width=10)
    d.polygon([(300, 440), (420, 300), (470, 380)], fill=BRASS)
    d.polygon([(300, 440), (470, 380), (380, 480)], fill=BRASS)
    centered(d, (W / 2, 120), "x0", font("Arial Black.ttf", 150), CREAM)
    centered(d, (W / 2, 610), "THE ONE THAT", font("Arial Bold.ttf", 46), CREAM)
    centered(d, (W / 2, 665), "GOT AWAY", font("Arial Bold.ttf", 46), CREAM)
    centered(d, (W / 2, 730), "the biggest catch counts 0", font("Arial.ttf", 30), FOAM)
    return im


def cardback():
    W, H = 742, 960
    im = Image.new("RGB", (W, H), HULL)
    d = ImageDraw.Draw(im)
    inner = Image.new("RGB", (W - 40, H - 40), HULL)
    vgradient(inner, HULL_LIGHT, HULL)
    im.paste(inner, (20, 20))
    # plank lines
    for y in range(60, H - 40, 110):
        d.line([(30, y), (W - 30, y)], fill=(40, 26, 18), width=4)
    d.rounded_rectangle((8, 8, W - 8, H - 8), radius=44, outline=BRASS, width=14)
    anchor(d, W / 2, 400, 260, CHALK, 22)
    centered(d, (W / 2, 660), "BIG CATCH", font("Arial Black.ttf", 70), CHALK)
    centered(d, (W / 2, 750), "no peeking", font("Arial.ttf", 34), (220, 200, 170))
    return im


# -------------------------------------------------------------------- upload
def sign(params):
    src = "&".join("%s=%s" % (k, params[k]) for k in sorted(params)) + SECRET
    return hashlib.sha1(src.encode()).hexdigest()


def upload(data, public_id, filename, content_type):
    ts = str(int(time.time()))
    params = {"folder": FOLDER, "invalidate": "true", "overwrite": "true",
              "public_id": public_id, "timestamp": ts}
    fields = dict(params)
    fields["signature"] = sign(params)
    fields["api_key"] = KEY
    boundary = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        body += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n'
                 % (boundary, k, v)).encode()
    body += ('--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\n'
             "Content-Type: %s\r\n\r\n" % (boundary, filename, content_type)).encode()
    body += data + b"\r\n" + ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/image/upload" % CLOUD,
                                 data=body, method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def png_bytes(im):
    # a `rendered` tEXt chunk makes every run byte-distinct, so a re-upload
    # with invalidate=true really purges the edge (ludio-cloudinary-assets.md)
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(int(time.time())))
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def jpg_bytes(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88, comment=str(int(time.time())).encode())
    return b.getvalue()


def contact_sheet(files):
    """Always look at what you generated: one sheet with every asset."""
    thumbs = []
    for alias, (fname, data, _) in files.items():
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((300, 300))
        thumbs.append((alias, im))
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 320, rows * 340), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    f = font("Arial.ttf", 20)
    for i, (alias, im) in enumerate(thumbs):
        x, y = (i % cols) * 320 + 10, (i // cols) * 340 + 10
        sheet.paste(im, (x, y))
        d.text((x, y + 305), alias, font=f, fill=(230, 230, 230))
    sheet.save(os.path.join(ART, "contact_sheet.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {
        "banner": ("banner.png", png_bytes(banner()), "image/png"),
        "wallpaper": ("wallpaper.jpg", jpg_bytes(wallpaper()), "image/jpeg"),
        "cardback": ("cardback.png", png_bytes(cardback()), "image/png"),
    }
    for alias, label, kind in FACES:
        if kind == "q":
            im = face_question()
        elif kind == "max0":
            im = face_max0()
        else:
            im = face_number(label, kind)
        files[alias] = (alias + ".png", png_bytes(im), "image/png")
    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-14s %7d B" % (fname, len(data)))
    contact_sheet(files)
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, (fname, data, ctype) in files.items():
        res = upload(data, alias, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, alias, ext)      # version-less
        live = fetch(res["secure_url"])                        # versioned = true origin bytes
        plain = fetch(url)
        out[alias] = {"url": url, "bytes": len(data),
                      "sha1_local": hashlib.sha1(data).hexdigest()[:12],
                      "sha1_versioned": hashlib.sha1(live).hexdigest()[:12],
                      "sha1_versionless": hashlib.sha1(plain).hexdigest()[:12],
                      "secure_url": res["secure_url"]}
        print("%-10s -> %s  (%s, %d B live, versionless %s)" % (
            alias, url, res.get("format"), len(live),
            "MATCH" if hashlib.sha1(plain).hexdigest() == hashlib.sha1(live).hexdigest() else "STALE"))
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
