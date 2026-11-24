#!/usr/bin/env python3
"""Render and upload every Palette image asset: the 96 colour swatches
(8 rows of lightness x 12 columns of hue, coordinate label A1..H12 in the
corner), the banner, the wallpaper and the neutral board background.

Flat Pillow art, no third-party IP. Run with the system python, which has
Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/palette/gen_palette_images.py --local    # render only
  /usr/bin/python3 scripts/palette/gen_palette_images.py            # render + upload
  /usr/bin/python3 scripts/palette/gen_palette_images.py --sheet    # also write a contact sheet

Swatches are uploaded as PNG and referenced by the plain (transform-free)
version-less URL, so Cloudinary serves the exact bytes - no lossy transform.
Every upload is verified by sha1 of the live bytes.

Writes scripts/palette/palette_images.json - alias -> version-less Cloudinary
URL, read by gen_palette.py.
"""
import argparse
import colorsys
import hashlib
import json
import os
import re
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "palette_images.json")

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


API_KEY, API_SECRET = _cloudinary_creds()
FOLDER = "images/zee_games/palette"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

ROWS, COLS = 8, 12
ROW_LETTERS = "ABCDEFGH"
TILE = 240                      # swatch image size (square, ratio "1")
RADIUS = 26

# Lightness per row (top = pastel, bottom = deep), constant saturation.
LIGHTNESS = [0.92, 0.83, 0.73, 0.63, 0.52, 0.42, 0.32, 0.22]
SATURATION = 0.86

CHARCOAL = (31, 31, 38)
BOARD = (44, 44, 51)
GOLD = (246, 196, 74)
WHITE = (255, 255, 255)


def hls_rgb(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def swatch_rgb(r, c):
    return hls_rgb(c / COLS, LIGHTNESS[r], SATURATION)


def label_rgb(r, c):
    l = LIGHTNESS[r]
    l2 = max(l - 0.48, 0.08) if l > 0.55 else min(l + 0.52, 0.96)
    return hls_rgb(c / COLS, l2, 0.45)


def deck_name(r, c):
    return f"sw_{r}_{c}"


def coord_label(r, c):
    return f"{ROW_LETTERS[r]}{c + 1}"


def font(path, size):
    return ImageFont.truetype(path, size)


def rrect(draw, box, radius, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def render_swatch(r, c):
    img = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, TILE - 1, TILE - 1], RADIUS, fill=swatch_rgb(r, c) + (255,))
    fnt = font(FONT_BOLD, int(TILE * 0.21))
    text = coord_label(r, c)
    l, t, rr, b = d.textbbox((0, 0), text, font=fnt)
    pad = int(TILE * 0.07)
    x = TILE - pad - (rr - l) - l
    y = TILE - pad - (b - t) - t
    d.text((x, y), text, font=fnt, fill=label_rgb(r, c) + (255,))
    return img


def render_banner():
    """7:5 (1680x1200) for the games-page tile (192 px tall, 1.18:1 to 1.52:1, object-fit cover).
    Everything sits in the safe zone x 170..1510, y 90..1110; only the charcoal reaches the edges.
    Top band: the cue bubble on the left (tail down to the target column) and PALETTE on the right;
    below it a 6 x 4 window of the board."""
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), CHARCOAL)
    d = ImageDraw.Draw(img)
    # a 6 x 4 window of the board, big rounded tiles, across the lower part
    tile, gap = 160, 18
    gw = 6 * tile + 5 * gap
    gh = 4 * tile + 3 * gap
    x0 = (W - gw) // 2
    y0 = 365
    rrect(d, [x0 - 40, y0 - 40, x0 + gw + 40, y0 + gh + 40], 48, fill=BOARD)
    for i in range(4):
        for j in range(6):
            r = 1 + i * 2           # rows B, D, F, H
            c = (j * 2 + 1) % COLS  # every other hue
            x = x0 + j * (tile + gap)
            y = y0 + i * (tile + gap)
            rrect(d, [x, y, x + tile, y + tile], 24, fill=swatch_rgb(r, c))
    # the target: a gold ring + star on one tile
    ti, tj = 1, 0                # the orange tile: "sunset"
    tx = x0 + tj * (tile + gap)
    ty = y0 + ti * (tile + gap)
    rrect(d, [tx - 14, ty - 14, tx + tile + 14, ty + tile + 14], 32, fill=None, outline=GOLD, width=12)
    star = font(FONT_BOLD, 110)
    l, t, rr, b = d.textbbox((0, 0), "?", font=star)
    d.text((tx + tile / 2 - (rr - l) / 2 - l, ty + tile / 2 - (b - t) / 2 - t), "?", font=star, fill=WHITE)
    # word bubble top-left with the cue, tail pointing down at the target column
    bx0, by0, bx1, by1 = 175, 105, 655, 250
    rrect(d, [bx0, by0, bx1, by1], 44, fill=WHITE)
    d.polygon([(bx0 + 110, by1 - 2), (bx0 + 190, by1 - 2), (tx + tile / 2, y0 - 50)], fill=WHITE)
    cue = font(FONT_BLACK, 84)
    l, t, rr, b = d.textbbox((0, 0), "\"sunset\"", font=cue)
    d.text(((bx0 + bx1) / 2 - (rr - l) / 2 - l, (by0 + by1) / 2 - (b - t) / 2 - t), "\"sunset\"", font=cue, fill=CHARCOAL)
    # title top-right, as big as the band allows
    title = font(FONT_BLACK, 162)
    l, t, rr, b = d.textbbox((0, 0), "PALETTE", font=title)
    tcx = (bx1 + 40 + 1505) / 2
    d.text((tcx - (rr - l) / 2 - l, 180 - (b - t) / 2 - t), "PALETTE", font=title, fill=WHITE)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), CHARCOAL)
    d = ImageDraw.Draw(img)
    # faint, dimmed board in the background
    tile, gap = 88, 12
    gw = COLS * tile + (COLS - 1) * gap
    gh = ROWS * tile + (ROWS - 1) * gap
    x0 = (W - gw) // 2
    y0 = (H - gh) // 2
    for r in range(ROWS):
        for c in range(COLS):
            col = swatch_rgb(r, c)
            dim = tuple(int(CHARCOAL[k] * 0.8 + col[k] * 0.2) for k in range(3))
            x = x0 + c * (tile + gap)
            y = y0 + r * (tile + gap)
            rrect(d, [x, y, x + tile, y + tile], 18, fill=dim)
    return img


