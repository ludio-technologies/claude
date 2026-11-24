"""Definitely: board cards (createCard) take their background + text colour from the variant strings.
Default keeps cream #FFF7E3 / #1E2A28; Halloween gets purple with white text."""
from common import load, finish, walk_actions

raw = load("definitely")
st = raw["gameInitOptions"]["strings"]
COLOURS = {"Default": ("#FFF7E3", "#1E2A28"), "Halloween": ("#5B2A86", "white")}
for v in st:
    bg, fg = COLOURS.get(v, COLOURS["Default"])
    st[v]["cardBgColor"], st[v]["cardTextColor"] = bg, fg
n = 0
for a in walk_actions(raw):
    if a["key"] == "createCard":
        pre = a["payload"]["preset"]
        assert (pre.pop("background"), pre.pop("textColor")) == COLOURS["Default"]
        a["payload"]["cached"] = {"background": "cardBgColor", "textColor": "cardTextColor", **a["payload"]["cached"]}
        n += 1
assert n == 1, n
print("createCard actions patched:", n)
finish("definitely", raw)
