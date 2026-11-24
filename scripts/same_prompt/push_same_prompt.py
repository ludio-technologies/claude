#!/usr/bin/env python3
"""Push Same Prompt to STAGING (ptr.ludio.gg) and verify by re-reading.

  python3 scripts/same_prompt/push_same_prompt.py            # snapshot, push raw + describe, re-GET, diff
  python3 scripts/same_prompt/push_same_prompt.py --dry      # snapshot + report only

No deck: Same Prompt has no cards. Never points at try.ludio.gg (production). The
staging setup id was pre-created by Ankit (new_games_2026/BUILD_BRIEF_WAVE3.md).
"""
import argparse
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HOST = "https://ptr.ludio.gg"
SETUP_ID = "9477076e-86b7-4228-88e4-b14fa370f14f"
GAME = os.path.join(ROOT, "game_jsons", "same_prompt.json")
DESCRIBE = os.path.join(ROOT, "game_jsons", "same_prompt_describe.json")
SNAP_DIR = os.path.join(os.path.dirname(__file__), "staging_snapshots")


def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, json.load(r)


def summarize(setup):
    return {k: (v if k not in ("raw", "rules", "description") else type(v).__name__)
            for k, v in setup.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    os.makedirs(SNAP_DIR, exist_ok=True)

    st, before = api("GET", "/api/setup/" + SETUP_ID)
    json.dump(before, open(os.path.join(SNAP_DIR, "before.json"), "w"), indent=1)
    print("GET before:", st, json.dumps(summarize(before), indent=1))
    if args.dry:
        return

    game = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))

    st, res = api("PATCH", "/api/setup/" + SETUP_ID, {"raw": game})
    print("PATCH raw:", st)
    body = {k: desc[k] for k in ("name", "banner", "description", "rules", "tags", "url")}
    st, res = api("PATCH", "/api/setup/" + SETUP_ID, body)
    print("PATCH describe:", st)

    st, after = api("GET", "/api/setup/" + SETUP_ID)
    json.dump(after, open(os.path.join(SNAP_DIR, "after.json"), "w"), indent=1)
    print("GET after:", st, json.dumps(summarize(after), indent=1))

    ok = True
    if after.get("raw") != game:
        ok = False
        print("!! raw differs from local game_jsons/same_prompt.json")
    for k in body:
        if after.get(k) != body[k]:
            ok = False
            print("!! field %r differs" % k, json.dumps(after.get(k))[:200])
    print("round-trip:", "MATCH" if ok else "MISMATCH")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
