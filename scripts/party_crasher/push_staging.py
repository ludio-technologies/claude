#!/usr/bin/env python3
"""Push Party Crasher to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/party_crasher/push_staging.py            # raw + describe
  python3 scripts/party_crasher/push_staging.py --verify   # read-back diff only

Never points at try.ludio.gg. There is no deck: the 30-name grid is built from
createCustomDeck + createCard at runtime, so nothing is POSTed to /api/deck.
A GET snapshot of the setup is saved before the push under staging_snapshots/.
"""
import json
import os
import sys
import time
import urllib.request

HOST = "https://ptr.ludio.gg"
SETUP_ID = "ca05b40d-7bb7-4a1b-992e-04eb12bd0eef"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GAME = os.path.join(REPO, "game_jsons", "party_crasher.json")
DESCRIBE = os.path.join(REPO, "game_jsons", "party_crasher_describe.json")
SNAP_DIR = os.path.join(HERE, "staging_snapshots")
DESCRIBE_KEYS = ("name", "banner", "description", "rules", "tags", "url")


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = r.read()
        return r.status, (json.loads(txt) if txt else None)


def snapshot():
    os.makedirs(SNAP_DIR, exist_ok=True)
    _, live = call("GET", f"/api/setup/{SETUP_ID}")
    path = os.path.join(SNAP_DIR, f"setup_{int(time.time())}.json")
    json.dump(live, open(path, "w"), indent=1)
    print("snapshot:", path, "| name:", live.get("name"), "| type:", live.get("type"))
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
        for k in sorted(set(a) | set(b)):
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


def verify():
    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))
    _, live = call("GET", f"/api/setup/{SETUP_ID}")
    ok = live["raw"] == game
    print("raw matches local:", ok)
    if not ok:
        print("  first diff:", diff(game, live["raw"]))
    for k in DESCRIBE_KEYS:
        print(f"  {k} matches:", live.get(k) == desc[k])
    print("  type:", live.get("type"), "| settings:", live.get("settings"), "| id:", live.get("id"))
    decks = call("GET", "/api/deck")[1]
    rows = [d for d in decks if (d.get("script") or {}).get("name", "").startswith("party_crasher")]
    print("  party_crasher decks on staging:", [r["id"] for r in rows], "(expected none)")


if __name__ == "__main__":
    if "--verify" not in sys.argv:
        snapshot()
        push_setup()
    verify()
