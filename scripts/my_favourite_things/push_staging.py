#!/usr/bin/env python3
"""Push My Favourite Things to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/my_favourite_things/push_staging.py            # snapshot + raw + describe + verify
  python3 scripts/my_favourite_things/push_staging.py --verify   # read-back diff only

Never points at try.ludio.gg. The game has no imported deck (all cards are
runtime createCard text cards), so there is no deck POST/PATCH step.
"""
import json
import os
import sys
import urllib.request

HOST = "https://ptr.ludio.gg"
SETUP_ID = "b55c3161-bd83-4a91-9859-955a5bc9edb7"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GAME = os.path.join(REPO, "game_jsons", "my_favourite_things.json")
DESCRIBE = os.path.join(REPO, "game_jsons", "my_favourite_things_describe.json")
SNAP_DIR = os.path.join(HERE, "staging_snapshots")
DESCRIBE_KEYS = ("name", "banner", "description", "rules", "tags", "url")


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = r.read()
        return r.status, (json.loads(txt) if txt else None)


def snapshot(tag):
    os.makedirs(SNAP_DIR, exist_ok=True)
    _, live = call("GET", f"/api/setup/{SETUP_ID}")
    path = os.path.join(SNAP_DIR, f"{tag}.json")
    json.dump(live, open(path, "w"), indent=1)
    print(f"snapshot {tag}: name={live.get('name')!r} type={live.get('type')} -> {path}")
    return live


def push_setup():
    game = json.load(open(GAME))
    st, _ = call("PATCH", f"/api/setup/{SETUP_ID}", {"raw": game})
    print("setup raw PATCH", st)
    desc = json.load(open(DESCRIBE))
    body = {k: desc[k] for k in DESCRIBE_KEYS}
    st, _ = call("PATCH", f"/api/setup/{SETUP_ID}", body)
    print("setup describe PATCH", st)


def first_diff(a, b, path=""):
    if type(a) != type(b):
        return f"{path}: type {type(a).__name__} vs {type(b).__name__}"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}.{k}: missing on one side"
            r = first_diff(a[k], b[k], f"{path}.{k}")
            if r:
                return r
    elif isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: len {len(a)} vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            r = first_diff(x, y, f"{path}[{i}]")
            if r:
                return r
    elif a != b:
        return f"{path}: {a!r} vs {b!r}"
    return None


def verify():
    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))
    live = snapshot("after")
    ok = live["raw"] == game
    print("raw matches local:", ok)
    if not ok:
        print("  first diff:", first_diff(game, live["raw"]))
    for k in DESCRIBE_KEYS:
        print(f"  {k} matches:", live.get(k) == desc[k])
    print("  type:", live.get("type"), "| settings:", live.get("settings"), "| id:", live.get("id"))


if __name__ == "__main__":
    if "--verify" not in sys.argv:
        snapshot("before")
        push_setup()
    verify()
