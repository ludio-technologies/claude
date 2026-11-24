#!/usr/bin/env python3
"""Rebuild the Piranha cheatsheet from the live card art.

The cheatsheet is a 5x4 grid of cards 2..20 with each card's count in the deck
printed underneath, plus a caption. Every thumbnail is simply that card's full
art scaled to 230x299 -- verified against the published sheet, which matches a
plain bilinear resize of the card to within a mean pixel difference of <1.

Only the thumbnails are redrawn. The background, the counts and the caption are
carried over from the published sheet untouched, because the deck's frequency
distribution has not changed and the sheet's font is not installed here -- so
re-typesetting the text would change it for no reason. Anything outside the five
replaced cards stays byte-identical.

    python3 scripts/piranha/gen_cheatsheet.py            # build + report
    python3 scripts/piranha/gen_cheatsheet.py --upload   # and publish it

`--cards 16,17,18,19,20` limits which thumbnails are replaced (default: all of
them, which also proves the unchanged ones still match).
"""
import argparse
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "piranha_cheatsheet.png")

CLOUD_NAME = "liars-club"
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
FOLDER = "images/piranha"
PUBLIC_ID = "piranha_cheatsheet"
BASE = "https://res.cloudinary.com/%s/image/upload/%s/" % (CLOUD_NAME, FOLDER)

DECK_HOST = "https://try.ludio.gg"

# Grid measured off the published sheet.
SHEET = (1700, 2200)
XS = [135, 435, 735, 1035, 1335]
YS = [127, 571, 1015, 1458]
CW, CH = 230, 299
FIRST_CARD = 2                      # the sheet starts at card 2; 1 is not in the deck
RESAMPLE = Image.BILINEAR           # what the published sheet was built with


def slot(n):
    """Top-left corner of card n's thumbnail."""
    i = n - FIRST_CARD
    return XS[i % 5], YS[i // 5]


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def live_deck():
    rows = json.load(urllib.request.urlopen(DECK_HOST + "/api/deck", timeout=300))
    rows = rows if isinstance(rows, list) else rows.get("data", rows)
    hits = [r for r in rows if (r.get("script") or {}).get("name") == "piranha"]
    if len(hits) != 1:
        raise SystemExit("expected exactly one 'piranha' deck, found %d" % len(hits))
    return hits[0]["script"]


def build(which):
    deck = live_deck()
    by_name = dict((c["name"], c) for c in deck["cards"])
    counts = deck["sets"]["piranha"]
    cards = sorted((int(k) for k in counts), key=int)
    if cards != list(range(FIRST_CARD, FIRST_CARD + len(cards))):
        raise SystemExit("deck set is no longer a contiguous run from %d: %s"
                         % (FIRST_CARD, cards))
    if len(cards) > len(XS) * len(YS):
        raise SystemExit("%d cards will not fit the %dx%d grid"
                         % (len(cards), len(XS), len(YS)))
    print("deck: %d distinct cards (%d..%d), %d cards in the pile"
          % (len(cards), cards[0], cards[-1], sum(counts.values())))

    sheet = Image.open(io.BytesIO(fetch(BASE + PUBLIC_ID + ".png"))).convert("RGB")
    if sheet.size != SHEET:
        raise SystemExit("published sheet is %s, expected %s" % (sheet.size, SHEET))
    before = sheet.copy()

    for n in cards:
        if which and n not in which:
            continue
        art = Image.open(io.BytesIO(fetch(by_name[str(n)]["image"]))).convert("RGB")
        sheet.paste(art.resize((CW, CH), RESAMPLE), slot(n))

    sheet.save(OUT)
    print("wrote", OUT)

    # Report what actually moved, per card slot, so a surprise shows up here.
    print("\nchange per card slot (mean |pixel diff| vs the published sheet):")
    for n in cards:
        x, y = slot(n)
        box = (x, y, x + CW, y + CH)
        d = ImageChops.difference(before.crop(box), sheet.crop(box))
        data = list(d.getdata())
        mean = sum(sum(p) for p in data) / (3.0 * len(data))
        tag = "  <-- REPLACED" if mean > 5 else ""
        print("   card %-2d  %6.2f%s" % (n, mean, tag))

    # Nothing outside the thumbnails may change.
    scratch = sheet.copy()
    for n in cards:
        x, y = slot(n)
        scratch.paste(before.crop((x, y, x + CW, y + CH)), (x, y))
    outside = ImageChops.difference(before, scratch).getbbox()
    print("\nchanges outside the card thumbnails:", outside or "none")
    if outside:
        raise SystemExit("refusing to publish: the sheet changed outside the grid")
    return sheet


def upload(path):
    ts = str(int(time.time()))
    sig = hashlib.sha1(
        ("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
         % (FOLDER, PUBLIC_ID, ts, API_SECRET)).encode()).hexdigest()
    b = "----PiranhaBoundary5512"
    parts = []
    for k, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", FOLDER),
                 ("invalidate", "true"), ("overwrite", "true"),
                 ("public_id", PUBLIC_ID), ("signature", sig)]:
        parts.append(("--%s\r\n" % b).encode())
        parts.append(('Content-Disposition: form-data; name="%s"\r\n\r\n' % k).encode())
        parts.append(("%s\r\n" % v).encode())
    parts.append(("--%s\r\n" % b).encode())
    parts.append(('Content-Disposition: form-data; name="file"; filename="%s.png"\r\n'
                  % PUBLIC_ID).encode())
    parts.append(b"Content-Type: image/png\r\n\r\n")
    parts.append(open(path, "rb").read())
    parts.append(b"\r\n")
    parts.append(("--%s--\r\n" % b).encode())
    req = urllib.request.Request(
        "https://api.cloudinary.com/v1_1/%s/image/upload" % CLOUD_NAME,
        data=b"".join(parts), method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=%s" % b)
    with urllib.request.urlopen(req, timeout=300) as r:
        res = json.loads(r.read())
    url = res.get("secure_url", res.get("url", ""))
    return url.replace("/upload/v%s/" % res["version"], "/upload/"), res["version"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cards", default=None,
                    help="comma-separated card numbers to replace (default: all)")
    ap.add_argument("--upload", action="store_true")
    a = ap.parse_args()
    which = set(int(x) for x in a.cards.split(",")) if a.cards else None

    sheet = build(which)
    if a.upload:
        url, version = upload(OUT)
        print("\nuploaded -> %s (v%s)" % (url, version))
        live = Image.open(io.BytesIO(fetch(url))).convert("RGB")
        same = live.tobytes() == sheet.tobytes()
        print("version-less url serves the new sheet:", "yes" if same else "not yet (CDN)")


if __name__ == "__main__":
    main()
