#!/usr/bin/env python3
"""Rainbow Blackjack — wider widgets, highlight who is still in, plainer Swap copy.

The next patch layer after patch_labels_and_target.py. Pulls live PRODUCTION
(everything earlier has shipped there) and writes the repo copy. Not
idempotent: run it against a prod that does not have it yet.

1. **At most three rows.** Ludio now packs central-widget decks closer together,
   so there is room for more columns, and a single row of 3-5 decks no longer
   looks bad. Every dimensions table is redone to at most three rows.
   The earlier tables were also written `[cols, rows]`, but the engine reads
   `dimensions` as `[rows, cols]`, so they came out transposed: a 9-player board
   was 4 rows tall, a 5-card Steal pile was a single column, and Swap's
   "one row per player" grid was N rows by 3 columns, which is why both hands
   ended up sharing rows or wrapping across several.
   - centralWidgetDimensions (players' piles + the draw pile)
   - cardWidgetDimensions (one exploded pile, for Steal and Discard)
   - swapRowDimensions, now `[2, swpCols]`: first hand on top, second below.

2. **Highlight the players still in, not the ones out.** Every deck is lit at
   the start of the round, and each place that used to highlight a pile when
   its owner busted or stopped now removes the highlight instead. Two re-syncs
   cover the rest: the One More stop never highlighted anyone, and a board
   rebuilt after Steal/Swap/Discard re-lights whoever is still drawing.

3. **Swap's card prompts name the player** instead of pointing at a row, since
   the rows are not something a prompt can promise.

  python3 scripts/rainbow_blackjack/patch_layout_highlight_swap.py
"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rb_dsl import (  # noqa: E402
    C, P, X, sel, pool_of, find_group,
    CENTRAL_DIMENSIONS, PICK_DIMENSIONS, SWAP_ROW_DIMENSIONS,
)

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = os.path.join(REPO, "game_jsons", "rainbow_blackjack.json")
PROD = "https://try.ludio.gg/api/setup/7271e197-2822-4fd2-bdbd-1438f5d71d60"

HIGHLIGHT = "#FFBF00"

SWAP_PROMPTS = {
    "swapCardAQuestion": "Pick one of ($1)'s cards.",
    "swapCardBQuestion": "Now pick one of ($1)'s cards. The two cards trade places.",
}
SWAP_VICTIM = {"swapCardAQuestion": "swpaVictim", "swapCardBQuestion": "swpbVictim"}

RESTORE_GROUPS = [
    "Naughty: steal - restore the board",
    "Naughty: swap - restore the board",
    "Naughty: discard - restore the board",
]
RESYNC_GROUPS = [
    "Naughty: stop the players who took one more card",
    "Recompute remaining players",
]


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def empty(list_value):
    return sel("equals", X("arg1", sel("listLength", X("list", list_value))), P("arg2", 0))


def decks_of(players):
    return sel("listByDictionary", X("list", players), C("dict", "playerToDeck"))


def still_in_decks():
    return decks_of(pool_of())


def out_decks():
    return decks_of(sel("concat", C("list1", "allBusted"), C("list2", "allStopped")))


def light_still_in():
    return {
        "key": "highlightDecks",
        "skipCondition": empty(still_in_decks()),
        "payload": {"preset": {"color": HIGHLIGHT},
                    "computed": {"decks": still_in_decks()}},
    }


def unlight_out():
    return {
        "key": "removeHighlightDecks",
        "skipCondition": empty(out_decks()),
        "payload": {"computed": {"decks": out_decks()}},
    }


def main():
    with urllib.request.urlopen(PROD, timeout=90) as r:
        game = json.load(r)["raw"]
    loop = game["gameLoop"]
    inner = next(g for g in loop if isinstance(g, list))

    # ── 1. dimensions ───────────────────────────────────────────────────────
    tables = {"centralWidgetDimensions": CENTRAL_DIMENSIONS,
              "cardWidgetDimensions": PICK_DIMENSIONS,
              "swapRowDimensions": SWAP_ROW_DIMENSIONS}
    hits = {k: 0 for k in tables}
    for node in walk(game):
        if isinstance(node.get("name"), str) and node["name"] in tables and "type" not in node:
            node["value"] = tables[node["name"]]
            hits[node["name"]] += 1
    assert all(hits.values()), hits

    # ── 2. highlight who is still in ────────────────────────────────────────
    flipped = 0
    for node in walk(game):
        if node.get("key") == "highlightDecks":
            node["key"] = "removeHighlightDecks"
            node["payload"].get("preset", {}).pop("color", None)
            if not node["payload"].get("preset"):
                node["payload"].pop("preset", None)
            flipped += 1
    assert flipped == 4, flipped

    prep = next(g for g in loop if isinstance(g, dict) and g.get("name") == "Prepare for round")
    prep["actions"].append({
        "key": "highlightDecks",
        "payload": {"preset": {"color": HIGHLIGHT}, "cached": {"decks": "playerDecks"}},
    })
    for name in RESTORE_GROUPS:
        acts = inner[find_group(inner, name)]["actions"]
        assert acts[0]["key"] == "createGenericCardWidget", name
        acts.insert(1, light_still_in())
    for name in RESYNC_GROUPS:
        inner[find_group(inner, name)]["actions"].append(unlight_out())

    # ── 3. Swap prompts name the player ─────────────────────────────────────
    game["gameInitOptions"]["strings"]["Default"].update(SWAP_PROMPTS)
    renamed = 0
    for node in walk(game):
        if node.get("key") != "selectCentralWidgetDeck":
            continue
        q = node["payload"].get("cached", {}).get("question")
        if q in SWAP_VICTIM:
            del node["payload"]["cached"]["question"]
            node["payload"].setdefault("computed", {})["question"] = sel(
                "formatString", C("format", q),
                X("arg1", sel("getPlayerNameById", C("id", SWAP_VICTIM[q] + ".0"))))
            renamed += 1
    assert renamed == 2, renamed

    with open(GAME, "w") as f:
        json.dump(game, f, indent=2)
        f.write("\n")
    print("wrote", GAME)


if __name__ == "__main__":
    main()
