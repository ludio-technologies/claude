#!/usr/bin/env python3
"""Build game_jsons/switcheroo.json — Switcheroo, a retheme of the
public-domain shedding game Crazy Eights (the family UNO descends from).

104 cards: 4 colours (pink / teal / orange / purple) x 1-9, Skip, Reverse and
Draw Two, two copies each, plus 4 Wild and 4 Wild Draw Four. Hands of 7. On
your turn play a card matching the colour or the number/symbol on top of the
discard pile (Wilds and Wild Draw Fours always fit). Can't play: draw one — if it fits you play it, otherwise
your turn ends. Skip: the next player misses a turn. Reverse: turn order
flips (with 2 players it acts as a Skip). Draw Two / Wild Draw Four: the next
player must stack a card of the same kind or take the whole pending pile and
miss a turn. Wild: the player clicks one of the four colour swatches on the
table. First to empty their hand scores the cards left in everyone else's
hand (numbers face value, Skip/Reverse/Draw Two 20, wilds 50). Last card is
announced automatically (no catch rule). Highest total wins; 500 is the
classic finish line and is only announced — the host decides after every round.

Skeleton: Pickle (My Favourite Things / Braggart lineage — imported deck,
computed playableInclude, standard kit, hoisting, spectator transitions),
Rainbow Blackjack's face-down draw pile, Expired's move-top-card-by-name and
selectCentralWidgetDeck-with-defaultSelect, Piranha's refill-from-discard.

  python3 scripts/switcheroo/gen_switcheroo.py
  python3 documentation/validate_game_json.py game_jsons/switcheroo.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "switcheroo_images.json")))
CARDS = json.load(open(os.path.join(REPO, "game_jsons", "switcheroo_cards.json")))
OUT = os.path.join(REPO, "game_jsons", "switcheroo.json")

MIN_PLAYERS = 2
MAX_PLAYERS = 8
HAND = 7
PLAY_SECONDS = 25         # per card play for a connected player
PICK_SECONDS = 15         # colour pick after a wild
LAYOUT_PERCENT = 45
CLASSIC_END = 500         # the classic game ends when someone reaches this
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
POOL = "pool"             # local customName of the imported switcheroo_cards deck (set all)
SWATCH_POOL = "swatch_pool"
COLOUR_POOL = "colour_pool"   # the "new colour" cards (set colours), off the table until a wild needs one
STOCK = "stock"
DISCARD = "discard"
COLOURS = ["pink", "teal", "orange", "purple"]
SWATCH_DECKS = [f"swatch_{c}" for c in COLOURS]
PADS = ["pad_left", "pad_right"]   # empty spacer decks that centre the two piles above the swatch row
TABLE_DECKS = [STOCK, DISCARD]     # what the widget shows for most of the game
PICK_DECKS = [PADS[0], STOCK, DISCARD, PADS[1]] + SWATCH_DECKS   # 2 x 4, only while a wild's color is picked
ANIM = "https://res.cloudinary.com/liars-club/raw/upload/animations/switcheroo"
SFX = "https://res.cloudinary.com/liars-club/video/upload/audio/switcheroo"
TURN_RED = "red"
NEXT_ORANGE = "orange"   # who plays next in the current direction, so the table can see which way play runs

# Deck geometry derived from the cards JSON (mechanical cache data, not copy).
# The deck holds the Default cards and their Halloween twins (hw_<name>, identical fields, other art).
# The name-keyed lookups below cover BOTH, so they work whichever set the variant loaded: every use
# intersects them with the names actually in a hand / deck, or looks up a name that is really there.
all_play_cards = [c for c in CARDS["cards"] if c["kind"] not in ("swatch", "colourcard")]
play_cards = [c for c in all_play_cards if not c["name"].startswith("hw_")]
COLOUR_CARD_NAMES = [c["name"] for c in CARDS["cards"] if c["kind"] == "colourcard"]
COLOUR_CARDS_BY_COLOUR = {}
for c in CARDS["cards"]:
    if c["kind"] == "colourcard":
        COLOUR_CARDS_BY_COLOUR.setdefault(c["colour"], []).append(c["name"])
CARD_COLOUR = {c["name"]: c["colour"] for c in all_play_cards}
CARD_VALUE = {c["name"]: c["value"] for c in all_play_cards}
CARD_KIND = {c["name"]: c["kind"] for c in all_play_cards}
NAMES_BY_COLOUR = {}
NAMES_BY_VALUE = {}
for c in all_play_cards:
    NAMES_BY_COLOUR.setdefault(c["colour"], []).append(c["name"])
    NAMES_BY_VALUE.setdefault(c["value"], []).append(c["name"])
NAMES_BY_COLOUR.pop("any")
WILD_NAMES = NAMES_BY_VALUE["wild"]
WILD4_NAMES = NAMES_BY_VALUE["wild4"]
SWATCH_COLOUR = {f"swatch_{c}": c for c in COLOURS}
assert len(play_cards) == 104 and len(all_play_cards) == 208 and HAND * MAX_PLAYERS < len(play_cards)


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


def player_at(index_param):
    return S("selectElement", C("list", "players"), index_param)


def connected_duration(player_param, seconds):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), player_param)),
             P("thenValue", seconds), P("elseValue", 1))


def if_else(cond, then_p, else_p):
    return S("ifElse", cond, then_p, else_p)


def hand_names(player_param):
    return S("getObjectFieldList", X("list", S("playerHand", player_param)), P("field", "name"))


def deck_len(deck):
    return S("listLength", X("list", S("getDeckCards", P("deck", deck))))


def kind_is(kind):
    return eq(C("arg1", "playedKind"), P("arg2", kind))


REPEAT_PLAYERS = {"qnt": cached("numPlayers")}


def sound_action(name, to="players", skip=None, wait=False):
    """A sound to everyone, in its plainest form: a preset one-item list and a cached
    playList. Branching is done with skipCondition, never a computed sounds.list.

    wait=True for an unpaired sound the next sound could otherwise land on top of. The client
    plays one sound at a time: a new sound arriving before the last one has started rejects
    its play() and shows the "Sound payload invalid" toast (call chunk 152).

    A sound paired with an animation never waits (it would hold the animation back): it goes
    first with wait=False, then the animateBox, then sound_gap() to keep the next sound off it."""
    return act("emptyAction", preset={"sounds.list": [f"soundboard.{name}"], "sounds.waitForSoundEnd": wait},
               cached_={"playList.0": to}, skip=skip)


# seconds, from ffprobe of the uploaded files (scripts/switcheroo/assets.md)
SOUND_LEN = {"play": 0.8, "swap": 1.0, "skip": 0.6, "reverse": 2.1, "wild": 3.4,
             "draw_two": 2.1, "draw_four": 3.7, "last_card": 3.0, "round_win_party": 5.0}


def anim_wait(*names):
    """animateBox delay for the sound(s) that may play alongside it: the longest, rounded, 1-3 s.
    The engine doesn't hold for the animation itself, and past ~3 s a clip's tail doesn't matter (Ankit 2026-10-03)."""
    return min(3, max(1, round(max(SOUND_LEN[n] for n in names))))


