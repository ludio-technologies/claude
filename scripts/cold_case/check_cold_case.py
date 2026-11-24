#!/usr/bin/env python3
"""Static checks on game_jsons/cold_case.json that the validator does not do:
orphaned strings keys, strings keys written by saveValueInCache, image vars
that are not real aliases, literal player-facing copy left outside strings,
and a few Cold Case invariants (deck counts, widget dims, role presets).

  python3 scripts/cold_case/check_cold_case.py
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GAME = os.path.join(ROOT, "game_jsons", "cold_case.json")

d = json.load(open(GAME))
gio = d["gameInitOptions"]
strings = gio["strings"]["Default"]
images = gio["images"]
body = {k: v for k, v in d.items() if k != "gameInitOptions"}
body["gameInitOptions"] = {k: v for k, v in gio.items() if k != "strings"}
raw = json.dumps(body)

ok = True
# 1. every strings key is referenced somewhere outside the strings subtree
for k in strings:
    if not re.search(r'"%s(\.[0-9A-Za-z_]+)?"' % re.escape(k), raw):
        print("ORPHAN strings key:", k)
        ok = False

# 2. no strings key is a saveValueInCache target
written = set()
for n in re.findall(r'\{"name": "([^"]+)", "value": ', raw):
    written.add(n)
for k in strings:
    if k in written:
        print("strings key WRITTEN by saveValueInCache:", k)
        ok = False

# 3. image vars point at real aliases
for k, v in strings.items():
    if k.endswith("Img"):
        if v not in images:
            print("image var %s -> %r is not an alias" % (k, v))
            ok = False

# 4. literal copy in preset title/header/text/question fields
for m in re.finditer(r'"preset": \{([^{}]*)\}', raw):
    for f in ("title", "header", "text", "question", "label"):
        mm = re.search(r'"%s": "([^"]+)"' % f, m.group(1))
        if mm and mm.group(1) not in ("",):
            print("literal preset %s: %r" % (f, mm.group(1)[:60]))
            ok = False

# 5. cached copy fields reference an existing strings key (or a known cache var)
for m in re.finditer(r'"cached": \{([^{}]*)\}', raw):
    for f in ("title", "header", "text", "question", "label", "format", "image", "cardText"):
        for mm in re.finditer(r'"%s": "([^"]+)"' % f, m.group(1)):
            v = mm.group(1)
            if v not in strings and "." not in v and v not in ("winner",):
                if v not in written:
                    print("cached %s -> %r is neither a strings key nor a cache var" % (f, v))
                    ok = False

# 6. invariants
decks = set()
for a in d["beforeLoopActions"]:
    if a.get("key") == "createCustomDeck":
        decks.add(a["payload"]["preset"]["name"])
expected = 11 * 9 + 9 + 1
if len(decks) != expected:
    print("expected %d decks, found %d" % (expected, len(decks)))
    ok = False
init = next(a for a in d["beforeLoopActions"] if a.get("key") == "emptyAction")
vals = {e["name"]: e["value"] for e in init["saveValueInCache"]}
if vals["allSuspectDecks"] != [x for x in vals["allSuspectDecks"] if x in decks] or len(vals["allSuspectDecks"]) != 99:
    print("allSuspectDecks does not match created decks")
    ok = False
for n, dims in vals["widgetDims"].items():
    if dims != [int(n), 9]:
        print("widgetDims", n, dims)
        ok = False
if len(vals["reportRowDecks"]) != 9:
    print("report row must have 9 decks")
    ok = False
for name, rp in gio["rolesPreset"].items():
    total = sum(v for p in rp["presets"] for v in p.values())
    if total != rp["qnt"]:
        print("rolesPreset", name, "sums to", total, "not", rp["qnt"])
        ok = False
if gio.get("allowSpectatorBecomePlayer") or gio.get("allowPlayerBecomeSpectator"):
    print("roster must be fixed")
    ok = False
for sec in ("turnSpectatorToPlayerActions", "turnPlayerToSpectatorActions"):
    if sec in d:
        print("fixed roster must not have", sec)
        ok = False
if "turnSpectatorsToPlayers" in raw or "turnPlayersToSpectators" in raw:
    print("fixed roster must not carry spectator flags")
    ok = False
# bank shape
if len(strings["evidenceBank"]) < 44 or len(strings["methodBank"]) < 44:
    print("banks too small for 11 suspects")
    ok = False
if strings["sceneBank"][0]["title"] != "Cause of death" or strings["sceneBank"][1]["title"] != "Location":
    print("sceneBank must start with Cause of death, Location")
    ok = False
if any(len(t["options"]) != 6 for t in strings["sceneBank"]):
    print("every scene tile needs 6 options")
    ok = False

print("strings keys:", len(strings), "| images:", len(images), "| decks:", len(decks),
      "| gameLoop groups:", len(d["gameLoop"]))
print("OK" if ok else "PROBLEMS")
sys.exit(0 if ok else 1)
