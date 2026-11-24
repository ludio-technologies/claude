#!/usr/bin/env python3
"""Build game_jsons/convoy.json — Convoy (Loot retheme).

Skeleton from the wave-3 Seed Round build (scripts/seed_round/gen_seed_round.py):
the validator-approved hoisted tutorial mixVote, host snippet, welcome
notification, Emeralds play-again vote + postGame winner, spectator
transitions, per-player rows in the central widget, real hands. Per-slot
decks that hold stacks follow Oxygen (counter cells).

Board (Ankit's play-test, 2026-10-05): SIX truck slots shared by everyone (nine until round 3), a [2,6] widget of pairs
  [trk_<k>, atk_<k>] - the truck (labelled with its owner's name) and the stack of crews / boss / chief
  played against it (inspectable, topped by a summary card: "Ann 🔴 3, Bo 🔵 2"). No control row: a turn
  is ONE playCards - a truck, a crew / boss / chief (then click the truck to attack), or the DRAW / DISCARD
  action cards dealt to whoever's turn it is. Collecting a truck, a boss and the chief each play a sound
  and an animation on the camera; the turn lines go to the history log. One game, no play-again vote.

Rules implemented (Loot, Reiner Knizia):
  * 6 cards each; one action per turn: draw, play a truck into your road,
    attack a truck with a crew card, play a boss on your own crew colour,
    play the police chief on your own truck, or (deck empty) discard a
    non-truck card.
  * One player per colour per truck; once you attack a truck you may only
    strengthen that colour there. The truck owner may attack their own truck.
  * Boss / chief beat every crew stack; the LATEST boss or chief wins.
  * Ownership resolves at the START of each player's turn: every truck whose
    current leader is that player is banked (unattacked own truck -> owner;
    strongest attacker -> attacker; ties stay in play).
  * The game ends when the draw pile is empty and a player has played their
    last card. Trucks left on the road are discarded; trucks left in hand
    cost their value. Most cargo money wins.

  python3 scripts/convoy/gen_convoy.py
  python3 documentation/validate_game_json.py game_jsons/convoy.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "convoy_images.json")))
OUT = os.path.join(REPO, "game_jsons", "convoy.json")

HAND_SIZE = 6
MAX_PLAYERS = 6           # 3-6 players (Ankit 2026-10-05)
MIN_PLAYERS = 3
PLAY_SECONDS = 30
TARGET_SECONDS = 20
DISCARD_SECONDS = 20
TURN_CAP = 220            # safety: a game also ends after this many turns
LAYOUT_PERCENT = 55

COLOURS = ["red", "blue", "green", "yellow"]
COLOUR_NAMES = {"red": "Red", "blue": "Blue", "green": "Green", "yellow": "Yellow"}
COLOUR_NAMES5 = ["Red", "Blue", "Green", "Yellow", "Police"]
TRUCK_COUNTS = {2: 5, 3: 6, 4: 5, 5: 5, 6: 2, 7: 1, 8: 1}
N_TRUCKS = sum(TRUCK_COUNTS.values())
TRUCK_NAMES = [f"truck_{i}" for i in range(1, N_TRUCKS + 1)]
CREW_NAMES = {c: [f"{c}_{k}" for k in range(1, 13)] for c in COLOURS}
BOSS_NAMES = {c: [f"boss_{c}"] for c in COLOURS}
CHIEF_NAMES = ["chief"]

N_SLOTS = 6               # trucks on the road at once, shared by everyone (Ankit 2026-10-05: six, not nine)
SLOT_KEYS = [str(k) for k in range(N_SLOTS)]
WIDGET_DECKS = [d for k in SLOT_KEYS for d in (f"trk_{k}", f"atk_{k}")]     # [3,6]: truck + its attack pile
SLOT_COLOUR_KEYS = [f"{key}_{c}" for key in SLOT_KEYS for c in COLOURS]
DECK_SLOT = {f"trk_{key}": key for key in SLOT_KEYS}                        # only the truck is clicked
ACTION_NAMES = ["act_draw", "act_discard"]
COLOUR_EMOJI = {"red": "❤️", "blue": "💙", "green": "💚", "yellow": "💛"}   # hearts render in Ludio (Ankit 2026-10-05)
EFFECTS = ["collect", "boss", "chief"] + [f"attack_{c}" for c in COLOURS]
DECK_ALERT_AT = 10        # a notification when the draw pile is down to this many (and one at half)
SOUND_LENGTHS = json.load(open(os.path.join(REPO, "scripts", "sound_lengths.json")))


def effect_delay(alias):
    secs = SOUND_LENGTHS.get("https://res.cloudinary.com/liars-club/video/upload/audio/convoy/%s.mp3" % alias, 1)
    return max(1, min(3, round(secs)))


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


def ident(template, *args):
    return S("formatString", P("format", template), *args)


def trk_deck(key_param):
    return ident("trk_($1)", key_param)


def atk_deck(key_param):
    return ident("atk_($1)", key_param)


def concat2(a, b):
    return S("concat", a, b)


def bool_int(cond_sel):
    return if_else(X("condition", cond_sel), P("thenValue", 1), P("elseValue", 0))


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Convoy!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Convoy",
    "tut1Text": "You run a delivery company - and so does everyone else. <b>Delivery trucks</b> carry cargo worth $2 to $8. Send them down the road to bank the money, and hijack the other players' trucks with <b>rival crews</b> in four colours. Most cargo money when the deck runs out wins. Everyone starts with 6 cards.",
    "tut2Header": "Your turn: one action",
    "tut2Text": "On your turn you get a <b>DRAW</b> card and a <b>DISCARD</b> card in your hand. Play ONE card: a <b>truck</b> sends it down the road, a <b>crew</b>, <b>boss</b> or the <b>police chief</b> attacks a truck (then click the truck), or <b>DRAW</b> takes a card. Once the draw pile is empty there is nothing to draw: <b>DISCARD</b> lets you throw away one crew, boss or chief instead - never a truck - to empty your hand.",
    "tut3Header": "Hijacking a truck",
    "tut3Text": "A crew card attacks a truck with its <b>strength</b>. Each colour on a truck belongs to <b>one player</b>: the first attacker picks any colour, later attackers must use a colour nobody has used on that truck, and once you are attacking a truck you can only add crews of <b>your</b> colour there. The strongest colour leads; ties lead nobody. The truck's owner may attack their own truck to keep it.",
    "tut4Header": "Bosses and the police chief",
    "tut4Text": "A <b>boss</b> beats every crew stack, but can only be played on a truck where you already have crews of that colour. The <b>police chief</b> also beats everything and goes on your own truck, no crews needed. If several bosses or the chief land on one truck, the <b>last one played</b> wins.",
    "tut5Header": "Banking trucks",
    "tut5Text": "At the <b>start of your turn</b> you collect every truck you currently lead: your own truck that nobody attacked, or any truck where your colour (or your boss or chief) is on top. A truck's money goes into your bank - your score. <br/><b>The end:</b> the game ends when BOTH are true - the draw pile is empty AND a player has no cards left in hand. So once the pile runs out, race to empty your hand: play your trucks, and DISCARD the crews, bosses and chief you can't use. Trucks still in your <b>hand</b> at the end cost you their value.",
    "gameHeader": "Convoy ($1)",
    "gameText": "<b>($1)</b> takes the first turn. ($2) cards in the draw pile, 6 in every hand.",
    "turnQuestion": "($1), your turn: play a truck, a crew, a boss or the chief - or DRAW.",
    "turnQuestionDiscard": "($1), your turn: play a card - or DISCARD a crew, boss or chief (the draw pile is empty).",
    "summaryLine": "($1) ($2) ($3)",
    "halfDeckHeader": "Half the deck is gone",
    "halfDeckText": "($1) cards left in the draw pile.",
    "tenLeftHeader": "Only ($1) cards left!",
    "tenLeftText": "The draw pile is almost empty - the game ends soon after it runs out.",
    "summaryBoss": "BOSS",
    "summaryChief": "👮 CHIEF",
    "colourEmoji": COLOUR_EMOJI,
    "turnHeader": "($1)'s turn",
    "captureHeader": "($1) collects",
    "throughLine": "<b>($1)</b>'s $($2) truck gets through unchallenged.",
    "defendLine": "<b>($1)</b> holds on to their own $($2) truck with ($3).",
    "hijackLine": "<b>($1)</b> hijacks ($2)'s $($3) truck with ($4).",
    "colourForce": "($1) ($2)",
    "bossForce": "the ($1) boss",
    "chiefForce": "the police chief",
    "discardQuestion": "($1), pick a crew, boss or chief to discard.",
    "targetQuestionCrew": "($1), which truck does your ($2) crew attack? Click the truck.",
    "targetQuestionBoss": "($1), which truck does your ($2) boss join? Click the truck.",
    "targetQuestionChief": "($1), which of your trucks does the police chief escort? Click the truck.",
    "passHeader": "($1) passes",
    "passText": "No legal move: nothing to draw, no room on the road and nothing to discard.",
    "truckLine": "<b>($1)</b> sends a $($2) truck down the road.",
    "crewLine": "<b>($1)</b> attacks ($2)'s $($3) truck with a ($4) crew of strength ($5).",
    "bossLine": "<b>($1)</b> drops the ($2) boss on ($3)'s $($4) truck!",
    "chiefLine": "<b>($1)</b> puts the police chief on their own $($2) truck.",
    "discardLine": "<b>($1)</b> discards ($2).",
    "noSuffix": "",
    "emptyLabel": "",
    "endHeaderDeck": "Last delivery!",
    "endHeaderCap": "The roads close!",
    "endTextDeck": "The draw pile is empty and ($1) is out of cards. Trucks still on the road are lost; trucks still in hand cost their value.",
    "endTextCap": "Nobody can move any more. Trucks still on the road are lost; trucks still in hand cost their value.",
    "resultsHeader": "Final accounts",
    "resultsText": "($1)",
    "playerLineNoHand": "<b>($1)</b>: $($2).",
    "playerLineHand": "<b>($1)</b>: -$($2) for trucks left in hand, now $($3).",
    "clipTitle": "Convoy",
    "winnerHeaderFmt": "($1) ($2)!",
    "winsWord": "wins",
    "shareWinWord": "share the win",
    "colourNames": COLOUR_NAMES,
    "colourNames5": COLOUR_NAMES5,
}


# ── gameInitOptions ─────────────────────────────────────────────────────────
images = {
    "banner": {"url": IMG["banner"]},
    "wallpaper": {"url": IMG["wallpaper"]},
# Light board + black text: the widget textColor also colours the selectCentralWidgetDeck
# prompt, which the engine draws in a grey box (Ankit, 2026-09-27).
    "board": {"url": IMG["board"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:F1EEE6/")},
    "cardback": {"url": IMG["cardback"]},
    "blank": {"url": IMG["blank"]},
    "empty_truck": {"url": IMG["empty_truck"]},
    "empty_atk": {"url": IMG["empty_atk"]},
    "act_draw": {"url": IMG["act_draw"]},
    "act_discard": {"url": IMG["act_discard"]},
    "chief": {"url": IMG["chief"]},
    "truck_8": {"url": IMG["truck_8"]},
    "truck_3": {"url": IMG["truck_3"]},
    "crew_red_3": {"url": IMG["crew_red_3"]},
    "crew_blue_4": {"url": IMG["crew_blue_4"]},
    "boss_green": {"url": IMG["boss_green"]},
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}

game_init = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": MIN_PLAYERS,
    "maxPlayers": MAX_PLAYERS,
    "preferredPlayersQnt": [4, 5],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 20,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Rival delivery companies sharing one road.",
                "color": "#9a6a00", "roles": ["player"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Dispatcher",
                "description": "Send trucks down the road, hijack everyone else's, and bank the most cargo.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True,
            "isRequired": True,
        }
    ],
    "rolesPreset": {},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/convoy/winner.json",
        # gen_convoy_media.py: LottieFiles picks for collecting a truck, a boss and the police chief
        **{e: "https://res.cloudinary.com/liars-club/raw/upload/animations/convoy/%s.json" % e for e in EFFECTS},
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "draw": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            "cash": "https://res.cloudinary.com/liars-club/video/upload/audio/bubbles.mp3",
            "attack": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            # CC0 Freesound picks (gen_convoy_media.py): cash register, evil laugh, police siren
            **{e: "https://res.cloudinary.com/liars-club/video/upload/audio/convoy/%s.mp3" % e for e in EFFECTS},
            # the "these are about to be yours" build-up before collecting: a truck driving past, 2 s
            # (gen_convoy_media.py; Ankit 2026-10-05 round 3 - replaces the drum roll)
            "drive": "https://res.cloudinary.com/liars-club/video/upload/audio/convoy/drive.mp3",
        }
    },
}

visual_settings = {
    # the hand strip matches the board (Ankit 2026-10-05: it was plain white)
    "cardHandBackgroundImage": IMG["board"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:F1EEE6/"),
    "backgroundColor": "#2b2f3a",
    "textColor": "#f4f1e8",
    "borderColor": "#f0c430",
    "increaseHandHeight": True,      # bigger cards now the road is two rows (Ankit 2026-10-05)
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
    var("maxTurns", TURN_CAP),
    var("passStreak", 0),
    var("seq", 0),
    var("playAgain", True),
    var("reset", False),
    var("colours", COLOURS),
    var("truckNames", TRUCK_NAMES),
    var("noDiscard", TRUCK_NAMES + ACTION_NAMES),
    var("chiefNames", CHIEF_NAMES),
    var("slotKeys", SLOT_KEYS),
    var("slotColourKeys", SLOT_COLOUR_KEYS),
    var("deckSlot", DECK_SLOT),
    var("widgetDecks", WIDGET_DECKS),
    var("actionNames", ACTION_NAMES),
    var("slotOwner", {}),
    var("sumOn", {}),
    var("emptyList", []),
    var("noneKey", "none"),
    var("tVal", {}),
    var("atkBy", {}),
    var("atkStr", {}),
    var("trumpSeq", {}),
    var("chiefSeq", {}),
    var("tgtCrew", {}),
    var("tgtBoss", {}),
    var("tgtChief", []),
    var("tgtDecks", []),
    var("legalCrew", {}),
    var("legalBoss", {}),
    var("clickDecks", []),
    var("legalNames", []),
    var("handNames", []),
    var("captureLines", ""),
    var("playerLines", ""),
    var("deckStart", 0),
    var("halfMark", 0),
    var("halfShown", True),
    var("tenShown", True),
    var("winners", []),
]
for c in COLOURS:
    init_svc.append(var(f"crewNames_{c}", CREW_NAMES[c]))
    init_svc.append(var(f"bossNames_{c}", BOSS_NAMES[c]))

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
LAYOUT = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createDeck", preset={"name": "convoy_cards", "set": "all", "customName": "supply"}),
    act("createDeck", preset={"name": "convoy_cards", "set": "actions", "customName": "actionPile"}),
    # off the board: the draw pile and the discards (Ankit 2026-10-05: no need to see them)
    act("createCustomDeck", preset={"name": "deck", "facedown": True, "cardback": "cardback"}),
    act("createCustomDeck", preset={"name": "discard"}),
    act("createCustomDeck", preset={"name": "trash"}),
] + [
    a for k in SLOT_KEYS for a in (
        act("createCustomDeck", preset={"name": f"trk_{k}", "public": True, "enlargeOnHover": True,
                                        "emptyImage": "empty_truck"}),
        act("createCustomDeck", preset={"name": f"atk_{k}", "public": True, "inspectDeck": True,
                                        "enlargeOnHover": True, "emptyImage": "empty_atk"}),
    )
] + [
    act("createCustomDeck", preset={"name": "played"}),
    act("moveCards", preset={"type": "deck", "from": "supply", "to": "deck", "facedown": True}),
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    SHOW_SCORE,
    SHOW_HAND,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
REPEAT_SLOTS = {"qnt": N_SLOTS}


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
    tut("tut2Header", "tut2Text", images=["act_draw", "act_discard"]),
    tut("tut3Header", "tut3Text", images=["truck_8", "crew_red_3", "crew_blue_4"], duration=20),
    tut("tut4Header", "tut4Text", images=["boss_green", "chief"], duration=18),
    tut("tut5Header", "tut5Text", image="truck_3", duration=24),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

# Six truck slots for everyone (Ankit 2026-10-05): rows of [truck, attack pile] pairs, built once.
setup_board = group("Setup board", [
    LAYOUT,
    act("createGenericCardWidget",
        preset={"dimensions": [N_SLOTS // 3, 6], "ratio": "0.77", "cardback": "cardback", "backgroundImage": "board",
                "textColor": "black"},
        cached_={"decks": "widgetDecks"}),
], skip=SKIP_AFTER_FIRST_LOOP)

start_clip = group("Start recording", [
    act("startClip", cached_={"title": "clipTitle"}, svc=[var("recordingInProgress", True)]),
], skip=SKIP_AFTER_FIRST_LOOP)

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
], skip=[NOT(C("arg", "reset"))])


def dict_of(keys_var, length, item):
    if isinstance(length, int):
        return S("createDict", C("keys", keys_var), X("values", S("createItemList", P("length", length), P("item", item))))
    return S("createDict", C("keys", keys_var), X("values", S("createItemList", C("length", length), P("item", item))))


new_game = group("New game", [
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", C("arg1", "starterIdx"), C("arg2", "numPlayers"))),
        var("starter", player_at(C("index", "turnIdx"))),
        var("turnCount", 0),
        var("passStreak", 0),
        var("seq", 0),
        var("tVal", dict_of("slotKeys", N_SLOTS, 0)),
        var("chiefSeq", dict_of("slotKeys", N_SLOTS, 0)),
        var("slotOwner", dict_of("slotKeys", N_SLOTS, "")),
        var("sumOn", dict_of("slotKeys", N_SLOTS, False)),
        var("atkBy", dict_of("slotColourKeys", len(SLOT_COLOUR_KEYS), "")),
        var("atkStr", dict_of("slotColourKeys", len(SLOT_COLOUR_KEYS), 0)),
        var("trumpSeq", dict_of("slotColourKeys", len(SLOT_COLOUR_KEYS), 0)),
        var("playerLines", ""),
    ]),
    act("shuffleDeck", preset={"deck": "deck"}),
    act("dealDeck", preset={"deck": "deck", "qnt": HAND_SIZE, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
    act("emptyAction", svc=[
        var("deckStart", deck_len(P("deck", "deck"))),
        var("halfMark", S("integerDivide", C("arg1", "deckStart"), P("arg2", 2))),
        var("halfShown", False),
        var("tenShown", False),
    ]),
])

announce = group("Announce game", [
    act("createNotification", preset={"duration": 5}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameHeader", C("arg1", "round")),
            "text": fmt("gameText", X("arg1", name_of(C("id", "starter"))), X("arg2", deck_len(P("deck", "deck")))),
        }),
])


def safe_name(var_name):
    """The player's name, or "" when the id is "" - getPlayerNamesByIds on an empty list never fails."""
    return S("listToString", X("list", S("getPlayerNamesByIds", X("ids", if_else(
        X("condition", eq(C("arg1", var_name), P("arg2", ""))), C("thenValue", "emptyList"),
        X("elseValue", one_list(C("arg1", var_name))))))))


