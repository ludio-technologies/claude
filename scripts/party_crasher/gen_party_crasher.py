#!/usr/bin/env python3
"""Build game_jsons/party_crasher.json — Party Crasher (Spyfall retheme).

Skeleton: new_games_2026/templates/concealment.json (the 4x5 name grid of text
cards in a GenericCardWidget, the guests-only marker label on the real deck, the
crasher-guesses-on-the-grid flow). Standard kit: tutorial createMixVote in the
validator-approved hoisted form (shark/expired), the Emeralds play-again host
vote + postGame winner notification (willpower's hoisted form), spectator
transitions per BUILD_BRIEF.md. All player-facing copy and the content bank
live in gameInitOptions.strings.Default.

  python3 scripts/party_crasher/gen_party_crasher.py
  python3 documentation/validate_game_json.py game_jsons/party_crasher.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "party_crasher_images.json")))
BANK = json.load(open(os.path.join(REPO, "new_games_2026", "content", "party_crasher.json")))
OUT = os.path.join(REPO, "game_jsons", "party_crasher.json")

ROWS, COLS = 4, 5            # the name grid
GRID = ROWS * COLS           # 20 squares: the host's advance card + 19 parties
NUM_PARTIES = GRID - 1       # 19 party names per round
PARTY_SECONDS = 480          # 8-minute party (== timePerRound 8)
ACCUSE_SECONDS = 60
GUESS_SECONDS = 30
REVIEW_SECONDS = 20
LAYOUT_PERCENT = 45
# The widget textColor also colours the selectCentralWidgetDeck prompt, which sits
# in a grey box, so the grid is a light tint of grid_bg with black text.
GRID_TEXT = "black"
GUESS_HIGHLIGHT = "#E0407A"   # the Crasher's guess at the review (real party = gold)
GRID_BG_LIGHT = IMG["grid_bg"].replace("/image/upload/", "/image/upload/e_colorize:92,co_rgb:FFF6E6/")
# the host's advance card: dark, so it never reads as one of the (cream) parties
ADVANCE_BG = "#3B1F4D"
ADVANCE_TEXT = "#FFFFFF"

items = BANK["items"]
assert len(items) >= NUM_PARTIES, f"bank has {len(items)} items, the grid needs {NUM_PARTIES}"
for it in items:
    assert it["name"], it
names = [it["name"] for it in items]
assert len(names) == len(set(names)), "duplicate party names in the bank"

# grid deck names, row-major. The top-left square is the host's advance card,
# never a party, so a host who is also the Crasher can still guess any party.
GRID_DECKS = [f"p_{r}_{c}" for r in range(ROWS) for c in range(COLS)]
END_DECK = GRID_DECKS[0]
NAME_DECKS = GRID_DECKS[1:]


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


def NOT(param):
    return S("logicalNOT", param)


def AND(*params):
    return S("logicalAND", *params)


def OR(*params):
    return S("logicalOR", *params)


def eq(a, b):
    return S("equals", a, b)


def neq(a, b):
    return S("notEqual", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def one_list(param):
    return S("createList", param)


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def first_or(list_param, fallback_param):
    """selectElement(append(<list>, <fallback>), 0) — never crashes on an empty list."""
    return sel_at(X("list", S("append", list_param, fallback_param)), P("index", 0))


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "gridBgImg": "grid_bg",
    "guestImg": "guest",
    "crasherImg": "crasher",
    "welcomeHeader": "Welcome to Party Crasher!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Party Crasher",
    "tut1Text": "Every round, one of you is the <b>Crasher</b>. Everyone else is a <b>Guest</b> at the same party - a wedding reception, a submarine, a book club... The Guests know where they are. The Crasher has no idea.",
    "tut2Header": "The grid",
    "tut2Text": f"The {NUM_PARTIES} parties in the middle are this round's locations: the real one is always among them. Guests get a private invitation naming the party, and only Guests see a marker on the real party.",
    "tut3Header": "The party: 8 minutes of questions",
    "tut3Text": "Talk! Ask each other things a guest would know - is it loud here, would you bring kids, are you dressed up? Guests: prove you belong without naming the party. Crasher: bluff, listen, and click a party in the grid the moment you are sure - that locks in your guess and ends the round.",
    "tut4Header": "The vote",
    "tut4Text": "When time is up (or the host clicks the dark card in the top-left), everyone points at the player they think is the Crasher. A majority on the right person catches them - but a caught Crasher still gets one guess at the party from the grid.",
    "tut5Header": "Scoring",
    "tut5Text": "Crasher not caught, or Crasher guesses the party: <b>Crasher +2</b>. Crasher caught (or calls it) and guesses wrong: <b>every Guest +1</b>. After as many rounds as there are players, the host decides whether to keep going - highest score wins.",
    "clipTitle": "Party Crasher",
    "hereLabel": "⭐ HERE",
    "advanceText": "Host can click to advance",
    "partyIndicator": "🥂",
    "inviteHeader": "Your invitation has arrived",
    "guestText": "<b>You are on the guest list!</b><br/>You are at: <b>($1)</b><br/><br/>Someone here was not invited. Answer questions like you belong - but never say the party's name out loud.",
    "crasherText": f"<b>You are the Crasher!</b><br/>You were not invited and you have no idea where you are. The {NUM_PARTIES} parties in the grid are your options. Blend in, listen for clues, and click a party in the grid the moment you are sure - or just survive the vote.",
    "partyQuestion": "Party time! Everybody start asking questions. Host: click the top-left card to start the vote. Crasher: at any time, click a party to guess it.",
    "accuseTitle": "Who is the Crasher?",
    "accuseQuestion": "Time's up! Click the player you think crashed this party.",
    "callHeader": "($1) crashes the party!",
    "callText": "The music stops. ($1) stands on a table and shouts: \"This is the <b>($2)</b>!\"",
    "escapedHeader": "The Crasher got away!",
    "escapedText": "<b>($1)</b> was the Crasher all along and nobody caught them. The party was the <b>($2)</b>.<br/>Crasher +2.",
    "caughtHeader": "You caught the Crasher, ($1)!",
    "caughtText": "But the Crasher has one last chance: guess the party from the grid and steal the round.",
    "guessQuestion": "($1), which party is this? Click it in the grid.",
    "guessRightHeader": "($1) guessed it!",
    "guessRightText": "It really was the <b>($2)</b>. The Crasher blended in perfectly.<br/>Crasher +2.",
    "guessWrongHeader": "($1) guessed wrong!",
    "guessWrongText": "They said <b>($3)</b> - but this was the <b>($2)</b>.<br/>Every Guest +1.",
    "reviewQuestion": "The party was the ($1). Host, click it to continue!",
    "playAgainTitle": "PLAY AGAIN?",
    "wouldYouLikeTo": "Everyone has had a turn - would you like to keep playing?",
    "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
    "keepScoresResetScoresOptions": {
        "Keep scores": opt(LIKE, "green"),
        "Reset scores": opt(LIKE, "blue"),
        "I'M SO DONE": opt(DISLIKE, "red"),
    },
    "winnerHeaderFmt": "($1) ($2)!",
    "winsWord": "wins",
    "shareWinWord": "share the win",
    "partyNames": [it["name"] for it in items],   # names only: the guest-role flavour was dropped
}


# ── gameInitOptions ─────────────────────────────────────────────────────────
def roles_preset():
    words = {3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
    return {w: {"qnt": n, "presets": [{"crasher": 1}, {"guest": n - 1}]} for n, w in words.items()}


game_init = {
    "allowRecorder": True,
    "roleConfirmation": False,
    "useDefaultRoles": True,
    "allowPlayerBecomeSpectator": True,
    "allowSpectatorBecomePlayer": True,
    "minPlayers": 3,
    "maxPlayers": 10,
    "preferredPlayersQnt": [5, 6, 7, 8],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 8,
    "teams": {
        "guests": {"id": "guests", "name": "Guests", "description": "Find the Crasher without giving the party away!",
                   "color": "#4EC1D0", "roles": ["guest"]},
        "crasher": {"id": "crasher", "name": "Crasher", "description": "Blend in and work out which party this is!",
                    "color": "#E0407A", "roles": ["crasher"]},
    },
    "roles": [
        {
            "roleInfo": {
                "id": "guest", "name": "Guest",
                "description": "You know which party this is. Prove you belong without naming the party, and find the Crasher.",
                "avatar": IMG["guest"], "team": "guests", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": False,
        },
        {
            "roleInfo": {
                "id": "crasher", "name": "Crasher",
                "description": "You were not invited and do not know which party this is. Bluff your way through the questions and work out the party from the grid.",
                "avatar": IMG["crasher"], "team": "crasher", "prefix": "the ",
            },
            "isRequired": True,
        },
    ],
    "rolesPreset": roles_preset(),
    "images": {
        "banner": {"url": IMG["banner"]},
        "wallpaper": {"url": IMG["wallpaper"]},
        "grid_bg": {"url": GRID_BG_LIGHT},
        "guest": {"url": IMG["guest"]},
        "crasher": {"url": IMG["crasher"]},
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
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/evil_reveal.mp3",
            "secret": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "isCardAnimationsOff": True,
    "backgroundColor": "#FFF3D9",
    "textColor": "#3B1F4D",
    "borderColor": "#E0407A",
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
    var("playAgain", True),
    var("reset", False),
    var("gridDecks", GRID_DECKS),
    var("nameDecks", NAME_DECKS),
    var("endDeck", END_DECK),
    var("roundsSinceVote", 0),
    var("usedNames", []),
    var("crasher", []),
    var("guests", []),
    var("inviteImages", {}),
    var("inviteTexts", {}),
    var("partyTimeLeft", PARTY_SECONDS),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma
# reference (as shipped in shark/expired); the "Everybody!" comparison stays literal.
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
            "question": fmt("whoNeedsTutorial", X("arg1", name_of(C("id", "host.0")))),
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

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createCustomDeck", preset={"name": "discard", "public": True}),
    SHOW_SCORE,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
SMART_PLAYERS = {"type": "smart", "qnt": cached("numPlayers")}


def tut(header, text, image=None, images=None, duration=14):
    preset = {"duration": duration}
    if images:
        preset["images"] = images
    cached_ = {"to": "learners", "header": header, "text": text}
    if image:
        cached_["image"] = image
    return act("createNotification", preset=preset, cached_=cached_)


tutorial_group = group("Tutorial", [
    tut("tut1Header", "tut1Text", image="bannerImg"),
    tut("tut2Header", "tut2Text", image="guestImg"),
    tut("tut3Header", "tut3Text", image="crasherImg"),
    tut("tut4Header", "tut4Text", image="crasherImg"),
    tut("tut5Header", "tut5Text", image="bannerImg", duration=12),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

create_name_decks = group("Create grid decks", [
    act("createCustomDeck",
        preset={"public": True, "facedown": False, "enlargeOnHover": True, "emptyImage": "transparent",
                "inspectLabel": True, "label": ""},
        cached_={"labelInspectors": "players"},
        computed={"name": sel_at(C("list", "gridDecks"), C("index", "repeatIndex"))}),
], skip=SKIP_AFTER_FIRST_LOOP, repeat={"qnt": GRID})

setup_board = group("Setup board", [
    LAYOUT,
    act("createGenericCardWidget",
        preset={"ratio": "1.3", "dimensions": [ROWS, COLS], "textColor": GRID_TEXT},
        cached_={"decks": "gridDecks", "backgroundImage": "gridBgImg"}),
    act("startClip", cached_={"title": "clipTitle"}),
], skip=SKIP_AFTER_FIRST_LOOP)

# Round setup: pick the crasher (not the same player twice in a row), draw 20
# parties, pick the real one (avoiding parties already used this game).
round_setup = group("Round setup", [
    act("emptyAction", svc=[
        var("crasherPool", S("listsSubtract", C("list1", "players"), C("list2", "crasher"))),
        var("crasher", S("randomElementsList",
                         X("list", S("ifElse",
                                     X("condition", gt(X("arg1", S("listLength", C("list", "crasherPool"))), P("arg2", 0))),
                                     C("thenValue", "crasherPool"), C("elseValue", "players"))),
                         P("length", 1))),
    ]),
    act("setRole", preset={"roleId": "guest"}, cached_={"playerId": "players"}),
    act("setRole", preset={"roleId": "crasher"}, cached_={"playerId": "crasher"},
        svc=[var("guests", S("getPlayersByRole", P("role", "guest"))),
             var("crasherName", name_of(C("id", "crasher.0")))]),
    act("emptyAction", svc=[
        var("roundNames", S("randomElementsList", C("list", "partyNames"), P("length", NUM_PARTIES))),
        var("freshNames", S("listsSubtract", C("list1", "roundNames"), C("list2", "usedNames"))),
        var("realName", S("randomElement",
                          X("list", S("ifElse",
                                      X("condition", gt(X("arg1", S("listLength", C("list", "freshNames"))), P("arg2", 0))),
                                      C("thenValue", "freshNames"), C("elseValue", "roundNames"))))),
        var("usedNames", S("append", C("list", "usedNames"), C("element", "realName"))),
        var("realDeck", sel_at(C("list", "nameDecks"),
                               X("index", S("indexOf", C("list", "roundNames"), C("element", "realName"))))),
        var("inviteImages", S("createDict", P("keys", []), P("values", []))),
        var("inviteTexts", S("createDict", P("keys", []), P("values", []))),
        var("partyTimeLeft", PARTY_SECONDS),
        # every human player, not just host + Crasher: the engine marks each actor's
        # camera as waiting, so a host+Crasher-only click gave the Crasher away.
        # Only the Crasher's click and the host's top-left click count; any other
        # click is ignored and the clock resumes. Bots never click mid-party.
        var("partyActors", S("unique", X("list", S("concat", C("list1", "host"), X("list2", S("allHumanPlayers")))))),
        var("isCrasherGuess", False),
        var("isHostEnd", False),
        var("isTimeUp", False),
        var("isCaught", False),
        var("isGuessCorrect", False),
        var("guessName", ""),
        var("clickedDeck", END_DECK),
        var("roundsSinceVote", S("inc", C("arg", "roundsSinceVote"))),
    ]),
])

# Per-player invitation image/text, precomputed for the smart-parallel notification.
assign_roles = group("Prepare invitations", [
    act("emptyAction", svc=[
        var("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
        var("pIsCrasher", eq(C("arg1", "p"), C("arg2", "crasher.0"))),
        var("inviteImages", S("setCachedObjectFieldValue", P("objectName", "inviteImages"), C("fieldName", "repeatIndex"),
                              X("value", S("ifElse", C("condition", "pIsCrasher"),
                                           C("thenValue", "crasherImg"), C("elseValue", "guestImg"))))),
        var("inviteTexts", S("setCachedObjectFieldValue", P("objectName", "inviteTexts"), C("fieldName", "repeatIndex"),
                             X("value", S("ifElse", C("condition", "pIsCrasher"),
                                          C("thenValue", "crasherText"),
                                          X("elseValue", fmt("guestText", C("arg1", "realName"))))))),
    ]),
], repeat=REPEAT_PLAYERS)

populate_grid = group("Populate grid", [
    act("createCard",
        preset={"fontHeightPercentage": 12, "ratio": 1.3, "background": ADVANCE_BG, "textColor": ADVANCE_TEXT,
                "enlargeOnHover": True, "suit": "control", "name": "advance"},
        cached_={"cardText": "advanceText", "deck": "endDeck"},
        skip=[gt(C("arg1", "repeatIndex"), P("arg2", 0))]),
    act("createCard",
        preset={"fontHeightPercentage": 12, "ratio": 1.3, "background": "#FFFBF0", "textColor": "#3B1F4D",
                "enlargeOnHover": True, "suit": "party"},
        computed={
            "name": S("formatString", P("format", "party_($1)"), C("arg1", "repeatIndex")),
            "cardText": sel_at(C("list", "roundNames"), C("index", "repeatIndex")),
            "deck": sel_at(C("list", "nameDecks"), C("index", "repeatIndex")),
        }),
    act("emptyAction", preset={"delay": 0.05}),
], repeat={"qnt": NUM_PARTIES})

# Everyone gets their invitation at once (smart parallel; per-player data comes
# from the precomputed invite dicts keyed by player index — nothing is written inside the block).
invitations = group("Invitations", [
    act("createNotification",
        preset={"duration": 12},
        cached_={"header": "inviteHeader"},
        computed={
            "to": one_list(X("arg1", sel_at(C("list", "players"), C("index", "spaIndex")))),
            "image": obj_get("inviteImages", C("value", "spaIndex"), C("defaultValue", "guestImg")),
            "text": obj_get("inviteTexts", C("value", "spaIndex"), C("defaultValue", "crasherText")),
        }),
], parallel=SMART_PLAYERS)

party_start = group("Party start", [
    act("setDeckLabel", cached_={"deck": "realDeck", "label": "hereLabel"}),
    act("setLabelInspectors", cached_={"deck": "realDeck", "labelInspectors": "guests"}),
    act("createConversationGroup",
        preset={"video": True, "audio": True, "private": False, "isVideoForAll": False},
        cached_={"members": "players", "indicator": "partyIndicator"}),
])

# The party clock: one selectCentralWidgetDeck on the grid for every human player.
# The crasher locks in a guess by clicking a party; the host ends the party by
# clicking the top-left advance card; the timer runs out otherwise. Any other
# click (a guest, a non-crasher host clicking a party, a non-host crasher
# clicking the advance card) is ignored and the clock resumes with the remaining
# time. isTimeUp is worked out first so the timeout's defaultSelect (the advance
# card) never reads as a crasher guess. forceConfirmation makes every click
# need a confirm, so the crasher can't lock in a guess by accident.
party_clock = group("Party clock", [
    act("selectCentralWidgetDeck",
        preset={"defaultSelect": END_DECK, "terminationCondition": "get_needed_votes", "neededVotes": 1,
                "forceConfirmation": True},
        cached_={"actors": "partyActors", "decks": "gridDecks", "duration": "partyTimeLeft", "question": "partyQuestion"},
        svc=[
            var("remaining", S("getRemainingTimer", P("timerId", "select_central_widget_deck"))),
            var("isTimeUp", lt(C("arg1", "remaining"), P("arg2", 3))),
            var("partyTimeLeft", S("maxValue", X("list", S("createList", C("arg1", "remaining"), P("arg2", 3))))),
            var("clicker", first_or(X("list", S("getObjectKeys", C("obj", "lastActionResult"))), C("element", "host.0"))),
            var("clickedDeck", first_or(X("list", S("getObjectValues", C("obj", "lastActionResult"))), C("element", "endDeck"))),
            var("isHostEnd", AND(X("arg1", eq(C("arg1", "clicker"), C("arg2", "host.0"))),
                                 X("arg2", eq(C("arg1", "clickedDeck"), C("arg2", "endDeck"))))),
            var("isCrasherGuess", AND(X("arg1", eq(C("arg1", "clicker"), C("arg2", "crasher.0"))),
                                      X("arg2", neq(C("arg1", "clickedDeck"), C("arg2", "endDeck"))),
                                      X("arg3", NOT(C("arg", "isTimeUp"))))),
        ]),
])

party_clock_end = group("Party clock end", [
    act("emptyAction", svc=[
        var("isActionLoop", NOT(X("arg", OR(C("arg1", "isCrasherGuess"), C("arg2", "isHostEnd"), C("arg3", "isTimeUp"))))),
    ]),
])

party_loop = [party_clock, party_clock_end]

party_over = group("Party over", [
    act("destroyConversationGroups"),
    act("emptyAction", preset={"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
])

SKIP_NOT_CALLED = [NOT(C("arg", "isCrasherGuess"))]
SKIP_CALLED = [cached("isCrasherGuess")]

crasher_calls = group("Crasher calls it", [
    act("emptyAction", svc=[
        var("guessName", sel_at(C("list", "roundNames"),
                                X("index", S("indexOf", C("list", "nameDecks"), C("element", "clickedDeck"))))),
        var("isGuessCorrect", eq(C("arg1", "guessName"), C("arg2", "realName"))),
    ]),
    act("createNotification",
        preset={"duration": 7, "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "image": "crasherImg"},
        computed={
            "header": fmt("callHeader", C("arg1", "crasherName")),
            "text": fmt("callText", C("arg1", "crasherName"), C("arg2", "guessName")),
        }),
], skip=SKIP_NOT_CALLED)

accusation = group("Accusation", [
    act("createCardVote",
        preset={"terminationCondition": "get_majority", "duration": ACCUSE_SECONDS, "answersQuantity": 1,
                "allowFewerAnswers": False, "allowSkipping": False, "allowRevoting": True, "oneClick": True,
                "showResultInRealTime": True, "showResultDuration": 3,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "players", "targets": "players", "playList.1": "players",
                 "title": "accuseTitle", "question": "accuseQuestion"},
        svc=[
            var("accusedList", cached("lastActionResult.voteResult")),
            var("accused", first_or(C("list", "accusedList"), P("element", "nobody"))),
            var("isCaught", eq(C("arg1", "accused"), C("arg2", "crasher.0"))),
        ]),
], skip=SKIP_CALLED)

escaped = group("Crasher escaped", [
    act("createNotification",
        preset={"duration": 8, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "escapedHeader", "image": "crasherImg"},
        computed={"text": fmt("escapedText", C("arg1", "crasherName"), C("arg2", "realName"))}),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "crasher"), P("arg2", 2)])}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "crasher", "playList.0": "players"}),
], skip=[cached("isCrasherGuess"), cached("isCaught")])

caught = group("Crasher caught", [
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "text": "caughtText", "image": "guestImg"},
        computed={"header": fmt("caughtHeader", C("arg1", "crasherName"))}),
    act("selectCentralWidgetDeck",
        preset={"pulse": True},
        cached_={"actors": "crasher", "decks": "nameDecks"},
        computed={
            "defaultSelect": S("randomElement", C("list", "nameDecks")),
            "duration": S("ifElse",
                          X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", "crasher.0"))),
                          P("thenValue", GUESS_SECONDS), P("elseValue", 1)),
            "question": fmt("guessQuestion", C("arg1", "crasherName")),
        },
        svc=[
            var("clickedDeck", first_or(X("list", S("getObjectValues", C("obj", "lastActionResult"))), C("element", "nameDecks.0"))),
            var("guessName", sel_at(C("list", "roundNames"),
                                    X("index", S("indexOf", C("list", "nameDecks"), C("element", "clickedDeck"))))),
            var("isGuessCorrect", eq(C("arg1", "guessName"), C("arg2", "realName"))),
        ]),
], skip=[cached("isCrasherGuess"), NOT(C("arg", "isCaught"))])

guess_result = group("Guess result", [
    act("createNotification",
        preset={"duration": 8, "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "sounds.list": S("ifElse", C("condition", "isGuessCorrect"),
                             P("thenValue", ["soundboard.success"]), P("elseValue", ["soundboard.failure"])),
            "image": S("ifElse", C("condition", "isGuessCorrect"), C("thenValue", "crasherImg"), C("elseValue", "guestImg")),
            "header": S("ifElse", C("condition", "isGuessCorrect"),
                        X("thenValue", fmt("guessRightHeader", C("arg1", "crasherName"))),
                        X("elseValue", fmt("guessWrongHeader", C("arg1", "crasherName")))),
            "text": S("ifElse", C("condition", "isGuessCorrect"),
                      X("thenValue", fmt("guessRightText", C("arg1", "crasherName"), C("arg2", "realName"))),
                      X("elseValue", fmt("guessWrongText", C("arg1", "crasherName"), C("arg2", "realName"),
                                         C("arg3", "guessName")))),
        }),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "crasher"), P("arg2", 2)])},
        skip=[NOT(C("arg", "isGuessCorrect"))]),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "crasher", "playList.0": "players"},
        skip=[NOT(C("arg", "isGuessCorrect"))]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "guests"), P("arg2", 1)])},
        skip=[cached("isGuessCorrect")]),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "guests", "playList.0": "players"},
        skip=[cached("isGuessCorrect")]),
], skip=[NOT(X("arg", OR(C("arg1", "isCrasherGuess"), C("arg2", "isCaught"))))])

review = group("Review round", [
    act("showRole", cached_={"to": "players", "from": "players"}),
    # the Crasher's guess (if they made one) in magenta, then the real party in gold
    act("highlightDecks", preset={"color": GUESS_HIGHLIGHT}, computed={"decks": one_list(C("arg1", "clickedDeck"))},
        skip=[NOT(X("arg", OR(C("arg1", "isCrasherGuess"), C("arg2", "isCaught"))))]),
    act("highlightDecks", preset={"color": "#F6C44A"}, computed={"decks": one_list(C("arg1", "realDeck"))}),
    act("selectCentralWidgetDeck",
        preset={"duration": REVIEW_SECONDS, "pulse": True, "sounds.waitForSoundEnd": False,
                "sounds.list": ["soundboard.secret"]},
        cached_={"actors": "host", "playList.0": "players"},
        computed={
            "decks": one_list(C("arg1", "realDeck")),
            "question": fmt("reviewQuestion", C("arg1", "realName")),
        }),
    act("removeAllHighlightDecks"),
])

cleanup = group("Cleanup", [
    act("setDeckLabel", preset={"label": ""}, cached_={"deck": "realDeck"}),
    act("setLabelInspectors", cached_={"deck": "realDeck", "labelInspectors": "players"}),
    act("moveCards", preset={"to": "discard", "type": "deck"}, cached_={"from": "gridDecks"}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    act("emptyAction", svc=[var("currentMinScore", S("getMinCurrentScore"))]),
])

# Host vote — emeralds.json, hoisted the way willpower.json does it. Asked only
# once as many rounds have been played as there are players; numPlayers tracks
# the live roster, so joins/leaves between rounds move the target.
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
    act("emptyAction", svc=[var("roundsSinceVote", 0)]),
], skip=[lt(C("arg1", "roundsSinceVote"), C("arg2", "numPlayers"))])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
    act("emptyAction", svc=[var("reset", False)]),    # the vote is skipped mid-lap, so clear it here
], skip=[NOT(C("arg", "reset"))])

end_round = group("End round", [
    act("hideRole", cached_={"to": "players", "from": "players"}),
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    create_name_decks,
    setup_board,
    round_setup,
    assign_roles,
    populate_grid,
    invitations,
    party_start,
    party_loop,
    party_over,
    crasher_calls,
    accusation,
    escaped,
    caught,
    guess_result,
    review,
    cleanup,
    play_again_vote,
    reset_scores,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
    act("setRole", preset={"roleId": "guest"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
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
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": fmt(
            "winnerHeaderFmt", C("arg1", "winner"),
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

# "Sound payload invalid" gaps (Ankit 2026-10-02): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply_sound_gaps
game = apply_sound_gaps(game)
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(items), "parties in the bank")
