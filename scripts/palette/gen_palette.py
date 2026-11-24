#!/usr/bin/env python3
"""Build game_jsons/palette.json — Palette (Hues and Cues retheme).

Skeleton: scripts/party_crasher/gen_party_crasher.py (a big GenericCardWidget
grid of custom decks, clicks via selectCentralWidgetDeck, the standard kit in
the validator-approved hoisted form) plus Dodgeball's per-player smart-parallel
selectCentralWidgetDeck block for simultaneous guesses.

The board is 8 rows x 12 columns = 96 colour swatches, each an emptyImage deck
(sw_<row>_<col>, image alias of the same name, rendered by
gen_palette_images.py). No cards are ever created: guesses are deck clicks.

  python3 scripts/palette/gen_palette.py
  python3 documentation/validate_game_json.py game_jsons/palette.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "palette_images.json")))
OUT = os.path.join(REPO, "game_jsons", "palette.json")

ROWS, COLS = 8, 12
ROW_LETTERS = "ABCDEFGH"
N_SWATCHES = ROWS * COLS
CUE_SECONDS = 60          # players asked for at least a minute per clue (2026-10-09)
PICK_SECONDS = 45        # cue-giver picks the secret colour from TARGET_CHOICES swatches
TARGET_CHOICES = 4
REVIEW_SECONDS = 30       # cue-giver studies the first guesses before the two-word cue
GUESS_SECONDS = 30
REVIEW_SECONDS = 25
LAYOUT_PERCENT = 55
GOLD = "#F6C44A"
PICK_HIGHLIGHT = "#FFFFFF"

SWATCH_DECKS = [f"sw_{r}_{c}" for r in range(ROWS) for c in range(COLS)]
SWATCH_LABELS = [f"{ROW_LETTERS[r]}{c + 1}" for r in range(ROWS) for c in range(COLS)]
for d in SWATCH_DECKS:
    assert d in IMG, f"missing uploaded swatch {d} — run gen_palette_images.py first"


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


def OR(*params):
    return S("logicalOR", *params)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def lte(a, b):
    return S("lessThanOrEqual", a, b)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def one_list(param):
    return S("createList", param)


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default)


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def if_else(cond, then, else_):
    return S("ifElse", cond, then, else_)


def connected_duration(player_param, seconds):
    return if_else(X("condition", S("contains", X("list", S("allConnectedUsers")), player_param)),
                   P("thenValue", seconds), P("elseValue", 1))


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "boardBgImg": "board_bg",
    "welcomeHeader": "Welcome to Palette!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Palette",
    "tut1Text": "The board is 96 colour swatches, A1 to H12. Every round one player is the <b>cluegiver</b>: they secretly pick their colour from 4 swatches (it gets a star only they can see). Everyone else tries to find that exact colour from their clues.",
    "tut2Header": "The clues",
    "tut2Text": "First the cluegiver types a <b>one-word</b> clue - \"sunset\", \"avocado\", \"denim\". Then they get up to 30 seconds to study where the first guesses landed, and - unless someone already found it exactly - type a <b>two-word</b> clue to steer everyone closer - \"ripe mango\", \"faded jeans\". Not allowed: colour names, light or dark, coordinates, or things in the room.",
    "tut3Header": "Guessing",
    "tut3Text": "After each clue every guesser clicks one swatch on the board (30 seconds). Your name appears on the swatch you picked, so the cluegiver sees where the group is and everyone can learn from each other.",
    "tut4Header": "Scoring",
    "tut4Text": "Each guess scores by distance from the secret swatch: <b>exact +3</b>, one step away <b>+2</b>, two steps away <b>+1</b> (diagonals count as one step, and the board wraps around: column 1 sits next to column 12). The cluegiver scores <b>+1 for every guess that lands within one step</b>. If anyone finds the colour <b>exactly</b> with the first clue, the round ends there - there is no second clue.",
    "tut5Header": "Rounds",
    "tut5Text": "The cluegiver rotates every round and the secret colour is revealed in gold at the end of each one. Once everyone has given clues, the host chooses whether to keep playing. Highest total wins.",
    "clipTitle": "Palette",
    "targetMarker": "★",   # just the star - words got truncated on the 96-swatch board
    "boardShotTitle": "Palette - first guesses",
    # (was a second "reviewQuestion" key - the reveal text below silently replaced it: "The colour was <name>. ($2)")
    "reviewFirstQuestion": "($1), see where the first guesses landed. Click the top-left swatch when you're ready for your two-word clue.",
    "targetRevealFmt": "★ ($1)",
    "swatchLabels": SWATCH_LABELS,
    "pickTargetQuestion": "($1), pick your secret colour: click one of the 4 pulsing swatches. Only you can see this.",
    "secretHeader": "Your secret colour is ($1)",
    "secretText": "Only you can see the star on it. In a moment, type a <b>one-word</b> clue that points to this colour - no colour names, no light or dark, no coordinates, nothing in the room. After the first guesses land you will give a <b>two-word</b> clue.",
    "cue1Title": "One-word clue",
    "cue1Question": "Your colour: ($1). Type ONE word for it - no colour names, light/dark or coordinates.",
    "cue2Title": "Two-word clue",
    "cue2Question": "Your colour: ($1). First clue: \"($2)\". Now a TWO-word clue to pull the guesses closer.",
    "noCueText": "(no clue)",
    "guess1Question": "($1)'s one-word clue: \"($2)\". Click the swatch you think it is!",
    "guess2Question": "($1)'s two-word clue: \"($2)\" (first clue: \"($3)\"). Click your final guess!",
    "labelJoin": "($1), ($2)",
    "revealHeader": "The colour was ($1)!",
    "summaryLine": "($1)<br/>($2): ($3), then ($4) - <b>+($5)</b>",
    "revealText": "($1)<br/><br/>Cluegiver <b>($2)</b>: <b>+($3)</b> (one point per guess within one step of the colour).",
    "reviewQuestion": "The colour was ($1). ($2), click it to continue!",
    "playAgainTitle": "PLAY AGAIN?",
    "wouldYouLikeTo": "Everyone has been the cluegiver - would you like to keep playing?",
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
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
AUDIO = "https://res.cloudinary.com/liars-club/video/upload/audio"
TURN_RED = "red"      # the cluegiver's camera border, all round
PICK_BORDER = "black"  # deckBorderColor on the swatches while someone picks a colour (Ankit 2026-11-03)

images = {
    "banner": {"url": IMG["banner"]},
    "wallpaper": {"url": IMG["wallpaper"]},
# Light board + black text: the widget textColor also colours the selectCentralWidgetDeck
# prompt, which the engine draws in a grey box (Ankit, 2026-09-27).
    "board_bg": {"url": IMG["board_bg"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:F2F1EE/")},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}
for d in SWATCH_DECKS:
    images[d] = {"url": IMG[d]}

game_init = {
    "allowRecorder": True,
    "roleConfirmation": False,
    "useDefaultRoles": True,
    "allowPlayerBecomeSpectator": True,
    "allowSpectatorBecomePlayer": True,
    "minPlayers": 3,
    "maxPlayers": 10,
    "preferredPlayersQnt": [4, 5, 6, 7, 8],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 4,
    "teams": {
        "all": {"id": "all", "name": "Players", "description": "One gives the clues, the rest find the colour.",
                "color": "#F6C44A", "roles": ["player"]},
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Take turns giving colour clues and hunting for the secret swatch.",
                "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": False,
        },
    ],
    "rolesPreset": {},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
        # fanned swatch book on the new cluegiver's camera - LottieFiles free "color-palette-6K6nG5DNb8",
        # dotLottie -> JSON, hosted as a Cloudinary raw file
        "cueGiver": "https://res.cloudinary.com/liars-club/raw/upload/animations/palette/cue_giver.json",
    },
    "soundboard": {
        "default": {
            "reminder": AUDIO + "/reminder.mp4",
            "success": AUDIO + "/avalon/sounds/success.mp3",
            "secret": AUDIO + "/forsee.mp3",
            "place": AUDIO + "/other/swap.mp3",
            "clap": AUDIO + "/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "isCardAnimationsOff": True,
    "backgroundColor": "#26262E",
    "textColor": "#FFFFFF",
    "borderColor": "#F6C44A",
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", if_else(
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
    var("swatchDecks", SWATCH_DECKS),
    var("topLeftDeck", SWATCH_DECKS[:1]),   # the cue-giver's "move on" click after the first guesses
    var("boardShot", ""),
    var("emptyLabels", [""] * N_SWATCHES),
    var("usedTargets", []),
    var("cueGiver", []),
    var("guessers", []),
    var("numGuessers", 0),
    var("guess1", {}),
    var("guess2", {}),
    var("deckLabels", S("createDict", P("keys", []), P("values", []))),
    var("guesserLists", {}),
    var("guesserDurations", {}),
    var("targetDeck", SWATCH_DECKS[0]),
    var("cue1", ""),
    var("cue2", ""),
    var("giverPoints", 0),
    var("summary", ""),
    var("exactHitters", []),
    var("scorers", []),
    var("firstPicks", []),
    var("secondRound", True),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma
# reference (as shipped in party_crasher/expired); the "Everybody!" comparison stays literal.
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

SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    SHOW_SCORE,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_GUESSERS = {"qnt": cached("numGuessers")}
SMART_GUESSERS = {"type": "smart", "qnt": cached("numGuessers")}


def tut(header, text, image=None, duration=14):
    cached_ = {"to": "learners", "header": header, "text": text}
    if image:
        cached_["image"] = image
    return act("createNotification", preset={"duration": duration}, cached_=cached_)


tutorial_group = group("Tutorial", [
    tut("tut1Header", "tut1Text", image="bannerImg"),
    tut("tut2Header", "tut2Text"),
    tut("tut3Header", "tut3Text"),
    tut("tut4Header", "tut4Text"),
    tut("tut5Header", "tut5Text", image="bannerImg", duration=12),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

# 96 swatch decks: empty decks whose emptyImage is the swatch (alias == deck name).
create_swatch_decks = group("Create swatch decks", [
    act("createCustomDeck",
        preset={"public": True, "counter": False, "facedown": False, "inspectLabel": True, "label": ""},
        cached_={"labelInspectors": "players"},
        computed={
            "name": sel_at(C("list", "swatchDecks"), C("index", "repeatIndex")),
            "emptyImage": sel_at(C("list", "swatchDecks"), C("index", "repeatIndex")),
        }),
], skip=SKIP_AFTER_FIRST_LOOP, repeat={"qnt": N_SWATCHES})

setup_board = group("Setup board", [
    LAYOUT,
    act("createGenericCardWidget",
        preset={"ratio": "1", "dimensions": [ROWS, COLS], "textColor": "black"},
        cached_={"decks": "swatchDecks", "backgroundImage": "boardBgImg"}),
    act("startClip", cached_={"title": "clipTitle"}),
], skip=SKIP_AFTER_FIRST_LOOP)

# Round setup: rotate the cue-giver, offer them TARGET_CHOICES random swatches not used yet
# this game, and let them pick their secret colour privately (players asked for a choice,
# 2026-10-09). A timeout takes the first of the (already random) choices.
round_setup = group("Round setup", [
    act("emptyAction", svc=[
        var("roundNo", S("inc", C("arg", "gameLoopIndex"))),
        var("cueGiver", one_list(X("arg1", sel_at(
            C("list", "players"),
            X("index", S("remainder", C("arg1", "gameLoopIndex"), C("arg2", "numPlayers"))))))),
        var("cueGiverName", name_of(C("id", "cueGiver.0"))),
        var("guessers", S("listsSubtract", C("list1", "players"), C("list2", "cueGiver"))),
        var("numGuessers", S("listLength", C("list", "guessers"))),
        var("targetPool", S("listsSubtract", C("list1", "swatchDecks"), C("list2", "usedTargets"))),
        var("targetChoices", S("randomElementsList", X("list", if_else(
            X("condition", gt(X("arg1", S("listLength", C("list", "targetPool"))), P("arg2", TARGET_CHOICES - 1))),
            C("thenValue", "targetPool"), C("elseValue", "swatchDecks"))), P("length", TARGET_CHOICES))),
    ]),
    # No "new cue-giver" notification: a red border (kept all round) + an animation say who it is.
    act("highlightPlayers", preset={"color": TURN_RED}, cached_={"listOfPlayers": "cueGiver"}),
    act("emptyAction", preset={"sounds.list": ["soundboard.place"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
    act("animateBox", preset={"animation": "cueGiver"}, cached_={"userIds": "cueGiver"}),
    act("selectCentralWidgetDeck",
        preset={"pulse": True, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                "deckBorderColor": PICK_BORDER},
        cached_={"actors": "cueGiver", "playList.0": "cueGiver", "decks": "targetChoices",
                 "defaultSelect": "targetChoices.0"},
        computed={"question": fmt("pickTargetQuestion", C("arg1", "cueGiverName")),
                  "duration": connected_duration(C("element", "cueGiver.0"), PICK_SECONDS)},
        svc=[var("targetDeck", obj_get("lastActionResult", C("value", "cueGiver.0"),
                                       C("defaultValue", "targetChoices.0")))]),
    act("emptyAction", svc=[
        var("usedTargets", S("append", C("list", "usedTargets"), C("element", "targetDeck"))),
        var("targetIdx", S("indexOf", C("list", "swatchDecks"), C("element", "targetDeck"))),
        var("targetRow", S("integerDivide", C("arg1", "targetIdx"), P("arg2", COLS))),
        var("targetCol", S("remainder", C("arg1", "targetIdx"), P("arg2", COLS))),
        var("targetLabel", sel_at(C("list", "swatchLabels"), C("index", "targetIdx"))),
        var("guess1", S("createDict", P("keys", []), P("values", []))),
        var("guess2", S("createDict", P("keys", []), P("values", []))),
        var("cue1", ""),
        var("cue2", ""),
        var("giverPoints", 0),
        var("summary", ""),
        var("exactHitters", []),
    var("scorers", []),
        var("secondRound", True),
    ]),
    act("setDeckLabel", cached_={"deck": "targetDeck", "label": "targetMarker"}),
    act("setLabelInspectors", cached_={"deck": "targetDeck", "labelInspectors": "cueGiver"}),
    # confirms the pick - only the cue-giver gets it
    act("createNotification",
        preset={"duration": 8, "sounds.list": ["soundboard.secret"], "sounds.waitForSoundEnd": False},
        cached_={"to": "cueGiver", "playList.0": "cueGiver", "image": "targetDeck", "text": "secretText"},
        computed={"header": fmt("secretHeader", C("arg1", "targetLabel"))}),
])


def cue_group(n, title_key, question_key, question_args, single, image="targetDeck"):
    """The cue-giver types a cue, with the widget hidden around the input (the usual
    pattern - Ankit went back to it 2026-09-30). The input's picture is the target
    swatch for cue 1, and for cue 2 the screenshot of the board with the first guesses
    on it (image="boardShot", a URL cached by the review step)."""
    preset = {"type": "text", "terminationCondition": "get_all_values", "scope": "player",
              "private": True, "vertical": True, "maxCount": 40,
              "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False}
    if single:
        preset["checkIfSingle"] = True
    return group(f"Cue {n}", [
        act("removeWidget", preset={"id": "GenericCardWidget"}),
        act("createInput",
            preset=preset,
            # no defaultValue: the box starts empty. A cue-giver who submits nothing still
            # produces a cue - the noCueText fallback in the saveValueInCache below.
            cached_={"actors": "cueGiver", "playList.0": "cueGiver", "title": title_key, "image": image},
            computed={
                "duration": connected_duration(C("element", "cueGiver.0"), CUE_SECONDS),
                "question": fmt(question_key, *question_args),
            },
            svc=[var(f"cue{n}", obj_get("lastActionResult", C("value", "cueGiver.0"), C("defaultValue", "noCueText")))]),
        act("restoreWidget", preset={"id": "GenericCardWidget"}),
    ])


# After the first guesses are marked: photograph the board (its URL becomes cue 2's
# picture) and give the cue-giver 30 s to study it; clicking the top-left swatch moves on.
review_first_guesses = group("Review first guesses", [
    act("takeWidgetScreenshot", cached_={"title": "boardShotTitle"},
        svc=[var("boardShot", cached("lastActionResult.cloudinaryUrl"))]),
    act("selectCentralWidgetDeck",
        preset={"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "cueGiver", "playList.0": "cueGiver", "decks": "topLeftDeck",
                 "defaultSelect": "swatchDecks.0"},
        computed={"question": fmt("reviewFirstQuestion", C("arg1", "cueGiverName")),
                  "duration": connected_duration(C("element", "cueGiver.0"), REVIEW_SECONDS)}),
])


def prepare_guess_group(n):
    """Precompute per-guesser data BEFORE the smart-parallel block (Dodgeball /
    Party Crasher pattern): dicts keyed by guesser index holding the one-player
    actor list and the connection-aware duration."""
    return group(f"Prepare guess {n}", [
        act("emptyAction", svc=[
            var("pg", sel_at(C("list", "guessers"), C("index", "repeatIndex"))),
            var("guesserLists", obj_set("guesserLists", C("fieldName", "repeatIndex"),
                                        X("value", one_list(C("arg1", "pg"))))),
            var("guesserDurations", obj_set("guesserDurations", C("fieldName", "repeatIndex"),
                                            X("value", connected_duration(C("element", "pg"), GUESS_SECONDS)))),
        ]),
    ], repeat=REPEAT_GUESSERS)


def guess_group(n, question_key, question_args):
    """Every guesser clicks one swatch at the same time (smart parallel, one
    selectCentralWidgetDeck per guesser). The pick is written straight into the
    guess<n> dict keyed by player id — no shared scratch variable."""
    guesser = sel_at(C("list", "guessers"), C("index", "spaIndex"))
    return group(f"Guess {n}", [
        act("selectCentralWidgetDeck",
            preset={"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                    "deckBorderColor": PICK_BORDER},
            cached_={"decks": "swatchDecks"},
            computed={
                "actors": obj_get("guesserLists", C("value", "spaIndex"), C("defaultValue", "guessers")),
                "playList.1": obj_get("guesserLists", C("value", "spaIndex"), C("defaultValue", "guessers")),
                "duration": obj_get("guesserDurations", C("value", "spaIndex"), P("defaultValue", GUESS_SECONDS)),
                "defaultSelect": S("randomElement", C("list", "swatchDecks")),
                "question": fmt(question_key, *question_args),
            },
            svc=[var(f"guess{n}", obj_set(
                f"guess{n}", X("fieldName", guesser),
                X("value", obj_get("lastActionResult", X("value", guesser), C("defaultValue", "swatchDecks.0")))))]),
    ], parallel=SMART_GUESSERS)


def mark_group(n):
    """Label every picked swatch with the names of the players on it and ring it,
    so the cue-giver can steer and everyone sees the spread."""
    return group(f"Mark guesses {n}", [
        act("emptyAction", svc=[
            var("g", sel_at(C("list", "guessers"), C("index", "repeatIndex"))),
            var("gName", name_of(C("id", "g"))),
            var("gDeck", obj_get(f"guess{n}", C("value", "g"), C("defaultValue", "swatchDecks.0"))),
            var("gPrev", obj_get("deckLabels", C("value", "gDeck"), P("defaultValue", ""))),
            var("deckLabels", obj_set("deckLabels", C("fieldName", "gDeck"), X("value", if_else(
                X("condition", eq(C("arg1", "gPrev"), P("arg2", ""))),
                C("thenValue", "gName"),
                X("elseValue", fmt("labelJoin", C("arg1", "gPrev"), C("arg2", "gName"))))))),
        ]),
        act("setDeckLabel", cached_={"deck": "gDeck"},
            computed={"label": obj_get("deckLabels", C("value", "gDeck"), P("defaultValue", ""))}),
        act("setLabelInspectors", cached_={"deck": "gDeck", "labelInspectors": "players"}),
        act("highlightDecks", preset={"color": PICK_HIGHLIGHT}, computed={"decks": one_list(C("arg1", "gDeck"))}),
    ], repeat=REPEAT_GUESSERS)


def with_skip(g, cond):
    """The group with a skipCondition, keys kept in the usual order (name first)."""
    out = {"name": g["name"], "skipCondition": [cond]}
    out.update({k: v for k, v in g.items() if k != "name"})
    return out


# After the first guesses: did anyone land exactly on the colour? Then the round ends there - no
# review, no second clue, no second guess (Ankit 2026-10-02, the rules of the game).
check_exact = group("Anyone exact?", [
    act("emptyAction", svc=[
        var("firstPicks", S("listByDictionary", C("list", "guessers"), C("dict", "guess1"))),
        var("secondRound", NOT(X("arg", S("contains", C("list", "firstPicks"), C("element", "targetDeck"))))),
    ]),
])
NO_SECOND = NOT(C("arg", "secondRound"))

prep_1 = prepare_guess_group(1)
prep_2 = prepare_guess_group(2)
cue_1 = cue_group(1, "cue1Title", "cue1Question", [C("arg1", "targetLabel")], single=True)
guess_1 = guess_group(1, "guess1Question", [C("arg1", "cueGiverName"), C("arg2", "cue1")])
mark_1 = mark_group(1)
cue_2 = cue_group(2, "cue2Title", "cue2Question", [C("arg1", "targetLabel"), C("arg2", "cue1")], single=False,
                  image="boardShot")
guess_2 = guess_group(2, "guess2Question", [C("arg1", "cueGiverName"), C("arg2", "cue2"), C("arg3", "cue1")])
mark_2 = mark_group(2)
review_first_guesses = with_skip(review_first_guesses, NO_SECOND)
cue_2 = with_skip(cue_2, NO_SECOND)
prep_2 = with_skip(prep_2, NO_SECOND)
guess_2 = with_skip(guess_2, NO_SECOND)
mark_2 = with_skip(mark_2, NO_SECOND)


def chebyshev(idx_var):
    """max(|row - targetRow|, column distance) for the swatch at cached index idx_var.
    Columns wrap (column 1 sits next to column 12 - players asked, 2026-10-09):
    column distance = min(|dc|, COLS - |dc|). Rows do not wrap."""
    row = S("integerDivide", C("arg1", idx_var), P("arg2", COLS))
    col = S("remainder", C("arg1", idx_var), P("arg2", COLS))
    dcol = S("abs", X("arg", S("subtract", X("arg1", col), C("arg2", "targetCol"))))
    wrapped = S("minValue", X("list", S("createList",
                                        X("arg1", dcol),
                                        X("arg2", S("subtract", P("arg1", COLS), X("arg2", dcol))))))
    return S("maxValue", X("list", S(
        "createList",
        X("arg1", S("abs", X("arg", S("subtract", X("arg1", row), C("arg2", "targetRow"))))),
        X("arg2", wrapped),
    )))


def points_for(dist_var):
    """3 / 2 / 1 / 0 for Chebyshev distance 0 / 1 / 2 / more."""
    return S("maxValue", X("list", S("createList",
                                     X("arg1", S("subtract", P("arg1", 3), C("arg2", dist_var))),
                                     P("arg2", 0))))


def near_flag(dist_var):
    return if_else(X("condition", lte(C("arg1", dist_var), P("arg2", 1))), P("thenValue", 1), P("elseValue", 0))


# Score every guesser: both guesses by Chebyshev distance; the cue-giver banks
# +1 per guess within one step. One updateScore per guesser (never two entries
# for the same player in one action).
score_guessers = group("Score guessers", [
    act("emptyAction", svc=[
        var("g", sel_at(C("list", "guessers"), C("index", "repeatIndex"))),
        var("gList", one_list(C("arg1", "g"))),
        var("gName", name_of(C("id", "g"))),
        var("gDeck1", obj_get("guess1", C("value", "g"), C("defaultValue", "swatchDecks.0"))),
        var("gDeck2", if_else(C("condition", "secondRound"),
                              X("thenValue", obj_get("guess2", C("value", "g"), C("defaultValue", "swatchDecks.0"))),
                              C("elseValue", "gDeck1"))),
        var("gIdx1", S("indexOf", C("list", "swatchDecks"), C("element", "gDeck1"))),
        var("gIdx2", S("indexOf", C("list", "swatchDecks"), C("element", "gDeck2"))),
        var("gDist1", chebyshev("gIdx1")),
        var("gDist2", chebyshev("gIdx2")),
        var("gPts1", points_for("gDist1")),
        var("gPts2", if_else(C("condition", "secondRound"), X("thenValue", points_for("gDist2")), P("elseValue", 0))),
        var("gPts", S("add", C("arg1", "gPts1"), C("arg2", "gPts2"))),
        var("gNear", S("add", X("arg1", near_flag("gDist1")),
                       X("arg2", if_else(C("condition", "secondRound"), X("thenValue", near_flag("gDist2")),
                                         P("elseValue", 0))))),
        var("giverPoints", S("add", C("arg1", "giverPoints"), C("arg2", "gNear"))),
        var("gExact", OR(X("arg1", eq(C("arg1", "gDist1"), P("arg2", 0))),
                         X("arg2", eq(C("arg1", "gDist2"), P("arg2", 0))))),
        var("exactHitters", if_else(C("condition", "gExact"),
                                    X("thenValue", S("append", C("list", "exactHitters"), C("element", "g"))),
                                    C("elseValue", "exactHitters"))),
        var("scorers", if_else(X("condition", gt(C("arg1", "gPts"), P("arg2", 0))),
                               X("thenValue", S("append", C("list", "scorers"), C("element", "g"))),
                               C("elseValue", "scorers"))),
        var("summary", fmt("summaryLine", C("arg1", "summary"), C("arg2", "gName"),
                           X("arg3", sel_at(C("list", "swatchLabels"), C("index", "gIdx1"))),
                           X("arg4", sel_at(C("list", "swatchLabels"), C("index", "gIdx2"))),
                           C("arg5", "gPts"))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "gList"), C("arg2", "gPts")])}),
], repeat=REPEAT_GUESSERS)

reveal = group("Reveal", [
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "cueGiver"), C("arg2", "giverPoints")])}),
    act("setDeckLabel", cached_={"deck": "targetDeck"},
        computed={"label": fmt("targetRevealFmt",
                               X("arg1", obj_get("deckLabels", C("value", "targetDeck"), P("defaultValue", ""))))}),
    act("setLabelInspectors", cached_={"deck": "targetDeck", "labelInspectors": "players"}),
    # visual reveal (Ankit, 2026-09-27): no summary notification - the guesses are already on the board
    act("emptyAction", preset={"sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"},
        svc=[var("scorers", S("ifElse", X("condition", gt(C("arg1", "giverPoints"), P("arg2", 0))),
                              X("thenValue", S("append", C("list", "scorers"), C("element", "cueGiver.0"))),
                              C("elseValue", "scorers")))]),
    act("highlightDecks", preset={"color": GOLD}, computed={"decks": one_list(C("arg1", "targetDeck"))}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "scorers", "playList.0": "players"},
        skip=[eq(X("arg1", S("listLength", C("list", "scorers"))), P("arg2", 0))]),
    act("selectCentralWidgetDeck",
        preset={"duration": REVIEW_SECONDS, "pulse": False},
        cached_={"actors": "host", "defaultSelect": "targetDeck"},
        computed={
            "decks": one_list(C("arg1", "targetDeck")),
            "question": fmt("reviewQuestion", C("arg1", "targetLabel"), X("arg2", S("getPlayerNameById", C("id", "host.0")))),
        }),
])

cleanup = group("Cleanup", [
    act("setDeckLabels", cached_={"decks": "swatchDecks", "labels": "emptyLabels"}),
    act("removeAllHighlightDecks"),
    act("removeAllHighlights"),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    act("emptyAction", svc=[
        var("currentMinScore", S("getMinCurrentScore")),
        var("deckLabels", S("createDict", P("keys", []), P("values", []))),
    ]),
])

# End-of-round host vote — emeralds.json, hoisted the way willpower/party_crasher do it.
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

end_round = group("End round", [
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    create_swatch_decks,
    setup_board,
    round_setup,
    cue_1,
    prep_1,
    guess_1,
    mark_1,
    check_exact,
    review_first_guesses,
    cue_2,
    prep_2,
    guess_2,
    mark_2,
    score_guessers,
    reveal,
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
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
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
            X("arg2", if_else(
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

# strings keys must never be written by saveValueInCache
written = set()


def collect(node):
    if isinstance(node, dict):
        for e in node.get("saveValueInCache", []) or []:
            if isinstance(e, dict):
                written.add(e.get("name"))
        for v in node.values():
            collect(v)
    elif isinstance(node, list):
        for v in node:
            collect(v)


collect(game)
clash = written & set(STRINGS)
assert not clash, f"strings keys overwritten at runtime: {clash}"

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {'cadence': 'players', 'bots': 'palette'})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS), "strings keys;", N_SWATCHES, "swatches")