def render_board_bg():
    W, H = 1500, 1000
    img = Image.new("RGB", (W, H), BOARD)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, W - 1, H - 1], 30, fill=BOARD, outline=(70, 70, 80), width=6)
    return img


def upload(path, public_id):
    ts = str(int(time.time()))
    sig = hashlib.sha1(
        f"folder={FOLDER}&invalidate=true&overwrite=true&public_id={public_id}"
        f"&timestamp={ts}{API_SECRET}".encode()).hexdigest()
    b = "----CloudinaryBoundary12345"
    data = open(path, "rb").read()
    parts = []
    for n, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", FOLDER),
                 ("public_id", public_id), ("overwrite", "true"),
                 ("invalidate", "true"), ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(),
                  f'Content-Disposition: form-data; name="{n}"\r\n\r\n'.encode(),
                  f"{v}\r\n".encode()]
    parts += [f"--{b}\r\n".encode(),
              f'Content-Disposition: form-data; name="file"; filename="{public_id}.png"\r\n'.encode(),
              b"Content-Type: image/png\r\n\r\n", data, b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.cloudinary.com/v1_1/{CLOUD}/image/upload",
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def sha1_of_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return hashlib.sha1(urllib.request.urlopen(req, timeout=120).read()).hexdigest()


def contact_sheet(paths_by_alias):
    tile, gap = 120, 8
    W = COLS * (tile + gap) + gap
    H = ROWS * (tile + gap) + gap
    sheet = Image.new("RGB", (W, H), BOARD)
    for r in range(ROWS):
        for c in range(COLS):
            im = Image.open(paths_by_alias[deck_name(r, c)]).convert("RGBA").resize((tile, tile))
            sheet.paste(im, (gap + c * (tile + gap), gap + r * (tile + gap)), im)
    p = os.path.join(OUT_DIR, "_contact_sheet.png")
    sheet.save(p)
    print("contact sheet", p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--sheet", action="store_true", help="write a contact sheet of the swatches")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)

    renders = {"banner": render_banner, "wallpaper": render_wallpaper, "board_bg": render_board_bg}
    for r in range(ROWS):
        for c in range(COLS):
            renders[deck_name(r, c)] = (lambda rr, cc: (lambda: render_swatch(rr, cc)))(r, c)

    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    paths = {}
    mismatches = []
    for alias, fn in renders.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))   # perturb bytes -> real re-upload
        img.save(path, pnginfo=meta)
        paths[alias] = path
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            local_sha = hashlib.sha1(open(path, "rb").read()).hexdigest()
            live_sha = sha1_of_url(url)
            ok = local_sha == live_sha
            if not ok:
                mismatches.append(alias)
            print("uploaded", alias, img.size, url, "| bytes match:", ok)
        else:
            print("rendered", path, img.size)
    if args.sheet and not only:
        contact_sheet(paths)
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, len(urls), "urls; sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
