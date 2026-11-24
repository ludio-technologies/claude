#!/usr/bin/env python3
"""Build game_jsons/lions_share.json — The Lion's Share (licensed, Robert Fisk /
Doghalla Games).

Skeleton: the wave-1 Expired build (scripts/expired/gen_expired.py) — tutorial
mixVote (shark/enigma form), host snippet, welcome notification, the play-again
host vote + postGame winner notification from emeralds (hoisted the willpower
way) and the spectator transitions. Simultaneous pick = smart-parallel playCards
to face-down videobox decks (Cops & Robbers / Not My Problem precedent).

Every player-facing string, the Thief's Dilemma payout tables and every rule
constant live in gameInitOptions.strings.Default so the designer's real board
values can replace the placeholders without touching the logic.

  python3 scripts/lions_share/gen_lions_share.py
  python3 documentation/validate_game_json.py game_jsons/lions_share.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "lions_share_images.json")))
OUT = os.path.join(REPO, "game_jsons", "lions_share.json")

# ── rule constants (placeholders until the designer's board arrives) ────────
ROUNDS_TOTAL = 5
MAX_MONEY = 24
SHARE_TABLE = {"1": 1, "2": 1, "3": 2, "4": 2, "5": 3, "6": 3, "7": 4}
STEAL_TABLE = {"1": 3, "2": 3, "3": 5, "4": 5, "5": 7, "6": 7, "7": 9}
HAND_SIZE = 6
NUM_COLOURS = 8
NUM_POOL = 6            # face-down "Vault" tokens
NUM_SLOTS = 4           # face-up "Display" tokens

PICK_SECONDS = 45
ORIENT_SECONDS = 20
CLICK_SECONDS = 25
DILEMMA_SECONDS = 25
LAYOUT_PERCENT = 45

COLOURS = [("gold", "Gold"), ("ruby", "Ruby"), ("emerald", "Emerald"), ("sapphire", "Sapphire"),
           ("amber", "Amber"), ("violet", "Violet"), ("coral", "Coral"), ("slate", "Slate")]
POOL_DECKS = [f"pool_{i}" for i in range(1, NUM_POOL + 1)]
SLOT_DECKS = [f"slot_{i}" for i in range(1, NUM_SLOTS + 1)]
HIST_DECKS = [f"hist_{n}" for n in range(1, 7)]
HAND_SRC = [f"hand_src_{k}" for k in range(NUM_COLOURS)]
WIDGET_DECKS = POOL_DECKS + SLOT_DECKS + ["seven", "den"] + HIST_DECKS
GREEN_NAMES = [f"tok_{v}" for v in (1, 3, 5, 7, 9)]
PURPLE_NAMES = [f"tok_{v}" for v in (2, 4, 6, 8, 10)]
NO_ANSWER = 9999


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


def NOT(sel_or_param):
    return S("logicalNOT", sel_or_param)


def AND(*params):
    return S("logicalAND", *params)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def videobox_of(player_param):
    return S("formatString", P("format", "videobox_($1)"), player_param)


def obj_get(obj, key_param, default=0):
    if isinstance(default, dict) and "name" in default:
        return S("getCachedObjectValue", P("objectName", obj), key_param, default)
    return S("getCachedObjectValue", P("objectName", obj), key_param, P("defaultValue", default))


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def deck_len(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


def deck_empty(deck_name):
    return eq(X("arg1", deck_len(P("deck", deck_name))), P("arg2", 0))


def list_len(list_param):
    return S("listLength", list_param)


def len_is(list_var, n):
    return eq(X("arg1", list_len(C("list", list_var))), P("arg2", n))


def len_lt(list_var, n):
    return lt(X("arg1", list_len(C("list", list_var))), P("arg2", n))


def one_list(param):
    return S("createList", param)


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def player_at(index_param):
    return sel_at(C("list", "players"), index_param)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def connected_duration(player_param, seconds):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), player_param)),
             P("thenValue", seconds), P("elseValue", 1))


def top_card_name(deck_param):
    return S("getObjectField", X("obj", sel_at(X("list", S("getDeckCards", deck_param)), P("index", 0))),
             P("field", "name"))


def top_card_field(deck_param, field):
    return S("getObjectField", X("obj", sel_at(X("list", S("getDeckCards", deck_param)), P("index", 0))),
             P("field", field))


def tok_image(value_param):
    return S("formatString", P("format", "tok_($1)"), value_param)


REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
PARALLEL_PLAYERS = {"type": "smart", "qnt": cached("numPlayers")}


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    # ── rule constants + payout tables (placeholders: replace with the designer's board) ──
    "shareTable": SHARE_TABLE,
    "stealTable": STEAL_TABLE,
    "maxMoney": MAX_MONEY,
    "roundsTotal": ROUNDS_TOTAL,
    "handSize": HAND_SIZE,
    "actionDesc": {
        "1": "peek at 1 face-down token, then take 1 face-down token",
        "2": "peek at 2 face-down tokens, then take 1 face-down token",
        "3": "peek at 3 face-down tokens, then take 1 face-down token",
        "4": "no action here - the card flips to a 7 and joins the 7 Dilemma",
        "5": "take a token from the Display and refill it from the Vault (revealed)",
        "6": "reveal every face-down token and take two of them",
    },
    "colourNames": [c[1] for c in COLOURS],
    "colourRoles": [c[0] for c in COLOURS],
    "vaultNames": {f"pool_{i}": f"Vault {i}" for i in range(1, NUM_POOL + 1)},
    "displayNames": {f"slot_{i}": f"Display {i}" for i in range(1, NUM_SLOTS + 1)},
    # ── images ──
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "boardBgImg": "felt",
    # ── kit copy ──
    "welcomeHeader": "Welcome to The Lion's Share!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: The Lion's Share",
    "tut1Text": "You are hyenas raiding the Lion Boss's hoard. Everyone holds Heist cards numbered <b>1 to 6</b>. Each round you secretly play one card, then the table counts up from 1 to 7: when your number is called, you reveal and take that action. The game lasts <b>($1) rounds</b>; the most money wins.",
    "tut2Header": "The money tokens",
    "tut2Text": "Ten money tokens worth <b>1 to 10</b>: odd values are green, even values are purple. Each round four sit face-up in the <b>Display</b> and six lie face-down in the <b>Vault</b> (green and purple positions are known, values are not). Tokens you take stay hidden by your camera until the round ends.",
    "tut3Header": "Card actions 1 to 6",
    "tut3Text": "<b>1, 2, 3</b>: peek at that many Vault tokens, then take one face-down token (any of them). <b>4</b>: your card flips to a 7 and joins the 7 Dilemma. <b>5</b>: take a token from the Display, then move a face-down token into its place - revealed. <b>6</b>: reveal every face-down token and take two.",
    "tut4Header": "The Thief's Dilemma",
    "tut4Text": "If two or more players reveal the <b>same number</b>, nobody gets the action. Instead each of them secretly chooses SHARE or STEAL. All share: everyone gets the share payout. Exactly one thief: only the thief is paid, the steal payout. Two or more thieves: thieves get nothing and any sharers still get the share payout.",
    "tut5Header": "Playing a 7",
    "tut5Text": "Any card can be played as a <b>7</b> instead of its number. A 7 has no action: it is a voluntary Thief's Dilemma for the 7 payouts, with everyone else who played a 7. Alone at 7? You simply choose share or steal. Share pays ($1) and a lone steal pays ($2) per number 1-7.",
    "tut6Header": "Five rounds, and the Lion Boss",
    "tut6Text": "Played cards go to the board (everyone can see which numbers you have used), so your hand shrinks every round. Money is capped at <b>($1)</b>: go over and the Lion Boss notices - you drop to one below the poorest player. After ($2) rounds the richest hyena wins; ties are settled with one last share-or-steal.",
    # ── game / round copy ──
    "gameStartHeader": "Game ($1) begins",
    "gameStartText": "Everyone holds Heist cards 1 to 6 - your colour is shown by your camera. ($2) rounds, most money wins. Do not go over ($3)!",
    "roundHeader": "Round ($1) of ($2)",
    "roundText": "Pick a Heist card and play it face-down. When everyone has picked, the count-up starts.",
    "pickPrompt": "Play one Heist card face-down. You will choose its number or a 7 next.",
    "orientTitle": "Your Heist card",
    "orientQuestion": "You played a ($1). Use it as a ($1), or flip it to a 7 (no action, just the 7 Dilemma)?",
    "orientTargets": ["Play as printed", "Play as a 7"],
    "orientOptions": {"Play as printed": opt(LIKE, "green"), "Play as a 7": opt(LIKE, "blue")},
    "countHeader": "Counting ($1)... ($2)!",
    "countSingleText": "<b>($1)</b> takes action ($2): ($3).",
    "countDilemmaText": "<b>Thief's Dilemma at ($1)!</b> ($2) must each secretly choose to SHARE or STEAL.",
    "countLoneSevenText": "<b>($1)</b> is alone at 7 and simply chooses share or steal.",
    "peekQuestion": "($1), click a Vault token to peek at it (($2) peek(s) left).",
    "peekHeader": "($1): it's the ($2)",
    "peekText": "Only you saw this. Face-down tokens still in the Vault: ($1).",
    "takeQuestion": "($1), click the face-down token you want to take.",
    "tookHeader": "You took the ($1)",
    "tookText": "It stays face-down by your camera until the round ends. Your tokens this round: ($1).",
    "takeTwoQuestion": "($1), every token is face-up now: click a token to take (($2) of 2).",
    "displayQuestion": "($1), click the Display token you want to take.",
    "refillQuestion": "($1), click a face-down token to move into the empty Display slot (it will be revealed).",
    "tookDisplayHeader": "($1) took the ($2) from the Display",
    "tookDisplayText": "Now a face-down token moves into the empty slot and is revealed.",
    "tookDisplayNoRefillText": "The Vault is empty, so the Display slot stays empty.",
    "refillHeader": "($1) moved the ($2) into the Display",
    "refillText": "It is face-up now - everyone knows what it is worth.",
    "revealAllHeader": "($1) revealed the Vault!",
    "revealAllText": "Every face-down token is now face-up. ($1) must take two of them.",
    "revealAllNoneText": "Fewer than two face-down tokens were left, so ($1) takes none.",
    "tookPublicHeader": "($1) took the ($2)",
    "tookPublicText": "Everyone saw it - it counts at the end of the round.",
    "flipSevenHeader": "($1) played a 4 and flips to 7",
    "flipSevenText": "No rearranging in this version: a lone 4 simply joins the 7 Thief's Dilemma.",
    "dilemmaTitle": "Thief's Dilemma at ($1)",
    "dilemmaQuestion": "($1) Dilemma with ($4). SHARE: ($2) each if nobody steals. Lone STEAL: ($3) to the thief. 2+ thieves get nothing; sharers still get ($2).",
    "shareStealTargets": ["SHARE", "STEAL"],
    "shareStealOptions": {"SHARE": opt(LIKE, "green"), "STEAL": opt(DISLIKE, "red")},
    "dilemmaResultHeader": "Dilemma at ($1): ($2)",
    "dilemmaAllShare": "everyone shared, +($1) each",
    "dilemmaOneSteal": "($1) stole ($2)!",
    "dilemmaManySteal": "too many thieves - ($1) get nothing",
    "dilemmaLine": "<b>($1)</b>: ($2)($3)<br/>",
    "shareWord": "SHARE",
    "stealWord": "STEAL",
    "gainTag": " (+($1))",
    "emptyTag": "",
    "roundEndHeader": "Round ($1): the loot is revealed",
    "lootLine": "<b>($1)</b>: ($2) = <b>($3)</b> money<br/>",
    "noLootText": "nothing",
    "bustHeader": "The Lion Boss noticed ($1)!",
    "bustText": "More than ($1) money is too much. Their marker leaves the board and comes back at <b>($2)</b>.",
    "tieTitle": "Tie-break Thief's Dilemma",
    "tieQuestion": "Tied for richest with ($1). All share: shared win. One thief: thief wins. Thieves + a sharer: sharer wins. All steal: next richest wins.",
    "tieHeader": "Tie-break: ($1)",
    "tieAllShare": "everyone shared - the win is shared",
    "tieOneSteal": "($1) stole the win",
    "tieSharerWins": "the thieves cancelled out - ($1) win(s)",
    "tieAllSteal": "everyone stole - the next richest player takes it",
    "denLabel": "Lion Boss",
    "sevenLabel": "The 7",
    "histLabelFmt": "Heist ($1)",
    "clipTitle": "The Lion's Share",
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
    "felt": {"url": IMG["felt"]},
    "heist_back": {"url": IMG["heist_back"]},
    "back_green": {"url": IMG["back_green"]},
    "back_purple": {"url": IMG["back_purple"]},
    "back_dark": {"url": IMG["back_dark"]},
    "empty_vault": {"url": IMG["empty_vault"]},
    "empty_display": {"url": IMG["empty_display"]},
    "den": {"url": IMG["den"]},
    "seven": {"url": IMG["seven"]},
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}
for v in range(1, 11):
    images[f"tok_{v}"] = {"url": IMG[f"tok_{v}"]}
for n in range(1, 7):
    images[f"hist_empty_{n}"] = {"url": IMG[f"hist_empty_{n}"]}
# a few heist faces for the tutorial
for k, n in ((1, 3), (3, 6), (0, 1)):
    images[f"heist_{k}_{n}"] = {"url": IMG[f"heist_{k}_{n}"]}

roles = [
    {
        "roleInfo": {
            "id": "player", "name": "Player",
            "description": "Pick a Heist card each round; avoid collisions or win the Thief's Dilemma.",
            "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
            "team": "all", "prefix": "a ",
        },
        "isDefaultRole": True,
        "isRequired": True,
    }
] + [
    {"roleInfo": {"id": key, "name": label, "description": f"Plays the {label} Heist cards.",
                  "avatar": IMG[f"swatch_{k}"], "team": "all"},
     "isRequired": False}
    for k, (key, label) in enumerate(COLOURS)
]

game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 2,
    "maxPlayers": NUM_COLOURS,
    "preferredPlayersQnt": [4, 5, 6],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 25,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Every hyena raids the same hoard.",
                "color": "#ecbe48", "roles": ["player"] + [c[0] for c in COLOURS]}
    },
    "roles": roles,
    "rolesPreset": {},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/lions_share/winner.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "take": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "money": "https://res.cloudinary.com/liars-club/video/upload/audio/treasure.mp3",
            "share": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "steal": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "boss": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/gong.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#fff2d6",
    "textColor": "#20180f",
    "borderColor": "#b0801e",
    "increaseHandHeight": True,
    "cardHandBackgroundImage": IMG["felt"],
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
    var("gameNum", 1),
    var("newGame", True),
    var("gameDone", False),
    var("playAgain", True),
    var("reset", False),
    var("widgetDecks", WIDGET_DECKS),
    var("poolDecks", POOL_DECKS),
    var("slotDecks", SLOT_DECKS),
    var("greenNames", GREEN_NAMES),
    var("purpleNames", PURPLE_NAMES),
    var("colourOf", {}),
    var("freeColours", []),
    var("nextColour", 0),
    var("videoboxByIdx", {}),
    var("poolAvail", []),
    var("slotAvail", []),
    var("peekAvail", []),
    var("poolRevealed", False),
    var("pickNum", {}),
    var("pickName", {}),
    var("playedAs", {}),
    var("pickNumOf", {}),
    var("pickNameOf", {}),
    var("playedAsOf", {}),
    var("byNum", {}),
    var("loot", {}),
    var("lootText", {}),
    var("lootN", {}),
    var("revealed", []),
    var("nPlayers", []),
    var("toReveal", []),
    var("dilemmaChoice", {}),
    var("stealers", []),
    var("sharers", []),
    var("dilemmaLines", ""),
    var("bust", []),
    var("resultsText", ""),
    var("candidates", []),
    var("tied", []),
    var("finalWinners", []),
    var("tieDone", False),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": S("formatString", C("format", "welcomeText"),
                        X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma/emeralds
# reference (via shark/expired); the "Everybody!" comparison stays literal.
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
                     preset={"facedown": True, "counter": True, "cardback": "back_dark"},
                     cached_={"players": "players"})
SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})


def custom_deck(name, **preset):
    p = {"name": name, "public": True}
    p.update(preset)
    return act("createCustomDeck", preset=p)


deck_creation = [
    act("createDeck", preset={"name": "lions_share_cards", "set": "heist", "customName": "heist_pile"}),
    act("createDeck", preset={"name": "lions_share_cards", "set": "tokens", "customName": "token_all"}),
    custom_deck("token_green", facedown=True, cardback="back_green"),
    custom_deck("token_purple", facedown=True, cardback="back_purple"),
]
deck_creation += [custom_deck(d, facedown=True, cardback="heist_back") for d in HAND_SRC]
for i, d in enumerate(POOL_DECKS):
    deck_creation.append(custom_deck(d, facedown=True, cardback="back_green" if i % 2 == 0 else "back_purple",
                                     emptyImage="empty_vault", enlargeOnHover=True))
for d in SLOT_DECKS:
    deck_creation.append(custom_deck(d, emptyImage="empty_display", enlargeOnHover=True))
deck_creation.append(act("createCustomDeck", preset={"name": "seven", "public": True, "emptyImage": "seven"},
                         cached_={"label": "sevenLabel"}))
deck_creation.append(act("createCustomDeck", preset={"name": "den", "public": True, "emptyImage": "den"},
                         cached_={"label": "denLabel"}))
for n in range(1, 7):
    deck_creation.append(act("createCustomDeck",
                             preset={"name": f"hist_{n}", "public": True, "counter": True, "inspectDeck": True,
                                     "enlargeOnHover": True, "emptyImage": f"hist_empty_{n}"},
                             computed={"label": fmt("histLabelFmt", P("arg1", n))}))

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    VIDEOBOX_DECKS,
] + deck_creation + [
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    SHOW_SCORE,
]

# ── gameLoop: tutorial + board ──────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
SKIP_NOT_NEW_GAME = [NOT(C("arg", "newGame"))]


def tut(header, text, image=None, images_=None, duration=15, text_sel=None):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images_:
        preset["images"] = images_
    cached_ = {"to": "learners", "header": header}
    computed = {}
    if text_sel is not None:
        computed["text"] = text_sel
    else:
        cached_["text"] = text
    return act("createNotification", preset=preset, cached_=cached_, computed=computed or None)


payout_row = lambda table: S("listToString", X("list", S("getObjectValues", C("obj", table))), P("delimiter", "/"))

tutorial_group = group("Tutorial", [
    tut("tut1Header", None, image="banner",
        text_sel=fmt("tut1Text", C("arg1", "roundsTotal"))),
    tut("tut2Header", "tut2Text", images_=["tok_3", "tok_8"]),
    tut("tut3Header", "tut3Text", images_=["heist_1_3", "heist_3_6"]),
    tut("tut4Header", "tut4Text", image="den"),
    tut("tut5Header", None, image="seven",
        text_sel=fmt("tut5Text", X("arg1", payout_row("shareTable")), X("arg2", payout_row("stealTable")))),
    tut("tut6Header", None, image="winner", duration=12,
        text_sel=fmt("tut6Text", C("arg1", "maxMoney"), C("arg2", "roundsTotal"))),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

setup_board = group("Setup board", [
    LAYOUT,
    act("createGenericCardWidget",
        preset={"ratio": "0.77", "dimensions": [3, 6], "cardback": "back_dark"},
        cached_={"decks": "widgetDecks", "backgroundImage": "boardBgImg"}),
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)

# ── new game: gather every Heist card, sort by colour, deal ─────────────────
gather_actions = [
    act("recallCards", preset={"deck": "heist_pile"}, cached_={"targets": "players"},
        skip=[eq(C("arg1", "gameLoopIndex"), P("arg2", 0))]),
]
for d in HIST_DECKS + HAND_SRC:
    gather_actions.append(act("moveCards", preset={"type": "deck", "from": d, "to": "heist_pile", "facedown": True},
                              skip=[deck_empty(d)]))
new_game_gather = group("New game: gather cards", gather_actions, skip=SKIP_NOT_NEW_GAME)

colour_card_names = S("createList", *[
    X(f"arg{n}", S("formatString", P("format", f"c($1)_{n}"), C("arg1", "repeatIndex"))) for n in range(1, 7)
])
new_game_sort = group("New game: sort colours", [
    act("moveCards", preset={"type": "deck", "from": "heist_pile", "facedown": True},
        computed={"to": S("formatString", P("format", "hand_src_($1)"), C("arg1", "repeatIndex")),
                  "cardNames": colour_card_names}),
], skip=SKIP_NOT_NEW_GAME, repeat={"qnt": NUM_COLOURS})

new_game_deal = group("New game: assign colours and deal", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("colourOf", obj_set("colourOf", C("fieldName", "p"), C("value", "repeatIndex"))),
        var("pRole", sel_at(C("list", "colourRoles"), C("index", "repeatIndex"))),
        var("pSrc", S("formatString", P("format", "hand_src_($1)"), C("arg1", "repeatIndex"))),
    ]),
    act("showFakeRole", cached_={"from": "pList", "to": "players", "roleId": "pRole"}),
    act("dealDeck", preset={"sortBy": "weight", "order": "asc"},
        cached_={"deck": "pSrc", "targets": "pList", "qnt": "handSize"}),
], skip=SKIP_NOT_NEW_GAME, repeat=REPEAT_PLAYERS)

new_game_start = group("New game: start", [
    act("showAllPlayersHands"),
    act("emptyAction", svc=[
        var("newGame", False),
        var("gameDone", False),
        var("round", 1),
        var("freeColours", []),
        var("nextColour", cached("numPlayers")),
    ]),
    act("createNotification", preset={"duration": 6}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameStartHeader", C("arg1", "gameNum")),
            "text": fmt("gameStartText", C("arg1", "gameNum"), C("arg2", "roundsTotal"), C("arg3", "maxMoney")),
        }),
], skip=SKIP_NOT_NEW_GAME)

# ── round start ─────────────────────────────────────────────────────────────
round_prep = group("Round prep: index players", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("videoboxByIdx", obj_set("videoboxByIdx", C("fieldName", "repeatIndex"),
                                     X("value", videobox_of(C("arg1", "p"))))),
    ]),
], repeat=REPEAT_PLAYERS)


def place_token(src, dst, facedown):
    preset = {"type": "deck", "from": src, "to": dst, "qnt": 1}
    if facedown:
        preset["facedown"] = True
    return [
        act("emptyAction", svc=[var("topName", top_card_name(P("deck", src)))]),
        act("moveCards", preset=preset, computed={"cardNames": one_list(C("arg1", "topName"))}),
    ]


token_actions = [
    act("moveCards", preset={"type": "deck", "from": "token_all", "to": "token_green", "facedown": True},
        cached_={"cardNames": "greenNames"}),
    act("moveCards", preset={"type": "deck", "from": "token_all", "to": "token_purple", "facedown": True},
        cached_={"cardNames": "purpleNames"}),
    act("shuffleDeck", preset={"deck": "token_green"}),
    act("shuffleDeck", preset={"deck": "token_purple"}),
]
for i, d in enumerate(SLOT_DECKS):
    token_actions += place_token("token_green" if i % 2 == 0 else "token_purple", d, facedown=False)
for i, d in enumerate(POOL_DECKS):
    token_actions += place_token("token_green" if i % 2 == 0 else "token_purple", d, facedown=True)
token_actions += [
    act("emptyAction", svc=[
        var("poolAvail", cached("poolDecks")),
        var("slotAvail", cached("slotDecks")),
        var("peekAvail", []),
        var("poolRevealed", False),
        var("pickNum", {}),
        var("pickName", {}),
        var("playedAs", {}),
        var("pickNumOf", {}),
        var("pickNameOf", {}),
        var("playedAsOf", {}),
        var("byNum", {}),
        var("loot", {}),
        var("lootText", {}),
        var("lootN", {}),
        var("revealed", []),
        var("bust", []),
        var("resultsText", ""),
        var("lowestNonBust", NO_ANSWER),
        var("peekQnt", 0),
        var("canRefill", False),
        var("canTakeTwo", False),
        var("takenSlot", SLOT_DECKS[0]),
        var("nCount", 0),
        var("revealCount", 0),
        var("isSingle", False),
        var("isDilemma", False),
    ]),
    act("createNotification", preset={"duration": 4}, cached_={"to": "players", "image": "bannerImg", "text": "roundText"},
        computed={"header": fmt("roundHeader", C("arg1", "round"), C("arg2", "roundsTotal"))}),
]
round_start = group("Round start: lay out tokens", token_actions)

# ── pick phase (simultaneous, face-down) ────────────────────────────────────
pick = group("Pick: play a Heist card face-down", [
    act("playCards",
        preset={"oneClick": True, "facedown": True, "playable": "availableCards"},
        cached_={"notification": "pickPrompt"},
        computed={
            "actor": player_at(C("index", "spaIndex")),
            "target": obj_get("videoboxByIdx", C("value", "spaIndex"), ""),
            "duration": connected_duration(X("element", player_at(C("index", "spaIndex"))), PICK_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("pickNum", obj_set("pickNum", C("fieldName", "spaIndex"),
                                   X("value", S("getCardField", C("cardId", "lastActionResult.cards.0"), P("field", "num"))))),
            var("pickName", obj_set("pickName", C("fieldName", "spaIndex"),
                                    X("value", S("getCardField", C("cardId", "lastActionResult.cards.0"), P("field", "name"))))),
        ]),
], parallel=PARALLEL_PLAYERS)

orient_hide = group("Orientation: hide board", [act("removeWidget", preset={"id": "GenericCardWidget"})])

orient = group("Orientation: printed number or 7", [
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                "showResultDuration": 0, "showResultDelay": 0, "oneClick": True, "private": True,
                "allowRevoting": True},
        cached_={"title": "orientTitle", "targets": "orientTargets", "pollVoteTargetsOptions": "orientOptions"},
        computed={
            "actors": one_list(X("arg1", player_at(C("index", "spaIndex")))),
            "question": fmt("orientQuestion", X("arg1", obj_get("pickNum", C("value", "spaIndex"), 1))),
            "duration": connected_duration(X("element", player_at(C("index", "spaIndex"))), ORIENT_SECONDS),
        },
        svc=[
            var("playedAs", obj_set("playedAs", C("fieldName", "spaIndex"), X("value", S(
                "ifElse",
                X("condition", S("contains", C("list", "lastActionResult.voteResult"), C("element", "orientTargets.1"))),
                P("thenValue", 7),
                X("elseValue", obj_get("pickNum", C("value", "spaIndex"), 1)),
            )))),
        ]),
], parallel=PARALLEL_PLAYERS)

orient_show = group("Orientation: show board", [act("restoreWidget", preset={"id": "GenericCardWidget"})])

group_by_number = group("Group picks by number", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pn", obj_get("pickNum", C("value", "repeatIndex"), 1)),
        var("pname", obj_get("pickName", C("value", "repeatIndex"), "")),
        var("pm", obj_get("playedAs", C("value", "repeatIndex"), C("defaultValue", "pn"))),
        var("pickNumOf", obj_set("pickNumOf", C("fieldName", "p"), C("value", "pn"))),
        var("pickNameOf", obj_set("pickNameOf", C("fieldName", "p"), C("value", "pname"))),
        var("playedAsOf", obj_set("playedAsOf", C("fieldName", "p"), C("value", "pm"))),
        var("byNum", obj_set("byNum", C("fieldName", "pm"),
                             X("value", S("append", X("list", obj_get("byNum", C("value", "pm"), [])),
                                          C("element", "p"))))),
    ]),
], repeat=REPEAT_PLAYERS)


# ── count-up 1..7 (unrolled) ────────────────────────────────────────────────
SKIP_NOT_SINGLE = NOT(C("arg", "isSingle"))
SKIP_NOT_DILEMMA = NOT(C("arg", "isDilemma"))
SKIP_NO_PLAYERS = eq(C("arg1", "nCount"), P("arg2", 0))
SKIP_NO_REVEAL = eq(C("arg1", "revealCount"), P("arg2", 0))
POOL_EMPTY = len_is("poolAvail", 0)
SLOT_EMPTY = len_is("slotAvail", 0)


def actor_click(question_sel, decks_var):
    """selectCentralWidgetDeck for the current actor over a cached deck list."""
    return act("selectCentralWidgetDeck",
               preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
               cached_={"decks": decks_var, "actors": "actorList", "playList.1": "actorList"},
               computed={
                   "question": question_sel,
                   "defaultSelect": S("randomElement", C("list", decks_var)),
                   "duration": connected_duration(C("element", "actor"), CLICK_SECONDS),
               },
               svc=[
                   var("clickDeck", obj_get("lastActionResult", C("value", "actor"), C("defaultValue", decks_var + ".0"))),
                   var("clickName", top_card_name(C("deck", "clickDeck"))),
                   var("clickValue", top_card_field(C("deck", "clickDeck"), "value")),
               ])


def take_clicked_token(private=True):
    """Move the clicked token into the actor's videobox and book it as loot."""
    acts = [
        act("moveCards", preset={"type": "deck", "qnt": 1, "facedown": True},
            cached_={"from": "clickDeck", "to": "actorBox"},
            computed={"cardNames": one_list(C("arg1", "clickName"))},
            svc=[
                var("poolAvail", S("listsSubtract", C("list1", "poolAvail"), X("list2", one_list(C("arg1", "clickDeck"))))),
                var("oldLootN", obj_get("lootN", C("value", "actor"), 0)),
                var("oldLootText", obj_get("lootText", C("value", "actor"), "")),
                var("newLootText", S("formatString",
                                     X("format", S("ifElse", X("condition", eq(C("arg1", "oldLootN"), P("arg2", 0))),
                                                   P("thenValue", "($2)"), P("elseValue", "($1) + ($2)"))),
                                     C("arg1", "oldLootText"), C("arg2", "clickValue"))),
                var("loot", obj_set("loot", C("fieldName", "actor"),
                                    X("value", S("add", X("arg1", obj_get("loot", C("value", "actor"), 0)),
                                                 C("arg2", "clickValue"))))),
                var("lootN", obj_set("lootN", C("fieldName", "actor"), X("value", S("inc", C("arg", "oldLootN"))))),
                var("lootText", obj_set("lootText", C("fieldName", "actor"), C("value", "newLootText"))),
            ]),
        act("emptyAction", preset={"sounds.list": ["soundboard.take"], "sounds.waitForSoundEnd": False},
            cached_={"playList.0": "players"}),
    ]
    if private:
        acts.append(act("createNotification", preset={"duration": 4},
                        cached_={"to": "actorList"},
                        computed={
                            "image": tok_image(C("arg1", "clickValue")),
                            "header": fmt("tookHeader", C("arg1", "clickValue")),
                            "text": fmt("tookText", C("arg1", "newLootText")),
                        }))
    else:
        acts.append(act("createNotification", preset={"duration": 3},
                        cached_={"to": "players", "text": "tookPublicText"},
                        computed={
                            "image": tok_image(C("arg1", "clickValue")),
                            "header": fmt("tookPublicHeader", C("arg1", "actorName"), C("arg2", "clickValue")),
                        }))
    return acts


