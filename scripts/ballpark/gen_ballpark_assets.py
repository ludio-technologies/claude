#!/usr/bin/env python3
"""Generate and upload Ballpark's art: banner (1680x1200, 7:5), wallpaper (1920x1080)
and the two vote-button arrows (SVG, black paths like icons/like.svg so the
widget can tint them).

All flat colour, drawn here with Pillow — no third-party imagery. Uploaded to
Cloudinary under images/zee_games/ballpark/ with the signed upload + invalidate
(see memory ludio-cloudinary-assets). Writes scripts/ballpark/ballpark_assets.json
(alias -> version-less url) which gen_ballpark.py reads.

  /usr/bin/python3 scripts/ballpark/gen_ballpark_assets.py           # generate + upload
  /usr/bin/python3 scripts/ballpark/gen_ballpark_assets.py --local   # write files only

(/usr/bin/python3 is the interpreter with Pillow on this machine.)
"""
import argparse
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "ballpark_art")
OUT_JSON = os.path.join(HERE, "ballpark_assets.json")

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
FOLDER = "images/zee_games/ballpark"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

NAVY = (23, 63, 95)          # #173F5F
NAVY_DEEP = (14, 40, 62)
GOLD = (246, 213, 92)        # #F6D55C
WHITE = (250, 250, 247)
GREEN = (61, 174, 108)
RED = (222, 84, 84)
INK = (30, 40, 52)
GREY = (120, 132, 145)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def card(draw, box, number, label, number_fill, dashed=False):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=36, fill=WHITE, outline=GOLD, width=8)
    centered(draw, ((x0 + x1) / 2, y0 + 70), number, font("Arial Black.ttf", 120), number_fill)
    # label, wrapped to two lines by hand
    f = font("Arial Bold.ttf", 40)
    words, lines, cur = label.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) > (x1 - x0) - 60 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    lines.append(cur)
    for i, ln in enumerate(lines[:3]):
        centered(draw, ((x0 + x1) / 2, y0 + 240 + i * 48), ln, f, INK)


def arrow(draw, cx, cy, up, fill, size=70):
    s = size
    if up:
        pts = [(cx, cy - s), (cx + s, cy), (cx + s * 0.45, cy), (cx + s * 0.45, cy + s),
               (cx - s * 0.45, cy + s), (cx - s * 0.45, cy), (cx - s, cy)]
    else:
        pts = [(cx, cy + s), (cx + s, cy), (cx + s * 0.45, cy), (cx + s * 0.45, cy - s),
               (cx - s * 0.45, cy - s), (cx - s * 0.45, cy), (cx - s, cy)]
    draw.polygon(pts, fill=fill)


def banner():
    # 7:5 (1680x1200) for the games-page tile, which is object-fit: cover at
    # 1.18:1-1.52:1. Everything that matters (and the gold frame) sits inside the
    # safe zone x 170..1510, y 90..1110; only the grid background bleeds.
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    # faint scoreboard grid
    for y in range(0, H, 54):
        d.line([(0, y), (W, y)], fill=(29, 72, 106), width=1)
    d.rounded_rectangle((185, 100, W - 185, H - 100), radius=48, outline=GOLD, width=10)

    centered(d, (W / 2, 105), "BALLPARK", font("Arial Black.ttf", 195), GOLD)
    centered(d, (W / 2, 370), "Bigger or smaller?", font("Arial Bold.ttf", 72), WHITE)

    card(d, (240, 555, 600, 975), "88", "Keys on a piano", INK)
    card(d, (1080, 555, 1440, 975), "?", "Bones in the human body", GREY)

    arrow(d, 712, 765, True, GREEN, size=74)
    arrow(d, 968, 765, False, RED, size=74)
    centered(d, (W / 2, 731), "vs", font("Arial Bold.ttf", 56), GOLD)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), NAVY_DEEP)
    d = ImageDraw.Draw(im)
    # vertical gradient, deep at the bottom
    for y in range(H):
        t = y / H
        c = tuple(int(NAVY[i] * (1 - t) + NAVY_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # very faint scoreboard grid + a few large ghost chevrons
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(26, 66, 99), width=1)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(26, 66, 99), width=1)
    ghost = (32, 78, 114)
    for cx, cy, up in ((260, 300, True), (1660, 780, False), (1500, 220, True), (420, 860, False)):
        arrow(d, cx, cy, up, ghost, size=150)
    return im


def arrow_svg(up):
    # 58x58 viewBox like the stock icons; black path, no fill attribute.
    if up:
        pts = "29,4 54,30 40,30 40,54 18,54 18,30 4,30"
    else:
        pts = "29,54 54,28 40,28 40,4 18,4 18,28 4,28"
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<svg version="1.1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 58 58">\n'
            '<polygon points="%s"/>\n</svg>\n' % pts)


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    b = io.BytesIO()
    banner().save(b, "PNG", optimize=True)
    files["banner"] = ("banner.png", b.getvalue(), "image/png")
    b = io.BytesIO()
    wallpaper().save(b, "JPEG", quality=88)
    files["wallpaper"] = ("wallpaper.jpg", b.getvalue(), "image/jpeg")
    files["arrow_up"] = ("arrow_up.svg", arrow_svg(True).encode(), "image/svg+xml")
    files["arrow_down"] = ("arrow_down.svg", arrow_svg(False).encode(), "image/svg+xml")

    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-14s %7d B" % (fname, len(data)))
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, (fname, data, ctype) in files.items():
        res = upload(data, alias, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, alias, ext)      # version-less
        live = fetch(res["secure_url"])                        # versioned = true origin bytes
        out[alias] = {"url": url, "bytes": len(data), "sha1": hashlib.sha1(live).hexdigest()[:12],
                      "secure_url": res["secure_url"]}
        print("%-10s -> %s  (%s, %d B live)" % (alias, url, res.get("format"), len(live)))
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
