#!/usr/bin/env python3
"""Generate game_jsons/big_catch.json — Big Catch (retheme of Coyote).
3–8 players, 3 mins/round, social deduction / filler / push your luck.

Every captain gets one catch card face-DOWN in their videobox — chalked on the
hull for everyone else to read, invisible to the owner. One more card sits
hidden in the hold. Each player is privately told (and shown) every OTHER
player's card, and the same "you can see" line is repeated inside their own
private bid prompts. Clockwise, each captain either raises the bid on the
fleet's TOTAL catch (createInput type:number) or calls "Too high!"
(createVote). Before raising, a captain may spend a peek to look at the hold.
On a call, every hull flips, the specials resolve ("?" draws a replacement,
"x0" zeroes the biggest positive card) and the cards are summed: total < bid →
the bidder loses a life, otherwise the caller does. 3 lives each; no lives = out
of the voyage; the last captain afloat scores +1. A voyage ends with the
Emeralds host vote (play again / reset / done).

Per BUILD_BRIEF: "everyone sees your card but you" is delivered by private
notifications (Not My Problem / Expired pattern) plus the private prompts —
NOT by label inspectors, because no shipped game sets labelInspectors on a
videobox deck (they are only proven on widget custom decks: Enigma prod).

  python3 scripts/big_catch/gen_big_catch.py
  python3 documentation/validate_game_json.py game_jsons/big_catch.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json (the validator checks those
verbatim, modulo hoisted strings and cosmetic colours). Skeleton and DSL follow
scripts/turing_test/gen_turing_test.py; deck / videobox / turn-loop handling
follows scripts/expired/gen_expired.py.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "big_catch.json")
ASSETS_JSON = os.path.join(HERE, "big_catch_assets.json")
CARDS_JSON = os.path.join(ROOT, "game_jsons", "big_catch_cards.json")

LIVES = 3                 # lives per captain per voyage (Coyote: 3 Peek cards)
PEEKS = 2                 # open-eye peeks at the start (Coyote: 2 open, 1 closed)
CHOOSE_SECONDS = 25       # raise / call / peek vote
BID_SECONDS = 30          # typing a bid
SEE_SECONDS = 9           # the private "cards on the water" card
REVEAL_SECONDS = 8   # the cards + a one-line verdict (no summary text: Ankit, 2026-09-27)
BID_CAP = 150             # a bid at or above this forces the next captain to call
NO_BID = -999             # createInput sentinel for "no answer"

# ---------------------------------------------------------------- palette
BG = "#0C3652"            # deep sea
TEXT = "#F8F1E1"          # cream
BORDER = "#DEAA48"        # brass
TURN_HIGHLIGHT = "red"
LOSER_HIGHLIGHT = "#C43C34"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
AUDIO = "https://res.cloudinary.com/liars-club/video/upload/audio"


# ---------------------------------------------------------------- selector DSL
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, var):
    return {"name": name, "type": "cached", "value": var}


def X(name, selector):
    return {"name": name, "type": "computed", "value": selector}


def S(selector, *params):
    d = {"selector": selector}
    if params:
        d["params"] = list(params)
    return d


def cached(var):
    return S("getCachedValue", P("name", var))


def svc(*entries):
    return [{"name": n, "value": v} for n, v in entries]


def act(key, preset=None, cached_=None, computed=None, skip=None, post=None, save=None):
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
    if save:
        a["saveValueInCache"] = save
    return a


def empty(*entries, **kw):
    return act("emptyAction", skip=kw.get("skip"), preset=kw.get("preset"),
               cached_=kw.get("cached_"), save=svc(*entries) if entries else None)


def notif(preset=None, cached_=None, computed=None, skip=None, save=None):
    return act("createNotification", preset=preset, cached_=cached_, computed=computed, skip=skip, save=save)


def group(name, actions, **kw):
    g = {"name": name}
    for k in ("turnPlayersToSpectators", "turnSpectatorsToPlayers", "skipCondition",
              "repeat", "parallel", "checkWinCondition"):
        if k in kw:
            g[k] = kw[k]
    g["actions"] = actions
    return g


def length(var):
    return S("listLength", C("list", var))


def one_list(param):
    return S("createList", param)


def name_of(param):
    return S("getPlayerNameById", param)


def names_of(var):
    return S("listToString", X("list", S("getPlayerNamesByIds", C("ids", var))))


def NOT(x):
    return S("logicalNOT", x)


def OR(*xs):
    return S("logicalOR", *xs)


def AND(*xs):
    return S("logicalAND", *xs)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def lte(a, b):
    return S("lessThanOrEqual", a, b)


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def obj_get(obj, key_param, default_param):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default_param)


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def field(obj_param, name):
    return S("getObjectField", obj_param, P("field", name))


def top_card(deck):
    return sel_at(X("list", S("getDeckCards", P("deck", deck))), P("index", 0))


def deck_len(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


def videobox_of(player_param):
    return S("formatString", P("format", "videobox_($1)"), player_param)


def connected_duration(actor_var, secs):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", actor_var))),
             P("thenValue", secs), P("elseValue", 1))


def score_entry(list_param, key, value_param, second=False):
    keys = ["list", key] + (["secondScore"] if second else [])
    vals = [list_param, value_param] + ([P("arg3", True)] if second else [])
    return S("createDict", P("keys", keys), X("values", S("createList", *vals)))


def update_score(entries, skip=None):
    a = {"key": "updateScore"}
    if skip is not None:
        a["skipCondition"] = skip
    a["payload"] = {"computed": {"scores": S("createList", *[
        X("arg%d" % (i + 1), e) for i, e in enumerate(entries)])}}
    return a


def sound(alias):
    return {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard." + alias]}


def readable(list_selector):
    return S("listToString", X("list", list_selector), P("readable", True))


def by_dict(list_param, dict_var):
    return S("listByDictionary", list_param, C("dict", dict_var))


def others_of(var):
    """alive minus [var] — the players whose cards `var` can see."""
    return S("listsSubtract", C("list1", "alive"), X("list2", one_list(C("arg1", var))))


# ---------------------------------------------------------------- standard kit
def load_kit():
    enigma = json.load(open(os.path.join(TEMPLATES, "enigma.json")))
    emeralds = json.load(open(os.path.join(TEMPLATES, "emeralds.json")))
    mix = next(a for a in enigma["beforeLoopActions"] if a.get("key") == "createMixVote")

    def flat(gl):
        for g in gl:
            if isinstance(g, list):
                yield from flat(g)
            else:
                yield g
    play_again = None
    for g in flat(emeralds["gameLoop"]):
        for a in g["actions"]:
            if a.get("key") == "createVote" and "Reset scores" in json.dumps(a):
                play_again = a
    post = next(a for a in emeralds["postGameActions"] if a.get("key") == "createNotification")
    return mix, play_again, post


def tutorial_vote(mix):
    """Enigma's tutorial createMixVote with title/question/targets/options hoisted
    to strings (the validator strips exactly these before its verbatim compare).
    Colours are dropped so visualSettings applies."""
    v = json.loads(json.dumps(mix))
    preset = v["payload"]["preset"]
    for k in ("borderColor", "backgroundColor", "textColor", "poll.targets", "pollVoteTargetsOptions"):
        preset.pop(k, None)
    v["payload"]["cached"] = {
        "actors": "host",
        "point.targets": "players",
        "point.answersQuantity": "numPlayers",
        "title": "tutorialModeTitle",
        "poll.targets": "everybodyNobodyTargets",
        "pollVoteTargetsOptions": "everybodyNobodyOptions",
    }
    v["payload"]["computed"]["question"]["params"][0] = C("format", "fmtWhoNeedsTutorial")
    v["payload"] = {"preset": v["payload"]["preset"], "cached": v["payload"]["cached"],
                    "computed": v["payload"]["computed"]}
    return v


def play_again_vote(ref):
    v = json.loads(json.dumps(ref))
    preset = v["payload"]["preset"]
    for k in ("title", "targets", "pollVoteTargetsOptions", "question",
              "backgroundColor", "borderColor", "textColor"):
        preset.pop(k, None)
    v["payload"]["cached"] = {
        "actors": "host",
        "title": "playAgainTitle",
        "question": "playAgainQuestion",
        "targets": "resetScoresKeepScoresTargets",
        "pollVoteTargetsOptions": "keepScoresResetScoresOptions",
    }
    return v


def post_game_notification(ref):
    v = json.loads(json.dumps(ref))
    preset = v["payload"]["preset"]
    for k in ("backgroundColor", "borderColor", "textColor"):
        preset.pop(k, None)
    preset["duration"] = 10
    header = v["payload"]["computed"]["header"]
    header["params"][0] = C("format", "fmtWinnerLine")
    arg2 = header["params"][2]["value"]           # the wins / share-the-win ifElse
    arg2["params"][1] = C("thenValue", "winsWord")
    arg2["params"][2] = C("elseValue", "shareWinWord")
    return v


# ---------------------------------------------------------------- strings
def build_strings():
    like = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
    dislike = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Big Catch!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Big Catch!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Big Catch",
        "tut1Text": "Every round each captain gets one <b>catch card</b>, chalked on their hull for the whole fleet to read - <b>except you</b>. You will be told and shown everyone else's card; yours stays a mystery. Cards run from -10 (capsized) to 20 fish, plus two specials. One more card sits hidden in the hold.",
        "tut2Header": "Bidding",
        "tut2Text": "The first captain bids what they think the <b>whole fleet's catch</b> adds up to - every hull, including their own, plus the hold. Then, clockwise, each captain must either <b>raise</b> the bid or call <b>Too high!</b>",
        "tut3Header": "Too high!",
        "tut3Text": "When someone calls, every hull flips and the cards are added up.<br/>Total <b>lower</b> than the bid: the bidder overbid and <b>loses a life</b>.<br/>Total <b>equal or higher</b>: the caller was wrong and <b>loses a life</b>.<br/>The loser opens the next round.",
        "tut4Header": "Specials and peeks",
        "tut4Text": "The <b>Mystery Crate</b> is swapped for a fresh card from the sea at the reveal. <b>The One That Got Away</b> makes the biggest positive catch count 0.<br/>Before raising you may spend a <b>peek</b> to see the hidden hold card - you start with 2, and winning a challenge earns one back.",
        "tut5Header": "Last captain afloat",
        "tut5Text": "Everyone starts a voyage with <b>3 lives</b>. No lives left means you are out of the voyage. The last captain afloat lands the Big Catch and scores <b>+1</b>. Then the host decides whether to sail again.",
        # voyage + round flow
        "fmtVoyageHeader": "Voyage ($1) sets sail!",
        "fmtVoyageText": "Every captain starts with <b>($1) lives</b> and <b>($2) peeks</b>. Lose a challenge, lose a life. The last captain afloat lands the catch.",
        "fmtVoyageClip": "Big Catch - voyage ($1)",
        "fmtSeeHeader": "Round ($1): the nets are in",
        "fmtSeeText": "You cannot see your own hull. Chalked on the other boats: <b>($1)</b>.<br/>Plus one hidden crate in the hold. The bid is for the total of every hull (yours too) and the hold.",
        "fmtCardLine": "($1): ($2)",
        # choosing
        "chooseTitle": "Your move",
        "fmtChooseQuestion": "The bid is ($1) by ($2). You can see: ($3). Raise the bid, or call it Too high!",
        "fmtChoosePeekQuestion": "The bid is ($1) by ($2). You can see: ($3). Raise the bid, call it Too high!, or spend a peek to see the hold first (you have ($4)) - after a peek you must raise.",
        "raiseCallTargets": ["Raise", "Too high!"],
        "raiseCallPeekTargets": ["Raise", "Too high!", "Peek at the hold"],
        "raiseCallOptions": {
            "Raise": opt(like, "green"),
            "Too high!": opt(dislike, "red"),
            "Peek at the hold": opt(like, "blue"),
        },
        "peekHeader": "You peek into the hold",
        "fmtPeekText": "The hidden crate holds: <b>($1)</b>. Nobody else knows. Now you must raise the bid.",
        # bidding
        "raiseTitle": "Raise the bid",
        "fmtRaiseQuestion": "($1), the bid is ($2). You can see: ($3). Type your bid for the fleet's total catch (every hull, yours included, plus the hold). It must be higher than ($2) - anything lower becomes ($2) plus one.",
        "fmtOpenQuestion": "($1), you open the bidding. You can see: ($2). Type your estimate of the fleet's total catch - every hull, yours included, plus the hidden hold card.",
        "fmtBidHeader": "($1) bids ($2)",
        "fmtCallHeader": "($1) calls: Too high!",
        # reveal
        "fmtRevealBidderLoses": "Total catch ($1) - ($2) overbid!",
        "fmtRevealCallerLoses": "Total catch ($1) - ($2) called it wrong!",
        "fmtRevealText": "On the water: ($1).<br/>In the hold: <b>($2)</b>.($3)($4)<br/>The bid was <b>($5)</b> by ($6). <b>($7) loses a life</b>($8)",
        "fmtMysteryText": "<br/>The Mystery Crate drew <b>($1)</b>.",
        "fmtGotAwayText": "<br/>The One That Got Away: the biggest catch (($1)) counts 0.",
        "emptyText": "",
        "outText": " - and is out of the voyage!",
        "stayText": ".",
        # voyage end
        "fmtChampionHeader": "($1) is the last captain afloat!",
        "noChampionHeader": "The fleet has scattered!",
        "fmtChampionText": "Voyage ($1) is over. ($2) lands the Big Catch: +1.",
        "livesFormat": "($1) lives",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to sail another voyage?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(like, "green"),
            "Reset scores": opt(like, "blue"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        "fmtWinnerLine": "($1) ($2)!",
        "winsWord": "wins",
        "shareWinWord": "share the win",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
    }


# ---------------------------------------------------------------- game
def build_game(assets, cards, kit):
    mix, play_again_ref, post_ref = kit

    images = {
        "banner": {"url": assets["banner"]},
        "wallpaper": {"url": assets["wallpaper"]},
        "cardback": {"url": assets["cardback"]},
        "winner": {"url": WINNER_GIF},
    }
    # one alias per CARD NAME so createNotification.images can list cards by name
    for card in cards:
        images[card["name"]] = {"url": card["image"]}

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 3,
        "maxPlayers": 8,
        "preferredPlayersQnt": [4, 5, 6],
        "showImageRowOnSmallScreen": False,
        "minExtraRoles": 0,
        "maxExtraRoles": 0,
        "timePerRound": 3,
        "notChangeLayoutAfterGame": True,
        "teams": {
            "all": {"id": "all", "name": "Captains",
                    "description": "Every captain bids on the fleet's total catch - without seeing their own.",
                    "color": BORDER, "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Captain",
                          "description": "Read the other hulls, bid on the fleet's total catch, and call Too high! when someone overbids.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isDefaultRole": True, "isRequired": True},
        ],
        "rolesPreset": {},
        "images": images,
        "animations": {
            "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/big_catch/winner.json",
        },
        "soundboard": {"default": {
            "reminder": AUDIO + "/reminder.mp4",
            "bid": AUDIO + "/other/swap.mp3",
            "call": AUDIO + "/bubbles.mp3",
            "reveal": AUDIO + "/forsee.mp3",
            "failure": AUDIO + "/avalon/sounds/failure.mp3",
            "clap": AUDIO + "/polite_clap.mp3",
        }},
        "strings": {"Default": build_strings()},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
    show_lives = act("showScore", preset={"secondScore": True, "order": "highest"},
                     cached_={"from": "players", "to": "players", "format": "livesFormat"})
    # no central widget: the cameras sit in a ring, which also reads as the clockwise bidding order
    layout = act("changeLayout", preset={"type": "ANNULUS"})
    videobox_decks = act("createVideoboxDecks", preset={"facedown": True, "cardback": "cardback"},
                         cached_={"players": "players"})

    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("tutorial", False),
            ("maxLives", LIVES),
            ("startPeeks", PEEKS),
            ("bidCap", BID_CAP),
            ("voyage", 0),
            ("hand", 0),
            ("newVoyage", True),
            ("voyageOver", False),
            ("starterIdx", 0),
            ("turnIdx", 0),
            ("alive", []),
            ("numAlive", 0),
            ("playTypes", []),
            ("lives", {}),
            ("peeks", {}),
            ("bid", 0),
            ("hasBid", False),
            ("bidder", ""),
            ("bidderName", ""),
            ("caller", ""),
            ("callerName", ""),
            ("called", False),
            ("loser", ""),
        ),
        empty(
            ("cardNameOf", {}),
            ("cardLabelOf", {}),
            ("cardValOf", {}),
            ("cardTypeOf", {}),
            ("lineOf", {}),
            ("seenTextOf", {}),
            ("seenTextIdx", {}),
            ("seenImagesIdx", {}),
            ("host", host_snippet),
        ),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        layout,
        videobox_decks,
        act("createDeck", preset={"name": "big_catch_cards", "set": "all", "customName": "supply"}),
        act("createCustomDeck", preset={"name": "sea", "facedown": True, "cardback": "cardback"}),
        act("createCustomDeck", preset={"name": "hold", "facedown": True, "cardback": "cardback"}),
        act("moveCards", preset={"type": "deck", "from": "supply", "to": "sea", "facedown": True}),
        show_score,
        show_lives,
    ]

    # ---------------------------------------------------------------- loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 16}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 14, "images": ["n15", "n2_1"]}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 16, "image": "n_m5"}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 16, "images": ["sp_q", "sp_max0"]}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 12, "image": "winner"}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    voyage_start = group("Voyage start", [
        empty(
            ("voyage", S("inc", C("arg", "voyage"))),
            ("lives", S("createDict", C("keys", "players"),
                        X("values", S("createItemList", C("length", "numPlayers"), C("item", "maxLives"))))),
            ("peeks", S("createDict", C("keys", "players"),
                        X("values", S("createItemList", C("length", "numPlayers"), C("item", "startPeeks"))))),
            ("newVoyage", False),
            ("voyageOver", False),
            ("turnIdx", S("remainder", C("arg1", "starterIdx"), C("arg2", "numPlayers"))),
            ("loser", ""),
        ),
        update_score([score_entry(C("arg1", "players"), "score", C("arg2", "maxLives"), second=True)]),
        act("startClip", computed={"title": fmt("fmtVoyageClip", C("arg1", "voyage"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "image": "bannerImg"},
              computed={"header": fmt("fmtVoyageHeader", C("arg1", "voyage")),
                        "text": fmt("fmtVoyageText", C("arg1", "maxLives"), C("arg2", "startPeeks"))}),
    ], skipCondition=[NOT(C("arg", "newVoyage"))])

    hand_start = group("Round start", [
        empty(
            ("hand", S("inc", C("arg", "hand"))),
            # captains with lives left, in seating order (drops anyone who left the call)
            ("alive", S("intersect", C("list1", "players"),
                        X("list2", S("getObjectKeysWithPositiveValue", C("data", "lives"))))),
            ("numAlive", length("alive")),
            ("voyageOver", lte(C("arg1", "numAlive"), P("arg2", 1))),
            ("turnIdx", S("remainder", C("arg1", "turnIdx"), C("arg2", "numPlayers"))),
            ("bid", 0),
            ("hasBid", False),
            ("bidder", ""),
            ("bidderName", ""),
            ("caller", ""),
            ("callerName", ""),
            ("called", False),
            ("cardNameOf", {}),
            ("cardLabelOf", {}),
            ("cardValOf", {}),
            ("cardTypeOf", {}),
            ("lineOf", {}),
            ("seenTextOf", {}),
            ("seenTextIdx", {}),
            ("seenImagesIdx", {}),
        ),
        act("shuffleDeck", preset={"deck": "sea"}),
    ])

    skip_over = [cached("voyageOver")]

    deal = group("Deal", [
        empty(
            ("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
            ("pAlive", S("contains", C("list", "alive"), C("element", "p"))),
            ("topCard", top_card("sea")),
            ("topName", field(C("obj", "topCard"), "name")),
            ("topLabel", field(C("obj", "topCard"), "label")),
            ("topVal", field(C("obj", "topCard"), "value")),
            ("topType", field(C("obj", "topCard"), "type")),
        ),
        # only captains still afloat get a card (split from the read above so no
        # dict write happens for a dead captain — setCachedObjectFieldValue is not
        # guarded by ifElse because both branches are evaluated eagerly)
        empty(
            ("cardNameOf", obj_set("cardNameOf", C("fieldName", "p"), C("value", "topName"))),
            ("cardLabelOf", obj_set("cardLabelOf", C("fieldName", "p"), C("value", "topLabel"))),
            ("cardValOf", obj_set("cardValOf", C("fieldName", "p"), C("value", "topVal"))),
            ("cardTypeOf", obj_set("cardTypeOf", C("fieldName", "p"), C("value", "topType"))),
            ("lineOf", obj_set("lineOf", C("fieldName", "p"),
                               X("value", fmt("fmtCardLine", X("arg1", name_of(C("id", "p"))), C("arg2", "topLabel"))))),
            skip=[NOT(C("arg", "pAlive"))],
        ),
        act("moveCards", preset={"type": "deck", "from": "sea", "qnt": 1, "facedown": True},
            computed={"to": videobox_of(C("arg1", "p")), "cardNames": one_list(C("arg1", "topName"))},
            skip=[NOT(C("arg", "pAlive"))]),
    ], repeat={"qnt": cached("numPlayers")}, skipCondition=skip_over)

    hold = group("Hold", [
        empty(
            ("holdCard", top_card("sea")),
            ("holdName", field(C("obj", "holdCard"), "name")),
            ("holdLabel", field(C("obj", "holdCard"), "label")),
            ("holdVal", field(C("obj", "holdCard"), "value")),
            ("holdType", field(C("obj", "holdCard"), "type")),
        ),
        act("moveCards", preset={"type": "deck", "from": "sea", "to": "hold", "qnt": 1, "facedown": True},
            computed={"cardNames": one_list(C("arg1", "holdName"))}),
    ], skipCondition=skip_over)

    # What each captain can see, precomputed per player (keyed by id for the bid
    # prompts, by seat index for the parallel notification below, which must not
    # write to the cache).
    prepare_views = group("Prepare views", [
        empty(
            ("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
            ("pOthers", others_of("p")),
            ("pSeen", readable(by_dict(C("list", "pOthers"), "lineOf"))),
            ("seenTextOf", obj_set("seenTextOf", C("fieldName", "p"), C("value", "pSeen"))),
            ("seenTextIdx", obj_set("seenTextIdx", C("fieldName", "repeatIndex"), C("value", "pSeen"))),
            ("seenImagesIdx", obj_set("seenImagesIdx", C("fieldName", "repeatIndex"),
                                      X("value", by_dict(C("list", "pOthers"), "cardNameOf")))),
        ),
    ], repeat={"qnt": cached("numPlayers")}, skipCondition=skip_over)

    see_cards = group("Cards on the water", [
        notif(preset={"duration": SEE_SECONDS},
              computed={
                  "to": one_list(X("arg1", sel_at(C("list", "players"), C("index", "spaIndex")))),
                  "header": fmt("fmtSeeHeader", C("arg1", "hand")),
                  "text": fmt("fmtSeeText", X("arg1", obj_get("seenTextIdx", C("value", "spaIndex"), C("defaultValue", "emptyText")))),
                  "images": obj_get("seenImagesIdx", C("value", "spaIndex"), P("defaultValue", [])),
              },
              skip=[cached("voyageOver"),
                    NOT(X("arg", S("contains", C("list", "alive"),
                                   X("element", sel_at(C("list", "players"), C("index", "spaIndex"))))))]),
    ], parallel={"type": "smart", "qnt": cached("numPlayers")})

    # ---------------------------------------------------------------- bidding loop
    raise_str = "raiseCallTargets.0"
    call_str = "raiseCallTargets.1"
    peek_str = "raiseCallPeekTargets.2"
    is_raise = eq(C("arg1", "choice"), C("arg2", raise_str))
    is_call = eq(C("arg1", "choice"), C("arg2", call_str))
    is_peek = eq(C("arg1", "choice"), C("arg2", peek_str))
    not_alive = NOT(C("arg", "curAlive"))

    turn_setup = group("Turn setup", [
        empty(
            ("cur", sel_at(C("list", "players"), C("index", "turnIdx"))),
            ("curName", name_of(C("id", "cur"))),
            ("curList", one_list(C("arg1", "cur"))),
            ("curAlive", S("contains", C("list", "alive"), C("element", "cur"))),
            ("curPeeks", obj_get("peeks", C("value", "cur"), P("defaultValue", 0))),
            ("canPeek", AND(C("arg1", "hasBid"), X("arg2", gte(C("arg1", "curPeeks"), P("arg2", 1))))),
            ("mustCall", gte(C("arg1", "bid"), C("arg2", "bidCap"))),
            ("seenText", obj_get("seenTextOf", C("value", "cur"), C("defaultValue", "emptyText"))),
            # no vote for the opening bid (must raise) or once the cap is hit (must call)
            ("choice", S("ifElse", C("condition", "mustCall"), C("thenValue", call_str), C("elseValue", raise_str))),
            ("voteTargets", S("ifElse", C("condition", "canPeek"),
                              C("thenValue", "raiseCallPeekTargets"), C("elseValue", "raiseCallTargets"))),
            ("chooseQuestion", S("ifElse", C("condition", "canPeek"),
                                 X("thenValue", fmt("fmtChoosePeekQuestion", C("arg1", "bid"), C("arg2", "bidderName"),
                                                    C("arg3", "seenText"), C("arg4", "curPeeks"))),
                                 X("elseValue", fmt("fmtChooseQuestion", C("arg1", "bid"), C("arg2", "bidderName"),
                                                    C("arg3", "seenText"))))),
        ),
    ], skipCondition=skip_over)

    choose = group("Raise or call", [
        act("highlightPlayers", preset={"color": TURN_HIGHLIGHT}, cached_={"listOfPlayers": "curList"}),
        act("createVote",
            preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                    "oneClick": True, "private": True, "allowRevoting": False,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"actors": "curList", "playList.1": "curList", "title": "chooseTitle",
                     "question": "chooseQuestion", "targets": "voteTargets",
                     "pollVoteTargetsOptions": "raiseCallOptions"},
            computed={"duration": connected_duration("cur", CHOOSE_SECONDS)},
            save=svc(
                ("choiceList", cached("lastActionResult.voteResult")),
                # no answer in time = the captain calls
                ("choice", sel_at(X("list", S("append", C("list", "choiceList"), C("element", call_str))),
                                  P("index", 0))),
            )),
    ], skipCondition=[cached("voyageOver"), not_alive, NOT(C("arg", "hasBid")), cached("mustCall")])

    peek = group("Peek", [
        empty(
            ("curPeeks", S("dec", C("arg", "curPeeks"))),
            ("peeks", obj_set("peeks", C("fieldName", "cur"), C("value", "curPeeks"))),
        ),
        notif(preset={"duration": 6},
              cached_={"to": "curList", "header": "peekHeader", "image": "holdName"},
              computed={"text": fmt("fmtPeekText", C("arg1", "holdLabel"))},
              save=svc(("choice", cached(raise_str)))),
    ], skipCondition=[cached("voyageOver"), not_alive, NOT(X("arg", is_peek))])

    raise_bid = group("Raise", [
        act("highlightPlayers", preset={"color": TURN_HIGHLIGHT}, cached_={"listOfPlayers": "curList"}),
        act("createInput",
            preset={"type": "number", "terminationCondition": "get_all_values", "scope": "player",
                    "private": True, "defaultValue": NO_BID, "vertical": True,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"actors": "curList", "playList.1": "curList", "title": "raiseTitle"},
            computed={
                "question": S("ifElse", C("condition", "hasBid"),
                              X("thenValue", fmt("fmtRaiseQuestion", C("arg1", "curName"), C("arg2", "bid"), C("arg3", "seenText"))),
                              X("elseValue", fmt("fmtOpenQuestion", C("arg1", "curName"), C("arg2", "seenText")))),
                "duration": connected_duration("cur", BID_SECONDS),
            },
            save=svc(
                ("rawBid", obj_get("lastActionResult", C("value", "cur"), P("defaultValue", NO_BID))),
                # round() also coerces a numeric string; a bid that does not beat the
                # current one (or no answer at all) becomes the minimum legal raise
                ("rawNum", S("round", C("arg", "rawBid"))),
                ("bid", S("ifElse", X("condition", gt(C("arg1", "rawNum"), C("arg2", "bid"))),
                          C("thenValue", "rawNum"), X("elseValue", S("inc", C("arg", "bid"))))),
                ("bidder", cached("cur")),
                ("bidderName", cached("curName")),
                ("hasBid", True),
            )),
        notif(preset=dict({"duration": 3}, **sound("bid")),
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtBidHeader", C("arg1", "curName"), C("arg2", "bid"))}),
    ], skipCondition=[cached("voyageOver"), not_alive, NOT(X("arg", is_raise))])

    call = group("Call", [
        empty(
            ("caller", cached("cur")),
            ("callerName", cached("curName")),
            ("called", True),
        ),
        notif(preset=dict({"duration": 3}, **sound("call")),
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtCallHeader", C("arg1", "curName"))}),
    ], skipCondition=[cached("voyageOver"), not_alive, NOT(X("arg", is_call))])

    advance = group("Advance", [
        act("removeAllHighlights"),
        empty(
            ("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
            ("isActionLoop", AND(X("arg1", NOT(C("arg", "called"))), X("arg2", NOT(C("arg", "voyageOver"))))),
        ),
    ])

    bidding_loop = [turn_setup, choose, peek, raise_bid, call, advance]

    # ---------------------------------------------------------------- reveal
    flip = group("Flip the hulls", [
        empty(("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
              ("pAlive", S("contains", C("list", "alive"), C("element", "p")))),
        act("flipOverTopCard", preset={"delay": 0.4}, computed={"deck": videobox_of(C("arg1", "p"))},
            skip=[NOT(C("arg", "pAlive"))]),
    ], repeat={"qnt": cached("numPlayers")}, skipCondition=skip_over)

    q_in_play = OR(X("arg1", S("contains", C("list", "playTypes"), P("element", "question"))),
                   X("arg2", eq(C("arg1", "holdType"), P("arg2", "question"))))
    max0_base = OR(X("arg1", S("contains", C("list", "playTypes"), P("element", "max0"))),
                   X("arg2", eq(C("arg1", "holdType"), P("arg2", "max0"))))

    resolve = group("Resolve", [
        empty(
            ("playNames", by_dict(C("list", "alive"), "cardNameOf")),
            ("playVals", by_dict(C("list", "alive"), "cardValOf")),
            ("playTypes", by_dict(C("list", "alive"), "cardTypeOf")),
            ("playLines", readable(by_dict(C("list", "alive"), "lineOf"))),
            ("qInPlay", q_in_play),
            # the Mystery Crate's replacement is the next card of the sea (drawn only if needed)
            ("replCard", top_card("sea")),
            ("replName", field(C("obj", "replCard"), "name")),
            ("replLabel", field(C("obj", "replCard"), "label")),
            ("replVal", field(C("obj", "replCard"), "value")),
            ("replType", field(C("obj", "replCard"), "type")),
            ("max0InPlay", OR(X("arg1", max0_base),
                              X("arg2", AND(C("arg1", "qInPlay"), X("arg2", eq(C("arg1", "replType"), P("arg2", "max0"))))))),
            ("replValUsed", S("ifElse", C("condition", "qInPlay"), C("thenValue", "replVal"), P("elseValue", 0))),
            ("allVals", S("concat", C("list1", "playVals"),
                          X("list2", S("createList", C("arg1", "holdVal"), C("arg2", "replValUsed"))))),
            ("sumVals", S("sumAllElementsList", C("list", "allVals"))),
            ("maxCard", S("maxValue", C("list", "allVals"))),
            ("maxPos", S("maxValue", X("list", S("createList", C("arg1", "maxCard"), P("arg2", 0))))),
            ("total", S("subtract", C("arg1", "sumVals"),
                        X("arg2", S("ifElse", C("condition", "max0InPlay"), C("thenValue", "maxPos"), P("elseValue", 0))))),
            ("bidderLoses", lt(C("arg1", "total"), C("arg2", "bid"))),
            ("loser", S("ifElse", C("condition", "bidderLoses"), C("thenValue", "bidder"), C("elseValue", "caller"))),
            ("winner", S("ifElse", C("condition", "bidderLoses"), C("thenValue", "caller"), C("elseValue", "bidder"))),
            ("loserName", name_of(C("id", "loser"))),
            ("loserList", one_list(C("arg1", "loser"))),
            # Coyote: the loser discards one Peek card (a closed one if they have any),
            # the winner re-opens a closed one if they have any
            ("loserLives", S("dec", X("arg", obj_get("lives", C("value", "loser"), P("defaultValue", 1))))),
            ("loserPeeks", S("minValue", X("list", S("createList",
                                                        X("arg1", obj_get("peeks", C("value", "loser"), P("defaultValue", 0))),
                                                        C("arg2", "loserLives"))))),
            ("winnerLives", obj_get("lives", C("value", "winner"), P("defaultValue", 1))),
            ("winnerPeeks", S("minValue", X("list", S("createList",
                                                         X("arg1", S("inc", X("arg", obj_get("peeks", C("value", "winner"), P("defaultValue", 0))))),
                                                         C("arg2", "winnerLives"))))),
            ("lives", obj_set("lives", C("fieldName", "loser"), C("value", "loserLives"))),
            ("peeks", obj_set("peeks", C("fieldName", "loser"), C("value", "loserPeeks"))),
            ("peeks", obj_set("peeks", C("fieldName", "winner"), C("value", "winnerPeeks"))),
            ("loserOut", eq(C("arg1", "loserLives"), P("arg2", 0))),
            ("revealImages", S("ifElse", C("condition", "qInPlay"),
                               X("thenValue", S("concat", C("list1", "playNames"),
                                                X("list2", S("createList", C("arg1", "holdName"), C("arg2", "replName"))))),
                               X("elseValue", S("concat", C("list1", "playNames"),
                                                X("list2", one_list(C("arg1", "holdName"))))))),
        ),
        act("moveCards", preset={"type": "deck", "from": "sea", "to": "hold", "qnt": 1, "facedown": True},
            computed={"cardNames": one_list(C("arg1", "replName"))},
            skip=[NOT(C("arg", "qInPlay"))]),
        update_score([score_entry(C("arg1", "loserList"), "score", C("arg2", "loserLives"), second=True)]),
        act("highlightPlayers", preset={"color": LOSER_HIGHLIGHT}, cached_={"listOfPlayers": "loserList"}),
        notif(preset=dict({"duration": REVEAL_SECONDS}, **sound("reveal")),
              cached_={"to": "players", "playList.0": "players", "images": "revealImages"},
              computed={
                  "header": S("ifElse", C("condition", "bidderLoses"),
                              X("thenValue", fmt("fmtRevealBidderLoses", C("arg1", "total"), C("arg2", "bidderName"))),
                              X("elseValue", fmt("fmtRevealCallerLoses", C("arg1", "total"), C("arg2", "callerName")))),
              }),
        act("removeAllHighlights"),
    ], skipCondition=skip_over)

    # ---------------------------------------------------------------- cleanup / voyage end
    recall = group("Recall the hulls", [
        empty(("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
              ("pDeck", videobox_of(C("arg1", "p"))),
              ("pCards", deck_len(C("deck", "pDeck")))),
        act("moveCards", preset={"type": "deck", "to": "sea", "facedown": True}, cached_={"from": "pDeck"},
            skip=[eq(C("arg1", "pCards"), P("arg2", 0))]),
    ], repeat={"qnt": cached("numPlayers")})

    hand_end = group("Round end", [
        act("moveCards", preset={"type": "deck", "from": "hold", "to": "sea", "facedown": True},
            skip=[eq(X("arg1", deck_len(P("deck", "hold"))), P("arg2", 0))]),
        empty(
            ("alive", S("intersect", C("list1", "players"),
                        X("list2", S("getObjectKeysWithPositiveValue", C("data", "lives"))))),
            ("numAlive", length("alive")),
            ("voyageOver", lte(C("arg1", "numAlive"), P("arg2", 1))),
            # the loser opens the next round (a dead loser is skipped, so play passes left)
            ("turnIdx", S("remainder",
                          X("arg1", S("add", X("arg1", S("indexOf", C("list", "players"), C("element", "loser"))),
                                       C("arg2", "numPlayers"))),
                          C("arg2", "numPlayers"))),
        ),
    ])

    no_champion = eq(C("arg1", "numAlive"), P("arg2", 0))

    voyage_end = group("Voyage end", [
        empty(
            ("championNames", names_of("alive")),
            ("newVoyage", True),
            ("starterIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        ),
        update_score([score_entry(C("arg1", "alive"), "delta", P("arg2", 1))], skip=[no_champion]),
        act("animateBox", preset=dict({"animation": "winner"}, **sound("clap")),
            cached_={"userIds": "alive", "playList.0": "players"}, skip=[no_champion]),
        notif(preset={"duration": 8},
              cached_={"to": "players", "image": "bannerImg"},
              computed={"header": S("ifElse", X("condition", no_champion),
                                    C("thenValue", "noChampionHeader"),
                                    X("elseValue", fmt("fmtChampionHeader", C("arg1", "championNames")))),
                        "text": fmt("fmtChampionText", C("arg1", "voyage"), C("arg2", "championNames"))}),
        {"key": "endClip"},
    ], skipCondition=[NOT(C("arg", "voyageOver"))])

    end_game = group("End game?", [play_again_vote(play_again_ref)],
                     skipCondition=[NOT(C("arg", "voyageOver"))])

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        # clear it: the vote is skipped in most rounds, so a stale True would wipe the scores every round
        empty(("reset", False)),
    ], skipCondition=[NOT(C("arg", "reset"))])

    next_round = group("Next round", [
        empty(("currentMinScore", S("getMinCurrentScore"))),
    ], checkWinCondition=True)

    change_players = group("Change players", [],
                           turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, voyage_start, hand_start, deal, hold, prepare_views, see_cards,
            bidding_loop, flip, resolve, recall, hand_end,
            voyage_end, end_game, reset_scores, next_round, change_players]

    # ---------------------------------------------------------------- transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
        # a captain joining mid-voyage sails with one life (a new voyage resets everyone to 3)
        empty(("lives", obj_set("lives", C("fieldName", "newPlayer"), P("value", 1))),
              ("peeks", obj_set("peeks", C("fieldName", "newPlayer"), P("value", 0))),
              ("newPlayerList", one_list(C("arg1", "newPlayer")))),
        update_score([score_entry(C("arg1", "newPlayerList"), "score", C("arg2", "currentMinScore"))]),
        update_score([score_entry(C("arg1", "newPlayerList"), "score", P("arg2", 1), second=True)]),
        show_score,
        show_lives,
        videobox_decks,
        layout,
    ]
    player_to_spec = [
        empty(*roster),
        videobox_decks,
        layout,
    ]

    return {
        "gameInitOptions": gio,
        "visualSettings": visual,
        "turnPlayerToSpectatorActions": player_to_spec,
        "turnSpectatorToPlayerActions": spec_to_player,
        "beforeLoopActions": before,
        "gameLoop": loop,
        "playersWinCondition": {
            "gameOverCondition": NOT(C("arg", "playAgain")),
            "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore"))),
        },
        "winnersInfo": {"userIds": {"selector": "getPlayersWithMaxScore", "params": []}},
        "postGameActions": [post_game_notification(post_ref), {"key": "endClip"}],
    }


def main():
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/big_catch/gen_big_catch_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}
    if not os.path.exists(CARDS_JSON):
        raise SystemExit("run scripts/big_catch/gen_big_catch_cards.py first (needs %s)" % CARDS_JSON)
    cards = json.load(open(CARDS_JSON))["cards"]
    game = build_game(assets, cards, load_kit())
    # Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
