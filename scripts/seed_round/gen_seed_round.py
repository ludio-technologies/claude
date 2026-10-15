#!/usr/bin/env python3
"""Build game_jsons/seed_round.json — Portfolio (ex-Seed Round; Startups retheme).

Renamed 2026-10-14 (display name only: files, deck and setup id keep the
seed_round slug). Skeleton from the wave-1 Expired build: the validator-approved
hoisted tutorial mixVote, host snippet, welcome notification, Emeralds
play-again vote + postGame winner, spectator transitions. All player-facing
copy lives in gameInitOptions.strings.Default.

Board (Ankit 2026-10-14: one row per startup, so it never grows taller; rebuilt
every game). rows = 5 startups, columns = market + one per player:
  [mkt_<c>, tab_0_<c>, …, tab_<n-1>_<c>]    for each startup c
  market label = "M" / "M 3🪙"; portfolio label = owner's name,
  with a crown on the board seat. changeLayout.percent grows with players.

The choices are ACTION CARDS in every hand (Draw / Take / Invest / Sell), dealt
at the start of each game; a played one goes straight back into the hand.
The deck and the set-aside cards are off the board.

Rules implemented (Startups, Oink Games): draw from the deck after paying 1
coin onto every market card whose startup's board seat you do not hold, or
take a market card (and its bounty) of a startup whose seat you do not hold;
then invest one card into your portfolio or put one on the market (never the
startup you just took from the market). Strictly the most visible shares of a
startup takes its board seat. When the deck runs out, hands join portfolios and
each sole majority holder collects from every other holder, 1 coin per share,
which is worth PAYOUT_MULT to the receiver (the original's 1 -> 3 coin flip).

  python3 scripts/seed_round/gen_seed_round.py
  python3 documentation/validate_game_json.py game_jsons/seed_round.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "seed_round_images.json")))
OUT = os.path.join(REPO, "game_jsons", "seed_round.json")

START_COINS = 10          # everyone's float at the start of a game
PAYOUT_MULT = 3           # a paid coin flips to its "3" side for the receiver
HAND_SIZE = 3
VAULT_SIZE = 5            # cards removed unseen every game
MAX_PLAYERS = 7
TAKE_SECONDS = 30
DEST_SECONDS = 20
PLAY_SECONDS = 30
TURN_CAP_PER_PLAYER = 30  # safety: a game also ends after this many turns per player
# board width: 45% at 3 players (4 columns) up to 65% at 7 players (8 columns)
# changeLayout.percent by player count (index = numPlayers): 45% at 3 players up to 55% at 7 (Ankit 2026-10-15)
LAYOUT_PCT_BY_N = [45, 45, 45, 45, 48, 50, 53, 55]

# Bloom (5 shares) was cut 2026-10-15 to shorten the game and drop a board row; its art is still uploaded.
COMPANIES = ["volt", "nimbus", "forge", "tidal", "orbit"]
CO_NAMES = {"volt": "Volt", "nimbus": "Nimbus", "forge": "Forge", "tidal": "Tidal", "orbit": "Orbit"}
CO_SHARES = {"volt": 6, "nimbus": 7, "forge": 8, "tidal": 9, "orbit": 10}
N_CO = len(COMPANIES)

ACTIONS = ["act_draw", "act_take", "act_invest", "act_sell"]
N_ACTIONS = len(ACTIONS)

# the widget deck list for each player count n (index n): row-major, one row per startup
WIDGET_DECKS_BY_N = [[d for ci, c in enumerate(COMPANIES) for d in [f"mkt_{c}"] + [f"tab_{i}_{ci}" for i in range(n)]]
                     for n in range(MAX_PLAYERS + 1)]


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


def obj_get(obj, key_param, default=0):
    return S("getCachedObjectValue", P("objectName", obj), key_param, P("defaultValue", default))


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def deck_len(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def one_list(param):
    return S("createList", param)


def eq(a, b):
    return S("equals", a, b)


def neq(a, b):
    return S("notEqual", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def if_else(cond, then, else_):
    return S("ifElse", cond, then, else_)


def player_at(index_param):
    return S("selectElement", C("list", "players"), index_param)


def connected_duration(player_var, secs):
    return if_else(X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", player_var))),
                   P("thenValue", secs), P("elseValue", 1))


def tab_deck(row_param, col_param):
    return S("formatString", P("format", "tab_($1)_($2)"), row_param, col_param)


def mkt_deck(co_param):
    return S("formatString", P("format", "mkt_($1)"), co_param)


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Portfolio!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Portfolio",
    "tut1Text": "Five startups are raising money: <b>Volt (6 shares), Nimbus (7), Forge (8), Tidal (9) and Orbit (10)</b>. Everyone starts with <b>10 coins</b> and 3 share cards in hand; 5 cards are set aside unseen. Own the <b>most shares</b> of a startup when the deck runs out and every other investor pays you.",
    "tut2Header": "Your turn, step 1: get a card",
    "tut2Text": "Your hand holds four <b>action cards</b>. Play <b>DRAW</b> to take the top card of the deck - but first drop <b>1 coin onto every card in the market</b>. Or play <b>TAKE</b> and click a market card to pocket the coins piled on it. Coins are your score, shown on your camera.",
    "tut3Header": "Your turn, step 2: play a card",
    "tut3Text": "Then play <b>INVEST</b> to put one of your share cards face-up in your column of the board, or <b>SELL</b> to put one up for sale in the market column (not the startup you just took from the market). Every startup has its own row; the counters show who holds how many shares.",
    "tut4Header": "The board seat",
    "tut4Text": "Whoever has <b>strictly the most</b> visible shares of a startup takes its <b>board seat</b> (the 👑 on their cell). A seat holder pays nothing onto that startup's market cards - but is <b>not allowed to take them</b> from the market. Hide shares in your hand to spring a surprise majority!",
    "tut5Header": "Payday",
    "tut5Text": "When the deck runs out, hands join the portfolios. For each startup, the sole majority holder collects <b>1 coin per share</b> from every other holder - and each coin received counts <b>3</b>. Ties pay nobody. Most coins wins. Play again and keep scores to carry your money into the next round.",
    "gameHeader": "Portfolio: round ($1)",
    "gameText": "<b>($1)</b> opens the round. ($2) cards in the deck, 5 set aside. Everyone holds 3 share cards.",
    "takeQuestion": "($1): play DRAW (pay ($2) coin(s) into the market; ($3) cards left) or TAKE a market card and its coins. Your board seats: ($4).",
    "noneWord": "none",
    "pickTakeQuestion": "($1), click the market card you want to take.",
    "destQuestionDraw": "($1): play INVEST to add a card to your portfolio, or SELL to put one on the market.",
    "destQuestionTake": "($1): play INVEST to add a card to your portfolio, or SELL to put one on the market (not ($2)).",
    "pickInvestCard": "($1), pick the card to invest in your portfolio.",
    "pickMarketCard": "($1), pick the card to put up for sale in the market.",
    "moveHeader": "($1)'s move",
    "moveText": "($1)<br/>($2)($3)",
    "drewLine": "($1) draws from the deck, paying ($2) coin(s) into the market.",
    "tookLine": "($1) takes ($2) from the market (+($3) coin(s)).",
    "investLine": "Invests in <b>($1)</b> - now ($2) share(s).",
    "marketLine": "Puts <b>($1)</b> up for sale in the market.",
    "chipLineFmt": "<br/><b>($1) takes the ($2) board seat!</b>",
    "noChipLine": "",
    "marketLabel": "M",
    "coinsOne": "M 1🪙",
    "coinsMany": "M ($1)🪙",
    "emptyLabel": "",
    "seatLabelFmt": "👑 ($1)",
    "deckEmptyHeader": "The deck is empty!",
    "turnCapHeader": "Trading closes!",
    "deckEmptyText": "Hands join the portfolios. Time to settle up.",
    "payoutHeader": "Payday",
    "payoutText": "($1)<br/>($2)",
    "noInvestorsLine": "<b>($1)</b>: no investors.",
    "tieLine": "<b>($1)</b>: tied at ($2) share(s) - nobody gets paid.",
    "majorityLine": "<b>($1)</b>: ($2) holds the majority with ($3) share(s).",
    "playerLine": "<b>($1)</b>: collected ($2), paid ($3) - now <b>($4) coins</b>.",
    "leaderHeader": "($1) lead(s) the round with ($2) coins!",
    "clipTitle": "Portfolio",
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
    "coNames": CO_NAMES,
}


# ── gameInitOptions ─────────────────────────────────────────────────────────
images = {
    "banner": {"url": IMG["banner"]},
    "wallpaper": {"url": IMG["wallpaper"]},
    "board": {"url": IMG["board"]},
    "cardback": {"url": IMG["cardback"]},
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}
for c in COMPANIES:
    images[c] = {"url": IMG[c]}
    images["empty_" + c] = {"url": IMG["empty_" + c]}
for a in ACTIONS:
    images[a] = {"url": IMG[a]}

game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 3,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [4, 5],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 20,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Rival investors chasing the same five startups.",
                "color": "#34a870", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Investor",
                "description": "Buy shares, corner the majority, and make the other investors pay.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "an ",
            },
            "isDefaultRole": True,
            "isRequired": True,
        }
    ],
    "rolesPreset": {},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/seed_round/winner.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "draw": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            # gen_seed_round_sounds.py: Freesound, CC0 / CC BY 4.0 (credits there)
            "take": "https://res.cloudinary.com/liars-club/video/upload/audio/portfolio/take.mp3",
            "invest": "https://res.cloudinary.com/liars-club/video/upload/audio/portfolio/invest.mp3",
            "sell": "https://res.cloudinary.com/liars-club/video/upload/audio/portfolio/sell.mp3",
            "payday": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "backgroundColor": "#f4f1e8",
    "textColor": "#1c2030",
    "borderColor": "#34a870",
    "cardHandBackgroundImage": IMG["board"],  # the hand sits on the board's own background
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
    var("turnCount", 0),
    var("playAgain", True),
    var("reset", True),
    var("startCoins", START_COINS),
    var("payoutMult", PAYOUT_MULT),
    var("companies", COMPANIES),
    var("coIdx", {c: i for i, c in enumerate(COMPANIES)}),
    var("slotCo", {f"mkt_{c}": c for c in COMPANIES}),
    var("widgetDecksByN", WIDGET_DECKS_BY_N),
    var("layoutPctByN", LAYOUT_PCT_BY_N),
    var("widgetDecks", []),
    var("getOptsBoth", ["act_draw", "act_take"]),
    var("getOptsDraw", ["act_draw"]),
    var("getOptsTake", ["act_take"]),
    var("destOpts", ["act_invest", "act_sell"]),
    var("getOpts", []),
    var("emptyList", []),
    var("chipOf", {}),
    var("mktCoins", {}),
    var("coMax", {}),
    var("coHolder", {}),
    var("coTie", {}),
    var("earned", {}),
    var("paid", {}),
    var("takeDecks", []),
    var("clickDecks", []),
    var("destDecks", []),
    var("myChips", []),
    var("handSuits", []),
    var("otherSuits", []),
    var("companyLines", ""),
    var("playerLines", ""),
    var("winners", []),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": S("formatString", C("format", "welcomeText"),
                        X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — validator-approved hoisted form (shark/expired); the
# "Everybody!" comparison stays literal for parity.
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
# Cards-in-hand second score, Parrot Party's joker format (Ankit 2026-10-01: the second score shows
# something live and useful). Refreshed for everyone before play and at the end of every turn.
SHOW_HAND = act("showScore", preset={"secondScore": True, "format": "($1)🃏"},
                cached_={"from": "players", "to": "players"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL"},
             computed={"percent": S("selectElement", C("list", "layoutPctByN"), C("index", "numPlayers"))})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createDeck", preset={"name": "seed_round_cards", "set": "all", "customName": "supply"}),
    # off the board: the draw deck, the set-aside cards, one pool per action card
    act("createCustomDeck", preset={"name": "deck", "facedown": True, "counter": True, "cardback": "cardback"}),
    act("createCustomDeck", preset={"name": "vault", "facedown": True, "cardback": "cardback"}),
] + [
    act("createCustomDeck", preset={"name": f"pool_{a}"}) for a in ACTIONS
] + [
    # market column, then one portfolio column per seat (MAX_PLAYERS exist; the widget shows numPlayers)
    act("createCustomDeck", preset={"name": f"mkt_{c}", "public": True, "counter": True, "enlargeOnHover": True,
                                    "emptyImage": f"empty_{c}"})
    for c in COMPANIES
] + [
    act("createCustomDeck", preset={"name": f"tab_{i}_{ci}", "public": True, "counter": True,
                                    "enlargeOnHover": True, "emptyImage": f"empty_{c}"})
    for i in range(MAX_PLAYERS) for ci, c in enumerate(COMPANIES)
] + [
    act("createCustomDeck", preset={"name": "played"}),
    act("createCustomDeck", preset={"name": "actPlayed"}),
] + [
    act("moveCards", preset={"type": "deck", "from": "supply", "to": f"pool_{a}", "cardType": a}) for a in ACTIONS
] + [
    act("moveCards", preset={"type": "deck", "from": "supply", "to": "deck", "facedown": True}),
    act("setImagesRow", preset={"maxHeight": 140, "images": ["transparent"]}),
    SHOW_SCORE,
    SHOW_HAND,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
REPEAT_COMPANIES = {"qnt": N_CO}
REPEAT_CO_X_PLAYERS = {"qnt": S("multiply", P("arg1", N_CO), C("arg2", "numPlayers"))}
SKIP_NOT_DREW = [NOT(C("arg", "drew"))]
SKIP_DREW = [cached("drew")]
SKIP_TO_MARKET = [cached("toMarket")]
SKIP_NOT_TO_MARKET = [NOT(C("arg", "toMarket"))]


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
    tut("tut2Header", "tut2Text", images=["act_draw", "act_take"]),
    tut("tut3Header", "tut3Text", images=["act_invest", "act_sell"]),
    tut("tut4Header", "tut4Text", images=["orbit", "tidal"]),
    tut("tut5Header", "tut5Text", image="winner", duration=18),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

# Rebuilt every game so a roster change at the loop boundary gets its own column.
setup_board = group("Setup board", [
    act("emptyAction", svc=[
        var("widgetDecks", S("selectElement", C("list", "widgetDecksByN"), C("index", "numPlayers"))),
    ]),
    LAYOUT,
    act("createGenericCardWidget",
        preset={"ratio": "0.77", "cardback": "cardback", "backgroundImage": "board"},
        cached_={"decks": "widgetDecks"},
        computed={"dimensions": S("createList", P("arg1", N_CO), X("arg2", S("inc", C("arg", "numPlayers"))))}),
])

start_clip = group("Start recording", [
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)

fund_players = group("Fund players", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), C("arg2", "startCoins")])}),
], skip=[NOT(C("arg", "reset"))])

# Every portfolio cell back into the deck, labels cleared (no-op on game 1).
gather_cells = group("Gather portfolios", [
    act("emptyAction", svc=[
        var("cellDeck", tab_deck(X("arg1", S("integerDivide", C("arg1", "repeatIndex"), P("arg2", N_CO))),
                                 X("arg2", S("remainder", C("arg1", "repeatIndex"), P("arg2", N_CO))))),
        var("cellCount", deck_len(C("deck", "cellDeck"))),
    ]),
    act("moveCards", preset={"type": "deck", "to": "deck", "facedown": True}, cached_={"from": "cellDeck"},
        skip=eq(C("arg1", "cellCount"), P("arg2", 0))),
    act("setDeckLabel", cached_={"deck": "cellDeck", "label": "emptyLabel"}),
], repeat={"qnt": MAX_PLAYERS * N_CO})

gather_market = group("Gather market", [
    act("moveCards", preset={"type": "deck", "from": f"mkt_{c}", "to": "deck", "facedown": True},
        skip=eq(X("arg1", deck_len(P("deck", f"mkt_{c}"))), P("arg2", 0)))
    for c in COMPANIES
] + [
    act("setDeckLabel", preset={"deck": f"mkt_{c}"}, cached_={"label": "marketLabel"}) for c in COMPANIES
] + [
    act("moveCards", preset={"type": "deck", "from": "vault", "to": "deck", "facedown": True},
        skip=eq(X("arg1", deck_len(P("deck", "vault"))), P("arg2", 0))),
])

new_game = group("New game", [
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", C("arg1", "starterIdx"), C("arg2", "numPlayers"))),
        var("starter", player_at(C("index", "turnIdx"))),
        var("turnCount", 0),
        var("maxTurns", S("multiply", P("arg1", TURN_CAP_PER_PLAYER), C("arg2", "numPlayers"))),
        var("chipOf", S("createDict", C("keys", "companies"),
                        X("values", S("createItemList", P("length", N_CO), P("item", ""))))),
        var("mktCoins", S("createDict", C("keys", "companies"),
                          X("values", S("createItemList", P("length", N_CO), P("item", 0))))),
        var("coMax", S("createDict", C("keys", "companies"),
                       X("values", S("createItemList", P("length", N_CO), P("item", 0))))),
        var("coHolder", S("createDict", C("keys", "companies"),
                          X("values", S("createItemList", P("length", N_CO), P("item", ""))))),
        var("coTie", S("createDict", C("keys", "companies"),
                       X("values", S("createItemList", P("length", N_CO), P("item", False))))),
        var("earned", S("createDict", C("keys", "players"),
                        X("values", S("createItemList", C("length", "numPlayers"), P("item", 0))))),
        var("paid", S("createDict", C("keys", "players"),
                      X("values", S("createItemList", C("length", "numPlayers"), P("item", 0))))),
        var("companyLines", ""),
        var("playerLines", ""),
    ]),
    act("shuffleDeck", preset={"deck": "deck"}),
    act("moveCards", preset={"type": "deck", "from": "deck", "to": "vault", "qnt": VAULT_SIZE, "facedown": True}),
    act("dealDeck", preset={"deck": "deck", "qnt": HAND_SIZE, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
] + [
    # one of each action card per hand: recalled from this roster, then dealt out again
    a for act_name in ACTIONS for a in (
        act("recallCards", preset={"deck": f"pool_{act_name}", "type": act_name}, cached_={"targets": "players"}),
        act("dealDeck", preset={"deck": f"pool_{act_name}", "qnt": 1, "sortBy": "weight", "order": "asc"},
            cached_={"targets": "players"}),
    )
] + [
    act("showAllPlayersHands"),
])

# every portfolio cell carries its owner's name (flattened player x startup pass)
label_cells = group("Label portfolio cells", [
    act("setDeckLabel", computed={
        "deck": tab_deck(X("arg1", S("integerDivide", C("arg1", "repeatIndex"), P("arg2", N_CO))),
                         X("arg2", S("remainder", C("arg1", "repeatIndex"), P("arg2", N_CO)))),
        "label": name_of(X("id", player_at(X("index", S("integerDivide", C("arg1", "repeatIndex"), P("arg2", N_CO)))))),
    }),
], repeat={"qnt": S("multiply", P("arg1", N_CO), C("arg2", "numPlayers"))})

announce = group("Announce game", [
    act("createNotification", preset={"duration": 5}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameHeader", C("arg1", "round")),
            "text": fmt("gameText", X("arg1", name_of(C("id", "starter"))), X("arg2", deck_len(P("deck", "deck")))),
        }),
])

# ── turn loop ───────────────────────────────────────────────────────────────
turn_setup = group("Turn setup", [
    act("emptyAction", svc=[
        var("currentPlayer", player_at(C("index", "turnIdx"))),
        var("pIdx", cached("turnIdx")),
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("coins", S("getPlayerScore", C("playerId", "currentPlayer"))),
        var("turnCount", S("inc", C("arg", "turnCount"))),
        var("payCount", 0),
        var("takeDecks", []),
        var("myChips", []),
        var("drew", False),
        var("takenCo", ""),
        var("takenName", ""),
        var("gained", 0),
        var("dest", "act_invest"),
        var("toMarket", False),
        var("myCount", 0),
        var("otherMax", 0),
        var("gainsChip", False),
    ]),
])

# What the market costs / offers the current player: 1 coin per card of every
# startup whose board seat they do NOT hold; those same cards are takeable.
scan_market = group("Scan market", [
    act("emptyAction", svc=[
        var("co", S("selectElement", C("list", "companies"), C("index", "repeatIndex"))),
        var("slotDeck", mkt_deck(C("arg1", "co"))),
        var("slotN", deck_len(C("deck", "slotDeck"))),
        var("holdsSeat", eq(X("arg1", obj_get("chipOf", C("value", "co"), "")), C("arg2", "currentPlayer"))),
        var("payable", AND(X("a", NOT(C("arg", "holdsSeat"))), X("b", gt(C("arg1", "slotN"), P("arg2", 0))))),
        var("payCount", S("add", C("arg1", "payCount"),
                          X("arg2", if_else(C("condition", "payable"), C("thenValue", "slotN"), P("elseValue", 0))))),
        var("takeDecks", if_else(C("condition", "payable"),
                                 X("thenValue", S("append", C("list", "takeDecks"), C("element", "slotDeck"))),
                                 C("elseValue", "takeDecks"))),
        var("myChips", if_else(C("condition", "holdsSeat"),
                               X("thenValue", S("append", C("list", "myChips"),
                                                X("element", obj_get("coNames", C("value", "co"), "")))),
                               C("elseValue", "myChips"))),
    ]),
], repeat=REPEAT_COMPANIES)

def play_action(options_var, default, question, seconds, choice_var):
    """The current player plays one of their action cards (Oxygen's pattern); only the cards named in
    `options_var` are playable. A timeout plays a random playable one; anything else falls back to
    `default`. The card goes straight back into the hand."""
    return [
        act("playCards",
            preset={"minCards": 1, "maxCards": 1, "oneClick": True, "target": "actPlayed", "playable": "availableCards",
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"actor": "currentPlayer", "playableInclude.cards": options_var},
            computed={
                "playList.0": one_list(C("arg1", "currentPlayer")),
                "notification": question,
                "duration": connected_duration("currentPlayer", seconds),
            },
            post="playOneRandomCard",
            svc=[
                var(choice_var, S("getCardField",
                                  X("cardId", S("selectElement", C("list", "lastActionResult.cards"), P("index", 0))),
                                  P("field", "name"))),
                var(choice_var, if_else(X("condition", S("contains", C("list", options_var), C("element", choice_var))),
                                        C("thenValue", choice_var), P("elseValue", default))),
            ]),
        act("dealDeck", preset={"deck": "actPlayed", "sortBy": "weight", "order": "asc"},
            computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    ]


take_or_draw = group("Draw or take", [
    act("emptyAction", svc=[
        var("canDraw", OR(X("a", gte(C("arg1", "coins"), C("arg2", "payCount"))),
                          X("b", eq(C("arg1", "payCount"), P("arg2", 0))))),
        var("canTake", gt(X("arg1", S("listLength", C("list", "takeDecks"))), P("arg2", 0))),
        var("getOpts", if_else(X("condition", AND(C("a", "canDraw"), C("b", "canTake"))),
                               C("thenValue", "getOptsBoth"),
                               X("elseValue", if_else(C("condition", "canDraw"), C("thenValue", "getOptsDraw"),
                                                      C("elseValue", "getOptsTake"))))),
        var("getDefault", if_else(C("condition", "canDraw"), P("thenValue", "act_draw"), P("elseValue", "act_take"))),
        var("seatsText", if_else(X("condition", gt(X("arg1", S("listLength", C("list", "myChips"))), P("arg2", 0))),
                                 X("thenValue", S("listToString", C("list", "myChips"))),
                                 C("elseValue", "noneWord"))),
    ]),
    act("highlightPlayers", preset={"color": "red"},
        computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
    *play_action("getOpts", "act_draw",
                 fmt("takeQuestion", C("arg1", "currentName"), C("arg2", "payCount"),
                     X("arg3", deck_len(P("deck", "deck"))), C("arg4", "seatsText")),
                 TAKE_SECONDS, "getChoice"),
    act("emptyAction", svc=[
        # a fallback the player could not actually make becomes the one they could
        var("drew", OR(X("a", AND(X("a", eq(C("arg1", "getChoice"), P("arg2", "act_draw"))), C("b", "canDraw"))),
                       X("b", NOT(C("arg", "canTake"))))),
        var("clickedDeck", S("selectElement", X("list", S("append", C("list", "takeDecks"), P("element", "deck"))),
                             P("index", 0))),
    ]),
])

# TAKE: click which market card, unless only one is on offer
pick_market = group("Pick a market card", [
    act("selectCentralWidgetDeck",
        preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
        cached_={"decks": "takeDecks", "defaultSelect": "clickedDeck"},
        computed={
            "actors": one_list(C("arg1", "currentPlayer")),
            "playList.1": one_list(C("arg1", "currentPlayer")),
            "question": fmt("pickTakeQuestion", C("arg1", "currentName")),
            "duration": connected_duration("currentPlayer", TAKE_SECONDS),
        },
        svc=[
            var("clickedDeck", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                 C("value", "currentPlayer"), C("defaultValue", "clickedDeck"))),
        ]),
], skip=[OR(C("a", "drew"), X("b", eq(X("arg1", S("listLength", C("list", "takeDecks"))), P("arg2", 1))))])

taken_co = group("Taken startup", [
    act("emptyAction", svc=[
        var("takenCo", obj_get("slotCo", C("value", "clickedDeck"), "")),
        var("takenName", obj_get("coNames", C("value", "takenCo"), "")),
    ]),
], skip=SKIP_DREW)

draw_card = group("Draw", [
    act("dealDeck", preset={"deck": "deck", "qnt": 1, "sortBy": "weight", "order": "asc",
                            "sounds.list": ["soundboard.draw"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "delta"], [X("arg1", one_list(C("arg1", "currentPlayer"))), X("arg2", S("negate", C("arg", "payCount")))])},
        skip=eq(C("arg1", "payCount"), P("arg2", 0))),
], skip=SKIP_NOT_DREW)

pay_market = group("Pay the market", [
    act("emptyAction", svc=[
        var("co", S("selectElement", C("list", "companies"), C("index", "repeatIndex"))),
        var("slotDeck", mkt_deck(C("arg1", "co"))),
        var("slotN", deck_len(C("deck", "slotDeck"))),
        var("holdsSeat", eq(X("arg1", obj_get("chipOf", C("value", "co"), "")), C("arg2", "currentPlayer"))),
        var("slotAdd", if_else(X("condition", OR(C("a", "holdsSeat"), X("b", eq(C("arg1", "slotN"), P("arg2", 0))))),
                               P("thenValue", 0), C("elseValue", "slotN"))),
        var("mktCoins", obj_set("mktCoins", C("fieldName", "co"),
                                X("value", S("add", X("arg1", obj_get("mktCoins", C("value", "co"))), C("arg2", "slotAdd"))))),
        var("slotCoins", obj_get("mktCoins", C("value", "co"))),
    ]),
    act("setDeckLabel", cached_={"deck": "slotDeck"},
        computed={"label": if_else(X("condition", eq(C("arg1", "slotCoins"), P("arg2", 1))),
                                   C("thenValue", "coinsOne"),
                                   X("elseValue", fmt("coinsMany", C("arg1", "slotCoins"))))},
        skip=eq(C("arg1", "slotAdd"), P("arg2", 0))),
], skip=SKIP_NOT_DREW, repeat=REPEAT_COMPANIES)

take_card = group("Take from market", [
    act("emptyAction", svc=[
        var("gained", obj_get("mktCoins", C("value", "takenCo"))),
        var("mktCoins", obj_set("mktCoins", C("fieldName", "takenCo"), P("value", 0))),
    ]),
    act("dealDeck", preset={"qnt": 1, "sortBy": "weight", "order": "asc",
                            "sounds.list": ["soundboard.take"], "sounds.waitForSoundEnd": False},
        cached_={"deck": "clickedDeck", "playList.0": "players"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "delta"], [X("arg1", one_list(C("arg1", "currentPlayer"))), C("arg2", "gained")])},
        skip=eq(C("arg1", "gained"), P("arg2", 0))),
    act("setDeckLabel", cached_={"deck": "clickedDeck", "label": "marketLabel"}),
], skip=SKIP_DREW)

# Invest is always possible; Sell only if the hand holds a startup other than
# the one just taken from the market (the action cards' suit doesn't count).
choose_dest = group("Destination options", [
    act("emptyAction", svc=[
        var("handCards", S("playerHand", C("playerId", "currentPlayer"))),
        var("handSuits", S("getObjectFieldList", C("list", "handCards"), P("field", "suit"))),
        var("otherSuits", S("listsSubtract", X("list1", S("unique", C("list", "handSuits"))),
                            X("list2", S("createList", C("arg1", "takenCo"), P("arg2", "action"))))),
        var("canDump", gt(X("arg1", S("listLength", C("list", "otherSuits"))), P("arg2", 0))),
        var("destQuestion", if_else(C("condition", "drew"),
                                    X("thenValue", fmt("destQuestionDraw", C("arg1", "currentName"))),
                                    X("elseValue", fmt("destQuestionTake", C("arg1", "currentName"), C("arg2", "takenName"))))),
    ]),
])

# Only asked when Sell is possible; otherwise the card is invested.
dest_click = group("Invest or sell?", [
    *play_action("destOpts", "act_invest", cached("destQuestion"), DEST_SECONDS, "dest"),
], skip=[NOT(C("arg", "canDump"))])

play_card = group("Play a card", [
    act("emptyAction", svc=[
        var("toMarket", eq(C("arg1", "dest"), P("arg2", "act_sell"))),
        var("excludeSuits", if_else(C("condition", "toMarket"),
                                    X("thenValue", S("createList", P("arg1", "action"), C("arg2", "takenCo"))),
                                    X("elseValue", one_list(P("arg1", "action"))))),
        var("playPrompt", if_else(C("condition", "toMarket"),
                                  X("thenValue", fmt("pickMarketCard", C("arg1", "currentName"))),
                                  X("elseValue", fmt("pickInvestCard", C("arg1", "currentName"))))),
    ]),
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "target": "played",
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "notification": "playPrompt", "playableExclude.suits": "excludeSuits"},
        computed={
            "playList.0": one_list(C("arg1", "currentPlayer")),
            "duration": connected_duration("currentPlayer", PLAY_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("lastCardPlayed", S("selectElement",
                                    X("list", obj_get("lastActionResult", P("value", "cards"), [])),
                                    P("index", 0))),
            var("playedCo", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "suit"))),
            var("playedName", obj_get("coNames", C("value", "playedCo"), "")),
            var("playedCoIdx", obj_get("coIdx", C("value", "playedCo"), 0)),
        ]),
])

resolve_invest = group("Invest", [
    act("emptyAction", preset={"sounds.list": ["soundboard.invest"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"},
        svc=[var("cellDeck", tab_deck(C("arg1", "pIdx"), C("arg2", "playedCoIdx")))]),
    act("moveCards", preset={"type": "deck", "from": "played"}, cached_={"to": "cellDeck"}),
    # read the cell size in a separate action so the move has definitely landed
    act("emptyAction", svc=[var("myCount", deck_len(C("deck", "cellDeck"))), var("otherMax", 0)]),
], skip=SKIP_TO_MARKET)

scan_rivals = group("Scan rivals", [
    act("emptyAction", svc=[
        var("rival", player_at(C("index", "repeatIndex"))),
        var("rivalCount", if_else(X("condition", eq(C("arg1", "rival"), C("arg2", "currentPlayer"))),
                                  P("thenValue", 0),
                                  X("elseValue", deck_len(X("deck", tab_deck(C("arg1", "repeatIndex"), C("arg2", "playedCoIdx"))))))),
        var("otherMax", S("maxValue", X("list", S("createList", C("arg1", "otherMax"), C("arg2", "rivalCount"))))),
    ]),
], skip=SKIP_TO_MARKET, repeat=REPEAT_PLAYERS)

seat_check = group("Board seat check", [
    act("emptyAction", svc=[
        var("prevHolder", obj_get("chipOf", C("value", "playedCo"), "")),
        var("hadHolder", neq(C("arg1", "prevHolder"), P("arg2", ""))),
        var("gainsChip", AND(X("a", gt(C("arg1", "myCount"), C("arg2", "otherMax"))),
                             X("b", neq(C("arg1", "prevHolder"), C("arg2", "currentPlayer"))))),
        var("prevCell", tab_deck(X("arg1", S("indexOf", C("list", "players"), C("element", "prevHolder"))),
                                 C("arg2", "playedCoIdx"))),
        var("chipOf", obj_set("chipOf", C("fieldName", "playedCo"),
                              X("value", if_else(C("condition", "gainsChip"), C("thenValue", "currentPlayer"),
                                                 C("elseValue", "prevHolder"))))),
        var("chipLine", if_else(C("condition", "gainsChip"),
                                X("thenValue", fmt("chipLineFmt", C("arg1", "currentName"), C("arg2", "playedName"))),
                                C("elseValue", "noChipLine"))),
    ]),
    # the crown moves: the old holder's cell goes back to just their name
    act("setDeckLabel", cached_={"deck": "prevCell"}, computed={"label": name_of(C("id", "prevHolder"))},
        skip=[NOT(C("arg", "gainsChip")), NOT(C("arg", "hadHolder"))]),
    act("setDeckLabel", cached_={"deck": "cellDeck"}, computed={"label": fmt("seatLabelFmt", C("arg1", "currentName"))},
        skip=[NOT(C("arg", "gainsChip"))]),
], skip=SKIP_TO_MARKET)

resolve_market = group("To market", [
    act("emptyAction", preset={"sounds.list": ["soundboard.sell"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, svc=[var("chipLine", cached("noChipLine"))]),
    act("moveCards", preset={"type": "deck", "from": "played"}, computed={"to": mkt_deck(C("arg1", "playedCo"))}),
], skip=SKIP_NOT_TO_MARKET)

summary = group("Turn summary", [
    act("emptyAction", svc=[
        var("takeLine", if_else(C("condition", "drew"),
                                X("thenValue", fmt("drewLine", C("arg1", "currentName"), C("arg2", "payCount"))),
                                X("elseValue", fmt("tookLine", C("arg1", "currentName"), C("arg2", "takenName"), C("arg3", "gained"))))),
        var("playLine", if_else(C("condition", "toMarket"),
                                X("thenValue", fmt("marketLine", C("arg1", "playedName"))),
                                X("elseValue", fmt("investLine", C("arg1", "playedName"), C("arg2", "myCount"))))),
    ]),
    # silent, announce-only, 1 s: the invest / sell sound has already played (Ankit 2026-10-15)
    act("createNotification",
        preset={"duration": 1, "isAnnounceOnly": True},
        cached_={"to": "players"},
        computed={
            "header": fmt("moveHeader", C("arg1", "currentName")),
            "text": fmt("moveText", C("arg1", "takeLine"), C("arg2", "playLine"), C("arg3", "chipLine")),
        }),
])

advance = group("Advance turn", [
    act("removeAllHighlights"),
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        var("deckCount", deck_len(P("deck", "deck"))),
        var("isActionLoop", AND(X("a", gt(C("arg1", "deckCount"), P("arg2", 0))),
                                X("b", lt(C("arg1", "turnCount"), C("arg2", "maxTurns"))))),
    ]),
])

hand_counts = group("Hand counts", [
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(X("arg1", player_at(C("index", "repeatIndex"))))),
         # share cards only: the four action cards always sit in the hand too
         X("arg2", S("maxValue", X("list", S("createList", P("arg1", 0), X("arg2", S(
             "subtract",
             X("arg1", S("listLength", X("list", S("playerHand", X("playerId", player_at(C("index", "repeatIndex"))))))),
             P("arg2", N_ACTIONS))))))),
         P("arg3", True)])}),
], repeat=REPEAT_PLAYERS)

turn_loop = [turn_setup, scan_market, take_or_draw, pick_market, taken_co, draw_card, pay_market, take_card,
             choose_dest, dest_click, play_card, resolve_invest, scan_rivals, seat_check,
             resolve_market, summary, hand_counts, advance]

# ── payday ──────────────────────────────────────────────────────────────────
deck_empty = group("Deck empty", [
    act("createNotification", preset={"duration": 4},
        cached_={"to": "players", "text": "deckEmptyText", "image": "bannerImg"},
        computed={"header": if_else(X("condition", eq(C("arg1", "deckCount"), P("arg2", 0))),
                                    C("thenValue", "deckEmptyHeader"), C("elseValue", "turnCapHeader"))}),
])

hands_to_tableau = group("Hands join portfolios", [
    act("emptyAction", svc=[var("p", player_at(C("index", "repeatIndex")))]),
] + [
    act("recallCards", preset={"type": c},
        computed={"deck": tab_deck(C("arg1", "repeatIndex"), P("arg2", ci)), "targets": one_list(C("arg1", "p"))})
    for ci, c in enumerate(COMPANIES)
], repeat=REPEAT_PLAYERS)

# flattened (startup x player) pass: index // numPlayers = startup, index % numPlayers = seat
CO_OF_IDX = X("arg1", S("integerDivide", C("arg1", "repeatIndex"), C("arg2", "numPlayers")))
P_OF_IDX = X("arg1", S("remainder", C("arg1", "repeatIndex"), C("arg2", "numPlayers")))

majority_scan = group("Find majorities", [
    act("emptyAction", svc=[
        var("coI", S("integerDivide", C("arg1", "repeatIndex"), C("arg2", "numPlayers"))),
        var("pI", S("remainder", C("arg1", "repeatIndex"), C("arg2", "numPlayers"))),
        var("co", S("selectElement", C("list", "companies"), C("index", "coI"))),
        var("p", player_at(C("index", "pI"))),
        var("cnt", deck_len(X("deck", tab_deck(C("arg1", "pI"), C("arg2", "coI"))))),
        var("curMax", obj_get("coMax", C("value", "co"), 0)),
        var("curHolder", obj_get("coHolder", C("value", "co"), "")),
        var("curTie", obj_get("coTie", C("value", "co"), False)),
        var("isNew", gt(C("arg1", "cnt"), C("arg2", "curMax"))),
        var("isTie", AND(X("a", eq(C("arg1", "cnt"), C("arg2", "curMax"))), X("b", gt(C("arg1", "cnt"), P("arg2", 0))))),
        var("coMax", obj_set("coMax", C("fieldName", "co"),
                             X("value", if_else(C("condition", "isNew"), C("thenValue", "cnt"), C("elseValue", "curMax"))))),
        var("coHolder", obj_set("coHolder", C("fieldName", "co"),
                                X("value", if_else(C("condition", "isNew"), C("thenValue", "p"), C("elseValue", "curHolder"))))),
        var("coTie", obj_set("coTie", C("fieldName", "co"),
                             X("value", AND(X("a", NOT(C("arg", "isNew"))),
                                            X("b", OR(C("a", "isTie"), C("b", "curTie"))))))),
    ]),
], repeat=REPEAT_CO_X_PLAYERS)

company_lines = group("Startup lines", [
    act("emptyAction", svc=[
        var("co", S("selectElement", C("list", "companies"), C("index", "repeatIndex"))),
        var("coName", obj_get("coNames", C("value", "co"), "")),
        var("mx", obj_get("coMax", C("value", "co"), 0)),
        var("holder", obj_get("coHolder", C("value", "co"), "")),
        var("tie", obj_get("coTie", C("value", "co"), False)),
        var("holderIds", if_else(X("condition", neq(C("arg1", "holder"), P("arg2", ""))),
                                 X("thenValue", one_list(C("arg1", "holder"))), C("elseValue", "emptyList"))),
        var("holderName", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "holderIds"))))),
        var("coLine", if_else(X("condition", eq(C("arg1", "mx"), P("arg2", 0))),
                              X("thenValue", fmt("noInvestorsLine", C("arg1", "coName"))),
                              X("elseValue", if_else(C("condition", "tie"),
                                                     X("thenValue", fmt("tieLine", C("arg1", "coName"), C("arg2", "mx"))),
                                                     X("elseValue", fmt("majorityLine", C("arg1", "coName"),
                                                                        C("arg2", "holderName"), C("arg3", "mx"))))))),
        var("companyLines", S("formatString", P("format", "($1)($2)<br/>"), C("arg1", "companyLines"), C("arg2", "coLine"))),
    ]),
], repeat=REPEAT_COMPANIES)

payout_scan = group("Payouts", [
    act("emptyAction", svc=[
        var("coI", S("integerDivide", C("arg1", "repeatIndex"), C("arg2", "numPlayers"))),
        var("pI", S("remainder", C("arg1", "repeatIndex"), C("arg2", "numPlayers"))),
        var("co", S("selectElement", C("list", "companies"), C("index", "coI"))),
        var("p", player_at(C("index", "pI"))),
        var("cnt", deck_len(X("deck", tab_deck(C("arg1", "pI"), C("arg2", "coI"))))),
        var("holder", obj_get("coHolder", C("value", "co"), "")),
        var("tie", obj_get("coTie", C("value", "co"), False)),
        var("pays", AND(X("a", NOT(C("arg", "tie"))),
                        X("b", neq(C("arg1", "holder"), P("arg2", ""))),
                        X("c", neq(C("arg1", "p"), C("arg2", "holder"))),
                        X("d", gt(C("arg1", "cnt"), P("arg2", 0))))),
        var("amountOut", if_else(C("condition", "pays"), C("thenValue", "cnt"), P("elseValue", 0))),
        var("amountIn", S("multiply", C("arg1", "amountOut"), C("arg2", "payoutMult"))),
        var("holderKey", if_else(C("condition", "pays"), C("thenValue", "holder"), P("elseValue", "none"))),
        var("paid", obj_set("paid", C("fieldName", "p"),
                            X("value", S("add", X("arg1", obj_get("paid", C("value", "p"))), C("arg2", "amountOut"))))),
        var("earned", obj_set("earned", C("fieldName", "holderKey"),
                              X("value", S("add", X("arg1", obj_get("earned", C("value", "holderKey"))), C("arg2", "amountIn"))))),
    ]),
    act("updateScore", computed={"scores": score_entry(
        ["list", "delta"], [X("arg1", one_list(C("arg1", "p"))), X("arg2", S("negate", C("arg", "amountOut")))])},
        skip=[NOT(C("arg", "pays"))]),
    act("updateScore", computed={"scores": score_entry(
        ["list", "delta"], [X("arg1", one_list(C("arg1", "holder"))), C("arg2", "amountIn")])},
        skip=[NOT(C("arg", "pays"))]),
], repeat=REPEAT_CO_X_PLAYERS)

player_lines = group("Investor lines", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pLine", fmt("playerLine", X("arg1", name_of(C("id", "p"))),
                         X("arg2", obj_get("earned", C("value", "p"))),
                         X("arg3", obj_get("paid", C("value", "p"))),
                         X("arg4", S("getPlayerScore", C("playerId", "p"))))),
        var("playerLines", S("formatString", P("format", "($1)($2)<br/>"), C("arg1", "playerLines"), C("arg2", "pLine"))),
    ]),
], repeat=REPEAT_PLAYERS)

results = group("Payday results", [
    act("emptyAction", svc=[var("winners", S("getPlayersWithMaxScore"))]),
    act("createNotification",
        preset={"duration": 15, "sounds.list": ["soundboard.payday"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "payoutHeader", "image": "bannerImg"},
        computed={"text": fmt("payoutText", C("arg1", "companyLines"), C("arg2", "playerLines"))}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "winners", "playList.0": "players"}),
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
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
])

end_round = group("End round", [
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
    start_clip,
    fund_players,
    gather_cells,
    gather_market,
    new_game,
    label_cells,
    announce,
    hand_counts,
    turn_loop,
    deck_empty,
    hands_to_tableau,
    majority_scan,
    company_lines,
    payout_scan,
    player_lines,
    results,
    end_game_vote,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
# Fire only at the end-of-loop group: hands and portfolios are already
# settled, and the next "Setup board" rebuilds the widget for the new roster.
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
    SHOW_HAND,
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

# Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
