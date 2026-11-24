#!/usr/bin/env python3
"""Gettin' By — turn the creator's spreadsheet into the deck JSON.

  python3 scripts/gettin_by/build_cards.py

Reads "Gettin' By Cards Update 2026 (1).xlsx" at the repo root and writes
game_jsons/gettin_by_cards.json. The spreadsheet is the writer's file; this
script is the only thing that should ever touch the deck JSON.

SHEET SHAPE
-----------
One sheet. Rows 1-4 are a colour legend, row 5 the header, rows 6+ one card
each. The card TYPE is not a column — it is the fill colour of column A,
matching the legend (theme 7 = Everyone, theme 4 = Coin Toss, theme 5 = Chance,
no fill = Decision). Columns:

  B  situation      C/D/E  decision A/B/C      F/G/H  consequence A/B/C
  I/J heads/tails outcome text                 K/L    consequence heads/tails

Consequences are free text of the form "Lose Home/Family + Add Money/Debt".

CARD FIELDS (all scalar, so the engine never has to walk a nested structure)
---------------------------------------------------------------------------
  type        decision | everyone | coin | chance
  text        the situation, read aloud by the host
  duration    seconds the choice stays open (60 everywhere for now — the
              creator will tell us which cards want a different timer)
  numOptions  0 for chance cards, else 2 or 3
  optA/B/C    option text with its price appended, e.g. "Ask to leave early. (-1 Work/Job)";
              a coin-toss option lists both outcomes ("" when absent)
  coinOption  "B" on coin cards (the option that triggers the flip), else ""
  headsText / tailsText
  eff_<K>_<res>   integer delta for K in A,B,C,H,T and res in time,home,money,work
  eff_<K>_label   human-readable consequence, e.g. "-1 Home/Family, +1 Money/Debt"

Plus the 16 RESOURCE cards (type = resource, value 0..3, image from images.json)
that make up a hand, each in its own set "<resource>_<n>" with MAX_PLAYERS copies.

The game reads eff_<K>_<res> with a default of 0, so keys that don't apply
to a card are simply omitted.
"""
import json
import os
import re

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
XLSX = os.path.join(ROOT, "Gettin' By Cards Update 2026 (1).xlsx")
OUT = os.path.join(ROOT, "game_jsons", "gettin_by_cards.json")
IMAGES_JSON = os.path.join(HERE, "images.json")   # written by make_resource_cards.py

DECK_NAME = "gettin_by"
DEFAULT_DURATION = 60
MAX_PLAYERS = 8      # copies of each resource card, one per possible seat
MAX_TOKENS = 3
# Deck-store cards must carry an image; the drawn card is rendered at runtime
# as a text card, so this is never shown.
PLACEHOLDER_IMAGE = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"

RESOURCES = ["time", "home", "money", "work"]
RESOURCE_LABEL = {
    "time": "Time/Energy", "home": "Home/Family",
    "money": "Money/Debt", "work": "Work/Job",
}
TYPE_BY_THEME = {7: "everyone", 4: "coin", 5: "chance"}
TYPE_LABEL = {
    "decision": "Decision", "everyone": "Everyone",
    "coin": "Coin Toss", "chance": "Chance",
}

# ── Data fixes agreed with Ankit 2026-09-16 ──────────────────────────────────
# Keyed by 1-based spreadsheet row. Applied after reading, before parsing.
#
# Row 21's heads/tails cells slid down to row 53 (an Everyone card about a
# physical that has nothing to do with a caseworker). Row 47 says "Lose" for a
# refund. Three options had no consequence at all; -1 Home/Family for each.
# Row 28 tails ("they find the $10, you keep your job") is genuinely no change.
MOVE_COIN_CELLS = {53: 21}          # from-row: to-row, columns I-L
CONSEQUENCE_OVERRIDES = {
    (9, "B"): "Lose Home/Family",
    (12, "C"): "Lose Home/Family",
    (23, "B"): "Lose Home/Family",
    (47, "A"): "Add Money/Debt",
}
TEXT_FIXES = {
    "Tell them to keep looking because you didn't take .": "Tell them to keep looking because you didn't take it.",
    "Hang up on her/ These people cannot understand all that you have to get done in a day.": "Hang up on her. These people cannot understand all that you have to get done in a day.",
    "Tell the Truth.": "Tell the truth.",
}

COLS = {  # 1-based column indices
    "text": 2, "A": 3, "B": 4, "C": 5, "cA": 6, "cB": 7, "cC": 8,
    "heads": 9, "tails": 10, "cH": 11, "cT": 12,
}


