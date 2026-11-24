#!/usr/bin/env python3
"""Generate and upload Turing Test's art: banner (1080x1080), wallpaper
(1920x1080), the central-widget board background (1600x900), the ten number
cards 1..10 (800x500, shown as the clickable scale in the widget), and three
role images (human / android / guesser, 600x600).

All flat colour, drawn here with Pillow - no third-party imagery. Uploaded to
Cloudinary under images/zee_games/turing_test/ with the signed upload +
invalidate (memory ludio-cloudinary-assets). Writes
scripts/turing_test/turing_test_assets.json (alias -> version-less url) which
gen_turing_test.py reads.

  /usr/bin/python3 scripts/turing_test/gen_turing_test_assets.py           # generate + upload
  /usr/bin/python3 scripts/turing_test/gen_turing_test_assets.py --local   # write files only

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
ART = os.path.join(HERE, "tt_art")
OUT_JSON = os.path.join(HERE, "turing_test_assets.json")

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
FOLDER = "images/zee_games/turing_test"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

NAVY = (15, 27, 45)          # #0F1B2D  visualSettings background
NAVY_DEEP = (8, 15, 27)
PANEL = (22, 38, 62)
CYAN = (63, 224, 208)        # #3FE0D0  visualSettings border / human accent
AMBER = (255, 184, 77)       # #FFB84D  code / highlight
MAGENTA = (232, 84, 152)     # android accent
CREAM = (245, 247, 250)
INK = (18, 24, 38)
GRID = (30, 50, 80)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def circuit(draw, W, H, color, step=120, width=3, seed=7):
    """Faint circuit-board traces: an orthogonal grid with node dots."""
    rnd = seed
    for x in range(step // 2, W, step):
        draw.line([(x, 0), (x, H)], fill=color, width=1)
    for y in range(step // 2, H, step):
        draw.line([(0, y), (W, y)], fill=color, width=1)
    for x in range(step // 2, W, step):
        for y in range(step // 2, H, step):
            rnd = (rnd * 1103515245 + 12345) % (2 ** 31)
            if rnd % 5 == 0:
                draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill=color)
            if rnd % 7 == 0:
                draw.line([(x, y), (x + step, y)], fill=color, width=width)
            if rnd % 11 == 0:
                draw.line([(x, y), (x, y + step)], fill=color, width=width)


def robot_head(draw, cx, cy, size, body, eye, mouth=None, antenna=True):
    """A boxy android head: rounded square, two eyes, a slot mouth, an antenna."""
    s = size
    if antenna:
        draw.line([(cx, cy - s * 0.62), (cx, cy - s * 0.85)], fill=body, width=int(s * 0.06))
        r = s * 0.09
        draw.ellipse((cx - r, cy - s * 0.85 - r, cx + r, cy - s * 0.85 + r), fill=eye)
    draw.rounded_rectangle((cx - s * 0.6, cy - s * 0.55, cx + s * 0.6, cy + s * 0.55),
                           radius=int(s * 0.16), fill=body)
    # ears
    draw.rounded_rectangle((cx - s * 0.72, cy - s * 0.18, cx - s * 0.6, cy + s * 0.18), radius=int(s * 0.04), fill=body)
    draw.rounded_rectangle((cx + s * 0.6, cy - s * 0.18, cx + s * 0.72, cy + s * 0.18), radius=int(s * 0.04), fill=body)
    # eyes
    er = s * 0.13
    for ex in (cx - s * 0.27, cx + s * 0.27):
        draw.ellipse((ex - er, cy - s * 0.2 - er, ex + er, cy - s * 0.2 + er), fill=INK)
        draw.ellipse((ex - er * 0.55, cy - s * 0.2 - er * 0.55, ex + er * 0.55, cy - s * 0.2 + er * 0.55), fill=eye)
    # mouth: a slot with teeth
    m = mouth or INK
    draw.rounded_rectangle((cx - s * 0.32, cy + s * 0.18, cx + s * 0.32, cy + s * 0.34), radius=int(s * 0.04), fill=m)
    for k in range(1, 4):
        x = cx - s * 0.32 + k * (s * 0.64 / 4)
        draw.line([(x, cy + s * 0.18), (x, cy + s * 0.34)], fill=body, width=int(s * 0.025))


def human_head(draw, cx, cy, size, skin, hair, shirt):
    """A simple flat human bust: shoulders, neck, round head, hair cap."""
    s = size
    draw.rounded_rectangle((cx - s * 0.75, cy + s * 0.45, cx + s * 0.75, cy + s * 1.2), radius=int(s * 0.3), fill=shirt)
    draw.rectangle((cx - s * 0.16, cy + s * 0.3, cx + s * 0.16, cy + s * 0.55), fill=skin)
    draw.ellipse((cx - s * 0.5, cy - s * 0.6, cx + s * 0.5, cy + s * 0.45), fill=skin)
    draw.chord((cx - s * 0.52, cy - s * 0.66, cx + s * 0.52, cy + s * 0.15), 180, 360, fill=hair)
    er = s * 0.055
    for ex in (cx - s * 0.18, cx + s * 0.18):
        draw.ellipse((ex - er, cy - s * 0.08 - er, ex + er, cy - s * 0.08 + er), fill=INK)
    draw.arc((cx - s * 0.2, cy + s * 0.02, cx + s * 0.2, cy + s * 0.28), 20, 160, fill=INK, width=int(s * 0.035))


def banner():
    # 7:5 (1680x1200) for the games page tile (object-fit: cover, 1.18-1.52:1).
    # Everything that matters, the cyan frame included, sits inside the safe
    # zone x 170..1510, y 90..1110; the circuit background bleeds to the edges.
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    circuit(d, W, H, GRID, step=108)
    fx0, fy0, fx1, fy1 = 176, 96, 1504, 1104
    d.rounded_rectangle((fx0, fy0, fx1, fy1), radius=44, outline=CYAN, width=9)
    cx = W / 2

    # title on one line, as big as fits inside the frame
    size = 200
    while True:
        title = font("Arial Black.ttf", size)
        wa, wsp, wb = (d.textlength(t, font=title) for t in ("TURING", " ", "TEST"))
        if wa + wsp + wb <= fx1 - fx0 - 90:
            break
        size -= 2
    x = cx - (wa + wsp + wb) / 2
    d.text((x, 120), "TURING", font=title, fill=CREAM)
    d.text((x + wa + wsp, 120), "TEST", font=title, fill=CYAN)

    # a human and an android, side by side, both "answering"
    human_head(d, 600, 560, 170, (242, 196, 160), (92, 58, 40), CYAN)
    robot_head(d, 1070, 600, 290, MAGENTA, CYAN)

    # the scale 1..10 with one number lit
    y = 875
    f = font("Arial Bold.ttf", 52)
    step = 118
    x0 = cx - 4.5 * step
    for i in range(10):
        x = x0 + i * step
        lit = (i == 6)
        d.rounded_rectangle((x - 46, y - 46, x + 46, y + 46), radius=16,
                            fill=AMBER if lit else PANEL, outline=CYAN if not lit else AMBER, width=5)
        centered(d, (x, y - 31), str(i + 1), f, INK if lit else CREAM)
    centered(d, (cx, 975), "Which one is lying about the number?", font("Arial Bold.ttf", 52), CREAM)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), NAVY_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(NAVY[i] * (1 - t) + NAVY_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    circuit(d, W, H, (20, 34, 56), step=160, width=4, seed=11)
    # a faint scale strip low on the screen, out of the way of the widget
    f = font("Arial Bold.ttf", 34)
    for i in range(10):
        x = 460 + i * 110
        d.rounded_rectangle((x - 30, 1000, x + 30, 1060), radius=12, outline=(38, 62, 96), width=3)
        centered(d, (x, 1012), str(i + 1), f, (52, 84, 124))
    return im


def board():
    """Central widget background: flat navy panel with a soft vignette and a
    thin cyan frame so cream cards and amber highlights pop. 1600x900."""
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), NAVY)
    px = im.load()
    cx, cy = W / 2, H / 2
    maxd = math.hypot(cx, cy)
    for y in range(H):
        for x in range(0, W, 2):
            t = math.hypot(x - cx, y - cy) / maxd
            k = 1 - 0.3 * t * t
            c = tuple(int(PANEL[i] * k) for i in range(3))
            px[x, y] = c
            if x + 1 < W:
                px[x + 1, y] = c
    d = ImageDraw.Draw(im)
    circuit(d, W, H, (28, 46, 74), step=100, width=2, seed=5)
    d.rounded_rectangle((18, 18, W - 18, H - 18), radius=40, outline=(52, 120, 128), width=6)
    return im


def number_card(n):
    """800x500 landscape card (ratio 1.6): big digit on cream with a cyan rail
    that fills up with the number, so the row reads as a scale."""
    W, H = 800, 500
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, W - 10, H - 10), radius=44, outline=NAVY, width=12)
    # rail
    x0, x1, y0, y1 = 70, W - 70, H - 105, H - 65
    d.rounded_rectangle((x0, y0, x1, y1), radius=20, fill=(214, 222, 232))
    fill_w = (x1 - x0) * n / 10
    d.rounded_rectangle((x0, y0, x0 + fill_w, y1), radius=20, fill=CYAN if n < 10 else AMBER)
    for k in range(1, 10):
        x = x0 + (x1 - x0) * k / 10
        d.line([(x, y0), (x, y1)], fill=CREAM, width=4)
    f = font("Arial Black.ttf", 300 if n < 10 else 260)
    centered(d, (W / 2, 40 if n < 10 else 70), str(n), f, NAVY)
    return im


def role_human():
    im = Image.new("RGB", (600, 600), NAVY)
    d = ImageDraw.Draw(im)
    d.ellipse((30, 30, 570, 570), fill=PANEL, outline=CYAN, width=12)
    human_head(d, 300, 250, 115, (242, 196, 160), (92, 58, 40), CYAN)
    centered(d, (300, 445), "HUMAN", font("Arial Black.ttf", 54), CREAM)
    return im


def role_android():
    im = Image.new("RGB", (600, 600), NAVY)
    d = ImageDraw.Draw(im)
    d.ellipse((30, 30, 570, 570), fill=PANEL, outline=MAGENTA, width=12)
    robot_head(d, 300, 250, 230, MAGENTA, CYAN)
    centered(d, (300, 445), "ANDROID", font("Arial Black.ttf", 54), CREAM)
    return im


def role_guesser():
    im = Image.new("RGB", (600, 600), NAVY)
    d = ImageDraw.Draw(im)
    d.ellipse((30, 30, 570, 570), fill=PANEL, outline=AMBER, width=12)
    # a magnifying glass over a small scale
    d.ellipse((150, 90, 380, 320), outline=AMBER, width=26)
    d.line([(350, 290), (440, 380)], fill=AMBER, width=40)
    f = font("Arial Black.ttf", 120)
    centered(d, (265, 140), "?", f, CREAM)
    centered(d, (300, 445), "GUESSER", font("Arial Black.ttf", 54), CREAM)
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
        "board": ("board.jpg", jpg_bytes(board()), "image/jpeg"),
        "human": ("human.png", png_bytes(role_human()), "image/png"),
        "android": ("android.png", png_bytes(role_android()), "image/png"),
        "guesser": ("guesser.png", png_bytes(role_guesser()), "image/png"),
    }
    for n in range(1, 11):
        files["n%d" % n] = ("n%d.png" % n, png_bytes(number_card(n)), "image/png")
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
