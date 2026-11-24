#!/usr/bin/env /usr/bin/python3
"""Build the Sketch Off banner + wallpaper from sourced (not generated) stock art.

Sources — both Pixabay Content Licence (free for commercial use, no attribution):
  pattern : https://cdn.pixabay.com/photo/2019/11/25/23/25/wallpaper-4653183_1280.jpg
            seamless hand-drawn doodle pattern (eyes, bananas, stars, "WOW")
  marker  : https://cdn.pixabay.com/photo/2013/11/28/11/29/highlighter-pen-220185_1280.jpg
            flat-vector magenta marker drawing a scribble

Run with the system python (it has Pillow):  /usr/bin/python3 make_assets.py
"""
import os
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "art")
os.makedirs(WORK, exist_ok=True)

PATTERN_URL = "https://cdn.pixabay.com/photo/2019/11/25/23/25/wallpaper-4653183_1280.jpg"
MARKER_URL = "https://cdn.pixabay.com/photo/2013/11/28/11/29/highlighter-pen-220185_1280.jpg"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")


def fetch(url, name):
    path = os.path.join(WORK, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=90) as r:
            open(path, "wb").write(r.read())
    return Image.open(path).convert("RGB")


def wash(img, amount):
    """Blend img toward white by `amount` (0 = untouched, 1 = white)."""
    return Image.blend(img, Image.new("RGB", img.size, "white"), amount)


def tile(pattern, size, tile_px, amount):
    """Tile the seamless pattern to `size`, washed out by `amount`."""
    t = pattern.resize((tile_px, tile_px), Image.LANCZOS)
    out = Image.new("RGB", size, "white")
    for y in range(0, size[1], tile_px):
        for x in range(0, size[0], tile_px):
            out.paste(t, (x, y))
    return wash(out, amount)


def cutout(marker):
    """Alpha-matte the marker off its white studio background."""
    g = marker.convert("L")
    # anything meaningfully darker than paper white is ink
    alpha = g.point(lambda v: 0 if v > 243 else 255)
    alpha = alpha.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    rgba = marker.convert("RGBA")
    rgba.putalpha(alpha)
    return rgba.crop(rgba.getchannel("A").getbbox())


def build_wallpaper(pattern):
    # The source tile is only nearly-seamless, so tiling it leaves a visible
    # join. One upscaled copy, centre-cropped to 16:9, avoids the seam entirely.
    up = pattern.resize((1920, 1920), Image.LANCZOS)
    wp = wash(up.crop((0, 420, 1920, 1500)), 0.34)
    path = os.path.join(WORK, "wallpaper.jpg")
    wp.save(path, quality=90)
    print("wallpaper ->", path, wp.size)
    return path


def build_banner(pattern, marker):
    size = 1080
    bg = tile(pattern, (size, size), 300, 0.62)

    # soft white disc so the marker reads clearly against the doodles
    glow = Image.new("L", (size, size), 0)
    ImageDraw.Draw(glow).ellipse((70, 70, size - 70, size - 70), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    bg = Image.composite(Image.new("RGB", (size, size), "white"), bg, glow.point(lambda v: v * 78 // 100))

    m = cutout(marker)
    target = int(size * 0.80)
    m.thumbnail((target, target), Image.LANCZOS)
    bg.paste(m, ((size - m.width) // 2, (size - m.height) // 2 + 10), m)

    # thin ink border, matching the pattern's dark navy
    ImageDraw.Draw(bg).rectangle((0, 0, size - 1, size - 1), outline=(19, 46, 61), width=14)

    path = os.path.join(WORK, "banner.png")
    bg.save(path)
    print("banner ->", path, bg.size)
    return path


def main():
    pattern = fetch(PATTERN_URL, "pattern.jpg")
    marker = fetch(MARKER_URL, "marker.jpg")
    build_wallpaper(pattern)
    build_banner(pattern, marker)


if __name__ == "__main__":
    sys.exit(main())
