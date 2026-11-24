#!/usr/bin/env python3
"""Build game_jsons/old_money.json — Old Money (High Society retheme).

Skeleton and standard kit follow the wave-1 Expired build (shark/enigma tutorial
mixVote, host snippet, welcome notification, emeralds play-again vote + postGame
winner in willpower's hoisted form, spectator transitions). The auction / pass
loop follows prod Markup (For Sale): each bidder plays money cards one at a
time from their hand into a temp deck, the PASS card is a real card in hand
(so a timed-out player auto-passes via playOneCardByName), laid money sits in
a per-player bid deck in the central widget and is dealt back to the hand on
a pass. All player-facing copy lives in gameInitOptions.strings.Default.

Revamp (Ankit's play-test, 2026-10-05): money is the secret that drives the game, status is what everyone sees.
  * ONE game, no seasons: the 4th green card ends it; no play-again vote.
  * main score = live STATUS, shown to everyone; secondScore = MONEY, each player sees only their own
    (showScore secondScore from [p] to [p], one per player - the trivia nights' per-team pattern). Everyone's
    money is revealed only when the game ends.
  * the board = the card up for auction + one bid pile per player, labelled with names only.
  * won status cards and a scoring-guide card sit in the HAND, never playable (only PASS / money ever are).
  * at the end the board becomes one inspectable pile per player holding the status cards they won.

  python3 scripts/old_money/gen_old_money.py
  python3 documentation/validate_game_json.py game_jsons/old_money.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "old_money_images.json")))
OUT = os.path.join(REPO, "game_jsons", "old_money.json")

TURN_SECONDS = 30         # raise-or-pass timer for a connected player
LAYOUT_PERCENT = 45
EFFECT_SECONDS = 3        # the win / disgrace animation hold (sounds are ~3 s)
STARTING_MONEY = 106      # 1+2+3+4+6+8+10+12+15+20+25
MAX_PLAYS = 60            # 5 players x (11 money + 1 pass) — hard bound on plays per auction
SEATS = 5                 # widget seats (maxPlayers)
GREEN_TO_END = 4
MONEY_VALUES = [1, 2, 3, 4, 6, 8, 10, 12, 15, 20, 25]
MONEY_NAMES = [f"money_{v}" for v in MONEY_VALUES]
BID_DECKS = [f"bid_{i}" for i in range(SEATS)]
STATUS_TYPES = ["luxury", "prestige", "disgrace"]

WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"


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


def AND(*args):
    return S("logicalAND", *[{"name": f"arg{i + 1}", "type": a["type"], "value": a["value"]} for i, a in enumerate(args)])


def OR(*args):
    return S("logicalOR", *[{"name": f"arg{i + 1}", "type": a["type"], "value": a["value"]} for i, a in enumerate(args)])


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


def obj_set_preset(obj, key_param, literal):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, P("value", literal))


def deck_len(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


def deck_empty(deck_param):
    return eq(X("arg1", deck_len(deck_param)), P("arg2", 0))


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def one_list(param):
    return S("createList", param)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def fmt(key, *args):
    """formatString with the template hoisted to strings.Default[key]."""
    return S("formatString", C("format", key), *[{"name": f"arg{i + 1}", "type": a["type"], "value": a["value"]}
                                                 for i, a in enumerate(args)])


def sound(alias, wait=False):
    return {"sounds.list": [f"soundboard.{alias}"], "sounds.waitForSoundEnd": wait}


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Old Money!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Old Money",
    "tut1Text": "You are socialites bidding for <b>status</b>. Everyone starts with the same secret hand of 11 money cards worth <b>106</b> in total - and that money is never replenished. Each turn one status card is flipped and auctioned. At the end, the <b>poorest player is cast out</b> and the highest status among the rest wins. Everyone sees your <b>status</b> (the big number); only <b>you</b> see your money.",
    "tut2Header": "Bidding",
    "tut2Text": "On your turn, play money cards <b>one at a time</b> onto your bid pile until your laid total beats the current high bid - then play passes to the next bidder. You can never take laid cards back... unless you pass. To pass, play your <b>PASS</b> card: all your laid money returns to your hand and you are out of that auction.",
    "tut3Header": "Winning a card",
    "tut3Text": "The last bidder standing wins the card and their laid money is <b>spent for good</b>. If everyone else passes before anyone bids, the last player gets the card for free. The auction winner opens the next auction.",
    "tut4Header": "Disgrace cards: bid to avoid them",
    "tut4Text": "<b>Faux Pas</b> (discard a luxury card), <b>Passe</b> (-5 status) and <b>Scandale</b> (status halved) run backwards: the <b>first player to pass takes the card</b> and keeps their money, while everyone else loses whatever they laid down.",
    "tut5Header": "Status and the end of the game",
    "tut5Text": "Status = your luxury cards added up, <b>doubled for every Prestige card</b>, -5 for Passe, halved for Scandale. Four cards are green (3 Prestige + Scandale): the moment the <b>4th green card</b> is flipped the game ends - it is not auctioned. Your status is the big number on your camera; your money left is the small $ - <b>only you can see it</b>, until the end. The cards you win and a scoring card sit in your hand.",
    "tut6Header": "Cast out!",
    "tut6Text": "The player (or players) with the <b>least money left cannot win</b>, however fabulous their status. Among the rest, highest status wins (ties: most money left, then the single most valuable luxury card). Spend big, but never be the poorest in the room.",
    "roundHeader": "Old Money",
    "roundText": "<b>($1)</b> opens the bidding. Everyone holds 106 in money. Spend it on status - but whoever has the least left at the end is cast out.",
    "auctionLabel": "Up for auction",
    # the draw pile counts down the green cards still in it (Ankit 2026-10-05)
    "greenLeftFmt": "($1) green cards left",
    "greenLeftOne": "1 green card left",
    "disgraceLabel": "DISGRACE - first to pass takes it",
    "auctionWaitLabel": "Next card",
    "spentLabel": "Spent money",
    "binLabel": "Discarded",
    "guideLabel": "Scoring",
    "openSeatLabel": "Open seat",
    "seatNameLabel": "($1)",
    "seatBidLabel": "($1): ($2)",
    "auctionHeader": "Auction ($1)",
    "worthLuxury": "Worth ($1) status",
    "worthTexts": {"prestige": "Doubles your status", "fauxpas": "Disgrace: discard your lowest luxury card",
                   "passe": "Disgrace: -5 status", "scandale": "Disgrace: halves your status"},
    "flipHeader": "Up for auction: ($1)",
    "flipDisgraceHeader": "Disgrace! ($1)",
    "flipEndHeader": "The 4th green card - the game is over!",
    "flipText": "($1)<br/><b>($2)</b> bids first. Green cards seen: ($3) of 4.",
    "flipEndText": "($1) is not auctioned. Everyone's money is revealed, the poorest player is cast out and the highest status wins.",
    "blurbs": {
        "luxury": "A luxury card adds its value to your status. Last bidder standing takes it; everyone else's laid money goes back to their hand.",
        "prestige": "Prestige doubles your status at the end. Last bidder standing takes it. This is a green card - the 4th green card ends the game.",
        "disgrace": "Bid to AVOID this card: the first player to pass must take it and keeps their money, and everyone else loses what they laid down.",
    },
    "bidPrompt": "($1), raise above ($2) or pass. Your laid total: ($3).",
    "bidPromptCannot": "($1), you cannot beat ($2) with the money you have left - play PASS.",
    "passHeader": "($1) passes",
    "passText": "($1) takes their laid money back and is out of this auction.",
    "wonHeader": "($1) wins ($2)",
    "wonText": "($1) pays ($2).",
    "wonFreeText": "Nobody else bid - ($1) takes it for free.",
    "tookHeader": "($1) is disgraced: ($2)",
    "tookText": "($1) passed first and takes the card, keeping their money. Everyone who had laid money out has lost it.",
    "fauxDiscardHeader": "Faux Pas: ($1) discards ($2)",
    "fauxDiscardText": "The Faux Pas card is settled and leaves the table with it.",
    "luxuryNameFmt": "Luxury ($1)",
    "fauxOwedHeader": "Faux Pas: ($1) has no luxury card yet",
    "fauxOwedText": "The next luxury card ($1) wins will be discarded on the spot.",
    "resultLine": "<b>($1)</b>: status ($2), money left ($3)($4)<br/>",
    "castTag": " - CAST OUT",
    "emptyTag": "",
    "seasonWinHeader": "($1) wins!",
    "seasonNoWinHeader": "Nobody wins!",
    "clipTitle": "Old Money",
    "secondScoreFormat": "$($1)",
    "winnerHeaderFmt": "($1) ($2)!",
    "winsWord": "wins",
    "shareWinWord": "share the win",
}


# ── gameInitOptions ─────────────────────────────────────────────────────────
images = {
    "banner": {"url": IMG["banner"]},
    "wallpaper": {"url": IMG["wallpaper"]},
    "cardback": {"url": IMG["cardback"]},
    "guide": {"url": IMG["guide"]},
    "pass": {"url": IMG["pass"]},
    "money_10": {"url": IMG["money_10"]},
    **{f"lux_{v}": {"url": IMG[f"lux_{v}"]} for v in range(1, 11)},
    "prestige": {"url": IMG["prestige"]},
    "fauxpas": {"url": IMG["fauxpas"]},
    "passe": {"url": IMG["passe"]},
    "scandale": {"url": IMG["scandale"]},
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}

game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 3,
    "maxPlayers": SEATS,
    "preferredPlayersQnt": [4, 5],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 15,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone for themselves.",
                "color": "#124230", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Bid for status, but never be the poorest in the room.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": True,
        }
    ],
    "rolesPreset": {},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/old_money/winner.json",
        # gen_old_money_media.py: Noto Animated Emoji (CC BY 4.0)
        "won": "https://res.cloudinary.com/liars-club/raw/upload/animations/old_money/won.json",
        "disgraced": "https://res.cloudinary.com/liars-club/raw/upload/animations/old_money/disgraced.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "bid": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            "pass": "https://res.cloudinary.com/liars-club/video/upload/audio/bubbles.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            # gen_old_money_media.py: CC0 Freesound - cha-ching for a win, a shocked crowd for a disgrace
            "won": "https://res.cloudinary.com/liars-club/video/upload/audio/old_money/won.mp3",
            "disgraced": "https://res.cloudinary.com/liars-club/video/upload/audio/old_money/disgraced.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#f7f0de",
    "textColor": "#124230",
    "borderColor": "#c9a24a",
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

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", S("listLength", C("list", "players"))),
    var("currentMinScore", 0),
    var("round", 1),
    var("starterIdx", 0),
    var("playAgain", True),
    var("reset", False),
    var("startingMoney", STARTING_MONEY),
    var("greenToEnd", GREEN_TO_END),
    var("seats", SEATS),
    var("widgetDecks", []),
    var("bidDecks", BID_DECKS),
    var("allPlayable", ["pass"] + MONEY_NAMES),
    var("passOnly", ["pass"]),
    var("passName", ["pass"]),
    var("statusTypes", STATUS_TYPES),
    var("fauxName", ["fauxpas"]),
    var("pow2", {"0": 1, "1": 2, "2": 4, "3": 8}),
    var("greenSeen", 0),
    var("auctionNum", 0),
    var("passedList", []),
    var("gameOver", False),
    var("money", {}),
    var("lux", {}),
    var("luxRanks", {}),
    var("prestige", {}),
    var("passe", {}),
    var("scandale", {}),
    var("fauxOwed", {}),
    var("bids", {}),
    var("bidders", []),
    var("highestBid", 0),
    var("highestBidder", ""),
    var("auctionOver", False),
    var("isPassing", False),
    var("raised", False),
    var("passer", ""),
    var("finalMoney", {}),
    var("finalStatus", {}),
    var("maxLuxD", {}),
    var("rankDict", {}),
    var("castOut", []),
    var("seasonWinners", []),
    var("resultsText", ""),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": S("formatString", C("format", "welcomeText"),
                        X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma one
# (as shipped by shark / expired); the "Everybody!" comparison stays literal.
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

SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})
IMAGES_ROW = act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    IMAGES_ROW,
    # the draw pile, on the board again so everyone sees how many cards are left (Ankit 2026-10-05)
    act("createDeck", preset={"name": "old_money_cards", "set": "status", "customName": "status_deck",
                              "public": True, "facedown": True, "counter": True, "cardback": "cardback"}),
    act("createDeck", preset={"name": "old_money_cards", "set": "guide", "customName": "guide_pool"}),
    act("createCustomDeck", preset={"name": "auction", "public": True, "cardback": "cardback", "enlargeOnHover": True},
        cached_={"label": "auctionWaitLabel"}),
    act("createCustomDeck", preset={"name": "spent", "facedown": True}),
    act("createCustomDeck", preset={"name": "bin"}),
    act("createCustomDeck", preset={"name": "temp"}),
    act("createCustomDeck", preset={"name": "trash"}),
] + [
    act("createCustomDeck", preset={"name": d, "public": True, "counter": True, "inspectDeck": True,
                                    "cardback": "cardback"}, cached_={"label": "openSeatLabel"})
    for d in BID_DECKS
] + [
    SHOW_SCORE,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
P_AT_INDEX = var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex")))
P_NAME = var("pName", name_of(C("id", "p")))
P_BID_DECK = var("pBidDeck", S("selectElement", C("list", "bidDecks"), C("index", "repeatIndex")))


def tut(header, text, image=None, images=None, duration=16):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images:
        preset["images"] = images
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 16},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", images=["money_10", "pass"]),
    tut("tut3Header", "tut3Text", image="lux_5"),
    tut("tut4Header", "tut4Text", images=["fauxpas", "passe", "scandale"]),
    tut("tut5Header", "tut5Text", images=["prestige", "guide"]),
    tut("tut6Header", "tut6Text", image="winner", duration=12),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

setup_board = group("Setup board", [
    LAYOUT,
    # the draw pile + the auction + one pile per player, two rows: 3 or 4 players -> 2x3, 5 -> 2x4
    act("emptyAction", svc=[
        var("seatDecks", S("sublist", C("list", "bidDecks"), P("start", 0), C("end", "numPlayers"))),
        var("widgetDecks", S("concat", P("list1", ["status_deck", "auction"]), C("list2", "seatDecks"))),
        var("widgetDims", S("createList", P("arg1", 2),
                            X("arg2", S("integerDivide", X("arg1", S("add", C("arg1", "numPlayers"), P("arg2", 3))),
                                        P("arg2", 2))))),
    ]),
    act("createGenericCardWidget",
        preset={"ratio": "0.77", "cardback": "cardback", "backgroundImage": WOOD},
        cached_={"decks": "widgetDecks", "dimensions": "widgetDims"}),
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)


def status_of(prefix, p_param):
    """saveValueInCache entries computing <prefix>Status for the player in p_param.
    status = (lux - 5*passe) * 2^prestige, halved if scandale (rulebook order)."""
    return [
        var(prefix + "Lux", obj_get("lux", p_param)),
        var(prefix + "Passe", obj_get("passe", p_param)),
        var(prefix + "Prestige", obj_get("prestige", p_param)),
        var(prefix + "Scandale", obj_get("scandale", p_param)),
        var(prefix + "Mult", obj_get("pow2", C("value", prefix + "Prestige"), 1)),
        var(prefix + "Base", S("multiply",
                               X("arg1", S("subtract", C("arg1", prefix + "Lux"),
                                           X("arg2", S("multiply", P("arg1", 5), C("arg2", prefix + "Passe"))))),
                               C("arg2", prefix + "Mult"))),
        var(prefix + "Status", S("ifElse",
                                 X("condition", eq(C("arg1", prefix + "Scandale"), P("arg2", 1))),
                                 X("thenValue", S("divide", C("arg1", prefix + "Base"), P("arg2", 2))),
                                 C("elseValue", prefix + "Base"))),
    ]


GREEN_LABEL = act("setDeckLabel", preset={"deck": "status_deck"}, computed={"label": S(
    "ifElse", X("condition", eq(X("arg1", S("subtract", C("arg1", "greenToEnd"), C("arg2", "greenSeen"))), P("arg2", 1))),
    C("thenValue", "greenLeftOne"),
    X("elseValue", fmt("greenLeftFmt", X("a", S("subtract", C("arg1", "greenToEnd"), C("arg2", "greenSeen"))))))})


def win_effect(alias, who_var):
    """Ankit 2026-10-05: the card's sound and an animation over the camera of whoever ends up with it, before the
    notification (which then carries no sound). Sound first on its own action, delay inline."""
    return [
        act("emptyAction", preset=sound(alias), cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": alias, "delay": EFFECT_SECONDS}, cached_={"userIds": who_var}),
    ]


round_start = group("Round start", [
    act("hideAllPlayersHands"),
    act("showHand", preset={"to": "spectators"}, cached_={"from": "players"}),
    act("emptyAction", svc=[
        var("starter", S("selectElement", C("list", "players"),
                         X("index", S("remainder", C("arg1", "starterIdx"), C("arg2", "numPlayers"))))),
        var("greenSeen", 0),
        var("gameOver", False),
        var("money", {}),
        var("lux", {}),
        var("luxRanks", {}),
        var("prestige", {}),
        var("passe", {}),
        var("scandale", {}),
        var("fauxOwed", {}),
        var("bids", {}),
        var("finalMoney", {}),
        var("finalStatus", {}),
        var("maxLuxD", {}),
        var("rankDict", {}),
        var("castOut", []),
        var("seasonWinners", []),
        var("resultsText", ""),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), C("arg2", "startingMoney"), P("arg3", True)])}),
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
    act("shuffleDeck", preset={"deck": "status_deck"}),
    act("setDeckLabel", preset={"deck": "auction"}, cached_={"label": "auctionWaitLabel"}),
    GREEN_LABEL,
])

deal_wallets = group("Deal wallets", [
    act("emptyAction", svc=[P_AT_INDEX]),
    act("createDeck", preset={"name": "old_money_cards", "set": "wallet", "customName": "wallet"}),
    act("dealDeck", preset={"deck": "wallet", "sortBy": "weight", "order": "asc"},
        computed={"targets": one_list(C("arg1", "p"))}),
    act("dealDeck", preset={"deck": "guide_pool", "qnt": 1, "sortBy": "weight", "order": "asc"},
        computed={"targets": one_list(C("arg1", "p"))}),
    # money is secret: each player's $ is shown to that player alone
    act("showScore", preset={"secondScore": True, "order": "highest"}, cached_={"format": "secondScoreFormat"},
        computed={"from": one_list(C("arg1", "p")), "to": one_list(C("arg1", "p"))}),
], repeat=REPEAT_PLAYERS)

# all 5 seats every round: occupied seats get "<name>: status 0", the rest "Open seat"
# (so a leaver's old name never lingers). The player index is clamped so the
# eager selectElement is always in range.
label_seats = group("Label seats", [
    act("emptyAction", svc=[
        var("seatDeck", S("selectElement", C("list", "bidDecks"), C("index", "repeatIndex"))),
        var("seatTaken", S("lessThan", C("arg1", "repeatIndex"), C("arg2", "numPlayers"))),
        var("seatPlayer", S("selectElement", C("list", "players"),
                            X("index", S("minValue", X("list", S("createList", C("arg1", "repeatIndex"),
                                                                    X("arg2", S("dec", C("arg", "numPlayers"))))))))),
        var("seatName", name_of(C("id", "seatPlayer"))),
    ]),
    act("setDeckLabel", cached_={"deck": "seatDeck"},
        computed={"label": S("ifElse", C("condition", "seatTaken"),
                             X("thenValue", fmt("seatNameLabel", C("a", "seatName"))),
                             C("elseValue", "openSeatLabel"))}),
], repeat={"qnt": cached("seats")})

round_notice = group("Round notice", [
    # every player's own hand strip open: money, PASS, the scoring card, and the status cards they win
    act("showAllPlayersHands"),
    act("createNotification", preset={"duration": 6}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("roundHeader", C("a", "round")),
            "text": fmt("roundText", X("a", name_of(C("id", "starter")))),
        }),
])

# ── auction loop ────────────────────────────────────────────────────────────
flip_card = group("Flip status card", [
    act("emptyAction", svc=[
        var("topCard", S("selectElement", X("list", S("getDeckCards", P("deck", "status_deck"))), P("index", 0))),
        var("cardName", S("getObjectField", C("obj", "topCard"), P("field", "name"))),
        var("cardType", S("getObjectField", C("obj", "topCard"), P("field", "type"))),
        var("cardLabel", S("getObjectField", C("obj", "topCard"), P("field", "label"))),
        var("cardRank", S("getObjectField", C("obj", "topCard"), P("field", "rank"))),
        var("cardGreen", S("getObjectField", C("obj", "topCard"), P("field", "green"))),
        var("cardNames", one_list(C("arg1", "cardName"))),
        var("isDisgrace", eq(C("arg1", "cardType"), P("arg2", "disgrace"))),
        var("isLux", eq(C("arg1", "cardType"), P("arg2", "luxury"))),
        var("isPrestige", eq(C("arg1", "cardType"), P("arg2", "prestige"))),
        var("isFaux", eq(C("arg1", "cardName"), P("arg2", "fauxpas"))),
        var("isPasse", eq(C("arg1", "cardName"), P("arg2", "passe"))),
        var("isScandale", eq(C("arg1", "cardName"), P("arg2", "scandale"))),
        var("greenSeen", S("add", C("arg1", "greenSeen"), C("arg2", "cardGreen"))),
        var("gameOver", S("greaterThanOrEqual", C("arg1", "greenSeen"), C("arg2", "greenToEnd"))),
        var("starterName", name_of(C("id", "starter"))),
        var("blurb", S("getCachedObjectValue", P("objectName", "blurbs"), C("value", "cardType"), P("defaultValue", ""))),
        var("auctionNum", S("inc", C("arg", "auctionNum"))),
        # the card's image alias: lux_<n>, prestige, fauxpas, passe, scandale
        var("cardAlias", S("ifElse", C("condition", "isPrestige"), P("thenValue", "prestige"), C("elseValue", "cardName"))),
        var("worthText", S("ifElse", C("condition", "isLux"), X("thenValue", fmt("worthLuxury", C("a", "cardRank"))),
                           X("elseValue", S("getCachedObjectValue", P("objectName", "worthTexts"), C("value", "cardAlias"),
                                            P("defaultValue", ""))))),
    ]),
    act("moveCards", preset={"type": "deck", "from": "status_deck", "to": "auction", "qnt": 1, "facedown": True},
        cached_={"cardNames": "cardNames"}),
    act("flipOverTopCard", preset={"deck": "auction", "delay": 1}),
    act("setDeckLabel", preset={"deck": "auction"},
        computed={"label": S("ifElse", C("condition", "isDisgrace"), C("thenValue", "disgraceLabel"),
                             C("elseValue", "auctionLabel"))}),
    GREEN_LABEL,
    # Ankit 2026-10-05: the card's own image, "Auction N", and what it is worth - nothing else
    act("createNotification",
        preset={"duration": 6, **sound("reveal")},
        cached_={"to": "players", "playList.0": "players", "image": "cardAlias"},
        computed={
            "header": S("ifElse", C("condition", "gameOver"), C("thenValue", "flipEndHeader"),
                        X("elseValue", fmt("auctionHeader", C("a", "auctionNum")))),
            "text": S("ifElse", C("condition", "gameOver"),
                      X("thenValue", fmt("flipEndText", C("a", "cardLabel"))), C("elseValue", "worthText")),
        }),
])

init_auction = group("Init auction", [
    act("emptyAction", svc=[
        var("bidders", cached("players")),
        var("currentPlayer", cached("starter")),
        var("highestBid", 0),
        var("highestBidder", cached("starter")),
        var("bids", {}),
        var("auctionOver", False),
        var("isPassing", False),
        var("raised", False),
        var("passer", cached("starter")),
        var("passedList", []),
    ]),
], skip=[cached("gameOver")])

SKIP_OVER = [cached("auctionOver")]
SKIP_OVER_OR_NOT_PASS = [cached("auctionOver"), NOT(C("arg", "isPassing"))]
SKIP_OVER_OR_PASS = [cached("auctionOver"), cached("isPassing")]

bidding_turn = group("Bidding turn", [
    act("emptyAction", svc=[
        var("auctionOver", OR(C("arg1", "auctionOver"),
                              X("arg2", S("lessThanOrEqual", X("arg1", S("listLength", C("list", "bidders"))), P("arg2", 1))))),
        var("isPassing", False),
        var("raised", False),
    ]),
    act("emptyAction", skip=SKIP_OVER, svc=[
        var("myBid", obj_get("bids", C("value", "currentPlayer"))),
        var("myMoney", obj_get("money", C("value", "currentPlayer"), STARTING_MONEY)),
        var("canBeat", gt(C("arg1", "myMoney"), C("arg2", "highestBid"))),
        var("curName", name_of(C("id", "currentPlayer"))),
        var("curIdx", S("indexOf", C("list", "players"), C("element", "currentPlayer"))),
        var("curBidDeck", S("selectElement", C("list", "bidDecks"), C("index", "curIdx"))),
        var("playableNames", S("ifElse", C("condition", "canBeat"), C("thenValue", "allPlayable"), C("elseValue", "passOnly"))),
        var("bidPromptText", S("ifElse", C("condition", "canBeat"),
                               X("thenValue", fmt("bidPrompt", C("a", "curName"), C("b", "highestBid"), C("c", "myBid"))),
                               X("elseValue", fmt("bidPromptCannot", C("a", "curName"), C("b", "highestBid"))))),
    ]),
    act("highlightPlayers", skip=SKIP_OVER, preset={"color": "red"},
        computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
    act("playCards", skip=SKIP_OVER,
        preset={"oneClick": True, "playable": "availableCards", "target": "temp", **sound("reminder")},
        cached_={"actor": "currentPlayer", "playableInclude.cards": "playableNames", "notification": "bidPromptText"},
        computed={
            "playList.1": one_list(C("arg1", "currentPlayer")),
            "duration": S("ifElse",
                          X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", "currentPlayer"))),
                          P("thenValue", TURN_SECONDS), P("elseValue", 1)),
        },
        post={"handler": "playOneCardByName", "params": [P("name", "pass")]},
        svc=[
            var("playedName", S("getCardField", C("cardId", "lastActionResult.cards.0"), P("field", "name"))),
            var("playedRank", S("getCardField", C("cardId", "lastActionResult.cards.0"), P("field", "rank"))),
            var("isPassing", eq(C("arg1", "playedName"), P("arg2", "pass"))),
        ]),
    act("removeAllHighlights", skip=SKIP_OVER),
    act("emptyAction", skip=SKIP_OVER_OR_NOT_PASS, svc=[
        var("passedList", S("append", C("list", "passedList"), C("element", "currentPlayer"))),
    ]),
    # whoever passed has a blue border until the auction ends (Ankit 2026-10-05)
    act("highlightPlayers", preset={"color": "blue"}, cached_={"listOfPlayers": "passedList"},
        skip=[cached("auctionOver"), eq(X("arg1", S("listLength", C("list", "passedList"))), P("arg2", 0))]),
    # ── pass: PASS card and any laid money go back to the hand ──
    act("dealDeck", skip=SKIP_OVER_OR_NOT_PASS, preset={"deck": "temp", "sortBy": "weight", "order": "asc"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    act("dealDeck", skip=[cached("auctionOver"), NOT(C("arg", "isPassing")), deck_empty(C("deck", "curBidDeck"))],
        preset={"sortBy": "weight", "order": "asc"}, cached_={"deck": "curBidDeck"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    act("emptyAction", skip=SKIP_OVER_OR_NOT_PASS, svc=[
        var("bids", obj_set_preset("bids", C("fieldName", "currentPlayer"), 0)),
        var("passer", cached("currentPlayer")),
        var("auctionOver", cached("isDisgrace")),
    ]),
    act("setDeckLabel", skip=[NOT(C("arg", "isPassing"))], cached_={"deck": "curBidDeck"},
        computed={"label": fmt("seatNameLabel", C("a", "curName"))}),
    act("createNotification", skip=[cached("isDisgrace"), NOT(C("arg", "isPassing"))],
        preset={"duration": 3, "isAnnounceOnly": True, **sound("pass")},
        cached_={"to": "players", "playList.0": "players"},
        computed={"header": fmt("passHeader", C("a", "curName")), "text": fmt("passText", C("a", "curName"))}),
    # ── raise: the money card joins the bid pile ──
    act("moveCards", skip=SKIP_OVER_OR_PASS, preset={"type": "deck", "from": "temp", "facedown": False},
        cached_={"to": "curBidDeck"}),
    act("emptyAction", skip=SKIP_OVER_OR_PASS, preset=sound("bid"), cached_={"playList.0": "players"}, svc=[
        var("newBid", S("add", C("arg1", "myBid"), C("arg2", "playedRank"))),
        var("bids", obj_set_cached("bids", C("fieldName", "currentPlayer"), "newBid")),
        var("raised", gt(C("arg1", "newBid"), C("arg2", "highestBid"))),
        var("highestBid", S("ifElse", C("condition", "raised"), C("thenValue", "newBid"), C("elseValue", "highestBid"))),
        var("highestBidder", S("ifElse", C("condition", "raised"), C("thenValue", "currentPlayer"), C("elseValue", "highestBidder"))),
    ]),
    # the pile shows what this player has bid this auction (Ankit 2026-10-05)
    act("setDeckLabel", skip=SKIP_OVER_OR_PASS, cached_={"deck": "curBidDeck"},
        computed={"label": fmt("seatBidLabel", C("a", "curName"), C("b", "newBid"))}),
    # ── advance to the next bidder once this player passed or completed a raise ──
    act("emptyAction", skip=[cached("auctionOver"), NOT(X("arg", OR(C("arg1", "isPassing"), C("arg2", "raised"))))], svc=[
        var("nextBidder", S("nextPlayer", C("playersList", "bidders"), C("playerId", "currentPlayer"))),
        var("bidders", S("ifElse", C("condition", "isPassing"),
                         X("thenValue", S("listsSubtract", C("list1", "bidders"), X("list2", one_list(C("arg1", "currentPlayer"))))),
                         C("elseValue", "bidders"))),
        var("currentPlayer", cached("nextBidder")),
    ]),
], repeat={"qnt": MAX_PLAYS}, skip=[cached("gameOver")])


def apply_faux_discard(owner_var, lux_name_var, lux_rank_var):
    """Discard one luxury (by name) plus the Faux Pas card from a player's hand."""
    return [
        act("recallCards", preset={"deck": "bin"},
            computed={"targets": one_list(C("arg1", owner_var)),
                      "cardNames": S("createList", C("arg1", lux_name_var), P("arg2", "fauxpas"))}),
        act("emptyAction", svc=[
            var("lux", obj_set("lux", C("fieldName", owner_var),
                               S("subtract", X("arg1", obj_get("lux", C("value", owner_var))), C("arg2", lux_rank_var)))),
            var("luxRanks", obj_set("luxRanks", C("fieldName", owner_var),
                                    S("listsSubtract", X("list1", obj_get("luxRanks", C("value", owner_var), [])),
                                      X("list2", one_list(C("arg1", lux_rank_var)))))),
            var("fauxOwed", obj_set_preset("fauxOwed", C("fieldName", owner_var), 0)),
        ]),
    ]