# Keep these ON. Confirmed on production 2026-10-02: with the gaps removed, "Sound payload invalid"
# came straight back (Ankit's test).
SOUND_GAPS = True


def sound_gap(name, skip=None):
    """Hold the game for the length of a sound that played alongside an animation (same skip)."""
    return act("emptyAction", preset={"delay": SOUND_LEN[name]}, skip=skip)


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Switcheroo!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play - Part 1: the deck",
    "tut1Text": "<b>104 cards</b> in four colours - <b>Pink, Teal, Orange and Purple</b> - numbered 1 to 9, plus <b>Skip</b>, <b>Reverse</b> and <b>Draw Two</b> in every colour, and eight <b>Wilds</b>. Everyone gets <b>7 cards</b>. The draw pile and the discard pile sit in the middle of the table.",
    "tut2Header": "How to play - Part 2: your turn",
    "tut2Text": "Play one card that matches the top of the discard pile by <b>colour</b> or by <b>number / symbol</b>. Wilds always fit. Your hand only lights up the cards you may play. <b>Nothing fits? You draw one card</b> - if it fits you play it, otherwise your turn is over.",
    "tut3Header": "How to play - Part 3: the switcheroos",
    "tut3Text": "<b>Skip</b>: the next player misses a turn. <b>Reverse</b>: turn order flips (with two players it works like a Skip). <b>Draw Two</b> and <b>Wild Draw Four</b>: the next player must stack a card of the same kind or <b>take the whole pile and miss a turn</b>. <b>Wild</b>: click one of the four colour swatches to pick the new colour. A Wild Draw Four may only be played when you hold nothing of the current colour.",
    "tut4Header": "How to play - Part 4: going out",
    "tut4Text": "When you are down to <b>one card</b>, a big <b>1</b> pops up on your camera with an alarm so the table knows. The first player to <b>empty their hand</b> wins the round and scores every card left in the other hands: numbers are worth their <b>face value</b>, Skip / Reverse / Draw Two <b>20</b>, wilds <b>50</b>. The classic race is to <b>500</b>; here the host decides after every round whether to keep going.",
    "stockLabel": "Draw pile",
    "discardLabelFmt": "Colour: ($1)",
    "colourNames": {"pink": "Pink", "teal": "Teal", "orange": "Orange", "purple": "Purple"},
    "valueNames": {"1": "1", "2": "2", "3": "3", "4": "4", "5": "5", "6": "6", "7": "7", "8": "8", "9": "9",
                   "skip": "Skip", "reverse": "Reverse", "draw2": "Draw Two", "wild": "Wild", "wild4": "Wild Draw Four"},
    "promptNormal": "($1), play ($2) or a ($3) - wilds always fit.",
    "promptStack": "($1), you can stack a ($2) - play it, or the ($3) cards are yours!",
    "promptDrawn": "($1), the card you drew fits - play it!",
    "pickColourQuestion": "($1), click a swatch to pick the new colour",
    "bustHeader": "($1) reached ($2)+ points!",
    "bustText": "That's where the classic game ends. <b>($1)</b>, your call!",
    "clipTitle": "Switcheroo - Round ($1)",
    "secondScoreFormat": "($1)🃏",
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
    # card art per variant: the deck sets to load, the swatch card that goes on each swatch deck,
    # and the image aliases for the cardback and the tutorial pictures
    "cardSet": "all",
    "swatchSet": "swatches",
    "colourSet": "colours",
    "swatchCardName": {f"swatch_{c}": f"swatch_{c}" for c in COLOURS},
    "cardbackImg": "cardback",
    "tutDrawTwoImg": "drawTwoCard",
    "tutWildImg": "wildCard",
}

