#!/usr/bin/env python3
"""Print parts of one game's JSON (the `raw` field ONLY, never the account fields the
API also returns).    show_raw.py <slug> <regex> [context chars]"""
import json, re, sys, urllib.request
from pathlib import Path

index = {r["slug"]: r for r in json.load(open(Path(__file__).resolve().parent / "cache/dossiers/_index.json"))}
s = json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup/" + index[sys.argv[1]]["id"]))
t = json.dumps(s["raw"], ensure_ascii=False)
w = int(sys.argv[3]) if len(sys.argv) > 3 else 200
for m in list(re.finditer(sys.argv[2], t))[:12]:
    print("..", t[max(0, m.start() - w):m.end() + w], "\n")
