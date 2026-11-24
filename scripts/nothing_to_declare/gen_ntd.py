#!/usr/bin/env python3
"""Build game_jsons/nothing_to_declare.json - Nothing to Declare (Sheriff of Nottingham retheme).

Airport customs. Each round one player is the Customs Officer (red camera border, the officer badge in their
suitcase slot); everyone else is a traveler. One game = everyone is the Officer once (twice with 3 players).

A round:
  1. Swap     - every traveler at once plays 1-5 goods onto the discard pile, or the KEEP card, and refills to 6
                from the draw pile (a smart-parallel playCards into a hidden per-seat pile).
  2. Pack     - every traveler at once plays 1-5 goods FACE DOWN into their suitcase pile on the board.
  3. Declare  - every traveler clicks one of the four DECLARE piles (a legal souvenir). The count is the real
                number of cards, so it can't be a lie; the type can. The suitcase label says "Bo: 3 Chocolate".
                Bots (and anyone who times out) declare the legal souvenir they packed most of.
  4. Inspect  - the Officer clicks suitcases one at a time. The owner types a bribe (public, 0 = none, haggling
                out loud); the Officer plays OPEN IT or WAVE THROUGH from their hand.
                  waved through: the bribe changes hands; legal goods go face up onto the traveler's stand pile,
                                 contraband into a hidden smuggled pile; the bribe card shows in their
                                 video box while the Officer decides.
                  opened, honest: the Officer pays the traveler every card's fine.
                  opened, a lie:  the declared goods go through; the rest are confiscated to the discard pile
                                  and the traveler pays their fines.
  5. Round end - hands refill to 6 goods, the badge passes on.

Game end: the smuggled goods are revealed onto the stands; score = cash + the worth of every good on your
stand + the bonuses for most / second most of each legal souvenir (Sheriff's king and queen, with its tie rule).

Cuts approved by Ankit 2026-10-13: bribes are money only (promises are just talk), no drawing from the
discard pile, everyone is the Officer once (twice at 3 players), a fine you can't afford is capped at your
cash, no royal goods. Fixed roster (seats, stands and the Officer rotation are per player). One game, no
play-again vote (Old Money / Convoy convention for 15-30 minute games).

  python3 scripts/nothing_to_declare/gen_ntd.py
  python3 documentation/validate_game_json.py game_jsons/nothing_to_declare.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "ntd_images.json")))
OUT = os.path.join(REPO, "game_jsons", "nothing_to_declare.json")

SWAP_SECONDS = 30
PACK_SECONDS = 40
DECLARE_SECONDS = 25
PICK_SECONDS = 20
BRIBE_SECONDS = 30
VERDICT_SECONDS = 20
EFFECT_SECONDS = 3
STARTING_CASH = 50
HAND_SIZE = 6
RESTOCK_BELOW = 30         # draw pile below this -> the discards are shuffled back in
LAYOUT_PERCENT = 62
SEATS = 6                  # maxPlayers = the board's columns

AI_MODEL = "xiaomi/mimo-v2.6-flash"     # fast, non-thinking (Ousted / Lucky Letters)
AI_VISION_MODEL = "xiaomi/mimo-v2.6-pro"

# alias -> (display name, legal?, worth, fine); bonus (most, second) for the legal ones
GOODS = {
    "bears": ("Teddy Bears", True, 2, 2),
    "chocolate": ("Chocolate", True, 3, 3),
    "coffee": ("Coffee", True, 3, 3),
    "syrup": ("Maple Syrup", True, 4, 4),
    "eggs": ("Surprise Eggs", False, 6, 4),
    "cigars": ("Cuban Cigars", False, 7, 4),
    "lizards": ("Exotic Lizards", False, 8, 4),
    "fireworks": ("Fireworks", False, 9, 4),
}
BONUS = {"bears": (20, 10), "chocolate": (15, 10), "coffee": (15, 10), "syrup": (10, 5)}
GOOD_TYPES = list(GOODS)
LEGAL_TYPES = [k for k, v in GOODS.items() if v[1]]
CONTRA_TYPES = [k for k, v in GOODS.items() if not v[1]]
DECLARE_DECKS = ["dec_" + t for t in LEGAL_TYPES]
BAG_DECKS = [f"bag_{i}" for i in range(SEATS)]
STAND_DECKS = [f"stand_{i}" for i in range(SEATS)]
SWAP_DECKS = [f"swap_{i}" for i in range(SEATS)]
SMUG_DECKS = [f"smug_{i}" for i in range(SEATS)]   # contraband that got through, kept off the board
BRIBE_MAX = 150                                     # one bribe card per amount (gen_ntd_cards.py)
PAD_A = [f"pad_{i}" for i in range(SEATS)]
PAD_B = [f"pad_{i + SEATS}" for i in range(SEATS)]
ROW0 = ["supply", "discard"] + DECLARE_DECKS

TRANSPARENT = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"
CLAP = "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3"
MEDIA = "https://res.cloudinary.com/liars-club/"


# ── selector helpers (Old Money's) ──────────────────────────────────────────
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


def group(name, actions, skip=None, repeat=None, check_win=False, parallel=None):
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


def AND(*args):
    return S("logicalAND", *[{"name": f"arg{i + 1}", "type": a["type"], "value": a["value"]} for i, a in enumerate(args)])


def OR(*args):
    return S("logicalOR", *[{"name": f"arg{i + 1}", "type": a["type"], "value": a["value"]} for i, a in enumerate(args)])


def if_else(cond, then, other):
    return S("ifElse", cond, then, other)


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


def deck_cards(deck_param):
    return S("getDeckCards", deck_param)


def deck_len(deck_param):
    return S("listLength", X("list", deck_cards(deck_param)))


def field_list(list_param, field):
    """getObjectFieldList over a list param (C("list", var) or X("list", selector))."""
    return S("getObjectFieldList", list_param, P("field", field))


def count_in(list_var, values_var, len_var):
    """How many entries of cached list list_var are in cached list values_var (listsSubtract drops every match)."""
    return S("subtract", C("arg1", len_var),
             X("arg2", S("listLength", X("list", S("listsSubtract", C("list1", list_var), C("list2", values_var))))))


def obj_set_preset(obj, key_param, literal):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, P("value", literal))


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def one_list(param):
    return S("createList", param)


def min2(a, b):
    return S("minValue", X("list", S("createList", a, b)))


def max2(a, b):
    return S("maxValue", X("list", S("createList", a, b)))


def score_entry(keys, values):
    return S("createDict", P("keys", keys), X("values", S("createList", *values)))


def scores(*entries):
    return S("createList", *[X(f"arg{i + 1}", e) for i, e in enumerate(entries)])


def fmt(key, *args):
    """formatString with the template hoisted to strings.Default[key]."""
    return S("formatString", C("format", key), *[{"name": f"arg{i + 1}", "type": a["type"], "value": a["value"]}
                                                 for i, a in enumerate(args)])


def sound(alias, wait=False):
    return {"sounds.list": [f"soundboard.{alias}"], "sounds.waitForSoundEnd": wait}


def connected(player_var, seconds):
    return if_else(X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", player_var))),
                   P("thenValue", seconds), P("elseValue", 1))


def effect(alias, who_var, hold=EFFECT_SECONDS, skip=None):
    """Sound first on its own emptyAction, then the animation on the camera(s) with the hold inline."""
    out = [act("emptyAction", preset=sound(alias), cached_={"playList.0": "players"}, skip=skip),
           act("animateBox", preset={"animation": alias, "delay": hold}, cached_={"userIds": who_var}, skip=skip)]
    return out


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


AI_SUMMARY = (
    "Nothing to Declare is the board game Sheriff of Nottingham at an airport. Each round one player is the "
    "Customs Officer; the others are travelers who pack 1-5 goods face down in a suitcase and declare it as ONE "
    "legal souvenir (the count is always true, the type may be a lie). Legal souvenirs: Teddy Bears (worth $2, "
    "fine $2), Chocolate ($3, fine $3), Coffee ($3, fine $3), Maple Syrup ($4, fine $4). Contraband: Surprise "
    "Eggs ($6), Cuban Cigars ($7), Exotic Lizards ($8), Fireworks ($9), each fine $4. The Officer opens a "
    "suitcase or waves it through for a bribe. Opened and honest: the Officer pays the traveler every card's "
    "fine. Opened and lying: undeclared goods are confiscated and the traveler pays their fines. At the end "
    "money + goods on your stand + bonuses for having the most / second most of each legal souvenir wins.")
AI_SWAP_GOAL = ("Play KEEP to swap nothing, or play 1-5 goods you want to get rid of (they are replaced from the "
                "draw pile). Keep sets of one legal souvenir and any contraband; throw away odd singles.")
AI_PACK_GOAL = ("Pack 1-5 goods. Usually pack 2-4 copies of the ONE legal souvenir you hold most of; about a "
                "third of the time add 1 contraband card to smuggle it in. Never pack only contraband.")
AI_VERDICT_GOAL_FMT = ("Traveler ($1) declared ($2) and offers a $($3) bribe. Opening an honest suitcase costs you "
                       "its fines; catching a lie pays you. Big suitcases and a low bribe are suspicious: open "
                       "about one suitcase in three, and usually take a bribe of $4 or more.")
AI_BRIBE_HONEST = ("Your suitcase holds exactly what you declared, so an inspection would pay YOU. Offer 0, or "
                   "sometimes $1 to look nervous.")
AI_BRIBE_LIAR_FMT = ("Your suitcase hides goods you did not declare: if it is opened you lose them and pay $($1) "
                     "in fines. Offer a bribe smaller than what you would lose, about $($2), and never more "
                     "than the cash you have.")

STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Nothing to Declare!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Nothing to Declare",
    "tut1Text": "Each round one player is the <b>Customs Officer</b> (red border) and everyone else is a <b>traveler</b> "
                "bringing goods through the airport. Everyone starts with <b>$50</b>. The richest player at the end "
                "wins: your cash, plus what everything on your stand is worth, plus bonuses. Everyone takes a turn "
                "as the Officer.",
    "tut2Header": "Swap, then pack your suitcase",
    "tut2Text": "First, swap: play up to 5 goods you don't want (they are replaced from the draw pile), or play "
                "<b>KEEP</b>. Then pack <b>1 to 5 goods face down</b> in your suitcase. Legal souvenirs are "
                "cheap and safe. <b>Contraband</b> is worth much more - but you can never declare it.",
    "tut3Header": "Declare it",
    "tut3Text": "Click ONE souvenir pile on the board to declare your suitcase. The number is filled in for you and "
                "is always true; the <b>type can be a lie</b>.<br/><br/>Example: Bo packs 2 Chocolate and 1 Cuban "
                "Cigars, then declares <b>3 Chocolate</b>.",
    "tut4Header": "Bribes and the Officer",
    "tut4Text": "The Officer picks suitcases one at a time. Before each verdict its owner can type a <b>bribe</b> - "
                "haggle out loud! The bribe shows as a card in your video box. Then the Officer plays <b>WAVE "
                "THROUGH</b> (takes the bribe; legal goods go face up onto your stand, contraband is smuggled in "
                "secretly) or <b>OPEN IT</b> (no bribe is paid). Only you can look inside your own suitcase.",
    "tut5Header": "Opened!",
    "tut5Text": "<b>Honest suitcase:</b> the Officer pays you every card's fine.<br/><b>A lie:</b> the goods you "
                "declared still go through, the rest are confiscated and you pay their fines.<br/><br/>Example: "
                "the Officer opens Bo's \"3 Chocolate\". The 2 Chocolate go to his stand, the Cigars are "
                "confiscated and Bo pays the Officer <b>$4</b>.",
    "tut6Header": "Scoring",
    "tut6Text": "After the last round the smuggled goods are revealed. Score = cash + the worth of every good on "
                "your stand + <b>bonuses</b> for having the most and second most of each legal souvenir (shown "
                "on the declare piles). The price list in your hand (and the Price list cheat sheet) has every "
                "worth and fine. Hover any card or pile to see it bigger.",
    "supplyLabel": "Draw pile",
    "discardLabel": "Discards",
    "declareLabels": {"dec_" + t: "%s $%d" % (GOODS[t][0], GOODS[t][2]) for t in LEGAL_TYPES},
    "seatNameLabel": "($1)",
    "officerLabel": "($1): Officer",
    "packedLabel": "($1): ($2) packed",
    "nothingPackedLabel": "($1): nothing packed",
    "declaredLabel": "($1): ($2) ($3)",
    "waveLabel": "($1): waved through",
    "waveBribeLabel": "($1): through, $($2) bribe",
    "honestLabel": "($1): honest, +$($2)",
    "bustedLabel": "($1): busted, -$($2)",
    "goodNames": {t: GOODS[t][0] for t in GOODS},
    "roundLog": "Round ($1) of ($2): ($3) is the Customs Officer",
    "swapPrompt": "Swap: play 1-5 goods you don't want, or KEEP to swap nothing.",
    "packPrompt": "Pack your suitcase: 1 to 5 goods, face down. You will declare it as ONE legal souvenir.",
    "declarePrompt": "Declare your suitcase: click the ONE souvenir you claim it holds. The number is always the real count.",
    "pickPrompt": "($1), click the suitcase you want to deal with next.",
    "bribeTitle": "Bribe",
    "bribePrompt": "($1), talk ($2) out of opening your ($3) ($4). Offer a bribe (0 = none). You have $($5).",
    "verdictPrompt": "($1): ($2) declared ($3) ($4) and offers $($5). OPEN IT or WAVE THROUGH?",
    "revealLog": "The smuggled goods come out!",
    # after an opened suitcase's animations: what went through and what was confiscated (Ankit 2026-10-13)
    "openHonestHeader": "($1)'s suitcase is honest!",
    "openHonestText": "Declared <b>($1) ($2)</b> - and that's exactly what was inside.<br/>Through to ($3)'s stand: "
                      "<b>($1) ($2)</b><br/>($4) pays ($3) <b>$($5)</b> in fines.",
    "openBustHeader": "($1) was smuggling!",
    "openBustText": "Declared <b>($1) ($2)</b>.<br/>Through to ($3)'s stand: <b>($4)</b><br/>Confiscated: "
                    "<b>($5)</b><br/>($3) pays ($6) <b>$($7)</b> in fines.",
    "countName": "($1) ($2)",
    "nothingWord": "nothing",
    "bonusLine": "<b>($1)</b>: most ($2) +$($3)($4)<br/>",
    "bonusSecond": ", second ($1) +$($2)",
    "bonusNobody": "<b>($1)</b>: nobody<br/>",
    "resultLine": "<b>($1)</b>: $($2) cash + $($3) goods + $($4) bonus = <b>$($5)</b><br/>",
    "resultsHeader": "($1) wins!",
    "resultsShareHeader": "($1) share the win!",
    "resultsSplit": "($1)<br/>($2)",
    "emptyTag": "",
    "clipTitle": "Nothing to Declare",
    "secondScoreFormat": "($1) 🤫",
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
    "keep": {"url": IMG["keep"]},
    "open": {"url": IMG["open"]},
    "wave": {"url": IMG["wave"]},
    "declare_bears": {"url": IMG["declare_bears"]},
    "transparent": {"url": TRANSPARENT},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}
for _t in GOODS:
    images[_t] = {"url": IMG[_t]}

game_init = {
    "aiBotModel": AI_MODEL,
    "aiBotVisionModel": AI_VISION_MODEL,
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": False,
    "allowPlayerBecomeSpectator": False,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 3,
    "maxPlayers": SEATS,
    "preferredPlayersQnt": [4, 5],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 25,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone for themselves.",
                "color": "#14243f", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Bring your goods through customs - and maybe a little contraband.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": True,
        }
    ],
    "rolesPreset": {},
    "images": images,
    # the price list, also a card in every hand (Ankit 2026-10-13)
    "cheatsheet": {"label": "Price list", "image": IMG["cheatsheet"]},
    "strings": {"Default": STRINGS},
    "animations": {a: MEDIA + "raw/upload/animations/nothing_to_declare/%s.json" % a
                   for a in ("officer", "packed", "waved", "bribe", "honest", "busted", "reveal", "winner")},
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            # Ankit saying "discard phase" (Knockout's), right after the reminder in the swap (Ankit 2026-10-13)
            "discard_phase": "https://res.cloudinary.com/liars-club/video/upload/audio/discard.mp3",
            "clap": CLAP,
            **{a: MEDIA + "video/upload/audio/nothing_to_declare/%s.mp3" % a
               for a in ("officer", "packed", "declared", "opened", "waved", "bribe", "honest", "busted", "reveal")},
        }
    },
}

visual_settings = {
    "backgroundColor": "#f4f1e8",
    "textColor": "#14243f",
    "borderColor": "#d6aa2c",
    "increaseHandHeight": True,
    "cardHandBackgroundImage": IMG["board"],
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
    var("playAgain", True),
    var("gameOver", False),
    var("roundIdx", 0),
    var("startingCash", STARTING_CASH),
    var("handSize", HAND_SIZE),
    var("restockBelow", RESTOCK_BELOW),
    var("seats", SEATS),
    var("goodTypes", GOOD_TYPES),
    var("legalTypes", LEGAL_TYPES),
    var("contraTypes", CONTRA_TYPES),
    var("goodSuits", ["legal", "contraband"]),
    var("swapPlayable", GOOD_TYPES + ["keep"]),
    var("verdictPlayable", ["open", "wave"]),
    var("verdictTypes", ["open", "wave"]),
    var("keepList", ["keep"]),
    var("guideList", ["guide"]),
    var("declareDecks", DECLARE_DECKS),
    var("declToType", {"dec_" + t: t for t in LEGAL_TYPES}),
    var("fineOf", {t: GOODS[t][3] for t in GOODS}),
    var("bagDecks", BAG_DECKS),
    var("standDecks", STAND_DECKS),
    var("swapDecks", SWAP_DECKS),
    var("padA", PAD_A),
    var("padB", PAD_B),
    var("smugDecks", SMUG_DECKS),
    var("bribeMax", BRIBE_MAX),
    var("row0", ROW0),
    var("money", {}),
    var("bonus", {}),
    var("bagOwner", {}),
    var("bagN", {}),
    var("bestDecl", {}),
    var("decl", {}),
    var("pendingBags", []),
    var("swTypes", []),
    var("bonusText", ""),
    var("resultsText", ""),
    var("finalWinners", []),
] + [var("cnt_" + t, {}) for t in LEGAL_TYPES]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": S("formatString", C("format", "welcomeText"),
                        X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote - the validator-approved hoisted form of the enigma one (Old Money / Shark / Expired);
# the "Everybody!" comparison stays literal.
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
SHOW_SECOND = act("showScore", preset={"secondScore": True, "order": "highest"},
                  cached_={"from": "players", "to": "players", "format": "secondScoreFormat"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})
IMAGES_ROW = act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]})


def pool(set_name, custom, **extra):
    return act("createDeck", preset={"name": "nothing_to_declare_cards", "set": set_name, "customName": custom,
                                     **extra})


before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    IMAGES_ROW,
    pool("goods", "supply", public=True, facedown=True, counter=True, cardback="cardback"),
    pool("keep", "keep_pool"),
    pool("verdict", "verdict_pool"),
    pool("guide", "guide_pool"),
    pool("badge", "badge_pool"),
] + [
    pool("declare_" + t, "dec_" + t, public=True, enlargeOnHover=True)
    for t in LEGAL_TYPES
] + [
    act("createCustomDeck", preset={"name": "discard", "public": True, "counter": True, "inspectDeck": True,
                                    "enlargeOnHover": True, "emptyImage": IMG["discard_empty"]}),
    act("createCustomDeck", preset={"name": "hold"}),
    act("createCustomDeck", preset={"name": "verdict_pile"}),
] + [
    # suitcases: face-down plays and a counter (the honest count). Never hover-enlarged; inspectable by their owner
    # only (Ankit 2026-10-13) - the "Seats" group sets the inspector before switching inspection on
    act("createCustomDeck", preset={"name": d, "public": True, "counter": True, "cardback": "cardback",
                                    "emptyImage": IMG["bag_empty"]})
    for d in BAG_DECKS
] + [
    # contraband that got through: off the board, revealed onto the stand at the end (Ankit 2026-10-13)
    act("createCustomDeck", preset={"name": d, "facedown": True})
    for d in SMUG_DECKS
] + [
    # bribe cards $0-$150: one goes face up into the traveler's video box for the verdict, then to bribe_spent
    pool("bribes", "bribe_pool"),
    act("createCustomDeck", preset={"name": "bribe_spent"}),
] + [
    act("createCustomDeck", preset={"name": d, "public": True, "counter": True, "inspectDeck": True,
                                    "enlargeOnHover": True, "emptyImage": IMG["stand_empty"]})
    for d in STAND_DECKS
] + [
    act("createCustomDeck", preset={"name": d})
    for d in SWAP_DECKS
] + [
    act("createCustomDeck", preset={"name": d, "public": True, "emptyImage": TRANSPARENT})
    for d in PAD_A + PAD_B
] + [
    # the video box shows the bribe on offer (face up)
    act("createVideoboxDecks", preset={"cardback": "cardback"}, cached_={"players": "players"}),
    SHOW_SCORE,
    SHOW_SECOND,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
SKIP_UNLESS_OVER = [NOT(C("arg", "gameOver"))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
REPEAT_TRAVELERS = {"qnt": cached("numTravelers")}
P_AT_INDEX = var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex")))
P_NAME = var("pName", name_of(C("id", "p")))
P_SEAT = var("pSeat", S("indexOf", C("list", "players"), C("element", "p")))
T_AT_INDEX = var("tp", S("selectElement", C("list", "travelers"), C("index", "repeatIndex")))
T_SEAT = var("tSeat", S("indexOf", C("list", "players"), C("element", "tp")))
T_NAME = var("tName", name_of(C("id", "tp")))
T_LIST = var("tList", one_list(C("arg1", "tp")))


def tut(header, text, image=None, images=None, duration=28):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images:
        preset["images"] = images
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 25},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", images=["bears", "chocolate", "eggs", "keep"]),
    tut("tut3Header", "tut3Text", images=["chocolate", "chocolate", "cigars"]),
    tut("tut4Header", "tut4Text", images=["wave", "open"]),
    tut("tut5Header", "tut5Text", images=["chocolate", "chocolate", "cigars"], duration=30),
    tut("tut6Header", "tut6Text", images=["guide", "declare_bears"], duration=30),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

setup_board = group("Setup board", [
    LAYOUT,
    act("emptyAction", svc=[
        var("padN", S("subtract", C("arg1", "seats"), C("arg2", "numPlayers"))),
        var("seatBags", S("sublist", C("list", "bagDecks"), P("start", 0), C("end", "numPlayers"))),
        var("seatStands", S("sublist", C("list", "standDecks"), P("start", 0), C("end", "numPlayers"))),
        # 3 players: two full rows - suitcases and stands share the second row (Ankit 2026-10-13);
        # 4-6 players: suitcases row, stands row, each padded to 6
        var("twoRows", eq(C("arg1", "numPlayers"), P("arg2", 3))),
        var("widgetDecks", S("ifElse", C("condition", "twoRows"),
                             X("thenValue", S("concat", C("list1", "row0"), C("list2", "seatBags"), C("list3", "seatStands"))),
                             X("elseValue", S("concat", C("list1", "row0"), C("list2", "seatBags"),
                                              X("list3", S("sublist", C("list", "padA"), P("start", 0), C("end", "padN"))),
                                              C("list4", "seatStands"),
                                              X("list5", S("sublist", C("list", "padB"), P("start", 0), C("end", "padN"))))))),
        var("widgetDims", S("ifElse", C("condition", "twoRows"), P("thenValue", [2, SEATS]), P("elseValue", [3, SEATS]))),
        # everyone is the Officer once; twice with 3 players
        var("totalRounds", S("ifElse", X("condition", eq(C("arg1", "numPlayers"), P("arg2", 3))),
                             P("thenValue", 6), C("elseValue", "numPlayers"))),
        var("startIdx", S("indexOf", C("list", "players"),
                          X("element", S("selectElement", X("list", S("shuffleList", C("list", "players"))), P("index", 0))))),
    ]),
    act("createGenericCardWidget",
        preset={"ratio": "0.77", "cardback": "cardback", "backgroundImage": IMG["board"]},
        cached_={"decks": "widgetDecks", "dimensions": "widgetDims"}),
    act("setDeckLabel", preset={"deck": "supply"}, cached_={"label": "supplyLabel"}),
    act("setDeckLabel", preset={"deck": "discard"}, cached_={"label": "discardLabel"}),
] + [
    act("setDeckLabel", preset={"deck": d}, computed={"label": obj_get("declareLabels", P("value", d), "")})
    for d in DECLARE_DECKS
] + [
    act("shuffleDeck", preset={"deck": "supply"}),
    act("dealDeck", preset={"deck": "supply", "qnt": HAND_SIZE, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("dealDeck", preset={"deck": "guide_pool", "qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
    act("updateScore", computed={"scores": scores(score_entry(["list", "score"], [C("arg1", "players"),
                                                                                C("arg2", "startingCash")]))}),
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)

# per seat: the owner of each suitcase, the stand label, $50 cash
label_seats = group("Seats", [
    act("emptyAction", svc=[
        P_AT_INDEX, P_NAME,
        var("pBag", S("selectElement", C("list", "bagDecks"), C("index", "repeatIndex"))),
        var("pStand", S("selectElement", C("list", "standDecks"), C("index", "repeatIndex"))),
        var("bagOwner", obj_set_cached("bagOwner", C("fieldName", "pBag"), "p")),
        var("money", obj_set_cached("money", C("fieldName", "p"), "startingCash")),
        var("bonus", obj_set_preset("bonus", C("fieldName", "p"), 0)),
    ]),
    act("setDeckLabel", cached_={"deck": "pStand", "label": "pName"}),
    act("setDeckLabel", cached_={"deck": "pBag", "label": "pName"}),
    # your own suitcase: only you can look inside it (an empty inspector list would mean everyone, so the
    # inspector is set first)
    act("setDeckInspectors", cached_={"deck": "pBag"}, computed={"inspectors": one_list(C("arg1", "p"))}),
    act("setInspectDeck", preset={"inspectDeck": True}, cached_={"deck": "pBag"}),
], skip=SKIP_AFTER_FIRST_LOOP, repeat=REPEAT_PLAYERS)

round_start = group("Round start", [
    act("emptyAction", svc=[
        var("officerIdx", S("remainder", X("arg1", S("add", C("arg1", "startIdx"), C("arg2", "roundIdx"))),
                            C("arg2", "numPlayers"))),
        var("officer", S("selectElement", C("list", "players"), C("index", "officerIdx"))),
        var("officerList", one_list(C("arg1", "officer"))),
        var("officerName", name_of(C("id", "officer"))),
        var("officerBag", S("selectElement", C("list", "bagDecks"), C("index", "officerIdx"))),
        var("travelers", S("listsSubtract", C("list1", "players"), C("list2", "officerList"))),
        var("numTravelers", S("listLength", C("list", "travelers"))),
        var("roundNum", S("inc", C("arg", "roundIdx"))),
        var("pendingBags", []),
        var("tSwapD", {}),
        var("tBagD", {}),
        var("tSingle", {}),
        var("tSwapDur", {}),
        var("tPackDur", {}),
        var("bagN", {}),
        var("bestDecl", {}),
        var("decl", {}),
    ]),
    act("removeAllHighlights"),
    act("highlightPlayers", preset={"color": "red"}, cached_={"listOfPlayers": "officerList"}),
    act("moveCards", preset={"type": "deck", "from": "badge_pool", "qnt": 1, "facedown": False},
        cached_={"to": "officerBag"}),
    act("setDeckLabel", cached_={"deck": "officerBag"}, computed={"label": fmt("officerLabel", C("a", "officerName"))}),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True}, cached_={"to": "players"},
        computed={"header": fmt("roundLog", C("a", "roundNum"), C("b", "totalRounds"), C("c", "officerName"))}),
    *effect("officer", "officerList"),
])

# per traveler: the dicts the parallel blocks read, keyed by branch index (Ousted's form)
def put(dict_var, value_sel):
    return S("setCachedObjectFieldValue", P("objectName", dict_var), C("fieldName", "repeatIndex"), X("value", value_sel))


traveler_setup = group("Travelers", [
    act("emptyAction", svc=[
        T_AT_INDEX, T_SEAT,
        var("tSwapD", put("tSwapD", S("selectElement", C("list", "swapDecks"), C("index", "tSeat")))),
        var("tBagD", put("tBagD", S("selectElement", C("list", "bagDecks"), C("index", "tSeat")))),
        var("tSingle", put("tSingle", one_list(C("arg1", "tp")))),
        var("tSwapDur", put("tSwapDur", connected("tp", SWAP_SECONDS))),
        var("tPackDur", put("tPackDur", connected("tp", PACK_SECONDS))),
    ]),
], repeat=REPEAT_TRAVELERS)

ME = S("selectElement", C("list", "travelers"), C("index", "spaIndex"))


def branch(dict_var, default):
    return S("getCachedObjectValue", P("objectName", dict_var), C("value", "spaIndex"), default)


deal_keep = group("Deal KEEP", [
    act("dealDeck", preset={"deck": "keep_pool", "qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "travelers"}),
])

swap = group("Swap", [
    act("playCards",
        # reminder, then "discard phase" (playList.0 plays every sound in the list, in order - Knockout's discard)
        preset={"minCards": 1, "maxCards": 5, "playable": "availableCards",
                "sounds.list": ["soundboard.reminder", "soundboard.discard_phase"], "sounds.waitForSoundEnd": True,
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_SUMMARY, "aiBotContext.goal": AI_SWAP_GOAL},
        cached_={"notification": "swapPrompt", "playableInclude.cards": "swapPlayable"},
        computed={
            "actor": ME,
            "target": branch("tSwapD", P("defaultValue", "hold")),
            "playList.0": branch("tSingle", C("defaultValue", "officerList")),
            "duration": branch("tSwapDur", P("defaultValue", SWAP_SECONDS)),
        },
        post={"handler": "playOneCardByName", "params": [P("name", "keep")]}),
], parallel={"type": "smart", "qnt": cached("numTravelers")})

SKIP_NO_THROW = [eq(C("arg1", "nThrown"), P("arg2", 0))]
swap_settle = group("Swap settle", [
    act("emptyAction", svc=[
        T_AT_INDEX, T_SEAT, T_LIST,
        var("swapD", S("selectElement", C("list", "swapDecks"), C("index", "tSeat"))),
        var("swTypes", field_list(X("list", deck_cards(C("deck", "swapD"))), "type")),
        var("keepIn", S("contains", C("list", "swTypes"), P("element", "keep"))),
        var("nThrown", S("listLength", X("list", S("listsSubtract", C("list1", "swTypes"), C("list2", "keepList"))))),
    ]),
    act("moveCards", skip=SKIP_NO_THROW, preset={"type": "deck", "to": "discard", "facedown": False},
        cached_={"from": "swapD", "cardType": "goodTypes"}),
    act("moveCards", skip=[NOT(C("arg", "keepIn"))], preset={"type": "deck", "to": "keep_pool", "cardType": "keep"},
        cached_={"from": "swapD"}),
    # the draw pile running low: the discards are shuffled back in
    act("emptyAction", svc=[var("restock", S("lessThan", X("arg1", deck_len(P("deck", "supply"))), C("arg2", "nThrown")))]),
    act("moveCards", skip=[NOT(C("arg", "restock"))],
        preset={"type": "deck", "from": "discard", "to": "supply", "facedown": True}),
    act("shuffleDeck", skip=[NOT(C("arg", "restock"))], preset={"deck": "supply"}),
    act("dealDeck", skip=SKIP_NO_THROW, preset={"deck": "supply", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "tList"},
        computed={"qnt": min2(C("arg1", "nThrown"), X("arg2", deck_len(P("deck", "supply"))))}),
], repeat=REPEAT_TRAVELERS)

return_keep = group("Return KEEP", [
    act("recallCards", preset={"deck": "keep_pool", "type": "keep"}, cached_={"targets": "travelers"}),
])

pack = group("Pack", [
    act("playCards",
        preset={"minCards": 1, "maxCards": 5, "playable": "availableCards", "facedown": True, **sound("reminder"),
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_SUMMARY, "aiBotContext.goal": AI_PACK_GOAL},
        cached_={"notification": "packPrompt", "playableInclude.cards": "goodTypes"},
        computed={
            "actor": ME,
            "target": branch("tBagD", P("defaultValue", "hold")),
            "playList.0": branch("tSingle", C("defaultValue", "officerList")),
            "duration": branch("tPackDur", P("defaultValue", PACK_SECONDS)),
        },
        post={"handler": "playOneRandomCard"}),
], parallel={"type": "smart", "qnt": cached("numTravelers")})


def count_type(types_var, t, len_var):
    return S("subtract", C("arg1", len_var),
             X("arg2", S("listLength", X("list", S("listsSubtract", C("list1", types_var), P("list2", [t]))))))


# per traveler: what went in (a timed-out random play can be the price list - it goes back to the hand), the
# count, and the legal souvenir they packed most of (what a bot or a time-out declares)
pack_settle = group("Pack settle", [
    act("emptyAction", svc=[
        T_AT_INDEX, T_SEAT, T_NAME, T_LIST,
        var("tBag", S("selectElement", C("list", "bagDecks"), C("index", "tSeat"))),
        var("guideIn", S("contains", X("list", field_list(X("list", deck_cards(C("deck", "tBag"))), "type")), P("element", "guide"))),
    ]),
    act("moveCards", skip=[NOT(C("arg", "guideIn"))], preset={"type": "deck", "to": "hold", "cardType": "guide"},
        cached_={"from": "tBag"}),
    act("dealDeck", skip=[NOT(C("arg", "guideIn"))], preset={"deck": "hold", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "tList"}),
    act("emptyAction", svc=[
        var("bTypes", field_list(X("list", deck_cards(C("deck", "tBag"))), "type")),
        var("bN", S("listLength", C("list", "bTypes"))),
        var("bagN", obj_set_cached("bagN", C("fieldName", "tp"), "bN")),
        var("legalCounts", S("createList", *[X(f"arg{i + 1}", count_type("bTypes", t, "bN")) for i, t in enumerate(LEGAL_TYPES)])),
        var("bestDecl", obj_set("bestDecl", C("fieldName", "tp"),
                                S("selectElement", C("list", "legalTypes"),
                                  X("index", S("maxIndex", C("list", "legalCounts")))))),
        var("pendingBags", S("ifElse", X("condition", gt(C("arg1", "bN"), P("arg2", 0))),
                             X("thenValue", S("append", C("list", "pendingBags"), C("element", "tBag"))),
                             C("elseValue", "pendingBags"))),
    ]),
    act("setDeckLabel", cached_={"deck": "tBag"},
        computed={"label": S("ifElse", X("condition", gt(C("arg1", "bN"), P("arg2", 0))),
                             X("thenValue", fmt("packedLabel", C("a", "tName"), C("b", "bN"))),
                             X("elseValue", fmt("nothingPackedLabel", C("a", "tName"))))}),
], repeat=REPEAT_TRAVELERS)

packed_fx = group("Packed", effect("packed", "travelers", hold=2))

# humans click a declare pile at once; a bot's click is ignored (it declares what it packed most of)
declare = group("Declare", [
    act("emptyAction", svc=[
        var("humanTravelers", S("intersect", C("list1", "travelers"), X("list2", S("allHumanPlayers")))),
        var("noHumanTravelers", eq(X("arg1", S("listLength", C("list", "humanTravelers"))), P("arg2", 0))),
    ]),
    act("selectCentralWidgetDeck", skip=[cached("noHumanTravelers")],
        preset={"duration": DECLARE_SECONDS, "defaultSelect": "dec_bears", "pulse": True, "privatePrompt": False,
                **sound("reminder")},
        cached_={"actors": "humanTravelers", "decks": "declareDecks", "question": "declarePrompt",
                 "playList.0": "humanTravelers"},
        svc=[
            var("staleResult", S("contains", X("list", S("allPlayers")),
                                 X("element", S("formatString", P("format", "($1)"), C("arg1", "lastActionResult"))))),
            var("clickRes", S("ifElse", C("condition", "staleResult"), P("thenValue", {}), C("elseValue", "lastActionResult"))),
        ]),
    act("emptyAction", skip=[NOT(C("arg", "noHumanTravelers"))], svc=[var("clickRes", {})]),
])

declare_read = group("Read declarations", [
    act("emptyAction", svc=[
        T_AT_INDEX, T_SEAT, T_NAME,
        var("tBag", S("selectElement", C("list", "bagDecks"), C("index", "tSeat"))),
        var("tN", obj_get("bagN", C("value", "tp"))),
        var("choice", S("formatString", P("format", "($1)"),
                        X("arg1", obj_get("clickRes", C("value", "tp"), "")))),
        var("validChoice", AND(X("arg1", S("contains", C("list", "declareDecks"), C("element", "choice"))),
                               X("arg2", NOT(X("arg", S("contains", X("list", S("allRobotPlayers")), C("element", "tp"))))))),
        var("tDecl", S("ifElse", C("condition", "validChoice"),
                       X("thenValue", obj_get("declToType", C("value", "choice"), "bears")),
                       X("elseValue", obj_get("bestDecl", C("value", "tp"), "bears")))),
        var("decl", obj_set_cached("decl", C("fieldName", "tp"), "tDecl")),
        var("tDeclName", obj_get("goodNames", C("value", "tDecl"), "")),
    ]),
    act("setDeckLabel", skip=[eq(C("arg1", "tN"), P("arg2", 0))], cached_={"deck": "tBag"},
        computed={"label": fmt("declaredLabel", C("a", "tName"), C("b", "tN"), C("c", "tDeclName"))}),
], repeat=REPEAT_TRAVELERS)

declared_fx = group("Declared", [
    act("emptyAction", preset={**sound("declared"), "delay": 1}, cached_={"playList.0": "players"}),
    # the Officer's two verdict cards, for the whole inspection
    act("dealDeck", preset={"deck": "verdict_pool", "qnt": 2, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "officerList"}),
])

# ── inspection loop: one suitcase per pass ──────────────────────────────────
SKIP_NONE = [cached("noPending")]
pick = group("Pick a suitcase", [
    act("emptyAction", svc=[
        var("noPending", eq(X("arg1", S("listLength", C("list", "pendingBags"))), P("arg2", 0))),
        var("pickDefault", S("selectElement", X("list", S("append", C("list", "pendingBags"), P("element", "bag_0"))),
                             P("index", 0))),
    ]),
    act("selectCentralWidgetDeck", skip=SKIP_NONE,
        preset={"pulse": True, "privatePrompt": False, **sound("reminder")},
        cached_={"actors": "officerList", "decks": "pendingBags", "defaultSelect": "pickDefault",
                 "playList.0": "officerList"},
        computed={"question": fmt("pickPrompt", C("a", "officerName")),
                  "duration": connected("officer", PICK_SECONDS)},
        svc=[
            var("staleResult", S("contains", X("list", S("allPlayers")),
                                 X("element", S("formatString", P("format", "($1)"), C("arg1", "lastActionResult"))))),
            var("clickRes", S("ifElse", C("condition", "staleResult"), P("thenValue", {}), C("elseValue", "lastActionResult"))),
        ]),
    act("emptyAction", skip=SKIP_NONE, svc=[
        var("picked", S("formatString", P("format", "($1)"), X("arg1", obj_get("clickRes", C("value", "officer"), "")))),
        var("curBag", S("ifElse", X("condition", S("contains", C("list", "pendingBags"), C("element", "picked"))),
                        C("thenValue", "picked"), C("elseValue", "pickDefault"))),
        var("curBagList", one_list(C("arg1", "curBag"))),
        var("curT", obj_get("bagOwner", C("value", "curBag"), "")),
        var("curTList", one_list(C("arg1", "curT"))),
        var("curName", name_of(C("id", "curT"))),
        var("curSeat", S("indexOf", C("list", "players"), C("element", "curT"))),
        var("curStand", S("selectElement", C("list", "standDecks"), C("index", "curSeat"))),
        var("curVideobox", videobox_of(C("arg1", "curT"))),
        var("curSmug", S("selectElement", C("list", "smugDecks"), C("index", "curSeat"))),
        var("curDecl", obj_get("decl", C("value", "curT"), "bears")),
        # the suitcase and the souvenir pile it claims, both highlighted while it's dealt with (Ankit 2026-10-13)
        var("curHighlight", S("createList", C("arg1", "curBag"),
                              X("arg2", S("formatString", P("format", "dec_($1)"), C("arg1", "curDecl"))))),
        var("curDeclList", one_list(C("arg1", "curDecl"))),
        var("curDeclName", obj_get("goodNames", C("value", "curDecl"), "")),
        var("curN", obj_get("bagN", C("value", "curT"))),
        var("curMoney", obj_get("money", C("value", "curT"))),
        var("offMoney", obj_get("money", C("value", "officer"))),
    ]),
    act("emptyAction", skip=SKIP_NONE, svc=[
        var("curCards", deck_cards(C("deck", "curBag"))),
        var("curTypes", field_list(C("list", "curCards"), "type")),
        var("curTypesLen", S("listLength", C("list", "curTypes"))),
    ]),
    act("emptyAction", skip=SKIP_NONE, svc=[
        var("matchN", count_in("curTypes", "curDeclList", "curTypesLen")),
        var("contraN", count_in("curTypes", "contraTypes", "curTypesLen")),
        var("legalN", count_in("curTypes", "legalTypes", "curTypesLen")),
        var("honest", eq(C("arg1", "matchN"), C("arg2", "curN"))),
        var("totalFine", S("sumAllElementsList", X("list", field_list(C("list", "curCards"), "penalty")))),
        var("declFine", obj_get("fineOf", C("value", "curDecl"))),
        var("liarFine", S("subtract", C("arg1", "totalFine"),
                          X("arg2", S("multiply", C("arg1", "matchN"), C("arg2", "declFine"))))),
        var("botBribeGuess", S("floor", X("arg", S("divide", C("arg1", "liarFine"), P("arg2", 2))))),
    ]),
    act("highlightDecks", skip=SKIP_NONE, preset={"color": "gold"}, cached_={"decks": "curHighlight"}),
])

bribe = group("Bribe", [
    act("removeWidget", skip=SKIP_NONE, preset={"id": "GenericCardWidget"}),
    act("changeLayout", skip=SKIP_NONE, preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50}),
    act("createInput", skip=SKIP_NONE,
        preset={"type": "number", "terminationCondition": "get_all_values", "scope": "player", "private": False,
                "defaultValue": 0, **sound("reminder"),
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_SUMMARY},
        cached_={"actors": "curTList", "title": "bribeTitle", "playList.0": "curTList"},
        computed={
            "question": fmt("bribePrompt", C("a", "curName"), C("b", "officerName"), C("c", "curN"),
                            C("d", "curDeclName"), C("e", "curMoney")),
            "duration": connected("curT", BRIBE_SECONDS),
            "aiBotContext.goal": S("ifElse", C("condition", "honest"), C("thenValue", "aiBribeHonest"),
                                   X("elseValue", fmt("aiBribeLiar", C("a", "liarFine"), C("b", "botBribeGuess")))),
        },
        svc=[
            var("bribeRes", cached("lastActionResult")),
        ]),
    act("emptyAction", skip=SKIP_NONE, svc=[
        var("bribeOffer", S("floor", X("arg", obj_get("bribeRes", C("value", "curT"))))),
        var("bribeAmt", max2(P("arg1", 0),
                             X("arg2", S("minValue", X("list", S("createList", C("arg1", "bribeOffer"), C("arg2", "curMoney"),
                                                                 C("arg3", "bribeMax"))))))),
        var("bribed", gt(C("arg1", "bribeAmt"), P("arg2", 0))),
        var("bribeCard", one_list(X("arg1", S("formatString", P("format", "bribe_($1)"), C("arg1", "bribeAmt"))))),
        var("spentBribes", deck_len(P("deck", "bribe_spent"))),
    ]),
    act("restoreWidget", skip=SKIP_NONE, preset={"id": "GenericCardWidget"}),
    act("changeLayout", skip=SKIP_NONE, preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT}),
    act("highlightDecks", skip=SKIP_NONE, preset={"color": "gold"}, cached_={"decks": "curHighlight"}),
    # the bribe on offer: a card with the amount, face up in the traveler's video box (Ankit 2026-10-13)
    act("moveCards", skip=SKIP_NONE + [eq(C("arg1", "spentBribes"), P("arg2", 0))],
        preset={"type": "deck", "from": "bribe_spent", "to": "bribe_pool"}),
    act("moveCards", skip=SKIP_NONE, preset={"type": "deck", "from": "bribe_pool", "facedown": False},
        cached_={"to": "curVideobox", "cardNames": "bribeCard"}),
])

verdict = group("Verdict", [
    act("playCards", skip=SKIP_NONE,
        preset={"oneClick": True, "playable": "availableCards", "target": "verdict_pile", **sound("reminder"),
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_SUMMARY},
        cached_={"actor": "officer", "playableInclude.cards": "verdictPlayable", "playList.0": "officerList"},
        computed={
            "notification": fmt("verdictPrompt", C("a", "officerName"), C("b", "curName"), C("c", "curN"),
                                 C("d", "curDeclName"), C("e", "bribeAmt")),
            "duration": connected("officer", VERDICT_SECONDS),
            "aiBotContext.goal": S("formatString", C("format", "aiVerdictGoal"), C("arg1", "curName"),
                                   X("arg2", S("formatString", P("format", "($1) ($2)"), C("arg1", "curN"),
                                               C("arg2", "curDeclName"))),
                                   C("arg3", "bribeAmt")),
        },
        post={"handler": "playOneCardByName", "params": [P("name", "wave")]},
        svc=[
            var("verdictType", S("getCardField", C("cardId", "lastActionResult.cards.0"), P("field", "type"))),
            var("isOpen", eq(X("arg1", S("formatString", P("format", "($1)"), C("arg1", "verdictType"))), P("arg2", "open"))),
        ]),
    act("dealDeck", skip=SKIP_NONE, preset={"deck": "verdict_pile", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "officerList"}),
])

SKIP_NOT_WAVE = [cached("noPending"), cached("isOpen")]
resolve_wave = group("Waved through", [
    act("emptyAction", svc=[
        var("money", obj_set("money", C("fieldName", "curT"), S("subtract", C("arg1", "curMoney"), C("arg2", "bribeAmt")))),
        ]),
    act("emptyAction", svc=[
        var("money", obj_set("money", C("fieldName", "officer"), S("add", C("arg1", "offMoney"), C("arg2", "bribeAmt")))),
    ]),
    act("moveCards", skip=[eq(C("arg1", "legalN"), P("arg2", 0))],
        preset={"type": "deck", "facedown": False},
        cached_={"from": "curBag", "to": "curStand", "cardType": "legalTypes"}),
    act("moveCards", skip=[eq(C("arg1", "contraN"), P("arg2", 0))],
        preset={"type": "deck", "facedown": True},
        cached_={"from": "curBag", "to": "curSmug", "cardType": "contraTypes"}),
    act("updateScore", computed={"scores": scores(
        score_entry(["list", "score"], [C("arg1", "curTList"), X("arg2", obj_get("money", C("value", "curT")))]),
        score_entry(["list", "score"], [C("arg1", "officerList"), X("arg2", obj_get("money", C("value", "officer")))]),
    )}),
    act("updateScore", computed={"scores": scores(
        score_entry(["list", "score", "secondScore"], [C("arg1", "curTList"),
                                                       X("arg2", deck_len(C("deck", "curSmug"))), P("arg3", True)]))}),
    act("setDeckLabel", cached_={"deck": "curBag"},
        computed={"label": S("ifElse", C("condition", "bribed"),
                             X("thenValue", fmt("waveBribeLabel", C("a", "curName"), C("b", "bribeAmt"))),
                             X("elseValue", fmt("waveLabel", C("a", "curName"))))}),
    *effect("waved", "curTList"),
    *effect("bribe", "officerList", skip=[NOT(C("arg", "bribed"))]),
], skip=SKIP_NOT_WAVE)

SKIP_NOT_OPEN = [cached("noPending"), NOT(C("arg", "isOpen"))]
resolve_open = group("Opened", [
    act("emptyAction", preset={**sound("opened"), "delay": 1}, cached_={"playList.0": "players"}),
    # turn the suitcase face up where it lies, and let everyone look inside
    act("moveCards", preset={"type": "deck", "to": "hold", "facedown": False}, cached_={"from": "curBag"}),
    act("moveCards", preset={"type": "deck", "from": "hold", "facedown": False}, cached_={"to": "curBag"}),
    act("setDeckInspectors", cached_={"deck": "curBag", "inspectors": "players"}),
    act("emptyAction", preset={"delay": 2}),
], skip=SKIP_NOT_OPEN)

resolve_honest = group("Honest", [
    act("emptyAction", svc=[
        var("paid", min2(C("arg1", "totalFine"), C("arg2", "offMoney"))),
        var("money", obj_set("money", C("fieldName", "curT"), S("add", C("arg1", "curMoney"), C("arg2", "paid")))),
        ]),
    act("emptyAction", svc=[
        var("money", obj_set("money", C("fieldName", "officer"), S("subtract", C("arg1", "offMoney"), C("arg2", "paid")))),
    ]),
    act("moveCards", preset={"type": "deck", "facedown": False}, cached_={"from": "curBag", "to": "curStand"}),
    act("updateScore", computed={"scores": scores(
        score_entry(["list", "score"], [C("arg1", "curTList"), X("arg2", obj_get("money", C("value", "curT")))]),
        score_entry(["list", "score"], [C("arg1", "officerList"), X("arg2", obj_get("money", C("value", "officer")))]),
    )}),
    act("setDeckLabel", cached_={"deck": "curBag"}, computed={"label": fmt("honestLabel", C("a", "curName"), C("b", "paid"))}),
    *effect("honest", "curTList"),
    act("createNotification", preset={"duration": 8}, cached_={"to": "players", "image": "curDecl"},
        computed={"header": fmt("openHonestHeader", C("a", "curName")),
                  "text": fmt("openHonestText", C("a", "curN"), C("b", "curDeclName"), C("c", "curName"),
                              C("d", "officerName"), C("e", "paid"))}),
], skip=SKIP_NOT_OPEN + [NOT(C("arg", "honest"))])

resolve_liar = group("Busted", [
    act("emptyAction", svc=[
        var("paid", min2(C("arg1", "liarFine"), C("arg2", "curMoney"))),
        var("money", obj_set("money", C("fieldName", "curT"), S("subtract", C("arg1", "curMoney"), C("arg2", "paid")))),
        ]),
    act("emptyAction", svc=[
        var("money", obj_set("money", C("fieldName", "officer"), S("add", C("arg1", "offMoney"), C("arg2", "paid")))),
    ]),
    act("moveCards", skip=[eq(C("arg1", "matchN"), P("arg2", 0))], preset={"type": "deck", "facedown": False},
        cached_={"from": "curBag", "to": "curStand", "cardType": "curDecl"}),
    act("moveCards", preset={"type": "deck", "to": "discard", "facedown": False}, cached_={"from": "curBag"}),
    act("updateScore", computed={"scores": scores(
        score_entry(["list", "score"], [C("arg1", "curTList"), X("arg2", obj_get("money", C("value", "curT")))]),
        score_entry(["list", "score"], [C("arg1", "officerList"), X("arg2", obj_get("money", C("value", "officer")))]),
    )}),
    act("setDeckLabel", cached_={"deck": "curBag"}, computed={"label": fmt("bustedLabel", C("a", "curName"), C("b", "paid"))}),
    *effect("busted", "curTList"),
    # what was confiscated: "1 Cuban Cigars, 2 Surprise Eggs", and their pictures (every type but the declared one)
    act("emptyAction", svc=[
        var("n_" + t, count_type("curTypes", t, "curTypesLen")) for t in GOOD_TYPES
    ]),
    act("emptyAction", svc=[
        var("confParts", S("concat", *[
            X("list%d" % (i + 1), S("ifElse",
                                    X("condition", AND(X("arg1", gt(C("arg1", "n_" + t), P("arg2", 0))),
                                                       X("arg2", NOT(X("arg", eq(C("arg1", "curDecl"), P("arg2", t))))))),
                                    X("thenValue", one_list(X("arg1", fmt("countName", C("a", "n_" + t),
                                                                          P("b", GOODS[t][0]))))),
                                    P("elseValue", [])))
            for i, t in enumerate(GOOD_TYPES)])),
        var("confImages", S("concat", *[
            X("list%d" % (i + 1), S("ifElse",
                                    X("condition", AND(X("arg1", gt(C("arg1", "n_" + t), P("arg2", 0))),
                                                       X("arg2", NOT(X("arg", eq(C("arg1", "curDecl"), P("arg2", t))))))),
                                    P("thenValue", [t]), P("elseValue", [])))
            for i, t in enumerate(GOOD_TYPES)])),
        var("confText", S("listToString", C("list", "confParts"))),
        var("throughText", S("ifElse", X("condition", gt(C("arg1", "matchN"), P("arg2", 0))),
                             X("thenValue", fmt("countName", C("a", "matchN"), C("b", "curDeclName"))),
                             C("elseValue", "nothingWord"))),
        var("bustImages", S("ifElse", X("condition", gt(C("arg1", "matchN"), P("arg2", 0))),
                            X("thenValue", S("concat", C("list1", "curDeclList"), C("list2", "confImages"))),
                            C("elseValue", "confImages"))),
    ]),
    act("createNotification", preset={"duration": 10}, cached_={"to": "players", "images": "bustImages"},
        computed={"header": fmt("openBustHeader", C("a", "curName")),
                  "text": fmt("openBustText", C("a", "curN"), C("b", "curDeclName"), C("c", "curName"),
                              C("d", "throughText"), C("e", "confText"), C("f", "officerName"), C("g", "paid"))}),
], skip=SKIP_NOT_OPEN + [cached("honest")])

# never skipped: it ends the loop (Things to remember: the isActionLoop write must always run)
advance = group("Next suitcase", [
    # the suitcase is the owner's again (after an opening everyone could look inside)
    act("setDeckInspectors", skip=SKIP_NONE, cached_={"deck": "curBag", "inspectors": "curTList"}),
    act("removeAllHighlightDecks", skip=SKIP_NONE),
    # the bribe card leaves the video box for the spent pile (off the board)
    act("moveCards", skip=SKIP_NONE, preset={"type": "deck", "to": "bribe_spent"}, cached_={"from": "curVideobox"}),
    act("emptyAction", svc=[
        var("pendingBags", S("ifElse", C("condition", "noPending"), C("thenValue", "pendingBags"),
                             X("elseValue", S("listsSubtract", C("list1", "pendingBags"), C("list2", "curBagList"))))),
        var("isActionLoop", gt(X("arg1", S("listLength", C("list", "pendingBags"))), P("arg2", 0))),
    ]),
])

inspection_loop = [pick, bribe, verdict, resolve_wave, resolve_open, resolve_honest, resolve_liar, advance]

round_end = group("Round end", [
    act("recallCards", cached_={"targets": "officerList", "type": "verdictTypes"}, preset={"deck": "verdict_pool"}),
    act("moveCards", preset={"type": "deck", "to": "badge_pool"}, cached_={"from": "officerBag"}),
    act("emptyAction", svc=[var("restock", S("lessThan", X("arg1", deck_len(P("deck", "supply"))), C("arg2", "restockBelow")))]),
    act("moveCards", skip=[NOT(C("arg", "restock"))],
        preset={"type": "deck", "from": "discard", "to": "supply", "facedown": True}),
    act("shuffleDeck", skip=[NOT(C("arg", "restock"))], preset={"deck": "supply"}),
])

refill = group("Refill hands", [
    act("emptyAction", svc=[
        T_AT_INDEX, T_LIST,
        var("handSuits", field_list(X("list", S("playerHand", C("playerId", "tp"))), "suit")),
        var("handSuitsLen", S("listLength", C("list", "handSuits"))),
        var("goodsInHand", count_in("handSuits", "goodSuits", "handSuitsLen")),
        var("need", max2(P("arg1", 0), X("arg2", S("subtract", C("arg1", "handSize"), C("arg2", "goodsInHand"))))),
        var("drawN", min2(C("arg1", "need"), X("arg2", deck_len(P("deck", "supply"))))),
    ]),
    act("dealDeck", skip=[eq(C("arg1", "drawN"), P("arg2", 0))],
        preset={"deck": "supply", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "tList", "qnt": "drawN"}),
], repeat=REPEAT_TRAVELERS)

reset_labels = group("Reset labels", [
    act("emptyAction", svc=[P_AT_INDEX, P_NAME,
                            var("pBag", S("selectElement", C("list", "bagDecks"), C("index", "repeatIndex")))]),
    act("setDeckLabel", cached_={"deck": "pBag", "label": "pName"}),
], repeat=REPEAT_PLAYERS)

next_round = group("Next round", [
    act("removeAllHighlights"),
    act("orderByScore", preset={"order": "desc"}),
    LAYOUT,
    act("emptyAction", svc=[
        var("roundIdx", S("inc", C("arg", "roundIdx"))),
        var("gameOver", S("greaterThanOrEqual", C("arg1", "roundIdx"), C("arg2", "totalRounds"))),
    ]),
])

# ── game end ────────────────────────────────────────────────────────────────
reveal_fx = group("Reveal", [
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True}, cached_={"to": "players", "header": "revealLog"}),
    *effect("reveal", "players"),
], skip=SKIP_UNLESS_OVER)

reveal = group("Reveal the smuggled goods", [
    act("emptyAction", svc=[
        P_AT_INDEX, P_SEAT,
        var("pStand", S("selectElement", C("list", "standDecks"), C("index", "pSeat"))),
        var("pBox", S("selectElement", C("list", "smugDecks"), C("index", "pSeat"))),
        var("pSmuggled", deck_len(C("deck", "pBox"))),
    ]),
    act("moveCards", skip=[eq(C("arg1", "pSmuggled"), P("arg2", 0))], preset={"type": "deck", "facedown": False},
        cached_={"from": "pBox", "to": "pStand"}),
    act("emptyAction", svc=[
        var("pTypes", field_list(X("list", deck_cards(C("deck", "pStand"))), "type")),
        var("pTypesLen", S("listLength", C("list", "pTypes"))),
    ] + [
        var("cnt_" + t, obj_set("cnt_" + t, C("fieldName", "p"), count_type("pTypes", t, "pTypesLen"))) for t in LEGAL_TYPES
    ]),
], repeat=REPEAT_PLAYERS, skip=SKIP_UNLESS_OVER)


def bonus_groups(t):
    most, second = BONUS[t]
    cnt = "cnt_" + t
    tally = group("Bonus %s: tally" % t, [
        act("emptyAction", svc=[
            var("cl", S("listByDictionary", C("list", "players"), C("dict", cnt))),
            var("clLen", S("listLength", C("list", "cl"))),
            var("max1", S("maxValue", X("list", S("append", C("list", "cl"), P("element", 0))))),
            var("max1List", one_list(C("arg1", "max1"))),
            var("nK", count_in("cl", "max1List", "clLen")),
            var("rest", S("listsSubtract", C("list1", "cl"), C("list2", "max1List"))),
            var("restLen", S("listLength", C("list", "rest"))),
            var("max2", S("maxValue", X("list", S("append", C("list", "rest"), P("element", 0))))),
            var("max2List", one_list(C("arg1", "max2"))),
            var("nQ", count_in("rest", "max2List", "restLen")),
            var("hasKing", gt(C("arg1", "max1"), P("arg2", 0))),
            var("hasQueen", AND(X("arg1", gt(C("arg1", "max2"), P("arg2", 0))),
                                X("arg2", eq(C("arg1", "nK"), P("arg2", 1))))),
            # Sheriff's tie rule: tied for most -> they split most + second (rounded down) and nobody is second;
            # tied for second -> they split the second bonus
            var("kingShare", S("ifElse", X("condition", gt(C("arg1", "nK"), P("arg2", 1))),
                               X("thenValue", S("floor", X("arg", S("divide", P("arg1", most + second), C("arg2", "nK"))))),
                               P("elseValue", most))),
            var("queenShare", S("floor", X("arg", S("divide", P("arg1", second),
                                                     X("arg2", max2(P("arg1", 1), C("arg2", "nQ"))))))),
            var("kings", []),
            var("queens", []),
        ]),
    ], skip=SKIP_UNLESS_OVER)
    award = group("Bonus %s: award" % t, [
        act("emptyAction", svc=[
            P_AT_INDEX,
            var("c", obj_get(cnt, C("value", "p"))),
            var("isK", AND(C("arg1", "hasKing"), X("arg2", eq(C("arg1", "c"), C("arg2", "max1"))))),
            var("isQ", AND(C("arg1", "hasQueen"), X("arg2", eq(C("arg1", "c"), C("arg2", "max2"))))),
            var("addB", S("ifElse", C("condition", "isK"), C("thenValue", "kingShare"),
                          X("elseValue", S("ifElse", C("condition", "isQ"), C("thenValue", "queenShare"), P("elseValue", 0))))),
            var("bonus", obj_set("bonus", C("fieldName", "p"),
                                 S("add", X("arg1", obj_get("bonus", C("value", "p"))), C("arg2", "addB")))),
            var("kings", S("ifElse", C("condition", "isK"), X("thenValue", S("append", C("list", "kings"), C("element", "p"))),
                           C("elseValue", "kings"))),
            var("queens", S("ifElse", C("condition", "isQ"), X("thenValue", S("append", C("list", "queens"), C("element", "p"))),
                            C("elseValue", "queens"))),
        ]),
    ], repeat=REPEAT_PLAYERS, skip=SKIP_UNLESS_OVER)
    line = group("Bonus %s: line" % t, [
        act("emptyAction", svc=[
            var("tName", obj_get("goodNames", P("value", t), "")),
            var("kingNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "kings"))))),
            var("queenNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "queens"))))),
            var("secondPart", S("ifElse", C("condition", "hasQueen"),
                                X("thenValue", fmt("bonusSecond", C("a", "queenNames"), C("b", "queenShare"))),
                                C("elseValue", "emptyTag"))),
            var("bLine", S("ifElse", C("condition", "hasKing"),
                           X("thenValue", fmt("bonusLine", C("a", "tName"), C("b", "kingNames"), C("c", "kingShare"),
                                              C("d", "secondPart"))),
                           X("elseValue", fmt("bonusNobody", C("a", "tName"))))),
            var("bonusText", S("formatString", P("format", "($1)($2)"), C("arg1", "bonusText"), C("arg2", "bLine"))),
        ]),
    ], skip=SKIP_UNLESS_OVER)
    return [tally, award, line]


totals = group("Final totals", [
    act("emptyAction", svc=[
        P_AT_INDEX, P_NAME, P_SEAT,
        var("pStand", S("selectElement", C("list", "standDecks"), C("index", "pSeat"))),
        var("pCash", obj_get("money", C("value", "p"))),
        var("pGoods", S("getCardsScore", C("deck", "pStand"))),
        var("pBonus", obj_get("bonus", C("value", "p"))),
        var("pTotal", S("add", C("arg1", "pCash"), C("arg2", "pGoods"), C("arg3", "pBonus"))),
        var("pLine", fmt("resultLine", C("a", "pName"), C("b", "pCash"), C("c", "pGoods"), C("d", "pBonus"),
                         C("e", "pTotal"))),
        var("resultsText", S("formatString", P("format", "($1)($2)"), C("arg1", "resultsText"), C("arg2", "pLine"))),
    ]),
    act("updateScore", computed={"scores": scores(
        score_entry(["list", "score"], [X("arg1", one_list(C("arg1", "p"))), C("arg2", "pTotal")]))}),
], repeat=REPEAT_PLAYERS, skip=SKIP_UNLESS_OVER)

results = group("Results", [
    act("emptyAction", svc=[
        var("finalWinners", S("getPlayersWithMaxScore", C("players", "players"))),
        var("winnerNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "finalWinners"))))),
    ]),
    act("orderByScore", preset={"order": "desc"}),
    LAYOUT,
    act("emptyAction", preset=sound("clap"), cached_={"playList.0": "players"}),
    act("animateBox", preset={"animation": "winner", "delay": 2}, cached_={"userIds": "finalWinners"}),
    act("createNotification",
        preset={"duration": 25},
        cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": S("ifElse", X("condition", eq(X("arg1", S("listLength", C("list", "finalWinners"))), P("arg2", 1))),
                        X("thenValue", fmt("resultsHeader", C("a", "winnerNames"))),
                        X("elseValue", fmt("resultsShareHeader", C("a", "winnerNames")))),
            "text": fmt("resultsSplit", C("a", "resultsText"), C("b", "bonusText")),
        }),
], skip=SKIP_UNLESS_OVER)

game_over = group("Game over", [
    act("emptyAction", svc=[var("playAgain", NOT(C("arg", "gameOver")))]),
], check_win=True)

game_loop = [
    tutorial_group,
    setup_board,
    label_seats,
    round_start,
    traveler_setup,
    deal_keep,
    swap,
    swap_settle,
    return_keep,
    pack,
    pack_settle,
    packed_fx,
    declare,
    declare_read,
    declared_fx,
    inspection_loop,
    round_end,
    refill,
    reset_labels,
    next_round,
    reveal_fx,
    reveal,
    *[g for t in LEGAL_TYPES for g in bonus_groups(t)],
    totals,
    results,
    game_over,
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

STRINGS["aiBribeHonest"] = AI_BRIBE_HONEST
STRINGS["aiBribeLiar"] = AI_BRIBE_LIAR_FMT
STRINGS["aiVerdictGoal"] = AI_VERDICT_GOAL_FMT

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

# Ankit's play-test conventions: scripts/review_patterns.py (American spelling, bots awake, sound gaps)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
