#!/usr/bin/env python3
"""Knockout with the createKeyboard guess (Ankit 2026-10-21), built on the LATEST PRODUCTION Knockout.

  python3 scripts/knockout_keyboard/build_knockout_keyboard.py            # build + validate -> game_jsons/knockout.json + knockout_cards.json
  python3 scripts/knockout_keyboard/build_knockout_keyboard.py --deploy   # ... and PATCH staging Knockout (990f63ea)

Step 1 - the keyboard turn. The staging example "Knockout Keyboard" (dafcc2b7, the engine team's) is production
Knockout with the colour cards replaced: a createCardVote at the cameras starts a Knockout (or is skipped), then a
createKeyboard guesses the letter. The build asserts the example equals current production everywhere else and
starts from it, so production changes outside the turn are never lost (a mismatch stops the build).

Step 2 - the keyboard keeps the books (replaces reading columns 0 and 1 of the board). Every turn, from the
bookkeeping decks (d<i>_0 = letters player i could still be hiding, d<i>_1 = letters player i guessed):
  * a letter in player P's highlight colour  = P guessed it and P could still have it (so ONLY P could);
  * grey                                     = no surviving player could have it (e.g. guessed by two players);
  * green                                    = everything else (at the start: every letter, anyone could have it).
Clickable keys stay the example's: letters the opponents could still have - during a Knockout, only the target's -
so grey keys and your own colour's keys can't be pressed. Everyone else watches the keyboard (viewers).
Plus: image row 140 -> 170 for the keyboard, a tutorial card and a rulebook entry for the colours, and the rulebook's
"play a colored card" Knockout wording updated to clicking a player.

Step 3 (Ankit 2026-10-21): the board drops bookkeeping columns 0 and 1 (still kept as hidden decks), and player 2
is yellow instead of green, which read too close to the keyboard's green.

Step 4 (Ankit 2026-10-21): letters on the board are in their owner's colour, so the board needs no labels (player
names and the #1/#2 turn order are gone). The is_it_a_word deck gains <colour>_<letter> cards (make_letter_cards.py,
set "colored_letters", 3 of each - a word never repeats a letter more than 3 times: 3 cards per vowel / common /
rare and every letter is in one group). As each played card lands on the board it is parked in the hidden wordHold
deck and its coloured copy (from the hidden colorPool) takes its place, face down; same label, so the flips work
unchanged. At the game's end the copies go back to colorPool and the originals to a hand, from where "Recall
letters" returns them by type as before.

Step 5 (Ankit 2026-10-21): Knockout has its own deck, knockout_cards (game_jsons/knockout_cards.json): the sets it
uses from is_it_a_word (same card names and images) plus the coloured letters. Every createDeck points at it, and
--deploy creates / updates it on STAGING before the setup. is_it_a_word stays Is it a Word?'s.

Step 6 (Ankit 2026-10-22): one word per row, and once the words are played the board is redrawn as wide as the
longest word; the turn reminder no longer waits for its sound to end (the game hung after a guess).

Step 7 (Ankit 2026-11-03): the turn starts with the keyboard, not the card vote. While a Knockout is possible the
keyboard has the createKeyboard 'skip' key 👊: a letter is a normal guess, 👊 opens the card vote to pick the target
and the Knockout then runs as before. A 👊 with no target picked in time guesses a random possible letter.

Step 8 (Ankit 2026-11-13): empty board cells show a gray tile with a dot (emptyImage), and pink's card back is
#F25081 like the pink letter cards.
"""
import copy
import json
import os
import re
import string
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "game_jsons", "knockout.json")
CARDS_OUT = os.path.join(ROOT, "game_jsons", "knockout_cards.json")     # the deck script (validator sibling)
PROD_ID = "3f7e7246-e1b3-4bab-9db8-61a42bbd525d"
EXAMPLE_ID = "dafcc2b7-0b73-4df8-8f46-aef09cc91b7f"      # staging "Knockout Keyboard" - read only
STAGING_ID = "990f63ea-ee57-427e-a324-4cbbf47ea58a"      # staging "Knockout" - the deploy target
SNAP = os.path.join(HERE, "staging_snapshots")
DESCRIBE_KEYS = ("name", "banner", "description", "rules", "tags", "url")

ANYONE_GREEN = "#6aaa64"     # the example's key green: any player could still have the letter
# player 2 was "green" (#12b886), too close to ANYONE_GREEN on the keyboard (Ankit 2026-10-21): now yellow, the one
# hue the palette lacked (red, orange, brown, aqua, blue, purple, pink); card back from make_cardback.py
PLAYER2 = ("green", "yellow", "#fab005",
           "https://res.cloudinary.com/liars-club/image/upload/images/knockout/cardback_yellow.png")
