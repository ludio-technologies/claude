#!/usr/bin/env python3
"""Generate and upload Photocopy's art. All flat colour, drawn with Pillow — no
third-party imagery.

  banner.png     1680x1200  storefront / welcome banner (7:5 games-page spec)
  wallpaper.jpg  1920x1080  call background
  album3.png     1760x1188  album base: 2x2 grid, 3 labelled slots + logo cell
  album4.png     1760x1188  album base: 2x2 grid, 4 labelled slots
  album5.png     2640x1188  album base: 3x2 grid, 5 labelled slots + logo cell
  missing.png    800x480    "PAPER JAM" placeholder used when a capture is missing
                            (disconnected drawer). Uploaded to the engine's own
                            `drawings/` folder so its URL has the same shape as a
                            real whiteboard capture and the same substring offsets
                            apply (public id drawings/photocopy_missing).

The album bases are the BOTTOM layer of every chain composite: the captured
drawings are overlaid onto the white slots with Cloudinary `l_drawings:<id>/
c_pad,w_800,h_480,b_white/fl_layer_apply,g_north_west,x_,y_` (see
gen_photocopy.py, which reads the slot positions from photocopy_assets.json).

CELL_W x CELL_H is the normalised size every capture is padded to. The engine's
landscape whiteboard captures at 5:3 (657x394, 540x324 ...), the portrait one at
4:5 (730x913, 494x618 ...). VERTICAL below must match the createDrawing
`vertical` flag in gen_photocopy.py (it reads the geometry from the assets JSON).

Uploads go to Cloudinary images/zee_games/photocopy/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/photocopy/photocopy_assets.json which gen_photocopy.py reads.

  /usr/bin/python3 scripts/photocopy/gen_photocopy_images.py           # generate + upload
  /usr/bin/python3 scripts/photocopy/gen_photocopy_images.py --local   # write files only

(/usr/bin/python3 is the interpreter with Pillow on this machine.)
"""
import argparse
import hashlib
import io
import json
import math
import os
import random
import sys
import time
import urllib.request
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "photocopy_art")
OUT_JSON = os.path.join(HERE, "photocopy_assets.json")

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
FOLDER = "images/zee_games/photocopy"
DRAWINGS_FOLDER = "drawings"            # the engine's whiteboard-capture folder
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# ---------------------------------------------------------------- canvas geometry
VERTICAL = True                          # createDrawing vertical flag (True = 4:5 portrait; Ankit 2026-10-15)
if VERTICAL:
    CELL_W, CELL_H = 600, 750            # 4:5 portrait whiteboard
else:
    CELL_W, CELL_H = 800, 480            # 5:3 landscape whiteboard

MARGIN = 40        # outer margin
GAP_X = 80         # horizontal gap between slots (holds the arrow)
GAP_Y = 36         # vertical gap between rows
LABEL = 56         # label band above each slot
ALBUMS = {3: 2, 4: 2, 5: 3}              # steps -> columns (always 2 rows)

# ---------------------------------------------------------------- palette
PAPER = (244, 246, 248)      # #F4F6F8 modal background
INK = (27, 31, 36)           # #1B1F24 text
CYAN = (0, 180, 216)         # #00B4D8 border / accent (copier glow)
MAGENTA = (247, 37, 133)     # #F72585
YELLOW = (255, 214, 10)      # #FFD60A
GREY = (120, 128, 136)
LIGHT = (233, 238, 243)
WHITE = (255, 255, 255)
FRAME = (60, 66, 72)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def arrow(d, x0, x1, y, fill, width=8, head=18):
    d.line([(x0, y), (x1 - head, y)], fill=fill, width=width)
    d.polygon([(x1, y), (x1 - head - 6, y - head * 0.8), (x1 - head - 6, y + head * 0.8)], fill=fill)


