#!/usr/bin/env python3
"""Build game_jsons/pickle_cards.json — the 63-card Pickle deck.

Ranks 1-15, no suits. Distribution (63 cards):
  ranks 1-7  x5 each = 35
  ranks 8-11 x4 each = 16
  ranks 12-15 x3 each = 12
Every card has a UNIQUE name (pickle_<rank>_<copy>) so playableInclude.cards
and moveCards.cardNames are always unambiguous; copies of a rank share one face
image. `rank` and `weight` both equal the rank (hands deal sorted by weight).

  python3 scripts/pickle/gen_pickle_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "pickle_images.json")))
OUT = os.path.join(REPO, "game_jsons", "pickle_cards.json")

COPIES = {r: 5 for r in range(1, 8)}
COPIES.update({r: 4 for r in range(8, 12)})
COPIES.update({r: 3 for r in range(12, 16)})
assert sum(COPIES.values()) == 63

cards = []
all_set = {}
for rank in range(1, 16):
    for i in range(1, COPIES[rank] + 1):
        name = f"pickle_{rank}_{i}"
        cards.append({
            "name": name,
            "label": str(rank),
            "image": IMAGES[f"pickle_{rank:02d}"],
            "type": "pickle",
            "rank": rank,
            "weight": rank,
        })
        all_set[name] = 1

script = {"name": "pickle_cards", "cards": cards, "sets": {"all": all_set}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards;", {r: COPIES[r] for r in COPIES})
