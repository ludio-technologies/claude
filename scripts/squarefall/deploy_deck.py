#!/usr/bin/env python3
"""Push game_jsons/squarefall_cards.json to the Squarefall deck on one host.

The deck carries the same id on both hosts but the stores are separate, so a
push has to be made against each host you want updated, and read back there.

    python3 scripts/squarefall/deploy_deck.py                 # staging (ptr)
    python3 scripts/squarefall/deploy_deck.py --prod          # production (try)

PATCH, never POST: POST creates a second row with the same script.name and the
engine then resolves createDeck by picking one of them, silently ignoring the
new cards.
"""
import argparse
import json
import os
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DECK_JSON = os.path.join(REPO, "game_jsons", "squarefall_cards.json")
DECK_ID = "f10ad342-2056-4122-8593-5ee4fde96e4d"
HOSTS = {"staging": "https://ptr.ludio.gg", "prod": "https://try.ludio.gg"}


def get_deck(host):
    rows = json.load(urllib.request.urlopen(host + "/api/deck", timeout=180))
    rows = rows if isinstance(rows, list) else rows.get("data", rows)
    hits = [r for r in rows if (r.get("script") or {}).get("name") == "squarefall"]
    if len(hits) != 1:
        raise SystemExit("expected exactly one 'squarefall' deck on %s, found %d"
                         % (host, len(hits)))
    return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prod", action="store_true")
    a = ap.parse_args()
    host = HOSTS["prod" if a.prod else "staging"]

    script = json.load(open(DECK_JSON))
    before = get_deck(host)
    print("%s: deck %s currently holds %d cards"
          % (host, before["id"], len(before["script"]["cards"])))
    if before["id"] != DECK_ID:
        print("  note: deck id is %s, not the recorded %s" % (before["id"], DECK_ID))

    body = json.dumps({"script": script}).encode()
    req = urllib.request.Request(host + "/api/deck/" + before["id"], data=body,
                                 method="PATCH")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=300) as r:
        print("  PATCH ->", r.status)

    after = get_deck(host)["script"]
    ok = after == script
    print("  read-back holds %d cards, sets all=%d r0=%d — %s"
          % (len(after["cards"]), len(after["sets"]["all"]), len(after["sets"]["r0"]),
             "matches the local file" if ok else "DOES NOT MATCH the local file"))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
