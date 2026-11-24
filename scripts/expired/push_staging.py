#!/usr/bin/env python3
"""Push Expired to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/expired/push_staging.py            # deck + raw + describe
  python3 scripts/expired/push_staging.py --verify   # read-back diff only

Never points at try.ludio.gg. The deck is created with POST only if no deck
with script.name == "expired_cards" exists; otherwise it is PATCHed.
"""
import json
import os
import sys
import urllib.request

HOST = "https://ptr.ludio.gg"
SETUP_ID = "c94d909c-29a8-443b-8fa9-14eed5900550"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GAME = os.path.join(REPO, "game_jsons", "expired.json")
CARDS = os.path.join(REPO, "game_jsons", "expired_cards.json")
DESCRIBE = os.path.join(REPO, "game_jsons", "expired_describe.json")


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = r.read()
        return r.status, (json.loads(txt) if txt else None)


def find_deck(name):
    _, decks = call("GET", "/api/deck")
    rows = [d for d in decks if (d.get("script") or {}).get("name") == name]
    return rows


def push_deck():
    script = json.load(open(CARDS))
    rows = find_deck(script["name"])
    if len(rows) > 1:
        print("WARNING: multiple decks named", script["name"], [r["id"] for r in rows])
    if rows:
        deck_id = rows[0]["id"]
        st, _ = call("PATCH", f"/api/deck/{deck_id}", {"script": script})
        print("deck PATCH", deck_id, st)
    else:
        st, res = call("POST", "/api/deck", {"script": script})
        deck_id = res["id"]
        print("deck POST", deck_id, st)
    rows = find_deck(script["name"])
    live = rows[0]["script"]
    print("deck read-back matches:", live == script, "| rows:", len(rows), "| id:", rows[0]["id"])
    return rows[0]["id"]


def push_setup():
    game = json.load(open(GAME))
    st, _ = call("PATCH", f"/api/setup/{SETUP_ID}", {"raw": game})
    print("setup raw PATCH", st)
    desc = json.load(open(DESCRIBE))
    body = {k: desc[k] for k in ("name", "banner", "description", "rules", "tags", "url")}
    st, _ = call("PATCH", f"/api/setup/{SETUP_ID}", body)
    print("setup describe PATCH", st)


def verify():
    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))
    _, live = call("GET", f"/api/setup/{SETUP_ID}")
    print("raw matches local:", live["raw"] == game)
    for k in ("name", "banner", "description", "rules", "tags", "url"):
        print(f"  {k} matches:", live.get(k) == desc[k])
    print("  type:", live.get("type"), "| settings:", live.get("settings"))
    if live["raw"] != game:
        # locate the first difference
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
        print("  first diff:", diff(game, live["raw"]))


if __name__ == "__main__":
    if "--verify" not in sys.argv:
        push_deck()
        push_setup()
    verify()
