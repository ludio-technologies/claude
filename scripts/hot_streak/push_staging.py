#!/usr/bin/env python3
"""Push Hot Streak to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/hot_streak/push_staging.py            # check deck, push raw + describe, re-GET, diff
  python3 scripts/hot_streak/push_staging.py --dry      # snapshot + deck check only
  python3 scripts/hot_streak/push_staging.py --verify   # re-GET + diff only

No deck is created: the game imports the shared staging deck `classic_cards`
(set `without_jokers`), which this script confirms is present before pushing.
Never points at try.ludio.gg (production). The staging setup id was
pre-created by Ankit (new_games_2026/BUILD_BRIEF.md).
"""
import argparse
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HOST = "https://ptr.ludio.gg"
SETUP_ID = "27b25234-4101-4389-b0fc-df77532bf6ee"
DECK_NAME = "classic_cards"
DECK_SET = "without_jokers"
CALLS_DECK = "hot_streak_calls"
GAME = os.path.join(ROOT, "game_jsons", "hot_streak.json")
DESCRIBE = os.path.join(ROOT, "game_jsons", "hot_streak_describe.json")
SNAP_DIR = os.path.join(os.path.dirname(__file__), "staging_snapshots")
DESCRIBE_FIELDS = ("name", "banner", "description", "rules", "tags", "url")


def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "Mozilla/5.0")
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.status, json.load(r)


def summarize(setup):
    return {k: (v if k not in ("raw", "rules", "description", "creator", "testData") else type(v).__name__)
            for k, v in setup.items()}


def check_deck(game):
    st, decks = api("GET", "/api/deck")
    rows = [d for d in decks if d.get("script", {}).get("name") == DECK_NAME]
    if not rows:
        sys.exit("!! staging has no deck named %r - the game cannot import its cards" % DECK_NAME)
    script = rows[0]["script"]
    names = {c["name"] for c in script["cards"]}
    used = set()
    for a in game["beforeLoopActions"]:
        if a.get("key") == "createDeck":
            p = a["payload"]["preset"]
            if p["name"] == CALLS_DECK:
                continue
            assert p["name"] == DECK_NAME, p
            assert p["set"] == DECK_SET, p
    # the HIGHER / LOWER / FREEZE pile cards (gen_hot_streak_calls_deck.py)
    calls = [d for d in decks if d.get("script", {}).get("name") == CALLS_DECK]
    if not calls:
        sys.exit("!! staging has no deck named %r - run gen_hot_streak_calls_deck.py --push" % CALLS_DECK)
    moved = {n for a in game["beforeLoopActions"] if a.get("key") == "moveCards"
             for n in a["payload"].get("preset", {}).get("cardNames", [])}
    have = set(calls[0]["script"]["sets"]["calls"])
    if not moved <= have:
        sys.exit("!! %s lacks cards %s" % (CALLS_DECK, sorted(moved - have)))
    print("deck %s: id %s, cards %s" % (CALLS_DECK, calls[0]["id"], sorted(have)))
    set_cards = script["sets"][DECK_SET]
    weights = sorted({c.get("weight") for c in script["cards"] if c["name"] in set_cards})
    aliases = set(game["gameInitOptions"]["images"])
    missing = [n for n in set_cards if n not in aliases]
    print("deck %s: id %s, set %s = %d cards, weights %s..%s, %d card names without an image alias"
          % (DECK_NAME, rows[0]["id"], DECK_SET, sum(set_cards.values()), weights[0], weights[-1], len(missing)))
    if missing:
        sys.exit("!! missing image aliases for: %s" % missing)
    return rows[0]["id"]


def verify(game, body):
    st, after = api("GET", "/api/setup/" + SETUP_ID)
    json.dump(after, open(os.path.join(SNAP_DIR, "after.json"), "w"), indent=1)
    print("GET after:", st, json.dumps(summarize(after), indent=1))
    ok = True
    if after.get("raw") != game:
        ok = False
        print("!! raw differs from local game_jsons/hot_streak.json")
    for k in body:
        if after.get(k) != body[k]:
            ok = False
            print("!! field %r differs" % k, json.dumps(after.get(k))[:200])
    print("round-trip:", "MATCH" if ok else "MISMATCH")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    os.makedirs(SNAP_DIR, exist_ok=True)

    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))
    body = {k: desc[k] for k in DESCRIBE_FIELDS}

    if args.verify:
        sys.exit(0 if verify(game, body) else 1)

    st, before = api("GET", "/api/setup/" + SETUP_ID)
    json.dump(before, open(os.path.join(SNAP_DIR, "before.json"), "w"), indent=1)
    print("GET before:", st, json.dumps(summarize(before), indent=1))
    check_deck(game)
    if args.dry:
        return

    st, _ = api("PATCH", "/api/setup/" + SETUP_ID, {"raw": game})
    print("PATCH raw:", st)
    st, _ = api("PATCH", "/api/setup/" + SETUP_ID, body)
    print("PATCH describe:", st)
    sys.exit(0 if verify(game, body) else 1)


if __name__ == "__main__":
    main()
