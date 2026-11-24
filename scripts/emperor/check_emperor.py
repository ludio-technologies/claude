#!/usr/bin/env python3
"""Evaluate Emperor's generated rules against known-good rulings.

  python3 scripts/emperor/check_emperor.py

The play rule lives inside a selector tree in the generated game JSON, where it
cannot be exercised without a live table. So this reads the tree straight out of
game_jsons/emperor.json, interprets it over the handful of selectors it uses,
and asserts the ruling for every case that matters — legal climbs, the count
rule, Jesters as wild, the Pass card, the scoring curve, and which card the
automated tax reaches for.

It reads the SHIPPED JSON, not the builder's Python, so a refactor that changes
what the game actually enforces gets caught.

`listsSubtract` is the one selector whose multiset semantics I could not confirm
from the engine docs, so every play ruling runs TWICE — once assuming it drops
one occurrence, once assuming it drops all — and both must agree. Any rule that
depends on which is right fails here rather than at a table.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, "..", "..", "game_jsons", "emperor.json")
JESTER = 13
PASS_RANK = 99
NO_LEAD = 14


class Ctx:
    def __init__(self, cache, hands=None, subtract_all=True):
        self.cache = cache
        self.hands = hands or {}
        self.subtract_all = subtract_all


def get(ctx, path):
    """Resolve a cached reference, honouring dotted paths like 'order.0'."""
    cur = ctx.cache
    for part in path.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def arg(ctx, p):
    t = p["type"]
    if t == "preset":
        return p["value"]
    if t == "cached":
        return get(ctx, p["value"])
    return ev(ctx, p["value"])


def ev(ctx, node):
    sel = node["selector"]
    p = {x["name"]: x for x in node.get("params", [])}
    v = lambda n: arg(ctx, p[n])

    if sel == "getCachedValue":
        return get(ctx, p["name"]["value"])
    if sel == "logicalAND":
        return all(v(k) for k in p)
    if sel == "logicalOR":
        return any(v(k) for k in p)
    if sel == "logicalNOT":
        return not v("arg")
    if sel == "equals":
        return v("arg1") == v("arg2")
    if sel == "notEqual":
        return v("arg1") != v("arg2")
    if sel == "lessThan":
        return v("arg1") < v("arg2")
    if sel == "lessThanOrEqual":
        return v("arg1") <= v("arg2")
    if sel == "greaterThan":
        return v("arg1") > v("arg2")
    if sel == "greaterThanOrEqual":
        return v("arg1") >= v("arg2")
    if sel == "contains":
        return v("element") in v("list")
    if sel == "listLength":
        return len(v("list"))
    if sel == "minValue":
        return min(v("list"))
    if sel == "maxValue":
        return max(v("list"))
    if sel == "unique":
        seen, out = set(), []
        for x in v("list"):
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out
    if sel == "append":
        return list(v("list")) + [v("element")]
    if sel == "createList":
        return [v(k) for k in p]
    if sel == "listsSubtract":
        l1, l2 = list(v("list1")), list(v("list2"))
        if ctx.subtract_all:
            return [x for x in l1 if x not in l2]
        out = list(l1)
        for x in l2:
            if x in out:
                out.remove(x)
        return out
    if sel == "dec":
        return v("arg") - 1
    if sel == "inc":
        return v("arg") + 1
    if sel == "subtract":
        return v("arg1") - v("arg2")
    if sel == "multiply":
        return v("arg1") * v("arg2")
    if sel == "selectElement":
        return v("list")[v("index")]
    if sel == "createDict":
        return dict(zip(v("keys"), v("values")))
    if sel == "ifElse":
        return v("thenValue") if v("condition") else v("elseValue")
    if sel == "formatString":
        out = p["format"]["value"]
        for i in range(1, len(p)):
            out = out.replace("($%d)" % i, str(v("arg%d" % i)))
        return out
    if sel == "fetchCardsField":
        return [c[p["field"]["value"]] for c in v("cards")]
    if sel == "fetchHandField":
        return [c[p["field"]["value"]] for c in ctx.hands[v("playerId")]]
    if sel == "getHandCardsIdsByName":
        return [c for c in ctx.hands[v("playerId")] if c["name"] == v("name")]
    if sel == "getCachedObjectValue":
        obj = get(ctx, p["objectName"]["value"])
        return obj.get(str(v("value")), v("defaultValue") if "defaultValue" in p else None)
    raise AssertionError("check_emperor cannot evaluate selector %r" % sel)


# ------------------------------------------------------------------ helpers
def card(rank):
    """A card object as the engine hands it to a preHandler."""
    if rank == PASS_RANK:
        return {"rank": PASS_RANK, "name": "pass"}
    if rank == JESTER:
        return {"rank": JESTER, "name": "jester"}
    return {"rank": rank, "name": "r%d" % rank}


def cards(*ranks):
    return [card(r) for r in ranks]


PASS = PASS_RANK


def find(data, pred):
    out = []

    def walk(o):
        if isinstance(o, dict):
            if pred(o):
                out.append(o)
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    walk(data)
    return out


def main():
    data = json.load(open(GAME))
    turn = next(a for a in find(data, lambda o: o.get("key") == "playCards")
                if a["payload"]["preset"].get("target") == "play_area")
    failures = []

    def check(label, tree, cache, expect, hands=None):
        for subtract_all in (True, False):
            ctx = Ctx(dict(cache), hands, subtract_all)
            try:
                got = bool(ev(ctx, tree))
            except Exception as e:
                failures.append("%s [subtractAll=%s] raised %s: %s"
                                % (label, subtract_all, type(e).__name__, e))
                continue
            if got != expect:
                failures.append("%s [subtractAll=%s] expected %s got %s"
                                % (label, subtract_all, expect, got))

    T = turn["preHandler"]["success"]

    # The outer bounds must be plain integers. As selectors the engine ignored
    # them and silently accepted one card, so a player who picked three 9s led
    # with a single 9 and locked the whole trick to one card.
    pre = turn["payload"]["preset"]
    for field, want in (("minCards", 1), ("maxCards", 14)):
        if pre.get(field) != want:
            failures.append("playCards.%s must be the preset int %r, got %r"
                            % (field, want, pre.get(field)))

    # ---- leading a fresh trick ------------------------------------------
    lead = {"isLeading": True, "leadCount": 0, "leadRank": NO_LEAD}
    check("lead one 7", T, dict(lead, inputCards=cards(7)), True)
    check("lead three 9s", T, dict(lead, inputCards=cards(9, 9, 9)), True)
    check("lead twelve 12s", T, dict(lead, inputCards=cards(*([12] * 12))), True)
    check("lead mixed ranks 4+7", T, dict(lead, inputCards=cards(4, 7)), False)
    check("lead two Jesters alone", T, dict(lead, inputCards=cards(13, 13)), True)
    check("lead 5,5 + Jester", T, dict(lead, inputCards=cards(5, 5, 13)), True)
    check("cannot lead nothing", T, dict(lead, inputCards=[]), False)
    check("cannot Pass when leading", T, dict(lead, inputCards=cards(PASS)), False)

    # ---- following a lead of three 9s -----------------------------------
    face = {"isLeading": False, "leadCount": 3, "leadRank": 9}
    check("three 4s beat three 9s", T, dict(face, inputCards=cards(4, 4, 4)), True)
    check("two 4s do not (wrong count)", T, dict(face, inputCards=cards(4, 4)), False)
    check("four 4s do not (wrong count)", T, dict(face, inputCards=cards(4, 4, 4, 4)), False)
    check("three 10s do not (too high)", T, dict(face, inputCards=cards(10, 10, 10)), False)
    check("three 9s do not (equal rank)", T, dict(face, inputCards=cards(9, 9, 9)), False)
    check("two 4s + Jester beat three 9s", T, dict(face, inputCards=cards(4, 4, 13)), True)
    check("4 + two Jesters beat three 9s", T, dict(face, inputCards=cards(4, 13, 13)), True)
    check("mixed 4,5,6 rejected", T, dict(face, inputCards=cards(4, 5, 6)), False)

    # ---- the Pass card ---------------------------------------------------
    check("Pass card alone is legal", T, dict(face, inputCards=cards(PASS)), True)
    check("empty selection is not a pass", T, dict(face, inputCards=[]), False)
    check("two Pass cards rejected", T, dict(face, inputCards=cards(PASS, PASS)), False)
    # Rank 99 must never read as a playable rank alongside real cards.
    check("Pass smuggled in with real cards", T,
          dict(face, inputCards=cards(4, 4, PASS)), False)
    check("Pass padding out a short play", T,
          dict(face, inputCards=cards(4, PASS, PASS)), False)

    # A lead of a Jester pair is rank 13, so anything real beats it.
    jface = {"isLeading": False, "leadCount": 2, "leadRank": JESTER}
    check("two 12s beat two Jesters", T, dict(jface, inputCards=cards(12, 12)), True)
    check("two Jesters cannot beat two Jesters", T,
          dict(jface, inputCards=cards(13, 13)), False)

    # ---- the automated tax reaches for the right card --------------------
    # The Serf's payment is computed now, so what has to hold is that the
    # recall names the player's genuinely lowest card.
    recalls = find(data, lambda o: o.get("key") == "recallCards"
                   and "cardNames" in (o.get("payload", {}).get("computed") or {}))
    if not recalls:
        failures.append("no automated tax recall found")
    else:
        namer = recalls[0]["payload"]["computed"]["cardNames"]
        for hand, want in ((cards(3, 7, 9, 12, 12), "r3"),
                           (cards(3, 3, 8, 12), "r3"),
                           (cards(12, 12, 12), "r12"),
                           (cards(6, 13, 13), "r6"),
                           (cards(13, 13), "jester")):
            ctx = Ctx({"greatSerf": "P", "littleSerf": "P"}, {"P": hand})
            got = ev(ctx, namer)
            if got != [want]:
                failures.append("tax picks %r from %s, expected [%r]"
                                % (got, [c["name"] for c in hand], want))

    # ---- what a player is even allowed to select -------------------------
    # Cards above the lead must not be selectable at all, so the table keyed by
    # lead rank has to hold exactly the ranks below it, plus Jesters, plus Pass.
    allowed = None
    for act in data["beforeLoopActions"]:
        for e in act.get("saveValueInCache") or []:
            if e["name"] == "allowedByRank":
                allowed = e["value"]
    if not allowed:
        failures.append("no allowedByRank table cached")
    else:
        for lead in range(1, NO_LEAD + 1):
            got = allowed.get(str(lead))
            want = ["r%d" % r for r in range(1, min(lead, JESTER))] + ["jester"]
            # You cannot pass a trick you are leading.
            if lead <= JESTER:
                want.append("pass")
            if got != want:
                failures.append("allowedByRank[%d] = %s, expected %s"
                                % (lead, got, want))

    # ---- who is stuck and gets skipped -----------------------------------
    stuck = find(data, lambda o: o.get("key") == "emptyAction"
                 and any(e["name"] == "mustPass"
                         for e in (o.get("saveValueInCache") or [])))
    if not stuck:
        failures.append("no mustPass computation found")
    else:
        tree = next(e["value"] for e in stuck[0]["saveValueInCache"]
                    if e["name"] == "mustPass")
        base = {"isLeading": False, "leadRank": 7, "current": "P"}
        for hand, want, why in (
                (cards(9, 10, 12), True, "nothing below a 7 and no Jester"),
                (cards(3, 9, 12), False, "holds a 3"),
                (cards(9, 12, 13), False, "holds a Jester"),
                (cards(7, 9), True, "a 7 does not beat a lead of 7"),
                (cards(9, PASS), True, "the Pass card is not a play"),
        ):
            got = bool(ev(Ctx(dict(base), {"P": hand}), tree))
            if got != want:
                failures.append("mustPass(%s) = %s, expected %s (%s)"
                                % ([c["name"] for c in hand], got, want, why))
        # Leading is never stuck, whatever the hand.
        lead_ctx = Ctx({"isLeading": True, "leadRank": NO_LEAD, "current": "P"},
                       {"P": cards(12, 12)})
        if bool(ev(lead_ctx, tree)):
            failures.append("mustPass fired while leading")

    # ---- scoring: the crown pays double the table ------------------------
    award = find(data, lambda o: o.get("key") == "updateScore"
                 and "delta" in json.dumps(o))[0]
    entry = award["payload"]["computed"]["scores"]
    seats = ["p%d" % i for i in range(6)]
    got = [ev(Ctx({"numPlayers": 6, "repeatIndex": i, "finished": seats}), entry)[0]["delta"]
           for i in range(6)]
    want = [12, 5, 4, 3, 2, 1]
    if got != want:
        failures.append("scoring at 6 players: expected %s got %s" % (want, got))

    if failures:
        print("FAILED %d ruling(s):" % len(failures))
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("all play rulings correct (both listsSubtract semantics)")
    print("playable table and forced-pass detection correct")
    print("tax picks the lowest card; scoring at 6 players: %s" % want)


if __name__ == "__main__":
    main()
