#!/usr/bin/env python3
"""Render and upload every Contagious image asset (Growl retheme, office-cold
theme): the five card faces, the Night Shift / Final Night Shift cards, the
cardback, the empty "in play" slot, the two status badges (Healthy / Carrier),
banner, wallpaper and the in-game cheatsheet.

Flat-colour Pillow art, no third-party IP. Run with the system python, which
has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/contagious/gen_contagious_images.py --local   # render only
  /usr/bin/python3 scripts/contagious/gen_contagious_images.py           # render + upload

Writes scripts/contagious/contagious_images.json — alias -> version-less
Cloudinary URL, read by gen_contagious_cards.py and gen_contagious.py.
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
OUT_JSON = os.path.join(HERE, "contagious_images.json")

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
FOLDER = "images/zee_games/contagious"

FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"

CARD_W, CARD_H = 650, 840  # 0.773, the Emeralds / Roundabout / Willpower shape (Ankit 2026-09-30)

# Palette (office cold)
INK = (30, 41, 51)
PAPER = (247, 246, 240)
WHITE = (255, 255, 255)
MINT = (206, 236, 223)
TEAL = (33, 128, 118)
SNEEZE_BG = (196, 214, 92)      # sickly yellow-green
SICK_BG = (123, 141, 160)       # grey-blue
VIT_BG = (240, 150, 60)         # orange
TISSUE_BG = (176, 212, 236)     # light blue
COFFEE_BG = (120, 78, 48)       # brown
NIGHT_BG = (24, 34, 66)
FINAL_BG = (46, 22, 40)
RED = (200, 56, 56)
GREEN = (58, 160, 96)
YELLOW = (250, 214, 90)

CARDS = {
    # key: (title, bg, fg, effect line)
    "sneeze": ("SNEEZE", SNEEZE_BG, INK, "3 net Sneezes = you are a Carrier"),
    "sickday": ("SICK DAY", SICK_BG, PAPER, "3 net Sick Days = you are out"),
    "vitamin": ("VITAMINS", VIT_BG, INK, "Cancels one Sneeze"),
    "tissue": ("TISSUES", TISSUE_BG, INK, "Cancels one Sick Day"),
    "coffee": ("COFFEE", COFFEE_BG, PAPER, "+1 point if your team wins"),
    "night": ("NIGHT SHIFT", NIGHT_BG, PAPER, "Slide one card to each neighbor"),
    "final_night": ("FINAL SHIFT", FINAL_BG, PAPER, "Last passing round, then the reveal"),
}


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(draw, xy, text, fnt, fill):
    x, y = xy
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), text, font=fnt, fill=fill)


def fit_font(draw, text, path, max_size, max_width):
    size = max_size
    while size > 16:
        f = font(path, size)
        l, t, r, b = draw.textbbox((0, 0), text, font=f)
        if r - l <= max_width:
            return f
        size -= 2
    return font(path, size)


def rrect(draw, box, r, fill, outline=None, width=0):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


# ── glyphs ───────────────────────────────────────────────────────────────────
def glyph_sneeze(d, cx, cy, s, fg, bg):
    """A round face, eyes squeezed shut, with a spray cloud to the right."""
    d.ellipse([cx - s * 0.62, cy - s * 0.55, cx + s * 0.18, cy + s * 0.25], fill=fg)
    # eyes: two short slanted lines in bg colour
    d.line([(cx - s * 0.45, cy - s * 0.2), (cx - s * 0.3, cy - s * 0.12)], fill=bg, width=10)
    d.line([(cx - s * 0.2, cy - s * 0.12), (cx - s * 0.05, cy - s * 0.2)], fill=bg, width=10)
    # open mouth
    d.ellipse([cx - s * 0.32, cy - s * 0.02, cx - s * 0.12, cy + s * 0.12], fill=bg)
    # spray: expanding dots
    for i, (dx, dy, r) in enumerate([(0.32, -0.05, 0.05), (0.48, -0.16, 0.06), (0.5, 0.06, 0.06),
                                     (0.66, -0.3, 0.07), (0.7, -0.05, 0.08), (0.66, 0.22, 0.07),
                                     (0.88, -0.2, 0.09), (0.9, 0.12, 0.09)]):
        d.ellipse([cx + s * (dx - r), cy + s * (dy - r), cx + s * (dx + r), cy + s * (dy + r)], fill=fg)


def glyph_calendar(d, cx, cy, s, fg, bg):
    rrect(d, [cx - s * 0.6, cy - s * 0.5, cx + s * 0.6, cy + s * 0.6], 22, fill=fg)
    d.rectangle([cx - s * 0.6, cy - s * 0.5, cx + s * 0.6, cy - s * 0.25], fill=RED)
    for dx in (-0.3, 0.3):
        d.rectangle([cx + s * dx - 14, cy - s * 0.66, cx + s * dx + 14, cy - s * 0.38], fill=fg)
    # grid
    for i in range(1, 3):
        y = cy - s * 0.25 + i * s * 0.28
        d.line([(cx - s * 0.5, y), (cx + s * 0.5, y)], fill=bg, width=6)
    for i in range(1, 3):
        x = cx - s * 0.6 + i * s * 0.4
        d.line([(x, cy - s * 0.2), (x, cy + s * 0.55)], fill=bg, width=6)
    # red X on one day
    x0, y0 = cx - s * 0.2, cy - s * 0.2
    d.line([(x0 + 12, y0 + 12), (x0 + s * 0.4 - 12, y0 + s * 0.28 - 12)], fill=RED, width=14)
    d.line([(x0 + s * 0.4 - 12, y0 + 12), (x0 + 12, y0 + s * 0.28 - 12)], fill=RED, width=14)


def glyph_pills(d, cx, cy, s, fg, bg):
    """A pill bottle with two capsules in front."""
    rrect(d, [cx - s * 0.5, cy - s * 0.45, cx + s * 0.1, cy + s * 0.55], 26, fill=fg)
    rrect(d, [cx - s * 0.4, cy - s * 0.66, cx + 0, cy - s * 0.4], 12, fill=fg)
    rrect(d, [cx - s * 0.42, cy - s * 0.15, cx + s * 0.02, cy + s * 0.25], 10, fill=bg)
    text_center(d, (cx - s * 0.2, cy + s * 0.05), "Rx", font(FONT_BLACK, int(s * 0.22)), fg)
    # capsules
    for k, (ox, oy, ang) in enumerate([(0.42, 0.25, 30), (0.5, 0.5, -20)]):
        cap = Image.new("RGBA", (int(s * 0.7), int(s * 0.3)), (0, 0, 0, 0))
        cd = ImageDraw.Draw(cap)
        w, h = cap.size
        cd.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=fg)
        cd.rectangle([w // 2, 0, w - 1, h - 1], fill=RED)
        cd.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, outline=fg, width=6)
        cap = cap.rotate(ang, expand=True, resample=Image.BICUBIC)
        d._image.paste(cap, (int(cx + s * ox - cap.size[0] / 2), int(cy + s * oy - cap.size[1] / 2)), cap)


def glyph_tissues(d, cx, cy, s, fg, bg):
    rrect(d, [cx - s * 0.65, cy - s * 0.1, cx + s * 0.65, cy + s * 0.6], 20, fill=fg)
    d.ellipse([cx - s * 0.35, cy - s * 0.2, cx + s * 0.35, cy + s * 0.02], fill=bg)
    # tissue poking out: a soft polygon
    pts = [(cx - s * 0.22, cy - s * 0.1), (cx - s * 0.3, cy - s * 0.45), (cx - s * 0.05, cy - s * 0.3),
           (cx + s * 0.12, cy - s * 0.6), (cx + s * 0.2, cy - s * 0.28), (cx + s * 0.3, cy - s * 0.1)]
    d.polygon(pts, fill=WHITE, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=5)
    # a stripe on the box
    d.rectangle([cx - s * 0.65, cy + s * 0.32, cx + s * 0.65, cy + s * 0.4], fill=bg)


def glyph_mug(d, cx, cy, s, fg, bg):
    rrect(d, [cx - s * 0.5, cy - s * 0.3, cx + s * 0.3, cy + s * 0.55], 26, fill=fg)
    d.ellipse([cx + s * 0.15, cy - s * 0.15, cx + s * 0.62, cy + s * 0.32], outline=fg, width=int(s * 0.12))
    d.rectangle([cx - s * 0.5, cy - s * 0.3, cx + s * 0.3, cy - s * 0.18], fill=bg)
    # steam
    for dx in (-0.3, -0.1, 0.1):
        pts = []
        for i in range(12):
            t = i / 11
            pts.append((cx + s * dx + math.sin(t * math.pi * 2) * s * 0.05, cy - s * 0.4 - t * s * 0.3))
        d.line(pts, fill=fg, width=10)


def glyph_moon(d, cx, cy, s, fg, bg, accent=None):
    d.ellipse([cx - s * 0.5, cy - s * 0.5, cx + s * 0.5, cy + s * 0.5], fill=YELLOW if accent is None else accent)
    d.ellipse([cx - s * 0.25, cy - s * 0.62, cx + s * 0.62, cy + s * 0.3], fill=bg)
    # a few stars
    for (dx, dy) in [(-0.8, -0.6), (0.7, -0.75), (0.85, 0.5), (-0.7, 0.55)]:
        x, y = cx + s * dx, cy + s * dy
        d.line([(x - 12, y), (x + 12, y)], fill=fg, width=4)
        d.line([(x, y - 12), (x, y + 12)], fill=fg, width=4)


GLYPHS = {
    "sneeze": glyph_sneeze,
    "sickday": glyph_calendar,
    "vitamin": glyph_pills,
    "tissue": glyph_tissues,
    "coffee": glyph_mug,
    "night": lambda d, cx, cy, s, fg, bg: glyph_moon(d, cx, cy, s, fg, bg),
    "final_night": lambda d, cx, cy, s, fg, bg: glyph_moon(d, cx, cy, s, fg, bg, accent=RED),
}


def render_card(key):
    title, bg, fg, effect = CARDS[key]
    img = Image.new("RGB", (CARD_W, CARD_H), WHITE)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=bg, outline=INK, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=fg, width=4)
    rrect(d, [48, 60, CARD_W - 48, 170], 22, fill=fg)
    f = fit_font(d, title, FONT_BLACK, 74, CARD_W - 130)
    text_center(d, (CARD_W / 2, 115), title, f, bg)
    GLYPHS[key](d, CARD_W / 2, 410, 190, fg, bg)
    rrect(d, [48, 620, CARD_W - 48, 720], 18, fill=fg)
    f = fit_font(d, effect, FONT_BOLD, 34, CARD_W - 130)
    text_center(d, (CARD_W / 2, 670), effect, f, bg)
    if key in ("night", "final_night"):
        note = "No talking until the cards are passed"
        f = fit_font(d, note, FONT_BOLD, 28, CARD_W - 130)
        text_center(d, (CARD_W / 2, 765), note, f, fg)
    return img


def render_cardback():
    img = Image.new("RGB", (CARD_W, CARD_H), TEAL)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, CARD_W - 1, CARD_H - 1], 44, fill=TEAL, outline=INK, width=10)
    rrect(d, [26, 26, CARD_W - 27, CARD_H - 27], 30, fill=None, outline=MINT, width=4)
    # plus-sign pattern
    step = 90
    for y in range(110, CARD_H - 90, step):
        for x in range(90, CARD_W - 60, step):
            d.rectangle([x - 6, y - 22, x + 6, y + 22], fill=MINT)
            d.rectangle([x - 22, y - 6, x + 22, y + 6], fill=MINT)
    # centre badge: a sneeze cloud
    d.ellipse([CARD_W / 2 - 150, CARD_H / 2 - 150, CARD_W / 2 + 150, CARD_H / 2 + 150], fill=INK)
    glyph_sneeze(d, CARD_W / 2 - 20, CARD_H / 2 + 10, 150, MINT, INK)
    return img


def render_empty_slot():
    img = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rrect(d, [8, 8, CARD_W - 9, CARD_H - 9], 44, fill=(255, 255, 255, 40), outline=(255, 255, 255, 160), width=8)
    text_center(d, (CARD_W / 2, CARD_H / 2 - 30), "IN PLAY", font(FONT_BLACK, 64), (255, 255, 255, 200))
    text_center(d, (CARD_W / 2, CARD_H / 2 + 50), "the drawn card lands here", font(FONT_BOLD, 30),
                (255, 255, 255, 190))
    return img


def render_badge(kind):
    S = 400
    img = Image.new("RGB", (S, S), WHITE)
    d = ImageDraw.Draw(img)
    if kind == "healthy":
        d.ellipse([10, 10, S - 10, S - 10], fill=GREEN, outline=INK, width=10)
        # smiling face
        d.ellipse([110, 110, 290, 290], fill=PAPER)
        d.ellipse([150, 165, 175, 190], fill=INK)
        d.ellipse([225, 165, 250, 190], fill=INK)
        d.arc([150, 180, 250, 260], start=20, end=160, fill=INK, width=10)
        text_center(d, (S / 2, 340), "HEALTHY", font(FONT_BLACK, 40), PAPER)
    else:
        d.ellipse([10, 10, S - 10, S - 10], fill=SNEEZE_BG, outline=INK, width=10)
        glyph_sneeze(d, 190, 190, 120, INK, SNEEZE_BG)
        text_center(d, (S / 2, 340), "CARRIER", font(FONT_BLACK, 40), INK)
    return img


def cubicles(d, x0, y0, x1, y1, fill):
    for x in range(x0, x1, 200):
        d.line([(x, y0), (x, y1)], fill=fill, width=3)
    for y in range(y0, y1, 150):
        d.line([(x0, y), (x1, y)], fill=fill, width=3)


def render_banner():
    S = 1080
    img = Image.new("RGB", (S, S), MINT)
    d = ImageDraw.Draw(img)
    for i in range(S):
        t = i / S
        c = (int(206 - 40 * t), int(236 - 50 * t), int(223 - 40 * t))
        d.line([(0, i), (S, i)], fill=c)
    cubicles(d, 0, 0, S, 640, (170, 205, 195))
    # desk
    d.rectangle([0, 640, S, S], fill=(150, 108, 72))
    d.rectangle([0, 640, S, 670], fill=(120, 84, 54))
    # tissue box on the left
    glyph_tissues(d, 260, 560, 260, TISSUE_BG, INK)
    # mug on the right
    glyph_mug(d, 800, 560, 230, COFFEE_BG, MINT)
    # big sneeze cloud, centred, on a dark disc
    d.ellipse([S / 2 - 250, 110, S / 2 + 250, 610], fill=INK)
    glyph_sneeze(d, S / 2 - 40, 380, 250, SNEEZE_BG, INK)
    # pill bottle small in front
    glyph_pills(d, 560, 720, 150, VIT_BG, INK)
    return img


def render_wallpaper():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), MINT)
    d = ImageDraw.Draw(img)
    for i in range(H):
        t = i / H
        c = (int(58 + 30 * t), int(96 + 40 * t), int(104 + 36 * t))
        d.line([(0, i), (W, i)], fill=c)
    cubicles(d, 0, 0, W, H, (80, 122, 128))
    # faint plus signs
    for y in range(75, H, 300):
        for x in range(100, W, 400):
            d.rectangle([x - 5, y - 18, x + 5, y + 18], fill=(96, 140, 144))
            d.rectangle([x - 18, y - 5, x + 18, y + 5], fill=(96, 140, 144))
    return img


def render_cheatsheet():
    W, H = 1400, 1000
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    rrect(d, [0, 0, W - 1, H - 1], 30, fill=PAPER, outline=INK, width=8)
    text_center(d, (W / 2, 60), "CONTAGIOUS - CHEATSHEET", font(FONT_BLACK, 44), INK)
    rows = [
        ("CARD", "WHAT IT DOES", "NIGHT PASS", None),
        ("Sneeze", "3 net Sneezes = you secretly become a Carrier", "Carriers only", "sneeze"),
        ("Sick Day", "3 net Sick Days = you are out (your team can still win)", "anyone", "sickday"),
        ("Vitamins", "cancels one Sneeze", "anyone", "vitamin"),
        ("Tissues", "cancels one Sick Day", "anyone", "tissue"),
        ("Coffee", "+1 point per Coffee if your team wins", "anyone", "coffee"),
        ("Night Shift", "everyone slides one card to each neighbor, in silence", "-", "night"),
    ]
    cols = [50, 330, 1040, W - 50]
    y = 120
    rh = 82
    for i, (a, e, n, key) in enumerate(rows):
        bg = INK if i == 0 else (WHITE if i % 2 else (232, 232, 224))
        fg = PAPER if i == 0 else INK
        d.rectangle([cols[0], y, cols[-1], y + rh], fill=bg, outline=INK, width=2)
        if key:
            d.rectangle([cols[0], y, cols[0] + 14, y + rh], fill=CARDS[key][1])
        f = font(FONT_BOLD if i == 0 else FONT_REG, 28)
        for j, txt in enumerate((a, e, n)):
            d.text((cols[j] + 26, y + 24), txt, font=f, fill=fg)
        y += rh
    y += 30
    notes = [
        "Your turn: the top card of the pile is drawn face-up. You MUST give it to another living player.",
        "Your hand is your status. A Carrier never turns back. The dead keep their hand hidden",
        "  and still win with their team.",
        "After the third Night Shift: any Healthy player alive = Healthy win; everyone alive a Carrier = Carriers win.",
        "Two or fewer players alive ends the game at once. Winners score 1 + Coffee cards in hand.",
    ]
    f = font(FONT_REG, 25)
    for n in notes:
        d.text((60, y), ("- " + n) if not n.startswith("  ") else ("   " + n.strip()), font=f, fill=INK)
        y += 40
    return img


RENDERS = {
    "sneeze": lambda: render_card("sneeze"),
    "sickday": lambda: render_card("sickday"),
    "vitamin": lambda: render_card("vitamin"),
    "tissue": lambda: render_card("tissue"),
    "coffee": lambda: render_card("coffee"),
    "night": lambda: render_card("night"),
    "final_night": lambda: render_card("final_night"),
    "cardback": render_cardback,
    "empty_slot": render_empty_slot,
    "role_healthy": lambda: render_badge("healthy"),
    "role_carrier": lambda: render_badge("carrier"),
    "banner": render_banner,
    "wallpaper": render_wallpaper,
    "cheatsheet": render_cheatsheet,
}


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


def verify(url, path):
    """Hash the live bytes against the local file (never trust a bare 200)."""
    local = hashlib.sha1(open(path, "rb").read()).hexdigest()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    live = hashlib.sha1(urllib.request.urlopen(req, timeout=60).read()).hexdigest()
    return local == live


def contact_sheet(paths):
    thumbs = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im.thumbnail((300, 300))
        thumbs.append(im)
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 310, rows * 310), (60, 60, 60))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 310 + 5, (i // cols) * 310 + 5))
    sheet.save(os.path.join(OUT_DIR, "_contact_sheet.jpg"), quality=85)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    paths = []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))  # new bytes every run -> cache purge works
        img.save(path, pnginfo=meta)
        paths.append(path)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            print("  uploaded", url, "| bytes match:", verify(res["secure_url"], path))
    contact_sheet(paths)
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
