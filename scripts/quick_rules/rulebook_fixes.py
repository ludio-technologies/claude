#!/usr/bin/env python3
"""Rulebook corrections approved by Ankit (2026-11-24), each checked against the live
game JSON. Exact-text replacements inside one rulebook section.

    rulebook_fixes.py plan <out.js>   back up prod rules, write the page JS that applies them
    rulebook_fixes.py verify          after applying: only these edits changed on prod
    rulebook_fixes.py repo            apply the same edits to repo describe JSONs
"""
import json, sys, time, glob, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
index = {r["slug"]: r for r in json.load(open(HERE / "cache/dossiers/_index.json"))}
T, X = "title", "text"
# slug -> [(old title, field, old, new)]
FIX = {
    "roundabout": [  # live: bidLo/bidHi and both +4; hard 4, soft 2, else -distance; pool 1,1,2,2,3,3,4,4
        ("Bidding", X, "Bid cards show a number (1, 2, 3, or 4) or a range (1-2, 2-3, 3-4). The numbers come from a shared pool — you can only bid if all the numbers on your card are still available.",
         "Bid cards show a number (1, 2, 3, or 4), which is a hard bid, or a range (1-2, 2-3, 3-4), which is a soft bid. Every bid also covers its numbers plus 4, so a bid of 3 is also met with 7 tricks, and a bid of 2-3 is also met with 6 or 7.<br><br>The numbers come from a shared pool in which each number can be used twice — you can only bid if all the numbers on your card are still available."),
        ("Scoring", X, "After all 9 tricks, you score points equal to the number of tricks you won — but only if your trick count falls within your bid range. Miss your bid and you score 0.",
         "After all 9 tricks:<br>- If you met a hard bid, you score 4 points.<br>- If you met a soft bid, you score 2 points.<br>- If you missed your bid, you lose 1 point for each trick you were away from the closest number your bid covers."),
    ],
    "one_more_step": [  # live: 4 caves; scaleFactor = 1 + floor(staying / 8)
        ("Winning", X, "Once all 5 caves have been explored", "Once all 4 caves have been explored"),
        ("Treasure distribution", X, "the values fall between between 3 * floor(# players / 8) and 17 * floor(# players / 8)",
         "the values fall between 3 * (1 + floor(# players / 8)) and 17 * (1 + floor(# players / 8))"),
    ],
    "stockings": [  # live: no round limit, host vote after every round
        ("Scoring", X, "The player with the lowest score after 4 rounds wins.", "The player with the lowest score at the end of the game wins."),
        ("The game ends after 3 rounds", X, "The player with the fewest points wins.",
         "After each round, the host chooses whether to play another round (keeping or resetting the scores) or to end the game. When the game ends, the player with the fewest points wins."),
        ("The game ends after 3 rounds", T, "The game ends after 3 rounds", "The host decides when the game ends"),
    ],
    "wisecrack": [  # live: each answer gets 10 x its votes
        ("Overview", X, "The answer(s) that gets the most votes wins, and the player(s) who submitted the winning answer(s) gets points.",
         "The answer that gets the most votes wins, but both players score points for the votes their answers get (see Scoring)."),
    ],
    "bs": [  # live: 7 second window; isLie = any played card's rank differs
        ("Overview", X, "within the 5-second time limit", "within the 7-second time limit"),
        ("Overview", X, "If someone correctly calls BS and all the cards you played did not match the desired, you take back",
         "If someone calls BS and any of the cards you played did not match the desired rank, you take back"),
        ("Overview", X, "If someone incorrectly calls BS, they take", "If all your cards did match, the player who called BS takes"),
    ],
    "caption_contraption": [  # live: the drawing tools include an eraser
        ("Overview", X, "They must draw a picture matching the prompt - there is no way to erase!", "They must draw a picture matching the prompt."),
    ],
    "contour": [
        ("Color-coding", X, "the color of the market they draw with", "the color of the marker they draw with"),
        ("Voting for the Con Artist", X, "After the word is guessed, there is a 3-minute vote", "After the drawing is done, there is a 3-minute vote"),
    ],
    "extreme_rainbow_blackjack": [  # live prompt: HIT or STAY; label/text say One More, card art says ONE & DONE
        ("Overview", X, "Every turn each player chooses Hit or Stop.", "Every turn each player chooses Hit or Stay."),
        ("Overview", X, "The round ends when everyone busts or stops", "The round ends when everyone busts or stays"),
        ("Special Cards: Modifiers", X, "busted or already stopped are safe", "busted or already stayed are safe"),
        ("Special Cards: Actions", X, "One More - the player you pick is dealt one more card and is then forced to stop.",
         "One More (the card reads One & Done) - the player you pick is dealt one more card and is then forced to Stay."),
        ("Special Cards: Actions", X, "Once you have stopped - or busted - nobody", "Once you have stayed - or busted - nobody"),
        ("Special Cards: Actions", X, "Stopping keeps you safe.", "Staying keeps you safe."),
        ("Not choosing Hit or Stop", T, "Not choosing Hit or Stop", "Not choosing Hit or Stay"),
        ("Not taking special card actions", X, "for the Stop/Flip action", "for an action card"),
    ],
}


