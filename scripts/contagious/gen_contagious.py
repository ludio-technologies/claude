#!/usr/bin/env python3
"""Build game_jsons/contagious.json — Contagious (Growl retheme, office-cold theme).

4-10 players, fixed roster, ~15 min. Your HAND is your status: 3 net Sneezes
(Sneezes minus Vitamins) and you secretly become a Carrier for good; 3 net Sick
Days (minus Tissues) and you are out. One gameLoop iteration = one full game;
the nested [] loop is one turn per iteration:

  Turn setup -> (night?) -> Draw: top card face-up, createCardVote "who gets it"
  -> dealDeck to the target -> Status check (every hand recomputed)
  -> Night shift: pre-check (a player who cannot pass 2 legal cards collapses),
     mute, smart-parallel playCards to both neighbours' face-down videobox decks
     (Healthy players cannot pass Sneezes: playableInclude), collect via inbox
     decks -> dealDeck, restore mute, Status check
  -> Turn end (game over after the third night or at <= 2 alive)

Nights are pre-seeded at 1/3 and 2/3 of the draw pile (Final Shift when the
pile runs out) — tracked by draw count, and the Night card is moved from the
"Night shifts" pile into the "In play" slot when it falls.

Standard kit: tutorial mixVote (shark/enigma hoisted form), welcome notification,
Tutorial group ending in tutorial:false, Emeralds play-again vote + postGame
winner notification (willpower's hoisted form), winnersInfo, showScore in
beforeLoopActions. Every string in gameInitOptions.strings.Default.

  python3 scripts/contagious/gen_contagious.py
  python3 documentation/validate_game_json.py game_jsons/contagious.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "contagious_images.json")))
CARDS = json.load(open(os.path.join(REPO, "game_jsons", "contagious_cards.json")))
OUT = os.path.join(REPO, "game_jsons", "contagious.json")

GIVE_SECONDS = 25
PASS_SECONDS = 30   # card-game turns are 25-30 s (Ankit 2026-10-01)
LAYOUT_PERCENT = 35
MAX_PLAYERS = 10
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
TEAL = "#218076"
NONE = "NONE"
INBOX = [f"inbox_{i}" for i in range(MAX_PLAYERS)]

# ── card data derived from the cards JSON ───────────────────────────────────
GAME_CARDS = [c for c in CARDS["cards"] if c["type"] != "night"]
KINDS = ["sneeze", "sickday", "vitamin", "tissue", "coffee"]
NAMES_BY_KIND = {k: [c["name"] for c in GAME_CARDS if c["type"] == k] for k in KINDS}
ICON_DICTS = {f"{k}ByName": {c["name"]: (1 if c["type"] == k else 0) for c in GAME_CARDS} for k in KINDS}
# Carrier Zero count per player count (interpretation — the public rules only say
# "based on the number of players"); starters = that many Sneezes + Coffees.
CARRIER_ZERO = {"4": 1, "5": 1, "6": 2, "7": 2, "8": 2, "9": 3, "10": 3}
STARTERS = {}
for n in range(4, MAX_PLAYERS + 1):
    k = CARRIER_ZERO[str(n)]
    STARTERS[str(n)] = NAMES_BY_KIND["sneeze"][:k] + NAMES_BY_KIND["coffee"][:n - k]
    assert all(name in CARDS["sets"][str(n)] for name in STARTERS[str(n)])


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


def group(name, actions, skip=None, repeat=None, parallel=None, check_win=False):
    g = {"name": name}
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


def NOT(param):
    return S("logicalNOT", param)


def _args(params):
    return [X(f"arg{i + 1}", p) if "selector" in p else p for i, p in enumerate(params)]


def AND(*params):
    return S("logicalAND", *_args(params))


def OR(*params):
    return S("logicalOR", *_args(params))


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def lte(a, b):
    return S("lessThanOrEqual", a, b)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def names_of(ids_param):
    return S("listToString", X("list", S("getPlayerNamesByIds", ids_param)), P("readable", True))


def videobox_of(player_param):
    return S("formatString", P("format", "videobox_($1)"), player_param)


def obj_get(obj, key_param, default):
    if isinstance(default, dict) and "name" in default:
        return S("getCachedObjectValue", P("objectName", obj), key_param, default)
    return S("getCachedObjectValue", P("objectName", obj), key_param, P("defaultValue", default))


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def one_list(param):
    return S("createList", param)


def list_len(list_param):
    return S("listLength", list_param)


def deck_len(deck_param):
    return list_len(X("list", S("getDeckCards", deck_param)))


def deck_empty(deck_name):
    return eq(X("arg1", deck_len(P("deck", deck_name))), P("arg2", 0))


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def player_at(index_param):
    return sel_at(C("list", "players"), index_param)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def fmt(format_key, *args):
    params = [C("format", format_key)]
    for i, a in enumerate(args):
        params.append(X(f"arg{i + 1}", a) if "selector" in a else a)
    return S("formatString", *params)


def connected_duration(player_param, secs):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), player_param)),
             P("thenValue", secs), P("elseValue", 1))


def hand_names(player_var):
    return S("fetchHandField", C("playerId", player_var), P("field", "name"))


def icon_count(names_var, dict_key):
    """Sum of a 0/1-per-card-name dict over a hand (Rainbow Blackjack's pattern)."""
    return S("sumAllElementsList", X("list", S(
        "concat",
        X("list1", one_list(P("arg1", 0))),
        X("list2", S("listByDictionary", C("list", names_var), C("dict", dict_key))),
    )))


def top_card_name(deck_name):
    return S("getObjectField", X("obj", sel_at(X("list", S("getDeckCards", P("deck", deck_name))), P("index", 0))),
             P("field", "name"))


def top_card_field(deck_name, field):
    return S("getObjectField", X("obj", sel_at(X("list", S("getDeckCards", P("deck", deck_name))), P("index", 0))),
             P("field", field))


def first_or(list_param, fallback_param):
    return sel_at(X("list", S("append", list_param, fallback_param)), P("index", 0))


REPEAT_PLAYERS = {"qnt": cached("numPlayers")}

# ── strings ─────────────────────────────────────────────────────────────────
ICON = "https://res.cloudinary.com/liars-club/image/upload/icons/"
LIKE = ICON + "like.svg"
DISLIKE = ICON + "dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Contagious!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    # tutorial
    "tut1Header": "There is something going round the office",
    "tut1Text": "Everyone starts with 4 cards. One or more of you secretly holds the first <b>Sneeze</b>: a <b>Carrier</b>. Everyone else is <b>Healthy</b>... for now. Your hand is your status, and only you can see it.",
    "tut2Header": "The cards",
    "tut2Text": "<b>Sneeze</b>: 3 net Sneezes and you secretly become a Carrier - for good.<br/><b>Sick Day</b>: 3 net Sick Days and you are out of the game.<br/><b>Vitamins</b> cancel one Sneeze, <b>Tissues</b> cancel one Sick Day.<br/><b>Coffee</b> is worth a point if your team wins.",
    "tut3Header": "Your turn",
    "tut3Text": "The top card of the pile is drawn face-up, and you <b>must give it to another player</b> - click their camera. Sneeze the Healthy, wound the Carriers... if you can tell who is who. There is no hand limit.",
    "tut4Header": "Night shift",
    "tut4Text": "Two Night Shift cards are hidden in the pile, and the Final Shift is at the bottom. When one comes up, everyone is <b>muted</b> and slides <b>one card face-down to each neighbour</b> at the same time. Healthy players can <b>never pass a Sneeze</b> - only Carriers can. If you receive a Sneeze at night, a neighbour is a Carrier.",
    "tut5Header": "Catching it, and going home",
    "tut5Text": "The moment you hold 3 net Sneezes you become a Carrier: only you are told. With 3 net Sick Days you are out - nobody learns your team, and you still win with it. If you cannot pass two legal cards at night, you collapse before the shift.",
    "tut6Header": "Winning",
    "tut6Text": "After the Final Shift, everyone's status is revealed. If any <b>Healthy</b> player is still standing, the Healthy team wins. If everyone left is a Carrier, the <b>Carriers</b> win. The game also ends at once with 2 or fewer players alive. Winners score 1 point plus 1 per Coffee in hand.",
    # game start
    "gameHeader": "Game ($1)",
    "gameText": "Everyone holds 4 cards. <b>($1)</b> takes the first turn. The pile has ($2) cards, with two Night Shifts hidden inside and the Final Shift at the bottom.",
    "statusHealthyHeader": "You are Healthy",
    "statusHealthyText": "Keep it that way: 3 net Sneezes turn you into a Carrier. Only you can see this badge.",
    "statusCarrierHeader": "You are a Carrier",
    "statusCarrierText": "You have the office cold and you will spread it. Bite your neighbours at night; make sure no Healthy colleague is left standing after the Final Shift. Only you can see this badge.",
    "sniffHeader": "Fellow Carriers",
    "sniffText": "With this many players the Carriers know each other: <b>($1)</b>.",
    # day turn
    "kindArticle": {"sneeze": "a Sneeze", "sickday": "a Sick Day", "vitamin": "some Vitamins",
                    "tissue": "a box of Tissues", "coffee": "a Coffee"},
    "giveQuestion": "($1), you drew ($2). Click the colleague who gets it.",
    "giveHeader": "($1) gets ($2)",
    "giveText": "($3) gives ($2) to ($1).",
    "caughtHeader": "You caught it!",
    "caughtText": "You now hold 3 net Sneezes: from this moment you are a <b>Carrier</b>, for the rest of the game. Nobody else has been told. Spread it.",
    "outHeader": "($1) is off sick",
    "outText": "($1) holds 3 net Sick Days and is out of the game. Their team stays a secret - and they still win with it.",
    # night
    "nightHeader": "Night Shift ($1) of 3",
    "nightText": "Lights out, and everyone is muted. Slide <b>one card face-down to each neighbour</b>. Healthy players cannot pass Sneezes.",
    "finalHeader": "FINAL Night Shift",
    "finalText": "The last passing round. Slide <b>one card face-down to each neighbour</b> - Healthy players cannot pass Sneezes. Then everyone's status is revealed.",
    "collapseHeader": "($1) collapses",
    "collapseText": "($1) could not pass two legal cards and is out before the night shift.",
    "passPrompt": "Night shift: pick the card you slide to ($1).",
    "nightEndHeader": "The night shift is over",
    "nightEndText": "Check the cards you received. If a Sneeze came your way at night, one of your neighbours is a Carrier.",
    # reveal
    "healthyWinHeader": "The Healthy colleagues win!",
    "carriersWinHeader": "The Carriers win!",
    "revealText": "Carriers: <b>($1)</b><br/>Healthy: <b>($2)</b><br/>Winners score 1 point plus 1 per Coffee in hand.",
    "noneWord": "nobody",
    # kit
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
    "drawLabel": "Draw pile",
    "drawLabelFmt": "Draw pile - night shift in ($1)",
    "drawLabelFinalFmt": "Draw pile - Final Shift in ($1)",
    "slotLabel": "In play",
    "nightPileLabel": "Night shifts",
    "clipTitle": "Contagious",
    # rule data (all data, no logic)
    "carrierZeroByPlayers": CARRIER_ZERO,
    "starterNamesByPlayers": STARTERS,
    "sneezeNames": NAMES_BY_KIND["sneeze"],
    "nightCardNames": ["night_1", "night_2", "final_night"],
}
STRINGS.update(ICON_DICTS)

