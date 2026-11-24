#!/usr/bin/env python3
"""Static checks on game_jsons/turing_test.json that the validator does not do:
orphaned strings keys, strings keys written by saveValueInCache, image vars
that are not real aliases, and literal player-facing copy left outside strings.

  python3 scripts/turing_test/check_turing_test.py
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GAME = os.path.join(ROOT, "game_jsons", "turing_test.json")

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
for m in re.finditer(r'"saveValueInCache": \[(.*?)\]\s*[},]', raw, re.S):
    for n in re.findall(r'"name": "([^"]+)", "value"', m.group(1)):
        written.add(n)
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

# 5. cached copy fields reference an existing strings key (or a known dotted ref)
for m in re.finditer(r'"cached": \{([^{}]*)\}', raw):
    for f in ("title", "header", "text", "question", "label", "format", "image"):
        for mm in re.finditer(r'"%s": "([^"]+)"' % f, m.group(1)):
            v = mm.group(1)
            if v not in strings and "." not in v and v not in ("winner",):
                # runtime vars are fine when computed elsewhere
                if v not in written:
                    print("cached %s -> %r is neither a strings key nor a cache var" % (f, v))
                    ok = False

print("strings keys:", len(strings), "| images:", len(images))
print("OK" if ok else "PROBLEMS")
sys.exit(0 if ok else 1)
