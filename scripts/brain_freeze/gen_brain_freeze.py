#!/usr/bin/env python3
"""Build game_jsons/brain_freeze.json — Brain Freeze (a Dokitto! Ice retheme).

Trick-taking, 2-5 players, four ice-cream flavours x 1-10 (40 cards).
  * Must follow the led flavour if you can (engine-enforced via playableInclude).
  * If EVERY card in the trick is the led flavour the HIGHEST card wins; if
    anyone broke flavour the LOWEST card of the trick wins, any flavour, ties
    to the later-played card.
  * The winner takes the cards AND one scoop of a flavour present in the trick
    from that flavour's tub (a choice when several flavours are present). Each
    tub holds 6 scoops, the last one FANCY (worth double).
  * A cone holds three scoops. Taking a 4th = BRAIN FREEZE: the round ends at
    once and that player scores nothing for the round.
  * Round score = for each flavour, your scoops of it (fancy counts 2) x the
    cards of it you captured. The top scorer(s) take a trophy; first to 3
    trophies wins the game (host play-again vote between rounds otherwise).
  * Each player's video box holds ONE cone card showing every scoop they hold
    (or the BRAIN FREEZE card); the second score is their live round points.

Skeleton: Kryptonite (Braggart / MFT trick loop with ordinal roles) + Hearts'
playableInclude follow rule + Expired's selectCentralWidgetDeck click. All
player-facing copy lives in gameInitOptions.strings.Default.

  python3 scripts/brain_freeze/gen_brain_freeze.py
  python3 documentation/validate_game_json.py game_jsons/brain_freeze.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "brain_freeze_images.json")))
OUT = os.path.join(REPO, "game_jsons", "brain_freeze.json")

MIN_PLAYERS = 2
MAX_PLAYERS = 5
CARDS_PER_PLAYER = {"2": 10, "3": 10, "4": 10, "5": 8}
SCOOPS_PER_TUB = 6
FREEZE_AT = 4             # the 4th scoop is a brain freeze
TROPHIES_TO_WIN = 3
PLAY_SECONDS = 25         # per card play
CHOOSE_SECONDS = 15       # scoop-flavour choice
TAKE_DELAY = 2            # seconds the finished trick stays on the table
LAYOUT_PERCENT = 45
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
DECK = "brain_freeze_cards"   # staging deck script.name == local deck name of the 40 playing cards
SCOOPS = "scoops"             # customName of the second import (the 24 scoop cards)
CONES = "cones"               # customName of the third import (the 35 video-box cone cards)
TURN_RED = "red"              # whose turn it is: the Emeralds / Piranha camera border

FLAVOURS = ["strawberry", "mint", "blueberry", "mango"]
TUBS = [f"tub_{f}" for f in FLAVOURS]
ORDINALS = ["1st", "2nd", "3rd", "4th", "5th"]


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


def AND(*params):
    return S("logicalAND", *params)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def add(a, b):
    return S("add", a, b)


def sub(a, b):
    return S("subtract", a, b)


def if_else(cond, then, else_):
    return S("ifElse", cond, then, else_)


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
    return if_else(X("condition", S("contains", X("list", S("allConnectedUsers")), player_param)),
                   P("thenValue", seconds), P("elseValue", 1))


def flavour_name(suit_param):
    return obj_get("flavourNames", suit_param, P("defaultValue", "?"))


def key_of(player_param, suit_param):
    """'<player>_<suit>' — the per-player-per-flavour dict key."""
    return S("formatString", P("format", "($1)_($2)"), player_param, suit_param)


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
    "welcomeHeader": "Welcome to Brain Freeze!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play - Part 1: the cards",
    "tut1Text": "The deck has four ice-cream flavours - <b>strawberry, mint, blueberry and mango</b> - numbered 1 to 10. Every round you are dealt <b>10 cards</b> (8 with five players). The leader plays any card; everyone else <b>must play the same flavour</b> if they have one. Only a player with none of that flavour may play something else.",
    "tut2Header": "How to play - Part 2: who wins the trick",
    "tut2Text": "If <b>every</b> card in the trick is the led flavour, the <b>HIGHEST</b> card wins. But if <b>anyone</b> could not follow and played another flavour, the trick flips: the <b>LOWEST</b> card wins, whatever its flavour (a tie goes to the card played later). The winner keeps the cards and leads the next trick.",
    "tut3Header": "How to play - Part 3: winning a trick",
    "tut3Text": "When you win a trick, <b>all</b> of its cards go into your pile - every one of them can score. You must <b>also</b> take <b>one scoop</b> from the tubs in the middle, of a flavour that was in the trick. If the trick had more than one flavour, <b>you choose</b>: click the tub you want - pick the flavour you are collecting! Each scoop scores <b>1 point for every card of its flavour in your pile</b>. The <b>last scoop in each tub is FANCY</b> and scores double - grab it when you can.",
    "tut4Header": "How to play - Part 4: an example",
    "tut4Text": "Alice leads <b>Mint 7</b>, Bob follows with <b>Mint 4</b>, Cara has no mint and plays <b>Mango 2</b>. Someone broke flavour, so the <b>lowest</b> card wins: Cara keeps all three cards. She may scoop <b>mint</b> (2 points: one per mint card in her pile) or <b>mango</b> (1 point). Her scoop keeps scoring for every card of that flavour she wins later in the round.",
    "tut5Header": "How to play - Part 5: brain freeze and trophies",
    "tut5Text": "Your scoops show on the cone in your video box, and your points this round are the small score on your camera, updated after every trick. A cone holds <b>three</b> scoops: a <b>fourth</b> is a <b>BRAIN FREEZE</b> - the round ends at once and you score 0. The round's top scorer takes a <b>trophy</b> (big score). <b>First to 3 trophies wins!</b>",
    "tutExampleImg": "tut_example",
    "roundHeader": "Round ($1): scoop carefully",
    "roundText": "You hold <b>($2) cards</b>. Follow the led flavour if you can. All followed = <b>highest wins</b>; anyone broke = <b>lowest wins</b>. Every trick you win forces a scoop onto your cone - <b>three is the limit</b>. ($3) leads the first trick.",
    "leadACard": "($1), you lead - play any card. Everyone must follow your flavour if they can.",
    "playACard": "($1), play a card - ($2) was led. If you have none, any card breaks the trick and the LOWEST card wins!",
    "ledLabel": "($1) led ($2)",
    "brokeLabel": "($1) has no ($2)!",
    "takesLabel": "($1) takes it!",
    "takesScoopLabel": "($1) takes a ($2) scoop",
    "takesFancyLabel": "($1) takes the FANCY ($2) scoop!",
    "chooseScoop": "($1), you keep all the cards! Now click a tub: a scoop scores 1 point per card of its flavour in your pile (FANCY x2). A 4th scoop is a brain freeze!",
    "tubLabel": "($1) - ($2) scoops",
    "tubFancyLabel": "($1) - last one is FANCY x2",
    "tubEmptyLabel": "($1) - empty",
    "freezeHeader": "BRAIN FREEZE!",
    "freezeText": "<b>($1)</b> just took a <b>4th scoop</b>! The round ends right now and ($1) scores nothing for it. Everyone else scores their scoops as normal.",
    "resultsHeader": "Round ($1) trophy: ($2)",
    "resultLine": "<b>($1)</b>: <b>($2) points</b> (strawberry ($3)x($4), mint ($5)x($6), blueberry ($7)x($8), mango ($9)x($10))<br/>",
    "frozenLine": "<b>($1)</b>: BRAIN FREEZE - 0 points<br/>",
    "resultsFooter": "<br/>scoops x matching cards captured (fancy scoops count double). First to 3 trophies wins the game.",
    "flavourNames": {"strawberry": "STRAWBERRY", "mint": "MINT", "blueberry": "BLUEBERRY", "mango": "MANGO"},
    "clipTitle": "Brain Freeze - Round ($1)",
    "trophyFormat": "($1) 🏆",
    "pointsFormat": "($1) pts",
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
    "minPlayers": MIN_PLAYERS,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [3, 4, 5],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 5,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone plays for themselves.",
                "color": "#5c78dc", "roles": ["player"] + ORDINALS}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Win tricks, take scoops, never take a fourth.",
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
        "empty_tub": {"url": IMG["empty_tub"]},
        "spacer": {"url": IMG["spacer"]},
        "tut_example": {"url": IMG["tut_example"]},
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
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "freeze": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "trophy": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#e6f2fb",
    "textColor": "#1e345c",
    "borderColor": "#5c78dc",
    "increaseHandHeight": True,
    "cardHandBackgroundImage": WOOD,
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", if_else(
    X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
    X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
    X("elseValue", one_list(C("arg1", "players.0"))),
))

ALL_TRICK_DECKS = [f"trick_{i}" for i in range(MAX_PLAYERS)]
ALL_WON_DECKS = [f"won_{i}" for i in range(MAX_PLAYERS)]


def widget_layout(n):
    """Row 1: the trick piles, padded to the row width with empty spacer decks;
    row 2: the four tubs, padded the same way (a deck can appear only once in a
    widget, so the two rows use different spacers)."""
    width = max(n, len(TUBS))
    row1 = ALL_TRICK_DECKS[:n] + [f"spacer_{i}" for i in range(width - n)]
    row2 = TUBS + [f"spacer_{10 + i}" for i in range(width - len(TUBS))]
    return row1 + row2, [2, width]


WIDGET_LAYOUT = {}
DIMENSIONS = {}
for _n in range(MIN_PLAYERS, MAX_PLAYERS + 1):
    _decks, _dims = widget_layout(_n)
    WIDGET_LAYOUT[str(_n)] = _decks
    DIMENSIONS[str(_n)] = _dims
ALL_SPACERS = sorted({d for decks in WIDGET_LAYOUT.values() for d in decks if d.startswith("spacer_")})

TRICK_DECKS_SVC = var("trickDecks", S("sublist", P("list", ALL_TRICK_DECKS), P("start", 0), C("end", "numPlayers")))
WON_DECKS_SVC = var("wonDecks", S("sublist", P("list", ALL_WON_DECKS), P("start", 0), C("end", "numPlayers")))
WIDGET_DECKS_SVC = var("widgetDecks", obj_get("widgetLayout", C("value", "numPlayers"), P("defaultValue", WIDGET_LAYOUT["4"])))
ROSTER_SVC = [
    var("players", S("allPlayers")),
    var("numPlayers", S("listLength", C("list", "players"))),
    TRICK_DECKS_SVC,
    WON_DECKS_SVC,
    WIDGET_DECKS_SVC,
]

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", S("listLength", C("list", "players"))),
    var("widgetLayout", WIDGET_LAYOUT),
    var("dimensions", DIMENSIONS),
    TRICK_DECKS_SVC,
    WON_DECKS_SVC,
    WIDGET_DECKS_SVC,
    var("leader", S("selectElement", C("list", "players"), P("index", 0))),
    var("roundIndex", 0),
    var("playAgain", True),
    var("reset", False),
    var("champion", False),
    var("currentMinScore", 0),
    var("ordinal", {str(i): o for i, o in enumerate(ORDINALS)}),
    var("cardsPerPlayer", CARDS_PER_PLAYER),
    var("suitOfTub", {f"tub_{f}": f for f in FLAVOURS}),
    var("scoopCount", {}),
    var("scoopNum", {}),
    var("scoopMult", {}),
    var("cntBySuit", {}),
    var("tubTaken", {}),
    var("roundScores", {}),
    var("frozenPlayer", "BLANK"),
    var("roundOver", False),
    var("trickPlayers", []),
    var("trickSuits", []),
    var("trickRanks", []),
    var("presentTubs", []),
    var("eligibleTubs", []),
    var("suitsInHand", []),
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
# form (as shipped by Expired/Ballpark/MFT/Kryptonite); the "Everybody!" comparison stays literal.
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
        var("learners", if_else(
            X("condition", S("contains", C("list", "players"), C("element", "voteResult.0"))),
            C("thenValue", "voteResult"),
            X("elseValue", if_else(
                X("condition", S("contains", C("list", "voteResult"), P("element", "Everybody!"))),
                C("thenValue", "players"),
                P("elseValue", []),
            )),
        )),
        var("tutorial", gt(X("arg1", S("listLength", C("list", "learners"))), P("arg2", 0))),
    ],
}

# The imported deck, twice: the 40 playing cards (local name = script name) and
# the 24 scoop cards under the local name "scoops".
CREATE_DECK = act("createDeck", preset={"name": DECK, "set": "cards"})
CREATE_SCOOPS = act("createDeck", preset={"name": DECK, "customName": SCOOPS, "set": "scoops"})
CREATE_CONES = act("createDeck", preset={"name": DECK, "customName": CONES, "set": "cones"})
# One face-up videobox deck per player, holding exactly ONE cone card that shows all their scoops.
VIDEOBOX_DECKS = act("createVideoboxDecks", cached_={"players": "players"})
SHOW_SCORE = act("showScore", preset={"order": "highest"},
                 cached_={"from": "players", "to": "players", "format": "trophyFormat"})
SHOW_SECOND = act("showScore", preset={"secondScore": True, "order": "highest"},
                  cached_={"from": "players", "to": "players", "format": "pointsFormat"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    VIDEOBOX_DECKS,
    CREATE_DECK,
    CREATE_SCOOPS,
    CREATE_CONES,
] + [
    act("createCustomDeck", preset={"name": d, "public": True}) for d in ALL_TRICK_DECKS
] + [
    act("createCustomDeck", preset={"name": d}) for d in ALL_WON_DECKS
] + [
    act("createCustomDeck", preset={"name": t, "public": True, "emptyImage": "empty_tub"}) for t in TUBS
] + [
    act("createCustomDeck", preset={"name": s, "public": True, "counter": False, "emptyImage": "spacer"})
    for s in ALL_SPACERS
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
    tut("tut3Header", "tut3Text", duration=20),
    act("createNotification", preset={"duration": 25},
        cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text", "image": "tutExampleImg"}),
    tut("tut5Header", "tut5Text", image="winner"),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

WIDGET = act("createGenericCardWidget",
             preset={"ratio": "0.77", "cardback": "cardback", "backgroundImage": WOOD},
             cached_={"decks": "widgetDecks"},
             computed={"dimensions": obj_get("dimensions", C("value", "numPlayers"), P("defaultValue", [2, 4]))})


def tub_label_sel(name_var, left_var):
    """'MINT - 4 scoops' / 'MINT - last one is FANCY x2' / 'MINT - empty', from two cached vars."""
    return if_else(
        X("condition", eq(C("arg1", left_var), P("arg2", 0))),
        X("thenValue", fmt("tubEmptyLabel", C("arg1", name_var))),
        X("elseValue", if_else(
            X("condition", eq(C("arg1", left_var), P("arg2", 1))),
            X("thenValue", fmt("tubFancyLabel", C("arg1", name_var))),
            X("elseValue", fmt("tubLabel", C("arg1", name_var), C("arg2", left_var))),
        )),
    )


# Round setup: fresh per-round state, shuffle + deal, fill the tubs, widget, round card.
round_setup = group("Round setup", [
    act("emptyAction", svc=[
        var("roundNumber", S("inc", C("arg", "roundIndex"))),
        var("trickLeader", cached("leader")),
        var("leaderName", name_of(C("id", "leader"))),
        var("handSize", obj_get("cardsPerPlayer", C("value", "numPlayers"), P("defaultValue", 10))),
        var("scoopCount", {}),
        var("scoopNum", {}),
        var("scoopMult", {}),
        var("cntBySuit", {}),
        var("tubTaken", {}),
        var("roundScores", {}),
        var("frozenPlayer", "BLANK"),
        var("roundOver", False),
        var("bestRound", 0),
        var("trophyNames", []),
        var("resultsText", ""),
    ]),
    act("startClip", computed={"title": fmt("clipTitle", C("arg1", "roundNumber"))}),
    act("shuffleDeck", preset={"deck": DECK}),
    act("dealDeck", preset={"deck": DECK, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players", "qnt": "handSize"}),
    act("showAllPlayersHands"),
] + [
    act("moveCards", preset={"type": "deck", "from": SCOOPS, "to": f"tub_{f}",
                             "cardNames": [f"scoop_{f}_{k}" for k in range(1, SCOOPS_PER_TUB + 1)]})
    for f in FLAVOURS
] + [
    act("setDeckLabel", preset={"deck": f"tub_{f}"},
        computed={"label": fmt("tubLabel", X("arg1", flavour_name(P("value", f))), P("arg2", SCOOPS_PER_TUB))})
    for f in FLAVOURS
] + [
    WIDGET,
    act("createNotification", preset={"duration": 8}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("roundHeader", C("arg1", "roundNumber")),
            "text": fmt("roundText", C("arg1", "roundNumber"), C("arg2", "handSize"), C("arg3", "leaderName")),
        }),
])

# ── trick loop (Kryptonite / Braggart pattern) ──────────────────────────────
trick_start = group("Trick start", [
    act("emptyAction", svc=[
        var("trickPlayers", []),
        var("trickSuits", []),
        var("trickRanks", []),
        var("ledSuit", ""),
        var("ledName", ""),
        var("allFollowed", True),
        var("presentTubs", []),
        var("eligibleTubs", []),
        var("chosenTub", "none"),
        var("bestValue", -1000),
        var("winPlayer", "BLANK"),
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

# Must-follow: a player holding the led flavour may only play that flavour
# (Hearts / Braggart playableInclude.suits pattern); the leader and a void
# player may play anything.
play_loop = group("Play card loop", [
    act("emptyAction", svc=[
        var("currentPlayer", player_at(X("index", seat_index(C("arg2", "repeatIndex"))))),
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("trickTargetDeck", deck_at("trick_", C("arg1", "repeatIndex"))),
        var("isLead", eq(C("arg1", "repeatIndex"), P("arg2", 0))),
        var("suitsInHand", S("fetchHandField", C("playerId", "currentPlayer"), P("field", "suit"))),
        var("hasLedSuit", S("contains", C("list", "suitsInHand"), C("element", "ledSuit"))),
        var("playableSuits", if_else(
            C("condition", "isLead"),
            P("thenValue", FLAVOURS),
            X("elseValue", if_else(
                C("condition", "hasLedSuit"),
                X("thenValue", one_list(C("arg1", "ledSuit"))),
                P("elseValue", FLAVOURS))))),
    ]),
    act("highlightPlayers", preset={"color": TURN_RED}, computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "sounds.list": ["soundboard.reminder"],
                "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "target": "trickTargetDeck", "playableInclude.suits": "playableSuits"},
        computed={
            "playList.0": one_list(C("arg1", "currentPlayer")),
            "notification": if_else(C("condition", "isLead"),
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
        ]),
    act("emptyAction", svc=[
        var("ledSuit", if_else(C("condition", "isLead"), C("thenValue", "playedSuit"), C("elseValue", "ledSuit"))),
        var("ledName", flavour_name(C("value", "ledSuit"))),
        var("followed", eq(C("arg1", "playedSuit"), C("arg2", "ledSuit"))),
        var("allFollowed", AND(C("arg1", "allFollowed"), C("arg2", "followed"))),
        var("playedTub", S("formatString", P("format", "tub_($1)"), C("arg1", "playedSuit"))),
        var("presentTubs", if_else(
            X("condition", S("contains", C("list", "presentTubs"), C("element", "playedTub"))),
            C("thenValue", "presentTubs"),
            X("elseValue", S("append", C("list", "presentTubs"), C("element", "playedTub"))))),
        var("trickPlayers", S("append", C("list", "trickPlayers"), C("element", "currentPlayer"))),
        var("trickSuits", S("append", C("list", "trickSuits"), C("element", "playedSuit"))),
        var("trickRanks", S("append", C("list", "trickRanks"), C("element", "playedRank"))),
    ]),
    # the leader's pile says which flavour must be followed; a void player's pile says they broke it
    act("setDeckLabel", cached_={"deck": "trickTargetDeck"},
        computed={"label": fmt("ledLabel", C("arg1", "currentName"), C("arg2", "ledName"))},
        skip=NOT(C("arg", "isLead"))),
    act("setDeckLabel", cached_={"deck": "trickTargetDeck"},
        computed={"label": fmt("brokeLabel", C("arg1", "currentName"), C("arg2", "ledName"))},
        skip=cached("followed")),
    act("removeAllHighlights"),
], repeat=REPEAT_PLAYERS)

# All followed -> highest rank wins (ranks are unique within a flavour, no ties).
# Anyone broke -> lowest rank of the whole trick wins, ties to the LATER card:
# effective value = -rank and >= in play order.
evaluate = group("Evaluate winner", [
    act("emptyAction", svc=[
        var("evalPlayer", S("selectElement", C("list", "trickPlayers"), C("index", "repeatIndex"))),
        var("evalRank", S("selectElement", C("list", "trickRanks"), C("index", "repeatIndex"))),
        var("effValue", if_else(C("condition", "allFollowed"),
                                C("thenValue", "evalRank"),
                                X("elseValue", S("negate", C("arg", "evalRank"))))),
        var("isBetter", gte(C("arg1", "effValue"), C("arg2", "bestValue"))),
        var("bestValue", if_else(C("condition", "isBetter"), C("thenValue", "effValue"), C("elseValue", "bestValue"))),
        var("winPlayer", if_else(C("condition", "isBetter"), C("thenValue", "evalPlayer"), C("elseValue", "winPlayer"))),
        var("winIdx", if_else(C("condition", "isBetter"), C("thenValue", "repeatIndex"), C("elseValue", "winIdx"))),
    ]),
], repeat=REPEAT_PLAYERS)


def eligible_entry(flavour):
    """Append tub_<flavour> to eligibleTubs if that flavour is in the trick and its tub is not empty."""
    tub = f"tub_{flavour}"
    cond = AND(
        X("arg1", S("contains", C("list", "presentTubs"), P("element", tub))),
        X("arg2", lt(X("arg1", obj_get("tubTaken", P("value", flavour), P("defaultValue", 0))),
                     P("arg2", SCOOPS_PER_TUB))),
    )
    return var("eligibleTubs", if_else(
        X("condition", cond),
        X("thenValue", S("append", C("list", "eligibleTubs"), P("element", tub))),
        C("elseValue", "eligibleTubs")))


# The winner is announced, then chooses a tub if more than one flavour of the
# trick still has scoops (Expired's selectCentralWidgetDeck click on a widget deck).
pick_scoop = group("Pick scoop", [
    act("emptyAction", svc=[
        var("currentWinner", cached("winPlayer")),
        var("winnerName", name_of(C("id", "currentWinner"))),
        var("winnerList", one_list(C("arg1", "currentWinner"))),
        var("winDeck", deck_at("trick_", C("arg1", "winIdx"))),
        var("wonDeck", deck_at("won_", X("arg1", S("indexOf", C("list", "players"), C("element", "currentWinner"))))),
        var("eligibleTubs", []),
    ] + [eligible_entry(f) for f in FLAVOURS] + [
        var("nEligible", S("listLength", C("list", "eligibleTubs"))),
        var("chosenTub", S("selectElement",
                           X("list", S("append", C("list", "eligibleTubs"), P("element", "none"))),
                           P("index", 0))),
        var("needChoice", gt(C("arg1", "nEligible"), P("arg2", 1))),
        var("chooseDuration", connected_duration(C("element", "currentWinner"), CHOOSE_SECONDS)),
    ]),
    act("setDeckLabel", cached_={"deck": "winDeck"},
        computed={"label": fmt("takesLabel", C("arg1", "winnerName"))}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players", "userIds": "winnerList"}),
    act("selectCentralWidgetDeck",
        preset={"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "winnerList", "decks": "eligibleTubs", "playList.0": "winnerList",
                 "defaultSelect": "chosenTub", "duration": "chooseDuration"},
        computed={"question": fmt("chooseScoop", C("arg1", "winnerName"))},
        skip=NOT(C("arg", "needChoice")),
        svc=[
            var("chosenTub", obj_get("lastActionResult", C("value", "currentWinner"), C("defaultValue", "chosenTub"))),
        ]),
])

def cone_count(flavour):
    return X(f"arg{FLAVOURS.index(flavour) + 1}",
             obj_get("scoopNum", X("value", key_of(C("arg1", "currentWinner"), P("arg2", flavour))), P("defaultValue", 0)))


# Take the next scoop of the chosen tub (plain first, the 6th is FANCY) out of
# play, book it, and swap the winner's single video-box cone card for the one
# showing their new set of scoops (cone_<counts per flavour>, or cone_freeze on a 4th).
take_scoop = group("Take scoop", [
    act("emptyAction", svc=[
        var("chosenSuit", obj_get("suitOfTub", C("value", "chosenTub"), P("defaultValue", FLAVOURS[0]))),
        var("chosenName", flavour_name(C("value", "chosenSuit"))),
        var("scoopK", S("inc", X("arg", obj_get("tubTaken", C("value", "chosenSuit"), P("defaultValue", 0))))),
        var("scoopName", S("formatString", P("format", "scoop_($1)_($2)"), C("arg1", "chosenSuit"), C("arg2", "scoopK"))),
        var("scoopNames", one_list(C("arg1", "scoopName"))),
        var("isFancy", eq(C("arg1", "scoopK"), P("arg2", SCOOPS_PER_TUB))),
        var("scoopValue", if_else(C("condition", "isFancy"), P("thenValue", 2), P("elseValue", 1))),
        var("tubTaken", obj_set("tubTaken", C("fieldName", "chosenSuit"), C("value", "scoopK"))),
        var("tubLeft", sub(P("arg1", SCOOPS_PER_TUB), C("arg2", "scoopK"))),
        var("winnerScoops", S("inc", X("arg", obj_get("scoopCount", C("value", "currentWinner"), P("defaultValue", 0))))),
        var("scoopCount", obj_set("scoopCount", C("fieldName", "currentWinner"), C("value", "winnerScoops"))),
        var("multKey", key_of(C("arg1", "currentWinner"), C("arg2", "chosenSuit"))),
        var("scoopMult", obj_set("scoopMult", C("fieldName", "multKey"),
                                 X("value", add(X("arg1", obj_get("scoopMult", C("value", "multKey"), P("defaultValue", 0))),
                                                C("arg2", "scoopValue"))))),
        var("scoopNum", S("incObjectFieldValue", P("objectName", "scoopNum"), X("ids", one_list(C("arg1", "multKey"))))),
        var("cone", videobox_of(C("arg1", "currentWinner"))),
        var("frozen", gte(C("arg1", "winnerScoops"), P("arg2", FREEZE_AT))),
        var("frozenPlayer", if_else(C("condition", "frozen"), C("thenValue", "currentWinner"), C("elseValue", "frozenPlayer"))),
        var("roundOver", S("logicalOR", C("arg1", "roundOver"), C("arg2", "frozen"))),
        var("coneCard", if_else(
            C("condition", "frozen"),
            P("thenValue", "cone_freeze"),
            X("elseValue", S("formatString", P("format", "cone_($1)($2)($3)($4)"), *[cone_count(f) for f in FLAVOURS])))),
        var("coneCards", one_list(C("arg1", "coneCard"))),
    ]),
    # the scoop leaves play (its tub shows one fewer) ...
    act("moveCards", preset={"type": "deck", "to": SCOOPS},
        cached_={"from": "chosenTub", "cardNames": "scoopNames"}),
    # ... and the winner's video box swaps its one cone card for the new one
    act("moveCards", preset={"type": "deck", "to": CONES}, cached_={"from": "cone"},
        skip=[eq(C("arg1", "winnerScoops"), P("arg2", 1))]),
    act("moveCards", preset={"type": "deck", "from": CONES},
        cached_={"to": "cone", "cardNames": "coneCards"}),
    act("setDeckLabel", cached_={"deck": "chosenTub"},
        computed={"label": tub_label_sel("chosenName", "tubLeft")}),
    act("setDeckLabel", cached_={"deck": "winDeck"},
        computed={"label": if_else(C("condition", "isFancy"),
                                   X("thenValue", fmt("takesFancyLabel", C("arg1", "winnerName"), C("arg2", "chosenName"))),
                                   X("elseValue", fmt("takesScoopLabel", C("arg1", "winnerName"), C("arg2", "chosenName"))))}),
    act("createNotification",
        preset={"duration": 8, "sounds.list": ["soundboard.freeze"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "freezeHeader"},
        computed={"text": fmt("freezeText", C("arg1", "winnerName"))},
        skip=NOT(C("arg", "frozen"))),
], skip=[eq(C("arg1", "chosenTub"), P("arg2", "none"))])

# Bank every card of the trick against the winner: per (winner, flavour) a count.
bank_trick = group("Bank trick", [
    act("emptyAction", svc=[
        var("bSuit", S("selectElement", C("list", "trickSuits"), C("index", "repeatIndex"))),
        var("bKey", key_of(C("arg1", "currentWinner"), C("arg2", "bSuit"))),
        var("cntBySuit", S("incObjectFieldValue", P("objectName", "cntBySuit"), X("ids", one_list(C("arg1", "bKey"))))),
    ]),
], repeat=REPEAT_PLAYERS)


def live_entries(flavour):
    key = X("value", key_of(C("arg1", "currentWinner"), P("arg2", flavour)))
    return var(f"live_{flavour}", S("multiply",
                                    X("arg1", obj_get("scoopMult", key, P("defaultValue", 0))),
                                    X("arg2", obj_get("cntBySuit", key, P("defaultValue", 0)))))


# Only the trick winner's points can change: their second score = this round's
# points so far (the same sum Score round uses), 0 once they have brain-frozen.
live_score = group("Live score", [
    act("emptyAction", svc=[live_entries(f) for f in FLAVOURS] + [
        var("liveRaw", S("add", *[C(f"arg{i + 1}", f"live_{f}") for i, f in enumerate(FLAVOURS)])),
        var("livePoints", if_else(X("condition", eq(C("arg1", "currentWinner"), C("arg2", "frozenPlayer"))),
                                  P("thenValue", 0), C("elseValue", "liveRaw"))),
    ]),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [C("arg1", "winnerList"), C("arg2", "livePoints"), P("arg3", True)])}),
])

end_trick = group("End trick", [
    # leave the finished trick on the table for a moment before the winner sweeps it
    act("emptyAction", preset={"delay": TAKE_DELAY}),
    act("moveCards", preset={"type": "deck"}, cached_={"from": "trickDecks", "to": "wonDeck"}),
    act("emptyAction", svc=[
        var("trickLeader", cached("currentWinner")),
        var("isActionLoop", AND(
            X("arg1", NOT(C("arg", "roundOver"))),
            X("arg2", gt(X("arg1", S("listLength", X("list", S("playerHand", C("playerId", "players.0"))))), P("arg2", 0))),
        )),
    ]),
])

trick_loop = [trick_start, show_order, label_decks, play_loop, evaluate, pick_scoop, take_scoop, bank_trick, live_score,
              end_trick]


# ── round end: score, trophies ──────────────────────────────────────────────
def flavour_score_entries(flavour):
    return [
        var(f"m_{flavour}", obj_get("scoopMult", X("value", key_of(C("arg1", "p"), P("arg2", flavour))), P("defaultValue", 0))),
        var(f"c_{flavour}", obj_get("cntBySuit", X("value", key_of(C("arg1", "p"), P("arg2", flavour))), P("defaultValue", 0))),
        var(f"s_{flavour}", S("multiply", C("arg1", f"m_{flavour}"), C("arg2", f"c_{flavour}"))),
    ]


# resultLine args 3..10: (scoop multiplier, cards captured) per flavour, in FLAVOURS order
RESULT_LINE_ARGS = []
for _i, _f in enumerate(FLAVOURS):
    RESULT_LINE_ARGS += [C(f"arg{3 + 2 * _i}", f"m_{_f}"), C(f"arg{4 + 2 * _i}", f"c_{_f}")]

score_round = group("Score round", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pName", name_of(C("id", "p"))),
        var("pFrozen", eq(C("arg1", "p"), C("arg2", "frozenPlayer"))),
    ] + sum([flavour_score_entries(f) for f in FLAVOURS], []) + [
        var("pRaw", S("add", *[C(f"arg{i + 1}", f"s_{f}") for i, f in enumerate(FLAVOURS)])),
        var("pRound", if_else(C("condition", "pFrozen"), P("thenValue", 0), C("elseValue", "pRaw"))),
        var("roundScores", obj_set("roundScores", C("fieldName", "p"), C("value", "pRound"))),
        var("bestRound", S("maxValue", X("list", S("createList", C("arg1", "bestRound"), C("arg2", "pRound"))))),
        var("pLine", if_else(
            C("condition", "pFrozen"),
            X("thenValue", fmt("frozenLine", C("arg1", "pName"))),
            X("elseValue", fmt("resultLine", C("arg1", "pName"), C("arg2", "pRound"), *RESULT_LINE_ARGS)))),
        var("resultsText", S("formatString", P("format", "($1)($2)"), C("arg1", "resultsText"), C("arg2", "pLine"))),
    ]),
], repeat=REPEAT_PLAYERS)

# Trophy to every non-frozen player on the round's best score (ties share).
award_trophies = group("Award trophies", [
    act("emptyAction", svc=[
        var("tp", player_at(C("index", "repeatIndex"))),
        var("tScore", obj_get("roundScores", C("value", "tp"), P("defaultValue", 0))),
        var("tWin", AND(
            X("arg1", eq(C("arg1", "tScore"), C("arg2", "bestRound"))),
            X("arg2", NOT(X("arg", eq(C("arg1", "tp"), C("arg2", "frozenPlayer"))))),
        )),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "tp"))), P("arg2", 1)])},
        skip=NOT(C("arg", "tWin"))),
    act("emptyAction", svc=[
        var("trophyNames", if_else(C("condition", "tWin"),
                                   X("thenValue", S("append", C("list", "trophyNames"), X("element", name_of(C("id", "tp"))))),
                                   C("elseValue", "trophyNames"))),
    ]),
], repeat=REPEAT_PLAYERS)

round_results = group("Round results", [
    act("emptyAction", svc=[
        var("champion", gte(X("arg1", S("getMaxCurrentScore")), P("arg2", TROPHIES_TO_WIN))),
        var("playAgain", NOT(C("arg", "champion"))),
        var("trophyText", S("listToString", C("list", "trophyNames"), P("readable", True))),
    ]),
    act("createNotification", preset={"duration": 15, "sounds.list": ["soundboard.trophy"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": fmt("resultsHeader", C("arg1", "roundNumber"), C("arg2", "trophyText")),
            "text": S("formatString", P("format", "($1)($2)"), C("arg1", "resultsText"), C("arg2", "resultsFooter")),
        }),
])

# End-of-round host vote — emeralds.json, hoisted the way willpower/expired/MFT/Kryptonite do it.
# Skipped once somebody has 3 trophies: the game is over.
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
], skip=[cached("champion")])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
    # clear it: the vote is skipped in most rounds, so a stale True would wipe the scores every round
    act("emptyAction", svc=[var("reset", False)]),
], skip=[NOT(C("arg", "reset"))])

# Each video-box cone card goes back to the cones deck (players who took no scoop
# have an empty video box and are skipped); whatever is left in the tubs goes back
# to the scoops deck (taken scoops are already there) so the next round refills complete tubs.
return_cones = group("Return cones", [
    act("emptyAction", svc=[
        var("cPlayer", player_at(C("index", "repeatIndex"))),
        var("cHasCone", gt(X("arg1", obj_get("scoopCount", C("value", "cPlayer"), P("defaultValue", 0))), P("arg2", 0))),
    ]),
    act("moveCards", preset={"type": "deck", "to": CONES},
        computed={"from": videobox_of(C("arg1", "cPlayer"))},
        skip=NOT(C("arg", "cHasCone"))),
], repeat=REPEAT_PLAYERS)

return_tubs = group("Return tubs", [
    act("moveCards", preset={"type": "deck", "from": t, "to": SCOOPS}) for t in TUBS
])

end_round = group("End round", [
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
    act("recallCards", preset={"deck": DECK}, cached_={"targets": "players"}),
    act("moveCards", preset={"type": "deck", "to": DECK}, cached_={"from": "trickDecks"}),
    act("moveCards", preset={"type": "deck", "to": DECK}, cached_={"from": "wonDecks"}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    act("endClip"),
    act("emptyAction", svc=[
        var("roundIndex", S("inc", C("arg", "roundIndex"))),
        var("currentMinScore", S("getMinCurrentScore")),
    ]),
], check_win=True)

change_players = group("Change players", [
    act("emptyAction", svc=ROSTER_SVC + [
        var("leader", S("nextPlayer", C("playersList", "players"), C("playerId", "leader"))),
    ]),
], flags={"turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True})

game_loop = [
    tutorial_group,
    round_setup,
    trick_loop,
    score_round,
    award_trophies,
    round_results,
    play_again_vote,
    reset_scores,
    return_cones,
    return_tubs,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
# Transitions only fire at the trailing group, i.e. between rounds after End
# round has emptied every hand, cone and tub. The deck does not depend on the
# player count (hand size does, via cardsPerPlayer), so nothing is re-created.
spectator_to_player = [
    act("emptyAction", svc=[var("newPlayer", cached("waitingSpectator"))] + ROSTER_SVC),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
    SHOW_SECOND,
    VIDEOBOX_DECKS,
    LAYOUT,
]

player_to_spectator = [
    act("recallCards", preset={"deck": DECK}, cached_={"targets": "oldPlayer"}),
    act("moveCards", preset={"type": "deck", "to": CONES}, computed={"from": videobox_of(C("arg1", "oldPlayer"))}),
    act("emptyAction", svc=ROSTER_SVC),
    VIDEOBOX_DECKS,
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
            X("arg2", if_else(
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

# Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS), "strings; widget layouts:", WIDGET_LAYOUT)
