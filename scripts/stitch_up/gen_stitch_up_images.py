#!/usr/bin/env python3
"""Generate and upload Stitch Up's art. All flat colour, drawn with Pillow — no
third-party imagery.

  banner.png     1080x1080  storefront / welcome banner
  wallpaper.jpg  1920x1080  call background
  guide.png      W x H      transparent whiteboard overlay: a dashed "stitch line"
                            STRIP px above the bottom edge (the part of every
                            drawing that is passed on to the next artist)
  blank.png      W x H      fully transparent fallback used when a capture is
                            missing (disconnected drawer). It is uploaded to the
                            engine's own `drawings/` folder so its URL has the
                            same shape as a real whiteboard capture and the same
                            substring offsets apply.

W x H is the normalised canvas the game scales every capture to. The engine's
landscape whiteboard captures at 5:3 (657x394, 540x324 ...), the portrait one at
4:5 (730x913, 494x618 ...). VERTICAL below must match the createDrawing
`vertical` flag in gen_stitch_up.py (it reads the geometry from the assets JSON).

Uploads go to Cloudinary images/zee_games/stitch_up/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/stitch_up/stitch_up_assets.json which gen_stitch_up.py reads.

  /usr/bin/python3 scripts/stitch_up/gen_stitch_up_images.py           # generate + upload
  /usr/bin/python3 scripts/stitch_up/gen_stitch_up_images.py --local   # write files only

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
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "stitch_up_art")
OUT_JSON = os.path.join(HERE, "stitch_up_assets.json")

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
FOLDER = "images/zee_games/stitch_up"
DRAWINGS_FOLDER = "drawings"            # the engine's whiteboard-capture folder
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# ---------------------------------------------------------------- canvas geometry
VERTICAL = False                         # createDrawing vertical flag (False = 5:3 landscape)
if VERTICAL:
    W, H, STRIP = 600, 750, 60           # 4:5 portrait whiteboard
else:
    W, H, STRIP = 800, 480, 48           # 5:3 landscape whiteboard (Gartic-style)

# ---------------------------------------------------------------- palette
CREAM = (255, 244, 224)      # #FFF4E0 modal background
INK = (43, 45, 66)           # #2B2D42 text
TEAL = (42, 157, 143)        # #2A9D8F
CORAL = (231, 111, 81)       # #E76F51 border / accent
MUSTARD = (233, 196, 106)    # #E9C46A
LILAC = (179, 157, 219)
WHITE = (255, 255, 255)
STITCH = (120, 110, 100)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def dashed_line(draw, x0, x1, y, fill, width=6, dash=26, gap=16):
    x = x0
    while x < x1:
        draw.line([(x, y), (min(x + dash, x1), y)], fill=fill, width=width)
        x += dash + gap


def stitches(draw, x0, x1, y, fill, step=44, size=9, width=4):
    """little x-shaped stitches along a seam."""
    x = x0 + step // 2
    while x < x1:
        draw.line([(x - size, y - size), (x + size, y + size)], fill=fill, width=width)
        draw.line([(x - size, y + size), (x + size, y - size)], fill=fill, width=width)
        x += step


def creature(d, cx, top, scale=1.0, outline=INK):
    """A three-part stitched creature: teal head, coral torso, mustard legs."""
    s = scale
    ow = int(10 * s)
    # --- head (band 1)
    hy = top
    r = int(150 * s)
    d.ellipse((cx - r, hy, cx + r, hy + 2 * r), fill=TEAL, outline=outline, width=ow)
    # antenna
    d.line([(cx + int(60 * s), hy + int(20 * s)), (cx + int(120 * s), hy - int(70 * s))],
           fill=outline, width=ow)
    d.ellipse((cx + int(96 * s), hy - int(96 * s), cx + int(144 * s), hy - int(48 * s)),
              fill=CORAL, outline=outline, width=ow)
    # eyes
    for ex in (cx - int(60 * s), cx + int(50 * s)):
        d.ellipse((ex - int(38 * s), hy + int(90 * s), ex + int(38 * s), hy + int(166 * s)),
                  fill=WHITE, outline=outline, width=ow)
        d.ellipse((ex - int(14 * s), hy + int(118 * s), ex + int(14 * s), hy + int(146 * s)), fill=INK)
    # smile
    d.arc((cx - int(70 * s), hy + int(150 * s), cx + int(70 * s), hy + int(260 * s)),
          start=20, end=160, fill=outline, width=ow)
    # neck
    ny = hy + 2 * r
    d.rectangle((cx - int(40 * s), ny - int(10 * s), cx + int(40 * s), ny + int(30 * s)),
                fill=TEAL, outline=outline, width=ow)
    # --- torso (band 2)
    ty = ny + int(30 * s)
    tw, th = int(190 * s), int(260 * s)
    d.rounded_rectangle((cx - tw, ty, cx + tw, ty + th), radius=int(40 * s), fill=CORAL,
                        outline=outline, width=ow)
    # arms
    d.line([(cx - tw, ty + int(50 * s)), (cx - tw - int(110 * s), ty + int(150 * s))], fill=outline, width=ow + 8)
    d.line([(cx - tw, ty + int(50 * s)), (cx - tw - int(110 * s), ty + int(150 * s))], fill=CORAL, width=ow)
    d.line([(cx + tw, ty + int(50 * s)), (cx + tw + int(110 * s), ty - int(60 * s))], fill=outline, width=ow + 8)
    d.line([(cx + tw, ty + int(50 * s)), (cx + tw + int(110 * s), ty - int(60 * s))], fill=CORAL, width=ow)
    # buttons
    for by in (ty + int(70 * s), ty + int(135 * s), ty + int(200 * s)):
        d.ellipse((cx - int(18 * s), by - int(18 * s), cx + int(18 * s), by + int(18 * s)),
                  fill=MUSTARD, outline=outline, width=max(2, ow // 2))
    # --- legs (band 3)
    ly = ty + th
    for lx in (cx - int(90 * s), cx + int(90 * s)):
        d.rectangle((lx - int(34 * s), ly - int(10 * s), lx + int(34 * s), ly + int(190 * s)),
                    fill=MUSTARD, outline=outline, width=ow)
        # sneaker
        d.rounded_rectangle((lx - int(70 * s), ly + int(160 * s), lx + int(70 * s), ly + int(230 * s)),
                            radius=int(30 * s), fill=LILAC, outline=outline, width=ow)
    return ny + int(10 * s), ly   # the two seam heights


def banner():
    S = 1080
    im = Image.new("RGB", (S, S), CREAM)
    d = ImageDraw.Draw(im)
    # faint dotted paper grid
    for y in range(40, S, 40):
        for x in range(40, S, 40):
            d.point((x, y), fill=(232, 220, 196))
    d.rounded_rectangle((26, 26, S - 26, S - 26), radius=54, outline=CORAL, width=12)

    centered(d, (S / 2, 52), "STITCH UP", font("Arial Black.ttf", 132), INK)
    seam1, seam2 = creature(d, S // 2, 300, scale=0.72)
    # seams across the whole card, behind nothing (drawn on top for legibility)
    for y in (seam1, seam2):
        dashed_line(d, 80, S - 80, y, STITCH, width=6)
        stitches(d, 80, S - 80, y, CORAL)
    centered(d, (S / 2, S - 118), "head + torso + legs, three artists, one creature",
             font("Arial Bold.ttf", 38), INK)
    return im


def wallpaper():
    W_, H_ = 1920, 1080
    im = Image.new("RGB", (W_, H_), (250, 240, 222))
    d = ImageDraw.Draw(im)
    # soft vertical gradient to a slightly deeper cream at the bottom
    for y in range(H_):
        t = y / H_
        c = tuple(int((250, 240, 222)[i] * (1 - t) + (240, 224, 198)[i] * t) for i in range(3))
        d.line([(0, y), (W_, y)], fill=c)
    # very faint stitch seams
    seam = (232, 214, 186)
    for y in (300, 620, 940):
        dashed_line(d, 0, W_, y, seam, width=4, dash=30, gap=22)
    # two ghost creatures at low contrast
    ghost = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    creature(gd, 260, 150, scale=0.9, outline=(200, 180, 150))
    creature(gd, 1680, 320, scale=0.7, outline=(200, 180, 150))
    ghost = Image.eval(ghost, lambda v: v)          # keep as is
    alpha = ghost.getchannel("A").point(lambda a: int(a * 0.22))
    ghost.putalpha(alpha)
    im.paste(ghost, (0, 0), ghost)
    return im


def guide():
    """Transparent canvas overlay: dashed stitch line + a whisper-faint band
    marking the STRIP that gets passed on."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = H - STRIP
    d.rectangle((0, y, W, H), fill=(120, 120, 120, 14))
    x = 0
    while x < W:
        d.line([(x, y), (min(x + 16, W), y)], fill=(150, 150, 150, 210), width=3)
        x += 26
    return im


def blank():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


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
    files["guide"] = ("guide.png", png_bytes(guide()), "image/png", FOLDER)
    files["blank"] = ("stitch_up_blank.png", png_bytes(blank()), "image/png", DRAWINGS_FOLDER)

    for alias, (fname, data, _, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-22s %7d B" % (fname, len(data)))
    if args.local:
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
    out["_geometry"] = {"vertical": VERTICAL, "w": W, "h": H, "strip": STRIP}
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
