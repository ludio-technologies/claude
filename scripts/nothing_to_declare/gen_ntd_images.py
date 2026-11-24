#!/usr/bin/env python3
"""Render and upload the Nothing to Declare image assets.

  * the eight goods (hand cards): four legal souvenirs and four contraband items
  * the four DECLARE cards (the clickable declaration piles on the board, one per legal souvenir)
  * the action cards: KEEP (swap nothing), OPEN IT and WAVE THROUGH (the Customs Officer's verdict)
  * guide (the price list, one in every hand), cardback, and the empty-pile pictures
    (suitcase, stand, officer's desk, discards)
  * banner (1080 square), wallpaper (1600x900, dark) and board (1600x900, light - the widget
    background, so the black deck labels and prompt stay readable)

Card art = Microsoft Fluent Emoji 3D (MIT, github.com/microsoft/fluentui-emoji), the Ousted / Jack in the Box
look. Photos: "Baggage Luggage" (StockSnap IFK3M3WSV4, CC0 - the rawpixel copy of it is watermarked) and
"Airport People" by Ashim D'Silva (StockSnap 55EAC841F9, CC0), found with find_photos.py; src/suitcases.jpg and
src/terminal.jpg.

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/nothing_to_declare/gen_ntd_images.py --local   # render only
  /usr/bin/python3 scripts/nothing_to_declare/gen_ntd_images.py           # render + upload
  /usr/bin/python3 scripts/nothing_to_declare/gen_ntd_images.py --only banner,cardback

Writes scripts/nothing_to_declare/ntd_images.json - alias -> version-less Cloudinary URL, read by
gen_ntd_cards.py and gen_ntd.py.
"""
import argparse
import hashlib
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "ntd_images.json")
SUITCASES = os.path.join(HERE, "src", "suitcases.jpg")
TERMINAL = os.path.join(HERE, "src", "terminal.jpg")

CLOUD = "liars-club"


def _cloudinary_creds():
    """Cloudinary API key + secret: $CLOUDINARY_API_KEY / $CLOUDINARY_API_SECRET, else
    ~/.config/cloudinary/credentials.json ({"api_key": ..., "api_secret": ...}). Never commit them."""
    key, secret = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if key and secret:
        return key, secret
    with open(os.path.expanduser("~/.config/cloudinary/credentials.json")) as f:
        c = json.load(f)
    return c["api_key"], c["api_secret"]


FOLDER = "images/zee_games/nothing_to_declare"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

W, H = 580, 750  # 0.773, the standard portrait card (widget ratio "0.77")
WHITE = (255, 255, 255)
CREAM = (248, 243, 230)
INK = (34, 36, 48)
GOLD = (214, 170, 44)
NAVY = (20, 36, 66)
SHADOW = (0, 0, 0, 80)
LEGAL_TAB = (46, 140, 80)
CONTRA_TAB = (200, 30, 40)

FLUENT = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/"
ART = {
    "bears": "Teddy bear/3D/teddy_bear_3d.png",
    "chocolate": "Chocolate bar/3D/chocolate_bar_3d.png",
    "coffee": "Hot beverage/3D/hot_beverage_3d.png",
    "syrup": "Honey pot/3D/honey_pot_3d.png",
    "maple": "Maple leaf/3D/maple_leaf_3d.png",
    "eggs": "Egg/3D/egg_3d.png",
    "cigars": "Cigarette/3D/cigarette_3d.png",
    "lizards": "Lizard/3D/lizard_3d.png",
    "fireworks": "Fireworks/3D/fireworks_3d.png",
    "luggage": "Luggage/3D/luggage_3d.png",
    "officer": "Police officer/Default/3D/police_officer_3d_default.png",
    "magnifier": "Magnifying glass tilted left/3D/magnifying_glass_tilted_left_3d.png",
    "wave": "Waving hand/Default/3D/waving_hand_3d_default.png",
    "thumbs": "Thumbs up/Default/3D/thumbs_up_3d_default.png",
    "bags": "Shopping bags/3D/shopping_bags_3d.png",
    "customs": "Customs/3D/customs_3d.png",
    "coin": "Coin/3D/coin_3d.png",
    "crown": "Crown/3D/crown_3d.png",
    "package": "Package/3D/package_3d.png",
    "money": "Money with wings/3D/money_with_wings_3d.png",
    "hand": "Hand with fingers splayed/Default/3D/hand_with_fingers_splayed_3d_default.png",
}

