"""Grunt (all variants): never run out of Easy / Hard cards mid-round.

When the easy (or hard) pile is empty it is refilled, first source still unused, then recycled:
  1. 50 fresh cards from the variant's source deck (grunt_easy / grunt_hard), as the round start does;
  2. else every card of that type from the hidden discard (earlier rounds);
  3. else every card of that type from this round's skipped piles (guessed cards are never recycled - they scored).
Then the pile is shuffled. The refill runs at the end of Turn prep (so a team never starts on an empty pile) and just
before the loop's continue-check in Turn actions (so the turn keeps going instead of ending when a pile runs dry).
Prod + staging are identical, so the same raw goes to both. usage: patch_refill.py [--go]"""
import copy, json, os, subprocess, sys, urllib.request
D = os.path.dirname(os.path.abspath(__file__))
PROD, STG = "9afb0923-1bc6-40a9-9239-25d0c8b8443f", "a3a61c8e-d244-4468-97a8-b1a80c6be469"
VALIDATOR = "/Users/ankitbuddhiraju/Documents/claude/Code/documentation/validate_game_json.py"


def P(n, v): return {"name": n, "type": "preset", "value": v}
def C(n, v): return {"name": n, "type": "cached", "value": v}
def X(n, v): return {"name": n, "type": "computed", "value": v}
def S(sel, *ps): return {"selector": sel, "params": list(ps)}


def empty_check(deck):
    return S("equals", X("arg1", S("listLength", X("list", S("getDeckCards", P("deck", deck))))), P("arg2", 0))


def refill(kind):
    flag, src = f"{kind}Empty", f"grunt_{kind}"
    still = lambda: {"key": "emptyAction", "saveValueInCache": [{"name": flag, "value": empty_check(kind)}]}
    skip = S("logicalNOT", C("arg", flag))
    return [
        {"key": "emptyAction", "saveValueInCache": [{"name": flag, "value": empty_check(kind)},
                                                    {"name": f"{kind}Refilled", "value": empty_check(kind)}]},
        {"key": "moveCards", "skipCondition": skip,
         "payload": {"preset": {"type": "deck", "from": src, "to": kind, "qnt": 50}}},
        still(),
        {"key": "moveCards", "skipCondition": skip,
         "payload": {"preset": {"type": "deck", "from": "discard", "to": kind, "cardType": kind}}},
        still(),
        {"key": "moveCards", "skipCondition": skip,
         "payload": {"preset": {"type": "deck", "from": ["red_skipped", "blue_skipped"], "to": kind, "cardType": kind}}},
        {"key": "shuffleDeck", "skipCondition": S("logicalNOT", C("arg", f"{kind}Refilled")),
         "payload": {"preset": {"deck": kind}}},
    ]


def call(host, method, sid, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"https://{host}/api/setup/{sid}", data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        t = r.read()
        return r.status, (json.loads(t) if t else None)


before = json.load(open(f"{D}/prod_before.json"))["raw"]
raw = copy.deepcopy(before)
prep = raw["gameLoop"][5]
assert prep["name"] == "Turn prep" and prep["actions"][-1]["saveValueInCache"][0]["name"] == "isActionLoop"
prep["actions"][-1:-1] = refill("easy") + refill("hard")
loop = raw["gameLoop"][6][0]
assert loop["name"] == "Turn actions" and loop["actions"][-1]["saveValueInCache"][0]["name"] == "isActionLoop"
loop["actions"][-1:-1] = refill("easy") + refill("hard")
json.dump(before, open(f"{D}/raw_before.json", "w"), indent=1)
json.dump(raw, open(f"{D}/raw_after.json", "w"), indent=1)
for f in ("raw_before", "raw_after"):
    out = subprocess.run([sys.executable, VALIDATOR, f"{D}/{f}.json"], capture_output=True, text=True).stdout
    print(f, [l for l in out.splitlines() if "error(s)" in l or "warning(s)" in l or "No errors" in l])
if "--go" not in sys.argv:
    sys.exit("dry run")
for host, sid in (("ptr.ludio.gg", STG), ("try.ludio.gg", PROD)):
    _, cur = call(host, "GET", sid)
    assert cur["raw"] == before, f"{host} drifted - not pushing"
    st, _ = call(host, "PATCH", sid, {"raw": raw})
    _, back = call(host, "GET", sid)
    print(host, "PATCH", st, "| read-back matches:", back["raw"] == raw, "| name kept:", back["name"] == cur["name"],
          "| rules kept:", back.get("rules") == cur.get("rules"))
