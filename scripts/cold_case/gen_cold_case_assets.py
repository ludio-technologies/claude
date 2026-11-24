#!/usr/bin/env python3
"""Generate and upload Cold Case's art: banner (1080x1080), wallpaper
(1920x1080), the central-widget board background (1600x900) and six role /
token images (coroner, culprit, accomplice, witness, detective, badge; 600x600).

All flat colour, drawn here with Pillow - no third-party imagery. Uploaded to
Cloudinary under images/zee_games/cold_case/ with the signed upload +
invalidate (memory ludio-cloudinary-assets). Writes
scripts/cold_case/cold_case_assets.json (alias -> version-less url) which
gen_cold_case.py reads.

  /usr/bin/python3 scripts/cold_case/gen_cold_case_assets.py           # generate + upload
  /usr/bin/python3 scripts/cold_case/gen_cold_case_assets.py --local   # write files only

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
ART = os.path.join(HERE, "cc_art")
OUT_JSON = os.path.join(HERE, "cold_case_assets.json")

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
FOLDER = "images/zee_games/cold_case"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

PLUM = (42, 26, 46)          # #2A1A2E visualSettings background
PLUM_DEEP = (26, 15, 30)
PANEL = (62, 38, 66)
CREAM = (244, 233, 216)      # #F4E9D8 text
GOLD = (201, 162, 39)        # #C9A227 border / coroner
BLUE = (91, 143, 199)        # #5B8FC7 detectives / method cards
RED = (179, 50, 46)          # #B3322E culprit
ORANGE = (204, 118, 46)      # accomplice
TEAL = (63, 160, 150)        # witness
INK = (34, 24, 36)
GRID = (56, 36, 62)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def tweed(draw, W, H, color, step=64, width=1):
    """Faint diagonal tweed so the flat plum has some texture."""
    for k in range(-H, W + H, step):
        draw.line([(k, 0), (k + H, H)], fill=color, width=width)
        draw.line([(k, H), (k + H, 0)], fill=color, width=width)


def magnifier(draw, cx, cy, r, ring, handle, glass=None, width=None):
    width = width or int(r * 0.22)
    if glass:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=glass)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ring, width=width)
    hx, hy = cx + r * 0.72, cy + r * 0.72
    draw.line([(hx, hy), (hx + r * 0.95, hy + r * 0.95)], fill=handle, width=int(r * 0.34))


def silhouette(draw, cx, cy, s, body, hat=True, mask=None):
    """Head-and-shoulders silhouette, optional trilby and eye mask."""
    draw.rounded_rectangle((cx - s * 0.8, cy + s * 0.45, cx + s * 0.8, cy + s * 1.25),
                           radius=int(s * 0.3), fill=body)
    draw.rectangle((cx - s * 0.17, cy + s * 0.3, cx + s * 0.17, cy + s * 0.55), fill=body)
    draw.ellipse((cx - s * 0.5, cy - s * 0.6, cx + s * 0.5, cy + s * 0.45), fill=body)
    if hat:
        draw.rounded_rectangle((cx - s * 0.75, cy - s * 0.45, cx + s * 0.75, cy - s * 0.3),
                               radius=int(s * 0.06), fill=body)
        draw.rounded_rectangle((cx - s * 0.48, cy - s * 0.95, cx + s * 0.48, cy - s * 0.35),
                               radius=int(s * 0.12), fill=body)
    if mask:
        draw.rounded_rectangle((cx - s * 0.46, cy - s * 0.2, cx + s * 0.46, cy + s * 0.05),
                               radius=int(s * 0.08), fill=mask)
        for ex in (cx - s * 0.2, cx + s * 0.2):
            draw.ellipse((ex - s * 0.1, cy - s * 0.14, ex + s * 0.1, cy - s * 0.01), fill=body)


def teacup(draw, cx, cy, s, cup, tea):
    draw.rounded_rectangle((cx - s, cy - s * 0.5, cx + s, cy + s * 0.55), radius=int(s * 0.35), fill=cup)
    draw.ellipse((cx - s * 0.9, cy - s * 0.62, cx + s * 0.9, cy - s * 0.3), fill=tea)
    draw.arc((cx + s * 0.75, cy - s * 0.35, cx + s * 1.5, cy + s * 0.35), 270, 90, fill=cup, width=int(s * 0.18))
    draw.rounded_rectangle((cx - s * 1.3, cy + s * 0.5, cx + s * 1.3, cy + s * 0.72), radius=int(s * 0.1), fill=cup)
    # steam
    for dx in (-s * 0.35, 0, s * 0.35):
        draw.arc((cx + dx - s * 0.12, cy - s * 1.3, cx + dx + s * 0.12, cy - s * 0.75), 200, 340, fill=cup, width=int(s * 0.07))


def badge(draw, cx, cy, s, fill, edge):
    pts = [(cx, cy - s), (cx + s * 0.85, cy - s * 0.65), (cx + s * 0.85, cy + s * 0.2),
           (cx, cy + s), (cx - s * 0.85, cy + s * 0.2), (cx - s * 0.85, cy - s * 0.65)]
    draw.polygon(pts, fill=fill, outline=edge)
    draw.polygon(pts, outline=edge, width=int(s * 0.08))
    # star
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = s * 0.42 if i % 2 == 0 else s * 0.18
        star.append((cx + rr * math.cos(a), cy - s * 0.1 + rr * math.sin(a)))
    draw.polygon(star, fill=edge)


def banner():
    W = H = 1080
    im = Image.new("RGB", (W, H), PLUM)
    d = ImageDraw.Draw(im)
    tweed(d, W, H, GRID, step=72)
    d.rounded_rectangle((28, 28, W - 28, H - 28), radius=48, outline=GOLD, width=10)

    centered(d, (W / 2, 60), "COLD", font("Arial Black.ttf", 170), CREAM)
    centered(d, (W / 2, 225), "CASE", font("Arial Black.ttf", 170), GOLD)

    # a teacup (the evidence) under a magnifying glass, a culprit lurking
    teacup(d, 400, 600, 110, CREAM, (120, 70, 40))
    magnifier(d, 400, 600, 190, GOLD, (120, 84, 30))
    silhouette(d, 820, 640, 130, PLUM_DEEP, hat=True, mask=RED)

    centered(d, (W / 2, 960), "Whodunnit... and with what?", font("Arial Bold.ttf", 44), CREAM)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), PLUM_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(PLUM[i] * (1 - t) + PLUM_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    tweed(d, W, H, (36, 22, 40), step=96, width=2)
    # a faint row of evidence outlines along the bottom, out of the widget's way
    f = font("Arial Bold.ttf", 30)
    for i, word in enumerate(["UMBRELLA", "TEACUP", "RECEIPT", "HAIRPIN", "POSTCARD", "MATCHBOX", "THIMBLE", "COMPASS"]):
        x = 200 + i * 200
        d.rounded_rectangle((x - 85, 1000, x + 85, 1060), radius=12, outline=(60, 40, 66), width=3)
        centered(d, (x, 1013), word, f, (78, 54, 84))
    return im


def board():
    """Central widget background: plum panel with a soft vignette and a thin
    gold frame so cream/blue text cards read clearly. 1600x900."""
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), PLUM)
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
    tweed(d, W, H, (70, 44, 74), step=80, width=1)
    d.rounded_rectangle((18, 18, W - 18, H - 18), radius=40, outline=(150, 120, 40), width=6)
    return im


def role_frame(ring):
    im = Image.new("RGB", (600, 600), PLUM)
    d = ImageDraw.Draw(im)
    d.ellipse((30, 30, 570, 570), fill=PANEL, outline=ring, width=12)
    return im, d


def role_coroner():
    im, d = role_frame(GOLD)
    # clipboard with a report
    d.rounded_rectangle((190, 120, 410, 400), radius=18, fill=CREAM)
    d.rounded_rectangle((250, 95, 350, 150), radius=14, fill=GOLD)
    for i in range(4):
        y = 185 + i * 50
        d.rounded_rectangle((220, y, 250, y + 26), radius=6, outline=INK, width=4)
        d.line([(265, y + 13), (380, y + 13)], fill=INK, width=8)
    d.line([(224, 289), (234, 303), (248, 279)], fill=GOLD, width=6)
    centered(d, (300, 440), "CORONER", font("Arial Black.ttf", 54), CREAM)
    return im


def role_culprit():
    im, d = role_frame(RED)
    silhouette(d, 300, 240, 105, INK, hat=True, mask=RED)
    centered(d, (300, 440), "CULPRIT", font("Arial Black.ttf", 54), CREAM)
    return im


def role_accomplice():
    im, d = role_frame(ORANGE)
    silhouette(d, 240, 250, 80, (70, 46, 60), hat=True)
    silhouette(d, 360, 250, 80, INK, hat=True, mask=ORANGE)
    centered(d, (300, 440), "ACCOMPLICE", font("Arial Black.ttf", 46), CREAM)
    return im


def role_witness():
    im, d = role_frame(TEAL)
    # an eye
    d.chord((130, 150, 470, 400), 200, 340, fill=CREAM)
    d.chord((130, 150, 470, 400), 20, 160, fill=CREAM)
    d.ellipse((240, 215, 360, 335), fill=TEAL)
    d.ellipse((272, 247, 328, 303), fill=INK)
    d.ellipse((300, 252, 322, 274), fill=CREAM)
    centered(d, (300, 440), "WITNESS", font("Arial Black.ttf", 54), CREAM)
    return im


def role_detective():
    im, d = role_frame(BLUE)
    magnifier(d, 265, 230, 120, BLUE, (60, 90, 130))
    centered(d, (300, 440), "DETECTIVE", font("Arial Black.ttf", 50), CREAM)
    return im


def token_badge():
    im, d = role_frame(GOLD)
    badge(d, 300, 260, 150, GOLD, CREAM)
    centered(d, (300, 440), "BADGE", font("Arial Black.ttf", 54), CREAM)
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
        "coroner": ("coroner.png", png_bytes(role_coroner()), "image/png"),
        "culprit": ("culprit.png", png_bytes(role_culprit()), "image/png"),
        "accomplice": ("accomplice.png", png_bytes(role_accomplice()), "image/png"),
        "witness": ("witness.png", png_bytes(role_witness()), "image/png"),
        "detective": ("detective.png", png_bytes(role_detective()), "image/png"),
        "badge": ("badge.png", png_bytes(token_badge()), "image/png"),
    }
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
