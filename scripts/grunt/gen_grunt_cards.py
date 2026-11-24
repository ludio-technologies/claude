#!/usr/bin/env python3
"""Draw Grunt! word cards in the current style, upload them, and extend the deck.

Grunt! cards come in two eras. The first 150 of each type were set in Papyrus on
a card whose border dots were randomised per card; everything from 151 on uses
Marker Felt Wide on one shared background. This script draws the second style,
which is now the only style: `--remake` re-renders the Papyrus-era cards so the
whole deck matches.

The background is a fixed template (`template_easy.png` / `template_hard.png`).
It was recovered from the live art by taking the per-pixel *lightest* sample
across all 300 new-style cards — the word is always darker than the paper, and
the badge and border dots are identical on every card, so they survive while the
words cancel out. Keep those PNGs: they are the art, not a cache.

    python3 scripts/grunt/gen_grunt_cards.py --check
        Re-render the 300 cards that already use this style and diff each
        against Cloudinary. This is the regression gate for the renderer.

    python3 scripts/grunt/gen_grunt_cards.py --plan
        Print what the batch would contain without drawing anything.

    python3 scripts/grunt/gen_grunt_cards.py --remake --render --upload
        Redraw easy_001-150 / hard_001-150 over their existing public ids.

    python3 scripts/grunt/gen_grunt_cards.py --new --render --upload --deck
        Draw the new words, push the art, and extend game_jsons/grunt_cards.json.

Deck push is separate: scripts/grunt/deploy_deck.py.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
WORDS_CSV = os.path.join(HERE, "words_batch2.csv")
DECK_JSON = os.path.join(REPO, "game_jsons", "grunt_cards.json")
OUT_DIR = "/tmp/grunt_cards"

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
FOLDER = "images/grunt/cards"
BASE_URL = "https://res.cloudinary.com/%s/image/upload/%s/" % (CLOUD_NAME, FOLDER)

# The last card number of each type that predates the current style.
OLD_STYLE_LAST = 150
# The style was introduced at 151 and runs to 300; those are the reference cards.
STYLE_FIRST, STYLE_LAST = 151, 300

SIZE = (1100, 1500)
FONT_PATH = "/System/Library/Fonts/MarkerFelt.ttc"
FONT_INDEX = 1                      # Marker Felt Wide
INK = (60, 35, 15)

# Recovered by fitting to the live art; see --check.
MAXSIZE = 208
MAXWIDTH = 881
CX, CY = 550, 705
GAP_FACTOR = 1.1557                 # line spacing as a multiple of the font size

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT_PATH, size, index=FONT_INDEX)
    return _fonts[size]


_probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
_templates = {}


def template(kind):
    if kind not in _templates:
        _templates[kind] = Image.open(os.path.join(HERE, "template_%s.png" % kind)).convert("RGB")
    return _templates[kind]


def split_lines(label):
    """One word stays on one line; anything longer breaks into two lines as
    evenly as the character counts allow, ties going to the earlier break."""
    words = label.split()
    if len(words) == 1:
        return [label]
    best, best_k = None, 1
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        d = abs(len(a) - len(b))
        if best is None or d < best:
            best, best_k = d, k
    return [" ".join(words[:best_k]), " ".join(words[best_k:])]


def fit_size(lines):
    for size in range(MAXSIZE, 39, -1):
        f = font(size)
        if all(_probe.textbbox((0, 0), t, font=f, anchor="mm")[2]
               - _probe.textbbox((0, 0), t, font=f, anchor="mm")[0] <= MAXWIDTH
               for t in lines):
            return size
    return 40


def draw_card(kind, label):
    im = template(kind).copy()
    d = ImageDraw.Draw(im)
    lines = split_lines(label.upper())
    size = fit_size(lines)
    gap = GAP_FACTOR * size
    ys = [CY] if len(lines) == 1 else [CY - gap / 2.0, CY + gap / 2.0]
    for t, y in zip(lines, ys):
        d.text((CX, y), t, font=font(size), fill=INK, anchor="mm")
    return im


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


# ---------------------------------------------------------------- words ----
def norm(s):
    return " ".join(s.split()).upper()


def read_sheet():
    ones, threes = [], []
    with open(WORDS_CSV, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            a, b = norm(r.get("1pt", "")), norm(r.get("3pt", ""))
            if a:
                ones.append(a)
            if b:
                threes.append(b)
    return ones, threes


def deck_labels(deck):
    out = {}
    for c in deck["cards"]:
        out.setdefault(c["type"], set()).add(norm(c["label"]))
    return out


def plan_new(deck):
    """The sheet words that are not already somewhere in the deck.

    A word that appears in both sheet columns stays a 1pt card: the sheet is
    built as "1pt word -> 3pt phrase", so the bare word belongs on the easy
    side, and easy and hard are disjoint today.
    """
    ones, threes = read_sheet()
    have = set()
    for s in deck_labels(deck).values():
        have |= s

    new_easy, seen = [], set(have)
    for w in ones:
        if w not in seen:
            new_easy.append(w)
            seen.add(w)
    new_hard = []
    for w in threes:
        if w not in seen:
            new_hard.append(w)
            seen.add(w)
    return new_easy, new_hard


def next_number(deck, kind):
    nums = [int(c["name"].rsplit("_", 1)[1]) for c in deck["cards"]
            if c["name"].startswith(kind + "_") and not c["name"].startswith("li_")]
    return max(nums) + 1


def record(kind, n, label):
    name = "%s_%03d" % (kind, n)
    return {
        "name": name,
        "label": label,
        "image": BASE_URL + name + ".png",
        "type": kind,
        "weight": 1 if kind == "easy" else 3,
        "enlargeOnHover": True,
    }


# --------------------------------------------------------------- upload ----
def upload(image_bytes, public_id):
    ts = str(int(time.time()))
    sig = hashlib.sha1(
        ("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
         % (FOLDER, public_id, ts, API_SECRET)).encode()).hexdigest()
    boundary = "----GruntBoundary7731"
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
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                res = json.loads(resp.read())
            url = res.get("secure_url", res.get("url", ""))
            return url.replace("/upload/v%s/" % res["version"], "/upload/")
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(4)


# ---------------------------------------------------------------- modes ----
def mode_check(limit):
    deck = json.load(open(DECK_JSON))
    live = [c for c in deck["cards"]
            if c["type"] in ("easy", "hard") and not c["name"].startswith("li_")
            and STYLE_FIRST <= int(c["name"].rsplit("_", 1)[1]) <= STYLE_LAST]
    if limit:
        live = live[:limit]
    worst = []
    for i, c in enumerate(live, 1):
        try:
            with urllib.request.urlopen(c["image"], timeout=90) as r:
                ref = Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception as e:                                   # noqa: BLE001
            print("  %s: fetch failed (%s)" % (c["name"], e))
            continue
        mine = draw_card(c["type"], c["label"])
        diff = sum(1 for a, b in zip(ref.getdata(), mine.getdata())
                   if abs(a[0]-b[0]) > 24 or abs(a[1]-b[1]) > 24 or abs(a[2]-b[2]) > 24)
        worst.append((100.0 * diff / (SIZE[0] * SIZE[1]), c["name"], c["label"]))
        if i % 50 == 0:
            print("  ... %d/%d" % (i, len(live)))
    worst.sort(reverse=True)
    print("\nmismatched pixels vs live art, %d cards" % len(worst))
    print("  mean %.3f%%   median %.3f%%   worst %.3f%%"
          % (sum(w for w, _, _ in worst) / len(worst),
             worst[len(worst) // 2][0], worst[0][0]))
    for pct, name, label in worst[:12]:
        print("    %-12s %-24s %.3f%%" % (name, label, pct))


def _render_one(c):
    im = draw_card(c["type"], c["label"])
    open(os.path.join(OUT_DIR, c["name"] + ".png"), "wb").write(png_bytes(im))


def mode_render(records, only, workers=6):
    os.makedirs(OUT_DIR, exist_ok=True)
    todo = [c for c in records if not only or c["name"] in only]
    done = [0]
    def run(c):
        _render_one(c)
        done[0] += 1
        if done[0] % 200 == 0:
            print("  rendered %d/%d" % (done[0], len(todo)), flush=True)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(run, todo))
    print("rendered %d cards into %s" % (len(todo), OUT_DIR))


def _upload_one(c):
    path = os.path.join(OUT_DIR, c["name"] + ".png")
    url = upload(open(path, "rb").read(), c["name"])
    return c, url


def mode_upload(records, only, workers=8):
    todo = [c for c in records if not only or c["name"] in only]
    done, bad = [0], []
    def run(c):
        try:
            c, url = _upload_one(c)
        except Exception as e:                                   # noqa: BLE001
            bad.append((c["name"], str(e)))
            return
        if url != c["image"]:
            bad.append((c["name"], "url %s" % url))
        done[0] += 1
        if done[0] % 100 == 0:
            print("  uploaded %d/%d" % (done[0], len(todo)), flush=True)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(run, todo))
    print("uploaded %d/%d" % (done[0], len(todo)))
    if bad:
        print("  %d FAILED: %s" % (len(bad), bad[:10]))
    return bad


def mode_deck(new_records):
    deck = json.load(open(DECK_JSON))
    have = set(c["name"] for c in deck["cards"])
    add = [c for c in new_records if c["name"] not in have]
    if not add:
        print("deck already carries every new card")
        return
    deck["cards"].extend(add)
    for c in add:
        deck["sets"][c["type"]][c["name"]] = 1
    json.dump(deck, open(DECK_JSON, "w"), indent=2)
    open(DECK_JSON, "a").write("\n")
    print("deck now holds %d cards; sets %s"
          % (len(deck["cards"]), dict((k, len(v)) for k, v in deck["sets"].items())))


def build(deck, want_remake, want_new):
    remakes, news = [], []
    if want_remake:
        remakes = [c for c in deck["cards"]
                   if c["type"] in ("easy", "hard") and not c["name"].startswith("li_")
                   and int(c["name"].rsplit("_", 1)[1]) <= OLD_STYLE_LAST]
    if want_new:
        ne, nh = plan_new(deck)
        for kind, words in (("easy", ne), ("hard", nh)):
            start = next_number(deck, kind)
            news += [record(kind, start + i, w) for i, w in enumerate(words)]
    return remakes, news


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--check-limit", type=int, default=None)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--remake", action="store_true", help="the Papyrus-era cards")
    ap.add_argument("--new", action="store_true", help="the words from the sheet")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--deck", action="store_true")
    ap.add_argument("--only", default=None, help="comma-separated card names")
    a = ap.parse_args()

    if a.check:
        mode_check(a.check_limit)
        return

    deck = json.load(open(DECK_JSON))
    remakes, news = build(deck, a.remake, a.new)
    only = set(a.only.split(",")) if a.only else None

    if a.plan or not (a.render or a.upload or a.deck):
        print("remakes: %d  (%s)" % (len(remakes), ", ".join(c["name"] for c in remakes[:3])))
        for kind in ("easy", "hard"):
            k = [c for c in news if c["type"] == kind]
            if k:
                print("new %-5s %4d  %s .. %s  first=%r last=%r"
                      % (kind, len(k), k[0]["name"], k[-1]["name"], k[0]["label"], k[-1]["label"]))
        if not a.plan:
            ap.print_help()
        return

    records = remakes + news
    if a.render:
        mode_render(records, only)
    if a.upload:
        mode_upload(records, only)
    if a.deck:
        mode_deck(news)


if __name__ == "__main__":
    main()
