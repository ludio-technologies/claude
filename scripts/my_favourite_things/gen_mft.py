#!/usr/bin/env python3
"""Build game_jsons/my_favourite_things.json — My Favourite Things.

A trick-taking party game: each player types their top-5 favourites (rank 1 =
most loved) plus one hated thing (the broken heart, rank 0) in a category from
the bank; the six answers become runtime text cards that are dealt to the
neighbour, who plays them in six tricks without knowing the ranks. Lowest rank
wins; a broken heart beats a #1 only.

Skeleton: Braggart's trick loop (ordinal roles, per-trick decks, evaluate loop),
Wisecrack's smart-parallel per-player createInput, the standard kit (tutorial
mixVote + play-again vote + postGame winner in the validator-approved hoisted
form used by Expired/Ballpark). All player-facing copy lives in
gameInitOptions.strings.Default.

  python3 scripts/my_favourite_things/gen_mft.py
  python3 documentation/validate_game_json.py game_jsons/my_favourite_things.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "mft_images.json")))
BANK = json.load(open(os.path.join(REPO, "new_games_2026", "content", "my_favourite_things.json")))
OUT = os.path.join(REPO, "game_jsons", "my_favourite_things.json")

MAX_PLAYERS = 6
INPUT_SECONDS = 35        # per answer box for a connected player
PLAY_SECONDS = 30         # per card play
LAYOUT_PERCENT = 45
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
CARD_COLORS = ["#ffd6e0", "#d6f5e3", "#d9e8ff", "#fff3c4", "#e8dcff", "#ffe0c2"]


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


def group(name, actions, skip=None, repeat=None, parallel=None, check_win=False, flags=None):
    g = {"name": name}
    if flags:
        g.update(flags)
    if skip is not None:
        g["skipCondition"] = skip
    if repeat is not None:
        g["repeat"] = repeat
    if parallel is not None:
        g["parallel"] = parallel
    if check_win:
        g["checkWinCondition"] = True
    g["actions"] = actions
    return g


def NOT(arg):
    return S("logicalNOT", arg)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def one_list(param):
    return S("createList", param)


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default)


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def fmt(format_key, *args):
    return S("formatString", C("format", format_key), *args)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def deck_at(prefix, index_param):
    return S("formatString", P("format", prefix + "($1)"), index_param)


def player_at(index_param):
    return S("selectElement", C("list", "players"), index_param)


def connected_duration(player_param, seconds):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), player_param)),
             P("thenValue", seconds), P("elseValue", 1))


REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
PARALLEL_PLAYERS = {"type": "smart", "qnt": cached("numPlayers")}


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to My Favourite Things!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play - Part 1: write",
    "tut1Text": "Every round you get a <b>category</b> (pizza toppings, holiday destinations...). Type your <b>top 5 favourites in order</b> - #1 is the one you love most - and then one thing in that category you <b>cannot stand</b>: your <b>broken heart</b>.",
    "tut2Header": "How to play - Part 2: swap",
    "tut2Text": "Your six answers become cards and are dealt to the player <b>next to you</b>. You play with someone else's opinions: you can read the words, but the ranking underneath is hidden. Everyone's lists are shown at the start of the round, so argue away!",
    "tut3Header": "How to play - Part 3: tricks",
    "tut3Text": "Six tricks. The leader plays any card, everyone else plays any card, then the ranks are revealed. The <b>LOWEST rank wins</b> - a #1 favourite beats everything... except the <b>broken heart</b>, which beats a #1 but loses to everything else. Ties go to the card played first. The winner leads the next trick.",
    "tut4Header": "How to play - Part 4: scoring",
    "tut4Text": "<b>1 point</b> per trick won. <b>+2 bonus</b> for winning with a #1 favourite. And if a broken heart wins a trick, the player who <b>wrote</b> it gets <b>+1</b> for the schadenfreude. Play as many rounds as you like with fresh categories - most points wins!",
    "roundHeader": "Round ($1): write your favourites!",
    "roundText": "Everyone gets a category. Type your <b>top 5 favourites in order</b> (#1 = the one you love most), then one thing you <b>cannot stand</b>. Your list is dealt to the player on your <b>($2)</b>, who plays it in the tricks.",
    "leftWord": "left",
    "rightWord": "right",
    "inputTitle": "My favourite things",
    "askRank1": "($1) - ($2). Your #1 FAVOURITE: the one you love most.",
    "askRank2": "($1) - ($2). Your #2 favourite?",
    "askRank3": "($1) - ($2). Your #3 favourite?",
    "askRank4": "($1) - ($2). Your #4 favourite?",
    "askRank5": "($1) - ($2). Your #5 favourite?",
    "askHate": "($1) - ($2). Now the BROKEN HEART: one you cannot stand.",
    "blankAnswer": "(left blank)",
    "sentHeader": "Got it!",
    "sentText": "Your six answers are on their way to <b>($1)</b>. Waiting for the others to finish writing...",
    "readoutHeader": "The lists are dealt!",
    "readoutLine": "<b>($1)</b> plays <b>($2)</b>'s ($3): ($4)<br/>",
    "readoutFooter": "<br/>Items are shown in a random order. Lowest rank wins each trick - guess what your neighbour loves most!",
    "deckLabel": "($1): ($2)",
    "revealLabel": "($1): ($2)",
    "rankLabels": {"0": "BROKEN HEART", "1": "#1 favourite", "2": "#2", "3": "#3", "4": "#4", "5": "#5"},
    "playACard": "($1), play a card! Lowest rank wins the trick.",
    "leadACard": "($1), you lead this trick - play any card.",
    "winsTrick": "($1) wins the trick with \"($2)\"!",
    "revealLine": "<b>($1)</b>: ($2) - ($3)<br/>",
    "bonusOneText": "<br/>Won with a #1 favourite: <b>+2 bonus</b>!",
    "heartWinText": "<br/>A broken heart wins the trick - <b>($1)</b> wrote it and gets <b>+1</b>.",
    "noBonusText": "",
    "clipTitle": "My Favourite Things - Round ($1)",
    "secondScoreFormat": "($1) ❤️",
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
    "categoryBank": [{"category": it["category"], "hint": it["hint"]} for it in BANK["items"]],
}

ORDINALS = ["1st", "2nd", "3rd", "4th", "5th", "6th"]

# ── gameInitOptions ─────────────────────────────────────────────────────────
game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 3,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [4, 5, 6],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 6,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone plays with a neighbour's favourites.",
                "color": "#e25470", "roles": ["player"] + ORDINALS}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Rank your favourites, then win tricks with someone else's.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": False,
        }
    ] + [{"roleInfo": {"id": o, "name": o, "team": "all"}, "isRequired": False} for o in ORDINALS],
    "rolesPreset": {},
    "images": {
        "banner": {"url": IMG["banner"]},
        "wallpaper": {"url": IMG["wallpaper"]},
        "cardback": {"url": IMG["cardback"]},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/my_favourite_things/winner.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#fff2f5",
    "textColor": "#3a1e2c",
    "borderColor": "#e25470",
    "increaseHandHeight": True,
    "cardHandBackgroundImage": WOOD,
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", S(
    "ifElse",
    X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
    X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
    X("elseValue", one_list(C("arg1", "players.0"))),
))

ALL_TRICK_DECKS = [f"trick_{i}" for i in range(MAX_PLAYERS)]
TRICK_DECKS_SVC = var("trickDecks", S("sublist", P("list", ALL_TRICK_DECKS), P("start", 0), C("end", "numPlayers")))

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", S("listLength", C("list", "players"))),
    TRICK_DECKS_SVC,
    var("leader", S("selectElement", C("list", "players"), P("index", 0))),
    var("roundIndex", 0),
    var("playAgain", True),
    var("reset", False),
    var("currentMinScore", 0),
    var("dimensions", {"3": [1, 3], "4": [1, 4], "5": [1, 5], "6": [2, 3]}),
    var("ordinal", {str(i): o for i, o in enumerate(ORDINALS)}),
    var("cardColors", CARD_COLORS),
    var("slotRanks", [0, 1, 2, 3, 4, 5]),
    var("catDeck", S("shuffleList", C("list", "categoryBank"))),
    var("catPtr", 0),
    var("tricksWon", {}),
    var("answers", {}),
    var("rankByCard", {}),
    var("authorByCard", {}),
    var("textByCard", {}),
    var("heldCategory", {}),
    var("trickPlayers", []),
    var("trickRanks", []),
    var("trickTexts", []),
    var("trickNames", []),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — enigma/emeralds reference in the validator-approved hoisted
# form (as shipped by Expired/Ballpark); the "Everybody!" comparison stays literal.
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
            "question": fmt("whoNeedsTutorial", X("arg1", S("getPlayerNameById", C("id", "host.0")))),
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
    act("createCustomDeck", preset={"name": "discard"}),
] + [
    act("createCustomDeck", preset={"name": f"pool_{i}"}) for i in range(MAX_PLAYERS)
] + [
    act("createCustomDeck", preset={"name": d, "public": True}) for d in ALL_TRICK_DECKS
] + [
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    LAYOUT,
    SHOW_SCORE,
    SHOW_SECOND,
    act("showHand", preset={"to": "spectators"}, cached_={"from": "players"}),
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]


def tut(header, text, image=None, duration=15):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 15},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text"),
    tut("tut3Header", "tut3Text"),
    tut("tut4Header", "tut4Text", image="winner"),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

# Round setup: draw one category per player from the shuffled bank (reshuffle when it
# runs low), decide the pass direction (left on even rounds, right on odd), reset state.
cat_needed = S("add", C("arg1", "catPtr"), C("arg2", "numPlayers"))
round_setup = group("Round setup", [
    act("emptyAction", svc=[
        var("roundNumber", S("inc", C("arg", "roundIndex"))),
        var("needReshuffle", gt(X("arg1", cat_needed), X("arg2", S("listLength", C("list", "catDeck"))))),
        var("catDeck", S("ifElse", C("condition", "needReshuffle"),
                         X("thenValue", S("shuffleList", C("list", "catDeck"))), C("elseValue", "catDeck"))),
        var("catPtr", S("ifElse", C("condition", "needReshuffle"), P("thenValue", 0), C("elseValue", "catPtr"))),
        var("catEnd", cat_needed),
        var("roundCats", S("sublist", C("list", "catDeck"), C("start", "catPtr"), C("end", "catEnd"))),
        var("catPtr", cached("catEnd")),
        var("categoryByPlayer", S("createDict", C("keys", "players"),
                                  X("values", S("getObjectFieldList", C("list", "roundCats"), P("field", "category"))))),
        var("hintByPlayer", S("createDict", C("keys", "players"),
                              X("values", S("getObjectFieldList", C("list", "roundCats"), P("field", "hint"))))),
        var("passLeft", eq(X("arg1", S("remainder", C("arg1", "roundIndex"), P("arg2", 2))), P("arg2", 0))),
        var("passOffset", S("ifElse", C("condition", "passLeft"), P("thenValue", 1),
                            X("elseValue", S("dec", C("arg", "numPlayers"))))),
        var("directionWord", S("ifElse", C("condition", "passLeft"), C("thenValue", "leftWord"), C("elseValue", "rightWord"))),
        var("tricksWon", {}),
        var("answers", {}),
        var("rankByCard", {}),
        var("authorByCard", {}),
        var("textByCard", {}),
        var("heldCategory", {}),
        var("readoutText", ""),
    ]),
    act("startClip", computed={"title": fmt("clipTitle", C("arg1", "roundNumber"))}),
    act("createNotification", preset={"duration": 6}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("roundHeader", C("arg1", "roundNumber")),
            "text": fmt("roundText", C("arg1", "roundNumber"), C("arg2", "directionWord")),
        }),
])

# Write favourites: one smart-parallel branch per player, six private inputs each.
# Per-branch temps (wPlayer...) follow the Sketchophone / Categorical precedent of
# saving spaIndex-derived vars in a leading emptyAction inside a smart block.
ASK_KEYS = {1: "askRank1", 2: "askRank2", 3: "askRank3", 4: "askRank4", 5: "askRank5", 0: "askHate"}


def answer_input(k, first=False):
    preset = {"type": "text", "terminationCondition": "get_all_values", "scope": "player",
              "private": True, "vertical": True}
    cached_ = {"title": "inputTitle", "actors": "wActor", "duration": "wDuration"}
    if first:
        preset["sounds.list"] = ["soundboard.reminder"]
        preset["sounds.waitForSoundEnd"] = False
        cached_["playList.0"] = "wActor"
    return act(
        "createInput", preset=preset, cached_=cached_,
        computed={"question": fmt(ASK_KEYS[k], C("arg1", "wCategory"), C("arg2", "wHint"))},
        svc=[var("answers", obj_set(
            "answers",
            X("fieldName", S("formatString", P("format", "($1)_($2)"), C("arg1", "wPlayer"), P("arg2", k))),
            X("value", S("selectElement",
                         X("list", S("append",
                                     X("list", S("listsSubtract",
                                                 X("list1", S("getObjectValues", C("obj", "lastActionResult"))),
                                                 P("list2", [""]))),
                                     C("element", "blankAnswer"))),
                         P("index", 0))),
        ))],
    )


write_group = group("Write favourites", [
    act("emptyAction", svc=[
        var("wPlayer", player_at(C("index", "spaIndex"))),
        var("wActor", one_list(C("arg1", "wPlayer"))),
        var("wDuration", connected_duration(C("element", "wPlayer"), INPUT_SECONDS)),
        var("wCategory", S("toUpperCase", X("text", obj_get("categoryByPlayer", C("value", "wPlayer"), P("defaultValue", "things"))))),
        var("wHint", obj_get("hintByPlayer", C("value", "wPlayer"), P("defaultValue", "anything goes"))),
        var("wRecipient", player_at(X("index", S("remainder",
                                                 X("arg1", S("add", C("arg1", "spaIndex"), C("arg2", "passOffset"))),
                                                 C("arg2", "numPlayers"))))),
    ]),
    answer_input(1, first=True),
    answer_input(2),
    answer_input(3),
    answer_input(4),
    answer_input(5),
    answer_input(0),
    act("createNotification", preset={"duration": 5},
        cached_={"to": "wActor", "header": "sentHeader"},
        computed={"text": fmt("sentText", X("arg1", name_of(C("id", "wRecipient"))))}),
], parallel=PARALLEL_PLAYERS)


# Build hands: for each author, six text cards (created in a random slot order so the
# pool order never mirrors the ranks), bookkeeping dicts, then deal to the recipient.
def answer_of(k):
    return obj_get("answers", X("value", S("formatString", P("format", "($1)_($2)"), C("arg1", "author"), P("arg2", k))),
                   C("defaultValue", "blankAnswer"))


def card_name(j):
    # j = creation order (random w.r.t. rank), so the name never hints at the rank
    return S("formatString", P("format", "r($1)_a($2)_c($3)"), C("arg1", "roundIndex"), C("arg2", "repeatIndex"), P("arg3", j))


def make_card(j):
    return act("createCard",
               preset={"fontHeightPercentage": 9, "textColor": "#3a1e2c", "type": "mft", "enlargeOnHover": True,
                       "weight": j},
               cached_={"deck": "poolDeck", "background": "cardColor",
                        "cardText": f"dealTexts.{j}", "label": f"dealTexts.{j}", "name": f"cardNames.{j}"})


build_hands = group("Build hands", [
    act("emptyAction", svc=[
        var("author", player_at(C("index", "repeatIndex"))),
        var("recipientIdx", S("remainder", X("arg1", S("add", C("arg1", "repeatIndex"), C("arg2", "passOffset"))),
                              C("arg2", "numPlayers"))),
        var("recipient", player_at(C("index", "recipientIdx"))),
        var("poolDeck", deck_at("pool_", C("arg1", "recipientIdx"))),
        var("cardColor", S("selectElement", C("list", "cardColors"), C("index", "repeatIndex"))),
        var("authorCat", obj_get("categoryByPlayer", C("value", "author"), P("defaultValue", "things"))),
        # cardTexts[k] = the answer with rank k (0 = broken heart, 1..5 = favourites)
        var("cardTexts", S("createList", *[X(f"arg{k + 1}", answer_of(k)) for k in range(6)])),
        # slotOrder[j] = the rank of the j-th card created; random, so neither the pool
        # order nor the card name mirrors the ranking
        var("slotOrder", S("shuffleList", C("list", "slotRanks"))),
        var("dealTexts", S("createList", *[X(f"arg{j + 1}", S("selectElement", C("list", "cardTexts"), C("index", f"slotOrder.{j}")))
                                           for j in range(6)])),
        var("cardNames", S("createList", *[X(f"arg{j + 1}", card_name(j)) for j in range(6)])),
        var("rankByCard", S("setCachedObjectFieldsValues", P("objectName", "rankByCard"),
                            C("fieldsNames", "cardNames"), C("values", "slotOrder"))),
        var("authorByCard", S("setCachedObjectFieldsValues", P("objectName", "authorByCard"),
                              C("fieldsNames", "cardNames"),
                              X("values", S("createItemList", P("length", 6), C("item", "author"))))),
        var("textByCard", S("setCachedObjectFieldsValues", P("objectName", "textByCard"),
                            C("fieldsNames", "cardNames"), C("values", "dealTexts"))),
        var("heldCategory", obj_set("heldCategory", C("fieldName", "recipient"), C("value", "authorCat"))),
        var("readoutText", S("formatString", P("format", "($1)($2)"), C("arg1", "readoutText"),
                             X("arg2", fmt("readoutLine",
                                           X("arg1", name_of(C("id", "recipient"))),
                                           X("arg2", name_of(C("id", "author"))),
                                           X("arg3", S("toUpperCase", C("text", "authorCat"))),
                                           X("arg4", S("listToString",
                                                       X("list", S("shuffleList", C("list", "cardTexts"))),
                                                       P("delimiter", ", "))))))),
    ]),
] + [make_card(j) for j in range(6)] + [
    act("dealDeck", preset={"qnt": 6, "sortBy": "weight", "order": "asc"},
        cached_={"deck": "poolDeck"}, computed={"targets": one_list(C("arg1", "recipient"))}),
], repeat=REPEAT_PLAYERS)

show_hands = group("Show hands", [
    act("showAllPlayersHands"),
    act("createNotification", preset={"duration": 20},
        cached_={"to": "players", "header": "readoutHeader"},
        computed={"text": S("formatString", P("format", "($1)($2)"), C("arg1", "readoutText"), C("arg2", "readoutFooter"))}),
    act("emptyAction", svc=[var("trickLeader", cached("leader"))]),
])

# ── trick loop (Braggart pattern) ───────────────────────────────────────────
WIDGET = act("createGenericCardWidget",
             preset={"cardback": "cardback", "backgroundImage": WOOD},
             cached_={"decks": "trickDecks"},
             computed={"dimensions": obj_get("dimensions", C("value", "numPlayers"), P("defaultValue", [1, 4]))})

trick_start = group("Trick start", [
    act("emptyAction", svc=[
        var("trickPlayers", []),
        var("trickRanks", []),
        var("trickTexts", []),
        var("trickNames", []),
        var("trickHasOne", False),
        var("bestRank", 99),
        var("winPlayer", "BLANK"),
        var("winRank", 99),
        var("winText", ""),
        var("winName", ""),
        var("revealText", ""),
        var("leaderIdx", S("indexOf", C("list", "players"), C("element", "trickLeader"))),
    ]),
    WIDGET,
])

seat_index = lambda offset_param: S("remainder", X("arg1", S("add", C("arg1", "leaderIdx"), offset_param)), C("arg2", "numPlayers"))

show_order = group("Show order", [
    act("showFakeRole",
        cached_={"to": "players"},
        computed={
            "roleId": obj_get("ordinal",
                              X("value", S("remainder",
                                           X("arg1", S("add", C("arg1", "numPlayers"),
                                                       X("arg2", S("subtract", C("arg1", "spaIndex"), C("arg2", "leaderIdx"))))),
                                           C("arg2", "numPlayers"))),
                              P("defaultValue", "1st")),
            "from": one_list(X("arg1", player_at(C("index", "spaIndex")))),
        }),
], parallel=PARALLEL_PLAYERS)

label_decks = group("Label trick decks", [
    act("setDeckLabel",
        computed={
            "deck": deck_at("trick_", C("arg1", "spaIndex")),
            "label": fmt("deckLabel",
                         X("arg1", name_of(X("id", player_at(X("index", seat_index(C("arg2", "spaIndex"))))))),
                         X("arg2", obj_get("heldCategory",
                                           X("value", player_at(X("index", seat_index(C("arg2", "spaIndex"))))),
                                           P("defaultValue", "")))),
        }),
], parallel=PARALLEL_PLAYERS)

play_loop = group("Play card loop", [
    act("emptyAction", svc=[
        var("currentPlayer", player_at(X("index", seat_index(C("arg2", "repeatIndex"))))),
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("trickTargetDeck", deck_at("trick_", C("arg1", "repeatIndex"))),
        var("isLead", eq(C("arg1", "repeatIndex"), P("arg2", 0))),
    ]),
    act("highlightPlayers", preset={"color": "red"}, computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "sounds.list": ["soundboard.reminder"],
                "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "target": "trickTargetDeck"},
        computed={
            "playList.0": one_list(C("arg1", "currentPlayer")),
            "notification": S("ifElse", C("condition", "isLead"),
                              X("thenValue", fmt("leadACard", C("arg1", "currentName"))),
                              X("elseValue", fmt("playACard", C("arg1", "currentName")))),
            "duration": connected_duration(C("element", "currentPlayer"), PLAY_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("lastCardPlayed", S("selectElement",
                                    X("list", obj_get("lastActionResult", P("value", "cards"), P("defaultValue", []))),
                                    P("index", 0))),
            var("playedName", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "name"))),
        ]),
    act("emptyAction", svc=[
        var("playedRank", obj_get("rankByCard", C("value", "playedName"), P("defaultValue", 9))),
        var("playedText", obj_get("textByCard", C("value", "playedName"), C("defaultValue", "blankAnswer"))),
        var("trickPlayers", S("append", C("list", "trickPlayers"), C("element", "currentPlayer"))),
        var("trickRanks", S("append", C("list", "trickRanks"), C("element", "playedRank"))),
        var("trickTexts", S("append", C("list", "trickTexts"), C("element", "playedText"))),
        var("trickNames", S("append", C("list", "trickNames"), C("element", "playedName"))),
        var("trickHasOne", S("logicalOR", C("arg1", "trickHasOne"), X("arg2", eq(C("arg1", "playedRank"), P("arg2", 1))))),
    ]),
    act("removeAllHighlights"),
], repeat=REPEAT_PLAYERS)

# Lowest effective rank wins; the broken heart (0) counts as 0 when a #1 is on the
# table (it beats it) and as 6 otherwise (it loses to everything). Strict lessThan in
# play order means ties go to the card played first.
evaluate = group("Evaluate winner", [
    act("emptyAction", svc=[
        var("evalPlayer", S("selectElement", C("list", "trickPlayers"), C("index", "repeatIndex"))),
        var("evalRank", S("selectElement", C("list", "trickRanks"), C("index", "repeatIndex"))),
        var("evalText", S("selectElement", C("list", "trickTexts"), C("index", "repeatIndex"))),
        var("evalName", S("selectElement", C("list", "trickNames"), C("index", "repeatIndex"))),
        var("effRank", S("ifElse", X("condition", eq(C("arg1", "evalRank"), P("arg2", 0))),
                         X("thenValue", S("ifElse", C("condition", "trickHasOne"), P("thenValue", 0), P("elseValue", 6))),
                         C("elseValue", "evalRank"))),
        var("isBetter", lt(C("arg1", "effRank"), C("arg2", "bestRank"))),
        var("bestRank", S("ifElse", C("condition", "isBetter"), C("thenValue", "effRank"), C("elseValue", "bestRank"))),
        var("winPlayer", S("ifElse", C("condition", "isBetter"), C("thenValue", "evalPlayer"), C("elseValue", "winPlayer"))),
        var("winRank", S("ifElse", C("condition", "isBetter"), C("thenValue", "evalRank"), C("elseValue", "winRank"))),
        var("winText", S("ifElse", C("condition", "isBetter"), C("thenValue", "evalText"), C("elseValue", "winText"))),
        var("winName", S("ifElse", C("condition", "isBetter"), C("thenValue", "evalName"), C("elseValue", "winName"))),
        var("revealText", S("formatString", P("format", "($1)($2)"), C("arg1", "revealText"),
                            X("arg2", fmt("revealLine",
                                          X("arg1", name_of(C("id", "evalPlayer"))),
                                          C("arg2", "evalText"),
                                          X("arg3", obj_get("rankLabels", C("value", "evalRank"), P("defaultValue", "?"))))))),
    ]),
], repeat=REPEAT_PLAYERS)

reveal_labels = group("Reveal ranks", [
    act("setDeckLabel",
        computed={
            "deck": deck_at("trick_", C("arg1", "spaIndex")),
            "label": fmt("revealLabel",
                         X("arg1", name_of(X("id", S("selectElement", C("list", "trickPlayers"), C("index", "spaIndex"))))),
                         X("arg2", obj_get("rankLabels",
                                           X("value", S("selectElement", C("list", "trickRanks"), C("index", "spaIndex"))),
                                           P("defaultValue", "?")))),
        }),
], parallel=PARALLEL_PLAYERS)

end_trick = group("End trick", [
    act("emptyAction", svc=[
        var("currentWinner", cached("winPlayer")),
        var("winnerName", name_of(C("id", "currentWinner"))),
        var("winAuthor", obj_get("authorByCard", C("value", "winName"), C("defaultValue", "currentWinner"))),
        var("wonWithOne", eq(C("arg1", "winRank"), P("arg2", 1))),
        var("wonWithHeart", eq(C("arg1", "winRank"), P("arg2", 0))),
        var("trickPoints", S("ifElse", C("condition", "wonWithOne"), P("thenValue", 3), P("elseValue", 1))),
        var("tricksWon", S("incObjectFieldValue", P("objectName", "tricksWon"), X("ids", one_list(C("arg1", "currentWinner"))))),
        var("bonusText", S("ifElse", C("condition", "wonWithOne"), C("thenValue", "bonusOneText"),
                           X("elseValue", S("ifElse", C("condition", "wonWithHeart"),
                                            X("thenValue", fmt("heartWinText", X("arg1", name_of(C("id", "winAuthor"))))),
                                            C("elseValue", "noBonusText"))))),
    ]),
    # 1 point per trick, or 3 when the winning card was a #1 favourite (1 + 2 bonus)
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "currentWinner"))), C("arg2", "trickPoints")])}),
    # schadenfreude: the author of a winning broken heart gets +1
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "winAuthor"))), P("arg2", 1)])},
        skip=NOT(C("arg", "wonWithHeart"))),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(C("arg1", "currentWinner"))),
         X("arg2", obj_get("tricksWon", C("value", "currentWinner"), P("defaultValue", 0))),
         P("arg3", True)])}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, computed={"userIds": one_list(C("arg1", "currentWinner"))}),
    act("emptyAction", preset={"delay": 4}),
    act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "trickDecks"}),
    act("emptyAction", svc=[
        var("trickLeader", cached("currentWinner")),
        var("isActionLoop", gt(X("arg1", S("listLength", X("list", S("playerHand", C("playerId", "players.0"))))), P("arg2", 0))),
    ]),
])

trick_loop = [trick_start, show_order, label_decks, play_loop, evaluate, reveal_labels, end_trick]

# End-of-round host vote — emeralds.json, hoisted the way willpower/expired do it.
play_again_vote = group("Play again vote", [
    act("removeWidget", preset={"id": "GenericCardWidget"}),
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

end_round = group("End round", [
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
    act("recallCards", preset={"deck": "discard"}, cached_={"targets": "players"}),
    act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "trickDecks"}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    act("endClip"),
    act("emptyAction", svc=[
        var("roundIndex", S("inc", C("arg", "roundIndex"))),
        var("currentMinScore", S("getMinCurrentScore")),
    ]),
], check_win=True)

change_players = group("Change players", [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        TRICK_DECKS_SVC,
        var("leader", S("nextPlayer", C("playersList", "players"), C("playerId", "leader"))),
    ]),
], flags={"turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True})

game_loop = [
    tutorial_group,
    round_setup,
    write_group,
    build_hands,
    show_hands,
    trick_loop,
    play_again_vote,
    reset_scores,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        TRICK_DECKS_SVC,
    ]),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
    SHOW_SECOND,
    LAYOUT,
]

player_to_spectator = [
    act("recallCards", preset={"deck": "discard"}, cached_={"targets": "oldPlayer"}),
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        TRICK_DECKS_SVC,
    ]),
    LAYOUT,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("hideAllPlayersHands"),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": fmt(
            "winnerHeaderFmt", C("arg1", "winner"),
            X("arg2", S("ifElse",
                        X("condition", eq(X("arg1", S("listLength", X("list", S("getPlayersWithMaxScore")))), P("arg2", 1))),
                        C("thenValue", "winsWord"), C("elseValue", "shareWinWord"))))}),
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

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {'sound_first': True, 'hover': True, 'bots': 'my_favourite_things'})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS["categoryBank"]), "categories")
