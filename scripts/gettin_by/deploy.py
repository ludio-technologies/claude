#!/usr/bin/env python3
"""Push Gettin' By to STAGING (ptr.ludio.gg).

  python3 scripts/gettin_by/deploy.py deck            # create or update the deck
  python3 scripts/gettin_by/deploy.py setup <id>      # PATCH an existing setup's raw + describe

There is no API to CREATE a setup — copy one in the admin panel
(https://ptr.ludio.gg/admin/setups, Copy button) and pass the new id here.
Decks: POST creates, PATCH updates; never POST twice, the engine resolves a
duplicated script.name to whichever copy it finds first.
"""
import json
import os
import sys
import urllib.request

HOST = "https://ptr.ludio.gg"
HERE = os.path.dirname(os.path.abspath(__file__))
GJ = os.path.join(HERE, "..", "..", "game_jsons")
CARDS = json.load(open(os.path.join(GJ, "gettin_by_cards.json")))
GAME = json.load(open(os.path.join(GJ, "gettin_by.json")))
DESCRIBE = json.load(open(os.path.join(GJ, "gettin_by_describe.json")))


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
        return r.status, (json.loads(raw) if raw else None)


def deck():
    _, decks = call("GET", "/api/deck")
    existing = [d for d in decks if d["script"].get("name") == CARDS["name"]]
    if len(existing) > 1:
        raise SystemExit("more than one %r deck on staging — delete the extras first: %s"
                         % (CARDS["name"], [d["id"] for d in existing]))
    if existing:
        status, res = call("PATCH", "/api/deck/%s" % existing[0]["id"], {"script": CARDS})
        print("PATCH deck", existing[0]["id"], status)
    else:
        status, res = call("POST", "/api/deck", {"script": CARDS})
        print("POST deck", res.get("id") if isinstance(res, dict) else res, status)
    # read back
    _, decks = call("GET", "/api/deck")
    live = [d for d in decks if d["script"].get("name") == CARDS["name"]]
    assert len(live) == 1, live
    same = json.dumps(live[0]["script"], sort_keys=True) == json.dumps(CARDS, sort_keys=True)
    print("deck id %s  cards=%d  round-trip match: %s" % (live[0]["id"], len(live[0]["script"]["cards"]), same))


def setup(setup_id):
    body = {
        "name": DESCRIBE["name"],
        "banner": DESCRIBE["banner"],
        "description": DESCRIBE["description"],
        "rules": DESCRIBE["rules"],
        "tags": DESCRIBE["tags"],
        "url": DESCRIBE["url"],
        "raw": GAME,
        "settings": [],
    }
    status, _ = call("PATCH", "/api/setup/%s" % setup_id, body)
    print("PATCH setup", setup_id, status)
    _, live = call("GET", "/api/setup/%s" % setup_id)
    same = json.dumps(live["raw"], sort_keys=True) == json.dumps(GAME, sort_keys=True)
    print("name=%r  raw round-trip match: %s" % (live.get("name"), same))
    for k in ("banner", "url", "description"):
        print("  %-12s %s" % (k, "ok" if live.get(k) == body[k] else "DIFFERS: %r" % (live.get(k),)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["deck"]:
        deck()
    elif sys.argv[1:2] == ["setup"] and len(sys.argv) == 3:
        setup(sys.argv[2])
    else:
        raise SystemExit(__doc__)