# ── gameInitOptions ─────────────────────────────────────────────────────────
images = {
    "banner": {"url": IMG["banner"]},
    "wallpaper": {"url": IMG["wallpaper"]},
    "cardback": {"url": IMG["cardback"]},
    "cheatsheet": {"url": IMG["cheatsheet"]},
    "empty_slot": {"url": IMG["empty_slot"]},
    "role_healthy": {"url": IMG["role_healthy"]},
    "role_carrier": {"url": IMG["role_carrier"]},
    "night": {"url": IMG["night"]},
    "final_night": {"url": IMG["final_night"]},
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}
for k in KINDS:
    images[k] = {"url": IMG[k]}

roles = [
    {
        "roleInfo": {
            "id": "player", "name": "Colleague",
            "description": "Give away every card you draw, pass carefully at night, and work out who is spreading it.",
            "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
            "team": "all", "prefix": "a ",
        },
        "isDefaultRole": True,
        "isRequired": True,
    },
    {"roleInfo": {"id": "healthy", "name": "Healthy", "description": "Still standing, still clean.",
                  "avatar": IMG["role_healthy"], "team": "all"},
     "isRequired": False},
    {"roleInfo": {"id": "carrier", "name": "Carrier", "description": "Has the office cold and spreads it.",
                  "avatar": IMG["role_carrier"], "team": "all"},
     "isRequired": False},
]

