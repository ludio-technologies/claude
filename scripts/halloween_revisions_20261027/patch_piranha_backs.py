"""Piranha: the draw pile (playing_deck), the discard and the widget's default cardback come from strings
(deckCardback / discardCardback). Default keeps wave_cardback / fish_cardback; Halloween gets moon / jack-o'-lantern."""
from common import load, finish, walk_actions

raw = load("piranha")
gio = raw["gameInitOptions"]
base = "https://res.cloudinary.com/liars-club/image/upload/images/piranha/"
gio["images"]["deck_cardback_hw"] = {"url": base + "hw_deck_cardback.jpg"}
gio["images"]["discard_cardback_hw"] = {"url": base + "hw_discard_cardback.jpg"}
for v, s in gio["strings"].items():
    hw = v == "Halloween"
    s["deckCardback"] = "deck_cardback_hw" if hw else "wave_cardback"
    s["discardCardback"] = "discard_cardback_hw" if hw else "fish_cardback"
WANT = {"wave_cardback": "deckCardback", "fish_cardback": "discardCardback"}
n = 0
for a in walk_actions(raw):
    if a["key"] in ("createCustomDeck", "createGenericCardWidget"):
        p = a["payload"]
        cb = p.get("preset", {}).get("cardback")
        if cb in WANT:
            del p["preset"]["cardback"]
            p["cached"] = {"cardback": WANT[cb], **p.get("cached", {})}
            a["payload"] = {k: p[k] for k in ("preset", "cached", "computed") if k in p}
            n += 1
print("cardbacks now variant-driven:", n)
assert n >= 3, n
finish("piranha", raw)