# the goods: alias -> (display name, legal?, worth, fine, (most, second) bonus or None, palette)
GOODS = {
    "bears": ("Teddy Bears", True, 2, 2, (20, 10), ((176, 112, 62), (102, 58, 24), (246, 226, 204))),
    "chocolate": ("Chocolate", True, 3, 3, (15, 10), ((110, 62, 40), (60, 30, 16), (238, 218, 204))),
    "coffee": ("Coffee", True, 3, 3, (15, 10), ((36, 120, 128), (14, 66, 72), (198, 232, 232))),
    "syrup": ("Maple Syrup", True, 4, 4, (10, 5), ((214, 128, 24), (126, 66, 6), (252, 228, 186))),
    "eggs": ("Surprise Eggs", False, 6, 4, None, ((150, 32, 52), (84, 12, 26), (246, 206, 214))),
    "cigars": ("Cuban Cigars", False, 7, 4, None, ((120, 40, 96), (64, 14, 52), (236, 204, 228))),
    "lizards": ("Exotic Lizards", False, 8, 4, None, ((54, 110, 40), (24, 60, 14), (212, 236, 200))),
    "fireworks": ("Fireworks", False, 9, 4, None, ((40, 40, 92), (16, 16, 50), (212, 212, 246))),
}
LEGAL = [k for k, v in GOODS.items() if v[1]]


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
        draw.text((pos[0] + 4, pos[1] + 6), text, font=fnt, fill=shadow)
    draw.text(pos, text, font=fnt, fill=fill)


def fit_font(text, max_w, start=40, floor=18):
    size = start
    while size > floor:
        if text_size(font(size), text)[0] <= max_w:
            break
        size -= 2
    return font(size)


def fluent(kind):
    """The picture, downloaded once into out/fluent/."""
    cache = os.path.join(OUT_DIR, "fluent")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, kind + ".png")
    if not os.path.exists(path):
        url = FLUENT + urllib.parse.quote(ART[kind])
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(path).convert("RGBA")


def paste_art(img, kind, cx, cy, size, fade=1.0):
    art = fluent(kind).resize((size, size), Image.LANCZOS)
    if fade < 1:
        art.putalpha(art.split()[3].point(lambda a: int(a * fade)))
    alpha = art.split()[3]
    shadow = Image.new("RGBA", art.size, (0, 0, 0, 0))
    shadow.putalpha(alpha.point(lambda a: a * 0.28 * fade))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(shadow, (int(cx - size / 2 + 6), int(cy - size / 2 + 12)))
    img.alpha_composite(art, (int(cx - size / 2), int(cy - size / 2)))


PANEL = (50, 170, W - 50, H - 196)


def base_card(pal, tab, title):
    """Coloured card, white frame, light picture panel, a tab saying what kind of card it is, the title."""
    bg, dark, light = pal
    img = Image.new("RGBA", (W, H), bg + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 10, W - 10, H - 10], radius=40, outline=WHITE, width=8)
    d.rounded_rectangle(PANEL, radius=34, fill=light + (255,))
    d.rounded_rectangle(PANEL, radius=34, outline=dark + (150,), width=4)
    text, fill, ink = tab
    tw = text_size(font(30), text)[0] + 48
    d.rounded_rectangle([W / 2 - tw / 2, 24, W / 2 + tw / 2, 66], radius=21, fill=fill)
    text_center(d, (W / 2, 45), text, font(30), ink)
    text_center(d, (W / 2, 118), title, fit_font(title, W - 90, 66, 34), WHITE, shadow=dark + (170,))
    return img


def bottom_lines(img, lines):
    d = ImageDraw.Draw(img)
    y = H - 146 + (21 if len(lines) == 1 else 0)
    for i, ln in enumerate(lines):
        fnt = fit_font(ln, W - 70, 46 if i == 0 else 34, 22)
        text_center(d, (W / 2, y), ln, fnt, WHITE)
        y += 54


def good_art(img, alias, cy, size=320):
    if alias == "syrup":
        # a honey pot reads as "syrup" with the maple leaf on it
        paste_art(img, "syrup", W / 2 - 16, cy - 6, size - 30)
        paste_art(img, "maple", W / 2 + 122, cy + 96, 140)
    else:
        paste_art(img, alias, W / 2, cy, size)


