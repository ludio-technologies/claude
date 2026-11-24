#!/usr/bin/env python3
"""Render and upload the Brain Freeze image assets: banner, wallpaper, cardback,
the empty-tub / spacer images, the 40 flavour cards (4 flavours x 1-10) and the
24 scoop cards (4 flavours x 6, the 6th of each flavour being the FANCY x2
scoop), the 35 video-box cone cards (every 1-3 scoop multiset + "cone_freeze")
and the tutorial's worked-example picture. Flat-colour Pillow art, our own
ice-cream motif, no third-party IP.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/brain_freeze/gen_brain_freeze_images.py --local   # render only
  /usr/bin/python3 scripts/brain_freeze/gen_brain_freeze_images.py           # render + upload
  /usr/bin/python3 scripts/brain_freeze/gen_brain_freeze_images.py --only banner,cardback

Writes scripts/brain_freeze/brain_freeze_images.json — alias -> version-less
Cloudinary URL, read by gen_brain_freeze_cards.py and gen_brain_freeze.py.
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
OUT_JSON = os.path.join(HERE, "brain_freeze_images.json")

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
FOLDER = "images/zee_games/brain_freeze"

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# flavour id -> (display name, scoop colour, dark, light panel)
FLAVOURS = {
    "strawberry": ("Strawberry", (240, 98, 146),  (140, 30, 70),   (253, 226, 236)),
    "mint":       ("Mint",       (72, 190, 150),  (18, 96, 72),    (214, 244, 232)),
    "blueberry":  ("Blueberry",  (92, 120, 220),  (36, 50, 130),   (220, 226, 250)),
    "mango":      ("Mango",      (250, 170, 50),  (150, 84, 10),   (254, 236, 200)),
}
FLAVOUR_ORDER = ["strawberry", "mint", "blueberry", "mango"]
RANKS = list(range(1, 11))
SCOOPS_PER_TUB = 6          # scoop k = 1..6; the 6th is the fancy one (x2)

ICE = (214, 236, 250)        # pale ice blue
ICE_DARK = (176, 210, 236)
NAVY = (30, 52, 92)
CREAM = (255, 248, 236)
WAFFLE = (222, 170, 96)
WAFFLE_DARK = (170, 118, 52)
WHITE = (255, 255, 255)
GREY = (200, 205, 212)
GREY_DARK = (120, 128, 140)


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def lighten(rgb, f):
    return tuple(int(c + (255 - c) * f) for c in rgb)


def draw_cone(d, cx, top_y, width, height, fill=WAFFLE, grid=WAFFLE_DARK):
    """Downward-pointing waffle cone whose top edge is centred on (cx, top_y)."""
    pts = [(cx - width / 2, top_y), (cx + width / 2, top_y), (cx, top_y + height)]
    d.polygon(pts, fill=fill)
    # waffle lattice, clipped to the triangle by drawing then re-masking is
    # overkill: draw diagonal lines only inside the shrinking width
    steps = 6
    for i in range(1, steps):
        y = top_y + height * i / steps
        half = (width / 2) * (1 - i / steps)
        d.line([(cx - half, y), (cx + half, y)], fill=grid, width=3)
    for i in range(1, steps):
        # slanted lines from the top edge to the tip
        x0 = cx - width / 2 + width * i / steps
        d.line([(x0, top_y), (cx, top_y + height)], fill=grid, width=3)
    d.line(pts + [pts[0]], fill=grid, width=4, joint="curve")


def draw_scoop(d, cx, cy, r, colour, dark, highlight=True, outline_w=5):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour, outline=dark, width=outline_w)
    if highlight:
        hr = r * 0.32
        d.ellipse([cx - r * 0.45 - hr, cy - r * 0.45 - hr, cx - r * 0.45 + hr, cy - r * 0.45 + hr],
                  fill=lighten(colour, 0.45))


def draw_sprinkles(d, cx, cy, r, seed=7):
    """Short coloured dashes scattered over a scoop (the FANCY marker)."""
    rnd = _Rand(seed)
    palette = [(255, 255, 255), (255, 214, 60), (60, 120, 255), (255, 80, 120), (60, 200, 120)]
    for _ in range(26):
        ang = rnd.next() * math.tau
        rad = math.sqrt(rnd.next()) * r * 0.82
        x, y = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad
        a2 = rnd.next() * math.tau
        dx, dy = math.cos(a2) * 14, math.sin(a2) * 14
        d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=palette[int(rnd.next() * len(palette))], width=7)


class _Rand:
    """Tiny deterministic LCG so renders are byte-stable across runs."""

    def __init__(self, seed):
        self.s = seed * 2654435761 % (2 ** 32)

    def next(self):
        self.s = (1103515245 * self.s + 12345) % (2 ** 31)
        return self.s / (2 ** 31)


# ── card faces ──────────────────────────────────────────────────────────────
def render_card(flavour, rank):
    name, col, dark, light = FLAVOURS[flavour]
    W, H = 580, 750
    img = Image.new("RGB", (W, H), col)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([28, 28, W - 28, H - 28], radius=36, fill=light)
    # cone + one scoop behind the number
    draw_cone(d, W / 2, H / 2 + 20, 250, 300)
    draw_scoop(d, W / 2, H / 2 - 60, 140, col, dark)
    # big number on the scoop
    text_center(d, (W / 2, H / 2 - 60), str(rank), font(190 if rank < 10 else 170), WHITE)
    # flavour name band at the bottom
    d.rounded_rectangle([60, H - 130, W - 60, H - 60], radius=24, fill=col)
    text_center(d, (W / 2, H - 95), name.upper(), font(42), WHITE)
    # no corner indices: the big number on the scoop is the rank (Ankit 2026-09-30)
    return img


def render_scoop_card(flavour, k):
    name, col, dark, light = FLAVOURS[flavour]
    fancy = k == SCOOPS_PER_TUB
    W, H = 580, 750
    img = Image.new("RGB", (W, H), dark if fancy else light)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([28, 28, W - 28, H - 28], radius=36, fill=light if fancy else lighten(col, 0.75))
    draw_scoop(d, W / 2, H / 2 - 40, 170, col, dark)
    if fancy:
        draw_sprinkles(d, W / 2, H / 2 - 40, 170, seed=FLAVOUR_ORDER.index(flavour) + 3)
        text_center(d, (W / 2, 95), "FANCY SCOOP", font(48), dark)
        d.rounded_rectangle([60, H - 130, W - 60, H - 60], radius=24, fill=dark)
        text_center(d, (W / 2, H - 95), name.upper() + "  x2", font(42), WHITE)
    else:
        text_center(d, (W / 2, 95), "SCOOP", font(52), dark)
        d.rounded_rectangle([60, H - 130, W - 60, H - 60], radius=24, fill=col)
        text_center(d, (W / 2, H - 95), name.upper(), font(42), WHITE)
    return img


def cone_combos():
    """Every cone a player can hold: per-flavour scoop counts (FLAVOUR_ORDER), 1-3 scoops in total.
    A flavour may repeat (two mint tricks = two mint scoops), so these are multisets: 4 + 10 + 20 = 34."""
    out = []
    for total in (1, 2, 3):
        for a in range(total + 1):
            for b in range(total - a + 1):
                for c in range(total - a - b + 1):
                    out.append((a, b, c, total - a - b - c))
    return out


def cone_name(counts):
    return "cone_" + "".join(str(n) for n in counts)


def render_cone_card(counts):
    """The video-box card: a cone stacked with exactly these scoops (bottom-up in flavour order)."""
    W, H = 580, 750
    img = Image.new("RGB", (W, H), ICE_DARK)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([28, 28, W - 28, H - 28], radius=36, fill=ICE)
    flavours = [f for f, n in zip(FLAVOUR_ORDER, counts) for _ in range(n)]
    total = len(flavours)
    draw_cone(d, W / 2, 520, 230, 190)
    for i, fl in enumerate(flavours):
        _, col, dark, _ = FLAVOURS[fl]
        draw_scoop(d, W / 2, 480 - i * 128, 95, col, dark, outline_w=6)
    label = {1: "1 SCOOP", 2: "2 SCOOPS", 3: "3 SCOOPS - FULL!"}[total]
    if total < 3:
        text_center(d, (W / 2, 80), label, font(50), NAVY)
    else:
        d.rounded_rectangle([60, 40, W - 60, 110], radius=24, fill=NAVY)
        text_center(d, (W / 2, 75), label, font(40), WHITE)
    return img


def render_freeze_card():
    """The video-box card for a player who took a 4th scoop."""
    W, H = 580, 750
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([28, 28, W - 28, H - 28], radius=36, fill=(200, 228, 250))
    rnd = _Rand(13)
    for _ in range(18):   # frost sparkles
        x, y = 60 + rnd.next() * (W - 120), 60 + rnd.next() * (H - 120)
        l = 8 + rnd.next() * 12
        d.line([(x - l, y), (x + l, y)], fill=WHITE, width=4)
        d.line([(x, y - l), (x, y + l)], fill=WHITE, width=4)
    draw_cone(d, W / 2 - 30, 560, 180, 150)
    for i, fl in enumerate(["mango", "blueberry", "mint"]):
        _, col, dark, _ = FLAVOURS[fl]
        draw_scoop(d, W / 2 - 30 + i * 12, 520 - i * 100, 80, col, dark, outline_w=5)
    _, col, dark, _ = FLAVOURS["strawberry"]
    draw_scoop(d, W / 2 + 120, 250, 75, col, dark, outline_w=5)   # the toppling 4th
    d.rounded_rectangle([50, 50, W - 50, 160], radius=26, fill=NAVY)
    text_center(d, (W / 2, 105), "BRAIN FREEZE!", font(54), WHITE)
    d.rounded_rectangle([60, H - 130, W - 60, H - 60], radius=24, fill=NAVY)
    text_center(d, (W / 2, H - 95), "0 points this round", font(36), WHITE)
    return img


def render_tutorial_example():
    """Worked example for the tutorial: a broken trick, who wins it, and what each scoop choice scores."""
    W, H = 1200, 900
    img = Image.new("RGB", (W, H), ICE)
    d = ImageDraw.Draw(img)
    cw, ch = 220, 284
    plays = [("Alice leads", "mint", 7), ("Bob follows", "mint", 4), ("Cara has no mint", "mango", 2)]
    for i, (who, fl, rank) in enumerate(plays):
        x = 150 + i * 330
        card = render_card(fl, rank).resize((cw, ch))
        img.paste(card, (x, 70))
        text_center(d, (x + cw / 2, 40), who, font(30), NAVY)
    # the winner
    wx = 150 + 2 * 330
    d.rounded_rectangle([wx - 10, 60, wx + cw + 10, 70 + ch + 10], radius=20, outline=(220, 40, 40), width=8)
    text_center(d, (W / 2, 400), "Someone broke flavor, so the LOWEST card wins: Cara!", font(34), NAVY)
    text_center(d, (W / 2, 450), "Cara keeps ALL 3 cards: 2 mint + 1 mango.", font(34), NAVY)
    text_center(d, (W / 2, 520), "Then she must take ONE scoop of a flavor in the trick:", font(34), NAVY)
    for i, (fl, txt) in enumerate([("mint", "MINT scoop = 2 points"), ("mango", "MANGO scoop = 1 point")]):
        _, col, dark, _ = FLAVOURS[fl]
        x0 = 70 + i * 550
        d.rounded_rectangle([x0, 570, x0 + 510, 720], radius=30, fill=lighten(col, 0.7), outline=dark, width=5)
        draw_scoop(d, x0 + 65, 645, 42, col, dark, outline_w=4)
        text_center(d, (x0 + 305, 625), txt, font(30), dark)
        text_center(d, (x0 + 305, 670), "(1 per " + fl + " card she has)", font(24), dark)
    text_center(d, (W / 2, 780), "Scoops keep counting cards of their flavor you win later.", font(32), NAVY)
    text_center(d, (W / 2, 830), "A FANCY scoop counts double. A 4th scoop = BRAIN FREEZE.", font(32), NAVY)
    return img


def render_empty_tub():
    W, H = 580, 750
    img = Image.new("RGB", (W, H), GREY)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([28, 28, W - 28, H - 28], radius=36, fill=(232, 235, 240))
    # an empty tub: a wide rounded bowl with a rim
    d.rounded_rectangle([90, H / 2 - 60, W - 90, H / 2 + 160], radius=50, fill=GREY, outline=GREY_DARK, width=6)
    d.rounded_rectangle([70, H / 2 - 100, W - 70, H / 2 - 40], radius=24, fill=(214, 218, 225), outline=GREY_DARK, width=6)
    text_center(d, (W / 2, 120), "EMPTY", font(64), GREY_DARK)
    text_center(d, (W / 2, H - 100), "no scoops left", font(34), GREY_DARK)
    return img


def render_spacer():
    # fully transparent slot filler for the widget grid
    return Image.new("RGBA", (580, 750), (0, 0, 0, 0))


def render_cardback():
    W, H = 580, 750
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([22, 22, W - 22, H - 22], radius=40, outline=ICE, width=10)
    d.rounded_rectangle([46, 46, W - 46, H - 46], radius=30, outline=(70, 96, 140), width=4)
    draw_cone(d, W / 2, H / 2 + 40, 200, 250)
    ys = [H / 2 + 40 - 40, H / 2 + 40 - 150, H / 2 + 40 - 260]
    for fl, y in zip(["mango", "mint", "strawberry"], ys):
        _, col, dark, _ = FLAVOURS[fl]
        draw_scoop(d, W / 2, y, 80, col, dark)
    return img


def render_banner():
    # 7:5 (1680x1200) for the games-page tile, which is object-fit: cover at
    # 1.18:1-1.52:1. The three cones sit inside the safe zone x 170..1510,
    # y 90..1110; only the rings and sparkles bleed to the edges.
    W, S = 1680, 1200
    dy = 60                    # cone art keeps its square-banner y positions, shifted down
    img = Image.new("RGB", (W, S), ICE)
    d = ImageDraw.Draw(img)
    # soft rings
    for r, c in ((520, (200, 228, 246)), (400, (188, 220, 244)), (280, (176, 212, 240))):
        d.ellipse([W / 2 - r, S / 2 - r, W / 2 + r, S / 2 + r], fill=c)
    # snowflake-ish sparkles
    rnd = _Rand(11)
    for _ in range(65):
        x, y = rnd.next() * W, rnd.next() * S
        l = 10 + rnd.next() * 18
        d.line([(x - l, y), (x + l, y)], fill=WHITE, width=4)
        d.line([(x, y - l), (x, y + l)], fill=WHITE, width=4)
    # two smaller cones either side
    for sx, flavs in ((330, ("mint", "strawberry")), (1370, ("blueberry", "mango"))):
        draw_cone(d, sx, 740 + dy, 210, 240)
        for fl, y, r in zip(flavs, (680, 540), (110, 100)):
            _, col, dark, _ = FLAVOURS[fl]
            draw_scoop(d, sx, y + dy, r, col, dark, outline_w=7)
    # a tall cone with three scoops and a wobbling fourth (nudged left so the
    # stack plus the off-centre top scoop reads as centred)
    cx = W / 2 - 40
    draw_cone(d, cx, 700 + dy, 300, 320)
    for fl, y, r in (("mango", 640, 150), ("blueberry", 470, 140), ("mint", 310, 130)):
        _, col, dark, _ = FLAVOURS[fl]
        draw_scoop(d, cx, y + dy, r, col, dark, outline_w=8)
    _, col, dark, _ = FLAVOURS["strawberry"]
    draw_scoop(d, cx + 150, 170 + dy, 120, col, dark, outline_w=8)
    draw_sprinkles(d, cx + 150, 170 + dy, 120, seed=5)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), ICE)
    d = ImageDraw.Draw(img)
    step = 200
    for row, y in enumerate(range(60, H + step, step)):
        for x in range(60 + (row % 2) * step // 2, W + step, step):
            d.ellipse([x - 42, y - 42, x + 42, y + 42], outline=ICE_DARK, width=5)
            d.polygon([(x - 30, y + 30), (x + 30, y + 30), (x, y + 90)], outline=ICE_DARK, width=5)
    return img


RENDERS = {
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "cardback": render_cardback,
    "empty_tub": render_empty_tub,
    "spacer": render_spacer,
}
for _f in FLAVOUR_ORDER:
    for _r in RANKS:
        RENDERS[f"{_f}_{_r}"] = (lambda f=_f, r=_r: render_card(f, r))
    for _k in range(1, SCOOPS_PER_TUB + 1):
        RENDERS[f"scoop_{_f}_{_k}"] = (lambda f=_f, k=_k: render_scoop_card(f, k))
for _c in cone_combos():
    RENDERS[cone_name(_c)] = (lambda c=_c: render_cone_card(c))
RENDERS["cone_freeze"] = render_freeze_card
RENDERS["tut_example"] = render_tutorial_example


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


def contact_sheet(paths, out, cols=10, thumb=(100, 150)):
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb[0], rows * thumb[1]), WHITE)
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGBA")
        im.thumbnail(thumb)
        sheet.paste(im, ((i % cols) * thumb[0], (i // cols) * thumb[1]), im)
    sheet.save(out)
    print("contact sheet", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    if only == {"cones"}:   # the 35 video-box cone cards + the tutorial example
        only = {a for a in RENDERS if a.startswith("cone_") or a == "tut_example"}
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
        if alias not in ("banner", "wallpaper"):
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
