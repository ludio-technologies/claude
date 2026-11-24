#!/usr/bin/env python3
"""Generate game_jsons/turing_test.json — Turing Test (retheme of Bot or Not).
4–10 players, 3 mins/round, social deduction / icebreaker / filler.

Round: the Guesser rotates. Everyone else is shown a secret code 1–10 and a
scale prompt ("Life events": 1 = not memorable, 10 = unforgettable) and types a
real-world example that hints at the code (createInput, private, 45 s). One
player (two at 8+) is secretly the Android and answers to mislead — the
Guesser can be the Android too, and then must miss on purpose. The answers go
on the board as text cards labelled with their author, above a row of ten
number cards; the Guesser clicks a number (selectCentralWidgetDeck, 90 s).
Right: every human +2. Wrong: the code is revealed, 90 s of discussion, and
everyone votes at a camera for the Android (createCardVote, board stays
visible). Caught: humans +1. Escaped: each Android +2.

Content: new_games_2026/content/turing_test.json → strings.Default.promptBank
({prompt, low, high} items). The bank is never written; a working copy
`prompts` is consumed and refilled.

  python3 scripts/turing_test/gen_turing_test.py
  python3 documentation/validate_game_json.py game_jsons/turing_test.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Round shape / role
handling (setRole + showFakeRole per round, con-artist reveal) follows
templates/lexicon.json; the row-of-answer-cards follows who_said_that. No deck
JSON: the number cards are createCard image cards, the answers createCard text
cards.
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "turing_test.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "turing_test.json")
ASSETS_JSON = os.path.join(HERE, "turing_test_assets.json")

MAX_PLAYERS = 10
MAX_SLOTS = MAX_PLAYERS          # answer slots (at most numPlayers - 1 are used)
BRIEF_SECONDS = 10
WRITE_SECONDS = 45

# ---------------------------------------------------------------- smart bots
# memory: ludio-ai-smart-bots. Same OpenRouter models as the prod party games. The
# bot sees its own role (Human / Android) and the question, which carries the code.
AI_MODEL = "deepseek/deepseek-v4-pro-0813"
AI_VISION_MODEL = "xiaomi/mimo-v2.6-pro"
AI_WRITE_SUMMARY = ("Turing Test: everyone except the Guesser is shown a secret code from 1 to 10 and a scale "
                    "(what 1 and 10 mean is in the question). Each writes a short, real-sounding personal "
                    "example that sits at that point on the scale; the Guesser reads them all and guesses the "
                    "code. Humans want the Guesser to get it. The Android (1 player, 2 with 8 or more) knows the "
                    "code too but wants the Guesser to miss without being noticed, because afterwards everyone "
                    "votes on who the Android was.")
AI_WRITE_GOAL = ("If your role is Human: write one concrete, first-person example that clearly sits at the code "
                 "on this scale, not a notch above or below it. If your role is Android: write an example that "
                 "sits 2 to 4 points away from the code, but make it sound just as sincere and ordinary as a "
                 "human's so nobody suspects you. If you cannot tell what the code is, write something vague "
                 "that still answers the scale. One short phrase, under about 12 words. Never mention the code "
                 "or any number from 1 to 10. Do not use em-dashes.")
GUESS_SECONDS = 90
DISCUSS_SECONDS = 90
LAYOUT_PERCENT = 50

# ---------------------------------------------------------------- palette
BG = "#0F1B2D"        # navy
TEXT = "white"
# The widget textColor also colours the selectCentralWidgetDeck prompt (grey box),
# so the board is a light tint of the navy board image with black text.
BOARD_TEXT = "black"
BOARD_TINT = "e_colorize:88,co_rgb:D9E6F2"
BORDER = "#3FE0D0"    # cyan
GUESS_HIGHLIGHT = "#E85498"   # magenta — the Guesser's pick
CODE_HIGHLIGHT = "#3FE0D0"    # cyan — the real code
PLAYER_HIGHLIGHT = "#FFB84D"  # amber — the Guesser's camera
CARD_BG = "#F5F7FA"
CARD_TEXT = "#121826"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
AUDIO = "https://res.cloudinary.com/liars-club/video/upload/audio"

# rows = 2 rows of number cards (1-5 / 6-10) + 1 or 2 rows of answers, 5 columns
WIDGET_DIMS = {"4": [3, 5], "5": [3, 5], "6": [3, 5],
               "7": [4, 5], "8": [4, 5], "9": [4, 5], "10": [4, 5]}
CODES = list(range(1, 11))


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


def names_of(var):
    return S("listToString", X("list", S("getPlayerNamesByIds", C("ids", var))))


def NOT(x):
    return S("logicalNOT", x)


def OR(*xs):
    return S("logicalOR", *xs)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def obj_get(obj, key_param, default_param):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default_param)


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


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


def sound(alias):
    return {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard." + alias]}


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
        bank.append({"prompt": prompt, "low": it["low"].strip(), "high": it["high"].strip()})
    if not bank:
        raise SystemExit("empty prompt bank")
    print("  %d scale prompts" % len(bank))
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
        "welcomeHeader": "Welcome to Turing Test!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Turing Test!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Turing Test",
        "tut1Text": "Each round one player is the <b>Guesser</b> - it rotates. Everyone else is shown a secret <b>code from 1 to 10</b> and a scale, for example <b>Life events</b>: 1 = not memorable, 10 = unforgettable.",
        "tut2Header": "Hint at the code",
        "tut2Text": "Everyone but the Guesser types a real example that sits at the code on that scale. Code 9 on Life events? <b>The day my daughter was born.</b> The answers appear on the board with your name on them.",
        "tut3Header": "The Android",
        "tut3Text": "One player (two with 8 or more) is secretly the <b>Android</b>. The Android knows the code too - their job is to steer the Guesser away from it without being obvious.<br/>The Guesser can be the Android as well: then they must miss on purpose.",
        "tut4Header": "The guess",
        "tut4Text": "The Guesser reads the answers, asks anyone to explain, and clicks one number.<br/><b>Right:</b> every human scores 2. The Android gets nothing.",
        "tut5Header": "Wrong? Find the Android",
        "tut5Text": "The code is revealed and everyone has 90 seconds to argue, then votes at a camera.<br/><b>Android caught:</b> humans +1.<br/><b>Android escapes:</b> Android +2.<br/>Once everyone has been the Guesser, the host decides whether to keep playing. Most points wins.",
        # round flow
        "fmtRoundHeader": "Round ($1): ($2) is the Guesser",
        "fmtRoundText": "The scale is <b>($1)</b> - 1 = ($2), 10 = ($3).<br/>Everyone except ($4) is about to see the secret code. ($5)",
        "oneAndroidText": "One of you is an Android.",
        "twoAndroidsText": "Two of you are Androids.",
        "fmtRoundClip": "Turing Test - round ($1)",
        # briefings (one private card per player)
        "guesserHeader": "You are the Guesser",
        "fmtGuesserText": "Everyone else is being shown a secret code from 1 to 10 and will type an example on the scale <b>($1)</b> (1 = ($2), 10 = ($3)). Read their answers, ask questions, then click the number you think is the code. Sit tight while they type.",
        "guesserAndroidHeader": "You are the Guesser... and the Android",
        "fmtGuesserAndroidText": "Nobody knows you are the Android. Everyone else is hinting at a code from 1 to 10 on the scale <b>($1)</b>. When you guess, <b>miss on purpose</b> - then survive the vote. If the humans catch you, they score; if not, you score 2.",
        "humanHeader": "You are human",
        "fmtHumanText": "The secret code is <b>($1)</b>.<br/>Scale: <b>($2)</b> - 1 = ($3), 10 = ($4).<br/>Type a real example that sits at ($1) so ($5) can work it out. One of the answers will be a lie.",
        "androidHeader": "You are the Android",
        "fmtAndroidText": "The secret code is <b>($1)</b>.<br/>Scale: <b>($2)</b> - 1 = ($3), 10 = ($4).<br/>Nudge ($5) AWAY from ($1) - but not so far that you stand out. If the guess is wrong and nobody votes for you, you score 2.",
        # writing
        "writeAnswerTitle": "Your example",
        "fmtWriteAnswerQuestion": "The code is ($1). ($2): 1 = ($3), 10 = ($4). Type a real example that sits at ($1).",
        "noAnswerText": "(said nothing)",
        "codeLabel": "THE CODE",
        # guessing
        "fmtGuessQuestion": "($1), which number is the code? ($2): 1 = ($3), 10 = ($4). Read the answers, ask anyone to explain theirs, then click a number.",
        "fmtCrackedHeader": "($1) cracked it!",
        "fmtCrackedText": "The code was <b>($1)</b>. Every human scores 2.<br/>The Android was <b>($2)</b> - no points this time.",
        "fmtMissedHeader": "Wrong! The code was ($1)",
        "fmtMissedText": "($1) guessed <b>($2)</b> - the code was <b>($3)</b>. Somebody steered them wrong.<br/>You have 90 seconds to find the Android.",
        "accuseTitle": "FIND THE ANDROID",
        "fmtAccuseQuestion": "The code was ($1). Who is the Android? Talk it out, then click a camera - the vote closes when everyone has voted.",
        "discussIndicator": "\U0001F916",
        "caughtHeader": "Android caught!",
        "fmtCaughtText": "<b>($1)</b> was the Android. Every human scores 1.",
        "fmtEscapedHeader": "($1) is human!",
        "fmtEscapedText": "The Android was <b>($1)</b> - and got away with it. Android +2.",
        "noVoteHeader": "Nobody voted!",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Everyone has been the Guesser - would you like to keep playing?",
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
        "humanImg": "human",
        "androidImg": "android",
        "guesserImg": "guesser",
        # content
        "promptBank": bank,
    }


# ---------------------------------------------------------------- game
def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit
    number_decks = ["n%d" % n for n in CODES]
    slot_names = ["a%d" % i for i in range(MAX_SLOTS)]

    roles_preset = {}
    for n, w in zip(range(4, 11), ("four", "five", "six", "seven", "eight", "nine", "ten")):
        k = 2 if n >= 8 else 1
        roles_preset[w] = {"qnt": n, "presets": [{"guesser": 1}, {"android": k}, {"human": n - 1 - k}]}

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 4,
        "aiBotModel": AI_MODEL,
        "aiBotVisionModel": AI_VISION_MODEL,
        "maxPlayers": MAX_PLAYERS,
        "preferredPlayersQnt": [4, 5, 6],
        "minExtraRoles": 0,
        "maxExtraRoles": 0,
        "timePerRound": 3,
        "teams": {
            "humans": {"id": "humans", "name": "Humans",
                       "description": "Hint at the code so the Guesser gets it, then find the Android.",
                       "color": "#3FE0D0", "roles": ["human", "guesser"]},
            "androids": {"id": "androids", "name": "Androids",
                         "description": "Steer the Guesser away from the code without getting caught.",
                         "color": "#E85498", "roles": ["android"]},
        },
        "roles": [
            {"roleInfo": {"id": "human", "name": "Human",
                          "description": "You know the secret code. Give an example on the scale that hints at it, then help catch the Android.",
                          "avatar": assets["human"], "team": "humans", "prefix": "a "},
             "isDefaultRole": True, "isRequired": False},
            {"roleInfo": {"id": "guesser", "name": "Guesser",
                          "description": "You do not know the code. Read everyone's examples and click the number you think it is.",
                          "avatar": assets["guesser"], "team": "humans", "prefix": "the "},
             "isRequired": False},
            {"roleInfo": {"id": "android", "name": "Android",
                          "description": "You know the code. Give an example that steers the Guesser away from it - without standing out.",
                          "avatar": assets["android"], "team": "androids", "prefix": "the "},
             "isRequired": False},
        ],
        "rolesPreset": roles_preset,
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "board": {"url": assets["board"]},
            "human": {"url": assets["human"]},
            "android": {"url": assets["android"]},
            "guesser": {"url": assets["guesser"]},
            "winner": {"url": WINNER_GIF},
        },
        "animations": {
            "winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
            "success": "https://lottie.host/806b6dc1-37a2-40f8-8ad3-7d25a3c42655/9ibvyYpxWu.json",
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
            ("tutorial", False),
            ("widgetDims", WIDGET_DIMS),
            ("codes", CODES),
            ("numberDecks", number_decks),
            ("allSlotDecks", slot_names),
            # working copy of the bank — the strings bank itself is never written
            ("prompts", cached("promptBank")),
            ("slotDecks", []),
            ("guesser", ""),
            ("guesserList", []),
            ("guessersDone", []),     # who has guessed this lap; the host vote comes once it covers everyone
            ("androids", []),
            ("humans", []),
            ("answerers", []),
            ("correct", False),
            ("isCaught", False),
        ),
        # per-player briefing dicts (keyed by player index, overwritten every round);
        # created once here — split over two actions so no action repeats a subtree 3×
        empty(("briefHeaders", S("createDict", P("keys", []), P("values", []))),
              ("host", host_snippet)),
        empty(("briefTexts", S("createDict", P("keys", []), P("values", []))),
              ("briefImages", S("createDict", P("keys", []), P("values", [])))),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        show_score,
    ] + [
        # the ten number decks: one image card each, created once; the label is a
        # per-round "THE CODE" marker only the answerers can see (inspectLabel)
        act("createCustomDeck",
            preset={"name": n, "public": True, "counter": False, "inspectLabel": True, "label": ""},
            cached_={"labelInspectors": "players"})
        for n in number_decks
    ] + [
        act("createCard", preset={"deck": n, "name": n, "cardImage": assets[n], "ratio": 1.6, "enlargeOnHover": True})
        for n in number_decks
    ] + [
        act("createCustomDeck", preset={"name": n, "public": True, "counter": False, "enlargeOnHover": True})
        for n in slot_names
    ] + [
        act("createCustomDeck", preset={"name": "discard", "public": True, "counter": False}),
    ]

    # ---------------------------------------------------------------- loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text", "image": "humanImg"}),
        notif(preset={"duration": 16}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text", "image": "androidImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text", "image": "guesserImg"}),
        notif(preset={"duration": 14, "image": "winner"}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    prompts_empty = eq(X("arg1", length("prompts")), P("arg2", 0))

    # The Guesser is the first player (seat order) who has not guessed this lap.
    # Players who join mid-lap get a turn before the lap ends; players who leave
    # drop out of `players`, so the lap never waits on them.
    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("guesserPool", S("listsSubtract", C("list1", "players"), C("list2", "guessersDone"))),
            ("guesserPool", S("ifElse", X("condition", eq(X("arg1", length("guesserPool")), P("arg2", 0))),
                              C("thenValue", "players"), C("elseValue", "guesserPool"))),
            ("guesser", sel_at(C("list", "guesserPool"), P("index", 0))),
            ("guessersDone", S("append", C("list", "guessersDone"), C("element", "guesser"))),
            ("guesserName", name_of(C("id", "guesser"))),
            ("guesserList", one_list(C("arg1", "guesser"))),
            # the Android card can land on anyone, the Guesser included (then they must miss on purpose)
            ("androidCount", S("ifElse", X("condition", gte(C("arg1", "numPlayers"), P("arg2", 8))),
                               P("thenValue", 2), P("elseValue", 1))),
            ("androids", S("randomElementsList", C("list", "players"), C("length", "androidCount"))),
            ("androidNames", names_of("androids")),
            ("humans", S("listsSubtract", C("list1", "players"), C("list2", "androids"))),
            ("answerers", S("listsSubtract", C("list1", "players"), C("list2", "guesserList"))),
            ("numAnswerers", length("answerers")),
            ("androidCountText", S("ifElse", X("condition", eq(C("arg1", "androidCount"), P("arg2", 2))),
                                   C("thenValue", "twoAndroidsText"), C("elseValue", "oneAndroidText"))),
            # the secret code and its number deck
            ("code", S("randomElement", C("list", "codes"))),
            ("codeDeck", sel_at(C("list", "numberDecks"), X("index", S("dec", C("arg", "code"))))),
            ("codeDeckList", one_list(C("arg1", "codeDeck"))),
            # refill the working prompt list once it has been used up, then take one
            # by INDEX (shuffle, pop the head) — prompt items are objects, and
            # listsSubtract on objects would depend on identity surviving the cache
            ("prompts", S("ifElse", X("condition", prompts_empty), C("thenValue", "promptBank"), C("elseValue", "prompts"))),
            ("prompts", S("shuffleList", C("list", "prompts"))),
            ("promptCount", length("prompts")),
            ("promptItem", sel_at(C("list", "prompts"), P("index", 0))),
            ("prompts", S("sublist", C("list", "prompts"), P("start", 1), C("end", "promptCount"))),
            ("prompt", S("getObjectField", C("obj", "promptItem"), P("field", "prompt"))),
            ("promptLow", S("getObjectField", C("obj", "promptItem"), P("field", "low"))),
            ("promptHigh", S("getObjectField", C("obj", "promptItem"), P("field", "high"))),
            ("slotDecks", S("sublist", C("list", "allSlotDecks"), P("start", 0), C("end", "numAnswerers"))),
        ),
        act("setRole", preset={"roleId": "human"}, cached_={"playerId": "players"}),
        act("setRole", preset={"roleId": "guesser"}, cached_={"playerId": "guesserList"}),
        act("setRole", preset={"roleId": "android"}, cached_={"playerId": "androids"}),
        act("showFakeRole", preset={"roleId": "human"}, cached_={"to": "players", "from": "players"}),
        act("showFakeRole", preset={"roleId": "guesser"}, cached_={"to": "players", "from": "guesserList"}),
        act("showFakeRole", preset={"roleId": "android"}, cached_={"to": "androids", "from": "androids"}),
        act("startClip", computed={"title": fmt("fmtRoundClip", C("arg1", "roundNumber"))}),
        notif(preset={"duration": 7},
              cached_={"to": "players", "image": "guesserImg"},
              computed={"header": fmt("fmtRoundHeader", C("arg1", "roundNumber"), C("arg2", "guesserName")),
                        "text": fmt("fmtRoundText", C("arg1", "prompt"), C("arg2", "promptLow"),
                                    C("arg3", "promptHigh"), C("arg4", "guesserName"), C("arg5", "androidCountText"))}),
    ])

    # Per-player briefing copy is precomputed into dicts keyed by player index so
    # the smart-parallel block below writes nothing to cache (Party Crasher pattern).
    prepare_briefings = group("Prepare briefings", [
        empty(
            ("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
            ("pIsGuesser", eq(C("arg1", "p"), C("arg2", "guesser"))),
            ("pIsAndroid", S("contains", C("list", "androids"), C("element", "p"))),
            ("briefHeaders", obj_set("briefHeaders", C("fieldName", "repeatIndex"),
                                     X("value", S("ifElse", C("condition", "pIsGuesser"),
                                                  X("thenValue", S("ifElse", C("condition", "pIsAndroid"),
                                                                   C("thenValue", "guesserAndroidHeader"),
                                                                   C("elseValue", "guesserHeader"))),
                                                  X("elseValue", S("ifElse", C("condition", "pIsAndroid"),
                                                                   C("thenValue", "androidHeader"),
                                                                   C("elseValue", "humanHeader"))))))),
            ("briefTexts", obj_set("briefTexts", C("fieldName", "repeatIndex"),
                                   X("value", S("ifElse", C("condition", "pIsGuesser"),
                                                X("thenValue", S("ifElse", C("condition", "pIsAndroid"),
                                                                 X("thenValue", fmt("fmtGuesserAndroidText", C("arg1", "prompt"))),
                                                                 X("elseValue", fmt("fmtGuesserText", C("arg1", "prompt"),
                                                                                    C("arg2", "promptLow"), C("arg3", "promptHigh"))))),
                                                X("elseValue", S("ifElse", C("condition", "pIsAndroid"),
                                                                 X("thenValue", fmt("fmtAndroidText", C("arg1", "code"), C("arg2", "prompt"),
                                                                                    C("arg3", "promptLow"), C("arg4", "promptHigh"),
                                                                                    C("arg5", "guesserName"))),
                                                                 X("elseValue", fmt("fmtHumanText", C("arg1", "code"), C("arg2", "prompt"),
                                                                                    C("arg3", "promptLow"), C("arg4", "promptHigh"),
                                                                                    C("arg5", "guesserName"))))))))),
            ("briefImages", obj_set("briefImages", C("fieldName", "repeatIndex"),
                                    X("value", S("ifElse", C("condition", "pIsAndroid"),
                                                 C("thenValue", "androidImg"),
                                                 X("elseValue", S("ifElse", C("condition", "pIsGuesser"),
                                                                  C("thenValue", "guesserImg"),
                                                                  C("elseValue", "humanImg"))))))),
        ),
    ], repeat={"qnt": cached("numPlayers")})

    briefings = group("Briefings", [
        notif(preset={"duration": BRIEF_SECONDS},
              computed={
                  "to": one_list(X("arg1", sel_at(C("list", "players"), C("index", "spaIndex")))),
                  "header": obj_get("briefHeaders", C("value", "spaIndex"), C("defaultValue", "humanHeader")),
                  "image": obj_get("briefImages", C("value", "spaIndex"), C("defaultValue", "humanImg")),
                  "text": obj_get("briefTexts", C("value", "spaIndex"), C("defaultValue", "humanHeader")),
              }),
    ], parallel={"type": "smart", "qnt": cached("numPlayers")})

    write = group("Write examples", [
        act("createInput",
            preset={"type": "text", "terminationCondition": "get_all_values", "scope": "player",
                    "duration": WRITE_SECONDS, "private": True, "vertical": True,
                    "sounds.waitForSoundEnd": False,
                    "aiBotContext.enabled": True,
                    "aiBotContext.summary": AI_WRITE_SUMMARY,
                    "aiBotContext.goal": AI_WRITE_GOAL},
            cached_={"actors": "answerers", "playList.0": "answerers", "title": "writeAnswerTitle",
                     "defaultValue": "noAnswerText"},
            computed={
                "sounds.list": S("concat",
                                 X("list1", S("createList", P("arg1", "soundboard.reminder"))),
                                 X("list2", S("randomElementsList",
                                              P("list", ["soundboard.music_1", "soundboard.music_2", "soundboard.music_3"]),
                                              P("length", 1)))),
                "question": fmt("fmtWriteAnswerQuestion", C("arg1", "code"), C("arg2", "prompt"),
                                C("arg3", "promptLow"), C("arg4", "promptHigh")),
            },
            save=svc(("answers", cached("lastActionResult")))),
    ])

    build_board = group("Build board", [
        layout,
        act("createGenericCardWidget",
            preset={"ratio": "1.6", "textColor": BOARD_TEXT,
                    "backgroundImage": assets["board"].replace("/image/upload/", "/image/upload/%s/" % BOARD_TINT)},
            computed={"decks": S("concat", C("list1", "numberDecks"), C("list2", "slotDecks")),
                      "dimensions": S("getObjectField", C("obj", "widgetDims"), C("field", "numPlayers"))}),
        act("setDeckLabels", cached_={"decks": "slotDecks"},
            computed={"labels": S("getPlayerNamesByIds", C("ids", "answerers"))}),
        # the answerers (and only they) see THE CODE under the right number all round
        act("setDeckLabel", cached_={"deck": "codeDeck", "label": "codeLabel"}),
        act("setLabelInspectors", cached_={"deck": "codeDeck", "labelInspectors": "answerers"}),
    ])

    populate = group("Populate board", [
        empty(
            ("slotAuthor", sel_at(C("list", "answerers"), C("index", "repeatIndex"))),
            ("slotText", obj_get("answers", C("value", "slotAuthor"), C("defaultValue", "noAnswerText"))),
            ("slot", sel_at(C("list", "slotDecks"), C("index", "repeatIndex"))),
        ),
        empty(preset=sound("place"), cached_={"playList.0": "players"}),
        act("createCard",
            preset={"fontHeightPercentage": 11, "ratio": 1.6, "background": CARD_BG, "textColor": CARD_TEXT,
                    "enlargeOnHover": True},
            cached_={"deck": "slot", "cardText": "slotText"}),
        empty(preset={"delay": 1}),
    ], repeat={"qnt": cached("numAnswerers")})

    guess = group("Guess", [
        act("highlightPlayers", preset={"color": PLAYER_HIGHLIGHT}, cached_={"listOfPlayers": "guesserList"}),
        act("selectCentralWidgetDeck",
            preset={"pulse": False,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"decks": "numberDecks", "actors": "guesserList", "playList.1": "guesserList"},
            computed={"defaultSelect": S("randomElement", C("list", "numberDecks")),
                      "question": fmt("fmtGuessQuestion", C("arg1", "guesserName"), C("arg2", "prompt"),
                                      C("arg3", "promptLow"), C("arg4", "promptHigh")),
                      "duration": connected_duration("guesser", GUESS_SECONDS)},
            save=svc(
                ("guessDeck", obj_get("lastActionResult", C("value", "guesser"), C("defaultValue", "numberDecks.0"))),
                ("guess", sel_at(C("list", "codes"), X("index", S("indexOf", C("list", "numberDecks"), C("element", "guessDeck"))))),
                ("guessDeckList", one_list(C("arg1", "guessDeck"))),
                ("correct", eq(C("arg1", "guess"), C("arg2", "code"))),
            )),
        act("removeAllHighlights"),
        act("highlightDecks", preset={"color": GUESS_HIGHLIGHT}, cached_={"decks": "guessDeckList"}),
    ])

    cracked = group("Code cracked", [
        update_score([score_entry(C("arg1", "humans"), "delta", P("arg2", 2))]),
        empty(preset=sound("success"), cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": "success"}, cached_={"userIds": "humans"}),
        notif(preset={"duration": 8},
              cached_={"to": "players", "image": "humanImg"},
              computed={"header": fmt("fmtCrackedHeader", C("arg1", "guesserName")),
                        "text": fmt("fmtCrackedText", C("arg1", "code"), C("arg2", "androidNames"))}),
    ], skipCondition=[NOT(C("arg", "correct"))])

    missed = group("Code missed", [
        act("highlightDecks", preset={"color": CODE_HIGHLIGHT}, cached_={"decks": "codeDeckList"}),
        notif(preset=dict({"duration": 8}, **sound("failure")),
              cached_={"to": "players", "playList.0": "players", "image": "androidImg"},
              computed={"header": fmt("fmtMissedHeader", C("arg1", "code")),
                        "text": fmt("fmtMissedText", C("arg1", "guesserName"), C("arg2", "guess"), C("arg3", "code"))}),
        act("createConversationGroup",
            preset={"video": True, "audio": True, "private": False, "isVideoForAll": False},
            cached_={"members": "players", "indicator": "discussIndicator"}),
        act("createCardVote",
            preset={"terminationCondition": "get_all_votes", "duration": DISCUSS_SECONDS, "answersQuantity": 1,
                    "allowFewerAnswers": False, "allowSkipping": False, "allowRevoting": True, "oneClick": True,
                    "showResultInRealTime": True, "showResultDuration": 3,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"actors": "players", "targets": "players", "playList.1": "players", "title": "accuseTitle"},
            computed={"question": fmt("fmtAccuseQuestion", C("arg1", "code"))},
            save=svc(
                ("accusedList", cached("lastActionResult.voteResult")),
                ("noVote", eq(X("arg1", length("accusedList")), P("arg2", 0))),
                # nobody voted → fall back to a random human (a real player id, so the
                # name lookup below is safe, and never an Android → the Android escapes)
                ("accused", sel_at(X("list", S("append", C("list", "accusedList"),
                                                X("element", S("randomElement", C("list", "humans"))))),
                                   P("index", 0))),
                ("isCaught", S("contains", C("list", "androids"), C("element", "accused"))),
                ("accusedName", name_of(C("id", "accused"))),
            )),
        act("destroyConversationGroups"),
    ], skipCondition=[cached("correct")])

    caught = group("Android caught", [
        update_score([score_entry(C("arg1", "humans"), "delta", P("arg2", 1))]),
        empty(preset=sound("success"), cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": "success"}, cached_={"userIds": "humans"}),
        notif(preset={"duration": 8},
              cached_={"to": "players", "image": "androidImg", "header": "caughtHeader"},
              computed={"text": fmt("fmtCaughtText", C("arg1", "androidNames"))}),
    ], skipCondition=[cached("correct"), NOT(C("arg", "isCaught"))])

    escaped = group("Android escaped", [
        update_score([score_entry(C("arg1", "androids"), "delta", P("arg2", 2))]),
        empty(preset=sound("clap"), cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": "winner"}, cached_={"userIds": "androids"}),
        notif(preset={"duration": 8},
              cached_={"to": "players", "image": "androidImg"},
              computed={"header": S("ifElse", C("condition", "noVote"),
                                    C("thenValue", "noVoteHeader"),
                                    X("elseValue", fmt("fmtEscapedHeader", C("arg1", "accusedName")))),
                        "text": fmt("fmtEscapedText", C("arg1", "androidNames"))}),
    ], skipCondition=[cached("correct"), cached("isCaught")])

    reveal = group("Reveal Android", [
        act("showFakeRole", preset={"roleId": "android"}, cached_={"to": "players", "from": "androids"}),
        act("highlightPlayers", preset={"color": GUESS_HIGHLIGHT}, cached_={"listOfPlayers": "androids"}),
        empty(preset={"delay": 4}),
        act("removeAllHighlights"),
    ])

    cleanup = group("Cleanup", [
        act("removeAllHighlightDecks"),
        act("setDeckLabel", preset={"label": ""}, cached_={"deck": "codeDeck"}),
        act("setLabelInspectors", cached_={"deck": "codeDeck", "labelInspectors": "players"}),
        act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "slotDecks"}),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
        empty(("currentMinScore", S("getMinCurrentScore"))),
    ])

    # The host vote comes once everyone currently playing has been the Guesser.
    lap_unfinished = S("greaterThan",
                       X("arg1", S("listLength", X("list", S("listsSubtract", C("list1", "players"),
                                                             C("list2", "guessersDone"))))),
                       P("arg2", 0))
    end_game = group("End game?", [
        play_again_vote(play_again_ref),
        empty(("guessersDone", [])),
    ], checkWinCondition=True, skipCondition=[lap_unfinished])

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        empty(("reset", False)),    # the vote is skipped mid-lap, so clear it here
    ], skipCondition=[NOT(C("arg", "reset"))])

    end_clip = group("End clip", [{"key": "endClip"}])

    change_players = group("Change players", [],
                           turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, round_setup, prepare_briefings, briefings, write, build_board, populate,
            guess, cracked, missed, caught, escaped, reveal, cleanup,
            end_game, reset_scores, end_clip, change_players]

    # ---------------------------------------------------------------- transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        act("setRole", preset={"roleId": "human"}, cached_={"playerId": "newPlayer"}),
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
        raise SystemExit("run scripts/turing_test/gen_turing_test_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}

    game = build_game(bank, assets, load_kit())
    # "Sound payload invalid" gaps (Ankit 2026-10-02): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply_sound_gaps
    game = apply_sound_gaps(game)
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
