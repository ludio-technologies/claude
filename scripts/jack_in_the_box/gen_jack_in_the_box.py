#!/usr/bin/env python3
"""Build game_jsons/jack_in_the_box.json — Jack in the Box, a retheme of the
draw-and-die card game Exploding Kittens (2-5 players, last one standing).

The toy box (draw pile) holds numPlayers-1 Springs. On your turn you play as
many cards as you like, one at a time, then click DRAW to take a card. Draw a
Spring: play a Lock if you hold one and slip the Spring back into the box at
a position of your choice, otherwise you are out. Attack ends your turn and
makes the next player take 2 turns (stacked attacks hand on all your remaining
turns + 2), Skip ends a turn without drawing, Favour makes a player hand you
a card of their choice, Shuffle shuffles the box, Peek shows you the top 3
cards, a pair of matching toys steals a random card. After every action card
the NOPE deck on the table is clickable for 7 seconds by the other players who
hold a Nope; the first click plays their Nope. A Nope can be answered by one
YUP (a second Nope, same deck), one level deep.

Pace (Ankit's play-test, 2026-10-05: it should feel like Switcheroo):
  * three decks on the table: the toy box, one play pile, the NOPE deck;
  * no notification per card - each effect is a sound plus an animation over
    the player's camera (scripts/jack_in_the_box/gen_jack_in_the_box_media.py);
  * nobody is killed: an eliminated player's camera border turns blue and
    they keep talking.

Engine model (say-it-out-loud items are in new_games_2026/status/jack_in_the_box.md):
  * one gameLoop iteration = one full game; the nested [] loop is one STEP
    (one card played, or one draw) so "play any number of cards" needs no
    second loop level;
  * the "end your turn" click is a single DRAW card (Grunt's pass-card
    pattern) dealt to the current player and returned to a hidden deck;
  * the Nope window is a first-click selectCentralWidgetDeck on the NOPE deck
    (neededVotes 1), offered to the human players who hold a Nope (skipped
    entirely when nobody does);
  * Spring re-insertion: Top / 2nd / 3rd / Middle / Bottom = split the box
    into `stock_top` (k cards, moveCards qnt k), put the Spring on the box
    with reverseOrder, put the split back on top with reverseOrder.

Skeleton: Switcheroo (deck, hands, draw pile, standard kit, hoisting, spectator
transitions) + Hostile Takeover (reaction windows, elimination, rematch).

  python3 scripts/jack_in_the_box/gen_jack_in_the_box.py
  python3 documentation/validate_game_json.py game_jsons/jack_in_the_box.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "jack_in_the_box_images.json")))
CARDS = json.load(open(os.path.join(REPO, "game_jsons", "jack_in_the_box_cards.json")))
OUT = os.path.join(REPO, "game_jsons", "jack_in_the_box.json")

MIN_PLAYERS = 2
MAX_PLAYERS = 5
HAND = 7
PLAY_SECONDS = 30
NOPE_SECONDS = 7          # the NOPE deck stays clickable this long after a card (Ankit 2026-10-05)
TARGET_SECONDS = 15
GIVE_SECONDS = 20
POSITION_SECONDS = 15
LAYOUT_PERCENT = 40
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
NONE = "NONE"
OUT_COLOR = "blue"        # an eliminated player's camera border (they are not killed; Ankit 2026-10-05)

# decks
MAIN_POOL, SPRING_POOL, LOCK_POOL, PASS_POOL = "main_pool", "spring_pool", "lock_pool", "pass_pool"
BUTTON_POOL = "button_pool"
STOCK, DISCARD, NOPE_DECK = "stock", "discard", "nope_deck"
PLAYED, GIFT, PASS_BIN, SPRING_HOLD, STOCK_TOP = "played", "gift", "pass_bin", "spring_hold", "stock_top"
# Three decks on the table (Ankit 2026-10-05, like Switcheroo): the toy box, ONE play pile every card
# lands on, and the NOPE deck (a placeholder card, clicked to play a Nope).
TABLE_DECKS = [STOCK, DISCARD, NOPE_DECK]

# effects: a sound and an animation over the player's camera, both aliased by the card kind
# (gen_jack_in_the_box_media.py); "lock" = a Lock saved you, "boom" = no Lock, you are out
EFFECTS = ["attack", "skip", "favour", "shuffle", "peek", "nope", "yup", "teddy", "robot", "duck", "dino",
           "rocket", "lock", "boom"]
MEDIA = "https://res.cloudinary.com/liars-club/"
SOUND_LENGTHS = json.load(open(os.path.join(REPO, "scripts", "sound_lengths.json")))
# Drawing a Spring is THE event of the game (Ankit 2026-10-05): a notification with the boing ("spring", the
# old "out" sound), then the Lock - held 2 s longer than the other effects - or the explosion over the camera.
SPRING_SECONDS = 3
EXTRA_HOLD = {"lock": 2, "boom": 1}
ARROW_SECONDS = 1         # the steal / favour arrow (Ankit 2026-10-05: 3 s lingered too long)


def effect_delay(alias):
    """animateBox hold = the paired sound's length, rounded, 1-2 s (a card game: keep it quick) - plus the
    extra hold of the two Spring outcomes."""
    secs = SOUND_LENGTHS.get(MEDIA + "video/upload/audio/jack_in_the_box/%s.mp3" % alias, 1)
    return max(1, min(2, round(secs))) + EXTRA_HOLD.get(alias, 0)

TOY_KINDS = ["teddy", "robot", "duck", "dino", "rocket"]
ACTION_KINDS = ["attack", "skip", "favour", "shuffle", "peek"]
# The deck holds the Default cards and their Halloween twins (hw_<name>, same kind / type / weight). The
# name-keyed lookups cover both, so they work whichever set the variant loaded (every use intersects them with
# the names really in a hand, or looks up a name that is really there). The one name the game must know exactly -
# the DRAW pass card - is per variant: strings passNames.
CARD_KIND = {c["name"]: c["kind"] for c in CARDS["cards"]}
NAMES_BY_KIND = {}
for c in CARDS["cards"]:
    NAMES_BY_KIND.setdefault(c["kind"], []).append(c["name"])
ACTION_NAMES = [n for k in ACTION_KINDS for n in NAMES_BY_KIND[k]]
PASS_NAMES = ["draw"]
HW_PASS_NAMES = ["hw_draw"]
assert NAMES_BY_KIND["draw"] == PASS_NAMES + HW_PASS_NAMES
assert len(NAMES_BY_KIND["spring"]) == 8 and len(NAMES_BY_KIND["lock"]) == 12
KINDS = sorted(set(CARD_KIND.values()))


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


def NOT(arg):
    return S("logicalNOT", arg)


def AND(*args):
    return S("logicalAND", *[X(f"arg{i + 1}", a) if "selector" in a else a for i, a in enumerate(args)])


def OR(*args):
    return S("logicalOR", *[X(f"arg{i + 1}", a) if "selector" in a else a for i, a in enumerate(args)])


def eq(a, b):
    return S("equals", a, b)


def neq(a, b):
    return S("notEqual", a, b)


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
    return S("formatString", C("format", format_key), *[X(f"arg{i + 1}", a) if "selector" in a else a for i, a in enumerate(args)])


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def connected_duration(player_var, seconds):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", player_var))),
             P("thenValue", seconds), P("elseValue", 1))


def if_else(cond, then_p, else_p):
    return S("ifElse", cond, then_p, else_p)


def hand_field(player_param, field):
    return S("getObjectFieldList", X("list", S("playerHand", player_param)), P("field", field))


def deck_len(deck):
    return S("listLength", X("list", S("getDeckCards", P("deck", deck))))


def kind_is(kind):
    return eq(C("arg1", "playedKind"), P("arg2", kind))


def kind_name(kind_var):
    return obj_get("kindNames", C("value", kind_var), C("defaultValue", kind_var))


def first_or_none(list_param):
    return S("selectElement",
             X("list", S("append", X("list", S("shuffleList", list_param)), P("element", NONE))),
             P("index", 0))


def voters(answer_key):
    return S("getVotersByAnswer", C("voteResult", "lastActionResult"), C("answer", answer_key))


REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
WIDGET_OFF = act("removeWidget", preset={"id": "GenericCardWidget"})
WIDGET_ON = act("restoreWidget", preset={"id": "GenericCardWidget"})
# the eliminated keep a blue camera border (re-applied after every removeAllHighlights)
OUT_BORDERS = act("highlightPlayers", preset={"color": OUT_COLOR}, cached_={"listOfPlayers": "outPlayers"},
                  skip=[eq(X("arg1", S("listLength", C("list", "outPlayers"))), P("arg2", 0))])


def effect(alias, who_var, skip=None):
    """An effect = its sound to everyone, then its animation over the cameras in cached list `who_var` -
    instead of a notification (Ankit 2026-10-05). Sound first on its own action, delay inline
    (feedback-animatebox-inline-delay)."""
    return [
        act("emptyAction", preset={"sounds.list": ["soundboard." + alias], "sounds.waitForSoundEnd": False},
            cached_={"playList.0": "players"}, skip=skip),
        act("animateBox", preset={"animation": alias, "delay": effect_delay(alias)}, cached_={"userIds": who_var},
            skip=skip),
    ]


def effect_of_card(kind_var, who_var, skip=None):
    # kind_var holds the sound/animation alias: the card's kind, or its Halloween toy alias (effectAliases)
    """The same, for the card just played: sound and animation are both aliased by its kind."""
    return [
        act("emptyAction", preset={"sounds.waitForSoundEnd": False}, cached_={"playList.0": "players"},
            computed={"sounds.list": one_list(X("arg1", S("formatString", P("format", "soundboard.($1)"),
                                                          C("arg1", kind_var))))},
            skip=skip),
        act("animateBox", preset={"delay": 1}, cached_={"animation": kind_var, "userIds": who_var}, skip=skip),
    ]

# ── strings ─────────────────────────────────────────────────────────────────
ICON = "https://res.cloudinary.com/liars-club/image/upload/icons/"
LIKE = ICON + "like.svg"
DISLIKE = ICON + "dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


T_ALLOW, T_NOPE = "Let it happen", "NOPE!"
T_STAND, T_YUP = "Let it stand", "YUP!"
POS_TOP, POS_2, POS_3, POS_MID, POS_BOTTOM = "Top", "2nd from top", "3rd from top", "Middle", "Bottom"

STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Jack in the Box!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    # tutorial
    "tut1Header": "How to play - Part 1: the toy box",
    "tut1Text": "The toy box in the middle is the draw pile. Hidden inside are <b>Springs</b> - one fewer than there are players. Draw a Spring and the jack pops out: <b>you are out of the round</b>, unless you hold a <b>Lock</b>. Everyone starts with 7 cards plus one Lock. The <b>last player standing wins the round</b>. Every card played lands on the <b>play pile</b> next to the box.",
    "tut2Header": "How to play - Part 2: your turn",
    "tut2Text": "On your turn you may play <b>as many cards as you like</b>, one at a time - or none. Then click the <b>DRAW</b> card in your hand to take a card from the box and end your turn. Only playable cards light up: action cards, and toys only when you hold a pair.",
    "tut3Header": "How to play - Part 3: the cards",
    "tut3Text": "<b>Attack</b>: end your turn without drawing - the next player takes 2 turns (if you were attacked yourself, they take your remaining turns + 2). <b>Skip</b>: end one turn without drawing. <b>Favour</b>: a player you choose hands you a card of their choice. <b>Shuffle</b>: shuffle the box. <b>Peek</b>: secretly see the top 3 cards. <b>Two matching toys</b>: steal a random card from a player.",
    "tut4Header": "How to play - Part 4: NOPE!",
    "tut4Text": "Whenever someone plays an action card, the <b>NOPE</b> deck on the table can be clicked for <b>7 seconds</b>. Hold a Nope? Click it first and your Nope cancels the card - which is lost. A Nope can be answered the same way with a <b>YUP</b> - a second Nope that cancels the first - and then the action goes ahead after all. Springs and Locks cannot be noped.",
    "tut5Header": "How to play - Part 5: Springs and Locks",
    "tut5Text": "Draw a Spring while holding a <b>Lock</b> and the Lock is played for you: the box is shut and you <b>secretly choose where the Spring goes back</b> - top, second, third, middle or bottom. No Lock? The jack pops out and you are out - your camera border turns blue, but keep talking! The big number on your camera is rounds won; the small one is cards in hand.",
    # round start (Ankit 2026-10-05: one game of play is a "round")
    "gameHeader": "Round ($1) - ($2) goes first",
    "gameText": "There are <b>($1) Springs</b> in the toy box. Play cards, then click DRAW. Don't draw a Spring!",
    # count first, so it survives the label's truncation; 🤡 = the Spring card's art (player feedback 2026-10-15)
    "stockLabelFmt": "($1) 🤡 inside",
    "discardLabel": "Played cards",
    "kindNames": {"spring": "Spring", "lock": "Lock", "nope": "Nope", "attack": "Attack", "skip": "Skip",
                  "favour": "Favour", "shuffle": "Shuffle", "peek": "Peek", "teddy": "Teddy", "robot": "Robot",
                  "duck": "Duck", "dino": "Dino", "rocket": "Rocket", "draw": "DRAW", "cardback": "-"},
    # turn
    "promptNormal": "($1), play a card or click DRAW to take a card and end your turn.",
    "promptMulti": "($1), you owe ($2) turns. Play a card or click DRAW to take a card and end this turn.",
    "chooseTargetQuestion": "($1), click the player you want a card from.",
    # nope window: the NOPE deck, first click wins (no notification per card - the effects are animations)
    "nopeQuestion": "($1) played ($2)($3)! Click NOPE now to cancel it.",
    "nopeTargetNote": " on ($1)",
    "emptyNote": "",
    "yupQuestion": "($1) noped ($2)'s ($3)! Click NOPE now to cancel the Nope.",
    "givePrompt": "($1), ($2) asks you for a favour. Click the card you hand over.",
    "peekHeader": "Peek: the top of the toy box",
    "peekText": "Next to be drawn: <b>($1)</b>, then <b>($2)</b>, then <b>($3)</b>.",
    "pairLabelFmt": "two ($1) cards",
    "springHeader": "($1) drew a Spring!",
    "springText": "Do they have a Lock...?",
    "positionTitle": "Lock the box",
    "positionQuestion": "($1), where do you slip the Spring back in? Nobody else will know.",
    "positionTargets": [POS_TOP, POS_2, POS_3, POS_MID, POS_BOTTOM],
    "positionOptions": {POS_TOP: opt(ICON + "one.svg", "red"), POS_2: opt(ICON + "two.svg", "orange"),
                        POS_3: opt(ICON + "three.svg", "orange"), POS_MID: opt(ICON + "dice.svg", "blue"),
                        POS_BOTTOM: opt(ICON + "shovel.svg", "green")},
    "positionOffsets": {POS_TOP: 0, POS_2: 1, POS_3: 2},
    # round end
    "gameOverHeader": "($1) wins round ($2)!",
    "gameOverText": "<b>($1)</b> is the last player standing.",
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
    "clipTitle": "Jack in the Box - Round ($1)",
    "secondScoreFormat": "($1)🃏",
    # card art per variant (Halloween 2026-10-19): the deck sets, the DRAW card's name, the image alias of each
    # card kind (Peek, tutorial, Spring notification), the cardback, and the toys' effect aliases
    "cardSet": "main",
    "springSet": "springs",
    "lockSet": "locks",
    "passSet": "pass",
    "buttonSet": "button",
    "passNames": PASS_NAMES,
    "kindImages": {k: k for k in KINDS + ["cardback"]},
    "cardbackImg": "cardback",
    "springImg": "spring",
    "tutDrawImg": "draw",
    "tut3Images": ["attack", "favour", "peek"],
    "tutNopeImg": "nope",
    "tut5Images": ["spring", "lock"],
    "effectAliases": {k: k for k in TOY_KINDS},
}

# Halloween: same rules and copy, the hw_ card art; the toys are Ghost / Owl / Bat / Wolf / Spider
HW_TOY_NAMES = {"teddy": "Ghost", "robot": "Owl", "duck": "Bat", "dino": "Wolf", "rocket": "Spider"}
HALLOWEEN = dict(STRINGS, **{
    "stockLabelFmt": "($1) 🎃 inside",
    "kindNames": dict(STRINGS["kindNames"], **HW_TOY_NAMES),
    "cardSet": "Halloween",
    "springSet": "Halloween springs",
    "lockSet": "Halloween locks",
    "passSet": "Halloween pass",
    "buttonSet": "Halloween button",
    "passNames": HW_PASS_NAMES,
    "kindImages": {k: "hw_" + k for k in KINDS + ["cardback"]},
    "cardbackImg": "hw_cardback",
    "springImg": "hw_spring",
    "tutDrawImg": "hw_draw",
    "tut3Images": ["hw_attack", "hw_favour", "hw_peek"],
    "tutNopeImg": "hw_nope",
    "tut5Images": ["hw_spring", "hw_lock"],
    "effectAliases": {k: "hw_" + k for k in TOY_KINDS},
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
    "preferredPlayersQnt": [3, 4, 5],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 15,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Everyone plays for themselves; the last player standing wins.",
                "color": "#d94a3d", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Play cards, draw from the box, and don't let the jack pop out on you.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": False,
        }
    ],
    "rolesPreset": {},
    # every card, its count and what it does (gen_jack_in_the_box_cheatsheet.py)
    "cheatsheet": {"label": "Cheatsheet", "image": IMG["cheatsheet"]},
    "images": {
        "banner": {"url": IMG["banner"]},
        "wallpaper": {"url": IMG["wallpaper"]},
        "cardback": {"url": IMG["cardback"]},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "strings": {"Default": STRINGS, "Halloween": HALLOWEEN},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/jack_in_the_box/winner.json",
        **{e: MEDIA + "raw/upload/animations/jack_in_the_box/%s.json" % e for e in EFFECTS},
        # Halloween toys: Noto Animated Emoji (gen_jack_in_the_box_halloween_media.py)
        **{"hw_" + k: MEDIA + "raw/upload/animations/jack_in_the_box/hw_%s.json" % k for k in TOY_KINDS},
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            # CC0 Freesound picks (Ankit 2026-10-05 disliked the old set): gen_jack_in_the_box_media.py
            "draw": MEDIA + "video/upload/audio/jack_in_the_box/draw.mp3",
            "spring": MEDIA + "video/upload/audio/jack_in_the_box/out.mp3",
            **{e: MEDIA + "video/upload/audio/jack_in_the_box/%s.mp3" % e for e in EFFECTS},
            # Halloween toys: the ghost's whoo (Phantom Ink's spirit, cut to 2.5 s), a cackle for the rest
            "hw_teddy": MEDIA + "video/upload/audio/jack_in_the_box/hw_teddy.mp3",
            **{"hw_" + k: MEDIA + "video/upload/audio/evil_laugh.mp3" for k in TOY_KINDS if k != "teddy"},
        }
    },
}
# every card face is an image alias named after its kind, so Peek can show
# the top three cards as `images` and notifications can show the played card
for _kind in CARD_KIND.values():
    game_init["images"].setdefault(_kind, {"url": IMG[_kind]})
# ... and the Halloween faces as hw_<kind> (strings kindImages picks the set)
for _kind in sorted(set(CARD_KIND.values())) + ["cardback"]:
    game_init["images"]["hw_" + _kind] = {"url": IMG["hw_" + _kind]}
# ... and the Halloween banner + wallpaper (gen_jack_in_the_box_halloween_images.py, 2026-10-19)
for _alias in ("hw_banner", "hw_wallpaper"):
    game_init["images"][_alias] = {"url": IMG[_alias]}

visual_settings = {
    "backgroundColor": "#fbf3e4",
    "textColor": "#2a2a3a",
    "borderColor": "#d94a3d",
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
    var("alive", S("allPlayers")),
    var("gameNum", 1),
    var("playAgain", True),
    var("reset", False),
    var("currentMinScore", 0),
    # deck geometry (mechanical data, not copy)
    var("cardKind", CARD_KIND),
    var("namesByKind", NAMES_BY_KIND),
    var("actionNames", ACTION_NAMES),
    # passNames (the DRAW card's name) comes from strings - it differs per variant
    var("toyKinds", TOY_KINDS),
    var("tableDecks", TABLE_DECKS),
    var("nopeDecks", [NOPE_DECK]),
    var("outPlayers", []),
    var("cardbackPad", ["cardback", "cardback", "cardback"]),
    # turn state, initialised so every contains() has a list to read
    var("currentPlayer", NONE),
    var("currentName", ""),
    var("currentList", []),
    var("successor", NONE),
    var("othersAlive", []),
    var("turnsLeft", 1),
    var("underAttack", False),
    var("pendingAttack", 0),
    var("turnOver", False),
    var("playedName", "draw"),
    var("playedKind", "draw"),
    var("isDraw", True),
    var("isToy", False),
    var("needsTarget", False),
    var("target", NONE),
    var("targetName", ""),
    var("targetList", []),
    var("targetHandCount", 0),
    var("handNames", []),
    var("allNopeHolders", []),
    var("nopeHolders", []),
    var("nobodyCanNope", True),
    var("noper", NONE),
    var("noperList", []),
    var("noped", False),
    var("yupHolders", []),
    var("nobodyCanYup", True),
    var("yupper", NONE),
    var("yupperList", []),
    var("yupped", False),
    var("actionLive", True),
    var("isSpring", False),
    var("hasLock", False),
    var("posK", 0),
    var("splitNeeded", False),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host")))))},
)

# Tutorial createMixVote — enigma/emeralds reference in the validator-approved
# hoisted form (Expired/Ballpark/Pickle/Switcheroo); "Everybody!" stays literal.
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
            "question": fmt("whoNeedsTutorial", S("getPlayerNameById", C("id", "host.0"))),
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


def custom_deck(name, **extra):
    preset = {"name": name, "public": True}
    preset.update(extra)
    return act("createCustomDeck", preset=preset)


before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createDeck", preset={"name": CARDS["name"], "customName": MAIN_POOL}, cached_={"set": "cardSet"}),
    act("createDeck", preset={"name": CARDS["name"], "customName": SPRING_POOL}, cached_={"set": "springSet"}),
    act("createDeck", preset={"name": CARDS["name"], "customName": LOCK_POOL}, cached_={"set": "lockSet"}),
    act("createDeck", preset={"name": CARDS["name"], "customName": PASS_POOL}, cached_={"set": "passSet"}),
    act("createDeck", preset={"name": CARDS["name"], "customName": BUTTON_POOL}, cached_={"set": "buttonSet"}),
    act("createCustomDeck", preset={"name": STOCK, "public": True, "facedown": True, "counter": True},
        cached_={"cardback": "cardbackImg"}),
    act("createCustomDeck", preset={"name": DISCARD, "public": True, "counter": False, "enlargeOnHover": True},
        cached_={"label": "discardLabel"}),
    # the NOPE deck: one placeholder card, clicked to play a Nope (never dealt)
    act("createCustomDeck", preset={"name": NOPE_DECK, "public": True, "counter": False}),
    act("moveCards", preset={"type": "deck", "from": BUTTON_POOL, "to": NOPE_DECK}),
    custom_deck(PLAYED),
    custom_deck(GIFT, facedown=True),
    custom_deck(PASS_BIN),
    custom_deck(SPRING_HOLD, facedown=True),
    custom_deck(STOCK_TOP, facedown=True),
    act("moveCards", preset={"type": "deck", "from": MAIN_POOL, "to": STOCK, "facedown": True}),
    act("moveCards", preset={"type": "deck", "from": PASS_POOL, "to": PASS_BIN}),
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    LAYOUT,
    SHOW_SCORE,
    SHOW_SECOND,
    act("showHand", preset={"to": "spectators"}, cached_={"from": "players"}),
]

# ── gameLoop: tutorial + board ──────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
SKIP_ON_FIRST_LOOP = [eq(C("arg1", "gameLoopIndex"), P("arg2", 0))]


def tut(header, text, image=None, images=None, duration=16):
    """image / images name strings keys (image-alias vars), so the pictures follow the variant."""
    cached_ = {"to": "learners", "header": header, "text": text}
    if image:
        cached_["image"] = image
    if images:
        cached_["images"] = images
    return act("createNotification", preset={"duration": duration}, cached_=cached_)


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 14},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", image="tutDrawImg", duration=14),
    tut("tut3Header", "tut3Text", images="tut3Images", duration=20),
    tut("tut4Header", "tut4Text", image="tutNopeImg", duration=14),
    tut("tut5Header", "tut5Text", images="tut5Images", duration=16),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

setup_board = group("Setup board", [
    act("createGenericCardWidget",
        preset={"dimensions": [1, len(TABLE_DECKS)], "ratio": "0.77", "backgroundImage": WOOD},
        cached_={"decks": "tableDecks", "cardback": "cardbackImg"}),
], skip=SKIP_AFTER_FIRST_LOOP)

# ── gameLoop: new game (also the rematch reset) ─────────────────────────────
rematch_reset = group("Rematch: collect the cards", [
    act("recallCards", preset={"deck": STOCK}, cached_={"targets": "players"}),
] + [
    act("moveCards", preset={"type": "deck", "from": d, "to": STOCK}) for d in (DISCARD, PLAYED, GIFT, SPRING_HOLD, STOCK_TOP)
] + [
    act("moveCards", preset={"type": "deck", "from": STOCK, "to": SPRING_POOL, "cardType": "spring"}),
    act("moveCards", preset={"type": "deck", "from": STOCK, "to": LOCK_POOL, "cardType": "lock"}),
    act("moveCards", preset={"type": "deck", "from": STOCK, "to": PASS_BIN, "cardType": "draw"}),
], skip=SKIP_ON_FIRST_LOOP)

STOCK_LABEL = act("setDeckLabel", preset={"deck": STOCK},
                  computed={"label": fmt("stockLabelFmt", S("dec", X("arg", S("listLength", C("list", "alive")))))})

new_game = group("New game", [
    act("shuffleDeck", preset={"deck": STOCK}),
    act("dealDeck", preset={"deck": STOCK, "qnt": HAND, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("dealDeck", preset={"deck": LOCK_POOL, "qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    # spare Locks back into the box: 2 at 2-4 players, 1 at 5 (never 0 - qnt 0 would mean "all")
    act("moveCards", preset={"type": "deck", "from": LOCK_POOL, "to": STOCK, "facedown": True},
        computed={"qnt": S("minValue", X("list", S("createList", P("arg1", 2),
                                                    X("arg2", S("subtract", P("arg1", 6), C("arg2", "numPlayers"))))))}),
    act("moveCards", preset={"type": "deck", "from": SPRING_POOL, "to": STOCK, "facedown": True},
        computed={"qnt": S("dec", C("arg", "numPlayers"))}),
    act("shuffleDeck", preset={"deck": STOCK}),
    act("showAllPlayersHands"),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", HAND + 1), P("arg3", True)])}),
    act("emptyAction", svc=[
        # nobody is killed (Ankit 2026-10-05): `alive` is kept by hand, the out are marked by a blue border
        var("alive", cached("players")),
        var("outPlayers", []),
        var("startIdx", S("remainder", X("arg1", S("dec", C("arg", "gameNum"))), C("arg2", "numPlayers"))),
        var("currentPlayer", S("selectElement", C("list", "players"), C("index", "startIdx"))),
        var("turnsLeft", 1),
        var("underAttack", False),
        var("pendingAttack", 0),
        var("turnOver", False),
    ]),
    STOCK_LABEL,
    act("startClip", computed={"title": fmt("clipTitle", C("arg1", "gameNum"))}),
    act("createNotification", preset={"duration": 6}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameHeader", C("arg1", "gameNum"), name_of(C("id", "currentPlayer"))),
            "text": fmt("gameText", S("dec", C("arg", "numPlayers"))),
        }),
])


# ── the step loop ───────────────────────────────────────────────────────────
def pair_svc(kind):
    """Two svc entries: the toy cards of one kind in hand, and the playable
    subset (all of them if the hand holds a pair, else none)."""
    return [
        var(f"{kind}Hand", S("intersect", C("list1", "handNames"),
                             X("list2", obj_get("namesByKind", P("value", kind), P("defaultValue", []))))),
        var(f"{kind}Play", if_else(X("condition", gte(X("arg1", S("listLength", C("list", f"{kind}Hand"))), P("arg2", 2))),
                                   C("thenValue", f"{kind}Hand"), P("elseValue", []))),
    ]


step_start = group("Step start", [
    act("emptyAction", svc=[
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("currentList", one_list(C("arg1", "currentPlayer"))),
        var("successor", S("nextPlayer", C("playersList", "alive"), C("playerId", "currentPlayer"))),
        var("othersAlive", S("listsSubtract", C("list1", "alive"), C("list2", "currentList"))),
        var("turnOver", False),
        var("target", NONE),
        var("targetName", ""),
        var("targetList", []),
        var("targetHandCount", 0),
        var("allNopeHolders", []),
        var("nopeHolders", []),
        var("noper", NONE),
        var("noped", False),
        var("yupper", NONE),
        var("yupped", False),
        var("actionLive", True),
        var("isSpring", False),
        var("hasLock", False),
        var("handNames", hand_field(C("playerId", "currentPlayer"), "name")),
        var("passInHand", S("contains", C("list", "handNames"), C("element", "passNames.0"))),
        var("actionHand", S("intersect", C("list1", "handNames"), C("list2", "actionNames"))),
    ] + [e for k in TOY_KINDS for e in pair_svc(k)] + [
        var("playableNames", S("concat", C("list1", "actionHand"), C("list2", "passNames"),
                               *[C(f"list{i + 3}", f"{k}Play") for i, k in enumerate(TOY_KINDS)])),
        var("playPrompt", if_else(X("condition", gt(C("arg1", "turnsLeft"), P("arg2", 1))),
                                  X("thenValue", fmt("promptMulti", C("arg1", "currentName"), C("arg2", "turnsLeft"))),
                                  X("elseValue", fmt("promptNormal", C("arg1", "currentName"))))),
    ]),
    # hand the DRAW card to the player whose turn it is (it lives in pass_bin between turns)
    act("dealDeck", preset={"deck": PASS_BIN, "qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "currentList"}, skip=[cached("passInHand")]),
    act("removeAllHighlights"),
    act("highlightPlayers", preset={"color": "red"}, cached_={"listOfPlayers": "currentList"}),
    OUT_BORDERS,
])

play = group("Play a card", [
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "target": PLAYED,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "notification": "playPrompt", "playableInclude.cards": "playableNames",
                 "playList.0": "currentList"},
        computed={"duration": connected_duration("currentPlayer", PLAY_SECONDS)},
        post={"handler": "playOneCardByName", "params": [X("name", cached("passNames.0"))]},
        svc=[
            var("playedName", S("getCardField", C("cardId", "lastActionResult.cards.0"), P("field", "name"))),
        ]),
    act("emptyAction", svc=[
        var("playedKind", obj_get("cardKind", C("value", "playedName"), P("defaultValue", "draw"))),
        var("effectKind", obj_get("effectAliases", C("value", "playedKind"), C("defaultValue", "playedKind"))),
        var("kindLabel", kind_name("playedKind")),
        var("isDraw", kind_is("draw")),
        var("isToy", S("contains", C("list", "toyKinds"), C("element", "playedKind"))),
        var("playedLabel", if_else(C("condition", "isToy"), X("thenValue", fmt("pairLabelFmt", C("arg1", "kindLabel"))),
                                   C("elseValue", "kindLabel"))),
        var("needsTarget", OR(kind_is("favour"), C("arg2", "isToy"))),
    ]),
    # every played card lands on the one play pile (Ankit 2026-10-05: no per-player piles)
    act("moveCards", preset={"type": "deck", "from": PLAYED, "to": DISCARD}, skip=[cached("isDraw")]),
    act("moveCards", preset={"type": "deck", "from": PLAYED, "to": PASS_BIN}, skip=[NOT(C("arg", "isDraw"))]),
    # a pair of toys: the twin goes to the play pile too
    act("recallCards", preset={"deck": DISCARD, "qnt": 1}, cached_={"targets": "currentList"},
        computed={"type": one_list(C("arg1", "playedKind"))}, skip=[NOT(C("arg", "isToy"))]),
    # what was played: its sound and animation over the player's camera, no notification
    *effect_of_card("effectKind", "currentList", skip=[cached("isDraw")]),
])

SKIP_NOT_ACTION = [cached("isDraw")]

pick_target = group("Pick a target", [
    act("createCardVote",
        preset={"terminationCondition": "get_all_votes", "answersQuantity": 1, "allowFewerAnswers": False,
                "allowSkipping": False, "allowRevoting": True, "oneClick": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "currentList", "targets": "othersAlive", "playList.1": "currentList"},
        computed={
            "question": fmt("chooseTargetQuestion", C("arg1", "currentName")),
            "duration": connected_duration("currentPlayer", TARGET_SECONDS),
        },
        post="randomSelectForOneAnswerTargetVote",
        svc=[
            var("target", S("selectElement",
                            X("list", S("append", C("list", "lastActionResult"),
                                        X("element", S("randomElement", C("list", "othersAlive"))))),
                            P("index", 0))),
            var("targetName", name_of(C("id", "target"))),
            var("targetList", one_list(C("arg1", "target"))),
            var("targetHandCount", S("listLength", X("list", S("playerHand", C("playerId", "target"))))),
        ]),
    act("drawArrows", preset={"duration": ARROW_SECONDS},
        computed={"arrows": S("createDict", C("keys", "currentList"), X("values", one_list(C("arg1", "targetList"))))}),
], skip=SKIP_NOT_ACTION + [NOT(C("arg", "needsTarget"))])

who_holds_nope = group("Who holds a Nope", [
    act("emptyAction", svc=[
        var("p", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
        var("pHasNope", S("contains", X("list", hand_field(C("playerId", "p"), "kind")), P("element", "nope"))),
        var("pAlive", S("contains", C("list", "alive"), C("element", "p"))),
        var("pCanNope", AND(C("arg1", "pHasNope"), C("arg2", "pAlive"))),
        var("allNopeHolders", if_else(C("condition", "pCanNope"),
                                      X("thenValue", S("append", C("list", "allNopeHolders"), C("element", "p"))),
                                      C("elseValue", "allNopeHolders"))),
    ]),
], skip=SKIP_NOT_ACTION, repeat=REPEAT_PLAYERS)

# A deck click that times out does NOT replace lastActionResult: it still holds the previous action's result -
# after a Favour / toy pair that is the target vote's player id (a string), and getObjectKeys on it threw
# "getObjectKeys argument is not valid" (Ankit's play-test, 2026-10-05). lastActionResult is an engine variable
# (never written), so the read is guarded: a result that prints as a player id is a stale vote result -> {}.
# Then the clicker is read BS-style (bs.json, live): the result's keys that are eligible actors.
def clicker_svc(name, actors_var):
    """Who clicked the NOPE deck (first eligible clicker), else NONE."""
    return [
        var("staleResult", S("contains", X("list", S("allPlayers")),
                             X("element", S("formatString", P("format", "($1)"), C("arg1", "lastActionResult"))))),
        var("clickResult", if_else(C("condition", "staleResult"), P("thenValue", {}), C("elseValue", "lastActionResult"))),
        var("clickers", S("intersect", X("list1", S("getObjectKeys", C("obj", "clickResult"))),
                          C("list2", actors_var))),
        var(name, S("selectElement", X("list", S("append", C("list", "clickers"), P("element", NONE))), P("index", 0))),
    ]


def nope_click(actors_var, question, svc, skip=None):
    """The NOPE deck is clickable for NOPE_SECONDS; the first click ends it (neededVotes 1)."""
    return act("selectCentralWidgetDeck",
               preset={"terminationCondition": "get_needed_votes", "neededVotes": 1, "duration": NOPE_SECONDS,
                       "pulse": True, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
               # the reminder reaches exactly the players who may click (Ankit 2026-10-05: easy to miss otherwise)
               cached_={"decks": "nopeDecks", "actors": actors_var, "playList.0": actors_var},
               computed={"question": question}, svc=svc, skip=skip)


# Bots never take part: a bot holding a Nope would click at once and cancel every action.
nope_window = group("Nope window", [
    act("emptyAction", svc=[
        var("nopeHolders", S("intersect",
                             X("list1", S("listsSubtract", C("list1", "allNopeHolders"), C("list2", "currentList"))),
                             X("list2", S("allHumanPlayers")))),
        var("nobodyCanNope", eq(X("arg1", S("listLength", C("list", "nopeHolders"))), P("arg2", 0))),
        var("targetNote", if_else(C("condition", "needsTarget"),
                                  X("thenValue", fmt("nopeTargetNote", C("arg1", "targetName"))),
                                  C("elseValue", "emptyNote"))),
    ]),
    nope_click("nopeHolders", fmt("nopeQuestion", C("arg1", "currentName"), C("arg2", "playedLabel"),
                                  C("arg3", "targetNote")),
               svc=clicker_svc("noper", "nopeHolders") + [var("noped", neq(C("arg1", "noper"), P("arg2", NONE)))],
               skip=[cached("nobodyCanNope")]),
], skip=SKIP_NOT_ACTION)

nope_played = group("Nope played", [
    act("emptyAction", svc=[
        var("noperName", name_of(C("id", "noper"))),
        var("noperList", one_list(C("arg1", "noper"))),
        var("yupHolders", S("intersect",
                            X("list1", S("listsSubtract", C("list1", "allNopeHolders"), C("list2", "noperList"))),
                            X("list2", S("allHumanPlayers")))),
        var("nobodyCanYup", eq(X("arg1", S("listLength", C("list", "yupHolders"))), P("arg2", 0))),
        var("actionLive", False),
    ]),
    act("recallCards", preset={"deck": DISCARD, "qnt": 1, "type": ["nope"]}, cached_={"targets": "noperList"}),
    *effect("nope", "noperList"),
], skip=SKIP_NOT_ACTION + [NOT(C("arg", "noped"))])

yup_window = group("Yup window", [
    nope_click("yupHolders", fmt("yupQuestion", C("arg1", "noperName"), C("arg2", "currentName"),
                                 C("arg3", "playedLabel")),
               svc=clicker_svc("yupper", "yupHolders") + [var("yupped", neq(C("arg1", "yupper"), P("arg2", NONE)))]),
], skip=SKIP_NOT_ACTION + [NOT(C("arg", "noped")), cached("nobodyCanYup")])

yup_played = group("Yup played", [
    act("emptyAction", svc=[
        var("yupperName", name_of(C("id", "yupper"))),
        var("yupperList", one_list(C("arg1", "yupper"))),
        var("actionLive", True),
    ]),
    act("recallCards", preset={"deck": DISCARD, "qnt": 1, "type": ["nope"]}, cached_={"targets": "yupperList"}),
    *effect("yup", "yupperList"),
], skip=SKIP_NOT_ACTION + [NOT(C("arg", "yupped"))])

SKIP_DEAD_ACTION = [cached("isDraw"), NOT(C("arg", "actionLive"))]


def skip_unless_kind(kind):
    return SKIP_DEAD_ACTION + [NOT(X("arg", kind_is(kind)))]


resolve_attack = group("Resolve: attack", [
    act("emptyAction", svc=[
        var("pendingAttack", if_else(C("condition", "underAttack"),
                                     X("thenValue", S("add", C("arg1", "turnsLeft"), P("arg2", 2))),
                                     P("elseValue", 2))),
        var("turnsLeft", 0),
        var("turnOver", True),
    ]),
], skip=skip_unless_kind("attack"))

resolve_skip = group("Resolve: skip", [
    act("emptyAction", svc=[
        var("turnsLeft", S("dec", C("arg", "turnsLeft"))),
        var("turnOver", eq(C("arg1", "turnsLeft"), P("arg2", 0))),
    ]),
], skip=skip_unless_kind("skip"))

SKIP_EMPTY_TARGET = [eq(C("arg1", "targetHandCount"), P("arg2", 0))]

resolve_favour = group("Resolve: favour", [
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "target": GIFT, "facedown": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actor": "target", "playList.0": "targetList"},
        computed={
            "notification": fmt("givePrompt", C("arg1", "targetName"), C("arg2", "currentName")),
            "duration": connected_duration("target", GIVE_SECONDS),
        },
        post="playOneRandomCard"),
    act("dealDeck", preset={"deck": GIFT, "qnt": 1, "sortBy": "weight", "order": "asc"}, cached_={"targets": "currentList"}),
], skip=skip_unless_kind("favour") + SKIP_EMPTY_TARGET)

resolve_steal = group("Resolve: steal", [
    act("emptyAction", svc=[
        var("stealName", S("randomElement", X("list", hand_field(C("playerId", "target"), "name")))),
        var("stealList", one_list(C("arg1", "stealName"))),
    ]),
    act("recallCards", preset={"deck": GIFT, "qnt": 1}, cached_={"targets": "targetList", "cardNames": "stealList"}),
    act("dealDeck", preset={"deck": GIFT, "qnt": 1, "sortBy": "weight", "order": "asc"}, cached_={"targets": "currentList"}),
], skip=SKIP_DEAD_ACTION + [NOT(C("arg", "isToy"))] + SKIP_EMPTY_TARGET)

resolve_shuffle = group("Resolve: shuffle", [
    act("shuffleDeck", preset={"deck": STOCK}),
], skip=skip_unless_kind("shuffle"))

# Peek reads the box without touching it: index 0 = the next card to be drawn
# (Switcheroo / Expired's top-of-deck assumption). Padded with the cardback
# alias so a short box (2 players, late game) still yields three images.
resolve_peek = group("Resolve: peek", [
    act("emptyAction", svc=[
        var("topKinds", S("sublist",
                          X("list", S("concat", X("list1", S("getObjectFieldList", X("list", S("getDeckCards", P("deck", STOCK))), P("field", "kind"))),
                                      C("list2", "cardbackPad"))),
                          P("start", 0), P("end", 3))),
        var("topLabels", S("listByDictionary", C("list", "topKinds"), C("dict", "kindNames"))),
        var("topImages", S("listByDictionary", C("list", "topKinds"), C("dict", "kindImages"))),
    ]),
    # the one card that stays a notification: what Peek saw is information only you get
    act("createNotification",
        preset={"duration": 6},
        cached_={"to": "currentList", "header": "peekHeader", "images": "topImages"},
        computed={"text": fmt("peekText", C("arg1", "topLabels.0"), C("arg2", "topLabels.1"), C("arg3", "topLabels.2"))}),
], skip=skip_unless_kind("peek"))

SKIP_NOT_DRAW = [NOT(C("arg", "isDraw"))]

draw = group("Draw a card", [
    act("emptyAction", svc=[var("beforeNames", S("listsSubtract", C("list1", "handNames"), C("list2", "passNames")))]),
    act("dealDeck", preset={"deck": STOCK, "qnt": 1, "sortBy": "weight", "order": "asc"}, cached_={"targets": "currentList"}),
    act("emptyAction", svc=[
        var("afterNames", hand_field(C("playerId", "currentPlayer"), "name")),
        var("drawnList", S("listsSubtract", C("list1", "afterNames"), C("list2", "beforeNames"))),
        var("drawnName", S("selectElement", X("list", S("append", C("list", "drawnList"), P("element", NONE))), P("index", 0))),
        var("drawnKind", obj_get("cardKind", C("value", "drawnName"), P("defaultValue", "none"))),
        var("isSpring", eq(C("arg1", "drawnKind"), P("arg2", "spring"))),
        var("hasLock", S("contains", X("list", hand_field(C("playerId", "currentPlayer"), "kind")), P("element", "lock"))),
        var("turnsLeft", S("dec", C("arg", "turnsLeft"))),
        var("turnOver", eq(C("arg1", "turnsLeft"), P("arg2", 0))),
    ]),
    # a plain draw: the card sound (a Spring gets its own notification below instead)
    act("emptyAction", preset={"sounds.list": ["soundboard.draw"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, skip=[cached("isSpring")]),
], skip=SKIP_NOT_DRAW)

SKIP_NOT_SPRING = SKIP_NOT_DRAW + [NOT(C("arg", "isSpring"))]
SKIP_NOT_LOCK = SKIP_NOT_SPRING + [NOT(C("arg", "hasLock"))]

# the one notification every draw can raise: everyone must know a Spring came out (Ankit 2026-10-05)
spring_drawn = group("Spring drawn", [
    act("createNotification", preset={"duration": SPRING_SECONDS,
                                      "sounds.list": ["soundboard.spring"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "text": "springText", "image": "springImg"},
        computed={"header": fmt("springHeader", C("arg1", "currentName"))}),
], skip=SKIP_NOT_SPRING)

lock_the_box = group("Lock the box", [
    act("recallCards", preset={"deck": DISCARD, "qnt": 1, "type": ["lock"]}, cached_={"targets": "currentList"}),
    act("recallCards", preset={"deck": SPRING_HOLD, "qnt": 1, "type": ["spring"], "facedown": True}, cached_={"targets": "currentList"}),
    # saved: the Lock's sound and animation, held 2 s longer than the rest so nobody misses it
    *effect("lock", "currentList"),
    WIDGET_OFF,
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                "showResultDuration": 1, "showResultDelay": 0, "oneClick": True, "private": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "currentList", "playList.1": "currentList", "title": "positionTitle",
                 "targets": "positionTargets", "pollVoteTargetsOptions": "positionOptions"},
        computed={
            "question": fmt("positionQuestion", C("arg1", "currentName")),
            "duration": connected_duration("currentPlayer", POSITION_SECONDS),
        },
        svc=[
            var("voteList", cached("lastActionResult.voteResult")),
            var("posLabel", S("selectElement", X("list", S("append", C("list", "voteList"), C("element", "positionTargets.3"))), P("index", 0))),
            var("stockLen", deck_len(STOCK)),
            var("posRaw", if_else(X("condition", eq(C("arg1", "posLabel"), C("arg2", "positionTargets.4"))),
                                  C("thenValue", "stockLen"),
                                  X("elseValue", if_else(X("condition", eq(C("arg1", "posLabel"), C("arg2", "positionTargets.3"))),
                                                         X("thenValue", S("integerDivide", C("arg1", "stockLen"), P("arg2", 2))),
                                                         X("elseValue", obj_get("positionOffsets", C("value", "posLabel"), P("defaultValue", 0))))))),
            var("posK", S("minValue", X("list", S("createList", C("arg1", "posRaw"), C("arg2", "stockLen"))))),
            var("splitNeeded", gt(C("arg1", "posK"), P("arg2", 0))),
        ]),
    WIDGET_ON,
    # split the box: the top posK cards go aside, the Spring goes on top of the
    # rest, the split goes back on top of the Spring
    act("moveCards", preset={"type": "deck", "from": STOCK, "to": STOCK_TOP, "facedown": True}, cached_={"qnt": "posK"},
        skip=[NOT(C("arg", "splitNeeded"))]),
    act("moveCards", preset={"type": "deck", "from": SPRING_HOLD, "to": STOCK, "facedown": True, "reverseOrder": True}),
    act("moveCards", preset={"type": "deck", "from": STOCK_TOP, "to": STOCK, "facedown": True, "reverseOrder": True},
        skip=[NOT(C("arg", "splitNeeded"))]),
], skip=SKIP_NOT_LOCK)

# Out, but not killed (Ankit 2026-10-05): their hand goes to the play pile, their camera border turns blue,
# they drop out of the turn order and keep talking. The Spring that got them stays out of the box.
boom = group("Out", [
    # the explosion over their camera first (Ankit 2026-10-05: being out has to be unmistakable)
    *effect("boom", "currentList"),
    # the DRAW card back to its bin first, or the next player is never dealt one
    act("recallCards", preset={"deck": PASS_BIN}, cached_={"targets": "currentList", "cardNames": "passNames"}),
    act("recallCards", preset={"deck": DISCARD}, cached_={"targets": "currentList"}),
    act("emptyAction", svc=[
        var("alive", S("listsSubtract", C("list1", "alive"), C("list2", "currentList"))),
        var("outPlayers", S("concat", C("list1", "outPlayers"), C("list2", "currentList"))),
        var("turnsLeft", 0),
        var("turnOver", True),
    ]),
    act("highlightPlayers", preset={"color": OUT_COLOR}, cached_={"listOfPlayers": "currentList"}),
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "currentList"), P("arg2", 0), P("arg3", True)])}),
    STOCK_LABEL,
], skip=SKIP_NOT_SPRING + [cached("hasLock")])

step_end = group("Step end", [
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [C("arg1", "currentList"),
         X("arg2", S("listLength", X("list", S("listsSubtract", X("list1", hand_field(C("playerId", "currentPlayer"), "name")),
                                                 C("list2", "passNames"))))),
         P("arg3", True)])}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [C("arg1", "targetList"),
         X("arg2", S("listLength", X("list", S("playerHand", C("playerId", "target"))))),
         P("arg3", True)])},
        skip=[NOT(C("arg", "needsTarget"))]),
    # turn over: the DRAW card goes back to its bin, the next living player is up
    act("recallCards", preset={"deck": PASS_BIN}, cached_={"targets": "currentList", "cardNames": "passNames"},
        skip=[NOT(C("arg", "turnOver"))]),
    act("emptyAction", skip=[NOT(C("arg", "turnOver"))], svc=[
        var("currentPlayer", cached("successor")),
        var("turnsLeft", if_else(X("condition", gt(C("arg1", "pendingAttack"), P("arg2", 0))),
                                 C("thenValue", "pendingAttack"), P("elseValue", 1))),
        var("underAttack", gt(C("arg1", "pendingAttack"), P("arg2", 1))),
        var("pendingAttack", 0),
        var("newTurn", True),
    ]),
    act("emptyAction", svc=[
        var("isActionLoop", gt(X("arg1", S("listLength", C("list", "alive"))), P("arg2", 1))),
    ]),
])

step_loop = [
    step_start, play, pick_target, who_holds_nope, nope_window, nope_played, yup_window, yup_played,
    resolve_attack, resolve_skip, resolve_favour, resolve_steal, resolve_shuffle, resolve_peek,
    draw, spring_drawn, lock_the_box, boom, step_end,
]

# ── game end, rematch vote ──────────────────────────────────────────────────
game_over = group("Game over", [
    act("removeAllHighlights"),
    act("emptyAction", svc=[
        var("winnerName", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "alive"))))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "alive"), P("arg2", 1)])}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "alive", "playList.0": "players"}),
    act("createNotification", preset={"duration": 8, "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameOverHeader", C("arg1", "winnerName"), C("arg2", "gameNum")),
            "text": fmt("gameOverText", C("arg1", "winnerName")),
        }),
])

# End-of-game host vote — emeralds.json, hoisted the way willpower/switcheroo do it.
play_again_vote = group("Play again vote", [
    WIDGET_OFF,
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
    WIDGET_ON,
])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
], skip=[NOT(C("arg", "reset"))])

end_game = group("End game", [
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
    act("endClip"),
    act("emptyAction", svc=[
        var("gameNum", S("inc", C("arg", "gameNum"))),
        var("currentMinScore", S("getMinCurrentScore")),
    ]),
], check_win=True)

change_players = group("Change players", [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
], flags={"turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True})

game_loop = [
    tutorial_group,
    rematch_reset,
    setup_board,
    new_game,
    step_loop,
    game_over,
    play_again_vote,
    reset_scores,
    end_game,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
# Transitions fire only at the trailing group, i.e. between games: a joiner is
# dealt in at the next New game, a leaver's cards go back to the box (and are
# sorted into the Spring / Lock pools by the rematch reset).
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
    act("setImagesRow", preset={"maxHeight": 10, "images": ["transparent"]}),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": S(
            "formatString", C("format", "winnerHeaderFmt"), C("arg1", "winner"),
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
# no timers option: it would raise the 7 s NOPE window (Ankit 2026-10-05) to 10
game = review_apply(game, {'sound_first': True})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(CARDS["cards"]), "cards,", len(STRINGS), "strings")
