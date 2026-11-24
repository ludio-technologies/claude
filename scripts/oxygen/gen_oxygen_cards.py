#!/usr/bin/env python3
"""Build game_jsons/oxygen_cards.json — the Oxygen deck (script.name oxygen_cards).

43 cards, one set "all":
  32 samples  s_<value>_<a|b>   two of every value 0..15; tier = value // 4 + 1
              image  = the HIDDEN tier art (t1..t4) — this is what sits on the track
              face   = the value art (v0..v15) — shown only when the sample is banked
              points = rank = value; weight = tier; type = "t1".."t4"
   5 actions   btn_dive btn_back btn_take btn_leave btn_drop (type "action"): the hand cards
   6 safe      safe_1..safe_6 (type "safe"): dealt to a videobox deck on getting back aboard

Every card name is unique so moveCards.cardNames is unambiguous.

  python3 scripts/oxygen/gen_oxygen_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "oxygen_images.json")))
OUT = os.path.join(REPO, "game_jsons", "oxygen_cards.json")

TIER_NAMES = {1: "Dust", 2: "Ore", 3: "Crystal", 4: "Core"}

cards = []
all_set = {}
for v in range(16):
    tier = v // 4 + 1
    for suffix in ("a", "b"):
        name = f"s_{v}_{suffix}"
        cards.append({
            "name": name,
            "label": f"Tier {tier} sample",
            "image": IMAGES[f"t{tier}"],
            "face": IMAGES[f"v{v}"],
            "type": f"t{tier}",
            "tierName": TIER_NAMES[tier],
            "points": v,
            "rank": v,
            "weight": tier,
        })
        all_set[name] = 1

# The turn's choices are hand cards (Ankit 2026-10-05): the player whose turn it is holds all five and the
# legal ones are playable; they pass to the next player. rank = hand order.
ACTIONS = [
    ("btn_dive", "Deeper"),
    ("btn_back", "Turn back"),
    ("btn_take", "Take it"),
    ("btn_leave", "Leave it"),
    ("btn_drop", "Drop one"),
]
for rank, (name, label) in enumerate(ACTIONS, 1):
    cards.append({
        "name": name,
        "label": label,
        "image": IMAGES[name],
        "type": "action",
        "points": 0,
        "rank": rank,
        "weight": 0,
    })
    all_set[name] = 1

# One per player (6 max): back aboard = a safe card in your camera's deck. Art = the station card.
for i in range(1, 7):
    name = f"safe_{i}"
    cards.append({
        "name": name,
        "label": "Safe",
        "image": IMAGES["station"],
        "type": "safe",
        "points": 0,
        "rank": 0,
        "weight": 0,
    })
    all_set[name] = 1

# every card can be hovered to see it bigger (Ankit 2026-10-05)
for c in cards:
    c["enlargeOnHover"] = True

script = {"name": "oxygen_cards", "cards": cards, "sets": {"all": all_set}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards")
