#!/usr/bin/env python3
"""Lucky Letters' own deck: `lucky_letters_cards` - the SPIN / VOWEL / SOLVE action cards.

Since the keyboard (Ankit 2026-10-21) the letters are picked on a createKeyboard, so the deck is just the three
action cards (set "actions"); it replaced `lucky_letters_actions` (actions + spare_letters) plus is_it_a_word's
green_letters, which prod still uses until this version is promoted (game_jsons/lucky_letters_actions_cards.json
is that old deck, kept as it is).

The images are drawn by gen_lucky_letters_assets.py (aliases hand_spin / hand_vowel / hand_solve) and read back from
lucky_letters_assets.json. Card names stay act_spin / act_vowel / act_solve - the game reads the played card's name.
Every card has enlargeOnHover: true (Ankit 2026-10-02).

  python3 scripts/lucky_letters/gen_lucky_letters_deck.py            # write game_jsons/lucky_letters_cards.json
  python3 scripts/lucky_letters/gen_lucky_letters_deck.py --push     # ...and create / update it on STAGING

Pushing PATCHes the existing deck (looked up by script.name) and only POSTs when there is none. Production gets the
deck through the admin "prod" button (deck first, then the setup).
"""
import argparse
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "game_jsons", "lucky_letters_cards.json")
ASSETS_JSON = os.path.join(HERE, "lucky_letters_assets.json")
HOST = "https://ptr.ludio.gg"
NAME = "lucky_letters_cards"

CARDS = [   # (card name, label, asset alias)
    ("act_spin", "Spin the wheel", "hand_spin"),
    ("act_vowel", "Buy a vowel", "hand_vowel"),
    ("act_solve", "Solve the puzzle", "hand_solve"),
]


def build():
    assets = json.load(open(ASSETS_JSON))
    # rank = hand order (the game deals sorted by rank): SPIN, VOWEL, SOLVE
    cards = [{"name": n, "label": label, "image": assets[alias]["url"], "type": "action", "rank": i,
              "enlargeOnHover": True}
             for i, (n, label, alias) in enumerate(CARDS, 1)]
    return {"name": NAME, "cards": cards, "sets": {"actions": {n: 1 for n, _, _ in CARDS}}}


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
        print("PATCH", st, mine[0]["id"])
    else:
        st, res = call("POST", "/api/deck", {"script": script})
        print("POST", st, (res or {}).get("id"))
    st, decks = call("GET", "/api/deck")
    mine = [d for d in decks if (d.get("script") or {}).get("name") == NAME]
    print("read-back:", [(d["id"], d["script"] == script) for d in mine])


if __name__ == "__main__":
    main()
