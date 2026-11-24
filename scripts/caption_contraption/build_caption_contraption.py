#!/usr/bin/env python3
"""Caption Contraption with the fill whiteboard tool (Ankit 2026-11-03), built on the LATEST PRODUCTION
Caption Contraption.

  python3 scripts/caption_contraption/build_caption_contraption.py            # build + validate -> game_jsons/caption_contraption.json
  python3 scripts/caption_contraption/build_caption_contraption.py --deploy   # ... and PATCH staging's raw (9ddbd2e5)

The createDrawing 'tools' list gains "fill" (paint bucket: fills the enclosed area clicked with the selected colour),
next to pen / eraser / circle / circleFill / rect / rectFill. Undo is not a tool: the whiteboard always shows actors an
Undo button (devs, 2026-11-04). Only the raw is pushed; staging keeps its
own Describe. Never writes to try.ludio.gg, nor to the scratch copy "Caption Contraption [EDITED]" (c0951787).
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "game_jsons", "caption_contraption.json")
PROD_ID = "07f75460-352d-4c75-8d1e-0665d4563ff6"
STAGING_ID = "9ddbd2e5-bb32-435b-8e05-c421048f6ba5"
SNAP = os.path.join(HERE, "staging_snapshots")
NEW_TOOLS = ["fill"]


def call(method, host, setup_id, body=None):
    req = urllib.request.Request(f"https://{host}/api/setup/{setup_id}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, json.load(r)


def drawings(o):
    if isinstance(o, dict):
        if o.get("key") == "createDrawing":
            yield o
        for v in o.values():
            yield from drawings(v)
    elif isinstance(o, list):
        for v in o:
            yield from drawings(v)


def add_tools(game):
    found = list(drawings(game))
    assert len(found) == 1, "expected one createDrawing, found %d" % len(found)
    tools = found[0]["payload"]["preset"]["tools"]
    tools += [t for t in NEW_TOOLS if t not in tools]
    print("tools:", tools)


def validate(path):
    out = subprocess.run([sys.executable, os.path.join(ROOT, "documentation", "validate_game_json.py"), path],
                         capture_output=True, text=True).stdout
    e, w = re.search(r"(\d+) error", out), re.search(r"(\d+) warning", out)
    return (int(e.group(1)) if e else 0, int(w.group(1)) if w else 0), out


def main():
    _, prod = call("GET", "try.ludio.gg", PROD_ID)
    assert prod["name"] == "Caption Contraption", prod["name"]
    os.makedirs(SNAP, exist_ok=True)
    prod_path = os.path.join(SNAP, "prod_latest.json")
    json.dump(prod["raw"], open(prod_path, "w"), indent=2, ensure_ascii=False)
    game = json.loads(json.dumps(prod["raw"]))
    add_tools(game)
    json.dump(game, open(OUT, "w"), indent=2, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(production updated %s)" % prod["updatedAt"])

    base, _ = validate(prod_path)
    mine, report = validate(OUT)
    print("validator: production %s errors/warnings, this build %s" % (base, mine))
    if mine[0] > base[0] or mine[1] > base[1]:
        print(report)
        raise SystemExit("validator regression - not deploying")

    if "--deploy" in sys.argv:
        _, before = call("GET", "ptr.ludio.gg", STAGING_ID)
        assert before["name"] == "Caption Contraption", before["name"]
        stamp = time.strftime("%Y%m%d_%H%M%S")
        json.dump(before, open(os.path.join(SNAP, "%s_staging_before.json" % stamp), "w"), indent=1, ensure_ascii=False)
        print("staging snapshot saved")
        print("raw PATCH", call("PATCH", "ptr.ludio.gg", STAGING_ID, {"raw": game})[0])
        _, after = call("GET", "ptr.ludio.gg", STAGING_ID)
        print("raw matches:", after["raw"] == game, "| name:", after["name"])


if __name__ == "__main__":
    main()
