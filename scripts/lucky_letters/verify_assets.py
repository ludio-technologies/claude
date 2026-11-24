#!/usr/bin/env python3
"""Re-check that every version-less Lucky Letters asset URL serves the bytes of
its versioned origin (the sha check in the uploader can race the CDN purge).

  python3 scripts/lucky_letters/verify_assets.py
"""
import hashlib
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = json.load(open(os.path.join(HERE, "lucky_letters_assets.json")))


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


bad = []
for alias, info in ASSETS.items():
    if alias.startswith("_"):
        continue
    live = hashlib.sha1(fetch(info["url"])).hexdigest()[:12]
    origin = hashlib.sha1(fetch(info["secure_url"])).hexdigest()[:12]
    ok = live == origin
    if not ok:
        bad.append(alias)
    info["sha1_live"] = live
    info["sha1_origin"] = origin
    print("%-22s live==origin: %s" % (alias, ok))
json.dump(ASSETS, open(os.path.join(HERE, "lucky_letters_assets.json"), "w"), indent=1)
print("stale:", bad or "none")