PINK_CARDBACK = "https://res.cloudinary.com/liars-club/image/upload/images/knockout/cardback_pink.png"   # #F25081
EMPTY_CELL = "https://res.cloudinary.com/liars-club/image/upload/images/knockout/empty_cell.png"
BOT_BOOKKEEPING ="Decks dN_0 and dN_1 are bookkeeping: ignore them. "
LETTER_CARDS = os.path.join(HERE, "letter_cards.json")     # make_letter_cards.py
COLORED_SET = "colored_letters"
COLORED_COPIES = 3
SOURCE_DECK = "is_it_a_word"     # the letters' original home, shared with Is it a Word? (read from PROD, untouched)
DECK_NAME = "knockout_cards"     # Knockout's own deck since 2026-10-21 (Ankit: one deck json per game)
GREY = "#3A3A3C"             # nobody left could have it (Wordle's ruled-out key grey)
IMAGE_ROW_HEIGHT = 170       # the keyboard is a little taller than a hand (validator KEYBOARD_ROW_HEIGHT)
LETTERS = list(string.ascii_lowercase)
KNOCK_KEY = "👊"              # the keyboard's skip key: attempt a Knockout instead of guessing

FMT_GUESS_OR_KNOCK = "($1), guess a letter, or press %s to try a Knockout!" % KNOCK_KEY
FMT_KNOCKOUT_CHOICE = "($1), click the player you want to knock out."
TUT_KNOCKOUT_TEXT = ("Instead of guessing a letter, press <b>%s</b> on the keyboard and click a player to attempt a "
                     "Knockout on them. You must then correctly guess <b>every remaining letter</b> in their word. One "
                     "mistake and <b>you</b> are eliminated (all your letters revealed); succeed and <b>they</b> are "
                     "eliminated." % KNOCK_KEY)
BOT_GOAL_GUESS_OR_KNOCK = (
    "Guess a letter: type exactly one of the clickable letters, since they are the only ones still possible. Early "
    "on, guess the most common of them, roughly in this order: e, a, r, i, o, t, n, s, l, c. Once some letters are "
    "revealed, prefer a letter that obviously fits a revealed pattern (for example a u after a revealed q). Only if "
    "an opponent's word is almost fully revealed and you are sure of every hidden letter, answer %s instead to "
    "attempt a Knockout on them: a single wrong letter then knocks you out. Decide quickly: do not list options or "
    "explain, just make the move." % KNOCK_KEY)
BOT_GOAL_KNOCKOUT_TARGET = (
    "You chose to attempt a Knockout. Vote for the player whose hidden letters you are surest of: you must then guess "
    "every one of them, and a single wrong letter knocks you out. Decide quickly: do not list options or explain, "
    "just make the move.")

# Where the example legitimately differs from production (anything else stops the build)
EXAMPLE_STRINGS = {"fmtGuessTurn", "fmtKnockoutChoice", "guessKeyboardTitle", "tut3Text", "tut7Text"}
EXAMPLE_GROUPS = {"Deal player cards", "Move their letters to their deck, move all letters into their hand",
                  "Deal letters", "Guess letter", "Move videobox card back, reverse, compute remaining",
                  "Compute remaining", "Card bookkeeping"}

TUT_KEYS_HEADER = "The keyboard"
TUT_KEYS_TEXT = ("You guess on a keyboard. A <b>green</b> letter could still be hidden in anyone's word. A letter in "
                 "a <b>player's color</b> was guessed by that player, so only they could still be hiding it. A "
                 "<b>gray</b> letter can't be hidden in anyone's word any more. You can only press letters your "
                 "opponents could still have - in a Knockout, only your target's.")
RULE_KEYS = ("You guess letters on a keyboard that keeps track of the game. A green letter could still be hidden in "
             "anyone's word. When a player guesses a letter it turns that player's color: it is revealed in everyone "
             "else's word, so only the guesser could still be hiding it. If another player guesses it too, or it can "
             "no longer be hidden in any remaining player's word, it turns gray.<br><br>You can only press letters "
             "your opponents could still have. During a Knockout you can only press letters your target could still "
             "have.")
RULE_KNOCKOUT_OLD = "They do this by playing one of their colored cards, which correspond to another player."
RULE_KNOCKOUT_NEW = ("They do this by pressing the %s key on the keyboard instead of a letter, then clicking that "
                     "player." % KNOCK_KEY)