# Halloween (2026-10-19): the same game with the hw_ card art (deck sets "Halloween*"); all copy as Default.
HALLOWEEN = dict(STRINGS, **{
    "cardSet": "Halloween",
    "swatchSet": "Halloween swatches",
    "colourSet": "Halloween colors",   # American: review_patterns would rewrite "colours" and miss the deck set
    "swatchCardName": {f"swatch_{c}": f"hw_swatch_{c}" for c in COLOURS},
    "cardbackImg": "hw_cardback",
    "tutDrawTwoImg": "hw_drawTwoCard",
    "tutWildImg": "hw_wildCard",
    # banner + wallpaper (2026-10-19), gen_switcheroo_halloween_images.py hw_banner / hw_wallpaper
    "bannerImg": "hw_banner",
    "wallpaperImg": "hw_wallpaper",
})
assert set(HALLOWEEN) == set(STRINGS)

# ── gameInitOptions ─────────────────────────────────────────────────────────
game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": MIN_PLAYERS,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [3, 4, 5, 6],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 5,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone plays for themselves; first to empty their hand scores.",
                "color": "#17a2a0", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Match the colour or the number, and be the first to empty your hand.",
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
        "wildCard": {"url": IMG["wild"]},
        "drawTwoCard": {"url": IMG["teal_draw2"]},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
        "hw_cardback": {"url": IMG["hw_cardback"]},
        "hw_wildCard": {"url": IMG["hw_wild"]},
        "hw_drawTwoCard": {"url": IMG["hw_teal_draw2"]},
        "hw_banner": {"url": IMG["hw_banner"]},
        "hw_wallpaper": {"url": IMG["hw_wallpaper"]},
    },
    "strings": {"Default": STRINGS, "Halloween": HALLOWEEN},
    "animations": {
        # round win: big multi-burst fireworks (LottieFiles fireworks-qE3wiVxSIg). It replaced the
        # library confetti 2026-10-02 - players asked for a more over-the-top celebration
        "winner": f"{ANIM}/winner_fireworks.json",
        # one per special card, from LottieFiles free animations (dotLottie -> JSON, scripts/switcheroo/assets.md)
        **{a: f"{ANIM}/{a}.json" for a in ["skip", "reverse", "draw_two", "draw_four", "last_card", "wild"]},
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "play": "https://res.cloudinary.com/liars-club/video/upload/audio/pop_0.mp3",
            "draw": "https://res.cloudinary.com/liars-club/video/upload/audio/pop_1.mp3",
            "swap": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            # one per special card, from Freesound (scripts/switcheroo/assets.md)
            **{a: f"{SFX}/{a}.mp3" for a in ["skip", "reverse", "draw_two", "draw_four", "last_card", "wild", "round_win_party"]},
        }
    },
}

visual_settings = {
    "backgroundColor": "#f4f1fa",
    "textColor": "#2b2b36",
    "borderColor": "#784cbe",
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
    var("starter", S("selectElement", C("list", "players"), P("index", 0))),
    var("roundIndex", 0),
    var("playAgain", True),
    var("reset", False),
    var("currentMinScore", 0),
    # deck geometry for the legality filter and card lookups (mechanical data, not copy)
    var("cardColour", CARD_COLOUR),
    var("cardValue", CARD_VALUE),
    var("cardKind", CARD_KIND),
    var("namesByColour", NAMES_BY_COLOUR),
    var("namesByValue", NAMES_BY_VALUE),
    var("wildNames", WILD_NAMES),
    var("wild4Names", WILD4_NAMES),
    var("swatchColour", SWATCH_COLOUR),
    var("swatchDecks", SWATCH_DECKS),
    var("colourCardNames", COLOUR_CARD_NAMES),
    var("colourCardsByColour", COLOUR_CARDS_BY_COLOUR),
    var("tableDecks", TABLE_DECKS),
    var("pickDecks", PICK_DECKS),
    var("classicEnd", CLASSIC_END),
    # turn state
    var("currentIdx", 0),
    var("direction", 1),
    var("steps", 1),
    var("pendingDraw", 0),
    var("stackValue", "draw2"),
    var("turnDone", False),
    var("roundOver", False),
    var("needColour", False),
    var("currentColour", "pink"),
    var("currentValue", "1"),
    var("topName", "none"),
    var("roundWinner", "BLANK"),
    var("playedKind", "number"),
    var("refilling", False),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))},
)

# Tutorial createMixVote — enigma/emeralds reference in the validator-approved hoisted
# form (as shipped by Expired/Ballpark/My Favourite Things/Pickle); "Everybody!" stays literal.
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

SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
SHOW_SECOND = act("showScore", preset={"secondScore": True, "order": "lowest"},
                  cached_={"from": "players", "to": "players", "format": "secondScoreFormat"})
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createDeck", preset={"name": CARDS["name"], "customName": POOL}, cached_={"set": "cardSet"}),
    act("createDeck", preset={"name": CARDS["name"], "customName": SWATCH_POOL}, cached_={"set": "swatchSet"}),
    act("createDeck", preset={"name": CARDS["name"], "customName": COLOUR_POOL}, cached_={"set": "colourSet"}),
    act("createCustomDeck", preset={"name": STOCK, "public": True, "facedown": True, "counter": True},
        cached_={"label": "stockLabel", "cardback": "cardbackImg"}),
    act("createCustomDeck", preset={"name": DISCARD, "public": True, "counter": False}),
] + [
    act("createCustomDeck", preset={"name": d, "public": True, "counter": False}) for d in SWATCH_DECKS
] + [
    act("createCustomDeck", preset={"name": d, "public": True, "counter": False, "emptyImage": "transparent"}) for d in PADS
] + [
    act("moveCards", preset={"type": "deck", "from": POOL, "to": STOCK}),
] + [
    act("moveCards", preset={"type": "deck", "from": SWATCH_POOL, "to": d, "qnt": 1},
        computed={"cardNames": one_list(X("arg1", obj_get("swatchCardName", P("value", d), P("defaultValue", d))))})
    for d in SWATCH_DECKS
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
        preset["image"] = image
    return act("createNotification", preset=preset, cached_=cached_)


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 15},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    act("createNotification", preset={"duration": 15},
        cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text", "image": "tutDrawTwoImg"}),
    act("createNotification", preset={"duration": 15},
        cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text", "image": "tutWildImg"}),
    tut("tut4Header", "tut4Text", image="winner"),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

WIDGET = act("createGenericCardWidget",
             preset={"ratio": "0.77", "dimensions": [1, len(TABLE_DECKS)], "backgroundImage": WOOD},
             cached_={"decks": "tableDecks", "cardback": "cardbackImg"})
# Re-created over the normal widget while a wild's color is picked: the two piles
# centered on the top row, the four swatches on a row of their own.
PICK_WIDGET = act("createGenericCardWidget",
                  preset={"ratio": "0.77", "dimensions": [2, 4], "backgroundImage": WOOD},
                  cached_={"decks": "pickDecks", "cardback": "cardbackImg"})

round_setup = group("Round setup", [
    act("emptyAction", svc=[
        var("roundNumber", S("inc", C("arg", "roundIndex"))),
        var("currentIdx", S("indexOf", C("list", "players"), C("element", "starter"))),
        var("direction", 1),
        var("steps", 1),
        var("pendingDraw", 0),
        var("stackValue", "draw2"),
        var("turnDone", False),
        var("roundOver", False),
        var("needColour", False),
        var("roundWinner", "BLANK"),
        var("roundPoints", 0),
    ]),
    act("shuffleDeck", preset={"deck": STOCK}),
    act("dealDeck", preset={"deck": STOCK, "qnt": HAND, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", HAND), P("arg3", True)])}),
    act("startClip", computed={"title": fmt("clipTitle", C("arg1", "roundNumber"))}),
    WIDGET,
])

# Flip the starting card: move the top of the stock to the discard and keep
# flipping until a NUMBER card is on top (action/wild starts are simply buried).
flip_start = [group("Flip start card", [
    act("emptyAction", svc=[
        var("topName", S("getObjectField",
                         X("obj", S("selectElement", X("list", S("getDeckCards", P("deck", STOCK))), P("index", 0))),
                         P("field", "name"))),
    ]),
    act("moveCards", preset={"type": "deck", "from": STOCK, "to": DISCARD, "qnt": 1},
        computed={"cardNames": one_list(C("arg1", "topName"))}),
    act("emptyAction", svc=[
        var("currentColour", obj_get("cardColour", C("value", "topName"), P("defaultValue", "pink"))),
        var("currentValue", obj_get("cardValue", C("value", "topName"), P("defaultValue", "1"))),
        var("startKind", obj_get("cardKind", C("value", "topName"), P("defaultValue", "number"))),
        var("isActionLoop", NOT(X("arg", eq(C("arg1", "startKind"), P("arg2", "number"))))),
    ]),
])]

COLOUR_LABEL = obj_get("colourNames", C("value", "currentColour"), C("defaultValue", "currentColour"))
VALUE_LABEL = obj_get("valueNames", C("value", "currentValue"), C("defaultValue", "currentValue"))
DISCARD_LABEL = act("setDeckLabel", preset={"deck": DISCARD},
                    computed={"label": fmt("discardLabelFmt", X("arg1", COLOUR_LABEL))})

# No round-start notification: the red border shows who starts, the discard pile the card to match.
round_start = group("Round start", [
    DISCARD_LABEL,
])

# ── turn loop ───────────────────────────────────────────────────────────────
# Legality: a card fits if its colour is the current colour, its value (number
# or symbol) is the value on top, or it is a Wild / Wild Draw Four (both always
# fit - players asked for that over the official "no current colour" rule for
# the Draw Four). While a Draw Two / Wild Draw
# Four is pending, ONLY a card of that same kind may be played (stacking).
# Computed as an explicit list of hand card NAMES so playableInclude.cards
# never names a card the player does not hold.
# Borders: red on the player whose turn it is, orange on the player one step on in
# the current direction. removeAllHighlights in "Next turn" clears both each turn;
# "Show new direction" redraws them as soon as a Reverse flips play.
NEXT_UP_SVC = var("nextUpPlayer", player_at(X("index", S("remainder",
                                                         X("arg1", S("add", C("arg1", "currentIdx"), C("arg2", "direction"), C("arg3", "numPlayers"))),
                                                         C("arg2", "numPlayers")))))
TURN_BORDERS = [
    act("highlightPlayers", preset={"color": TURN_RED}, computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
    act("highlightPlayers", preset={"color": NEXT_ORANGE}, computed={"listOfPlayers": one_list(C("arg1", "nextUpPlayer"))}),
]

turn_start = group("Turn start", [
    act("emptyAction", svc=[
        var("currentPlayer", player_at(C("index", "currentIdx"))),
        var("currentList", one_list(C("arg1", "currentPlayer"))),   # actors / playList, always cached
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("turnDone", False),
        var("steps", 1),
        var("needColour", False),
        var("flips", False),
        var("playedKind", "number"),
        var("handNames", hand_names(C("playerId", "currentPlayer"))),
        var("colourHand", S("intersect", C("list1", "handNames"),
                            X("list2", obj_get("namesByColour", C("value", "currentColour"), P("defaultValue", []))))),
        var("valueHand", S("intersect", C("list1", "handNames"),
                           X("list2", obj_get("namesByValue", C("value", "currentValue"), P("defaultValue", []))))),
        var("wildHand", S("intersect", C("list1", "handNames"), C("list2", "wildNames"))),
        var("wild4Hand", S("intersect", C("list1", "handNames"), C("list2", "wild4Names"))),
        var("legalNormal", S("unique", X("list", S("concat", C("list1", "colourHand"), C("list2", "valueHand"),
                                                    C("list3", "wildHand"), C("list4", "wild4Hand"))))),
        var("stackHand", S("intersect", C("list1", "handNames"),
                           X("list2", obj_get("namesByValue", C("value", "stackValue"), P("defaultValue", []))))),
        var("isStacking", gt(C("arg1", "pendingDraw"), P("arg2", 0))),
        var("playableNames", if_else(C("condition", "isStacking"), C("thenValue", "stackHand"), C("elseValue", "legalNormal"))),
        var("canPlay", gt(X("arg1", S("listLength", C("list", "playableNames"))), P("arg2", 0))),
        var("colourLabel", COLOUR_LABEL),
        var("valueLabel", VALUE_LABEL),
        var("stackLabel", obj_get("valueNames", C("value", "stackValue"), C("defaultValue", "stackValue"))),
        var("playPrompt", if_else(C("condition", "isStacking"),
                                  X("thenValue", fmt("promptStack", C("arg1", "currentName"), C("arg2", "stackLabel"), C("arg3", "pendingDraw"))),
                                  X("elseValue", fmt("promptNormal", C("arg1", "currentName"), C("arg2", "colourLabel"), C("arg3", "valueLabel"))))),
        NEXT_UP_SVC,
    ]),
] + TURN_BORDERS)


def deck_names(deck):
    return S("getObjectFieldList", X("list", S("getDeckCards", P("deck", deck))), P("field", "name"))


def return_colour_cards(deck, skip=None):
    """Send every "new colour" card in `deck` back to the colour pool (they are not playing cards)."""
    skip = list(skip or [])
    return [
        act("emptyAction", skip=skip or None, svc=[
            var("strayColourCards", S("intersect", X("list1", deck_names(deck)), C("list2", "colourCardNames"))),
            var("hasStrayColourCards", gt(X("arg1", S("listLength", C("list", "strayColourCards"))), P("arg2", 0))),
        ]),
        # an empty cardNames would move the whole deck, so skip unless there is something to send back
        act("moveCards", preset={"type": "deck", "from": deck, "to": COLOUR_POOL},
            cached_={"cardNames": "strayColourCards"}, skip=skip + [NOT(C("arg", "hasStrayColourCards"))]),
    ]


def refill_actions(need_param):
    """Refill the stock from the discard pile (keeping the top card) when the
    stock holds fewer cards than the draw about to happen."""
    need_refill = S("lessThan", X("arg1", deck_len(STOCK)), need_param)
    skip = [NOT(X("arg", need_refill))]
    return [
        act("emptyAction", skip=skip, svc=[var("refilling", True)]),
        act("moveCards", preset={"type": "deck", "from": DISCARD, "to": STOCK}, skip=[NOT(C("arg", "refilling"))]),
        act("moveCards", preset={"type": "deck", "from": STOCK, "to": DISCARD, "qnt": 1},
            computed={"cardNames": one_list(C("arg1", "topName"))}, skip=[NOT(C("arg", "refilling"))]),
        # the top card stays (it may be a colour card); any other colour cards leave the stock
    ] + return_colour_cards(STOCK, skip=[NOT(C("arg", "refilling"))]) + [
        act("shuffleDeck", preset={"deck": STOCK}, skip=[NOT(C("arg", "refilling"))]),
        act("emptyAction", svc=[var("refilling", False)]),
    ]


NOT_CAN_PLAY = NOT(C("arg", "canPlay"))

# A pending Draw Two / Draw Four with nothing to stack: take the pile, miss the turn.
penalty = group("Take the penalty", refill_actions(C("arg2", "pendingDraw")) + [
    act("emptyAction", svc=[
        var("drawQnt", S("minValue", X("list", S("createList", C("arg1", "pendingDraw"), X("arg2", deck_len(STOCK)))))),
    ]),
    act("dealDeck", preset={"deck": STOCK, "sortBy": "weight", "order": "asc"},
        cached_={"qnt": "drawQnt"}, computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    # the victim's camera shows the pile they had to take (their 🃏 count jumps too)
    act("emptyAction", svc=[
        var("isFour", eq(C("arg1", "stackValue"), P("arg2", "wild4"))),
        var("penaltyAnim", if_else(C("condition", "isFour"), P("thenValue", "draw_four"), P("elseValue", "draw_two"))),
    ]),
] + [
    # one plain preset sound per case, gated by skipCondition (no computed sounds.list).
    # Sound first, then the animation, whose delay keeps the next turn's reminder off the sound
    sound_action(SFX_NAME, skip=[NOT(X("arg", eq(C("arg1", "penaltyAnim"), P("arg2", SFX_NAME))))])
    for SFX_NAME in ["draw_two", "draw_four"]
] + [
    act("animateBox", preset={"delay": anim_wait("draw_two", "draw_four")}, cached_={"animation": "penaltyAnim"},
        computed={"userIds": one_list(C("arg1", "currentPlayer"))}),
] + [
    act("emptyAction", svc=[var("pendingDraw", 0), var("turnDone", True)]),
], skip=[NOT(C("arg", "isStacking")), cached("canPlay")])

# Nothing fits: draw one. If it fits, it becomes the only playable card.
draw_one = group("Draw a card", refill_actions(P("arg2", 1)) + [
    act("dealDeck", preset={"deck": STOCK, "qnt": 1, "sortBy": "weight", "order": "asc"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}),
    # after the deal so it lands with the card; waits so the play reminder can't cut it off
    sound_action("draw", wait=True),
    act("emptyAction", svc=[
        var("afterNames", hand_names(C("playerId", "currentPlayer"))),
        var("drawnList", S("listsSubtract", C("list1", "afterNames"), C("list2", "handNames"))),
        var("drawnName", S("selectElement", X("list", S("append", C("list", "drawnList"), P("element", "none"))), P("index", 0))),
        var("drawnColour", obj_get("cardColour", C("value", "drawnName"), P("defaultValue", "none"))),
        var("drawnValue", obj_get("cardValue", C("value", "drawnName"), P("defaultValue", "none"))),
        var("drawnKind", obj_get("cardKind", C("value", "drawnName"), P("defaultValue", "none"))),
        var("drawnFits", OR(eq(C("arg1", "drawnColour"), C("arg2", "currentColour")),
                            eq(C("arg1", "drawnValue"), C("arg2", "currentValue")),
                            eq(C("arg1", "drawnKind"), P("arg2", "wild")),
                            eq(C("arg1", "drawnKind"), P("arg2", "wild4")))),
        var("playableNames", if_else(C("condition", "drawnFits"), C("thenValue", "drawnList"), P("elseValue", []))),
        var("turnDone", NOT(C("arg", "drawnFits"))),
        var("playPrompt", fmt("promptDrawn", C("arg1", "currentName"))),
    ]),
    # a drawn card that doesn't fit just lands in the hand - no notification
], skip=[cached("isStacking"), cached("canPlay")])

play = group("Play a card", [
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "target": DISCARD,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "notification": "playPrompt", "playableInclude.cards": "playableNames",
                 "playList.0": "currentList"},
        computed={
            "duration": connected_duration(C("element", "currentPlayer"), PLAY_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("lastCardPlayed", S("selectElement",
                                    X("list", obj_get("lastActionResult", P("value", "cards"), P("defaultValue", []))),
                                    P("index", 0))),
            var("playedName", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "name"))),
        ]),
    act("emptyAction", svc=[
        var("playedColour", obj_get("cardColour", C("value", "playedName"), C("defaultValue", "currentColour"))),
        var("playedValue", obj_get("cardValue", C("value", "playedName"), C("defaultValue", "currentValue"))),
        var("playedKind", obj_get("cardKind", C("value", "playedName"), P("defaultValue", "number"))),
        var("isDraw2", kind_is("draw2")),
        var("isWild4", kind_is("wild4")),
        var("isReverse", kind_is("reverse")),
        var("isSkip", kind_is("skip")),
        var("isWild", OR(kind_is("wild"), C("arg2", "isWild4"))),
        var("topName", cached("playedName")),
        var("currentValue", cached("playedValue")),
        var("needColour", cached("isWild")),
        var("currentColour", if_else(C("condition", "isWild"), C("thenValue", "currentColour"), C("elseValue", "playedColour"))),
        var("pendingDraw", S("add", C("arg1", "pendingDraw"),
                             X("arg2", if_else(C("condition", "isDraw2"), P("thenValue", 2),
                                               X("elseValue", if_else(C("condition", "isWild4"), P("thenValue", 4), P("elseValue", 0))))))),
        var("stackValue", if_else(C("condition", "isDraw2"), P("thenValue", "draw2"),
                                  X("elseValue", if_else(C("condition", "isWild4"), P("thenValue", "wild4"), C("elseValue", "stackValue"))))),
        var("twoPlayers", eq(C("arg1", "numPlayers"), P("arg2", 2))),
        var("flips", AND(C("arg1", "isReverse"), NOT(C("arg", "twoPlayers")))),
        var("direction", if_else(C("condition", "flips"), X("thenValue", S("negate", C("arg", "direction"))), C("elseValue", "direction"))),
        var("skipsNext", OR(C("arg1", "isSkip"), AND(C("arg1", "isReverse"), C("arg2", "twoPlayers")))),
        var("steps", if_else(C("condition", "skipsNext"), P("thenValue", 2), P("elseValue", 1))),
        var("handCount", S("listLength", X("list", S("playerHand", C("playerId", "currentPlayer"))))),
        var("roundOver", eq(C("arg1", "handCount"), P("arg2", 0))),
        var("lastCard", eq(C("arg1", "handCount"), P("arg2", 1))),
        var("roundWinner", if_else(C("condition", "roundOver"), C("thenValue", "currentPlayer"), C("elseValue", "roundWinner"))),
        # who a Skip lands on: the next player in the (already updated) direction
        var("skippedPlayer", player_at(X("index", S("remainder",
                                                   X("arg1", S("add", C("arg1", "currentIdx"), C("arg2", "direction"), C("arg3", "numPlayers"))),
                                                   C("arg2", "numPlayers"))))),
        # the special card's animation (a card that empties the hand has no effect)
        var("effectAnim", if_else(C("condition", "roundOver"), P("thenValue", "none"),
                                  X("elseValue", if_else(C("condition", "skipsNext"), P("thenValue", "skip"),
                                                         X("elseValue", if_else(C("condition", "flips"), P("thenValue", "reverse"),
                                                                                X("elseValue", if_else(C("condition", "isWild"), P("thenValue", "wild"),
                                                                                                       P("elseValue", "none"))))))))),
        var("hasEffect", NOT(X("arg", eq(C("arg1", "effectAnim"), P("arg2", "none"))))),
        var("effectTarget", if_else(C("condition", "skipsNext"), C("thenValue", "skippedPlayer"), C("elseValue", "currentPlayer"))),
        # which one of AFTER_SOUNDS plays: the effect's own sound, else pop (number) / swap (Draw Two etc.)
        var("afterSound", if_else(C("condition", "hasEffect"), C("thenValue", "effectAnim"),
                                  X("elseValue", if_else(X("condition", kind_is("number")),
                                                         P("thenValue", "play"), P("elseValue", "swap"))))),
    ]),
], skip=[cached("turnDone")])

DEFAULT_SWATCH = S("formatString", P("format", "swatch_($1)"), C("arg1", "currentColour"))

pick_colour = group("Pick a colour", [
    PICK_WIDGET,
    # the sound sits on its own emptyAction, not on the select that follows the widget re-create
    # (suspected source of the occasional "sound payload invalid", Ankit 2026-09-30)
    sound_action("swap", to="currentList"),
    act("selectCentralWidgetDeck",
        cached_={"decks": "swatchDecks", "actors": "currentList"},
        computed={
            "question": fmt("pickColourQuestion", C("arg1", "currentName")),
            "defaultSelect": DEFAULT_SWATCH,
            "duration": connected_duration(C("element", "currentPlayer"), PICK_SECONDS),
        },
        svc=[
            var("clickedDeck", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                 C("value", "currentPlayer"), X("defaultValue", DEFAULT_SWATCH))),
            var("currentColour", obj_get("swatchColour", C("value", "clickedDeck"), C("defaultValue", "currentColour"))),
        ]),
    WIDGET,
    # Players kept missing the colour named under the pile, so a "new colour" card of the
    # chosen colour goes on top of the discard pile (2026-10-12, art from a player)
    act("emptyAction", svc=[
        var("colourCardName", S("selectElement", X("list", S("append",
            X("list", S("intersect", X("list1", deck_names(COLOUR_POOL)),
                        X("list2", obj_get("colourCardsByColour", C("value", "currentColour"), P("defaultValue", []))))),
            P("element", "none"))), P("index", 0))),
        var("hasColourCard", NOT(X("arg", eq(C("arg1", "colourCardName"), P("arg2", "none"))))),
    ]),
    act("moveCards", preset={"type": "deck", "from": COLOUR_POOL, "to": DISCARD, "qnt": 1},
        computed={"cardNames": one_list(C("arg1", "colourCardName"))}, skip=[NOT(C("arg", "hasColourCard"))]),
    # a refill keeps the top card on the pile, so it must keep the colour card
    act("emptyAction", svc=[var("topName", cached("colourCardName"))], skip=[NOT(C("arg", "hasColourCard"))]),
], skip=[NOT(C("arg", "needColour")), cached("roundOver")])


# No notifications here: each special card gets a sound + an animation on the
# camera it affects (Skip -> the skipped player; Reverse / Wild -> whoever played it),
# and a player down to one card gets the alarm.
AFTER_SOUNDS = ["play", "swap", "skip", "reverse", "wild"]
EFFECT_SOUNDS = ["skip", "reverse", "wild"]   # the ones that come with the effect animation
after_play = group("After play", [
    DISCARD_LABEL,
    # each sound goes out just before its animation (no wait, so they play together), then a gap
    # the length of the sound: the last-card alarm, the round-win sound or the next turn's reminder
    # follow within milliseconds and would otherwise cut it off ("Sound payload invalid")
] + [
    sound_action(name, skip=[NOT(X("arg", eq(C("arg1", "afterSound"), P("arg2", name))))])
    for name in AFTER_SOUNDS
] + [
    # skip / reverse / wild play WITH the animation: its delay covers them. play / swap play when there is no
    # animation (number card / no-effect card), so they keep their own gap.
    act("animateBox", preset={"delay": anim_wait(*EFFECT_SOUNDS)}, cached_={"animation": "effectAnim"},
        computed={"userIds": one_list(C("arg1", "effectTarget"))}, skip=[NOT(C("arg", "hasEffect"))]),
] + [
    sound_gap(name, skip=[NOT(X("arg", eq(C("arg1", "afterSound"), P("arg2", name))))])
    for name in AFTER_SOUNDS if SOUND_GAPS and name not in EFFECT_SOUNDS
] + [
    sound_action("last_card", skip=[NOT(C("arg", "lastCard"))]),
    act("animateBox", preset={"animation": "last_card", "delay": anim_wait("last_card")},
        computed={"userIds": one_list(C("arg1", "currentPlayer"))}, skip=[NOT(C("arg", "lastCard"))]),
], skip=[cached("turnDone")])

next_turn = group("Next turn", [
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(C("arg1", "currentPlayer"))),
         X("arg2", S("listLength", X("list", S("playerHand", C("playerId", "currentPlayer"))))),
         P("arg3", True)])}),
    act("removeAllHighlights"),
    act("emptyAction", svc=[
        var("currentIdx", S("remainder",
                            X("arg1", S("add", C("arg1", "currentIdx"),
                                        X("arg2", S("multiply", C("arg1", "steps"), C("arg2", "direction"))),
                                        X("arg3", S("multiply", P("arg1", 2), C("arg2", "numPlayers"))))),
                            C("arg2", "numPlayers"))),
        var("isActionLoop", NOT(C("arg", "roundOver"))),
    ]),
])