def render_good(alias):
    name, legal, worth, fine, _, pal = GOODS[alias]
    tab = ("LEGAL", LEGAL_TAB, WHITE) if legal else ("CONTRABAND", CONTRA_TAB, WHITE)
    img = base_card(pal, tab, name.upper())
    good_art(img, alias, (PANEL[1] + PANEL[3]) / 2)
    bottom_lines(img, ["Worth $%d" % worth, "Fine $%d" % fine])
    return img.convert("RGB")


def render_declare(alias):
    """The board's declaration pile for one legal souvenir: what you can claim, and its stand bonus."""
    name, _, worth, _, (most, second), pal = GOODS[alias]
    img = base_card(pal, ("DECLARE", GOLD, NAVY), name.upper())
    d = ImageDraw.Draw(img)
    # a customs stamp ring behind the picture
    cx, cy = W / 2, (PANEL[1] + PANEL[3]) / 2
    d.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], outline=pal[1] + (120,), width=10)
    good_art(img, alias, cy, 270)
    bottom_lines(img, ["Most: +$%d" % most, "Second most: +$%d" % second])
    return img.convert("RGB")


ACTIONS = {
    # alias -> (palette, title, picture, lines)
    "keep": (((70, 84, 104), (30, 40, 56), (222, 230, 240)), "KEEP", "thumbs", ["Swap nothing"]),
    "open": (((200, 60, 40), (120, 26, 12), (252, 214, 204)), "OPEN IT", "magnifier", ["Inspect the suitcase"]),
    "wave": (((40, 140, 90), (14, 80, 46), (204, 238, 216)), "WAVE THROUGH", "wave",
             ["Let it pass", "Take any bribe"]),
}


def render_action(alias):
    pal, title, pic, lines = ACTIONS[alias]
    img = base_card(pal, ("ACTION", WHITE, pal[1]), title)
    paste_art(img, pic, W / 2, (PANEL[1] + PANEL[3]) / 2, 320)
    bottom_lines(img, lines)
    return img.convert("RGB")


EMPTIES = {
    # alias -> (picture, word): a dashed slot, not a card
    "bag_empty": ("luggage", "SUITCASE"),
    "stand_empty": ("bags", "STAND"),
    "officer_desk": ("officer", "OFFICER"),
    "discard_empty": ("package", "DISCARDS"),
}


def render_empty(alias):
    pic, word = EMPTIES[alias]
    dark = (120, 120, 132)
    img = Image.new("RGBA", (W, H), (236, 236, 240, 255))
    d = ImageDraw.Draw(img)
    for x in range(30, W - 30, 34):
        d.line([(x, 14), (x + 18, 14)], fill=dark, width=6)
        d.line([(x, H - 14), (x + 18, H - 14)], fill=dark, width=6)
    for y in range(30, H - 30, 34):
        d.line([(14, y), (14, y + 18)], fill=dark, width=6)
        d.line([(W - 14, y), (W - 14, y + 18)], fill=dark, width=6)
    paste_art(img, pic, W / 2, H / 2 - 40, 320, fade=0.55 if alias != "officer_desk" else 0.9)
    d = ImageDraw.Draw(img)
    text_center(d, (W / 2, H - 130), word, fit_font(word, W - 90, 60, 30), dark)
    return img.convert("RGB")


def render_cardback():
    img = Image.new("RGBA", (W, H), NAVY + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([18, 18, W - 18, H - 18], radius=40, outline=GOLD, width=10)
    d.rounded_rectangle([42, 42, W - 42, H - 42], radius=30, outline=(70, 90, 130), width=4)
    # luggage-strap stripes
    for x in (W / 2 - 60, W / 2 + 60):
        d.rectangle([x - 14, 44, x + 14, H - 44], fill=(34, 54, 92))
    paste_art(img, "luggage", W / 2, H / 2 - 40, 300)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, H / 2 + 140, W - 60, H / 2 + 250], radius=22, fill=GOLD)
    text_center(d, (W / 2, H / 2 + 172), "NOTHING TO", font(40), NAVY)
    text_center(d, (W / 2, H / 2 + 220), "DECLARE", font(46), NAVY)
    return img.convert("RGB")


