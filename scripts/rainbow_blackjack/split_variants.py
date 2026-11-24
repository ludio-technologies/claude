"""Split Rainbow Blackjack into two standalone games: Nice and Naughty.

Prod Rainbow Blackjack opens with a host vote (Nice or Naughty) that saves a
cached `naughty` bool, and a resolver that turns it into ~40 cached variables
via `ifElse(naughty, <naughty src>, <nice src>)`. This layer bakes one answer in:

1. drops the variant vote;
2. constant-folds every `ifElse` whose condition is `cached:naughty`, and every
   skipCondition that is just `naughty` / `logicalNOT(naughty)`;
3. (Nice only) drops the `Naughty: ...` groups of the turn loop, which Nice could
   never reach (they trigger off Naughty-only cards);
4. prunes strings and image aliases nothing references any more;
5. adds `winnersInfo` (winner IDs + the winning score as highScore).

Each game's target is fixed (Nice 200, Naughty 150), so the winning score is
comparable across sessions of the same game, which is what highScore needs.

Naughty's tutorial copy (written as "Naughty mode" vs Nice) is reworded to
stand alone, and each game gets its own Describe JSON.

Reads combined_prod_source.json (the last combined prod version; prod itself
is now the Nice game), or --src <saved setup JSON>.
Writes game_jsons/rainbow_blackjack_{nice,naughty}.json and _describe.json.
"""
import argparse
import copy
import json
import os
import sys
import urllib.request

PROD_ID = "7271e197-2822-4fd2-bdbd-1438f5d71d60"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "combined_prod_source.json")
OUT = {
    "nice": os.path.join(REPO, "game_jsons", "rainbow_blackjack_nice.json"),
    "naughty": os.path.join(REPO, "game_jsons", "rainbow_blackjack_naughty.json"),
}
FLAG = "naughty"

# Nice replaces prod's original Rainbow Blackjack (7271e197) and keeps its name;
# Naughty ships as its own game, Extreme Rainbow Blackjack, with its own banner
# (CC0 photo, rawpixel 6019878, cropped square to 800px).
NAMES = {"nice": "Rainbow Blackjack", "naughty": "Extreme Rainbow Blackjack"}
BANNERS = {"naughty": "https://res.cloudinary.com/liars-club/image/upload/"
                      "images/rainbow_blackjack/extreme_banner.png"}

# Naughty's tutorial copy was written as a diff against Nice ("Naughty mode",
# "Everything else works the same"). Standalone, it has to explain the game in
# full. Each entry is (old, new) and the old text must be present, so a copy
# change on prod makes this fail loudly instead of silently doing nothing.
NAUGHTY_COPY = {
    "naughtyOverviewText": [(
        "Naughty mode is played with a bigger, meaner deck: the numbers run 0-13, "
        "and there is no Extra Life card to save you.<br><br>Everything else works "
        "the same. Every turn each player chooses Hit or Stop. Hit and you are dealt "
        "another card. Draw a number you already have and you bust, losing your "
        "points for that round.",
        "The game is played with a custom deck of cards containing the numbers 0-13 "
        "and some special cards.<br><br>A round consists of multiple turns. Every "
        "turn each player chooses Hit or Stop. Hit and you are dealt another card. "
        "The numbers on your cards get added to your total score. Draw a number you "
        "already have and you bust, losing your points for that round. The round "
        "ends when everyone busts or stops, and the next round starts.",
    ), (
        "Naughty is a shorter game than Nice: the first player to reach 150 points wins!",
        "The first player to reach 150 points wins!",
    )],
    "naughtyModifiersText": [(
        "In Naughty mode every modifier hurts.",
        "Every modifier hurts.",
    )],
    "welcomeHeader": [(
        "Welcome to Rainbow Blackjack!",
        "Welcome to Extreme Rainbow Blackjack!",
    )],
    "naughtySpecialNumbersHeader": [(
        "Naughty Mode: Special Numbers",
        "Special Cards: Special Numbers",
    )],
}

WINNERS_INFO = {
    "userIds": {"selector": "getPlayersWithMaxScore"},
    "highScore": {"selector": "getMaxCurrentScore"},
}


def load_source(src):
    """The combined game's setup object (raw + Describe fields).

    Prod 7271e197 stopped being the combined game on 2026-11-24, when Nice was
    pushed into it, so the source is frozen in the repo: the last combined prod
    version (updatedAt 2026-10-27T12:57:10.188Z, creator record stripped)."""
    return json.load(open(src or SOURCE))


# ---------------------------------------------------------------- folding

def is_flag(p):
    """A param that reads the variant flag."""
    return (isinstance(p, dict) and p.get("type") == "cached" and p.get("value") == FLAG)


def flag_ifelse(sel):
    return (isinstance(sel, dict) and sel.get("selector") == "ifElse"
            and len(sel.get("params", [])) == 3 and is_flag(sel["params"][0]))


def pick(sel, naughty):
    """The branch param an ifElse(naughty, then, else) resolves to."""
    return sel["params"][1] if naughty else sel["params"][2]


