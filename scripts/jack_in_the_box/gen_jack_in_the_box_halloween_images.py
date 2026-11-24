#!/usr/bin/env python3
"""Render and upload Jack in the Box's HALLOWEEN card art (deck sets "Halloween", "Halloween springs",
"Halloween locks", "Halloween pass", "Halloween button"; loaded by the game's "Halloween" strings variant).

Same 580x750 layout, titles and rule lines as the Default faces (gen_jack_in_the_box_images.py, whose
card_base / paste_art this reuses), so every card reads the same; a night palette, cobwebs in the
corners and Halloween pictures (Microsoft Fluent Emoji 3D, MIT licence - the Default art's source):
  Spring = jack-o'-lantern, Lock = coffin, Nope = skull and crossbones, NOPE? = prohibited,
  Attack = broom, Skip = headstone, Favor = candy, Shuffle = magic wand, Peek = crystal ball,
  toys: Teddy -> GHOST, Robot -> OWL, Duck -> BAT, Dino -> WOLF, Rocket -> SPIDER.

Also the Halloween banner + wallpaper (hw_banner 1680x1200, hw_wallpaper 1600x900): the Default ones' layout at
night, the jack a jack-o'-lantern, the Halloween toys and cards (--only hw_banner,hw_wallpaper).

Uploads to images/zee_games/jack_in_the_box/hw_<kind>.png (NEW public ids - the Default art is prod's)
with invalidate=true and adds the hw_ aliases to jack_in_the_box_images.json.

  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_halloween_images.py --local
  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_halloween_images.py
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import time

from PIL import Image, ImageDraw, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_jack_in_the_box_images as base  # noqa: E402

OUT_DIR = os.path.join(HERE, "out", "halloween")
W, H = base.W, base.H
NIGHT = (30, 22, 44)

# kind -> (title, Fluent picture, bg, dark, light); rule lines are the Default ones
HW = {
    "spring":   ("SPRING!", "Jack-o-lantern/3D/jack-o-lantern_3d.png", (232, 112, 24), (140, 58, 8), (255, 214, 170)),
    "lock":     ("LOCK", "Coffin/3D/coffin_3d.png", (74, 40, 120), (40, 18, 70), (205, 185, 235)),
    "nope":     ("NOPE", "Skull and crossbones/3D/skull_and_crossbones_3d.png", (34, 30, 40), (12, 10, 16), (190, 186, 200)),
    "nope_btn": ("NOPE?", "Prohibited/3D/prohibited_3d.png", (34, 30, 40), (12, 10, 16), (190, 186, 200)),
    "attack":   ("ATTACK", "Broom/3D/broom_3d.png", (70, 140, 50), (30, 80, 20), (200, 235, 180)),
    "skip":     ("SKIP", "Headstone/3D/headstone_3d.png", (84, 92, 108), (40, 46, 58), (200, 206, 218)),
    "favour":   ("FAVOR", "Candy/3D/candy_3d.png", (180, 50, 120), (110, 20, 70), (245, 190, 220)),
    "shuffle":  ("SHUFFLE", "Magic wand/3D/magic_wand_3d.png", (110, 60, 170), (60, 25, 105), (215, 195, 245)),
    "peek":     ("PEEK", "Crystal ball/3D/crystal_ball_3d.png", (40, 60, 120), (18, 28, 70), (180, 195, 235)),
    "teddy":    ("GHOST", "Ghost/3D/ghost_3d.png", (96, 110, 140), (48, 56, 80), (225, 230, 245)),
    "robot":    ("OWL", "Owl/3D/owl_3d.png", (120, 82, 50), (70, 44, 22), (235, 215, 190)),
    "duck":     ("BAT", "Bat/3D/bat_3d.png", (150, 30, 40), (85, 12, 18), (245, 190, 190)),
    "dino":     ("WOLF", "Wolf/3D/wolf_3d.png", (30, 100, 100), (10, 55, 55), (180, 225, 222)),
    "rocket":   ("SPIDER", "Spider/3D/spider_3d.png", (40, 70, 50), (16, 36, 22), (190, 220, 195)),
    "draw":     ("DRAW", "Backhand index pointing down/Default/3D/backhand_index_pointing_down_3d_default.png",
                 NIGHT, (14, 10, 22), (230, 220, 245)),
}
# the Halloween toy names, for the card labels and the game's kindNames (gen_jack_in_the_box_cards.py)
TOY_NAMES = {k: v[0].title() for k, v in HW.items() if base.KINDS[k].get("toy")}

for kind, (title, art, bg, dark, light) in HW.items():
    entry = dict(base.KINDS[kind])
    entry.update({"title": title, "bg": bg, "dark": dark, "light": light})
    base.KINDS["hw_" + kind] = entry
    base.ART["hw_" + kind] = art
base.ART["hw_cardback"] = HW["spring"][1]


def cobweb(img, corner, size=110, ink=(255, 255, 255, 95)):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    spokes = [0, 22.5, 45, 67.5, 90]
    for a in spokes:
        r = math.radians(a)
        d.line([(0, 0), (size * math.cos(r), size * math.sin(r))], fill=ink, width=3)
    for k in (0.35, 0.6, 0.85):
        pts = [(size * k * math.cos(math.radians(a)), size * k * math.sin(math.radians(a))) for a in spokes]
        for p, q in zip(pts, pts[1:]):
            mx, my = (p[0] + q[0]) / 2 * 0.9, (p[1] + q[1]) / 2 * 0.9
            d.line([p, (mx, my), q], fill=ink, width=2, joint="curve")
    if corner == "br":
        img.alpha_composite(layer.rotate(180), (W - size - 10, H - size - 10))
    else:
        img.alpha_composite(layer, (10, 10))


def hw_card(kind):
    img = base.card_base("hw_" + kind)
    cobweb(img, "tl")
    cobweb(img, "br")
    base.paste_art(img, "hw_" + kind, W / 2, (170 + H - 190) / 2, 330)
    return img.convert("RGB")


def hw_cardback():
    img = Image.new("RGBA", (W, H), NIGHT + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([18, 18, W - 18, H - 18], radius=40, outline=(232, 112, 24), width=10)
    d.rounded_rectangle([42, 42, W - 42, H - 42], radius=30, outline=(110, 90, 150), width=4)
    for i in range(40):
        x = (i * 137) % (W - 120) + 60
        y = (i * 251) % (H - 120) + 60
        r = 2 + i % 3
        d.ellipse([x - r, y - r, x + r, y + r], fill=(110, 95, 150))
    cobweb(img, "tl", 140, (210, 200, 235, 110))
    cobweb(img, "br", 140, (210, 200, 235, 110))
    base.paste_art(img, "hw_cardback", W / 2, H / 2 + 10, 240)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([W / 2 - 150, H / 2 + 160, W / 2 + 150, H / 2 + 215], radius=20, fill=(232, 112, 24))
    base.text_center(d, (W / 2, H / 2 + 187), "JACK IN THE BOX", base.font(34), NIGHT)
    return img.convert("RGB")


base.ART["hw_moon"] = "Crescent moon/3D/crescent_moon_3d.png"
PUMPKIN = (232, 112, 24)
PUMPKIN_DARK = (150, 64, 10)
BOX_PURPLE = (92, 48, 140)
BOX_PURPLE_DARK = (50, 22, 84)


def _scene_cobweb(img, xy, size, ink, flip=None):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cobweb(layer, "tl", size, ink)
    layer = layer.crop((10, 10, 10 + size, 10 + size))
    if flip == "h":
        layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    elif flip == "hv":
        layer = layer.rotate(180)
    elif flip == "v":
        layer = layer.transpose(Image.FLIP_TOP_BOTTOM)
    img.alpha_composite(layer, xy)


def hw_banner():
    """The Default banner (gen_jack_in_the_box_images.render_banner) on a Halloween night: same title, frame,
    box-and-spring with the jack popping out, toys floating round it and the fan of cards, but the jack is the
    jack-o'-lantern, the toys and cards are the Halloween ones, the box is purple, and a moon and cobwebs sit in
    the frame. 1680x1200, everything that matters in the safe zone x 170..1510, y 90..1110."""
    SW, SH = 1680, 1200
    img = Image.new("RGBA", (SW, SH), NIGHT + (255,))
    d = ImageDraw.Draw(img)
    for y in range(40, SH, 72):
        for x in range(24, SW, 72):
            if (x // 72 + y // 72) % 2 == 0:
                d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(50, 38, 72, 255))
    d.rounded_rectangle([170, 90, 1510, 1110], radius=52, outline=PUMPKIN + (255,), width=12)
    webs = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    _scene_cobweb(webs, (182, 102), 220, (210, 200, 235, 120))
    _scene_cobweb(webs, (1498 - 220, 1098 - 220), 220, (210, 200, 235, 120), flip="hv")
    inside = Image.new("L", (SW, SH), 0)                    # keep the webs inside the frame's rounded corners
    ImageDraw.Draw(inside).rounded_rectangle([182, 102, 1498, 1098], radius=42, fill=255)
    webs.putalpha(Image.composite(webs.split()[3], Image.new("L", (SW, SH), 0), inside))
    img.alpha_composite(webs)
    d = ImageDraw.Draw(img)
    base.text_center(d, (SW / 2, 172), "JACK IN THE BOX", base.fit_font("JACK IN THE BOX", 1180, 118, 60),
                     base.CREAM, shadow=(10, 6, 18, 220))
    bx, by, bw = SW / 2, 674, 170
    d.polygon([(bx - bw, by - 40), (bx - bw - 60, by - 150), (bx + bw - 70, by - 165), (bx + bw, by - 40)],
              fill=BOX_PURPLE_DARK + (255,), outline=base.INK + (255,))
    for i in range(6):
        y = by - 70 - i * 34
        d.arc([bx - 46, y - 20, bx + 46, y + 20], start=0, end=180, fill=PUMPKIN + (255,), width=14)
        d.arc([bx - 46, y - 54, bx + 46, y - 14], start=180, end=360, fill=PUMPKIN_DARK + (255,), width=14)
    base.paste_art(img, "hw_spring", bx, by - 322, 236)                 # the jack-o'-lantern jack
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([bx - bw, by - 50, bx + bw, by + 150], radius=26, fill=BOX_PURPLE + (255,),
                        outline=BOX_PURPLE_DARK + (255,), width=10)
    d.rectangle([bx - 26, by - 50, bx + 26, by + 150], fill=PUMPKIN + (255,))
    base.paste_art(img, "hw_moon", 1330, 300, 150)
    for kind, (tx, ty), size in (("hw_teddy", (335, 450), 170), ("hw_rocket", (1345, 500), 150),
                                 ("hw_duck", (515, 665), 130), ("hw_dino", (1165, 665), 140)):
        base.paste_art(img, kind, tx, ty, size)
    fan = [("skip", -21), ("nope", -14), ("attack", -7), ("spring", 0), ("lock", 7), ("favour", 14),
           ("shuffle", 21)]
    mid = len(fan) // 2
    for i, (kind, ang) in enumerate(fan):
        face = hw_card(kind).convert("RGBA").resize((160, 207), Image.LANCZOS)
        layer = Image.new("RGBA", (220, 267), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([38, 40, 198, 247], radius=20, fill=base.SHADOW)
        layer.alpha_composite(face, (30, 30))
        layer = layer.rotate(-ang, resample=Image.BICUBIC, expand=True)
        fx = SW / 2 + (i - mid) * 165
        fy = 905 + abs(i - mid) * 9
        img.alpha_composite(layer, (int(fx - layer.width / 2), int(fy - layer.height / 2)))
    return img.convert("RGB")


def hw_wallpaper():
    """The Default wallpaper (render_wallpaper: polka dots and faint toy boxes), in quiet night purples."""
    WW, HH = 1600, 900
    img = Image.new("RGBA", (WW, HH), (38, 28, 56, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, HH + 80, 80):
        for x in range(0, WW + 80, 80):
            if (x // 80 + y // 80) % 2 == 0:
                d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(50, 38, 72, 255))
    for (bx, by) in ((200, 700), (1400, 200), (1350, 760), (250, 180), (800, 820)):
        base.icon_box(d, bx, by, 60, (46, 35, 66), (56, 43, 80))
    return img.convert("RGB")


SCENES = {"hw_banner": (hw_banner, (1680, 1200)), "hw_wallpaper": (hw_wallpaper, (1600, 900))}
RENDERS = {"hw_cardback": hw_cardback}
for _k in HW:
    RENDERS["hw_" + _k] = (lambda kk: (lambda: hw_card(kk)))(_k)
RENDERS.update({k: fn for k, (fn, _) in SCENES.items()})   # banner + wallpaper (phase 2, 2026-10-19)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(base.OUT_JSON))
    rendered, mismatches = [], []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        assert alias.startswith("hw_")
        img = fn()
        assert img.size == (SCENES[alias][1] if alias in SCENES else (W, H))
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))
        img.save(path, pnginfo=meta)
        rendered.append(path)
        if not args.local:
            res = base.upload(path, alias)
            urls[alias] = re.sub(r"/v\d+/", "/", res["secure_url"])
            ok = hashlib.sha1(open(path, "rb").read()).hexdigest() == base.sha1_of_url(res["secure_url"])
            if not ok:
                mismatches.append(alias)
            print("uploaded", urls[alias], "| origin bytes match:", ok)
    base.contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    if not args.local:
        json.dump(urls, open(base.OUT_JSON, "w"), indent=1)
        print("wrote", base.OUT_JSON, "| sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
