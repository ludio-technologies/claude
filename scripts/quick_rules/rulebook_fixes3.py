#!/usr/bin/env python3
"""Third batch of RULEBOOK-ONLY corrections (Ankit, 2026-11-24). Tutorials are on hold:
Ankit may rebuild them from the Quick Rules images. Each line says what the live JSON does.

    rulebook_fixes3.py plan <out.json> | verify | repo
Hot Streak is deliberately absent: its number box submits defaultValue 0 on a timeout, so
its rulebook ("its answer counts as 0") is right.
"""
import glob, json, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
index = {r["slug"]: r for r in json.load(open(HERE / "cache/dossiers/_index.json"))}
RULES = {  # slug -> [(section title, old, new)]
    "coffee_up": [  # gameLoop[11] duration 60, "Click any customer when you're ready to proceed!"
        ("Overview", "New customers arrive in your coffee shop ever day.", "New customers arrive in your coffee shop every day."),
        ("Overview", "the group has 10 more seconds to memorize them.", "the group has up to 60 more seconds to memorize them. (Click any customer when you're ready to proceed.)")],
    "jackpot_genius": [  # gameLoop[7] createInput duration 45
        ("Guessing", "your team has 30 seconds to submit a guess", "your team has 45 seconds to submit a guess")],
    "ballpark": [  # fermiWinnerList holds exactly one player
        ("The Fermi finale", "and the closest guess takes 3 points.", "and the closest guess takes 3 points. If players tie for closest, only one of them gets the points.")],
    "oxygen": [  # capHit: turnCount >= 12 x players (safe players' turns count); oxygenOut includes capHit
        ("Getting home", "or when the oxygen reaches 0 (the astronaut whose breath emptied the tank still finishes that turn).",
         "or when the oxygen reaches 0 (the astronaut whose breath emptied the tank still finishes that turn). It also ends after 12 rounds of turns.")],
}
REPO_FILES = {"jackpot_genius": "new_games_2026/templates/jackpot_genius_describe.json",
              "ballpark": "game_jsons/ballpark_describe.json", "oxygen": "game_jsons/oxygen_describe.json"}


def get(slug):
    d = json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup/" + index[slug]["id"]))
    d.pop("creator", None)
    return d


def apply(rules, fixes):
    rules = json.loads(json.dumps(rules))
    cells = [(c["title"], c) for r in rules for c in r["content"]]
    for title, old, new in fixes:
        hit = [c for t, c in cells if t == title]
        assert len(hit) == 1 and hit[0]["text"].count(old) == 1, (title, len(hit), old[:60])
        hit[0]["text"] = hit[0]["text"].replace(old, new)
    return rules


cmd = sys.argv[1]
if cmd == "plan":
    bk, plan = {}, []
    for slug, fixes in RULES.items():
        s = get(slug)
        apply(s["rules"], fixes)
        bk[slug] = {k: v for k, v in s.items() if k != "raw"}
        plan.append({"id": s["id"], "n": s["name"], "u": s["updatedAt"], "rules": fixes})
    (HERE / f"rules_backup_corrections3_{time.strftime('%Y%m%d_%H%M%S')}.json").write_text(json.dumps(bk, indent=1, ensure_ascii=False))
    Path(sys.argv[2]).write_text(json.dumps(plan, ensure_ascii=False, separators=(",", ":")))
    print("backed up", len(bk), "games;", sum(map(len, RULES.values())), "edits; all texts matched exactly once")
elif cmd == "verify":
    bk = json.load(open(sorted(glob.glob(str(HERE / "rules_backup_corrections3_*.json")))[-1]))
    for slug, fixes in RULES.items():
        s, b = get(slug), bk[slug]
        st = "APPLIED" if s["rules"] == apply(b["rules"], fixes) else "UNCHANGED" if s["rules"] == b["rules"] else "DIFFERENT"
        print(f"{slug:16s} {st}; other fields changed: {[k for k in b if k not in ('rules', 'updatedAt', 'quickRules') and s.get(k) != b[k]]}")
elif cmd == "repo":
    for slug, f in REPO_FILES.items():
        t = open(REPO / f, encoding="utf-8").read()
        n = 0
        for _, old, new in RULES[slug]:
            n += t.count(old)
            t = t.replace(old, new)
        json.loads(t)
        open(REPO / f, "w", encoding="utf-8").write(t)
        print(n, "of", len(RULES[slug]), f)
