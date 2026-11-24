#!/usr/bin/env python3
"""Render and upload the Switcheroo image assets: 48 colour card faces
(4 colours x 1-9, Skip, Reverse, Draw Two), 2 wild faces (Wild, Wild Draw
Four), 4 colour swatch cards, banner, wallpaper, cardback. Flat-colour Pillow
art, our own look (no oval badge, non-Uno palette, words on the action cards).

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/switcheroo/gen_switcheroo_images.py --local   # render only
  /usr/bin/python3 scripts/switcheroo/gen_switcheroo_images.py           # render + upload
  /usr/bin/python3 scripts/switcheroo/gen_switcheroo_images.py --only banner,cardback

Writes scripts/switcheroo/switcheroo_images.json — alias -> version-less
Cloudinary URL, read by gen_switcheroo_cards.py and gen_switcheroo.py.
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
OUT_JSON = os.path.join(HERE, "switcheroo_images.json")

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
FOLDER = "images/zee_games/switcheroo"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# The four colours. Names are what the host says out loud ("pick Teal").
COLOURS = {
    "pink":   {"label": "PINK",   "rgb": (233, 74, 140),  "dark": (168, 38, 94),  "light": (247, 166, 200)},
    "teal":   {"label": "TEAL",   "rgb": (23, 162, 160),  "dark": (12, 108, 106), "light": (140, 218, 216)},
    "orange": {"label": "ORANGE", "rgb": (243, 140, 40),  "dark": (178, 92, 14),  "light": (250, 196, 140)},
    "purple": {"label": "PURPLE", "rgb": (120, 76, 190),  "dark": (74, 42, 130),  "light": (190, 166, 230)},
}
COLOUR_ORDER = ["pink", "teal", "orange", "purple"]
ACTIONS = ["skip", "reverse", "draw2"]

CHARCOAL = (43, 43, 54)
CHARCOAL_DARK = (28, 28, 36)
WHITE = (255, 255, 255)
CREAM = (250, 247, 240)
INK = (40, 40, 52)
SHADOW = (0, 0, 0, 90)
WALL_BG = (240, 238, 246)
WALL_INK = (222, 218, 234)


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_size(fnt, text):
    l, t, r, b = fnt.getbbox(text)
    return r - l, b - t, l, t


def text_center(draw, xy, text, fnt, fill, shadow=None):
    x, y = xy
    w, h, l, t = text_size(fnt, text)
    pos = (x - w / 2 - l, y - h / 2 - t)
    if shadow:
        draw.text((pos[0] + 6, pos[1] + 8), text, font=fnt, fill=shadow)
    draw.text(pos, text, font=fnt, fill=fill)


def rounded_shadow(img, box, radius, offset=(6, 8)):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 + offset[0], y0 + offset[1], x1 + offset[0], y1 + offset[1]], radius=radius, fill=SHADOW)
    img.alpha_composite(layer)


def swap_arrows(size, colour, width_ratio=0.16):
    """Two arrows chasing each other in a loop — the Switcheroo mark."""
    S = size
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = int(S * width_ratio)
    pad = w
    box = [pad, pad, S - pad, S - pad]
    # two arcs
    d.arc(box, start=200, end=340, fill=colour + (255,), width=w)
    d.arc(box, start=20, end=160, fill=colour + (255,), width=w)
    # arrow heads at the arc ends
    cx = cy = S / 2
    r = (S - 2 * pad) / 2
    for ang, direction in ((340, 1), (160, 1)):
        a = math.radians(ang)
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        # tangent direction (clockwise)
        tx, ty = -math.sin(a), math.cos(a)
        nx, ny = math.cos(a), math.sin(a)
        L = w * 1.9
        tip = (px + tx * L * direction, py + ty * L * direction)
        left = (px + nx * w * 1.25, py + ny * w * 1.25)
        right = (px - nx * w * 1.25, py - ny * w * 1.25)
        d.polygon([tip, left, right], fill=colour + (255,))
    return img


def corner_indices(img, token, ink, W, H, size=58):
    d = ImageDraw.Draw(img)
    fnt = font(size)
    w, h, l, t = text_size(fnt, token)
    d.text((36 - l, 28 - t), token, font=fnt, fill=ink)
    layer = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((10 - l, 10 - t), token, font=fnt, fill=ink)
    layer = layer.rotate(180)
    img.alpha_composite(layer, (W - 36 - w - 10, H - 28 - h - 10))


def card_base(rgb, dark, light, W=500, H=750):
    img = Image.new("RGBA", (W, H), rgb + (255,))
    d = ImageDraw.Draw(img)
    # inner tinted panel (no outer frame - Ludio draws the card border itself)
    d.rounded_rectangle([44, 120, W - 44, H - 120], radius=34, fill=light + (70,))
    d.rounded_rectangle([44, 120, W - 44, H - 120], radius=34, outline=dark + (160,), width=4)
    return img


def draw_skip_icon(img, cx, cy, ink, dark):
    d = ImageDraw.Draw(img)
    # a small card being hopped over
    d.rounded_rectangle([cx - 34, cy + 10, cx + 34, cy + 100], radius=12, outline=ink, width=8)
    # dotted arc hop with an arrow head
    box = [cx - 130, cy - 100, cx + 130, cy + 110]
    for a in range(200, 330, 14):
        d.arc(box, start=a, end=a + 8, fill=ink, width=14)
    a = math.radians(336)
    r = 130
    px, py = cx + r * math.cos(a), cy + 5 + 105 * math.sin(a)
    d.polygon([(px + 22, py + 26), (px - 26, py - 6), (px + 4, py - 34)], fill=ink)


def draw_reverse_icon(img, cx, cy, ink):
    d = ImageDraw.Draw(img)
    # a U-turn: down the right, around the bottom, up the left with an arrow head
    w = 20
    d.line([(cx + 70, cy - 90), (cx + 70, cy + 20)], fill=ink, width=w)
    d.arc([cx - 70, cy - 50, cx + 70, cy + 90], start=0, end=180, fill=ink, width=w)
    d.line([(cx - 70, cy + 20), (cx - 70, cy - 40)], fill=ink, width=w)
    d.polygon([(cx - 70, cy - 105), (cx - 110, cy - 40), (cx - 30, cy - 40)], fill=ink)
    # a little bar at the start of the line so it reads as "turn back"
    d.rounded_rectangle([cx + 40, cy - 110, cx + 100, cy - 84], radius=10, fill=ink)


def draw_cards_icon(img, cx, cy, ink, fill, n=2):
    d = ImageDraw.Draw(img)
    for i in range(n):
        off = (i - (n - 1) / 2) * 34
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.rounded_rectangle([cx - 44 + off, cy - 64, cx + 44 + off, cy + 64], radius=12, fill=fill, outline=ink, width=8)
        layer = layer.rotate(-12 + 12 * i, center=(cx + off, cy), resample=Image.BICUBIC)
        img.alpha_composite(layer)


def render_colour_card(colour, value):
    c = COLOURS[colour]
    W, H = 580, 750
    img = card_base(c["rgb"], c["dark"], c["light"], W, H)
    ink = WHITE
    if value not in ACTIONS:
        d = ImageDraw.Draw(img)
        text_center(d, (W / 2, H / 2 - 40), str(value), font(300), ink, shadow=c["dark"] + (200,))
        img.alpha_composite(swap_arrows(90, c["dark"]), (W // 2 - 45, H - 205))
    elif value == "skip":
        draw_skip_icon(img, W / 2, H / 2 - 90, ink, c["dark"])
        d = ImageDraw.Draw(img)
        text_center(d, (W / 2, H / 2 + 120), "SKIP", font(84), ink, shadow=c["dark"] + (200,))
        text_center(d, (W / 2, H / 2 + 190), "next player misses a turn", font(24), CREAM)
    elif value == "reverse":
        draw_reverse_icon(img, W / 2, H / 2 - 80, ink)
        d = ImageDraw.Draw(img)
        text_center(d, (W / 2, H / 2 + 120), "REVERSE", font(74), ink, shadow=c["dark"] + (200,))
        text_center(d, (W / 2, H / 2 + 190), "turn order flips", font(24), CREAM)
    elif value == "draw2":
        draw_cards_icon(img, W / 2, H / 2 - 90, ink, c["rgb"] + (255,), 2)
        d = ImageDraw.Draw(img)
        text_center(d, (W / 2, H / 2 + 100), "+2", font(120), ink, shadow=c["dark"] + (200,))
        text_center(d, (W / 2, H / 2 + 190), "DRAW TWO", font(40), CREAM)
    return img.convert("RGB")


def stripes(img, box, band=26, angle=35):
    """Four-colour diagonal stripes clipped to a rounded box."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    big = int(math.hypot(w, h)) + band * 8
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    i = 0
    y = -big
    while y < big * 2:
        col = COLOURS[COLOUR_ORDER[i % 4]]["rgb"]
        ld.rectangle([0, y, big, y + band], fill=col + (255,))
        y += band
        i += 1
    layer = layer.rotate(angle, resample=Image.BICUBIC)
    lx = (layer.width - w) // 2
    ly = (layer.height - h) // 2
    layer = layer.crop((lx, ly, lx + w, ly + h))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=34, fill=255)
    img.paste(layer, (x0, y0), mask)