def count_groups(n):
    tag = f"[{n}]"
    is_dilemma = (gte(C("arg1", "nCount"), P("arg2", 1)) if n == 7
                  else gte(C("arg1", "nCount"), P("arg2", 2)))
    groups = []

    groups.append(group(f"{tag} Count", [
        act("emptyAction", svc=[
            var("nPlayers", obj_get("byNum", P("value", n), [])),
            var("nCount", list_len(C("list", "nPlayers"))),
            var("isSingle", eq(C("arg1", "nCount"), P("arg2", 1))),
            var("isDilemma", is_dilemma),
            var("toReveal", S("listsSubtract", C("list1", "nPlayers"), C("list2", "revealed"))),
            var("revealCount", list_len(C("list", "toReveal"))),
            var("actor", sel_at(X("list", S("append", C("list", "nPlayers"), C("element", "players.0"))), P("index", 0))),
            var("actorList", one_list(C("arg1", "actor"))),
            var("actorName", name_of(C("id", "actor"))),
            var("actorBox", videobox_of(C("arg1", "actor"))),
            var("namesText", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "nPlayers"))))),
        ]),
        act("highlightPlayers", preset={"color": "#ecbe48"}, cached_={"listOfPlayers": "nPlayers"},
            skip=SKIP_NO_PLAYERS),
    ]))

    groups.append(group(f"{tag} Reveal cards", [
        act("emptyAction", svc=[var("rp", sel_at(C("list", "toReveal"), C("index", "repeatIndex")))]),
        act("flipOverTopCard", computed={"deck": videobox_of(C("arg1", "rp"))}),
    ], skip=[SKIP_NO_REVEAL], repeat={"qnt": cached("revealCount")}))

    if n == 7:
        text_sel = S("ifElse", C("condition", "isSingle"),
                     X("thenValue", fmt("countLoneSevenText", C("arg1", "actorName"))),
                     X("elseValue", fmt("countDilemmaText", P("arg1", n), C("arg2", "namesText"))))
    else:
        text_sel = S("ifElse", C("condition", "isSingle"),
                     X("thenValue", fmt("countSingleText", C("arg1", "actorName"), P("arg2", n),
                                        X("arg3", obj_get("actionDesc", P("value", str(n)), "")))),
                     X("elseValue", fmt("countDilemmaText", P("arg1", n), C("arg2", "namesText"))))
    groups.append(group(f"{tag} Announce", [
        act("createNotification",
            preset={"duration": 4, "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
            cached_={"to": "players", "playList.0": "players", "image": "bannerImg"},
            computed={"header": fmt("countHeader", P("arg1", n), C("arg2", "namesText")), "text": text_sel},
            svc=[var("revealed", S("concat", C("list1", "revealed"), C("list2", "toReveal")))]),
    ], skip=[SKIP_NO_PLAYERS]))

    groups.append(group(f"{tag} Cards to history", [
        act("emptyAction", svc=[
            var("rp", sel_at(C("list", "toReveal"), C("index", "repeatIndex"))),
            var("rpHist", S("formatString", P("format", "hist_($1)"), X("arg1", obj_get("pickNumOf", C("value", "rp"), 1)))),
            var("rpNames", one_list(X("arg1", obj_get("pickNameOf", C("value", "rp"), "")))),
        ]),
        act("moveCards", preset={"type": "deck", "qnt": 1},
            cached_={"to": "rpHist", "cardNames": "rpNames"},
            computed={"from": videobox_of(C("arg1", "rp"))}),
    ], skip=[SKIP_NO_REVEAL], repeat={"qnt": cached("revealCount")}))

    # ── single-player action ──
    if n in (1, 2, 3):
        groups.append(group(f"{tag} Peek setup", [
            act("emptyAction", svc=[
                var("peekAvail", cached("poolAvail")),
                var("peekQnt", S("ifElse", C("condition", "poolRevealed"), P("thenValue", 0),
                                 X("elseValue", S("minValue", X("list", S("createList", P("arg1", n),
                                                                          X("arg2", list_len(C("list", "poolAvail"))))))))),
            ]),
        ], skip=[SKIP_NOT_SINGLE]))
        groups.append(group(f"{tag} Peek", [
            actor_click(fmt("peekQuestion", C("arg1", "actorName"),
                            X("arg2", S("subtract", C("arg1", "peekQnt"), C("arg2", "repeatIndex")))), "peekAvail"),
            act("emptyAction", svc=[
                var("peekAvail", S("listsSubtract", C("list1", "peekAvail"), X("list2", one_list(C("arg1", "clickDeck"))))),
            ]),
            act("createNotification", preset={"duration": 4},
                cached_={"to": "actorList"},
                computed={
                    "image": tok_image(C("arg1", "clickValue")),
                    "header": fmt("peekHeader", X("arg1", obj_get("vaultNames", C("value", "clickDeck"), "")),
                                  C("arg2", "clickValue")),
                    "text": fmt("peekText", X("arg1", list_len(C("list", "poolAvail")))),
                }),
        ], skip=[SKIP_NOT_SINGLE, eq(C("arg1", "peekQnt"), P("arg2", 0))], repeat={"qnt": cached("peekQnt")}))
        groups.append(group(f"{tag} Take a token", [
            actor_click(fmt("takeQuestion", C("arg1", "actorName")), "poolAvail"),
        ] + take_clicked_token(private=True), skip=[SKIP_NOT_SINGLE, POOL_EMPTY]))

    elif n == 4:
        groups.append(group(f"{tag} Flip to 7", [
            act("emptyAction", svc=[
                var("byNum", obj_set("byNum", P("fieldName", 7),
                                     X("value", S("append", X("list", obj_get("byNum", P("value", 7), [])),
                                                  C("element", "actor"))))),
                var("playedAsOf", obj_set("playedAsOf", C("fieldName", "actor"), P("value", 7))),
            ]),
            act("createNotification", preset={"duration": 4, "image": "seven"},
                cached_={"to": "players", "text": "flipSevenText"},
                computed={"header": fmt("flipSevenHeader", C("arg1", "actorName"))}),
        ], skip=[SKIP_NOT_SINGLE]))

    elif n == 5:
        groups.append(group(f"{tag} Take from the Display", [
            actor_click(fmt("displayQuestion", C("arg1", "actorName")), "slotAvail"),
            act("emptyAction", svc=[
                var("takenSlot", cached("clickDeck")),
                var("canRefill", gt(X("arg1", list_len(C("list", "poolAvail"))), P("arg2", 0))),
                var("slotAvail", S("ifElse", C("condition", "canRefill"), C("thenValue", "slotAvail"),
                                   X("elseValue", S("listsSubtract", C("list1", "slotAvail"),
                                                    X("list2", one_list(C("arg1", "clickDeck"))))))),
            ]),
        ] + take_clicked_token(private=False)[:2] + [
            act("createNotification", preset={"duration": 4},
                cached_={"to": "players"},
                computed={
                    "image": tok_image(C("arg1", "clickValue")),
                    "header": fmt("tookDisplayHeader", C("arg1", "actorName"), C("arg2", "clickValue")),
                    "text": S("ifElse", C("condition", "canRefill"), C("thenValue", "tookDisplayText"),
                              C("elseValue", "tookDisplayNoRefillText")),
                }),
        ], skip=[SKIP_NOT_SINGLE, SLOT_EMPTY]))
        groups.append(group(f"{tag} Refill the Display", [
            actor_click(fmt("refillQuestion", C("arg1", "actorName")), "poolAvail"),
            act("moveCards", preset={"type": "deck", "qnt": 1},
                cached_={"from": "clickDeck", "to": "takenSlot"},
                computed={"cardNames": one_list(C("arg1", "clickName"))},
                svc=[var("poolAvail", S("listsSubtract", C("list1", "poolAvail"),
                                        X("list2", one_list(C("arg1", "clickDeck")))))]),
            act("createNotification", preset={"duration": 4, "sounds.list": ["soundboard.take"],
                                              "sounds.waitForSoundEnd": False},
                cached_={"to": "players", "playList.0": "players", "text": "refillText"},
                computed={
                    "image": tok_image(C("arg1", "clickValue")),
                    "header": fmt("refillHeader", C("arg1", "actorName"), C("arg2", "clickValue")),
                }),
        ], skip=[SKIP_NOT_SINGLE, SLOT_EMPTY, NOT(C("arg", "canRefill"))]))

    elif n == 6:
        groups.append(group(f"{tag} Reveal the Vault", [
            act("flipOverTopCard", computed={"deck": sel_at(C("list", "poolAvail"), C("index", "repeatIndex"))}),
        ], skip=[SKIP_NOT_SINGLE, POOL_EMPTY], repeat={"qnt": list_len(C("list", "poolAvail"))}))
        groups.append(group(f"{tag} Vault revealed", [
            act("emptyAction", svc=[
                var("poolRevealed", True),
                var("canTakeTwo", gte(X("arg1", list_len(C("list", "poolAvail"))), P("arg2", 2))),
            ]),
            act("createNotification",
                preset={"duration": 4, "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
                cached_={"to": "players", "playList.0": "players", "image": "bannerImg"},
                computed={
                    "header": fmt("revealAllHeader", C("arg1", "actorName")),
                    "text": S("formatString",
                              X("format", S("ifElse", C("condition", "canTakeTwo"), C("thenValue", "revealAllText"),
                                            C("elseValue", "revealAllNoneText"))),
                              C("arg1", "actorName")),
                }),
        ], skip=[SKIP_NOT_SINGLE]))
        groups.append(group(f"{tag} Take two", [
            actor_click(fmt("takeTwoQuestion", C("arg1", "actorName"), X("arg2", S("inc", C("arg", "repeatIndex")))),
                        "poolAvail"),
        ] + take_clicked_token(private=False), skip=[SKIP_NOT_SINGLE, NOT(C("arg", "canTakeTwo"))], repeat={"qnt": 2}))

    # ── Thief's Dilemma ──
    groups.append(group(f"{tag} Dilemma: hide board", [
        act("removeWidget", preset={"id": "GenericCardWidget"}, svc=[
            var("dilemmaChoice", {}),
            var("stealers", []),
            var("sharers", []),
            var("dilemmaLines", ""),
            var("shareVal", obj_get("shareTable", P("value", str(n)), 0)),
            var("stealVal", obj_get("stealTable", P("value", str(n)), 0)),
        ]),
    ], skip=[SKIP_NOT_DILEMMA]))

    groups.append(group(f"{tag} Dilemma: share or steal", [
        act("createVote",
            preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                    "showResultDuration": 0, "showResultDelay": 0, "oneClick": True, "private": True,
                    "allowRevoting": True},
            cached_={"targets": "shareStealTargets", "pollVoteTargetsOptions": "shareStealOptions"},
            computed={
                "actors": one_list(X("arg1", sel_at(C("list", "nPlayers"), C("index", "spaIndex")))),
                "title": fmt("dilemmaTitle", P("arg1", n)),
                "question": fmt("dilemmaQuestion", P("arg1", n), C("arg2", "shareVal"), C("arg3", "stealVal"),
                                C("arg4", "namesText")),
                "duration": connected_duration(X("element", sel_at(C("list", "nPlayers"), C("index", "spaIndex"))),
                                               DILEMMA_SECONDS),
            },
            svc=[
                var("dilemmaChoice", obj_set("dilemmaChoice", C("fieldName", "spaIndex"), X("value", S(
                    "ifElse",
                    X("condition", S("contains", C("list", "lastActionResult.voteResult"), C("element", "shareStealTargets.1"))),
                    P("thenValue", "steal"), P("elseValue", "share"))))),
            ]),
    ], skip=[SKIP_NOT_DILEMMA], parallel={"type": "smart", "qnt": cached("nCount")}))

    groups.append(group(f"{tag} Dilemma: collect choices", [
        act("emptyAction", svc=[
            var("dp", sel_at(C("list", "nPlayers"), C("index", "repeatIndex"))),
            var("dIsSteal", eq(X("arg1", obj_get("dilemmaChoice", C("value", "repeatIndex"), "share")), P("arg2", "steal"))),
            var("stealers", S("ifElse", C("condition", "dIsSteal"),
                              X("thenValue", S("append", C("list", "stealers"), C("element", "dp"))),
                              C("elseValue", "stealers"))),
            var("sharers", S("ifElse", C("condition", "dIsSteal"), C("thenValue", "sharers"),
                             X("elseValue", S("append", C("list", "sharers"), C("element", "dp"))))),
        ]),
    ], skip=[SKIP_NOT_DILEMMA], repeat={"qnt": cached("nCount")}))

    groups.append(group(f"{tag} Dilemma: payout", [
        act("restoreWidget", preset={"id": "GenericCardWidget"}, svc=[
            var("nSteal", list_len(C("list", "stealers"))),
            var("nShare", list_len(C("list", "sharers"))),
            var("allShare", eq(C("arg1", "nSteal"), P("arg2", 0))),
            var("oneSteal", eq(C("arg1", "nSteal"), P("arg2", 1))),
            var("sharersPaid", AND(X("arg1", NOT(C("arg", "oneSteal"))), X("arg2", gt(C("arg1", "nShare"), P("arg2", 0))))),
            var("stealerNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "stealers"))))),
            var("sharerGain", S("ifElse", C("condition", "sharersPaid"),
                                X("thenValue", fmt("gainTag", C("arg1", "shareVal"))), C("elseValue", "emptyTag"))),
            var("stealerGain", S("ifElse", C("condition", "oneSteal"),
                                 X("thenValue", fmt("gainTag", C("arg1", "stealVal"))), C("elseValue", "emptyTag"))),
        ]),
        act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "sharers"), C("arg2", "shareVal")])},
            skip=[NOT(C("arg", "sharersPaid"))]),
        act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "stealers"), C("arg2", "stealVal")])},
            skip=[NOT(C("arg", "oneSteal"))]),
    ], skip=[SKIP_NOT_DILEMMA]))

    groups.append(group(f"{tag} Dilemma: result lines", [
        act("emptyAction", svc=[
            var("dp", sel_at(C("list", "nPlayers"), C("index", "repeatIndex"))),
            var("dIsSteal", S("contains", C("list", "stealers"), C("element", "dp"))),
            var("dilemmaLines", S("formatString", P("format", "($1)($2)"), C("arg1", "dilemmaLines"),
                                  X("arg2", fmt("dilemmaLine",
                                                X("arg1", name_of(C("id", "dp"))),
                                                X("arg2", S("ifElse", C("condition", "dIsSteal"), C("thenValue", "stealWord"),
                                                            C("elseValue", "shareWord"))),
                                                X("arg3", S("ifElse", C("condition", "dIsSteal"), C("thenValue", "stealerGain"),
                                                            C("elseValue", "sharerGain"))))))),
        ]),
    ], skip=[SKIP_NOT_DILEMMA], repeat={"qnt": cached("nCount")}))

    groups.append(group(f"{tag} Dilemma: announce", [
        act("createNotification",
            preset={"duration": 7, "image": "seven" if n == 7 else "den", "sounds.waitForSoundEnd": False},
            cached_={"to": "players", "playList.0": "players", "text": "dilemmaLines"},
            computed={
                "sounds.list": S("ifElse", C("condition", "allShare"), P("thenValue", ["soundboard.share"]),
                                 P("elseValue", ["soundboard.steal"])),
                "header": fmt("dilemmaResultHeader", P("arg1", n), X("arg2", S(
                    "ifElse", C("condition", "allShare"),
                    X("thenValue", fmt("dilemmaAllShare", C("arg1", "shareVal"))),
                    X("elseValue", S("ifElse", C("condition", "oneSteal"),
                                     X("thenValue", fmt("dilemmaOneSteal", C("arg1", "stealerNames"), C("arg2", "stealVal"))),
                                     X("elseValue", fmt("dilemmaManySteal", C("arg1", "stealerNames")))))))),
            }),
    ], skip=[SKIP_NOT_DILEMMA]))

    groups.append(group(f"{tag} Done", [act("removeAllHighlights")], skip=[SKIP_NO_PLAYERS]))
    return groups