resolve_normal = group("Resolve auction", [
    act("emptyAction", svc=[
        var("winner", cached("bidders.0")),
        var("winName", name_of(C("id", "winner"))),
        var("paid", obj_get("bids", C("value", "winner"))),
        var("winIdx", S("indexOf", C("list", "players"), C("element", "winner"))),
        var("winBidDeck", S("selectElement", C("list", "bidDecks"), C("index", "winIdx"))),
        var("winnerList", one_list(C("arg1", "winner"))),
        var("money", obj_set("money", C("fieldName", "winner"),
                             S("subtract", X("arg1", obj_get("money", C("value", "winner"), STARTING_MONEY)), C("arg2", "paid")))),
        var("winMoney", obj_get("money", C("value", "winner"), STARTING_MONEY)),
        var("lux", obj_set("lux", C("fieldName", "winner"),
                           S("add", X("arg1", obj_get("lux", C("value", "winner"))),
                             X("arg2", S("ifElse", C("condition", "isLux"), C("thenValue", "cardRank"), P("elseValue", 0)))))),
        var("luxRanks", obj_set("luxRanks", C("fieldName", "winner"),
                                S("ifElse", C("condition", "isLux"),
                                  X("thenValue", S("append", X("list", obj_get("luxRanks", C("value", "winner"), [])), C("element", "cardRank"))),
                                  X("elseValue", obj_get("luxRanks", C("value", "winner"), []))))),
        var("prestige", obj_set("prestige", C("fieldName", "winner"),
                                S("add", X("arg1", obj_get("prestige", C("value", "winner"))),
                                  X("arg2", S("ifElse", C("condition", "isPrestige"), P("thenValue", 1), P("elseValue", 0)))))),
        var("fauxNow", AND(C("arg1", "isLux"), X("arg2", eq(X("arg1", obj_get("fauxOwed", C("value", "winner"))), P("arg2", 1))))),
    ]),
    act("moveCards", skip=deck_empty(C("deck", "winBidDeck")),
        preset={"type": "deck", "to": "spent", "facedown": True}, cached_={"from": "winBidDeck"}),
    # the card joins the winner's hand, never playable again (playableInclude only ever lists PASS + money)
    act("dealDeck", preset={"deck": "auction", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "winnerList", "cardNames": "cardNames"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"], [X("arg1", one_list(C("arg1", "winner"))), C("arg2", "winMoney"), P("arg3", True)])}),
    *win_effect("won", "winnerList"),
    # the card's image again with who won it and what they paid (Ankit 2026-10-05)
    act("createNotification",
        preset={"duration": 5},
        cached_={"to": "players", "image": "cardAlias"},
        computed={
            "header": fmt("wonHeader", C("a", "winName"), C("b", "cardLabel")),
            "text": S("ifElse", X("condition", eq(C("arg1", "paid"), P("arg2", 0))),
                      X("thenValue", fmt("wonFreeText", C("a", "winName"))),
                      X("elseValue", fmt("wonText", C("a", "winName"), C("b", "paid")))),
        }),
    act("emptyAction", svc=[var("starter", cached("winner"))]),
], skip=[cached("gameOver"), cached("isDisgrace")])

faux_settle_win = group("Settle owed Faux Pas", [
    act("createNotification", preset={"duration": 5}, cached_={"to": "players"},
        computed={"header": fmt("fauxDiscardHeader", C("a", "winName"), C("b", "cardLabel")),
                  "text": cached("fauxDiscardText")}),
] + apply_faux_discard("winner", "cardName", "cardRank"),
    skip=[cached("gameOver"), cached("isDisgrace"), NOT(C("arg", "fauxNow"))])

resolve_disgrace = group("Resolve disgrace", [
    act("emptyAction", svc=[
        var("taker", cached("passer")),
        var("takerName", name_of(C("id", "taker"))),
        var("takerList", one_list(C("arg1", "taker"))),
        var("takerLuxRanks", obj_get("luxRanks", C("value", "taker"), [])),
        var("hasLux", gt(X("arg1", S("listLength", C("list", "takerLuxRanks"))), P("arg2", 0))),
        var("minLux", S("minValue", X("list", S("append", C("list", "takerLuxRanks"), P("element", 99))))),
        var("minLuxName", S("formatString", P("format", "lux_($1)"), C("arg1", "minLux"))),
        var("fauxNow", AND(C("arg1", "isFaux"), C("arg2", "hasLux"))),
        var("fauxOwed", obj_set("fauxOwed", C("fieldName", "taker"),
                                S("ifElse", X("condition", AND(C("arg1", "isFaux"), X("arg2", NOT(C("arg", "hasLux"))))),
                                  P("thenValue", 1), X("elseValue", obj_get("fauxOwed", C("value", "taker")))))),
        var("passe", obj_set("passe", C("fieldName", "taker"),
                             S("ifElse", C("condition", "isPasse"), P("thenValue", 1), X("elseValue", obj_get("passe", C("value", "taker")))))),
        var("scandale", obj_set("scandale", C("fieldName", "taker"),
                                S("ifElse", C("condition", "isScandale"), P("thenValue", 1), X("elseValue", obj_get("scandale", C("value", "taker")))))),
    ]),
    act("dealDeck", preset={"deck": "auction", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "takerList", "cardNames": "cardNames"}),
    *win_effect("disgraced", "takerList"),
    act("createNotification",
        preset={"duration": 6},
        cached_={"to": "players", "image": "cardAlias"},
        computed={"header": fmt("tookHeader", C("a", "takerName"), C("b", "cardLabel")),
                  "text": fmt("tookText", C("a", "takerName"))}),
    act("emptyAction", svc=[var("starter", cached("taker"))]),
], skip=[cached("gameOver"), NOT(C("arg", "isDisgrace"))])

others_pay = group("Others lose their bids", [
    act("emptyAction", svc=[
        P_AT_INDEX, P_BID_DECK,
        var("pBid", obj_get("bids", C("value", "p"))),
        var("pPays", gt(C("arg1", "pBid"), P("arg2", 0))),
        var("money", obj_set("money", C("fieldName", "p"),
                             S("subtract", X("arg1", obj_get("money", C("value", "p"), STARTING_MONEY)), C("arg2", "pBid")))),
        var("pMoney", obj_get("money", C("value", "p"), STARTING_MONEY)),
    ]),
    act("moveCards", skip=[NOT(C("arg", "pPays")), deck_empty(C("deck", "pBidDeck"))],
        preset={"type": "deck", "to": "spent", "facedown": True}, cached_={"from": "pBidDeck"}),
    act("updateScore", skip=NOT(C("arg", "pPays")), computed={"scores": score_entry(
        ["list", "score", "secondScore"], [X("arg1", one_list(C("arg1", "p"))), C("arg2", "pMoney"), P("arg3", True)])}),
], repeat=REPEAT_PLAYERS, skip=[cached("gameOver"), NOT(C("arg", "isDisgrace"))])

faux_settle_take = group("Faux Pas discard", [
    act("createNotification", preset={"duration": 5}, cached_={"to": "players"},
        computed={"header": fmt("fauxDiscardHeader", C("a", "takerName"),
                                X("b", fmt("luxuryNameFmt", C("a", "minLux")))),
                  "text": cached("fauxDiscardText")}),
] + apply_faux_discard("taker", "minLuxName", "minLux"),
    skip=[cached("gameOver"), NOT(C("arg", "isDisgrace")), NOT(C("arg", "fauxNow"))])

faux_owed_notice = group("Faux Pas owed", [
    act("createNotification", preset={"duration": 5}, cached_={"to": "players"},
        computed={"header": fmt("fauxOwedHeader", C("a", "takerName")),
                  "text": fmt("fauxOwedText", C("a", "takerName"))}),
], skip=[cached("gameOver"), NOT(C("arg", "isDisgrace")), NOT(C("arg", "isFaux")), cached("hasLux")])

# status is everyone's main score, recomputed after every auction (Ankit 2026-10-05)
refresh_labels = group("Update status", [
    act("emptyAction", svc=[P_AT_INDEX, P_NAME, P_BID_DECK] + status_of("s", C("value", "p"))),
    act("setDeckLabel", cached_={"deck": "pBidDeck"}, computed={"label": fmt("seatNameLabel", C("a", "pName"))}),
    act("updateScore", computed={"scores": score_entry(["list", "score"], [X("arg1", one_list(C("arg1", "p"))),
                                                                            C("arg2", "sStatus")])}),
], repeat=REPEAT_PLAYERS, skip=[cached("gameOver")])

auction_check = group("Auction loop check", [
    act("removeAllHighlights"),
    act("emptyAction", svc=[var("isActionLoop", NOT(C("arg", "gameOver")))]),
])

auction_loop = [flip_card, init_auction, bidding_turn, resolve_normal, faux_settle_win,
                resolve_disgrace, others_pay, faux_settle_take, faux_owed_notice, refresh_labels, auction_check]

# ── season end ──────────────────────────────────────────────────────────────
tally = group("Final tally", [
    act("emptyAction", svc=[P_AT_INDEX] + status_of("f", C("value", "p")) + [
        var("pMoney", obj_get("money", C("value", "p"), STARTING_MONEY)),
        var("finalMoney", obj_set_cached("finalMoney", C("fieldName", "p"), "pMoney")),
        var("finalStatus", obj_set_cached("finalStatus", C("fieldName", "p"), "fStatus")),
        var("maxLuxD", obj_set("maxLuxD", C("fieldName", "p"),
                               S("maxValue", X("list", S("append", X("list", obj_get("luxRanks", C("value", "p"), [])), P("element", 0)))))),
    ]),
], repeat=REPEAT_PLAYERS)

min_money = group("Poorest", [
    act("emptyAction", svc=[
        var("minMoney", S("minValue", X("list", S("getObjectValues", C("obj", "finalMoney"))))),
        var("castOut", []),
    ]),
])

find_cast = group("Find cast out", [
    act("emptyAction", svc=[
        P_AT_INDEX,
        var("pMoney", obj_get("finalMoney", C("value", "p"), STARTING_MONEY)),
        var("castOut", S("ifElse", X("condition", eq(C("arg1", "pMoney"), C("arg2", "minMoney"))),
                         X("thenValue", S("append", C("list", "castOut"), C("element", "p"))),
                         C("elseValue", "castOut"))),
    ]),
], repeat=REPEAT_PLAYERS)

all_cast = group("Everyone tied", [
    act("emptyAction", svc=[
        var("allCast", eq(X("arg1", S("listLength", C("list", "castOut"))), C("arg2", "numPlayers"))),
        var("resultsText", ""),
    ]),
])

rank_players = group("Rank players", [
    act("emptyAction", svc=[
        P_AT_INDEX, P_NAME,
        var("pMoney", obj_get("finalMoney", C("value", "p"), STARTING_MONEY)),
        var("pStatus", obj_get("finalStatus", C("value", "p"))),
        var("pMaxLux", obj_get("maxLuxD", C("value", "p"))),
        var("pIsCast", AND(X("arg1", S("contains", C("list", "castOut"), C("element", "p"))),
                           X("arg2", NOT(C("arg", "allCast"))))),
        # (status + 100) x 100000 + money x 100 + best luxury: the rulebook tie-break
        # order; the +100 keeps a negative status above the cast-out sentinel (-1)
        var("pRaw", S("add",
                      X("arg1", S("multiply", X("arg1", S("add", C("arg1", "pStatus"), P("arg2", 100))), P("arg2", 100000))),
                      X("arg2", S("multiply", C("arg1", "pMoney"), P("arg2", 100))),
                      C("arg3", "pMaxLux"))),
        var("pRank", S("ifElse", C("condition", "pIsCast"), P("thenValue", -1), C("elseValue", "pRaw"))),
        var("rankDict", obj_set_cached("rankDict", C("fieldName", "p"), "pRank")),
        var("pLine", fmt("resultLine", C("a", "pName"), C("b", "pStatus"), C("c", "pMoney"),
                         X("d", S("ifElse", C("condition", "pIsCast"), C("thenValue", "castTag"), C("elseValue", "emptyTag"))))),
        var("resultsText", S("formatString", P("format", "($1)($2)"), C("arg1", "resultsText"), C("arg2", "pLine"))),
    ]),
], repeat=REPEAT_PLAYERS)

best_rank = group("Best rank", [
    act("emptyAction", svc=[
        var("maxRank", S("maxValue", X("list", S("getObjectValues", C("obj", "rankDict"))))),
        var("seasonWinners", []),
    ]),
])

pick_winners = group("Pick season winners", [
    act("emptyAction", svc=[
        P_AT_INDEX,
        var("pRank", obj_get("rankDict", C("value", "p"), -1)),
        var("seasonWinners", S("ifElse",
                               X("condition", AND(X("arg1", S("greaterThanOrEqual", C("arg1", "maxRank"), P("arg2", 0))),
                                                  X("arg2", eq(C("arg1", "pRank"), C("arg2", "maxRank"))))),
                               X("thenValue", S("append", C("list", "seasonWinners"), C("element", "p"))),
                               C("elseValue", "seasonWinners"))),
    ]),
], repeat=REPEAT_PLAYERS)

no_winners = eq(X("arg1", S("listLength", C("list", "seasonWinners"))), P("arg2", 0))

# the board becomes one inspectable pile per player: the status cards they won (Ankit 2026-10-05)
show_piles = group("Show the piles", [
    act("emptyAction", svc=[P_AT_INDEX, P_BID_DECK]),
    act("recallCards", cached_={"deck": "pBidDeck", "type": "statusTypes"}, computed={"targets": one_list(C("arg1", "p"))}),
], repeat=REPEAT_PLAYERS)

end_board = group("End board", [
    act("emptyAction", svc=[var("endDims", S("createList", P("arg1", 1), C("arg2", "numPlayers")))]),
    act("createGenericCardWidget",
        preset={"ratio": "0.77", "cardback": "cardback", "backgroundImage": WOOD},
        cached_={"decks": "seatDecks", "dimensions": "endDims"}),
    # the secret is out: everyone's money, so the poorest can be cast out
    act("showScore", preset={"secondScore": True, "order": "highest"},
        cached_={"from": "players", "to": "players", "format": "secondScoreFormat"}),
])

announce = group("Results", [
    act("animateBox", skip=no_winners, preset={"animation": "winner", **sound("clap")},
        cached_={"userIds": "seasonWinners", "playList.0": "players"}),
    act("createNotification",
        preset={"duration": 15},
        cached_={"to": "players", "text": "resultsText", "image": "bannerImg"},
        computed={
            "header": S("ifElse", X("condition", no_winners), C("thenValue", "seasonNoWinHeader"),
                        X("elseValue", fmt("seasonWinHeader",
                                           X("a", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "seasonWinners")))))))),
        }),
])