def summary_entries():
    """sumText = "Ann 🔴 3, Bo 🔵 BOSS, Cy 👮 CHIEF" for the slot in `key` (Super Dark's comma-joined summary)."""
    e = []
    for c in COLOURS:
        e.append(var(f"sl_{c}", if_else(
            X("condition", eq(C("arg1", f"by_{c}"), P("arg2", ""))), C("thenValue", "emptyList"),
            X("elseValue", one_list(X("arg1", fmt("summaryLine", X("arg1", safe_name(f"by_{c}")),
                                                  P("arg2", COLOUR_EMOJI[c]),
                                                  X("arg3", if_else(X("condition", gt(C("arg1", f"ts_{c}"), P("arg2", 0))),
                                                                    C("thenValue", "summaryBoss"),
                                                                    C("elseValue", f"st_{c}"))))))))))
    e.append(var("sl_chief", if_else(X("condition", gt(C("arg1", "cs"), P("arg2", 0))),
                                     X("thenValue", one_list(X("arg1", ident("($1) ($2)", X("arg1", safe_name("sOwner")),
                                                                            C("arg2", "summaryChief"))))),
                                     C("elseValue", "emptyList"))))
    parts = C("list1", "sl_red")
    for c in COLOURS[1:] + ["chief"]:
        parts = X("list1", S("concat", parts, C("list2", f"sl_{c}")))
    e.append(var("sumText", S("listToString", X("list", parts["value"]) if parts["type"] == "computed" else parts,
                              P("delimiter", ", "))))
    return e


