#!/usr/bin/env python3
"""Generate and upload Oxygen's dice-roll animations (Lottie JSON), one per pair of dice faces.

Oxygen rolls two dice with faces 1-3, so there are six unordered results: 11 12 13 22 23 33. The roll
plays this animation on the roller's camera instead of a notification (Ankit 2026-10-05). No free Lottie
lands on a chosen face, so these are drawn here: two flat dice tumble in from either side, flicker
through faces, bounce and settle on the rolled pair, then pop.

Uploaded as Cloudinary raw files animations/oxygen/dice_<a><b>.json (signed, invalidate=true), each
checked to parse with layers/fr. The game picks the alias dice_<min><max>.

  /usr/bin/python3 scripts/oxygen/gen_oxygen_dice.py           # build + upload
  /usr/bin/python3 scripts/oxygen/gen_oxygen_dice.py --local   # write out/dice_*.json only
"""
import argparse
import hashlib
import json
import os
import random
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
CLOUD = "liars-club"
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
FOLDER = "animations/oxygen"

W, H, FR, OP = 500, 300, 30, 48
DIE = 120                      # die edge, px
PIP = 24                       # pip diameter
OFF = 32                       # pip offset from the centre
BODY = [0.97, 0.98, 1.0, 1]
EDGE = [0.03, 0.07, 0.14, 1]
PIPC = [0.04, 0.11, 0.23, 1]
SHADOW = [0.31, 0.82, 0.88, 1]
PIPS = {
    1: [(0, 0)],
    2: [(-1, -1), (1, 1)],
    3: [(-1, -1), (0, 0), (1, 1)],
    4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
    5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
    6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)],
}
PAIRS = [(1, 1), (1, 2), (1, 3), (2, 2), (2, 3), (3, 3)]
FLICK = 3                      # frames per face while tumbling
SETTLE = 21                    # frame the die lands on its final face
EASE = {"i": {"x": [0.4], "y": [1]}, "o": {"x": [0.6], "y": [0]}}


def static(v):
    return {"a": 0, "k": v}


def anim(keys):
    """keys: [(frame, value)], eased; the last key carries no easing."""
    out = []
    for n, (t, v) in enumerate(keys):
        k = {"t": t, "s": v if isinstance(v, list) else [v]}
        if n < len(keys) - 1:
            k.update(EASE)
        out.append(k)
    return {"a": 1, "k": out}


def hold(keys):
    return {"a": 1, "k": [{"t": t, "s": [v], "h": 1} for t, v in keys]}


def tr():
    return {"ty": "tr", "p": static([0, 0]), "a": static([0, 0]), "s": static([100, 100]),
            "r": static(0), "o": static(100)}


def layer(ind, name, shapes, ks, parent=None):
    lay = {"ddd": 0, "ind": ind, "ty": 4, "nm": name, "sr": 1, "ks": ks, "ao": 0,
           "shapes": shapes, "ip": 0, "op": OP, "st": 0, "bm": 0}
    if parent is not None:
        lay["parent"] = parent
    return lay


def ks(p=None, r=None, s=None, o=None):
    return {"o": o or static(100), "r": r or static(0), "p": p or static([0, 0, 0]),
            "a": static([0, 0, 0]), "s": s or static([100, 100, 100])}


