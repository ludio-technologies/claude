#!/usr/bin/env python3
"""Build game_jsons/pickle.json — Pickle (a retheme of the public-domain
Scandinavian trick-taker Cucumber / Agurk).

63 cards ranked 1-15, no suits, hands of 7, seven tricks. The leader plays any
card; every follower must MATCH OR BEAT the highest card on the table, or else
dump their LOWEST card (the dump is always allowed, even when they could beat).
Highest card wins the trick (ties: the card played later), and leads next.
Only the seventh trick scores: its winner eats pickles (penalty points) equal
to the winning rank — unless a 1 was played to that trick, in which case
everyone eats their own card. Fewest pickles wins.

Skeleton: My Favourite Things' trick loop (ordinal roles, per-trick decks,
evaluate loop, standard kit + hoisting), Braggart's imported deck with
shuffle/deal/recall and playableInclude enforcement. All player-facing copy
lives in gameInitOptions.strings.Default.

  python3 scripts/pickle/gen_pickle.py
  python3 documentation/validate_game_json.py game_jsons/pickle.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "pickle_images.json")))
CARDS = json.load(open(os.path.join(REPO, "game_jsons", "pickle_cards.json")))
OUT = os.path.join(REPO, "game_jsons", "pickle.json")

MAX_PLAYERS = 7
HAND = 7                  # cards per player = tricks per round
PLAY_SECONDS = 30         # per card play for a connected player
LAYOUT_PERCENT = 45
CLASSIC_END = 21          # the classic game ends when someone reaches this
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
DECK = "jar"              # local customName of the imported pickle_cards deck

# Deck geometry, derived from the cards JSON: names sorted by rank, where each
# rank starts in that list, and the names of every rank. Feeds playableInclude.
cards_sorted = sorted(CARDS["cards"], key=lambda c: (c["rank"], c["name"]))
ALL_NAMES = [c["name"] for c in cards_sorted]
RANK_START = {"0": 0}
NAMES_BY_RANK = {}
for i, c in enumerate(cards_sorted):
    RANK_START.setdefault(str(c["rank"]), i)
    NAMES_BY_RANK.setdefault(str(c["rank"]), []).append(c["name"])
COPIES_LINE = ", ".join(f"{r}: x{len(NAMES_BY_RANK[str(r)])}" for r in range(1, 16))
assert len(ALL_NAMES) == 63 and HAND * MAX_PLAYERS <= len(ALL_NAMES)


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


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def one_list(param):
    return S("createList", param)


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default)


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


def if_else(cond, then_p, else_p):
    return S("ifElse", cond, then_p, else_p)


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
    "welcomeHeader": "Welcome to Pickle!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play - Part 1: the jar",
    "tut1Text": "The jar holds <b>63 cards ranked 1 to 15</b> - no suits. Low ranks are common, high ranks are rare (each card says how many copies exist). Everyone gets <b>7 cards</b> and plays <b>7 tricks</b>. Six of them are just warm-up: <b>only the LAST trick counts</b>.",
    "tut2Header": "How to play - Part 2: playing a card",
    "tut2Text": "The leader plays any card. Everyone after them must <b>match or beat</b> the highest card on the table... <b>or dump their LOWEST card</b> instead - that is always allowed, even if you could beat it. Your hand only lights up the legal cards. Highest card wins the trick (a tie goes to the card played <b>later</b>) and leads the next one.",
    "tut3Header": "How to play - Part 3: the last trick",
    "tut3Text": "Whoever wins the <b>seventh trick</b> eats <b>pickles equal to the winning rank</b> - win it with a 14 and that is 14 penalty points. One twist: if <b>any 1 is played</b> to the last trick, <b>everyone eats their own card</b> instead (the 1 costs its owner just 1).",
    "tut4Header": "How to play - Part 4: winning",
    "tut4Text": "Pickles are penalty points - <b>the fewest pickles wins</b>. Dump your low cards early and you will be stuck holding high ones at the end, so keep a little something for the last trick. The classic game ends when someone reaches <b>21 pickles</b>; here the host decides after every round whether to keep going.",
    "deckLabel": "($1)",
    "leadACard": "($1), you lead this trick - play any card.",
    "playACard": "($1), match or beat the ($2)... or dump your lowest card.",
    "mustDump": "($1), nothing in your hand beats the ($2) - dump your lowest card.",
    "lastTrickWarnHeader": "LAST TRICK - this one counts!",
    "lastTrickWarnText": "Whoever wins this trick <b>eats as many pickles as the card they win it with</b>. Pickles are bad - the fewest pickles wins! (If anyone plays a 1, everyone eats their own card instead.)",
    "lastTrickHeader": "LAST TRICK: ($1) eats ($2) pickles!",
    "onesHeader": "A 1 was played to the last trick - everyone eats their own card!",
    "lastTrickText": "($1)<br/>($2) wins the last trick with a ($3) and eats <b>($3) pickles</b>. Fewest pickles wins!($4)",
    "onesText": "($1)<br/>Every card played to this trick is eaten by its owner. Fewest pickles wins!($2)",
    "revealLine": "<b>($1)</b>: ($2)<br/>",
    "bustLine": "<br/><b>($1)</b> reached ($2)+ pickles - in classic Cucumber the game ends now. ($3), your call!",
    "noBustText": "",
    "clipTitle": "Pickle - Round ($1)",
    "secondScoreFormat": "($1) 🥒",
    "playAgainTitle": "PLAY AGAIN?",
    "wouldYouLikeTo": "Would you like to play another round?",
    "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
    "keepScoresResetScoresOptions": {
        "Keep scores": opt(LIKE, "green"),
        "Reset scores": opt(LIKE, "blue"),
        "I'M SO DONE": opt(DISLIKE, "red"),
    },
    "winnerHeaderFmt": "($1) ($2)!",
    "winsWord": "wins with the fewest pickles",
    "shareWinWord": "share the win with the fewest pickles",
}

ORDINALS = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th"]

# ── gameInitOptions ─────────────────────────────────────────────────────────
game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 2,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [4, 5, 6],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 5,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone plays for themselves; fewest pickles wins.",
                "color": "#4f8a3c", "roles": ["player"] + ORDINALS}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Avoid winning the last trick - or win it cheaply.",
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
        "card15": {"url": IMG["pickle_15"]},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
        # trick win: waving pickle, LottieFiles free "pickle-time-UNHpec1RTu" (dotLottie -> JSON, Cloudinary raw)
        "trickWin": "https://res.cloudinary.com/liars-club/raw/upload/animations/pickle/trick_win.json",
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
    "backgroundColor": "#f3f8ea",
    "textColor": "#24381e",
    "borderColor": "#4f8a3c",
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
    var("currentMaxScore", 0),
    var("dimensions", {"2": [1, 2], "3": [1, 3], "4": [1, 4], "5": [1, 5], "6": [2, 3], "7": [2, 4]}),
    var("ordinal", {str(i): o for i, o in enumerate(ORDINALS)}),
    # deck geometry for the legality filter (mechanical data, not copy)
    var("allNames", ALL_NAMES),
    var("rankStart", RANK_START),
    var("namesByRank", NAMES_BY_RANK),
    var("classicEnd", CLASSIC_END),
    var("trickNumber", 0),
    var("trickPlayers", []),
    var("trickRanks", []),
    var("trickNames", []),
    var("currentHigh", 0),
    var("trickHasOne", False),
    var("currentWinner", "BLANK"),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — enigma/emeralds reference in the validator-approved hoisted
# form (as shipped by Expired/Ballpark/My Favourite Things); "Everybody!" stays literal.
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

SHOW_SCORE = act("showScore", preset={"order": "lowest"}, cached_={"from": "players", "to": "players"})
SHOW_SECOND = act("showScore", preset={"secondScore": True, "order": "lowest"},
                  cached_={"from": "players", "to": "players", "format": "secondScoreFormat"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createDeck", preset={"name": CARDS["name"], "set": "all", "customName": DECK}),
    act("createCustomDeck", preset={"name": "discard"}),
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
    cached_ = {"to": "learners", "header": header, "text": text}
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    return act("createNotification", preset=preset, cached_=cached_)


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 15},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text"),
    tut("tut3Header", "tut3Text", image="card15"),
    tut("tut4Header", "tut4Text", image="winner"),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

round_setup = group("Round setup", [
    act("emptyAction", svc=[
        var("roundNumber", S("inc", C("arg", "roundIndex"))),
        var("trickNumber", 0),
        var("trickLeader", cached("leader")),
    ]),
    act("shuffleDeck", preset={"deck": DECK}),
    act("dealDeck", preset={"deck": DECK, "qnt": HAND, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
    act("startClip", computed={"title": fmt("clipTitle", C("arg1", "roundNumber"))}),
])

# ── trick loop (My Favourite Things / Braggart pattern) ─────────────────────
WIDGET = act("createGenericCardWidget",
             preset={"cardback": "cardback", "backgroundImage": WOOD, "ratio": "0.77"},
             cached_={"decks": "trickDecks"},
             computed={"dimensions": obj_get("dimensions", C("value", "numPlayers"), P("defaultValue", [1, 4]))})

trick_start = group("Trick start", [
    act("emptyAction", svc=[
        var("trickNumber", S("inc", C("arg", "trickNumber"))),
        var("isLastTrick", eq(C("arg1", "trickNumber"), P("arg2", HAND))),
        var("trickPlayers", []),
        var("trickRanks", []),
        var("trickNames", []),
        var("currentHigh", 0),
        var("trickHasOne", False),
        var("bestRank", -1),
        var("winPlayer", "BLANK"),
        var("winRank", 0),
        var("winName", ""),
        var("revealText", ""),
        var("leaderIdx", S("indexOf", C("list", "players"), C("element", "trickLeader"))),
    ]),
    WIDGET,
    act("createNotification", skip=[NOT(C("arg", "isLastTrick"))],
        preset={"duration": 8, "image": "card15", "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "lastTrickWarnHeader",
                 "text": "lastTrickWarnText"}),
])


def seat_index(offset_param):
    return S("remainder", X("arg1", S("add", C("arg1", "leaderIdx"), offset_param)), C("arg2", "numPlayers"))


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
                         X("arg1", name_of(X("id", player_at(X("index", seat_index(C("arg2", "spaIndex")))))))),
        }),
], parallel=PARALLEL_PLAYERS)

# Legality (Cucumber): a follower may play any card whose rank >= the current
# high card, or their lowest card. The leader may play anything (currentHigh = 0,
# and rankStart["0"] = 0 makes every name eligible). Computed as an explicit
# list of hand card NAMES so playableInclude.cards never names a card the
# player does not hold.
play_loop = group("Play card loop", [
    act("emptyAction", svc=[
        var("currentPlayer", player_at(X("index", seat_index(C("arg2", "repeatIndex"))))),
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("trickTargetDeck", deck_at("trick_", C("arg1", "repeatIndex"))),
        var("isLead", eq(C("arg1", "repeatIndex"), P("arg2", 0))),
        var("handCards", S("playerHand", C("playerId", "currentPlayer"))),
        var("handNames", S("getObjectFieldList", C("list", "handCards"), P("field", "name"))),
        var("handRanks", S("getObjectFieldList", C("list", "handCards"), P("field", "rank"))),
        var("minRank", S("minValue", X("list", S("append", C("list", "handRanks"), P("element", 99))))),
        var("highStart", obj_get("rankStart", C("value", "currentHigh"), P("defaultValue", 0))),
        var("beatNames", S("intersect", C("list1", "handNames"),
                           X("list2", S("sublist", C("list", "allNames"), C("start", "highStart"), P("end", len(ALL_NAMES)))))),
        var("lowestNames", S("intersect", C("list1", "handNames"),
                             X("list2", obj_get("namesByRank", C("value", "minRank"), P("defaultValue", []))))),
        var("playableNames", S("unique", X("list", S("concat", C("list1", "beatNames"), C("list2", "lowestNames"))))),
        var("canBeat", gt(X("arg1", S("listLength", C("list", "beatNames"))), P("arg2", 0))),
        var("followPrompt", if_else(C("condition", "canBeat"),
                                    X("thenValue", fmt("playACard", C("arg1", "currentName"), C("arg2", "currentHigh"))),
                                    X("elseValue", fmt("mustDump", C("arg1", "currentName"), C("arg2", "currentHigh"))))),
        var("playPrompt", if_else(C("condition", "isLead"),
                                  X("thenValue", fmt("leadACard", C("arg1", "currentName"))),
                                  C("elseValue", "followPrompt"))),
    ]),
    act("highlightPlayers", preset={"color": "red"}, computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "sounds.list": ["soundboard.reminder"],
                "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "target": "trickTargetDeck", "notification": "playPrompt",
                 "playableInclude.cards": "playableNames"},
        computed={
            "playList.0": one_list(C("arg1", "currentPlayer")),
            "duration": connected_duration(C("element", "currentPlayer"), PLAY_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("lastCardPlayed", S("selectElement",
                                    X("list", obj_get("lastActionResult", P("value", "cards"), P("defaultValue", []))),
                                    P("index", 0))),
            var("playedName", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "name"))),
            var("playedRank", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "rank"))),
        ]),
    act("emptyAction", svc=[
        var("trickPlayers", S("append", C("list", "trickPlayers"), C("element", "currentPlayer"))),
        var("trickRanks", S("append", C("list", "trickRanks"), C("element", "playedRank"))),
        var("trickNames", S("append", C("list", "trickNames"), C("element", "playedName"))),
        var("currentHigh", S("maxValue", C("list", "trickRanks"))),
        var("trickHasOne", S("logicalOR", C("arg1", "trickHasOne"), X("arg2", eq(C("arg1", "playedRank"), P("arg2", 1))))),
    ]),
    act("removeAllHighlights"),
], repeat=REPEAT_PLAYERS)

# Highest rank wins; greaterThanOrEqual in play order means a tie goes to the
# card played LATER (the Cucumber rule).
evaluate = group("Evaluate winner", [
    act("emptyAction", svc=[
        var("evalPlayer", S("selectElement", C("list", "trickPlayers"), C("index", "repeatIndex"))),
        var("evalRank", S("selectElement", C("list", "trickRanks"), C("index", "repeatIndex"))),
        var("evalName", S("selectElement", C("list", "trickNames"), C("index", "repeatIndex"))),
        var("isBetter", gte(C("arg1", "evalRank"), C("arg2", "bestRank"))),
        var("bestRank", if_else(C("condition", "isBetter"), C("thenValue", "evalRank"), C("elseValue", "bestRank"))),
        var("winPlayer", if_else(C("condition", "isBetter"), C("thenValue", "evalPlayer"), C("elseValue", "winPlayer"))),
        var("winRank", if_else(C("condition", "isBetter"), C("thenValue", "evalRank"), C("elseValue", "winRank"))),
        var("winName", if_else(C("condition", "isBetter"), C("thenValue", "evalName"), C("elseValue", "winName"))),
        var("revealText", S("formatString", P("format", "($1)($2)"), C("arg1", "revealText"),
                            X("arg2", fmt("revealLine", X("arg1", name_of(C("id", "evalPlayer"))), C("arg2", "evalRank"))))),
    ]),
], repeat=REPEAT_PLAYERS)

resolve_trick = group("Resolve trick", [
    act("emptyAction", svc=[
        var("currentWinner", cached("winPlayer")),
        var("winnerName", name_of(C("id", "currentWinner"))),
        var("onesRule", S("logicalAND", C("arg1", "isLastTrick"), C("arg2", "trickHasOne"))),
        var("winnerEats", S("logicalAND", C("arg1", "isLastTrick"), X("arg2", NOT(C("arg", "trickHasOne"))))),
    ]),
    act("animateBox", preset={"animation": "trickWin", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, computed={"userIds": one_list(C("arg1", "currentWinner"))}),
])

# Last trick, no 1 played: the winner eats pickles equal to the winning rank.
winner_eats = group("Winner eats pickles", [
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "currentWinner"))), C("arg2", "winRank")])}),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [X("arg1", one_list(C("arg1", "currentWinner"))), C("arg2", "winRank"), P("arg3", True)])}),
], skip=[NOT(C("arg", "winnerEats"))])

# Last trick with a 1 on the table: everyone eats their own card.
everyone_eats = group("Everyone eats their own card", [
    act("emptyAction", svc=[
        var("eatPlayer", S("selectElement", C("list", "trickPlayers"), C("index", "repeatIndex"))),
        var("eatRank", S("selectElement", C("list", "trickRanks"), C("index", "repeatIndex"))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "eatPlayer"))), C("arg2", "eatRank")])}),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [X("arg1", one_list(C("arg1", "eatPlayer"))), C("arg2", "eatRank"), P("arg3", True)])}),
], skip=[NOT(C("arg", "onesRule"))], repeat=REPEAT_PLAYERS)

bust_names = S("listToString", X("list", S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore")))))

announce = group("Announce trick", [
    act("emptyAction", svc=[
        var("classicOver", S("logicalAND", C("arg1", "isLastTrick"),
                             X("arg2", gte(X("arg1", S("getMaxCurrentScore")), C("arg2", "classicEnd"))))),
        var("bustText", if_else(C("condition", "classicOver"),
                                X("thenValue", fmt("bustLine", X("arg1", bust_names), C("arg2", "classicEnd"), X("arg3", S("getPlayerNameById", C("id", "host.0"))))),
                                C("elseValue", "noBustText"))),
        var("lastHeader", if_else(C("condition", "onesRule"), C("thenValue", "onesHeader"),
                                  X("elseValue", fmt("lastTrickHeader", C("arg1", "winnerName"), C("arg2", "winRank"))))),
        var("lastText", if_else(C("condition", "onesRule"),
                                X("thenValue", fmt("onesText", C("arg1", "revealText"), C("arg2", "bustText"))),
                                X("elseValue", fmt("lastTrickText", C("arg1", "revealText"), C("arg2", "winnerName"),
                                                   C("arg3", "winRank"), C("arg4", "bustText"))))),
    ]),
    act("createNotification",
        preset={"duration": 10, "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "lastHeader", "text": "lastText"}),
], skip=[NOT(C("arg", "isLastTrick"))])

sweep = group("Sweep trick", [
    act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "trickDecks"}),
    act("emptyAction", svc=[
        var("trickLeader", cached("currentWinner")),
        var("isActionLoop", gt(X("arg1", S("listLength", X("list", S("playerHand", C("playerId", "players.0"))))), P("arg2", 0))),
    ]),
])

trick_loop = [trick_start, show_order, label_decks, play_loop, evaluate, resolve_trick,
              winner_eats, everyone_eats, announce, sweep]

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
    act("recallCards", preset={"deck": DECK}, cached_={"targets": "players"}),
    act("moveCards", preset={"type": "deck", "from": "discard", "to": DECK}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    act("endClip"),
    act("emptyAction", svc=[
        var("roundIndex", S("inc", C("arg", "roundIndex"))),
        # the last-trick winner leads the next round (Cucumber); the roster may change first
        var("leader", cached("currentWinner")),
        var("currentMaxScore", S("getMaxCurrentScore")),
    ]),
], check_win=True)

change_players = group("Change players", [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        TRICK_DECKS_SVC,
        var("leader", if_else(X("condition", S("contains", C("list", "players"), C("element", "leader"))),
                              C("thenValue", "leader"), C("elseValue", "players.0"))),
    ]),
], flags={"turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True})

game_loop = [
    tutorial_group,
    round_setup,
    trick_loop,
    play_again_vote,
    reset_scores,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
# Pickles are penalties, so a joiner starts on the current MAXIMUM (worst) score
# rather than the minimum — the mirror image of the highest-wins convention, so
# nobody can win by joining late.
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        TRICK_DECKS_SVC,
    ]),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMaxScore")])}),
    SHOW_SCORE,
    SHOW_SECOND,
    LAYOUT,
]

player_to_spectator = [
    act("recallCards", preset={"deck": DECK}, cached_={"targets": "oldPlayer"}),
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
                        X("condition", eq(X("arg1", S("listLength", X("list", S("getPlayersWithMinScore")))), P("arg2", 1))),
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
        "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMinScore"))),
    },
    "winnersInfo": {"userIds": S("getPlayersWithMinScore")},
    "postGameActions": post_game,
}

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes; deck", len(ALL_NAMES), "cards:", COPIES_LINE)