def vertical_tag(img, box, text, fill, ink):
    """A coloured bar down the left edge with its label running bottom-to-top: groups the rows beside it."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=(x1 - x0) // 2, fill=fill)
    h = int(y1 - y0)
    fnt = fit_font(text, h - 40, 52, 24)
    label = Image.new("RGBA", (h, int(x1 - x0)), (0, 0, 0, 0))
    text_center(ImageDraw.Draw(label), (h / 2, (x1 - x0) / 2), text, fnt, ink)
    label = label.rotate(90, expand=True)
    img.alpha_composite(label, (int(x0), int(y0)))


def render_guide_big():
    """The price list at double size (1160 x 1500): the in-game cheat sheet, and (scaled down) the card in every
    hand. A green LEGAL bar groups the four souvenirs, a red CONTRABAND bar the four illegal goods (Ankit
    2026-10-13)."""
    GW, GH = W * 2, H * 2
    img = Image.new("RGBA", (GW, GH), CREAM + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, GW - 20, GH - 20], radius=80, outline=NAVY, width=16)
    text_center(d, (GW / 2, 104), "PRICE LIST", font(88), NAVY)
    grey = (110, 110, 120)
    COLS = {"worth": 640, "fine": 810, "bonus": 950}
    for word, x in COLS.items():
        d.text((x, 186), word, font=font(42), fill=grey)
    row_h = 126
    tag_x0, tag_x1 = 50, 124
    rows_x0 = 144
    y = 240
    for group, (label, fill) in (("legal", ("LEGAL", LEGAL_TAB)), ("contraband", ("CONTRABAND", CONTRA_TAB))):
        members = [a for a, v in GOODS.items() if v[1] == (group == "legal")]
        top = y
        for alias in members:
            name, legal, worth, fine, bonus, pal = GOODS[alias]
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([rows_x0, y, GW - 50, y + row_h - 14], radius=32, fill=pal[2] + (255,))
            paste_art(img, alias, rows_x0 + 70, y + 56, 100 if alias != "syrup" else 94)
            d = ImageDraw.Draw(img)
            d.text((rows_x0 + 140, y + 30), name, font=fit_font(name, 330, 50, 32), fill=pal[1])
            d.text((COLS["worth"], y + 26), "$%d" % worth, font=font(56), fill=INK)
            d.text((COLS["fine"], y + 26), "$%d" % fine, font=font(56), fill=INK)
            if bonus:
                d.text((COLS["bonus"], y + 32), "%d/%d" % bonus, font=font(46), fill=INK)
            y += row_h
        vertical_tag(img, (tag_x0, top, tag_x1, y - 14), label, fill, WHITE)
        y += 22
    d = ImageDraw.Draw(img)
    text_center(d, (GW / 2, y + 20), "Bonus = most / second most of that", font(42), NAVY)
    text_center(d, (GW / 2, y + 76), "legal souvenir on your stand.", font(42), NAVY)
    return img


def render_guide():
    return render_guide_big().resize((W, H), Image.LANCZOS).convert("RGB")


def render_cheatsheet():
    return render_guide_big().convert("RGB")


BRIBE_MAX = 150   # one card per amount; a bribe is capped at this (and at the traveler's cash)
BRIBE_PAL = ((46, 120, 70), (18, 70, 36), (214, 238, 210))


def render_bribe(n):
    """The bribe card shown in the traveler's video box while the Officer decides (Ankit 2026-10-13)."""
    img = base_card(BRIBE_PAL, ("BRIBE", GOLD, NAVY), "OFFERED" if n else "NO BRIBE")
    cx, cy = W / 2, (PANEL[1] + PANEL[3]) / 2
    if n:
        paste_art(img, "money", cx, cy - 70, 170)
        d = ImageDraw.Draw(img)
        text_center(d, (cx, cy + 92), "$%d" % n, fit_font("$%d" % n, W - 160, 150, 60), BRIBE_PAL[1])
    else:
        paste_art(img, "hand", cx, cy, 280)
    bottom_lines(img, ["to the Officer" if n else "Nothing offered"])
    return img.convert("RGB")


def photo_crop(path, w, h, focus_x=0.5, focus_y=0.5):
    """A photo, cover-cropped to w x h around a focus point."""
    src = Image.open(path).convert("RGB")
    scale = max(w / src.width, h / src.height)
    src = src.resize((math.ceil(src.width * scale), math.ceil(src.height * scale)), Image.LANCZOS)
    left = int(min(max(src.width * focus_x - w / 2, 0), src.width - w))
    top = int(min(max(src.height * focus_y - h / 2, 0), src.height - h))
    return src.crop((left, top, left + w, top + h))


def vertical_gradient(w, h, top_alpha, bottom_alpha, color=(0, 0, 0)):
    g = Image.new("RGBA", (w, h))
    px = g.load()
    for y in range(h):
        a = int(top_alpha + (bottom_alpha - top_alpha) * y / (h - 1))
        for x in range(w):
            px[x, y] = color + (a,)
    return g


