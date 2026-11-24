#!/usr/bin/env python3
"""Generate game_jsons/ballpark.json — Ballpark (retheme of "Bigger or Smaller").

Two quantities of the same kind; the left one shows its number, the right one
hides it. Everyone votes Bigger or Smaller at once (15 s, one click). The
right-hand item then becomes the next left-hand item, so a round is a chain of
10 pairs (11 items) from ONE unit, followed by a Fermi finale (type a number,
closest takes 3). Correct = +1, streak bonus +1 at 3 in a row and +2 at 5.

Content comes from new_games_2026/content/ballpark.json (the reviewable bank,
shape in CONTENT_SPEC.md). If that file is missing the placeholder bank
new_games_2026/content/ballpark.placeholder.json is used instead. The bank is
loaded into strings.Default.ballparkBank GROUPED BY UNIT:

    ballparkBank = { "<unit>": [ {label, value, display, unit, source}, ... ], ... }

`display` is the value pre-formatted with thousands separators and its unit
("115,000", "6,650 km", "$40,000") — the engine has no number formatter, so we
format at build time. The game loop reads only label/value/display, so a new
bank is a re-run of this script (or a direct edit of that strings key in the
same shape). Units with fewer than MIN_PER_UNIT items are dropped: a round
consumes 12 items of one unit (11 in the chain + 1 finale).

  python3 scripts/ballpark/gen_ballpark.py            # write game_jsons/ballpark.json
  python3 scripts/ballpark/gen_ballpark.py --bank X   # build from another bank file

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "ballpark.json")
PLACEHOLDER = os.path.join(ROOT, "new_games_2026", "content", "ballpark.placeholder.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "ballpark.json")
ASSETS_JSON = os.path.join(HERE, "ballpark_assets.json")

MIN_PER_UNIT = 12        # 11 chain items + 1 finale item per round
PAIRS_PER_ROUND = 10
READ_SECONDS = 20        # "X vs Y" notification before each click
VOTE_SECONDS = 15        # click BIGGER or SMALLER
REVEAL_SECONDS = 3       # pause on the revealed number before the next pair
FERMI_SECONDS = 45
REVIEW_SECONDS = 30      # host clicks the Fermi answer to move on
MAX_STREAK = PAIRS_PER_ROUND   # exact-streak lists s1..s10
MAX_PLAYERS = 40

# ---------------------------------------------------------------- the board
# Pair board, 4 columns: the top row holds the two fixed buttons (centre) and
# two blank spacers; the chain's 11 items fill rows 2-4 left to right, so each
# pair sits side by side (wrapping at a row end). An item's deck is labelled
# with its number once it is known.
COLS = 4
BIGGER_DECK = "bp_bigger"
SMALLER_DECK = "bp_smaller"
SPACER_DECKS = ["bp_spacer_0", "bp_spacer_1"]
ITEM_DECKS = ["bp_item_%d" % i for i in range(12)]      # 11 chain items + 1 spare cell
BOARD_DECKS = [SPACER_DECKS[0], BIGGER_DECK, SMALLER_DECK, SPACER_DECKS[1]] + ITEM_DECKS
BOARD_DIMS = [len(BOARD_DECKS) // COLS, COLS]
# Fermi board: the quantity asked for + one deck per player (labelled with their name)
FERMI_TRUTH_DECK = "bp_fermi_truth"
FERMI_PLAYER_DECKS = ["bp_fermi_%d" % i for i in range(MAX_PLAYERS)]


def fermi_dims(n):
    """[rows, cols] for n decks: numbers are short, so up to 6 columns."""
    cols = n if n <= 4 else (4 if n <= 12 else (5 if n <= 25 else 6))
    return [-(-n // cols), cols]

CLOUD_BASE = "https://res.cloudinary.com/liars-club/image/upload"
ASSET_FOLDER = "images/zee_games/ballpark"

# ---------------------------------------------------------------- palette
BG = "#173F5F"        # navy scoreboard
TEXT = "white"
BORDER = "#F6D55C"    # gold
# The widget textColor also colours the selectCentralWidgetDeck prompt (grey box),
# so the boards are a light tint of the wallpaper with black text.
BOARD_TEXT = "black"
CARD_BG = "#FFF8E7"
CARD_TEXT = "#173F5F"
FERMI_CARD_BG = "#F6D55C"
BIGGER_BG = "#2E9E5B"
SMALLER_BG = "#D8453B"
PAIR_HIGHLIGHT = "#F6D55C"
CORRECT_HIGHLIGHT = "#7CFC8A"
BOARD_IMG = ("https://res.cloudinary.com/liars-club/image/upload/c_crop,w_700,h_600,g_center/"
             "e_colorize:90,co_rgb:E8EFF7/images/zee_games/ballpark/wallpaper.jpg")
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"

UNIT_NAMES = {
    "count": "How many?",
    "per_year": "Every year",
    "km": "Kilometres",
    "m": "Meters",
    "kg": "Kilograms",
    "usd": "US dollars",
    "years": "Years",
    "percent": "Percentages",
    "people": "Populations",
}
UNIT_HINTS = {
    "count": "as a plain number",
    "per_year": "per year, as a plain number",
    "km": "in kilometres",
    "m": "in meters",
    "kg": "in kilograms",
    "usd": "in US dollars",
    "years": "in years",
    "percent": "as a percentage from 0 to 100",
    "people": "as a plain number of people",
}


# ---------------------------------------------------------------- selector DSL
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, var):
    return {"name": name, "type": "cached", "value": var}


def X(name, selector):
    return {"name": name, "type": "computed", "value": selector}


def S(selector, *params):
    d = {"selector": selector}
    if params:
        d["params"] = list(params)
    return d


def cached(var):
    return S("getCachedValue", P("name", var))


def svc(*entries):
    return [{"name": n, "value": v} for n, v in entries]


def empty(*entries, **kw):
    a = {"key": "emptyAction"}
    if "skip" in kw:
        a["skipCondition"] = kw["skip"]
    if "payload" in kw:
        a["payload"] = kw["payload"]
    if entries:
        a["saveValueInCache"] = svc(*entries)
    return a


def length(var):
    return S("listLength", C("list", var))


def is_empty(var):
    return S("equals", X("arg1", length(var)), P("arg2", 0))


def score_entry(list_ref, key, value_param, second=False):
    """createDict({list, <key>[, secondScore]}) for an updateScore entry."""
    keys = ["list", key] + (["secondScore"] if second else [])
    values = [list_ref, value_param] + ([P("arg3", True)] if second else [])
    return S("createDict", P("keys", keys), X("values", S("createList", *values)))


def update_score(entries, skip=None):
    a = {"key": "updateScore"}
    if skip is not None:
        a["skipCondition"] = skip
    a["payload"] = {"computed": {"scores": S("createList", *[
        X("arg%d" % (i + 1), e) for i, e in enumerate(entries)])}}
    return a


def notif(preset=None, cached_=None, computed=None):
    payload = {}
    if preset:
        payload["preset"] = preset
    if cached_:
        payload["cached"] = cached_
    if computed:
        payload["computed"] = computed
    return {"key": "createNotification", "payload": payload}


def group(name, actions, **kw):
    g = {"name": name}
    for k in ("turnPlayersToSpectators", "turnSpectatorsToPlayers", "skipCondition",
              "repeat", "parallel", "checkWinCondition"):
        if k in kw:
            g[k] = kw[k]
    g["actions"] = actions
    return g


# ---------------------------------------------------------------- content bank
def fmt_number(v):
    if isinstance(v, float) and not v.is_integer():
        return "{:,.3f}".format(v).rstrip("0").rstrip(".")
    return "{:,}".format(int(round(v)))


def display_for(value, unit):
    n = fmt_number(value)
    return {
        "count": n,
        "per_year": n + " per year",
        "km": n + " km",
        "m": n + " m",
        "kg": n + " kg",
        "usd": "$" + n,
        "years": n + " years",
        "percent": n + "%",
        "people": n + " people",
    }.get(unit, n + " " + unit)


def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    by_unit = {}
    seen = set()
    for it in items:
        label = it["label"].strip()
        unit = it["unit"].strip()
        value = it["value"]
        if not isinstance(value, (int, float)):
            raise SystemExit("non-numeric value for %r" % label)
        key = (unit, label.lower())
        if key in seen:
            print("  dup skipped: %s [%s]" % (label, unit))
            continue
        seen.add(key)
        by_unit.setdefault(unit, []).append({
            "label": label,
            "value": value,
            "display": display_for(value, unit),
            "unit": unit,
            "source": it.get("source", ""),
        })
    bank = {}
    for unit, lst in sorted(by_unit.items()):
        if len(lst) < MIN_PER_UNIT:
            print("  unit %-9s %3d items — DROPPED (need %d)" % (unit, len(lst), MIN_PER_UNIT))
            continue
        bank[unit] = lst
        print("  unit %-9s %3d items" % (unit, len(lst)))
    if not bank:
        raise SystemExit("no unit has %d items; cannot build a round" % MIN_PER_UNIT)
    return bank, len(items)


# ---------------------------------------------------------------- standard kit
def load_kit():
    enigma = json.load(open(os.path.join(TEMPLATES, "enigma.json")))
    emeralds = json.load(open(os.path.join(TEMPLATES, "emeralds.json")))
    mix = next(a for a in enigma["beforeLoopActions"] if a.get("key") == "createMixVote")

    def flat(gl):
        for g in gl:
            if isinstance(g, list):
                yield from flat(g)
            else:
                yield g
    play_again = None
    for g in flat(emeralds["gameLoop"]):
        for a in g["actions"]:
            if a.get("key") == "createVote" and "Reset scores" in json.dumps(a):
                play_again = a
    post = next(a for a in emeralds["postGameActions"] if a.get("key") == "createNotification")
    return mix, play_again, post


def tutorial_vote(mix):
    """Enigma's tutorial createMixVote with title/question/targets/options hoisted
    to strings (the validator strips exactly these before its verbatim compare).
    Colours are dropped so visualSettings applies."""
    v = json.loads(json.dumps(mix))
    preset = v["payload"]["preset"]
    for k in ("borderColor", "backgroundColor", "textColor", "poll.targets", "pollVoteTargetsOptions"):
        preset.pop(k, None)
    v["payload"]["cached"] = {
        "actors": "host",
        "point.targets": "players",
        "point.answersQuantity": "numPlayers",
        "title": "tutorialModeTitle",
        "poll.targets": "everybodyNobodyTargets",
        "pollVoteTargetsOptions": "everybodyNobodyOptions",
    }
    v["payload"]["computed"]["question"]["params"][0] = C("format", "fmtWhoNeedsTutorial")
    v["payload"] = {"preset": v["payload"]["preset"], "cached": v["payload"]["cached"],
                    "computed": v["payload"]["computed"]}
    return v


def play_again_vote(ref):
    v = json.loads(json.dumps(ref))
    preset = v["payload"]["preset"]
    for k in ("title", "targets", "pollVoteTargetsOptions", "question",
              "backgroundColor", "borderColor", "textColor"):
        preset.pop(k, None)
    v["payload"]["cached"] = {
        "actors": "host",
        "title": "playAgainTitle",
        "question": "playAgainQuestion",
        "targets": "resetScoresKeepScoresTargets",
        "pollVoteTargetsOptions": "keepScoresResetScoresOptions",
    }
    return v


def post_game_notification(ref):
    v = json.loads(json.dumps(ref))
    preset = v["payload"]["preset"]
    for k in ("backgroundColor", "borderColor", "textColor"):
        preset.pop(k, None)
    preset["duration"] = 10
    header = v["payload"]["computed"]["header"]
    header["params"][0] = C("format", "fmtWinnerLine")
    arg2 = header["params"][2]["value"]           # the wins / share-the-win ifElse
    arg2["params"][1] = C("thenValue", "winsWord")
    arg2["params"][2] = C("elseValue", "shareWinWord")
    return v


# ---------------------------------------------------------------- strings
def build_strings(bank, assets):
    like = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
    dislike = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Ballpark!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Ballpark!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Ballpark",
        "tut1Text": "Two things of the same kind, side by side and highlighted on the board. You can see the number for the first one - it's written under its card. Is the new one <b>BIGGER</b> or <b>SMALLER</b>? That's the whole game.",
        "tut2Header": "Clicking",
        "tut2Text": "You get 20 seconds to read each pair, then 15 seconds to click the <b>BIGGER</b> or <b>SMALLER</b> card at the top of the board - one click. Then its number appears under the card and it becomes the known side of the next pair, so the chain keeps rolling across the board.",
        "tut3Header": "Scoring and streaks",
        "tut3Text": "Every correct call is worth <b>1 point</b>. Get <b>3 in a row</b> for a bonus point, and <b>5 in a row</b> for 2 more. Your current streak shows next to your score - one wrong call resets it.",
        "tut4Header": "The Fermi finale",
        "tut4Text": "After 10 pairs there is one last item with nothing to compare it to. Type your best estimate - everyone's guess then goes up on the board, and the closest takes <b>3 points</b>.",
        "tut5Header": "Rounds",
        "tut5Text": "A round is 10 pairs plus the finale - about eight minutes. After each round the host decides whether to play another, keeping or resetting the scores. Most points wins.",
        # round flow
        "fmtRoundHeader": "Round ($1): ($2)",
        "roundStartText": "10 pairs, then the finale. Everyone clicks at the same time - one click.",
        "fmtRoundClip": "Ballpark round ($1)",
        "biggerCardText": "BIGGER",
        "smallerCardText": "SMALLER",
        "fmtPairHeader": "Pair ($1) of ($2)",
        "fmtPairText": "Is <b>($1)</b><br/>bigger or smaller than<br/><b>($2)</b> (($3))?",
        "fmtClickQuestion": "Click BIGGER or SMALLER: ($1) vs ($2) (($3))",
        # fermi finale
        "fermiTitle": "The Fermi finale",
        "fmtFermiQuestion": "($1) - what's your best estimate, ($2)?",
        "fermiAnswerLabel": "?",
        "noGuessText": "No guess",
        "fmtFermiContinue": "($1), click the answer to continue.",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another round?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(like, "green"),
            "Reset scores": opt(like, "blue"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        "fmtWinnerLine": "($1) ($2)!",
        "winsWord": "wins",
        "shareWinWord": "share the win",
        "streakFormat": "\U0001F525 ($1)",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        # content
        "unitNames": UNIT_NAMES,
        "unitHints": UNIT_HINTS,
        "ballparkBank": bank,
    }


# ---------------------------------------------------------------- game loop
def streak_names():
    return ["s%d" % i for i in range(1, MAX_STREAK + 1)]


def act(key, preset=None, cached_=None, computed=None, skip=None, save=None):
    a = {"key": key}
    if skip is not None:
        a["skipCondition"] = skip
    payload = {}
    if preset:
        payload["preset"] = preset
    if cached_:
        payload["cached"] = cached_
    if computed:
        payload["computed"] = computed
    if payload:
        a["payload"] = payload
    if save:
        a["saveValueInCache"] = save
    return a


def delay(secs, skip=None):
    return empty(payload={"preset": {"delay": secs}}, **({"skip": skip} if skip is not None else {}))


def item_card(deck_var, text_var):
    return act("createCard",
               preset={"fontHeightPercentage": 9, "ratio": 1.6, "background": CARD_BG, "textColor": CARD_TEXT,
                       "enlargeOnHover": True},
               cached_={"deck": deck_var, "cardText": text_var})


def reorder_by_score():
    """Cameras sorted highest score first, as prod Rainbow Blackjack does it."""
    return [act("orderByScore", preset={"order": "desc"}),
            act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})]


def voters_for(deck_scores):
    """Players whose click in the last selectCentralWidgetDeck scores positive
    under deck_scores ({deckName: +1/-1}). The result is {voterId: deckName};
    keys and values come back in the same order, so mapping the values through
    the dict and zipping them back onto the keys gives {voterId: +1/-1}."""
    return S("getObjectKeysWithPositiveValue", X("data", S(
        "createDict",
        X("keys", S("getObjectKeys", C("obj", "clicks"))),
        X("values", S("listByDictionary", X("list", S("getObjectValues", C("obj", "clicks"))),
                      P("dict", deck_scores))))))


def pair_group():
    """One comparison: place the new card, read, click Bigger/Smaller, grade,
    streaks, score, reveal the number as the deck label."""
    pick = empty(
        ("pairNumber", S("inc", C("arg", "repeatIndex"))),     # also the right item's index
        ("leftItem", S("selectElement", C("list", "chain"), C("index", "repeatIndex"))),
        ("rightItem", S("selectElement", C("list", "chain"), C("index", "pairNumber"))),
        ("leftDeck", S("selectElement", C("list", "itemDecks"), C("index", "repeatIndex"))),
        ("rightDeck", S("selectElement", C("list", "itemDecks"), C("index", "pairNumber"))),
        ("pairDecks", S("createList", C("arg1", "leftDeck"), C("arg2", "rightDeck"))),
        ("leftLabel", S("getObjectField", C("obj", "leftItem"), P("field", "label"))),
        ("leftDisplay", S("getObjectField", C("obj", "leftItem"), P("field", "display"))),
        ("leftValue", S("getObjectField", C("obj", "leftItem"), P("field", "value"))),
        ("rightLabel", S("getObjectField", C("obj", "rightItem"), P("field", "label"))),
        ("rightDisplay", S("getObjectField", C("obj", "rightItem"), P("field", "display"))),
        ("rightValue", S("getObjectField", C("obj", "rightItem"), P("field", "value"))),
    )

    place = [
        act("removeAllHighlightDecks"),
        empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.place"]},
                       "cached": {"playList.0": "players"}}),
        item_card("rightDeck", "rightLabel"),
        act("highlightDecks", preset={"color": PAIR_HIGHLIGHT}, cached_={"decks": "pairDecks"}),
        notif(preset={"duration": READ_SECONDS},
              cached_={"to": "players"},
              computed={
                  "header": S("formatString", C("format", "fmtPairHeader"),
                              C("arg1", "pairNumber"), P("arg2", PAIRS_PER_ROUND)),
                  "text": S("formatString", C("format", "fmtPairText"),
                            C("arg1", "rightLabel"), C("arg2", "leftLabel"), C("arg3", "leftDisplay")),
              }),
    ]

    # --- the click ----------------------------------------------------------
    s = streak_names()
    cascade = []
    # reached3 / reached5 are computed from the OLD lists before they move.
    cascade.append(("reached3", S("intersect", C("list1", "correctPlayers"), C("list2", "s2"))))
    cascade.append(("reached5", S("intersect", C("list1", "correctPlayers"), C("list2", "s4"))))
    for i in range(MAX_STREAK, 1, -1):            # s10 = C ∩ s9 ... s2 = C ∩ s1
        cascade.append(("s%d" % i, S("intersect", C("list1", "correctPlayers"),
                                     C("list2", "s%d" % (i - 1)))))
    cascade.append(("s1", S("listsSubtract", C("list1", "correctPlayers"),
                            X("list2", S("concat", *[C("list%d" % k, "s%d" % (k + 1))
                                                     for k in range(1, MAX_STREAK)])))))
    click = act(
        "selectCentralWidgetDeck",
        preset={"terminationCondition": "get_needed_votes", "duration": VOTE_SECONDS,
                "privatePrompt": True, "pulse": True,
                "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
        cached_={"decks": "buttonDecks", "actors": "players", "neededVotes": "numPlayers",
                 "playList.1": "players"},
        computed={"question": S("formatString", C("format", "fmtClickQuestion"),
                                C("arg1", "rightLabel"), C("arg2", "leftLabel"), C("arg3", "leftDisplay"))},
        save=svc(
            ("clicks", cached("lastActionResult")),
            ("biggerVoters", voters_for({BIGGER_DECK: 1, SMALLER_DECK: -1})),
            ("smallerVoters", voters_for({BIGGER_DECK: -1, SMALLER_DECK: 1})),
            ("isBigger", S("greaterThan", C("arg1", "rightValue"), C("arg2", "leftValue"))),
            ("isSmaller", S("lessThan", C("arg1", "rightValue"), C("arg2", "leftValue"))),
            # equal values: everybody is right
            ("correctPlayers", S("ifElse", C("condition", "isBigger"), C("thenValue", "biggerVoters"),
                                 X("elseValue", S("ifElse", C("condition", "isSmaller"),
                                                  C("thenValue", "smallerVoters"),
                                                  C("elseValue", "players"))))),
            ("correctButtons", S("ifElse", C("condition", "isBigger"), P("thenValue", [BIGGER_DECK]),
                                 X("elseValue", S("ifElse", C("condition", "isSmaller"),
                                                  P("thenValue", [SMALLER_DECK]),
                                                  C("elseValue", "buttonDecks"))))),
            ("wrongPlayers", S("listsSubtract", C("list1", "players"), C("list2", "correctPlayers"))),
            ("numCorrect", length("correctPlayers")),
            ("numWrong", length("wrongPlayers")),
            *cascade,
        ))

    none_correct = S("equals", C("arg1", "numCorrect"), P("arg2", 0))
    none_wrong = S("equals", C("arg1", "numWrong"), P("arg2", 0))

    reveal = [
        act("setDeckLabel", cached_={"deck": "rightDeck", "label": "rightDisplay"}),
        act("highlightDecks", preset={"color": CORRECT_HIGHLIGHT}, cached_={"decks": "correctButtons"}),
    ]
    cheer = empty(skip=none_correct, payload={
        "preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
        "cached": {"playList.0": "correctPlayers"}})
    groan = empty(skip=none_wrong, payload={
        "preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.failure"]},
        "cached": {"playList.0": "wrongPlayers"}})

    # one action per award so no player appears twice in a single updateScore
    points = update_score([score_entry(C("arg1", "correctPlayers"), "delta", P("arg2", 1))],
                          skip=none_correct)
    bonus3 = update_score([score_entry(C("arg1", "reached3"), "delta", P("arg2", 1))],
                          skip=is_empty("reached3"))
    bonus5 = update_score([score_entry(C("arg1", "reached5"), "delta", P("arg2", 2))],
                          skip=is_empty("reached5"))
    streak_display = update_score(
        [score_entry(C("arg1", "s%d" % i), "score", P("arg2", i), second=True)
         for i in range(1, MAX_STREAK + 1)]
        + [score_entry(C("arg1", "wrongPlayers"), "score", P("arg2", 0), second=True)])

    animate = {"key": "animateBox", "skipCondition": none_correct,
               "payload": {"preset": {"animation": "winner"},
                           "cached": {"userIds": "correctPlayers"}}}

    return group("Pair", [pick, *place, click, *reveal, cheer, groan, points, bonus3, bonus5,
                          streak_display, animate, *reorder_by_score(), delay(REVEAL_SECONDS)],
                 repeat={"qnt": PAIRS_PER_ROUND})


def fermi_groups():
    setup = empty(
        ("fermiLabel", S("getObjectField", C("obj", "fermiItem"), P("field", "label"))),
        ("fermiDisplay", S("getObjectField", C("obj", "fermiItem"), P("field", "display"))),
        ("fermiValue", S("getObjectField", C("obj", "fermiItem"), P("field", "value"))),
        ("fermiHint", S("getCachedObjectValue", P("objectName", "unitHints"),
                        C("value", "roundUnit"), C("defaultValue", "roundUnit"))),
        ("diffs", []),
        ("fermiCount", S("inc", C("arg", "numPlayers"))),
        ("fermiShown", S("concat", X("list1", S("createList", P("arg1", FERMI_TRUTH_DECK))),
                         X("list2", S("sublist", C("list", "fermiPlayerDecks"), P("start", 0),
                                      C("end", "numPlayers"))))),
    )
    # The input box starts at 0 (Ankit 2026-10-02: players disliked seeing -1), so a player who
    # submits nothing guesses 0. NO_GUESS (-1) now only covers a player missing from the result.
    NO_GUESS = -1
    INPUT_DEFAULT = 0
    FAR = 1000000000000
    ask = {
        "key": "createInput",
        "payload": {
            "preset": {
                "type": "number",
                "duration": FERMI_SECONDS,
                "defaultValue": INPUT_DEFAULT,
                "scope": "player",
                "private": True,
                "terminationCondition": "get_all_values",
                # smart bots guess blind, as asked: no recalling the real value
                "aiBotContext.enabled": True,
                "aiBotContext.summary": ("The Fermi finale of a numbers game: everyone types one estimate "
                                         "and the closest guess wins 3 points."),
                "aiBotContext.goal": ("Do not try to recall, look up or work out the real value. Just type "
                                      "a random positive whole number."),
            },
            "cached": {"actors": "players", "title": "fermiTitle"},
            "computed": {"question": S("formatString", C("format", "fmtFermiQuestion"),
                                       C("arg1", "fermiLabel"), C("arg2", "fermiHint"))},
        },
        "saveValueInCache": svc(("guesses", cached("lastActionResult"))),
    }
    # the pair board makes way for the input, then a board of n+1 decks replaces it:
    # the Fermi quantity (labelled with the truth once revealed) + one deck per player
    ask_group = group("Fermi finale", [
        setup,
        act("removeAllHighlightDecks"),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
        ask,
        act("createGenericCardWidget",
            preset={"ratio": "1.6", "backgroundImage": BOARD_IMG, "textColor": BOARD_TEXT},
            cached_={"decks": "fermiShown"},
            computed={"dimensions": S("getObjectField", C("obj", "fermiDims"), C("field", "fermiCount"))}),
        act("setDeckLabel", preset={"deck": FERMI_TRUTH_DECK}, cached_={"label": "fermiAnswerLabel"}),
        act("createCard",
            preset={"deck": FERMI_TRUTH_DECK, "fontHeightPercentage": 9, "ratio": 1.6,
                    "background": FERMI_CARD_BG, "textColor": CARD_TEXT, "enlargeOnHover": True},
            cached_={"cardText": "fermiLabel"}),
    ])

    # per player: show their guess on their deck, labelled with their name, and
    # the distance to the truth (no guess lands astronomically far away)
    dist = empty(
        ("fermiPlayer", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
        ("fermiDeck", S("selectElement", C("list", "fermiPlayerDecks"), C("index", "repeatIndex"))),
        ("fermiName", S("getPlayerNameById", C("id", "fermiPlayer"))),
        ("fermiGuess", S("getCachedObjectValue", P("objectName", "guesses"),
                         C("value", "fermiPlayer"), P("defaultValue", NO_GUESS))),
        ("fermiNoGuess", S("lessThan", C("arg1", "fermiGuess"), P("arg2", 0))),
        ("fermiGuessText", S("ifElse", C("condition", "fermiNoGuess"),
                             C("thenValue", "noGuessText"),
                             X("elseValue", S("toString", C("value", "fermiGuess"))))),
        ("diffs", S("append", C("list", "diffs"),
                    X("element", S("ifElse",
                                   C("condition", "fermiNoGuess"),
                                   P("thenValue", FAR),
                                   X("elseValue", S("abs", X("arg", S("subtract", C("arg1", "fermiGuess"),
                                                                       C("arg2", "fermiValue"))))))))),
    )
    dist_group = group("Fermi guesses", [
        dist,
        act("setDeckLabel", cached_={"deck": "fermiDeck", "label": "fermiName"}),
        empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.place"]},
                       "cached": {"playList.0": "players"}}),
        item_card("fermiDeck", "fermiGuessText"),
        delay(0.4),
    ], repeat={"qnt": cached("numPlayers")})

    nobody = cached("fermiNobody")
    resolve = empty(
        ("fermiNobody", S("greaterThan", X("arg1", S("minValue", C("list", "diffs"))), P("arg2", FAR - 1))),
        ("fermiWinnerIdx", S("minIndex", C("list", "diffs"))),
        ("fermiWinner", S("selectElement", C("list", "players"), C("index", "fermiWinnerIdx"))),
        ("fermiWinnerList", S("createList", C("arg1", "fermiWinner"))),
        ("fermiWinnerDecks", S("createList", X("arg1", S("selectElement", C("list", "fermiPlayerDecks"),
                                                         C("index", "fermiWinnerIdx"))))),
    )
    result_group = group("Fermi result", [
        resolve,
        delay(1),
        act("setDeckLabel", preset={"deck": FERMI_TRUTH_DECK}, cached_={"label": "fermiDisplay"}),
        act("highlightDecks", preset={"color": PAIR_HIGHLIGHT, "decks": [FERMI_TRUTH_DECK]}),
        delay(2),
        act("highlightDecks", preset={"color": CORRECT_HIGHLIGHT}, cached_={"decks": "fermiWinnerDecks"},
            skip=nobody),
        update_score([score_entry(C("arg1", "fermiWinnerList"), "delta", P("arg2", 3))], skip=nobody),
        act("animateBox", skip=nobody,
            preset={"animation": "winner", "sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
            cached_={"userIds": "fermiWinnerList", "playList.0": "players"}),
        *reorder_by_score(),
        act("selectCentralWidgetDeck",
            preset={"decks": [FERMI_TRUTH_DECK], "defaultSelect": FERMI_TRUTH_DECK, "pulse": True,
                    "duration": REVIEW_SECONDS},
            cached_={"actors": "host"},
            computed={"question": S("formatString", C("format", "fmtFermiContinue"),
                                    X("arg1", S("getPlayerNameById", C("id", "host.0"))))}),
        act("removeAllHighlightDecks"),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
    ])
    return [ask_group, dist_group, result_group]


def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit
    s = streak_names()

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 2,
        "maxPlayers": 40,
        "preferredPlayersQnt": [4, 12],
        "timePerRound": 8,
        # smart bots (memory: ludio-ai-smart-bots): same OpenRouter models as the prod party games
        "aiBotModel": "deepseek/deepseek-v4-pro-0813",
        "aiBotVisionModel": "xiaomi/mimo-v2.6-pro",
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone guesses at once.",
                    "color": "#4EC1D0", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player",
                          "description": "Bigger or smaller? Click your answer on the board.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "soundboard": {"default": {
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "place": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
        }},
        "animations": {"winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json"},
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "winner": {"url": WINNER_GIF},
            "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        },
        "strings": {"Default": build_strings(bank, assets)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}
    LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    before = [
        {"key": "changeBackground", "payload": {"cached": {"image": "wallpaperImg"}}},
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            # pools[unit] = the items of that unit NOT yet played this game. A unit
            # with no entry yet falls back to the pristine strings bank (read-only —
            # ballparkBank is never written, so a refill can always start clean).
            ("pools", S("createDict", P("keys", []), P("values", []))),
            ("allUnits", S("getObjectKeys", C("obj", "ballparkBank"))),
            ("numUnits", length("allUnits")),
            ("eligibleUnits", []),
            ("correctPlayers", []),
            ("wrongPlayers", []),
            ("diffs", []),
            ("clicks", {}),
            ("itemDecks", ITEM_DECKS),
            ("buttonDecks", [BIGGER_DECK, SMALLER_DECK]),
            ("boardDecks", BOARD_DECKS),
            ("fermiPlayerDecks", FERMI_PLAYER_DECKS),
            ("fermiDims", {str(n): fermi_dims(n) for n in range(1, MAX_PLAYERS + 2)}),
            *[(n, []) for n in s],
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": S("formatString", C("format", "fmtTeachMoment"),
                                  X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        {"key": "showScore", "payload": {"preset": {"order": "highest"},
                                         "cached": {"from": "players", "to": "players"}}},
        {"key": "showScore", "payload": {"preset": {"secondScore": True, "order": "highest"},
                                         "cached": {"from": "players", "to": "players",
                                                    "format": "streakFormat"}}},
    ] + [
        # every deck, once: the pair board and the Fermi board
        act("createCustomDeck", preset={"name": d, "public": True, "counter": False,
                                        "emptyImage": "transparent", "enlargeOnHover": True})
        for d in BOARD_DECKS + [FERMI_TRUTH_DECK] + FERMI_PLAYER_DECKS
    ] + [
        act("createCustomDeck", preset={"name": "discard", "public": True, "counter": False}),
        # the two buttons live on the board all game
        act("createCard",
            preset={"deck": BIGGER_DECK, "fontHeightPercentage": 18, "ratio": 1.6,
                    "background": BIGGER_BG, "textColor": "white"},
            cached_={"cardText": "biggerCardText"}),
        act("createCard",
            preset={"deck": SMALLER_DECK, "fontHeightPercentage": 18, "ratio": 1.6,
                    "background": SMALLER_BG, "textColor": "white"},
            cached_={"cardText": "smallerCardText"}),
    ]

    # ---------------------------------------------------------------- loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[S("logicalNOT", C("arg", "tutorial"))])

    round_init = group("Round init", [
        empty(("eligibleUnits", []),
              ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
              *[(n, []) for n in s]),
        # streak display back to zero for everyone, every round, unconditionally
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0), second=True)]),
    ])

    def remaining_for(unit_var):
        """pools[unit] if the unit has been played, else the full bank list."""
        return S("getCachedObjectValue", P("objectName", "pools"), C("value", unit_var),
                 X("defaultValue", S("getCachedObjectValue", P("objectName", "ballparkBank"),
                                     C("value", unit_var), P("defaultValue", []))))

    find_units = group("Find eligible units", [
        empty(("unitCandidate", S("selectElement", C("list", "allUnits"), C("index", "repeatIndex"))),
              ("unitRemaining", S("listLength", X("list", remaining_for("unitCandidate")))),
              ("eligibleUnits", S("ifElse",
                                  X("condition", S("greaterThanOrEqual", C("arg1", "unitRemaining"),
                                                   P("arg2", MIN_PER_UNIT))),
                                  X("thenValue", S("append", C("list", "eligibleUnits"), C("element", "unitCandidate"))),
                                  C("elseValue", "eligibleUnits")))),
    ], repeat={"qnt": cached("numUnits")})

    # every unit is nearly used up: forget what was played and start the bank over
    refill = group("Refill bank", [
        empty(("pools", S("createDict", P("keys", []), P("values", []))),
              ("eligibleUnits", cached("allUnits"))),
    ], skipCondition=S("greaterThan", X("arg1", length("eligibleUnits")), P("arg2", 0)))

    build_chain = group("Build chain", [
        empty(("roundUnit", S("randomElement", C("list", "eligibleUnits"))),
              ("pool", S("shuffleList", X("list", remaining_for("roundUnit")))),
              ("poolSize", length("pool")),
              ("chain", S("sublist", C("list", "pool"), P("start", 0), P("end", MIN_PER_UNIT - 1))),
              ("fermiItem", cached("pool.%d" % (MIN_PER_UNIT - 1))),
              ("pools", S("setCachedObjectFieldValue", P("objectName", "pools"),
                          C("fieldName", "roundUnit"),
                          X("value", S("sublist", C("list", "pool"), P("start", MIN_PER_UNIT), C("end", "poolSize"))))),
              ("unitName", S("getCachedObjectValue", P("objectName", "unitNames"),
                             C("value", "roundUnit"), C("defaultValue", "roundUnit")))),
        {"key": "startClip", "payload": {"computed": {"title": S("formatString", C("format", "fmtRoundClip"), C("arg1", "roundNumber"))}}},
        notif(preset={"duration": 8},
              cached_={"to": "players", "text": "roundStartText"},
              computed={"header": S("formatString", C("format", "fmtRoundHeader"),
                                    C("arg1", "roundNumber"), C("arg2", "unitName"))}),
        # the pair board, with the chain's first item and its number already up
        LAYOUT,
        act("createGenericCardWidget",
            preset={"ratio": "1.6", "dimensions": BOARD_DIMS, "backgroundImage": BOARD_IMG, "textColor": BOARD_TEXT},
            cached_={"decks": "boardDecks"}),
        empty(("firstLabel", S("getObjectField", C("obj", "chain.0"), P("field", "label"))),
              ("firstDisplay", S("getObjectField", C("obj", "chain.0"), P("field", "display")))),
        act("createCard",
            preset={"deck": ITEM_DECKS[0], "fontHeightPercentage": 9, "ratio": 1.6, "background": CARD_BG,
                    "textColor": CARD_TEXT, "enlargeOnHover": True},
            cached_={"cardText": "firstLabel"}),
        act("setDeckLabel", preset={"deck": ITEM_DECKS[0]}, cached_={"label": "firstDisplay"}),
    ])

    blank_labels = lambda n: S("createItemList", P("length", n), P("item", ""))
    round_end = group("Round end", [
        act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "itemDecks"}),
        act("moveCards", preset={"type": "deck", "to": "discard", "from": [FERMI_TRUTH_DECK]}),
        act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "fermiPlayerDecks"}),
        act("setDeckLabels", cached_={"decks": "itemDecks"}, computed={"labels": blank_labels(len(ITEM_DECKS))}),
        act("setDeckLabels", cached_={"decks": "fermiPlayerDecks"},
            computed={"labels": blank_labels(len(FERMI_PLAYER_DECKS))}),
        act("setDeckLabel", preset={"deck": FERMI_TRUTH_DECK, "label": ""}),
        empty(("currentMinScore", S("getMinCurrentScore"))),
    ])

    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[S("logicalNOT", C("arg", "reset"))])

    end_clip = group("End clip", [{"key": "endClip"}])

    change_players = group("Change players", [],
                           turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, round_init, find_units, refill, build_chain, pair_group()] \
        + fermi_groups() + [round_end, end_game, reset_scores, end_clip, change_players]

    # ---------------------------------------------------------------- transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        {"key": "setRole", "payload": {"preset": {"roleId": "player"}, "cached": {"playerId": "newPlayer"}}},
        update_score([score_entry(X("arg1", S("createList", C("arg1", "newPlayer"))), "score", C("arg2", "currentMinScore"))]),
        {"key": "showScore", "payload": {"preset": {"order": "highest"},
                                         "cached": {"from": "players", "to": "players"}}},
        {"key": "showScore", "payload": {"preset": {"secondScore": True, "order": "highest"},
                                         "cached": {"from": "players", "to": "players",
                                                    "format": "streakFormat"}}},
        LAYOUT,
    ]
    player_to_spec = [
        empty(*roster),
        LAYOUT,
    ]

    game = {
        "gameInitOptions": gio,
        "visualSettings": visual,
        "turnPlayerToSpectatorActions": player_to_spec,
        "turnSpectatorToPlayerActions": spec_to_player,
        "beforeLoopActions": before,
        "gameLoop": loop,
        "playersWinCondition": {
            "gameOverCondition": S("logicalNOT", C("arg", "playAgain")),
            "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore"))),
        },
        "winnersInfo": {"userIds": {"selector": "getPlayersWithMaxScore", "params": []}},
        "postGameActions": [post_game_notification(post_ref), {"key": "endClip"}],
    }
    return game


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", default=None, help="content bank JSON (default: content/ballpark.json, else placeholder)")
    args = ap.parse_args()

    bank_path = args.bank or (CONTENT if os.path.exists(CONTENT) else PLACEHOLDER)
    if not os.path.exists(bank_path):
        raise SystemExit("no bank found at %s" % bank_path)
    print("bank:", os.path.relpath(bank_path, ROOT))
    bank, total = load_bank(bank_path)
    print("  %d items in file, %d units kept" % (total, len(bank)))

    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/ballpark/gen_ballpark_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}

    game = build_game(bank, assets, load_kit())
    # "Sound payload invalid" gaps (Ankit 2026-10-02): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply_sound_gaps
    game = apply_sound_gaps(game)
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
