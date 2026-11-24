#!/usr/bin/env python3
"""Second batch of rulebook + tutorial corrections (Ankit, 2026-11-24: "check the games
themselves to see what's true, and fix the tutorial/rulebooks accordingly"). The live game
JSON is the truth; each line below says what was found there.

    rulebook_fixes2.py plan <out.json>   back up prod, check every text matches, write the plan
    rulebook_fixes2.py verify            after applying: only these edits changed on prod
    rulebook_fixes2.py repo              apply the same edits to the repo copies
"""
import glob, json, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
index = {r["slug"]: r for r in json.load(open(HERE / "cache/dossiers/_index.json"))}
T, X = "title", "text"

RULES = {  # slug -> [(section title, field, old, new)]
    "squarefall": [  # createInput prompts pair top/top, bottom/bottom, left/left, right/right words
        ("Overview", X, "The Guide writes 4 single-word clues, one for each pair of adjacent cards. Each clue links the two words that face each other across the gap between two cards.",
         "The Guide writes 4 single-word clues, one for each side of the 2x2 grid. Each clue links the two words along that outer edge: for example, the top clue links the top words of the two top cards."),
    ],
    "contrarian": [  # Con Artist vote duration 120; escaped Con Artist delta 2; tracker path pays/wins
        ("Guessing the Con Artist", X, "there is a 4-minute vote", "there is a 2-minute vote"),
        ("Scoring", X, "If the majority of the Commons do NOT correctly vote at the Con Artist, the Con Artist gets 3 points.",
         "If the majority of the Commons do NOT correctly vote at the Con Artist, the Con Artist gets 2 points."),
        ("Con Artist", X, "The Con Artist wins if the group does NOT guess the word correctly AND fails to identify the Con Artist in the following vote.",
         "The Con Artist wins if the group does NOT guess the word correctly AND fails to identify the Con Artist in the following vote, OR if the group guesses the word correctly but the Con Artist then identifies the Tracker."),
        ("Commons", X, "The Commons win if the group guesses the word correctly AND the Con Artist fails to identify the Tracker in the following vote.",
         "The Commons win if the group guesses the word correctly AND the Con Artist fails to identify the Tracker in the following vote, OR if the group does NOT guess the word correctly but identifies the Con Artist in the following vote."),
    ],
    "is_it_a_word": [  # numRounds = 15, loop runs while loopIndex < numRounds - 1
        ("Overview", X, "After 13 turns in total have been taken", "After 15 turns in total have been taken"),
    ],
    "enigma": [  # intercepts skipped when gameLoopIndex = 0; they run before the own-team decode; no Clicker role
        ("Decoding", X, "After all 3 clues are given, the opposing team's Clicker tries to decode your code by clicking the word-labeled decks in the order they think matches your clues. Your own team decodes simultaneously.",
         "After all 3 clues are given, the opposing team tries to intercept your code by clicking the decks in the order they think matches your clues. (Nobody intercepts in round 1.) Then your own team, except the Encryptor, decodes it the same way."),
        ("Scoring", X, "If the opposing team cracks your code - that's a Break and they score. If your own team gets it wrong - that's a Botch and the opposing team scores.",
         "If a team cracks the opposing team's code, that team gets a Break. If a team gets its own code wrong, that team gets a Botch."),
        ("Winning", X, "The game ends after 4 rounds (8 turns), or when any team hits 2 Breaks or 2 Botches. Tied scores mean a shared victory!",
         "At the end of a round, a team wins if it has 2 Breaks or if the other team has 2 Botches. If that hasn't happened after 4 rounds (8 turns), each team adds its own Breaks to the other team's Botches, and the higher total wins. If both teams win at once, or the totals are equal, it's a shared victory!"),
    ],
    "spectrum": [  # neededVotes 1; psychics picked by host each round; exact hit gives no counter point
        ("Overview", X, "Their teammates vote on where the target falls (1–10).", "Their teammates guess where the target falls (1–10)."),
        ("Guessing", X, "The active team's non-Psychic players vote on positions 1–10.",
         "The active team's non-Psychic players talk it over, and the first of them to tap a position from 1 to 10 locks in the team's guess."),
        ("Counter-Guess", X, "the opposing team votes whether the real target is to the LEFT or RIGHT of that guess. A correct counter-guess earns the opposing team 1 bonus point.",
         "the opposing team says whether the real target is to the LEFT or RIGHT of that guess, and the first of them to tap an answer locks it in. A correct counter-guess earns the opposing team 1 bonus point. There is no bonus if the guess was exact."),
        ("Turn Order", X, "The Psychic role rotates through each team's players over successive rounds.",
         "At the start of each round, the host picks a Psychic for each team."),
    ],
}
RAW = {  # slug -> [(old substring, new, expected number of strings containing it)]
    "switcheroo": [  # legalNormal always includes wild4Hand
        (" A Wild Draw Four may only be played when you hold nothing of the current color.", " Like a plain Wild, a <b>Wild Draw Four</b> can be played on any turn.", 2)],
    "squarefall": [
        ("one per pair of adjacent cards — linking the two words that face each other.", "one for each side of the grid — linking the two words along that outer edge.", 1)],
    "contrarian": [  # not guessed -> the group votes for the Con Artist
        (" If the word is not guessed, everyone loses.", " If the word is not guessed, the Commons must find the Con Artist to win.", 2)],
    "enigma": [
        ("You'll also try to intercept the enemy's code!", "From round 2, you'll also try to intercept the enemy's code!", 1),
        ("<b>Botch</b> (wrong self-decode) = -1 life.", "<b>Botch</b> (wrong self-decode) = +1 botch.", 1)],
    "spectrum": [
        ("<b>Your team</b> votes on where the target is (1 = far left, 10 = far right).", "<b>Your team</b> guesses where the target is (1 = far left, 10 = far right). The first tap locks it in!", 1),
        ("Discuss with your team, then vote on the target position 1-10!", "Discuss with your team, then tap the target position 1-10!", 1)],
}
# ON HOLD (Ankit, 2026-11-24): the tutorials may be rebuilt from the Quick Rules images, so no
# tutorial or on-screen text is edited for now. Rulebook edits only.
RAW_HELD, RAW = RAW, {}
SLUGS = sorted(set(RULES) | set(RAW))