count_up = []
for n in range(1, 8):
    count_up += count_groups(n)

# ── round end ───────────────────────────────────────────────────────────────
loot_reveal = group("Round end: reveal loot", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pLoot", obj_get("loot", C("value", "p"), 0)),
        var("pLootN", obj_get("lootN", C("value", "p"), 0)),
        var("pLootText", S("ifElse", X("condition", eq(C("arg1", "pLootN"), P("arg2", 0))),
                           C("thenValue", "noLootText"), X("elseValue", obj_get("lootText", C("value", "p"), "")))),
        var("resultsText", S("formatString", P("format", "($1)($2)"), C("arg1", "resultsText"),
                             X("arg2", fmt("lootLine", X("arg1", name_of(C("id", "p"))), C("arg2", "pLootText"),
                                           C("arg3", "pLoot"))))),
    ]),
    act("flipOverTopCard", computed={"deck": videobox_of(C("arg1", "p"))},
        skip=[eq(C("arg1", "pLootN"), P("arg2", 0))]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [X("arg1", one_list(C("arg1", "p"))), C("arg2", "pLoot")])},
        skip=[eq(C("arg1", "pLoot"), P("arg2", 0))]),
], repeat=REPEAT_PLAYERS)

round_results = group("Round end: results", [
    act("createNotification",
        preset={"duration": 10, "sounds.list": ["soundboard.money"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "text": "resultsText", "image": "bannerImg"},
        computed={"header": fmt("roundEndHeader", C("arg1", "round"))}),
])

bust_scan = group("Lion Boss: scan", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pScore", S("getPlayerScore", C("playerId", "p"))),
        var("pBust", gt(C("arg1", "pScore"), C("arg2", "maxMoney"))),
        var("bust", S("ifElse", C("condition", "pBust"), X("thenValue", S("append", C("list", "bust"), C("element", "p"))),
                      C("elseValue", "bust"))),
        var("lowestNonBust", S("ifElse", C("condition", "pBust"), C("thenValue", "lowestNonBust"),
                               X("elseValue", S("minValue", X("list", S("createList", C("arg1", "lowestNonBust"),
                                                                        C("arg2", "pScore"))))))),
    ]),
], repeat=REPEAT_PLAYERS)

