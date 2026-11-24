#!/usr/bin/env python3
"""Push Hot Take to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/hot_take/push_staging.py            # snapshot, deck, push raw + describe, re-GET, diff
  python3 scripts/hot_take/push_staging.py --dry      # snapshot + report only
  python3 scripts/hot_take/push_staging.py --verify   # re-GET + diff only, no writes

Deck: game_jsons/hot_take_cards.json is the `script`; `GET /api/deck` is searched
for script.name == "hot_take_cards" — found → PATCH /api/deck/{id}, missing →
POST /api/deck (once; the id is recorded in scripts/hot_take/deck_id.txt so a
re-run never POSTs a second copy).

Never points at try.ludio.gg (production). The staging setup id was pre-created
by Ankit (new_games_2026/BUILD_BRIEF_WAVE3.md).
"""
import argparse
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
HOST = "https://ptr.ludio.gg"
SETUP_ID = "58f582c2-6ace-44e9-8831-5af890026962"
GAME = os.path.join(ROOT, "game_jsons", "hot_take.json")
DESCRIBE = os.path.join(ROOT, "game_jsons", "hot_take_describe.json")
CARDS = os.path.join(ROOT, "game_jsons", "hot_take_cards.json")
DECK_ID_FILE = os.path.join(HERE, "deck_id.txt")
SNAP_DIR = os.path.join(HERE, "staging_snapshots")
DESCRIBE_FIELDS = ("name", "banner", "description", "rules", "tags", "url")


def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.status, json.load(r)


def summarize(setup):
    return {k: (v if k not in ("raw", "rules", "description", "creator", "testData") else type(v).__name__)
            for k, v in setup.items()}


def find_deck(name):
    _, decks = api("GET", "/api/deck")
    hits = [d for d in decks if (d.get("script") or {}).get("name") == name]
    return hits


def push_deck(script, write):
    name = script["name"]
    hits = find_deck(name)
    if len(hits) > 1:
        print("!! %d decks named %r on staging — fix by hand (DELETE the duplicates)" % (len(hits), name))
        for h in hits:
            print("   ", h["id"], h.get("createdAt"))
        sys.exit(1)
    if hits:
        deck_id = hits[0]["id"]
        print("deck %r exists: %s" % (name, deck_id))
        if write:
            st, _ = api("PATCH", "/api/deck/" + deck_id, {"script": script})
            print("PATCH deck:", st)
    else:
        if os.path.exists(DECK_ID_FILE):
            print("!! deck_id.txt exists but no deck named %r on staging — check before POSTing" % name)
            sys.exit(1)
        print("deck %r missing on staging" % name)
        if not write:
            return None
        st, created = api("POST", "/api/deck", {"script": script})
        deck_id = created["id"]
        open(DECK_ID_FILE, "w").write(deck_id + "\n")
        print("POST deck:", st, deck_id)
    if write:
        back = find_deck(name)
        ok = len(back) == 1 and back[0]["script"] == script
        print("deck round-trip:", "MATCH" if ok else "MISMATCH")
        if not ok:
            sys.exit(1)
    return deck_id


def compare(after, game, body):
    ok = True
    if after.get("raw") != game:
        ok = False
        print("!! raw differs from local game_jsons/hot_take.json")
    for k in body:
        if after.get(k) != body[k]:
            ok = False
            print("!! field %r differs" % k, json.dumps(after.get(k))[:200])
    print("setup round-trip:", "MATCH" if ok else "MISMATCH")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    os.makedirs(SNAP_DIR, exist_ok=True)

    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))
    cards = json.load(open(CARDS))
    body = {k: desc[k] for k in DESCRIBE_FIELDS}

    if args.verify:
        hits = find_deck(cards["name"])
        print("deck:", [(h["id"], h["script"] == cards) for h in hits])
        st, now = api("GET", "/api/setup/" + SETUP_ID)
        print("GET:", st, json.dumps(summarize(now), indent=1))
        sys.exit(0 if compare(now, game, body) and len(hits) == 1 and hits[0]["script"] == cards else 1)

    st, before = api("GET", "/api/setup/" + SETUP_ID)
    json.dump(before, open(os.path.join(SNAP_DIR, "before.json"), "w"), indent=1)
    print("GET before:", st, json.dumps(summarize(before), indent=1))
    push_deck(cards, write=not args.dry)
    if args.dry:
        return

    st, _ = api("PATCH", "/api/setup/" + SETUP_ID, {"raw": game})
    print("PATCH raw:", st)
    st, _ = api("PATCH", "/api/setup/" + SETUP_ID, body)
    print("PATCH describe:", st)

    st, after = api("GET", "/api/setup/" + SETUP_ID)
    json.dump(after, open(os.path.join(SNAP_DIR, "after.json"), "w"), indent=1)
    print("GET after:", st, json.dumps(summarize(after), indent=1))
    sys.exit(0 if compare(after, game, body) else 1)


if __name__ == "__main__":
    main()
