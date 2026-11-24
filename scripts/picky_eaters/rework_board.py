#!/usr/bin/env python3
"""Picky Eaters - the central board shows only what is in use (Ankit 2026-10-07).

Picky Eaters has no generator: production's JSON (scripts/picky_eaters/prod_base_20261007.json, pulled from
prod ecddbf8e) is the base, and this script applies the board rework to it and writes game_jsons/picky_eaters.json.

Before: one fixed grid of every deck for every player count - discard, draw pile, five guest seats, the market,
and a full row per player (colour card + five recipe spots), mostly empty.

After:
  * Recipe spots are SHARED: s0..s29, owned by whoever first plays there. Ownership is tracked explicitly
    (deckToPlayerIndex: spot -> player index, used by scoring; playerSlots: player -> spots; slotsUsed in
    order). A recipe or fancy silverware goes on one of your own spots (replace) or on the next open spot,
    while you have fewer than five.
  * Your spots are lit up in your colour (the camera team colour), re-applied every turn.
  * The board is rebuilt ("Refresh board") at round start, after the round's guest and market are dealt,
    whenever someone opens a new spot, and when the market runs out. Sections, each starting a new row:
      1. the guest deck + the guests in play;
      2. the market (until it is empty);
      3. the used spots + ONE open spot (while anyone still has room); a new row only when needed.
    Columns: 6 at 2-3 players (market of 6), 4 at 4 (market 8), 5 at 5 (10), 6 at 6 (12). Gaps are blank
    spacer decks (sp0..sp17) so every section starts on its own row.
  * No discard pile, draw pile or per-player colour cards on the board any more.

  python3 scripts/picky_eaters/rework_board.py
  python3 documentation/validate_game_json.py game_jsons/picky_eaters.json   # baseline: 2 errors, 17 warnings
"""
import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(HERE, "prod_base_20261007.json")
OUT = os.path.join(REPO, "game_jsons", "picky_eaters.json")

MAX_SLOTS = 30           # 6 players x 5 recipes
SPACERS = 18             # three sections, each padded by fewer than 6
COLS_BY_PLAYERS = {"2": 6, "3": 6, "4": 4, "5": 5, "6": 6}
PLAYER_HEX = ["#d22b2b", "#228be6", "#fd7e14", "#12b886", "#7950f2", "#b87333"]   # = the teams' colours
SLOT_DECKS = ["s%d" % i for i in range(MAX_SLOTS)]
SPACER_DECKS = ["sp%d" % i for i in range(SPACERS)]
TRANSPARENT = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"
CHAIR = "https://res.cloudinary.com/liars-club/image/upload/chair_cnfvhw.jpg"
FORK = "https://res.cloudinary.com/liars-club/image/upload/fork_knife_wda965.gif"
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"


# ── selector helpers ──────────────────────────────────────────────────────────
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, var):
    return {"name": name, "type": "cached", "value": var}


def X(name, sel):
    return {"name": name, "type": "computed", "value": sel}


def S(selector, *params):
    return {"selector": selector, "params": list(params)} if params else {"selector": selector}


def var(name, value):
    return {"name": name, "value": value}


def length(v):
    return S("listLength", C("list", v))


def concat(*parts):
    """Pairwise-nested concat of params (list1/list2 only)."""
    acc = parts[0]
    for p in parts[1:]:
        acc = X("x", S("concat", dict(acc, name="list1"), dict(p, name="list2")))
    return acc["value"]


def IF(cond, then, other):
    return S("ifElse", dict(cond, name="condition"), dict(then, name="thenValue"), dict(other, name="elseValue"))


def pad(len_param):
    """Spacers needed to finish the row: (cols - len % cols) % cols."""
    return S("remainder",
             X("arg1", S("subtract", C("arg1", "boardCols"),
                         X("arg2", S("remainder", dict(len_param, name="arg1"), C("arg2", "boardCols"))))),
             C("arg2", "boardCols"))


