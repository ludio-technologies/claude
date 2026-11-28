#!/usr/bin/env python3
"""Give the prod DEMO setups a Quick Rules tutorial (Ankit, 2026-11-26).

Demos always play the tutorial (no "who needs it?" question). It is:
  1. the demo's original "Are you ready for the tutorial?" createConfirmation
     (human players only, so bots can't outvote the human), then
  2. one createNotification per Quick Rules slide (the setup's quickRules GIFs, added as
     image aliases qr_1..qr_N), each shown for the GIF's length + 4 s (12 s minimum).
The group sits where the old tutorial group was and runs on the first loop only.
The demo's original welcome text ("first, Ludio will teach you how to play ...") comes back.

Input: the current prod raw (tutorial already removed), the pre-removal backup, and the
slide list with GIF lengths. Usage: demo_tutorials.py <slides.json> <out_dir>
"""
import copy, gzip, json, math, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BACKUP = os.path.join(HERE, "prod_backup_20261126_pre_tutorial_removal.json.gz")
sys.path.insert(0, HERE)
import remove_tutorials as rt

TUT_NAMES = re.compile(r"tutorial", re.I)


def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def old_tutorial(old):
    """(index of the first tutorial group, its createConfirmation, name of the next real group)."""
    gl = old["gameLoop"]
    for i, g in enumerate(gl):
        if isinstance(g, dict) and TUT_NAMES.search(g.get("name", "")):
            conf = next(a for a in g["actions"] if a.get("key") == "createConfirmation")
            nxt = None
            for h in gl[i + 1:]:
                if isinstance(h, dict) and not rt.mentions(h.get("skipCondition", ""), {"tutorial": False}):
                    nxt = h.get("name")
                    break
                if isinstance(h, list):
                    nxt = ("LIST", json.dumps(h)[:200])
                    break
            return i, conf, nxt
    raise SystemExit("no tutorial group in backup")


def build(cur, old, slides):
    raw = copy.deepcopy(cur)
    gio = raw["gameInitOptions"]
    oi, conf, nxt = old_tutorial(old)
    conf = copy.deepcopy(conf)

    # strings the confirmation used may have been pruned with the tutorial: put them back
    ostr = (old["gameInitOptions"].get("strings") or {})
    for k in (conf.get("payload", {}).get("cached") or {}).values():
        for var, tab in ostr.items():
            if isinstance(tab, dict) and k in tab:
                gio.setdefault("strings", {}).setdefault(var, {})[k] = tab[k]

    # slide aliases
    for n, s in enumerate(slides, 1):
        gio["images"][f"qr_{n}"] = {"url": s["url"]}

    acts = [conf]
    total = len(slides)
    for n, s in enumerate(slides, 1):
        acts.append({
            "key": "createNotification",
            "payload": {
                "preset": {"header": f"How to play ({n}/{total})", "image": f"qr_{n}",
                           "duration": max(12, math.ceil(s["seconds"]) + 4)},
                "computed": {"to": {"selector": "allPlayers"}},
            },
        })
    group = {
        "name": "Tutorial",
        "skipCondition": [{"selector": "greaterThan", "params": [
            {"name": "arg1", "type": "cached", "value": "gameLoopIndex"}, P("arg2", 0)]}],
        "actions": acts,
    }

    # same place as before: right before the group that followed the old tutorial
    gl = raw["gameLoop"]
    if isinstance(nxt, tuple):
        at = next(i for i, g in enumerate(gl) if isinstance(g, list) and json.dumps(g)[:200] == nxt[1])
    elif nxt is None:
        at = len(gl)
    else:
        at = next(i for i, g in enumerate(gl) if isinstance(g, dict) and g.get("name") == nxt)
    gl.insert(at, group)

    # the demo's own welcome text (it always teaches) instead of the Quick Rules pointer
    orig = set()

    def collect(x):
        if isinstance(x, dict):
            for v in x.values(): collect(v)
        elif isinstance(x, list):
            for v in x: collect(v)
        elif isinstance(x, str) and rt.TEACH.search(x):
            orig.add(x)
    collect(old)
    assert len(orig) == 1, orig
    welcome = orig.pop()
    hits = [0]

    def swap(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if v == rt.WELCOME:
                    x[k] = welcome; hits[0] += 1
                else:
                    swap(v)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                if v == rt.WELCOME:
                    x[i] = welcome; hits[0] += 1
                else:
                    swap(v)
    swap(raw)
    return raw, {"inserted_at": at, "before": nxt if not isinstance(nxt, tuple) else "nested block",
                 "slides": total, "durations": [a["payload"]["preset"]["duration"] for a in acts[1:]],
                 "welcome": welcome, "welcome_swaps": hits[0]}


if __name__ == "__main__":
    slides = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    B = json.load(gzip.open(BACKUP, "rt"))
    for sid, info in slides.items():
        cur = json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup/" + sid))
        assert cur.get("type") == "DEMO", info["name"]
        assert cur["raw"] == rt.transform(B[sid]["raw"])[0], "not the expected no-tutorial base: " + info["name"]
        new, rep = build(cur["raw"], B[sid]["raw"], info["slides"])
        json.dump({"id": sid, "name": info["name"], "updatedAt": cur["updatedAt"], "old": cur["raw"], "new": new},
                  open(os.path.join(out, sid[:8] + ".json"), "w"), ensure_ascii=False)
        print(info["name"], json.dumps(rep, ensure_ascii=False))