# ---------------------------------------------------------------- doodles
def wobbly_cat(d, cx, cy, r, wobble, seed, ink=INK, width=8):
    """A cat face drawn from memory: `wobble` in 0..1 jitters every point and
    drops details, so a row of these reads as a degrading photocopy chain."""
    rnd = random.Random(seed)

    def j(x, y, k=1.0):
        a = wobble * r * 0.28 * k
        return (x + rnd.uniform(-a, a), y + rnd.uniform(-a, a))

    # head as a jittered polygon
    pts = []
    n = 28
    for i in range(n):
        t = 2 * math.pi * i / n
        rr = r * (1 + wobble * rnd.uniform(-0.18, 0.18))
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    d.line(pts + [pts[0]], fill=ink, width=width, joint="curve")
    # ears
    for sx in (-1, 1):
        base1 = j(cx + sx * r * 0.35, cy - r * 0.92)
        tip = j(cx + sx * r * 0.85, cy - r * 1.55, 1.6)
        base2 = j(cx + sx * r * 0.95, cy - r * 0.35)
        d.line([base1, tip, base2], fill=ink, width=width)
    # eyes
    er = r * 0.12 * (1 + wobble * 0.8)
    for sx in (-1, 1):
        ex, ey = j(cx + sx * r * 0.38, cy - r * 0.15)
        if wobble < 0.75:
            d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=ink)
        else:
            d.line([(ex - er, ey - er), (ex + er, ey + er)], fill=ink, width=width - 2)
            d.line([(ex - er, ey + er), (ex + er, ey - er)], fill=ink, width=width - 2)
    # nose + mouth
    nx, ny = j(cx, cy + r * 0.2)
    d.polygon([(nx - r * 0.1, ny - r * 0.06), (nx + r * 0.1, ny - r * 0.06), (nx, ny + r * 0.1)], fill=MAGENTA)
    if wobble < 0.9:
        m0 = j(cx - r * 0.3, cy + r * 0.45)
        m1 = j(cx, cy + r * 0.32)
        m2 = j(cx + r * 0.3, cy + r * 0.45)
        d.line([m0, (nx, ny + r * 0.1), m2] if wobble > 0.5 else [m0, m1, m2], fill=ink, width=width - 2)
    # whiskers (dropped as the copy degrades)
    n_whisk = 3 if wobble < 0.3 else (2 if wobble < 0.6 else 1)
    for sx in (-1, 1):
        for k in range(n_whisk):
            y0 = cy + r * (0.15 + 0.15 * k)
            d.line([j(cx + sx * r * 0.45, y0), j(cx + sx * r * 1.35, y0 + (k - 1) * r * 0.12, 1.4)],
                   fill=ink, width=max(3, width - 4))


