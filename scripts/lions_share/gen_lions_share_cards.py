#!/usr/bin/env python3
"""Build game_jsons/lions_share_cards.json — the Lion's Share deck.

  Heist cards  c<k>_<n>   k = colour 0-7 (Gold, Ruby, Emerald, Sapphire, Amber,
                          Violet, Coral, Slate), n = 1-6. Fields: colour, num,
                          weight (= n, so hands sort 1..6).
  Money tokens tok_<v>    v = 1-10. Fields: value, tokenColour (odd = green,
                          even = purple), weight.

Every card has a UNIQUE name so moveCards.cardNames is unambiguous.
Sets (all {cardName: count}):
  all      every card (imported once into heist_pile / token_all)
  heist    the 48 Heist cards
  tokens   the 10 money tokens
  c0..c7   one colour's six Heist cards (kept for tooling; the game JSON
           imports "heist" and routes colours by cardNames)

  python3 scripts/lions_share/gen_lions_share_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "lions_share_images.json")))
OUT = os.path.join(REPO, "game_jsons", "lions_share_cards.json")

COLOUR_NAMES = ["Gold", "Ruby", "Emerald", "Sapphire", "Amber", "Violet", "Coral", "Slate"]

cards = []
sets = {"all": {}, "heist": {}, "tokens": {}}
for k, cname in enumerate(COLOUR_NAMES):
    sets[f"c{k}"] = {}
    for n in range(1, 7):
        name = f"c{k}_{n}"
        cards.append({
            "name": name,
            "label": f"{cname} {n}",
            "image": IMAGES[f"heist_{k}_{n}"],
            "type": "heist",
            "colour": k,
            "num": n,
            "weight": n,
        })
        sets["all"][name] = 1
        sets["heist"][name] = 1
        sets[f"c{k}"][name] = 1

for v in range(1, 11):
    name = f"tok_{v}"
    cards.append({
        "name": name,
        "label": f"Money {v}",
        "image": IMAGES[name],
        "type": "token",
        "value": v,
        "tokenColour": "green" if v % 2 == 1 else "purple",
        "weight": v,
    })
    sets["all"][name] = 1
    sets["tokens"][name] = 1

script = {"name": "lions_share_cards", "cards": cards, "sets": sets}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards")
