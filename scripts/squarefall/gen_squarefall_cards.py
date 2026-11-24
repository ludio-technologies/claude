#!/usr/bin/env python3
"""Draw Squarefall word cards, upload them to Cloudinary, and extend the deck JSON.

A Squarefall card is a square split corner-to-corner into four triangles, one
word per triangle, every word drawn horizontally — position alone says which
side a word belongs to. Each card exists four times, once per 90 degree
rotation, because a player rotates a card in place and the engine swaps in the
neighbouring variant (`nextCW` / `nextCCW`) rather than transforming the image.

    python3 scripts/squarefall/gen_squarefall_cards.py --check
        Re-render the 60 cards that are already live and diff each against the
        art on Cloudinary. This is the regression test for the renderer: the
        original generator is gone, so the parameters below were recovered by
        fitting them to the live art, and --check is what proves the fit still
        holds before new cards are drawn in the same style.

    python3 scripts/squarefall/gen_squarefall_cards.py --render
        Draw the batch-2 cards into OUT_DIR.

    python3 scripts/squarefall/gen_squarefall_cards.py --render --upload
        ... and push them to images/squarefall/cards/.

    python3 scripts/squarefall/gen_squarefall_cards.py --deck
        Rewrite the batch-2 half of game_jsons/squarefall_cards.json. Earlier
        batches are left alone, so this is safe to re-run after a word changes.

    ... --render --upload --force --only 61,69,74
        Redraw and repush a few cards after editing words_batch2.csv. --deck
        still rewrites the whole batch; only the art is narrowed.

`--force` stamps each PNG with the render time so its bytes differ from what is
already stored; Cloudinary de-duplicates identical bytes and returns the stored
version WITHOUT running the invalidation, which leaves a stale CDN copy forever.
Only needed when re-uploading art whose pixels have not changed.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request

from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORDS_CSV = os.path.join(REPO, "scripts", "squarefall", "words_batch2.csv")
DECK_JSON = os.path.join(REPO, "game_jsons", "squarefall_cards.json")
OUT_DIR = "/tmp/squarefall_cards"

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
FOLDER = "images/squarefall/cards"
BASE_URL = "https://res.cloudinary.com/%s/image/upload/%s/" % (CLOUD_NAME, FOLDER)

# ---------------------------------------------------------------- art ----
SIZE = 600
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

# Shading is fixed to the card, not to the words: the top triangle is always the
# lightest and the left the darkest, whichever rotation is on screen.
FILL = {
    "top":    (244, 228, 197),
    "right":  (233, 210, 166),
    "bottom": (223, 193, 137),
    "left":   (212, 176, 112),
}
INK = (60, 40, 20)

SIDES = ("top", "right", "bottom", "left")

# Placement, recovered by fitting to the live art (see --check). Each word is
# anchored against the outer edge of its triangle and then shrunk until its
# whole box clears both diagonals by `margin`; the anchor differs per side
# because the text grows inward from a different edge each time.
PLACE = {
    "top":    dict(anchor="ma", xy=(300, 43), maxsize=93, margin=0),
    "right":  dict(anchor="rm", xy=(556, 300), maxsize=93, margin=16),
    "bottom": dict(anchor="md", xy=(300, 556), maxsize=93, margin=0),
    "left":   dict(anchor="lm", xy=(44, 300), maxsize=93, margin=15),
}

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT_PATH, size)
    return _fonts[size]


_probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def _inside(side, x, y, margin):
    """Distance-into-the-triangle test for one corner of a text box.

    Each triangle is bounded by the card edge it touches and the two diagonals;
    all three must clear `margin`.
    """
    n = SIZE - 1
    if side == "top":
        d = y
    elif side == "bottom":
        d = n - y
    elif side == "left":
        d = x
    else:
        d = n - x
    if d < margin:
        return False
    if side in ("top", "bottom"):
        return x - d >= margin and (n - x) - d >= margin
    return y - d >= margin and (n - y) - d >= margin


def fit_size(side, word):
    """Largest font size at which `word` fits inside its triangle."""
    p = PLACE[side]
    for size in range(p["maxsize"], 7, -1):
        x0, y0, x1, y1 = _probe.textbbox(p["xy"], word, font=font(size),
                                         anchor=p["anchor"])
        if all(_inside(side, x, y, p["margin"])
               for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))):
            return size
    return 8


def draw_card(words):
    """words: dict of side -> WORD. Returns a PIL image."""
    im = Image.new("RGB", (SIZE, SIZE), FILL["top"])
    d = ImageDraw.Draw(im)
    n = SIZE - 1
    c = SIZE // 2
    tri = {
        "top":    [(0, 0), (n, 0), (c, c)],
        "right":  [(n, 0), (n, n), (c, c)],
        "bottom": [(n, n), (0, n), (c, c)],
        "left":   [(0, n), (0, 0), (c, c)],
    }
    for side in SIDES:
        d.polygon(tri[side], fill=FILL[side])
    # The diagonals are hard-edged and exactly three pixels wide per scanline.
    # PIL's line width is measured perpendicular to the stroke, so width=3 on a
    # 45 degree line covers five pixels across a row; set them directly instead.
    px = im.load()
    for y in range(SIZE):
        for x in (y - 1, y, y + 1):
            if 0 <= x < SIZE:
                px[x, y] = INK
        for x in (SIZE - y - 1, SIZE - y, SIZE - y + 1):
            if 0 <= x < SIZE:
                px[x, y] = INK
    for side in SIDES:
        p = PLACE[side]
        d.text(p["xy"], words[side], font=font(fit_size(side, words[side])),
               fill=INK, anchor=p["anchor"])
    return im


def png_bytes(im, stamp=None):
    buf = io.BytesIO()
    if stamp:
        from PIL import PngImagePlugin
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", stamp)
        im.save(buf, "PNG", pnginfo=meta)
    else:
        im.save(buf, "PNG")
    return buf.getvalue()


# --------------------------------------------------------------- deck ----
def rotate(base_words, r):
    """Words as they sit on rotation r. r1 is the card turned 90 degrees CW, so
    the word that was on the left is now on top."""
    return dict((side, base_words[SIDES[(i - r) % 4]]) for i, side in enumerate(SIDES))


def read_batch():
    rows = []
    with open(WORDS_CSV) as fh:
        for row in csv.DictReader(fh):
            words = [row["Word%d" % i].strip().upper() for i in (1, 2, 3, 4)]
            if all(words):
                rows.append(words)
    return rows


def card_records(rows, start_n):
    """Build the deck entries for a batch, numbered from start_n."""
    out = []
    for i, words in enumerate(rows):
        base = "card_%03d" % (start_n + i)
        base_words = dict(zip(SIDES, words))
        for r in range(4):
            w = rotate(base_words, r)
            out.append({
                "name": "%s_r%d" % (base, r),
                "label": "/".join(w[s] for s in SIDES),
                "image": BASE_URL + "%s_r%d.png" % (base, r),
                "type": "word",
                "weight": 1,
                "enlargeOnHover": True,
                "base": base,
                "rotation": r,
                "top": w["top"],
                "right": w["right"],
                "bottom": w["bottom"],
                "left": w["left"],
                "nextCW": "%s_r%d" % (base, (r + 1) % 4),
                "nextCCW": "%s_r%d" % (base, (r - 1) % 4),
            })
    return out


# ------------------------------------------------------------- upload ----
def upload(image_bytes, public_id):
    ts = str(int(time.time()))
    sig_string = ("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
                  % (FOLDER, public_id, ts, API_SECRET))
    sig = hashlib.sha1(sig_string.encode()).hexdigest()
    boundary = "----SquarefallBoundary4417"
    parts = []
    for k, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", FOLDER),
                 ("invalidate", "true"), ("overwrite", "true"),
                 ("public_id", public_id), ("signature", sig)]:
        parts.append(("--%s\r\n" % boundary).encode())
        parts.append(('Content-Disposition: form-data; name="%s"\r\n\r\n' % k).encode())
        parts.append(("%s\r\n" % v).encode())
    parts.append(("--%s\r\n" % boundary).encode())
    parts.append(('Content-Disposition: form-data; name="file"; filename="%s.png"\r\n'
                  % public_id).encode())
    parts.append(b"Content-Type: image/png\r\n\r\n")
    parts.append(image_bytes)
    parts.append(b"\r\n")
    parts.append(("--%s--\r\n" % boundary).encode())
    req = urllib.request.Request(
        "https://api.cloudinary.com/v1_1/%s/image/upload" % CLOUD_NAME,
        data=b"".join(parts), method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=%s" % boundary)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                res = json.loads(resp.read())
            url = res.get("secure_url", res.get("url", ""))
            return url.replace("/upload/v%s/" % res["version"], "/upload/")
        except urllib.error.HTTPError:
            if attempt == 2:
                raise
            time.sleep(3)


# -------------------------------------------------------------- modes ----
def mode_check(limit=None):
    """Re-render the live cards and report how far each one drifts."""
    deck = json.load(open(DECK_JSON))
    live = [c for c in deck["cards"]
            if c.get("type") == "word" and int(c["base"].split("_")[1]) <= 60]
    if limit:
        live = live[:limit]
    worst = []
    for i, c in enumerate(live, 1):
        try:
            with urllib.request.urlopen(c["image"], timeout=60) as r:
                ref = Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception as e:                       # noqa: BLE001
            print("  %s: fetch failed (%s)" % (c["name"], e))
            continue
        mine = draw_card(dict((s, c[s]) for s in SIDES))
        diff = sum(1 for a, b in zip(ref.getdata(), mine.getdata())
                   if abs(a[0] - b[0]) > 24 or abs(a[1] - b[1]) > 24 or abs(a[2] - b[2]) > 24)
        pct = 100.0 * diff / (SIZE * SIZE)
        worst.append((pct, c["name"]))
        if i % 40 == 0:
            print("  ... %d/%d" % (i, len(live)))
    worst.sort(reverse=True)
    print("\nmismatched pixels vs live art, %d cards" % len(worst))
    print("  mean %.3f%%   median %.3f%%   worst %.3f%% (%s)"
          % (sum(w for w, _ in worst) / len(worst),
             worst[len(worst) // 2][0], worst[0][0], worst[0][1]))
    for pct, name in worst[:10]:
        print("    %-16s %.3f%%" % (name, pct))


def mode_render(records, force):
    os.makedirs(OUT_DIR, exist_ok=True)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S") if force else None
    for i, c in enumerate(records, 1):
        im = draw_card(dict((s, c[s]) for s in SIDES))
        open(os.path.join(OUT_DIR, c["name"] + ".png"), "wb").write(png_bytes(im, stamp))
        if i % 100 == 0:
            print("  rendered %d/%d" % (i, len(records)))
    print("rendered %d cards into %s" % (len(records), OUT_DIR))


def mode_upload(records):
    for i, c in enumerate(records, 1):
        path = os.path.join(OUT_DIR, c["name"] + ".png")
        url = upload(open(path, "rb").read(), c["name"])
        if url != c["image"]:
            print("  WARNING %s -> %s (expected %s)" % (c["name"], url, c["image"]))
        if i % 50 == 0 or i == len(records):
            print("  uploaded %d/%d" % (i, len(records)))


def mode_deck(records, start_n):
    """Replace the cards from start_n upwards with `records`, leaving the
    earlier batches untouched. Rewriting rather than appending keeps this
    re-runnable after a word in the batch changes."""
    deck = json.load(open(DECK_JSON))

    def batch_of(card):
        return int(card["base"].split("_")[1]) if card.get("type") == "word" else 0

    keep = [c for c in deck["cards"] if c.get("type") == "word" and batch_of(c) < start_n]
    rest = [c for c in deck["cards"] if c.get("type") != "word"]
    dropped = len(deck["cards"]) - len(keep) - len(rest)
    # Word cards stay in name order ahead of the controls and the blank.
    deck["cards"] = sorted(keep + records, key=lambda c: c["name"]) + rest

    kept_names = set(c["name"] for c in keep)
    for s, want in (("all", lambda c: True), ("r0", lambda c: c["rotation"] == 0)):
        deck["sets"][s] = dict((n, 1) for n in deck["sets"][s] if n in kept_names)
        for c in records:
            if want(c):
                deck["sets"][s][c["name"]] = 1
    print("replaced %d cards from %s upwards with %d"
          % (dropped, "card_%03d" % start_n, len(records)))
    json.dump(deck, open(DECK_JSON, "w"), indent=2)
    open(DECK_JSON, "a").write("\n")
    print("deck now holds %d cards; sets all=%d r0=%d"
          % (len(deck["cards"]), len(deck["sets"]["all"]), len(deck["sets"]["r0"])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="diff re-rendered live cards against Cloudinary")
    ap.add_argument("--check-limit", type=int, default=None)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--deck", action="store_true")
    ap.add_argument("--force", action="store_true", help="stamp PNGs so their bytes differ")
    ap.add_argument("--start", type=int, default=61, help="first card number for the batch")
    ap.add_argument("--only", default=None,
                    help="comma-separated card numbers; limits --render/--upload to those "
                         "(--deck always rewrites the whole batch, so the file stays consistent)")
    a = ap.parse_args()

    if a.check:
        mode_check(a.check_limit)
        return

    records = card_records(read_batch(), a.start)
    print("batch: %d base cards -> %d images (%s .. %s)"
          % (len(records) // 4, len(records), records[0]["name"], records[-1]["name"]))
    art = records
    if a.only:
        want = set("card_%03d" % int(n) for n in a.only.split(","))
        art = [c for c in records if c["base"] in want]
        print("  limited to %d cards -> %d images" % (len(want), len(art)))
    if a.render:
        mode_render(art, a.force)
    if a.upload:
        mode_upload(art)
    if a.deck:
        mode_deck(records, a.start)
    if not (a.render or a.upload or a.deck):
        ap.print_help()


if __name__ == "__main__":
    main()