def sheet(im, x, y, w, h, angle, wobble, seed, shadow=True):
    """A white sheet of paper with a wobbly cat on it, rotated by `angle`."""
    pad = 40
    s = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    if shadow:
        d.rounded_rectangle((pad + 10, pad + 12, pad + w + 10, pad + h + 12), radius=10, fill=(0, 0, 0, 40))
    d.rounded_rectangle((pad, pad, pad + w, pad + h), radius=10, fill=WHITE, outline=FRAME, width=5)
    wobbly_cat(d, pad + w / 2, pad + h * 0.55, min(w, h) * 0.27, wobble, seed, width=max(5, w // 40))
    s = s.rotate(angle, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(s, (int(x - s.width / 2), int(y - s.height / 2)))


def copier(d, x, y, w, ink=INK):
    """A flat photocopier: body, lid, glowing glass strip, output tray."""
    h = int(w * 0.62)
    d.rounded_rectangle((x, y + h * 0.28, x + w, y + h), radius=int(w * 0.05), fill=(214, 220, 226), outline=ink, width=10)
    # lid
    d.rounded_rectangle((x + w * 0.08, y, x + w * 0.92, y + h * 0.3), radius=int(w * 0.04), fill=(180, 188, 196), outline=ink, width=10)
    # glass glow
    d.rectangle((x + w * 0.14, y + h * 0.3, x + w * 0.86, y + h * 0.36), fill=CYAN)
    # control panel
    d.rounded_rectangle((x + w * 0.62, y + h * 0.45, x + w * 0.9, y + h * 0.6), radius=12, fill=INK)
    for i, c in enumerate((CYAN, MAGENTA, YELLOW)):
        bx = x + w * (0.66 + i * 0.075)
        d.ellipse((bx, y + h * 0.49, bx + w * 0.045, y + h * 0.49 + w * 0.045), fill=c)
    # output tray
    d.rectangle((x - w * 0.14, y + h * 0.66, x + w * 0.1, y + h * 0.72), fill=(150, 158, 166), outline=ink, width=8)
    # feet
    for fx in (x + w * 0.12, x + w * 0.8):
        d.rectangle((fx, y + h, fx + w * 0.08, y + h * 1.06), fill=ink)


def banner():
    """1680x1200 (7:5), the games-page banner spec (Ankit 2026-10-13): the paper grid bleeds to every edge,
    no frame on the canvas edge, and the title and art sit inside the tile safe zone x 170..1510,
    y 90..1110 (check with scripts/preview_tiles.py)."""
    W_, H_ = 1680, 1200
    im = Image.new("RGBA", (W_, H_), PAPER + (255,))
    d = ImageDraw.Draw(im)
    # faint copy-paper grid, full bleed
    for yy in range(40, H_, 40):
        d.line([(0, yy), (W_, yy)], fill=(232, 236, 240), width=1)
    for xx in range(40, W_, 40):
        d.line([(xx, 0), (xx, H_)], fill=(232, 236, 240), width=1)
    centered(d, (W_ / 2, 120), "PHOTOCOPY", font("Arial Black.ttf", 150), INK)

    copier(d, 330, 470, 470)
    # sheets flying out, each a worse copy of the last
    sheet(im, 1050, 420, 300, 204, 8, 0.0, 1)
    sheet(im, 1150, 660, 300, 204, -6, 0.45, 2)
    sheet(im, 1050, 900, 300, 204, 5, 0.95, 3)
    d = ImageDraw.Draw(im)
    # arrows: copier -> sheet 1, then down the chain
    arrow(d, 830, 905, 560, MAGENTA, width=12, head=24)
    for x0, y0, x1, y1 in ((1290, 520, 1330, 560), (1290, 770, 1250, 800)):
        d.line([(x0, y0), (x1, y1)], fill=MAGENTA, width=12)
        d.polygon([(x1, y1 + 24), (x1 - 18, y1 - 2), (x1 + 18, y1 - 2)], fill=MAGENTA)
    centered(d, (W_ / 2, 1035), "glimpse it, then draw it from memory", font("Arial Bold.ttf", 44), INK)
    return im.convert("RGB")


def wallpaper():
    W_, H_ = 1920, 1080
    im = Image.new("RGBA", (W_, H_), (240, 243, 246, 255))
    d = ImageDraw.Draw(im)
    for yy in range(H_):
        t = yy / H_
        c = tuple(int((240, 243, 246)[i] * (1 - t) + (222, 229, 236)[i] * t) for i in range(3))
        d.line([(0, yy), (W_, yy)], fill=c + (255,))
    # faint diagonal "COPY" watermarks
    wm = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wm)
    f = font("Arial Black.ttf", 110)
    for row in range(-1, 7):
        for col in range(-1, 6):
            wd.text((col * 420 + (row % 2) * 210, row * 210), "COPY", font=f, fill=(150, 165, 180, 22))
    wm = wm.rotate(-18, resample=Image.BICUBIC)
    im.alpha_composite(wm)
    # a few ghost sheets, low contrast
    ghost = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    sheet(ghost, 260, 250, 300, 200, 10, 0.0, 11, shadow=False)
    sheet(ghost, 1680, 300, 300, 200, -8, 0.6, 12, shadow=False)
    sheet(ghost, 1560, 880, 300, 200, 6, 1.0, 13, shadow=False)
    alpha = ghost.getchannel("A").point(lambda a: int(a * 0.28))
    ghost.putalpha(alpha)
    im.alpha_composite(ghost)
    return im.convert("RGB")


def album_geometry(steps):
    cols = ALBUMS[steps]
    W_ = 2 * MARGIN + cols * CELL_W + (cols - 1) * GAP_X
    H_ = 2 * MARGIN + 2 * (LABEL + CELL_H) + GAP_Y
    slots = []
    for k in range(steps):
        col, row = k % cols, k // cols
        x = MARGIN + col * (CELL_W + GAP_X)
        y = MARGIN + LABEL + row * (LABEL + CELL_H + GAP_Y)
        slots.append([x, y])
    return cols, W_, H_, slots


def album(steps):
    cols, W_, H_, slots = album_geometry(steps)
    im = Image.new("RGB", (W_, H_), LIGHT)
    d = ImageDraw.Draw(im)
    lf = font("Arial Black.ttf", 32)
    for k, (x, y) in enumerate(slots):
        label = "ORIGINAL" if k == 0 else "COPY %d" % k
        # label band (sits fully above the frame)
        d.rounded_rectangle((x, y - LABEL + 2, x + 250, y - 12), radius=10, fill=INK if k == 0 else CYAN)
        centered(d, (x + 125, y - LABEL + 4), label, lf, WHITE)
        # slot frame (white paper)
        d.rectangle((x - 6, y - 6, x + CELL_W + 6, y + CELL_H + 6), fill=FRAME)
        d.rectangle((x, y, x + CELL_W, y + CELL_H), fill=WHITE)
        # arrow to the next slot in the same row; the labels carry the order across rows
        if k + 1 < steps and (k + 1) % cols != 0:
            arrow(d, x + CELL_W + 14, x + CELL_W + GAP_X - 12, y + CELL_H / 2, MAGENTA, width=10, head=22)
    # logo cell(s) for the empty grid positions
    total = cols * 2
    for k in range(steps, total):
        col, row = k % cols, k // cols
        x = MARGIN + col * (CELL_W + GAP_X)
        y = MARGIN + LABEL + row * (LABEL + CELL_H + GAP_Y)
        copier(d, x + CELL_W * 0.3, y + CELL_H * 0.12, CELL_W * 0.4)
        centered(d, (x + CELL_W / 2, y + CELL_H * 0.66), "PHOTOCOPY", font("Arial Black.ttf", 64), INK)
        centered(d, (x + CELL_W / 2, y + CELL_H * 0.84), "glimpse it, then draw it from memory", font("Arial Bold.ttf", 26), GREY)
    return im, slots


def missing():
    im = Image.new("RGB", (CELL_W, CELL_H), WHITE)
    d = ImageDraw.Draw(im)
    # dashed border
    step = 28
    for x in range(12, CELL_W - 12, step):
        d.line([(x, 12), (min(x + 14, CELL_W - 12), 12)], fill=GREY, width=4)
        d.line([(x, CELL_H - 12), (min(x + 14, CELL_W - 12), CELL_H - 12)], fill=GREY, width=4)
    for y in range(12, CELL_H - 12, step):
        d.line([(12, y), (12, min(y + 14, CELL_H - 12))], fill=GREY, width=4)
        d.line([(CELL_W - 12, y), (CELL_W - 12, min(y + 14, CELL_H - 12))], fill=GREY, width=4)
    # sized and wrapped by the canvas WIDTH so it fits the portrait whiteboard as well as the landscape one
    title = ["PAPER", "JAM"] if VERTICAL else ["PAPER JAM"]
    sub = ["nothing came through", "this time -", "draw anything you like!"] if VERTICAL else \
          ["nothing came through this time -", "draw anything you like!"]
    tf = font("Arial Black.ttf", int(CELL_W * (0.2 if VERTICAL else 0.12)))
    sf = font("Arial Bold.ttf", int(CELL_W * (0.06 if VERTICAL else 0.042)))
    y = CELL_H * 0.2
    for line in title:
        centered(d, (CELL_W / 2, y), line, tf, MAGENTA)
        y += tf.size * 1.1
    y += CELL_H * 0.06
    for line in sub:
        centered(d, (CELL_W / 2, y), line, sf, GREY)
        y += sf.size * 1.35
    return im


# -------------------------------------------------------------------- upload
def sign(params):
    src = "&".join("%s=%s" % (k, params[k]) for k in sorted(params)) + SECRET
    return hashlib.sha1(src.encode()).hexdigest()


def upload(data, folder, public_id, filename, content_type):
    ts = str(int(time.time()))
    params = {"folder": folder, "invalidate": "true", "overwrite": "true",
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
    # a 'rendered' text chunk makes every run byte-different so re-uploads
    # really replace the stored asset (Cloudinary de-duplicates identical bytes)
    from PIL import PngImagePlugin
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(time.time()))
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    files["banner"] = ("banner.png", png_bytes(banner()), "image/png", FOLDER)
    b = io.BytesIO()
    wallpaper().save(b, "JPEG", quality=88)
    files["wallpaper"] = ("wallpaper.jpg", b.getvalue(), "image/jpeg", FOLDER)
    slots_by_steps = {}
    for steps in sorted(ALBUMS):
        im, slots = album(steps)
        files["album%d" % steps] = ("album%d.png" % steps, png_bytes(im), "image/png", FOLDER)
        slots_by_steps[str(steps)] = {"slots": slots, "width": im.width, "height": im.height}
    files["missing"] = ("photocopy_missing.png", png_bytes(missing()), "image/png", DRAWINGS_FOLDER)

    for alias, (fname, data, _, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-24s %8d B" % (fname, len(data)))
    geometry = {"vertical": VERTICAL, "cell_w": CELL_W, "cell_h": CELL_H, "albums": slots_by_steps}
    if args.local:
        json.dump({"_geometry": geometry}, open(os.path.join(ART, "geometry_local.json"), "w"), indent=1)
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, (fname, data, ctype, folder) in files.items():
        public_id = os.path.splitext(fname)[0]
        res = upload(data, folder, public_id, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, folder, public_id, ext)      # version-less
        live = fetch(res["secure_url"])                            # versioned = true origin bytes
        out[alias] = {"url": url, "bytes": len(data), "sha1": hashlib.sha1(live).hexdigest()[:12],
                      "secure_url": res["secure_url"], "public_id": res["public_id"],
                      "width": res.get("width"), "height": res.get("height")}
        ok = hashlib.sha1(live).hexdigest() == hashlib.sha1(data).hexdigest()
        print("%-10s -> %s  (%s %sx%s, live bytes %s)" % (
            alias, url, res.get("format"), res.get("width"), res.get("height"),
            "match" if ok else "DIFFER"))
    out["_geometry"] = geometry
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
