#!/usr/bin/env python3
"""Generate and upload Mind Meld's art: banner (1080x1080), wallpaper (1920x1080),
the central-widget board background, the empty clue-slot tile and the two team
role avatars. All flat colour, drawn with Pillow - no third-party imagery.

Uploaded to Cloudinary under images/zee_games/mind_meld/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/mind_meld/mind_meld_assets.json (alias -> version-less url) which
gen_mind_meld.py reads.

  /usr/bin/python3 scripts/mind_meld/gen_mind_meld_assets.py           # generate + upload
  /usr/bin/python3 scripts/mind_meld/gen_mind_meld_assets.py --local   # write files only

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
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow missing - run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "mind_meld_art")
OUT_JSON = os.path.join(HERE, "mind_meld_assets.json")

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
FOLDER = "images/zee_games/mind_meld"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

VIOLET = (45, 27, 78)        # #2D1B4E modal background
VIOLET_DEEP = (28, 16, 50)
MINT = (127, 227, 194)       # #7FE3C2 border / accent
WHITE = (250, 250, 247)
RED = (216, 50, 50)          # #D83232 team red
BLUE = (78, 193, 208)        # #4EC1D0 team blue
INK = (22, 14, 40)
SLATE = (92, 76, 128)
GOLD = (244, 211, 94)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def head(draw, cx, cy, r, fill, facing=1):
    """A simple profile: circle head + neck block, facing +1 (right) or -1 (left)."""
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    draw.rounded_rectangle((cx - r * 0.45, cy + r * 0.6, cx + r * 0.45, cy + r * 1.6), radius=int(r * 0.2), fill=fill)
    # a nose bump so the profile reads as facing
    nx = cx + facing * r * 0.95
    draw.polygon([(nx - facing * r * 0.15, cy - r * 0.15), (nx + facing * r * 0.25, cy + r * 0.1),
                  (nx - facing * r * 0.15, cy + r * 0.3)], fill=fill)


def wave(draw, x0, x1, cy, amp, periods, fill, width):
    pts = []
    n = 120
    for k in range(n + 1):
        t = k / n
        x = x0 + (x1 - x0) * t
        y = cy + amp * math.sin(t * periods * 2 * math.pi)
        pts.append((x, y))
    draw.line(pts, fill=fill, width=width, joint="curve")


def token(draw, cx, cy, r, fill, text, tfill, f):
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    draw.ellipse((cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8), outline=tfill, width=max(3, int(r * 0.08)))
    centered(draw, (cx, cy - r * 0.55), text, f, tfill)


def banner():
    W = H = 1080
    im = Image.new("RGB", (W, H), VIOLET)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(58, 38, 96), width=1)
    d.rounded_rectangle((28, 28, W - 28, H - 28), radius=48, outline=MINT, width=10)

    centered(d, (W / 2, 56), "MIND MELD", font("Arial Black.ttf", 150), MINT)
    centered(d, (W / 2, 262), "Say less. Think alike.", font("Arial Bold.ttf", 48), WHITE)

    # two heads facing each other, joined by a brainwave
    head(d, 250, 560, 130, RED, facing=1)
    head(d, 830, 560, 130, BLUE, facing=-1)
    wave(d, 400, 680, 560, 34, 3, MINT, 14)

    # tokens along the bottom
    f = font("Arial Black.ttf", 64)
    token(d, 300, 900, 64, WHITE, "1", INK, f)
    token(d, 460, 900, 64, WHITE, "2", INK, f)
    token(d, 620, 900, 64, GOLD, "M", INK, f)
    token(d, 780, 900, 64, GOLD, "M", INK, f)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), VIOLET_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(VIOLET[i] * (1 - t) + VIOLET_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    grid = (52, 34, 86)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=grid, width=1)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=grid, width=1)
    ghost = (70, 52, 110)
    wave(d, 0, W, 240, 40, 6, ghost, 8)
    wave(d, 0, W, 860, 40, 6, ghost, 8)
    head(d, 220, 540, 120, (80, 40, 70), facing=1)
    head(d, 1700, 540, 120, (44, 74, 100), facing=-1)
    return im


def board():
    """Central widget background: plain violet with a soft frame."""
    W, H = 1600, 700
    im = Image.new("RGB", (W, H), VIOLET)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(VIOLET[i] * (1 - t * 0.5) + VIOLET_DEEP[i] * (t * 0.5)) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    d.rounded_rectangle((10, 10, W - 10, H - 10), radius=40, outline=SLATE, width=6)
    return im


def slot():
    """Empty clue-slot tile (375x600, the createCard aspect)."""
    W, H = 375, 600
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, W - 8, H - 8), radius=40, fill=(0, 0, 0, 0), outline=(112, 96, 150, 255), width=6)
    centered(d, (W / 2, 240), "?", font("Arial Black.ttf", 120), (112, 96, 150, 255))
    return im


def avatar(color, facing):
    W = H = 400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, W - 6, H - 6), fill=color)
    head(d, 200, 170, 80, WHITE, facing=facing)
    wave(d, 90, 310, 330, 12, 3, INK, 8)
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
    files["red_avatar"] = ("red_avatar.png", png_bytes(avatar(RED, 1)), "image/png")
    files["blue_avatar"] = ("blue_avatar.png", png_bytes(avatar(BLUE, -1)), "image/png")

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