# ── per-slot leader computation (shared by the resolution pass and relabelling)
def slot_state_svc():
    """Entries reading the state of slot `key` into flat vars and computing its leader.

    Sets: sVal, hasTruck, sRow, sOwner, kRed.., byRed.., stRed.., tsRed.., cs,
    trumps, maxT, tIdx, trumpBy, strs, maxS, sIdx, nMax, strBy, leader,
    leaderIds, leaderName, forceText, labelText.
    """
    e = [
        var("sVal", obj_get("tVal", C("value", "key"), 0)),
        var("hasTruck", gt(C("arg1", "sVal"), P("arg2", 0))),
        var("sOwner", obj_get("slotOwner", C("value", "key"), "")),
    ]
    for c in COLOURS:
        e.append(var(f"k_{c}", ident("($1)_($2)", C("arg1", "key"), P("arg2", c))))
    for c in COLOURS:
        e.append(var(f"by_{c}", obj_get("atkBy", C("value", f"k_{c}"), "")))
        e.append(var(f"st_{c}", obj_get("atkStr", C("value", f"k_{c}"), 0)))
        e.append(var(f"ts_{c}", obj_get("trumpSeq", C("value", f"k_{c}"), 0)))
    e += [
        var("cs", obj_get("chiefSeq", C("value", "key"), 0)),
        var("trumps", S("createList", *[C(f"arg{i + 1}", f"ts_{c}") for i, c in enumerate(COLOURS)], C("arg5", "cs"))),
        var("maxT", S("maxValue", C("list", "trumps"))),
        var("tIdx", S("indexOf", C("list", "trumps"), C("element", "maxT"))),
        var("byList", S("createList", *[C(f"arg{i + 1}", f"by_{c}") for i, c in enumerate(COLOURS)], C("arg5", "sOwner"))),
        var("trumpBy", S("selectElement", C("list", "byList"), C("index", "tIdx"))),
        var("strs", S("createList", *[C(f"arg{i + 1}", f"st_{c}") for i, c in enumerate(COLOURS)])),
        var("maxS", S("maxValue", C("list", "strs"))),
        var("sIdx", S("indexOf", C("list", "strs"), C("element", "maxS"))),
        var("nMax", S("add", *[X(f"arg{i + 1}", bool_int(eq(C("arg1", f"st_{c}"), C("arg2", "maxS"))))
                             for i, c in enumerate(COLOURS)])),
        var("strBy", S("selectElement", C("list", "byList"), C("index", "sIdx"))),
        var("hasTrump", gt(C("arg1", "maxT"), P("arg2", 0))),
        var("noAttack", eq(C("arg1", "maxS"), P("arg2", 0))),
        var("soleMax", eq(C("arg1", "nMax"), P("arg2", 1))),
        var("leader", if_else(C("condition", "hasTrump"), C("thenValue", "trumpBy"),
                              X("elseValue", if_else(C("condition", "noAttack"), C("thenValue", "sOwner"),
                                                     X("elseValue", if_else(C("condition", "soleMax"),
                                                                            C("thenValue", "strBy"),
                                                                            P("elseValue", ""))))))),
        var("leaderIds", if_else(X("condition", neq(C("arg1", "leader"), P("arg2", ""))),
                                 X("thenValue", one_list(C("arg1", "leader"))), C("elseValue", "emptyList"))),
        var("leaderName", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "leaderIds"))))),
        var("trumpColour", S("selectElement", C("list", "colourNames5"), C("index", "tIdx"))),
        var("strColour", S("selectElement", C("list", "colourNames5"), C("index", "sIdx"))),
        var("isChief", eq(C("arg1", "tIdx"), P("arg2", 4))),
        var("forceText", if_else(C("condition", "hasTrump"),
                                 X("thenValue", if_else(C("condition", "isChief"), C("thenValue", "chiefForce"),
                                                        X("elseValue", fmt("bossForce", C("arg1", "trumpColour"))))),
                                 X("elseValue", fmt("colourForce", C("arg1", "strColour"), C("arg2", "maxS"))))),
    ]
    return e


