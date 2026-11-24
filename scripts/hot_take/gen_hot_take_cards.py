#!/usr/bin/env python3
"""Generate game_jsons/hot_take_cards.json — the Hot Take award deck.

45 award titles from new_games_2026/content/hot_take.json (top-level `awards`),
each present COPIES times (unique card names award_NN_a / award_NN_b) so the
draw pile holds 90 cards: 12 players x 5 in hand = 60, plus up to 22 given per
round, and given cards are recycled from the discard by the game.

Card fields: name, label (the award title), image (Cloudinary face from
gen_hot_take_images.py), type "award", points (1-6), weight (= points, so hands
sort cheapest-left).

  python3 scripts/hot_take/gen_hot_take_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(HERE, "hot_take_assets.json")
OUT = os.path.join(ROOT, "game_jsons", "hot_take_cards.json")

COPIES = ("a", "b")


def main():
    assets = json.load(open(ASSETS))
    faces = sorted(k for k in assets if k.startswith("award_"))
    cards, sets = [], {}
    for alias in faces:
        a = assets[alias]
        for suffix in COPIES:
            name = "%s_%s" % (alias, suffix)
            cards.append({
                "name": name,
                "label": a["title"],
                "image": a["url"],
                "type": "award",
                "points": int(a["points"]),
                "weight": int(a["points"]),
            })
            sets[name] = 1
    script = {"name": "hot_take_cards", "cards": cards, "sets": {"all": sets}}
    json.dump(script, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    total = sum(c["points"] for c in cards)
    print("wrote %s: %d cards (%d titles x %d), %d points total, mean %.2f" % (
        os.path.relpath(OUT, ROOT), len(cards), len(faces), len(COPIES), total, total / len(cards)))


if __name__ == "__main__":
    main()