def render_wild(draw_four=False):
    W, H = 580, 750
    img = Image.new("RGBA", (W, H), CHARCOAL + (255,))
    d = ImageDraw.Draw(img)
    stripes(img, (44, 120, W - 44, H - 120))
    d = ImageDraw.Draw(img)
    # dark plaque for the text so it reads over the stripes
    d.rounded_rectangle([90, H / 2 - 120, W - 90, H / 2 + 120], radius=30, fill=CHARCOAL_DARK + (230,))
    if draw_four:
        text_center(d, (W / 2, H / 2 - 40), "+4", font(150), WHITE)
        text_center(d, (W / 2, H / 2 + 70), "WILD  DRAW FOUR", font(30), CREAM)
    else:
        text_center(d, (W / 2, H / 2 - 30), "WILD", font(110), WHITE)
        text_center(d, (W / 2, H / 2 + 70), "you choose the color", font(28), CREAM)
    img.alpha_composite(swap_arrows(80, WHITE), (W // 2 - 40, H - 108))
    return img.convert("RGB")


def render_swatch(colour):
    c = COLOURS[colour]
    W, H = 580, 750
    img = Image.new("RGBA", (W, H), c["rgb"] + (255,))
    d = ImageDraw.Draw(img)
    d.ellipse([W / 2 - 150, H / 2 - 210, W / 2 + 150, H / 2 + 90], fill=c["light"] + (255,), outline=WHITE, width=10)
    img.alpha_composite(swap_arrows(190, c["dark"]), (W // 2 - 95, H // 2 - 155))
    d = ImageDraw.Draw(img)
    text_center(d, (W / 2, H / 2 + 190), c["label"], font(90), WHITE, shadow=c["dark"] + (200,))
    text_center(d, (W / 2, H / 2 + 270), "click to switch to this color", font(24), CREAM)
    return img.convert("RGB")


def render_cardback():
    W, H = 580, 750
    img = Image.new("RGBA", (W, H), CHARCOAL + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([42, 42, W - 42, H - 42], radius=30, outline=(90, 90, 110), width=4)
    # four colour dots in the corners
    for (x, y), col in zip(((100, 110), (W - 100, 110), (100, H - 110), (W - 100, H - 110)), COLOUR_ORDER):
        d.ellipse([x - 26, y - 26, x + 26, y + 26], fill=COLOURS[col]["rgb"] + (255,))
    img.alpha_composite(swap_arrows(260, CREAM), (W // 2 - 130, H // 2 - 190))
    d = ImageDraw.Draw(img)
    text_center(d, (W / 2, H / 2 + 150), "SWITCHEROO", font(58), CREAM)
    return img.convert("RGB")


def _banner_card(card, token):
    """A card face dressed for the banner: white inner frame + corner indices
    (the in-game faces are frameless because Ludio draws the border)."""
    img = card.convert("RGBA")
    W, H = img.size
    ImageDraw.Draw(img).rounded_rectangle([18, 18, W - 18, H - 18], radius=34, outline=WHITE + (255,), width=7)
    corner_indices(img, token, WHITE + (255,), W, H, size=58)
    return img


def render_banner():
    # 7:5 (1680x1200) for the games page tile (object-fit: cover, 1.18-1.52:1):
    # every card sits inside the safe zone x 170..1510, y 90..1110; the rings
    # and the swap mark are background that may be cropped
    W, H = 1680, 1200
    img = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(img)
    for rx, ry, c in ((800, 580, (242, 238, 232)), (620, 450, (236, 230, 224))):
        d.ellipse([W / 2 - rx, H / 2 - ry, W / 2 + rx, H / 2 + ry], fill=c + (255,))
    # big swap arrows behind the cards
    img.alpha_composite(swap_arrows(860, (215, 208, 226), 0.13), (W // 2 - 430, H // 2 - 430))
    # five fanned cards, left to right, each overlapping the one before
    cards = [
        (_banner_card(render_colour_card("teal", 7), "7"), (430, 640), 14),
        (_banner_card(render_colour_card("purple", "skip"), "S"), (635, 600), 7),
        (_banner_card(render_colour_card("pink", 7), "7"), (840, 585), 0),
        (_banner_card(render_wild(), "W"), (1045, 600), -7),
        (_banner_card(render_colour_card("orange", "reverse"), "R"), (1250, 640), -14),
    ]
    cw, ch = 380, 492                      # 580x750 faces, aspect kept
    for card, (cx, cy), ang in cards:
        face = card.resize((cw, ch), Image.LANCZOS)
        # shadow and card share one layer so they rotate together
        layer = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
        rounded_shadow(layer, (30, 30, 30 + cw, 30 + ch), 30, (10, 14))
        layer.alpha_composite(face, (30, 30))
        layer = layer.rotate(ang, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))
    return img.convert("RGB")


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGBA", (W, H), WALL_BG + (255,))
    step = 200
    k = 0
    for row, y in enumerate(range(20, H + step, step)):
        for x in range(20 + (row % 2) * step // 2, W + step, step):
            k += 1
            mark = swap_arrows(110, WALL_INK, 0.14).rotate(25 if k % 2 else -25, resample=Image.BICUBIC, expand=True)
            img.alpha_composite(mark, (int(x - mark.width / 2), int(y - mark.height / 2)))
    return img.convert("RGB")


RENDERS = {"banner": render_banner, "wallpaper": render_wallpaper, "cardback": render_cardback,
           "wild": lambda: render_wild(False), "wild4": lambda: render_wild(True)}
for _c in COLOUR_ORDER:
    for _v in list(range(1, 10)) + ACTIONS:
        RENDERS[f"{_c}_{_v}"] = (lambda cc, vv: (lambda: render_colour_card(cc, vv)))(_c, _v)
    RENDERS[f"swatch_{_c}"] = (lambda cc: (lambda: render_swatch(cc)))(_c)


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
    tw, th = 160, 240
    cols = 8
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
    mismatches = []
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
            ok = local_sha == live_sha
            if not ok:
                mismatches.append(alias)
            print("  uploaded", url, "| bytes match:", ok)
    contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, "| sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
