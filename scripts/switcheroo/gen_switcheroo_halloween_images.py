#!/usr/bin/env python3
"""Render and upload Switcheroo's HALLOWEEN card art (deck sets "Halloween", "Halloween swatches",
"Halloween colours"; the game's "Halloween" strings variant loads them).

Same four colours, same 580x750 faces, same numerals and action icons as the Default art
(gen_switcheroo_images.py, whose helpers this reuses) - so the game reads and plays identically -
dressed for Halloween: goo dripping from the top edge, a cobweb in the corners and one Halloween
motif per colour (pink = candy, teal = ghost, orange = jack-o'-lantern, purple = bat). The motifs
are Microsoft Fluent Emoji 3D (MIT licence, github.com/microsoft/fluentui-emoji), the same source
Jack in the Box's card art uses.

Also the Halloween banner + wallpaper (hw_banner 1680x1200, hw_wallpaper 1600x900): the Default ones' layout on a
moonlit night with the Halloween cards (--only hw_banner,hw_wallpaper).

Uploads to images/zee_games/switcheroo/hw_<alias>.png (NEW public ids - never the Default art,
which prod uses) with invalidate=true, and adds the hw_ aliases to switcheroo_images.json.

  /usr/bin/python3 scripts/switcheroo/gen_switcheroo_halloween_images.py --local   # render + contact sheet
  /usr/bin/python3 scripts/switcheroo/gen_switcheroo_halloween_images.py           # render + upload
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_switcheroo_images as base  # noqa: E402  (helpers, palette, uploader)

OUT_DIR = os.path.join(HERE, "out", "halloween")
FLUENT_DIR = os.path.join(HERE, "out", "fluent")
W, H = 580, 750
WHITE, CREAM = base.WHITE, base.CREAM
NIGHT = (30, 22, 44)
NIGHT_DARK = (18, 13, 28)

FLUENT = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/"
MOTIF_ART = {
    "candy": "Candy/3D/candy_3d.png",
    "ghost": "Ghost/3D/ghost_3d.png",
    "pumpkin": "Jack-o-lantern/3D/jack-o-lantern_3d.png",
    "bat": "Bat/3D/bat_3d.png",
    "moon": "Crescent moon/3D/crescent_moon_3d.png",
}
MOTIF = {"pink": "candy", "teal": "ghost", "orange": "pumpkin", "purple": "bat"}


def fluent(name):
    os.makedirs(FLUENT_DIR, exist_ok=True)
    path = os.path.join(FLUENT_DIR, "hw_" + name + ".png")
    if not os.path.exists(path):
        req = urllib.request.Request(FLUENT + urllib.parse.quote(MOTIF_ART[name]), headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(path).convert("RGBA")


def paste_art(img, name, cx, cy, size, shadow=True):
    art = fluent(name).resize((size, size), Image.LANCZOS)
    if shadow:
        sh = Image.new("RGBA", art.size, (0, 0, 0, 0))
        sh.putalpha(art.split()[3].point(lambda a: a * 0.3))
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        img.alpha_composite(sh, (int(cx - size / 2 + 4), int(cy - size / 2 + 8)))
    img.alpha_composite(art, (int(cx - size / 2), int(cy - size / 2)))


def drips(img, colour, depth=92, seed=0):
    """Goo running down from the top edge: a band plus rounded drips of uneven length."""
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 26], fill=colour + (255,))
    lengths = [52, 88, 40, 70, 30, 92, 58, 44, 80, 36]
    x, i = -10, seed
    while x < W + 20:
        w = 46 + (i * 17) % 22
        L = lengths[i % len(lengths)] * depth / 92
        d.rounded_rectangle([x + 8, 0, x + w - 8, 26 + L], radius=(w - 16) // 2, fill=colour + (255,))
        d.ellipse([x + 4, 26 + L - (w - 8), x + w - 4, 26 + L + 4], fill=colour + (255,))
        x += w + 4
        i += 1


def cobweb(img, corner, size=120, ink=(255, 255, 255, 110)):
    """A quarter cobweb anchored in a corner ('tl' or 'br')."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    spokes = [0, 22.5, 45, 67.5, 90]
    for a in spokes:
        r = math.radians(a)
        d.line([(0, 0), (size * math.cos(r), size * math.sin(r))], fill=ink, width=3)
    for k in (0.35, 0.6, 0.85):
        pts = [(size * k * math.cos(math.radians(a)), size * k * math.sin(math.radians(a))) for a in spokes]
        for p, q in zip(pts, pts[1:]):
            mx, my = (p[0] + q[0]) / 2 * 0.9, (p[1] + q[1]) / 2 * 0.9   # sag towards the corner
            d.line([p, (mx, my), q], fill=ink, width=2, joint="curve")
    if corner == "br":
        layer = layer.rotate(180)
        img.alpha_composite(layer, (W - size, H - size))
    elif corner == "tr":
        layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
        img.alpha_composite(layer, (W - size, 0))
    else:
        img.alpha_composite(layer, (0, 0))