bust_apply = group("Lion Boss: punish", [
    act("emptyAction", svc=[
        var("bustTo", S("ifElse",
                        X("condition", S("logicalOR",
                                         X("arg1", gte(C("arg1", "round"), C("arg2", "roundsTotal"))),
                                         X("arg2", eq(C("arg1", "lowestNonBust"), P("arg2", NO_ANSWER))))),
                        P("thenValue", 0),
                        X("elseValue", S("maxValue", X("list", S("createList", P("arg1", 0),
                                                                 X("arg2", S("dec", C("arg", "lowestNonBust"))))))))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "bust"), C("arg2", "bustTo")])}),
    act("createNotification",
        preset={"duration": 7, "image": "den", "sounds.list": ["soundboard.boss"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": fmt("bustHeader", X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "bust")))))),
            "text": fmt("bustText", C("arg1", "maxMoney"), C("arg2", "bustTo")),
        }),
], skip=[len_is("bust", 0)])

return_loot = group("Round end: return loot", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pLootN", obj_get("lootN", C("value", "p"), 0)),
    ]),
    act("moveCards", preset={"type": "deck", "to": "token_all", "facedown": True},
        computed={"from": videobox_of(C("arg1", "p"))},
        skip=[eq(C("arg1", "pLootN"), P("arg2", 0))]),
], repeat=REPEAT_PLAYERS)