def clean(s):
    if s is None:
        return ""
    s = str(s).replace("’", "'").replace("–", "-").replace(" ", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace(" .", ".").replace("..", ".")
    s = re.sub(r"\s*COIN TOSS\s*$", "", s).strip()
    return TEXT_FIXES.get(s, s)


def parse_consequence(s):
    """'Lose Work/Job + Money/Debt' -> {'work': -1, 'money': -1}.
    A part with no verb inherits the previous verb (the sheet does this)."""
    effects = {}
    verb = None
    for part in re.split(r"\+", s.lower()):
        part = part.strip().rstrip(".")
        if not part:
            continue
        if part.startswith("lose"):
            verb, part = -1, part[4:]
        elif part.startswith("add") or part.startswith("gain"):
            verb, part = +1, part[3:] if part.startswith("add") else part[4:]
        if verb is None:
            raise ValueError(f"no verb in consequence: {s!r}")
        matched = [r for r in RESOURCES if r in part]
        if len(matched) != 1:
            raise ValueError(f"cannot read resource in {part!r} ({s!r})")
        effects[matched[0]] = effects.get(matched[0], 0) + verb
    return effects


def effect_label(effects):
    if not effects:
        return "No change"
    return ", ".join(f"{'+' if d > 0 else '-'}{abs(d)} {RESOURCE_LABEL[r]}"
                     for r in RESOURCES for d in [effects.get(r, 0)] if d)


def theme_of(cell):
    f = cell.fill
    if f is None or f.fill_type is None or f.fgColor.type != "theme":
        return None
    return f.fgColor.theme


def read_rows():
    ws = openpyxl.load_workbook(XLSX).worksheets[0]
    rows = {}
    for r in range(6, ws.max_row + 1):
        vals = {k: clean(ws.cell(row=r, column=c).value) for k, c in COLS.items()}
        if not any(vals.values()):
            continue
        vals["type"] = TYPE_BY_THEME.get(theme_of(ws.cell(row=r, column=1)), "decision")
        rows[r] = vals
    for src, dst in MOVE_COIN_CELLS.items():
        for k in ("heads", "tails", "cH", "cT"):
            rows[dst][k], rows[src][k] = rows[src][k], ""
    for (r, opt), cons in CONSEQUENCE_OVERRIDES.items():
        rows[r]["c" + opt] = cons
    return rows


def build_card(row, vals, counter):
    t = vals["type"]
    counter[t] = counter.get(t, 0) + 1
    card = {
        "name": f"{t}_{counter[t]:02d}",
        "label": TYPE_LABEL[t],
        "image": PLACEHOLDER_IMAGE,
        "type": t,
        "text": vals["text"],
        "duration": DEFAULT_DURATION,
        "sheetRow": row,
    }
    opts = [k for k in ("A", "B", "C") if vals[k]]
    card["numOptions"] = 0 if t == "chance" else len(opts)
    for k in ("A", "B", "C"):
        card["opt" + k] = vals[k]
    card["coinOption"] = ""
    card["headsText"] = vals["heads"]
    card["tailsText"] = vals["tails"]

    def put(key, cons):
        eff = parse_consequence(cons) if cons else {}
        for r in RESOURCES:
            if eff.get(r):
                card[f"eff_{key}_{r}"] = eff[r]
        card[f"eff_{key}_label"] = effect_label(eff)

    if t == "chance":
        assert not opts, f"row {row}: chance card with options"
        assert vals["cA"], f"row {row}: chance card without consequence"
        put("A", vals["cA"])
    else:
        assert len(opts) >= 2, f"row {row}: fewer than 2 options"
        for k in opts:
            if t == "coin" and not vals["c" + k]:
                # the option without a fixed consequence is the one that flips
                assert vals["heads"] and vals["tails"], f"row {row}: coin card missing outcomes"
                card["coinOption"] = k
                put("H", vals["cH"])
                put("T", vals["cT"])
                # Players see the price before they choose, so the option text
                # carries it — for a gamble, both possible prices.
                card["opt" + k] += " (Coin toss: heads %s, tails %s)" % (
                    card["eff_H_label"], card["eff_T_label"])
            else:
                assert vals["c" + k], f"row {row}: option {k} has no consequence"
                put(k, vals["c" + k])
                card["opt" + k] += " (%s)" % card[f"eff_{k}_label"]
        if t == "coin":
            assert card["coinOption"], f"row {row}: coin card where every option has a consequence"
    return card


def resource_cards():
    """The 16 cards a hand is made of: one per (resource, value 0..3).

    Every player holds one card per resource, so each card needs a copy per
    seat; each (resource, value) gets its own set so the game can deal exactly
    the card it wants. Weight orders the hand time, home, money, work."""
    images = json.load(open(IMAGES_JSON))
    cards, sets = [], {}
    for i, r in enumerate(RESOURCES):
        for v in range(MAX_TOKENS + 1):
            name = f"{r}_{v}"
            cards.append({
                "name": name,
                "label": f"{RESOURCE_LABEL[r]} {v}",
                "image": images["card_" + name],
                "type": r,
                "resource": r,
                "value": v,
                "weight": i * 10 + v,
                "enlargeOnHover": True,
            })
            sets[name] = {name: MAX_PLAYERS}
    return cards, sets


def main():
    rows = read_rows()
    counter = {}
    cards = [build_card(r, v, counter) for r, v in sorted(rows.items())]
    res_cards, res_sets = resource_cards()
    deck = {
        "name": DECK_NAME,
        "cards": cards + res_cards,
        "sets": dict({"all": {c["name"]: 1 for c in cards}}, **res_sets),
    }
    json.dump(deck, open(OUT, "w"), indent=2, ensure_ascii=False)
    print(f"wrote {OUT}: {len(cards)} cards  {counter}")
    for c in cards:
        keys = [k for k in ("A", "B", "C", "H", "T") if f"eff_{k}_label" in c]
        print(f"  {c['name']:12} row {c['sheetRow']:2}  " +
              "  ".join(f"{k}:{c[f'eff_{k}_label']}" for k in keys))


if __name__ == "__main__":
    main()
