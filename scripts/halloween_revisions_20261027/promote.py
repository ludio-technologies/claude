"""Promote the 7 revised Halloween games STAGING -> PROD (Ankit's call 2026-10-27).

Dry run: back up prod, print prod updatedAt, list every raw path where staging differs from prod, and diff each deck
(must be purely additive). --go: PATCH decks first, then each setup's raw only (prod name/rules/art kept), verify."""
import json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pull import GAMES as STG_IDS  # noqa: E402
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "promo")
os.makedirs(D, exist_ok=True)
STG, PROD = "https://ptr.ludio.gg", "https://try.ludio.gg"
PROD_IDS = {"pitfall": "02bfdd55-6939-4571-b896-716743729ae8", "piranha": "607ebd0e-9659-4a28-9d87-543a8bb0d319",
            "rainbow_blackjack": "7271e197-2822-4fd2-bdbd-1438f5d71d60", "definitely": "dea8cff7-567b-498f-b780-0877e2568ee9",
            "one_word": "172e9f6d-0169-443e-9462-6c1323d25180", "photocopy": "83691a29-ff19-4452-83b2-f07d65d06987",
            "sketch_off": "d9aeb4ba-f5ed-4c07-8b7f-af3d412d75f9"}
DECKS = {"piranha": ["piranha"], "rainbow_blackjack": ["rainbow_blackjack"]}
GO = "--go" in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith("--")] or list(PROD_IDS)


def call(host, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(host + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        t = r.read()
        return r.status, (json.loads(t) if t else None)


def diff(a, b, path="", out=None):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a:
                out.append("+ " + path + "/" + str(k))
            elif k not in b:
                out.append("- " + path + "/" + str(k))
            else:
                diff(a[k], b[k], path + "/" + str(k), out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, path + "/" + str(i), out)
    elif a != b:
        out.append("~ " + path + (f"  (list {len(a)} -> {len(b)})" if isinstance(a, list) and isinstance(b, list) else
                                  f"  {json.dumps(a)[:70]} -> {json.dumps(b)[:70]}"))
    return out


def decks(host):
    _, ds = call(host, "GET", "/api/deck")
    by = {}
    for d in ds:
        by.setdefault((d.get("script") or {}).get("name"), []).append(d)
    return by


stamp = int(time.time())
sd, pd = decks(STG), decks(PROD)
plan = []
for g in ONLY:
    _, s = call(STG, "GET", f"/api/setup/{STG_IDS[g]}")
    _, p = call(PROD, "GET", f"/api/setup/{PROD_IDS[g]}")
    json.dump(p, open(f"{D}/prod_{g}_{stamp}.json", "w"))
    d = diff(p["raw"], s["raw"])
    notstr = [x for x in d if "/gameInitOptions/strings/" not in x]
    print(f"\n#### {g}: prod '{p['name']}' updated {p.get('updatedAt')} | {len(d)} diffs, {len(notstr)} outside strings")
    for x in notstr[:40]:
        print("   ", x)
    moves = []
    for dn in DECKS.get(g, []):
        ss, ps = sd[dn][0]["script"], pd[dn][0]["script"]
        json.dump(pd[dn][0], open(f"{D}/prod_deck_{dn}_{stamp}.json", "w"))
        add = (all(c in ss["cards"] for c in ps["cards"]) and all(ss["sets"].get(k) == v for k, v in ps["sets"].items()))
        print(f"  deck {dn}: prod sets {list(ps['sets'])} -> stg {list(ss['sets'])}; cards {len(ps['cards'])} -> "
              f"{len(ss['cards'])}; purely additive {add}; equal {ss == ps}")
        assert add, dn
        if ss != ps:
            moves.append((dn, pd[dn][0]["id"], ss))
    plan.append((g, p, s["raw"], moves))

if not GO:
    sys.exit("\ndry run")
for g, p, raw, moves in plan:
    for dn, did, script in moves:
        st, _ = call(PROD, "PATCH", f"/api/deck/{did}", {"script": script})
        back = [d for d in decks(PROD)[dn] if d["id"] == did][0]["script"]
        print(f"{g}: deck {dn} PATCH {st}, read-back match {back == script}")
    st, _ = call(PROD, "PATCH", f"/api/setup/{PROD_IDS[g]}", {"raw": raw})
    _, a = call(PROD, "GET", f"/api/setup/{PROD_IDS[g]}")
    print(f"{g}: setup PATCH {st}, raw match {a['raw'] == raw}, name kept {a['name'] == p['name']}, "
          f"rules kept {a.get('rules') == p.get('rules')}")
