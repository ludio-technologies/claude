#!/usr/bin/env python3
"""Push game_jsons/markup_cards.json to the Markup deck on one host.

The deck carries the same id on both hosts but the stores are separate, so each
host needs its own push and its own read-back.

    python3 scripts/markup/deploy_deck.py            # staging (ptr)
    python3 scripts/markup/deploy_deck.py --prod     # production (try)

PATCH, never POST: POST creates a second row with the same script.name and the
engine then resolves createDeck by picking one of them, silently ignoring the
new cards.
"""
import argparse
import json
import os
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DECK_JSON = os.path.join(REPO, "game_jsons", "markup_cards.json")
HOSTS = {"staging": "https://ptr.ludio.gg", "prod": "https://try.ludio.gg"}


def get_deck(host):
    rows = json.load(urllib.request.urlopen(host + "/api/deck", timeout=300))
    rows = rows if isinstance(rows, list) else rows.get("data", rows)
    hits = [r for r in rows if (r.get("script") or {}).get("name") == "markup"]
    if len(hits) != 1:
        raise SystemExit("expected exactly one 'markup' deck on %s, found %d" % (host, len(hits)))
    return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prod", action="store_true")
    a = ap.parse_args()
    host = HOSTS["prod" if a.prod else "staging"]

    script = json.load(open(DECK_JSON))
    before = get_deck(host)
    chickens = sum(1 for c in before["script"]["cards"]
                   if "pecking_order" in c.get("image", ""))
    print("%s: deck %s holds %d cards, %d still on pecking_order art"
          % (host, before["id"], len(before["script"]["cards"]), chickens))

    req = urllib.request.Request(host + "/api/deck/" + before["id"],
                                 data=json.dumps({"script": script}).encode(),
                                 method="PATCH")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=300) as r:
        print("  PATCH ->", r.status)

    after = get_deck(host)["script"]
    ok = after == script
    left = sum(1 for c in after["cards"] if "pecking_order" in c.get("image", ""))
    print("  read-back: %d cards, %d on pecking_order art — %s"
          % (len(after["cards"]), left,
             "matches the local file" if ok else "DOES NOT MATCH the local file"))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
