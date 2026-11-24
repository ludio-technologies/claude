#!/usr/bin/env python3
"""Build game_jsons/nothing_to_declare_cards.json - the Nothing to Declare deck.

Sets:
  goods        - 170 goods cards: four legal souvenirs and four contraband items (Sheriff of Nottingham's
                 proportions, scaled to ~0.85). Same-named copies; the game moves them by `type`, never by name.
  keep         - the KEEP action card (swap nothing), one per traveler during the swap.
  verdict      - OPEN IT + WAVE THROUGH, dealt to the Customs Officer for the inspection.
  guide        - the price list, one in every hand, never playable.
  declare_<x>  - one DECLARE card per legal souvenir: the board's declaration piles.

Card fields the game reads: type (the good / action alias), suit (legal | contraband | action | guide |
declare), points (= worth, so getCardsScore sums a stand), penalty (the fine), weight (hand order).

  python3 scripts/nothing_to_declare/gen_ntd_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "ntd_images.json")))
OUT = os.path.join(REPO, "game_jsons", "nothing_to_declare_cards.json")

# alias -> (name, legal?, worth, fine, copies)
GOODS = {
    "bears": ("Teddy Bears", True, 2, 2, 40),
    "chocolate": ("Chocolate", True, 3, 3, 30),
    "coffee": ("Coffee", True, 3, 3, 30),
    "syrup": ("Maple Syrup", True, 4, 4, 20),
    "eggs": ("Surprise Eggs", False, 6, 4, 18),
    "cigars": ("Cuban Cigars", False, 7, 4, 17),
    "lizards": ("Exotic Lizards", False, 8, 4, 10),
    "fireworks": ("Fireworks", False, 9, 4, 5),
}
BONUS = {"bears": (20, 10), "chocolate": (15, 10), "coffee": (15, 10), "syrup": (10, 5)}

cards, sets = [], {"goods": {}}
for i, (alias, (name, legal, worth, fine, copies)) in enumerate(GOODS.items()):
    kind = "legal" if legal else "contraband"
    cards.append({"name": alias, "label": name, "image": IMG[alias],
                  "type": alias, "suit": kind, "rank": worth, "points": worth, "penalty": fine, "weight": i + 1})
    sets["goods"][alias] = copies

for alias, label, weight in (("keep", "KEEP", 0), ("open", "OPEN IT", 0),
                             ("wave", "WAVE THROUGH", 0)):
    cards.append({"name": alias, "label": label, "image": IMG[alias], "type": alias, "suit": "action",
                  "rank": 0, "points": 0, "penalty": 0, "weight": weight})
sets["keep"] = {"keep": 6}
sets["verdict"] = {"open": 1, "wave": 1}

cards.append({"name": "guide", "label": "Price list", "image": IMG["guide"], "type": "guide", "suit": "guide",
              "rank": 0, "points": 0, "penalty": 0, "weight": 99})
sets["guide"] = {"guide": 6}

# the Officer's badge: sits in the Officer's suitcase slot for the round
cards.append({"name": "badge", "label": "Customs Officer", "image": IMG["officer_desk"], "type": "badge",
              "suit": "badge", "rank": 0, "points": 0, "penalty": 0, "weight": 98})
sets["badge"] = {"badge": 1}

# bribe cards $0-$150: the offered bribe sits face up in the traveler's video box during the verdict
BRIBE_MAX = 150
for n in range(BRIBE_MAX + 1):
    cards.append({"name": "bribe_%d" % n, "label": "Bribe $%d" % n if n else "No bribe", "image": IMG["bribe_%d" % n],
                  "type": "bribe", "suit": "bribe", "rank": n, "points": 0, "penalty": 0, "weight": 97})
sets["bribes"] = {"bribe_%d" % n: 1 for n in range(BRIBE_MAX + 1)}

for alias, (most, second) in BONUS.items():
    name = GOODS[alias][0]
    cards.append({"name": "declare_" + alias, "label": name,
                  "image": IMG["declare_" + alias], "type": "declare", "suit": "declare",
                  "rank": 0, "points": 0, "penalty": 0, "weight": 50})
    sets["declare_" + alias] = {"declare_" + alias: 1}

for c in cards:
    c["enlargeOnHover"] = True

script = {"name": "nothing_to_declare_cards", "cards": cards, "sets": sets}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards;", {k: sum(v.values()) for k, v in sets.items()})
