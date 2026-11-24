#!/usr/bin/env python3
"""Render and upload the Kryptonite image assets: banner, wallpaper, cardback
and the 90 card faces (6 colours x 0-14). Flat-colour Pillow art, our own
crystal-shard motif, no third-party IP.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/kryptonite/gen_kryptonite_images.py --local   # render only
  /usr/bin/python3 scripts/kryptonite/gen_kryptonite_images.py           # render + upload
  /usr/bin/python3 scripts/kryptonite/gen_kryptonite_images.py --only banner,cardback

Writes scripts/kryptonite/kryptonite_images.json — alias -> version-less
Cloudinary URL, read by gen_kryptonite_cards.py and gen_kryptonite.py.
"""
import argparse
import hashlib
import json
import math
import os
import re
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "kryptonite_images.json")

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
FOLDER = "images/zee_games/kryptonite"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# colour id -> (display name, base, dark, light)
COLOURS = {
    "green":  ("Green",  (46, 168, 79),   (18, 92, 44),   (214, 240, 220)),
    "blue":   ("Blue",   (52, 110, 220),  (22, 54, 120),  (216, 228, 250)),
    "red":    ("Red",    (217, 64, 58),   (120, 26, 24),  (250, 218, 216)),
    "purple": ("Purple", (142, 68, 173),  (74, 30, 96),   (236, 220, 244)),
    "orange": ("Orange", (238, 138, 43),  (130, 66, 12),  (252, 230, 206)),
    "pink":   ("Pink",   (224, 85, 155),  (120, 30, 80),  (252, 218, 236)),
}
COLOUR_ORDER = ["green", "blue", "red", "purple", "orange", "pink"]
RANKS = list(range(0, 15))

SLATE = (29, 43, 42)
SLATE_DARK = (18, 28, 27)
MINT = (238, 247, 240)
MINT_DARK = (214, 234, 220)
INK = (18, 48, 28)
WHITE = (255, 255, 255)


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def lighten(rgb, f):
    return tuple(int(c + (255 - c) * f) for c in rgb)


def shard_points(cx, cy, length, width, angle_deg):
    """Elongated hexagonal crystal shard centred on (cx, cy), long axis at angle."""
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)          # along the shard
    vx, vy = -uy, ux                           # across the shard
    L, W = length / 2, width / 2
    local = [(-L, 0), (-L * 0.55, -W), (L * 0.55, -W), (L, 0), (L * 0.55, W), (-L * 0.55, W)]
    return [(cx + x * ux + y * vx, cy + x * uy + y * vy) for x, y in local]


def draw_shard(draw, cx, cy, length, width, angle, fill, facet, outline=None, ow=0):
    pts = shard_points(cx, cy, length, width, angle)
    draw.polygon(pts, fill=fill)
    # one lighter facet: the upper half of the shard
    draw.polygon([pts[0], pts[1], pts[2], pts[3]], fill=facet)
    if outline and ow:
        draw.line(pts + [pts[0]], fill=outline, width=ow, joint="curve")


def render_card(colour, rank):
    name, base, dark, light = COLOURS[colour]
    W, H = 580, 750   # 0.773, same shape as Emeralds / Roundabout / Willpower (Ankit 2026-09-30)
    img = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(img)
    # inner panel
    d.rounded_rectangle([28, 28, W - 28, H - 28], radius=36, fill=light)
    # crystal shard behind the number
    draw_shard(d, W / 2, H / 2 - 30, 470, 200, 90, lighten(base, 0.35), lighten(base, 0.55))
    # big number
    text_center(d, (W / 2, H / 2 - 30), str(rank), font(250 if rank < 10 else 220), dark)
    # colour name band at the bottom
    d.rounded_rectangle([60, H - 130, W - 60, H - 60], radius=24, fill=base)
    text_center(d, (W / 2, H - 95), name.upper(), font(44), WHITE)
    # no corner indices: the big number is the rank (Ankit 2026-09-30)
    if rank == 0:
        text_center(d, (W / 2, H / 2 + 130), "never wins a trick", font(30), dark)
    return img


