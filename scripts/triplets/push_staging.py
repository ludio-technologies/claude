#!/usr/bin/env python3
"""Push Triplets to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/triplets/push_staging.py            # deck + raw + describe, then verify
  python3 scripts/triplets/push_staging.py --verify   # read-back diff only
  python3 scripts/triplets/push_staging.py --peek     # print what is live now (no writes)

Never points at try.ludio.gg. The deck is created with POST only if no deck
with script.name == "triplets_cards" exists; otherwise it is PATCHed.
"""
import json
import os
import sys
import urllib.request

HOST = "https://ptr.ludio.gg"
SETUP_ID = "efd92e17-4d40-411e-87f0-c670c8a5726f"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GAME = os.path.join(REPO, "game_jsons", "triplets.json")
CARDS = os.path.join(REPO, "game_jsons", "triplets_cards.json")
DESCRIBE = os.path.join(REPO, "game_jsons", "triplets_describe.json")
SNAP_DIR = os.path.join(HERE, "staging_snapshots")


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = r.read()
        return r.status, (json.loads(txt) if txt else None)


def find_deck(name):
    _, decks = call("GET", "/api/deck")
    return [d for d in decks if (d.get("script") or {}).get("name") == name]


def peek():
    _, live = call("GET", f"/api/setup/{SETUP_ID}")
    print("name:", live.get("name"), "| type:", live.get("type"), "| url:", live.get("url"))
    print("banner:", live.get("banner"))
    print("tags:", live.get("tags"))
    raw = live.get("raw") or {}
    print("raw keys:", list(raw.keys()) if isinstance(raw, dict) else type(raw))
    gio = raw.get("gameInitOptions", {}) if isinstance(raw, dict) else {}
    print("raw strings keys:", list((gio.get("strings") or {}).get("Default", {}).keys())[:6], "...")
    rows = find_deck("triplets_cards")
    print("triplets_cards decks on staging:", [(r["id"], len(r["script"].get("cards", []))) for r in rows])
    os.makedirs(SNAP_DIR, exist_ok=True)
    json.dump(live, open(os.path.join(SNAP_DIR, "before.json"), "w"), indent=1)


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
    print("deck read-back matches:", rows[0]["script"] == script, "| rows:", len(rows), "| id:", rows[0]["id"])
    return rows[0]["id"]


def push_setup():
    game = json.load(open(GAME))
    st, _ = call("PATCH", f"/api/setup/{SETUP_ID}", {"raw": game})
    print("setup raw PATCH", st)
    desc = json.load(open(DESCRIBE))
    body = {k: desc[k] for k in ("name", "banner", "description", "rules", "tags", "url")}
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


def verify():
    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))
    _, live = call("GET", f"/api/setup/{SETUP_ID}")
    os.makedirs(SNAP_DIR, exist_ok=True)
    json.dump(live, open(os.path.join(SNAP_DIR, "after.json"), "w"), indent=1)
    print("raw matches local:", live["raw"] == game)
    for k in ("name", "banner", "description", "rules", "tags", "url"):
        print(f"  {k} matches:", live.get(k) == desc[k])
    print("  type:", live.get("type"), "| settings:", live.get("settings"))
    if live["raw"] != game:
        print("  first diff:", diff(game, live["raw"]))
    rows = find_deck("triplets_cards")
    script = json.load(open(CARDS))
    print("deck rows:", [(r["id"]) for r in rows], "| script matches:", bool(rows) and rows[0]["script"] == script)


if __name__ == "__main__":
    if "--peek" in sys.argv:
        peek()
    elif "--verify" in sys.argv:
        verify()
    else:
        push_deck()
        push_setup()
        verify()
