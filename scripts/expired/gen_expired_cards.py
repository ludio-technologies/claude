#!/usr/bin/env python3
"""Build game_jsons/expired_cards.json — the 18-card Expired deck.

Every card has a UNIQUE name (fresh_1..8, double_1..2, ice_1..4, expired_1..4)
so `moveCards.cardNames` is always unambiguous. Sets are {cardName: count}.
The 2-3 player adjustment (remove 2 Fresh) is done in the game JSON by benching
fresh_7 + fresh_8, so the deck has a single set: "all".

  python3 scripts/expired/gen_expired_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "expired_images.json")))
OUT = os.path.join(REPO, "game_jsons", "expired_cards.json")

# type -> (label, count, points, ice, expired, weight)
TYPES = [
    ("fresh",   "Fresh Milk",  8, 1, 0, 0, 1),
    ("double",  "Double Milk", 2, 2, 0, 0, 2),
    ("ice",     "Ice",         4, 0, 1, 0, 3),
    ("expired", "Expired",     4, 0, 0, 1, 4),
]

cards = []
all_set = {}
for t, label, count, points, ice, expired, weight in TYPES:
    for i in range(1, count + 1):
        name = f"{t}_{i}"
        cards.append({
            "name": name,
            "label": label,
            "image": IMAGES[t],
            "type": t,
            "points": points,
            "ice": ice,
            "expired": expired,
            "weight": weight,
        })
        all_set[name] = 1

script = {"name": "expired_cards", "cards": cards, "sets": {"all": all_set}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards")
