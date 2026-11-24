#!/usr/bin/env python3
"""Search Openverse for Lunch Thief photo candidates and build one contact sheet per slot.

CC0 only, from Openverse's StockSnap and rawpixel collections (free for commercial use, no attribution;
sources are still recorded). Candidates land in out/candidates/<slot>/ with a meta.json;
contact sheets in out/candidates/<slot>.png, numbered, to be LOOKED AT before picking.

  /usr/bin/python3 -I scripts/lunch_thief/find_photos.py [slot ...]
"""
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CAND = os.path.join(HERE, "out", "candidates")
UA = {"User-Agent": "LudioArtSearch/1.0 (ankit@ludio.gg)"}

SLOTS = {
    "banner": ["big sandwich", "deli sandwich", "sandwich lunch"],
    "wallpaper": ["office kitchen", "kitchen at night", "refrigerator light dark"],
    "colleague": ["office worker", "businessman", "coffee mug man", "office woman", "colleague"],
    "thief": ["thief", "burglar", "balaclava", "mask night", "hoodie dark"],
    "accomplice": ["finger on lips", "shush gesture", "secret", "whisper"],
    "snacker": ["eating yogurt", "yogurt", "eating snack", "snack"],
    "raider": ["refrigerator", "fridge", "open fridge", "kitchen night"],
    "sleeping": ["sleeping", "asleep", "tired desk", "nap"],
    "fridge_full": ["refrigerator", "fridge", "groceries"],
    "fridge_empty": ["empty refrigerator", "empty fridge", "refrigerator", "empty shelf"],
    "theft": ["stealing", "thief", "sneaking", "caught"],
    "sandwich": ["sandwich", "sandwich bread lettuce tomato"],
    "grab": ["paper bag", "lunch bag", "brown bag", "takeaway bag"],
    "clock": ["alarm clock", "vintage alarm clock"],
    # second round for the thin slots
    "wallpaper2": ["office night", "dark office", "office interior", "night city window"],
    "accomplice2": ["handshake", "wink", "quiet", "conspiracy", "hush"],
    "fridge_empty2": ["empty plate", "crumbs", "empty plate crumbs"],
    "sleeping2": ["sleepy", "yawn", "sleeping man", "snooze"],
    "theft2": ["cookie jar", "flashlight", "caught", "busted", "flashlight dark"],
    "knowitall": ["nerd", "geek", "glasses man", "genius", "bow tie", "smart glasses", "thinking glasses"],
}


def search(q, n=12):
    # StockSnap + rawpixel: CC0 stock photography (the general Flickr pool is mostly snapshots)
    params = urllib.parse.urlencode({"q": q, "license": "cc0", "source": "stocksnap,rawpixel", "page_size": n,
                                     "mature": "false"})
    req = urllib.request.Request("https://api.openverse.org/v1/images/?" + params, headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=60).read()).get("results", [])


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read()


def sheet(slot, items):
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Black.ttf", 28)
    cols, cw, ch = 5, 320, 260
    rows = (len(items) + cols - 1) // cols
    out = Image.new("RGB", (cols * cw, rows * ch), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for i, (n, im) in enumerate(items):
        im = im.copy()
        im.thumbnail((cw - 10, ch - 40))
        x, y = (i % cols) * cw + 5, (i // cols) * ch + 5
        out.paste(im, (x, y))
        d.text((x + 4, y + ch - 38), "%d  %dx%d" % (n, im.width, im.height), fill=(200, 0, 0), font=font)
    path = os.path.join(CAND, slot + ".png")
    out.save(path)
    return path


def main():
    slots = sys.argv[1:] or list(SLOTS)
    for slot in slots:
        d = os.path.join(CAND, slot)
        os.makedirs(d, exist_ok=True)
        meta, items, seen = [], [], set()
        for q in SLOTS[slot]:
            try:
                res = search(q)
            except Exception as e:
                print(slot, q, "search failed:", e)
                continue
            for r in res:
                title = (r.get("title") or "").lower()
                if r["id"] in seen or (r.get("width") or 0) < 1000 or "png" in title or "sticker" in title \
                        or "clipart" in title or "illustration" in title or "vector" in title:
                    continue
                seen.add(r["id"])
                try:
                    raw = fetch(r.get("thumbnail") or r["url"])
                    im = Image.open(io.BytesIO(raw)).convert("RGB")
                except Exception:
                    continue
                n = len(meta)
                im.save(os.path.join(d, "%02d.jpg" % n))
                meta.append({"n": n, "query": q, "title": r.get("title"), "url": r["url"],
                             "landing": r.get("foreign_landing_url"), "creator": r.get("creator"),
                             "license": r.get("license"), "license_version": r.get("license_version"),
                             "width": r.get("width"), "height": r.get("height"), "source": r.get("source")})
                items.append((n, im))
            time.sleep(1)
        json.dump(meta, open(os.path.join(d, "meta.json"), "w"), indent=1)
        print(slot, len(meta), "candidates ->", sheet(slot, items) if items else "none")


if __name__ == "__main__":
    main()