# ── the pieces this rework adds ──────────────────────────────────────────────
def refresh_board(name, skip=None, mark_market=None):
    """Rebuild the central widget from what is in use, then colour each player's spots."""
    pre = []
    if mark_market is not None:
        pre.append(var("marketShown", mark_market))
    compute = {"key": "emptyAction", "saveValueInCache": pre + [
        var("shownGuests", S("intersect", C("list1", "guestDecks"), C("list2", "decksWithGuests"))),
        var("secA", S("concat", P("list1", ["guests"]), C("list2", "shownGuests"))),
        var("secB", IF(C("c", "marketShown"), C("t", "marketDecks"), P("e", []))),
        # ONE open spot at a time (Ankit 2026-10-07, round 2), as long as anyone still has room for a recipe
        var("openSpots", S("minValue", X("list", S("createList", P("arg1", 1),
                                                   X("arg2", S("subtract", C("arg1", "numPlayers"), C("arg2", "playersFull"))))))),
        var("secC", S("concat", C("list1", "slotsUsed"),
                      X("list2", S("sublist", X("list", S("listsSubtract", C("list1", "recipeDecks"), C("list2", "slotsUsed"))),
                                   P("start", 0), C("end", "openSpots"))))),
        var("padA", pad(X("l", length("secA")))),
        var("padB", pad(X("l", length("secB")))),
        var("padC", pad(X("l", length("secC")))),
        var("padAB", S("add", C("arg1", "padA"), C("arg2", "padB"))),
        var("padABC", S("add", C("arg1", "padAB"), C("arg2", "padC"))),
    ]}
    compute2 = {"key": "emptyAction", "saveValueInCache": [
        var("boardDecks", concat(
            C("a", "secA"), X("pa", S("sublist", C("list", "spacerDecks"), P("start", 0), C("end", "padA"))),
            C("b", "secB"), X("pb", S("sublist", C("list", "spacerDecks"), C("start", "padA"), C("end", "padAB"))),
            C("c", "secC"), X("pc", S("sublist", C("list", "spacerDecks"), C("start", "padAB"), C("end", "padABC"))))),
        var("boardDims", S("createList",
                           X("arg1", S("integerDivide", X("arg1", length("boardDecks")), C("arg2", "boardCols"))),
                           C("arg2", "boardCols"))),
    ]}
    widget = {"key": "createGenericCardWidget",
              "payload": {"preset": {"ratio": "0.6", "cardback": "cardback", "backgroundImage": WOOD},
                          "cached": {"decks": "boardDecks", "dimensions": "boardDims"}}}
    g = {"name": name}
    if skip is not None:
        g["skipCondition"] = skip
    g["actions"] = [compute, compute2, widget]
    return [g, colour_spots(name + " - colours", skip)]


