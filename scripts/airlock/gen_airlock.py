#!/usr/bin/env python3
"""Build game_jsons/airlock.json + airlock_describe.json — Airlock, a retheme of
Push the Button (hidden aliens on a spaceship, paired prompts, one-shot hack,
the button, unanimous ejection).

Structure: one gameLoop iteration = one full game (fixed roster, no spectator
transitions); a nested `[]` loop = one test per iteration. The ship clock is a
FIXED NUMBER OF TESTS (testsByPlayers in strings), not wall-clock time.

Skeletons: scripts/party_crasher/gen_party_crasher.py (hidden role, smart-parallel
private notifications, SCWD discussion loop, createCardVote accusation, kit in
the validator-approved hoisted form) + scripts/stitch_up/gen_stitch_up.py
(per-player createDrawing with capture inside a smart-parallel block, results
written to a dict keyed by branch index) + scripts/hostile_takeover/
gen_hostile_takeover.py (fixed roster, killPlayers, rematch reset, hidden
widget restored only around the moments that need it).

  python3 scripts/airlock/gen_airlock.py
  python3 documentation/validate_game_json.py game_jsons/airlock.json
  python3 documentation/validate_game_json.py game_jsons/airlock_describe.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "airlock_images.json")))
BANK = json.load(open(os.path.join(REPO, "new_games_2026", "content", "airlock.json")))
OUT = os.path.join(REPO, "game_jsons", "airlock.json")
OUT_DESCRIBE = os.path.join(REPO, "game_jsons", "airlock_describe.json")

MAX_TESTEES = 3
TYPE_SECONDS = 15          # captain picks the test type
TESTEES_SECONDS = 25       # captain picks the testees
HACK_SECONDS = 15          # aliens' private hack window (runs every test, even once spent)
TEST_SECONDS = {"draw": 45, "write": 40, "choice": 25}
DISCUSS_SECONDS = 75       # per test, until ALL CLEAR / the button / timeout
MAX_IGNORED_CLICKS = 5     # stray clicks the discussion clock survives before it just ends
EJECT_SECONDS = 45         # the ejection vote
LAYOUT_PERCENT = 45
SLOT_DECKS = ["slot_%d" % i for i in range(MAX_TESTEES)]
CLEAR_DECK = "allclear"
BUTTON_DECK = "button"
WIDGET_DECKS = SLOT_DECKS + [CLEAR_DECK, BUTTON_DECK]
CARD_RATIO = 0.8           # portrait whiteboard (vertical: true) captures at 4:5

# ── content bank → {type: [items]} ─────────────────────────────────────────
items = BANK["items"]
bank = {"draw": [], "write": [], "choice": []}
seen = set()
for it in items:
    t = it["type"]
    assert t in bank, it
    for k in ("human", "alien"):
        assert it[k].strip(), it
        assert "($" not in it[k] and '"' not in it[k], ("breaks formatString/JSON", it)
    key = (t, it["human"].lower())
    assert key not in seen, ("duplicate", it)
    seen.add(key)
    entry = {"human": it["human"].strip(), "alien": it["alien"].strip()}
    if t == "choice":
        opts = [o.strip() for o in it["options"]]
        assert len(opts) == 4 and len(set(opts)) == 4, it
        entry["options"] = opts
    bank[t].append(entry)
for t, lst in bank.items():
    assert lst, "empty %s bank" % t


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


def group(name, actions, skip=None, repeat=None, parallel=None, check_win=False):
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


def length(list_param):
    return S("listLength", list_param)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def names_of(ids_param):
    return S("listToString", X("list", S("getPlayerNamesByIds", ids_param)), P("readable", True))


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


def first_or(list_param, fallback_param):
    """selectElement(append(<list>, <fallback>), 0) — never crashes on an empty list."""
    return sel_at(X("list", S("append", list_param, fallback_param)), P("index", 0))


def connected_duration(player_var, seconds):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", player_var))),
             P("thenValue", seconds), P("elseValue", 1))


def ifelse(cond, then, else_):
    return S("ifElse", cond, then, else_)


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    # images (aliases)
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "panelBgImg": "panel_bg",
    "humanImg": "human",
    "alienImg": "alien",
    "buttonImg": "button",
    "clearImg": "allclear",
    "noAnswerUrl": IMG["no_answer"],
    # welcome + tutorial
    "welcomeHeader": "Welcome to Airlock!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Airlock",
    "tut1Text": "You are the crew of a ship - but one of you (two, with 7 or more players) is secretly an <b>alien</b>. The aliens know each other. The crew has a fixed number of <b>tests</b> to find them before the airlock seals for good.",
    "tut2Header": "Tests",
    "tut2Text": "Each test a new <b>Captain</b> picks the kind of test - <b>Draw</b>, <b>Write</b> or <b>Multiple choice</b> - and 2-3 crew members to take it. Humans get one prompt; aliens secretly get a slightly different one (draw a cat... draw a fox). Everyone's answers go on the board. Then talk: whose answer is off?",
    "tut3Header": "The hack",
    "tut3Text": "Once per game the aliens can <b>hack</b> one testee before the prompts go out: a hacked human gets the alien prompt (and looks guilty), a hacked alien gets the human prompt (and looks innocent). Nobody else is told.",
    "tut4Header": "The button",
    "tut4Text": "During the discussion anyone who still has their button can <b>PUSH THE BUTTON</b> - once per game. Everyone then points at one crew member. If <b>everyone except the accused</b> agrees, out the airlock they go and their true identity is revealed. Eject a human and the aliens win on the spot.",
    "tut5Header": "Winning",
    "tut5Text": "<b>Humans</b> win by ejecting every alien. <b>Aliens</b> win if a human is ejected, if every button has been used, or if the tests run out with an alien still aboard. The winning team scores a point; then the host can call a rematch.",
    "clipTitle": "Airlock",
    # roles
    "roleHeaderHuman": "You are HUMAN",
    "roleTextHuman": "Welcome aboard. Somewhere in this crew there are shapeshifters who look exactly like your friends. Watch the test answers, argue, and push the button when you are sure.",
    "roleHeaderAlien": "You are an ALIEN",
    "roleTextAlienPair": "Your fellow alien: <b>($1)</b>. You will get slightly different prompts from the humans - blend in, and remember your team has ONE hack this game.",
    "roleTextAlienSolo": "You are the only alien aboard. You will get slightly different prompts from the humans - blend in, and remember you have ONE hack this game.",
    "gameHeader": "Game ($1): ($2) tests before the airlock seals",
    "gameText": "($1) alien(s) aboard. Each test a new Captain picks the test and who takes it. Find the aliens before the tests run out!",
    # per test
    "testHeader": "Test ($1) of ($2)",
    "testText": "Captain: <b>($1)</b>. The captain picks the test and who takes it.",
    "chooseTestTitle": "Captain's console",
    "chooseTestQuestion": "Captain ($1): which test? (Test ($2) of ($3))",
    "testTypeTargets": ["Draw", "Write", "Multiple choice"],
    "testTypeKeys": {"Draw": "draw", "Write": "write", "Multiple choice": "choice"},
    "roomNames": {"draw": "Sketch Bay (drawing)", "write": "Log Terminal (writing)", "choice": "Poll Console (multiple choice)"},
    "pickTesteesTitle": "Who takes the test?",
    "pickTesteesQuestion": "Captain ($1): click ($2) crew members to send to the ($3).",
    "transmitHeader": "Testing: ($1)",
    "transmitText": "Room: ($1). Prompts are being transmitted...",
    "hackTitle": "Alien uplink",
    "hackQuestion": "Aliens: hack a testee? A hacked human gets the alien prompt, a hacked alien gets the human prompt. ONE hack per game - use it now or hold it.",
    "hackUsedQuestion": "Your hack is spent. Hold.",
    "fmtHackOption": "Hack ($1)",
    "holdHackLabel": "Hold the hack",
    "hackDoneHeader": "Hack deployed",
    "hackDoneText": "<b>($1)</b> receives the other prompt this test. Nobody else knows.",
    "writeTitle": "Log Terminal",
    "choiceTitle": "Poll Console",
    "noAnswerText": "(no answer)",
    "resultsHeader": "Test ($1) of ($2): results",
    "resultsText": "The crew's prompt was: <b>($1)</b><br/>Look at the answers on the board - which one is off?",
    "discussQuestion": "Prompt: ($1). Discuss! Button holders: PUSH THE BUTTON to call a vote. Captain ($2): ALL CLEAR to move on.",
    "pressHeader": "($1) pushed the button!",
    "pressText": "Lockdown. Everyone points at the crew member to eject. It takes <b>everyone except the accused</b> - or nobody goes.",
    "ejectTitle": "Who goes out the airlock?",
    "ejectQuestion": "Click the player to eject. Unanimous minus the accused, or nobody goes.",
    "ejectLogFmt": "Eject vote: ($1) voted to eject ($2)",
    "ejectedHeader": "($1) is ejected!",
    "ejectedAlienText": "($1) was an <b>ALIEN</b>. ($2)",
    "ejectedHumanText": "($1) was <b>HUMAN</b>. The aliens win.",
    "moreAliensText": "There is still an alien aboard...",
    "lastAlienText": "That was the last alien!",
    "noConsensusHeader": "No consensus",
    "noConsensusText": "The crew could not agree on ($1). Nobody is ejected. ($2)'s button is spent.",
    "nobodyLabel": "anyone",
    "noButtonsHeader": "Every button is spent",
    "noButtonsText": "Nobody can call another ejection vote - and an alien is still aboard.",
    "clockHeader": "The airlock seals",
    "clockText": "The tests are over and an alien is still aboard.",
    "humansWinHeader": "HUMANS WIN!",
    "humansWinText": "Every alien was ejected. The aliens were: <b>($1)</b>.",
    "aliensWinHeader": "ALIENS WIN!",
    "aliensWinText": "($1)<br/>The aliens were: <b>($2)</b>.",
    "reasonTexts": {
        "humanEjected": "A human was thrown out the airlock.",
        "timeUp": "The tests ran out with an alien still aboard.",
        "noButtons": "Every button was spent with an alien still aboard.",
        "allEjected": "Every alien was ejected.",
    },
    "buttonLabel": "One press each",
    "clearLabel": "Captain only",
    # play again + post game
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
    # tuning tables (keyed by player count) and timers, hoisted so they can be tweaked in place
    "aliensByPlayers": {"4": 1, "5": 1, "6": 1, "7": 2, "8": 2, "9": 2, "10": 2},
    "testeesByPlayers": {"4": 2, "5": 2, "6": 3, "7": 3, "8": 3, "9": 3, "10": 3},
    "testsByPlayers": {"4": 5, "5": 5, "6": 5, "7": 6, "8": 6, "9": 6, "10": 6},
    "testSecondsByType": TEST_SECONDS,
    "drawColors": ["black", "red", "orange", "gold", "green", "aqua", "blue", "purple", "pink", "brown"],
    # content
    "testBank": bank,
}


# ── gameInitOptions ─────────────────────────────────────────────────────────
def roles_preset():
    out = {}
    words = {4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
    for n, w in words.items():
        k = STRINGS["aliensByPlayers"][str(n)]
        out[w] = {"qnt": n, "presets": [{"alien": k}, {"human": n - k}]}
    return out


game_init = {
    "allowRecorder": True,
    "roleConfirmation": False,
    "useDefaultRoles": True,
    "allowPlayerBecomeSpectator": False,
    "allowSpectatorBecomePlayer": False,
    "minPlayers": 4,
    "maxPlayers": 10,
    "preferredPlayersQnt": [6, 7, 8],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 15,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "humans": {"id": "humans", "name": "Humans", "description": "Find and eject every alien before the tests run out.",
                   "color": "#4EC1D0", "roles": ["human"]},
        "aliens": {"id": "aliens", "name": "Aliens", "description": "Blend in. Survive the tests. Get a human ejected.",
                   "color": "#6CD660", "roles": ["alien"]},
    },
    "roles": [
        {
            "roleInfo": {
                "id": "human", "name": "Human",
                "description": "A crew member. Study the test answers, find the aliens, and push the button when you are sure.",
                "avatar": IMG["human"], "team": "humans", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": False,
        },
        {
            "roleInfo": {
                "id": "alien", "name": "Alien",
                "description": "A shapeshifter. You get slightly different prompts - blend in, hack once, and get a human ejected.",
                "avatar": IMG["alien"], "team": "aliens", "prefix": "an ",
            },
            "isRequired": True,
        },
    ],
    "rolesPreset": roles_preset(),
    "images": {
        "banner": {"url": IMG["banner"]},
        "wallpaper": {"url": IMG["wallpaper"]},
        "panel_bg": {"url": IMG["panel_bg"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:E6EAF5/")},  # light: see the widget
        "button": {"url": IMG["button"]},
        "allclear": {"url": IMG["allclear"]},
        "human": {"url": IMG["human"]},
        "alien": {"url": IMG["alien"]},
        "no_answer": {"url": IMG["no_answer"]},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/airlock/winner.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/evil_reveal.mp3",
            "secret": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "whoosh": "https://res.cloudinary.com/liars-club/video/upload/audio/whoosh.mp3",
            "shot": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/shot.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "isCardAnimationsOff": True,
    "backgroundColor": "#0B1026",
    "textColor": "#F0F4FF",
    "borderColor": "#E23636",
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", ifelse(
    X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
    X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
    X("elseValue", one_list(C("arg1", "players.0"))),
))

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", length(C("list", "players"))),
    var("playAgain", True),
    var("reset", False),
    var("slotDecks", SLOT_DECKS),
    var("widgetDecks", WIDGET_DECKS),
    var("discussDecks", [CLEAR_DECK, BUTTON_DECK]),
    var("buttonDeck", BUTTON_DECK),
    var("clearDeck", CLEAR_DECK),
    var("emptyLabels", [""] * MAX_TESTEES),
    var("aliens", []),
    var("humans", []),
    var("alive", S("allPlayers")),
    var("buttonHolders", []),
    var("aliveHolders", []),
    var("captainOrder", []),
    var("testsDone", 0),
    var("gameOver", False),
    var("winnerTeam", ""),
    var("gameOverReason", ""),
    var("hackUsed", False),
    var("hackTargets", []),
    var("testeeSingles", []),
    var("testPrompts", []),
    var("testDurations", []),
    var("testResults", {}),
    var("roleHeaders", {}),
    var("roleTexts", {}),
    var("roleImages", {}),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma
# reference (as shipped in shark/expired/party_crasher); "Everybody!" stays literal.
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
        var("learners", ifelse(
            X("condition", S("contains", C("list", "players"), C("element", "voteResult.0"))),
            C("thenValue", "voteResult"),
            X("elseValue", ifelse(
                X("condition", S("contains", C("list", "voteResult"), P("element", "Everybody!"))),
                C("thenValue", "players"),
                P("elseValue", []),
            )),
        )),
        var("tutorial", gt(X("arg1", length(C("list", "learners"))), P("arg2", 0))),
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
] + [
    act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "enlargeOnHover": True,
                                    "emptyImage": "transparent", "label": ""})
    for d in SLOT_DECKS
] + [
    act("createCustomDeck", preset={"name": CLEAR_DECK, "public": True, "emptyImage": "allclear"},
        cached_={"label": "clearLabel"}),
    act("createCustomDeck", preset={"name": BUTTON_DECK, "public": True, "emptyImage": "button"},
        cached_={"label": "buttonLabel"}),
    SHOW_SCORE,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
REPEAT_TESTEES = {"qnt": cached("numTestees")}
SMART_PLAYERS = {"type": "smart", "qnt": cached("numPlayers")}
SMART_TESTEES = {"type": "smart", "qnt": cached("numTestees")}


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
    tut("tut2Header", "tut2Text", image="humanImg"),
    tut("tut3Header", "tut3Text", image="alienImg"),
    tut("tut4Header", "tut4Text", images=["button", "allclear"]),
    tut("tut5Header", "tut5Text", image="bannerImg", duration=12),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

# The widget only appears while answers are on the board (discussion + the
# ejection vote); it is hidden for every createVote / createInput.
setup_board = group("Setup board", [
    LAYOUT,
    act("createGenericCardWidget",
        preset={"ratio": str(CARD_RATIO), "dimensions": [1, len(WIDGET_DECKS)], "textColor": "black"},  # black: also the grey-box prompt colour
        cached_={"decks": "widgetDecks", "backgroundImage": "panelBgImg"}),
    act("startClip", cached_={"title": "clipTitle"}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
], skip=SKIP_AFTER_FIRST_LOOP)

# ── new game (also the rematch reset) ───────────────────────────────────────
new_game = group("New game", [
    act("makeAllPlayersAlive"),
    act("hideRole", cached_={"to": "players", "from": "players"}),
    act("emptyAction", svc=[
        var("gameNum", S("inc", C("arg", "gameLoopIndex"))),
        var("numAliens", obj_get("aliensByPlayers", C("value", "numPlayers"), P("defaultValue", 1))),
        var("totalTests", obj_get("testsByPlayers", C("value", "numPlayers"), P("defaultValue", 5))),
        var("numTesteesCfg", obj_get("testeesByPlayers", C("value", "numPlayers"), P("defaultValue", 2))),
        var("aliens", S("randomElementsList", C("list", "players"), C("length", "numAliens"))),
        var("humans", S("listsSubtract", C("list1", "players"), C("list2", "aliens"))),
        var("alienNames", names_of(C("ids", "aliens"))),
        var("alive", S("allLivePlayers")),
        var("buttonHolders", cached("players")),
        var("aliveHolders", cached("players")),
        var("captainOrder", S("shuffleList", C("list", "players"))),
        var("testsDone", 0),
        var("gameOver", False),
        var("winnerTeam", ""),
        var("gameOverReason", ""),
        var("hackUsed", False),
        var("pools", S("createDict", P("keys", ["draw", "write", "choice"]),
                       X("values", S("createList",
                                     X("arg1", S("shuffleList", C("list", "testBank.draw"))),
                                     X("arg2", S("shuffleList", C("list", "testBank.write"))),
                                     X("arg3", S("shuffleList", C("list", "testBank.choice"))))))),
        var("poolIdx", {}),
        var("roleHeaders", {}),
        var("roleTexts", {}),
        var("roleImages", {}),
    ]),
    act("setRole", preset={"roleId": "human"}, cached_={"playerId": "players"}),
    act("setRole", preset={"roleId": "alien"}, cached_={"playerId": "aliens"}),
])

# Per-player role card text, precomputed so the parallel block writes nothing.
prepare_roles = group("Prepare role cards", [
    act("emptyAction", svc=[
        var("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
        var("pIsAlien", S("contains", C("list", "aliens"), C("element", "p"))),
        var("pPartners", S("listsSubtract", C("list1", "aliens"), X("list2", one_list(C("arg1", "p"))))),
        var("pPartnerNames", names_of(C("ids", "pPartners"))),
        var("roleHeaders", obj_set("roleHeaders", C("fieldName", "repeatIndex"),
                                   X("value", ifelse(C("condition", "pIsAlien"),
                                                     C("thenValue", "roleHeaderAlien"),
                                                     C("elseValue", "roleHeaderHuman"))))),
        var("roleImages", obj_set("roleImages", C("fieldName", "repeatIndex"),
                                  X("value", ifelse(C("condition", "pIsAlien"),
                                                    C("thenValue", "alienImg"), C("elseValue", "humanImg"))))),
        var("roleTexts", obj_set("roleTexts", C("fieldName", "repeatIndex"),
                                 X("value", ifelse(
                                     C("condition", "pIsAlien"),
                                     X("thenValue", ifelse(
                                         X("condition", gt(X("arg1", length(C("list", "pPartners"))), P("arg2", 0))),
                                         X("thenValue", fmt("roleTextAlienPair", C("arg1", "pPartnerNames"))),
                                         C("elseValue", "roleTextAlienSolo"))),
                                     C("elseValue", "roleTextHuman"))))),
    ]),
], repeat=REPEAT_PLAYERS)

role_cards = group("Role cards", [
    act("createNotification",
        preset={"duration": 12},
        computed={
            "to": one_list(X("arg1", sel_at(C("list", "players"), C("index", "spaIndex")))),
            "header": obj_get("roleHeaders", C("value", "spaIndex"), C("defaultValue", "roleHeaderHuman")),
            "text": obj_get("roleTexts", C("value", "spaIndex"), C("defaultValue", "roleTextHuman")),
            "image": obj_get("roleImages", C("value", "spaIndex"), C("defaultValue", "humanImg")),
        }),
], parallel=SMART_PLAYERS)

game_start = group("Game start", [
    act("showRole", cached_={"from": "aliens", "to": "aliens"}),
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameHeader", C("arg1", "gameNum"), C("arg2", "totalTests")),
            "text": fmt("gameText", C("arg1", "numAliens")),
        }),
])

# ── test loop ───────────────────────────────────────────────────────────────
test_setup = group("Test setup", [
    act("emptyAction", svc=[
        var("testNum", S("inc", C("arg", "testsDone"))),
        var("testsDone", cached("testNum")),
        var("alive", S("allLivePlayers")),
        var("aliveOrdered", S("intersect", C("list1", "captainOrder"), C("list2", "alive"))),
        var("captain", sel_at(C("list", "aliveOrdered"),
                              X("index", S("remainder", C("arg1", "testsDone"),
                                           X("arg2", length(C("list", "aliveOrdered"))))))),
        var("captainList", one_list(C("arg1", "captain"))),
        var("captainName", name_of(C("id", "captain"))),
        var("testPool", S("listsSubtract", C("list1", "alive"), C("list2", "captainList"))),
        var("numTestees", S("minValue", X("list", S("createList", C("arg1", "numTesteesCfg"),
                                                     X("arg2", length(C("list", "testPool"))))))),
        var("aliveAliens", S("intersect", C("list1", "aliens"), C("list2", "alive"))),
        var("testeeSingles", []),
        var("testPrompts", []),
        var("testDurations", []),
        var("testResults", {}),
        var("hackTargets", []),
        var("hackTarget", "none"),
        var("isHack", False),
        var("isPress", False),
        var("isClear", False),
        var("isTimeUp", False),
        var("ejectUnanimous", False),
        var("ejectedIsAlien", False),
    ]),
    act("highlightPlayers", preset={"color": "red"}, cached_={"listOfPlayers": "captainList"}),   # the captain on turn: red
    act("createNotification",
        preset={"duration": 4},
        cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("testHeader", C("arg1", "testNum"), C("arg2", "totalTests")),
            "text": fmt("testText", C("arg1", "captainName")),
        }),
])

choose_test = group("Captain chooses the test", [
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                "showResultDuration": 1, "showResultDelay": 0, "answersQuantity": 1, "oneClick": True,
                "allowRevoting": False, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "captainList", "playList.1": "captainList", "title": "chooseTestTitle",
                 "targets": "testTypeTargets"},
        computed={
            "question": fmt("chooseTestQuestion", C("arg1", "captainName"), C("arg2", "testNum"), C("arg3", "totalTests")),
            "duration": connected_duration("captain", TYPE_SECONDS),
        },
        svc=[
            var("testTypeLabel", first_or(C("list", "lastActionResult.voteResult"),
                                          X("element", S("randomElement", C("list", "testTypeTargets"))))),
            var("testType", obj_get("testTypeKeys", C("value", "testTypeLabel"), P("defaultValue", "draw"))),
            var("roomName", obj_get("roomNames", C("value", "testType"), P("defaultValue", ""))),
            var("testSeconds", obj_get("testSecondsByType", C("value", "testType"), P("defaultValue", 40))),
            var("pool", obj_get("pools", C("value", "testType"), C("defaultValue", "testBank.draw"))),
            var("poolLen", length(C("list", "pool"))),
            var("poolI", obj_get("poolIdx", C("value", "testType"), P("defaultValue", 0))),
            var("testItem", sel_at(C("list", "pool"),
                                   X("index", S("remainder", C("arg1", "poolI"), C("arg2", "poolLen"))))),
            var("poolIdx", obj_set("poolIdx", C("fieldName", "testType"), X("value", S("inc", C("arg", "poolI"))))),
            var("testHuman", S("getObjectField", C("obj", "testItem"), P("field", "human"))),
            var("testAlien", S("getObjectField", C("obj", "testItem"), P("field", "alien"))),
            var("testOptions", S("getObjectField", C("obj", "testItem"), P("field", "options"), P("defaultValue", []))),
        ]),
])

pick_testees = group("Captain picks the testees", [
    act("createVote",
        preset={"type": "target_point", "terminationCondition": "get_all_votes", "showResultInRealTime": True,
                "showResultDuration": 2, "showResultDelay": 0, "allowFewerAnswers": True, "oneClick": True,
                "allowRevoting": True},
        cached_={"actors": "captainList", "targets": "testPool", "answersQuantity": "numTestees",
                 "title": "pickTesteesTitle"},
        computed={
            "question": fmt("pickTesteesQuestion", C("arg1", "captainName"), C("arg2", "numTestees"), C("arg3", "roomName")),
            "duration": connected_duration("captain", TESTEES_SECONDS),
        },
        svc=[
            var("picked", cached("lastActionResult.voteResult")),
            var("padPool", S("shuffleList", X("list", S("listsSubtract", C("list1", "testPool"), C("list2", "picked"))))),
            var("testees", S("sublist", X("list", S("concat", C("list1", "picked"), C("list2", "padPool"))),
                             P("start", 0), C("end", "numTestees"))),
            var("testeeNames", names_of(C("ids", "testees"))),
        ]),
    act("removeAllHighlights"),
    act("highlightPlayers", preset={"color": "#4EC1D0"}, cached_={"listOfPlayers": "testees"}),
    act("createNotification",
        preset={"duration": 3},
        cached_={"to": "players"},
        computed={
            "header": fmt("transmitHeader", C("arg1", "testeeNames")),
            "text": fmt("transmitText", C("arg1", "roomName")),
        }),
])

# The aliens' private hack window runs EVERY test (once spent, only "Hold" is
# offered) so its timing never tells the humans whether the hack is gone.
build_hack_targets = group("Build hack options", [
    act("emptyAction", svc=[
        var("hackTargets", S("append", C("list", "hackTargets"),
                             X("element", fmt("fmtHackOption",
                                              X("arg1", name_of(X("id", sel_at(C("list", "testees"), C("index", "repeatIndex"))))))))),
    ]),
], repeat=REPEAT_TESTEES)

hack_window = group("Alien uplink", [
    act("emptyAction", svc=[
        var("hackTargets", S("append", C("list", "hackTargets"), C("element", "holdHackLabel"))),
        var("hackVoteTargets", ifelse(C("condition", "hackUsed"),
                                      X("thenValue", one_list(C("arg1", "holdHackLabel"))),
                                      C("elseValue", "hackTargets"))),
    ]),
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                "showResultDuration": 1, "showResultDelay": 0, "answersQuantity": 1, "oneClick": True,
                "allowRevoting": False, "private": True, "vertical": True, "duration": HACK_SECONDS},
        cached_={"actors": "aliveAliens", "targets": "hackVoteTargets", "title": "hackTitle"},
        computed={"question": ifelse(C("condition", "hackUsed"),
                                     C("thenValue", "hackUsedQuestion"), C("elseValue", "hackQuestion"))},
        svc=[
            var("hackPick", first_or(C("list", "lastActionResult.voteResult"), C("element", "holdHackLabel"))),
            var("isHack", AND(X("arg1", NOT(C("arg", "hackUsed"))),
                              X("arg2", neq(C("arg1", "hackPick"), C("arg2", "holdHackLabel"))))),
            var("hackIdx", S("maxValue", X("list", S("createList",
                                                     X("arg1", S("remainder",
                                                                 X("arg1", S("indexOf", C("list", "hackTargets"), C("element", "hackPick"))),
                                                                 C("arg2", "numTestees"))),
                                                     P("arg2", 0))))),
            var("hackTarget", ifelse(C("condition", "isHack"),
                                     X("thenValue", sel_at(C("list", "testees"), C("index", "hackIdx"))),
                                     P("elseValue", "none"))),
            var("hackUsed", OR(C("arg1", "hackUsed"), C("arg2", "isHack"))),
        ]),
    act("createNotification",
        preset={"duration": 4, "sounds.list": ["soundboard.secret"], "sounds.waitForSoundEnd": False},
        cached_={"to": "aliveAliens", "playList.0": "aliveAliens", "header": "hackDoneHeader", "image": "alienImg"},
        computed={"text": fmt("hackDoneText", X("arg1", name_of(C("id", "hackTarget"))))},
        skip=[NOT(C("arg", "isHack"))]),
])

# Per-testee prompt variant: alien prompt for aliens, human prompt for humans,
# flipped for the hacked testee. Precomputed into spaIndex-aligned lists.
prepare_test = group("Prepare prompts", [
    act("emptyAction", svc=[
        var("tp", sel_at(C("list", "testees"), C("index", "repeatIndex"))),
        var("tpIsAlien", S("contains", C("list", "aliens"), C("element", "tp"))),
        var("tpHacked", eq(C("arg1", "tp"), C("arg2", "hackTarget"))),
        var("tpAlienPrompt", ifelse(C("condition", "tpHacked"),
                                    X("thenValue", NOT(C("arg", "tpIsAlien"))),
                                    C("elseValue", "tpIsAlien"))),
        var("testeeSingles", S("append", C("list", "testeeSingles"), X("element", one_list(C("arg1", "tp"))))),
        var("testPrompts", S("append", C("list", "testPrompts"),
                             X("element", ifelse(C("condition", "tpAlienPrompt"),
                                                 C("thenValue", "testAlien"), C("elseValue", "testHuman"))))),
        var("testDurations", S("append", C("list", "testDurations"),
                               X("element", ifelse(
                                   X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", "tp"))),
                                   C("thenValue", "testSeconds"), P("elseValue", 1))))),
    ]),
], repeat=REPEAT_TESTEES)

ME = sel_at(C("list", "testeeSingles"), C("index", "spaIndex"))   # [testee], precomputed per branch
SKIP_NOT_DRAW = [neq(C("arg1", "testType"), P("arg2", "draw"))]
SKIP_NOT_WRITE = [neq(C("arg1", "testType"), P("arg2", "write"))]
SKIP_NOT_CHOICE = [neq(C("arg1", "testType"), P("arg2", "choice"))]


def result_write(value_sel):
    # keyed by branch index; the value is inlined so parallel branches share no scratch var
    return [var("testResults", obj_set("testResults", C("fieldName", "spaIndex"), X("value", value_sel)))]


run_test = group("Run the test", [
    act("createDrawing",
        preset={"terminationCondition": "get_all", "capture": True, "vertical": True, "private": True,
                "tools": ["pen", "eraser", "circle", "circleFill", "rect", "rectFill"],
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"colors": "drawColors"},
        computed={
            "actors": ME,
            "playList.1": ME,
            "question": sel_at(C("list", "testPrompts"), C("index", "spaIndex")),
            "duration": sel_at(C("list", "testDurations"), C("index", "spaIndex")),
        },
        svc=result_write(S("getCachedObjectValue", P("objectName", "lastActionResult"), P("value", "url"),
                           C("defaultValue", "noAnswerUrl"))),
        skip=SKIP_NOT_DRAW),
    act("createInput",
        preset={"type": "text", "terminationCondition": "get_all_values", "scope": "player", "private": True,
                "vertical": True, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"title": "writeTitle", "defaultValue": "noAnswerText"},
        computed={
            "actors": ME,
            "playList.0": ME,
            "question": sel_at(C("list", "testPrompts"), C("index", "spaIndex")),
            "duration": sel_at(C("list", "testDurations"), C("index", "spaIndex")),
        },
        svc=result_write(S("getCachedObjectValue", P("objectName", "lastActionResult"),
                           X("value", sel_at(C("list", "testees"), C("index", "spaIndex"))),
                           C("defaultValue", "noAnswerText"))),
        skip=SKIP_NOT_WRITE),
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                "showResultDuration": 1, "showResultDelay": 0, "answersQuantity": 1, "oneClick": True,
                "allowRevoting": True, "private": True, "vertical": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"targets": "testOptions", "title": "choiceTitle"},
        computed={
            "actors": ME,
            "playList.1": ME,
            "question": sel_at(C("list", "testPrompts"), C("index", "spaIndex")),
            "duration": sel_at(C("list", "testDurations"), C("index", "spaIndex")),
        },
        svc=result_write(first_or(C("list", "lastActionResult.voteResult"), C("element", "noAnswerText"))),
        skip=SKIP_NOT_CHOICE),
], parallel=SMART_TESTEES)

# Answers onto the board: one card per testee in its slot, labelled with the testee's name.
build_results = group("Build the board", [
    act("emptyAction", svc=[
        var("rTestee", sel_at(C("list", "testees"), C("index", "repeatIndex"))),
        var("rSlot", sel_at(C("list", "slotDecks"), C("index", "repeatIndex"))),
        var("rName", S("formatString", P("format", "res_($1)_($2)"), C("arg1", "testsDone"), C("arg2", "repeatIndex"))),
        var("rResult", obj_get("testResults", C("value", "repeatIndex"),
                               X("defaultValue", ifelse(X("condition", eq(C("arg1", "testType"), P("arg2", "draw"))),
                                                        C("thenValue", "noAnswerUrl"), C("elseValue", "noAnswerText"))))),
    ]),
    act("createCard",
        preset={"ratio": CARD_RATIO, "background": "white", "enlargeOnHover": True},
        cached_={"deck": "rSlot", "cardImage": "rResult", "name": "rName"},
        skip=SKIP_NOT_DRAW),
    act("createCard",
        preset={"ratio": CARD_RATIO, "fontHeightPercentage": 9, "background": "#F0F4FF", "textColor": "#0B1026",
                "enlargeOnHover": True},
        cached_={"deck": "rSlot", "cardText": "rResult", "name": "rName"},
        skip=[eq(C("arg1", "testType"), P("arg2", "draw"))]),
    act("setDeckLabel", cached_={"deck": "rSlot"}, computed={"label": name_of(C("id", "rTestee"))}),
], repeat=REPEAT_TESTEES)

results_card = group("Results", [
    act("removeAllHighlights"),
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "image": "bannerImg"},
        computed={
            "header": fmt("resultsHeader", C("arg1", "testNum"), C("arg2", "totalTests")),
            "text": fmt("resultsText", C("arg1", "testHuman")),
        }),
])

# Discussion: the board is up; anyone with a button may PUSH THE BUTTON, the
# captain ends it with ALL CLEAR, or the timer runs out. Any other click
# (a non-captain clicking ALL CLEAR, a spent player clicking the button) is
# ignored and the clock resumes with the remaining time. The resume is a
# bounded `repeat` (the engine idiom for an inner loop — no `[]` inside `[]`):
# once resolved, the remaining iterations skip the action.
discussion_start = group("Discussion start", [
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
    act("emptyAction", svc=[
        var("discussActors", S("unique", X("list", S("concat", C("list1", "captainList"), C("list2", "aliveHolders"))))),
        var("discussTimeLeft", DISCUSS_SECONDS),
    ]),
])

SKIP_DISCUSSION_DONE = [cached("isPress"), cached("isClear"), cached("isTimeUp")]

discussion = group("Discussion", [
    act("selectCentralWidgetDeck",
        skip=SKIP_DISCUSSION_DONE,
        # first click by any actor ends it (a multi-actor click otherwise waits for everyone)
        preset={"defaultSelect": CLEAR_DECK, "terminationCondition": "get_needed_votes", "neededVotes": 1},
        cached_={"actors": "discussActors", "decks": "discussDecks", "duration": "discussTimeLeft"},
        computed={"question": fmt("discussQuestion", C("arg1", "testHuman"), C("arg2", "captainName"))},
        svc=[
            var("remaining", S("getRemainingTimer", P("timerId", "select_central_widget_deck"))),
            var("discussTimeLeft", S("maxValue", X("list", S("createList", C("arg1", "remaining"), P("arg2", 3))))),
            var("clicker", first_or(X("list", S("getObjectKeys", C("obj", "lastActionResult"))), C("element", "captain"))),
            var("clickedDeck", first_or(X("list", S("getObjectValues", C("obj", "lastActionResult"))), C("element", "clearDeck"))),
            var("isPress", AND(X("arg1", eq(C("arg1", "clickedDeck"), C("arg2", "buttonDeck"))),
                               X("arg2", S("contains", C("list", "aliveHolders"), C("element", "clicker"))))),
            var("isClear", AND(X("arg1", eq(C("arg1", "clickedDeck"), C("arg2", "clearDeck"))),
                               X("arg2", eq(C("arg1", "clicker"), C("arg2", "captain"))))),
            var("isTimeUp", lt(C("arg1", "remaining"), P("arg2", 3))),
        ]),
], repeat={"qnt": MAX_IGNORED_CLICKS + 1})

SKIP_NO_PRESS = [NOT(C("arg", "isPress"))]

# ── the button ──────────────────────────────────────────────────────────────
button_pressed = group("Button pressed", [
    act("emptyAction", svc=[
        var("presser", cached("clicker")),
        var("presserName", name_of(C("id", "presser"))),
        var("buttonHolders", S("listsSubtract", C("list1", "buttonHolders"), X("list2", one_list(C("arg1", "presser"))))),
    ]),
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.shot"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "text": "pressText", "image": "buttonImg"},
        computed={"header": fmt("pressHeader", C("arg1", "presserName"))}),
    act("createCardVote",
        preset={"terminationCondition": "get_all_votes", "duration": EJECT_SECONDS, "answersQuantity": 1,
                "allowFewerAnswers": False, "allowSkipping": False, "allowRevoting": True, "oneClick": True,
                "showResultInRealTime": True, "showResultDuration": 3,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "alive", "targets": "alive", "playList.1": "alive",
                 "title": "ejectTitle", "question": "ejectQuestion"},
        svc=[
            # fallback to a real id so name lookups are always safe; "nobody voted" simply fails unanimity
            var("ejectTop", first_or(C("list", "lastActionResult.voteResult"), C("element", "alive.0"))),
            var("ejectVoters", S("getVotersByAnswer", C("voteResult", "lastActionResult"), C("answer", "ejectTop"))),
            var("ejectNeeded", S("listsSubtract", C("list1", "alive"), X("list2", one_list(C("arg1", "ejectTop"))))),
            var("ejectMissing", S("listsSubtract", C("list1", "ejectNeeded"), C("list2", "ejectVoters"))),
            var("ejectUnanimous", AND(X("arg1", gt(X("arg1", length(C("list", "ejectVoters"))), P("arg2", 0))),
                                      X("arg2", eq(X("arg1", length(C("list", "ejectMissing"))), P("arg2", 0))))),
            var("ejectedIsAlien", S("contains", C("list", "aliens"), C("element", "ejectTop"))),
            var("ejectedName", name_of(C("id", "ejectTop"))),
            var("ejectedList", one_list(C("arg1", "ejectTop"))),
        ]),
    # who voted to eject whom, straight into the history
    act("createNotification", preset={"isAnnounceOnly": True}, cached_={"to": "players"},
        computed={"header": fmt("ejectLogFmt", X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "ejectVoters"))))),
                                C("arg2", "ejectedName"))}),
], skip=SKIP_NO_PRESS)

ejected = group("Ejected", [
    act("killPlayers", preset={"sounds.list": ["soundboard.whoosh"], "sounds.waitForSoundEnd": False},
        cached_={"users": "ejectedList", "playList.1": "players"},
        svc=[
            var("alive", S("allLivePlayers")),
            var("aliveAliens", S("intersect", C("list1", "aliens"), C("list2", "alive"))),
            var("allAliensGone", eq(X("arg1", length(C("list", "aliveAliens"))), P("arg2", 0))),
            var("ejectedIsHuman", NOT(C("arg", "ejectedIsAlien"))),
        ]),
    act("showRole", cached_={"from": "ejectedList", "to": "players"}),
    act("createNotification",
        preset={"duration": 8, "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "sounds.list": ifelse(C("condition", "ejectedIsAlien"),
                                  P("thenValue", ["soundboard.success"]), P("elseValue", ["soundboard.failure"])),
            "image": ifelse(C("condition", "ejectedIsAlien"), C("thenValue", "alienImg"), C("elseValue", "humanImg")),
            "header": fmt("ejectedHeader", C("arg1", "ejectedName")),
            "text": ifelse(C("condition", "ejectedIsAlien"),
                           X("thenValue", fmt("ejectedAlienText", C("arg1", "ejectedName"),
                                              X("arg2", ifelse(C("condition", "allAliensGone"),
                                                               C("thenValue", "lastAlienText"),
                                                               C("elseValue", "moreAliensText"))))),
                           X("elseValue", fmt("ejectedHumanText", C("arg1", "ejectedName")))),
        },
        svc=[
            var("gameOver", OR(C("arg1", "ejectedIsHuman"), C("arg2", "allAliensGone"))),
            var("winnerTeam", ifelse(C("condition", "ejectedIsHuman"),
                                     P("thenValue", "aliens"),
                                     X("elseValue", ifelse(C("condition", "allAliensGone"),
                                                           P("thenValue", "humans"), C("elseValue", "winnerTeam"))))),
            var("gameOverReason", ifelse(C("condition", "ejectedIsHuman"),
                                         P("thenValue", "humanEjected"),
                                         X("elseValue", ifelse(C("condition", "allAliensGone"),
                                                               P("thenValue", "allEjected"), C("elseValue", "gameOverReason"))))),
        ]),
], skip=[NOT(C("arg", "isPress")), NOT(C("arg", "ejectUnanimous"))])

no_consensus = group("No consensus", [
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "noConsensusHeader", "image": "clearImg"},
        computed={"text": fmt("noConsensusText",
                              X("arg1", ifelse(X("condition", gt(X("arg1", length(C("list", "ejectVoters"))), P("arg2", 0))),
                                               C("thenValue", "ejectedName"), C("elseValue", "nobodyLabel"))),
                              C("arg2", "presserName"))}),
], skip=[NOT(C("arg", "isPress")), cached("ejectUnanimous")])

after_alarm = group("After the alarm", [
    act("emptyAction", svc=[
        var("aliveHolders", S("intersect", C("list1", "buttonHolders"), C("list2", "alive"))),
    ]),
], skip=SKIP_NO_PRESS)

out_of_buttons = group("Out of buttons", [
    act("emptyAction", svc=[
        var("gameOver", True),
        var("winnerTeam", "aliens"),
        var("gameOverReason", "noButtons"),
    ]),
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "noButtonsHeader", "text": "noButtonsText",
                 "image": "alienImg"}),
], skip=[NOT(C("arg", "isPress")), cached("gameOver"), gt(X("arg1", length(C("list", "aliveHolders"))), P("arg2", 0))])

test_cleanup = group("Test cleanup", [
    act("moveCards", preset={"to": "discard", "type": "deck"}, cached_={"from": "slotDecks"}),
    act("setDeckLabels", cached_={"decks": "slotDecks", "labels": "emptyLabels"}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
])

clock_check = group("Ship clock", [
    act("emptyAction", svc=[
        var("gameOver", True),
        var("winnerTeam", "aliens"),
        var("gameOverReason", "timeUp"),
    ]),
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "clockHeader", "text": "clockText",
                 "image": "alienImg"}),
], skip=[cached("gameOver"), lt(C("arg1", "testsDone"), C("arg2", "totalTests"))])

test_end = group("Test end", [
    act("emptyAction", svc=[var("isActionLoop", NOT(C("arg", "gameOver")))]),
])

test_loop = [
    test_setup,
    choose_test,
    pick_testees,
    build_hack_targets,
    hack_window,
    prepare_test,
    run_test,
    build_results,
    results_card,
    discussion_start,
    discussion,
    button_pressed,
    ejected,
    no_consensus,
    after_alarm,
    out_of_buttons,
    test_cleanup,
    clock_check,
    test_end,
]

# ── game over, rematch vote ─────────────────────────────────────────────────
game_over = group("Game over", [
    act("emptyAction", svc=[
        var("humansWon", eq(C("arg1", "winnerTeam"), P("arg2", "humans"))),
        var("winners", ifelse(C("condition", "humansWon"), C("thenValue", "humans"), C("elseValue", "aliens"))),
        var("reasonText", obj_get("reasonTexts", C("value", "gameOverReason"), P("defaultValue", ""))),
    ]),
    # Sequential reveal (Ankit 2026-10-01): the aliens first, then the crew.
    act("showRole", preset={"sounds.list": ["soundboard.reveal"], "sounds.waitForSoundEnd": False},
        cached_={"from": "aliens", "to": "players", "playList.0": "players"}),
    act("emptyAction", preset={"delay": 2}),
    act("showRole", cached_={"from": "players", "to": "players"}),
    act("createNotification",
        preset={"duration": 10, "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "sounds.list": ifelse(C("condition", "humansWon"),
                                  P("thenValue", ["soundboard.success"]), P("elseValue", ["soundboard.reveal"])),
            "image": ifelse(C("condition", "humansWon"), C("thenValue", "humanImg"), C("elseValue", "alienImg")),
            "header": ifelse(C("condition", "humansWon"), C("thenValue", "humansWinHeader"), C("elseValue", "aliensWinHeader")),
            "text": ifelse(C("condition", "humansWon"),
                           X("thenValue", fmt("humansWinText", C("arg1", "alienNames"))),
                           X("elseValue", fmt("aliensWinText", C("arg1", "reasonText"), C("arg2", "alienNames")))),
        }),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "winners"), P("arg2", 1)])}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "winners", "playList.0": "players"}),
])

# End-of-game host vote — emeralds.json, hoisted the way willpower.json does it.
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

end_game = group("End game", [], check_win=True)

game_loop = [
    tutorial_group,
    setup_board,
    new_game,
    prepare_roles,
    role_cards,
    game_start,
    test_loop,
    game_over,
    play_again_vote,
    reset_scores,
    end_game,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": fmt(
            "winnerHeaderFmt", C("arg1", "winner"),
            X("arg2", ifelse(
                X("condition", eq(X("arg1", length(X("list", S("getPlayersWithMaxScore")))), P("arg2", 1))),
                C("thenValue", "winsWord"), C("elseValue", "shareWinWord"))))}),
    act("endClip"),
]

game = {
    "gameInitOptions": game_init,
    "visualSettings": visual_settings,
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

describe = {
    "name": "Airlock",
    "demo": False,
    "parallel": False,
    "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",
    "banner": IMG["banner"],
    "description": {
        "summary": "Shapeshifting aliens hide in your crew. Spot the slightly-off answers and eject them before the airlock seals.",
        "description_title": "Airlock Overview",
        "# Players": "4-10",
        "players": "4-10",
        "Duration": "15 mins",
    },
    "rules": [
        {"name": "Basic Rules", "icon": "icon.png", "content": [
            {"title": "The crew",
             "text": "Everyone is on a ship. One player (two with 7 or more players) is secretly an alien; the aliens know each other. Humans want to eject every alien. Aliens want to survive, or to get a human ejected. The game is a fixed number of tests: 5 tests with 4-6 players, 6 tests with 7-10. When the last test's discussion ends with an alien still aboard, the aliens win."},
            {"title": "Tests",
             "text": "Each test a new Captain (rotating through the living crew) chooses the kind of test - Draw, Write or Multiple choice - and picks 2 crew members to take it (3 with 6 or more players). The Captain never takes their own test.<br><br>Humans are given one prompt; aliens are secretly given a slightly different one. Draw a cat... or draw a fox. Name a breakfast food... or name a dessert. Multiple choice offers everyone the same four options but asks the aliens a different question. Every answer goes on the board with the testee's name, the crew is told the human prompt, and then everyone talks it over."},
            {"title": "The hack",
             "text": "Once per game, before a test's prompts go out, the aliens may secretly hack one testee: a hacked human receives the alien prompt (and looks guilty), a hacked alien receives the human prompt (and looks innocent). The alien window opens every test so nobody can tell when the hack was spent."},
            {"title": "The button",
             "text": "During the discussion after each test, any player who still has their button may click PUSH THE BUTTON on the board - once per game. The board locks and everyone points at one crew member. If every living player other than the accused points at them, they are ejected and their true identity is revealed. Otherwise nobody is ejected. Either way the presser's button is spent. The Captain clicks ALL CLEAR to end a discussion early."},
        ]},
        {"name": "Win Conditions", "icon": "icon.png", "content": [
            {"title": "Humans",
             "text": "The humans win the moment the last alien is ejected."},
            {"title": "Aliens",
             "text": "The aliens win if a human is ever ejected, if every button has been spent with an alien still aboard, or if the tests run out with an alien still aboard."},
            {"title": "Scoring and rematches",
             "text": "Every member of the winning team scores 1 point. The host then chooses a rematch (new secret aliens, same crew) or ends the game; the players with the most points win overall."},
        ]},
    ],
    "tags": ["social deduction", "drawing game", "creativity"],
}

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {'timers': {'Alien uplink': 20}, 'bots': 'airlock'})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
open(OUT, "a").write("\n")
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import americanize as review_americanize
json.dump(review_americanize(describe), open(OUT_DESCRIBE, "w"), indent=1, ensure_ascii=False)
open(OUT_DESCRIBE, "a").write("\n")
print("wrote", OUT, os.path.getsize(OUT), "bytes;", {k: len(v) for k, v in bank.items()}, "items;",
      len(STRINGS), "strings keys")
print("wrote", OUT_DESCRIBE)