def render_banner():
    """7:5, 1680x1200: the games-page tile is object-fit: cover at 1.18:1 to 1.52:1, so the six-shard star
    (tips 440 px from the centre) sits inside the safe zone x 170..1510, y 90..1110. The glow rings and the
    wallpaper's shard-outline lattice (in slate) are background and may be cropped."""
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), SLATE)
    d = ImageDraw.Draw(img)
    # faint shard lattice, like the wallpaper, in a shade just off the slate
    step = 220
    for row, y in enumerate(range(60, H + step, step)):
        for x in range(40 + (row % 2) * step // 2, W + step, step):
            ang = 60 if (x // step + row) % 2 else 120
            pts = shard_points(x, y, 150, 56, ang)
            d.line(pts + [pts[0]], fill=(38, 56, 54), width=5, joint="curve")
    cx0, cy0 = W / 2, H / 2
    # soft glow rings
    for r, c in ((520, (36, 56, 52)), (400, (44, 70, 62)), (280, (52, 86, 72))):
        d.ellipse([cx0 - r, cy0 - r, cx0 + r, cy0 + r], fill=c)
    # six shards radiating from the centre
    for i, cid in enumerate(COLOUR_ORDER):
        _, base, dark, light = COLOURS[cid]
        ang = -90 + i * 60
        a = math.radians(ang)
        cx = cx0 + math.cos(a) * 230
        cy = cy0 + math.sin(a) * 230
        draw_shard(d, cx, cy, 420, 150, ang, base, lighten(base, 0.4), dark, 8)
    # central green crystal on top
    draw_shard(d, cx0, cy0, 260, 120, 90, COLOURS["green"][1], COLOURS["green"][2], WHITE, 6)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), MINT)
    d = ImageDraw.Draw(img)
    step = 220
    for row, y in enumerate(range(80, H + step, step)):
        for x in range(80 + (row % 2) * step // 2, W + step, step):
            ang = 60 if (x // step + row) % 2 else 120
            pts = shard_points(x, y, 150, 56, ang)
            d.line(pts + [pts[0]], fill=MINT_DARK, width=5, joint="curve")
    return img


def render_cardback():
    W, H = 580, 750   # 0.773, same shape as Emeralds / Roundabout / Willpower (Ankit 2026-09-30)
    img = Image.new("RGB", (W, H), SLATE)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([22, 22, W - 22, H - 22], radius=40, outline=MINT, width=10)
    d.rounded_rectangle([46, 46, W - 46, H - 46], radius=30, outline=(70, 96, 88), width=4)
    g_base, g_dark = COLOURS["green"][1], COLOURS["green"][2]
    draw_shard(d, W / 2 - 70, H / 2 + 40, 260, 90, 115, g_dark, g_base)
    draw_shard(d, W / 2 + 70, H / 2 + 40, 260, 90, 65, g_dark, g_base)
    draw_shard(d, W / 2, H / 2 - 30, 340, 120, 90, g_base, lighten(g_base, 0.45), MINT, 5)
    return img


RENDERS = {
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "cardback": render_cardback,
}
for _c in COLOUR_ORDER:
    for _r in RANKS:
        RENDERS[f"{_c}_{_r}"] = (lambda c=_c, r=_r: render_card(c, r))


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
    return hashlib.sha1(urllib.request.urlopen(req, timeout=60).read()).hexdigest()


def contact_sheet(paths, out, cols=15, thumb=(100, 150)):
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb[0], rows * thumb[1]), WHITE)
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGB")
        im.thumbnail(thumb)
        sheet.paste(im, ((i % cols) * thumb[0], (i // cols) * thumb[1]))
    sheet.save(out)
    print("contact sheet", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    card_paths = []
    mismatches = []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))   # new bytes every run -> CDN purge works
        img.save(path, pnginfo=meta)
        if alias not in ("banner", "wallpaper", "cardback"):
            card_paths.append(path)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            local_sha = hashlib.sha1(open(path, "rb").read()).hexdigest()
            live_sha = sha1_of_url(url)
            ok = local_sha == live_sha
            if not ok:
                mismatches.append(alias)
            print("uploaded", alias, "| bytes match:", ok)
        else:
            print("rendered", path, img.size)
    if card_paths:
        contact_sheet(card_paths, os.path.join(OUT_DIR, "_contact_sheet.png"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, len(urls), "urls; sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
