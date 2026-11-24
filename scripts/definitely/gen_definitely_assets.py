#!/usr/bin/env python3
"""Generate and upload Definitely's art: banner (1680x1200, 7:5), wallpaper
(1920x1080) and the central-widget board background (1600x900).

All flat colour, drawn here with Pillow — no third-party imagery. Uploaded to
Cloudinary under images/zee_games/definitely/ with the signed upload +
invalidate (see memory ludio-cloudinary-assets). Writes
scripts/definitely/definitely_assets.json (alias -> version-less url) which
gen_definitely.py reads.

  /usr/bin/python3 scripts/definitely/gen_definitely_assets.py           # generate + upload
  /usr/bin/python3 scripts/definitely/gen_definitely_assets.py --local   # write files only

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
ART = os.path.join(HERE, "definitely_art")
OUT_JSON = os.path.join(HERE, "definitely_assets.json")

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
FOLDER = "images/zee_games/definitely"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

TEAL = (30, 58, 52)          # #1E3A34  visualSettings background
TEAL_DEEP = (18, 38, 34)
GOLD = (224, 179, 65)        # #E0B341  visualSettings border
CORAL = (255, 122, 89)
CREAM = (255, 247, 227)      # card face
INK = (30, 42, 40)
GHOST = (48, 82, 74)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def entry_card(draw, box, headword, pos, lines, mark, fill=CREAM, rot_shadow=True):
    """A dictionary-entry card: headword, part of speech, definition lines and a
    tick or cross in the corner."""
    x0, y0, x1, y1 = box
    if rot_shadow:
        draw.rounded_rectangle((x0 + 10, y0 + 12, x1 + 10, y1 + 12), radius=26, fill=TEAL_DEEP)
    draw.rounded_rectangle(box, radius=26, fill=fill, outline=GOLD, width=5)
    hf = font("Georgia Bold.ttf", 46)
    pf = font("Georgia Italic.ttf", 30)
    df = font("Georgia.ttf", 30)
    draw.text((x0 + 34, y0 + 26), headword, font=hf, fill=INK)
    hw = draw.textlength(headword, font=hf)
    draw.text((x0 + 34 + hw + 16, y0 + 40), pos, font=pf, fill=(110, 100, 80))
    y = y0 + 96
    for ln in lines:
        draw.text((x0 + 34, y), ln, font=df, fill=INK)
        y += 40
    # mark
    cx, cy, r = x1 - 58, y0 + 58, 30
    if mark == "tick":
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(58, 160, 110))
        draw.line([(cx - 14, cy + 2), (cx - 3, cy + 13), (cx + 16, cy - 12)], fill=CREAM, width=7, joint="curve")
    else:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=CORAL)
        draw.line([(cx - 12, cy - 12), (cx + 12, cy + 12)], fill=CREAM, width=7)
        draw.line([(cx - 12, cy + 12), (cx + 12, cy - 12)], fill=CREAM, width=7)


def banner():
    # 7:5 (1680x1200) for the games-page tile, which is object-fit: cover at
    # 1.18:1-1.52:1. Title, cards, tagline and the gold frame sit inside the safe
    # zone x 170..1510, y 90..1110; only the ruled background bleeds.
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), TEAL)
    d = ImageDraw.Draw(im)
    # faint ruled lines like a notebook / dictionary page
    for y in range(120, H, 54):
        d.line([(0, y), (W, y)], fill=(38, 68, 62), width=2)
    d.rounded_rectangle((185, 100, W - 185, H - 100), radius=48, outline=GOLD, width=10)

    centered(d, (W / 2, 115), "DEFINITELY", font("Arial Black.ttf", 180), CREAM)
    # pronunciation line, dictionary style
    centered(d, (W / 2, 332), "def·i·nite·ly  (adv.)  one of these is true", font("Georgia Italic.ttf", 46), GOLD)

    entry_card(d, (245, 440, 765, 670), "zarf", "n.", ["A holder for a hot coffee cup", "that has no handle"], "tick")
    entry_card(d, (905, 440, 1425, 670), "zarf", "n.", ["A small Persian warship used", "to ferry spices"], "cross")
    entry_card(d, (580, 640, 1100, 870), "zarf", "n.", ["The sound a zip makes when", "done up too fast"], "cross")

    centered(d, (W / 2, 935), "Bluff the table. Spot the truth.", font("Arial Bold.ttf", 62), CREAM)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), TEAL_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(TEAL[i] * (1 - t) + TEAL_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # ghost dictionary entries around the edges, middle left calm
    gf = font("Georgia Bold.ttf", 44)
    sf = font("Georgia Italic.ttf", 28)
    spots = [(90, 110, "borborygmus"), (1480, 90, "petrichor"), (60, 880, "widdershins"),
             (1520, 900, "gongoozler"), (760, 40, "tittle"), (820, 990, "aglet")]
    for x, y, w in spots:
        d.text((x, y), w, font=gf, fill=GHOST)
        d.text((x, y + 52), "n.  ...", font=sf, fill=GHOST)
        d.line([(x, y + 96), (x + 300, y + 96)], fill=GHOST, width=2)
    return im


def board():
    """Central widget background: a flat teal panel with a soft vignette so the
    cream answer cards pop. 1600x900 like the other widget backgrounds."""
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), TEAL)
    cx, cy = W / 2, H / 2
    maxd = math.hypot(cx, cy)
    px = im.load()
    for y in range(H):
        for x in range(0, W, 2):
            t = math.hypot(x - cx, y - cy) / maxd
            k = 1 - 0.28 * t * t
            c = tuple(int(TEAL[i] * k) for i in range(3))
            px[x, y] = c
            if x + 1 < W:
                px[x + 1, y] = c
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((18, 18, W - 18, H - 18), radius=40, outline=(70, 108, 98), width=6)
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
