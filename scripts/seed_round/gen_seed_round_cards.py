#!/usr/bin/env python3
"""Build game_jsons/seed_round_cards.json — the Portfolio (ex-Seed Round) deck.

40 share cards in five startups (6/7/8/9/10 shares; Bloom's 5 were cut
2026-10-15), each with a UNIQUE name
(`<startup>_<i>`) so `moveCards.cardNames` is unambiguous.

Plus four action cards that live in every hand all game (Draw / Take / Invest /
Sell). ACTION_COPIES of each, more than MAX_PLAYERS, because a player who
becomes a spectator keeps theirs until they rejoin. All copies of one action
share a name, so `playableInclude.cards` can name them.

Fields: `suit` = startup id or "action" (playableExclude.suits), `type` =
startup id or the action name (recallCards.type / moveCards.cardType),
`weight` = hand order (actions first, then startups), `shares` = the
startup's total share count. Every card has enlargeOnHover.

  python3 scripts/seed_round/gen_seed_round_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "seed_round_images.json")))
OUT = os.path.join(REPO, "game_jsons", "seed_round_cards.json")

# id, display name, shares
COMPANIES = [
    ("volt", "Volt", 6),
    ("nimbus", "Nimbus", 7),
    ("forge", "Forge", 8),
    ("tidal", "Tidal", 9),
    ("orbit", "Orbit", 10),
]
ACTIONS = [("act_draw", "Draw"), ("act_take", "Take"), ("act_invest", "Invest"), ("act_sell", "Sell")]
ACTION_COPIES = 12

cards = []
all_set = {}
for idx, (name, label) in enumerate(ACTIONS):
    cards.append({
        "name": name,
        "label": label,
        "image": IMAGES[name],
        "suit": "action",
        "type": name,
        "weight": idx,
        "rank": idx,
        "shares": 0,
        "enlargeOnHover": True,
    })
    all_set[name] = ACTION_COPIES

for idx, (cid, label, shares) in enumerate(COMPANIES):
    for i in range(1, shares + 1):
        name = f"{cid}_{i}"
        cards.append({
            "name": name,
            "label": label,
            "image": IMAGES[cid],
            "suit": cid,
            "type": cid,
            "weight": idx + 10,
            "rank": idx + 1,
            "shares": shares,
            "enlargeOnHover": True,
        })
        all_set[name] = 1

script = {"name": "seed_round_cards", "cards": cards, "sets": {"all": all_set}}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards")