# ── turn loop ───────────────────────────────────────────────────────────────
turn_setup = group("Turn setup", [
    act("emptyAction", svc=[
        var("currentPlayer", player_at(C("index", "turnIdx"))),
        var("pIdx", cached("turnIdx")),
        var("currentName", name_of(C("id", "currentPlayer"))),
        var("currentList", one_list(C("arg1", "currentPlayer"))),
        var("turnCount", S("inc", C("arg", "turnCount"))),
        var("captureLines", ""),
        var("nCaptured", 0),
        var("nWill", 0),
        var("freeSlot", -1),
        var("tgtChief", []),
        var("tgtCrew", S("createDict", C("keys", "colours"), X("values", S("createItemList", P("length", 4), P("item", []))))),
        var("tgtBoss", S("createDict", C("keys", "colours"), X("values", S("createItemList", P("length", 4), P("item", []))))),
        var("legalCrew", S("createDict", C("keys", "colours"), X("values", S("createItemList", P("length", 4), P("item", False))))),
        var("legalBoss", S("createDict", C("keys", "colours"), X("values", S("createItemList", P("length", 4), P("item", False))))),
        var("legalChief", False),
        var("doDraw", False),
        var("doPlay", False),
        var("doDiscard", False),
        var("playedName", ""),
        var("canAct", False),
        var("isTruck", False),
        var("isCrew", False),
        var("isBoss", False),
        var("isChiefCard", False),
        var("playedType", ""),
        var("playedSuit", ""),
        var("playedVal", 0),
        var("playedStr", 0),
        var("playedLabel", ""),
        var("turnLine", ""),
        var("suffixLine", ""),
    ]),
    act("highlightPlayers", preset={"color": "red"}, computed={"listOfPlayers": one_list(C("arg1", "currentPlayer"))}),
])

# Start of turn: every truck the current player leads is banked.
# the trucks about to be yours light up first, to a truck driving past (Ankit 2026-10-05) - then they are collected
spot_captures = group("Spot captures", [
    act("emptyAction", svc=[
        var("key", S("selectElement", C("list", "slotKeys"), C("index", "repeatIndex"))),
        var("trkDeck", trk_deck(C("arg1", "key"))),
        var("atkDeck", atk_deck(C("arg1", "key"))),
    ] + slot_state_svc() + [
        var("willCapture", AND(C("a", "hasTruck"), X("b", eq(C("arg1", "leader"), C("arg2", "currentPlayer"))))),
        var("nWill", S("add", C("arg1", "nWill"),
                       X("arg2", if_else(C("condition", "willCapture"), P("thenValue", 1), P("elseValue", 0))))),
    ]),
    act("highlightDecks", preset={"color": "gold"},
        computed={"decks": S("createList", C("arg1", "trkDeck"), C("arg2", "atkDeck"))},
        skip=[NOT(C("arg", "willCapture"))]),
], repeat=REPEAT_SLOTS)

capture_sting = group("Capture sting", [
    # waits for the truck to pass before anything moves
    act("emptyAction", preset={"sounds.list": ["soundboard.drive"], "sounds.waitForSoundEnd": True},
        cached_={"playList.0": "players"}),
], skip=[eq(C("arg1", "nWill"), P("arg2", 0))])

