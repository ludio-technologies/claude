#!/usr/bin/env python3
"""Build game_jsons/ousted_cards.json - the Ousted deck.

Set "all": the 15 exec cards, five roles x 3 copies, every card with a UNIQUE name (cfo_1..3,
fixer_1..3, auditor_1..3, headhunter_1..3, counsel_1..3). `type` and `role` both carry the role
key: `type` so recallCards / moveCards can pull one card of a role by type, `role` for
getObjectFieldList / getCardField reads.

The 7 board moves (one card per clickable deck) each get their own set, named after the card, so
`createDeck set=<name>` builds that deck with its one card.

Sets "pool_r_<x>": one per response card, 6 identical copies (the 6-player maximum), so `dealDeck qnt 1` to
every player hands each one copy. Field `response` says what the card does (allow / challenge / block_<role>);
type `response_<x>` and role `response`, so they never match an exec.

Set "move_pool": a second copy of each move, shown in the mover's video box during their turn.

The script name stays `hostile_takeover_cards` (the game was renamed Ousted on 2026-10-10): the
staging deck c2b6a512 is PATCHed in place, never re-POSTed.

  python3 scripts/ousted/gen_ousted_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMAGES = json.load(open(os.path.join(HERE, "ousted_images.json")))
OUT = os.path.join(REPO, "game_jsons", "ousted_cards.json")
DECK_NAME = "hostile_takeover_cards"
MAX_PLAYERS = 6

# role key -> (label, weight)
ROLES = [
    ("cfo", "CFO", 1),
    ("fixer", "Fixer", 2),
    ("auditor", "Auditor", 3),
    ("headhunter", "Headhunter", 4),
    ("counsel", "Counsel", 5),
]

# move card name -> label (labels name the move fully: smart bots read labels)
MOVES = [
    ("b_income", "Income: +1 coin"),
    ("b_aid", "Aid: +2 coins"),
    ("b_tax", "Tax: +3 coins (claims CFO)"),
    ("b_hit", "Hit: pay 3 (claims Fixer)"),
    ("b_audit", "Audit: take 2 coins (claims Auditor)"),
    ("b_reshuffle", "Reshuffle (claims Headhunter)"),
    ("b_takeover", "Takeover: pay 7"),
]

# response card name -> (response, label, art alias)
RESPONSES = [
    ("r_allow", "allow", "Allow", "r_allow"),
    ("r_challenge", "challenge", "Challenge", "r_challenge"),
    ("r_block_cfo", "block_cfo", "Block as CFO", "r_block_cfo"),
    ("r_block_counsel", "block_counsel", "Block as Counsel", "r_block_counsel"),
    ("r_block_auditor", "block_auditor", "Block as Auditor", "r_block_auditor"),
    ("r_block_headhunter", "block_headhunter", "Block as Headhunter", "r_block_headhunter"),
]

cards = []
sets = {"all": {}}
for key, label, weight in ROLES:
    for i in range(1, 4):
        name = f"{key}_{i}"
        cards.append({"name": name, "label": label, "image": IMAGES[key], "type": key, "role": key,
                      "weight": weight, "enlargeOnHover": True})
        sets["all"][name] = 1

for i, (name, label) in enumerate(MOVES):
    cards.append({"name": name, "label": label, "image": IMAGES[name], "type": "move_" + name[2:],
                  "role": "move", "weight": 20 + i, "enlargeOnHover": True})
    sets[name] = {name: 1}
# a second copy of each move: dealt into the mover's video box for their turn, then back to this pool
sets["move_pool"] = {name: 1 for name, _ in MOVES}

for i, (name, response, label, art) in enumerate(RESPONSES):
    cards.append({"name": name, "label": label, "image": IMAGES[art], "type": "response_" + response,
                  "role": "response", "response": response, "weight": 10 + i, "enlargeOnHover": True})
    # dealDeck with cardNames gives the card to the FIRST target only (staging 2026-10-10), hence a pile per card
    sets["pool_" + name] = {name: MAX_PLAYERS}

script = {"name": DECK_NAME, "cards": cards, "sets": sets}
json.dump(script, open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "cards,", len(sets), "sets")
