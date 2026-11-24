#!/usr/bin/env python3
"""Rewrite the Shark! Describe for the 2026-09 lore: you are swimming from a
stranded boat to the island, and 4 Swim cards in a row means you made it.

Reads the production Describe fields from the setup JSON given as argv[1],
keeps everything that is not lore (mechanics, tutorial link, players, duration,
tags, url), and writes game_jsons/shark_describe.json. The banner comes from
patch_shark.BANNER so the two scripts cannot drift.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch_shark import BANNER, DESCRIBE  # noqa: E402

SUMMARY = ("Your boat is stranded offshore. Swim for the island: 4 Swim cards in a row "
           "gets you to shore, but a Shark drags you back!")

OVERVIEW = (
    "Your boat is stranded offshore and the only way home is to swim for the island. "
    "Each player is dealt 5 cards. Each card is either a Swim or a Shark. About 30% of the cards are Sharks."
    "<br><br>On your turn, you are the Leader. Use at least 1 card from your hand to create a facedown deck. "
    "This deck will be passed from player to player."
    "<br><br>When a deck arrives in front of you, you can either flip the top card and add it to your swim, "
    "or you can pass the entire deck to the next player. The round ends when the facedown deck is empty "
    "or gets back to the Leader."
)

SWIM_RULES = (
    "When you flip a card and add it to your swim:<br>"
    "1. If you flip a Shark, your turn is over. The entire deck is passed to the next player.<br>"
    "2. If you flip a Shark and you already have Swim cards in your swim, the Shark drags you back to the boat: "
    "all the Swim cards and the Shark go back into your hand.<br>"
    "3. If you flip a Swim and you already have Sharks in your swim, you outswim one of them: "
    "the Swim and 1 Shark go back into your hand.<br>"
    "4. If you flip a Shark and this is the 3rd Shark in your swim, the Sharks turn on each other: "
    "all 3 Sharks go back into your hand.<br>"
    "5. If you are the Leader and the deck comes back to you, you HAVE to flip the top card."
    "<br><br>If you flip a Swim, you get another turn. You can flip another card or pass the deck to the next player."
)


def build(prod):
    desc = dict(prod["description"])
    desc["summary"] = SUMMARY
    rules = json.loads(json.dumps(prod["rules"]))
    for section in rules:
        if section["name"] == "Basic Rules":
            section["content"][0]["text"] = OVERVIEW
            section["content"][1]["title"] = "Swimming rules"
            section["content"][1]["text"] = SWIM_RULES
        elif section["name"] == "Win Conditions":
            section["content"][0]["title"] = "When a player gets 4 Swim cards in a row..."
            section["content"][0]["text"] = "... they have reached the island and win!"
    return {
        "name": prod["name"],
        "demo": False,
        "parallel": bool(prod.get("allowParallelGames", False)),
        "url": prod["url"],
        "banner": BANNER,
        "description": desc,
        "rules": rules,
        "tags": prod["tags"],
    }


if __name__ == "__main__":
    out = build(json.load(open(sys.argv[1])))
    json.dump(out, open(DESCRIBE, "w"), indent=2)
    print("wrote", DESCRIBE, "summary", len(SUMMARY), "chars")