resolve = group("Collect trucks", [
    act("emptyAction", svc=[
        var("key", S("selectElement", C("list", "slotKeys"), C("index", "repeatIndex"))),
        var("trkDeck", trk_deck(C("arg1", "key"))),
        var("atkDeck", atk_deck(C("arg1", "key"))),
        var("atkN", deck_len(C("deck", "atkDeck"))),
    ] + slot_state_svc() + [
        var("captured", AND(C("a", "hasTruck"), X("b", eq(C("arg1", "leader"), C("arg2", "currentPlayer"))))),
        var("ownerName", safe_name("sOwner")),
        var("isMine", eq(C("arg1", "sOwner"), C("arg2", "currentPlayer"))),
        var("captureLine", if_else(
            X("condition", AND(X("a", NOT(C("arg", "hasTrump"))), C("b", "noAttack"))),
            X("thenValue", fmt("throughLine", C("arg1", "currentName"), C("arg2", "sVal"))),
            X("elseValue", if_else(C("condition", "isMine"),
                                   X("thenValue", fmt("defendLine", C("arg1", "currentName"), C("arg2", "sVal"), C("arg3", "forceText"))),
                                   X("elseValue", fmt("hijackLine", C("arg1", "currentName"), C("arg2", "ownerName"),
                                                      C("arg3", "sVal"), C("arg4", "forceText"))))))),
        var("captureLines", if_else(C("condition", "captured"),
                                    X("thenValue", ident("($1)($2)<br/>", C("arg1", "captureLines"), C("arg2", "captureLine"))),
                                    C("elseValue", "captureLines"))),
        var("nCaptured", S("add", C("arg1", "nCaptured"),
                           X("arg2", if_else(C("condition", "captured"), P("thenValue", 1), P("elseValue", 0))))),
        var("tVal", obj_set("tVal", C("fieldName", "key"),
                            X("value", if_else(C("condition", "captured"), P("thenValue", 0), C("elseValue", "sVal"))))),
        var("chiefSeq", obj_set("chiefSeq", C("fieldName", "key"),
                                X("value", if_else(C("condition", "captured"), P("thenValue", 0), C("elseValue", "cs"))))),
        var("slotOwner", obj_set("slotOwner", C("fieldName", "key"),
                                 X("value", if_else(C("condition", "captured"), P("thenValue", ""), C("elseValue", "sOwner"))))),
        var("sumOn", obj_set("sumOn", C("fieldName", "key"),
                             X("value", if_else(C("condition", "captured"), P("thenValue", False),
                                                X("elseValue", obj_get("sumOn", C("value", "key"), False)))))),
    ] + [
        e for c in COLOURS for e in (
            var("atkBy", obj_set("atkBy", C("fieldName", f"k_{c}"),
                                 X("value", if_else(C("condition", "captured"), P("thenValue", ""), C("elseValue", f"by_{c}"))))),
            var("atkStr", obj_set("atkStr", C("fieldName", f"k_{c}"),
                                  X("value", if_else(C("condition", "captured"), P("thenValue", 0), C("elseValue", f"st_{c}"))))),
            var("trumpSeq", obj_set("trumpSeq", C("fieldName", f"k_{c}"),
                                    X("value", if_else(C("condition", "captured"), P("thenValue", 0), C("elseValue", f"ts_{c}"))))),
        )
    ]),
    # a collected truck leaves the table for the hidden discards (its value is already in the score); no
    # videobox decks (Ankit 2026-10-05 round 3: they served no purpose)
    act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "trkDeck"},
        skip=[NOT(C("arg", "captured"))]),
    act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "atkDeck"},
        skip=[NOT(C("arg", "captured")), eq(C("arg1", "atkN"), P("arg2", 0))]),
    act("updateScore", computed={"scores": score_entry(
        ["list", "delta"], [X("arg1", one_list(C("arg1", "currentPlayer"))), C("arg2", "sVal")])},
        skip=[NOT(C("arg", "captured"))]),
    act("setDeckLabel", cached_={"deck": "trkDeck", "label": "emptyLabel"}, skip=[NOT(C("arg", "captured"))]),
    act("removeHighlightDecks", computed={"decks": S("createList", C("arg1", "trkDeck"), C("arg2", "atkDeck"))},
        skip=[NOT(C("arg", "captured"))]),
], repeat=REPEAT_SLOTS)