show_direction = group("Show new direction", [
    act("removeAllHighlights"),
    act("emptyAction", svc=[NEXT_UP_SVC]),
] + TURN_BORDERS, skip=[NOT(C("arg", "flips")), cached("turnDone"), cached("roundOver")])

turn_loop = [turn_start, penalty, draw_one, play, show_direction, pick_colour, after_play, next_turn]

# ── round scoring ───────────────────────────────────────────────────────────
count_hands = group("Count the other hands", [
    act("emptyAction", svc=[
        var("countPlayer", player_at(C("index", "repeatIndex"))),
        var("countHand", S("playerHand", C("playerId", "countPlayer"))),
        var("countPoints", S("sumAllElementsList",
                             X("list", S("append", X("list", S("getObjectFieldList", C("list", "countHand"), P("field", "points"))),
                                         P("element", 0))))),
        var("roundPoints", S("add", C("arg1", "roundPoints"), C("arg2", "countPoints"))),
    ]),
], repeat=REPEAT_PLAYERS)

bust_names = S("listToString", X("list", S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore")))))

score_round = group("Score the round", [
    act("updateScore", computed={"scores": score_entry(["list", "delta"],
                                                       [X("arg1", one_list(C("arg1", "roundWinner"))), C("arg2", "roundPoints")])}),
    act("emptyAction", svc=[
        var("classicOver", gte(X("arg1", S("getMaxCurrentScore")), C("arg2", "classicEnd"))),
    ]),
    # the winner fireworks + air horn are the whole announcement; the score column shows the points.
    # The sound (air horn over a cheering crowd) goes right before the animation so both start together
    sound_action("round_win_party"),
    # the delay is a beat to enjoy it before the cards are recalled
    act("animateBox", preset={"animation": "winner", "delay": anim_wait("round_win_party")},
        computed={"userIds": one_list(C("arg1", "roundWinner"))}),
    # the one thing not on screen: someone passing the classic 500 finish line
    act("createNotification", preset={"duration": 6}, cached_={"to": "players"},
        computed={"header": fmt("bustHeader", X("arg1", bust_names), C("arg2", "classicEnd")),
                  "text": fmt("bustText", X("arg1", S("getPlayerNameById", C("id", "host.0"))))},
        skip=[NOT(C("arg", "classicOver"))]),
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
    act("recallCards", preset={"deck": STOCK}, cached_={"targets": "players"}),
    # colour cards go back to their own pile so they are never shuffled into the stock and dealt
] + return_colour_cards(DISCARD) + [
    act("moveCards", preset={"type": "deck", "from": DISCARD, "to": STOCK}),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
    act("endClip"),
    act("emptyAction", svc=[
        var("roundIndex", S("inc", C("arg", "roundIndex"))),
        # the deal rotates: the next player after this round's starter starts the next round
        var("starter", S("nextPlayer", C("playersList", "players"), C("playerId", "starter"))),
        var("currentMinScore", S("getMinCurrentScore")),
    ]),
], check_win=True)

change_players = group("Change players", [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
        var("starter", if_else(X("condition", S("contains", C("list", "players"), C("element", "starter"))),
                               C("thenValue", "starter"), C("elseValue", "players.0"))),
    ]),
], flags={"turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True})

game_loop = [
    tutorial_group,
    round_setup,
    flip_start,
    round_start,
    turn_loop,
    count_hands,
    score_round,
    play_again_vote,
    reset_scores,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
# Transitions fire only at the trailing group, i.e. between rounds: a joiner is
# dealt in at the next Round setup, a leaver's cards go back to the stock.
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
    SHOW_SECOND,
    LAYOUT,
]

player_to_spectator = [
    act("recallCards", preset={"deck": STOCK}, cached_={"targets": "oldPlayer"}),
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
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

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {"sound_first": True})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(play_cards), "playing cards,", len(STRINGS), "strings")
