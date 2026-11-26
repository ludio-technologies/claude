#!/usr/bin/env python3
"""Remove the in-game tutorial from a Ludio game raw (Ankit, 2026-11-26: Quick Rules replace it).

What goes:
  * the host's "who needs the tutorial?" vote (any action that saves `tutorial`/`learners`),
  * every group or action that can only run during the tutorial,
  * tutorial-only flags (tutorial, learners, tutorialTwo, ...) and every expression that
    reads them: they are folded to the values they always had when nobody asked for the
    tutorial (false / []), so the game plays exactly as it did for a no-tutorial table,
  * strings / images / soundboard / voices entries that only the removed parts used.

Usage:  remove_tutorials.py <in.json> <out.json>     (raw only; prints a report)
As a module: transform(raw) -> (new_raw, report)
"""
import copy, json, re, sys

TUT = re.compile(r"tutorial|learner", re.I)


# ---------------------------------------------------------------- tutorial vars
def tutorial_vars(raw):
    """Names saved anywhere whose name is tutorial-ish (tutorial, learners, tutorialTwo...)."""
    names = set()

    def visit(x):
        if isinstance(x, dict):
            svc = x.get("saveValueInCache")
            if isinstance(svc, list):
                for s in svc:
                    if isinstance(s, dict) and isinstance(s.get("name"), str) and TUT.search(s["name"]):
                        names.add(s["name"])
            for v in x.values():
                visit(v)
        elif isinstance(x, list):
            for v in x:
                visit(v)
    visit(raw)
    return names


def off_value(name):
    return [] if "learner" in name.lower() else False


# ---------------------------------------------------------------- partial evaluator
class Unknown(Exception):
    pass


NOCONST = object()


def param_const(p, env):
    """Constant value of a param, or NOCONST."""
    t, v = p.get("type"), p.get("value")
    if t == "preset":
        return v
    if t == "cached" and isinstance(v, str):
        base, _, rest = v.partition(".")
        if base in env:
            val = env[base]
            if rest == "":
                return val
            if isinstance(val, list):
                return None  # element of an empty list
            return NOCONST
        return NOCONST
    if t == "computed":
        r = fold(v, env)
        return r[1] if r[0] == "const" else NOCONST
    return NOCONST


def is_cached_wrapper(e):
    """getCachedValue(name=preset X): the verbose form of a cached param."""
    return (isinstance(e, dict) and e.get("selector") == "getCachedValue"
            and len(e.get("params", [])) == 1 and e["params"][0].get("name") == "name"
            and e["params"][0].get("type") == "preset" and isinstance(e["params"][0].get("value"), str))


def fold(expr, env):
    """('const', value) or ('expr', simplified expr). Mutates nothing."""
    if not isinstance(expr, dict) or "selector" not in expr:
        return ("const", expr) if not isinstance(expr, (dict, list)) else ("expr", expr)
    sel = expr["selector"]
    params = expr.get("params", [])
    # simplify params first
    newp = []
    consts = {}
    for p in params:
        p2 = dict(p)
        if p.get("type") == "computed":
            r = fold(p.get("value"), env)
            if r[0] == "const":
                p2 = {"name": p["name"], "type": "preset", "value": r[1]}
            elif r[1] is not p.get("value") and is_cached_wrapper(r[1]):
                p2 = {"name": p["name"], "type": "cached", "value": r[1]["params"][0]["value"]}
            else:
                p2["value"] = r[1]
        elif p.get("type") == "cached":
            c = param_const(p, env)
            if c is not NOCONST:
                p2 = {"name": p["name"], "type": "preset", "value": c}
        newp.append(p2)
        if p2.get("type") == "preset":
            consts[p2["name"]] = p2["value"]
    allc = len(consts) == len(newp)
    e2 = dict(expr)
    if params:
        e2["params"] = newp
    pn = {p["name"]: p for p in newp}

    if sel == "getCachedValue" and "name" in consts:
        nm = consts["name"]
        if isinstance(nm, str) and nm.split(".")[0] in env:
            c = param_const({"type": "cached", "value": nm}, env)
            if c is not NOCONST:
                return ("const", c)
    if sel == "logicalNOT" and allc:
        return ("const", not consts["arg"])
    if sel in ("logicalAND", "logicalOR"):
        vals = [p for p in newp]
        isand = sel == "logicalAND"
        rest = []
        for p in vals:
            if p.get("type") == "preset":
                b = bool(p["value"])
                if isand and not b:
                    return ("const", False)
                if not isand and b:
                    return ("const", True)
            else:
                rest.append(p)
        if not rest:
            return ("const", isand)
        if len(rest) == 1:
            p = rest[0]
            if p["type"] == "computed":
                return ("expr", p["value"])
            return ("expr", {"selector": "getCachedValue", "params": [{"name": "name", "type": "preset", "value": p["value"]}]})
        return ("expr", e2)
    if sel == "ifElse" and "condition" in consts:
        br = pn["thenValue" if consts["condition"] else "elseValue"]
        if br["type"] == "preset":
            return ("const", br["value"])
        if br["type"] == "computed":
            return ("expr", br["value"])
        return ("expr", {"selector": "getCachedValue", "params": [{"name": "name", "type": "preset", "value": br["value"]}]})
    if allc:
        try:
            return ("const", eval_const(sel, consts))
        except Unknown:
            pass
    # partial knowledge: contains on a known-empty list
    if sel == "contains" and "list" in consts and consts["list"] == []:
        return ("const", False)
    if sel == "listLength" and "list" in consts and isinstance(consts["list"], list):
        return ("const", len(consts["list"]))
    return ("expr", e2)