capture_report = group("Capture report", [
    act("emptyAction", preset={"sounds.list": ["soundboard.collect"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
    act("animateBox", preset={"animation": "collect", "delay": effect_delay("collect")},
        cached_={"userIds": "currentList"}),
    act("createNotification", preset={"duration": 1, "isAnnounceOnly": True},
        cached_={"to": "players", "text": "captureLines"},
        computed={"header": fmt("captureHeader", C("arg1", "currentName"))}),
], skip=[eq(C("arg1", "nCaptured"), P("arg2", 0))])


# Which trucks may the current player attack, with which colour; where may a
# boss or the chief go; is there a free lane in their own row.
def legal_entries():
    e = [
        var("key", S("selectElement", C("list", "slotKeys"), C("index", "repeatIndex"))),
        var("trkDeck", trk_deck(C("arg1", "key"))),
        var("sVal", obj_get("tVal", C("value", "key"), 0)),
        var("hasTruck", gt(C("arg1", "sVal"), P("arg2", 0))),
        var("isMyRow", eq(X("arg1", obj_get("slotOwner", C("value", "key"), "")), C("arg2", "currentPlayer"))),
        # only the truck itself is clicked (Ankit 2026-10-05); the crews then land on the pile beside it
        var("bothDecks", one_list(C("arg1", "trkDeck"))),
    ]
    for c in COLOURS:
        e.append(var(f"k_{c}", ident("($1)_($2)", C("arg1", "key"), P("arg2", c))))
        e.append(var(f"by_{c}", obj_get("atkBy", C("value", f"k_{c}"), "")))
        e.append(var(f"mine_{c}", eq(C("arg1", f"by_{c}"), C("arg2", "currentPlayer"))))
        e.append(var(f"free_{c}", eq(C("arg1", f"by_{c}"), P("arg2", ""))))
    e.append(var("mineHere", OR(*[C(f"arg{i + 1}", f"mine_{c}") for i, c in enumerate(COLOURS)])))
    e.append(var("notMineHere", NOT(C("arg", "mineHere"))))
    for c in COLOURS:
        e.append(var(f"okCrew_{c}", AND(C("a", "hasTruck"),
                                         X("b", OR(C("a", f"mine_{c}"),
                                                   X("b", AND(C("a", f"free_{c}"), C("b", "notMineHere"))))))))
        e.append(var(f"okBoss_{c}", AND(C("a", "hasTruck"), C("b", f"mine_{c}"))))
        e.append(var("legalCrew", obj_set("legalCrew", P("fieldName", c),
                                          X("value", OR(X("a", obj_get("legalCrew", P("value", c), False)), C("b", f"okCrew_{c}"))))))
        e.append(var("legalBoss", obj_set("legalBoss", P("fieldName", c),
                                          X("value", OR(X("a", obj_get("legalBoss", P("value", c), False)), C("b", f"okBoss_{c}"))))))
        e.append(var("tgtCrew", obj_set("tgtCrew", P("fieldName", c),
                                        X("value", if_else(C("condition", f"okCrew_{c}"),
                                                           X("thenValue", concat2(X("list1", obj_get("tgtCrew", P("value", c), [])), C("list2", "bothDecks"))),
                                                           X("elseValue", obj_get("tgtCrew", P("value", c), [])))))))
        e.append(var("tgtBoss", obj_set("tgtBoss", P("fieldName", c),
                                        X("value", if_else(C("condition", f"okBoss_{c}"),
                                                           X("thenValue", concat2(X("list1", obj_get("tgtBoss", P("value", c), [])), C("list2", "bothDecks"))),
                                                           X("elseValue", obj_get("tgtBoss", P("value", c), [])))))))
    e += [
        var("okChief", AND(C("a", "hasTruck"), C("b", "isMyRow"))),
        var("legalChief", OR(C("a", "legalChief"), C("b", "okChief"))),
        var("tgtChief", if_else(C("condition", "okChief"),
                                X("thenValue", concat2(C("list1", "tgtChief"), C("list2", "bothDecks"))),
                                C("elseValue", "tgtChief"))),
        var("freeHere", AND(X("a", NOT(C("arg", "hasTruck"))), X("b", eq(C("arg1", "freeSlot"), P("arg2", -1))))),
        var("freeSlot", if_else(C("condition", "freeHere"), C("thenValue", "repeatIndex"), C("elseValue", "freeSlot"))),
    ]
    return e


scan_legal = group("Scan the road", [act("emptyAction", svc=legal_entries())], repeat=REPEAT_SLOTS)


def names_if(flag_sel, names_var):
    return if_else(flag_sel, C("thenValue", names_var), C("elseValue", "emptyList"))


legal_names_sel = names_if(X("condition", gte(C("arg1", "freeSlot"), P("arg2", 0))), "truckNames")
for c in COLOURS:
    legal_names_sel = concat2(X("list1", legal_names_sel),
                              X("list2", names_if(X("condition", obj_get("legalCrew", P("value", c), False)), f"crewNames_{c}")))
    legal_names_sel = concat2(X("list1", legal_names_sel),
                              X("list2", names_if(X("condition", obj_get("legalBoss", P("value", c), False)), f"bossNames_{c}")))
legal_names_sel = concat2(X("list1", legal_names_sel), X("list2", names_if(C("condition", "legalChief"), "chiefNames")))

options = group("Turn options", [
    act("emptyAction", svc=[
        var("deckN", deck_len(P("deck", "deck"))),
        var("canDraw", gt(C("arg1", "deckN"), P("arg2", 0))),
        var("legalNames", legal_names_sel),
        var("handNames", S("getObjectFieldList", X("list", S("playerHand", C("playerId", "currentPlayer"))), P("field", "name"))),
        var("playableNames", S("intersect", C("list1", "handNames"), C("list2", "legalNames"))),
        var("discardNames", S("listsSubtract", C("list1", "handNames"), C("list2", "truckNames"))),
        var("canDiscard", AND(X("a", NOT(C("arg", "canDraw"))),
                              X("b", gt(X("arg1", S("listLength", C("list", "discardNames"))), P("arg2", 0))))),
        # the hand's playable cards: the legal plays, plus DRAW (pile not empty) or DISCARD (pile empty)
        var("turnPlayable", concat2(
            C("list1", "playableNames"),
            X("list2", concat2(X("list1", if_else(C("condition", "canDraw"), P("thenValue", ["act_draw"]), C("elseValue", "emptyList"))),
                               X("list2", if_else(C("condition", "canDiscard"), P("thenValue", ["act_discard"]),
                                                  C("elseValue", "emptyList"))))))),
        var("canAct", gt(X("arg1", S("listLength", C("list", "turnPlayable"))), P("arg2", 0))),
        var("turnQ", if_else(C("condition", "canDraw"),
                             X("thenValue", fmt("turnQuestion", C("arg1", "currentName"))),
                             X("elseValue", fmt("turnQuestionDiscard", C("arg1", "currentName"))))),
        var("passStreak", if_else(C("condition", "canAct"), P("thenValue", 0), X("elseValue", S("inc", C("arg", "passStreak"))))),
    ]),
    # the turn's action cards join the hand (Ankit 2026-10-05: no button row)
    act("dealDeck", preset={"deck": "actionPile", "sortBy": "weight", "order": "asc"},
        cached_={"targets": "currentList"}, skip=[NOT(C("arg", "canAct"))]),
])

pass_turn = group("Pass", [
    act("createNotification", preset={"duration": 3},
        cached_={"to": "players", "text": "passText"},
        computed={"header": fmt("passHeader", C("arg1", "currentName"))}),
], skip=[cached("canAct")])

play_card = group("Play a card", [
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "target": "played",
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "playableInclude.cards": "turnPlayable", "notification": "turnQ"},
        computed={
            "playList.0": one_list(C("arg1", "currentPlayer")),
            "duration": connected_duration("currentPlayer", PLAY_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("lastCardPlayed", S("selectElement",
                                    X("list", obj_get("lastActionResult", P("value", "cards"), [])),
                                    P("index", 0))),
            var("playedName", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "name"))),
            var("playedType", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "type"))),
            var("playedSuit", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "suit"))),
            var("playedVal", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "value"))),
            var("playedStr", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "strength"))),
            var("playedLabel", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "label"))),
            var("doDraw", eq(C("arg1", "playedName"), P("arg2", "act_draw"))),
            var("doDiscard", eq(C("arg1", "playedName"), P("arg2", "act_discard"))),
            var("doPlay", NOT(X("arg", eq(C("arg1", "playedType"), P("arg2", "action"))))),
            var("isTruck", eq(C("arg1", "playedType"), P("arg2", "truck"))),
            var("isCrew", eq(C("arg1", "playedType"), P("arg2", "crew"))),
            var("isBoss", eq(C("arg1", "playedType"), P("arg2", "boss"))),
            var("isChiefCard", eq(C("arg1", "playedType"), P("arg2", "chief"))),
            var("playedColour", obj_get("colourNames", C("value", "playedSuit"), "")),
        ]),
    # an action card goes straight back to the pile; the other one leaves the hand at turn end
    act("moveCards", preset={"type": "deck", "from": "played", "to": "actionPile"}, skip=[cached("doPlay")]),
], skip=[NOT(C("arg", "canAct"))])

