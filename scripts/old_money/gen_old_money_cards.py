#!/usr/bin/env python3
"""Build game_jsons/old_money_cards.json — the Old Money deck.

Three sets:
  wallet  — one player's hand: 11 money cards (1,2,3,4,6,8,10,12,15,20,25) plus
            the PASS card. The game JSON creates this set once per player each
            round (Markup's "bids" pattern), so the card names repeat across
            hands but are unique WITHIN a hand — which is all playableInclude /
            playOneCardByName need.
  status  — the 16 status cards: lux_1..lux_10 (luxury, +value), prestige_1..3
            (x2, green), fauxpas / passe / scandale (disgrace; scandale is green).
            Every status card has a unique name so moveCards.cardNames is
            unambiguous. `green` marks the 4 game-ending cards. Won cards go to
            the winner's HAND and are never playable.
  guide   — the scoring cheat-sheet, 5 copies: one dealt to every hand, never playable.

  python3 scripts/old_money/gen_old_money_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "old_money_images.json")))
OUT = os.path.join(REPO, "game_jsons", "old_money_cards.json")

MONEY_VALUES = [1, 2, 3, 4, 6, 8, 10, 12, 15, 20, 25]
LUXURIES = {
    1: "Opera Tickets", 2: "Vintage Cellar", 3: "Racehorse", 4: "Ski Chalet",
    5: "Diamond Necklace", 6: "Sports Car", 7: "Art Collection", 8: "Yacht",
    9: "Penthouse", 10: "Country Estate",
}

cards = []
wallet = {}
status = {}

cards.append({"name": "pass", "label": "Pass", "image": IMAGES["pass"], "type": "pass",
              "suit": "pass", "rank": 0, "points": 0, "green": 0, "weight": 0})
wallet["pass"] = 1
for v in MONEY_VALUES:
    name = f"money_{v}"
    cards.append({"name": name, "label": f"Money {v}", "image": IMAGES[name], "type": "money",
                  "suit": "money", "rank": v, "points": v, "green": 0, "weight": v})
    wallet[name] = 1

for v in range(1, 11):
    name = f"lux_{v}"
    cards.append({"name": name, "label": f"Luxury {v}: {LUXURIES[v]}", "image": IMAGES[name],
                  "type": "luxury", "suit": "status", "rank": v, "points": v, "green": 0, "weight": 100 + v})
    status[name] = 1
for i in range(1, 4):
    name = f"prestige_{i}"
    cards.append({"name": name, "label": "Prestige (x2)", "image": IMAGES["prestige"], "type": "prestige",
                  "suit": "status", "rank": 0, "points": 0, "green": 1, "weight": 200 + i})
    status[name] = 1
for name, label, green in (("fauxpas", "Faux Pas", 0), ("passe", "Passe (-5)", 0), ("scandale", "Scandale (1/2)", 1)):
    cards.append({"name": name, "label": label, "image": IMAGES[name], "type": "disgrace",
                  "suit": "status", "rank": 0, "points": 0, "green": green, "weight": 300})
    status[name] = 1

# the scoring cheat-sheet: one copy in every hand (Ankit 2026-10-05), never playable - it sorts last
cards.append({"name": "guide", "label": "Scoring", "image": IMAGES["guide"], "type": "guide",
              "suit": "guide", "rank": 0, "points": 0, "green": 0, "weight": 400})
guide = {"guide": 5}

# every card can be hovered to see it bigger - money, PASS, status cards and the scoring card (Ankit 2026-10-05)
for c in cards:
    c["enlargeOnHover"] = True

script = {"name": "old_money_cards", "cards": cards, "sets": {"wallet": wallet, "status": status, "guide": guide}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards;", "wallet", sum(wallet.values()), "status", sum(status.values()),
      "guide", sum(guide.values()))
