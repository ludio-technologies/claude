#!/usr/bin/env python3
"""Build game_jsons/letterbox_cards.json - Letterbox's keyboard deck (script.name letterbox_cards).

Every player holds the whole alphabet as a Wordle keyboard (Ankit 2026-10-05). Each letter comes in four
colours, one card name per colour: k_<l> black = not guessed yet, x_<l> grey = not in the word,
y_<l> yellow = in the word elsewhere, g_<l> green = found in place. After a guess the game swaps a player's
card for the letter's new colour (recall the old name, deal the new one), so the hand always holds 26 cards.

104 card names x 12 copies (maxPlayers) in the one set "keys". type = "key" (recallCards filter);
rank = QWERTY position, so a hand sorted by rank reads like a keyboard; `letter` is what playCards'
checkIfValid spells.

The typist plays their guess as five letter cards (Ankit 2026-10-05, round 3), so they hold FIVE copies of
every letter - same name, so setCardsPile stacks them into one pile per letter. Copies per name: 2 typists x 5
+ 10 other players x 1 = 20 (maxPlayers 12). A typist is dealt the 26 current names five times over (one
distinct-names dealDeck per copy, the per-player pattern proven live).

  python3 scripts/letterbox/gen_letterbox_cards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ASSETS = json.load(open(os.path.join(HERE, "letterbox_assets.json")))
OUT = os.path.join(REPO, "game_jsons", "letterbox_cards.json")

QWERTY = "qwertyuiopasdfghjklzxcvbnm"
COLOURS = {"k": "untested", "x": "not in the word", "y": "in the word", "g": "in place"}
COPIES = 2 * 5 + 10

cards, keys = [], {}
for code, meaning in COLOURS.items():
    for rank, letter in enumerate(QWERTY, 1):
        name = "%s_%s" % (code, letter)
        cards.append({
            "name": name,
            "label": "%s - %s" % (letter.upper(), meaning),
            "image": ASSETS[name]["url"],
            "type": "key",
            "letter": letter,
            "state": code,
            "rank": rank,
            "weight": rank,
        })
        keys[name] = COPIES

assert len(cards) == 104

# Halloween (2026-10-19, Letterbox's "Halloween" strings variant): the board tiles again as hw_<state>_<letter>,
# identical fields, with purple for "in place" (g) and orange for "in the word" (y); grey (x) keeps the x_ art.
# ADDED only - the "keys" set and its cards are shared with Betterbox and stay exactly as they were.
halloween = {}
for code in ("g", "y", "x"):
    for rank, letter in enumerate(QWERTY, 1):
        name = "hw_%s_%s" % (code, letter)
        cards.append({
            "name": name,
            "label": "%s - %s" % (letter.upper(), COLOURS[code]),
            "image": ASSETS[name if code != "x" else "x_" + letter]["url"],
            "type": "key",
            "letter": letter,
            "state": code,
            "rank": rank,
            "weight": rank,
        })
        halloween[name] = COPIES
assert len(cards) == 104 + 78
# Betterbox (2026-10-26): a turn with no guess fills the team's row with five untested k_x tiles ("XXXXX"); a word
# can time out on all 8 rows, so 40 copies, in both variants' sets.
TIMEOUT_TILE, TIMEOUT_COPIES = "k_x", 5 * 8
keys[TIMEOUT_TILE] = TIMEOUT_COPIES
halloween[TIMEOUT_TILE] = TIMEOUT_COPIES

# Betterbox team tiles (Ankit 2026-11-12): on the compact board the tiles' transparent corners showed the widget's
# white, so Betterbox gets its own copies of every board tile, r_<tile> on Red's half and b_<tile> on Blue's, with
# the transparent area filled in that half's board colour (betterbox_board.jpg) by a Cloudinary b_rgb transform.
# A team fills at most 4 rows x 5 = 20 cells per word, so 20 copies each. Sets "keys_teams" / "Halloween_teams".
TEAM_BG = {"r": "5C1619", "b": "122D51"}
by_name = {c["name"]: c for c in cards}
team_sets = {"keys_teams": {}, "Halloween_teams": {}}
for set_name, source in (("keys_teams", keys), ("Halloween_teams", halloween)):
    for name in source:
        if name.startswith("k_") and name != TIMEOUT_TILE:
            continue          # untested keys are the keyboard's, never on the board
        for team, bg in TEAM_BG.items():
            team_name = "%s_%s" % (team, name)
            if team_name not in by_name:
                card = dict(by_name[name], name=team_name,
                            image=by_name[name]["image"].replace("/upload/", "/upload/b_rgb:%s/" % bg, 1))
                cards.append(card)
                by_name[team_name] = card
            team_sets[set_name][team_name] = 4 * 5
assert len(team_sets["keys_teams"]) == len(team_sets["Halloween_teams"]) == 2 * (3 * 26 + 1)
json.dump({"name": "letterbox_cards", "cards": cards,
           "sets": {"keys": keys, "Halloween": halloween, **team_sets}},
          open(OUT, "w"), indent=1)
print("wrote", OUT, len(cards), "card names,", sum(keys.values()), "cards")
