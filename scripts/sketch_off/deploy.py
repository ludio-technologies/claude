#!/usr/bin/env python3
"""Push Sketch Off to a Ludio setup (staging by default) and verify the round trip.

  python3 deploy.py                 # -> staging setup SETUP_STAGING
  python3 deploy.py <setup-id>      # -> that setup on staging
  python3 deploy.py <setup-id> --prod

PATCH /api/setup/{id} is open on both hosts (no auth). The body carries the game
definition in `raw` plus the Describe metadata, which lives in top-level fields.
"""
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

STAGING = "https://ptr.ludio.gg"
PROD = "https://try.ludio.gg"
SETUP_STAGING = "294bbc51-0c8f-47ea-adfb-66d2b3bbe896"

GAME = os.path.join(ROOT, "game_jsons", "sketch_off.json")
DESCRIBE = os.path.join(ROOT, "game_jsons", "sketch_off_describe.json")


def main():
    args = [a for a in sys.argv[1:] if a != "--prod"]
    host = PROD if "--prod" in sys.argv[1:] else STAGING
    setup_id = args[0] if args else SETUP_STAGING

    raw = json.load(open(GAME))
    desc = json.load(open(DESCRIBE))

    body = {
        "name": desc["name"],
        "type": "FULL",
        "banner": desc["banner"],
        "url": desc["url"],
        "description": desc["description"],
        "rules": desc["rules"],
        "tags": desc["tags"],
        "allowParallelGames": desc["parallel"],
        "raw": raw,
        "settings": [],
    }

    req = urllib.request.Request(f"{host}/api/setup/{setup_id}",
                                 data=json.dumps(body).encode(),
                                 method="PATCH",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        print("PATCH", r.status, f"{host}/api/setup/{setup_id}")

    live = json.loads(urllib.request.urlopen(f"{host}/api/setup/{setup_id}", timeout=120).read())
    print("name      :", live["name"])
    print("banner    :", live["banner"])
    print("url       :", live["url"])
    print("tags      :", live["tags"])
    print("raw match :", live["raw"] == raw)
    print("rules     :", [s["name"] for s in live["rules"]])
    print("desc match:", live["description"] == desc["description"])
    if live["raw"] != raw:
        sys.exit("RAW DID NOT ROUND-TRIP")


if __name__ == "__main__":
    main()
