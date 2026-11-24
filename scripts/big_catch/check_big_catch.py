#!/usr/bin/env python3
"""Static checks on game_jsons/big_catch.json that the validator does not do:
orphaned strings keys, strings keys written by saveValueInCache, image vars
that are not real aliases, literal player-facing copy left outside strings,
and every image alias referenced by a preset image/images field existing.

  python3 scripts/big_catch/check_big_catch.py
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GAME = os.path.join(ROOT, "game_jsons", "big_catch.json")
CARDS = os.path.join(ROOT, "game_jsons", "big_catch_cards.json")

d = json.load(open(GAME))
strings = d["gameInitOptions"]["strings"]["Default"]
images = d["gameInitOptions"]["images"]
body = {k: v for k, v in d.items() if k != "gameInitOptions"}
body["gameInitOptions"] = {k: v for k, v in d["gameInitOptions"].items() if k != "strings"}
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

# 5. cached copy fields reference an existing strings key (or a runtime cache var)
for m in re.finditer(r'"cached": \{([^{}]*)\}', raw):
    for f in ("title", "header", "text", "question", "format", "image", "images"):
        for mm in re.finditer(r'"%s": "([^"]+)"' % f, m.group(1)):
            v = mm.group(1)
            if v not in strings and "." not in v and v not in ("winner",):
                if v not in written:
                    print("cached %s -> %r is neither a strings key nor a cache var" % (f, v))
                    ok = False

# 6. preset image aliases exist
for m in re.finditer(r'"image": "([^"]+)"', raw):
    v = m.group(1)
    if v not in images and v not in strings and v not in written and "." not in v:
        print("preset image %r is not an alias" % v)
        ok = False
for m in re.finditer(r'"images": \[([^\]]*)\]', raw):
    for v in re.findall(r'"([^"]+)"', m.group(1)):
        if v not in images:
            print("preset images entry %r is not an alias" % v)
            ok = False

# 7. every card name has an image alias and the deck name matches
cards = json.load(open(CARDS))
for c in cards["cards"]:
    if c["name"] not in images:
        print("card %s has no image alias" % c["name"])
        ok = False
if not re.search(r'"name": "%s"' % cards["name"], raw):
    print("createDeck does not reference", cards["name"])
    ok = False

print("strings keys:", len(strings), "| images:", len(images), "| cards:", len(cards["cards"]))
print("OK" if ok else "PROBLEMS")
sys.exit(0 if ok else 1)
