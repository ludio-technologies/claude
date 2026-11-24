#!/usr/bin/env python3
"""Generate and upload Crowd Pleaser's art: banner (1080x1080), wallpaper
(1920x1080), the central-widget board background, eight numbered face-down
tiles (the board slots' cardbacks, 960x600 = the 1.6 card ratio), the empty-slot
tile and the two team role avatars. All flat colour drawn with Pillow - no
third-party imagery.

Uploaded to Cloudinary under images/zee_games/crowd_pleaser/ with the signed
upload + invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/crowd_pleaser/crowd_pleaser_assets.json (alias -> version-less url)
which gen_crowd_pleaser.py reads.

  /usr/bin/python3 scripts/crowd_pleaser/gen_crowd_pleaser_assets.py           # generate + upload
  /usr/bin/python3 scripts/crowd_pleaser/gen_crowd_pleaser_assets.py --local   # write files only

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
    sys.exit("Pillow missing - run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "crowd_pleaser_art")
OUT_JSON = os.path.join(HERE, "crowd_pleaser_assets.json")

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
FOLDER = "images/zee_games/crowd_pleaser"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

NAVY = (20, 33, 61)          # #14213D modal background
NAVY_DEEP = (11, 19, 38)
GOLD = (252, 163, 17)        # #FCA311 border / accent
CREAM = (245, 241, 230)
RED = (216, 50, 50)          # #D83232 team red
BLUE = (78, 193, 208)        # #4EC1D0 team blue
INK = (16, 20, 34)
SLATE = (58, 72, 110)
TILE = (31, 50, 92)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def tile(draw, box, fill, outline, width=6, radius=28):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def banner():
    W = H = 1080
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 54):
        d.line([(0, y), (W, y)], fill=(30, 46, 82), width=1)
    d.rounded_rectangle((28, 28, W - 28, H - 28), radius=48, outline=GOLD, width=10)

    centered(d, (W / 2, 60), "CROWD", font("Arial Black.ttf", 150), GOLD)
    centered(d, (W / 2, 210), "PLEASER", font("Arial Black.ttf", 150), CREAM)
    centered(d, (W / 2, 400), "Our panel said... what did they say?", font("Arial Bold.ttf", 42), CREAM)

    # a mini board: two rows of tiles, some revealed
    rows = [[("SUNGLASSES", "34"), ("?", "2"), ("KEYS", "17"), ("?", "4")],
            [("?", "5"), ("TOWEL", "11"), ("?", "7"), ("?", "8")]]
    x0, y0, tw, th, gap = 80, 500, 225, 120, 16
    for r, row in enumerate(rows):
        for c, (txt, num) in enumerate(row):
            bx = x0 + c * (tw + gap)
            by = y0 + r * (th + gap)
            if txt == "?":
                tile(d, (bx, by, bx + tw, by + th), TILE, SLATE, 4, 18)
                centered(d, (bx + tw / 2, by + 22), num, font("Arial Black.ttf", 66), GOLD)
            else:
                tile(d, (bx, by, bx + tw, by + th), CREAM, GOLD, 4, 18)
                centered(d, (bx + tw / 2, by + 20), txt, font("Arial Black.ttf", 26), INK)
                centered(d, (bx + tw / 2, by + 62), num, font("Arial Black.ttf", 40), (180, 40, 40))

    # strikes
    for i, x in enumerate((360, 470, 580)):
        col = RED if i < 2 else SLATE
        d.rounded_rectangle((x, 790, x + 90, 880), radius=14, outline=col, width=6)
        centered(d, (x + 45, 796), "X", font("Arial Black.ttf", 64), col)
    centered(d, (W / 2, 940), "Red vs Blue  -  first to 300", font("Arial Bold.ttf", 50), GOLD)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), NAVY_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(NAVY[i] * (1 - t) + NAVY_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    grid = (26, 40, 72)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=grid, width=1)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=grid, width=1)
    # ghost tiles in the corners, like an empty board
    ghost = (28, 44, 80)
    for (x, y) in [(120, 120), (420, 120), (1300, 800), (1600, 800), (1500, 130), (160, 830)]:
        tile(d, (x, y, x + 260, y + 150), ghost, (40, 58, 100), 4, 20)
    return im


def board():
    """Central widget background: navy with a soft gold frame."""
    W, H = 1600, 700
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(NAVY[i] * (1 - t * 0.5) + NAVY_DEEP[i] * (t * 0.5)) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    d.rounded_rectangle((10, 10, W - 10, H - 10), radius=40, outline=(120, 90, 30), width=6)
    return im


def cardback(n):
    """Face-down board tile with its rank number (960x600 = ratio 1.6)."""
    W, H = 960, 600
    im = Image.new("RGB", (W, H), TILE)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(TILE[i] * (1 - t * 0.35) + NAVY_DEEP[i] * (t * 0.35)) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    d.rounded_rectangle((14, 14, W - 14, H - 14), radius=48, outline=GOLD, width=14)
    d.rounded_rectangle((44, 44, W - 44, H - 44), radius=36, outline=SLATE, width=4)
    centered(d, (W / 2, 120), str(n), font("Arial Black.ttf", 340), GOLD)
    return im


def slot_empty():
    """Empty slot tile (no answer at this rank) - dim, no number."""
    W, H = 960, 600
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, W - 14, H - 14), radius=48, fill=(20, 33, 61, 120), outline=(58, 72, 110, 255), width=8)
    return im


def avatar(color, letter):
    W = H = 400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, W - 6, H - 6), fill=color)
    tile(d, (80, 120, 320, 280), CREAM, INK, 6, 24)
    centered(d, (200, 140), letter, font("Arial Black.ttf", 110), INK)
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
    b = io.BytesIO()
    # a tEXt chunk with the render time perturbs the bytes so a re-upload is never
    # de-duplicated by Cloudinary (see ludio-cloudinary-assets)
    from PIL import PngImagePlugin
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(int(time.time())))
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def jpg_bytes(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    files["banner"] = ("banner.png", png_bytes(banner()), "image/png")
    files["wallpaper"] = ("wallpaper.jpg", jpg_bytes(wallpaper()), "image/jpeg")
    files["board"] = ("board.jpg", jpg_bytes(board()), "image/jpeg")
    for n in range(1, 9):
        files["back_%d" % n] = ("back_%d.png" % n, png_bytes(cardback(n)), "image/png")
    files["slot_empty"] = ("slot_empty.png", png_bytes(slot_empty()), "image/png")
    files["red_avatar"] = ("red_avatar.png", png_bytes(avatar(RED, "R")), "image/png")
    files["blue_avatar"] = ("blue_avatar.png", png_bytes(avatar(BLUE, "B")), "image/png")

    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-16s %7d B" % (fname, len(data)))
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, (fname, data, ctype) in files.items():
        res = upload(data, alias, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, alias, ext)      # version-less
        live = fetch(url)                                      # what the version-less URL serves now
        origin = fetch(res["secure_url"])                      # versioned = true origin bytes
        out[alias] = {"url": url, "bytes": len(data),
                      "sha1_upload": hashlib.sha1(data).hexdigest()[:12],
                      "sha1_live": hashlib.sha1(live).hexdigest()[:12],
                      "sha1_origin": hashlib.sha1(origin).hexdigest()[:12],
                      "secure_url": res["secure_url"]}
        print("%-12s -> %s  (%s, live==origin: %s)" % (
            alias, url, res.get("format"), hashlib.sha1(live).hexdigest() == hashlib.sha1(origin).hexdigest()))
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