draw_card = group("Draw", [
    act("dealDeck", preset={"deck": "deck", "qnt": 1, "sortBy": "weight", "order": "asc",
                            "sounds.list": ["soundboard.draw"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"},
        computed={"targets": one_list(C("arg1", "currentPlayer"))}),
], skip=[NOT(C("arg", "doDraw"))])

SKIP_NOT_PLAY = [NOT(C("arg", "doPlay"))]
SKIP_NOT_TRUCK_PLAY = [NOT(C("arg", "doPlay")), NOT(C("arg", "isTruck"))]
SKIP_NOT_ATTACK_PLAY = [NOT(C("arg", "doPlay")), cached("isTruck")]

place_truck = group("Send out a truck", [
    act("emptyAction", svc=[
        var("key", ident("($1)", C("arg1", "freeSlot"))),
        var("trkDeck", trk_deck(C("arg1", "key"))),
        var("tVal", obj_set("tVal", C("fieldName", "key"), C("value", "playedVal"))),
        var("slotOwner", obj_set("slotOwner", C("fieldName", "key"), C("value", "currentPlayer"))),
        var("turnLine", fmt("truckLine", C("arg1", "currentName"), C("arg2", "playedVal"))),
        var("suffixLine", cached("noSuffix")),
    ]),
    act("moveCards", preset={"type": "deck", "from": "played"}, cached_={"to": "trkDeck"}),
    # whose truck it is (Ankit 2026-10-05: no per-player rows)
    act("setDeckLabel", cached_={"deck": "trkDeck", "label": "currentName"}),
], skip=SKIP_NOT_TRUCK_PLAY)

pick_target = group("Pick a truck", [
    act("emptyAction", svc=[
        var("tgtDecks", if_else(C("condition", "isCrew"), X("thenValue", obj_get("tgtCrew", C("value", "playedSuit"), [])),
                                X("elseValue", if_else(C("condition", "isBoss"),
                                                       X("thenValue", obj_get("tgtBoss", C("value", "playedSuit"), [])),
                                                       C("elseValue", "tgtChief"))))),
        var("defaultTgt", S("selectElement", X("list", S("append", C("list", "tgtDecks"), P("element", "deck"))), P("index", 0))),
        var("targetQ", if_else(C("condition", "isCrew"),
                               X("thenValue", fmt("targetQuestionCrew", C("arg1", "currentName"), C("arg2", "playedColour"))),
                               X("elseValue", if_else(C("condition", "isBoss"),
                                                      X("thenValue", fmt("targetQuestionBoss", C("arg1", "currentName"), C("arg2", "playedColour"))),
                                                      X("elseValue", fmt("targetQuestionChief", C("arg1", "currentName"))))))),
    ]),
    act("selectCentralWidgetDeck",
        preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
        cached_={"decks": "tgtDecks", "defaultSelect": "defaultTgt", "question": "targetQ"},
        computed={
            "actors": one_list(C("arg1", "currentPlayer")),
            "playList.1": one_list(C("arg1", "currentPlayer")),
            "duration": connected_duration("currentPlayer", TARGET_SECONDS),
        },
        svc=[
            var("clickedTgt", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                C("value", "currentPlayer"), C("defaultValue", "defaultTgt"))),
            var("key", obj_get("deckSlot", C("value", "clickedTgt"), "0")),
            var("trkDeck", trk_deck(C("arg1", "key"))),
            var("atkDeck", atk_deck(C("arg1", "key"))),
            var("kPlayed", ident("($1)_($2)", C("arg1", "key"), C("arg2", "playedSuit"))),
            var("kWrite", if_else(C("condition", "isChiefCard"), C("thenValue", "noneKey"), C("elseValue", "kPlayed"))),
            var("seq", S("inc", C("arg", "seq"))),
            var("atkBy", obj_set("atkBy", C("fieldName", "kWrite"),
                                 X("value", if_else(C("condition", "isChiefCard"), P("thenValue", ""), C("elseValue", "currentPlayer"))))),
            var("atkStr", obj_set("atkStr", C("fieldName", "kWrite"),
                                  X("value", S("add", X("arg1", obj_get("atkStr", C("value", "kWrite"), 0)),
                                               X("arg2", if_else(C("condition", "isCrew"), C("thenValue", "playedStr"), P("elseValue", 0))))))),
            var("trumpSeq", obj_set("trumpSeq", C("fieldName", "kWrite"),
                                    X("value", if_else(C("condition", "isBoss"), C("thenValue", "seq"),
                                                       X("elseValue", obj_get("trumpSeq", C("value", "kWrite"), 0)))))),
            var("chiefSeq", obj_set("chiefSeq", C("fieldName", "key"),
                                    X("value", if_else(C("condition", "isChiefCard"), C("thenValue", "seq"),
                                                       X("elseValue", obj_get("chiefSeq", C("value", "key"), 0)))))),
        ]),
    act("moveCards", preset={"type": "deck", "from": "played"}, cached_={"to": "atkDeck"}),
    act("emptyAction", svc=slot_state_svc() + summary_entries() + [
        var("sumName", ident("sum_($1)", C("arg1", "key"))),
        var("sumWas", obj_get("sumOn", C("value", "key"), False)),
        var("sumOn", obj_set("sumOn", C("fieldName", "key"), P("value", True))),
        var("ownerName", safe_name("sOwner")),
        var("turnLine", if_else(C("condition", "isCrew"),
                                X("thenValue", fmt("crewLine", C("arg1", "currentName"), C("arg2", "ownerName"), C("arg3", "sVal"),
                                                   C("arg4", "playedColour"), C("arg5", "playedStr"))),
                                X("elseValue", if_else(C("condition", "isBoss"),
                                                       X("thenValue", fmt("bossLine", C("arg1", "currentName"), C("arg2", "playedColour"),
                                                                          C("arg3", "ownerName"), C("arg4", "sVal"))),
                                                       X("elseValue", fmt("chiefLine", C("arg1", "currentName"), C("arg2", "sVal"))))))),
        var("suffixLine", cached("noSuffix")),
    ]),
    # the summary card does the heavy lifting (Ankit 2026-10-05): the old one leaves, a new one goes on top
    act("moveCards", preset={"type": "deck", "to": "trash"},
        cached_={"from": "atkDeck"}, computed={"cardNames": one_list(C("arg1", "sumName"))},
        skip=[NOT(C("arg", "sumWas"))]),
    act("createCard", preset={"ratio": 0.77, "background": "black", "textColor": "white", "fontHeightPercentage": 9,
                              "facedown": False, "type": "summary"},
        cached_={"deck": "atkDeck", "name": "sumName", "cardText": "sumText"}),
    # an attack (Ankit 2026-10-05): the arrow from the attacker to the truck's owner, then the crew colour's sound
    # and the gloves in that colour on the attacker's camera
    act("drawArrows", preset={"duration": 1},     # Ankit 2026-10-05 round 3: 3 s lingered
        computed={"arrows": S("createDict", C("keys", "currentList"), X("values", one_list(X("arg1", one_list(C("arg1", "sOwner"))))))},
        skip=[eq(C("arg1", "sOwner"), C("arg2", "currentPlayer"))]),
    act("emptyAction", preset={"sounds.waitForSoundEnd": False}, cached_={"playList.0": "players"},
        computed={"sounds.list": one_list(X("arg1", S("formatString", P("format", "soundboard.attack_($1)"),
                                                      C("arg1", "playedSuit"))))},
        skip=[NOT(C("arg", "isCrew"))]),
    act("animateBox", preset={"delay": 1}, cached_={"userIds": "currentList"},
        computed={"animation": S("formatString", P("format", "attack_($1)"), C("arg1", "playedSuit"))},
        skip=[NOT(C("arg", "isCrew"))]),
    # a boss or the police chief: its sound and animation on the player's camera
    act("emptyAction", preset={"sounds.list": ["soundboard.boss"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, skip=[NOT(C("arg", "isBoss"))]),
    act("animateBox", preset={"animation": "boss", "delay": effect_delay("boss")}, cached_={"userIds": "currentList"},
        skip=[NOT(C("arg", "isBoss"))]),
    act("emptyAction", preset={"sounds.list": ["soundboard.chief"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}, skip=[NOT(C("arg", "isChiefCard"))]),
    act("animateBox", preset={"animation": "chief", "delay": effect_delay("chief")}, cached_={"userIds": "currentList"},
        skip=[NOT(C("arg", "isChiefCard"))]),
], skip=SKIP_NOT_ATTACK_PLAY)

discard_card = group("Discard", [
    act("playCards",
        preset={"oneClick": True, "playable": "availableCards", "target": "discard",
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actor": "currentPlayer", "playableExclude.cards": "noDiscard"},
        computed={
            "notification": fmt("discardQuestion", C("arg1", "currentName")),
            "playList.0": one_list(C("arg1", "currentPlayer")),
            "duration": connected_duration("currentPlayer", DISCARD_SECONDS),
        },
        post="playOneRandomCard",
        svc=[
            var("lastCardPlayed", S("selectElement",
                                    X("list", obj_get("lastActionResult", P("value", "cards"), [])),
                                    P("index", 0))),
            var("playedLabel", S("getCardField", C("cardId", "lastCardPlayed"), P("field", "label"))),
            var("turnLine", fmt("discardLine", C("arg1", "currentName"), C("arg2", "playedLabel"))),
            var("suffixLine", cached("noSuffix")),
        ]),
], skip=[NOT(C("arg", "doDiscard"))])

# the turn line goes to the history log only, silently (the board, the summary card and the boss / chief
# effects show the play; a sound here would cost a 2 s gap every turn)
summary = group("Turn summary", [
    act("createNotification",
        preset={"duration": 1, "isAnnounceOnly": True},
        cached_={"to": "players"},
        computed={
            "header": fmt("turnHeader", C("arg1", "currentName")),
            "text": ident("($1)($2)", C("arg1", "turnLine"), C("arg2", "suffixLine")),
        }),
], skip=[cached("doDraw"), NOT(C("arg", "canAct"))])

# the action cards leave the hand (the next player is dealt them)
turn_end = group("Turn end", [
    act("recallCards", preset={"deck": "actionPile", "type": "action"}, cached_={"targets": "currentList"}),
], skip=[NOT(C("arg", "canAct"))])

# progress through the deck (Ankit 2026-10-05): once at half, once at 10 cards left
deck_alerts = group("Deck milestones", [
    act("emptyAction", svc=[
        var("deckN", deck_len(P("deck", "deck"))),
        var("showHalf", AND(X("a", NOT(C("arg", "halfShown"))), X("b", S("lessThanOrEqual", C("arg1", "deckN"), C("arg2", "halfMark"))),
                            X("c", gt(C("arg1", "deckN"), P("arg2", DECK_ALERT_AT))))),
        var("showTen", AND(X("a", NOT(C("arg", "tenShown"))), X("b", S("lessThanOrEqual", C("arg1", "deckN"), P("arg2", DECK_ALERT_AT))))),
    ]),
    act("createNotification", preset={"duration": 4}, cached_={"to": "players", "header": "halfDeckHeader"},
        computed={"text": fmt("halfDeckText", C("arg1", "deckN"))}, skip=[NOT(C("arg", "showHalf"))]),
    act("createNotification", preset={"duration": 4}, cached_={"to": "players", "text": "tenLeftText"},
        computed={"header": fmt("tenLeftHeader", C("arg1", "deckN"))}, skip=[NOT(C("arg", "showTen"))]),
    act("emptyAction", svc=[
        var("halfShown", OR(C("a", "halfShown"), C("b", "showHalf"))),
        var("tenShown", OR(C("a", "tenShown"), C("b", "showTen"))),
    ]),
])

advance = group("Advance turn", [
    act("removeAllHighlights"),
    act("emptyAction", svc=[
        var("deckN", deck_len(P("deck", "deck"))),
        var("handN", S("listLength", X("list", S("playerHand", C("playerId", "currentPlayer"))))),
        var("wentOut", AND(X("a", eq(C("arg1", "deckN"), P("arg2", 0))), X("b", eq(C("arg1", "handN"), P("arg2", 0))))),
        var("stalled", OR(X("a", gte(C("arg1", "turnCount"), C("arg2", "maxTurns"))),
                          X("b", gte(C("arg1", "passStreak"), C("arg2", "numPlayers"))))),
        var("lastName", cached("currentName")),
        var("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        var("isActionLoop", AND(X("a", NOT(C("arg", "wentOut"))), X("b", NOT(C("arg", "stalled"))))),
    ]),
])

hand_counts = group("Hand counts", [
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(X("arg1", player_at(C("index", "repeatIndex"))))),
         X("arg2", S("listLength", X("list", S("playerHand", X("playerId", player_at(C("index", "repeatIndex"))))))),
         P("arg3", True)])}),
], repeat=REPEAT_PLAYERS)

turn_loop = [turn_setup, spot_captures, capture_sting, resolve, capture_report, scan_legal, options, pass_turn, play_card, draw_card,
             place_truck, pick_target, discard_card, summary, turn_end, hand_counts, deck_alerts, advance]

# ── game end ────────────────────────────────────────────────────────────────
game_over = group("Game over", [
    act("createNotification", preset={"duration": 5}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": if_else(C("condition", "wentOut"), C("thenValue", "endHeaderDeck"), C("elseValue", "endHeaderCap")),
            "text": if_else(C("condition", "wentOut"),
                            X("thenValue", fmt("endTextDeck", C("arg1", "lastName"))),
                            C("elseValue", "endTextCap")),
        }),
])

