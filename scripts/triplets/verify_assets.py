#!/usr/bin/env python3
"""Fetch every URL in triplets_images.json and compare its sha1 against the
locally rendered PNG in scripts/triplets/out/. Bytes, not HTTP 200."""
import hashlib
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
urls = json.load(open(os.path.join(HERE, "triplets_images.json")))
ok = True
for alias, url in urls.items():
    local = hashlib.sha1(open(os.path.join(HERE, "out", alias + ".png"), "rb").read()).hexdigest()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    live = hashlib.sha1(urllib.request.urlopen(req, timeout=60).read()).hexdigest()
    same = local == live
    ok = ok and same
    print(("OK  " if same else "DIFF"), alias, url)
print("ALL MATCH" if ok else "MISMATCH")
