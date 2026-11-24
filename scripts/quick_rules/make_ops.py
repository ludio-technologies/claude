#!/usr/bin/env python3
"""From the paste-script data, build compact per-game ops for the Chrome session:
rulebook changes as [path, old, new] leaf edits (full rules only if the shape changed),
and quickRules rows. Writes cache/ops_rules_<k>.json chunks + cache/ops_qr.json."""
import json, runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
ns = runpy.run_path(str(HERE / "make_paste_script.py"))
games = ns["games"]


def diff(a, b, path, out):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        if list(a) != list(b):
            return False
        return all(diff(a[k], b[k], path + [k], out) for k in a)
    if isinstance(a, list):
        if len(a) != len(b):
            return False
        return all(diff(x, y, path + [i], out) for i, (x, y) in enumerate(zip(a, b)))
    if a != b:
        out.append([path, a, b])
    return True


rules, qr = [], []
for g in games:
    if "quickRules" in g:
        qr.append([g["id"], g["name"], len(g["quickRules"]), g["quickRules"][0].split("/")[-2]])
    if "rules" in g:
        ops = []
        if diff(g["oldRules"], g["rules"], [], ops):
            rules.append({"id": g["id"], "name": g["name"], "ops": ops})
        else:
            rules.append({"id": g["id"], "name": g["name"], "full": g["rules"], "oldLen": len(json.dumps(g["oldRules"], ensure_ascii=False, separators=(",", ":")).encode("utf-16-le")) // 2})
json.dump(qr, open(HERE / "cache/ops_qr.json", "w"), ensure_ascii=False)
chunks, cur = [], []
for r in rules:
    cur.append(r)
    if len(json.dumps(cur, ensure_ascii=False)) > 14000:
        chunks.append(cur); cur = []
if cur:
    chunks.append(cur)
for i, c in enumerate(chunks):
    json.dump(c, open(HERE / f"cache/ops_rules_{i}.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(qr), "carousels;", len(rules), "rulebooks;", sum("full" in r for r in rules), "full;", len(chunks), "chunks",
      [len(json.dumps(c, ensure_ascii=False)) for c in chunks])