RULE_NOT_GUESSING_OLD = "a random card from their hand will be played on their behalf."
RULE_NOT_GUESSING_NEW = "a random possible letter will be guessed on their behalf."


# ---------------------------------------------------------------- selector DSL (as gen_letterbox.py)
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, var):
    return {"name": name, "type": "cached", "value": var}


def X(name, selector):
    return {"name": name, "type": "computed", "value": selector}


def S(selector, *params):
    return {"selector": selector, "params": list(params)}


def svc(*entries):
    return [{"name": n, "value": v} for n, v in entries]


def intersect(a, b):
    """a ∩ b as listsSubtract(a, listsSubtract(a, b)) - the engine has no intersection selector."""
    return S("listsSubtract", a("list1"), X("list2", S("listsSubtract", a("list1"), b("list2"))))


def deck_letters(deck_fmt, dict_var):
    """The plain letters (a..z) of the cards in deck d<repeatIndex>_N, via a name -> letter dict."""
    return S("listByDictionary",
             X("list", S("getObjectFieldList",
                         X("list", S("getDeckCards", X("deck", S("formatString", P("format", deck_fmt),
                                                                  C("arg1", "repeatIndex"))))),
                         P("field", "name"))),
             C("dict", dict_var))


# ---------------------------------------------------------------- io
def get(host, setup_id):
    req = urllib.request.Request(f"https://{host}/api/setup/{setup_id}", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def patch(setup_id, body):
    req = urllib.request.Request(f"https://ptr.ludio.gg/api/setup/{setup_id}", data=json.dumps(body).encode(),
                                 method="PATCH", headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status


# ---------------------------------------------------------------- navigation
def groups(game_loop):
    for g in game_loop:
        if isinstance(g, list):
            yield from groups(g)
        else:
            yield g


def group(game, name):
    found = [g for g in groups(game["gameLoop"]) if g["name"] == name]
    assert len(found) == 1, "expected one group %r, found %d" % (name, len(found))
    return found[0]


def block_of(game, name):
    """The nested action-loop block (a list) that holds group `name`, and the group's index in it."""
    for item in game["gameLoop"]:
        if isinstance(item, list):
            for i, g in enumerate(item):
                if isinstance(g, dict) and g["name"] == name:
                    return item, i
    raise AssertionError("no block holds %r" % name)


def only(actions, key):
    found = [a for a in actions if a["key"] == key]
    assert len(found) == 1, "expected one %s, found %d" % (key, len(found))
    return found[0]


# ---------------------------------------------------------------- step 1: the example's turn, on current prod
def strip_example_parts(game):
    """game minus everything the example is allowed to change, for comparing it with production."""
    g = copy.deepcopy(game)
    g["gameInitOptions"]["strings"]["Default"] = {k: v for k, v in g["gameInitOptions"]["strings"]["Default"].items()
                                                   if k not in EXAMPLE_STRINGS}
    is_player_cards = lambda a: a.get("key") == "createDeck" and \
        (a.get("payload", {}).get("preset", {}).get("customName") == "player_cards")
    for sec in ("beforeLoopActions", "turnPlayerToSpectatorActions", "turnSpectatorToPlayerActions"):
        g[sec] = [a for a in g[sec] if not is_player_cards(a)]

    def prune(items):
        out = []
        for it in items:
            if isinstance(it, list):
                out.append(prune(it))
            elif it["name"] not in EXAMPLE_GROUPS:
                out.append(it)
        return out
    g["gameLoop"] = prune(g["gameLoop"])
    return g


def keyboard_turn(prod, example):
    a, b = strip_example_parts(prod), strip_example_parts(example)
    if a != b:
        diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
        raise SystemExit("production Knockout has changed outside the keyboard turn (%s) - port the example's "
                         "turn by hand rather than starting from it" % diff)
    return copy.deepcopy(example)


# ---------------------------------------------------------------- step 2: the colour-coded keyboard
def add_key_colours(game):
    # constants: card name -> letter, for the green (g_a) and yellow (y_a) bookkeeping cards
    init = only(group(game, "Initialize variables")["actions"], "emptyAction")
    init["saveValueInCache"] += svc(
        ("kbLetters", LETTERS),
        ("kbGreenToLetter", {"g_" + c: c for c in LETTERS}),
        ("kbYellowToLetter", {"y_" + c: c for c in LETTERS}),
    )

    # per-turn accumulators, reset where the turn's other lists are
    variables = only(group(game, "Variables")["actions"], "emptyAction")
    variables["saveValueInCache"] += svc(("kbPossible", []), ("kbTinted", []), ("kbColorKeys", []), ("kbColorVals", []))

    # one pass over the board rows (row i = players[i]: decks d<i>_0 and d<i>_1, highlight playerColors[i])
    block, i = block_of(game, "Compute remaining green letters")
    block.insert(i + 1, {
        "name": "Keyboard colors",
        "repeat": {"qnt": {"selector": "getCachedValue", "params": [P("name", "numPlayers")]}},
        "actions": [{"key": "emptyAction", "saveValueInCache": svc(
            ("kbRowPlayer", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
            ("kbRowAlive", S("contains", C("list", "remainingPlayers"), C("element", "kbRowPlayer"))),
            # what this player could still be hiding (nothing once they are out)
            ("kbRowPossible", S("ifElse", C("condition", "kbRowAlive"),
                                X("thenValue", deck_letters("d($1)_0", "kbGreenToLetter")), P("elseValue", []))),
            # their guesses that only they could still have: these keys take their colour
            ("kbRowGuessed", deck_letters("d($1)_1", "kbYellowToLetter")),
            ("kbRowTint", intersect(lambda n: C(n, "kbRowGuessed"), lambda n: C(n, "kbRowPossible"))),
            ("kbPossible", S("concat", C("list1", "kbPossible"), C("list2", "kbRowPossible"))),
            ("kbTinted", S("concat", C("list1", "kbTinted"), C("list2", "kbRowTint"))),
            ("kbColorKeys", S("ifElse", C("condition", "kbRowAlive"),
                              X("thenValue", S("append", C("list", "kbColorKeys"),
                                               X("element", S("selectElement", C("list", "playerColors"),
                                                              C("index", "repeatIndex"))))),
                              C("elseValue", "kbColorKeys"))),
            ("kbColorVals", S("ifElse", C("condition", "kbRowAlive"),
                              X("thenValue", S("concat", C("list1", "kbColorVals"),
                                               X("list2", S("createList", C("arg1", "kbRowTint"))))),
                              C("elseValue", "kbColorVals"))),
        )}],
    })

    # the colour map, built where the keyboard's clickable letters are
    guess = group(game, "Guess letter")["actions"]
    guess[0]["saveValueInCache"] += svc(
        ("kbGreyKeys", S("listsSubtract", C("list1", "kbLetters"), C("list2", "kbPossible"))),
        ("kbGreenKeys", S("listsSubtract",
                          X("list1", S("listsSubtract", C("list1", "kbLetters"), C("list2", "kbGreyKeys"))),
                          C("list2", "kbTinted"))),
        ("kbMap", S("createDict",
                    X("keys", S("concat", P("list1", [ANYONE_GREEN, GREY]), C("list2", "kbColorKeys"))),
                    X("values", S("concat", X("list1", S("createList", C("arg1", "kbGreenKeys"), C("arg2", "kbGreyKeys"))),
                                  C("list2", "kbColorVals"))))),
    )
    kb = only(guess, "createKeyboard")
    kb["payload"]["computed"].pop("backgroundColorMapping")
    kb["payload"]["cached"]["backgroundColorMapping"] = "kbMap"
    # everyone else watches the keyboard: the colours are the game's bookkeeping
    kb["payload"]["computed"]["viewers"] = S("listsSubtract", C("list1", "players"),
                                             X("list2", S("createList", C("arg1", "currentPlayer"))))


def hide_bookkeeping_columns(game):
    """The keyboard now shows what columns 0 and 1 showed (Ankit 2026-10-21): the board keeps only the eight word
    columns. The d<i>_0 / d<i>_1 decks still exist (created by "Create decks" over centerDecks) and the turn logic
    still reads them; they are just not in the widget. The player-name label moves from column 0 to column 2."""
    widget = only(group(game, "Change layout")["actions"], "createGenericCardWidget")
    assert widget["payload"]["cached"]["decks"] == "centerDecks"
    widget["payload"]["cached"]["decks"] = "centerLetterDecks"
    init = game["beforeLoopActions"][1]["saveValueInCache"]
    dims = next(e for e in init if e["name"] == "dimensions")
    assert all(v[1] == 10 for v in dims["value"].values())
    dims["value"] = {k: [v[0], 8] for k, v in dims["value"].items()}
    label = only(group(game, "Create decks")["actions"], "createCustomDeck")["payload"]["computed"]["label"]
    cond = label["params"][0]["value"]["params"]          # equals(remainder(repeatIndex, 10), 0)
    assert cond[1]["value"] == 0
    cond[1]["value"] = 2
    # the bots' board description no longer has those decks to ignore
    text = json.dumps(game, ensure_ascii=False)
    assert BOT_BOOKKEEPING in text
    return json.loads(text.replace(BOT_BOOKKEEPING, ""))


def fit_board_to_words(game):
    """One word per row (Ankit 2026-10-22; the two-words-per-row layout was tried and reverted), and once everyone
    has played their word the board narrows to the longest one: words sit right-aligned in columns 2-9, so the
    columns left of the longest word are always empty and are dropped from the widget (the decks stay)."""
    init = game["beforeLoopActions"][1]["saveValueInCache"]
    dims = next(e for e in init if e["name"] == "dimensions")
    assert all(v[1] == 8 and v[0] >= int(n) for n, v in dims["value"].items())     # 2 players keep a spare row
    widget = copy.deepcopy(only(group(game, "Change layout")["actions"], "createGenericCardWidget"))
    widget.pop("saveValueInCache")
    widget["payload"]["cached"]["decks"] = "fitDecks"
    rows = S("selectElement", X("list", S("getCachedObjectValue", P("objectName", "dimensions"), C("value", "numPlayers"))),
             P("index", 0))
    widget["payload"]["computed"]["dimensions"] = S("createList", X("arg1", rows), C("arg2", "fitLen"))
    players = {"qnt": S("getCachedValue", P("name", "numPlayers"))}
    word = S("getDeckCards", X("deck", S("selectElement", C("list", "players"), C("index", "repeatIndex"))))
    row_start = S("multiply", C("arg1", "repeatIndex"), P("arg2", 8))
    block = game["gameLoop"]
    i = block.index(group(game, "Card piles")) + 1
    block[i:i] = [
        {"name": "Longest word", "actions": [{"key": "emptyAction", "saveValueInCache": svc(("fitLen", 1), ("fitDecks", []))}]},
        {"name": "Longest word length", "repeat": players, "actions": [{"key": "emptyAction", "saveValueInCache": svc(
            ("fitLen", S("maxValue", X("list", S("createList", C("arg1", "fitLen"),
                                                 X("arg2", S("listLength", X("list", word))))))),
        )}]},
        {"name": "Board columns", "repeat": players, "actions": [{"key": "emptyAction", "saveValueInCache": svc(
            ("fitDecks", S("concat", C("list1", "fitDecks"),
                           X("list2", S("sublist", C("list", "centerLetterDecks"),
                                        X("start", S("add", X("arg1", row_start),
                                                     X("arg2", S("subtract", P("arg1", 8), C("arg2", "fitLen"))))),
                                        X("end", S("add", X("arg1", row_start), P("arg2", 8))))))),
        )}]},
        {"name": "Fit board to words", "actions": [widget]},
    ]


def turn_sound_no_wait(game):
    """The turn reminder plays to the current player alone; waiting for it to end hung the game whenever that
    player could not report it (Ankit 2026-10-22: no next turn after a guess). Nothing after it needs the wait."""
    first = group(game, "Guess letter")["actions"][0]
    assert first["key"] == "emptyAction" and first["payload"]["preset"]["sounds.list"] == ["soundboard.reminder"]
    first["payload"]["preset"]["sounds.waitForSoundEnd"] = False


def fist_keyboard(game):
    """One action instead of two (Ankit 2026-11-03): the keyboard comes first and, while a Knockout is possible,
    carries the skip key 👊. A letter is a normal guess; 👊 opens the card vote, now only to pick the target (no
    skipping), and the Knockout then plays out over the following turns exactly as before."""
    strings = game["gameInitOptions"]["strings"]["Default"]
    strings["fmtGuessOrKnock"] = FMT_GUESS_OR_KNOCK
    strings["fmtKnockoutChoice"] = FMT_KNOCKOUT_CHOICE
    strings["tut3Text"] = TUT_KNOCKOUT_TEXT

    actions = group(game, "Guess letter")["actions"]
    first, vote, kb = actions[0], actions[1], actions[2]
    assert (first["key"], vote["key"], kb["key"]) == ("emptyAction", "createCardVote", "createKeyboard")
    # was "skip if a Knockout or nobody to target"; that test now decides which keyboard shows
    can_knock = S("logicalNOT", X("arg", vote.pop("skipCondition")))
    first["saveValueInCache"] += svc(("canKnock", can_knock), ("knockKey", False))

    # the keyboard that offers 👊 (the plain one stays for Knockout turns and when nobody is left to target)
    knock_kb = copy.deepcopy(kb)
    kb["skipCondition"] = S("getCachedValue", P("name", "canKnock"))
    knock_kb["skipCondition"] = S("logicalNOT", C("arg", "canKnock"))
    pre, comp = knock_kb["payload"]["preset"], knock_kb["payload"]["computed"]
    pre["skip"] = KNOCK_KEY
    pre["aiBotContext.goal"] = BOT_GOAL_GUESS_OR_KNOCK     # only ever shown outside a Knockout
    comp.pop("aiBotContext.goal")
    comp["question"]["params"][0] = C("format", "fmtGuessOrKnock")
    answers = S("getObjectValues", C("obj", "lastActionResult"))
    label = knock_kb["saveValueInCache"][0]
    assert label["name"] == "lastCardLabel"
    pick = label["value"]["params"][0]["value"]["params"][0]["value"]["params"]     # concat(answers, shuffled, ["?"])
    assert pick[0]["value"] == answers
    # 👊 is not a letter: the guess falls back to a random possible one, used if no target is picked in time
    pick[0] = X("list1", S("listsSubtract", X("list1", answers), P("list2", [KNOCK_KEY])))
    knock_kb["saveValueInCache"].insert(0, {"name": "knockKey", "value": S(
        "contains", X("list", answers), P("element", KNOCK_KEY))})

    # 👊 -> pick the target; the vote's own result handling (knockout, knockoutPlayer, knockoutMode) is unchanged
    vote["skipCondition"] = S("logicalNOT", C("arg", "knockKey"))
    vote = {k: vote[k] for k in ("key", "skipCondition", "payload", "saveValueInCache")}     # validator key order
    vpre = vote["payload"]["preset"]
    vpre["allowSkipping"] = False
    vpre["aiBotContext.goal"] = BOT_GOAL_KNOCKOUT_TARGET
    actions[1:3] = [knock_kb, kb, vote]


def recolor_player2(game):
    old, new, hex_, cardback = PLAYER2
    init = {e["name"]: e for e in game["beforeLoopActions"][1]["saveValueInCache"]}
    colors, hexes, index = init["colors"]["value"], init["playerColors"]["value"], init["colorToIndex"]["value"]
    assert colors[1] == old and new not in colors
    colors[1] = new
    hexes[1] = hex_
    index[new] = index.pop(old)
    game["gameInitOptions"]["images"][new] = {"url": cardback}       # cardback alias = colour name


def remove_group(game, name):
    for items in [game["gameLoop"]] + [g for g in game["gameLoop"] if isinstance(g, list)]:
        for i, g in enumerate(items):
            if isinstance(g, dict) and g["name"] == name:
                del items[i]
                return
    raise AssertionError("no group %r" % name)


def colored_letters(game):
    # the hidden pool of coloured copies, and the hidden deck the played originals wait in
    before = game["beforeLoopActions"]
    i = next(i for i, a in enumerate(before) if a["key"] == "createCustomDeck" and a["payload"]["preset"]["name"] == "temp")
    before[i + 1:i + 1] = [
        {"key": "createDeck", "payload": {"preset": {"name": DECK_NAME, "set": COLORED_SET, "customName": "colorPool"}}},
        {"key": "createCustomDeck", "payload": {"preset": {"public": True, "name": "wordHold"}}},
    ]

    # each card that lands on the board swaps for its coloured copy (the cell holds just that one card)
    show = group(game, "Show words facedown")["actions"]
    move = only(show, "moveCards")
    cell = move["payload"]["computed"]["to"]
    show += [
        {"key": "emptyAction", "saveValueInCache": svc(
            ("wfDeck", cell),
            ("wfLetter", S("getObjectField",
                           X("obj", S("selectElement", X("list", S("getDeckCards", C("deck", "wfDeck"))), P("index", 0))),
                           P("field", "name"))),
            ("wfCard", S("formatString", P("format", "($1)_($2)"),
                         X("arg1", S("selectElement", C("list", "colors"), C("index", "orderIndex"))),
                         C("arg2", "wfLetter"))),
        )},
        {"key": "moveCards", "payload": {"preset": {"type": "deck", "to": "wordHold", "qnt": 1},
                                         "cached": {"from": "wfDeck"}}},
        {"key": "moveCards", "payload": {"preset": {"type": "deck", "from": "colorPool", "qnt": 1, "facedown": True},
                                         "cached": {"to": "wfDeck"},
                                         "computed": {"cardNames": S("createList", C("arg1", "wfCard"))}}},
    ]

    # no labels on the board any more: no names, no turn order
    deck = only(group(game, "Create decks")["actions"], "createCustomDeck")
    deck["payload"]["computed"].pop("label")
    current = group(game, "Current player")["actions"]
    current.remove(only(current, "setDeckLabel"))
    remove_group(game, "Remove labels")

    # game end: copies back to the pool; originals to a hand, for "Recall letters if resetting" to return by type
    ret = group(game, "Return center cards")["actions"]
    deal = only(ret, "dealDeck")
    ret[ret.index(deal)] = {"key": "moveCards", "skipCondition": deal["skipCondition"],
                            "payload": {"preset": {"type": "deck", "to": "colorPool"},
                                        "cached": {"from": "currentDeck"}}}
    held = S("listLength", X("list", S("getDeckCards", P("deck", "wordHold"))))
    block = game["gameLoop"]
    block.insert(block.index(group(game, "Return center cards")) + 1, {
        "name": "Return played letters",
        "actions": [{"key": "dealDeck",
                     "skipCondition": S("equals", X("arg1", held), P("arg2", 0)),
                     "payload": {"preset": {"deck": "wordHold"}, "cached": {"targets": "players.0"},
                                 "computed": {"qnt": held}}}],
    })


def compact_board(game):
    """compact: "all" on both board widgets (Ankit 2026-11-12, as Lucky Letters): the decks butt together with square
    corners; labels and counters show on hover / long-press."""
    def widgets(o):
        if isinstance(o, dict):
            if o.get("key") == "createGenericCardWidget":
                yield o
            for v in o.values():
                yield from widgets(v)
        elif isinstance(o, list):
            for v in o:
                yield from widgets(v)
    found = list(widgets(game))
    assert len(found) == 2, "expected the two board widgets, found %d" % len(found)
    for w in found:
        w["payload"].setdefault("preset", {})["compact"] = "all"


def board_tiles(game):
    """Step 8 (Ankit 2026-11-13): empty board cells are gray with a dot instead of white, and the pink player's
    face-down letters use Knockout's own #F25081 back, the pink of their letter cards (make_cardback.py)."""
    images = game["gameInitOptions"]["images"]
    assert images["pink"]["url"].endswith("/picky_eaters/special/pink.png")
    images["pink"] = {"url": PINK_CARDBACK}
    images["empty_cell"] = {"url": EMPTY_CELL}
    only(group(game, "Create decks")["actions"], "createCustomDeck")["payload"]["preset"]["emptyImage"] = "empty_cell"


def decks(host):
    req = urllib.request.Request("https://%s/api/deck" % host, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def own_deck(game):
    """Point every createDeck at knockout_cards and build its script: the is_it_a_word sets the game uses (same
    cards, same images) plus the coloured letters."""
    used = set()

    def walk(o):
        if isinstance(o, dict):
            if o.get("key") == "createDeck":
                pre = o["payload"]["preset"]
                assert pre["name"] in (SOURCE_DECK, DECK_NAME), pre     # colorPool is created as DECK_NAME
                pre["name"] = DECK_NAME
                used.add(pre["set"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(game)
    source = [d for d in decks("try.ludio.gg") if (d.get("script") or {}).get("name") == SOURCE_DECK]
    assert len(source) == 1
    src = source[0]["script"]
    colored = json.load(open(LETTER_CARDS))
    sets = {s: src["sets"][s] for s in sorted(used - {COLORED_SET})}
    sets[COLORED_SET] = {c["name"]: COLORED_COPIES for c in colored}
    names = {n for s in sets.values() for n in s}
    cards = [c for c in src["cards"] if c["name"] in names] + colored
    assert names == {c["name"] for c in cards}, "a set names a card the deck lacks"
    script = {"name": DECK_NAME, "cards": cards, "sets": sets}
    json.dump(script, open(CARDS_OUT, "w"), indent=1, ensure_ascii=False)
    open(CARDS_OUT, "a").write("\n")
    print("wrote", os.path.relpath(CARDS_OUT, ROOT), "| %d cards, sets %s" % (len(cards), sorted(sets)))
    return script


def deploy_deck(script):
    """Create knockout_cards on STAGING (POST once), else PATCH it; verify by reading it back."""
    rows = [d for d in decks("ptr.ludio.gg") if (d.get("script") or {}).get("name") == DECK_NAME]
    assert len(rows) <= 1, "more than one %s deck on staging" % DECK_NAME
    if rows and rows[0]["script"] == script:
        print("deck", DECK_NAME, "already up to date", rows[0]["id"])
        return
    path, method = ("/api/deck/%s" % rows[0]["id"], "PATCH") if rows else ("/api/deck", "POST")
    req = urllib.request.Request("https://ptr.ludio.gg" + path, data=json.dumps({"script": script}).encode(),
                                 method=method, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    print("deck", method, urllib.request.urlopen(req, timeout=120).status)
    rows = [d for d in decks("ptr.ludio.gg") if (d.get("script") or {}).get("name") == DECK_NAME]
    print("deck read-back:", [(d["id"], d["script"] == script) for d in rows])


def image_row(game):
    row = only(group(game, "Change layout")["actions"], "setImagesRow")
    row["payload"]["preset"]["maxHeight"] = IMAGE_ROW_HEIGHT


def tutorial(game):
    strings = game["gameInitOptions"]["strings"]["Default"]
    strings["tutKeysHeader"] = TUT_KEYS_HEADER
    strings["tutKeysText"] = TUT_KEYS_TEXT
    actions = group(game, "Tutorial")["actions"]
    i = next(i for i, a in enumerate(actions) if a.get("payload", {}).get("cached", {}).get("header") == "tut3Header")
    card = copy.deepcopy(actions[i])
    card["payload"]["cached"]["header"] = "tutKeysHeader"
    card["payload"]["cached"]["text"] = "tutKeysText"
    actions.insert(i + 1, card)


def rules(prod_rules):
    r = copy.deepcopy(prod_rules)
    basic = next(t for t in r if t["name"] == "Basic Rules")["content"]
    knock = next(c for c in basic if c["title"] == "Knockouts")
    assert RULE_KNOCKOUT_OLD in knock["text"], "prod's Knockouts rule changed - update RULE_KNOCKOUT_OLD"
    knock["text"] = knock["text"].replace(RULE_KNOCKOUT_OLD, RULE_KNOCKOUT_NEW)
    basic.insert(basic.index(knock) + 1, {"title": "The keyboard", "text": RULE_KEYS})
    mech = next(t for t in r if t["name"] == "Mechanics")["content"]
    ng = next(c for c in mech if c["title"] == "Not guessing")
    assert RULE_NOT_GUESSING_OLD in ng["text"], "prod's Not guessing rule changed"
    ng["text"] = ng["text"].replace(RULE_NOT_GUESSING_OLD, RULE_NOT_GUESSING_NEW)
    return r


def validate(path):
    out = subprocess.run([sys.executable, os.path.join(ROOT, "documentation", "validate_game_json.py"), path],
                         capture_output=True, text=True).stdout
    e = re.search(r"(\d+) error", out)
    w = re.search(r"(\d+) warning", out)
    return (int(e.group(1)) if e else 0, int(w.group(1)) if w else 0), out


def main():
    prod_full = get("try.ludio.gg", PROD_ID)
    prod = prod_full["raw"]
    example = get("ptr.ludio.gg", EXAMPLE_ID)["raw"]
    game = keyboard_turn(prod, example)
    add_key_colours(game)
    image_row(game)
    tutorial(game)
    game = hide_bookkeeping_columns(game)
    fit_board_to_words(game)
    turn_sound_no_wait(game)
    recolor_player2(game)
    colored_letters(game)
    fist_keyboard(game)
    compact_board(game)
    board_tiles(game)
    deck = own_deck(game)
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))

    # validator parity: no more errors than production, warnings may only drop
    os.makedirs(SNAP, exist_ok=True)
    prod_path = os.path.join(SNAP, "prod_latest.json")
    json.dump(prod, open(prod_path, "w"), indent=1, ensure_ascii=False)
    base, _ = validate(prod_path)
    mine, report = validate(OUT)
    print("validator: production %s errors/warnings, this build %s" % (base, mine))
    if mine[0] > base[0] or mine[1] > base[1]:
        print(report)
        raise SystemExit("validator regression - not deploying")

    describe = {k: prod_full[k] for k in DESCRIBE_KEYS}
    describe["rules"] = rules(prod_full["rules"])
    if "--deploy" in sys.argv:
        deploy_deck(deck)                   # the cards must exist before the game that deals them
        before = get("ptr.ludio.gg", STAGING_ID)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        json.dump(before, open(os.path.join(SNAP, "%s_knockout_before.json" % stamp), "w"), indent=1)
        print("staging snapshot saved | name:", before["name"])
        print("raw PATCH", patch(STAGING_ID, {"raw": game}))
        print("describe PATCH", patch(STAGING_ID, describe))
        after = get("ptr.ludio.gg", STAGING_ID)
        print("raw matches:", after["raw"] == game, "| describe matches:",
              {k: after.get(k) == describe[k] for k in DESCRIBE_KEYS})


if __name__ == "__main__":
    main()
