#!/usr/bin/env python3
"""Build game_jsons/kryptonite.json — Kryptonite (a Stick 'Em / Sticheln retheme).

Trick-taking with no follow-suit and a secret weakness colour. Each round every
player is dealt 15 cards (deck subset by player count: p3 = 0-8 x 5 colours,
p4 = 0-11 x 5, p5 = 0-14 x 5, p6 = 0-14 x 6), secretly plays one card face-down
into their videobox (its colour = their KRYPTONITE), then plays 14 tricks: the
led colour is the weakest, every other colour is trump ranked by number, ties
go to the earliest card, 0s only win an all-0 trick. Round end: weakness cards
flip, captured cards score +1 unless they are in your kryptonite colour, in
which case they cost their number (the weakness card too).

Skeleton: My Favourite Things (Braggart's trick loop with ordinal roles) +
Expired's face-down videobox decks + Braggart's per-count deck recreation. All
player-facing copy lives in gameInitOptions.strings.Default.

  python3 scripts/kryptonite/gen_kryptonite.py
  python3 documentation/validate_game_json.py game_jsons/kryptonite.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "kryptonite_images.json")))
OUT = os.path.join(REPO, "game_jsons", "kryptonite.json")

MAX_PLAYERS = 6
CARDS_PER_PLAYER = 15
PICK_SECONDS = 30         # choose the weakness card
PLAY_SECONDS = 25         # per card play
TAKE_DELAY = 2            # seconds the finished trick stays on the table: the trick-win animation's delay,
                          # = the clap's length (2.4 s), rounded (delay-on-the-animation rule, 2026-10-03)
LAYOUT_PERCENT = 45
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
DECK = "kryptonite_cards"   # staging deck script.name == local deck name (Braggart pattern)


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


def add(a, b):
    return S("add", a, b)


def sub(a, b):
    return S("subtract", a, b)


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


def videobox_of(player_param):
    return S("formatString", P("format", "videobox_($1)"), player_param)


def player_at(index_param):
    return S("selectElement", C("list", "players"), index_param)


def connected_duration(player_param, seconds):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), player_param)),
             P("thenValue", seconds), P("elseValue", 1))


def colour_name(suit_param):
    return obj_get("colourNames", suit_param, P("defaultValue", "?"))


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
    "welcomeHeader": "Welcome to Kryptonite!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play - Part 1: your kryptonite",
    "tut1Text": "Every round you are dealt <b>15 cards</b> in up to six colours, numbered 0 to 14. Look at your hand and secretly play <b>one card face-down</b> in front of you. Its colour is your <b>kryptonite</b> for the round: every card of that colour you capture will hurt you - that card included. Nobody else knows your colour until the round ends.",
    "tut2Header": "How to play - Part 2: tricks",
    "tut2Text": "The leader plays any card. Everyone else plays <b>ANY card</b> - there is no following. The colour that was led is the <b>weakest</b>: every card of a different colour is a trump, and the <b>highest trump wins</b>. Only if everyone matched the led colour does the highest card of it win. Ties go to the card played first, and a <b>0 never wins</b> unless every card is a 0. The winner leads the next trick.",
    "tut3Header": "How to play - Part 3: scoring",
    "tut3Text": "After 14 tricks the weakness cards are revealed. Every captured card <b>not</b> in your kryptonite colour is worth <b>+1</b>. Every captured card <b>in</b> your kryptonite colour costs you <b>its number</b> - a green 12 costs 12 if green is your kryptonite - and so does the weakness card you played. Totals can go negative!",
    "tutEx1Header": "Example 1: a trump beats the led color",
    "tutEx1Text": "Ana leads a <b>BLUE 9</b>, so blue is the weak color this trick. Ben plays a <b>RED 3</b>. Cal plays a <b>BLUE 13</b>.<br/><br/><b>Ben wins.</b> His red 3 is a trump (any color except blue is a trump this trick), and <b>any trump beats every blue card</b> - even Cal's 13.",
    "tutEx2Header": "Example 2: the highest trump wins",
    "tutEx2Text": "Ana leads a <b>GREEN 4</b>. Ben plays a <b>PURPLE 6</b>. Cal plays an <b>ORANGE 11</b>. Dee plays a <b>GREEN 14</b>.<br/><br/><b>Cal wins.</b> Purple and orange are both trumps, and 11 is the highest trump. Dee's 14 is green - the led color - so it cannot beat a trump, however big it is.",
    "tutEx3Header": "Example 3: when nobody trumps",
    "tutEx3Text": "Ana leads a <b>RED 5</b>. Ben plays a <b>RED 10</b>. Cal plays a <b>RED 2</b>.<br/><br/>Everyone played red, so there are no trumps and the <b>highest red wins: Ben</b>.<br/><br/>Two more rules: a <b>tie goes to whoever played first</b>, and a <b>0 never wins</b> unless every card in the trick is a 0.",
    "tutEx4Header": "Example 4: scoring a round",
    "tutEx4Text": "Ana hid a <b>BLUE 3</b>, so blue is her kryptonite. By the end of the round she has captured 11 cards: <b>9 of other colors</b> and <b>a BLUE 8 and a BLUE 2</b>.<br/><br/>Safe cards: 9 x <b>+1</b> = +9<br/>Blue cards: <b>-8 and -2</b> = -10<br/>Her hidden blue 3: <b>-3</b><br/><br/>Round score: 9 - 10 - 3 = <b>-4</b>. A big card in your own color hurts!",
    "tut4Header": "How to play - Part 4: strategy",
    "tut4Text": "Take tricks full of colours you are safe on and dodge the big cards of your own colour. Lead your kryptonite colour to make it the weak one, and feed opponents the colour you suspect is theirs. The small score on your camera counts the cards you have captured this round.<br/><br/>At the end of each round the table shows <b>two piles for every player</b>: their safe cards (+1 each) and their kryptonite cards (minus their numbers, hidden card included). Open any pile to check the math. <b>Most points wins</b>!",
    "roundHeader": "Round ($1): choose your kryptonite",
    "roundText": "You hold <b>15 cards</b>. Play <b>one card face-down</b> into your video box: its colour becomes your <b>kryptonite</b> - every card of that colour you capture costs you its number, that one included. Everything else you capture is +1. ($2) leads the first trick.",
    "pickNotification": "($1), pick your kryptonite: play ONE card face-down. Its colour will hurt you this round!",
    "kryptoHeader": "Your kryptonite is ($1)",
    "kryptoText": "You played <b>($2)</b>. Every <b>($1)</b> card you capture this round costs you its number - that one included. Every other card you capture is <b>+1</b>.<br/>Your colour stays hidden until the round ends.",
    "leadACard": "($1), you lead - play any card. The colour you lead becomes the WEAKEST this trick.",
    "playACard": "($1), play any card. ($2) was led, so every other colour is trump - highest trump wins!",
    "ledLabel": "($1) led ($2)",
    "takesLabel": "($1) takes it!",
    "safePileLabel": "($1): +($2) safe",
    "painPileLabel": "($1): -($2) ($3)",
    "boardQuestion": "Top row: safe cards (+1 each). Bottom row: kryptonite cards (minus their number). ($1), click any pile when everyone has checked their score.",
    "colourNames": {"green": "GREEN", "blue": "BLUE", "red": "RED", "purple": "PURPLE",
                    "orange": "ORANGE", "pink": "PINK"},
    "clipTitle": "Kryptonite - Round ($1)",
    "secondScoreFormat": "($1) 🃏",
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

ORDINALS = ["1st", "2nd", "3rd", "4th", "5th", "6th"]

# Cards pictured in the tutorial's worked examples, in the order the example plays them.
TUT_EXAMPLES = {
    "tutEx1": ["blue_9", "red_3", "blue_13"],
    "tutEx2": ["green_4", "purple_6", "orange_11", "green_14"],
    "tutEx3": ["red_5", "red_10", "red_2"],
    "tutEx4": ["blue_3", "blue_8", "blue_2"],
}
EXAMPLE_CARDS = sorted({c for cards in TUT_EXAMPLES.values() for c in cards})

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
        "all": {"id": "all", "name": "All", "description": "Everyone plays for themselves.",
                "color": "#2fa84f", "roles": ["player"] + ORDINALS}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Pick a weakness colour, then win tricks without it.",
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
        **{"ex_" + c: {"url": IMG[c]} for c in EXAMPLE_CARDS},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
        # trick win: glowing green crystal, LottieFiles free "crystal-sims-RBUVSvTItz" (dotLottie -> JSON, Cloudinary raw)
        "trickWin": "https://res.cloudinary.com/liars-club/raw/upload/animations/kryptonite/trick_win.json",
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
    "backgroundColor": "#eef7f0",
    "textColor": "#12301c",
    "borderColor": "#2fa84f",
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
ALL_WON_DECKS = [f"won_{i}" for i in range(MAX_PLAYERS)]
TRICK_DECKS_SVC = var("trickDecks", S("sublist", P("list", ALL_TRICK_DECKS), P("start", 0), C("end", "numPlayers")))
WON_DECKS_SVC = var("wonDecks", S("sublist", P("list", ALL_WON_DECKS), P("start", 0), C("end", "numPlayers")))
# Round-end score board: a safe pile and a kryptonite pile per player. Row-major for a
# [2, numPlayers] widget, so the top row is everyone's safe cards and the bottom row
# everyone's kryptonite cards, each column one player.
ALL_POS_DECKS = [f"pos_{i}" for i in range(MAX_PLAYERS)]
ALL_NEG_DECKS = [f"neg_{i}" for i in range(MAX_PLAYERS)]
SCORE_DECKS_SVC = var("scoreDecks", S("concat",
                                      X("list1", S("sublist", P("list", ALL_POS_DECKS), P("start", 0), C("end", "numPlayers"))),
                                      X("list2", S("sublist", P("list", ALL_NEG_DECKS), P("start", 0), C("end", "numPlayers")))))
COLOUR_IDS = ["green", "blue", "red", "purple", "orange", "pink"]
NAMES_BY_SUIT = {c: [f"{c}_{r}" for r in range(15)] for c in COLOUR_IDS}

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", S("listLength", C("list", "players"))),
    TRICK_DECKS_SVC,
    WON_DECKS_SVC,
    SCORE_DECKS_SVC,
    var("namesBySuit", NAMES_BY_SUIT),
    var("leader", S("selectElement", C("list", "players"), P("index", 0))),
    var("roundIndex", 0),
    var("playAgain", True),
    var("reset", False),
    var("currentMinScore", 0),
    var("dimensions", {"3": [1, 3], "4": [1, 4], "5": [1, 5], "6": [2, 3]}),
    var("ordinal", {str(i): o for i, o in enumerate(ORDINALS)}),
    var("painByPlayer", {}),
    var("weakRankByPlayer", {}),
    var("weakLabelByPlayer", {}),
    var("capturedCount", {}),
    var("sumBySuit", {}),
    var("cntBySuit", {}),
    var("trickPlayers", []),
    var("trickSuits", []),
    var("trickRanks", []),
    var("trickLabels", []),
    var("ledSuit", ""),
    var("ledName", ""),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — enigma/emeralds reference in the validator-approved hoisted
# form (as shipped by Expired/Ballpark/MFT); the "Everybody!" comparison stays literal.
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

# The imported deck: set p<numPlayers> (15 cards per player). Re-created in the
# spectator transitions so a roster change between rounds re-sizes it (Braggart).
CREATE_DECK = act("createDeck", preset={"name": DECK},
                  computed={"set": S("formatString", P("format", "p($1)"), C("arg1", "numPlayers"))})
VIDEOBOX_DECKS = act("createVideoboxDecks", preset={"facedown": True, "cardback": "cardback"},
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
    VIDEOBOX_DECKS,
    CREATE_DECK,
] + [
    act("createCustomDeck", preset={"name": d, "public": True}) for d in ALL_TRICK_DECKS
] + [
    act("createCustomDeck", preset={"name": d}) for d in ALL_WON_DECKS
] + [
    act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": True,
                                    "inspectDeck": True, "enlargeOnHover": True})
    for d in ALL_POS_DECKS + ALL_NEG_DECKS
] + [
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    LAYOUT,
    SHOW_SCORE,
    SHOW_SECOND,
    act("showHand", preset={"to": "spectators"}, cached_={"from": "players"}),
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]


def tut(header, text, image=None, duration=15, images=None):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images:
        preset["images"] = images
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


# Ankit: 12-15s was too short to read these, and the rules need worked examples.
tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 28},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", duration=32),
    tut("tutEx1Header", "tutEx1Text", duration=25, images=["ex_" + c for c in TUT_EXAMPLES["tutEx1"]]),
    tut("tutEx2Header", "tutEx2Text", duration=25, images=["ex_" + c for c in TUT_EXAMPLES["tutEx2"]]),
    tut("tutEx3Header", "tutEx3Text", duration=25, images=["ex_" + c for c in TUT_EXAMPLES["tutEx3"]]),
    tut("tut3Header", "tut3Text", duration=28),
    tut("tutEx4Header", "tutEx4Text", duration=30, images=["ex_" + c for c in TUT_EXAMPLES["tutEx4"]]),
    tut("tut4Header", "tut4Text", image="winner", duration=30),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

WIDGET = act("createGenericCardWidget",
             preset={"cardback": "cardback", "backgroundImage": WOOD, "ratio": "0.77"},
             cached_={"decks": "trickDecks"},
             computed={"dimensions": obj_get("dimensions", C("value", "numPlayers"), P("defaultValue", [1, 4]))})

# Round setup: fresh per-round state, shuffle + deal 15 each, widget, round card.
round_setup = group("Round setup", [
    act("emptyAction", svc=[
        var("roundNumber", S("inc", C("arg", "roundIndex"))),
        var("trickLeader", cached("leader")),
        var("leaderName", name_of(C("id", "leader"))),
        var("painByPlayer", {}),
        var("weakRankByPlayer", {}),
        var("weakLabelByPlayer", {}),
        var("capturedCount", {}),
        var("sumBySuit", {}),
        var("cntBySuit", {}),
    ]),
    act("startClip", computed={"title": fmt("clipTitle", C("arg1", "roundNumber"))}),
    act("shuffleDeck", preset={"deck": DECK}),
    act("dealDeck", preset={"deck": DECK, "qnt": CARDS_PER_PLAYER, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
    WIDGET,
    act("createNotification", preset={"duration": 8}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("roundHeader", C("arg1", "roundNumber")),
            "text": fmt("roundText", C("arg1", "roundNumber"), C("arg2", "leaderName")),
        }),
])

# Pick your kryptonite: one smart-parallel branch per player, one face-down card
# into their own videobox deck (Not My Problem's playCards facedown pattern).
# Per-branch temps (k*) follow the Sketchophone / MFT precedent.
pick_group = group("Pick kryptonite", [
    act("emptyAction", svc=[
        var("kPlayer", player_at(C("index", "spaIndex"))),
        var("kActor", one_list(C("arg1", "kPlayer"))),
        var("kName", name_of(C("id", "kPlayer"))),
        var("kDuration", connected_duration(C("element", "kPlayer"), PICK_SECONDS)),
        var("kTarget", videobox_of(C("arg1", "kPlayer"))),
    ]),
    act("playCards",
        preset={"oneClick": True, "facedown": True, "playable": "availableCards",
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actor": "kPlayer", "target": "kTarget", "playList.0": "kActor", "duration": "kDuration"},
        computed={"notification": fmt("pickNotification", C("arg1", "kName"))},
        post="playOneRandomCard",
        svc=[
            var("kCard", S("selectElement",
                           X("list", obj_get("lastActionResult", P("value", "cards"), P("defaultValue", []))),
                           P("index", 0))),
            var("kSuit", S("getCardField", C("cardId", "kCard"), P("field", "suit"))),
            var("kRank", S("getCardField", C("cardId", "kCard"), P("field", "rank"))),
            var("kLabel", S("getCardField", C("cardId", "kCard"), P("field", "label"))),
        ]),
    act("emptyAction", svc=[
        var("kColour", colour_name(C("value", "kSuit"))),
        var("painByPlayer", obj_set("painByPlayer", C("fieldName", "kPlayer"), C("value", "kSuit"))),
        var("weakRankByPlayer", obj_set("weakRankByPlayer", C("fieldName", "kPlayer"), C("value", "kRank"))),
        var("weakLabelByPlayer", obj_set("weakLabelByPlayer", C("fieldName", "kPlayer"), C("value", "kLabel"))),
    ]),
    act("createNotification", preset={"duration": 6},
        cached_={"to": "kActor"},
        computed={
            "header": fmt("kryptoHeader", C("arg1", "kColour")),
            "text": fmt("kryptoText", C("arg1", "kColour"), C("arg2", "kLabel")),
        }),
], parallel=PARALLEL_PLAYERS)

# ── trick loop (Braggart / MFT pattern) ─────────────────────────────────────
trick_start = group("Trick start", [
    act("emptyAction", svc=[
        var("trickPlayers", []),
        var("trickSuits", []),
        var("trickRanks", []),
        var("trickLabels", []),
        var("ledSuit", ""),
        var("ledName", ""),
        var("bestValue", -1),
        var("winPlayer", "BLANK"),
        var("winLabel", ""),
        var("winIdx", 0),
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
            "label": name_of(X("id", player_at(X("index", seat_index(C("arg2", "spaIndex")))))),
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
                              X("elseValue", fmt("playACard", C("arg1", "currentName"), C("arg2", "ledName")))),
            "duration": connected_duration(C("element", "currentPlayer"), PLAY_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("lastCardPlayed", S("selectElement",
                                    X("list", obj_get("lastActionResult", P("value", "cards"), P("defaultValue", []))),
                                    P("index", 0))),
            var("playedSuit", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "suit"))),
            var("playedRank", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "rank"))),
            var("playedLabel", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "label"))),
        ]),
    act("emptyAction", svc=[
        var("ledSuit", S("ifElse", C("condition", "isLead"), C("thenValue", "playedSuit"), C("elseValue", "ledSuit"))),
        var("ledName", colour_name(C("value", "ledSuit"))),
        var("trickPlayers", S("append", C("list", "trickPlayers"), C("element", "currentPlayer"))),
        var("trickSuits", S("append", C("list", "trickSuits"), C("element", "playedSuit"))),
        var("trickRanks", S("append", C("list", "trickRanks"), C("element", "playedRank"))),
        var("trickLabels", S("append", C("list", "trickLabels"), C("element", "playedLabel"))),
    ]),
    # the leader's deck says which colour is the weak one this trick
    act("setDeckLabel", cached_={"deck": "trickTargetDeck"},
        computed={"label": fmt("ledLabel", C("arg1", "currentName"), C("arg2", "ledName"))},
        skip=NOT(C("arg", "isLead"))),
    act("removeAllHighlights"),
], repeat=REPEAT_PLAYERS)

# Highest trump wins (any colour but the led one, +100); otherwise highest led-colour
# card; a 0 is worth 0 so it only beats nothing (all-0 trick -> first 0 wins, since
# bestValue starts at -1). Strict greaterThan in play order = ties to the earliest.
evaluate = group("Evaluate winner", [
    act("emptyAction", svc=[
        var("evalPlayer", S("selectElement", C("list", "trickPlayers"), C("index", "repeatIndex"))),
        var("evalSuit", S("selectElement", C("list", "trickSuits"), C("index", "repeatIndex"))),
        var("evalRank", S("selectElement", C("list", "trickRanks"), C("index", "repeatIndex"))),
        var("evalLabel", S("selectElement", C("list", "trickLabels"), C("index", "repeatIndex"))),
        var("isTrump", NOT(X("arg", eq(C("arg1", "evalSuit"), C("arg2", "ledSuit"))))),
        var("effValue", S("ifElse", X("condition", eq(C("arg1", "evalRank"), P("arg2", 0))),
                          P("thenValue", 0),
                          X("elseValue", S("ifElse", C("condition", "isTrump"),
                                           X("thenValue", add(C("arg1", "evalRank"), P("arg2", 100))),
                                           C("elseValue", "evalRank"))))),
        var("isBetter", gt(C("arg1", "effValue"), C("arg2", "bestValue"))),
        var("bestValue", S("ifElse", C("condition", "isBetter"), C("thenValue", "effValue"), C("elseValue", "bestValue"))),
        var("winPlayer", S("ifElse", C("condition", "isBetter"), C("thenValue", "evalPlayer"), C("elseValue", "winPlayer"))),
        var("winLabel", S("ifElse", C("condition", "isBetter"), C("thenValue", "evalLabel"), C("elseValue", "winLabel"))),
        var("winIdx", S("ifElse", C("condition", "isBetter"), C("thenValue", "repeatIndex"), C("elseValue", "winIdx"))),
    ]),
], repeat=REPEAT_PLAYERS)

# Bank every card of the trick against the winner: per (winner, colour) we keep the
# count and the sum of numbers, which is all the round-end scoring needs.
bank_trick = group("Bank trick", [
    act("emptyAction", svc=[
        var("bSuit", S("selectElement", C("list", "trickSuits"), C("index", "repeatIndex"))),
        var("bRank", S("selectElement", C("list", "trickRanks"), C("index", "repeatIndex"))),
        var("bKey", S("formatString", P("format", "($1)_($2)"), C("arg1", "winPlayer"), C("arg2", "bSuit"))),
        var("sumBySuit", obj_set("sumBySuit", C("fieldName", "bKey"),
                                 X("value", add(X("arg1", obj_get("sumBySuit", C("value", "bKey"), P("defaultValue", 0))),
                                                C("arg2", "bRank"))))),
        var("cntBySuit", S("incObjectFieldValue", P("objectName", "cntBySuit"), X("ids", one_list(C("arg1", "bKey"))))),
    ]),
], repeat=REPEAT_PLAYERS)

end_trick = group("End trick", [
    act("emptyAction", svc=[
        var("currentWinner", cached("winPlayer")),
        var("winnerName", name_of(C("id", "currentWinner"))),
        var("winDeck", deck_at("trick_", C("arg1", "winIdx"))),
        var("wonDeck", deck_at("won_", X("arg1", S("indexOf", C("list", "players"), C("element", "currentWinner"))))),
        var("capturedCount", obj_set("capturedCount", C("fieldName", "currentWinner"),
                                     X("value", add(X("arg1", obj_get("capturedCount", C("value", "currentWinner"), P("defaultValue", 0))),
                                                    C("arg2", "numPlayers"))))),
    ]),
    act("setDeckLabel", cached_={"deck": "winDeck"},
        computed={"label": fmt("takesLabel", C("arg1", "winnerName"))}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(C("arg1", "currentWinner"))),
         X("arg2", obj_get("capturedCount", C("value", "currentWinner"), P("defaultValue", 0))),
         P("arg3", True)])}),
    # leave the finished trick on the table for a moment (the animation's delay) before the winner sweeps it
    act("animateBox", preset={"animation": "trickWin", "delay": TAKE_DELAY,
                              "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, computed={"userIds": one_list(C("arg1", "currentWinner"))}),
    act("moveCards", preset={"type": "deck"}, cached_={"from": "trickDecks", "to": "wonDeck"}),
    act("emptyAction", svc=[
        var("trickLeader", cached("currentWinner")),
        var("isActionLoop", gt(X("arg1", S("listLength", X("list", S("playerHand", C("playerId", "players.0"))))), P("arg2", 0))),
    ]),
])

trick_loop = [trick_start, show_order, label_decks, play_loop, evaluate, bank_trick, end_trick]

# ── round end: reveal weaknesses, score ─────────────────────────────────────
reveal_group = group("Reveal kryptonite", [
    act("emptyAction", svc=[var("rPlayer", player_at(C("index", "spaIndex")))]),
    act("flipOverTopCard", computed={"deck": videobox_of(C("arg1", "rPlayer"))}),
], parallel=PARALLEL_PLAYERS)

score_round = group("Score round", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pPain", obj_get("painByPlayer", C("value", "p"), P("defaultValue", "none"))),
        var("pPainName", colour_name(C("value", "pPain"))),
        var("pKey", S("formatString", P("format", "($1)_($2)"), C("arg1", "p"), C("arg2", "pPain"))),
        var("pPainCnt", obj_get("cntBySuit", C("value", "pKey"), P("defaultValue", 0))),
        var("pPainSum", obj_get("sumBySuit", C("value", "pKey"), P("defaultValue", 0))),
        var("pTotal", obj_get("capturedCount", C("value", "p"), P("defaultValue", 0))),
        var("pWeakRank", obj_get("weakRankByPlayer", C("value", "p"), P("defaultValue", 0))),
        var("pWeakLabel", obj_get("weakLabelByPlayer", C("value", "p"), P("defaultValue", "?"))),
        var("pSafe", sub(C("arg1", "pTotal"), C("arg2", "pPainCnt"))),
        var("pScore", sub(X("arg1", sub(C("arg1", "pSafe"), C("arg2", "pPainSum"))), C("arg2", "pWeakRank"))),
        var("pPainTotal", add(C("arg1", "pPainSum"), C("arg2", "pWeakRank"))),
        var("pName", name_of(C("id", "p"))),
        var("pWon", deck_at("won_", C("arg1", "repeatIndex"))),
        var("pPos", deck_at("pos_", C("arg1", "repeatIndex"))),
        var("pNeg", deck_at("neg_", C("arg1", "repeatIndex"))),
        var("pWonNames", S("getObjectFieldList", X("list", S("getDeckCards", C("deck", "pWon"))), P("field", "name"))),
        var("pPainNames", S("intersect", C("list1", "pWonNames"),
                            X("list2", obj_get("namesBySuit", C("value", "pPain"), P("defaultValue", []))))),
        var("pHasPain", gt(X("arg1", S("listLength", C("list", "pPainNames"))), P("arg2", 0))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "p"))), C("arg2", "pScore")])}),
    # kryptonite-colour captures and the hidden weakness card go on the minus pile, the rest on the plus pile
    act("moveCards", preset={"type": "deck", "facedown": False},
        cached_={"from": "pWon", "to": "pNeg", "cardNames": "pPainNames"},
        computed={"qnt": S("listLength", C("list", "pPainNames"))},
        skip=NOT(C("arg", "pHasPain"))),
    act("moveCards", preset={"type": "deck", "facedown": False}, cached_={"from": "pWon", "to": "pPos"}),
    act("moveCards", preset={"type": "deck", "facedown": False}, cached_={"to": "pNeg"},
        computed={"from": videobox_of(C("arg1", "p"))}),
    act("setDeckLabel", cached_={"deck": "pPos"}, computed={"label": fmt("safePileLabel", C("arg1", "pName"), C("arg2", "pSafe"))}),
    act("setDeckLabel", cached_={"deck": "pNeg"},
        computed={"label": fmt("painPileLabel", C("arg1", "pName"), C("arg2", "pPainTotal"), C("arg3", "pPainName"))}),
], repeat=REPEAT_PLAYERS)

# The score board replaces the old results notification: two inspectable piles per
# player, and the host moves on (untimed, no pulse) once the table has checked them.
round_results = group("Score board", [
    act("createGenericCardWidget",
        preset={"backgroundImage": WOOD, "ratio": "0.77", "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"decks": "scoreDecks", "playList.0": "players"},
        computed={"dimensions": S("createList", P("arg1", 2), C("arg2", "numPlayers"))}),
    act("selectCentralWidgetDeck",
        preset={"pulse": False},
        cached_={"actors": "host", "decks": "scoreDecks", "defaultSelect": "scoreDecks.0"},
        computed={"question": fmt("boardQuestion", X("arg1", S("getPlayerNameById", C("id", "host.0"))))}),
])

# End-of-round host vote — emeralds.json, hoisted the way willpower/expired/MFT do it.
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

# Every card goes back into the imported deck so the next round (or a re-created
# deck after a roster change) starts from a complete set.
collect_kryptonite = group("Collect kryptonite", [
    act("emptyAction", svc=[var("cPlayer", player_at(C("index", "repeatIndex")))]),
    act("moveCards", preset={"type": "deck", "to": DECK, "facedown": True},
        computed={"from": videobox_of(C("arg1", "cPlayer"))}),
], repeat=REPEAT_PLAYERS)

end_round = group("End round", [
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
    act("recallCards", preset={"deck": DECK}, cached_={"targets": "players"}),
    act("moveCards", preset={"type": "deck", "to": DECK}, cached_={"from": "trickDecks"}),
    act("moveCards", preset={"type": "deck", "to": DECK}, cached_={"from": "wonDecks"}),
    act("moveCards", preset={"type": "deck", "to": DECK, "facedown": True}, cached_={"from": "scoreDecks"}),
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
        WON_DECKS_SVC,
        SCORE_DECKS_SVC,
        var("leader", S("nextPlayer", C("playersList", "players"), C("playerId", "leader"))),
    ]),
], flags={"turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True})

game_loop = [
    tutorial_group,
    round_setup,
    pick_group,
    trick_loop,
    reveal_group,
    score_round,
    round_results,
    play_again_vote,
    reset_scores,
    collect_kryptonite,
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
        WON_DECKS_SVC,
        SCORE_DECKS_SVC,
    ]),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
    SHOW_SECOND,
    VIDEOBOX_DECKS,
    CREATE_DECK,
    LAYOUT,
]

player_to_spectator = [
    act("recallCards", preset={"deck": DECK}, cached_={"targets": "oldPlayer"}),
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        TRICK_DECKS_SVC,
        WON_DECKS_SVC,
        SCORE_DECKS_SVC,
    ]),
    VIDEOBOX_DECKS,
    CREATE_DECK,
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

# Cards are 580x750 (0.773, the Emeralds / Roundabout / Willpower shape); the widgets say "0.77" to match.
# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS), "strings")
