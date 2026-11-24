#!/usr/bin/env python3
"""Build game_jsons/oxygen.json — Oxygen (Deep Sea Adventure retheme).

Skeleton and standard kit copied from scripts/expired/gen_expired.py (tutorial
mixVote, host snippet, welcome notification, Emeralds play-again vote + postGame
winner, spectator transitions). All player-facing copy lives in
gameInitOptions.strings.Default.

Board model (visual rework, Ankit 2026-10-05; see new_games_2026/status/oxygen.md):
  * central widget [4,8], no labels: cell 1 = oxygen left (an ox_<n> picture card),
    cell 2 = which spacewalk (walk_<n>), then the tether cell_1..cell_30, every cell
    inspectable. 30 samples: tiers laid out 8/8/7/7 (two Tier 3/4 samples sit out).
  * a sample is a face-up card whose face shows only its TIER; its value is a
    card field, revealed (text + value images) only when banked.
  * each diver is a pawn card (their name on their colour, createCard cardText) that
    hops cell to cell: every hop highlights the next cell for half a second, unhighlights
    it, moves the pawn and plays a step sound. The cell a diver stands on keeps a
    highlight in their colour; their camera has the same colour all walk.
  * the turn's choices are HAND cards (Deeper / Turn back / Take it / Leave it / Drop
    one): the player whose turn it is holds all five, only the legal ones are playable,
    and they pass to the next player. The roll is a dice sound + a dice animation on
    the roller's camera (dice_<lo><hi>), no notification.
  * back aboard = bank at once (notification with the value faces) and a safe card
    in your camera's videobox deck.
  * second play-test (2026-10-05): carried samples sit in an OFF-SCREEN deck per player (carry_<id>) - nobody
    needs to see them until they are banked; card animations off; the pawn moves ONCE, after the hop
    highlights; dramatic sound + animation for getting back aboard and for being lost in space; the oxygen /
    spacewalk tiles have their own cream palette.

  python3 scripts/oxygen/gen_oxygen.py
  python3 documentation/validate_game_json.py game_jsons/oxygen.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "oxygen_images.json")))
OUT = os.path.join(REPO, "game_jsons", "oxygen.json")

OXYGEN_MAX = 25
DIVES = 3
CELLS = 30                # a 4x8 grid less the oxygen and spacewalk cells (Ankit 2026-10-05)
LAY_TIERS = [1] * 8 + [2] * 8 + [3] * 7 + [4] * 7    # tier of each cell when the tether is laid out
MAX_ROUNDS = 12           # safety cap: a dive ends after this many turns per player
DIR_SECONDS = 20
TAKE_SECONDS = 15
DROP_SECONDS = 12
LAYOUT_PERCENT = 60       # more width for the board (Ankit 2026-10-05)
IMAGE_ROW_HEIGHT = 140    # transparent image row: room for the hand cards
HOP_SECONDS = 0.5         # each hop: highlight the next cell this long, then step (Ankit 2026-10-05: halved from 1 s)
DICE_DELAY = 2            # dice animation hold: the 1.15 s roll sound, then a beat to read the dice

DISPLAY_DECKS = ["oxy_display", "walk_display"]
CELL_DECKS = [f"cell_{i}" for i in range(1, CELLS + 1)]
ACTION_CARDS = ["btn_dive", "btn_back", "btn_take", "btn_leave", "btn_drop"]
PAWN_COLORS = ["#ff4d4d", "#3b82f6", "#ffe14d", "#a855f7", "#ffffff", "#ff8c1a"]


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
    return S("logicalAND", *[X(f"arg{i + 1}", a) if isinstance(a, dict) and "selector" in a else a
                             for i, a in enumerate(args)])


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def carry_of(player_param):
    """The off-screen deck holding what a player carries (Ankit 2026-10-05: not on their camera)."""
    return S("formatString", P("format", "carry_($1)"), player_param)


def videobox_of(player_param):
    return S("formatString", P("format", "videobox_($1)"), player_param)


def cell_of(idx_param):
    return S("formatString", P("format", "cell_($1)"), idx_param)


def obj_get(obj, key_param, default=0):
    return S("getCachedObjectValue", P("objectName", obj), key_param, P("defaultValue", default))


def obj_set_cached(obj, key_param, value_var):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, C("value", value_var))


def deck_cards(deck_param):
    return S("getDeckCards", deck_param)


def deck_len(deck_param):
    return S("listLength", X("list", deck_cards(deck_param)))


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def one_list(param):
    return S("createList", param)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def lte(a, b):
    return S("lessThanOrEqual", a, b)


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def connected_duration(player_var, secs):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", player_var))),
             P("thenValue", secs), P("elseValue", 1))


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Oxygen!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Oxygen",
    "tut1Text": "You are rival astronauts sharing one station and <b>one oxygen tank (25)</b>. A tether leads out to <b>30 samples</b> in four tiers: the further out, the more they are worth. Over <b>3 spacewalks</b>, bring back the most points.",
    "tut2Header": "Your turn",
    "tut2Text": "On your turn you hold the <b>action cards</b> - play one when asked.<br/>1. <b>Breathe</b>: the shared oxygen drops by the number of samples you carry.<br/>2. <b>Direction</b>: if you carry a sample you may play <b>Turn back</b> - once per walk, and there is no changing your mind.<br/>3. <b>Move</b>: roll two dice (1-3 each), subtract the samples you carry, and move that far along the tether. Occupied spots are jumped over and do not count.",
    "tut3Header": "Samples",
    "tut3Text": "Land on a sample and you may <b>take it</b>: its value stays hidden even from you - only the tier tells you the range. Every sample you carry costs <b>1 oxygen and 1 step</b> per turn. On an empty spot you may <b>drop</b> your lowest-tier sample to lighten up.",
    "tut4Header": "Getting home",
    "tut4Text": "Make it back to the station and your samples are revealed and <b>banked</b> - a <b>safe</b> card lands on your camera. The walk ends when everyone is back or the <b>oxygen hits 0</b>. Still outside? You <b>lose everything</b> you carry - it sinks to the far end of the tether in stacks of 3.",
    "tut5Header": "Winning",
    "tut5Text": "Three spacewalks, most banked points wins. Your <b>name card</b> is your marker on the tether, in your camera colour; the first two squares show the oxygen left and the spacewalk. Greed drains the tank for everyone - time your return!",
    "diveHeader": "Spacewalk ($1) of 3",
    "diveText": "<b>($1)</b> goes first. Oxygen tank full at ($2). ($3) samples on the tether.",
    "dirQuestion": "($1): play Deeper or Turn back. ($2) sample(s), ($3) oxygen left. Turning back is final.",
    "takeQuestion": "($1), take the Tier ($2) sample here? Play Take it or Leave it.",
    "dropQuestion": "($1), drop your lowest-tier sample on this empty spot? Play Drop one or Leave it.",
    "turnBackHeader": "($1) turns back",
    "turnBackText": "Heading for the station with ($1) sample(s). There is no changing course now.",
    "safeHeader": "($1) is back aboard!",
    "safeBankText": "Banks <b>($1) points</b> from ($2) sample(s): ($3)",
    "safeEmptyText": "Safe - but empty-handed.",
    "oxyUrl": IMG["ox_0"].rsplit("/", 1)[0] + "/ox_($1).png",
    "walkUrl": IMG["walk_1"].rsplit("/", 1)[0] + "/walk_($1).png",
    "pawnName": "pawn_($1)",
    "lowOxygenHeader": "Oxygen is gone!",
    "lowOxygenText": "The tank is empty - this is the last turn of the walk. Anyone still outside loses their samples.",
    "tookHeader": "Tier ($1) sample secured",
    "tookText": "Worth <b>($1) points</b> - you only find out when you bank it at the station.($2)<br/>You now carry <b>($3)</b>: each costs 1 oxygen and 1 step every turn.",
    "stackNote": " This is a stack of ($1) samples that moves as one.",
    "noNote": "",
    "dropHeader": "($1) drops a sample",
    "dropText": "A Tier ($1) sample is left at spot ($2).",
    "diveOverAirHeader": "Out of oxygen!",
    "diveOverHomeHeader": "Everyone is back aboard",
    "diveOverLostText": "<b>($1)</b> did not make it back and lose everything they carried.",
    "diveOverSafeText": "All astronauts returned safely.",
    "tierRanges": {"1": "0-3", "2": "4-7", "3": "8-11", "4": "12-15"},
    "clipTitle": "Oxygen",
    "playAgainTitle": "PLAY AGAIN?",
    "wouldYouLikeTo": "Would you like to play another game?",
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
# Light board + black text: the widget textColor also colours the selectCentralWidgetDeck
# prompt, which the engine draws in a grey box (Ankit, 2026-09-27).
    "board": {"url": IMG["board"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:E4EEFA/")},
    "blank": {"url": IMG["blank"]},
    "station": {"url": IMG["station"]},
    "btn_dive": {"url": IMG["btn_dive"]},
    "btn_back": {"url": IMG["btn_back"]},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
}
for t in range(1, 5):
    images[f"t{t}"] = {"url": IMG[f"t{t}"]}

game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 2,
    "maxPlayers": 6,
    "preferredPlayersQnt": [3, 4, 5, 6],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 20,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Rival astronauts sharing one oxygen tank.",
                "color": "#4fd1e0", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Astronaut",
                "description": "Walk the tether, grab samples, and get back before the shared oxygen runs out.",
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
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/oxygen/winner.json",
        # the roll, one per pair of faces (low die first): scripts/oxygen/gen_oxygen_dice.py
        **{f"dice_{a}{b}": f"https://res.cloudinary.com/liars-club/raw/upload/animations/oxygen/dice_{a}{b}.json"
           for a in (1, 2, 3) for b in (1, 2, 3) if a <= b},
        # gen_oxygen_media.py: back aboard (an astronaut planting a flag) / lost in space (adrift)
        "aboard": "https://res.cloudinary.com/liars-club/raw/upload/animations/oxygen/aboard.json",
        "lost": "https://res.cloudinary.com/liars-club/raw/upload/animations/oxygen/lost.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "take": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            "drop": "https://res.cloudinary.com/liars-club/video/upload/audio/bubbles.mp3",
            # CC0 Freesound picks, levelled: scripts/oxygen/upload_oxygen_sounds.py
            "dice": "https://res.cloudinary.com/liars-club/video/upload/audio/oxygen/dice_roll.mp3",
            "step": "https://res.cloudinary.com/liars-club/video/upload/audio/oxygen/step.mp3",
            # CC0: "Success Fanfare Trumpets" (FunWithSound) / "wah wah sad trombone" (gen_oxygen_media.py)
            "aboard": "https://res.cloudinary.com/liars-club/video/upload/audio/oxygen/aboard.mp3",
            "lost": "https://res.cloudinary.com/liars-club/video/upload/audio/oxygen/lost.mp3",
            "bank": "https://res.cloudinary.com/liars-club/video/upload/audio/treasure.mp3",
            "alarm": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "safe": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }
    },
}

visual_settings = {
    "isCardAnimationsOff": True,      # no card flights (Ankit 2026-10-05: finicky and slow)
    # the hand strip matches the board (Ankit 2026-10-05)
    "cardHandBackgroundImage": IMG["board"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:E4EEFA/"),
    "backgroundColor": "#0f2547",
    "textColor": "#e8f1ff",
    "borderColor": "#4fd1e0",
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
    var("dive", 1),
    var("starterIdx", 0),
    var("turnIdx", 0),
    var("turnCount", 0),
    var("playAgain", True),
    var("reset", False),
    var("oxygenMax", OXYGEN_MAX),
    var("oxygen", OXYGEN_MAX),
    var("maxRounds", MAX_ROUNDS),
    var("faces", [1, 1, 2, 2, 3, 3]),
    var("pawnColors", PAWN_COLORS),
    var("widgetDecks", DISPLAY_DECKS + CELL_DECKS),
    var("layTiers", LAY_TIERS),
    var("trackLen", CELLS),
    var("writeIdx", 1),
    var("sunkCount", 0),
    var("sunkStacks", 0),
    var("pos", {}),
    var("dir", {}),
    var("colorOf", {}),
    var("safe", []),
    var("occ", []),
    var("drowned", []),
    var("lastReturned", ""),
    var("lastTurn", False),
    var("goingHome", False),
    var("allSafe", False),
    var("capHit", False),
    var("moveDone", True),
    var("arrived", False),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — validator-approved hoisted form (shark/expired);
# the "Everybody!" comparison stays literal for parity.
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

VIDEOBOX_DECKS = act("createVideoboxDecks", preset={"counter": True, "cardback": "blank"},
                     cached_={"players": "players"})
SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
# second score = samples carried right now, public (Ankit 2026-10-05: you see how many, never their worth)
SHOW_CARRIED = act("showScore", preset={"secondScore": True, "order": "highest", "format": "($1)💎"},
                   cached_={"from": "players", "to": "players"})


def set_carried(players_param, value_param, skip=None):
    """secondScore = the number of samples carried."""
    return act("updateScore", skip=skip, computed={"scores": score_entry(
        ["list", "score", "secondScore"], [players_param, value_param, P("arg3", True)])})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    VIDEOBOX_DECKS,
    act("createDeck", preset={"name": "oxygen_cards", "set": "all", "customName": "supply"}),
]
# the two display cells: one picture card each (oxygen left, which spacewalk)
for d in DISPLAY_DECKS:
    before_loop.append(act("createCustomDeck", preset={"name": d, "public": True}))
# off-board: the action cards between turns, the played card, safe cards, pawns at the station, spent cards
for d in ["actionPile", "played", "safePile", "ship", "pawnBin", "discard",
          "pool", "tier_1", "tier_2", "tier_3", "tier_4", "bank", "sunk"]:
    before_loop.append(act("createCustomDeck", preset={"name": d}))
before_loop += [
    act("moveCards", preset={"type": "deck", "from": "supply", "to": "actionPile", "cardType": "action"}),
    act("moveCards", preset={"type": "deck", "from": "supply", "to": "safePile", "cardType": "safe"}),
    act("moveCards", preset={"type": "deck", "from": "supply", "to": "pool"}),
    SHOW_SCORE,
    SHOW_CARRIED,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
SKIP_NOT_FIRST_DIVE = [gt(C("arg1", "dive"), P("arg2", 1))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
REPEAT_CELLS = {"qnt": CELLS}
IS_SAFE = cached("isSafe")
MOVE_DONE = cached("moveDone")


def tut(header, text, image=None, images=None, duration=16):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images:
        preset["images"] = images
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


def deck_at(pos_param):
    """The deck a diver at this position stands in: the off-board `ship` at the station (0), else the cell."""
    return S("ifElse", X("condition", eq(pos_param, P("arg2", 0))), P("thenValue", "ship"),
             X("elseValue", cell_of(dict(pos_param, name="arg1"))))


def pawn_of(player_param):
    return S("formatString", C("format", "pawnName"), player_param)


def set_display(deck, url_key, value_param, skip=None):
    """Swap the picture card in a display cell: the old one to discard, a new one from the url template."""
    skips = [eq(X("arg1", deck_len(P("deck", deck))), P("arg2", 0))] + (skip or [])
    return [
        act("moveCards", preset={"type": "deck", "from": deck, "to": "discard"}, skip=skips),
        act("createCard", preset={"deck": deck, "ratio": 1, "facedown": False},
            computed={"cardImage": S("formatString", C("format", url_key), value_param)},
            skip=skip or None),
    ]


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 14},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", images=["btn_dive", "btn_back"], duration=20),
    tut("tut3Header", "tut3Text", images=["t1", "t4"]),
    tut("tut4Header", "tut4Text", image="station"),
    tut("tut5Header", "tut5Text", image="winner", duration=12),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

# every cell inspectable (a pawn can share a cell with a sample or a stack); no counter, since the pawn
# would count too
create_cells = group("Create track cells", [
    act("createCustomDeck",
        preset={"public": True, "inspectDeck": True, "emptyImage": IMG["blank"]},
        computed={"name": cell_of(X("arg1", S("inc", C("arg", "repeatIndex"))))}),
], skip=SKIP_AFTER_FIRST_LOOP, repeat=REPEAT_CELLS)

setup_board = group("Setup board", [
    LAYOUT,
    # room under the board for the hand cards (Ankit 2026-10-05)
    act("setImagesRow", preset={"maxHeight": IMAGE_ROW_HEIGHT, "images": ["transparent"]}),
    act("createGenericCardWidget",
        preset={"dimensions": [4, 8], "ratio": "1", "cardback": "blank", "backgroundImage": "board",
                "textColor": "black"},
        cached_={"decks": "widgetDecks"}),
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)

# New game (dive 1): gather every sample back into the pool, split by tier, shuffle, lay out.
gather_cells = group("Gather samples", [
    act("emptyAction", svc=[var("cellName", cell_of(X("arg1", S("inc", C("arg", "repeatIndex")))))]),
    act("moveCards", preset={"type": "deck", "to": "pool"}, cached_={"from": "cellName"},
        skip=eq(X("arg1", deck_len(C("deck", "cellName"))), P("arg2", 0))),
], skip=SKIP_NOT_FIRST_DIVE, repeat=REPEAT_CELLS)

split_tiers = group("Split samples by tier", [
    # the samples that sat out last game, and the banked ones
    act("moveCards", preset={"type": "deck", "from": d, "to": "pool"},
        skip=eq(X("arg1", deck_len(P("deck", d))), P("arg2", 0)))
    for d in ["tier_1", "tier_2", "tier_3", "tier_4", "bank"]
] + [
    act("moveCards", preset={"type": "deck", "from": "pool", "to": f"tier_{t}", "cardType": f"t{t}"})
    for t in range(1, 5)
] + [
    act("shuffleDeck", preset={"deck": f"tier_{t}"}) for t in range(1, 5)
] + [
    act("emptyAction", svc=[var("trackLen", CELLS)]),
], skip=SKIP_NOT_FIRST_DIVE)

# 8/8/7/7: one Tier 3 and one Tier 4 sample stay in their tier deck (a random one, after the shuffle)
lay_out = group("Lay out the tether", [
    act("moveCards", preset={"type": "deck", "qnt": 1},
        computed={
            "from": S("formatString", P("format", "tier_($1)"),
                      X("arg1", S("selectElement", C("list", "layTiers"), C("index", "repeatIndex")))),
            "to": cell_of(X("arg1", S("inc", C("arg", "repeatIndex")))),
        }),
], skip=SKIP_NOT_FIRST_DIVE, repeat=REPEAT_CELLS)

dive_start = group("Spacewalk start", [
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", C("arg1", "starterIdx"), C("arg2", "numPlayers"))),
        var("starter", S("selectElement", C("list", "players"), C("index", "turnIdx"))),
        var("turnCount", 0),
        var("oxygen", cached("oxygenMax")),
        var("lastTurn", False),
        var("safe", []),
        var("lastReturned", ""),
        var("pos", S("createDict", C("keys", "players"),
                     X("values", S("createItemList", C("length", "numPlayers"), P("item", 0))))),
        var("dir", S("createDict", C("keys", "players"),
                     X("values", S("createItemList", C("length", "numPlayers"), P("item", 1))))),
        var("colorOf", S("createDict", C("keys", "players"),
                         X("values", S("sublist", C("list", "pawnColors"), P("start", 0), C("end", "numPlayers"))))),
    ]),
    *set_display("oxy_display", "oxyUrl", C("arg1", "oxygen")),
    *set_display("walk_display", "walkUrl", C("arg1", "dive")),
    act("removeAllHighlights"),
    set_carried(C("arg1", "players"), P("arg2", 0)),
])

# per player: camera colour, and a pawn card (name on colour) waiting aboard the station
colour_divers = group("Colour divers", [
    act("emptyAction", svc=[
        var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
        var("pColor", obj_get("colorOf", C("value", "p"), "#ffffff")),
    ]),
    act("highlightPlayers", cached_={"color": "pColor"}, computed={"listOfPlayers": one_list(C("arg1", "p"))}),
    act("createCustomDeck", preset={"facedown": True}, computed={"name": carry_of(C("arg1", "p"))}),
    act("createCard",
        preset={"deck": "ship", "ratio": 1, "facedown": False, "type": "pawn", "weight": 0,
                "fontHeightPercentage": 20, "textColor": "#0b1d3a"},
        cached_={"background": "pColor"},
        computed={"name": pawn_of(C("arg1", "p")), "cardText": name_of(C("id", "p"))}),
], repeat=REPEAT_PLAYERS)

dive_announce = group("Spacewalk announce", [
    act("createNotification", preset={"duration": 5}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("diveHeader", C("arg1", "dive")),
            "text": fmt("diveText", X("arg1", name_of(C("id", "starter"))), C("arg2", "oxygen"),
                        C("arg3", "trackLen")),
        }),
])

# ── turn loop ───────────────────────────────────────────────────────────────
turn_setup = group("Turn setup", [
    act("emptyAction", svc=[
        var("currentPlayer", S("selectElement", C("list", "players"), C("index", "turnIdx"))),
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("isSafe", S("contains", C("list", "safe"), C("element", "currentPlayer"))),
        var("myVb", videobox_of(C("arg1", "currentPlayer"))),
        var("myCarry", carry_of(C("arg1", "currentPlayer"))),
        var("carried", deck_len(C("deck", "myCarry"))),
        var("myPos", obj_get("pos", C("value", "currentPlayer"), 0)),
        var("myDir", obj_get("dir", C("value", "currentPlayer"), 1)),
        var("myColor", obj_get("colorOf", C("value", "currentPlayer"), "#ffffff")),
        var("myPawn", pawn_of(C("arg1", "currentPlayer"))),
        var("turnCount", S("inc", C("arg", "turnCount"))),
        var("took", False),
        var("dropped", False),
        var("arrived", False),
    ]),
    # the action cards pass to whoever's turn it is (Ankit 2026-10-05)
    act("dealDeck", preset={"deck": "actionPile", "qnt": len(ACTION_CARDS), "sortBy": "rank", "order": "asc"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}, skip=IS_SAFE),
])

breathe = group("Breathe", [
    act("emptyAction", svc=[
        var("oxygen", S("subtract", C("arg1", "oxygen"), C("arg2", "carried"))),
        var("lastTurn", lte(C("arg1", "oxygen"), P("arg2", 0))),
    ]),
    *set_display("oxy_display", "oxyUrl", X("arg1", S("maxValue", X("list", S("createList", C("arg1", "oxygen"),
                                                                                  P("arg2", 0))))),
                 skip=[eq(C("arg1", "carried"), P("arg2", 0))]),
    act("createNotification",
        preset={"duration": 3, "sounds.list": ["soundboard.alarm"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "lowOxygenHeader", "text": "lowOxygenText"},
        skip=NOT(C("arg", "lastTurn"))),
], skip=[IS_SAFE])


def play_action(options, default, question, seconds):
    """The current player plays one of their action cards; only `options` are playable. A timeout plays a
    random card (Lucky Letters' pattern), and anything outside `options` falls back to `default`. The played
    card goes straight back into the hand, so the five stay together for the turn."""
    return [
        act("playCards",
            preset={"minCards": 1, "maxCards": 1, "oneClick": True, "target": "played", "playable": "availableCards",
                    "playableInclude.cards": options,
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"actor": "currentPlayer"},
            computed={
                "playList.0": one_list(C("arg1", "currentPlayer")),
                "notification": question,
                "duration": connected_duration("currentPlayer", seconds),
            },
            post={"handler": "playOneRandomCard", "params": []},
            svc=[
                var("choice", S("getCardField",
                                X("cardId", S("selectElement", C("list", "lastActionResult.cards"), P("index", 0))),
                                P("field", "name"))),
                var("choice", S("ifElse", X("condition", S("contains", P("list", options), C("element", "choice"))),
                                C("thenValue", "choice"), P("elseValue", default))),
            ]),
        act("dealDeck", preset={"deck": "played", "sortBy": "rank", "order": "asc"},
            computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    ]


direction = group("Choose direction", [
    *play_action(["btn_dive", "btn_back"], "btn_back",
                 fmt("dirQuestion", C("arg1", "currentName"), C("arg2", "carried"), C("arg3", "oxygen")),
                 DIR_SECONDS),
    act("emptyAction", svc=[
        var("myDir", S("ifElse", X("condition", eq(C("arg1", "choice"), P("arg2", "btn_back"))),
                       P("thenValue", -1), P("elseValue", 1))),
        var("dir", obj_set_cached("dir", C("fieldName", "currentPlayer"), "myDir")),
    ]),
    act("createNotification", preset={"duration": 3}, cached_={"to": "players"},
        computed={"header": fmt("turnBackHeader", C("arg1", "currentName")),
                  "text": fmt("turnBackText", C("arg1", "carried"))},
        skip=eq(C("arg1", "myDir"), P("arg2", 1))),
], skip=[IS_SAFE, eq(C("arg1", "myDir"), P("arg2", -1)), eq(C("arg1", "carried"), P("arg2", 0)),
         eq(C("arg1", "myPos"), P("arg2", 0))])

# the roll: a dice sound and the matching dice animation on the roller's camera - no notification
roll = group("Roll", [
    act("emptyAction", svc=[
        var("d1", S("randomElement", C("list", "faces"))),
        var("d2", S("randomElement", C("list", "faces"))),
        var("diceAnim", S("formatString", P("format", "dice_($1)($2)"),
                          X("arg1", S("minValue", X("list", S("createList", C("arg1", "d1"), C("arg2", "d2"))))),
                          X("arg2", S("maxValue", X("list", S("createList", C("arg1", "d1"), C("arg2", "d2"))))))),
        var("steps", S("maxValue", X("list", S("createList",
                                                X("arg1", S("subtract",
                                                            X("arg1", S("add", C("arg1", "d1"), C("arg2", "d2"))),
                                                            C("arg2", "carried"))),
                                                P("arg2", 0))))),
        var("occ", S("getObjectValues", C("obj", "pos"))),
        var("oldPos", cached("myPos")),
        var("goingHome", eq(C("arg1", "myDir"), P("arg2", -1))),
        # the hop walk below: where the pawn is, where it will stop, steps still to count
        var("cur", cached("myPos")),
        var("landing", cached("myPos")),
        var("remaining", cached("steps")),
        var("moveDone", eq(C("arg1", "steps"), P("arg2", 0))),
        # every hop is one repetition: the steps plus at most one jump per other diver
        var("hops", S("add", C("arg1", "steps"), X("arg2", S("dec", C("arg", "numPlayers"))))),
        var("startDeck", deck_at(C("arg1", "myPos"))),
    ]),
    act("emptyAction", preset={"sounds.list": ["soundboard.dice"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
    act("animateBox", preset={"delay": DICE_DELAY}, cached_={"animation": "diceAnim"},
        computed={"userIds": one_list(C("arg1", "currentPlayer"))}),
    # the diver lifts off their cell: its colour comes back where they land
    act("removeHighlightDecks", computed={"decks": one_list(C("arg1", "startDeck"))},
        skip=[eq(C("arg1", "myPos"), P("arg2", 0)), MOVE_DONE]),
], skip=[IS_SAFE])

# One repetition = one hop to the next cell, jumped-over (occupied) cells included, so the move reads as a
# walk (Ankit 2026-10-05): highlight the next cell for a second, unhighlight it, step the pawn onto it, with a
# step sound. An occupied cell is not highlighted - that would wipe its diver's colour - but the pawn still
# passes through it. Past the last cell the walk stops (and the pawn goes back to the last free cell after).
move_step = group("Move one hop", [
    act("emptyAction", svc=[
        var("cand", S("add", C("arg1", "cur"), C("arg2", "myDir"))),
        var("offEnd", gt(C("arg1", "cand"), C("arg2", "trackLen"))),
        var("goesHome", lte(C("arg1", "cand"), P("arg2", 0))),
        var("candOcc", AND(S("contains", C("list", "occ"), C("element", "cand")), NOT(C("arg", "goesHome")))),
        var("hopTo", S("maxValue", X("list", S("createList", C("arg1", "cand"), P("arg2", 0))))),
        var("hopDeck", deck_at(C("arg1", "hopTo"))),
        var("showHop", AND(NOT(C("arg", "candOcc")), NOT(C("arg", "goesHome")))),
        var("moveDone", cached("offEnd")),
    ], skip=MOVE_DONE),
    act("emptyAction", preset={"sounds.list": ["soundboard.step"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, skip=MOVE_DONE),
    act("highlightDecks", cached_={"color": "myColor"}, computed={"decks": one_list(C("arg1", "hopDeck"))},
        skip=[MOVE_DONE, NOT(C("arg", "showHop"))]),
    act("emptyAction", preset={"delay": HOP_SECONDS}, skip=MOVE_DONE),
    act("removeHighlightDecks", computed={"decks": one_list(C("arg1", "hopDeck"))},
        skip=[MOVE_DONE, NOT(C("arg", "showHop"))]),
    act("emptyAction", svc=[
        var("cur", cached("hopTo")),
        var("remaining", S("ifElse", C("condition", "candOcc"), C("thenValue", "remaining"),
                           X("elseValue", S("dec", C("arg", "remaining"))))),
        var("landing", S("ifElse", C("condition", "candOcc"), C("thenValue", "landing"), C("elseValue", "hopTo"))),
        var("moveDone", S("logicalOR", X("arg1", eq(C("arg1", "remaining"), P("arg2", 0))), C("arg2", "goesHome"))),
    ], skip=MOVE_DONE),
], skip=[IS_SAFE, eq(C("arg1", "steps"), P("arg2", 0))], repeat={"qnt": cached("hops")})

at_station = cached("atStation")

land = group("Land", [
    # stopped short on an occupied cell at the end of the tether: back to the last free one
    act("moveCards", preset={"type": "deck"},
        computed={"from": deck_at(C("arg1", "oldPos")), "to": deck_at(C("arg1", "landing")),
                  "cardNames": one_list(C("arg1", "myPawn"))},
        skip=eq(C("arg1", "oldPos"), C("arg2", "landing"))),
    act("emptyAction", svc=[
        var("myPos", cached("landing")),
        var("pos", obj_set_cached("pos", C("fieldName", "currentPlayer"), "myPos")),
        var("atStation", eq(C("arg1", "myPos"), P("arg2", 0))),
        var("arrived", AND(C("arg1", "atStation"), C("arg2", "goingHome"))),
        var("safe", S("ifElse", C("condition", "arrived"),
                      X("thenValue", S("append", C("list", "safe"), C("element", "currentPlayer"))),
                      C("elseValue", "safe"))),
        var("lastReturned", S("ifElse", C("condition", "arrived"), C("thenValue", "currentPlayer"),
                              C("elseValue", "lastReturned"))),
        var("hereDeck", cell_of(X("arg1", S("maxValue", X("list", S("createList", C("arg1", "myPos"), P("arg2", 1))))))),
        var("hereCards", deck_cards(C("deck", "hereDeck"))),
        # the samples here = the cell less this diver's pawn
        var("hereNames", S("listsSubtract",
                           X("list1", S("getObjectFieldList", C("list", "hereCards"), P("field", "name"))),
                           X("list2", one_list(C("arg1", "myPawn"))))),
        var("hereCount", S("ifElse", C("condition", "atStation"), P("thenValue", 0),
                           X("elseValue", S("listLength", C("list", "hereNames"))))),
        # a stack can mix tiers: name the highest (the pawn's weight is 0)
        var("hereTier", S("maxValue", X("list", S("append",
                                                  X("list", S("getObjectFieldList", C("list", "hereCards"),
                                                              P("field", "weight"))),
                                                  P("element", 0))))),
        var("hereType", S("formatString", P("format", "t($1)"), C("arg1", "hereTier"))),
    ]),
    act("highlightDecks", cached_={"color": "myColor"}, computed={"decks": one_list(C("arg1", "hereDeck"))},
        skip=at_station),
], skip=[IS_SAFE])

# Back aboard: bank now, reveal the values, and a safe card goes on your camera (Ankit 2026-10-05)
back_aboard = group("Back aboard", [
    act("emptyAction", svc=[
        var("pCards", deck_cards(C("deck", "myCarry"))),
        var("aboardList", one_list(C("arg1", "currentPlayer"))),
        var("pN", S("listLength", C("list", "pCards"))),
        var("pPointsList", S("getObjectFieldList", C("list", "pCards"), P("field", "points"))),
        # padded with a 0 so the sum never runs on an empty list
        var("pPts", S("sumAllElementsList", X("list", S("append", C("list", "pPointsList"), P("element", 0))))),
        var("banks", gt(C("arg1", "pN"), P("arg2", 0))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [X("arg1", one_list(C("arg1", "currentPlayer"))), C("arg2", "pPts")])},
        skip=NOT(C("arg", "banks"))),
    # made it (Ankit 2026-10-05: something dramatic): the fanfare, then the flag on the camera
    act("emptyAction", preset={"sounds.list": ["soundboard.aboard"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
    act("animateBox", preset={"animation": "aboard", "delay": 3}, cached_={"userIds": "aboardList"}),
    act("createNotification",
        preset={"duration": 5},
        cached_={"to": "players"},
        computed={
            "header": fmt("safeHeader", C("arg1", "currentName")),
            "text": fmt("safeBankText", C("arg1", "pPts"), C("arg2", "pN"),
                        X("arg3", S("listToString", C("list", "pPointsList")))),
        },
        skip=NOT(C("arg", "banks"))),
    act("createNotification",
        preset={"duration": 3},
        cached_={"to": "players", "text": "safeEmptyText"},
        computed={"header": fmt("safeHeader", C("arg1", "currentName"))},
        skip=cached("banks")),
    act("moveCards", preset={"type": "deck", "to": "bank"}, cached_={"from": "myCarry"}, skip=NOT(C("arg", "banks"))),
    act("moveCards", preset={"type": "deck", "from": "safePile", "qnt": 1}, cached_={"to": "myVb"},
        svc=[var("carried", 0)]),
    set_carried(X("arg1", one_list(C("arg1", "currentPlayer"))), P("arg2", 0)),
], skip=[NOT(C("arg", "arrived"))])

take_prompt = group("Take?", [
    *play_action(["btn_take", "btn_leave"], "btn_leave",
                 fmt("takeQuestion", C("arg1", "currentName"), C("arg2", "hereTier")), TAKE_SECONDS),
    act("emptyAction", svc=[var("took", eq(C("arg1", "choice"), P("arg2", "btn_take")))]),
], skip=[IS_SAFE, at_station, eq(C("arg1", "hereCount"), P("arg2", 0)), cached("lastTurn")])

take = group("Take", [
    act("moveCards", preset={"type": "deck"}, cached_={"from": "hereDeck", "to": "myCarry", "cardNames": "hereNames"},
        svc=[var("carried", deck_len(C("deck", "myCarry")))]),
    set_carried(X("arg1", one_list(C("arg1", "currentPlayer"))), C("arg2", "carried")),
    act("createNotification",
        preset={"duration": 5, "sounds.list": ["soundboard.take"], "sounds.waitForSoundEnd": False},
        cached_={"image": "hereType", "playList.0": "players"},
        computed={
            "to": one_list(C("arg1", "currentPlayer")),
            "header": fmt("tookHeader", C("arg1", "hereTier")),
            "text": fmt("tookText",
                        X("arg1", obj_get("tierRanges", C("value", "hereTier"), "?")),
                        X("arg2", S("ifElse", X("condition", gt(C("arg1", "hereCount"), P("arg2", 1))),
                                    X("thenValue", fmt("stackNote", C("arg1", "hereCount"))),
                                    C("elseValue", "noNote"))),
                        C("arg3", "carried")),
        }),
], skip=[NOT(C("arg", "took"))])

drop_prompt = group("Drop?", [
    *play_action(["btn_drop", "btn_leave"], "btn_leave", fmt("dropQuestion", C("arg1", "currentName")), DROP_SECONDS),
    act("emptyAction", svc=[var("dropped", eq(C("arg1", "choice"), P("arg2", "btn_drop")))]),
], skip=[IS_SAFE, at_station, gt(C("arg1", "hereCount"), P("arg2", 0)), eq(C("arg1", "carried"), P("arg2", 0)),
         cached("lastTurn")])

drop = group("Drop", [
    act("sortDeck", preset={"sortBy": "points", "order": "asc"}, cached_={"deck": "myCarry"},
        svc=[
            var("dropCard", S("selectElement", X("list", deck_cards(C("deck", "myCarry"))), P("index", 0))),
            var("dropName", S("getObjectField", C("obj", "dropCard"), P("field", "name"))),
            var("dropTier", S("getObjectField", C("obj", "dropCard"), P("field", "weight"))),
        ]),
    act("moveCards", preset={"type": "deck"}, cached_={"from": "myCarry", "to": "hereDeck"},
        computed={"cardNames": one_list(C("arg1", "dropName"))},
        svc=[var("carried", deck_len(C("deck", "myCarry")))]),
    set_carried(X("arg1", one_list(C("arg1", "currentPlayer"))), C("arg2", "carried")),
    act("createNotification",
        preset={"duration": 3, "sounds.list": ["soundboard.drop"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": fmt("dropHeader", C("arg1", "currentName")),
            "text": fmt("dropText", C("arg1", "dropTier"), C("arg2", "myPos")),
        }),
], skip=[NOT(C("arg", "dropped"))])

advance = group("Advance turn", [
    # the action cards leave this hand; the next player is dealt them
    act("recallCards", preset={"deck": "actionPile", "type": "action"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}, skip=IS_SAFE),
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        var("allSafe", eq(X("arg1", S("listLength", C("list", "safe"))), C("arg2", "numPlayers"))),
        var("capHit", S("greaterThanOrEqual", C("arg1", "turnCount"),
                        X("arg2", S("multiply", C("arg1", "maxRounds"), C("arg2", "numPlayers"))))),
        var("isActionLoop", AND(NOT(C("arg", "lastTurn")), NOT(C("arg", "allSafe")), NOT(C("arg", "capHit")))),
    ]),
])

turn_loop = [turn_setup, breathe, direction, roll, move_step, land, back_aboard, take_prompt, take, drop_prompt,
             drop, advance]

# ── end of a spacewalk ──────────────────────────────────────────────────────
no_drowned = eq(X("arg1", S("listLength", C("list", "drowned"))), P("arg2", 0))

dive_over = group("Spacewalk over", [
    act("emptyAction", svc=[
        var("drowned", S("listsSubtract", C("list1", "players"), C("list2", "safe"))),
        var("oxygenOut", S("logicalOR", X("arg1", lte(C("arg1", "oxygen"), P("arg2", 0))), C("arg2", "capHit"))),
        var("writeIdx", 1),
    ]),
    act("removeAllHighlightDecks"),
    set_carried(C("arg1", "players"), P("arg2", 0)),
    act("createNotification",
        preset={"duration": 4},
        cached_={"to": "players"},
        computed={
            "header": S("ifElse", C("condition", "oxygenOut"), C("thenValue", "diveOverAirHeader"),
                        C("elseValue", "diveOverHomeHeader")),
            "text": S("ifElse", X("condition", no_drowned), C("thenValue", "diveOverSafeText"),
                      X("elseValue", fmt("diveOverLostText",
                                         X("arg1", S("listToString",
                                                     X("list", S("getPlayerNamesByIds", C("ids", "drowned")))))))),
        }),
    act("emptyAction", preset={"sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, skip=NOT(X("arg", no_drowned))),
    # lost in space (Ankit 2026-10-05: something dramatic)
    act("emptyAction", preset={"sounds.list": ["soundboard.lost"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, skip=no_drowned),
    act("animateBox", preset={"animation": "lost", "delay": 3}, cached_={"userIds": "drowned"}, skip=no_drowned),
])

# everyone off the board: pawns away, safe cards back, the stranded lose what they carry (the safe banked
# on arrival)
clear_divers = group("Clear the divers", [
    act("emptyAction", svc=[
        var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
        var("pSafe", S("contains", C("list", "safe"), C("element", "p"))),
        var("pVb", videobox_of(C("arg1", "p"))),
        var("pCarry", carry_of(C("arg1", "p"))),
        var("pN", deck_len(C("deck", "pCarry"))),
        var("pDeck", deck_at(X("arg1", obj_get("pos", C("value", "p"), 0)))),
    ]),
    act("moveCards", preset={"type": "deck", "to": "pawnBin"}, cached_={"from": "pDeck"},
        computed={"cardNames": one_list(X("arg1", pawn_of(C("arg1", "p"))))}),
    act("moveCards", preset={"type": "deck", "to": "safePile"}, cached_={"from": "pVb"}, skip=NOT(C("arg", "pSafe"))),
    act("moveCards", preset={"type": "deck", "to": "sunk"}, cached_={"from": "pCarry"},
        skip=[cached("pSafe"), eq(C("arg1", "pN"), P("arg2", 0))]),
], repeat=REPEAT_PLAYERS)

count_sunk = group("Count lost samples", [
    act("emptyAction", svc=[
        var("sunkCount", deck_len(P("deck", "sunk"))),
        var("sunkStacks", S("integerDivide", X("arg1", S("add", C("arg1", "sunkCount"), P("arg2", 2))), P("arg2", 3))),
    ]),
])

compact = group("Close the gaps", [
    act("emptyAction", svc=[
        var("i", S("inc", C("arg", "repeatIndex"))),
        var("cellName", cell_of(C("arg1", "i"))),
        var("cellN", deck_len(C("deck", "cellName"))),
        var("nonEmpty", gt(C("arg1", "cellN"), P("arg2", 0))),
        var("targetName", cell_of(C("arg1", "writeIdx"))),
        var("isSame", eq(C("arg1", "i"), C("arg2", "writeIdx"))),
    ]),
    act("moveCards", preset={"type": "deck"}, cached_={"from": "cellName", "to": "targetName"},
        skip=[NOT(C("arg", "nonEmpty")), cached("isSame")]),
    act("emptyAction", svc=[
        var("writeIdx", S("ifElse", C("condition", "nonEmpty"), X("thenValue", S("inc", C("arg", "writeIdx"))),
                          C("elseValue", "writeIdx"))),
    ]),
], repeat=REPEAT_CELLS)

place_sunk = group("Sink lost samples", [
    act("moveCards", preset={"type": "deck", "from": "sunk", "qnt": 1},
        computed={"to": cell_of(X("arg1", S("add", C("arg1", "writeIdx"),
                                            X("arg2", S("integerDivide", C("arg1", "repeatIndex"), P("arg2", 3))))))}),
], skip=[eq(C("arg1", "sunkCount"), P("arg2", 0))], repeat={"qnt": cached("sunkCount")})

end_dive = group("End spacewalk", [
    act("emptyAction", svc=[
        var("trackLen", S("dec", X("arg", S("add", C("arg1", "writeIdx"), C("arg2", "sunkStacks"))))),
        var("dive", S("inc", C("arg", "dive"))),
        var("currentMinScore", S("getMinCurrentScore")),
        # the first player rotates every spacewalk (Ankit 2026-10-05: it kept being the same person)
        var("starterIdx", S("remainder", X("arg1", S("inc", C("arg", "starterIdx"))), C("arg2", "numPlayers"))),
    ]),
])

# End-of-game host vote — emeralds.json, hoisted the way willpower/expired do it.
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
], skip=[lte(C("arg1", "dive"), P("arg2", DIVES))])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
    # clear it: the vote is skipped in most rounds, so a stale True would wipe the scores every round
    act("emptyAction", svc=[var("reset", False)]),
], skip=[NOT(C("arg", "reset"))])

new_game = group("New game", [
    act("emptyAction", svc=[
        var("dive", 1),
    ]),
], skip=[lte(C("arg1", "dive"), P("arg2", DIVES))])

end_round = group("End round", [act("emptyAction")], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    create_cells,
    setup_board,
    gather_cells,
    split_tiers,
    lay_out,
    dive_start,
    colour_divers,
    dive_announce,
    turn_loop,
    dive_over,
    clear_divers,
    count_sunk,
    compact,
    place_sunk,
    end_dive,
    end_game_vote,
    reset_scores,
    new_game,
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
    SHOW_CARRIED,
    VIDEOBOX_DECKS,
    LAYOUT,
]

player_to_spectator = [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
    VIDEOBOX_DECKS,
    LAYOUT,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("hideAllPlayersHands"),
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
