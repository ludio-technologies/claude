#!/usr/bin/env python3
"""Generate and upload Lunch Thief's dice-roll animation (Lottie JSON).

Reuses Oxygen's drawn die (scripts/oxygen/gen_oxygen_dice.py) with faces 1-6. Every player rolls at once
and animateBox plays on cameras that EVERYONE can see, so the die must not land on a face — that would
announce each player's hour. It tumbles in, flickers through faces, pops, and fades out; the rolled hour
is told privately in a notification.

Uploaded as the Cloudinary raw file animations/lunch_thief/dice_roll.json (signed, invalidate=true).

  /usr/bin/python3 scripts/lunch_thief/gen_lunch_thief_dice.py           # build + upload
  /usr/bin/python3 scripts/lunch_thief/gen_lunch_thief_dice.py --local   # write out/dice_roll.json only
"""
import argparse
import json
import os
import random
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "oxygen"))
import gen_oxygen_dice as ox  # noqa: E402

ox.FOLDER = "animations/lunch_thief"
OUT_DIR = os.path.join(HERE, "out")
OP = 54                       # frames at 30 fps: tumble 0-21, spin on the spot to 40, fade out by 54
SPIN_END = 40


def die_layers(seed):
    rnd = random.Random(seed)
    seq = []
    while len(seq) < SPIN_END // ox.FLICK:
        f = rnd.randint(1, 6)
        if not seq or seq[-1] != f:
            seq.append(f)
    start_x, end_x, y = -90, ox.W / 2, 165
    fade = ox.anim([(0, 100), (SPIN_END, 100), (OP, 0)])
    body = ox.layer(1, "die", [{
        "ty": "gr", "nm": "body", "it": [
            {"ty": "rc", "d": 1, "s": ox.static([ox.DIE, ox.DIE]), "p": ox.static([0, 0]), "r": ox.static(24)},
            {"ty": "st", "c": ox.static(ox.EDGE), "o": ox.static(100), "w": ox.static(7), "lc": 2, "lj": 2},
            {"ty": "fl", "c": ox.static(ox.BODY), "o": ox.static(100), "r": 1},
            ox.tr()]}],
        ox.ks(p=ox.anim([(0, [start_x, y - 60, 0]), (10, [(start_x + end_x) / 2, y - 10, 0]),
                         (15, [end_x - (end_x - start_x) * 0.04, y - 34, 0]), (ox.SETTLE, [end_x, y, 0])]),
              r=ox.anim([(0, 540), (ox.SETTLE, 0), (SPIN_END, -360)]),
              s=ox.anim([(0, [70, 70, 100]), (ox.SETTLE, [100, 100, 100]), (SPIN_END, [118, 118, 100]),
                         (OP, [60, 60, 100])]),
              o=fade))
    shadow = ox.layer(2, "shadow", [{
        "ty": "gr", "nm": "shadow", "it": [
            {"ty": "el", "d": 1, "s": ox.static([ox.DIE * 0.9, 18]), "p": ox.static([0, 0])},
            {"ty": "fl", "c": ox.static(ox.SHADOW), "o": ox.static(45), "r": 1},
            ox.tr()]}],
        ox.ks(p=ox.anim([(0, [start_x, y + 78, 0]), (ox.SETTLE, [end_x, y + 78, 0])]),
              o=ox.anim([(0, 0), (ox.SETTLE, 100), (SPIN_END, 100), (OP, 0)])))
    pips = []
    for n, face in enumerate(seq):
        t0 = n * ox.FLICK
        last = n == len(seq) - 1
        keys = [(0, 0)] if t0 > 0 else []
        keys.append((t0, 100))
        keys.append((OP if last else t0 + ox.FLICK, 0))
        items = [{"ty": "el", "d": 1, "s": ox.static([ox.PIP, ox.PIP]), "p": ox.static([dx * ox.OFF, dy * ox.OFF])}
                 for dx, dy in ox.PIPS[face]]
        items += [{"ty": "fl", "c": ox.static(ox.PIPC), "o": ox.static(100), "r": 1}, ox.tr()]
        lay = ox.layer(3 + n, "face%d_%d" % (face, n), [{"ty": "gr", "nm": "pips", "it": items}],
                       ox.ks(o=ox.hold(keys)), parent=1)
        lay["op"] = OP
        pips.append(lay)
    for lay in (body, shadow):
        lay["op"] = OP
    # pips draw above the body: lottie draws the FIRST layer on top
    return pips + [body, shadow]


def build():
    return {"v": "5.7.4", "fr": ox.FR, "ip": 0, "op": OP, "w": ox.W, "h": ox.H, "nm": "dice_roll",
            "ddd": 0, "assets": [], "layers": die_layers(seed=7)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "dice_roll.json")
    json.dump(build(), open(path, "w"), separators=(",", ":"))
    if args.local:
        print("wrote", path)
        return
    res = ox.upload_raw(path, "dice_roll.json")
    live = json.loads(urllib.request.urlopen(urllib.request.Request(
        res["secure_url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
    ok = bool(live.get("layers")) and live.get("fr") == ox.FR
    print("https://res.cloudinary.com/%s/raw/upload/%s/dice_roll.json  (origin parses: %s)" % (ox.CLOUD, ox.FOLDER, ok))


if __name__ == "__main__":
    main()