return_board = group("Round end: clear the board", [
    act("moveCards", preset={"type": "deck", "from": d, "to": "token_all", "facedown": True}, skip=[deck_empty(d)])
    for d in SLOT_DECKS + POOL_DECKS
] + [
    act("emptyAction", svc=[
        var("currentMinScore", S("getMinCurrentScore")),
        var("gameDone", gte(C("arg1", "round"), C("arg2", "roundsTotal"))),
        var("round", S("inc", C("arg", "round"))),
    ]),
])

# End-of-game host vote — emeralds.json, hoisted the way willpower.json does it.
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
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
], skip=[NOT(C("arg", "gameDone"))])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
    # clear it: the vote is skipped in most rounds, so a stale True would wipe the scores every round
    act("emptyAction", svc=[var("reset", False)]),
], skip=[NOT(C("arg", "reset"))])

next_game = group("Prepare next game", [
    act("emptyAction", svc=[
        var("newGame", True),
        var("gameNum", S("inc", C("arg", "gameNum"))),
    ]),
], skip=[NOT(C("arg", "gameDone")), NOT(C("arg", "playAgain"))])

# ── tie-break (only when the host ended the game) ───────────────────────────
SKIP_PLAY_AGAIN = cached("playAgain")
SKIP_TIE = [SKIP_PLAY_AGAIN, cached("tieDone")]

