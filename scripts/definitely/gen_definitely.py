#!/usr/bin/env python3
"""Generate game_jsons/definitely.json — Definitely (retheme of Balderdash).
3–12 players, 4 mins/round.

Round: everyone sees the same prompt (obscure word / person / initials / film
/ law) and types a fake answer (createInput, private, 60 s). There is no Dasher:
the game holds the real answer and adds it to the board itself (author
TRUTH_ID). The real answer and every bluff become text cards (createCard,
enlarge on hover) on the central widget (at most 3 columns), one slot deck per
card. Everyone reads the board and clicks the answer they think is real: ONE
multi-actor selectCentralWidgetDeck (get_needed_votes = all voters, 75 s), whose
result is {voterId: deckId} (Sound Act Draw's tally pattern). Scoring: +2 for
picking the truth, +1 per player fooled by your bluff. A player who types the
real answer by accident scores +2, their card is dropped and they sit out the
vote. The reveal copies caption_contraption: music, arrows from each bluff's
victims to its author with the card highlighted, then the truth in green with
its finders lifted to the top row. No summary notification. The host clicks
the truth to move on; the play-again vote comes every ROUNDS_PER_VOTE rounds.
Smart bots write the bluffs; the vote is left to the standard random bot.

Content: new_games_2026/content/definitely.json → strings.Default.definitelyBank
({category, prompt, answer}). The bank is never written; a working copy
`entries` is consumed (pop by index) and refilled.

  python3 scripts/definitely/gen_definitely.py
  python3 documentation/validate_game_json.py game_jsons/definitely.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). No deck JSON: the cards
are created at runtime with createCard (Who Said That / Handshake pattern).
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "definitely.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "definitely.json")
ASSETS_JSON = os.path.join(HERE, "definitely_assets.json")

MAX_PLAYERS = 12
MAX_SLOTS = MAX_PLAYERS + 1   # one slot deck per card: every player's bluff + the truth
TRUTH_ID = "__truth__"        # the real answer's "author" in slotAuthors / deckToAuthor
ROUNDS_PER_VOTE = 3           # the host's play-again vote comes every 3 rounds
WRITE_SECONDS = 60
VOTE_SECONDS = 75         # everyone reads the board and clicks the answer they believe
REVIEW_SECONDS = 20       # host's "click the truth to move on" gate
BLUFF_MAX_CHARS = 90
LAYOUT_PERCENT = 50

CATEGORIES = ["Words", "People", "Initials", "Movies", "Laws"]

# ---------------------------------------------------------------- smart bots
# memory: ludio-ai-smart-bots. Same OpenRouter models as the prod party games.
AI_MODEL = "deepseek/deepseek-v4-pro-0813"
AI_VISION_MODEL = "xiaomi/mimo-v2.6-pro"
AI_RULES = ("Definitely is a bluffing game like Balderdash. Everyone gets the same obscure prompt and "
            "invents a fake answer; the game adds the real answer. All the answers go up on the board and "
            "players vote for the one they believe is real. You score 1 point for every player who picks your "
            "fake. Categories: Words (what an obscure word means), People (who an obscure person was), "
            "Initials (what the letters stand for), Movies (what an obscure film is about), Laws (what an odd "
            "real law forbids).")
AI_BLUFF_GOAL = ("Your answer must be FALSE. This is a bluffing game: making things up is the whole point, so "
                 "invent freely. Do not write the real answer, and do not write anything close to it. If you "
                 "think you know or can guess the real meaning, deliberately change the key facts (a different "
                 "thing, place, job, era or purpose), or ignore it and invent something entirely new. "
                 "The fake should still sound believable, written the way a real answer in this category "
                 "would be: a dictionary-style definition for a word, a short biography line for a person, the "
                 "full name for initials, a one-line plot for a film, the thing the law forbids. Plain and "
                 "specific beats funny or dramatic. Under 90 characters. Do not use em-dashes.")

# ---------------------------------------------------------------- palette
BG = "#1E3A34"        # deep teal
TEXT = "white"
# The widget textColor also colours the selectCentralWidgetDeck prompt (grey box),
# so the board is a light tint of the green board image with black text.
BOARD_TEXT = "black"
BOARD_TINT = "e_colorize:90,co_rgb:E6F2EC"
ROUND_NOTE_SECONDS = 12
BORDER = "#E0B341"    # gold
TRUTH_HIGHLIGHT = "#D1FFBD"   # caption_contraption's correct-answer green
BLUFF_HIGHLIGHT = "#ffcccb"   # caption_contraption's fake-answer pink
CARD_BG = "#FFF7E3"
CARD_TEXT = "#1E2A28"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
AUDIO = "https://res.cloudinary.com/liars-club/video/upload/audio"

# [rows, cols] — never more than 3 columns: the cards carry a sentence each
WIDGET_DIMS = {
    "1": [1, 1], "2": [1, 2], "3": [1, 3], "4": [2, 2], "5": [2, 3],
    "6": [2, 3], "7": [3, 3], "8": [3, 3], "9": [3, 3], "10": [4, 3],
    "11": [4, 3], "12": [4, 3], "13": [5, 3],
}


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


def neq(a, b):
    return S("notEqual", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def AND(*args):
    return S("logicalAND", *[X("arg%d" % (i + 1), a) if "selector" in a else a for i, a in enumerate(args)])


def obj_get(obj, key_param, default_param):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default_param)


def obj_set(obj, field_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), field_param, value_param)


def fmt(key, *args):
    return S("formatString", C("format", key), *[C("arg%d" % (i + 1), a) if isinstance(a, str) else
                                                  X("arg%d" % (i + 1), a) for i, a in enumerate(args)])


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


def is_empty(var):
    return eq(X("arg1", length(var)), P("arg2", 0))


def readable_names(ids_var):
    """'A, B and C' from a list of player ids."""
    return S("listToString", X("list", S("getPlayerNamesByIds", C("ids", ids_var))), P("readable", True))


# ---------------------------------------------------------------- content bank
def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    bank, seen = [], set()
    for it in items:
        cat = it["category"].strip()
        prompt = it["prompt"].strip()
        answer = it["answer"].strip().rstrip(".")
        if cat not in CATEGORIES:
            raise SystemExit("unknown category %r for %r" % (cat, prompt))
        key = prompt.lower()
        if key in seen:
            print("  dup skipped:", prompt)
            continue
        seen.add(key)
        bank.append({"category": cat, "prompt": prompt, "answer": answer})
    if not bank:
        raise SystemExit("empty bank")
    counts = {c: sum(1 for b in bank if b["category"] == c) for c in CATEGORIES}
    print("  %d entries %s" % (len(bank), counts))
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
        "welcomeHeader": "Welcome to Definitely!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Definitely!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Definitely",
        "tut1Text": "Every round everyone gets the same prompt from one of five categories: an obscure <b>word</b>, a forgotten <b>person</b>, an organization's <b>initials</b>, an obscure <b>film</b>, or a real odd <b>law</b>. Nobody is told the real answer - the game keeps it.",
        "tut2Header": "Bluffing",
        "tut2Text": "You have 60 seconds to type a fake answer that sounds real. The real answer and everyone's fakes land on the board, shuffled. Hover over a card to read it larger.",
        "tut3Header": "Voting",
        "tut3Text": "Read every answer, then click the one you think is real. Your votes stay hidden until the reveal. Don't pick your own bluff - it scores nothing.",
        "tut4Header": "Scoring",
        "tut4Text": "<b>+2</b> for picking the truth.<br/><b>+1</b> for every player fooled by your bluff.<br/>Type the real answer by accident and you get <b>+2</b> and sit out the vote.",
        "tut5Header": "Winning",
        "tut5Text": "Every %d rounds the host decides whether to keep playing. Most points wins.<br/><br/>Tip: the truth is usually plainer than the bluffs - so write plain." % ROUNDS_PER_VOTE,
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "fmtRoundText": "Category: ($1), <b>($2)</b><br/>($3)<br/><br/>Write a fake answer that sounds real.",
        "fmtRoundClip": "Definitely - round ($1)",
        "categoryQuestions": {
            "Words": "What does this word mean?",
            "People": "Who was this person?",
            "Initials": "What do these initials stand for?",
            "Movies": "What is this film about?",
            "Laws": "What does this real law forbid?",
        },
        "unknownCategoryQuestion": "What is the real answer?",
        "writeBluffTitle": "Your bluff",
        "fmtWriteBluffQuestion": "($1) - ($2) Write a fake answer that sounds like the real one.",
        "blankText": "(left it blank)",
        "accidentHeader": "Too good!",
        "fmtAccidentText": "<b>($1)</b> wrote the real answer by accident. +2 each - they sit out the vote this round.",
        "slotLabels": [str(i + 1) for i in range(MAX_SLOTS)],
        "voteQuestion": "Read every answer (hover to enlarge), then click the one you think is real. Picking your own bluff scores nothing.",
        "noVotersHeader": "Nobody left to vote",
        "noVotersText": "Everyone wrote the real answer, so there is no vote this round.",
        "truthLabel": "THE TRUTH",
        "fmtReviewBoard": "The real answer was: ($1). ($2), click it to continue!",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play %d more rounds?" % ROUNDS_PER_VOTE,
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
        "definitelyBank": bank,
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
        "minPlayers": 3,
        "maxPlayers": MAX_PLAYERS,
        "preferredPlayersQnt": [4, 5, 6, 7, 8],
        "timePerRound": 4,
        "aiBotModel": AI_MODEL,
        "aiBotVisionModel": AI_VISION_MODEL,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone bluffs, everyone votes.",
                    "color": "#E0B341", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player",
                          "description": "Write a convincing fake answer, then spot the real one.",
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
        },
        "soundboard": {"default": {
            "reminder": AUDIO + "/reminder.mp4",
            "success": AUDIO + "/avalon/sounds/success.mp3",
            "failure": AUDIO + "/avalon/sounds/failure.mp3",
            "place": AUDIO + "/other/swap.mp3",
            "clap": AUDIO + "/polite_clap.mp3",
            "treasure": AUDIO + "/treasure.mp3",
            "silly_music": AUDIO + "/silly_music.mp3",
            "prompt": AUDIO + "/forsee.mp3",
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
            ("entries", cached("definitelyBank")),
            ("roundsSinceVote", 0),
            ("bluffers", []),
            ("slotDecks", []),
            ("slotAuthors", []),
            ("deckToAuthor", {}),
            ("answers", {}),
            ("accidentals", []),
            ("blanks", []),
            ("voters", []),
            ("votes", {}),
            ("deckVoters", {}),
            ("revealLabels", []),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": S("formatString", C("format", "fmtTeachMoment"),
                                  X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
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
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 16}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 14, "image": "winner"}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    entries_empty = is_empty("entries")

    # No Dasher: everyone bluffs, the game holds the real answer.
    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("roundsSinceVote", S("inc", C("arg", "roundsSinceVote"))),
            ("bluffers", cached("players")),
            # refill the working list once it is used up, then take one by INDEX
            # (shuffle, pop the head) — items are objects, so no listsSubtract on them
            ("entries", S("ifElse", X("condition", entries_empty), C("thenValue", "definitelyBank"), C("elseValue", "entries"))),
            ("entries", S("shuffleList", C("list", "entries"))),
            ("entryCount", length("entries")),
            ("entry", S("selectElement", C("list", "entries"), P("index", 0))),
            ("entries", S("sublist", C("list", "entries"), P("start", 1), C("end", "entryCount"))),
            ("category", S("getObjectField", C("obj", "entry"), P("field", "category"))),
            ("prompt", S("getObjectField", C("obj", "entry"), P("field", "prompt"))),
            ("answer", S("getObjectField", C("obj", "entry"), P("field", "answer"))),
            ("answerLower", S("toLowerCase", C("text", "answer"))),
            ("categoryQuestion", obj_get("categoryQuestions", C("value", "category"), C("defaultValue", "unknownCategoryQuestion"))),
            # per-round state
            ("answers", {}),
            ("accidentals", []),
            ("blanks", []),
            ("votes", {}),
            ("deckVoters", {}),
            ("revealLabels", []),
        ),
        act("startClip", computed={"title": fmt("fmtRoundClip", "roundNumber")}),
        notif(preset={"duration": ROUND_NOTE_SECONDS},
              cached_={"to": "players", "image": "bannerImg"},
              computed={"header": fmt("fmtRoundHeader", "roundNumber"),
                        "text": fmt("fmtRoundText", "category", "prompt", "categoryQuestion")}),
    ])

    write = group("Write bluffs", [
        layout,
        act("createInput",
            preset={"type": "text", "terminationCondition": "get_all_values", "scope": "player",
                    "duration": WRITE_SECONDS, "private": True, "vertical": True,
                    "maxCount": BLUFF_MAX_CHARS, "defaultValue": "",
                    "sounds.waitForSoundEnd": False,
                    "aiBotContext.enabled": True,
                    "aiBotContext.summary": AI_RULES,
                    "aiBotContext.goal": AI_BLUFF_GOAL},
            cached_={"actors": "bluffers", "playList.0": "bluffers", "title": "writeBluffTitle"},
            computed={
                "sounds.list": S("concat",
                                 X("list1", S("createList", P("arg1", "soundboard.reminder"))),
                                 X("list2", S("randomElementsList",
                                              P("list", ["soundboard.music_1", "soundboard.music_2", "soundboard.music_3"]),
                                              P("length", 1)))),
                "question": fmt("fmtWriteBluffQuestion", "prompt", "categoryQuestion"),
            },
            save=svc(("answers", cached("lastActionResult")))),
    ])

    # -------- scan the bluffs: accidental truths and blanks (repeat over players)
    scan = group("Scan bluffs", [
        empty(
            ("sPlayer", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
            ("sIsBluffer", S("contains", C("list", "bluffers"), C("element", "sPlayer"))),
            ("sText", obj_get("answers", C("value", "sPlayer"), P("defaultValue", ""))),
            ("sLower", S("toLowerCase", C("text", "sText"))),
            ("sIsTruth", AND(C("arg1", "sIsBluffer"), eq(C("arg1", "sLower"), C("arg2", "answerLower")))),
            ("sIsBlank", AND(C("arg1", "sIsBluffer"), eq(X("arg1", S("stringLength", C("text", "sLower"))), P("arg2", 0)))),
            ("accidentals", S("ifElse", C("condition", "sIsTruth"),
                              X("thenValue", S("append", C("list", "accidentals"), C("element", "sPlayer"))),
                              C("elseValue", "accidentals"))),
            ("blanks", S("ifElse", C("condition", "sIsBlank"),
                         X("thenValue", S("append", C("list", "blanks"), C("element", "sPlayer"))),
                         C("elseValue", "blanks"))),
        ),
    ], repeat={"qnt": cached("numPlayers")})

    board_setup = group("Board setup", [
        empty(
            ("dropped", S("concat", C("list1", "accidentals"), C("list2", "blanks"))),
            # the game's own card: author TRUTH_ID, text = the real answer
            ("answers", obj_set("answers", P("fieldName", TRUTH_ID), C("value", "answer"))),
            ("slotAuthors", S("shuffleList", X("list", S("append",
                X("list", S("listsSubtract", C("list1", "players"), C("list2", "dropped"))),
                P("element", TRUTH_ID))))),
            ("slotCount", length("slotAuthors")),
            ("slotDecks", S("sublist", C("list", "allSlotDecks"), P("start", 0), C("end", "slotCount"))),
            ("deckToAuthor", S("createDict", C("keys", "slotDecks"), C("values", "slotAuthors"))),
            ("truthIdx", S("indexOf", C("list", "slotAuthors"), P("element", TRUTH_ID))),
            ("truthSlot", S("selectElement", C("list", "slotDecks"), C("index", "truthIdx"))),
            ("truthSlotList", one_list(C("arg1", "truthSlot"))),
            ("voters", S("listsSubtract", C("list1", "bluffers"), C("list2", "accidentals"))),
            ("numVoters", length("voters")),
            ("noVoters", is_empty("voters")),
        ),
        update_score([score_entry(C("arg1", "accidentals"), "delta", P("arg2", 2))],
                     skip=[is_empty("accidentals")]),
        notif(preset={"duration": 6, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
              cached_={"to": "players", "playList.0": "players", "header": "accidentHeader"},
              computed={"text": fmt("fmtAccidentText", readable_names("accidentals"))},
              skip=[is_empty("accidentals")]),
        layout,
        act("createGenericCardWidget",
            preset={"ratio": "1.6", "textColor": BOARD_TEXT,
                    "backgroundImage": assets["board"].replace("/image/upload/", "/image/upload/%s/" % BOARD_TINT)},
            cached_={"decks": "slotDecks"},
            computed={"dimensions": S("getObjectField", C("obj", "widgetDims"), C("field", "slotCount"))}),
        act("setDeckLabels", cached_={"decks": "slotDecks"},
            computed={"labels": S("sublist", C("list", "slotLabels"), P("start", 0), C("end", "slotCount"))}),
    ])

    populate = group("Populate board", [
        empty(
            ("slotAuthor", S("selectElement", C("list", "slotAuthors"), C("index", "repeatIndex"))),
            ("slotText", obj_get("answers", C("value", "slotAuthor"), C("defaultValue", "blankText"))),
            ("slot", S("selectElement", C("list", "slotDecks"), C("index", "repeatIndex"))),
        ),
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.place"]},
              cached_={"playList.0": "players"}),
        act("createCard",
            preset={"fontHeightPercentage": 8, "ratio": 1.6, "background": CARD_BG, "textColor": CARD_TEXT,
                    "enlargeOnHover": True},
            cached_={"deck": "slot", "cardText": "slotText"}),
        empty(preset={"delay": 1}),
    ], repeat={"qnt": cached("slotCount")})

    # -------- everyone reads the board and votes at once: one multi-actor deck
    # click. Bots vote at random (no aiBotContext here, on Ankit's call).
    vote = group("Vote", [
        act("selectCentralWidgetDeck",
            preset={"terminationCondition": "get_needed_votes", "duration": VOTE_SECONDS,
                    "privatePrompt": True, "pulse": True,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"decks": "slotDecks", "actors": "voters", "neededVotes": "numVoters",
                     "playList.1": "voters", "question": "voteQuestion"},
            save=svc(("votes", cached("lastActionResult")))),
    ], skipCondition=[cached("noVoters")])

    no_voters = group("No voters", [
        notif(preset={"duration": 5}, cached_={"to": "players", "header": "noVotersHeader", "text": "noVotersText"}),
    ], skipCondition=[NOT(C("arg", "noVoters"))])

    # -------- tally: one pass over players groups the scoring votes by deck.
    # A vote for your own bluff is dropped (it scores nothing, draws no arrow).
    tally = group("Tally votes", [
        empty(
            ("tPlayer", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
            ("tIsVoter", S("contains", C("list", "voters"), C("element", "tPlayer"))),
            ("tPick", obj_get("votes", C("value", "tPlayer"), P("defaultValue", "none"))),
            ("tAuthor", obj_get("deckToAuthor", C("value", "tPick"), P("defaultValue", "none"))),
            ("tCounts", AND(C("arg1", "tIsVoter"),
                            neq(C("arg1", "tAuthor"), P("arg2", "none")),
                            neq(C("arg1", "tAuthor"), C("arg2", "tPlayer")))),
        ),
        empty(("deckVoters", obj_set("deckVoters", C("fieldName", "tPick"),
                                     X("value", S("append",
                                                  X("list", obj_get("deckVoters", C("value", "tPick"), P("defaultValue", []))),
                                                  C("element", "tPlayer"))))),
              skip=[NOT(C("arg", "tCounts"))]),
    ], repeat={"qnt": cached("numPlayers")}, skipCondition=[cached("noVoters")])

    # -------- reveal, caption_contraption style: music, then for every bluff
    # arrows from its victims to its author, the author's name on the card and a
    # pink highlight, +1 per victim; then the truth in green, its finders lifted
    # to the top row (+2 each).
    reveal_start = group("Reveal music", [
        layout,
        empty(preset={"delay": 1.5}),
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.silly_music"]},
              cached_={"playList.1": "players"}),
    ])

    prev_skipped = {"selector": "isPrevActionSkipped"}
    reveal_bluffs = group("Reveal bluffs", [
        empty(
            ("rSlot", S("selectElement", C("list", "slotDecks"), C("index", "repeatIndex"))),
            ("rAuthor", S("selectElement", C("list", "slotAuthors"), C("index", "repeatIndex"))),
            ("rIsTruth", eq(C("arg1", "rAuthor"), P("arg2", TRUTH_ID))),
            # never name-look-up TRUTH_ID (it is not a player): use a real id instead
            ("rNameId", S("ifElse", C("condition", "rIsTruth"), C("thenValue", "players.0"), C("elseValue", "rAuthor"))),
            ("rAuthorName", name_of(C("id", "rNameId"))),
            ("rVoters", obj_get("deckVoters", C("value", "rSlot"), P("defaultValue", []))),
            ("rNumVotes", length("rVoters")),
            ("revealLabels", S("append", C("list", "revealLabels"),
                               X("element", S("ifElse", C("condition", "rIsTruth"),
                                              C("thenValue", "truthLabel"), C("elseValue", "rAuthorName"))))),
        ),
        act("drawArrows",
            skip=S("logicalOR", X("arg1", is_empty("rVoters")), C("arg2", "rIsTruth")),
            preset={"duration": 1},
            computed={"arrows": S("createDict", C("keys", "rVoters"),
                                  X("values", S("createItemList", C("length", "rNumVotes"),
                                                X("item", one_list(C("arg1", "rAuthor"))))))}),
        act("setDeckLabel", skip=prev_skipped, cached_={"deck": "rSlot", "label": "rAuthorName"}),
        act("highlightDecks", skip=prev_skipped, preset={"color": BLUFF_HIGHLIGHT},
            computed={"decks": one_list(C("arg1", "rSlot"))}),
        empty(skip=prev_skipped, preset={"delay": 1.5}),
        update_score([score_entry(X("arg1", one_list(C("arg1", "rAuthor"))), "delta", C("arg2", "rNumVotes"))],
                     skip=prev_skipped),
        empty(skip=prev_skipped, preset={"delay": 1}),
    ], repeat={"qnt": cached("slotCount")})

    reveal_truth = group("Reveal truth", [
        empty(
            ("truthFinderIds", obj_get("deckVoters", C("value", "truthSlot"), P("defaultValue", []))),
        ),
        act("changeLayout", skip=is_empty("truthFinderIds"),
            preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT},
            cached_={"top": "truthFinderIds"},
            computed={"bottom": S("listsSubtract", C("list1", "players"), C("list2", "truthFinderIds"))}),
        empty(skip=prev_skipped, preset={"delay": 2}),
        act("animateBox", skip=prev_skipped,
            preset={"animation": "winner", "sounds.list": ["soundboard.treasure"], "sounds.waitForSoundEnd": False},
            cached_={"userIds": "truthFinderIds", "playList.1": "players"}),
        update_score([score_entry(C("arg1", "truthFinderIds"), "delta", P("arg2", 2))], skip=prev_skipped),
        act("highlightDecks", preset={"color": TRUTH_HIGHLIGHT}, cached_={"decks": "truthSlotList"}),
        act("setDeckLabels", cached_={"decks": "slotDecks", "labels": "revealLabels"}),
    ])

    advance = group("Advance", [
        act("selectCentralWidgetDeck",
            preset={"pulse": True,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.prompt"]},
            cached_={"decks": "truthSlotList", "actors": "host", "defaultSelect": "truthSlot",
                     "playList.0": "players"},
            computed={"question": fmt("fmtReviewBoard", "answer", name_of(C("id", "host.0"))),
                      "duration": connected_duration("host.0", REVIEW_SECONDS)}),
        act("removeAllHighlightDecks"),
        act("removeAllHighlights"),
        layout,
    ])

    cleanup = group("Cleanup", [
        act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "slotDecks"}),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
        empty(("currentMinScore", S("getMinCurrentScore"))),
    ])

    # The host vote comes every ROUNDS_PER_VOTE rounds.
    end_game = group("End game?", [
        play_again_vote(play_again_ref),
        empty(("roundsSinceVote", 0)),
    ], checkWinCondition=True,
        skipCondition=[S("lessThan", C("arg1", "roundsSinceVote"), P("arg2", ROUNDS_PER_VOTE))])

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        empty(("reset", False)),    # the vote is skipped mid-lap, so clear it here
    ], skipCondition=[NOT(C("arg", "reset"))])

    end_clip = group("End clip", [{"key": "endClip"}])

    change_players = group("Change players", [],
                           turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, round_setup, write, scan, board_setup, populate, vote, no_voters,
            tally, reveal_start, reveal_bluffs, reveal_truth, advance, cleanup, end_game, reset_scores,
            end_clip, change_players]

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
        raise SystemExit("run scripts/definitely/gen_definitely_assets.py first (needs %s)" % ASSETS_JSON)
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
