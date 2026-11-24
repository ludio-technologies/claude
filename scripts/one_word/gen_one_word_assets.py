#!/usr/bin/env python3
"""Generate and upload One Word's art: banner (1680x1200), wallpaper (1920x1080),
the central-widget board background, the empty clue-slot tile and the two team
role avatars. All flat colour, drawn with Pillow - no third-party imagery.

Uploaded to Cloudinary under images/zee_games/one_word/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/one_word/one_word_assets.json (alias -> version-less url) which
gen_one_word.py reads.

  /usr/bin/python3 scripts/one_word/gen_one_word_assets.py           # generate + upload
  /usr/bin/python3 scripts/one_word/gen_one_word_assets.py --local   # write files only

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
ART = os.path.join(HERE, "one_word_art")
OUT_JSON = os.path.join(HERE, "one_word_assets.json")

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
FOLDER = "images/zee_games/one_word"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

INDIGO = (43, 45, 66)        # #2B2D42 modal background
INDIGO_DEEP = (28, 30, 46)
YELLOW = (255, 209, 102)     # #FFD166 border / accent
WHITE = (250, 250, 247)
RED = (216, 50, 50)          # #D83232 team red
BLUE = (78, 193, 208)        # #4EC1D0 team blue
INK = (24, 26, 40)
SLATE = (64, 67, 92)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def bubble(draw, box, fill, tail="left"):
    """Speech bubble: rounded rect + a small tail at the bottom corner."""
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=int((y1 - y0) * 0.25), fill=fill)
    h = (y1 - y0) * 0.22
    if tail == "left":
        pts = [(x0 + (x1 - x0) * 0.18, y1 - 2), (x0 + (x1 - x0) * 0.10, y1 + h), (x0 + (x1 - x0) * 0.36, y1 - 2)]
    else:
        pts = [(x1 - (x1 - x0) * 0.18, y1 - 2), (x1 - (x1 - x0) * 0.10, y1 + h), (x1 - (x1 - x0) * 0.36, y1 - 2)]
    draw.polygon(pts, fill=fill)


def banner():
    """1680x1200 (7:5) for the games page's tile, which is object-fit: cover at ~1.18:1 to ~1.52:1.
    Everything that matters sits in the safe zone x 170..1510, y 90..1110; no edge frame, the
    background bleeds. Title + tagline across the top, the clue bubble on the left, the guess bubble
    lower right, the 10-point chip top right, the footer along the bottom."""
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), INDIGO)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(52, 55, 80), width=1)

    centered(d, (W / 2, 55), "ONE WORD", font("Arial Black.ttf", 200), YELLOW)
    centered(d, (W / 2, 318), "One clue. One guess. Ten points on the line.", font("Arial Bold.ttf", 54), WHITE)

    # red bubble (clue) and blue bubble (guess)
    bubble(d, (185, 440, 805, 670), RED, tail="left")
    centered(d, (495, 483), "WHISKERS", font("Arial Black.ttf", 96), WHITE)
    bubble(d, (875, 700, 1495, 930), BLUE, tail="right")
    centered(d, (1185, 731), "CAT?", font("Arial Black.ttf", 112), INK)

    # value chip
    d.ellipse((1290, 480, 1450, 640), fill=YELLOW)
    centered(d, (1370, 493), "10", font("Arial Black.ttf", 90), INK)
    centered(d, (W / 2, 1020), "Red vs Blue  -  first to 25", font("Arial Bold.ttf", 56), YELLOW)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), INDIGO_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(INDIGO[i] * (1 - t) + INDIGO_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    grid = (46, 49, 72)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=grid, width=1)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=grid, width=1)
    ghost_r = (70, 44, 62)
    ghost_b = (44, 74, 86)
    bubble(d, (120, 120, 620, 330), ghost_r, "left")
    bubble(d, (1350, 720, 1820, 930), ghost_b, "right")
    bubble(d, (1450, 130, 1800, 290), ghost_b, "right")
    bubble(d, (160, 760, 520, 920), ghost_r, "left")
    return im


def board():
    """Central widget background: plain indigo with a soft frame."""
    W, H = 1600, 700
    im = Image.new("RGB", (W, H), INDIGO)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(INDIGO[i] * (1 - t * 0.5) + INDIGO_DEEP[i] * (t * 0.5)) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    d.rounded_rectangle((10, 10, W - 10, H - 10), radius=40, outline=SLATE, width=6)
    return im


def slot():
    """Empty clue-slot tile (375x600, the createCard aspect)."""
    W, H = 375, 600
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, W - 8, H - 8), radius=40, fill=(0, 0, 0, 0), outline=(90, 94, 124, 255), width=6)
    centered(d, (W / 2, 240), "?", font("Arial Black.ttf", 120), (90, 94, 124, 255))
    return im


def slot_wide():
    """Landscape empty clue-slot tile (600x400, ratio 1.5 - the clue cards are horizontal since 2026-10-02)."""
    W, H = 600, 400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, W - 8, H - 8), radius=40, fill=(0, 0, 0, 0), outline=(90, 94, 124, 255), width=6)
    centered(d, (W / 2, 120), "?", font("Arial Black.ttf", 120), (90, 94, 124, 255))
    return im


def avatar(color, letter):
    W = H = 400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, W - 6, H - 6), fill=color)
    bubble(d, (80, 110, 320, 260), WHITE, "left")
    centered(d, (200, 130), letter, font("Arial Black.ttf", 96), INK)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--only", nargs="*", help="aliases to (re)generate and upload; default all")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    files["banner"] = ("banner.png", png_bytes(banner()), "image/png")
    b = io.BytesIO()
    wallpaper().save(b, "JPEG", quality=88)
    files["wallpaper"] = ("wallpaper.jpg", b.getvalue(), "image/jpeg")
    b = io.BytesIO()
    board().save(b, "JPEG", quality=88)
    files["board"] = ("board.jpg", b.getvalue(), "image/jpeg")
    files["slot"] = ("slot.png", png_bytes(slot()), "image/png")
    files["slot_wide"] = ("slot_wide.png", png_bytes(slot_wide()), "image/png")
    files["red_avatar"] = ("red_avatar.png", png_bytes(avatar(RED, "R")), "image/png")
    files["blue_avatar"] = ("blue_avatar.png", png_bytes(avatar(BLUE, "B")), "image/png")
    if args.only:
        files = {k: v for k, v in files.items() if k in args.only}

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