game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": False,
    "allowPlayerBecomeSpectator": False,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 4,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [6, 7, 8, 9],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 15,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "One office, one cold going round.",
                "color": TEAL, "roles": ["player", "healthy", "carrier"]}
    },
    "roles": roles,
    "rolesPreset": {},
    "cheatsheet": {"label": "Cheatsheet", "image": IMG["cheatsheet"]},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/contagious/winner.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "give": "https://res.cloudinary.com/liars-club/video/upload/audio/whoosh.mp3",
            "night": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/gong.mp3",
            "out": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#eef7f2",
    "textColor": "#1e2933",
    "borderColor": TEAL,
    "increaseHandHeight": True,
    "isCardAnimationsOff": True,
    "cardHandBackgroundImage": WOOD,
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
    var("alive", S("allPlayers")),
    var("aliveOrdered", S("allPlayers")),
    var("nAlive", S("listLength", C("list", "players"))),
    var("carriers", []),
    var("gameNum", 1),
    var("turnIdx", 0),
    var("drawn", 0),
    var("nightsDone", 0),
    var("nightAt", [0, 0, 0]),
    var("nextNightAt", 0),
    var("deckSize", 0),
    var("playAgain", True),
    var("reset", False),
    var("gameDone", False),
    var("humansWin", True),
    var("finalWinners", []),
    var("winners", []),
    var("redealList", []),
    var("starterNames", []),
    var("starterSneezes", []),
    # per-turn state, initialised so every contains() has a list to read
    var("actor", NONE),
    var("actorList", []),
    var("othersAlive", []),
    var("target", NONE),
    var("targetList", []),
    var("voteList", []),
    var("p", NONE),
    var("pList", []),
    var("pNames", []),
    var("passerByIdx", {}),
    var("leftBoxByIdx", {}),
    var("rightBoxByIdx", {}),
    var("leftNameByIdx", {}),
    var("rightNameByIdx", {}),
    var("legalByIdx", {}),
    var("passedLeft", {}),
    var("muteStatusSnapshot", {}),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host")))))},
)

# Tutorial createMixVote — shark.json's validator-approved hoisted form of the
# enigma/emeralds reference; the "Everybody!" comparison literal stays (parity).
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
            "question": fmt("whoNeedsTutorial", S("getPlayerNameById", C("id", "host.0"))),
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


def custom_deck(name, **preset):
    p = {"name": name, "public": True}
    p.update(preset)
    return act("createCustomDeck", preset=p)


deck_creation = [
    act("createDeck", preset={"name": "contagious_cards", "customName": "supply"}, cached_={"set": "numPlayers"}),
    act("createDeck", preset={"name": "contagious_cards", "set": "nights", "customName": "nights_src"}),
    act("createCustomDeck", preset={"name": "draw", "public": True, "counter": True, "cardback": "cardback",
                                    "enlargeOnHover": True}, cached_={"label": "drawLabel"}),
    act("createCustomDeck", preset={"name": "drawn", "public": True, "emptyImage": "empty_slot",
                                    "enlargeOnHover": True}, cached_={"label": "slotLabel"}),
    act("createCustomDeck", preset={"name": "night_pile", "public": True, "counter": True, "cardback": "cardback",
                                    "enlargeOnHover": True}, cached_={"label": "nightPileLabel"}),
    custom_deck("starters", facedown=True, cardback="cardback"),
    custom_deck("night_done", facedown=True, cardback="cardback"),
] + [custom_deck(d, facedown=True, cardback="cardback") for d in INBOX] + [
    act("moveCards", preset={"type": "deck", "from": "supply", "to": "draw"}),
    # night_1 on top, then night_2, Final Shift at the bottom
    act("moveCards", preset={"type": "deck", "from": "nights_src", "to": "night_pile", "cardNames": ["final_night"]}),
    act("moveCards", preset={"type": "deck", "from": "nights_src", "to": "night_pile", "cardNames": ["night_2"]}),
    act("moveCards", preset={"type": "deck", "from": "nights_src", "to": "night_pile", "cardNames": ["night_1"]}),
]

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createVideoboxDecks", preset={"facedown": True, "counter": True, "cardback": "cardback"},
        cached_={"players": "players"}),
] + deck_creation + [
    act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT}),
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    SHOW_SCORE,
]

