#!/usr/bin/env python3
"""Build Lunch Thief's art from real photos (Ankit 2026-10-11: source images, don't draw them).

Each alias is one CC0 photo from Openverse's StockSnap / rawpixel collections (picked by eye from the
contact sheets find_photos.py builds), cropped to the slot's size, with a text label where the card
needs one. Uploads over the same Cloudinary ids the drawn art used (signed, invalidate=true), checks the
bytes, and records each photo's source in lunch_thief_photo_credits.json.

  /usr/bin/python3 scripts/lunch_thief/make_photos.py --local   # render out/photos/ + contact sheet only
  /usr/bin/python3 scripts/lunch_thief/make_photos.py           # render + upload
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_lunch_thief_images as art  # noqa: E402  (upload(), sha1_of_url(), fonts)

CAND = os.path.join(HERE, "out", "candidates")
OUT = os.path.join(HERE, "out", "photos")
CREDITS = os.path.join(HERE, "lunch_thief_photo_credits.json")
UA = {"User-Agent": "LudioArtSearch/1.0 (ankit@ludio.gg)"}
AVATAR, CARD = (600, 600), (900, 600)

# alias: (candidate sheet, number, size, focus x, focus y, label)
PICKS = {
    "banner": ("banner", 16, (1680, 1200), 0.5, 0.0, None),     # 7:5, see wide_banner()
    "wallpaper": ("wallpaper2", 0, (1600, 900), 0.5, 0.5, None),
    "colleague": ("colleague", 8, AVATAR, 0.45, 0.4, None),
    "thief": ("thief", 12, AVATAR, 0.42, 0.5, None),
    "accomplice": ("accomplice2", 14, AVATAR, 0.55, 0.45, None),
    "snacker": ("colleague", 12, AVATAR, 0.5, 0.45, None),
    "raider": ("raider", 13, AVATAR, 0.45, 0.5, None),
    "sleeping": ("sleeping", 0, CARD, 0.6, 0.5, None),
    "fridge_full": ("raider", 14, CARD, 0.5, 0.5, "STILL THERE"),
    "fridge_empty": ("fridge_empty2", 6, CARD, 0.5, 0.6, "GONE"),
    "theft": ("theft2", 41, CARD, 0.5, 0.5, "CAUGHT IN THE ACT"),
    "sandwich": ("banner", 9, CARD, 0.5, 0.5, None),
    "grab": ("grab", 0, CARD, 0.4, 0.5, "SOMETHING WAS TAKEN"),
    "knowitall": ("knowitall", 10, CARD, 0.3, 0.45, "KNOW-IT-ALL"),
    # a hooded figure walking off into the night: the getaway (summary, and the thief's accomplice card)
    "getaway": ("thief", 36, CARD, 0.5, 0.5, None),
    # a small clock in a wide shot: its hands don't contradict the hour on the label
    **{f"clock_{h}": ("clock", 13, AVATAR, 0.5, 0.45, f"{h} a.m.") for h in range(1, 7)},
}


def meta_of(sheet, n):
    return json.load(open(os.path.join(CAND, sheet, "meta.json")))[n]


_cache = {}


def original(sheet, n):
    m = meta_of(sheet, n)
    if m["url"] not in _cache:
        raw = urllib.request.urlopen(urllib.request.Request(m["url"], headers=UA), timeout=120).read()
        _cache[m["url"]] = Image.open(io.BytesIO(raw)).convert("RGB")
    return _cache[m["url"]], m


def cover(im, size, fx, fy):
    """Scale to cover `size`, then crop around the focus point (fractions of the image)."""
    w, h = size
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(round(im.width * fx - w / 2), 0), im.width - w)
    y = min(max(round(im.height * fy - h / 2), 0), im.height - h)
    return im.crop((x, y, x + w, y + h))


def band(im, text, size, at="bottom", fill=(255, 255, 255), bg=(20, 24, 40, 200)):
    """A translucent band with centred text across the top or bottom of the picture."""
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    fnt = ImageFont.truetype(art.FONT_BLACK, size)
    bh = round(size * 1.7)
    y0 = im.height - bh if at == "bottom" else 0
    d.rectangle([0, y0, im.width, y0 + bh], fill=bg)
    tw = d.textlength(text, font=fnt)
    d.text(((im.width - tw) / 2, y0 + (bh - size) / 2 - size * 0.12), text, font=fnt, fill=fill)
    return Image.alpha_composite(im.convert("RGBA"), over).convert("RGB")


BANNER_BAND = (20, 24, 40, 200)   # the old square banner's top band (band() above)
BANNER_TITLE = (255, 214, 80)


def wide_banner(src, size, fx, fy):
    """1680x1200 (7:5) for the games page's tile, which is object-fit: cover at ~1.18:1 to ~1.52:1.
    The sandwich photo fills the whole canvas (bleeds); the old square banner's translucent top band
    runs across it with "LUNCH THIEF" in yellow, the title inside the safe zone x 170..1510, y 90..1110.
    The crop is anchored at the photo's top (fy) so the band sits above the sandwich, not on it."""
    W, H = size
    im = cover(src, size, fx, fy)
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    band_h = 300
    d.rectangle([0, 0, W, band_h], fill=BANNER_BAND)
    im = Image.alpha_composite(im.convert("RGBA"), over).convert("RGB")
    d = ImageDraw.Draw(im)
    fnt = ImageFont.truetype(art.FONT_BLACK, 166)
    l, t, r, b = d.textbbox((0, 0), "LUNCH THIEF", font=fnt)
    d.text((W / 2 - (r - l) / 2 - l, 192 - (b - t) / 2 - t), "LUNCH THIEF", font=fnt, fill=BANNER_TITLE)
    return im