def hw_colour_card(colour, value):
    c = base.COLOURS[colour]
    img = base.card_base(c["rgb"], c["dark"], c["light"], W, H)
    drips(img, c["dark"], seed=len(str(value)) + base.COLOUR_ORDER.index(colour))
    cobweb(img, "br")
    d = ImageDraw.Draw(img)
    ink = WHITE
    if value not in base.ACTIONS:
        base.text_center(d, (W / 2, H / 2 - 40), str(value), base.font(300), ink, shadow=c["dark"] + (200,))
    elif value == "skip":
        base.draw_skip_icon(img, W / 2, H / 2 - 90, ink, c["dark"])
        d = ImageDraw.Draw(img)
        base.text_center(d, (W / 2, H / 2 + 120), "SKIP", base.font(84), ink, shadow=c["dark"] + (200,))
        base.text_center(d, (W / 2, H / 2 + 190), "next player misses a turn", base.font(24), CREAM)
    elif value == "reverse":
        base.draw_reverse_icon(img, W / 2, H / 2 - 80, ink)
        d = ImageDraw.Draw(img)
        base.text_center(d, (W / 2, H / 2 + 120), "REVERSE", base.font(74), ink, shadow=c["dark"] + (200,))
        base.text_center(d, (W / 2, H / 2 + 190), "turn order flips", base.font(24), CREAM)
    elif value == "draw2":
        base.draw_cards_icon(img, W / 2, H / 2 - 90, ink, c["rgb"] + (255,), 2)
        d = ImageDraw.Draw(img)
        base.text_center(d, (W / 2, H / 2 + 100), "+2", base.font(120), ink, shadow=c["dark"] + (200,))
        base.text_center(d, (W / 2, H / 2 + 190), "DRAW TWO", base.font(40), CREAM)
    # the colour's Halloween motif in the bottom band, where the Default art has its swap mark
    paste_art(img, MOTIF[colour], W / 2, H - 62, 100)
    return img.convert("RGB")


def hw_wild(draw_four=False):
    img = Image.new("RGBA", (W, H), NIGHT + (255,))
    base.stripes(img, (44, 120, W - 44, H - 120))
    drips(img, (60, 160, 60), depth=70, seed=3 if draw_four else 1)   # green slime
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([90, H / 2 - 120, W - 90, H / 2 + 120], radius=30, fill=NIGHT_DARK + (235,))
    if draw_four:
        base.text_center(d, (W / 2, H / 2 - 40), "+4", base.font(150), WHITE)
        base.text_center(d, (W / 2, H / 2 + 70), "WILD  DRAW FOUR", base.font(30), CREAM)
    else:
        base.text_center(d, (W / 2, H / 2 - 30), "WILD", base.font(110), WHITE)
        base.text_center(d, (W / 2, H / 2 + 70), "you choose the color", base.font(28), CREAM)
    for i, colour in enumerate(base.COLOUR_ORDER):
        paste_art(img, MOTIF[colour], W / 2 + (i - 1.5) * 92, H - 60, 74)
    return img.convert("RGB")


def hw_swatch(colour):
    c = base.COLOURS[colour]
    img = Image.new("RGBA", (W, H), c["rgb"] + (255,))
    drips(img, c["dark"], depth=80, seed=base.COLOUR_ORDER.index(colour))
    d = ImageDraw.Draw(img)
    d.ellipse([W / 2 - 150, H / 2 - 210, W / 2 + 150, H / 2 + 90], fill=c["light"] + (255,), outline=WHITE, width=10)
    paste_art(img, MOTIF[colour], W / 2, H / 2 - 60, 220)
    d = ImageDraw.Draw(img)
    base.text_center(d, (W / 2, H / 2 + 190), c["label"], base.font(90), WHITE, shadow=c["dark"] + (200,))
    base.text_center(d, (W / 2, H / 2 + 270), "click to switch to this color", base.font(24), CREAM)
    return img.convert("RGB")


