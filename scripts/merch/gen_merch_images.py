#!/usr/bin/env python3
"""Generate and upload Merch's art. All flat colour, drawn with Pillow — no
third-party imagery.

  banner.png     1080x1080  storefront / welcome banner
  wallpaper.jpg  1920x1080  call background
  shirt.png      800x800    the blank tee every shirt composite is built on
                            (a white tee on a mint backdrop; the drawing goes on
                            the chest, the slogan below it — see GEOMETRY)
  triptych.png   1200x480   the "pick a design" board: three panels labelled A/B/C
                            that the three dealt drawings are overlaid on
  versus.png     1760x900   the bracket board: LEFT and RIGHT slots + a VS badge;
                            two full shirt composites are overlaid on it
  blank.png      800x480    the "no design" fallback used when a capture is
                            missing (disconnected drawer). It is uploaded to the
                            engine's own `drawings/` folder so its URL has the
                            same shape as a real whiteboard capture and the same
                            substring offsets apply (Stitch Up pattern).

Whiteboard captures are RGBA PNGs with a TRANSPARENT background (verified on
real captures in the drawings/ folder), so a drawing overlays straight onto the
tee. Landscape captures are 5:3 (657x394, 540x324 ...); the chest slot is 5:3.

Uploads go to Cloudinary images/zee_games/merch/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/merch/merch_assets.json which gen_merch.py reads (it also carries the
composite geometry so the URL templates and the art never drift apart).

  /usr/bin/python3 scripts/merch/gen_merch_images.py           # generate + upload
  /usr/bin/python3 scripts/merch/gen_merch_images.py --local   # write files only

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
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "merch_art")
OUT_JSON = os.path.join(HERE, "merch_assets.json")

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
FOLDER = "images/zee_games/merch"
DRAWINGS_FOLDER = "drawings"            # the engine's whiteboard-capture folder
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# ---------------------------------------------------------------- geometry
# Whiteboard capture (landscape, 5:3) normalised size used for the blank fallback.
CAP_W, CAP_H = 800, 480
# Shirt composite canvas and the two slots on it (all in shirt.png pixels).
SHIRT = 800
PRINT_W, PRINT_H = 360, 216          # chest print slot (5:3, matches the captures)
PRINT_Y = 232                        # top of the print slot (g_north offset)
TEXT_W = 370                         # slogan wrap width
TEXT_Y = 475                         # top of the slogan block (g_north offset)
TEXT_SIZE = 38
# Triptych: three panels, drawings fit into DRW x DRH boxes at g_north offsets
TRI_W, TRI_H = 1200, 480
TRI_DRW, TRI_DRH = 340, 204
TRI_Y = 150
TRI_X = [-380, 0, 380]
# Versus board: two 800x800 shirt composites at these top-left corners
VS_W, VS_H = 1760, 900
VS_LEFT = (30, 80)
VS_RIGHT = (930, 80)

# ---------------------------------------------------------------- palette
CREAM = (253, 246, 227)      # #FDF6E3 modal background
INK = (31, 41, 55)           # #1F2937 text
PINK = (230, 57, 118)        # #E63976 border / accent
MINT = (168, 230, 207)       # #A8E6CF backdrop behind the tee
MINT_DEEP = (120, 200, 170)
SUN = (255, 209, 102)        # #FFD166
SKY = (94, 176, 230)
WHITE = (255, 255, 255)
GREY = (140, 140, 140)
LIGHT = (225, 225, 225)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def tee(d, ox, oy, s, fill=WHITE, outline=INK, width=8):
    """A T-shirt silhouette inside an s x s box whose top-left is (ox, oy)."""
    def p(x, y):
        return (ox + x * s, oy + y * s)
    body = [p(0.22, 0.19), p(0.38, 0.10), p(0.62, 0.10), p(0.78, 0.19),
            p(0.97, 0.33), p(0.87, 0.49), p(0.78, 0.44), p(0.78, 0.94),
            p(0.22, 0.94), p(0.22, 0.44), p(0.13, 0.49), p(0.03, 0.33)]
    d.polygon(body, fill=fill, outline=outline)
    # thick outline (polygon outline is 1px)
    d.line(body + [body[0]], fill=outline, width=width, joint="curve")
    # collar
    d.chord((p(0.38, 0.02)[0], p(0.38, 0.02)[1], p(0.62, 0.18)[0], p(0.62, 0.18)[1]),
            start=0, end=180, fill=fill, outline=outline, width=width)
    # sleeve seams
    d.line([p(0.22, 0.44), p(0.22, 0.36)], fill=outline, width=max(2, width // 2))
    d.line([p(0.78, 0.44), p(0.78, 0.36)], fill=outline, width=max(2, width // 2))


def doodle_star(d, cx, cy, r, fill, outline, width=6):
    import math
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)
    d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def banner():
    S = 1080
    im = Image.new("RGB", (S, S), CREAM)
    d = ImageDraw.Draw(im)
    # faint dotted grid
    for y in range(40, S, 40):
        for x in range(40, S, 40):
            d.point((x, y), fill=(230, 220, 200))
    d.rounded_rectangle((26, 26, S - 26, S - 26), radius=54, outline=PINK, width=12)
    centered(d, (S / 2, 48), "MERCH", font("Arial Black.ttf", 150), INK)
    # a mint blob behind the tee
    d.ellipse((190, 250, 890, 950), fill=MINT)
    tee(d, 200, 260, 680, fill=WHITE, outline=INK, width=10)
    # the print: a sun doodle + a slogan
    doodle_star(d, 540, 470, 95, SUN, INK, width=8)
    d.ellipse((510, 440, 570, 500), fill=WHITE, outline=INK, width=6)
    d.ellipse((528, 458, 552, 482), fill=INK)
    centered(d, (540, 590), "MY OTHER SHIRT", font("Arial Bold.ttf", 46), INK)
    centered(d, (540, 640), "IS ALSO A SHIRT", font("Arial Bold.ttf", 46), INK)
    centered(d, (S / 2, S - 118), "draw it, caption it, vote it to the top",
             font("Arial Bold.ttf", 38), INK)
    return im


def wallpaper():
    W_, H_ = 1920, 1080
    im = Image.new("RGB", (W_, H_), (232, 246, 240))
    d = ImageDraw.Draw(im)
    for y in range(H_):
        t = y / H_
        c = tuple(int((236, 248, 242)[i] * (1 - t) + (210, 236, 226)[i] * t) for i in range(3))
        d.line([(0, y), (W_, y)], fill=c)
    # a row of ghost tees along a washing line
    line_y = 180
    d.line([(0, line_y), (W_, line_y)], fill=(190, 216, 206), width=6)
    ghost = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    for i, x in enumerate(range(-60, W_, 330)):
        gd.line([(x + 140, line_y), (x + 140, line_y + 40)], fill=(150, 190, 175, 255), width=5)
        tee(gd, x, line_y + 40, 280, fill=(255, 255, 255, 255), outline=(150, 190, 175, 255), width=6)
    alpha = ghost.getchannel("A").point(lambda a: int(a * 0.45))
    ghost.putalpha(alpha)
    im.paste(ghost, (0, 0), ghost)
    return im


def shirt():
    """The blank tee every composite starts from."""
    im = Image.new("RGB", (SHIRT, SHIRT), MINT)
    d = ImageDraw.Draw(im)
    # subtle darker rim so the card reads as a card
    d.rectangle((0, 0, SHIRT - 1, SHIRT - 1), outline=MINT_DEEP, width=6)
    tee(d, 40, 40, 720, fill=WHITE, outline=INK, width=9)
    return im


def triptych():
    im = Image.new("RGB", (TRI_W, TRI_H), CREAM)
    d = ImageDraw.Draw(im)
    f = font("Arial Black.ttf", 64)
    for letter, off in zip("ABC", TRI_X):
        cx = TRI_W // 2 + off
        centered(d, (cx, 30), letter, f, PINK)
        d.rounded_rectangle((cx - 190, 120, cx + 190, 420), radius=24, fill=WHITE, outline=INK, width=6)
    return im


def versus():
    im = Image.new("RGB", (VS_W, VS_H), CREAM)
    d = ImageDraw.Draw(im)
    f = font("Arial Black.ttf", 56)
    lx, ly = VS_LEFT
    rx, ry = VS_RIGHT
    centered(d, (lx + SHIRT / 2, 10), "LEFT", f, INK)
    centered(d, (rx + SHIRT / 2, 10), "RIGHT", f, INK)
    for x, y in (VS_LEFT, VS_RIGHT):
        d.rounded_rectangle((x - 8, y - 8, x + SHIRT + 8, y + SHIRT + 8), radius=20, fill=INK)
    # VS badge in the gutter
    cx, cy = VS_W // 2, VS_H // 2 + 40
    d.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=PINK, outline=INK, width=5)
    centered(d, (cx, cy - 26), "VS", font("Arial Black.ttf", 40), WHITE)
    return im


def blank():
    """Fallback 'design' for a missing capture: transparent, with a faint doodle."""
    im = Image.new("RGBA", (CAP_W, CAP_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((300, 90, 500, 290), outline=(160, 160, 160, 255), width=10)
    d.ellipse((350, 150, 380, 180), fill=(160, 160, 160, 255))
    d.ellipse((420, 150, 450, 180), fill=(160, 160, 160, 255))
    d.line([(350, 230), (450, 230)], fill=(160, 160, 160, 255), width=10)
    centered(d, (400, 320), "(no design)", font("Arial Bold.ttf", 40), (160, 160, 160, 255))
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
    files["shirt"] = ("shirt.png", png_bytes(shirt()), "image/png", FOLDER)
    files["triptych"] = ("triptych.png", png_bytes(triptych()), "image/png", FOLDER)
    files["versus"] = ("versus.png", png_bytes(versus()), "image/png", FOLDER)
    files["blank"] = ("merch_blank.png", png_bytes(blank()), "image/png", DRAWINGS_FOLDER)

    for alias, (fname, data, _, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-18s %7d B" % (fname, len(data)))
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
    out["_geometry"] = {
        "cap_w": CAP_W, "cap_h": CAP_H, "shirt": SHIRT,
        "print_w": PRINT_W, "print_h": PRINT_H, "print_y": PRINT_Y,
        "text_w": TEXT_W, "text_y": TEXT_Y, "text_size": TEXT_SIZE,
        "tri_drw": TRI_DRW, "tri_drh": TRI_DRH, "tri_y": TRI_Y, "tri_x": TRI_X,
        "vs_left": list(VS_LEFT), "vs_right": list(VS_RIGHT),
    }
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
