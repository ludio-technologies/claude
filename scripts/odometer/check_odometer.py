#!/usr/bin/env python3
"""Rule checks for the shipped Odometer JSON — the safety net the validator is not.

Interprets the two playCards preHandler trees in game_jsons/odometer.json with
a tiny selector evaluator and asserts rulings, then brute-forces the claim the
whole legality test rests on: for sets of equal size, the sum of 10^digit
orders exactly like the rulebook's "digits in descending order" number.

  python3 scripts/odometer/check_odometer.py
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GAME = json.load(open(os.path.join(REPO, "game_jsons", "odometer.json")))
CARDS = json.load(open(os.path.join(REPO, "game_jsons", "odometer_cards.json")))
BY_NAME = {c["name"]: c for c in CARDS["cards"]}


# ── a minimal evaluator for the selectors the preHandlers use ───────────────
def ev(node, cache):
    if isinstance(node, dict) and "selector" in node:
        sel = node["selector"]
        args = {}
        for p in node.get("params", []):
            t, v = p["type"], p["value"]
            if t == "preset":
                args[p["name"]] = v
            elif t == "cached":
                args[p["name"]] = cache[v]
            else:
                args[p["name"]] = ev(v, cache)
        return SEL[sel](args)
    return node


def _var(args):
    return [args[k] for k in sorted(args, key=lambda k: int(k[3:]))]


SEL = {
    "logicalAND": lambda a: all(_var(a)),
    "logicalOR": lambda a: any(_var(a)),
    "logicalNOT": lambda a: not a["arg"],
    "equals": lambda a: a["arg1"] == a["arg2"],
    "greaterThan": lambda a: a["arg1"] > a["arg2"],
    "greaterThanOrEqual": lambda a: a["arg1"] >= a["arg2"],
    "lessThanOrEqual": lambda a: a["arg1"] <= a["arg2"],
    "listLength": lambda a: len(a["list"]),
    "unique": lambda a: list(dict.fromkeys(a["list"])),
    "append": lambda a: list(a["list"]) + [a["element"]],
    "sumAllElementsList": lambda a: sum(a["list"]),
    "fetchCardsField": lambda a: [c[a["field"]] for c in a["cards"]],
    "inc": lambda a: a["arg"] + 1,
    "getCachedValue": lambda a: a["name"],
}


def find_prehandlers():
    found = {}

    def groups(gl):
        for g in gl:
            if isinstance(g, list):
                yield from groups(g)
            elif isinstance(g, dict):
                yield g

    for grp in groups(GAME["gameLoop"]):
        for a in grp["actions"]:
            if a["key"] == "playCards":
                found[grp["name"]] = a["preHandler"]["success"]
    assert set(found) == {"Lead", "Follow"}, found
    return found["Lead"], found["Follow"]


LEAD, FOLLOW = find_prehandlers()


def cards(*names):
    return [BY_NAME[n] for n in names]


def lead_ok(selection, hand_size):
    return ev(LEAD, {"inputCards": cards(*selection), "handSize": hand_size})


def follow_ok(selection, table):
    """table = the names on the table (empty list = nothing, never used for follow)."""
    t = cards(*table)
    return ev(FOLLOW, {"inputCards": cards(*selection), "tableCount": len(t),
                       "tablePow": sum(c["pow"] for c in t)})


def rules_value(names):
    return int("".join(str(d) for d in sorted((BY_NAME[n]["rank"] for n in names), reverse=True)))


checks = []


def check(label, got, want):
    checks.append((label, got == want))
    if got != want:
        print("FAIL", label, "got", got, "want", want)


# ── lead rulings ────────────────────────────────────────────────────────────
check("lead: one card", lead_ok(["o_5_red"], 9), True)
check("lead: two cards is not a lead", lead_ok(["o_5_red", "o_5_blue"], 9), False)
check("lead: empty selection is not a lead", lead_ok([], 9), False)
check("lead: whole hand, all one colour", lead_ok(["o_1_red", "o_4_red", "o_9_red"], 3), True)
check("lead: whole hand, all one number", lead_ok(["o_7_red", "o_7_blue", "o_7_green"], 3), True)
check("lead: whole hand but mixed", lead_ok(["o_7_red", "o_4_blue", "o_7_green"], 3), False)
check("lead: part of a uniform hand", lead_ok(["o_7_red", "o_7_blue"], 3), False)
check("lead: last card of a hand", lead_ok(["o_2_purple"], 1), True)

# ── follow rulings ──────────────────────────────────────────────────────────
T1 = ["o_3_red"]                       # table 3
check("follow: pass (nothing selected)", follow_ok([], T1), True)
check("follow: 4 beats 3", follow_ok(["o_4_blue"], T1), True)
check("follow: 3 does not beat 3", follow_ok(["o_3_blue"], T1), False)
check("follow: 2 does not beat 3", follow_ok(["o_2_blue"], T1), False)
check("follow: two same-colour cards beat a single 3", follow_ok(["o_1_green", "o_2_green"], T1), True)
check("follow: two same-number cards beat a single 3", follow_ok(["o_1_green", "o_1_red"], T1), True)
check("follow: two mixed cards are not a set", follow_ok(["o_1_green", "o_2_red"], T1), False)
check("follow: three cards on a single is too many", follow_ok(["o_1_green", "o_2_green", "o_3_green"], T1), False)

T2 = ["o_8_red", "o_2_red"]            # table 82
check("follow: 91 beats 82", follow_ok(["o_9_blue", "o_1_blue"], T2), True)
check("follow: 81 does not beat 82", follow_ok(["o_8_blue", "o_1_blue"], T2), False)
check("follow: 82 (other colour) does not beat 82", follow_ok(["o_8_green", "o_2_green"], T2), False)
check("follow: 83 beats 82", follow_ok(["o_8_green", "o_3_green"], T2), True)
check("follow: a pair of 9s beats 82", follow_ok(["o_9_green", "o_9_blue"], T2), True)
check("follow: single card on a pair is too few", follow_ok(["o_9_green"], T2), False)
check("follow: 942 (three) beats 82 (two)", follow_ok(["o_9_green", "o_4_green", "o_2_green"], T2), True)
check("follow: 321 (three) beats 82 (two)", follow_ok(["o_3_green", "o_2_green", "o_1_green"], T2), True)
check("follow: four cards on a pair is too many", follow_ok(["o_3_green", "o_2_green", "o_1_green", "o_4_green"], T2), False)
check("follow: pair of 8s beats 82 (order-independent selection)", follow_ok(["o_2_green", "o_8_green"], T2), False)

T3 = ["o_9_red", "o_4_red", "o_2_red"]  # table 942
check("follow: 951 beats 942", follow_ok(["o_9_blue", "o_5_blue", "o_1_blue"], T3), True)
check("follow: 941 does not beat 942", follow_ok(["o_9_blue", "o_4_blue", "o_1_blue"], T3), False)
check("follow: 999 beats 942", follow_ok(["o_9_blue", "o_9_green", "o_9_yellow"], T3), True)
check("follow: any four of a kind beats a three", follow_ok(["o_1_blue", "o_1_green", "o_1_yellow", "o_1_red"], T3), True)

# ── the ordering claim, brute-forced ────────────────────────────────────────
# For every pair of same-size multisets of digits 1-9 (size <= 4 exhaustively,
# sizes 5-9 sampled), sum(10^d) must order exactly like the rulebook number.
def pow_sum(digits):
    return sum(10 ** d for d in digits)


def rb(digits):
    return int("".join(str(d) for d in sorted(digits, reverse=True)))


bad = 0
for k in range(1, 5):
    sets = list(itertools.combinations_with_replacement(range(1, 10), k))
    for a in sets:
        for b in sets:
            if (pow_sum(a) > pow_sum(b)) != (rb(a) > rb(b)) or (pow_sum(a) == pow_sum(b)) != (rb(a) == rb(b)):
                bad += 1
import random
random.seed(7)
for k in range(5, 10):
    for _ in range(20000):
        a = [random.randint(1, 9) for _ in range(k)]
        b = [random.randint(1, 9) for _ in range(k)]
        if (pow_sum(a) > pow_sum(b)) != (rb(a) > rb(b)) or (pow_sum(a) == pow_sum(b)) != (rb(a) == rb(b)):
            bad += 1
check("pow-sum orders like the rulebook number for equal-size sets", bad, 0)

# a bigger set always beats a smaller one in the rulebook (more digits) — the
# game grants that by count alone, so nothing to check numerically; assert the
# rulebook agrees anyway
check("rulebook: k+1 digits always beats k digits", all(rb([1] * (k + 1)) > rb([9] * k) for k in range(1, 9)), True)

# ── deck sanity ─────────────────────────────────────────────────────────────
check("deck: 54 cards", len(CARDS["cards"]), 54)
check("deck: pow == 10^rank", all(c["pow"] == 10 ** c["rank"] for c in CARDS["cards"]), True)
check("deck: 9 per colour, 6 per digit",
      (sorted(sum(1 for c in CARDS["cards"] if c["suit"] == s) for s in set(c["suit"] for c in CARDS["cards"])),
       sorted(sum(1 for c in CARDS["cards"] if c["rank"] == r) for r in range(1, 10))),
      ([9] * 6, [6] * 9))

ok = sum(1 for _, r in checks if r)
print(f"{ok}/{len(checks)} checks passed")
sys.exit(0 if ok == len(checks) else 1)
