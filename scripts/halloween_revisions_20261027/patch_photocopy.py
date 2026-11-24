"""Photocopy (all variants): the original artist's createDrawing prompt shows the prompt in quotes and capitals,
and no longer explains what the next artist has to do.
  before: Draw ($1). Keep it bold and clear - the next artist gets a ($2)-second glimpse of it, then has to copy it from memory. You have ($3) seconds.
  after:  Draw "($1)". You have ($2) seconds.        ($1) = toUpperCase(prepPrompt), ($2) = prepSeconds"""
import json
from common import load, finish, walk_actions, C, X, S

OLD = ("Draw ($1). Keep it bold and clear - the next artist gets a ($2)-second glimpse of it, then has to copy it "
       "from memory. You have ($3) seconds.")
NEW = 'Draw "($1)". You have ($2) seconds.'
raw = load("photocopy")
for v, s in raw["gameInitOptions"]["strings"].items():
    assert s["fmtDrawOriginal"] == OLD, v
    s["fmtDrawOriginal"] = NEW

n = 0
for a in walk_actions(raw):
    for e in a.get("saveValueInCache", []):
        if e["name"] != "prepQuestion":
            continue
        then = e["value"]["params"][1]["value"]
        assert then["params"][0] == C("format", "fmtDrawOriginal"), then
        assert [p["value"] for p in then["params"][1:]] == ["prepPrompt", "glimpseSeconds", "prepSeconds"]
        then["params"] = [then["params"][0],
                          X("arg1", S("toUpperCase", C("text", "prepPrompt"))),
                          C("arg2", "prepSeconds")]
        n += 1
assert n == 1, n
print("prepQuestion patched:", n)
finish("photocopy", raw)