def render(alias):
    sheet, n, size, fx, fy, label = PICKS[alias]
    src, m = original(sheet, n)
    if alias == "banner":
        return wide_banner(src, size, fx, fy), m
    im = cover(src, size, fx, fy)
    if alias == "wallpaper":
        im = ImageEnhance.Brightness(im).enhance(0.75)          # sits behind the cameras
    if alias.startswith("clock_"):
        im = band(im, label, 96, fill=(255, 214, 80))
    elif label:
        im = band(im, label, 64 if len(label) < 12 else 52)
    return im, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    urls = json.load(open(art.OUT_JSON))
    credits = json.load(open(CREDITS)) if os.path.exists(CREDITS) else {}
    paths = []
    only = set(a for a in args.only.split(",") if a)
    for alias in PICKS:
        if only and alias not in only:
            continue
        im, m = render(alias)
        path = os.path.join(OUT, alias + ".png")
        im.save(path)
        paths.append(path)
        credits[alias] = {k: m.get(k) for k in ("title", "creator", "license", "source", "landing", "url")}
        if args.local:
            print("rendered", alias, im.size, "<-", m["source"], m["title"])
            continue
        res = art.upload(path, alias)
        url = re.sub(r"/v\d+/", "/", res["secure_url"])
        urls[alias] = url
        ok = hashlib.sha1(open(path, "rb").read()).hexdigest() == art.sha1_of_url(url)
        print("uploaded", alias, url, "| bytes match:", ok)
    sheet = Image.new("RGB", (5 * 310, ((len(paths) + 4) // 5) * 310), (255, 255, 255))
    for i, p in enumerate(paths):
        t = Image.open(p)
        t.thumbnail((300, 300))
        sheet.paste(t, ((i % 5) * 310 + 5, (i // 5) * 310 + 5))
    sheet.save(os.path.join(OUT, "contact_sheet.png"))
    json.dump(credits, open(CREDITS, "w"), indent=1)
    if not args.local:
        json.dump(urls, open(art.OUT_JSON, "w"), indent=1)
        print("wrote", art.OUT_JSON)


if __name__ == "__main__":
    main()
