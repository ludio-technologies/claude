#!/usr/bin/env python3
"""Generate game_jsons/who_said_that.json — Who Said What? (ex-Who Said That, renamed 2026-10-05; retheme of The Game
of Things). 4–12 players, 4 mins/round.

Round: a prompt ("Things you shouldn't say at a funeral"); everyone types one
anonymous answer (createInput, private, 60 s). The answers become text cards
(createCard, enlargeOnHover) on a shuffled board of at most 3 columns (3 x 4 at
12), one slot deck per answer. No Reader: everyone reads and everyone guesses;
who goes first rotates. The active player clicks an answer
(selectCentralWidgetDeck) and then the camera of the player they think wrote it
(createCardVote — keeps the board visible; never themselves). Right: +1, the
card is re-created in the matched colors and labelled with the author's name,
the author's camera gets a teal border and they are out of the guessing, and
the turn passes left. Wrong: the turn passes left too (one guess per turn, no chaining). Sound + animation only, no
notifications. When one answer is left, its author scores +2; the board stays
up until the host clicks the top-left card (untimed).

Content: new_games_2026/content/who_said_that.json → strings.Default.promptBank
(every item kept as {prompt, spice} so a family filter can drop spice 2 later).
The bank is never written; a working copy `prompts` is consumed and refilled.

  python3 scripts/who_said_that/gen_who_said_that.py
  python3 documentation/validate_game_json.py game_jsons/who_said_that.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). No deck JSON: the cards
are created at runtime with createCard (Handshake / Wisecrack pattern).
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "who_said_that.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "who_said_that.json")
ASSETS_JSON = os.path.join(HERE, "wst_assets.json")

MAX_SLOTS = 12            # = maxPlayers; one slot deck per answer (12 -> a 3 x 4 board)
WRITE_SECONDS = 60
PICK_SECONDS = 45         # click an answer
GUESS_SECONDS = 30        # click a camera
LAYOUT_PERCENT = 50

# ---------------------------------------------------------------- palette
BG = "#2D2A4A"        # indigo
TEXT = "white"
BORDER = "#FFB84D"    # amber
HIGHLIGHT = "red"          # whose turn it is (red, as in every batch game)
MATCHED_HIGHLIGHT = "#4ECDC4"  # players whose answer has been matched - stays until the round ends
CARD_BG = "#FFF8E7"
CARD_TEXT = "#28243C"
MATCHED_CARD_BG = "#4ECDC4"    # a matched answer is re-created in the same deck in these colors
MATCHED_CARD_TEXT = "#1B1830"
SURVIVOR_CARD_BG = "#5DBB63"   # the one answer nobody matched - green, to stand apart from the teal ones
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
AUDIO = "https://res.cloudinary.com/liars-club/video/upload/audio"


def widget_dims(n):
    """The answer cards are landscape, so keep the board narrow: 3 columns, and 4 only
    at the 12-player cap (3 x 4). 4 players fit a 2 x 2."""
    if n <= 4:
        return [2, 2] if n == 4 else [1, n]
    cols = 4 if n >= 12 else 3
    return [-(-n // cols), cols]


WIDGET_DIMS = {str(n): widget_dims(n) for n in range(1, MAX_SLOTS + 1)}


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


def notif(preset=None, cached_=None, computed=None, skip=None):
    return act("createNotification", preset=preset, cached_=cached_, computed=computed, skip=skip)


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


def NOT(x):
    return S("logicalNOT", x)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def obj_get(obj, key_param, default_param):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default_param)


def connected_duration(actor_var, secs):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", actor_var))),
             P("thenValue", secs), P("elseValue", 1))


def score_entry(list_param, key, value_param):
    return S("createDict", P("keys", ["list", key]), X("values", S("createList", list_param, value_param)))


def update_score(entries, skip=None):
    a = {"key": "updateScore"}
    if skip is not None:
        a["skipCondition"] = skip
    a["payload"] = {"computed": {"scores": S("createList", *[
        X("arg%d" % (i + 1), e) for i, e in enumerate(entries)])}}
    return a


# ---------------------------------------------------------------- content bank
def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    bank, seen = [], set()
    for it in items:
        prompt = it["prompt"].strip()
        key = prompt.lower()
        if key in seen:
            print("  dup skipped:", prompt)
            continue
        seen.add(key)
        bank.append({"prompt": prompt, "spice": int(it.get("spice", 1))})
    if not bank:
        raise SystemExit("empty prompt bank")
    spicy = sum(1 for b in bank if b["spice"] >= 2)
    print("  %d prompts (%d spice 1, %d spice 2)" % (len(bank), len(bank) - spicy, spicy))
    return bank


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
def build_strings(bank):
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
        "welcomeHeader": "Welcome to Who Said What?",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Who Said What?",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # content warning, copied from Clowns Applaud Insanity
        "nsfwHeader": "This game is NSFW",
        "nsfwText": "Maybe not the best game to play with your coworkers. Don't say we didn't warn you \U0001f643",
        # tutorial cards
        "tut1Header": "Who Said What?",
        "tut1Text": "Every round starts with a prompt like <b>Things you shouldn't say at a funeral</b>. Everyone secretly types one answer. The answers land on the board shuffled, so nobody knows who wrote what.",
        "tut2Header": "Read the board",
        "tut2Text": "Everyone reads the answers on the board - hover over a card to make it bigger. Then the guessing starts, and a different player goes first each round.",
        "tut3Header": "Guessing",
        "tut3Text": "On your turn: click an answer, then click the camera of the player you think wrote it.<br/><b>Right:</b> +1 point, and the card turns teal and shows the author's name.<br/><b>Wrong:</b> no points.<br/>Either way, the turn passes to the next player - one guess per turn.",
        "tut4Header": "Out of the round",
        "tut4Text": "Once your answer has been matched to you, your camera gets a teal border and you are out of the guessing for the rest of the round. When only one answer is left, its card turns <b>green</b> and its author scores <b>+2</b> for staying hidden.",
        "tut5Header": "Winning",
        "tut5Text": "After every round the board stays up so you can see who wrote what - the host moves on when you're ready. Most points wins.<br/><br/>Tip: write something that sounds like somebody else at the table - and nothing that sounds like you.",
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "fmtRoundText": "The prompt is: <b>($1)</b><br/><br/>Everyone types one answer. Nobody will know whose is whose - until they guess.",
        "fmtRoundClip": "Who Said What? - round ($1)",
        "writeAnswerTitle": "Your answer",
        "fmtWriteAnswerQuestion": "($1) - type one answer. Keep it short, keep it anonymous.",
        "noAnswerText": "(left it blank)",
        "slotLabels": [str(i + 1) for i in range(MAX_SLOTS)],
        "fmtPickAnswer": "($1), click the answer you want to guess.",
        "fmtWhoWrote": "($1), who wrote \"($2)\"? Click their camera.",
        "fmtNextRound": "($1), click the top-left card when everyone has seen who wrote what.",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Everyone has gone first once - would you like to keep playing?",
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
        # content
        "promptBank": bank,
    }


# ---------------------------------------------------------------- game
def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit
    slot_names = ["slot_%d" % i for i in range(MAX_SLOTS)]

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 4,
        "maxPlayers": MAX_SLOTS,
        "preferredPlayersQnt": [5, 6, 7, 8],
        "timePerRound": 4,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone writes, everyone guesses.",
                    "color": "#4ECDC4", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player",
                          "description": "Write an anonymous answer, then work out who wrote the others.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "rolesPreset": {},
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "board": {"url": assets["board"]},
            "winner": {"url": WINNER_GIF},
        },
        "animations": {
            "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
            "success": "https://lottie.host/806b6dc1-37a2-40f8-8ad3-7d25a3c42655/9ibvyYpxWu.json",
            "oops": "https://lottie.host/62442cff-ba11-4756-88fc-75b9417c6386/ZN4gfp5HK5.json",
        },
        "soundboard": {"default": {
            "reminder": AUDIO + "/reminder.mp4",
            "success": AUDIO + "/avalon/sounds/success.mp3",
            "failure": AUDIO + "/avalon/sounds/failure.mp3",
            "place": AUDIO + "/other/swap.mp3",
            "clap": AUDIO + "/polite_clap.mp3",
            "music_1": AUDIO + "/soft_indie.mp3",
            "music_2": AUDIO + "/music_2.mp3",
            "music_3": AUDIO + "/music_3.mp3",
        }},
        "strings": {"Default": build_strings(bank)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
    layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})

    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("widgetDims", WIDGET_DIMS),
            ("allSlotDecks", slot_names),
            # working copy of the bank — the strings bank itself is never written
            ("prompts", cached("promptBank")),
            ("slotDecks", []),
            ("remainingSlots", []),
            ("clickable", []),
            ("shuffledAuthors", []),
            ("unmatched", []),
            ("guessers", []),
            ("guessTargets", []),
            ("matched", []),
            ("voteResult", []),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": S("formatString", C("format", "fmtTeachMoment"),
                                  X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "nsfwHeader", "text": "nsfwText", "image": "bannerImg"}),
        show_score,
    ] + [
        act("createCustomDeck", preset={"name": n, "public": True, "counter": False, "enlargeOnHover": True})
        for n in slot_names
    ] + [
        act("createCustomDeck", preset={"name": "discard", "public": True, "counter": False}),
    ]

    # ---------------------------------------------------------------- loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 16}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 14, "image": "winner"}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    prompts_empty = eq(X("arg1", length("prompts")), P("arg2", 0))

    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            # no Reader: everyone writes and everyone guesses; who goes first rotates
            ("starterIdx", S("remainder", C("arg1", "gameLoopIndex"), C("arg2", "numPlayers"))),
            # refill the working prompt list once it has been used up, then take one
            # by INDEX (shuffle, pop the head) — prompt items are objects, and
            # listsSubtract on objects would depend on identity surviving the cache
            ("prompts", S("ifElse", X("condition", prompts_empty), C("thenValue", "promptBank"), C("elseValue", "prompts"))),
            ("prompts", S("shuffleList", C("list", "prompts"))),
            ("promptCount", length("prompts")),
            ("promptItem", S("selectElement", C("list", "prompts"), P("index", 0))),
            ("prompts", S("sublist", C("list", "prompts"), P("start", 1), C("end", "promptCount"))),
            ("prompt", S("getObjectField", C("obj", "promptItem"), P("field", "prompt"))),
            ("slotDecks", S("sublist", C("list", "allSlotDecks"), P("start", 0), C("end", "numPlayers"))),
            ("remainingSlots", cached("slotDecks")),
            ("unmatched", cached("players")),
            ("matched", []),
            ("guessers", cached("players")),
            ("active", S("selectElement", C("list", "players"), C("index", "starterIdx"))),
        ),
        act("startClip", computed={"title": S("formatString", C("format", "fmtRoundClip"), C("arg1", "roundNumber"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "image": "bannerImg"},
              computed={"header": S("formatString", C("format", "fmtRoundHeader"), C("arg1", "roundNumber")),
                        "text": S("formatString", C("format", "fmtRoundText"), C("arg1", "prompt"))}),
    ])

    write = group("Write answers", [
        layout,   # vertical layout before the input, not after it
        act("createInput",
            preset={"type": "text", "terminationCondition": "get_all_values", "scope": "player",
                    "duration": WRITE_SECONDS, "private": True, "vertical": True,
                    "sounds.waitForSoundEnd": False},
            # no defaultValue: the box starts empty (a timed-out player's card still reads noAnswerText)
            cached_={"actors": "players", "playList.0": "players", "title": "writeAnswerTitle"},
            computed={
                "sounds.list": S("concat",
                                 X("list1", S("createList", P("arg1", "soundboard.reminder"))),
                                 X("list2", S("randomElementsList",
                                              P("list", ["soundboard.music_1", "soundboard.music_2", "soundboard.music_3"]),
                                              P("length", 1)))),
                "question": S("formatString", C("format", "fmtWriteAnswerQuestion"), C("arg1", "prompt")),
            },
            save=svc(("answers", cached("lastActionResult")))),
    ])

    build_board = group("Build board", [
        empty(("shuffledAuthors", S("shuffleList", C("list", "players")))),
        layout,
        act("createGenericCardWidget",
            preset={"ratio": "1.6", "textColor": "black",
                    "backgroundImage": assets["board"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:EDEBF7/")},
            cached_={"decks": "slotDecks"},
            computed={"dimensions": S("getObjectField", C("obj", "widgetDims"), C("field", "numPlayers"))}),
        act("setDeckLabels", cached_={"decks": "slotDecks"},
            computed={"labels": S("sublist", C("list", "slotLabels"), P("start", 0), C("end", "numPlayers"))}),
    ])

    populate = group("Populate board", [
        empty(
            ("slotAuthor", S("selectElement", C("list", "shuffledAuthors"), C("index", "repeatIndex"))),
            ("slotText", obj_get("answers", C("value", "slotAuthor"), C("defaultValue", "noAnswerText"))),
            ("slot", S("selectElement", C("list", "slotDecks"), C("index", "repeatIndex"))),
        ),
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.place"]},
              cached_={"playList.0": "players"}),
        act("createCard",
            preset={"fontHeightPercentage": 10, "ratio": 1.6, "background": CARD_BG, "textColor": CARD_TEXT,
                    "enlargeOnHover": True},
            cached_={"deck": "slot", "cardText": "slotText"}),
        empty(preset={"delay": 1}),
    ], repeat={"qnt": cached("numPlayers")})

    # ------------------------------------------------ guessing loop (bare [] list)
    pick = group("Pick an answer", [
        empty(
            ("activeName", name_of(C("id", "active"))),
            ("activeList", one_list(C("arg1", "active"))),
            ("activeSlot", S("selectElement", C("list", "slotDecks"),
                             X("index", S("indexOf", C("list", "shuffledAuthors"), C("element", "active"))))),
            ("clickable", S("listsSubtract", C("list1", "remainingSlots"), X("list2", one_list(C("arg1", "activeSlot"))))),
            ("guessTargets", S("listsSubtract", C("list1", "unmatched"), C("list2", "activeList"))),
        ),
        act("highlightPlayers", preset={"color": HIGHLIGHT}, cached_={"listOfPlayers": "activeList"}),
        act("selectCentralWidgetDeck",
            preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"decks": "clickable", "actors": "activeList", "playList.1": "activeList",
                     "defaultSelect": "clickable.0"},
            computed={"question": S("formatString", C("format", "fmtPickAnswer"), C("arg1", "activeName")),
                      "duration": connected_duration("active", PICK_SECONDS)},
            save=svc(
                ("pickedSlot", obj_get("lastActionResult", C("value", "active"), C("defaultValue", "clickable.0"))),
                ("pickedAuthor", S("selectElement", C("list", "shuffledAuthors"),
                                   X("index", S("indexOf", C("list", "slotDecks"), C("element", "pickedSlot"))))),
                ("pickedAuthorName", name_of(C("id", "pickedAuthor"))),
                ("pickedText", obj_get("answers", C("value", "pickedAuthor"), C("defaultValue", "noAnswerText"))),
                ("pickedSlotList", one_list(C("arg1", "pickedSlot"))),
                ("pickedAuthorList", one_list(C("arg1", "pickedAuthor"))),
            )),
        act("highlightDecks", preset={"color": HIGHLIGHT}, cached_={"decks": "pickedSlotList"}),
    ])

    guess = group("Guess the author", [
        act("createCardVote",
            preset={"terminationCondition": "get_all_votes", "answersQuantity": 1,
                    "allowFewerAnswers": False, "allowSkipping": False, "allowRevoting": True,
                    "showResultInRealTime": True,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"actors": "activeList", "targets": "guessTargets", "playList.1": "activeList"},
            computed={"question": S("formatString", C("format", "fmtWhoWrote"),
                                    C("arg1", "activeName"), C("arg2", "pickedText")),
                      "duration": connected_duration("active", GUESS_SECONDS)},
            save=svc(
                ("voteResult", cached("lastActionResult.voteResult")),
                # no vote (timeout) → a random legal target; selectElement unwraps the id
                ("guess", S("selectElement",
                            X("list", S("append", C("list", "voteResult"),
                                        X("element", S("randomElement", C("list", "guessTargets"))))),
                            P("index", 0))),
                ("guessName", name_of(C("id", "guess"))),
                ("correct", eq(C("arg1", "guess"), C("arg2", "pickedAuthor"))),
            )),
    ])

    def reveal_card(slot_var, text_var, name_var, background=MATCHED_CARD_BG):
        """A matched answer stays on the board: its card is swapped for a copy in the
        matched colors (the old one goes to the off-board discard) and the slot is
        labelled with the author's name."""
        return [
            act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": slot_var}),
            act("createCard",
                preset={"fontHeightPercentage": 10, "ratio": 1.6, "background": background,
                        "textColor": MATCHED_CARD_TEXT, "enlargeOnHover": True},
                cached_={"deck": slot_var, "cardText": text_var}),
            act("setDeckLabel", cached_={"deck": slot_var, "label": name_var}),
        ]

    # matched authors keep a teal border for the rest of the round
    rehighlight_matched = act("highlightPlayers", preset={"color": MATCHED_HIGHLIGHT}, cached_={"listOfPlayers": "matched"},
                              skip=[eq(X("arg1", length("matched")), P("arg2", 0))])

    # No notifications for right / wrong: the sound, the animation and the recolored card say it.
    correct = group("Correct", [
        empty(
            ("unmatched", S("listsSubtract", C("list1", "unmatched"), C("list2", "pickedAuthorList"))),
            ("guessers", S("listsSubtract", C("list1", "guessers"), C("list2", "pickedAuthorList"))),
            ("matched", S("concat", C("list1", "matched"), C("list2", "pickedAuthorList"))),
            ("remainingSlots", S("listsSubtract", C("list1", "remainingSlots"), C("list2", "pickedSlotList"))),
        ),
        # a right guess passes the turn too - no chaining (Ankit 2026-09-30: chains were lopsided,
        # and late seats at small tables could miss out entirely)
        empty(("active", S("nextPlayer", C("playersList", "guessers"), C("playerId", "active")))),
        update_score([score_entry(C("arg1", "activeList"), "delta", P("arg2", 1))]),
    ] + reveal_card("pickedSlot", "pickedText", "pickedAuthorName") + [
        act("removeAllHighlightDecks"),
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
              cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": "success"}, cached_={"userIds": "activeList"}),
    ], skipCondition=[NOT(C("arg", "correct"))])

    wrong = group("Wrong", [
        empty(("wrongList", one_list(C("arg1", "active")))),
        empty(("active", S("nextPlayer", C("playersList", "guessers"), C("playerId", "active")))),
        act("removeAllHighlightDecks"),
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.failure"]},
              cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": "oops"}, cached_={"userIds": "wrongList"}),
    ], skipCondition=[cached("correct")])

    advance = group("Next guess", [
        act("removeAllHighlights"),
        rehighlight_matched,
        empty(("isActionLoop", gt(X("arg1", length("remainingSlots")), P("arg2", 1)))),
    ])

    guessing_loop = [pick, guess, correct, wrong, advance]

    last_standing = group("Last one standing", [
        empty(
            ("lastSlot", S("selectElement", C("list", "remainingSlots"), P("index", 0))),
            ("lastAuthor", S("selectElement", C("list", "shuffledAuthors"),
                             X("index", S("indexOf", C("list", "slotDecks"), C("element", "lastSlot"))))),
            ("lastAuthorName", name_of(C("id", "lastAuthor"))),
            ("lastAuthorList", one_list(C("arg1", "lastAuthor"))),
            ("lastText", obj_get("answers", C("value", "lastAuthor"), C("defaultValue", "noAnswerText"))),
        ),
        update_score([score_entry(C("arg1", "lastAuthorList"), "delta", P("arg2", 2))]),
    ] + reveal_card("lastSlot", "lastText", "lastAuthorName", background=SURVIVOR_CARD_BG) + [
        empty(("matched", S("concat", C("list1", "matched"), C("list2", "lastAuthorList")))),
        rehighlight_matched,
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.clap"]},
              cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": "winner"}, cached_={"userIds": "lastAuthorList"}),
    ], skipCondition=[eq(X("arg1", length("remainingSlots")), P("arg2", 0))])

    # The whole board stays up, every card labelled with its author, until the host moves on.
    review_board = group("Review the board", [
        act("selectCentralWidgetDeck",
            preset={"pulse": False},
            cached_={"actors": "host", "decks": "slotDecks", "defaultSelect": "slotDecks.0"},
            computed={"question": S("formatString", C("format", "fmtNextRound"),
                                    X("arg1", name_of(C("id", "host.0"))))}),
        act("removeAllHighlights"),
    ])

    cleanup = group("Cleanup", [
        act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "slotDecks"}),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
        empty(("currentMinScore", S("getMinCurrentScore"))),
    ])

    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT(C("arg", "reset"))])

    end_clip = group("End clip", [{"key": "endClip"}])

    change_players = group("Change players", [],
                           turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, round_setup, write, build_board, populate, guessing_loop,
            last_standing, review_board, cleanup, end_game, reset_scores, end_clip, change_players]

    # ---------------------------------------------------------------- transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
        update_score([score_entry(X("arg1", one_list(C("arg1", "newPlayer"))), "score", C("arg2", "currentMinScore"))]),
        show_score,
        layout,
    ]
    player_to_spec = [
        empty(*roster),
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", default=CONTENT, help="content bank JSON")
    args = ap.parse_args()
    if not os.path.exists(args.bank):
        raise SystemExit("no bank found at %s" % args.bank)
    print("bank:", os.path.relpath(args.bank, ROOT))
    bank = load_bank(args.bank)

    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/who_said_that/gen_wst_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}

    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {'cadence': 'players', 'sound_first': True, 'hover': True, 'bots': 'who_said_that'})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
