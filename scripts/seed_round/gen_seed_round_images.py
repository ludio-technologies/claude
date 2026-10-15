#!/usr/bin/env python3
"""Render and upload every Portfolio (ex-Seed Round) image asset.

Six startup share cards (flat geometric logos, one colour each), greyed
"empty slot" versions for the widget grid, a cardback, four action cards for
the hand (Draw / Take / Invest / Sell, each a Noto emoji), the widget board
texture (also the hand background), a square banner and a wallpaper.
Flat-colour Pillow art plus Apache-2.0 Noto emoji, no third-party IP.
The old btn_invest / btn_market / founder / market_sign / blank assets are no
longer rendered or used.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/seed_round/gen_seed_round_images.py --local    # render only
  /usr/bin/python3 scripts/seed_round/gen_seed_round_images.py            # render + upload
  /usr/bin/python3 scripts/seed_round/gen_seed_round_images.py --verify   # sha1 live URLs

Writes scripts/seed_round/seed_round_images.json (alias -> version-less
Cloudinary URL), read by gen_seed_round_cards.py and gen_seed_round.py.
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
OUT_JSON = os.path.join(HERE, "seed_round_images.json")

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
FOLDER = "images/zee_games/seed_round"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

CARD_W, CARD_H = 650, 840  # 0.773, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)

INK = (28, 32, 48)
WHITE = (255, 255, 255)
PAPER = (247, 244, 236)
SLATE = (74, 82, 104)
GOLD = (240, 184, 64)
GREEN = (52, 168, 112)
GREEN_DARK = (30, 110, 72)

# id, display name, shares, main colour, dark colour
COMPANIES = [
    ("bloom", "Bloom", 5, (236, 96, 150), (168, 48, 100)),
    ("volt", "Volt", 6, (244, 190, 48), (176, 124, 16)),
    ("nimbus", "Nimbus", 7, (86, 170, 236), (36, 104, 168)),
    ("forge", "Forge", 8, (240, 124, 56), (168, 74, 24)),
    ("tidal", "Tidal", 9, (40, 178, 166), (20, 114, 108)),
    ("orbit", "Orbit", 10, (128, 92, 220), (78, 50, 150)),
]


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


# ── logos (all drawn inside a circle of radius r centred on cx, cy) ─────────
def logo_bloom(d, cx, cy, r, fg):
    for k in range(6):
        a = math.pi / 3 * k
        px = cx + r * 0.52 * math.cos(a)
        py = cy + r * 0.52 * math.sin(a)
        pr = r * 0.34
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=fg)
    d.ellipse([cx - r * 0.26, cy - r * 0.26, cx + r * 0.26, cy + r * 0.26], fill=GOLD)


def logo_volt(d, cx, cy, r, fg):
    pts = [(cx + r * 0.18, cy - r * 0.95), (cx - r * 0.55, cy + r * 0.12), (cx - r * 0.05, cy + r * 0.12),
           (cx - r * 0.22, cy + r * 0.95), (cx + r * 0.58, cy - r * 0.15), (cx + r * 0.08, cy - r * 0.15)]
    d.polygon(pts, fill=fg)


def logo_nimbus(d, cx, cy, r, fg):
    for (dx, dy, rr) in ((-0.42, 0.12, 0.42), (0.0, -0.18, 0.55), (0.42, 0.12, 0.42)):
        d.ellipse([cx + (dx - rr) * r, cy + (dy - rr) * r, cx + (dx + rr) * r, cy + (dy + rr) * r], fill=fg)
    d.rounded_rectangle([cx - r * 0.84, cy + r * 0.05, cx + r * 0.84, cy + r * 0.55], radius=int(r * 0.25), fill=fg)


def logo_forge(d, cx, cy, r, fg):
    pts = [(cx + r * 0.9 * math.cos(math.pi / 6 + k * math.pi / 3),
            cy + r * 0.9 * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
    d.polygon(pts, fill=fg)
    inner = [(cx + r * 0.5 * math.cos(math.pi / 6 + k * math.pi / 3),
              cy + r * 0.5 * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
    d.polygon(inner, fill=INK)
    d.ellipse([cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22], fill=fg)


def logo_tidal(d, cx, cy, r, fg):
    w = int(max(6, r * 0.22))
    for row in (-0.35, 0.15, 0.65):
        pts = []
        for i in range(41):
            t = i / 40
            x = cx - r * 0.9 + t * r * 1.8
            y = cy + row * r + math.sin(t * math.pi * 2) * r * 0.16
            pts.append((x, y))
        d.line(pts, fill=fg, width=w, joint="curve")


def logo_orbit(d, cx, cy, r, fg):
    w = int(max(6, r * 0.16))
    d.ellipse([cx - r * 0.36, cy - r * 0.36, cx + r * 0.36, cy + r * 0.36], fill=fg)
    d.ellipse([cx - r * 0.95, cy - r * 0.42, cx + r * 0.95, cy + r * 0.42], outline=fg, width=w)
    d.ellipse([cx + r * 0.62 - r * 0.14, cy - r * 0.62 - r * 0.14, cx + r * 0.62 + r * 0.14, cy - r * 0.62 + r * 0.14], fill=GOLD)


LOGOS = {"bloom": logo_bloom, "volt": logo_volt, "nimbus": logo_nimbus,
         "forge": logo_forge, "tidal": logo_tidal, "orbit": logo_orbit}


def card_frame(bg):
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=bg, outline=INK, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=WHITE, width=4)
    return img, d


def render_company(cid, name, shares, col, dark):
    img, d = card_frame(col)
    # logo disc
    cx, cy, r = CARD_W / 2, 360, 170
    d.ellipse([cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14], fill=dark)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    LOGOS[cid](d, cx, cy, r * 0.78, col)
    # name plate
    rrect(d, [60, 600, CARD_W - 60, 700], 26, fill=dark)
    text_center(d, (CARD_W / 2, 650), name.upper(), font(FONT_BLACK, 66), WHITE)
    text_center(d, (CARD_W / 2, 760), f"{shares} SHARES", font(FONT_BOLD, 40), INK)
    text_center(d, (CARD_W / 2, 100), "PORTFOLIO", font(FONT_BOLD, 40), dark)
    return img


def render_empty(cid, name, shares, col, dark):
    """Greyed slot art so an empty grid cell still says which startup lives there."""
    img = Image.new("RGB", (CARD_W, CARD_H), PAPER)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=PAPER, outline=(200, 196, 186), width=8)
    pale = tuple(int(c * 0.35 + 247 * 0.65) for c in col)
    cx, cy, r = CARD_W / 2, 380, 170
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=pale, width=8)
    LOGOS[cid](d, cx, cy, r * 0.78, pale)
    text_center(d, (CARD_W / 2, 660), name.upper(), font(FONT_BLACK, 60), pale)
    return img


def render_cardback():
    img = Image.new("RGB", (CARD_W, CARD_H), SLATE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=SLATE, outline=INK, width=10)
    rrect(d, [40, 40, CARD_W - 40, CARD_H - 40], 30, fill=None, outline=(120, 130, 156), width=6)
    # sprouting seed / growth chart
    d.line([(150, 640), (250, 520), (330, 580), (460, 380)], fill=GREEN, width=26, joint="curve")
    d.polygon([(460, 380), (400, 386), (444, 440)], fill=GREEN)
    d.ellipse([CARD_W / 2 - 70, 180, CARD_W / 2 + 70, 320], fill=GOLD, outline=INK, width=6)
    text_center(d, (CARD_W / 2, 250), "$", font(FONT_BLACK, 92), INK)
    text_center(d, (CARD_W / 2, 740), "PORTFOLIO", font(FONT_BOLD, 44), WHITE)
    return img


# Action-card pictures: Google Noto Color Emoji, Apache 2.0 (github.com/googlefonts/noto-emoji),
# 512px PNGs from fonts.gstatic.com, cached in out/emoji/. Fluent 3D is the Ousted / Jack in the Box set;
# Portfolio uses Noto's flat style to match its flat share cards.
NOTO = "https://fonts.gstatic.com/s/e/notoemoji/latest/%s/512.png"

# alias, title, subtitle, emoji code, accent colour
ACTIONS = [
    ("act_draw", "DRAW", "pay the market, take the top card", "1f4e5", (74, 82, 104)),
    ("act_take", "TAKE", "a market card and its coins", "1f4b0", (196, 140, 20)),
    ("act_invest", "INVEST", "a card into your portfolio", "1f4c8", GREEN_DARK),
    ("act_sell", "SELL", "put a card up on the market", "1f3f7", (200, 92, 40)),
]


def emoji(code):
    path = os.path.join(OUT_DIR, "emoji", code + ".png")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(NOTO % code, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(path).convert("RGBA")


def render_action(title, sub, code, accent):
    """Cream card, accent frame, one big emoji: reads as a move, not a share."""
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=PAPER, outline=INK, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=accent, width=8)
    pic = emoji(code).resize((380, 380), Image.LANCZOS)
    img.paste(pic, (int(CARD_W / 2 - 190), 110), pic)
    rrect(d, [60, 560, CARD_W - 60, 680], 30, fill=accent)
    text_center(d, (CARD_W / 2, 620), title, font(FONT_BLACK, 76), WHITE)
    text_center(d, (CARD_W / 2, 745), sub, font(FONT_BOLD, 35), INK)
    return img


def render_board():
    W, H = 1600, 1000
    img = Image.new("RGB", (W, H), (236, 240, 246))
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(238 - 26 * t), int(242 - 22 * t), int(248 - 14 * t)))
    # faint grid paper
    for x in range(0, W, 80):
        d.line([(x, 0), (x, H)], fill=(222, 228, 238), width=2)
    for y in range(0, H, 80):
        d.line([(0, y), (W, y)], fill=(222, 228, 238), width=2)
    return img


def render_banner():
    """1680x1200 (7:5), the games-page banner spec (Ankit 2026-10-13): the background bleeds to every edge and
    all the art sits inside the tile safe zone x 170..1510, y 90..1110 (check with scripts/preview_tiles.py)."""
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), (28, 32, 48))
    d = ImageDraw.Draw(img)
    for x in range(60, W, 90):  # faint dotted grid, full bleed
        for y in range(60, H, 90):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(48, 54, 76))
    # rising bar chart in the five startups' colours (Bloom was cut 2026-10-15)
    live = [c for c in COMPANIES if c[0] != "bloom"]
    base, bar_w, gap = 1010, 170, 62
    x0 = (W - (len(live) * bar_w + (len(live) - 1) * gap)) // 2
    for k, (cid, name, shares, col, dark) in enumerate(live):
        h = 300 + k * 125
        x = x0 + k * (bar_w + gap)
        rrect(d, [x, base - h, x + bar_w, base], 30, fill=col, outline=INK, width=8)
        LOGOS[cid](d, x + bar_w / 2, base - h + 95, 58, WHITE)
    d.rounded_rectangle([x0 - 50, base, W - x0 + 50, base + 22], radius=10, fill=(120, 130, 156))
    # coin arc rising over the chart
    for k, (cx, cy) in enumerate([(330, 470), (470, 340), (640, 250), (830, 200), (1030, 185)]):
        r = 52 + k * 6
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD, outline=INK, width=7)
        text_center(d, (cx, cy), "$", font(FONT_BLACK, int(r * 1.1)), INK)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), (36, 42, 62))
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(30 + 14 * t), int(36 + 14 * t), int(56 + 20 * t)))
    # soft dotted grid
    for x in range(40, W, 80):
        for y in range(40, H, 80):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(60, 68, 92))
    return img


RENDERS = {
    "cardback": render_cardback,
    "board": render_board,
    "banner": render_banner,
    "wallpaper": render_wallpaper,
}
for _cid, _name, _shares, _col, _dark in COMPANIES:
    RENDERS[_cid] = (lambda c=_cid, n=_name, s=_shares, col=_col, dk=_dark: render_company(c, n, s, col, dk))
    RENDERS["empty_" + _cid] = (lambda c=_cid, n=_name, s=_shares, col=_col, dk=_dark: render_empty(c, n, s, col, dk))
for _alias, _title, _sub, _code, _accent in ACTIONS:
    RENDERS[_alias] = (lambda t=_title, s=_sub, c=_code, a=_accent: render_action(t, s, c, a))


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


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--verify", action="store_true", help="sha1-compare local renders with live URLs")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}

    if args.verify:
        ok = True
        for alias, url in urls.items():
            local = open(os.path.join(OUT_DIR, alias + ".png"), "rb").read()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            live = urllib.request.urlopen(req, timeout=60).read()
            same = sha1(local) == sha1(live)
            ok = ok and same
            print(("OK  " if same else "DIFF"), alias, url)
        print("all match:", ok)
        return

    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))  # new bytes every run -> CDN purge works
        img.save(path, pnginfo=meta)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            print("  uploaded", url)
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
