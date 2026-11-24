#!/usr/bin/env python3
"""Verify every Lion's Share Cloudinary asset serves the locally rendered bytes
(sha1 compare against scripts/lions_share/out/<alias>.png). Never trust HTTP 200.

  python3 scripts/lions_share/verify_assets.py
"""
import hashlib
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
URLS = json.load(open(os.path.join(HERE, "lions_share_images.json")))
OUT = os.path.join(HERE, "out")

bad = 0
for alias, url in URLS.items():
    local = hashlib.sha1(open(os.path.join(OUT, alias + ".png"), "rb").read()).hexdigest()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    live = hashlib.sha1(urllib.request.urlopen(req, timeout=60).read()).hexdigest()
    ok = local == live
    bad += 0 if ok else 1
    if not ok:
        print("MISMATCH", alias, url)
print("checked", len(URLS), "assets;", bad, "mismatches")
