#!/usr/bin/env python3
"""Hot Streak's call cards as their own deck: `hot_streak_calls` (HIGHER / LOWER / FREEZE).

The images are drawn by gen_hot_streak_assets.py (aliases call_higher / call_lower /
call_freeze) and read back from hot_streak_assets.json. The game imports the deck with
createDeck (set "calls") and moves each card onto its pile on the board's third row.

  python3 scripts/hot_streak/gen_hot_streak_calls_deck.py            # write game_jsons/hot_streak_calls_cards.json
  python3 scripts/hot_streak/gen_hot_streak_calls_deck.py --push     # ...and create / update it on staging

Pushing PATCHes the existing deck (looked up by script.name) and only POSTs when there
is none - never a second copy.
"""
import argparse
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "game_jsons", "hot_streak_calls_cards.json")
ASSETS_JSON = os.path.join(HERE, "hot_streak_assets.json")
HOST = "https://ptr.ludio.gg"
NAME = "hot_streak_calls"

CARDS = [   # (card name, label, asset alias)
    ("higher", "Higher", "call_higher"),
    ("lower", "Lower", "call_lower"),
    ("freeze", "Freeze", "call_freeze"),
]


def build():
    assets = json.load(open(ASSETS_JSON))
    cards = [{"name": n, "label": label, "image": assets[alias]["url"], "type": "call"} for n, label, alias in CARDS]
    return {"name": NAME, "cards": cards, "sets": {"calls": {n: 1 for n, _, _ in CARDS}}}


def call(method, path, body=None):
    req = urllib.request.Request(HOST + path, method=method, headers={"User-Agent": "Mozilla/5.0",
                                                                       "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        return r.status, (json.loads(raw) if raw else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--push", action="store_true")
    args = ap.parse_args()
    script = build()
    json.dump(script, open(OUT, "w"), indent=1)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT))
    if not args.push:
        return
    st, decks = call("GET", "/api/deck")
    mine = [d for d in decks if (d.get("script") or {}).get("name") == NAME]
    if len(mine) > 1:
        sys.exit("more than one %s deck on staging: %s" % (NAME, [d["id"] for d in mine]))
    if mine:
        st, _ = call("PATCH", "/api/deck/" + mine[0]["id"], {"script": script})
        deck_id = mine[0]["id"]
        print("PATCH", st, deck_id)
    else:
        st, res = call("POST", "/api/deck", {"script": script})
        deck_id = (res or {}).get("id")
        print("POST", st, deck_id)
    st, live = call("GET", "/api/deck/" + NAME)
    print("read-back matches:", (live.get("script") or live) == script, "| id", live.get("id"))


if __name__ == "__main__":
    main()
