"""Shared helpers for the 2026-10-27 Halloween revision patches (STAGING only).

Each patch_<game>.py builds a new raw from hw2/before_<game>.json and calls finish(game, raw):
writes after_<game>.json, runs the validator on before and after, and with --go re-GETs staging, refuses if it
drifted from before_<game>.json, PATCHes {"raw"} and verifies by read-back."""
import copy, json, os, subprocess, sys, urllib.request
D = os.path.dirname(os.path.abspath(__file__))
STG = "https://ptr.ludio.gg"
VALIDATOR = "/Users/ankitbuddhiraju/Documents/claude/Code/documentation/validate_game_json.py"
sys.path.insert(0, D)
from pull import GAMES  # noqa: E402


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(STG + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        t = r.read()
        return r.status, (json.loads(t) if t else None)


def load(game):
    return copy.deepcopy(json.load(open(f"{D}/before_{game}.json"))["raw"])


# ── tiny selector builders, same shapes the games already use ──
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, value):
    return {"name": name, "type": "cached", "value": value}


def X(name, value):
    return {"name": name, "type": "computed", "value": value}


def S(selector, *params):
    return {"selector": selector, "params": list(params)} if params else {"selector": selector}


def walk_actions(raw):
    """Yield every action dict (anything with a 'key') anywhere in the setup."""
    def walk(x):
        if isinstance(x, dict):
            if "key" in x and isinstance(x.get("key"), str):
                yield x
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk(v)
    yield from walk(raw)


def validate(path):
    out = subprocess.run([sys.executable, VALIDATOR, path], capture_output=True, text=True).stdout
    tail = [l for l in out.splitlines() if "error(s)" in l or "warning(s)" in l or "No errors" in l]
    return tail, out


def finish(game, raw):
    after = f"{D}/after_{game}.json"
    before_raw = f"{D}/before_raw_{game}.json"
    json.dump(raw, open(after, "w"), indent=1, ensure_ascii=False)
    json.dump(json.load(open(f"{D}/before_{game}.json"))["raw"], open(before_raw, "w"), indent=1, ensure_ascii=False)
    tb, _ = validate(before_raw)
    ta, out = validate(after)
    print("validator before:", tb)
    print("validator after: ", ta)
    if tb != [l.replace(after, before_raw) for l in ta]:
        new = [l for l in out.splitlines() if l.strip()]
        print("\n".join(new[-40:]))
    if "--go" not in sys.argv:
        print("dry run (pass --go to push to staging)")
        return
    sid = GAMES[game]
    _, cur = call("GET", f"/api/setup/{sid}")
    if cur["raw"] != json.load(open(f"{D}/before_{game}.json"))["raw"]:
        sys.exit("staging drifted since the pull - not pushing")
    st, _ = call("PATCH", f"/api/setup/{sid}", {"raw": raw})
    _, back = call("GET", f"/api/setup/{sid}")
    print(game, "PATCH", st, "| read-back matches:", back["raw"] == raw, "| name kept:", back.get("name") == cur.get("name"))
