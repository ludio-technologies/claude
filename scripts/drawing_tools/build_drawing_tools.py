#!/usr/bin/env python3
"""Every production drawing game with the full whiteboard toolset (Ankit 2026-11-12), built on the LATEST PRODUCTION
version of each game.

  python3 scripts/drawing_tools/build_drawing_tools.py            # build + validate -> game_jsons/<game>.json
  python3 scripts/drawing_tools/build_drawing_tools.py --deploy   # ... and PATCH each staging setup's raw

Every createDrawing gets 'tools' = the engine's whole list (pen, eraser, circle, circleFill, rect, rectFill, fill),
including the games that omitted 'tools' and so got the default set. Undo is not a tool (the whiteboard always shows
it). Only the raw is pushed; staging keeps its own Describe (so staging's "Who Drew?" keeps its name). Never writes
to try.ludio.gg.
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
SNAP = os.path.join(HERE, "snapshots")
ALL_TOOLS = ["pen", "eraser", "circle", "circleFill", "rect", "rectFill", "fill"]

# production name, production id, staging id, staging name, output file
GAMES = [
    ("Bingo", "bd13c882-7045-44df-97c3-af63e1e1b558", "5f010f16-841f-415b-82ad-bdec23b3c54c", "Bingo", "bingo"),
    ("Caption Contraption", "07f75460-352d-4c75-8d1e-0665d4563ff6", "9ddbd2e5-bb32-435b-8e05-c421048f6ba5",
     "Caption Contraption", "caption_contraption"),
    ("Contour", "72853e0a-459e-4e45-9952-b52e56851d75", "169435f9-96ec-4c63-937b-9cc5233238bb", "Contour", "contour"),
    ("Frantic", "6f928993-58da-441e-80f6-71138e055f75", "e8f53868-52ee-4d42-98ee-7b047e8e0318", "Frantic", "frantic"),
    ("Main Event", "0cb6b1a4-bb2d-4ff4-8abc-bfa7443d8b89", "dfd27250-3d01-4177-bebe-f9cbc3ef1631", "Main Event",
     "main_event"),
    ("Photocopy", "83691a29-ff19-4452-83b2-f07d65d06987", "d3f0ef35-ee8f-4b9f-9789-fed833c67ad1", "Photocopy",
     "photocopy"),
    ("Sketch Off", "d9aeb4ba-f5ed-4c07-8b7f-af3d412d75f9", "294bbc51-0c8f-47ea-adfb-66d2b3bbe896", "Sketch Off",
     "sketch_off"),
    ("Sketchophone", "04288e64-9fea-4358-95e5-6b41d4f99f95", "89a4a734-c87a-4635-8050-626435b69d68", "Sketchophone",
     "sketchophone"),
    ("Sound Act Draw!", "00c1558e-a5e7-4c72-9414-d66759a3831e", "7458d828-29b2-4f55-8dc8-245a62361ca0",
     "Sound Act Draw!", "sound_act_draw"),
    ("Who Drew That?", "61f46133-625a-4732-825e-35cd0f5b15d1", "9477076e-86b7-4228-88e4-b14fa370f14f", "Who Drew?",
     "who_drew_that"),
]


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


def set_tools(game):
    found = list(drawings(game))
    assert found, "no createDrawing"
    for d in found:
        payload = d["payload"]
        assert not any("tools" in (payload.get(w) or {}) for w in ("cached", "computed")), "tools is not a literal"
        payload.setdefault("preset", {})["tools"] = list(ALL_TOOLS)
    return len(found)


def validate(path):
    out = subprocess.run([sys.executable, os.path.join(ROOT, "documentation", "validate_game_json.py"), path],
                         capture_output=True, text=True).stdout
    e, w = re.search(r"(\d+) error", out), re.search(r"(\d+) warning", out)
    return (int(e.group(1)) if e else 0, int(w.group(1)) if w else 0), out


def main():
    deploy = "--deploy" in sys.argv
    os.makedirs(SNAP, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    for prod_name, prod_id, stg_id, stg_name, out_name in GAMES:
        _, prod = call("GET", "try.ludio.gg", prod_id)
        assert prod["name"] == prod_name, prod["name"]
        prod_path = os.path.join(SNAP, f"{out_name}_prod_latest.json")
        json.dump(prod["raw"], open(prod_path, "w"), indent=2, ensure_ascii=False)
        game = json.loads(json.dumps(prod["raw"]))
        n = set_tools(game)
        out = os.path.join(ROOT, "game_jsons", f"{out_name}.json")
        json.dump(game, open(out, "w"), indent=2, ensure_ascii=False)
        open(out, "a").write("\n")
        base, _ = validate(prod_path)
        mine, report = validate(out)
        print(f"{prod_name}: {n} createDrawing, production updated {prod['updatedAt'][:10]}, "
              f"validator production {base} -> build {mine}")
        if mine[0] > base[0] or mine[1] > base[1]:
            print(report)
            raise SystemExit(f"{prod_name}: validator regression - stopping")
        if deploy:
            _, before = call("GET", "ptr.ludio.gg", stg_id)
            assert before["name"] == stg_name, before["name"]
            json.dump(before, open(os.path.join(SNAP, f"{out_name}_staging_before_{stamp}.json"), "w"),
                      indent=1, ensure_ascii=False)
            status = call("PATCH", "ptr.ludio.gg", stg_id, {"raw": game})[0]
            _, after = call("GET", "ptr.ludio.gg", stg_id)
            print(f"   staging {stg_id[:8]} ({stg_name}): PATCH {status}, raw matches: {after['raw'] == game}")


if __name__ == "__main__":
    main()