def eval_const(sel, c):
    if sel == "equals":
        return c["arg1"] == c["arg2"]
    if sel == "greaterThan":
        return c["arg1"] > c["arg2"]
    if sel == "greaterThanOrEqual":
        return c["arg1"] >= c["arg2"]
    if sel == "lessThan":
        return c["arg1"] < c["arg2"]
    if sel == "listLength" and isinstance(c.get("list"), list):
        return len(c["list"])
    if sel == "contains" and isinstance(c.get("list"), list):
        return c["element"] in c["list"]
    raise Unknown(sel)


def mentions(x, env):
    s = json.dumps(x)
    return any(re.search(r'"' + re.escape(n) + r'(\.[^"]*)?"', s) for n in env)


# ---------------------------------------------------------------- rewrite
def fold_value_slot(v, env):
    """A value that may be literal or a selector expr (saveValueInCache value, skip item...)."""
    if isinstance(v, dict) and "selector" in v:
        r = fold(v, env)
        return r
    return ("const", v) if not isinstance(v, (dict, list)) else ("expr", v)


def skip_status(sc, env):
    """-> ('always', None) | ('never', None) | ('keep', new_sc)."""
    items = sc if isinstance(sc, list) else [sc]
    keep = []
    for it in items:
        if mentions(it, env):
            r = fold_value_slot(it, env)
            if r[0] == "const":
                if r[1]:
                    return ("always", None)
                continue
            keep.append(r[1])
        else:
            keep.append(it)
    if not keep:
        return ("never", None)
    if isinstance(sc, list):
        return ("keep", keep)
    return ("keep", keep[0])


def rewrite_exprs(x, env, log):
    """Fold every expression that reads a tutorial var, in place, anywhere under x."""
    if isinstance(x, dict):
        for k in list(x.keys()):
            v = x[k]
            if k == "skipCondition":
                continue
            if isinstance(v, dict) and "selector" in v and mentions(v, env):
                r = fold(v, env)
                x[k] = r[1]
                log.append(f"folded {k}")
            # payload.cached.<field> = "learners" etc.
            elif k == "cached" and isinstance(v, dict):
                for f, ref in list(v.items()):
                    if isinstance(ref, str) and ref.split(".")[0] in env:
                        c = param_const({"type": "cached", "value": ref}, env)
                        x.setdefault("preset", {})[f] = c
                        del v[f]
                        log.append(f"cached.{f}={ref} -> preset")
                if not v:
                    del x[k]
            # a cached-param pointing at a tutorial var inside params lists is handled by fold
            if k in x:
                rewrite_exprs(x[k], env, log)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            if isinstance(v, dict) and v.get("type") == "cached" and isinstance(v.get("value"), str) \
                    and v["value"].split(".")[0] in env and "name" in v:
                c = param_const(v, env)
                x[i] = {"name": v["name"], "type": "preset", "value": c}
                log.append("cached param -> preset")
            else:
                rewrite_exprs(v, env, log)


def is_noop_notification(a):
    """createNotification whose recipients are now an empty list."""
    if a.get("key") != "createNotification":
        return False
    pre = a.get("payload", {}).get("preset", {})
    return "to" in pre and pre["to"] == []