def get(slug):
    d = json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup/" + index[slug]["id"]))
    d.pop("creator", None)
    return d


def apply_rules(rules, fixes):
    rules = json.loads(json.dumps(rules))
    cells = [(c["title"], c) for r in rules for c in r["content"]]
    for title, field, old, new in fixes:
        hit = [c for t, c in cells if t == title]
        assert len(hit) == 1 and hit[0][field].count(old) == 1, ("RULES", title, len(hit), old[:60])
        hit[0][field] = hit[0][field].replace(old, new)
    return rules


def apply_raw(raw, fixes):
    raw = json.loads(json.dumps(raw))

    def sub(o, old, new, n):
        it = o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else []
        for k, v in list(it):
            if isinstance(v, str):
                if old in v:
                    o[k] = v.replace(old, new)
                    n[0] += 1
            else:
                sub(v, old, new, n)

    for old, new, want in fixes:
        n = [0]
        sub(raw, old, new, n)
        assert n[0] == want, ("RAW", n[0], want, old[:60])
    return raw


def fixed(slug, s):
    return apply_rules(s["rules"], RULES.get(slug, [])), apply_raw(s["raw"], RAW.get(slug, []))


BK = str(HERE / "rules_backup_corrections2_*.json")
cmd = sys.argv[1]
if cmd == "plan":
    bk, plan = {}, []
    for slug in SLUGS:
        s = get(slug)
        fixed(slug, s)  # raises unless every text matches exactly
        bk[slug] = {"id": s["id"], "name": s["name"], "updatedAt": s["updatedAt"], "rules": s["rules"], "raw": s["raw"]}
        plan.append({"id": s["id"], "n": s["name"], "u": s["updatedAt"], "rules": RULES.get(slug, []), "raw": [r[:3] for r in RAW.get(slug, [])]})
    (HERE / f"rules_backup_corrections2_{time.strftime('%Y%m%d_%H%M%S')}.json").write_text(json.dumps(bk, ensure_ascii=False))
    Path(sys.argv[2]).write_text(json.dumps(plan, ensure_ascii=False, separators=(",", ":")))
    print("backed up", len(bk), "games;", sum(map(len, RULES.values())), "rulebook +", sum(map(len, RAW.values())), "tutorial/on-screen edits; all texts matched")
elif cmd == "verify":
    bk = json.load(open(sorted(glob.glob(BK))[-1]))
    for slug in SLUGS:
        s, b = get(slug), bk[slug]
        want = fixed(slug, b)
        st = ["APPLIED" if s[k] == w and w != b[k] else "no edit" if s[k] == w else "UNCHANGED" if s[k] == b[k] else "DIFFERENT" for k, w in zip(("rules", "raw"), want)]
        print(f"{slug:16s} rulebook {st[0]}; game text {st[1]}")
elif cmd == "repo":
    edits = [(o, n) for f in RULES.values() for _, _, o, n in f] + [(o, n) for f in RAW.values() for o, n, _ in f]
    edits = [e for e in edits if "everyone loses" not in e[0]]  # Lexicon shares that line and there it is true
    files = subprocess.run(["git", "-C", str(REPO), "ls-files", "-co", "--exclude-standard", "game_jsons", "new_games_2026", "scripts"], capture_output=True, text=True).stdout.split("\n")
    bad = ("backup", "snapshot", "_before", "_after", "/out/", "quick_rules/", "staging_")
    for f in files:
        if not f.endswith((".json", ".py")) or any(b in f for b in bad):
            continue
        try:
            t = open(REPO / f, encoding="utf-8").read()
        except Exception:
            continue
        o, n = t, 0
        extra = [RAW["contrarian"][0][:2]] if RAW and f.endswith("contrarian.json") else []
        for old, new in edits + extra:
            for a, b in {(old, new), (json.dumps(old)[1:-1], json.dumps(new)[1:-1])}:
                if a in t:
                    n += t.count(a)
                    t = t.replace(a, b)
        if t != o:
            if f.endswith(".json"):
                json.loads(t)
            open(REPO / f, "w", encoding="utf-8").write(t)
            print(n, f)
