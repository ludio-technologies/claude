#!/usr/bin/env python3
"""Gettin' By — banner and wallpaper, sourced (not generated) and re-hosted.

  /usr/bin/python3 scripts/gettin_by/make_art.py        # needs Pillow (system python has it)

Both come from public-domain paintings on Wikimedia Commons, downloaded via
Special:FilePath, cropped/dimmed here and uploaded to Cloudinary
images/gettin_by/. Writes scripts/gettin_by/images.json, which
build_gettin_by.py reads.

  wallpaper  Carl Larsson, "Köket" (The Kitchen), 1898 — a modest, warm home.
             Dimmed a little so cameras and text read over it.
  banner     Astrid Holm, "Opstilling med blomster og sparegris" (Still life
             with flowers and piggy bank) — cropped to the basket of fruit and
             the piggy bank on a bare table.

It also makes the four CARD-TYPE images that ride on the Continue votes, one
per kind of card, so a player can tell at a glance what they are looking at.
They are cropped to 3:2, and chosen to be tellable apart at thumbnail size —
one bright outdoor, one dark and dramatic, one warm interior, one family room:

  type_decision  Pissarro, "Un carrefour à l'Hermitage, Pontoise" — a road
                 forking through a village: which way do you go.
  type_chance    Nicolas Tournier, "Dice Players" — the dice fall as they fall.
  type_coin      Quinten Massys, "The Moneylender and his Wife", 1514 — coins
                 and scales on the table, a gamble being weighed.
  type_everyone  Jozef Israëls, "Peasant family at the table" — the whole
                 household, which is what an Everyone card asks.

All four are public domain (checked on Commons, not assumed) and were looked
at before upload — the first set this search returned had nudes and a colonial
caricature in it, which no filename said.
"""
import hashlib
import io
import json
import os
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "images.json")
UA = {"User-Agent": "LudioGameArt/1.0 (ankit@ludio.gg)"}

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
CLOUD = "liars-club"
FOLDER = "images/gettin_by"

SOURCES = {
    "wallpaper": "Köket av Carl Larsson 1898.jpg",
    "banner": "Astrid Holm - Opstilling med blomster og sparegris.png",
}

# One per card type. focus is where the 3:2 window sits vertically (0 = top),
# bright lifts the darker canvases so they still read as a small thumbnail.
TYPE_W, TYPE_H = 900, 600
TYPE_SOURCES = {
    "decision": ("MuMA - Pissarro - Un carrefour à l'Hermitage, Pontoise.JPG", 0.45, 1.00),
    "chance": ("Dice Players by Nicolas Tournier, Speed Art Museum.jpg", 0.35, 1.30),
    "coin": ("Quinten Massijs (I) - The Moneylender and his Wife - WGA14281.jpg", 0.42, 1.05),
    "everyone": ("Jozef Israëls - Peasant family at the table - Google Art Project.jpg",
                 0.50, 1.35),
}


def fetch(title, width=1920):
    url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
           + urllib.parse.quote(title) + "?width=%d" % width)
    req = urllib.request.Request(url, headers=UA)
    return Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=120).read())).convert("RGB")


def upload(jpeg_bytes, public_id):
    """Signed upload with overwrite+invalidate — both, always, or the CDN keeps
    serving the old bytes at the version-less URL."""
    ts = str(int(time.time()))
    sig = hashlib.sha1(
        ("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
         % (FOLDER, public_id, ts, API_SECRET)).encode()).hexdigest()
    b = "----CloudinaryBoundary12345"
    parts = []
    for n, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", FOLDER),
                 ("public_id", public_id), ("overwrite", "true"),
                 ("invalidate", "true"), ("signature", sig)]:
        parts += [("--%s\r\n" % b).encode(),
                  ('Content-Disposition: form-data; name="%s"\r\n\r\n' % n).encode(),
                  ("%s\r\n" % v).encode()]
    parts += [("--%s\r\n" % b).encode(),
              ('Content-Disposition: form-data; name="file"; filename="%s.jpg"\r\n' % public_id).encode(),
              b"Content-Type: image/jpeg\r\n\r\n", jpeg_bytes, b"\r\n", ("--%s--\r\n" % b).encode()]
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/image/upload" % CLOUD,
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=%s" % b)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def type_image(title, focus, bright):
    """Fetch and crop one card-type image to TYPE_W x TYPE_H."""
    im = fetch(title, width=1600)
    target = TYPE_W / TYPE_H
    if im.width / im.height > target:                 # too wide: trim the sides
        new_w = int(im.height * target)
        x = (im.width - new_w) // 2
        im = im.crop((x, 0, x + new_w, im.height))
    else:                                             # too tall: trim top/bottom
        new_h = int(im.width / target)
        y = int((im.height - new_h) * focus)
        im = im.crop((0, y, im.width, y + new_h))
    im = im.resize((TYPE_W, TYPE_H), Image.LANCZOS)
    return ImageEnhance.Brightness(im).enhance(bright) if bright != 1.0 else im


def main():
    wall = fetch(SOURCES["wallpaper"])
    wall = ImageEnhance.Brightness(wall).enhance(0.85)

    holm = fetch(SOURCES["banner"])                     # 1920 x 2322
    banner = holm.crop((560, 1180, 1920, 2322))         # basket + piggy bank
    banner = banner.resize((1200, round(1200 * banner.height / banner.width)), Image.LANCZOS)

    art = [("wallpaper", wall), ("banner", banner)]
    art += [("type_" + k, type_image(*src)) for k, src in TYPE_SOURCES.items()]

    # Merge, never replace: make_resource_cards.py writes the card_* entries
    # into this same file.
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for name, im in art:
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        im.save(os.path.join(HERE, name + ".jpg"), "JPEG", quality=88)
        res = upload(buf.getvalue(), name)
        url = res["secure_url"].replace("/v%s/" % res["version"], "/")   # version-less
        out[name] = url
        print("%-10s %dx%d  %s" % (name, im.width, im.height, url))
    json.dump(out, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
