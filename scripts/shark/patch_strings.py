#!/usr/bin/env python3
"""Bring the in-game copy in line with the swim-to-the-island lore.

Keys are kept (they are referenced all over the gameLoop); only the values
change. The deck's swimmer card is relabelled "Swim" to match its art.
Idempotent – run after patch_shark.py on a fresh pull.
"""
import json

from patch_shark import DECK, GAME

STRINGS = {
    "yourTurnFlipOr": "Your Turn \u2013 Flip or Pass",
    "beTheFirstPlayer": "Your boat is stranded offshore! Be the first to string together <b>4 Swim cards</b> and reach the island – while dodging the Sharks lurking in the deck!",
    "whenTheDeckReaches": "When the deck reaches you, either <b>Flip</b> its top card into your swim, or <b>Pass</b> the deck to the next player. Flipping is how you get closer to the island – but the card might be a Shark!",
    "ifASharkLands": "If a <b>Shark</b> shows up in your swim, it drags you back to the boat – <b>every Swim card</b> you've collected is lost!",
    "beachRules": "Swimming Rules",
    "aHumanChasesAway": "A <b>Swim card</b> outswims <b>1 Shark</b> already in your swim. And if <b>3 Sharks</b> ever pile up together, they turn on each other and all get cleared away.",
    "firstTo4Humans": "First to the Island Wins!",
    "get4HumansOnto": "String together <b>4 Swim cards</b> at once to reach the island and the game is yours. Good luck – and watch out for fins! 🦈",
    "ofThemAreSharks": "<b>($1)</b> of them are Sharks and <b>($2)</b> of them are Swim cards!",
    "congratsOnOpeningA": "Congrats on reaching the island in one piece!",
}

if __name__ == "__main__":
    g = json.load(open(GAME))
    s = g["gameInitOptions"]["strings"]["Default"]
    missing = [k for k in STRINGS if k not in s]
    assert not missing, missing
    s.update(STRINGS)
    for grp in g["gameLoop"]:
        if isinstance(grp, dict) and grp.get("name") == "Tutorial: Beach Rules":
            grp["name"] = "Tutorial: Swimming Rules"
    json.dump(g, open(GAME, "w"), indent=2)

    d = json.load(open(DECK))
    for c in d["cards"]:
        if c["name"] == "human":
            c["label"] = "Swim"
    json.dump(d, open(DECK, "w"), indent=2)
    print("strings:", len(STRINGS), "updated; human card label -> Swim")
