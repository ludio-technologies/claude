#!/usr/bin/env python3
"""Build game_jsons/triplets.json — Triplets (Trio retheme).

Skeleton: the standard kit (welcome + enigma tutorial mixVote in the hoisted
form shark/expired use, emeralds play-again vote + postGame winner, spectator
transitions) around a Piranha-style face-down widget grid. One gameLoop
iteration = one ROUND (so roster changes only happen between rounds); turns
are a nested [] loop; the up-to-three reveals of a turn are one repeat:3 group
with per-action skips. All player-facing copy lives in strings.Default.

  python3 scripts/triplets/gen_triplets.py
  python3 documentation/validate_game_json.py game_jsons/triplets.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "triplets_images.json")))
OUT = os.path.join(REPO, "game_jsons", "triplets.json")

PICK_SECONDS = 40         # one reveal click for a connected player
LAYOUT_PERCENT = 45
MAX_PLAYERS = 6
MAX_TABLE = 9
TRIPLETS_TO_WIN = 3
INSTANT_WIN_RANK = 7

TABLE_DECKS = [f"t_{i}" for i in range(MAX_TABLE)]
LO_DECKS = [f"lo_{i}" for i in range(MAX_PLAYERS)]
HI_DECKS = [f"hi_{i}" for i in range(MAX_PLAYERS)]
# player count -> cards per hand / cards on the table (official Trio table)
HAND_COUNTS = {"3": 9, "4": 7, "5": 6, "6": 5}
TABLE_COUNTS = {"3": 9, "4": 8, "5": 6, "6": 6}
CARD_WEIGHTS = {f"c{n:02d}_{s}": n for n in range(1, 13) for s in "abc"}


# ── selector helpers ────────────────────────────────────────────────────────
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, var):
    return {"name": name, "type": "cached", "value": var}


def X(name, sel):
    return {"name": name, "type": "computed", "value": sel}


def S(selector, *params):
    if params:
        return {"selector": selector, "params": list(params)}
    return {"selector": selector}


def cached(var):
    return S("getCachedValue", P("name", var))


def var(name, value):
    return {"name": name, "value": value}


def act(key, preset=None, cached_=None, computed=None, svc=None, skip=None, post=None):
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
    if post:
        a["postHandler"] = post
    if svc:
        a["saveValueInCache"] = svc
    return a


# "Sound payload invalid" (Ankit 2026-10-02, the Hot Streak / Switcheroo fix): the client plays one sound at a
# time, and a sound arriving before the previous one has started rejects its play() and shows that toast. So every
# sound that another can follow with nothing blocking in between is held with a gap of its own length. Lengths
# measured with afinfo from the soundboard files.
SOUND_LEN = {"flip": 1.0, "miss": 0.9, "triplet": 0.85, "clap": 2.5}


def sound_gap(name, skip=None):
    """Hold the game for the length of a sound that just started (same skip as the sound)."""
    return act("emptyAction", preset={"delay": SOUND_LEN[name]}, skip=skip)


def group(name, actions, skip=None, repeat=None, check_win=False, flags=None):
    g = {"name": name}
    if flags:
        g.update(flags)
    if skip is not None:
        g["skipCondition"] = skip
    if repeat is not None:
        g["repeat"] = repeat
    if check_win:
        g["checkWinCondition"] = True
    g["actions"] = actions
    return g


def NOT(param):
    return S("logicalNOT", param)


def AND(*params):
    return S("logicalAND", *[X(f"arg{i + 1}", p) if "selector" in p else p for i, p in enumerate(params)])


def OR(*params):
    return S("logicalOR", *[X(f"arg{i + 1}", p) if "selector" in p else p for i, p in enumerate(params)])


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, P("defaultValue", default))


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def deck_len(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


def deck_empty(deck_param):
    return eq(X("arg1", deck_len(deck_param)), P("arg2", 0))


def one_list(param):
    return S("createList", param)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def sel(list_param, index_param):
    return S("selectElement", list_param, index_param)


def sub(list_param, start, end_param):
    return S("sublist", list_param, P("start", start), end_param)


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Triplets!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Triplets",
    "tut1Text": "36 cards: the numbers <b>1 to 12</b>, three of each. Everyone gets a hand (kept <b>sorted low to high</b>) and the rest lie <b>face-down on the table</b>. Your goal: collect <b>Triplets</b> - three cards of the same number.",
    "tut2Header": "Your turn: reveal cards one at a time",
    "tut2Text": "Each reveal is one click. <b>Flip a face-down table card</b>, or click a player's <b>LOWEST</b> or <b>HIGHEST</b> button to make them put that card face-up on the button - you can ask yourself too. Ask the same player again and you get their next card.",
    "tut3Header": "Match... or bust",
    "tut3Text": "If a revealed card does <b>not</b> match the first card of your turn, your turn ends: you all get <b>5 seconds</b> to memorize the cards, then table cards flip back face-down and hand cards go back to their owners. Two matching cards? You may reveal a <b>third</b>. Three of a kind is a <b>Triplet</b> - the cards are set aside for you, and the turn passes to the next player.",
    "tut4Header": "Winning",
    "tut4Text": "<b>Three Triplets</b> win the round. The Triplet of <b>7s</b> wins the round instantly! Round wins are your big score; the Triplets you hold this round show as the small score under your name.",
    "tut5Header": "Memory and deduction",
    "tut5Text": "Table cards go back to the <b>same spot</b>, so remember what you saw. Hands are sorted, so if someone shows a 3 as their lowest, their next lowest is at least a 3. Watch what the others ask for - they are hunting too!",
    "roundHeader": "Round ($1)",
    "roundText": "<b>($1)</b> goes first. ($2) cards each, ($3) face-down on the table. First to ($4) Triplets - or the Triplet of 7s - wins the round!",
    "pickFirstQuestion": "($1), reveal a card (1 of 3): flip a face-down table card, or click a player's LOWEST or HIGHEST.",
    "pickNextQuestion": "($1), you need another ($2)! Reveal card ($3) of 3: a table card, or a player's LOWEST or HIGHEST.",
    "tableRevealHeader": "($1) flips a table card: it's a ($2)!",
    "handRevealHeader": "($1)'s ($2) card is a ($3)!",
    "lowestWord": "lowest",
    "highestWord": "highest",
    "firstRevealText": "First card of the turn. Two more of the same number make a Triplet.",
    "pairRevealText": "A pair of ($1)s! One more ($1) makes a Triplet...",
    "missRevealText": "No match with the ($1). ($2)'s turn is over - table cards flip back.",
    "timeUpHeader": "($1) ran out of time",
    "timeUpText": "The turn passes to the next player.",
    "tripletHeader": "($1) made a Triplet of ($2)s!",
    "tripletText": "That's <b>($1)</b> Triplet(s) for ($2). ($3)",
    "tripletMoreText": "Three Triplets win the round. The turn passes to the next player.",
    "tripletSevensText": "The 7s win the round instantly!",
    "tripletThirdText": "Three Triplets - that's the round!",
    "roundWinHeader": "($1) wins Round ($2)!",
    "roundWinText": "<b>($1)</b> takes the round with ($2) Triplet(s). Round wins: ($3).",
    "loLabelFmt": "($1) Lo",
    "hiLabelFmt": "($1) Hi",
    "clipTitle": "Triplets",
    "secondScoreFormat": "🐣 ($1)",
    "playAgainTitle": "PLAY AGAIN?",
    "wouldYouLikeTo": "Would you like to play another round?",
    "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
    "keepScoresResetScoresOptions": {
        "Keep scores": opt(LIKE, "green"),
        "Reset scores": opt(LIKE, "blue"),
        "I'M SO DONE": opt(DISLIKE, "red"),
    },
    "winnerHeaderFmt": "($1) ($2)!",
    "winsWord": "wins",
    "shareWinWord": "share the win",
}


# ── gameInitOptions ─────────────────────────────────────────────────────────
images = {
    "banner": {"url": IMG["banner"]},
    "wallpaper": {"url": IMG["wallpaper"]},
    "table": {"url": IMG["table"]},
    "cardback": {"url": IMG["cardback"]},
    "lo_button": {"url": IMG["lo_button"]},
    "hi_button": {"url": IMG["hi_button"]},
    "n0": {"url": IMG["cardback"]},          # safe fallback for "no card"
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}
for n in range(1, 13):
    images[f"n{n}"] = {"url": IMG[f"n{n}"]}

game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 3,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [4, 5],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 15,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone hunting for three of a kind.",
                "color": "#4a7c8c", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Reveal cards one at a time and collect three of the same number.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": True,
        }
    ],
    "rolesPreset": {},
    "cheatsheet": {"label": "Cheatsheet", "image": IMG["cheatsheet"]},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "flip": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "miss": "https://res.cloudinary.com/liars-club/video/upload/audio/bubbles.mp3",
            "triplet": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#f3f7f4",
    "textColor": "#342c48",
    "borderColor": "#4a7c8c",
    "cardHandBackgroundImage": IMG["table"],
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", S(
    "ifElse",
    X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
    X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
    X("elseValue", one_list(C("arg1", "players.0"))),
))

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", S("listLength", C("list", "players"))),
    var("currentMinScore", 0),
    var("round", 1),
    var("starterIdx", 0),
    var("turnIdx", 0),
    var("playAgain", True),
    var("reset", False),
    var("roundOver", False),
    var("tripletsToWin", TRIPLETS_TO_WIN),
    var("tableDecksAll", TABLE_DECKS),
    var("loDecksAll", LO_DECKS),
    var("hiDecksAll", HI_DECKS),
    var("handCounts", HAND_COUNTS),
    var("tableCounts", TABLE_COUNTS),
    var("cardWeights", CARD_WEIGHTS),
    var("tableDecks", []),
    var("loDecks", []),
    var("hiDecks", []),
    var("widgetDecks", []),
    var("tripletCount", {}),
    var("tableCardNames", {}),
    var("deadDecks", []),
    var("usedTableDecks", []),
    var("flippedDecks", []),
    var("revNames", []),
    var("revSrcs", []),
    var("revOwners", []),
    var("revImages", []),
    var("clickLoHi", []),
    var("clickable", []),
    var("revealCount", 0),
    var("firstRank", 0),
    var("revRank", 0),
    var("revImage", "n0"),
    var("turnOver", False),
    var("triplet", False),
    var("noPick", False),
    var("acted", False),
    var("isTable", False),
    var("isHand", False),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma
# reference (as shipped in shark / expired); the "Everybody!" literal stays.
tutorial_vote = {
    "key": "createMixVote",
    "payload": {
        "preset": {
            "terminationCondition": "get_all_votes",
            "showResultInRealTime": True,
            "showResultDuration": 2,
            "showResultDelay": 0,
            "point.allowFewerAnswers": True,
            "point.terminationCondition": "get_all_votes",
            "poll.answersQuantity": 1,
            "oneClick": True,
            "allowRevoting": True,
            "poll.terminationCondition": "get_all_votes",
        },
        "cached": {
            "actors": "host",
            "point.targets": "players",
            "point.answersQuantity": "numPlayers",
            "title": "tutorialTitle",
            "poll.targets": "everybodyNobodyTargets",
            "pollVoteTargetsOptions": "everybodyNobodyOptions",
        },
        "computed": {
            "question": fmt("whoNeedsTutorial", X("arg1", name_of(C("id", "host.0")))),
        },
    },
    "saveValueInCache": [
        var("voteResult", cached("lastActionResult.voteResult")),
        var("learners", S(
            "ifElse",
            X("condition", S("contains", C("list", "players"), C("element", "voteResult.0"))),
            C("thenValue", "voteResult"),
            X("elseValue", S(
                "ifElse",
                X("condition", S("contains", C("list", "voteResult"), P("element", "Everybody!"))),
                C("thenValue", "players"),
                P("elseValue", []),
            )),
        )),
        var("tutorial", gt(X("arg1", S("listLength", C("list", "learners"))), P("arg2", 0))),
    ],
}

VIDEOBOX_DECKS = act("createVideoboxDecks", preset={"cardback": "cardback"}, cached_={"players": "players"})
SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
SHOW_SECOND = act("showScore", preset={"secondScore": True, "order": "highest"},
                  cached_={"from": "players", "to": "players", "format": "secondScoreFormat"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createDeck", preset={"name": "triplets_cards", "set": "all", "customName": "supply"}),
    act("createCustomDeck", preset={"name": "hold"}),
    # collected Triplets leave the table into one off-screen deck (who holds which doesn't matter)
    act("createCustomDeck", preset={"name": "collected"}),
    SHOW_SCORE,
    SHOW_SECOND,
    act("setImagesRow", preset={"maxHeight": 140, "images": ["transparent"]}),
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}


def tut(header, text, image=None, images=None, duration=14):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images:
        preset["images"] = images
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 14},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", images=["lo_button", "hi_button"]),
    tut("tut3Header", "tut3Text", images=["n4", "n9"]),
    tut("tut4Header", "tut4Text", image="n7"),
    tut("tut5Header", "tut5Text", image="cardback", duration=12),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

setup_group = group("Setup", [
    LAYOUT,
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)

create_table_decks = group("Create table decks", [
    act("createCustomDeck", preset={"public": True, "facedown": True, "cardback": "cardback", "enlargeOnHover": True},
        computed={"name": sel(C("list", "tableDecksAll"), C("index", "repeatIndex"))}),
], skip=SKIP_AFTER_FIRST_LOOP, repeat={"qnt": len(TABLE_DECKS)})

create_lo_decks = group("Create Lo decks", [
    act("createCustomDeck", preset={"public": True, "emptyImage": IMG["lo_button"], "enlargeOnHover": True},
        computed={"name": sel(C("list", "loDecksAll"), C("index", "repeatIndex"))}),
], skip=SKIP_AFTER_FIRST_LOOP, repeat={"qnt": len(LO_DECKS)})

create_hi_decks = group("Create Hi decks", [
    act("createCustomDeck", preset={"public": True, "emptyImage": IMG["hi_button"], "enlargeOnHover": True},
        computed={"name": sel(C("list", "hiDecksAll"), C("index", "repeatIndex"))}),
], skip=SKIP_AFTER_FIRST_LOOP, repeat={"qnt": len(HI_DECKS)})

round_start = group("Round start", [
    act("emptyAction", svc=[
        var("tripletCount", {}),
        var("tableCardNames", {}),
        var("deadDecks", []),
        var("usedTableDecks", []),
        var("roundOver", False),
        var("turnIdx", S("remainder", C("arg1", "starterIdx"), C("arg2", "numPlayers"))),
        var("starter", sel(C("list", "players"), C("index", "turnIdx"))),
        var("handN", obj_get("handCounts", C("value", "numPlayers"), 5)),
        var("tableN", obj_get("tableCounts", C("value", "numPlayers"), 6)),
        var("loDecks", sub(C("list", "loDecksAll"), 0, C("end", "numPlayers"))),
        var("hiDecks", sub(C("list", "hiDecksAll"), 0, C("end", "numPlayers"))),
        var("tableDecks", sub(C("list", "tableDecksAll"), 0, C("end", "tableN"))),
        var("widgetDecks", S("concat", C("list1", "loDecks"), C("list2", "hiDecks"), C("list3", "tableDecks"))),
        var("tableRows", S("integerDivide",
                           X("arg1", S("add", C("arg1", "tableN"), X("arg2", S("dec", C("arg", "numPlayers"))))),
                           C("arg2", "numPlayers"))),
        var("widgetDims", S("createList", X("arg1", S("add", P("arg1", 2), C("arg2", "tableRows"))),
                            C("arg2", "numPlayers"))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
    act("shuffleDeck", preset={"deck": "supply"}),
    act("dealDeck", preset={"deck": "supply", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players", "qnt": "handN"}),
    act("showAllPlayersHands"),
])

deal_table = group("Deal table cards", [
    act("emptyAction", svc=[var("thisDeck", sel(C("list", "tableDecks"), C("index", "repeatIndex")))]),
    act("moveCards", preset={"type": "deck", "from": "supply", "qnt": 1, "facedown": True},
        cached_={"to": "thisDeck"},
        svc=[var("tableCardNames", obj_set(
            "tableCardNames", C("fieldName", "thisDeck"),
            X("value", S("getObjectField",
                         X("obj", sel(X("list", S("getDeckCards", C("deck", "thisDeck"))), P("index", 0))),
                         P("field", "name")))))]),
], repeat={"qnt": cached("tableN")})

label_decks = group("Label Lo/Hi decks", [
    act("emptyAction", svc=[
        var("p", sel(C("list", "players"), C("index", "repeatIndex"))),
        var("pName", name_of(C("id", "p"))),
    ]),
    act("setDeckLabel",
        computed={"deck": sel(C("list", "loDecksAll"), C("index", "repeatIndex")),
                  "label": fmt("loLabelFmt", C("arg1", "pName"))}),
    act("setDeckLabel",
        computed={"deck": sel(C("list", "hiDecksAll"), C("index", "repeatIndex")),
                  "label": fmt("hiLabelFmt", C("arg1", "pName"))}),
], repeat=REPEAT_PLAYERS)

show_board = group("Show board", [
    act("createGenericCardWidget",
        preset={"cardback": "cardback", "backgroundImage": IMG["table"], "ratio": "1"},
        cached_={"dimensions": "widgetDims", "decks": "widgetDecks"}),
    act("createNotification", preset={"duration": 5}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("roundHeader", C("arg1", "round")),
            "text": fmt("roundText", X("arg1", name_of(C("id", "starter"))), C("arg2", "handN"),
                        C("arg3", "tableN"), C("arg4", "tripletsToWin")),
        }),
])

# ── the turn loop ───────────────────────────────────────────────────────────
turn_setup = group("Turn setup", [
    act("emptyAction", svc=[
        var("current", sel(C("list", "players"), C("index", "turnIdx"))),
        var("currentName", name_of(C("id", "current"))),
        var("revealCount", 0),
        var("firstRank", 0),
        var("revNames", []),
        var("revSrcs", []),
        var("revOwners", []),
        var("revImages", []),
        var("flippedDecks", []),
        var("turnClicked", []),
        var("turnOver", False),
        var("triplet", False),
        var("noPick", False),
        var("acted", False),
        var("isTable", False),
        var("isHand", False),
        var("clickLoHi", S("listsSubtract",
                           X("list1", S("concat", C("list1", "loDecks"), C("list2", "hiDecks"))),
                           C("list2", "deadDecks"))),
    ]),
    act("highlightPlayers", preset={"color": "red"}, computed={"listOfPlayers": one_list(C("arg1", "current"))}),
])

SKIP_TURN_OVER = cached("turnOver")

pick = act(
    "selectCentralWidgetDeck",
    preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
    cached_={"decks": "clickable"},
    computed={
        "actors": one_list(C("arg1", "current")),
        "playList.1": one_list(C("arg1", "current")),
        "question": S("ifElse",
                      X("condition", eq(C("arg1", "revealCount"), P("arg2", 0))),
                      X("thenValue", fmt("pickFirstQuestion", C("arg1", "currentName"))),
                      X("elseValue", fmt("pickNextQuestion", C("arg1", "currentName"), C("arg2", "firstRank"),
                                         X("arg3", S("inc", C("arg", "revealCount")))))),
        "duration": S("ifElse",
                      X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", "current"))),
                      P("thenValue", PICK_SECONDS), P("elseValue", 1)),
    },
    skip=SKIP_TURN_OVER,
    svc=[
        var("acted", True),
        var("clicked", obj_get("lastActionResult", C("value", "current"), "none")),
        var("noPick", eq(C("arg1", "clicked"), P("arg2", "none"))),
        var("isTable", S("contains", C("list", "tableDecks"), C("element", "clicked"))),
        var("loIdx", S("indexOf", C("list", "loDecks"), C("element", "clicked"))),
        var("hiIdx", S("indexOf", C("list", "hiDecks"), C("element", "clicked"))),
        var("isLo", gte(C("arg1", "loIdx"), P("arg2", 0))),
        var("isHand", NOT(X("arg", OR(C("arg1", "isTable"), C("arg2", "noPick"))))),
        var("targetIdx", S("maxValue", X("list", S("createList", C("arg1", "loIdx"), C("arg2", "hiIdx"), P("arg3", 0))))),
        var("targetPlayer", sel(C("list", "players"), C("index", "targetIdx"))),
        var("targetName", name_of(C("id", "targetPlayer"))),
        var("handNames", S("getObjectFieldList", X("list", S("playerHand", C("playerId", "targetPlayer"))),
                           P("field", "name"))),
        var("availNames", S("listsSubtract", C("list1", "handNames"), C("list2", "revNames"))),
        var("availWeights", S("listByDictionary", C("list", "availNames"), C("dict", "cardWeights"))),
        var("pickW", S("ifElse", C("condition", "isLo"),
                       X("thenValue", S("minValue", X("list", S("append", C("list", "availWeights"), P("element", 99))))),
                       X("elseValue", S("maxValue", X("list", S("append", C("list", "availWeights"), P("element", 0))))))),
        var("pickIdx", S("indexOf", X("list", S("append", C("list", "availWeights"), C("element", "pickW"))),
                         C("element", "pickW"))),
        var("handCardName", sel(X("list", S("append", C("list", "availNames"), P("element", "none"))),
                                C("index", "pickIdx"))),
        var("remainingAfter", S("dec", X("arg", S("listLength", C("list", "availNames"))))),
        var("tableCardName", obj_get("tableCardNames", C("value", "clicked"), "none")),
        var("revName", S("ifElse", C("condition", "isTable"), C("thenValue", "tableCardName"),
                         X("elseValue", S("ifElse", C("condition", "isHand"), C("thenValue", "handCardName"),
                                          P("elseValue", "none"))))),
        var("revRank", obj_get("cardWeights", C("value", "revName"), 0)),
        var("revImage", S("formatString", P("format", "n($1)"), C("arg1", "revRank"))),
        var("isFirst", eq(C("arg1", "revealCount"), P("arg2", 0))),
        var("isMatch", OR(C("arg1", "isFirst"), X("arg2", eq(C("arg1", "revRank"), C("arg2", "firstRank"))))),
        var("valid", NOT(C("arg", "noPick"))),
        var("firstRank", S("ifElse", X("condition", AND(C("arg1", "valid"), C("arg2", "isFirst"))),
                           C("thenValue", "revRank"), C("elseValue", "firstRank"))),
        var("revNames", S("ifElse", C("condition", "valid"),
                          X("thenValue", S("append", C("list", "revNames"), C("element", "revName"))),
                          C("elseValue", "revNames"))),
        var("revSrcs", S("ifElse", C("condition", "valid"),
                         X("thenValue", S("append", C("list", "revSrcs"), C("element", "clicked"))),
                         C("elseValue", "revSrcs"))),
        var("revOwners", S("ifElse", C("condition", "valid"),
                           X("thenValue", S("append", C("list", "revOwners"),
                                            X("element", S("ifElse", C("condition", "isTable"), P("thenValue", "table"),
                                                           C("elseValue", "targetPlayer"))))),
                           C("elseValue", "revOwners"))),
        var("revImages", S("ifElse", C("condition", "valid"),
                           X("thenValue", S("append", C("list", "revImages"), C("element", "revImage"))),
                           C("elseValue", "revImages"))),
        var("turnClicked", S("ifElse", C("condition", "valid"),
                             X("thenValue", S("append", C("list", "turnClicked"), C("element", "clicked"))),
                             C("elseValue", "turnClicked"))),
        var("flippedDecks", S("ifElse", C("condition", "isTable"),
                              X("thenValue", S("append", C("list", "flippedDecks"), C("element", "clicked"))),
                              C("elseValue", "flippedDecks"))),
        var("revealCount", S("ifElse", C("condition", "valid"), X("thenValue", S("inc", C("arg", "revealCount"))),
                             C("elseValue", "revealCount"))),
        var("turnOver", OR(C("arg1", "noPick"), X("arg2", NOT(C("arg", "isMatch"))))),
        var("triplet", AND(C("arg1", "valid"), C("arg2", "isMatch"),
                           X("arg3", eq(C("arg1", "revealCount"), P("arg2", 3))))),
        var("targetExhausted", AND(C("arg1", "isHand"), X("arg2", eq(C("arg1", "remainingAfter"), P("arg2", 0))))),
        var("clickLoHi", S("ifElse", C("condition", "targetExhausted"),
                           X("thenValue", S("listsSubtract", C("list1", "clickLoHi"),
                                            X("list2", S("createList",
                                                         X("arg1", sel(C("list", "loDecksAll"), C("index", "targetIdx"))),
                                                         X("arg2", sel(C("list", "hiDecksAll"), C("index", "targetIdx"))))))),
                           C("elseValue", "clickLoHi"))),
    ],
)

reveal_group = group("Reveal", [
    act("emptyAction", svc=[
        var("acted", False),
        var("clickable", S("concat",
                           X("list1", S("listsSubtract", C("list1", "tableDecks"),
                                        X("list2", S("concat", C("list1", "flippedDecks"), C("list2", "usedTableDecks"))))),
                           C("list2", "clickLoHi"))),
        var("turnOver", OR(C("arg1", "turnOver"),
                           X("arg2", eq(X("arg1", S("listLength", C("list", "clickable"))), P("arg2", 0))))),
    ]),
    pick,
    act("highlightDecks", preset={"color": "#f5c442"}, cached_={"decks": "turnClicked"},
        skip=NOT(X("arg", AND(C("arg1", "acted"), C("arg2", "valid"))))),
    act("flipOverTopCard", cached_={"deck": "clicked"},
        skip=NOT(X("arg", AND(C("arg1", "acted"), C("arg2", "isTable"))))),
    # a hand card is taken from its owner and laid face-up on the spot that asked for it
    act("recallCards", cached_={"deck": "clicked"},
        computed={"targets": one_list(C("arg1", "targetPlayer")), "cardNames": one_list(C("arg1", "handCardName"))},
        skip=NOT(X("arg", AND(C("arg1", "acted"), C("arg2", "isHand"), C("arg3", "valid"))))),
    act("emptyAction", preset={"sounds.list": ["soundboard.flip"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"},
        skip=NOT(X("arg", AND(C("arg1", "acted"), C("arg2", "valid"))))),
    # gap: the next pick's reminder (or the triplet fanfare) would otherwise land on the flip
    sound_gap("flip", skip=NOT(X("arg", AND(C("arg1", "acted"), C("arg2", "valid"))))),
    # a mismatch ends the turn: give everyone five seconds to memorize the cards
    act("emptyAction", preset={"delay": 5},
        skip=NOT(X("arg", AND(C("arg1", "acted"), C("arg2", "valid"), X("arg3", NOT(C("arg", "isMatch"))))))),
], repeat={"qnt": 3})

time_up = group("Time's up", [
    act("createNotification", preset={"duration": 2, "sounds.list": ["soundboard.miss"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "text": "timeUpText"},
        computed={"header": fmt("timeUpHeader", C("arg1", "currentName"))}),
    sound_gap("miss"),   # the next player's pick reminder follows
], skip=[NOT(C("arg", "noPick"))])

collect_triplet = group("Collect triplet", [
    act("emptyAction", svc=[
        var("cName", sel(C("list", "revNames"), C("index", "repeatIndex"))),
        var("cSrc", sel(C("list", "revSrcs"), C("index", "repeatIndex"))),
        var("cOwner", sel(C("list", "revOwners"), C("index", "repeatIndex"))),
        var("fromHand", NOT(X("arg", eq(C("arg1", "cOwner"), P("arg2", "table"))))),
        var("usedTableDecks", S("ifElse", C("condition", "fromHand"), C("thenValue", "usedTableDecks"),
                                X("elseValue", S("append", C("list", "usedTableDecks"), C("element", "cSrc"))))),
    ]),
    act("moveCards", preset={"type": "deck", "to": "collected"}, cached_={"from": "cSrc"},
        computed={"cardNames": one_list(C("arg1", "cName"))}),
    act("emptyAction", skip=NOT(C("arg", "fromHand")),
        svc=[
            var("ownerIdx", S("indexOf", C("list", "players"), C("element", "cOwner"))),
            var("ownerEmpty", eq(X("arg1", S("listLength", X("list", S("playerHand", C("playerId", "cOwner"))))),
                                 P("arg2", 0))),
            var("deadDecks", S("ifElse", C("condition", "ownerEmpty"),
                               X("thenValue", S("unique", X("list", S("concat", C("list1", "deadDecks"),
                                                                       X("list2", S("createList",
                                                                                    X("arg1", sel(C("list", "loDecksAll"), C("index", "ownerIdx"))),
                                                                                    X("arg2", sel(C("list", "hiDecksAll"), C("index", "ownerIdx"))))))))),
                               C("elseValue", "deadDecks"))),
        ]),
], skip=[NOT(C("arg", "triplet"))], repeat={"qnt": 3})

score_triplet = group("Score triplet", [
    act("emptyAction", svc=[
        var("myTriplets", S("inc", X("arg", obj_get("tripletCount", C("value", "current"), 0)))),
        var("tripletCount", obj_set("tripletCount", C("fieldName", "current"), C("value", "myTriplets"))),
        var("isSevens", eq(C("arg1", "firstRank"), P("arg2", INSTANT_WIN_RANK))),
        var("roundOver", OR(C("arg1", "isSevens"),
                            X("arg2", gte(C("arg1", "myTriplets"), C("arg2", "tripletsToWin"))))),
    ]),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(C("arg1", "current"))), C("arg2", "myTriplets"), P("arg3", True)])}),
    act("createNotification",
        preset={"duration": 5, "sounds.list": ["soundboard.triplet"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "image": "revImage"},
        computed={
            "header": fmt("tripletHeader", C("arg1", "currentName"), C("arg2", "firstRank")),
            "text": fmt("tripletText", C("arg1", "myTriplets"), C("arg2", "currentName"),
                        X("arg3", S("ifElse", C("condition", "isSevens"), C("thenValue", "tripletSevensText"),
                                    X("elseValue", S("ifElse", C("condition", "roundOver"),
                                                     C("thenValue", "tripletThirdText"),
                                                     C("elseValue", "tripletMoreText")))))),
        }),
    sound_gap("triplet"),   # the next player's pick reminder, or the round-win clap, follows
], skip=[NOT(C("arg", "triplet"))])

return_hand_cards = group("Return hand cards", [
    act("emptyAction", svc=[
        var("rName", sel(C("list", "revNames"), C("index", "repeatIndex"))),
        var("rSrc", sel(C("list", "revSrcs"), C("index", "repeatIndex"))),
        var("rOwner", sel(C("list", "revOwners"), C("index", "repeatIndex"))),
    ]),
    act("dealDeck", preset={"qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"deck": "rSrc"},
        computed={"targets": one_list(C("arg1", "rOwner")), "cardNames": one_list(C("arg1", "rName"))},
        skip=eq(C("arg1", "rOwner"), P("arg2", "table"))),
], skip=[cached("triplet")], repeat={"qnt": S("listLength", C("list", "revNames"))})

flip_back = group("Flip table cards back", [
    act("emptyAction", svc=[var("flipDeck", sel(C("list", "flippedDecks"), C("index", "repeatIndex")))]),
    act("moveCards", preset={"type": "deck", "to": "hold", "facedown": True}, cached_={"from": "flipDeck"}),
    act("moveCards", preset={"type": "deck", "from": "hold", "facedown": True}, cached_={"to": "flipDeck"}),
], skip=[cached("triplet")], repeat={"qnt": S("listLength", C("list", "flippedDecks"))})

advance_turn = group("Advance turn", [
    act("removeAllHighlights"),
    act("removeAllHighlightDecks"),
    act("emptyAction", svc=[
        # the turn always passes, Triplet or not (Ankit 2026-10-02: no extra turn for a Triplet)
        var("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        var("isActionLoop", NOT(C("arg", "roundOver"))),
    ]),
])

turn_loop = [turn_setup, reveal_group, time_up, collect_triplet, score_triplet, return_hand_cards, flip_back,
             advance_turn]

# ── end of round ────────────────────────────────────────────────────────────
round_over = group("Round over", [
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "current"))), P("arg2", 1)])}),
    # sound first on its own emptyAction, then the animation with a delay of the sound's length, rounded, 1-3 s
    # (clap 2.5 s -> 2; delay-on-the-animation rule 2026-10-03)
    act("emptyAction", preset={"sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
    act("animateBox", preset={"animation": "winner", "delay": 2}, computed={"userIds": one_list(C("arg1", "current"))}),
    act("createNotification", preset={"duration": 6},
        cached_={"to": "players", "image": "revImage"},
        computed={
            "header": fmt("roundWinHeader", C("arg1", "currentName"), C("arg2", "round")),
            "text": fmt("roundWinText", C("arg1", "currentName"), C("arg2", "myTriplets"),
                        X("arg3", S("getPlayerScore", C("playerId", "current")))),
        }),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    # End-of-round host vote — emeralds.json, hoisted the way willpower.json does it.
    {
        "key": "createVote",
        "payload": {
            "preset": {
                "type": "target_poll",
                "terminationCondition": "get_majority",
                "showResultInRealTime": True,
                "showResultDuration": 1,
                "showResultDelay": 0,
                "duration": 120,
                "allowRevoting": True,
            },
            "cached": {
                "actors": "host",
                "title": "playAgainTitle",
                "question": "wouldYouLikeTo",
                "targets": "resetScoresKeepScoresTargets",
                "pollVoteTargetsOptions": "keepScoresResetScoresOptions",
            },
        },
        "saveValueInCache": [
            var("playAgain", NOT(X("arg", S("isTargetGotMajority", C("voteResult", "lastActionResult"),
                                                P("target", "I'M SO DONE"))))),
            var("reset", S("isTargetGotMajority", C("voteResult", "lastActionResult"), P("target", "Reset scores"))),
        ],
    },
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
], skip=[NOT(C("arg", "reset"))])

recall_piles = group("Recall collected", [
    act("moveCards", preset={"type": "deck", "from": "collected", "to": "supply"},
        skip=deck_empty(P("deck", "collected"))),
])

recall_table = group("Recall table", [
    act("emptyAction", svc=[var("thisDeck", sel(C("list", "tableDecksAll"), C("index", "repeatIndex")))]),
    act("moveCards", preset={"type": "deck", "to": "supply"}, cached_={"from": "thisDeck"},
        skip=deck_empty(C("deck", "thisDeck"))),
], repeat={"qnt": len(TABLE_DECKS)})

end_round = group("End round", [
    act("recallCards", preset={"deck": "supply"}, cached_={"targets": "players"}),
    act("emptyAction", svc=[
        var("currentMinScore", S("getMinCurrentScore")),
        var("round", S("inc", C("arg", "round"))),
        var("starterIdx", S("remainder", X("arg1", S("inc", C("arg", "starterIdx"))), C("arg2", "numPlayers"))),
    ]),
], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    setup_group,
    create_table_decks,
    create_lo_decks,
    create_hi_decks,
    round_start,
    deal_table,
    label_decks,
    show_board,
    turn_loop,
    round_over,
    reset_scores,
    recall_piles,
    recall_table,
    end_round,
    change_players,
]

# ── spectator transitions (fire only between rounds, when every card is back
#    in `supply` and the piles are empty) ───────────────────────────────────
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
    SHOW_SECOND,
    LAYOUT,
]

player_to_spectator = [
    act("recallCards", preset={"deck": "supply"}, cached_={"targets": "oldPlayer"}),
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
    LAYOUT,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("hideAllPlayersHands"),
    act("setImagesRow", preset={"maxHeight": 10, "images": ["transparent"]}),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": fmt(
            "winnerHeaderFmt", C("arg1", "winner"),
            X("arg2", S("ifElse",
                        X("condition", eq(X("arg1", S("listLength", X("list", S("getPlayersWithMaxScore")))), P("arg2", 1))),
                        C("thenValue", "winsWord"), C("elseValue", "shareWinWord"))))}),
    act("endClip"),
]

game = {
    "gameInitOptions": game_init,
    "visualSettings": visual_settings,
    "turnPlayerToSpectatorActions": player_to_spectator,
    "turnSpectatorToPlayerActions": spectator_to_player,
    "beforeLoopActions": before_loop,
    "gameLoop": game_loop,
    "winCondition": {},
    "playersWinCondition": {
        "gameOverCondition": NOT(C("arg", "playAgain")),
        "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore"))),
    },
    "winnersInfo": {"userIds": S("getPlayersWithMaxScore")},
    "postGameActions": post_game,
}

# Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
