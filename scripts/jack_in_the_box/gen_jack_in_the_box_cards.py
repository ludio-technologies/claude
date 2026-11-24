#!/usr/bin/env python3
"""Build game_jsons/jack_in_the_box_cards.json — the Jack in the Box deck.

58 cards in five sets:
  main    46  Nope x5, Attack x4, Skip x4, Favour x4, Shuffle x4, Peek x5,
              five toys (Teddy, Robot, Duck, Dino, Rocket) x4 each
  springs  4  Spring (the game seeds numPlayers-1 of them into the box)
  locks    6  Lock (one per player, the spares go back into the box)
  pass     1  DRAW - the single "end your turn" card the engine hands to the
              player whose turn it is (Grunt's pass-card pattern)
  button   1  NOPE? - the face of the Nope deck on the table (click it to play a Nope)

Every card has a UNIQUE name (nope_3, teddy_2, spring_1, draw) so
playableInclude.cards, moveCards.cardNames and recallCards.cardNames are
unambiguous. Fields: type = kind (recallCards / moveCards filter on `type`),
kind (what the game logic reads), weight (hand sort: DRAW first, then Lock,
Nope, the action cards, the toys grouped, Spring last).

  python3 scripts/jack_in_the_box/gen_jack_in_the_box_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "jack_in_the_box_images.json")))
OUT = os.path.join(REPO, "game_jsons", "jack_in_the_box_cards.json")

# kind -> (label, copies, weight, set)
SPEC = [
    ("draw", "DRAW - end your turn", 1, 0, "pass"),
    ("lock", "Lock", 6, 1, "locks"),
    ("nope", "Nope", 5, 2, "main"),
    ("attack", "Attack", 4, 3, "main"),
    ("skip", "Skip", 4, 4, "main"),
    ("favour", "Favor", 4, 5, "main"),
    ("shuffle", "Shuffle", 4, 6, "main"),
    ("peek", "Peek", 5, 7, "main"),
    ("teddy", "Teddy", 4, 10, "main"),
    ("robot", "Robot", 4, 11, "main"),
    ("duck", "Duck", 4, 12, "main"),
    ("dino", "Dino", 4, 13, "main"),
    ("rocket", "Rocket", 4, 14, "main"),
    ("spring", "Spring", 4, 20, "springs"),
    # the face of the NOPE deck on the table (clicked to play a Nope), never dealt
    ("nope_btn", "NOPE?", 1, 30, "button"),
]

cards = []
sets = {"main": {}, "springs": {}, "locks": {}, "pass": {}, "button": {}}
for kind, label, copies, weight, set_name in SPEC:
    for i in range(1, copies + 1):
        name = kind if kind in ("draw", "nope_btn") else f"{kind}_{i}"
        cards.append({
            "name": name,
            "label": label,
            "image": IMAGES[kind],
            "type": kind,
            "kind": kind,
            "weight": weight,
            "enlargeOnHover": True,     # the rule text is small (Ankit 2026-10-05)
        })
        sets[set_name][name] = 1

assert len(cards) == 58 and len({c["name"] for c in cards}) == 58
assert len(sets["main"]) == 46 and len(sets["springs"]) == 4 and len(sets["locks"]) == 6 and len(sets["pass"]) == 1

# Halloween (2026-10-19): the same 58 cards as hw_<name> in five "Halloween ..." sets - identical type / kind /
# weight / enlargeOnHover, so the game plays the same; new image, and the toys are relabelled to match their art
# (gen_jack_in_the_box_halloween_images.py). Loaded by the game's "Halloween" strings variant.
HW_TOY_LABELS = {"teddy": "Ghost", "robot": "Owl", "duck": "Bat", "dino": "Wolf", "rocket": "Spider"}
HW_SET = {"main": "Halloween", "springs": "Halloween springs", "locks": "Halloween locks",
          "pass": "Halloween pass", "button": "Halloween button"}
set_of = {n: s for s, members in sets.items() for n in members}
for c in list(cards):
    hw = dict(c, name="hw_" + c["name"], image=IMAGES["hw_" + c["kind"]],
              label=HW_TOY_LABELS.get(c["kind"], c["label"]))
    cards.append(hw)
    sets.setdefault(HW_SET[set_of[c["name"]]], {})[hw["name"]] = 1
assert len(cards) == 116 and len({c["name"] for c in cards}) == 116
script = {"name": "jack_in_the_box_cards", "cards": cards, "sets": sets}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards;", {k: len(v) for k, v in sets.items()})