def get(slug):
    d = json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup/" + index[slug]["id"]))
    return {k: d[k] for k in d if k != "creator"}


def apply(rules, fixes):
    rules = json.loads(json.dumps(rules))
    cells = [(c["title"], c) for r in rules for c in r["content"]]  # original titles
    for title, field, old, new in fixes:
        hit = [c for t, c in cells if t == title]
        assert len(hit) == 1 and hit[0][field].count(old) == 1, (title, field, old, len(hit))
        hit[0][field] = hit[0][field].replace(old, new)
    return rules


def backup_path():
    return sorted(glob.glob(str(HERE / "rules_backup_corrections_*.json")))[-1]


cmd = sys.argv[1]
if cmd == "plan":
    bk, js = {}, []
    for slug, fixes in FIX.items():
        s = get(slug)
        bk[slug] = {"id": s["id"], "name": s["name"], "rules": s["rules"], "fields": {k: v for k, v in s.items() if k not in ("rules", "updatedAt")}}
        js.append({"id": s["id"], "n": s["name"], "old": s["rules"], "rules": apply(s["rules"], fixes)})
    stamp = time.strftime("%Y%m%d_%H%M%S")
    slim = {k: {x: v[x] for x in ("id", "name", "rules")} for k, v in bk.items()}
    (HERE / f"rules_backup_corrections_{stamp}.json").write_text(json.dumps(slim, indent=1, ensure_ascii=False))
    (HERE / "cache" / "rules_fields.json").write_text(json.dumps({k: v["fields"] for k, v in bk.items()}))
    fixes = [{"id": index[g]["id"], "n": bk[g]["name"], "f": [list(x) for x in FIX[g]]} for g in FIX]
    Path(sys.argv[2]).write_text(json.dumps(fixes, ensure_ascii=False))
    print("backup saved;", len(js), "games,", sum(map(len, FIX.values())), "edits, all texts matched exactly once")
elif cmd == "verify":
    bk, fields = json.load(open(backup_path())), json.load(open(HERE / "cache" / "rules_fields.json"))
    for slug, fixes in FIX.items():
        s = get(slug)
        state = "APPLIED" if s["rules"] == apply(bk[slug]["rules"], fixes) else "UNCHANGED" if s["rules"] == bk[slug]["rules"] else "DIFFERENT"
        other = [k for k, v in fields[slug].items() if s.get(k) != v]
        print(f"{slug:28s} rules {state}; other fields changed: {other}")
elif cmd == "repo":
    for f in ["new_games_2026/templates/wisecrack_describe.json", "new_games_2026/templates/caption_contraption_describe.json",
              "game_jsons/rainbow_blackjack_naughty_describe.json"]:
        slug = {"wisecrack": "wisecrack", "caption": "caption_contraption", "rainbow": "extreme_rainbow_blackjack"}[Path(f).name.split("_")[0]]
        t = open(REPO / f, encoding="utf-8").read()
        n = 0
        for title, field, old, new in FIX[slug]:
            for a, b in {(old, new), (json.dumps(old)[1:-1], json.dumps(new)[1:-1])}:
                if a in t:
                    n += t.count(a)
                    t = t.replace(a, b)
        json.loads(t)
        open(REPO / f, "w", encoding="utf-8").write(t)
        print(n, "of", len(FIX[slug]), f)
