#!/usr/bin/env python3
"""Push Crowd Pleaser to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/crowd_pleaser/push_crowd_pleaser.py            # raw + describe fields, then verify
  python3 scripts/crowd_pleaser/push_crowd_pleaser.py --verify   # read-back diff only

Never points at try.ludio.gg. Crowd Pleaser has no deck: the board is built at
runtime from createCard text cards, so there is nothing to POST/PATCH under
/api/deck. Snapshots of the setup before and after land in
scripts/crowd_pleaser/staging_snapshots/.
"""
import json
import os
import sys
import time
import urllib.request

HOST = "https://ptr.ludio.gg"
SETUP_ID = "86bb0903-13b8-433b-bb1b-7cd830ed6a6d"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GAME = os.path.join(REPO, "game_jsons", "crowd_pleaser.json")
DESCRIBE = os.path.join(REPO, "game_jsons", "crowd_pleaser_describe.json")
SNAP = os.path.join(HERE, "staging_snapshots")
DESCRIBE_KEYS = ("name", "banner", "description", "rules", "tags", "url")


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        txt = r.read()
        return r.status, (json.loads(txt) if txt else None)


def snapshot(tag):
    os.makedirs(SNAP, exist_ok=True)
    _, live = call("GET", f"/api/setup/{SETUP_ID}")
    p = os.path.join(SNAP, "%s_%s.json" % (time.strftime("%Y%m%d_%H%M%S"), tag))
    json.dump(live, open(p, "w"), indent=1)
    print("snapshot", os.path.relpath(p, REPO), "| name:", live.get("name"), "| type:", live.get("type"))
    return live


def push_setup():
    game = json.load(open(GAME))
    st, _ = call("PATCH", f"/api/setup/{SETUP_ID}", {"raw": game})
    print("setup raw PATCH", st)
    desc = json.load(open(DESCRIBE))
    body = {k: desc[k] for k in DESCRIBE_KEYS}
    st, _ = call("PATCH", f"/api/setup/{SETUP_ID}", body)
    print("setup describe PATCH", st)


def diff(a, b, path=""):
    if type(a) != type(b):
        return f"{path}: type {type(a).__name__} vs {type(b).__name__}"
    if isinstance(a, dict):
        for k in set(a) | set(b):
            if k not in a or k not in b:
                return f"{path}.{k}: missing on one side"
            r = diff(a[k], b[k], f"{path}.{k}")
            if r:
                return r
    elif isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: len {len(a)} vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            r = diff(x, y, f"{path}[{i}]")
            if r:
                return r
    elif a != b:
        return f"{path}: {a!r} vs {b!r}"
    return None


def verify(live):
    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))
    ok = live["raw"] == game
    print("raw matches local:", ok)
    if not ok:
        print("  first diff:", diff(game, live["raw"]))
    for k in DESCRIBE_KEYS:
        print(f"  {k} matches:", live.get(k) == desc[k])
    print("  type:", live.get("type"), "| settings:", live.get("settings"), "| id:", live.get("id"))
    return ok


if __name__ == "__main__":
    if "--verify" not in sys.argv:
        snapshot("before")
        push_setup()
    live = snapshot("after")
    verify(live)
