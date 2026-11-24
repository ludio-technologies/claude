#!/usr/bin/env python3
"""Build game_jsons/odometer.json and odometer_describe.json — Odometer, a
climbing / shedding card game (a retheme of Odin).

54 cards: digits 1-9 in six colours. Deal 9 each. The leader plays ONE card
(or their whole hand, if every card shares a number or a colour). Each next
player either passes or beats the table with a set of the SAME SIZE or ONE
MORE card, all one number or all one colour, whose value is higher: a set's
value is its digits read in descending order (2+8 = 82, 2+4+9 = 942). After
beating a set you take one of its cards into your hand and the rest are
scrapped. When everyone else passes in turn, the last player to play leads a
fresh round. The hand ends the moment someone empties their hand; everyone
else scores a penalty point per card left. Fewest points wins.

HOW THE ENGINE ENFORCES IT
- Multi-card play is a `playCards` with `maxCards: 9` and a `preHandler`
  (the Emperor pattern): the selection is validated BEFORE the cards move and
  an illegal pick is bounced back with an error, so the player just re-picks.
  Two actions: the LEAD (`minCards 1`, `playOneRandomCard` on timeout) and
  the FOLLOW (`minCards 0` — confirming with nothing selected is the pass, the
  Fugitive pattern; a timeout is also a pass).
- Set value: every card carries `pow = 10^digit`. For two sets of equal size
  the sum of `pow` orders exactly like the "digits descending" number (digits
  are 1-9 and a set never exceeds 9 cards), and a set one card larger always
  wins. So the rule is `count == tableCount + 1 OR (count == tableCount AND
  sum(pow) > tablePow)`. The value shown to players is the real number,
  read off the play-area deck after `sortDeck rank desc`.
- Taking one card: the beaten set sits one-card-per-slot in the widget's top
  row, so the beater CHOOSES with `selectCentralWidgetDeck` (default slot 0
  on timeout); a single beaten card is taken automatically.

Skeleton: Pickle (kit, hoisting, spectator transitions, play-again round
structure); Emperor (preHandler climbing loop, pass streak).

  python3 scripts/odometer/gen_odometer.py
  python3 documentation/validate_game_json.py game_jsons/odometer.json
  python3 documentation/validate_game_json.py game_jsons/odometer_describe.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "odometer_images.json")))
CARDS = json.load(open(os.path.join(REPO, "game_jsons", "odometer_cards.json")))
OUT = os.path.join(REPO, "game_jsons", "odometer.json")
OUT_DESCRIBE = os.path.join(REPO, "game_jsons", "odometer_describe.json")

MIN_PLAYERS, MAX_PLAYERS = 2, 6
HAND = 9                  # cards per player, every hand, every player count
MAX_SET = 9               # a whole hand played at once is the largest legal play
SLOTS = 6                 # widget columns per row; a 7+ card set stacks in the last slot
LEAD_SECONDS = 30
FOLLOW_SECONDS = 30
PICK_SECONDS = 20
LAYOUT_PERCENT = 45
CLASSIC_END = 15          # the classic game ends when someone reaches this
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
DECK = "garage"           # local customName of the imported odometer_cards deck
SCRAP = "scrapyard"       # discard
RAMP = "ramp"             # where a play lands before it is spread on the table
SET_SLOTS = [f"set_{i}" for i in range(SLOTS)]   # row 0: the set on the table
NEW_SLOTS = [f"new_{i}" for i in range(SLOTS)]   # row 1: the incoming play
ACCENT = "#d9772a"
AI_MODEL = "deepseek/deepseek-v4-pro-0813"     # the 2026-batch default (scripts/review_bots.py)
AI_VISION_MODEL = "xiaomi/mimo-v2.6-pro"

assert len(CARDS["cards"]) == 54 and HAND * MAX_PLAYERS <= 54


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


def act(key, preset=None, cached_=None, computed=None, svc=None, skip=None, post=None, pre=None):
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
    if pre:
        a["preHandler"] = pre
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


def AND(*args):
    return S("logicalAND", *[X(f"arg{i + 1}", a) if "selector" in a else a for i, a in enumerate(args)])


def OR(*args):
    return S("logicalOR", *[X(f"arg{i + 1}", a) if "selector" in a else a for i, a in enumerate(args)])


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def lte(a, b):
    return S("lessThanOrEqual", a, b)


def LEN(list_param):
    return S("listLength", list_param)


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


def connected_duration(player_param, seconds):
    """Full time for a connected human AND for a bot (smart bots think within duration - 5 s);
    1 s for a disconnected human."""
    awake = S("concat", X("list1", S("allConnectedUsers")), X("list2", S("allRobotPlayers")))
    return S("ifElse",
             X("condition", S("contains", X("list", awake), player_param)),
             P("thenValue", seconds), P("elseValue", 1))


def if_else(cond, then_p, else_p):
    return S("ifElse", cond, then_p, else_p)


def deck_cards(deck):
    return S("getDeckCards", P("deck", deck))


def deck_field(deck, field):
    return S("getObjectFieldList", X("list", deck_cards(deck)), P("field", field))


def deck_empty(deck):
    return eq(X("arg1", LEN(X("list", deck_cards(deck)))), P("arg2", 0))


def hand_size(player_param):
    return LEN(X("list", S("playerHand", player_param)))


REPEAT_PLAYERS = {"qnt": cached("numPlayers")}


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Odometer!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play - Part 1: the deck",
    "tut1Text": "The deck is <b>54 cards: digits 1 to 9 in six colours</b>. Everyone is dealt <b>9 cards</b>. The goal is to be the first to <b>empty your hand</b> - when someone does, every card still in your hand is a <b>penalty point</b>. Fewest points wins.",
    "tut2Header": "How to play - Part 2: beating the table",
    "tut2Text": "The leader plays <b>one card</b>. Each player after them must <b>beat the table or pass</b>. To beat it, play a set with the <b>same number of cards, or exactly one more</b>, all of <b>one number or one colour</b>, worth more. A set is worth its digits read from highest to lowest: 2 and 8 make <b>82</b>, and 2, 4 and 9 make <b>942</b> - so a bigger set always wins.",
    "tut3Header": "How to play - Part 3: take one, pass, lead",
    "tut3Text": "After you beat a set, <b>take one card from it</b> into your hand (click it) - the rest are scrapped. To pass, confirm with <b>nothing selected</b>; you may play again on your next turn. When everyone else has passed in turn, the table is cleared and the <b>last player to play leads</b> a fresh round with one card.",
    "tut4Header": "How to play - Part 4: ending a hand",
    "tut4Text": "The hand ends the moment someone plays their <b>last card</b>. A leader whose <b>whole hand is one number or one colour</b> may play it all at once and end the hand on the spot. Everyone else scores <b>one point per card left</b>. The classic game ends when someone reaches <b>15 points</b>; here the host decides after every hand whether to keep going.",
    "handHeader": "Hand ($1): ($2) leads",
    "handText": "Everyone has 9 cards. <b>($1)</b> leads with one card. Beat the table with a set of the same size or one bigger, all one number or one colour - or pass. Empty your hand first!",
    "leadLabel": "($1) leads - play one card",
    "toPlayLabel": "($1) to play",
    "playedLabel": "($1) plays ($2)",
    "tableLabel": "($1): ($2)",
    "blankLabel": "",
    "leadPrompt": "($1), you lead: play ONE card. If your whole hand is one number or one colour you may play all of it and end the hand.",
    "followPrompt": "($1), beat ($2): play ($3) or ($4) cards of one number or one colour worth more - or confirm with nothing selected to pass.",
    "takeQuestion": "($1), take one card from the beaten set into your hand - click it.",
    "outHeader": "($1) emptied their hand!",
    "outText": "($1)<br/>Fewest points wins!($2)",
    "scoreLine": "<b>($1)</b>: +($2)<br/>",
    "bustLine": "<br/><b>($1)</b> reached ($2)+ points - the classic game ends now. ($3), your call!",
    "noBustText": "",
    "clipTitle": "Odometer - Hand ($1)",
    "secondScoreFormat": "($1)🃏",
    "playAgainTitle": "PLAY AGAIN?",
    "wouldYouLikeTo": "Would you like to play another hand?",
    "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
    "keepScoresResetScoresOptions": {
        "Keep scores": opt(LIKE, "green"),
        "Reset scores": opt(LIKE, "blue"),
        "I'M SO DONE": opt(DISLIKE, "red"),
    },
    "winnerHeaderFmt": "($1) ($2)!",
    "winsWord": "wins with the fewest points",
    "shareWinWord": "share the win with the fewest points",
}

# preHandler error strings are literal: the preHandler is not a payload and the
# preset/cached merge is not proven to apply there (Emperor keeps them literal).
LEAD_ERROR = ("Lead with exactly ONE card - or your whole hand, if every card in it "
              "is the same number or the same colour.")
FOLLOW_ERROR = ("Play the same number of cards as the table or one more, all one number "
                "or all one colour, worth more than the table - or confirm with nothing "
                "selected to pass.")

# ── smart bots (Ankit 2026-10-01: random clicks cannot build a multi-card set) ─
# Facts + decision criterion only; the prompt, hand and candidates are sent by the
# engine. The preHandler's error text comes back to the bot on a rejected pick
# (up to 3 retries), so the legality rules are spelled out here as well.
AI_RULES = ("Odometer is a climbing card game. Cards are digits 1-9 in six colours; each card is labelled "
            "'<Colour> <digit>'. The goal is to empty your hand first; every card left when someone goes out "
            "is a penalty point. A SET is cards that all share one digit OR all share one colour. A set is "
            "worth its digits sorted from highest to lowest and read as a number: Blue 2 + Blue 8 = 82, "
            "Red 4 + Green 4 + Blue 4 = 444. To beat the table you play a set with the SAME number of cards "
            "as the table and a higher value, or EXACTLY ONE MORE card (any value). After beating, you take "
            "one card of the beaten set into your hand.")
AI_LEAD_GOAL = ("You lead. If EVERY card in your hand shares one digit or one colour, play your whole hand: "
                "the hand ends and you score 0. Otherwise play exactly ONE card: the one that fits worst with "
                "the rest of your hand (its digit and its colour are the ones you hold fewest of); among those, "
                "prefer a high digit. Decide quickly: do not list options.")
AI_FOLLOW_FMT = ("The table holds ($1) card(s) worth ($2). Check in this order and play the first that works. "
                 "1) If a legal set would use up your whole hand, play it - you win the hand. "
                 "2) Play ($3) cards that all share one digit or one colour (any value beats the table), "
                 "choosing the lowest-value such set. "
                 "3) Play ($1) cards that all share one digit or one colour and are worth MORE than ($2), "
                 "choosing the lowest-value such set. "
                 "4) Otherwise pass by selecting NO cards. Never mix digits and colours in one set. "
                 "Decide quickly: do not list options.")
AI_TAKE_GOAL = ("You beat the table and must take ONE card from the beaten set into your hand. Take the card "
                "whose digit or colour matches the most cards already in your hand, so it can join a set later; "
                "on a tie, take the lowest digit.")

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
    "aiBotModel": AI_MODEL,
    "aiBotVisionModel": AI_VISION_MODEL,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone plays for themselves; fewest points wins.",
                "color": ACCENT, "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Empty your hand first; every card left is a penalty point.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": False,
        }
    ],
    "rolesPreset": {},
    "images": {
        "banner": {"url": IMG["banner"]},
        "wallpaper": {"url": IMG["wallpaper"]},
        "cardback": {"url": IMG["cardback"]},
        "card_9_blue": {"url": IMG["o_9_blue"]},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
        # everyone else passed: a speedometer needle sweeping up (LottieFiles free "speedometer-Sf8ZrKlu2B")
        "roundWin": "https://res.cloudinary.com/liars-club/raw/upload/animations/odometer/round_win.json",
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
    "backgroundColor": "#f7f3e8",
    "textColor": "#22262e",
    "borderColor": ACCENT,
    "increaseHandHeight": True,
    "cardHandBackgroundImage": WOOD,
    "reorderHandCards": True,   # players may drag their cards into their own order (as in Knockout)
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
    var("numPlayers", LEN(C("list", "players"))),
    var("handLeader", S("selectElement", C("list", "players"), P("index", 0))),
    var("current", cached("handLeader")),
    var("lastPlayer", cached("handLeader")),
    var("roundIndex", 0),
    var("playAgain", True),
    var("reset", False),
    var("currentMaxScore", 0),
    var("classicEnd", CLASSIC_END),
    var("setSlots", SET_SLOTS),
    var("tableCount", 0),
    var("tablePow", 0),
    var("tableValue", ""),
    var("passStreak", 0),
    var("handOver", False),
    var("revealText", ""),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — enigma/emeralds reference in the validator-approved hoisted
# form (as shipped by Expired/Ballpark/Pickle); "Everybody!" stays literal.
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
        var("tutorial", gt(X("arg1", LEN(C("list", "learners"))), P("arg2", 0))),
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
    act("createCustomDeck", preset={"name": SCRAP}),
    act("createCustomDeck", preset={"name": RAMP}),
] + [
    act("createCustomDeck", preset={"name": d, "public": True}) for d in SET_SLOTS + NEW_SLOTS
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
        cached_["image"] = image
    return act("createNotification", preset=preset, cached_=cached_)


tutorial_group = group("Tutorial", [
    tut("tut1Header", "tut1Text", image="bannerImg"),
    tut("tut2Header", "tut2Text", image="bannerImg"),
    tut("tut3Header", "tut3Text"),
    act("createNotification", preset={"duration": 15, "image": "winner"},
        cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

WIDGET = act("createGenericCardWidget",
             preset={"ratio": "0.77", "dimensions": [2, SLOTS], "decks": SET_SLOTS + NEW_SLOTS,
                     "cardback": "cardback", "backgroundImage": WOOD})

hand_setup = group("Hand setup", [
    act("emptyAction", svc=[
        var("roundNumber", S("inc", C("arg", "roundIndex"))),
        var("current", cached("handLeader")),
        var("lastPlayer", cached("handLeader")),
        var("tableCount", 0),
        var("tablePow", 0),
        var("tableValue", ""),
        var("passStreak", 0),
        var("handOver", False),
        var("revealText", ""),
    ]),
    act("shuffleDeck", preset={"deck": DECK}),
    act("dealDeck", preset={"deck": DECK, "qnt": HAND, "sortBy": "weight", "order": "desc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", HAND), P("arg3", True)])}),
    act("startClip", computed={"title": fmt("clipTitle", C("arg1", "roundNumber"))}),
    WIDGET,
    act("setDeckLabel", preset={"deck": SET_SLOTS[0]},
        computed={"label": fmt("leadLabel", X("arg1", name_of(C("id", "handLeader"))))}),
    act("createNotification", preset={"duration": 6}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("handHeader", C("arg1", "roundNumber"), X("arg2", name_of(C("id", "handLeader")))),
            "text": fmt("handText", X("arg1", name_of(C("id", "handLeader")))),
        }),
])

# ── the climbing loop ───────────────────────────────────────────────────────
# Inside a preHandler `inputCards` is the selection (card objects, still in the
# hand). Everything is evaluated eagerly, so every clause must be safe on an
# empty selection: no minValue/selectElement on it, and the pow sum gets a 0
# appended.
INPUT_RANKS = S("fetchCardsField", C("cards", "inputCards"), P("field", "rank"))
INPUT_SUITS = S("fetchCardsField", C("cards", "inputCards"), P("field", "suit"))
INPUT_POWS = S("fetchCardsField", C("cards", "inputCards"), P("field", "pow"))
INPUT_COUNT = LEN(C("list", "inputCards"))
HOMOGENEOUS = OR(
    lte(X("arg1", LEN(X("list", S("unique", X("list", INPUT_RANKS))))), P("arg2", 1)),
    lte(X("arg1", LEN(X("list", S("unique", X("list", INPUT_SUITS))))), P("arg2", 1)),
)
INPUT_POW = S("sumAllElementsList", X("list", S("append", X("list", INPUT_POWS), P("element", 0))))

# Lead: exactly one card, or the whole hand when it is all one number / colour.
LEAD_OK = AND(
    gte(X("arg1", INPUT_COUNT), P("arg2", 1)),
    HOMOGENEOUS,
    OR(eq(X("arg1", INPUT_COUNT), P("arg2", 1)),
       eq(X("arg1", INPUT_COUNT), C("arg2", "handSize"))),
)
# Follow: nothing (a pass), or a homogeneous set that is one bigger than the
# table, or the same size and worth more.
FOLLOW_OK = OR(
    eq(X("arg1", INPUT_COUNT), P("arg2", 0)),
    AND(
        HOMOGENEOUS,
        OR(eq(X("arg1", INPUT_COUNT), X("arg2", S("inc", C("arg", "tableCount")))),
           AND(eq(X("arg1", INPUT_COUNT), C("arg2", "tableCount")),
               gt(X("arg1", INPUT_POW), C("arg2", "tablePow")))),
    ),
)

turn_prep = group("Turn prep", [
    act("emptyAction", svc=[
        var("isLeading", eq(C("arg1", "tableCount"), P("arg2", 0))),
        var("currentName", name_of(C("id", "current"))),
        var("handSize", hand_size(C("playerId", "current"))),
        var("nxt", S("nextPlayer", C("playersList", "players"), C("playerId", "current"))),
        var("countPlusOne", S("inc", C("arg", "tableCount"))),
    ]),
    act("highlightPlayers", preset={"color": "red"}, computed={"listOfPlayers": one_list(C("arg1", "current"))}),
    act("setDeckLabel", preset={"deck": NEW_SLOTS[0]},
        computed={"label": fmt("toPlayLabel", C("arg1", "currentName"))}),
])

lead_turn = group("Lead", [
    act("playCards",
        preset={"target": RAMP, "minCards": 1, "maxCards": MAX_SET, "playable": "allAvailable",
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_RULES,
                "aiBotContext.goal": AI_LEAD_GOAL},
        cached_={"actor": "current"},
        computed={
            "notification": fmt("leadPrompt", C("arg1", "currentName")),
            "playList.0": one_list(C("arg1", "current")),
            "duration": connected_duration(C("element", "current"), LEAD_SECONDS),
        },
        pre={"error": LEAD_ERROR, "success": LEAD_OK},
        post="playOneRandomCard"),
], skip=[NOT(C("arg", "isLeading"))])

follow_turn = group("Follow", [
    act("playCards",
        preset={"target": RAMP, "minCards": 0, "maxCards": MAX_SET, "playable": "allAvailable",
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_RULES},
        cached_={"actor": "current"},
        computed={
            "aiBotContext.goal": S("formatString", P("format", AI_FOLLOW_FMT), C("arg1", "tableCount"),
                                   C("arg2", "tableValue"), C("arg3", "countPlusOne")),
            "notification": fmt("followPrompt", C("arg1", "currentName"), C("arg2", "tableValue"),
                                C("arg3", "tableCount"), C("arg4", "countPlusOne")),
            "playList.0": one_list(C("arg1", "current")),
            "duration": connected_duration(C("element", "current"), FOLLOW_SECONDS),
        },
        pre={"error": FOLLOW_ERROR, "success": FOLLOW_OK}),
], skip=[cached("isLeading")])

# What landed is read off the ramp deck, not lastActionResult, so a timeout,
# a pass and a forced random lead all resolve the same way.
after_play = group("After the play", [
    act("emptyAction", svc=[
        var("playedCount", LEN(X("list", deck_cards(RAMP)))),
        var("wasPass", eq(C("arg1", "playedCount"), P("arg2", 0))),
        var("wentOut", AND(gt(C("arg1", "playedCount"), P("arg2", 0)),
                           eq(X("arg1", hand_size(C("playerId", "current"))), P("arg2", 0)))),
        var("oldCount", cached("tableCount")),
    ]),
])

a_pass = group("A pass", [
    act("emptyAction", svc=[var("passStreak", S("inc", C("arg", "passStreak")))]),
], skip=[NOT(C("arg", "wasPass"))])

spread = [act("sortDeck", preset={"deck": RAMP, "sortBy": "rank", "order": "desc"},
              svc=[
                  var("newPow", S("sumAllElementsList",
                                  X("list", S("append", X("list", deck_field(RAMP, "pow")), P("element", 0))))),
                  var("newValue", S("listToString", X("list", deck_field(RAMP, "rank")),
                                    P("readable", False), P("delimiter", ""))),
              ])]
for i, slot in enumerate(NEW_SLOTS):
    preset = {"type": "deck", "from": RAMP, "to": slot}
    if i < SLOTS - 1:
        preset["qnt"] = 1          # one card per slot; the last slot takes whatever is left
    spread.append(act("moveCards", preset=preset, skip=[deck_empty(RAMP)]))
spread.append(act("setDeckLabel", preset={"deck": NEW_SLOTS[0]},
                  computed={"label": fmt("playedLabel", C("arg1", "currentName"), C("arg2", "newValue"))}))

a_play = group("A play stands", spread, skip=[cached("wasPass")])

choose_card = group("Take one card - choose", [
    act("selectCentralWidgetDeck",
        preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"],
                "defaultSelect": SET_SLOTS[0],
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_RULES,
                "aiBotContext.goal": AI_TAKE_GOAL},
        computed={
            "actors": one_list(C("arg1", "current")),
            "playList.0": one_list(C("arg1", "current")),
            "decks": S("sublist", C("list", "setSlots"), P("start", 0),
                       X("end", S("minValue", X("list", S("createList", C("arg1", "oldCount"), P("arg2", SLOTS)))))),
            "question": fmt("takeQuestion", C("arg1", "currentName")),
            "duration": connected_duration(C("element", "current"), PICK_SECONDS),
        },
        svc=[var("pickDeck", obj_get("lastActionResult", C("value", "current"), P("defaultValue", SET_SLOTS[0])))]),
    act("dealDeck", preset={"qnt": 1, "sortBy": "weight", "order": "desc"},
        cached_={"deck": "pickDeck"}, computed={"targets": one_list(C("arg1", "current"))}),
], skip=[cached("wasPass"), cached("wentOut"), lte(C("arg1", "oldCount"), P("arg2", 1))])

take_only_card = group("Take one card - the only one", [
    act("dealDeck", preset={"deck": SET_SLOTS[0], "qnt": 1, "sortBy": "weight", "order": "desc"},
        computed={"targets": one_list(C("arg1", "current"))}),
], skip=[cached("wasPass"), cached("wentOut"), NOT(X("arg", eq(C("arg1", "oldCount"), P("arg2", 1))))])

replace = [act("moveCards", preset={"type": "deck", "from": SET_SLOTS, "to": SCRAP})]
for new_slot, set_slot in zip(NEW_SLOTS, SET_SLOTS):
    replace.append(act("moveCards", preset={"type": "deck", "from": new_slot, "to": set_slot},
                       skip=[deck_empty(new_slot)]))
replace += [
    act("setDeckLabel", preset={"deck": SET_SLOTS[0]},
        computed={"label": fmt("tableLabel", C("arg1", "currentName"), C("arg2", "newValue"))}),
    act("setDeckLabel", preset={"deck": NEW_SLOTS[0]}, cached_={"label": "blankLabel"}),
    act("emptyAction", svc=[
        var("tableCount", cached("playedCount")),
        var("tablePow", cached("newPow")),
        var("tableValue", cached("newValue")),
        var("lastPlayer", cached("current")),
        var("passStreak", 0),
    ]),
]
new_table = group("The play becomes the table", replace, skip=[cached("wasPass")])

went_out = group("Out of cards", [
    act("emptyAction", svc=[var("handOver", True)]),
], skip=[NOT(C("arg", "wentOut"))])

# the second score is the live hand size; only the current player's can have changed this turn
round_status = group("Round status", [
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [X("arg1", one_list(C("arg1", "current"))),
                                                        X("arg2", hand_size(C("playerId", "current"))), P("arg3", True)])}),
    act("emptyAction", svc=[
        var("roundOver", AND(NOT(C("arg", "handOver")),
                             gte(C("arg1", "passStreak"), X("arg2", S("dec", C("arg", "numPlayers")))))),
    ]),
])

round_over = group("Everyone passed", [
    act("animateBox", preset={"animation": "roundWin", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, computed={"userIds": one_list(C("arg1", "lastPlayer"))}),
    act("moveCards", preset={"type": "deck", "from": SET_SLOTS, "to": SCRAP}),
    act("setDeckLabel", preset={"deck": SET_SLOTS[0]},
        computed={"label": fmt("leadLabel", X("arg1", name_of(C("id", "lastPlayer"))))}),
    act("setDeckLabel", preset={"deck": NEW_SLOTS[0]}, cached_={"label": "blankLabel"}),
    act("emptyAction", svc=[
        var("tableCount", 0),
        var("tablePow", 0),
        var("tableValue", ""),
        var("passStreak", 0),
        var("current", cached("lastPlayer")),
    ]),
], skip=[NOT(C("arg", "roundOver"))])

next_player = group("Next player", [
    act("emptyAction", svc=[var("current", cached("nxt"))]),
], skip=[cached("roundOver"), cached("handOver")])

hand_finished = group("Hand finished?", [
    act("removeAllHighlights"),
    act("emptyAction", svc=[var("isActionLoop", NOT(C("arg", "handOver")))]),
])

turn_loop = [turn_prep, lead_turn, follow_turn, after_play, a_pass, a_play, choose_card,
             take_only_card, new_table, went_out, round_status, round_over, next_player, hand_finished]

# ── scoring ─────────────────────────────────────────────────────────────────
score_hand = group("Score the hand", [
    act("emptyAction", svc=[
        var("scorePlayer", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
        var("cardsLeft", hand_size(C("playerId", "scorePlayer"))),
        var("revealText", S("formatString", P("format", "($1)($2)"), C("arg1", "revealText"),
                            X("arg2", fmt("scoreLine", X("arg1", name_of(C("id", "scorePlayer"))), C("arg2", "cardsLeft"))))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "scorePlayer"))), C("arg2", "cardsLeft")])}),
], repeat=REPEAT_PLAYERS)

bust_names = S("listToString", X("list", S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore")))))

announce_hand = group("Announce the hand", [
    act("emptyAction", svc=[
        var("classicOver", gte(X("arg1", S("getMaxCurrentScore")), C("arg2", "classicEnd"))),
        var("bustText", if_else(C("condition", "classicOver"),
                                X("thenValue", fmt("bustLine", X("arg1", bust_names), C("arg2", "classicEnd"), X("arg3", S("getPlayerNameById", C("id", "host.0"))))),
                                C("elseValue", "noBustText"))),
    ]),
    act("createNotification",
        preset={"duration": 8, "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": fmt("outHeader", C("arg1", "currentName")),
            "text": fmt("outText", C("arg1", "revealText"), C("arg2", "bustText")),
        }),
])

# End-of-round host vote — emeralds.json, hoisted the way willpower/expired/pickle do it.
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
    act("moveCards", preset={"type": "deck", "from": [SCRAP, RAMP] + SET_SLOTS + NEW_SLOTS, "to": DECK}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    act("endClip"),
    act("emptyAction", svc=[
        var("roundIndex", S("inc", C("arg", "roundIndex"))),
        # the seat to the left of the previous hand's first player leads the next hand
        var("handLeader", S("nextPlayer", C("playersList", "players"), C("playerId", "handLeader"))),
        var("currentMaxScore", S("getMaxCurrentScore")),
    ]),
], check_win=True)

change_players = group("Change players", [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", LEN(C("list", "players"))),
        var("handLeader", if_else(X("condition", S("contains", C("list", "players"), C("element", "handLeader"))),
                                  C("thenValue", "handLeader"), C("elseValue", "players.0"))),
    ]),
], flags={"turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True})

game_loop = [
    tutorial_group,
    hand_setup,
    turn_loop,
    score_hand,
    announce_hand,
    play_again_vote,
    reset_scores,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
# Points are penalties, so a joiner starts on the current MAXIMUM (worst) score
# rather than the minimum — nobody can win by joining late (Pickle's rule).
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("players", S("allPlayers")),
        var("numPlayers", LEN(C("list", "players"))),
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
        var("numPlayers", LEN(C("list", "players"))),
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
                        X("condition", eq(X("arg1", LEN(X("list", S("getPlayersWithMinScore")))), P("arg2", 1))),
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

# ── describe ────────────────────────────────────────────────────────────────
describe = {
    "name": "Odometer",
    "demo": False,
    "parallel": False,
    "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",
    "banner": IMG["banner"],
    "description": {
        "summary": "Beat the table with a bigger or better set of one number or one colour. First to empty their hand wins the round.",
        "description_title": "Odometer Overview",
        "# Players": f"{MIN_PLAYERS}-{MAX_PLAYERS}",
        "players": f"{MIN_PLAYERS}-{MAX_PLAYERS}",
        "Duration": "5 mins/round",
    },
    "rules": [
        {
            "name": "Basic Rules",
            "icon": "icon.png",
            "content": [
                {"title": "The deck",
                 "text": "54 cards: the digits 1 to 9 in six colours (red, blue, green, yellow, purple, orange), one of each. Every hand, each player is dealt 9 cards.<br><br>The goal is to be the first to empty your hand. When someone does, every card still in your hand is one penalty point. Fewest points wins."},
                {"title": "Leading",
                 "text": "The leader plays ONE card face up to the table. Then, going round the table, each player either beats the table or passes.<br><br>If a leader's whole hand is one number or one colour, they may play all of it at once - and the hand ends on the spot."},
                {"title": "Beating the table",
                 "text": "To beat the table, play a set with the SAME NUMBER of cards as the table or EXACTLY ONE MORE. All the cards in your set must share one number or one colour, and the set must be worth more than the table.<br><br>A set is worth its digits read from highest to lowest: a 2 and an 8 are worth 82 (not 28), and a 2, a 4 and a 9 are worth 942. So a set one card bigger always wins, and among sets of the same size the higher digits win."},
                {"title": "Take one card",
                 "text": "After you beat a set, you must take ONE card from the beaten set into your hand - click the one you want. The rest of that set is scrapped. If you have just emptied your hand, you take nothing: the hand is over."},
                {"title": "Passing",
                 "text": "To pass, confirm with nothing selected. Passing does not knock you out: you may play again on your next turn. When everyone else has passed in turn after a play, the table is cleared and the last player to play leads a fresh round with one card."},
                {"title": "Scores",
                 "text": "Points are penalties. Your total is the big score on your camera; the small score (🃏) is how many cards each player has left in their hand right now. Between hands, the player to the left of the previous first player leads."},
            ],
        },
        {
            "name": "Win Conditions",
            "icon": "icon.png",
            "content": [
                {"title": "Fewest points wins",
                 "text": "After every hand the host decides whether to keep playing (keeping or resetting the scores) or to end the game. When the game ends, the player with the FEWEST points wins; ties share the win.<br><br>The classic game ends as soon as someone reaches 15 points. Odometer tells the table when that happens and leaves the decision to the host."},
            ],
        },
        {
            "name": "Mechanics",
            "icon": "icon.png",
            "content": [
                {"title": "Playing a set",
                 "text": "On your turn, click the cards you want to play and confirm. If the set is not legal, the game tells you why and you can pick again. Leaders have 30 seconds (a random card is played if time runs out); everyone else has 30 seconds, and running out of time counts as a pass. Choosing the card to take has a 20-second timer and defaults to the first card of the beaten set."},
                {"title": "The table",
                 "text": "The top row of the table shows the set to beat, one card per slot, with its value in the label. Your play appears in the bottom row while you choose the card to take, then moves up to become the new table."},
                {"title": "Late joiners",
                 "text": "Players can join or leave between hands. A player who joins mid-game starts on the highest current score, so nobody can win by arriving late."},
            ],
        },
    ],
    "tags": ["card game", "strategic", "new"],   # "new" for the 2026-10-01 production launch
}

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import americanize as review_americanize
json.dump(review_americanize(describe), open(OUT_DESCRIBE, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS), "strings")
print("wrote", OUT_DESCRIBE)
