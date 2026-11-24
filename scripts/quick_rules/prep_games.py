#!/usr/bin/env python3
"""Build one dossier per prod game for the Quick Rules carousels (read-only on prod).

    /usr/bin/python3 scripts/quick_rules/prep_games.py            # every game in scope
    /usr/bin/python3 scripts/quick_rules/prep_games.py "Hearts"   # one game

Writes cache/dossiers/<slug>.md: rulebook, summary, player counts, teams and
colors, image assets, and the decks the game creates with every card's name,
label and image URL. cache/ is gitignored. Nothing is written to Ludio.
"""
import json, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "cache" / "dossiers"
HOST = "https://try.ludio.gg"
SKIP = {"Quantum Pitfall", "Scorekeeping", "Ankit's Friday Trivia", "Ankit's Saturday Trivia",
        "Zee's Trivia Night!", "Open Trivia Night!", "Team Trivia"}  # Ankit: about to be modified


def get(path):
    return json.load(urllib.request.urlopen(HOST + path))


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k, v
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def clean(t):
    return re.sub(r"\s+", " ", re.sub(r"<br\s*/?>", " / ", re.sub(r"</?b>", "", t or ""))).strip()


def dossier(s, decks):
    raw, gi = s["raw"], s["raw"].get("gameInitOptions", {})
    txt = json.dumps(raw, ensure_ascii=False)
    out = [f"# {s['name']}", f"prod id {s['id']}  |  slug {slug(s['name'])}  |  tags {s.get('tags')}"]
    d = s.get("description")
    if isinstance(d, dict):
        out.append("summary: " + clean(d.get("summary")))
        out.append("players: " + str(d.get("players") or d.get("# Players")) + "  duration: " + str(d.get("Duration")))
    out.append("banner: " + str(s.get("banner")))
    out.append("\n## Rulebook (the authority on the rules)")
    for r in s.get("rules") or []:
        for c in r.get("content", []):
            out.append(f"- **{c.get('title')}**: {clean(c.get('text'))}")
    out.append("\n## Teams / roles")
    teams = gi.get("teams")
    for t in (teams.values() if isinstance(teams, dict) else teams or []):
        if isinstance(t, dict):
            out.append(f"- team {t.get('name')} {t.get('color')}: {clean(str(t.get('description')))[:140]}")
    for r in gi.get("roles") or []:
        i = r.get("roleInfo", {}) if isinstance(r, dict) else {}
        out.append(f"- role {i.get('name')} (team {i.get('team')}): {clean(str(i.get('description')))[:140]} avatar={i.get('avatar')}")
    out.append("\n## Image assets")
    for k, v in (gi.get("images") or {}).items():
        out.append(f"- {k}: {v.get('url') if isinstance(v, dict) else v}")
    vs = raw.get("visualSettings") or gi.get("visualSettings")
    if vs:
        out.append("\n## visualSettings\n" + json.dumps(vs)[:1200])
    out.append("\n## On-screen text (headers, questions, tutorial lines)")
    seen = set()
    for k, v in walk(raw):
        if k in ("header", "question", "title") or re.match(r"tut\d*Text", str(k)):
            if isinstance(v, str) and len(v) > 3 and v not in seen:
                seen.add(v)
                out.append(f"- [{k}] {clean(v)[:260]}")
    out.append("\n## Decks this game creates")
    for dk in decks:
        sc = dk.get("script") or {}
        nm = sc.get("name") or sc.get("id")
        if not nm or f'"{nm}"' not in txt:
            continue
        cards = sc.get("cards") or []
        out.append(f"- deck {nm} ({dk['id']}) {len(cards)} cards; sets {list((sc.get('sets') or {}).keys())[:12]}; back {sc.get('backImage') or sc.get('cardBack')}")
        for c in cards[:70]:
            extra = {k: v for k, v in c.items() if k not in ("name", "label", "image", "description") and isinstance(v, (str, int, float))}
            out.append(f"    {c.get('name')} | {c.get('label')} | {c.get('image')} | {json.dumps(extra)[:110]}")
        if len(cards) > 70:
            out.append(f"    ... {len(cards) - 70} more")
    return "\n".join(out) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    want = set(sys.argv[1:])
    setups, decks = get("/api/setup"), get("/api/deck")
    rows = []
    for s in sorted(setups, key=lambda s: s["name"].lower()):
        if s.get("type") != "FULL" or s["name"] in SKIP:
            continue
        if want and s["name"] not in want:
            continue
        if not want and s.get("quickRules"):
            continue
        t = dossier(s, decks)
        (OUT / f"{slug(s['name'])}.md").write_text(t, encoding="utf-8")
        rows.append({"name": s["name"], "slug": slug(s["name"]), "id": s["id"], "bytes": len(t),
                     "cards": len(re.findall(r"^    \S", t, re.M)),
                     "images": len(re.findall(r"^- \w+: https", t, re.M)), "rules": s.get("rules")})
    if not want:
        (OUT / "_index.json").write_text(json.dumps(rows, indent=1))
    print(len(rows), "dossiers;", sum(r["bytes"] for r in rows) // 1024, "KB;",
          "no card/board art:", [r["name"] for r in rows if not r["cards"] and not r["images"]])
    by = {}
    for r in rows:
        by.setdefault(json.dumps(r["rules"]), []).append(r["name"])
    print("identical rulebooks:", [v for v in by.values() if len(v) > 1])


if __name__ == "__main__":
    main()
