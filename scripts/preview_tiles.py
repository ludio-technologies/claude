#!/usr/bin/env python3
"""Show how a banner looks in try.ludio.gg's games-page tile.

The tile is 192 px tall and its width follows the grid (minmax(225px, 1fr)), so on desktop it ranges from about
1.18:1 (narrowest) to 1.52:1 (widest), ~1.40:1 typical; the image is object-fit: cover, centred. This writes a
strip with the banner cropped exactly as at those three widths (plus the full image with the safe zone drawn), so
you can check nothing important is cut.

  /usr/bin/python3 preview_tiles.py <banner.png or URL> <out.png>
"""
import io
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFont

RATIOS = [1.18, 1.40, 1.52]
TILE_H = 300


def load(src):
    if src.startswith("http"):
        raw = urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        return Image.open(io.BytesIO(raw)).convert("RGB")
    return Image.open(src).convert("RGB")


def cover(im, ratio):
    bw, bh = int(TILE_H * ratio), TILE_H
    s = max(bw / im.width, bh / im.height)
    r = im.resize((max(bw, round(im.width * s)), max(bh, round(im.height * s))), Image.LANCZOS)
    l, t = (r.width - bw) // 2, (r.height - bh) // 2
    return r.crop((l, t, l + bw, t + bh))


def safe_zone(im):
    """The part of the image visible at EVERY desktop tile width: width cut to 1.18, height cut to 1.52."""
    w, h = im.size
    vis_w = min(w, h * RATIOS[0])
    vis_h = min(h, w / RATIOS[-1])
    return ((w - vis_w) / 2, (h - vis_h) / 2, (w + vis_w) / 2, (h + vis_h) / 2)


def main(src, out):
    im = load(src)
    full = im.copy()
    full.thumbnail((int(TILE_H * 1.6), TILE_H))
    sx = full.width / im.width
    x0, y0, x1, y1 = safe_zone(im)
    d = ImageDraw.Draw(full)
    d.rectangle([x0 * sx, y0 * sx, x1 * sx, y1 * sx], outline=(255, 0, 0), width=3)
    tiles = [full] + [cover(im, r) for r in RATIOS]
    labels = ["full %dx%d (red = safe zone)" % im.size] + ["tile %.2f:1" % r for r in RATIOS]
    W = sum(t.width for t in tiles) + 20 * (len(tiles) + 1)
    strip = Image.new("RGB", (W, TILE_H + 60), (60, 60, 60))
    f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 20)
    x = 20
    for t, lab in zip(tiles, labels):
        strip.paste(t, (x, 15))
        ImageDraw.Draw(strip).text((x, TILE_H + 25), lab, fill=(255, 255, 255), font=f)
        x += t.width + 20
    strip.save(out)
    print("wrote", out, "| safe zone px:", [round(v) for v in (x0, y0, x1, y1)])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
