#!/usr/bin/env python3
"""Build game_jsons/odometer_cards.json — the 54-card Odometer deck.

Digits 1-9 in six colours (red, blue, green, yellow, purple, orange), one copy
of each. Every card carries:

  rank    the digit 1-9            (sortDeck / value display)
  suit    the colour name          (homogeneity test in the preHandler)
  weight  suit block*10 + digit    (hands deal sorted by weight DESC -> grouped by
                                    colour in HAND_ORDER, highest digit first in each;
                                    Ankit 2026-10-11, players asked for suits over numbers)
  pow     10 ** digit              (set value: for sets of equal size, the sum
                                    of 10^digit orders exactly like the
                                    "digits in descending order" number that
                                    the rules describe, because digits are 1-9
                                    and a set never exceeds 9 cards)

  python3 scripts/odometer/gen_odometer_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "odometer_images.json")))
OUT = os.path.join(REPO, "game_jsons", "odometer_cards.json")

COLOURS = ["red", "blue", "green", "yellow", "purple", "orange"]   # same order as the image generator
# how a hand reads left to right: red first, then yellow, ... (each highest to lowest)
HAND_ORDER = ["red", "yellow", "green", "blue", "purple", "orange"]

cards = []
all_set = {}
for ci, colour in enumerate(COLOURS):
    for num in range(1, 10):
        name = f"o_{num}_{colour}"
        cards.append({
            "name": name,
            "label": f"{colour.capitalize()} {num}",   # smart bots read the label: it must carry the colour
            "image": IMAGES[name],
            "type": "digit",
            "rank": num,
            "suit": colour,
            "weight": (len(HAND_ORDER) - 1 - HAND_ORDER.index(colour)) * 10 + num,
            "pow": 10 ** num,
        })
        all_set[name] = 1

assert len(cards) == 54
script = {"name": "odometer_cards", "cards": cards, "sets": {"all": all_set}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards")
