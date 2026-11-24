#!/usr/bin/env python3
"""Build game_jsons/kryptonite_cards.json — the 90-card Kryptonite deck.

Six colours x 0-14, every card with a UNIQUE name (<colour>_<rank>). Fields:
  suit   = colour id (green/blue/red/purple/orange/pink)
  rank   = 0..14
  weight = colourIndex*15 + rank, so `dealDeck sortBy weight asc` groups a
           hand by colour and then by number

Sets follow Sticheln's per-player-count subsets (15 cards per player):
  p3: 0-8  in 5 colours (45)      p4: 0-11 in 5 colours (60)
  p5: 0-14 in 5 colours (75)      p6: 0-14 in 6 colours (90)
plus "all" (90). The game JSON picks the set with formatString "p($1)" on
numPlayers (Braggart pattern) and re-creates the deck when the roster changes.

  python3 scripts/kryptonite/gen_kryptonite_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "kryptonite_images.json")))
OUT = os.path.join(REPO, "game_jsons", "kryptonite_cards.json")

COLOURS = ["green", "blue", "red", "purple", "orange", "pink"]
DISPLAY = {"green": "Green", "blue": "Blue", "red": "Red", "purple": "Purple",
           "orange": "Orange", "pink": "Pink"}
# players -> (max rank, number of colours)
SUBSETS = {3: (8, 5), 4: (11, 5), 5: (14, 5), 6: (14, 6)}

cards = []
sets = {"all": {}}
for n in SUBSETS:
    sets[f"p{n}"] = {}

for ci, colour in enumerate(COLOURS):
    for rank in range(0, 15):
        name = f"{colour}_{rank}"
        cards.append({
            "name": name,
            "label": f"{DISPLAY[colour]} {rank}",
            "image": IMAGES[name],
            "type": "kryptonite",
            "suit": colour,
            "rank": rank,
            "weight": ci * 15 + rank,
        })
        sets["all"][name] = 1
        for n, (max_rank, n_colours) in SUBSETS.items():
            if ci < n_colours and rank <= max_rank:
                sets[f"p{n}"][name] = 1

for n in SUBSETS:
    assert len(sets[f"p{n}"]) == 15 * n, (n, len(sets[f"p{n}"]))

script = {"name": "kryptonite_cards", "cards": cards, "sets": sets}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards;", {k: len(v) for k, v in sets.items()})
