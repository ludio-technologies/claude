#!/usr/bin/env python3
"""Build game_jsons/brain_freeze_cards.json — the Brain Freeze deck.

Two kinds of card, every one with a UNIQUE name:
  <flavour>_<n>        40 flavour cards, 4 flavours x 1-10   (type "flavour")
      suit = flavour id, rank = 1..10, weight = flavourIndex*10 + rank so
      `dealDeck sortBy weight asc` groups a hand by flavour then number.
  scoop_<flavour>_<k>  24 scoop cards, 4 flavours x 6         (type "scoop")
      k = 1..6; the 6th of each flavour is the FANCY scoop (value 2, others 1).
      They never enter a hand: they sit in the tub decks and move to the
      winner's cone (videobox deck) one at a time, in k order.

  cone_<counts>        35 video-box cards (type "cone"): every 1-3 scoop cone + cone_freeze

Sets: "cards" (the 40 playing cards), "scoops" (the 24 scoops), "cones" (35), "all".
The game JSON imports the deck three times: set "cards" (local name = script name),
set "scoops" with customName "scoops" and set "cones" with customName "cones".

  python3 scripts/brain_freeze/gen_brain_freeze_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "brain_freeze_images.json")))
OUT = os.path.join(REPO, "game_jsons", "brain_freeze_cards.json")

FLAVOURS = ["strawberry", "mint", "blueberry", "mango"]
DISPLAY = {"strawberry": "Strawberry", "mint": "Mint", "blueberry": "Blueberry", "mango": "Mango"}
SCOOPS_PER_TUB = 6

cards = []
sets = {"all": {}, "cards": {}, "scoops": {}}

for fi, flavour in enumerate(FLAVOURS):
    for rank in range(1, 11):
        name = f"{flavour}_{rank}"
        cards.append({
            "name": name,
            "label": f"{DISPLAY[flavour]} {rank}",
            "image": IMAGES[name],
            "type": "flavour",
            "suit": flavour,
            "rank": rank,
            "weight": fi * 10 + rank,
        })
        sets["all"][name] = 1
        sets["cards"][name] = 1
    for k in range(1, SCOOPS_PER_TUB + 1):
        name = f"scoop_{flavour}_{k}"
        fancy = k == SCOOPS_PER_TUB
        cards.append({
            "name": name,
            "label": f"Fancy {DISPLAY[flavour]} scoop (x2)" if fancy else f"{DISPLAY[flavour]} scoop",
            "image": IMAGES[name],
            "type": "scoop",
            "suit": flavour,
            "rank": k,
            "value": 2 if fancy else 1,
            "weight": 100 + fi * 10 + k,
        })
        sets["all"][name] = 1
        sets["scoops"][name] = 1

# Cone cards: exactly one sits in a player's video box and shows every scoop they hold.
# cone_<s><m><b><g> = scoop counts per flavour (FLAVOURS order), 1-3 in total; flavours
# may repeat, so 34 multisets; plus cone_freeze for a 4th scoop.
sets["cones"] = {}
for name in sorted(k for k in IMAGES if k.startswith("cone_")):
    if name == "cone_freeze":
        label, counts = "Brain freeze!", None
    else:
        counts = [int(ch) for ch in name[len("cone_"):]]
        label = "Cone: " + ", ".join(f"{n} {DISPLAY[f].lower()}" for f, n in zip(FLAVOURS, counts) if n)
    cards.append({"name": name, "label": label, "image": IMAGES[name], "type": "cone", "weight": 200})
    sets["all"][name] = 1
    sets["cones"][name] = 1

assert len(sets["cards"]) == 40 and len(sets["scoops"]) == 24 and len(sets["cones"]) == 35 and len(cards) == 99

script = {"name": "brain_freeze_cards", "cards": cards, "sets": sets}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards;", {k: len(v) for k, v in sets.items()})