def cached_read(name):
    return {"selector": "getCachedValue",
            "params": [{"name": "name", "type": "preset", "value": name}]}


def branch_as_selector(branch, cache_name, naughty, consts):
    """Turn a chosen branch param into a selector object (for selector slots).

    A number becomes maxValue([n]). Any other literal ("none", ["none"], [], {})
    is hoisted into strings as `<cacheName><Variant>Src`, the same convention
    the resolver already uses, and read back with getCachedValue."""
    t, v = branch["type"], branch["value"]
    if t == "computed":
        return v
    if t == "cached":
        return cached_read(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return {"selector": "maxValue",
                "params": [{"name": "list", "type": "preset", "value": [v]}]}
    key = f"{cache_name}{'Naughty' if naughty else 'Nice'}Src"
    consts[key] = v
    return cached_read(key)


def flag_truth(sel, naughty):
    """Static value of a condition that depends only on the flag, else None."""
    if not isinstance(sel, dict):
        return None
    s, params = sel.get("selector"), sel.get("params", [])
    if s == "getCachedValue" and params and params[0].get("value") == FLAG:
        return naughty
    if s == "logicalNOT" and params and is_flag(params[0]):
        return not naughty
    return None


def fold(o, naughty, consts):
    """Recursively fold flag-dependent ifElse selectors in place; returns o.
    Literals that need a strings home are collected into `consts`."""
    if isinstance(o, list):
        for i, x in enumerate(o):
            o[i] = fold(x, naughty, consts)
        return o
    if not isinstance(o, dict):
        return o

    # A param slot: {name, type: computed, value: ifElse(naughty, ...)}
    while o.get("type") == "computed" and flag_ifelse(o.get("value")):
        b = pick(o["value"], naughty)
        o["type"], o["value"] = b["type"], copy.deepcopy(b["value"])

    # payload.computed.<field> = ifElse(naughty, ...) -> move to preset/cached
    payload = o.get("payload")
    if isinstance(payload, dict) and isinstance(payload.get("computed"), dict):
        comp = payload["computed"]
        for field in list(comp):
            while flag_ifelse(comp.get(field)):
                b = pick(comp[field], naughty)
                if b["type"] == "computed":
                    comp[field] = copy.deepcopy(b["value"])
                else:
                    payload.setdefault(b["type"], {})[field] = b["value"]
                    del comp[field]
        if not comp:
            del payload["computed"]

    # saveValueInCache[].value = ifElse(naughty, ...)
    for entry in o.get("saveValueInCache", []) or []:
        while isinstance(entry, dict) and flag_ifelse(entry.get("value")):
            entry["value"] = copy.deepcopy(branch_as_selector(
                pick(entry["value"], naughty), entry["name"], naughty, consts))

    for k, v in list(o.items()):
        o[k] = fold(v, naughty, consts)
    return o


def drop_static_skips(items, naughty):
    """Remove actions/groups whose skipCondition is statically true, and strip
    statically-false conditions. Works on any list of actions or groups."""
    out = []
    for it in items:
        if isinstance(it, list):
            out.append(drop_static_skips(it, naughty))
            continue
        if isinstance(it, dict):
            sc = it.get("skipCondition")
            conds = sc if isinstance(sc, list) else ([sc] if sc is not None else [])
            truths = [flag_truth(c, naughty) for c in conds]
            if any(t is True for t in truths):
                continue  # always skipped -> dead
            if any(t is False for t in truths):
                kept = [c for c, t in zip(conds, truths) if t is not True and t is not False]
                if not kept:
                    del it["skipCondition"]
                else:
                    it["skipCondition"] = kept if isinstance(sc, list) else kept[0]
            if isinstance(it.get("actions"), list):
                it["actions"] = drop_static_skips(it["actions"], naughty)
        out.append(it)
    return out


# ---------------------------------------------------------------- pruning

def strings_in(o, acc):
    if isinstance(o, str):
        acc.add(o)
    elif isinstance(o, dict):
        for v in o.values():
            strings_in(v, acc)
    elif isinstance(o, list):
        for v in o:
            strings_in(v, acc)
    return acc


def referenced(key, used):
    return key in used or any(u.startswith(key + ".") for u in used)


def prune(raw):
    """Drop strings keys and image aliases that nothing references. Iterates,
    because strings can name images (e.g. a wallpaper alias)."""
    gio = raw["gameInitOptions"]
    removed = {"strings": set(), "images": set()}
    while True:
        # Every string value in the game. Dict KEYS are not collected, so a
        # strings entry or image alias only counts as used when named somewhere.
        used = strings_in(raw, set())
        changed = False
        for variant in gio.get("strings", {}).values():
            for k in list(variant):
                if not referenced(k, used):
                    del variant[k]
                    removed["strings"].add(k)
                    changed = True
        for k in list(gio.get("images", {})):
            if not referenced(k, used):
                del gio["images"][k]
                removed["images"].add(k)
                changed = True
        if not changed:
            return removed


# ---------------------------------------------------------------- build

def remaining_flag_refs(o, path="", acc=None):
    acc = [] if acc is None else acc
    if isinstance(o, dict):
        if is_flag(o) or flag_truth(o, True) is not None:
            acc.append(path)
        for k, v in o.items():
            remaining_flag_refs(v, f"{path}/{k}", acc)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            remaining_flag_refs(v, f"{path}/{i}", acc)
    return acc


def is_variant_vote(a):
    return (isinstance(a, dict) and a.get("key") == "createVote"
            and any(s.get("name") == FLAG for s in a.get("saveValueInCache", [])))


def build(src_raw, variant):
    naughty = variant == "naughty"
    raw = copy.deepcopy(src_raw)

    votes = [a for a in raw["beforeLoopActions"] if is_variant_vote(a)]
    assert len(votes) == 1, f"expected one variant vote, found {len(votes)}"
    raw["beforeLoopActions"] = [a for a in raw["beforeLoopActions"] if not is_variant_vote(a)]

    consts = {}
    fold(raw, naughty, consts)
    for variant_strings in raw["gameInitOptions"]["strings"].values():
        for k, v in consts.items():
            assert k not in variant_strings, f"strings key {k} already exists"
            variant_strings[k] = copy.deepcopy(v)
    for sec in ("beforeLoopActions", "gameLoop", "postGameActions",
                "turnPlayerToSpectatorActions", "turnSpectatorToPlayerActions"):
        if isinstance(raw.get(sec), list):
            raw[sec] = drop_static_skips(raw[sec], naughty)

    dropped_groups = []
    if not naughty:
        def strip(groups):
            out = []
            for g in groups:
                if isinstance(g, list):
                    out.append(strip(g))
                elif isinstance(g, dict) and str(g.get("name", "")).startswith("Naughty:"):
                    dropped_groups.append(g["name"])
                else:
                    out.append(g)
            return out
        raw["gameLoop"] = strip(raw["gameLoop"])

    left = remaining_flag_refs(raw)
    assert not left, f"{variant}: flag still read at {left}"

    removed = prune(raw)
    if naughty:
        for variant_strings in raw["gameInitOptions"]["strings"].values():
            for key, edits in NAUGHTY_COPY.items():
                for old, new in edits:
                    assert old in variant_strings[key], f"{key}: copy changed on prod"
                    variant_strings[key] = variant_strings[key].replace(old, new)
    if variant in BANNERS:
        # the in-game banner is the `banner` image alias (strings.bannerImg)
        raw["gameInitOptions"]["images"]["banner"]["url"] = BANNERS[variant]
    raw["winnersInfo"] = copy.deepcopy(WINNERS_INFO)
    return raw, dropped_groups, removed


def strip_bold(s):
    return s.replace("<b>", "").replace("</b>", "")


def build_describe(setup, raw, variant):
    """Describe popup for one variant, from prod's Describe plus its own copy."""
    d = {
        "name": NAMES[variant],
        "demo": False,
        "parallel": bool(setup.get("allowParallelGames")),
        "url": setup["url"],
        "banner": BANNERS.get(variant, setup["banner"]),
        "description": copy.deepcopy(setup["description"]),
        "rules": copy.deepcopy(setup["rules"]),
        "tags": list(setup["tags"]),
    }
    d["description"]["description_title"] = f"{NAMES[variant]} Overview"
    basic = next(t for t in d["rules"] if t["name"] == "Basic Rules")
    if variant == "nice":
        basic["content"] = [c for c in basic["content"] if c["title"] != "Naughty Variant"]
    else:
        st = raw["gameInitOptions"]["strings"]["Default"]
        d["description"]["summary"] = (
            "Get to 150 points by flipping over cards without repeating any, "
            "and sabotage your rivals on the way!")
        basic["content"] = [
            {"title": "Overview", "text": st["naughtyOverviewText"]},
            {"title": "Special Cards: Modifiers", "text": strip_bold(st["naughtyModifiersText"])},
            {"title": "Special Cards: Actions", "text": strip_bold(st["naughtyActionsText"])},
            {"title": "Special Cards: Special Numbers",
             "text": strip_bold(st["naughtySpecialNumbersText"])},
        ]
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", help="setup JSON to split (default: combined_prod_source.json)")
    args = ap.parse_args()
    setup = load_source(args.src)
    for variant in ("nice", "naughty"):
        raw, groups, removed = build(setup["raw"], variant)
        describe = build_describe(setup, raw, variant)
        for path, obj in ((OUT[variant], raw),
                          (OUT[variant].replace(".json", "_describe.json"), describe)):
            with open(path, "w") as f:
                json.dump(obj, f, indent=2, ensure_ascii=False)
                f.write("\n")
        print(f"{variant}: -> {os.path.relpath(OUT[variant], REPO)} (+ _describe.json)")
        print(f"  dropped {len(groups)} Naughty groups" if groups else "  no groups dropped")
        print(f"  pruned strings: {sorted(removed['strings'])}")
        print(f"  pruned images:  {sorted(removed['images'])}")


if __name__ == "__main__":
    sys.exit(main())
