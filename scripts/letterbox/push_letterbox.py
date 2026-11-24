#!/usr/bin/env python3
"""Push Letterbox AND Betterbox to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/letterbox/push_letterbox.py            # deck + both setups (raw + describe), then verify
  python3 scripts/letterbox/push_letterbox.py --verify   # read-back diff only

Never points at try.ludio.gg. The grid is built at runtime from createCard tiles (cardImage URLs); the only
deck is the keyboard (letterbox_cards, POSTed once then PATCHed), shared by both games. Betterbox's setup was
made 2026-10-05 with the admin panel's Copy of Letterbox. Snapshots land in scripts/letterbox/staging_snapshots/.
"""
import json
import os
import sys
import time
import urllib.request

HOST = "https://ptr.ludio.gg"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GAMES = {   # name -> (staging setup id, game json, describe json)
    "letterbox": ("8bba4f80-214b-4bf6-8521-7a60cb81a53a",
                  os.path.join(REPO, "game_jsons", "letterbox.json"),
                  os.path.join(REPO, "game_jsons", "letterbox_describe.json")),
    "betterbox": ("2e32d534-b636-4ad1-9134-9991f1c8ee4b",
                  os.path.join(REPO, "game_jsons", "betterbox.json"),
                  os.path.join(REPO, "game_jsons", "betterbox_describe.json")),
}
CARDS = os.path.join(REPO, "game_jsons", "letterbox_cards.json")
SNAP = os.path.join(HERE, "staging_snapshots")
DESCRIBE_KEYS = ("name", "banner", "description", "rules", "tags", "url")


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = r.read()
        return r.status, (json.loads(txt) if txt else None)


def snapshot(name, setup_id, tag):
    os.makedirs(SNAP, exist_ok=True)
    _, live = call("GET", f"/api/setup/{setup_id}")
    p = os.path.join(SNAP, "%s_%s_%s.json" % (time.strftime("%Y%m%d_%H%M%S"), name, tag))
    json.dump(live, open(p, "w"), indent=1)
    print("snapshot", os.path.relpath(p, REPO), "| name:", live.get("name"), "| type:", live.get("type"))
    return live


def push_setup(setup_id, game_path, describe_path):
    st, _ = call("PATCH", f"/api/setup/{setup_id}", {"raw": json.load(open(game_path))})
    print("setup raw PATCH", st)
    desc = json.load(open(describe_path))
    st, _ = call("PATCH", f"/api/setup/{setup_id}", {k: desc[k] for k in DESCRIBE_KEYS})
    print("setup describe PATCH", st)


def verify(live, game_path, describe_path):
    game = json.load(open(game_path))
    desc = json.load(open(describe_path))
    ok = live["raw"] == game
    print("raw matches local:", ok)
    for k in DESCRIBE_KEYS:
        print(f"  {k} matches:", live.get(k) == desc[k])
    print("  type:", live.get("type"), "| id:", live.get("id"))
    return ok


def push_deck():
    """The keyboard deck: POST once if no deck carries the name, else PATCH that row."""
    script = json.load(open(CARDS))
    _, decks = call("GET", "/api/deck")
    rows = [d for d in decks if (d.get("script") or {}).get("name") == script["name"]]
    if len(rows) > 1:
        raise SystemExit("more than one %s deck on staging: %s" % (script["name"], [r["id"] for r in rows]))
    if rows:
        st, _ = call("PATCH", "/api/deck/%s" % rows[0]["id"], {"script": script})
        print("deck PATCH", rows[0]["id"], st)
    else:
        st, made = call("POST", "/api/deck", {"script": script})
        print("deck POST", st, (made or {}).get("id"))
    _, decks = call("GET", "/api/deck")
    rows = [d for d in decks if (d.get("script") or {}).get("name") == script["name"]]
    print("deck read-back matches:", [r["script"] == script for r in rows], "| ids:", [r["id"] for r in rows])


if __name__ == "__main__":
    extra = [a for a in sys.argv[1:] if a != "--verify"]
    if extra:
        raise SystemExit("unknown argument(s) %s - usage: push_letterbox.py [--verify]" % extra)
    if "--verify" not in sys.argv:
        push_deck()
    for name, (setup_id, game_path, describe_path) in GAMES.items():
        print("==", name)
        if "--verify" not in sys.argv:
            snapshot(name, setup_id, "before")
            push_setup(setup_id, game_path, describe_path)
        verify(snapshot(name, setup_id, "after"), game_path, describe_path)
