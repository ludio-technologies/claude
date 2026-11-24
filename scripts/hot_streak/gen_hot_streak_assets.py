#!/usr/bin/env python3
"""Generate and upload Hot Streak's art (all Pillow, flat colour, nothing copied):

  banner.png        1680x1200  storefront (7:5 tile, safe zone) + welcome notification
  wallpaper.jpg     1920x1080  call background
  table.jpg         1600x900   central widget background (felt)
  cardback_red.png   484x680   red row cardback  (same 242x340 ratio as classic_cards)
  cardback_blue.png  484x680   blue row cardback
  arrow_up.svg / arrow_down.svg / freeze.svg   vote-button icons (black paths, tintable)

Uploaded to Cloudinary under images/zee_games/hot_streak/ with the signed
upload + invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/hot_streak/hot_streak_assets.json (alias -> version-less url, sha1 of
the live bytes) which gen_hot_streak.py reads.

  /usr/bin/python3 scripts/hot_streak/gen_hot_streak_assets.py           # generate + upload
  /usr/bin/python3 scripts/hot_streak/gen_hot_streak_assets.py --local   # write files only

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
ART = os.path.join(HERE, "hot_streak_art")
OUT_JSON = os.path.join(HERE, "hot_streak_assets.json")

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
FOLDER = "images/zee_games/hot_streak"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

INK = (27, 27, 47)            # #1B1B2F  deep night
INK_DEEP = (16, 16, 30)
ORANGE = (255, 107, 53)       # #FF6B35  hot
GOLD = (255, 193, 69)         # #FFC145
CREAM = (250, 246, 236)
RED = (216, 50, 50)           # #D83232  team red
RED_DEEP = (150, 30, 30)
BLUE = (78, 193, 208)         # #4EC1D0  team blue
BLUE_DEEP = (30, 110, 125)
FELT = (24, 84, 62)
FELT_DEEP = (14, 56, 40)
WHITE = (255, 255, 255)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def flame(draw, cx, base_y, h, fill_outer, fill_inner):
    """A simple two-tone flame: outer teardrop + inner teardrop."""
    def tear(cx, by, h, w, fill):
        pts = []
        for i in range(0, 181, 6):          # bottom half circle
            a = math.radians(i)
            pts.append((cx + w * math.cos(a), by - w * 0.55 + w * 0.55 * math.sin(a)))
        pts.append((cx, by - h))             # tip
        draw.polygon(pts, fill=fill)
    tear(cx, base_y, h, h * 0.42, fill_outer)
    tear(cx, base_y, h * 0.55, h * 0.24, fill_inner)


def mini_card(draw, box, text, fill_text, back=None):
    x0, y0, x1, y1 = box
    if back is None:
        draw.rounded_rectangle(box, radius=18, fill=CREAM, outline=INK_DEEP, width=4)
        f = font("Arial Black.ttf", int((y1 - y0) * 0.42))
        centered(draw, ((x0 + x1) / 2, y0 + (y1 - y0) * 0.22), text, f, fill_text)
    else:
        draw.rounded_rectangle(box, radius=18, fill=back, outline=CREAM, width=4)
        draw.rounded_rectangle((x0 + 14, y0 + 14, x1 - 14, y1 - 14), radius=10, outline=CREAM, width=3)


def banner():
    """7:5, 1680x1200. The games-page tile is object-fit: cover at 1.18:1 to 1.52:1, so everything that
    matters (the orange frame included) sits inside the safe zone x 170..1510, y 90..1110; only the
    gradient bleeds to the edges. Flame on top, title, tagline, a row of seven cards, the two calls."""
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(INK[i] * (1 - t) + INK_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    d.rounded_rectangle((170, 90, 1510, 1110), radius=56, outline=ORANGE, width=10)

    flame(d, W / 2, 352, 222, ORANGE, GOLD)
    tf = font("Arial Black.ttf", 164)
    l, t, r, b = d.textbbox((0, 0), "HOT STREAK", font=tf)
    centered(d, (W / 2, 382 - t), "HOT STREAK", tf, GOLD)       # cap top at y=382
    centered(d, (W / 2, 560), "Higher or lower?", font("Arial Bold.ttf", 66), CREAM)

    # a row of seven: three revealed, four face down (red row)
    cw, ch, gap, y0 = 144, 204, 22, 680
    x = (W - (7 * cw + 6 * gap)) / 2
    faces = ["7", "J", "3"]
    for i in range(7):
        box = (x, y0, x + cw, y0 + ch)
        if i < 3:
            mini_card(d, box, faces[i], RED if i != 1 else INK_DEEP)
        else:
            mini_card(d, box, "", None, back=RED_DEEP)
        x += cw + gap
    # arrows under the row
    centered(d, (W / 2, 948), "▲ HIGHER        ▼ LOWER", font("Arial Bold.ttf", 56), ORANGE)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), INK_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(INK[i] * (1 - t) + INK_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    ghost = (40, 38, 66)
    # faint card-suit-free diamonds pattern (just rotated squares) and two ghost flames
    for x in range(-60, W + 60, 120):
        for y in range(-60, H + 60, 120):
            d.polygon([(x, y - 26), (x + 26, y), (x, y + 26), (x - 26, y)], outline=ghost)
    flame(d, 240, 900, 420, (52, 40, 60), (62, 48, 70))
    flame(d, 1700, 960, 520, (52, 40, 60), (62, 48, 70))
    return im


def table():
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), FELT)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = abs(y - H / 2) / (H / 2)
        c = tuple(int(FELT[i] * (1 - t * 0.6) + FELT_DEEP[i] * t * 0.6) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # subtle divider between the two rows
    d.line([(60, H / 2), (W - 60, H / 2)], fill=(40, 110, 84), width=3)
    d.rounded_rectangle((16, 16, W - 16, H - 16), radius=40, outline=(60, 140, 108), width=6)
    return im


def cardback(main, deep):
    W, H = 484, 680
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=34, fill=main, outline=CREAM, width=8)
    d.rounded_rectangle((28, 28, W - 29, H - 29), radius=22, outline=CREAM, width=5)
    # lattice
    for x in range(40, W - 40, 44):
        d.line([(x, 40), (x + 200, H - 40)], fill=deep, width=3)
        d.line([(x, H - 40), (x + 200, 40)], fill=deep, width=3)
    im2 = im.crop((0, 0, W, H))
    d = ImageDraw.Draw(im2)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=34, outline=CREAM, width=8)
    d.rounded_rectangle((28, 28, W - 29, H - 29), radius=22, outline=CREAM, width=5)
    # centre medallion with a flame
    d.ellipse((W / 2 - 110, H / 2 - 110, W / 2 + 110, H / 2 + 110), fill=main, outline=CREAM, width=6)
    flame(d, W / 2, H / 2 + 80, 150, GOLD, ORANGE)
    return im2


def svg(body):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<svg version="1.1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 58 58">\n'
            '%s\n</svg>\n' % body)


def arrow_svg(up):
    pts = "29,4 54,30 40,30 40,54 18,54 18,30 4,30" if up else "29,54 54,28 40,28 40,4 18,4 18,28 4,28"
    return svg('<polygon points="%s"/>' % pts)


def freeze_svg():
    # six-armed snowflake made of thick lines + small ticks
    parts = []
    for k in range(3):
        a = math.radians(k * 60)
        x1, y1 = 29 + 25 * math.cos(a), 29 + 25 * math.sin(a)
        x2, y2 = 29 - 25 * math.cos(a), 29 - 25 * math.sin(a)
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="black" stroke-width="6" stroke-linecap="round"/>'
                     % (x1, y1, x2, y2))
        for s in (1, -1):
            for t in (0.55, 0.85):
                px, py = 29 + s * 25 * t * math.cos(a), 29 + s * 25 * t * math.sin(a)
                for side in (1, -1):
                    b = a + side * math.radians(60)
                    qx, qy = px + 7 * math.cos(b) * s, py + 7 * math.sin(b) * s
                    parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="black" stroke-width="4" stroke-linecap="round"/>'
                                 % (px, py, qx, qy))
    return svg("\n".join(parts))


CALL_GREEN = (46, 158, 91)     # #2E9E5B  HIGHER
CALL_GREEN_DEEP = (28, 104, 58)
CALL_AMBER = (230, 126, 34)      # #E67E22  LOWER (amber: team Red owns red)
CALL_AMBER_DEEP = (160, 82, 18)
CALL_ICE = (58, 123, 213)      # #3A7BD5  FREEZE
CALL_ICE_DEEP = (34, 78, 145)


def call_card(main, deep, icon, word):
    """HIGHER / LOWER / FREEZE pile cards (hot_streak_calls deck): the classic_cards
    ratio, a big white icon over the word, so they read at board size."""
    W, H = 484, 680
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=34, fill=main, outline=CREAM, width=8)
    d.rounded_rectangle((28, 28, W - 29, H - 29), radius=22, outline=deep, width=6)
    s, ox, oy = 5.4, W / 2 - 29 * 5.4, 70          # the 58x58 icon geometry, scaled up
    if icon in ("up", "down"):
        pts = ([(29, 4), (54, 30), (40, 30), (40, 54), (18, 54), (18, 30), (4, 30)] if icon == "up"
               else [(29, 54), (54, 28), (40, 28), (40, 4), (18, 4), (18, 28), (4, 28)])
        d.polygon([(ox + x * s, oy + y * s) for x, y in pts], fill=WHITE)
    else:
        cx, cy = ox + 29 * s, oy + 29 * s
        for k in range(3):
            a = math.radians(k * 60 + 90)
            dx, dy = 25 * s * math.cos(a), 25 * s * math.sin(a)
            d.line([(cx + dx, cy + dy), (cx - dx, cy - dy)], fill=WHITE, width=int(6 * s))
            for sg in (1, -1):
                for t in (0.55, 0.85):
                    px, py = cx + sg * dx * t, cy + sg * dy * t
                    for side in (1, -1):
                        b = a + side * math.radians(60)
                        d.line([(px, py), (px + sg * 7 * s * math.cos(b), py + sg * 7 * s * math.sin(b))],
                               fill=WHITE, width=int(4 * s))
        r = 3 * s
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
    f = font("Arial Black.ttf", 84 if len(word) <= 5 else 72)
    centered(d, (W / 2, H - 200), word, f, WHITE)
    return im


CALL_CARDS = {   # alias -> (deck card name, label, renderer args)
    "call_higher": ("higher", "Higher", (CALL_GREEN, CALL_GREEN_DEEP, "up", "HIGHER")),
    "call_lower": ("lower", "Lower", (CALL_AMBER, CALL_AMBER_DEEP, "down", "LOWER")),
    "call_freeze": ("freeze", "Freeze", (CALL_ICE, CALL_ICE_DEEP, "snow", "FREEZE")),
}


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
    # a 'rendered' tEXt chunk makes every run's bytes unique, so a re-upload
    # is never de-duplicated by Cloudinary (memory: ludio-cloudinary-assets)
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(time.time()))
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def jpg_bytes(im, q=88):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--only", nargs="*", help="aliases to (re)generate and upload; default all")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {
        "banner": ("banner.png", png_bytes(banner()), "image/png"),
        "wallpaper": ("wallpaper.jpg", jpg_bytes(wallpaper()), "image/jpeg"),
        "table": ("table.jpg", jpg_bytes(table()), "image/jpeg"),
        "cardback_red": ("cardback_red.png", png_bytes(cardback(RED, RED_DEEP)), "image/png"),
        "cardback_blue": ("cardback_blue.png", png_bytes(cardback(BLUE, BLUE_DEEP)), "image/png"),
        "arrow_up": ("arrow_up.svg", arrow_svg(True).encode(), "image/svg+xml"),
        "arrow_down": ("arrow_down.svg", arrow_svg(False).encode(), "image/svg+xml"),
        "freeze": ("freeze.svg", freeze_svg().encode(), "image/svg+xml"),
        **{alias: (alias + ".png", png_bytes(call_card(*spec[2])), "image/png") for alias, spec in CALL_CARDS.items()},
    }
    if args.only:
        files = {k: v for k, v in files.items() if k in args.only}
    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-18s %7d B" % (fname, len(data)))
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
                      "sha1_live": hashlib.sha1(live).hexdigest()[:12],
                      "sha1_versionless": hashlib.sha1(plain).hexdigest()[:12],
                      "secure_url": res["secure_url"]}
        print("%-14s -> %s  (%s, live %d B, versionless %s)" % (
            alias, url, res.get("format"), len(live),
            "OK" if hashlib.sha1(plain).hexdigest() == hashlib.sha1(live).hexdigest() else "STALE"))
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
