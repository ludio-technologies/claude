#!/usr/bin/env python3
"""Gettin' By — the 16 resource cards players hold in hand.

  /usr/bin/python3 scripts/gettin_by/make_resource_cards.py          # render + upload
  /usr/bin/python3 scripts/gettin_by/make_resource_cards.py --local  # render only

One card per (resource, value 0..3). A player's hand is always exactly four of
these — one per resource — and the card showing a resource is swapped for the
next one up or down whenever that resource changes. They are never played.

Design: LANDSCAPE at exactly 2:1, which is CARD_RATIO in build_gettin_by.py —
the shape the engine lays a card out in, so the image is never stretched to
fit it. (The option cards on the board are the same shape.) Cream
face, a colour band across the top with the resource name, then the value as a
large numeral on the left and three token dots beside it (filled = what you
have left), so the hand reads at a glance even at a hundred-odd pixels tall.
A 0 is drawn in red — that is the one you notice.

Writes PNGs to scripts/gettin_by/cards/ and, unless --local, uploads them to
Cloudinary images/gettin_by/<resource>_<n>.png (overwrite + invalidate) and
records the version-less URLs in scripts/gettin_by/images.json under
"card_<resource>_<n>". build_cards.py reads those.
"""
import hashlib
import io
import json
import os
import sys
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "cards")
IMAGES_JSON = os.path.join(HERE, "images.json")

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

W, H = 1200, 600           # 2:1 — must stay in step with CARD_RATIO
RADIUS = 36
BAND_H = 120
CREAM = "#f7f1e3"
INK = "#2b2118"
RED = "#a83a2a"
EMPTY_DOT = "#d9d0bf"
RESOURCES = {
    "time": ("Time / Energy", "#3b7a8c"),
    "home": ("Home / Family", "#5c8a4a"),
    "money": ("Money / Debt", "#b8862b"),
    "work": ("Work / Job", "#7a4a6e"),
}
FONT_DIR = "/System/Library/Fonts/Supplemental/"
F_BAND = ImageFont.truetype(FONT_DIR + "Georgia Bold.ttf", 68)
F_NUM = ImageFont.truetype(FONT_DIR + "Georgia Bold.ttf", 320)
F_FOOT = ImageFont.truetype(FONT_DIR + "Georgia.ttf", 42)


def rounded_card(fill):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, W - 1, H - 1), RADIUS, fill=fill, outline=INK, width=6)
    return im


def render(resource, value):
    label, colour = RESOURCES[resource]
    im = rounded_card(CREAM)
    d = ImageDraw.Draw(im)
    # colour band: clip its top corners to the card's rounding
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rounded_rectangle((0, 0, W - 1, H - 1), RADIUS, fill=colour)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle((0, 0, W, BAND_H), fill=255)
    im.paste(band, (0, 0), mask)
    d.rounded_rectangle((0, 0, W - 1, H - 1), RADIUS, outline=INK, width=6)
    d.line((0, BAND_H, W, BAND_H), fill=INK, width=4)
    d.text((W / 2, BAND_H / 2), label, font=F_BAND, fill="white", anchor="mm")
    # the numeral, centred in the left third of the space under the band
    body_mid = BAND_H + (H - BAND_H) / 2
    d.text((W * 0.26, body_mid), str(value), font=F_NUM,
           fill=RED if value == 0 else INK, anchor="mm")
    # token dots, in a row to the right of the numeral, with their caption under
    r, gap, dots_mid = 44, 150, W * 0.66
    for i in range(3):
        x = dots_mid + (i - 1) * gap
        filled = i < value
        d.ellipse((x - r, body_mid - 55 - r, x + r, body_mid - 55 + r),
                  fill=colour if filled else EMPTY_DOT, outline=INK, width=4)
    d.text((dots_mid, body_mid + 90), "of 3" if value else "none left",
           font=F_FOOT, fill=INK, anchor="mm")
    return im


def upload(png_bytes, public_id):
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
              ('Content-Disposition: form-data; name="file"; filename="%s.png"\r\n' % public_id).encode(),
              b"Content-Type: image/png\r\n\r\n", png_bytes, b"\r\n", ("--%s--\r\n" % b).encode()]
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/image/upload" % CLOUD,
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=%s" % b)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def main():
    local = "--local" in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    images = json.load(open(IMAGES_JSON)) if os.path.exists(IMAGES_JSON) else {}
    for resource in RESOURCES:
        for value in range(4):
            name = "%s_%d" % (resource, value)
            im = render(resource, value)
            im.save(os.path.join(OUT_DIR, name + ".png"))
            if local:
                continue
            buf = io.BytesIO()
            im.save(buf, "PNG")
            res = upload(buf.getvalue(), name)
            url = res["secure_url"].replace("/v%s/" % res["version"], "/")
            images["card_" + name] = url
            print("%-9s %s" % (name, url))
    if not local:
        json.dump(images, open(IMAGES_JSON, "w"), indent=1)
        print("wrote", IMAGES_JSON)
    # contact sheet for a look
    sheet = Image.new("RGB", (4 * 470, 4 * 250), "white")
    for i, resource in enumerate(RESOURCES):
        for value in range(4):
            im = Image.open(os.path.join(OUT_DIR, "%s_%d.png" % (resource, value))).convert("RGBA")
            im.thumbnail((460, 240))
            sheet.paste(im, (value * 470 + 5, i * 250 + 5), im)
    sheet.save(os.path.join(OUT_DIR, "contact.png"))


if __name__ == "__main__":
    main()