def hw_colour_marker(colour):
    """The "new colour" card a Wild leaves on the discard pile (the Default ones are a player's art:
    the colour's name on a four-colour striped panel). Same idea, Halloween dress."""
    c = base.COLOURS[colour]
    img = Image.new("RGBA", (W, H), c["rgb"] + (255,))
    drips(img, c["dark"], depth=70, seed=5 + base.COLOUR_ORDER.index(colour))
    box = (40, 112, W - 40, H - 122)
    base.stripes(img, box)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=34, outline=NIGHT_DARK + (255,), width=6)
    d.rounded_rectangle([88, 250, W - 88, 492], radius=30, fill=c["rgb"] + (255,), outline=NIGHT_DARK + (255,), width=6)
    base.text_center(d, (W / 2, 371), c["label"], base.font(96 if len(c["label"]) <= 4 else 80), WHITE,
                     shadow=c["dark"] + (200,))
    paste_art(img, MOTIF[colour], W / 2, H - 62, 100)
    return img.convert("RGB")


def hw_cardback():
    img = Image.new("RGBA", (W, H), NIGHT + (255,))
    d = ImageDraw.Draw(img)
    # a scatter of stars
    for i in range(46):
        x = (i * 137) % (W - 80) + 40
        y = (i * 251) % (H - 80) + 40
        r = 2 + i % 3
        d.ellipse([x - r, y - r, x + r, y + r], fill=(120, 105, 160, 255))
    d.rounded_rectangle([42, 42, W - 42, H - 42], radius=30, outline=(110, 90, 150), width=4)
    cobweb(img, "tl", 150, (210, 200, 235, 120))
    cobweb(img, "br", 150, (210, 200, 235, 120))
    for (x, y), col in zip(((110, 120), (W - 110, 120), (110, H - 120), (W - 110, H - 120)), base.COLOUR_ORDER):
        paste_art(img, MOTIF[col], x, y, 78, shadow=False)
    paste_art(img, "pumpkin", W / 2, H / 2 - 50, 250)
    d = ImageDraw.Draw(img)
    base.text_center(d, (W / 2, H / 2 + 150), "SWITCHEROO", base.font(58), CREAM)
    return img.convert("RGB")


