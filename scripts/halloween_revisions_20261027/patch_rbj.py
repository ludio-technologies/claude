"""Rainbow Blackjack: Halloween gets its own HIT / STAY cards (hw_hit, hw_stay; art in images/rainbow_blackjack/).

Deck (staging rainbow_blackjack): + cards hw_hit / hw_stay (copies of hit / stay with the new art) and set
hw_special {hw_hit: 20, hw_stay: 20}.
Game: the hit/stay names and the special set come from strings (hitCard / stayCard / specialSetSrc), and the seven
places that named them literally read the cache instead. Default keeps hit / stay / special, so it plays as before."""
import copy, json, sys
from common import load, finish, call, walk_actions, C, X, S, D

DECK_ID = "0ceb5d23-fdd0-4dbf-9883-700efe423f2d"
IMG = "https://res.cloudinary.com/liars-club/image/upload/images/rainbow_blackjack/"
raw = load("rainbow_blackjack")
gio = raw["gameInitOptions"]

# ── strings ──
for v, s in gio["strings"].items():
    hw = v == "Halloween"
    s["hitCard"], s["stayCard"] = ("hw_hit", "hw_stay") if hw else ("hit", "stay")
    s["specialSetSrc"] = "hw_special" if hw else "special"
    if hw:
        for k in ("specialCardsNaughtySrc", "specialCardsNiceSrc"):
            s[k] = [{"hit": "hw_hit", "stay": "hw_stay"}.get(n, n) for n in s[k]]

# ── cache: one-card lists next to the existing hitOnlyCards / hitStayCards ──
b6 = raw["beforeLoopActions"][6]["saveValueInCache"]
names = [e["name"] for e in b6]
i = names.index("hitOnlyCards")
assert b6[i]["value"] == ["hit"] and b6[i + 1] == {"name": "hitStayCards", "value": ["hit", "stay"]}
b6[i]["value"] = S("createList", C("arg1", "hitCard"))
b6[i + 1]["value"] = S("createList", C("arg1", "hitCard"), C("arg2", "stayCard"))
b6.insert(i + 2, {"name": "stayOnlyCards", "value": S("createList", C("arg1", "stayCard"))})

# ── the literal uses ──
LIST_TO_CACHE = {("hit",): "hitOnlyCards", ("stay",): "stayOnlyCards", ("hit", "stay"): "hitStayCards"}
fixed = 0


def cardnames_to_cache(a):
    global fixed
    p = a["payload"]
    names = p["preset"].pop("cardNames")
    p.setdefault("cached", {})
    p["cached"] = {"cardNames": LIST_TO_CACHE[tuple(names)], **p["cached"]}
    fixed += 1


for a in raw["turnPlayerToSpectatorActions"] + raw["turnSpectatorToPlayerActions"] + raw["gameLoop"][1]["actions"]:
    if a["key"] in ("recallCards", "dealDeck") and a["payload"].get("preset", {}).get("deck") == "special" \
            and isinstance(a["payload"]["preset"].get("cardNames"), list):
        cardnames_to_cache(a)
assert fixed == 5, fixed

stay = raw["gameLoop"][9][49]["actions"][0]["saveValueInCache"][3]
assert stay["name"] == "choseToStop" and stay["value"]["params"][1] == {"name": "arg2", "type": "preset", "value": "stay"}
stay["value"]["params"][1] = C("arg2", "stayCard")

for a in raw["beforeLoopActions"]:
    if a["key"] == "createDeck" and a["payload"]["preset"].get("set") == "special":
        del a["payload"]["preset"]["set"]
        a["payload"]["cached"] = {"set": "specialSetSrc"}
        fixed += 1
assert fixed == 6, fixed

# nothing may still name hit/stay literally outside the strings (beforeLoopActions/3 seeds a Default specialCards
# list that beforeLoopActions/6 overwrites from the variant strings, so it is exempt)
def literal(a):
    a = copy.deepcopy(a)
    a["saveValueInCache"] = [e for e in a.get("saveValueInCache", []) if e["name"] != "specialCards"]
    return any(t in json.dumps(a) for t in ('"hit"', '"stay"'))


assert [e["name"] for e in raw["beforeLoopActions"][6]["saveValueInCache"]].index("specialCards") >= 0
left = [a for a in walk_actions(raw) if literal(a)]
assert not left, [json.dumps(x)[:200] for x in left]

# ── deck ──
_, decks = call("GET", "/api/deck")
deck = [d for d in decks if d["id"] == DECK_ID][0]
before_deck = json.load(open(f"{D}/before_rbj_deck.json"))
assert deck["script"] == before_deck["script"], "staging deck drifted"
script = copy.deepcopy(deck["script"])
by = {c["name"]: c for c in script["cards"]}
for old, new in (("hit", "hw_hit"), ("stay", "hw_stay")):
    if new not in by:
        c = dict(by[old], name=new, image=IMG + new + ".png")
        script["cards"].append(c)
script["sets"]["hw_special"] = {"hw_hit": 20, "hw_stay": 20}
json.dump(script, open(f"{D}/after_rbj_deck.json", "w"), indent=1)
print("deck: +", [c["name"] for c in script["cards"] if c["name"] in ("hw_hit", "hw_stay")], "sets", list(script["sets"]))

if "--go" in sys.argv:
    st, _ = call("PATCH", f"/api/deck/{DECK_ID}", {"script": script})
    _, decks = call("GET", "/api/deck")
    print("deck PATCH", st, "| read-back matches:", [d for d in decks if d["id"] == DECK_ID][0]["script"] == script)
finish("rainbow_blackjack", raw)
