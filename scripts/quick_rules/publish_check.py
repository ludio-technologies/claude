#!/usr/bin/env python3
"""Verify published carousels (read-only).

    /usr/bin/python3 scripts/quick_rules/publish_check.py hearts bs ...

For each slug: every local GIF is byte-identical to Cloudinary, under 0.6 MB, and
the prod setup's quickRules lists exactly those URLs in order. Prints the
[id, name, updatedAt, slug, count] rows still needing quickRules set.
"""
import hashlib, json, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "https://res.cloudinary.com/liars-club/image/upload/images/quick_rules/"
# slug -> setup id: from the dossier index (games without quickRules yet), then from the
# carousel folder named in each setup's quickRules URLs (games that already have one)
index = {}
idx = HERE / "cache/dossiers/_index.json"
if idx.exists():
    index = {r["slug"]: r for r in json.load(open(idx))}
for s in json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup", timeout=120)):
    m = re.search(r"/images/quick_rules/([a-z0-9_]+)/", " ".join(s.get("quickRules") or []))
    if m and m.group(1) not in index and s.get("type") == "FULL":
        index[m.group(1)] = {"slug": m.group(1), "id": s["id"], "name": s["name"]}
todo = []
for slug in sys.argv[1:]:
    # exact <slug>_<n>.gif only: sync tools leave copies like "<slug>_3 2.gif" behind
    gifs = sorted((p for p in (HERE / "out" / slug).glob(f"{slug}_*.gif") if re.fullmatch(rf"{slug}_\d+", p.stem)),
                  key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    want, bad = [], []
    for g in gifs:
        url = f"{BASE}{slug}/{g.name}"
        want.append(url)
        data = g.read_bytes()
        try:
            live = urllib.request.urlopen(url, timeout=60).read()
            if hashlib.sha1(live).digest() != hashlib.sha1(data).digest():
                bad.append(g.name + " differs")
        except Exception as e:
            bad.append(f"{g.name} {e}")
        if len(data) > 620_000:
            bad.append(f"{g.name} {len(data) / 1e6:.2f}MB")
    s = json.load(urllib.request.urlopen(f"https://try.ludio.gg/api/setup/{index[slug]['id']}"))
    qr = s.get("quickRules") or []
    state = "SET" if qr == want and want else "EMPTY" if not qr else "DIFFERENT"
    print(f"{slug:28s} gifs={len(gifs)} cloudinary={'OK' if gifs and not bad else bad or 'NONE'} quickRules={state}")
    if state == "EMPTY" and gifs and not bad:
        todo.append([s["id"], s["name"], s["updatedAt"], slug, len(gifs)])
print(json.dumps(todo))
