#!/usr/bin/env python3
"""Render and upload the Pickle image assets: 15 card faces (one per rank),
banner, wallpaper, cardback. Flat-colour Pillow art, no third-party IP.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/pickle/gen_pickle_images.py --local    # render only
  /usr/bin/python3 scripts/pickle/gen_pickle_images.py            # render + upload
  /usr/bin/python3 scripts/pickle/gen_pickle_images.py --only banner,cardback

Writes scripts/pickle/pickle_images.json — alias -> version-less Cloudinary
URL, read by gen_pickle_cards.py and gen_pickle.py.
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
OUT_JSON = os.path.join(HERE, "pickle_images.json")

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
FOLDER = "images/zee_games/pickle"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# Deck distribution (rank -> copies). 63 cards. Mirrored in gen_pickle_cards.py.
COPIES = {r: 5 for r in range(1, 8)}
COPIES.update({r: 4 for r in range(8, 12)})
COPIES.update({r: 3 for r in range(12, 16)})
assert sum(COPIES.values()) == 63

# Palette: pickle greens, cream, brine
PALE = (226, 241, 206)        # rank-1 card background
DEEP = (44, 96, 50)           # rank-15 card background
INK = (36, 56, 30)
CREAM = (250, 247, 232)
CREAM_DARK = (226, 220, 194)
PICKLE = (104, 158, 64)
PICKLE_DARK = (66, 112, 44)
PICKLE_LIGHT = (156, 200, 104)
BUMP = (58, 98, 40)
STEM = (122, 96, 58)
GLASS = (214, 232, 240)
GLASS_EDGE = (150, 186, 200)
LID = (52, 88, 46)
BRINE = (206, 226, 168)
MINT_BG = (236, 246, 224)
WHITE = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def pickle_layer(length, width, body, dark, light, bump, stem, seed=0):
    """A pickle drawn horizontally on a transparent layer, stem on the right."""
    pad = 30
    W, H = int(length + pad * 2), int(width + pad * 2)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = pad, pad, pad + length, pad + width
    r = width / 2
    # body capsule + shading
    d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=body + (255,))
    d.rounded_rectangle([x0 + width * 0.08, y0 + width * 0.55, x1 - width * 0.08, y1], radius=r * 0.6, fill=dark + (255,))
    d.rounded_rectangle([x0 + width * 0.3, y0 + width * 0.12, x1 - width * 0.35, y0 + width * 0.34],
                        radius=width * 0.11, fill=light + (255,))
    # bumps
    rng = (seed * 9301 + 49297) % 233280
    n = max(3, int(length / (width * 0.55)))
    for i in range(n):
        rng = (rng * 9301 + 49297) % 233280
        fx = x0 + width * 0.45 + (length - width * 0.9) * (i + 0.5) / n
        fy = y0 + width * (0.3 + 0.45 * ((rng / 233280.0)))
        s = max(3, width * 0.07)
        d.ellipse([fx - s, fy - s, fx + s, fy + s], fill=bump + (255,))
    # stem nub
    sw = width * 0.22
    d.rounded_rectangle([x1 - sw * 0.4, y0 + width / 2 - sw / 2, x1 + sw, y0 + width / 2 + sw / 2],
                        radius=sw / 2, fill=stem + (255,))
    return img


def paste_pickle(base, cx, cy, length, width, angle, dark_bg=False, seed=0):
    body, dark, light = (PICKLE_LIGHT, PICKLE, (196, 226, 150)) if dark_bg else (PICKLE, PICKLE_DARK, PICKLE_LIGHT)
    layer = pickle_layer(length, width, body, dark, light, BUMP if not dark_bg else PICKLE_DARK, STEM, seed)
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    base.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def render_card(rank, size=(580, 750)):   # 0.773, the Emeralds / Roundabout / Willpower shape
    W, H = size
    t = (rank - 1) / 14.0
    bg = lerp(PALE, DEEP, t)
    dark_bg = rank >= 9
    ink = CREAM if dark_bg else INK
    img = Image.new("RGBA", (W, H), bg + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 12, W - 12, H - 12], radius=36, outline=ink, width=6)
    # big rank - the only rank on the card (no corner indices; Ankit 2026-09-30)
    text_center(d, (W / 2, 150), str(rank), font(200), ink)
    # the pickle grows with rank
    length = 130 + (rank - 1) * 22
    width = 44 + (rank - 1) * 3.5
    paste_pickle(img, W / 2, 455, length, width, 25, dark_bg=dark_bg, seed=rank)
    d = ImageDraw.Draw(img)
    # copies in the jar
    text_center(d, (W / 2, 680), f"x{COPIES[rank]} in the jar", font(48), ink)
    return img.convert("RGB")


def render_banner():
    """7:5 (1680x1200) for the games-page tile (192 px tall, 1.18:1 to 1.52:1, object-fit cover). The jar
    and the cards sit in the safe zone x 170..1510, y 90..1110; only the rings reach the edges. The jar in
    the middle, the 1 and 15 cards fanned out to either side of it and the 8 in front."""
    W, H = 1680, 1200
    img = Image.new("RGBA", (W, H), MINT_BG + (255,))
    d = ImageDraw.Draw(img)
    cx0, cy0 = W / 2, H / 2
    for r, c in ((820, (232, 244, 218)), (500, (228, 242, 212)), (380, (222, 238, 204))):
        d.ellipse([cx0 - r, cy0 - r, cx0 + r, cy0 + r], fill=c + (255,))
    ox = (W - 1080) / 2          # the jar keeps its square-banner geometry, centred
    # jar: body, brine, lid
    jx0, jy0, jx1, jy1 = ox + 300, 250, ox + 780, 900
    d.rounded_rectangle([jx0, jy0, jx1, jy1], radius=70, fill=GLASS + (255,), outline=GLASS_EDGE, width=10)
    d.rounded_rectangle([jx0 + 22, jy0 + 120, jx1 - 22, jy1 - 22], radius=56, fill=BRINE + (255,))
    d.rounded_rectangle([jx0 + 40, jy0 - 70, jx1 - 40, jy0 + 40], radius=28, fill=LID + (255,))
    d.rounded_rectangle([jx0 + 70, jy0 - 40, jx1 - 70, jy0 - 10], radius=12, fill=(84, 130, 74, 255))
    # pickles in the jar
    for (cx, cy, L, Wd, ang, sd) in ((470, 620, 380, 88, 78, 1), (600, 640, 360, 84, -70, 2), (540, 780, 320, 76, 12, 3)):
        paste_pickle(img, ox + cx, cy, L, Wd, ang, seed=sd)
    d = ImageDraw.Draw(img)
    # glass highlight
    d.rounded_rectangle([jx0 + 40, jy0 + 150, jx0 + 70, jy1 - 120], radius=15, fill=(240, 248, 252, 255))
    # three cards: 1 and 15 fanned out beside the jar, 8 in front of it
    for rank, (cx, cy, ang) in zip((1, 8, 15), ((cx0 - 480, 680, 12), (cx0, 895, 0), (cx0 + 480, 680, -12))):
        card = render_card(rank).convert("RGBA").resize((270, 350), Image.LANCZOS)
        card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(card, (int(cx - card.width / 2), int(cy - card.height / 2)))
    return img.convert("RGB")


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGBA", (W, H), (248, 250, 238, 255))
    step = 190
    k = 0
    for row, y in enumerate(range(40, H + step, step)):
        for x in range(40 + (row % 2) * step // 2, W + step, step):
            k += 1
            layer = pickle_layer(110, 30, (226, 238, 208), (218, 232, 198), (234, 244, 218), (214, 228, 192), (230, 226, 208), k)
            layer = layer.rotate(30 if (k % 2) else -30, resample=Image.BICUBIC, expand=True)
            img.alpha_composite(layer, (int(x - layer.width / 2), int(y - layer.height / 2)))
    return img.convert("RGB")


def render_cardback():
    W, H = 580, 750
    img = Image.new("RGBA", (W, H), DEEP + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([22, 22, W - 22, H - 22], radius=40, outline=CREAM, width=10)
    d.rounded_rectangle([46, 46, W - 46, H - 46], radius=30, outline=CREAM_DARK, width=4)
    # jar silhouette, centred on the card
    cx = W / 2
    d.rounded_rectangle([cx - 100, 260, cx + 100, 560], radius=40, fill=CREAM + (255,))
    d.rounded_rectangle([cx - 80, 215, cx + 80, 275], radius=16, fill=CREAM_DARK + (255,))
    d.rounded_rectangle([cx - 78, 300, cx + 78, 538], radius=30, fill=BRINE + (255,))
    paste_pickle(img, cx, 420, 200, 50, 70, seed=7)
    d = ImageDraw.Draw(img)
    for (x, y) in ((92, 96), (W - 92, H - 96)):
        d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=CREAM + (255,))
        d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=DEEP + (255,))
    return img.convert("RGB")


RENDERS = {"banner": render_banner, "wallpaper": render_wallpaper, "cardback": render_cardback}
for _r in range(1, 16):
    RENDERS[f"pickle_{_r:02d}"] = (lambda rr: (lambda: render_card(rr)))(_r)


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


def contact_sheet(paths, out):
    tiles = [Image.open(p).convert("RGB") for p in paths]
    tw, th = 200, 300
    cols = 6
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), WHITE)
    for i, t in enumerate(tiles):
        t = t.copy()
        t.thumbnail((tw, th))
        sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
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
    rendered = []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))   # new bytes every run -> CDN purge works
        img.save(path, pnginfo=meta)
        rendered.append(path)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            local_sha = hashlib.sha1(open(path, "rb").read()).hexdigest()
            live_sha = sha1_of_url(url)
            print("  uploaded", url, "| bytes match:", local_sha == live_sha)
    contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