tie_init = group("Tie-break: init", [
    act("removeWidget", preset={"id": "GenericCardWidget"}, svc=[
        var("candidates", cached("players")),
        var("finalWinners", []),
        var("tieDone", False),
    ]),
], skip=[SKIP_PLAY_AGAIN])

tie_scan_init = group("Tie-break: reset scan", [
    act("emptyAction", svc=[var("bestScore", -1), var("tied", [])]),
], skip=SKIP_TIE)

tie_scan = group("Tie-break: best score", [
    act("emptyAction", svc=[
        var("tc", sel_at(C("list", "candidates"), C("index", "repeatIndex"))),
        var("tcScore", S("getPlayerScore", C("playerId", "tc"))),
        var("bestScore", S("maxValue", X("list", S("createList", C("arg1", "bestScore"), C("arg2", "tcScore"))))),
    ]),
], skip=SKIP_TIE, repeat={"qnt": list_len(C("list", "candidates"))})

tie_collect = group("Tie-break: who is tied", [
    act("emptyAction", svc=[
        var("tc", sel_at(C("list", "candidates"), C("index", "repeatIndex"))),
        var("tcScore", S("getPlayerScore", C("playerId", "tc"))),
        var("tied", S("ifElse", X("condition", eq(C("arg1", "tcScore"), C("arg2", "bestScore"))),
                      X("thenValue", S("append", C("list", "tied"), C("element", "tc"))), C("elseValue", "tied"))),
    ]),
], skip=SKIP_TIE, repeat={"qnt": list_len(C("list", "candidates"))})