def die_layers(ind0, final, start_x, end_x, seed):
    rnd = random.Random(seed)
    seq = []
    while len(seq) < SETTLE // FLICK:
        f = rnd.randint(1, 3)          # Oxygen dice only have faces 1-3
        if not seq or seq[-1] != f:
            seq.append(f)
    seq[-1] = final
    y = 165
    spin = 540 if start_x < end_x else -540
    body = layer(ind0, "die", [{
        "ty": "gr", "nm": "body", "it": [
            {"ty": "rc", "d": 1, "s": static([DIE, DIE]), "p": static([0, 0]), "r": static(24)},
            {"ty": "st", "c": static(EDGE), "o": static(100), "w": static(7), "lc": 2, "lj": 2},
            {"ty": "fl", "c": static(BODY), "o": static(100), "r": 1},
            tr()]}],
        ks(p=anim([(0, [start_x, y - 60, 0]), (10, [(start_x + end_x) / 2, y - 10, 0]), (15, [end_x - (end_x - start_x) * 0.04, y - 34, 0]),
                   (SETTLE, [end_x, y, 0])]),
           r=anim([(0, spin), (SETTLE, 0)]),
           s=anim([(0, [70, 70, 100]), (SETTLE, [100, 100, 100]), (SETTLE + 4, [114, 114, 100]), (SETTLE + 9, [100, 100, 100])])))
    shadow = layer(ind0 + 1, "shadow", [{
        "ty": "gr", "nm": "shadow", "it": [
            {"ty": "el", "d": 1, "s": static([DIE * 0.9, 18]), "p": static([0, 0])},
            {"ty": "fl", "c": static(SHADOW), "o": static(45), "r": 1},
            tr()]}],
        ks(p=anim([(0, [start_x, y + 78, 0]), (SETTLE, [end_x, y + 78, 0])]),
           o=anim([(0, 0), (SETTLE, 100)])))
    pips = []
    for n, face in enumerate(seq):
        t0 = n * FLICK
        last = n == len(seq) - 1
        keys = [(0, 0)] if t0 > 0 else []
        keys.append((t0, 100))
        if not last:
            keys.append((t0 + FLICK, 0))
        items = [{"ty": "el", "d": 1, "s": static([PIP, PIP]), "p": static([dx * OFF, dy * OFF])} for dx, dy in PIPS[face]]
        items += [{"ty": "fl", "c": static(PIPC), "o": static(100), "r": 1}, tr()]
        pips.append(layer(ind0 + 2 + n, "face%d_%d" % (face, n), [{"ty": "gr", "nm": "pips", "it": items}],
                          ks(o=hold(keys)), parent=ind0))
    # pips draw above the body: lottie draws the FIRST layer on top
    return pips + [body, shadow]


def build(a, b):
    layers = die_layers(1, a, -90, 165, seed=a * 10 + b) + die_layers(40, b, W + 90, 335, seed=b * 10 + a + 99)
    return {"v": "5.7.4", "fr": FR, "ip": 0, "op": OP, "w": W, "h": H, "nm": "dice_%d%d" % (a, b),
            "ddd": 0, "assets": [], "layers": layers}


def upload_raw(path, public_id):
    ts = str(int(time.time()))
    sig = hashlib.sha1(("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
                        % (FOLDER, public_id, ts, API_SECRET)).encode()).hexdigest()
    b = "----OxygenDiceBoundary"
    parts = []
    for n, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", FOLDER), ("public_id", public_id),
                 ("overwrite", "true"), ("invalidate", "true"), ("signature", sig)]:
        parts += [("--%s\r\n" % b).encode(), ('Content-Disposition: form-data; name="%s"\r\n\r\n' % n).encode(),
                  ("%s\r\n" % v).encode()]
    parts += [("--%s\r\n" % b).encode(),
              ('Content-Disposition: form-data; name="file"; filename="%s"\r\n' % public_id).encode(),
              b"Content-Type: application/json\r\n\r\n", open(path, "rb").read(), b"\r\n", ("--%s--\r\n" % b).encode()]
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/raw/upload" % CLOUD, data=b"".join(parts),
                                 method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + b)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    for a, b in PAIRS:
        alias = "dice_%d%d" % (a, b)
        path = os.path.join(OUT_DIR, alias + ".json")
        json.dump(build(a, b), open(path, "w"), separators=(",", ":"))
        if args.local:
            print("wrote", path)
            continue
        res = upload_raw(path, alias + ".json")
        url = "https://res.cloudinary.com/%s/raw/upload/%s/%s.json" % (CLOUD, FOLDER, alias)
        live = json.loads(urllib.request.urlopen(urllib.request.Request(res["secure_url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
        ok = bool(live.get("layers")) and live.get("fr") == FR
        print("%-8s %s  (origin parses: %s)" % (alias, url, ok))


if __name__ == "__main__":
    main()