# ── gameLoop: tutorial + board ──────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
SKIP_ON_FIRST_LOOP = [eq(C("arg1", "gameLoopIndex"), P("arg2", 0))]


def tut(header, text, image=None, images_=None, duration=16):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images_:
        preset["images"] = images_
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 12},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", image="cheatsheet", duration=20),
    tut("tut3Header", "tut3Text", images_=["sneeze", "sickday"]),
    tut("tut4Header", "tut4Text", image="night", duration=18),
    tut("tut5Header", "tut5Text", images_=["role_carrier", "vitamin"]),
    tut("tut6Header", "tut6Text", image="winner", duration=14),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

setup_board = group("Setup board", [
    act("createGenericCardWidget",
        preset={"ratio": "0.77", "dimensions": [1, 3], "decks": ["draw", "drawn", "night_pile"], "cardback": "cardback",
                "backgroundImage": WOOD}),
    act("startClip", cached_={"title": "clipTitle"}),
], skip=SKIP_AFTER_FIRST_LOOP)

# ── rematch: gather every card back into the pile ───────────────────────────
rematch_reset = group("Rematch: revive and gather cards", [
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
    act("makeAllPlayersAlive"),
    act("hideRole", cached_={"from": "players", "to": "players"}),
    act("recallCards", preset={"deck": "draw"}, cached_={"targets": "players"}),
    # a game that ended at <= 2 alive leaves Night cards in the pile: gather all three, restack in order
    act("moveCards", preset={"type": "deck", "from": "night_pile", "to": "night_done", "facedown": True},
        skip=[deck_empty("night_pile")]),
    act("moveCards", preset={"type": "deck", "from": "night_done", "to": "night_pile", "cardNames": ["final_night"]}),
    act("moveCards", preset={"type": "deck", "from": "night_done", "to": "night_pile", "cardNames": ["night_2"]}),
    act("moveCards", preset={"type": "deck", "from": "night_done", "to": "night_pile", "cardNames": ["night_1"]}),
] + [
    act("moveCards", preset={"type": "deck", "from": d, "to": "draw"}, skip=[deck_empty(d)])
    for d in ["starters", "drawn"] + INBOX
] + [
    act("emptyAction", svc=[var("carriers", []), var("alive", S("allLivePlayers"))]),
], skip=SKIP_ON_FIRST_LOOP)

rematch_videoboxes = group("Rematch: empty videobox decks", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pDeck", videobox_of(C("arg1", "p"))),
        var("pDeckCount", deck_len(C("deck", "pDeck"))),
    ]),
    act("moveCards", preset={"type": "deck", "to": "draw"}, cached_={"from": "pDeck"},
        skip=eq(C("arg1", "pDeckCount"), P("arg2", 0))),
], skip=SKIP_ON_FIRST_LOOP, repeat=REPEAT_PLAYERS)

# ── deal ────────────────────────────────────────────────────────────────────
deal_starters = group("Deal: set aside the starter cards", [
    act("emptyAction", svc=[
        var("starterNames", obj_get("starterNamesByPlayers", C("value", "numPlayers"), [])),
        var("starterSneezes", S("intersect", C("list1", "starterNames"), C("list2", "sneezeNames"))),
        var("redealList", []),
    ]),
    act("moveCards", preset={"type": "deck", "from": "draw", "to": "starters", "facedown": True},
        cached_={"cardNames": "starterNames"}),
    act("shuffleDeck", preset={"deck": "draw"}),
    act("shuffleDeck", preset={"deck": "starters"}),
    act("dealDeck", preset={"deck": "draw", "qnt": 3, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
])

# Growl: "Any player dealt 3 Wounds immediately shuffles those wound cards back
# into the deck and draws 3 new cards" — a [] loop until nobody holds 3 Sick Days.
redeal_check = group("Deal: find triple Sick Days", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pNames", hand_names("p")),
        var("pWounds", icon_count("pNames", "sickdayByName")),
        var("redealList", S("ifElse",
                            X("condition", gte(C("arg1", "pWounds"), P("arg2", 3))),
                            X("thenValue", S("append", C("list", "redealList"), C("element", "p"))),
                            C("elseValue", "redealList"))),
    ]),
], repeat=REPEAT_PLAYERS)

SKIP_NO_REDEAL = eq(X("arg1", list_len(C("list", "redealList"))), P("arg2", 0))
redeal_fix = group("Deal: redeal triple Sick Days", [
    act("recallCards", preset={"deck": "draw"}, cached_={"targets": "redealList"}, skip=SKIP_NO_REDEAL),
    act("shuffleDeck", preset={"deck": "draw"}, skip=SKIP_NO_REDEAL),
    act("dealDeck", preset={"deck": "draw", "qnt": 3, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "redealList"}, skip=SKIP_NO_REDEAL),
    act("emptyAction", svc=[
        var("isActionLoop", gt(X("arg1", list_len(C("list", "redealList"))), P("arg2", 0))),
        var("redealList", []),
    ]),
])
redeal_loop = [redeal_check, redeal_fix]

deal_starter_card = group("Deal: the starter card", [
    act("dealDeck", preset={"deck": "starters", "qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
])

carrier_zero = group("Setup: Carrier Zero", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pNames", hand_names("p")),
        var("isZero", gt(X("arg1", list_len(X("list", S("intersect", C("list1", "pNames"),
                                                                    C("list2", "starterSneezes"))))),
                         P("arg2", 0))),
        var("carriers", S("ifElse", C("condition", "isZero"),
                          X("thenValue", S("append", C("list", "carriers"), C("element", "p"))),
                          C("elseValue", "carriers"))),
    ]),
], repeat=REPEAT_PLAYERS)


