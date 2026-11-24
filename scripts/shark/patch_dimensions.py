#!/usr/bin/env python3
"""At most three rows of cards on the central widget, for any player count.

Each player owns five consecutive decks (`d<i>_0..d<i>_4`), and the widget used
to give every player a row of their own: `[numPlayers, 5]`, so six players
meant six rows. Ludio now packs decks closer together, so from four players up
the grid is ten columns wide and two players share a row, the way Rat in the
Kitchen lays it out. `dimensions` is `[rows, cols]` and fills row by row.

Pulls live production and writes the repo copy. Idempotent.

  python3 scripts/shark/patch_dimensions.py
"""
import json
import urllib.request

from patch_shark import GAME

PROD = "https://try.ludio.gg/api/setup/99ee7dc0-ea36-4d93-a709-91e018f8fa29"
PER_PLAYER = 5


def dims(n):
    if n <= 3:
        return [n, PER_PLAYER]
    per_row = -(-n // 3) if n > 6 else 2  # 2 players a row up to 6, then widen
    return [-(-n // per_row), per_row * PER_PLAYER]


if __name__ == "__main__":
    with urllib.request.urlopen(PROD, timeout=90) as r:
        g = json.load(r)["raw"]
    entry = next(e for e in g["beforeLoopActions"][1]["saveValueInCache"]
                 if e["name"] == "dimensions")
    entry["value"] = {k: dims(int(k)) for k in entry["value"]}
    print(entry["value"])
    json.dump(g, open(GAME, "w"), indent=2)
