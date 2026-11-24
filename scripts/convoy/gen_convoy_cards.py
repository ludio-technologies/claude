#!/usr/bin/env python3
"""Build game_jsons/convoy_cards.json — the Convoy deck.

Distribution (Loot's, 78 cards, cargo total 100):
  25 delivery trucks   values 2x5, 3x6, 4x5, 5x5, 6x2, 7x1, 8x1
  48 rival crews       4 colours x (strength 1x2, 2x4, 3x4, 4x2)
   4 crew bosses       one per colour (beats every crew stack; latest boss/chief wins)
   1 police chief      defends the owner's own truck (beats every crew and boss
                       played before it)
plus two button cards that live in the control row of the widget.

Every card has a UNIQUE name so `moveCards.cardNames` / `playableInclude.cards`
are unambiguous. Fields: `type` (truck / crew / boss / chief / button), `suit`
(truck: "truck"; crews + bosses: colour; chief: "police"), `value` (cargo,
trucks only), `strength` (crews 1-4, boss + chief 5), `weight` = `rank` for
hand sorting (trucks by value first, then crews by colour and strength, then
bosses, then the chief).

  python3 scripts/convoy/gen_convoy_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "convoy_images.json")))
OUT = os.path.join(REPO, "game_jsons", "convoy_cards.json")

TRUCKS = {2: 5, 3: 6, 4: 5, 5: 5, 6: 2, 7: 1, 8: 1}
CREW_STRENGTHS = {1: 2, 2: 4, 3: 4, 4: 2}
COLOURS = ["red", "blue", "green", "yellow"]
COLOUR_NAMES = {"red": "Red", "blue": "Blue", "green": "Green", "yellow": "Yellow"}

cards = []
all_set = {}


def add(card):
    cards.append(card)
    all_set[card["name"]] = 1


i = 0
for value, count in sorted(TRUCKS.items()):
    for _ in range(count):
        i += 1
        add({
            "name": f"truck_{i}",
            "label": f"Truck ${value}",
            "image": IMAGES[f"truck_{value}"],
            "type": "truck",
            "suit": "truck",
            "value": value,
            "strength": 0,
            "weight": value,
            "rank": value,
        })

for ci, colour in enumerate(COLOURS):
    k = 0
    for strength, count in sorted(CREW_STRENGTHS.items()):
        for _ in range(count):
            k += 1
            add({
                "name": f"{colour}_{k}",
                "label": f"{COLOUR_NAMES[colour]} crew {strength}",
                "image": IMAGES[f"crew_{colour}_{strength}"],
                "type": "crew",
                "suit": colour,
                "value": 0,
                "strength": strength,
                "weight": 10 + ci * 10 + strength,
                "rank": 10 + ci * 10 + strength,
            })
    add({
        "name": f"boss_{colour}",
        "label": f"{COLOUR_NAMES[colour]} boss",
        "image": IMAGES[f"boss_{colour}"],
        "type": "boss",
        "suit": colour,
        "value": 0,
        "strength": 5,
        "weight": 10 + ci * 10 + 5,
        "rank": 10 + ci * 10 + 5,
    })

add({
    "name": "chief",
    "label": "Police chief",
    "image": IMAGES["chief"],
    "type": "chief",
    "suit": "police",
    "value": 0,
    "strength": 5,
    "weight": 60,
    "rank": 60,
})

# The turn's actions are hand cards (Ankit 2026-10-05: no button row): DRAW and DISCARD are dealt to the
# player whose turn it is, sorted first, and recalled when the turn ends. Their own set, so they never shuffle
# into the draw pile.
actions_set = {}
for aname, alabel, w in (("act_draw", "Draw a card", -2), ("act_discard", "Discard a card", -1)):
    cards.append({
        "name": aname,
        "label": alabel,
        "image": IMAGES[aname],
        "type": "action",
        "suit": "action",
        "value": 0,
        "strength": 0,
        "weight": w,
        "rank": w,
    })
    actions_set[aname] = 1

assert sum(c["value"] for c in cards) == 100
assert sum(1 for c in cards if c["type"] == "truck") == 25
assert sum(1 for c in cards if c["type"] == "crew") == 48
# every card can be hovered to see it bigger (Ankit 2026-10-05)
for c in cards:
    c["enlargeOnHover"] = True

script = {"name": "convoy_cards", "cards": cards, "sets": {"all": all_set, "actions": actions_set}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards")