def _scene_cobweb(img, corner, size, ink):
    """cobweb() for a canvas of any size (the card one is fixed to W x H)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cobweb(layer, "tl", size, ink)
    layer = layer.crop((0, 0, size, size))
    SW, SH = img.size
    if corner == "tl":
        img.alpha_composite(layer, (0, 0))
    elif corner == "tr":
        img.alpha_composite(layer.transpose(Image.FLIP_LEFT_RIGHT), (SW - size, 0))
    elif corner == "bl":
        img.alpha_composite(layer.transpose(Image.FLIP_TOP_BOTTOM), (0, SH - size))
    else:
        img.alpha_composite(layer.rotate(180), (SW - size, SH - size))


def _stars(img, n, colour, seed=0):
    import random
    rnd = random.Random(seed)            # seeded, so a re-render is pixel-identical
    d = ImageDraw.Draw(img)
    SW, SH = img.size
    for i in range(n):
        x, y = rnd.uniform(0, SW), rnd.uniform(0, SH)
        r = rnd.choice((1.5, 2, 2.5, 3.5))
        d.ellipse([x - r, y - r, x + r, y + r], fill=colour)


def hw_banner():
    """The Default banner's composition (gen_switcheroo_images.render_banner: rings, the big swap mark and the
    same five fanned cards, in the 1680x1200 safe zone) on a moonlit night, with the Halloween card faces."""
    SW, SH = 1680, 1200
    img = Image.new("RGBA", (SW, SH), NIGHT + (255,))
    _stars(img, 90, (88, 74, 120, 255))
    d = ImageDraw.Draw(img)
    for rx, ry, c in ((800, 580, (40, 30, 60)), (620, 450, (52, 38, 78))):
        d.ellipse([SW / 2 - rx, SH / 2 - ry, SW / 2 + rx, SH / 2 + ry], fill=c + (255,))
    img.alpha_composite(base.swap_arrows(860, (78, 58, 112), 0.13), (SW // 2 - 430, SH // 2 - 430))
    _scene_cobweb(img, "tl", 300, (200, 190, 230, 120))
    _scene_cobweb(img, "br", 300, (200, 190, 230, 120))
    paste_art(img, "moon", 1395, 215, 190, shadow=False)
    for (bx, by, s) in ((300, 230, 110), (470, 150, 80), (1220, 150, 90), (150, 560, 70)):
        paste_art(img, "bat", bx, by, s, shadow=False)
    cards = [
        (base._banner_card(hw_colour_card("teal", 7), "7"), (430, 640), 14),
        (base._banner_card(hw_colour_card("purple", "skip"), "S"), (635, 600), 7),
        (base._banner_card(hw_colour_card("pink", 7), "7"), (840, 585), 0),
        (base._banner_card(hw_wild(), "W"), (1045, 600), -7),
        (base._banner_card(hw_colour_card("orange", "reverse"), "R"), (1250, 640), -14),
    ]
    cw, ch = 380, 492
    for card, (cx, cy), ang in cards:
        face = card.resize((cw, ch), Image.LANCZOS)
        layer = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
        base.rounded_shadow(layer, (30, 30, 30 + cw, 30 + ch), 30, (10, 14))
        layer.alpha_composite(face, (30, 30))
        layer = layer.rotate(ang, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))
    # a pumpkin at the foot of the fan
    paste_art(img, "pumpkin", 1395, 1000, 170)
    paste_art(img, "pumpkin", 300, 1020, 130)
    return img.convert("RGB")


def hw_wallpaper():
    """The Default wallpaper's tiled swap marks (render_wallpaper), in quiet night purples, 1600x900."""
    SW, SH = 1600, 900
    img = Image.new("RGBA", (SW, SH), (38, 28, 56, 255))
    _stars(img, 60, (62, 50, 88, 255), seed=3)
    step, k = 200, 0
    for row, y in enumerate(range(20, SH + step, step)):
        for x in range(20 + (row % 2) * step // 2, SW + step, step):
            k += 1
            mark = base.swap_arrows(110, (54, 42, 78), 0.14).rotate(25 if k % 2 else -25, resample=Image.BICUBIC,
                                                                     expand=True)
            img.alpha_composite(mark, (int(x - mark.width / 2), int(y - mark.height / 2)))
    return img.convert("RGB")


SCENES = {"hw_banner": (hw_banner, (1680, 1200)), "hw_wallpaper": (hw_wallpaper, (1600, 900))}
RENDERS = {"hw_cardback": hw_cardback, "hw_wild": lambda: hw_wild(False), "hw_wild4": lambda: hw_wild(True)}
for _c in base.COLOUR_ORDER:
    for _v in list(range(1, 10)) + base.ACTIONS:
        RENDERS[f"hw_{_c}_{_v}"] = (lambda cc, vv: (lambda: hw_colour_card(cc, vv)))(_c, _v)
    RENDERS[f"hw_swatch_{_c}"] = (lambda cc: (lambda: hw_swatch(cc)))(_c)
    RENDERS[f"hw_colour_{_c}"] = (lambda cc: (lambda: hw_colour_marker(cc)))(_c)
RENDERS.update({k: fn for k, (fn, _) in SCENES.items()})   # banner + wallpaper (phase 2, 2026-10-19)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(base.OUT_JSON))
    rendered, mismatches = [], []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        assert alias.startswith("hw_")          # never overwrite the Default (prod) art
        img = fn()
        assert img.size == (SCENES[alias][1] if alias in SCENES else (W, H))
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))
        img.save(path, pnginfo=meta)
        rendered.append(path)
        if not args.local:
            res = base.upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            ok = hashlib.sha1(open(path, "rb").read()).hexdigest() == base.sha1_of_url(res["secure_url"])
            if not ok:
                mismatches.append(alias)
            print("uploaded", url, "| origin bytes match:", ok)
    base.contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    print("rendered", len(rendered))
    if not args.local:
        json.dump(urls, open(base.OUT_JSON, "w"), indent=1)
        print("wrote", base.OUT_JSON, "| sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
