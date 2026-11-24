#!/usr/bin/env python3
"""Generate and upload Main Event's art. All flat colour, drawn with Pillow — no
third-party imagery.

  banner.png        1080x1080  storefront / welcome banner
  wallpaper.jpg     1920x1080  call background (dim arena, two spotlights)
  champ_canvas.png  800x480    the CHAMPION artist's whiteboard background: a
                               title panel on the LEFT (the title itself is a
                               Cloudinary text layer added per matchup) and a
                               blank white drawing zone on the RIGHT
  chal_canvas.png   800x480    the CHALLENGER artist's whiteboard background:
                               a "BEAT THIS" panel on the LEFT holding the
                               champion's drawing (layered in per matchup) and
                               a blank drawing zone on the RIGHT
  versus.png        1600x960   the versus board: title band, CHAMPION and
                               CHALLENGER slots, VS badge; the two fighters and
                               the title are layered on per matchup
  blank.png         800x480    the "(no fighter)" fallback for a missing
                               capture (disconnected artist). Uploaded to the
                               engine's own `drawings/` folder so its URL has
                               the same shape as a real whiteboard capture and
                               the same substring offsets apply (Stitch Up / Merch)

Both canvases split the 5:3 whiteboard down the middle: everything the artist
must see (title / opponent) sits in the LEFT half, the artist draws in the RIGHT
half, and every composite takes only the right half of the capture
(`c_crop,w_0.5,g_east`) — which also strips the title off the champion's capture
before the challenger sees it. A capture includes the defaultImage (Stitch Up /
Contour), so the panel edge stops at 47% to leave a margin for the 50% crop.

Uploads go to Cloudinary images/zee_games/main_event/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/main_event/main_event_assets.json which gen_main_event.py reads (it
also carries the composite geometry so the URL templates and the art never
drift apart).

  /usr/bin/python3 scripts/main_event/gen_main_event_images.py           # generate + upload
  /usr/bin/python3 scripts/main_event/gen_main_event_images.py --local   # write files only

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
ART = os.path.join(HERE, "main_event_art")
OUT_JSON = os.path.join(HERE, "main_event_assets.json")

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
FOLDER = "images/zee_games/main_event"
DRAWINGS_FOLDER = "drawings"            # the engine's whiteboard-capture folder
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# ---------------------------------------------------------------- geometry
# Whiteboard canvas (landscape, 5:3). Both canvases are this size.
CAP_W, CAP_H = 800, 480
PANEL_W = 376                        # left panel ends here (< 50% of CAP_W)
DIVIDER = (378, 386)                 # dark divider strip, still inside the left half
# champion canvas: the title text layer is centred in the left panel
CHAMP_TITLE_Y = 150                  # g_north y offset of the title layer
CHAMP_TITLE_W = 330                  # wrap width of the title layer
CHAMP_TITLE_SIZE = 36
CHAMP_TITLE_X = PANEL_W // 2 - CAP_W // 2      # g_north x offset (panel centre - image centre)
# challenger canvas: the champion's crop is padded into this slot
CHAL_SLOT = (38, 80, 300, 360)       # x, y, w, h
# fighter crop = right half of a capture, padded to FIGHTER_W x FIGHTER_H
FIGHTER_W, FIGHTER_H = 400, 480
# versus board
VS_W, VS_H = 1600, 960
VS_TITLE_Y = 70                      # g_north y offset of the title layer
VS_TITLE_W = 1400
VS_TITLE_SIZE = 64
VS_SLOT_W, VS_SLOT_H = 560, 610
VS_LEFT = (120, 300)
VS_RIGHT = (920, 300)

# ---------------------------------------------------------------- palette
CREAM = (255, 247, 230)      # #FFF7E6 modal background
INK = (30, 33, 64)           # #1E2140 text
RED = (217, 67, 47)          # #D9432F border / accent
GOLD = (224, 168, 46)        # #E0A82E belt
GOLD_DEEP = (176, 124, 20)
NAVY = (24, 28, 58)
WHITE = (255, 255, 255)
GREY = (150, 150, 150)
ROPE = (200, 60, 60)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def star(d, cx, cy, r, fill, outline=None, width=3):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def belt(d, cx, cy, w, h, outline_w=6):
    """A championship belt: red strap, gold centre plate with a star, two side plates."""
    strap_h = int(h * 0.45)
    d.rounded_rectangle((cx - w / 2, cy - strap_h / 2, cx + w / 2, cy + strap_h / 2),
                        radius=strap_h // 2, fill=RED, outline=INK, width=outline_w)
    # side plates
    sp = int(h * 0.42)
    for sx in (cx - w * 0.30, cx + w * 0.30):
        d.ellipse((sx - sp / 2, cy - sp / 2, sx + sp / 2, cy + sp / 2), fill=GOLD, outline=INK, width=outline_w)
        d.ellipse((sx - sp / 4, cy - sp / 4, sx + sp / 4, cy + sp / 4), fill=GOLD_DEEP)
    # centre plate
    pw, ph = int(w * 0.34), h
    d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2),
                        radius=ph // 5, fill=GOLD, outline=INK, width=outline_w)
    d.rounded_rectangle((cx - pw / 2 + ph * 0.12, cy - ph / 2 + ph * 0.12,
                         cx + pw / 2 - ph * 0.12, cy + ph / 2 - ph * 0.12),
                        radius=ph // 6, outline=GOLD_DEEP, width=max(2, outline_w // 2))
    star(d, cx, cy, ph * 0.3, fill=RED, outline=INK, width=max(2, outline_w // 2))


def banner():
    """1680x1200 (7:5), the games-page banner spec (Ankit 2026-10-13): the background bleeds to every edge,
    no frame on the canvas edge, and the title and art sit inside the tile safe zone x 170..1510,
    y 90..1110 (check with scripts/preview_tiles.py)."""
    W_, H_ = 1680, 1200
    im = Image.new("RGB", (W_, H_), CREAM)
    d = ImageDraw.Draw(im)
    # spotlight cones, full bleed, crossing on the belt
    spot = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    sd = ImageDraw.Draw(spot)
    sd.polygon([(180, 0), (480, 0), (1150, 900), (560, 900)], fill=(255, 225, 150, 70))
    sd.polygon([(1200, 0), (1500, 0), (1120, 900), (530, 900)], fill=(255, 225, 150, 70))
    im.paste(spot, (0, 0), spot)
    centered(d, (W_ / 2, 110), "MAIN", font("Arial Black.ttf", 200), INK)
    centered(d, (W_ / 2, 300), "EVENT", font("Arial Black.ttf", 200), RED)
    belt(d, W_ / 2, 720, 1000, 280, outline_w=10)
    for x in (300, 1380):
        star(d, x, 600, 40, GOLD, INK, 4)
        star(d, x, 840, 40, GOLD, INK, 4)
    centered(d, (W_ / 2, 940), "draw the champion. draw the challenger.", font("Arial Bold.ttf", 48), INK)
    centered(d, (W_ / 2, 1004), "the crowd decides.", font("Arial Bold.ttf", 48), INK)
    return im


def wallpaper():
    W_, H_ = 1920, 1080
    im = Image.new("RGB", (W_, H_), NAVY)
    d = ImageDraw.Draw(im)
    for y in range(H_):
        t = y / H_
        c = tuple(int(NAVY[i] * (1 - t) + (40, 44, 80)[i] * t) for i in range(3))
        d.line([(0, y), (W_, y)], fill=c)
    spot = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    sd = ImageDraw.Draw(spot)
    sd.polygon([(380, 0), (560, 0), (1150, H_), (250, H_)], fill=(255, 240, 200, 26))
    sd.polygon([(1360, 0), (1540, 0), (1670, H_), (770, H_)], fill=(255, 240, 200, 26))
    im.paste(spot, (0, 0), spot)
    # ring ropes along the bottom
    for i, y in enumerate((860, 920, 980)):
        d.line([(0, y), (W_, y)], fill=(ROPE[0], ROPE[1], ROPE[2]), width=8)
        d.line([(0, y + 5), (W_, y + 5)], fill=(120, 30, 30), width=3)
    for x in range(0, W_ + 1, 480):
        d.rectangle((x - 12, 820, x + 12, 1000), fill=(70, 70, 90))
        d.rectangle((x - 8, 820, x + 8, 1000), fill=(110, 110, 130))
    return im


def canvas_base(panel_title):
    """800x480: cream left panel with a red header band, dark divider, white right half."""
    im = Image.new("RGB", (CAP_W, CAP_H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, PANEL_W, CAP_H), fill=CREAM)
    d.rectangle((0, 0, PANEL_W, 66), fill=RED)
    centered(d, (PANEL_W / 2, 12), panel_title, font("Arial Black.ttf", 34), WHITE)
    d.rectangle((DIVIDER[0], 0, DIVIDER[1], CAP_H), fill=INK)
    return im, d


def champ_canvas():
    im, d = canvas_base("THE CHAMPION OF")
    # the title text layer lands at y=CHAMP_TITLE_Y (centred in the panel)
    d.line([(30, 130), (PANEL_W - 30, 130)], fill=GOLD, width=4)
    d.line([(30, 300), (PANEL_W - 30, 300)], fill=GOLD, width=4)
    belt(d, PANEL_W / 2, 390, 300, 92, outline_w=5)
    centered(d, (PANEL_W / 2, 448), "draw your champion on the right", font("Arial Bold.ttf", 17), INK)
    return im


def chal_canvas():
    im, d = canvas_base("BEAT THIS!")
    x, y, w, h = CHAL_SLOT
    d.rectangle((x - 5, y - 5, x + w + 5, y + h + 5), fill=INK)
    d.rectangle((x, y, x + w, y + h), fill=WHITE)
    centered(d, (PANEL_W / 2, 448), "draw a challenger on the right", font("Arial Bold.ttf", 17), INK)
    return im


def versus():
    im = Image.new("RGB", (VS_W, VS_H), CREAM)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, VS_W, 200), fill=RED)
    centered(d, (VS_W / 2, 14), "THE CHAMPION OF", font("Arial Bold.ttf", 40), WHITE)
    # the title text layer lands at y=VS_TITLE_Y (white, 64 px, wraps at 1400)
    f = font("Arial Black.ttf", 46)
    lx, ly = VS_LEFT
    rx, ry = VS_RIGHT
    centered(d, (lx + VS_SLOT_W / 2, 226), "CHAMPION", f, RED)
    centered(d, (rx + VS_SLOT_W / 2, 226), "CHALLENGER", f, INK)
    for x, y in (VS_LEFT, VS_RIGHT):
        d.rounded_rectangle((x - 10, y - 10, x + VS_SLOT_W + 10, y + VS_SLOT_H + 10), radius=22, fill=INK)
        d.rectangle((x, y, x + VS_SLOT_W, y + VS_SLOT_H), fill=WHITE)
    cx, cy = VS_W // 2, VS_H // 2 + 125
    d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), fill=RED, outline=INK, width=6)
    centered(d, (cx, cy - 34), "VS", font("Arial Black.ttf", 54), WHITE)
    for sx in (cx - 105, cx + 105):
        star(d, sx, cy, 26, GOLD, INK, 3)
    return im


def blank():
    """Fallback capture for a missing fighter: transparent, a faint doodle in the RIGHT half."""
    im = Image.new("RGBA", (CAP_W, CAP_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    g = (160, 160, 160, 255)
    cx = CAP_W * 3 // 4
    d.ellipse((cx - 70, 70, cx + 70, 210), outline=g, width=10)
    d.ellipse((cx - 40, 120, cx - 15, 145), fill=g)
    d.ellipse((cx + 15, 120, cx + 40, 145), fill=g)
    d.line([(cx - 40, 180), (cx + 40, 180)], fill=g, width=8)
    d.line([(cx, 210), (cx, 340)], fill=g, width=10)
    d.line([(cx - 80, 260), (cx + 80, 260)], fill=g, width=10)
    d.line([(cx, 340), (cx - 50, 430)], fill=g, width=10)
    d.line([(cx, 340), (cx + 50, 430)], fill=g, width=10)
    centered(d, (cx, 440), "(no fighter)", font("Arial Bold.ttf", 30), g)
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
    files["champ_canvas"] = ("champ_canvas.png", png_bytes(champ_canvas()), "image/png", FOLDER)
    files["chal_canvas"] = ("chal_canvas.png", png_bytes(chal_canvas()), "image/png", FOLDER)
    files["versus"] = ("versus.png", png_bytes(versus()), "image/png", FOLDER)
    files["blank"] = ("main_event_blank.png", png_bytes(blank()), "image/png", DRAWINGS_FOLDER)

    for alias, (fname, data, _, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-20s %7d B" % (fname, len(data)))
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
        print("%-12s -> %s  (%s %sx%s, live bytes %s)" % (
            alias, url, res.get("format"), res.get("width"), res.get("height"),
            "match" if ok else "DIFFER"))
    out["_geometry"] = {
        "cap_w": CAP_W, "cap_h": CAP_H, "panel_w": PANEL_W,
        "champ_title_y": CHAMP_TITLE_Y, "champ_title_w": CHAMP_TITLE_W,
        "champ_title_size": CHAMP_TITLE_SIZE, "champ_title_x": CHAMP_TITLE_X,
        "chal_slot": list(CHAL_SLOT),
        "fighter_w": FIGHTER_W, "fighter_h": FIGHTER_H,
        "vs_title_y": VS_TITLE_Y, "vs_title_w": VS_TITLE_W, "vs_title_size": VS_TITLE_SIZE,
        "vs_slot_w": VS_SLOT_W, "vs_slot_h": VS_SLOT_H,
        "vs_left": list(VS_LEFT), "vs_right": list(VS_RIGHT),
    }
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
