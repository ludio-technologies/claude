#!/usr/bin/env python3
"""After setting quickRules: confirm on prod that the URLs are right and that ONLY
quickRules changed, against a snapshot of every setup.

    verify_set.py <snapshot.json> <slug> [<slug> ...]
"""
import json, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
index = {r["slug"]: r for r in json.load(open(HERE / "cache/dossiers/_index.json"))}
old = {s["id"]: s for s in json.load(open(sys.argv[1]))}
for slug in sys.argv[2:]:
    sid = index[slug]["id"]
    new = json.load(urllib.request.urlopen(f"https://try.ludio.gg/api/setup/{sid}"))
    n = len(list((HERE / "out" / slug).glob(f"{slug}_[0-9]*.gif")))
    want = [f"https://res.cloudinary.com/liars-club/image/upload/images/quick_rules/{slug}/{slug}_{i}.gif" for i in range(1, n + 1)]
    other = [k for k in old[sid] if k not in ("updatedAt", "quickRules") and old[sid][k] != new.get(k)]
    print(f"{slug:28s} {'OK' if new['quickRules'] == want and n else 'WRONG'} ({n}) other fields changed: {other}")
