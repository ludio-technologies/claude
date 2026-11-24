#!/usr/bin/env python3
"""Build game_jsons/expired.json — Expired (That's Not Lemonade retheme).

Skeleton copied from new_games_2026/templates/shark.json (tutorial mixVote,
host snippet, welcome notification), the play-again host vote + postGame winner
notification from emeralds.json (hoisted the way willpower.json does it), and
spectator transitions per BUILD_BRIEF.md. All player-facing copy lives in
gameInitOptions.strings.Default.

  python3 scripts/expired/gen_expired.py
  python3 documentation/validate_game_json.py game_jsons/expired.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "expired_images.json")))
OUT = os.path.join(REPO, "game_jsons", "expired.json")

TURN_COLOR = "red"    # whose turn it is
PASSED_COLOR = "#2b6cb0"  # out for the rest of the round
MAX_PLAYERS = 6
PILE_DECKS = ["pile_%d" % i for i in range(MAX_PLAYERS)]
PILE_DIMS = {"2": [1, 2], "3": [1, 3], "4": [2, 2], "5": [2, 3], "6": [2, 3]}
TURN_SECONDS = 25         # take-or-pass timer for a connected player
LAYOUT_PERCENT = 45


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


def NOT(sel_or_cached):
    return S("logicalNOT", sel_or_cached)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def videobox_of(player_param):
    return S("formatString", P("format", "videobox_($1)"), player_param)


def obj_get(obj, key_param, default=0):
    return S("getCachedObjectValue", P("objectName", obj), key_param, P("defaultValue", default))


def obj_set(obj, key_param, value_sel):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, X("value", value_sel))


def obj_set_cached(obj, key_param, value_var):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, C("value", value_var))


def deck_len(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def one_list(param):
    return S("createList", param)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Expired!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Expired",
    "tut1Text": "The fridge holds <b>18 cartons</b>: 8 Fresh (+1 point), 2 Double (+2), 4 Ice and 4 Expired. Every round one carton is <b>buried</b> face-down and nobody sees it. Collect milk without letting it go bad!",
    "tut2Header": "Your turn: Take or Pass",
    "tut2Text": "Click the <b>fridge</b> to take the top carton: everyone sees it for a moment on the <b>Just drawn</b> pile, then it goes into your hand. Or click <b>PASS</b> to stop for the round: you keep what you have, but you cannot come back in.",
    "tut3Header": "Ice keeps you fresh",
    "tut3Text": "An <b>Expired</b> carton spoils your whole pile - you would score 0. But each <b>Ice</b> cancels one Expired. Draw an Expired and you will have to keep digging for Ice... or accept a spoiled round.",
    "tut4Header": "Round end",
    "tut4Text": "The round ends when the fridge is empty or everyone has passed. Everyone's hand is laid out in the middle, labeled with their name: spoiled players score 0, everyone else scores Fresh + Double. The highest total wins the round (ties go to whoever holds more Ice). A <b>blue border</b> means that player has passed; <b>red</b> is whose turn it is.",
    "tut5Header": "Winning",
    "tut5Text": "Each round's winner scores <b>1 point</b>. After every round the host decides whether to play another - <b>most round wins</b> takes the game. Keep an eye on the fridge counter - counting what is left is half the game! (With 2-3 players, two Fresh cartons are removed.)",
    "roundHeader": "Round ($1)",
    "roundText": "<b>($1)</b> opens the fridge first. ($2) cartons inside, 1 buried face-down.",
    "takeOrPassQuestion": "($1), take the top carton from the fridge, or click PASS to sit out the rest of this round.",
    "pileLabel": "($1): ($2) pts",
    "pileSpoiledLabel": "($1): SPOILED",
    "roundWinPrompt": "Round ($1): ($2) wins the round! ($3), click any hand when everyone has had a look.",
    "roundNoWinPrompt": "Round ($1): everyone's milk went bad! ($2), click any hand when everyone has had a look.",
    "typeNames": {"fresh": "Fresh Milk", "double": "Double Milk", "ice": "Ice", "expired": "Expired"},
    "fridgeLabel": "Fridge",
    "buriedLabel": "Buried",
    "flippedLabel": "Just drawn",
    "passLabel": "Pass",
    "clipTitle": "Expired",
    "secondScoreFormat": "($1) pts",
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
game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 2,
    "maxPlayers": 6,
    "preferredPlayersQnt": [4, 5, 6],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 10,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone raiding the same fridge.",
                "color": "#2b6cb0", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Take cartons from the fridge, but stop before the milk goes bad.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": True,
        }
    ],
    "rolesPreset": {},
    "images": {
        "banner": {"url": IMG["banner"]},
        "wallpaper": {"url": IMG["wallpaper"]},
        "shelf": {"url": IMG["shelf"]},
        "cardback": {"url": IMG["cardback"]},
        "pass_icon": {"url": IMG["pass_icon"]},
        "fresh": {"url": IMG["fresh"]},
        "double": {"url": IMG["double"]},
        "ice": {"url": IMG["ice"]},
        "expired": {"url": IMG["expired"]},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            # one per carton type, played as it is drawn (Freesound; scripts/expired/assets.md)
            **{f"card_{t}": f"https://res.cloudinary.com/liars-club/video/upload/audio/expired/{t}.mp3"
               for t in ["fresh", "double", "ice", "expired"]},
            "pass": "https://res.cloudinary.com/liars-club/video/upload/audio/bubbles.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#eaf3fb",
    "textColor": "#12263a",
    "borderColor": "#2b6cb0",
    "increaseHandHeight": True,
    "cardHandBackgroundImage": IMG["shelf"],   # the hand matches the board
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
    var("pileDecks", S("sublist", P("list", PILE_DECKS), P("start", 0), C("end", "numPlayers"))),
    var("pileDims", PILE_DIMS),
    var("passed", []),
    var("widgetDecks", ["fridge", "flipped", "pass"]),
    var("clickDecks", ["fridge", "pass"]),
    var("benchNames", ["fresh_7", "fresh_8"]),
    var("active", []),
    var("roundWinners", []),
    var("pileFresh", {}),
    var("pileDouble", {}),
    var("pileIce", {}),
    var("pileExp", {}),
    var("pileN", {}),
    var("roundScores", {}),
    var("roundRank", {}),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": S("formatString", C("format", "welcomeText"),
                        X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — copied from shark.json (validator-approved hoisted
# form of the enigma/emeralds reference); the "Everybody!" comparison stays literal.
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
            "question": S("formatString", C("format", "whoNeedsTutorial"),
                          X("arg1", S("getPlayerNameById", C("id", "host.0")))),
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

VIDEOBOX_DECKS = act("createVideoboxDecks",
                     preset={"facedown": True, "counter": True, "cardback": "cardback"},
                     cached_={"players": "players"})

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
    act("createDeck", preset={"name": "expired_cards", "set": "all", "customName": "supply"}),
    act("createCustomDeck", preset={"name": "fridge", "public": True, "facedown": True, "counter": True,
                                    "cardback": "cardback"}, cached_={"label": "fridgeLabel"}),
    act("createCustomDeck", preset={"name": "buried", "public": True, "facedown": True, "counter": True,
                                    "cardback": "cardback"}, cached_={"label": "buriedLabel"}),
    act("createCustomDeck", preset={"name": "flipped", "public": True, "facedown": False, "counter": False,
                                    "enlargeOnHover": True}, cached_={"label": "flippedLabel"}),
    act("createCustomDeck", preset={"name": "pass", "public": True, "emptyImage": "pass_icon"},
        cached_={"label": "passLabel"}),
    act("createCustomDeck", preset={"name": "bench"}),
    *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": True,
                                      "inspectDeck": True, "enlargeOnHover": True}) for d in PILE_DECKS],
    act("moveCards", preset={"type": "deck", "from": "supply", "to": "fridge"}),
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    SHOW_SCORE,
    SHOW_SECOND,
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
    tut("tut2Header", "tut2Text", images=["fresh", "double"]),
    tut("tut3Header", "tut3Text", images=["expired", "ice"]),
    tut("tut4Header", "tut4Text", image="pass_icon"),
    tut("tut5Header", "tut5Text", image="winner", duration=10),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

setup_board = group("Setup board", [
    LAYOUT,
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)

FRIDGE_BOARD = act("createGenericCardWidget",
                   preset={"dimensions": [1, 3], "cardback": "cardback", "backgroundImage": "shelf", "ratio": "0.77"},
                   cached_={"decks": "widgetDecks"})

bench_empty = eq(X("arg1", deck_len(P("deck", "bench"))), P("arg2", 0))
bench_full = gt(X("arg1", deck_len(P("deck", "bench"))), P("arg2", 0))
few_players = S("lessThanOrEqual", C("arg1", "numPlayers"), P("arg2", 3))
many_players = gt(C("arg1", "numPlayers"), P("arg2", 3))

round_start = group("Round start", [
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", C("arg1", "starterIdx"), C("arg2", "numPlayers"))),
        var("starter", S("selectElement", C("list", "players"), C("index", "turnIdx"))),
        var("active", cached("players")),
        var("roundWinners", []),
        var("pileFresh", {}),
        var("pileDouble", {}),
        var("pileIce", {}),
        var("pileExp", {}),
        var("pileN", {}),
        var("roundScores", {}),
        var("roundRank", {}),
        var("passed", []),
    ]),
    FRIDGE_BOARD,
    # carton points from the previous round are cleared once the new round begins
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
    # 2-3 players: bench two Fresh cartons (skip if plenty of players OR already benched)
    act("moveCards", preset={"type": "deck", "from": "fridge", "to": "bench"}, cached_={"cardNames": "benchNames"},
        skip=[many_players, bench_full]),
    # 4+ players: bring them back (skip if few players OR nothing benched)
    act("moveCards", preset={"type": "deck", "from": "bench", "to": "fridge"},
        skip=[few_players, bench_empty]),
    act("shuffleDeck", preset={"deck": "fridge"}),
    act("emptyAction", svc=[
        var("buriedName", S("getObjectField",
                            X("obj", S("selectElement", X("list", S("shuffleList", X("list", S("getDeckCards", P("deck", "fridge"))))),
                                       P("index", 0))),
                            P("field", "name"))),
    ]),
    act("moveCards", preset={"type": "deck", "from": "fridge", "to": "buried", "qnt": 1, "facedown": True},
        computed={"cardNames": one_list(C("arg1", "buriedName"))}),
    # everyone's hand opens for them before the first turn
    act("showAllPlayersHands"),
])

turn_setup = group("Turn setup", [
    act("emptyAction", svc=[
        var("currentPlayer", S("selectElement", C("list", "players"), C("index", "turnIdx"))),
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("isActive", S("contains", C("list", "active"), C("element", "currentPlayer"))),
        var("took", False),
    ]),
])

take_or_pass = group("Take or pass", [
    act("highlightPlayers", preset={"color": TURN_COLOR},
        computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
    act("selectCentralWidgetDeck",
        preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"], "defaultSelect": "pass"},
        cached_={"decks": "clickDecks"},
        computed={
            "actors": one_list(C("arg1", "currentPlayer")),
            "playList.1": one_list(C("arg1", "currentPlayer")),
            "question": S("formatString", C("format", "takeOrPassQuestion"), C("arg1", "currentName")),
            "duration": S("ifElse",
                          X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", "currentPlayer"))),
                          P("thenValue", TURN_SECONDS), P("elseValue", 1)),
        },
        svc=[
            var("clickedDeck", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                 C("value", "currentPlayer"), P("defaultValue", "pass"))),
            var("took", eq(C("arg1", "clickedDeck"), P("arg2", "fridge"))),
            var("topCard", S("selectElement", X("list", S("shuffleList", X("list", S("getDeckCards", P("deck", "fridge"))))),
                             P("index", 0))),
            var("cardType", S("getObjectField", C("obj", "topCard"), P("field", "type"))),
            var("cardName", S("getObjectField", C("obj", "topCard"), P("field", "name"))),
        ]),
], skip=[NOT(C("arg", "isActive"))])


def bump(obj, field_type):
    """pile<X>[currentPlayer] += (cardType == field_type ? 1 : 0)"""
    return obj_set(obj, C("fieldName", "currentPlayer"), S(
        "add",
        X("arg1", obj_get(obj, C("value", "currentPlayer"))),
        X("arg2", S("ifElse", X("condition", eq(C("arg1", "cardType"), P("arg2", field_type))),
                    P("thenValue", 1), P("elseValue", 0))),
    ))


def card_sound():
    """soundboard.card_<cardType>: one sound per carton type, fired (not awaited) as the
    carton leaves the fridge for the Just drawn pile."""
    def is_type(t):
        return X("condition", eq(C("arg1", "cardType"), P("arg2", t)))
    return S("ifElse", is_type("expired"), P("thenValue", ["soundboard.card_expired"]),
             X("elseValue", S("ifElse", is_type("ice"), P("thenValue", ["soundboard.card_ice"]),
                              X("elseValue", S("ifElse", is_type("double"), P("thenValue", ["soundboard.card_double"]),
                                               P("elseValue", ["soundboard.card_fresh"]))))))


take = group("Take", [
    act("emptyAction", preset={"sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, computed={"sounds.list": card_sound()}),
    act("moveCards", preset={"type": "deck", "from": "fridge", "to": "flipped", "qnt": 1, "facedown": False},
        computed={"cardNames": one_list(C("arg1", "cardName"))},
        svc=[
            var("pileFresh", bump("pileFresh", "fresh")),
            var("pileDouble", bump("pileDouble", "double")),
            var("pileIce", bump("pileIce", "ice")),
            var("pileExp", bump("pileExp", "expired")),
            var("pileN", obj_set("pileN", C("fieldName", "currentPlayer"),
                                 S("inc", X("arg", obj_get("pileN", C("value", "currentPlayer")))))),
            var("myFresh", obj_get("pileFresh", C("value", "currentPlayer"))),
            var("myDouble", obj_get("pileDouble", C("value", "currentPlayer"))),
            var("myIce", obj_get("pileIce", C("value", "currentPlayer"))),
            var("myExp", obj_get("pileExp", C("value", "currentPlayer"))),
            var("myN", obj_get("pileN", C("value", "currentPlayer"))),
            var("myPts", S("add", C("arg1", "myFresh"), X("arg2", S("multiply", C("arg1", "myDouble"), P("arg2", 2))))),
            var("mySpoiled", gt(C("arg1", "myExp"), C("arg2", "myIce"))),
        ]),
    act("emptyAction", preset={"delay": 3}),
    act("dealDeck", preset={"deck": "flipped", "qnt": 1, "sortBy": "weight", "order": "asc"},
        computed={"targets": one_list(C("arg1", "currentPlayer")), "cardNames": one_list(C("arg1", "cardName"))}),
    # keep everyone's hand open so they never have to remember to open it
    act("showAllPlayersHands"),
], skip=[NOT(C("arg", "took"))])

pass_group = group("Pass", [
    act("emptyAction", svc=[
        var("active", S("listsSubtract", C("list1", "active"), X("list2", one_list(C("arg1", "currentPlayer"))))),
        var("passed", S("append", C("list", "passed"), C("element", "currentPlayer"))),
    ]),
    # waits: the next player's take-or-pass reminder follows with nothing blocking in between, and the
    # client rejects a sound cut off before it starts ("Sound payload invalid", 2026-10-02)
    act("emptyAction", preset={"sounds.list": ["soundboard.pass"], "sounds.waitForSoundEnd": True},
        cached_={"playList.0": "players"}),
], skip=[NOT(C("arg", "isActive")), cached("took")])

advance = group("Advance turn", [
    act("removeAllHighlights"),
    act("highlightPlayers", preset={"color": PASSED_COLOR}, cached_={"listOfPlayers": "passed"},
        skip=eq(X("arg1", S("listLength", C("list", "passed"))), P("arg2", 0))),
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        var("fridgeCount", deck_len(P("deck", "fridge"))),
        var("isActionLoop", S("logicalAND",
                              X("arg1", gt(X("arg1", S("listLength", C("list", "active"))), P("arg2", 0))),
                              X("arg2", gt(C("arg1", "fridgeCount"), P("arg2", 0))))),
    ]),
])

turn_loop = [turn_setup, take_or_pass, take, pass_group, advance]

reveal = group("Reveal piles", [
    act("emptyAction", svc=[
        var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
        var("pFresh", obj_get("pileFresh", C("value", "p"))),
        var("pDouble", obj_get("pileDouble", C("value", "p"))),
        var("pIce", obj_get("pileIce", C("value", "p"))),
        var("pExp", obj_get("pileExp", C("value", "p"))),
        var("pN", obj_get("pileN", C("value", "p"))),
        var("pPts", S("add", C("arg1", "pFresh"), X("arg2", S("multiply", C("arg1", "pDouble"), P("arg2", 2))))),
        var("pSpoiled", gt(C("arg1", "pExp"), C("arg2", "pIce"))),
        var("pScore", S("ifElse", C("condition", "pSpoiled"), P("thenValue", 0), C("elseValue", "pPts"))),
        var("pRank", S("ifElse", C("condition", "pSpoiled"), P("thenValue", 0),
                       X("elseValue", S("add", X("arg1", S("multiply", C("arg1", "pPts"), P("arg2", 10))),
                                        C("arg2", "pIce"))))),
        var("roundScores", obj_set_cached("roundScores", C("fieldName", "p"), "pScore")),
        var("roundRank", obj_set_cached("roundRank", C("fieldName", "p"), "pRank")),
        var("pName", name_of(C("id", "p"))),
        var("pPile", S("formatString", P("format", "pile_($1)"), C("arg1", "repeatIndex"))),
    ]),
    act("recallCards", cached_={"deck": "pPile"}, computed={"targets": one_list(C("arg1", "p"))},
        skip=eq(C("arg1", "pN"), P("arg2", 0))),
    act("setDeckLabel", cached_={"deck": "pPile"},
        computed={"label": S("ifElse", C("condition", "pSpoiled"),
                             X("thenValue", S("formatString", C("format", "pileSpoiledLabel"), C("arg1", "pName"))),
                             X("elseValue", S("formatString", C("format", "pileLabel"), C("arg1", "pName"), C("arg2", "pScore"))))}),
], repeat=REPEAT_PLAYERS)

find_max = group("Find best pile", [
    act("emptyAction", svc=[
        var("maxRank", S("maxValue", X("list", S("getObjectValues", C("obj", "roundRank"))))),
    ]),
])

pick_winners = group("Pick round winners", [
    act("emptyAction", svc=[
        var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
        var("pRank", obj_get("roundRank", C("value", "p"))),
        var("roundWinners", S(
            "ifElse",
            X("condition", S("logicalAND",
                             X("arg1", gt(C("arg1", "maxRank"), P("arg2", 0))),
                             X("arg2", eq(C("arg1", "pRank"), C("arg2", "maxRank"))))),
            X("thenValue", S("append", C("list", "roundWinners"), C("element", "p"))),
            C("elseValue", "roundWinners"),
        )),
    ]),
], repeat=REPEAT_PLAYERS)

no_winners = eq(X("arg1", S("listLength", C("list", "roundWinners"))), P("arg2", 0))

carton_points = group("Carton points", [
    act("emptyAction", svc=[var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex")))]),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(C("arg1", "p"))), X("arg2", obj_get("roundScores", C("value", "p"))), P("arg3", True)])}),
], repeat=REPEAT_PLAYERS)

score_round = group("Score round", [
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "roundWinners"), P("arg2", 1)])},
        skip=no_winners),
    # the clap goes on its own emptyAction just before the animation (no wait, so they play together); the
    # animation's delay is the clap's length (2.4 s -> 2): the reveal sound follows at once and would cut it off
    # ("Sound payload invalid", 2026-10-02; delay-on-the-animation rule 2026-10-03)
    act("emptyAction", preset={"sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, skip=no_winners),
    act("animateBox", preset={"animation": "winner", "delay": 2}, cached_={"userIds": "roundWinners"}, skip=no_winners),
    act("removeAllHighlights"),
    act("createGenericCardWidget",
        preset={"cardback": "cardback", "backgroundImage": "shelf", "ratio": "0.77",
                "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"decks": "pileDecks", "playList.0": "players"},
        computed={"dimensions": S("getCachedObjectValue", P("objectName", "pileDims"), C("value", "numPlayers"),
                                  P("defaultValue", [2, 3]))}),
    act("selectCentralWidgetDeck",
        preset={"pulse": False},
        cached_={"actors": "host", "decks": "pileDecks", "defaultSelect": "pileDecks.0"},
        computed={"question": S("ifElse",
                                X("condition", no_winners),
                                X("thenValue", S("formatString", C("format", "roundNoWinPrompt"), C("arg1", "round"),
                                                 X("arg2", S("getPlayerNameById", C("id", "host.0"))))),
                                X("elseValue", S("formatString", C("format", "roundWinPrompt"), C("arg1", "round"),
                                                 X("arg2", S("listToString",
                                                             X("list", S("getPlayerNamesByIds", C("ids", "roundWinners"))))),
                                                 X("arg3", S("getPlayerNameById", C("id", "host.0"))))))}),
])

# End-of-round host vote — emeralds.json, hoisted the way willpower.json does it.
end_game_vote = group("End game?", [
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
])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
], skip=[NOT(C("arg", "reset"))])

recall_piles = group("Recall piles", [
    act("moveCards", preset={"type": "deck", "to": "fridge", "facedown": True}, cached_={"from": "pileDecks"}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
])

end_round = group("End round", [
    act("moveCards", preset={"type": "deck", "from": "buried", "to": "fridge", "facedown": True},
        skip=eq(X("arg1", deck_len(P("deck", "buried"))), P("arg2", 0))),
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
    setup_board,
    round_start,
    turn_loop,
    reveal,
    find_max,
    pick_winners,
    carton_points,
    score_round,
    end_game_vote,
    reset_scores,
    recall_piles,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        var("pileDecks", S("sublist", P("list", PILE_DECKS), P("start", 0), C("end", "numPlayers"))),
    ]),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
    SHOW_SECOND,
    LAYOUT,
]

player_to_spectator = [
    act("recallCards", preset={"deck": "fridge"}, cached_={"targets": "oldPlayer"}),
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        var("pileDecks", S("sublist", P("list", PILE_DECKS), P("start", 0), C("end", "numPlayers"))),
    ]),
    LAYOUT,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("hideAllPlayersHands"),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": S(
            "formatString", C("format", "winnerHeaderFmt"), C("arg1", "winner"),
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

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {"sound_first": True})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