clear_road = group("Clear the road", [
    act("emptyAction", svc=[
        var("key", S("selectElement", C("list", "slotKeys"), C("index", "repeatIndex"))),
        var("trkDeck", trk_deck(C("arg1", "key"))),
        var("atkDeck", atk_deck(C("arg1", "key"))),
        var("trkN", deck_len(C("deck", "trkDeck"))),
        var("atkN", deck_len(C("deck", "atkDeck"))),
    ]),
    act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "trkDeck"},
        skip=eq(C("arg1", "trkN"), P("arg2", 0))),
    act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "atkDeck"},
        skip=eq(C("arg1", "atkN"), P("arg2", 0))),
    act("setDeckLabel", cached_={"deck": "trkDeck", "label": "emptyLabel"}),
], repeat={"qnt": N_SLOTS})

hand_penalty = group("Trucks left in hand", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("handVals", S("getObjectFieldList", X("list", S("playerHand", C("playerId", "p"))), P("field", "value"))),
        var("handLoss", S("sumAllElementsList", X("list", S("append", C("list", "handVals"), P("element", 0))))),
        var("hasLoss", gt(C("arg1", "handLoss"), P("arg2", 0))),
    ]),
    act("updateScore", computed={"scores": score_entry(
        ["list", "delta"], [X("arg1", one_list(C("arg1", "p"))), X("arg2", S("negate", C("arg", "handLoss")))])},
        skip=[NOT(C("arg", "hasLoss"))]),
    act("emptyAction", svc=[
        var("pScore", S("getPlayerScore", C("playerId", "p"))),
        var("pLine", if_else(C("condition", "hasLoss"),
                             X("thenValue", fmt("playerLineHand", X("arg1", name_of(C("id", "p"))), C("arg2", "handLoss"), C("arg3", "pScore"))),
                             X("elseValue", fmt("playerLineNoHand", X("arg1", name_of(C("id", "p"))), C("arg2", "pScore"))))),
        var("playerLines", ident("($1)($2)<br/>", C("arg1", "playerLines"), C("arg2", "pLine"))),
    ]),
    act("recallCards", preset={"deck": "deck"}, computed={"targets": one_list(C("arg1", "p"))}),
], repeat=REPEAT_PLAYERS)

results = group("Final accounts", [
    act("emptyAction", svc=[var("winners", S("getPlayersWithMaxScore"))]),
    act("createNotification",
        preset={"duration": 12, "sounds.list": ["soundboard.cash"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "resultsHeader", "image": "bannerImg"},
        computed={"text": fmt("resultsText", C("arg1", "playerLines"))}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "winners", "playList.0": "players"}),
    act("moveCards", preset={"type": "deck", "from": "discard", "to": "deck", "facedown": True},
        skip=eq(X("arg1", deck_len(P("deck", "discard"))), P("arg2", 0))),
])

# one game (Ankit 2026-10-05: it lasts 15-30 minutes - no rounds, no play-again vote)
end_round = group("End game", [
    act("emptyAction", svc=[var("playAgain", False)]),
], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    setup_board,
    start_clip,
    new_game,
    announce,
    hand_counts,
    turn_loop,
    game_over,
    clear_road,
    hand_penalty,
    results,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
# Fire only at the end-of-loop group: hands, road and banks are already back
# in the deck, and the next "Setup board" rebuilds the widget for the roster.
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