def colour_spots(name, skip=None):
    """Each player's spots lit up in their colour (re-applied: removeAllHighlights runs every turn)."""
    g = {"name": name}
    if skip is not None:
        g["skipCondition"] = skip
    g["repeat"] = {"qnt": S("getCachedValue", P("name", "numPlayers"))}
    g["actions"] = [
        {"key": "emptyAction", "saveValueInCache": [
            var("csPlayer", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
            var("csSlots", S("getCachedObjectValue", P("objectName", "playerSlots"), C("value", "csPlayer"),
                             P("defaultValue", []))),
            var("csColor", S("selectElement", C("list", "playerHex"), C("index", "repeatIndex"))),
        ]},
        {"key": "highlightDecks",
         "skipCondition": [S("equals", X("arg1", length("csSlots")), P("arg2", 0))],
         "payload": {"cached": {"decks": "csSlots", "color": "csColor"}}},
    ]
    return g


def claim_entries():
    """After a recipe / fancy silverware lands on clickedDeck: if it is a new spot, it becomes the player's."""
    return [
        var("isNewSpot", S("logicalNOT", X("arg", S("contains", C("list", "tempRecipeDecks"), C("element", "clickedDeck"))))),
        var("playerSlots", S("setCachedObjectFieldValue", P("objectName", "playerSlots"), C("fieldName", "currentPlayer"),
                             X("value", IF(C("c", "isNewSpot"),
                                           X("t", S("append", C("list", "tempRecipeDecks"), C("element", "clickedDeck"))),
                                           C("e", "tempRecipeDecks"))))),
        var("deckToPlayerIndex", S("setCachedObjectFieldValue", P("objectName", "deckToPlayerIndex"),
                                   C("fieldName", "clickedDeck"), C("value", "playerIndex"))),
        var("slotsUsed", S("unique", X("list", S("append", C("list", "slotsUsed"), C("element", "clickedDeck"))))),
        var("playersFull", IF(X("c", S("logicalAND", C("arg1", "isNewSpot"),
                                       X("arg2", S("equals", X("arg1", length("tempRecipeDecks")), P("arg2", 4))))),
                              X("t", S("inc", C("arg", "playersFull"))), C("e", "playersFull"))),
    ]


# ── the transform ─────────────────────────────────────────────────────────────
def find(groups, name, nth=0):
    hits = [g for g in groups if isinstance(g, dict) and g["name"] == name]
    assert len(hits) > nth, name
    return hits[nth]


def main():
    base = json.load(open(BASE))
    g = copy.deepcopy(base["raw"])
    gl = g["gameLoop"]
    loop = next(x for x in gl if isinstance(x, list))

    # 1. state: shared spots, ownership, board geometry
    init = g["beforeLoopActions"][1]["saveValueInCache"]
    by = {e["name"]: e for e in init}
    by["deckToPlayerIndex"]["value"] = {}
    by["recipeDecks"]["value"] = SLOT_DECKS
    by["faceupDecks"]["value"] = S("concat", P("list1", ["m%d_%d" % (i, j) for i in range(6) for j in (0, 1)]),
                                   X("list2", S("concat", C("list1", "guestDecks"),
                                                X("list2", S("concat", P("list1", SLOT_DECKS), P("list2", SPACER_DECKS))))))
    del by["allDecks"]
    init[:] = [e for e in init if e["name"] != "allDecks"]
    init += [
        var("playerSlots", S("createDict", C("keys", "players"),
                             X("values", S("createItemList", C("length", "numPlayers"), P("item", []))))),
        var("slotsUsed", []),
        var("playersFull", 0),
        var("marketShown", True),
        var("spacerDecks", SPACER_DECKS),
        var("playerHex", PLAYER_HEX),
        var("boardCols", S("getCachedObjectValue", P("objectName", "colsByPlayers"),
                           X("value", S("formatString", P("format", "($1)"), C("arg1", "numPlayers"))),
                           P("defaultValue", 6))),
        var("isNewSpot", False),
        var("tempRecipeDecks", []),        # read by the claim's contains() before any turn has set it
    ]
    # the columns table has to exist before boardCols reads it
    g["beforeLoopActions"].insert(1, {"key": "emptyAction", "saveValueInCache": [var("colsByPlayers", COLS_BY_PLAYERS)]})

    # 2. decks: market, guest seats, the 30 shared spots and the blank spacers
    create_group = find(gl, "Create custom decks")
    create = create_group["actions"][0]["payload"]["computed"]
    # the deck being created, named once (it was inlined in every field)
    create_group["actions"].insert(0, {"key": "emptyAction", "saveValueInCache": [
        var("newDeckName", S("selectElement", C("list", "faceupDecks"), C("index", "repeatIndex")))]})
    create["name"] = S("getCachedValue", P("name", "newDeckName"))
    is_in = lambda lst: S("contains", C("list", lst), C("element", "newDeckName"))
    create["emptyImage"] = IF(X("c", is_in("guestDecks")), P("t", CHAIR),
                              X("e", IF(X("c", is_in("recipeDecks")), P("t", FORK),
                                        X("e", IF(X("c", is_in("spacerDecks")), P("t", TRANSPARENT), P("e", "no_food"))))))
    create["enlargeOnHover"] = S("logicalNOT", X("arg", is_in("spacerDecks")))
    create["inspectDeck"] = is_in("recipeDecks")

    # 3. no colour cards on the board (the camera colour + the lit spots say it)
    colours = find(gl, "Player colors")
    colours["actions"] = [a for a in colours["actions"] if a["key"] != "moveCards"]

    # 4. the round's board: built at round start (old "Change layout") and again once guest + market are dealt
    layout = find(gl, "Change layout")
    layout["actions"] = [a for a in layout["actions"] if a["key"] != "createGenericCardWidget"]
    i = gl.index(layout)
    gl[i + 1:i + 1] = refresh_board("Refresh board (round start)", mark_market=True)
    j = gl.index(find(gl, "Deal market cards"))
    gl[j + 1:j + 1] = refresh_board("Refresh board (guest and market dealt)", mark_market=True)

    # 5. turn: your spots, the next open spot, and what a recipe / silverware may land on
    prep = find(loop, "Prepare to play cards II")["actions"][0]["saveValueInCache"]
    pb = {e["name"]: e for e in prep}
    pb["tempRecipeDecks"]["value"] = S("getCachedObjectValue", P("objectName", "playerSlots"),
                                       C("value", "currentPlayer"), P("defaultValue", []))
    k = prep.index(pb["currentPlayerRecipeDecksIncludingPlates"]) + 1
    prep[k:k] = [
        var("isNewSpot", False),
        var("nextFreeSlot", S("selectElement",
                              X("list", S("append", X("list", S("listsSubtract", C("list1", "recipeDecks"), C("list2", "slotsUsed"))),
                                          P("element", ""))),
                              P("index", 0))),
        var("playTargets", S("concat", C("list1", "currentPlayerRecipeDecks"),
                             X("list2", IF(X("c", S("greaterThanOrEqual", X("arg1", length("tempRecipeDecks")), P("arg2", 5))),
                                           P("t", []), X("e", S("createList", C("arg1", "nextFreeSlot"))))))),
    ]
    # spots keep their colour every turn (End Round clears all highlights)
    li = loop.index(find(loop, "Prepare to play cards II"))
    loop.insert(li, colour_spots("Colour recipe spots"))

    for gname in ("Play recipe", "Play fancy silverware"):
        grp = find(loop, gname)
        scwd = next(a for a in grp["actions"] if a["key"] == "selectCentralWidgetDeck")
        scwd["payload"]["cached"] = dict(scwd["payload"].get("cached", {}))
        scwd["payload"].get("computed", {}).pop("decks", None)
        scwd["payload"]["cached"]["decks"] = "playTargets"
        for e in scwd["saveValueInCache"]:
            if e["name"] == "clickedDeck":
                e["value"] = S("getCachedObjectValue", P("objectName", "lastActionResult"), C("value", "currentPlayer"),
                               X("defaultValue", S("randomElement", C("list", "playTargets"))))
        k = scwd["saveValueInCache"].index(next(e for e in scwd["saveValueInCache"] if e["name"] == "clickedDeck")) + 1
        scwd["saveValueInCache"][k:k] = claim_entries()
        question = scwd["payload"]["computed"]["question"]
        question["params"][0]["value"] = ("($1), pick one of your spots or an empty one for your ($2)!"
                                          if gname == "Play recipe" else question["params"][0]["value"])
        # a new spot opened: rebuild the board right after this group
        gi = loop.index(grp)
        loop[gi + 1:gi + 1] = refresh_board("Refresh board (%s, new spot)" % gname.lower(),
                                            skip=[S("logicalNOT", C("arg", "isNewSpot"))])

    # 6. the market ran out: the old "Change layout" in the turn loop becomes a refresh without the market
    old = find(loop, "Change layout")
    oi = loop.index(old)
    loop[oi:oi + 1] = refresh_board("Refresh board (market empty)", skip=old["skipCondition"], mark_market=False)

    # 7. silverware scoring found a player's spots by name; now by ownership
    for grp in [x for x in gl if isinstance(x, dict)] + loop:
        for a in grp["actions"]:
            for e in a.get("saveValueInCache", []):
                if e["name"] == "tempRecipeDecks" and "r($1)_0" in json.dumps(e["value"]):
                    e["value"] = S("getCachedObjectValue", P("objectName", "playerSlots"),
                                   X("value", S("selectElement", C("list", "players"), C("index", "playerIndex"))),
                                   P("defaultValue", []))

    # 8. tutorial: no rows any more
    old_text = ("Each player has an associated color (look at their name in their video box) and a corresponding row in "
                "the center, marked by a card of the same color.<br/><br/>Your row has spots for you to play your recipes.")
    new_text = ("Each player has a color (look at their name in their video box). Serve a recipe on an empty spot in the "
                "middle, or on one of your own recipes to replace it - your spots light up in your color.<br/><br/>"
                "You can have up to <b>5</b> recipes on the table.")
    raw = json.dumps(g, ensure_ascii=False)
    assert raw.count(json.dumps(old_text)[1:-1]) == 1
    raw = raw.replace(json.dumps(old_text)[1:-1], json.dumps(new_text)[1:-1])
    g = json.loads(raw)

    leftovers = [s for s in ("r($1)_", "\"r0_0\"", "allDecks", "colorDecks\", \"index") if s in json.dumps(g)]
    json.dump(g, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("wrote", OUT, "| leftover old names:", leftovers or "none")


if __name__ == "__main__":
    main()