def clean_actions(actions, env, rep, where):
    """Filter one list of actions/groups (recursively for nested blocks)."""
    out = []
    for a in actions:
        if isinstance(a, list):
            sub = clean_actions(a, env, rep, where + "/[]")
            if sub:
                out.append(sub)
            else:
                rep["removed"].append(f"{where}: empty nested block")
            continue
        if not isinstance(a, dict):
            out.append(a)
            continue
        label = a.get("name") or a.get("key") or "?"
        if "skipCondition" in a and mentions(a["skipCondition"], env):
            st, sc = skip_status(a["skipCondition"], env)
            if st == "always":
                # only the player/spectator transitions run for a skipped group
                flags = [k for k in a if k in ("turnPlayersToSpectators", "turnSpectatorsToPlayers")]
                if flags and "actions" in a:
                    # the engine runs a flagged group's transitions even when the group is
                    # skipped, so keep the group (flags only, no actions)
                    a2 = {"name": "Player changes"}
                    a2.update({k: a[k] for k in flags})
                    a2["actions"] = []
                    out.append(a2)
                    rep["warn"].append(f"{where}: '{label}' emptied, kept for flags {flags}")
                    continue
                rep["removed"].append(f"{where}: '{label}' (tutorial-only)")
                continue
            if st == "never":
                del a["skipCondition"]
                rep["changed"].append(f"{where}: '{label}' skipCondition dropped (was tutorial-only guard)")
            else:
                a["skipCondition"] = sc
                rep["changed"].append(f"{where}: '{label}' skipCondition simplified")
        # recurse into groups
        if isinstance(a.get("actions"), list):
            had = len(a["actions"])
            a["actions"] = clean_actions(a["actions"], env, rep, where + "/" + str(label))
            # a group that was empty on purpose (e.g. "Check win condition") stays;
            # one that we emptied goes, unless it carries group flags
            flags = [k for k in a if k not in ("name", "actions", "skipCondition", "repeat", "parallel")]
            if had and not a["actions"] and flags:
                rep["warn"].append(f"{where}: '{label}' emptied but kept for flags {flags}")
            elif had and not a["actions"]:
                rep["removed"].append(f"{where}: group '{label}' left empty")
                continue
        # the tutorial vote / flag setters: drop tutorial saves
        svc = a.get("saveValueInCache")
        if isinstance(svc, list):
            keep = [s for s in svc if not (isinstance(s, dict) and s.get("name") in env)]
            if len(keep) != len(svc):
                dropped = [s.get("name") for s in svc if isinstance(s, dict) and s.get("name") in env]
                other = [k.get("name") for k in keep if k.get("name") != "voteResult"]
                if a.get("key") in ("createMixVote", "createVote") and not other:
                    rep["removed"].append(f"{where}: tutorial {a['key']} (saved {dropped})")
                    continue
                if keep:
                    a["saveValueInCache"] = keep
                else:
                    del a["saveValueInCache"]
                rep["changed"].append(f"{where}: '{label}' stopped saving {dropped}")
                if a.get("key") == "emptyAction" and set(a) <= {"key"}:
                    rep["removed"].append(f"{where}: emptyAction now empty")
                    continue
        out.append(a)
    return out


# ---------------------------------------------------------------- asset/string pruning
def refs(raw, exclude_top=("strings",)):
    """All string values used anywhere outside gameInitOptions' definition tables."""
    vals = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, path + (k,))
        elif isinstance(x, list):
            for v in x:
                walk(v, path)
        elif isinstance(x, str):
            vals.append(x)
    gio = raw.get("gameInitOptions", {})
    for k, v in raw.items():
        if k != "gameInitOptions":
            walk(v, (k,))
    for k, v in gio.items():
        if k not in ("strings", "images", "soundboard", "voices", "animations"):
            walk(v, ("gio", k))
    return vals


def used_keys(table_keys, vals, strings_text):
    used = set()
    blob = "\n".join(vals) + "\n" + strings_text
    for k in table_keys:
        if re.search(r'(^|\n|[\s"(:,])' + re.escape(k) + r'($|\n|[\s".),:])', blob):
            used.add(k)
    return used


def table_usage(raw):
    gio = raw.get("gameInitOptions", {})
    vals = refs(raw)
    strings = gio.get("strings") or {}
    # strings values can reference images (e.g. card aliases); include them as referrers
    stext = json.dumps(strings, ensure_ascii=False)
    out = {}
    skeys = set()
    for variant in strings.values():
        if isinstance(variant, dict):
            skeys |= set(variant)
    out["strings"] = used_keys(skeys, vals, "")
    # images / soundboard / voices / animations are NOT pruned: games build alias names at
    # run time (formatString "piece_($1)_($2)", card names...), so "no literal reference
    # left" does not prove an asset is unused. An unused alias costs nothing.
    return out


