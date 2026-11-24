#!/usr/bin/env python3
"""Build game_jsons/triplets_cards.json — the 36-card Triplets deck.

Numbers 1-12, three of each. Every card has a UNIQUE name (c01_a, c01_b,
c01_c, ... c12_c) so `cardNames` on moveCards / recallCards is unambiguous.
`weight` == `rank` == the number, so `dealDeck sortBy weight asc` keeps hands
sorted low-to-high. One set: "all".

  python3 scripts/triplets/gen_triplets_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "triplets_images.json")))
OUT = os.path.join(REPO, "game_jsons", "triplets_cards.json")

ANIMALS = {1: "chick", 2: "duckling", 3: "piglet", 4: "lamb", 5: "kitten", 6: "puppy",
           7: "bunny", 8: "calf", 9: "foal", 10: "fawn", 11: "cub", 12: "owlet"}

cards = []
all_set = {}
for n in range(1, 13):
    for suffix in "abc":
        name = f"c{n:02d}_{suffix}"
        cards.append({
            "name": name,
            "label": str(n),
            "image": IMAGES[f"n{n}"],
            "type": "number",
            "description": ANIMALS[n],
            "rank": n,
            "weight": n,
            "points": n,
            "enlargeOnHover": True,
        })
        all_set[name] = 1

script = {"name": "triplets_cards", "cards": cards, "sets": {"all": all_set}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards")