# one game (Ankit 2026-10-05: not round by round): it is over once the results are in
cleanup = group("Game over", [
    act("emptyAction", svc=[var("playAgain", False)]),
], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    setup_board,
    round_start,
    deal_wallets,
    label_seats,
    round_notice,
    auction_loop,
    tally,
    min_money,
    find_cast,
    all_cast,
    rank_players,
    best_rank,
    pick_winners,
    show_piles,
    end_board,
    announce,
    cleanup,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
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
    act("showScore", preset={"secondScore": True, "order": "highest"}, cached_={"format": "secondScoreFormat"},
        computed={"from": one_list(C("arg1", "newPlayer")), "to": one_list(C("arg1", "newPlayer"))}),
    act("showHand", preset={"to": "spectators"}, cached_={"from": "players"}),
    LAYOUT,
]

player_to_spectator = [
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
    act("showScore", preset={"secondScore": True, "order": "highest"},
        cached_={"from": "players", "to": "players", "format": "secondScoreFormat"}),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": S(
            "formatString", C("format", "winnerHeaderFmt"), C("arg1", "winner"),
            X("arg2", S("ifElse",
                        X("condition", eq(X("arg1", S("listLength", C("list", "seasonWinners"))), P("arg2", 1))),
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
        # the winner is NOT simply the top status: the poorest player is cast out first
        "winners": S("getPlayerNamesByIds", C("ids", "seasonWinners")),
    },
    "winnersInfo": {"userIds": cached("seasonWinners")},
    "postGameActions": post_game,
}

# Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
