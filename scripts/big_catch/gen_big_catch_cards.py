#!/usr/bin/env python3
"""Build game_jsons/big_catch_cards.json — the 29-card Big Catch deck.

Per BUILD_BRIEF_WAVE4: -10, -5, 0x3, 1x4, 2x4, 3x4, 4x3, 5x3, 10x2, 15, 20,
"?" (Mystery Crate: draw a replacement at the reveal) and "x0" (The One That
Got Away: the highest positive catch counts 0). Every card has a UNIQUE name so
`moveCards.cardNames` is always unambiguous; the game JSON registers one image
alias per card name (for createNotification.images). Sets are {cardName: count}.

Fields: type (number | question | max0), value (number; 0 on specials),
label (what the card reads), weight (sort key).

  python3 scripts/big_catch/gen_big_catch_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ASSETS = {k: v["url"] for k, v in json.load(open(os.path.join(HERE, "big_catch_assets.json"))).items()}
OUT = os.path.join(REPO, "game_jsons", "big_catch_cards.json")

# (name prefix, face alias, label, count, type, value)
SPEC = [
    ("n_m10", "c_m10", "-10", 1, "number", -10),
    ("n_m5", "c_m5", "-5", 1, "number", -5),
    ("n0", "c_0", "0", 3, "number", 0),
    ("n1", "c_1", "1", 4, "number", 1),
    ("n2", "c_2", "2", 4, "number", 2),
    ("n3", "c_3", "3", 4, "number", 3),
    ("n4", "c_4", "4", 3, "number", 4),
    ("n5", "c_5", "5", 3, "number", 5),
    ("n10", "c_10", "10", 2, "number", 10),
    ("n15", "c_15", "15", 1, "number", 15),
    ("n20", "c_20", "20", 1, "number", 20),
    ("sp_q", "c_q", "?", 1, "question", 0),
    ("sp_max0", "c_max0", "x0", 1, "max0", 0),
]


def build():
    cards, all_set, weight = [], {}, 0
    for prefix, face, label, count, ctype, value in SPEC:
        for i in range(1, count + 1):
            name = prefix if count == 1 else "%s_%d" % (prefix, i)
            weight += 1
            cards.append({
                "name": name,
                "label": label,
                "image": ASSETS[face],
                "type": ctype,
                "value": value,
                "face": face,
                "weight": weight,
            })
            all_set[name] = 1
    return {"name": "big_catch_cards", "cards": cards, "sets": {"all": all_set}}


if __name__ == "__main__":
    script = build()
    json.dump(script, open(OUT, "w"), indent=1)
    print("wrote", OUT, len(script["cards"]), "cards")
