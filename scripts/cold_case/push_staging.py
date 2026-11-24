#!/usr/bin/env python3
"""Push Cold Case to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/cold_case/push_staging.py            # snapshot, push raw + describe, re-GET, diff
  python3 scripts/cold_case/push_staging.py --dry      # snapshot + report only
  python3 scripts/cold_case/push_staging.py --verify   # re-GET + diff only, no writes

No deck: every card on the board is a runtime createCard text card (the
evidence / method / report / name cards are built from strings.Default banks),
so there is no cold_case_cards.json and nothing to POST/PATCH under /api/deck.

Never points at try.ludio.gg (production). The staging setup id was pre-created
by Ankit (new_games_2026/BUILD_BRIEF_WAVE4.md).
"""
import argparse
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HOST = "https://ptr.ludio.gg"
SETUP_ID = "7fc2e53f-5aeb-4925-ab64-f31f55267df8"
GAME = os.path.join(ROOT, "game_jsons", "cold_case.json")
DESCRIBE = os.path.join(ROOT, "game_jsons", "cold_case_describe.json")
SNAP_DIR = os.path.join(os.path.dirname(__file__), "staging_snapshots")
DESCRIBE_FIELDS = ("name", "banner", "description", "rules", "tags", "url")


def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, json.load(r)


def summarize(setup):
    return {k: (v if k not in ("raw", "rules", "description") else type(v).__name__)
            for k, v in setup.items()}


def compare(after, game, body):
    ok = True
    if after.get("raw") != game:
        ok = False
        print("!! raw differs from local game_jsons/cold_case.json")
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
        st, now = api("GET", "/api/setup/" + SETUP_ID)
        print("GET:", st, json.dumps(summarize(now), indent=1))
        sys.exit(0 if compare(now, game, body) else 1)

    st, before = api("GET", "/api/setup/" + SETUP_ID)
    json.dump(before, open(os.path.join(SNAP_DIR, "before.json"), "w"), indent=1)
    print("GET before:", st, json.dumps(summarize(before), indent=1))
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