tie_decide = group("Tie-break: need a dilemma?", [
    act("emptyAction", svc=[
        var("needDilemma", gt(X("arg1", list_len(C("list", "tied"))), P("arg2", 1))),
        var("finalWinners", S("ifElse", C("condition", "needDilemma"), C("thenValue", "finalWinners"), C("elseValue", "tied"))),
        var("tieDone", NOT(C("arg", "needDilemma"))),
        var("tiedCount", list_len(C("list", "tied"))),
        var("tiedNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "tied"))))),
        var("dilemmaChoice", {}),
        var("stealers", []),
        var("sharers", []),
    ]),
], skip=SKIP_TIE)

tie_vote = group("Tie-break: share or steal", [
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                "showResultDuration": 0, "showResultDelay": 0, "oneClick": True, "private": True,
                "allowRevoting": True},
        cached_={"title": "tieTitle", "targets": "shareStealTargets", "pollVoteTargetsOptions": "shareStealOptions"},
        computed={
            "actors": one_list(X("arg1", sel_at(C("list", "tied"), C("index", "spaIndex")))),
            "question": fmt("tieQuestion", C("arg1", "tiedNames")),
            "duration": connected_duration(X("element", sel_at(C("list", "tied"), C("index", "spaIndex"))), DILEMMA_SECONDS),
        },
        svc=[
            var("dilemmaChoice", obj_set("dilemmaChoice", C("fieldName", "spaIndex"), X("value", S(
                "ifElse",
                X("condition", S("contains", C("list", "lastActionResult.voteResult"), C("element", "shareStealTargets.1"))),
                P("thenValue", "steal"), P("elseValue", "share"))))),
        ]),
], skip=SKIP_TIE, parallel={"type": "smart", "qnt": cached("tiedCount")})

