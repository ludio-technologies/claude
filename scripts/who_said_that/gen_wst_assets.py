#!/usr/bin/env python3
"""Generate and upload Who Said That's art: banner (1080x1080), wallpaper
(1920x1080) and the central-widget board background (1600x900).

All flat colour, drawn here with Pillow — no third-party imagery. Uploaded to
Cloudinary under images/zee_games/who_said_that/ with the signed upload +
invalidate (see memory ludio-cloudinary-assets). Writes
scripts/who_said_that/wst_assets.json (alias -> version-less url) which
gen_who_said_that.py reads.

  /usr/bin/python3 scripts/who_said_that/gen_wst_assets.py           # generate + upload
  /usr/bin/python3 scripts/who_said_that/gen_wst_assets.py --local   # write files only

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
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "wst_art")
OUT_JSON = os.path.join(HERE, "wst_assets.json")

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
FOLDER = "images/zee_games/who_said_that"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD
# the live banner sits under its post-rename public_id (the game JSONs point at it)
PUBLIC_IDS = {"banner": "who_said_what_banner"}

INDIGO = (45, 42, 74)        # #2D2A4A  visualSettings background
INDIGO_DEEP = (30, 28, 52)
AMBER = (255, 184, 77)       # #FFB84D  visualSettings border
CORAL = (255, 107, 107)
MINT = (78, 205, 196)
CREAM = (255, 248, 231)
INK = (40, 36, 60)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def bubble(draw, box, fill, tail="left", outline=None, width=0):
    """Rounded speech bubble with a small triangular tail at the bottom."""
    x0, y0, x1, y1 = box
    r = int(min(x1 - x0, y1 - y0) * 0.28)
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)
    h = (y1 - y0) * 0.22
    if tail == "left":
        tx = x0 + (x1 - x0) * 0.22
        pts = [(tx, y1 - 4), (tx + h * 0.9, y1 - 4), (tx - h * 0.35, y1 + h)]
    else:
        tx = x1 - (x1 - x0) * 0.22
        pts = [(tx, y1 - 4), (tx - h * 0.9, y1 - 4), (tx + h * 0.35, y1 + h)]
    draw.polygon(pts, fill=fill)
    if outline and width:
        draw.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def dots(draw, cx, cy, fill, r=16, gap=56):
    for i in (-1, 0, 1):
        draw.ellipse((cx + i * gap - r, cy - r, cx + i * gap + r, cy + r), fill=fill)


def banner():
    # 7:5 (1680x1200) for the games page tile (object-fit: cover, 1.18-1.52:1).
    # Everything that matters, the amber frame included, sits inside the safe
    # zone x 170..1510, y 90..1110; the striped background bleeds to the edges.
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), INDIGO)
    d = ImageDraw.Draw(im)
    # faint diagonal stripes for texture
    for k in range(-H, W, 90):
        d.line([(k, H), (k + H, 0)], fill=(52, 49, 84), width=3)
    d.rounded_rectangle((176, 96, 1504, 1104), radius=44, outline=AMBER, width=9)
    cx = W / 2

    tf = font("Arial Black.ttf", 160)
    centered(d, (cx, 118), "WHO SAID", tf, CREAM)
    centered(d, (cx, 280), "WHAT?", tf, AMBER)   # renamed Who Said What? (Ankit 2026-10-05)
    centered(d, (cx, 985), "Guess who wrote what", font("Arial Bold.ttf", 54), CREAM)

    # three overlapping bubbles: two chatter, the front one asks
    # (the square banner's group, scaled by s and centred under the title)
    s = 0.8
    X = lambda x: cx - 440 * s + (x - 110) * s
    Y = lambda y: 485 + (y - 380) * s
    bubble(d, (X(110), Y(420), X(560), Y(700)), MINT, tail="left")
    dots(d, X(335), Y(560), INDIGO, r=int(20 * s), gap=int(70 * s))
    bubble(d, (X(560), Y(380), X(990), Y(640)), CORAL, tail="right")
    dots(d, X(775), Y(510), INDIGO, r=int(20 * s), gap=int(70 * s))
    bubble(d, (X(330), Y(620), X(760), Y(900)), AMBER, tail="left", outline=INDIGO, width=9)
    centered(d, (X(545), Y(630)), "?", font("Arial Black.ttf", int(220 * s)), INDIGO)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), INDIGO_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(INDIGO[i] * (1 - t) + INDIGO_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # ghost bubbles scattered around the edges, leaving the middle calm
    ghost = (58, 55, 92)
    spots = [(180, 160, 420, 300, "left"), (1560, 120, 1800, 250, "right"),
             (80, 760, 300, 890, "right"), (1620, 800, 1860, 950, "left"),
             (900, 60, 1080, 150, "left"), (760, 940, 980, 1040, "right")]
    for x0, y0, x1, y1, tail in spots:
        bubble(d, (x0, y0, x1, y1), None, tail=tail, outline=ghost, width=6)
        dots(d, (x0 + x1) / 2, (y0 + y1) / 2, ghost, r=int((y1 - y0) * 0.07),
             gap=int((x1 - x0) * 0.18))
    return im


def board():
    """Central widget background: a flat indigo panel with a soft vignette so the
    white answer cards pop. 1600x900 like the other widget backgrounds."""
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), INDIGO)
    d = ImageDraw.Draw(im)
    cx, cy = W / 2, H / 2
    maxd = math.hypot(cx, cy)
    px = im.load()
    for y in range(H):
        for x in range(0, W, 2):
            t = math.hypot(x - cx, y - cy) / maxd
            k = 1 - 0.28 * t * t
            c = tuple(int(INDIGO[i] * k) for i in range(3))
            px[x, y] = c
            if x + 1 < W:
                px[x + 1, y] = c
    d.rounded_rectangle((18, 18, W - 18, H - 18), radius=40, outline=(70, 66, 108), width=6)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {
        "banner": ("banner.png", png_bytes(banner()), "image/png"),
        "wallpaper": ("wallpaper.jpg", jpg_bytes(wallpaper()), "image/jpeg"),
        "board": ("board.jpg", jpg_bytes(board()), "image/jpeg"),
    }
    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-14s %7d B" % (fname, len(data)))
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, (fname, data, ctype) in files.items():
        pid = PUBLIC_IDS.get(alias, alias)
        res = upload(data, pid, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, pid, ext)        # version-less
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
