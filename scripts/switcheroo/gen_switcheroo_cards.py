#!/usr/bin/env python3
"""Build game_jsons/switcheroo_cards.json — the Switcheroo deck.

104 playing cards (set "all"):
  4 colours x (1-9, Skip, Reverse, Draw Two) x 2 copies = 96
  4 Wild + 4 Wild Draw Four                              =   8
plus 4 colour swatch cards (set "swatches") that live on the table as the
colour picker after a Wild, and 32 "new colour" cards (set "colours", 8 per
colour) that go on top of the discard pile once the colour is picked.

Every card has a UNIQUE name (pink_7_a, pink_skip_b, wild_c, swatch_teal) so
playableInclude.cards and moveCards.cardNames are always unambiguous. Fields:
  colour  pink | teal | orange | purple | any
  value   "1".."9" | skip | reverse | draw2 | wild | wild4   (what "matches")
  kind    number | skip | reverse | draw2 | wild | wild4
  points  face value; 20 for Skip/Reverse/Draw Two; 50 for wilds
  weight  hand sort key: colour block, then number, then actions, wilds last

  python3 scripts/switcheroo/gen_switcheroo_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "switcheroo_images.json")))
OUT = os.path.join(REPO, "game_jsons", "switcheroo_cards.json")

COLOURS = ["pink", "teal", "orange", "purple"]
LABELS = {"pink": "Pink", "teal": "Teal", "orange": "Orange", "purple": "Purple"}
ACTIONS = {"skip": ("Skip", 10), "reverse": ("Reverse", 11), "draw2": ("Draw Two", 12)}
COPIES = ["a", "b"]

cards = []
all_set = {}
for ci, colour in enumerate(COLOURS):
    for n in range(1, 10):
        for copy in COPIES:
            name = f"{colour}_{n}_{copy}"
            cards.append({
                "name": name,
                "label": f"{LABELS[colour]} {n}",
                "image": IMAGES[f"{colour}_{n}"],
                "type": "number",
                "colour": colour,
                "value": str(n),
                "kind": "number",
                "points": n,
                "weight": ci * 100 + n,
            })
            all_set[name] = 1
    for action, (label, order) in ACTIONS.items():
        for copy in COPIES:
            name = f"{colour}_{action}_{copy}"
            cards.append({
                "name": name,
                "label": f"{LABELS[colour]} {label}",
                "image": IMAGES[f"{colour}_{action}"],
                "type": action,
                "colour": colour,
                "value": action,
                "kind": action,
                "points": 20,
                "weight": ci * 100 + order,
            })
            all_set[name] = 1
for kind, label, weight in (("wild", "Wild", 900), ("wild4", "Wild Draw Four", 910)):
    for copy in ("a", "b", "c", "d"):
        name = f"{kind}_{copy}"
        cards.append({
            "name": name,
            "label": label,
            "image": IMAGES[kind],
            "type": kind,
            "colour": "any",
            "value": kind,
            "kind": kind,
            "points": 50,
            "weight": weight,
        })
        all_set[name] = 1

swatch_set = {}
for colour in COLOURS:
    name = f"swatch_{colour}"
    cards.append({
        "name": name,
        "label": LABELS[colour],
        "image": IMAGES[name],
        "type": "swatch",
        "colour": colour,
        "value": "swatch",
        "kind": "swatch",
        "points": 0,
        "weight": 1000,
    })
    swatch_set[name] = 1

# "New colour" cards (set "colours", 2026-10-12, art from a player): after a Wild the
# game drops one on top of the discard pile so nobody misses the colour change. They are
# never dealt; the game sends them back to their own pile on a refill and at round end.
# 8 per colour = one for every wild that can sit in the discard pile at once.
COLOUR_COPIES = "abcdefgh"
colour_set = {}
for colour in COLOURS:
    for copy in COLOUR_COPIES:
        name = f"colour_{colour}_{copy}"
        cards.append({
            "name": name,
            "label": LABELS[colour],
            "image": IMAGES[f"colour_{colour}"],
            "type": "colourcard",
            "colour": colour,
            "value": "colourcard",
            "kind": "colourcard",
            "points": 0,
            "weight": 1100,
        })
        colour_set[name] = 1

assert len(all_set) == 104 and len(swatch_set) == 4 and len(colour_set) == 32

# Halloween (2026-10-19): the same 140 cards as hw_<name>, identical colour / value / kind / points /
# weight / type / label, only the image changes (gen_switcheroo_halloween_images.py). Loaded by the
# game's "Halloween" strings variant (cardSet / swatchSet / colourSet).
HW_SETS = {"all": "Halloween", "swatches": "Halloween swatches", "colours": "Halloween colors"}
# ("colors": review_patterns americanizes the game's strings, so the set name must already be American)
hw_sets = {v: {} for v in HW_SETS.values()}
default_cards = list(cards)
set_of = {n: s for s, members in (("all", all_set), ("swatches", swatch_set), ("colours", colour_set)) for n in members}
for c in default_cards:
    hw = dict(c)
    hw["name"] = "hw_" + c["name"]
    alias = c["image"].rsplit("/", 1)[1].rsplit(".", 1)[0]
    hw["image"] = IMAGES["hw_" + alias]
    cards.append(hw)
    hw_sets[HW_SETS[set_of[c["name"]]]][hw["name"]] = 1

assert len({c["name"] for c in cards}) == len(cards)
script = {"name": "switcheroo_cards", "cards": cards,
          "sets": {"all": all_set, "swatches": swatch_set, "colours": colour_set, **hw_sets}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards;", len(all_set), "in play +", len(swatch_set), "swatches +",
      len(colour_set), "colour cards, plus the same again as hw_ (Halloween sets)")