def status_check_group(name, skip=None, quiet=False):
    """Recompute every living player's status from their hand: 3 net Sneezes ->
    Carrier (sticky, told privately), 3 net Sick Days -> out (public, team secret).
    Bites are resolved before wounds, so a player who crosses both at once dies
    as a Carrier (rulebook)."""
    svc = [
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pAlive", S("contains", C("list", "alive"), C("element", "p"))),
        var("pNames", hand_names("p")),
        var("pBites", icon_count("pNames", "sneezeByName")),
        var("pCharms", icon_count("pNames", "vitaminByName")),
        var("pWounds", icon_count("pNames", "sickdayByName")),
        var("pSalves", icon_count("pNames", "tissueByName")),
        var("pNetBites", S("subtract", C("arg1", "pBites"), C("arg2", "pCharms"))),
        var("pNetWounds", S("subtract", C("arg1", "pWounds"), C("arg2", "pSalves"))),
        var("wasCarrier", S("contains", C("list", "carriers"), C("element", "p"))),
        var("becomesCarrier", AND(C("arg1", "pAlive"), NOT(C("arg", "wasCarrier")),
                                  gte(C("arg1", "pNetBites"), P("arg2", 3)))),
        var("carriers", S("ifElse", C("condition", "becomesCarrier"),
                          X("thenValue", S("append", C("list", "carriers"), C("element", "p"))),
                          C("elseValue", "carriers"))),
        var("pDies", AND(C("arg1", "pAlive"), gte(C("arg1", "pNetWounds"), P("arg2", 3)))),
        var("pName", name_of(C("id", "p"))),
    ]
    actions = [act("emptyAction", svc=svc)]
    if not quiet:
        skip_not_caught = NOT(C("arg", "becomesCarrier"))
        skip_not_dies = NOT(C("arg", "pDies"))
        actions += [
            act("showFakeRole", preset={"roleId": "carrier"}, cached_={"from": "pList", "to": "pList"},
                skip=skip_not_caught),
            act("createNotification", preset={"duration": 7, "image": "role_carrier"},
                cached_={"to": "pList", "header": "caughtHeader", "text": "caughtText"},
                skip=skip_not_caught),
            act("killPlayers", preset={"sounds.list": ["soundboard.out"], "sounds.waitForSoundEnd": False},
                cached_={"users": "pList", "playList.1": "players"},
                skip=skip_not_dies,
                svc=[var("alive", S("allLivePlayers"))]),
            act("createNotification", preset={"duration": 5, "image": "sickday"},
                cached_={"to": "players"},
                computed={"header": fmt("outHeader", C("arg1", "pName")),
                          "text": fmt("outText", C("arg1", "pName"))},
                skip=skip_not_dies),
        ]
    return group(name, actions, skip=skip, repeat=REPEAT_PLAYERS)


briefing = group("Setup: private status briefing", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pIsCarrier", S("contains", C("list", "carriers"), C("element", "p"))),
    ]),
    act("showFakeRole", cached_={"from": "pList", "to": "pList"},
        computed={"roleId": S("ifElse", C("condition", "pIsCarrier"), P("thenValue", "carrier"),
                              P("elseValue", "healthy"))}),
    act("createNotification", preset={"duration": 8},
        cached_={"to": "pList"},
        computed={
            "header": S("ifElse", C("condition", "pIsCarrier"), C("thenValue", "statusCarrierHeader"),
                        C("elseValue", "statusHealthyHeader")),
            "text": S("ifElse", C("condition", "pIsCarrier"), C("thenValue", "statusCarrierText"),
                      C("elseValue", "statusHealthyText")),
            "image": S("ifElse", C("condition", "pIsCarrier"), P("thenValue", "role_carrier"),
                       P("elseValue", "role_healthy")),
        }),
], repeat=REPEAT_PLAYERS)

# Growl's "Sniff": at 8+ players the wolves learn each other.
sniff = group("Setup: the Sniff", [
    act("createNotification", preset={"duration": 6, "image": "role_carrier"},
        cached_={"to": "carriers", "header": "sniffHeader"},
        computed={"text": fmt("sniffText", names_of(C("ids", "carriers")))}),
], skip=[lt(C("arg1", "numPlayers"), P("arg2", 8)),
         lt(X("arg1", list_len(C("list", "carriers"))), P("arg2", 2))])

draw_label = S("formatString",
               X("format", S("ifElse", X("condition", gte(C("arg1", "nightsDone"), P("arg2", 2))),
                             C("thenValue", "drawLabelFinalFmt"), C("elseValue", "drawLabelFmt"))),
               X("arg1", S("subtract", C("arg1", "nextNightAt"), C("arg2", "drawn"))))

next_night_at = sel_at(C("list", "nightAt"),
                       X("index", S("minValue", X("list", S("createList", C("arg1", "nightsDone"), P("arg2", 2))))))

game_start = group("Setup: seed the nights and start", [
    act("emptyAction", svc=[
        var("deckSize", deck_len(P("deck", "draw"))),
        var("nightAt", S("createList",
                         X("arg1", S("integerDivide", C("arg1", "deckSize"), P("arg2", 3))),
                         X("arg2", S("integerDivide", X("arg1", S("multiply", C("arg1", "deckSize"), P("arg2", 2))),
                                     P("arg2", 3))),
                         C("arg3", "deckSize"))),
        var("drawn", 0),
        var("nightsDone", 0),
        var("nextNightAt", cached("nightAt.0")),
        var("gameDone", False),
        var("alive", S("allLivePlayers")),
        var("turnIdx", S("remainder", X("arg1", S("dec", C("arg", "gameNum"))), C("arg2", "numPlayers"))),
        var("starter", player_at(C("index", "turnIdx"))),
    ]),
    act("setDeckLabel", preset={"deck": "draw"}, computed={"label": draw_label}),
    act("createNotification", preset={"duration": 6}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameHeader", C("arg1", "gameNum")),
            "text": fmt("gameText", name_of(C("id", "starter")), C("arg2", "deckSize")),
        }),
])

