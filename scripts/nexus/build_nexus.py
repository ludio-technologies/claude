#!/usr/bin/env python3
"""Nexus with live cursors (Ankit 2026-11-03), built on the LATEST PRODUCTION Nexus.

  python3 scripts/nexus/build_nexus.py            # build + validate -> game_jsons/nexus.json
  python3 scripts/nexus/build_nexus.py --deploy   # ... and PATCH staging Nexus's raw (b262aaf2)

Production's raw with 'showCursors: true' on every createPuzzgrid, so players see each other's cursors move over
the grid in real time (no cursorActors: everyone's cursor). Only the raw is pushed; staging keeps its own Describe.
Never writes to try.ludio.gg.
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
OUT = os.path.join(ROOT, "game_jsons", "nexus.json")
PROD_ID = "307b1d21-4f78-489e-a381-183dcfde80e0"      # prod "Nexus" (FULL; 7d22671a is the DEMO copy)
STAGING_ID = "b262aaf2-9823-4e9c-afce-516f3590cf21"   # staging "Nexus" (FULL; 4e0693cb is "Nexus (Demo)")
SNAP = os.path.join(HERE, "staging_snapshots")


def call(method, host, setup_id, body=None):
    req = urllib.request.Request(f"https://{host}/api/setup/{setup_id}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, json.load(r)


def add_cursors(game):
    n = 0
    for g in game["gameLoop"]:
        for item in (g if isinstance(g, list) else [g]):
            for a in item.get("actions", []):
                if a["key"] == "createPuzzgrid":
                    a["payload"].setdefault("preset", {})["showCursors"] = True
                    n += 1
    assert n == 2, "expected the demo and the real createPuzzgrid, found %d" % n


def validate(path):
    out = subprocess.run([sys.executable, os.path.join(ROOT, "documentation", "validate_game_json.py"), path],
                         capture_output=True, text=True).stdout
    e, w = re.search(r"(\d+) error", out), re.search(r"(\d+) warning", out)
    return (int(e.group(1)) if e else 0, int(w.group(1)) if w else 0), out


def main():
    _, prod = call("GET", "try.ludio.gg", PROD_ID)
    assert prod["name"] == "Nexus" and prod["type"] == "FULL", (prod["name"], prod["type"])
    os.makedirs(SNAP, exist_ok=True)
    prod_path = os.path.join(SNAP, "prod_latest.json")
    json.dump(prod["raw"], open(prod_path, "w"), indent=1, ensure_ascii=False)
    game = json.loads(json.dumps(prod["raw"]))
    add_cursors(game)
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(production updated %s)" % prod["updatedAt"])

    base, _ = validate(prod_path)
    mine, report = validate(OUT)
    print("validator: production %s errors/warnings, this build %s" % (base, mine))
    if mine != base:
        print(report)
        raise SystemExit("validator counts changed - not deploying")

    if "--deploy" in sys.argv:
        _, before = call("GET", "ptr.ludio.gg", STAGING_ID)
        assert before["name"] == "Nexus", before["name"]
        stamp = time.strftime("%Y%m%d_%H%M%S")
        json.dump(before, open(os.path.join(SNAP, "%s_staging_before.json" % stamp), "w"), indent=1, ensure_ascii=False)
        print("staging snapshot saved")
        print("raw PATCH", call("PATCH", "ptr.ludio.gg", STAGING_ID, {"raw": game})[0])
        _, after = call("GET", "ptr.ludio.gg", STAGING_ID)
        print("raw matches:", after["raw"] == game, "| name:", after["name"])


if __name__ == "__main__":
    main()
