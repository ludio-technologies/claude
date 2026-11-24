#!/usr/bin/env python3
"""Build game_jsons/contagious_cards.json — the Contagious deck (Growl retheme).

48 game cards in five kinds (Growl's 48-card count; the exact per-kind split is
not in the public rules summary, so this is our distribution):

  kind      total   base(4-5p)   +6p   +9p   icon
  sneeze      14        10        2     2    bite   (3 net = Carrier)
  sickday     12         9        2     1    wound  (3 net = out)
  vitamin      6         4        1     1    charm  (cancels a Sneeze)
  tissue       6         4        1     1    salve  (cancels a Sick Day)
  coffee      10         9        0     1    gold   (+1 point if your team wins)

Growl removes the cards marked "6+" at 4-5 players and the "9+" cards below 9
players; here that is a `tier` field (4 / 6 / 9) and one set per player count
("4".."10") so the game JSON imports `cached.set: numPlayers`.

Plus the two Night Shift cards and the Final Shift card (set "nights"), which
live in a small face-up pile in the widget and are moved into the "in play"
slot when a night falls.

Every card has a UNIQUE name (sneeze_1.., coffee_1..) so cardNames-based moves
and the per-name icon dicts in the game JSON are unambiguous. `weight` groups
hands by kind.

  python3 scripts/contagious/gen_contagious_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "contagious_images.json")))
OUT = os.path.join(REPO, "game_jsons", "contagious_cards.json")

# kind: (label, weight, base count, +6 count, +9 count)
KINDS = {
    "sneeze": ("Sneeze", 1, 10, 2, 2),
    "sickday": ("Sick Day", 2, 9, 2, 1),
    "vitamin": ("Vitamins", 3, 4, 1, 1),
    "tissue": ("Tissues", 4, 4, 1, 1),
    "coffee": ("Coffee", 5, 9, 0, 1),
}

cards = []
sets = {"all": {}, "nights": {}}
for n in range(4, 11):
    sets[str(n)] = {}

for kind, (label, weight, base, plus6, plus9) in KINDS.items():
    idx = 0
    for tier, count in ((4, base), (6, plus6), (9, plus9)):
        for _ in range(count):
            idx += 1
            name = f"{kind}_{idx}"
            cards.append({
                "name": name,
                "label": label,
                "image": IMAGES[kind],
                "type": kind,
                "tier": tier,
                "weight": weight,
            })
            sets["all"][name] = 1
            for n in range(4, 11):
                if n >= tier:
                    sets[str(n)][name] = 1

for name, label, img in (("night_1", "Night Shift", "night"), ("night_2", "Night Shift", "night"),
                         ("final_night", "Final Shift", "final_night")):
    cards.append({"name": name, "label": label, "image": IMAGES[img], "type": "night", "tier": 0, "weight": 9})
    sets["nights"][name] = 1

script = {"name": "contagious_cards", "cards": cards, "sets": sets}
json.dump(script, open(OUT, "w"), indent=1)
game_cards = [c for c in cards if c["type"] != "night"]
print("wrote", OUT, len(cards), "cards;", len(game_cards), "game cards;",
      {n: len(sets[str(n)]) for n in range(4, 11)})