# ── turn loop ───────────────────────────────────────────────────────────────
turn_setup = group("Turn setup", [
    act("emptyAction", svc=[
        var("actor", player_at(C("index", "turnIdx"))),
        var("actorName", name_of(C("id", "actor"))),
        var("actorList", one_list(C("arg1", "actor"))),
        var("actorAlive", S("contains", C("list", "alive"), C("element", "actor"))),
        var("skipTurn", NOT(C("arg", "actorAlive"))),
        var("othersAlive", S("listsSubtract", C("list1", "alive"), C("list2", "actorList"))),
        var("nextNightAt", next_night_at),
        var("isNight", AND(C("arg1", "actorAlive"), gte(C("arg1", "drawn"), C("arg2", "nextNightAt")))),
        var("isFinal", gte(C("arg1", "nightsDone"), P("arg2", 2))),
        var("isDay", AND(C("arg1", "actorAlive"), NOT(C("arg", "isNight")))),
        var("target", NONE),
        var("targetList", []),
    ]),
])

SKIP_NOT_DAY = [NOT(C("arg", "isDay"))]
SKIP_NOT_NIGHT = [NOT(C("arg", "isNight"))]

draw_give = group("Draw and give", [
    act("emptyAction", svc=[
        var("topName", top_card_name("draw")),
        var("cardType", top_card_field("draw", "type")),
        var("cardText", obj_get("kindArticle", C("value", "cardType"), C("defaultValue", "cardType"))),
    ]),
    act("moveCards", preset={"type": "deck", "from": "draw", "to": "drawn", "qnt": 1},
        computed={"cardNames": one_list(C("arg1", "topName"))}),
    act("highlightPlayers", preset={"color": "red"}, cached_={"listOfPlayers": "actorList"}),
    act("createCardVote",
        preset={"terminationCondition": "get_all_votes", "answersQuantity": 1, "allowFewerAnswers": False,
                "allowSkipping": False, "allowRevoting": True, "showResultInRealTime": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "actorList", "targets": "othersAlive", "playList.1": "actorList"},
        computed={
            "question": fmt("giveQuestion", C("arg1", "actorName"), C("arg2", "cardText")),
            "duration": connected_duration(C("element", "actor"), GIVE_SECONDS),
        },
        svc=[
            var("voteList", cached("lastActionResult.voteResult")),
            var("target", first_or(C("list", "voteList"), X("element", S("randomElement", C("list", "othersAlive"))))),
            var("targetName", name_of(C("id", "target"))),
            var("targetList", one_list(C("arg1", "target"))),
        ]),
    act("drawArrows", preset={"duration": 3},
        computed={"arrows": S("createDict", C("keys", "actorList"), X("values", one_list(C("arg1", "targetList"))))}),
    act("dealDeck", preset={"deck": "drawn", "qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "targetList"},
        svc=[var("drawn", S("inc", C("arg", "drawn")))]),
    act("createNotification",
        preset={"duration": 3, "sounds.list": ["soundboard.give"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "image": "cardType"},
        computed={
            "header": fmt("giveHeader", C("arg1", "targetName"), C("arg2", "cardText")),
            "text": fmt("giveText", C("arg1", "targetName"), C("arg2", "cardText"), C("arg3", "actorName")),
        }),
], skip=SKIP_NOT_DAY)

day_status = status_check_group("Status check (day)", skip=SKIP_NOT_DAY)

night_begin = group("Night: lights out", [
    act("moveCards", preset={"type": "deck", "from": "night_pile", "to": "drawn", "qnt": 1},
        computed={"cardNames": one_list(X("arg1", sel_at(C("list", "nightCardNames"), C("index", "nightsDone"))))}),
    act("createNotification",
        preset={"duration": 7, "sounds.list": ["soundboard.night"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": S("formatString",
                        X("format", S("ifElse", C("condition", "isFinal"), C("thenValue", "finalHeader"),
                                      C("elseValue", "nightHeader"))),
                        X("arg1", S("inc", C("arg", "nightsDone")))),
            "text": S("ifElse", C("condition", "isFinal"), C("thenValue", "finalText"), C("elseValue", "nightText")),
            "image": S("ifElse", C("condition", "isFinal"), P("thenValue", "final_night"), P("elseValue", "night")),
        }),
], skip=SKIP_NOT_NIGHT)

# "If they are unable to pass the two cards, they die prior to Night falling."
night_precheck = group("Night: who can pass two cards", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pAlive", S("contains", C("list", "alive"), C("element", "p"))),
        var("pNames", hand_names("p")),
        var("pIsCarrier", S("contains", C("list", "carriers"), C("element", "p"))),
        var("pLegal", S("subtract",
                        X("arg1", list_len(C("list", "pNames"))),
                        X("arg2", S("ifElse", C("condition", "pIsCarrier"), P("thenValue", 0),
                                    X("elseValue", icon_count("pNames", "sneezeByName")))))),
        var("pDies", AND(C("arg1", "pAlive"), lt(C("arg1", "pLegal"), P("arg2", 2)))),
        var("pName", name_of(C("id", "p"))),
    ]),
    act("killPlayers", preset={"sounds.list": ["soundboard.out"], "sounds.waitForSoundEnd": False},
        cached_={"users": "pList", "playList.1": "players"},
        skip=NOT(C("arg", "pDies")),
        svc=[var("alive", S("allLivePlayers"))]),
    act("createNotification", preset={"duration": 5, "image": "sickday"},
        cached_={"to": "players"},
        computed={"header": fmt("collapseHeader", C("arg1", "pName")),
                  "text": fmt("collapseText", C("arg1", "pName"))},
        skip=NOT(C("arg", "pDies"))),
], skip=SKIP_NOT_NIGHT, repeat=REPEAT_PLAYERS)