def prune(before, after_raw, rep):
    now = table_usage(after_raw)
    gio = after_raw["gameInitOptions"]
    for t, used_before in before.items():
        gone = used_before - now.get(t, set())
        if not gone:
            continue
        if t == "strings":
            for variant in (gio.get("strings") or {}).values():
                if isinstance(variant, dict):
                    for k in gone:
                        variant.pop(k, None)
        else:
            for k in gone:
                gio[t].pop(k, None)
        rep["pruned"].append(f"{t}: {sorted(gone)}")


# ---------------------------------------------------------------- player-visible wording
# The welcome notification used to end with "in a moment, tell me whether you want Ludio to
# teach your group how to play ...". ($1) is the host's name in every variant.
TEACH = re.compile(r"(in a moment, (tell me whether you want|choose which players would like) Ludio to teach"
                   r"|first, Ludio will teach you how to play)", re.I)
WELCOME = "<b>($1)</b> is hosting. New to this game? Open <b>Quick Rules</b> any time to see how to play."
# createVotes that pick a game MODE but were titled "Tutorial Mode"
MODE_TITLE = "Game Mode"


def reword(raw, rep):
    n = 0

    def fix(s):
        nonlocal n
        if isinstance(s, str) and TEACH.search(s) and s.startswith("<b>($1)</b>"):
            n += 1
            return WELCOME
        if isinstance(s, str) and s.strip().lower() == "tutorial mode":
            n += 1
            return MODE_TITLE
        return s

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if isinstance(v, (dict, list)):
                    walk(v)
                else:
                    x[k] = fix(v)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                if isinstance(v, (dict, list)):
                    walk(v)
                else:
                    x[i] = fix(v)
    walk(raw)
    if n:
        rep["changed"].append(f"reworded {n} player-visible text(s) (welcome / 'Tutorial Mode' title)")


def prune_orphan_tutorial_strings(raw, rep):
    """strings keys nothing references whose key or text is about the tutorial."""
    strings = raw["gameInitOptions"].get("strings") or {}
    vals = refs(raw)
    keys = set()
    for tab in strings.values():
        if isinstance(tab, dict):
            keys |= set(tab)
    used = used_keys(keys, vals, "")
    gone = set()
    for tab in strings.values():
        if isinstance(tab, dict):
            for k in list(tab):
                if k in used:
                    continue
                v = json.dumps(tab[k], ensure_ascii=False)
                if TUT.search(k) or re.search(r"tutorial|teach your|Everybody!", v, re.I):
                    del tab[k]
                    gone.add(k)
    if gone:
        rep["pruned"].append(f"orphan tutorial strings: {sorted(gone)}")


# ---------------------------------------------------------------- main transform
def transform(raw0):
    raw = copy.deepcopy(raw0)
    rep = {"removed": [], "changed": [], "pruned": [], "warn": [], "folded": 0}
    names = tutorial_vars(raw)
    env = {n: off_value(n) for n in names}
    rep["vars"] = sorted(names)
    before = table_usage(raw)
    for sect in ("beforeLoopActions", "gameLoop", "afterLoopActions", "postGameActions",
                 "turnPlayerToSpectatorActions", "turnSpectatorToPlayerActions"):
        if isinstance(raw.get(sect), list):
            raw[sect] = clean_actions(raw[sect], env, rep, sect)
    log = []
    for k in list(raw):
        if k != "gameInitOptions":
            rewrite_exprs(raw[k], env, log)
    rep["folded"] = len(log)
    prune(before, raw, rep)
    prune_orphan_tutorial_strings(raw, rep)
    reword(raw, rep)
    # residual: any tutorial var still mentioned outside string tables
    resid = []
    for k, v in raw.items():
        if k != "gameInitOptions" and mentions(v, env):
            resid.append(k)
    rep["residual"] = resid
    return raw, rep


def strip_tutorial(game):
    """For generators: return the game without its tutorial, printing a one-line note."""
    new, rep = transform(game)
    if rep["removed"]:
        print("  [remove_tutorials] removed %d tutorial item(s)" % len(rep["removed"]))
    return new


if __name__ == "__main__":
    raw = json.load(open(sys.argv[1]))
    raw = raw.get("raw", raw)
    new, rep = transform(raw)
    json.dump(new, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, indent=1))