def render_banner():
    """The stack of travel-stickered suitcases, the title over it, and a fan of goods below."""
    # 7:5 (1680 x 1200): try.ludio.gg's games tile is 192 px tall and 1.18-1.52 wide (object-fit cover), so the
    # title and cards stay inside the safe zone x 170..1510, y 90..1110; no frame on the edge (Ankit 2026-10-13)
    BW, BH = 1680, 1200
    img = photo_crop(SUITCASES, BW, BH, focus_x=0.5, focus_y=0.5).convert("RGBA")
    img = ImageEnhance.Brightness(img).enhance(0.85)
    img.alpha_composite(vertical_gradient(BW, BH, 220, 90, NAVY))
    d = ImageDraw.Draw(img)
    cx = BW / 2
    text_center(d, (cx, 205), "NOTHING TO", fit_font("NOTHING TO", 1100, 150, 60), CREAM, shadow=(0, 0, 0, 170))
    text_center(d, (cx, 385), "DECLARE", fit_font("DECLARE", 1300, 220, 80), GOLD, shadow=(0, 0, 0, 170))
    fan = [("chocolate", -24), ("bears", -12), ("lizards", 0), ("coffee", 12), ("fireworks", 24)]
    for i, (alias, ang) in enumerate(fan):
        face = render_good(alias).convert("RGBA").resize((264, 341), Image.LANCZOS)
        layer = Image.new("RGBA", (340, 420), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([46, 50, 310, 391], radius=28, fill=SHADOW)
        layer.alpha_composite(face, (40, 40))
        layer = layer.rotate(-ang, resample=Image.BICUBIC, expand=True)
        fx = cx + (i - 2) * 215
        fy = 800 + abs(i - 2) * 30
        img.alpha_composite(layer, (int(fx - layer.width / 2), int(fy - layer.height / 2)))
    return img.convert("RGB")


def render_wallpaper():
    img = photo_crop(TERMINAL, 1600, 900).convert("RGBA")
    img = img.filter(ImageFilter.GaussianBlur(4))
    img = ImageEnhance.Brightness(img).enhance(0.5)
    img.alpha_composite(Image.new("RGBA", img.size, NAVY + (110,)))
    return img.convert("RGB")


def render_board():
    """Widget background: the same terminal, blurred and washed light so black labels read on it."""
    img = photo_crop(TERMINAL, 1600, 900).convert("RGBA")
    img = img.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(Image.new("RGBA", img.size, (240, 244, 248, 205)))
    return img.convert("RGB")


RENDERS = {"banner": render_banner, "wallpaper": render_wallpaper, "board": render_board,
           "cardback": render_cardback, "guide": render_guide, "cheatsheet": render_cheatsheet}
for _k in GOODS:
    RENDERS[_k] = (lambda kk: (lambda: render_good(kk)))(_k)
for _k in LEGAL:
    RENDERS["declare_" + _k] = (lambda kk: (lambda: render_declare(kk)))(_k)
for _k in ACTIONS:
    RENDERS[_k] = (lambda kk: (lambda: render_action(kk)))(_k)
for _k in EMPTIES:
    RENDERS[_k] = (lambda kk: (lambda: render_empty(kk)))(_k)
for _n in range(BRIBE_MAX + 1):
    RENDERS["bribe_%d" % _n] = (lambda nn: (lambda: render_bribe(nn)))(_n)


def upload(path, public_id):
    api_key, api_secret = _cloudinary_creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(
        f"folder={FOLDER}&invalidate=true&overwrite=true&public_id={public_id}"
        f"&timestamp={ts}{api_secret}".encode()).hexdigest()
    b = "----CloudinaryBoundary12345"
    data = open(path, "rb").read()
    parts = []
    for n, v in [("api_key", api_key), ("timestamp", ts), ("folder", FOLDER),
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
    tw, th = 200, 260
    cols = 7
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (120, 120, 120))
    for i, t in enumerate(tiles):
        t = t.copy()
        t.thumbnail((tw - 8, th - 8))
        sheet.paste(t, ((i % cols) * tw + 4, (i // cols) * th + 4))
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
    urls = {k: v for k, v in urls.items() if k in RENDERS}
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
            ok = hashlib.sha1(open(path, "rb").read()).hexdigest() == sha1_of_url(url)
            if not ok:
                mismatches.append(alias)
            print("  uploaded", url, "| bytes match:", ok)
    contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, "| sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