night_seating = group("Night: seating", [
    act("emptyAction", svc=[
        var("aliveOrdered", S("intersect", C("list1", "players"), C("list2", "alive"))),
        var("nAlive", list_len(C("list", "aliveOrdered"))),
        var("canPass", gt(C("arg1", "nAlive"), P("arg2", 2))),
        var("passedLeft", {}),
    ]),
], skip=SKIP_NOT_NIGHT)

SKIP_NO_PASS = SKIP_NOT_NIGHT + [NOT(C("arg", "canPass"))]

# Royal Mafia's mute/restore pair: everyone is silent during the night shift.
night_mute = group("Night: silence", [
    act("mutePlayers", preset={"audio": "MUTED_BY_ADMIN"}, cached_={"players": "aliveOrdered"},
        svc=[var("muteStatusSnapshot", cached("lastActionResult"))]),
], skip=SKIP_NO_PASS)

night_index = group("Night: index the passers", [
    act("emptyAction", svc=[
        var("p", sel_at(C("list", "aliveOrdered"), C("index", "repeatIndex"))),
        var("pNames", hand_names("p")),
        var("pIsCarrier", S("contains", C("list", "carriers"), C("element", "p"))),
        var("pLeft", S("nextPlayer", C("playersList", "aliveOrdered"), C("playerId", "p"))),
        var("pRight", S("prevPlayer", C("playersList", "aliveOrdered"), C("playerId", "p"))),
        var("passerByIdx", obj_set("passerByIdx", C("fieldName", "repeatIndex"), C("value", "p"))),
        var("leftBoxByIdx", obj_set("leftBoxByIdx", C("fieldName", "repeatIndex"),
                                    X("value", videobox_of(C("arg1", "pLeft"))))),
        var("rightBoxByIdx", obj_set("rightBoxByIdx", C("fieldName", "repeatIndex"),
                                     X("value", videobox_of(C("arg1", "pRight"))))),
        var("leftNameByIdx", obj_set("leftNameByIdx", C("fieldName", "repeatIndex"),
                                     X("value", name_of(C("id", "pLeft"))))),
        var("rightNameByIdx", obj_set("rightNameByIdx", C("fieldName", "repeatIndex"),
                                      X("value", name_of(C("id", "pRight"))))),
        # Healthy players may not pass Sneezes; Carriers may pass anything
        var("legalByIdx", obj_set("legalByIdx", C("fieldName", "repeatIndex"), X("value", S(
            "ifElse", C("condition", "pIsCarrier"), C("thenValue", "pNames"),
            X("elseValue", S("listsSubtract", C("list1", "pNames"), C("list2", "sneezeNames"))))))),
    ]),
], skip=SKIP_NO_PASS, repeat={"qnt": cached("nAlive")})


def pass_card(box_dict, name_dict, include_sel, svc=None):
    return act("playCards",
               preset={"minCards": 1, "maxCards": 1, "oneClick": True, "facedown": True, "playable": "availableCards"},
               computed={
                   "actor": obj_get("passerByIdx", C("value", "spaIndex"), ""),
                   "target": obj_get(box_dict, C("value", "spaIndex"), ""),
                   "playableInclude.cards": include_sel,
                   "notification": fmt("passPrompt", X("arg1", obj_get(name_dict, C("value", "spaIndex"), ""))),
                   "duration": connected_duration(X("element", obj_get("passerByIdx", C("value", "spaIndex"), "")),
                                                  PASS_SECONDS),
               },
               post="playOneRandomCard",
               skip=SKIP_NO_PASS,
               svc=svc)


night_pass = group("Night: pass one card each way", [
    pass_card("leftBoxByIdx", "leftNameByIdx",
              obj_get("legalByIdx", C("value", "spaIndex"), []),
              svc=[var("passedLeft", obj_set("passedLeft", C("fieldName", "spaIndex"),
                                              X("value", S("getCardField", C("cardId", "lastActionResult.cards.0"),
                                                           P("field", "name")))))]),
    pass_card("rightBoxByIdx", "rightNameByIdx",
              S("listsSubtract",
                X("list1", obj_get("legalByIdx", C("value", "spaIndex"), [])),
                X("list2", one_list(X("arg1", obj_get("passedLeft", C("value", "spaIndex"), "")))))),
], skip=SKIP_NO_PASS, parallel={"type": "smart", "qnt": cached("nAlive")})

night_collect = group("Night: take the cards you received", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pDeck", videobox_of(C("arg1", "p"))),
        var("pInbox", S("formatString", P("format", "inbox_($1)"), C("arg1", "repeatIndex"))),
        var("pDeckCount", deck_len(C("deck", "pDeck"))),
    ]),
    act("moveCards", preset={"type": "deck", "facedown": True}, cached_={"from": "pDeck", "to": "pInbox"},
        skip=eq(C("arg1", "pDeckCount"), P("arg2", 0))),
    act("dealDeck", preset={"sortBy": "weight", "order": "asc"},
        cached_={"deck": "pInbox", "qnt": "pDeckCount", "targets": "pList"},
        skip=eq(C("arg1", "pDeckCount"), P("arg2", 0))),
], skip=SKIP_NO_PASS, repeat=REPEAT_PLAYERS)

night_unmute = group("Night: lights on", [
    act("restoreMuteStatus", computed={"muteStatusSnapshot": S(
        "createDict", C("keys", "aliveOrdered"),
        X("values", S("listByDictionary", C("list", "aliveOrdered"), C("dict", "muteStatusSnapshot"))))}),
    act("createNotification", preset={"duration": 5, "image": "night"},
        cached_={"to": "players", "header": "nightEndHeader", "text": "nightEndText"}),
], skip=SKIP_NO_PASS)