tie_collect_choices = group("Tie-break: collect choices", [
    act("emptyAction", svc=[
        var("dp", sel_at(C("list", "tied"), C("index", "repeatIndex"))),
        var("dIsSteal", eq(X("arg1", obj_get("dilemmaChoice", C("value", "repeatIndex"), "share")), P("arg2", "steal"))),
        var("stealers", S("ifElse", C("condition", "dIsSteal"),
                          X("thenValue", S("append", C("list", "stealers"), C("element", "dp"))),
                          C("elseValue", "stealers"))),
        var("sharers", S("ifElse", C("condition", "dIsSteal"), C("thenValue", "sharers"),
                         X("elseValue", S("append", C("list", "sharers"), C("element", "dp"))))),
    ]),
], skip=SKIP_TIE, repeat={"qnt": cached("tiedCount")})

tie_outcome = group("Tie-break: outcome", [
    act("emptyAction", svc=[
        var("nSteal", list_len(C("list", "stealers"))),
        var("nShare", list_len(C("list", "sharers"))),
        var("allShare", eq(C("arg1", "nSteal"), P("arg2", 0))),
        var("oneSteal", eq(C("arg1", "nSteal"), P("arg2", 1))),
        var("sharerWins", AND(X("arg1", gt(C("arg1", "nSteal"), P("arg2", 1))), X("arg2", gt(C("arg1", "nShare"), P("arg2", 0))))),
        var("allSteal", eq(C("arg1", "nShare"), P("arg2", 0))),
        var("rest", S("listsSubtract", C("list1", "candidates"), C("list2", "tied"))),
        var("restEmpty", len_is("rest", 0)),
        var("finalWinners", S("ifElse", C("condition", "allShare"), C("thenValue", "tied"),
                              X("elseValue", S("ifElse", C("condition", "oneSteal"), C("thenValue", "stealers"),
                                               X("elseValue", S("ifElse", C("condition", "sharerWins"), C("thenValue", "sharers"),
                                                                X("elseValue", S("ifElse", C("condition", "restEmpty"),
                                                                                 C("thenValue", "tied"), C("elseValue", "finalWinners"))))))))),
        var("tieDone", S("logicalOR", C("arg1", "allShare"), C("arg2", "oneSteal"), C("arg3", "sharerWins"), C("arg4", "restEmpty"))),
        var("candidates", S("ifElse", C("condition", "tieDone"), C("thenValue", "candidates"), C("elseValue", "rest"))),
        var("stealerNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "stealers"))))),
        var("sharerNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "sharers"))))),
    ]),
    act("createNotification", preset={"duration": 7, "image": "seven"},
        cached_={"to": "players"},
        computed={
            "header": fmt("tieHeader", C("arg1", "tiedNames")),
            "text": S("ifElse", C("condition", "allShare"), C("thenValue", "tieAllShare"),
                      X("elseValue", S("ifElse", C("condition", "oneSteal"),
                                       X("thenValue", fmt("tieOneSteal", C("arg1", "stealerNames"))),
                                       X("elseValue", S("ifElse", C("condition", "sharerWins"),
                                                        X("thenValue", fmt("tieSharerWins", C("arg1", "sharerNames"))),
                                                        C("elseValue", "tieAllSteal")))))),
        }),
], skip=SKIP_TIE)

tie_loop_end = group("Tie-break: loop", [
    act("emptyAction", svc=[
        var("isActionLoop", AND(X("arg1", NOT(C("arg", "playAgain"))), X("arg2", NOT(C("arg", "tieDone"))))),
    ]),
])

tie_loop = [tie_scan_init, tie_scan, tie_collect, tie_decide, tie_vote, tie_collect_choices, tie_outcome, tie_loop_end]

end_round = group("End round", [], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    setup_board,
    new_game_gather,
    new_game_sort,
    new_game_deal,
    new_game_start,
    round_prep,
    round_start,
    pick,
    orient_hide,
    orient,
    orient_show,
    group_by_number,
] + count_up + [
    loot_reveal,
    round_results,
    bust_scan,
    bust_apply,
    return_loot,
    return_board,
    end_game_vote,
    reset_scores,
    next_game,
    tie_init,
    tie_loop,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("newList", one_list(C("arg1", "newPlayer"))),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        var("hasFree", gt(X("arg1", list_len(C("list", "freeColours"))), P("arg2", 0))),
        var("newColour", S("ifElse", C("condition", "hasFree"), C("thenValue", "freeColours.0"), C("elseValue", "nextColour"))),
        var("freeColours", S("ifElse", C("condition", "hasFree"),
                             X("thenValue", S("sublist", C("list", "freeColours"), P("start", 1))),
                             C("elseValue", "freeColours"))),
        var("nextColour", S("ifElse", C("condition", "hasFree"), C("thenValue", "nextColour"),
                            X("elseValue", S("inc", C("arg", "nextColour"))))),
        var("colourOf", obj_set("colourOf", C("fieldName", "newPlayer"), C("value", "newColour"))),
        var("newRole", sel_at(C("list", "colourRoles"), C("index", "newColour"))),
        var("newSrc", S("formatString", P("format", "hand_src_($1)"), C("arg1", "newColour"))),
        var("newQnt", S("minValue", X("list", S("createList", C("arg1", "handSize"),
                                                X("arg2", deck_len(C("deck", "newSrc"))))))),
    ]),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [C("arg1", "newList"), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
    VIDEOBOX_DECKS,
    act("showFakeRole", cached_={"from": "newList", "to": "players", "roleId": "newRole"}),
    act("dealDeck", preset={"sortBy": "weight", "order": "asc"},
        cached_={"deck": "newSrc", "targets": "newList", "qnt": "newQnt"},
        skip=[eq(C("arg1", "newQnt"), P("arg2", 0))]),
    act("showPlayersHands", cached_={"userIds": "newList"}),
    LAYOUT,
]

player_to_spectator = [
    act("emptyAction", svc=[
        var("leavers", S("listsSubtract", C("list1", "players"), X("list2", S("allPlayers")))),
        var("leaver", sel_at(X("list", S("append", C("list", "leavers"), C("element", "players.0"))), P("index", 0))),
        var("leaverList", one_list(C("arg1", "leaver"))),
        var("leaverColour", obj_get("colourOf", C("value", "leaver"), 0)),
        var("leaverSrc", S("formatString", P("format", "hand_src_($1)"), C("arg1", "leaverColour"))),
        var("freeColours", S("append", C("list", "freeColours"), C("element", "leaverColour"))),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
    act("recallCards", cached_={"deck": "leaverSrc", "targets": "leaverList"}),
    VIDEOBOX_DECKS,
    LAYOUT,
]

# ── post game ───────────────────────────────────────────────────────────────
WINNERS_SEL = S("ifElse",
                X("condition", gt(X("arg1", list_len(C("list", "finalWinners"))), P("arg2", 0))),
                C("thenValue", "finalWinners"),
                X("elseValue", S("getPlayersWithMaxScore")))

post_game = [
    act("hideAllPlayersHands"),
    act("setImagesRow", preset={"maxHeight": 10, "images": ["transparent"]}),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": S(
            "formatString", C("format", "winnerHeaderFmt"), C("arg1", "winner"),
            X("arg2", S("ifElse",
                        X("condition", eq(X("arg1", list_len(X("list", WINNERS_SEL))), P("arg2", 1))),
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
        "winners": S("getPlayerNamesByIds", X("ids", WINNERS_SEL)),
    },
    "winnersInfo": {"userIds": WINNERS_SEL},
    "postGameActions": post_game,
}

# Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(game_loop), "top-level groups")
