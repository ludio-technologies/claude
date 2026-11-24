#!/usr/bin/env python3
"""Push the reworked Picky Eaters (game_jsons/picky_eaters.json) to the STAGING setup "Picky Eaters" (ff7737b5) with
production's rulebook, and verify by re-reading. Never touches try.ludio.gg, nor the backup "Picky Eaters Old"
(8da2ad7e = production as of 2026-10-07).

  python3 scripts/picky_eaters/push_staging.py
"""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
URL = "https://ptr.ludio.gg/api/setup/ff7737b5-0a32-4d39-b9e7-2de60e901ea5"
KEYS = ("banner", "description", "rules", "tags", "url")


def call(method, body=None):
    req = urllib.request.Request(URL, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        t = r.read()
        return r.status, (json.loads(t) if t else None)


game = json.load(open(os.path.join(REPO, "game_jsons", "picky_eaters.json")))
prod = json.load(open(os.path.join(HERE, "prod_base_20261007.json")))
body = {"raw": game, "name": "Picky Eaters", **{k: prod[k] for k in KEYS}}
print("PATCH", call("PATCH", body)[0])
_, after = call("GET")
print("name:", after["name"], "| raw matches local:", after["raw"] == game,
      "|", " ".join("%s:%s" % (k, after.get(k) == prod.get(k)) for k in KEYS))