night_status = status_check_group("Status check (night)", skip=SKIP_NO_PASS)

night_end = group("Night: put the card away", [
    act("moveCards", preset={"type": "deck", "from": "drawn", "to": "night_done", "facedown": True}),
    act("emptyAction", svc=[var("nightsDone", S("inc", C("arg", "nightsDone")))]),
], skip=SKIP_NOT_NIGHT)

turn_end = group("Turn end", [
    act("removeAllHighlights"),
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        var("alive", S("allLivePlayers")),
        var("nextNightAt", next_night_at),
        var("gameDone", OR(gte(C("arg1", "nightsDone"), P("arg2", 3)),
                           lte(X("arg1", list_len(C("list", "alive"))), P("arg2", 2)))),
        var("isActionLoop", NOT(C("arg", "gameDone"))),
    ]),
    act("setDeckLabel", preset={"deck": "draw"}, computed={"label": draw_label}),
])

turn_loop = [
    turn_setup,
    draw_give,
    day_status,
    night_begin,
    night_precheck,
    night_seating,
    night_mute,
    night_index,
    night_pass,
    night_collect,
    night_unmute,
    night_status,
    night_end,
    turn_end,
]

# ── game over: the reveal, coffee points, rematch vote ──────────────────────
game_over = group("Game over: the reveal", [
    act("emptyAction", svc=[
        var("alive", S("allLivePlayers")),
        var("humans", S("listsSubtract", C("list1", "players"), C("list2", "carriers"))),
        var("humansAlive", S("listsSubtract", C("list1", "alive"), C("list2", "carriers"))),
        var("humansWin", gt(X("arg1", list_len(C("list", "humansAlive"))), P("arg2", 0))),
        var("winners", S("ifElse", C("condition", "humansWin"), C("thenValue", "humans"), C("elseValue", "carriers"))),
        var("carrierNames", S("ifElse",
                              X("condition", eq(X("arg1", list_len(C("list", "carriers"))), P("arg2", 0))),
                              C("thenValue", "noneWord"),
                              X("elseValue", names_of(C("ids", "carriers"))))),
        var("healthyNames", S("ifElse",
                              X("condition", eq(X("arg1", list_len(C("list", "humans"))), P("arg2", 0))),
                              C("thenValue", "noneWord"),
                              X("elseValue", names_of(C("ids", "humans"))))),
    ]),
])

reveal_roles = group("Game over: show every status", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pIsCarrier", S("contains", C("list", "carriers"), C("element", "p"))),
    ]),
    act("showFakeRole", cached_={"from": "pList", "to": "players"},
        computed={"roleId": S("ifElse", C("condition", "pIsCarrier"), P("thenValue", "carrier"),
                              P("elseValue", "healthy"))}),
], repeat=REPEAT_PLAYERS)

reveal_card = group("Game over: announce", [
    # the teams are already on every camera (showFakeRole above): just the verdict, no name lists
    act("createNotification",
        preset={"duration": 5, "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": S("ifElse", C("condition", "humansWin"), C("thenValue", "healthyWinHeader"),
                        C("elseValue", "carriersWinHeader")),
            "image": S("ifElse", C("condition", "humansWin"), P("thenValue", "role_healthy"),
                       P("elseValue", "role_carrier")),
        }),
])

coffee_points = group("Game over: coffee points", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pIsWinner", S("contains", C("list", "winners"), C("element", "p"))),
        var("pNames", hand_names("p")),
        var("pGain", S("inc", X("arg", icon_count("pNames", "coffeeByName")))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "pList"), C("arg2", "pGain")])},
        skip=NOT(C("arg", "pIsWinner"))),
], repeat=REPEAT_PLAYERS)

game_over_end = group("Game over: applause", [
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "winners", "playList.0": "players"},
        svc=[
            var("finalWinners", S("getPlayersWithMaxScore")),
            var("gameNum", S("inc", C("arg", "gameNum"))),
        ]),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
])

# End-of-game host vote — emeralds.json, hoisted the way willpower.json does it.
play_again_vote = group("Play again?", [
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
], skip=[NOT(C("arg", "reset"))])

end_game = group("End game", [], check_win=True)

game_loop = [
    tutorial_group,
    setup_board,
    rematch_reset,
    rematch_videoboxes,
    deal_starters,
    redeal_loop,
    deal_starter_card,
    carrier_zero,
    status_check_group("Setup: three Sneezes in the opening hand", quiet=True),
    briefing,
    sniff,
    game_start,
    turn_loop,
    game_over,
    reveal_roles,
    reveal_card,
    coffee_points,
    game_over_end,
    play_again_vote,
    reset_scores,
    end_game,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("hideAllPlayersHands"),
    act("setImagesRow", preset={"maxHeight": 10, "images": ["transparent"]}),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": S(
            "formatString", C("format", "winnerHeaderFmt"), C("arg1", "winner"),
            X("arg2", S("ifElse",
                        X("condition", eq(X("arg1", S("listLength", C("list", "finalWinners"))), P("arg2", 1))),
                        C("thenValue", "winsWord"), C("elseValue", "shareWinWord"))))}),
    act("endClip"),
]

game = {
    "gameInitOptions": game_init,
    "visualSettings": visual_settings,
    "beforeLoopActions": before_loop,
    "gameLoop": game_loop,
    "winCondition": {},
    "playersWinCondition": {
        "gameOverCondition": NOT(C("arg", "playAgain")),
        "winners": S("getPlayerNamesByIds", C("ids", "finalWinners")),
    },
    "winnersInfo": {"userIds": cached("finalWinners")},
    "postGameActions": post_game,
}

# Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
