#!/usr/bin/env python3
"""Render and upload every Oxygen image asset.

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/oxygen/gen_oxygen_images.py --local   # render only
  /usr/bin/python3 scripts/oxygen/gen_oxygen_images.py           # render + upload

Assets (all 600x600 squares unless noted; the widget uses ratio "1"):
  t1..t4       hidden sample art (tier shape + "?"), the card faces on the track
  v0..v15      value faces, shown only when a sample is banked
  station, oxygen, dive              info cards in the control row
  btn_dive, btn_back, btn_take, btn_leave, btn_drop   clickable button cards
  blank        emptyImage for an emptied track cell
  banner (1680x1200, 7:5), wallpaper (1600x900), board (1200x750 widget background)

Writes scripts/oxygen/oxygen_images.json — alias -> version-less Cloudinary URL.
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
OUT_JSON = os.path.join(HERE, "oxygen_images.json")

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
FOLDER = "images/zee_games/oxygen"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

S = 600

# Palette — deep space navy, cyan trim, four tier colours
NAVY = (11, 29, 58)
NAVY_LIGHT = (22, 48, 88)
PANEL = (16, 38, 72)
CYAN = (79, 209, 224)
WHITE = (255, 255, 255)
INK = (8, 18, 36)
PALE = (232, 241, 255)
RED = (230, 70, 70)
GREEN = (62, 207, 142)
AMBER = (244, 185, 66)

TIERS = {
    1: {"color": (143, 163, 191), "sides": 3, "name": "Dust", "range": "0-3"},
    2: {"color": (62, 207, 142), "sides": 4, "name": "Ore", "range": "4-7"},
    3: {"color": (244, 185, 66), "sides": 5, "name": "Crystal", "range": "8-11"},
    4: {"color": (224, 82, 151), "sides": 6, "name": "Core", "range": "12-15"},
}


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def stars(draw, w, h, seed=7, n=60):
    import random
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.randrange(w), rnd.randrange(h)
        r = rnd.choice([1, 1, 2, 2, 3])
        c = rnd.choice([(200, 215, 240), (160, 180, 210), (255, 255, 255)])
        draw.ellipse([x - r, y - r, x + r, y + r], fill=c)


def polygon_pts(cx, cy, r, sides, rot=-math.pi / 2):
    return [(cx + r * math.cos(rot + 2 * math.pi * k / sides),
             cy + r * math.sin(rot + 2 * math.pi * k / sides)) for k in range(sides)]


def card_frame(bg=PANEL, outline=CYAN):
    img = Image.new("RGB", (S, S), NAVY)
    d = ImageDraw.Draw(img)
    stars(d, S, S, seed=3, n=25)
    rrect(d, [14, 14, S - 15, S - 15], 40, fill=bg, outline=outline, width=8)
    return img, d


def tier_shape(d, tier, cx, cy, r, darker=False):
    t = TIERS[tier]
    col = t["color"]
    if darker:
        col = tuple(int(c * 0.55) for c in col)
    pts = polygon_pts(cx, cy, r, t["sides"])
    d.polygon(pts, fill=col, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=8, joint="curve")
    inner = polygon_pts(cx, cy, r * 0.78, t["sides"])
    d.line(inner + [inner[0]], fill=tuple(min(255, c + 40) for c in col), width=4, joint="curve")


def render_tier(tier):
    t = TIERS[tier]
    img, d = card_frame()
    text_center(d, (S / 2, 70), f"TIER {tier}", font(FONT_BLACK, 56), t["color"])
    tier_shape(d, tier, S / 2, 290, 170)
    text_center(d, (S / 2, 290), "?", font(FONT_BLACK, 150), INK)
    text_center(d, (S / 2, 505), f"{t['range']} points", font(FONT_BOLD, 50), PALE)
    return img


def render_value(v):
    tier = v // 4 + 1
    t = TIERS[tier]
    img, d = card_frame()
    text_center(d, (S / 2, 70), f"TIER {tier}", font(FONT_BLACK, 56), t["color"])
    tier_shape(d, tier, S / 2, 290, 170)
    text_center(d, (S / 2, 290), str(v), font(FONT_BLACK, 170), INK)
    text_center(d, (S / 2, 505), "point" if v == 1 else "points", font(FONT_BOLD, 50), PALE)
    return img


def render_blank():
    img = Image.new("RGB", (S, S), NAVY)
    d = ImageDraw.Draw(img)
    stars(d, S, S, seed=11, n=20)
    # dotted tether ring where a sample used to be
    cx, cy, r = S / 2, S / 2, 150
    for k in range(24):
        a = 2 * math.pi * k / 24
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=NAVY_LIGHT)
    return img


def render_station():
    img, d = card_frame(bg=NAVY_LIGHT)
    text_center(d, (S / 2, 62), "STATION", font(FONT_BLACK, 54), CYAN)
    # hull
    rrect(d, [150, 200, 450, 380], 40, fill=(200, 212, 230), outline=INK, width=8)
    # window
    d.ellipse([260, 250, 340, 330], fill=CYAN, outline=INK, width=6)
    # solar panels
    for x0, x1 in ((40, 140), (460, 560)):
        rrect(d, [x0, 240, x1, 340], 8, fill=(40, 90, 170), outline=INK, width=6)
        for gx in range(x0 + 20, x1, 25):
            d.line([(gx, 246), (gx, 334)], fill=INK, width=3)
    d.rectangle([140, 285, 150, 295], fill=INK)
    d.rectangle([450, 285, 460, 295], fill=INK)
    # tether
    d.line([(S / 2, 380), (S / 2, 520)], fill=CYAN, width=8)
    text_center(d, (S / 2, 540), "home base", font(FONT_BOLD, 40), PALE)
    return img


def render_oxygen():
    img, d = card_frame(bg=NAVY_LIGHT)
    text_center(d, (S / 2, 62), "OXYGEN", font(FONT_BLACK, 54), CYAN)
    # tank
    rrect(d, [210, 150, 390, 500], 70, fill=(230, 236, 245), outline=INK, width=8)
    rrect(d, [270, 110, 330, 160], 12, fill=(120, 130, 150), outline=INK, width=6)
    rrect(d, [240, 230, 360, 450], 30, fill=CYAN)
    text_center(d, (S / 2, 340), "O2", font(FONT_BLACK, 86), INK)
    text_center(d, (S / 2, 545), "shared tank", font(FONT_BOLD, 38), PALE)
    return img


def render_dive():
    img, d = card_frame(bg=NAVY_LIGHT)
    text_center(d, (S / 2, 62), "SPACEWALK", font(FONT_BLACK, 50), CYAN)
    # astronaut helmet
    d.ellipse([190, 150, 410, 370], fill=(230, 236, 245), outline=INK, width=8)
    d.ellipse([225, 190, 375, 330], fill=NAVY, outline=INK, width=6)
    d.ellipse([250, 205, 300, 245], fill=(70, 110, 170))
    rrect(d, [220, 360, 380, 470], 30, fill=(230, 236, 245), outline=INK, width=8)
    text_center(d, (S / 2, 540), "of 3", font(FONT_BOLD, 40), PALE)
    return img


def arrow(d, cx, cy, size, down, color):
    s = size
    if down:
        pts = [(cx - s * 0.35, cy - s), (cx + s * 0.35, cy - s), (cx + s * 0.35, cy),
               (cx + s * 0.75, cy), (cx, cy + s), (cx - s * 0.75, cy), (cx - s * 0.35, cy)]
    else:
        pts = [(cx - s * 0.35, cy + s), (cx + s * 0.35, cy + s), (cx + s * 0.35, cy),
               (cx + s * 0.75, cy), (cx, cy - s), (cx - s * 0.75, cy), (cx - s * 0.35, cy)]
    d.polygon(pts, fill=color, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=8, joint="curve")


# Action-card pictures: Microsoft Fluent Emoji 3D, MIT licence (github.com/microsoft/fluentui-emoji)
# (Ankit 2026-10-05: the drawn glyphs looked plain).
FLUENT = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/"
FLUENT_ART = {
    "btn_dive": "Down arrow/3D/down_arrow_3d.png",
    "btn_back": "Up arrow/3D/up_arrow_3d.png",
    "btn_take": "Gem stone/3D/gem_stone_3d.png",
    "btn_leave": "Cross mark/3D/cross_mark_3d.png",
    "btn_drop": "Outbox tray/3D/outbox_tray_3d.png",
}


def fluent(key, size):
    import urllib.parse
    cache = os.path.join(OUT_DIR, "fluent")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, key + ".png")
    if not os.path.exists(path):
        req = urllib.request.Request(FLUENT + urllib.parse.quote(FLUENT_ART[key]), headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)


def render_button(title, sub, color, key):
    img, d = card_frame(bg=color)
    text_center(d, (S / 2, 72), title, font(FONT_BLACK, 58), INK)
    art = fluent(key, 300)
    img.paste(art, (int(S / 2 - 150), 140), art)
    text_center(d, (S / 2, 520), sub, font(FONT_BOLD, 40), INK)
    return img


def render_btn_dive():
    return render_button("DEEPER", "keep going out", (70, 150, 230), "btn_dive")


def render_btn_back():
    return render_button("TURN BACK", "head for the station", (240, 170, 70), "btn_back")


def render_btn_take():
    return render_button("TAKE IT", "+1 weight, -1 oxygen/turn", GREEN, "btn_take")


def render_btn_leave():
    return render_button("LEAVE IT", "do nothing here", (200, 205, 215), "btn_leave")


def render_btn_drop():
    return render_button("DROP ONE", "lighten your load", (235, 120, 120), "btn_drop")


def render_banner():
    """7:5 (1680x1200) for the games-page tile (192 px tall, 1.18:1 to 1.52:1, object-fit cover). All the
    art sits in the safe zone x 170..1510, y 90..1110; only the starfield reaches the edges. Station
    top-left, the tether sweeping down-right with the astronaut on it, samples along the way, O2 tank
    bottom-left."""
    W, H = 1680, 1200
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    stars(d, W, H, seed=5, n=240)
    # station top-left
    rrect(d, [200, 130, 530, 310], 50, fill=(200, 212, 230), outline=INK, width=10)
    d.ellipse([325, 180, 405, 260], fill=CYAN, outline=INK, width=8)
    for x0, x1 in ((530, 670),):
        rrect(d, [x0, 175, x1, 265], 10, fill=(40, 90, 170), outline=INK, width=8)

    # tether sweeping down-right across the frame
    def tether(t):
        return 365 + 1000 * t, 310 + 640 * t * t
    d.line([tether(i / 40) for i in range(41)], fill=CYAN, width=14, joint="curve")
    # astronaut on the tether
    ax, ay = tether(0.5)
    ay += 10
    d.ellipse([ax - 75, ay - 75, ax + 75, ay + 75], fill=(230, 236, 245), outline=INK, width=10)
    d.ellipse([ax - 50, ay - 50, ax + 50, ay + 50], fill=NAVY, outline=INK, width=8)
    d.ellipse([ax - 35, ay - 40, ax - 5, ay - 15], fill=(70, 110, 170))
    rrect(d, [ax - 60, ay + 70, ax + 60, ay + 190], 30, fill=(230, 236, 245), outline=INK, width=10)
    # samples along the way
    tier_shape(d, 1, 620, 570, 60)
    x, y = tether(0.72)
    tier_shape(d, 2, x, y, 72)
    x, y = tether(0.97)
    tier_shape(d, 3, x, y - 20, 84)
    tier_shape(d, 4, 1360, 360, 100)
    # oxygen tank bottom-left
    rrect(d, [210, 780, 350, 1070], 60, fill=(230, 236, 245), outline=INK, width=10)
    rrect(d, [240, 850, 320, 1020], 26, fill=CYAN)
    text_center(d, (280, 935), "O2", font(FONT_BLACK, 52), INK)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(8 + 10 * t), int(20 + 18 * t), int(44 + 30 * t)))
    stars(d, W, H, seed=9, n=260)
    return img


# The two display cells stand apart from the navy track (Ankit 2026-10-05): a warm cream panel, amber edge.
DISPLAY_BG = (255, 241, 206)
DISPLAY_EDGE = AMBER


def render_oxygen_level(n, full=25):
    """Grid cell 1 (Ankit 2026-10-05: no labels, the board's first cell shows the oxygen left): the tank
    drains with n, turns red at 5 or less, and the number sits large on the tank."""
    img, d = card_frame(bg=DISPLAY_BG, outline=RED if n <= 5 else DISPLAY_EDGE)
    text_center(d, (S / 2, 62), "OXYGEN", font(FONT_BLACK, 54), RED if n <= 5 else INK)
    rrect(d, [180, 140, 420, 520], 80, fill=(230, 236, 245), outline=INK, width=8)
    rrect(d, [265, 100, 335, 150], 12, fill=(120, 130, 150), outline=INK, width=6)
    top, bottom = 170, 490
    level = bottom - (bottom - top) * max(0, min(n, full)) / full
    if n > 0:
        rrect(d, [205, int(level), 395, bottom], 50 if bottom - level > 100 else 20, fill=RED if n <= 5 else CYAN)
    text_center(d, (S / 2, 330), str(n), font(FONT_BLACK, 150), INK)
    return img


def render_walk(n, total=3):
    """Grid cell 2: which spacewalk this is."""
    img, d = card_frame(bg=DISPLAY_BG, outline=DISPLAY_EDGE)
    text_center(d, (S / 2, 62), "SPACEWALK", font(FONT_BLACK, 50), INK)
    d.ellipse([215, 120, 385, 290], fill=(230, 236, 245), outline=INK, width=8)
    d.ellipse([242, 150, 358, 262], fill=NAVY, outline=INK, width=6)
    d.ellipse([262, 162, 300, 192], fill=(70, 110, 170))
    text_center(d, (S / 2, 420), "%d of %d" % (n, total), font(FONT_BLACK, 120), INK)
    return img


def render_board():
    W, H = 1200, 750
    img = Image.new("RGB", (W, H), (9, 22, 46))
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(9 + 6 * t), int(22 + 10 * t), int(46 + 22 * t)))
    stars(d, W, H, seed=13, n=120)
    return img


RENDERS = {
    "t1": lambda: render_tier(1),
    "t2": lambda: render_tier(2),
    "t3": lambda: render_tier(3),
    "t4": lambda: render_tier(4),
    "blank": render_blank,
    "station": render_station,
    "oxygen": render_oxygen,
    "dive": render_dive,
    "btn_dive": render_btn_dive,
    "btn_back": render_btn_back,
    "btn_take": render_btn_take,
    "btn_leave": render_btn_leave,
    "btn_drop": render_btn_drop,
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "board": render_board,
}
for _v in range(16):
    RENDERS[f"v{_v}"] = (lambda v: (lambda: render_value(v)))(_v)
for _n in range(26):
    RENDERS[f"ox_{_n}"] = (lambda n: (lambda: render_oxygen_level(n)))(_n)
for _n in range(1, 4):
    RENDERS[f"walk_{_n}"] = (lambda n: (lambda: render_walk(n)))(_n)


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    ap.add_argument("--verify", action="store_true", help="sha1-compare live URLs with local files")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    if args.verify:
        bad = 0
        for alias, url in urls.items():
            local = hashlib.sha1(open(os.path.join(OUT_DIR, alias + ".png"), "rb").read()).hexdigest()
            live = hashlib.sha1(urllib.request.urlopen(url, timeout=60).read()).hexdigest()
            ok = local == live
            bad += 0 if ok else 1
            print(("ok  " if ok else "DIFF"), alias, url)
        print("mismatches:", bad)
        return
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))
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
