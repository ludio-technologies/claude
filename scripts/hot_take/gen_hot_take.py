#!/usr/bin/env python3
"""Generate game_jsons/hot_take.json — Hot Take (retheme of Outlandish).
3–12 players, 3 mins/round.

Round: the Responder (rotates with gameLoopIndex) gets an outlandish question
(strings.Default.hotTakeBank, consumed through a working copy `questions`). The
question sits on the central widget as a text card. The Responder answers OUT
LOUD inside a 60-s single-button vote ("I'VE SAID MY PIECE" ends it early) that
everyone can see counting down; the group debates. Then every other player — a
Judge — holds a hand of 5 award cards (real cards from hot_take_cards, dealt and
topped up to 5 at the start of every round) and plays 0–2 of them to their OWN
videobox deck (smart-parallel playCards, minCards 0 / maxCards 2, 25 s), so the
table sees who gave what as it happens. The Tally loop reads each judge's
videobox (getDeckCards → label), builds the "who gave what" recap, counts the
awards and moves the cards onto the Responder's videobox pile. Given awards go
to a discard at the end of each lap and are shuffled back into the draw pile
whenever it runs short.

NO POINTS (Ankit, 2026-09-30, after player feedback): no showScore, no
updateScore, award cards carry no values. After EVERY round the host is asked
whether to keep playing (Keep playing / I'M SO DONE - nothing to keep or reset);
the game simply ends when the group is done, with no winner.

  python3 scripts/hot_take/gen_hot_take.py
  python3 documentation/validate_game_json.py game_jsons/hot_take.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Skeleton and DSL follow
scripts/who_said_that/gen_who_said_that.py.
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "hot_take.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "hot_take.json")
ASSETS_JSON = os.path.join(HERE, "hot_take_assets.json")

MIN_PLAYERS = 3
MAX_PLAYERS = 12
HAND_SIZE = 5
MAX_GIVE = 2
TALK_SECONDS = 75
AWARD_SECONDS = 25
LAYOUT_PERCENT = 45

# ---------------------------------------------------------------- palette
BG = "#2A1520"        # deep plum
TEXT = "white"
BORDER = "#FF7A3D"    # flame
HIGHLIGHT = "#FF7A3D"
CARD_BG = "#FFF8EC"
CARD_TEXT = "#2E1A22"
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
TRANSPARENT = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
AUDIO = "https://res.cloudinary.com/liars-club/video/upload/audio"
CARDS_JSON = os.path.join(ROOT, "game_jsons", "hot_take_cards.json")

# One pile per player on the central widget: the question they got plus the awards they
# received. At most 3 columns so the text cards stay readable; rows grow with the table.
PILE_DECKS = ["pile_%d" % i for i in range(MAX_PLAYERS)]
PILE_DIMS = {str(n): [-(-n // 3), min(n, 3)] if n != 4 else [2, 2] for n in range(MIN_PLAYERS, MAX_PLAYERS + 1)}
# The widget's text colour is forced dark, so the board under it has to be light:
# the plum board art, washed out towards cream.
LIGHT_BOARD_TINT = "e_colorize:85,co_rgb:F6E4D2"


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


def deck_count(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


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


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def connected_duration(actor_param, secs):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), actor_param)),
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
    bank, seen = [], set()
    for it in doc["items"]:
        q = it["question"].strip()
        if q.lower() in seen:
            print("  dup skipped:", q)
            continue
        seen.add(q.lower())
        bank.append({"question": q})
    if not bank:
        raise SystemExit("empty question bank")
    print("  %d questions, %d awards in the bank" % (len(bank), len(doc.get("awards", []))))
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
        "targets": "playAgainTargets",
        "pollVoteTargetsOptions": "playAgainOptions",
    }
    # scoreless: only playAgain matters - drop the template's `reset` read
    v["saveValueInCache"] = [s for s in v.get("saveValueInCache", []) if s.get("name") != "reset"]
    assert any(s.get("name") == "playAgain" for s in v["saveValueInCache"])
    return v


# ---------------------------------------------------------------- strings
def build_strings(bank):
    like = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
    dislike = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
    nxt = "https://res.cloudinary.com/liars-club/image/upload/icons/next-svgrepo-com.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Hot Take!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Hot Take!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Hot Take",
        "tut1Text": "Each round one player takes the <b>hot seat</b> and gets an outrageous question - <i>fight one horse-sized duck or a hundred duck-sized horses?</i> Everyone sees the question on screen while they answer.",
        "tut2Header": "The hot seat",
        "tut2Text": "The player in the hot seat answers <b>out loud</b> - no typing - and has 75 seconds to pick a side and defend it. Everyone else can heckle, argue and ask follow-ups. Click <b>I'VE SAID MY PIECE</b> to end early.",
        "tut3Header": "The awards",
        "tut3Text": "Everyone else holds a secret hand of <b>five award cards</b> - <i>Bold Move</i>, <i>Technically Correct</i>, <i>Would Watch This</i>. After the answer, give the speaker <b>up to two</b> of your awards - or none. Pick the ones that fit; be generous when it was good.",
        "tut4Header": "Receiving awards",
        "tut4Text": "The speaker collects every award they receive, and you can see who gave what. Given awards leave your hand; you draw back up to five before the next round. There are no points - it's all about the awards.",
        "tut5Header": "Keep it going",
        "tut5Text": "The hot seat passes to the next player each round. After every round the host decides whether to keep playing.",
        # round flow
        "fmtRoundClip": "Hot Take - round ($1)",
        "fmtRoundHeader": "Round ($1): ($2) is in the hot seat",
        "fmtRoundText": "<b>($1)</b><br/><br/>($2) answers out loud - 60 seconds, no typing. Everyone else: listen, argue, and get your awards ready.",
        "fmtAwardsCard": "Awards: ($1)",
        "awardsCardNone": "No awards",
        "tut6Header": "The table",
        "tut6Text": "While awards are handed out, the middle of the table shows <b>one pile per player</b>, labeled with their name: the question they got and the awards they received. Open a pile to see it all.",
        "hotSeatTitle": "Hot seat",
        "fmtHotSeatQuestion": "($1), answer out loud and defend it: ($2)",
        "doneTalkingTargets": ["I'VE SAID MY PIECE"],
        "doneTalkingOptions": {"I'VE SAID MY PIECE": opt(nxt, "green")},
        "fmtGiveAwards": "Give ($1) up to two awards - or none. Click the cards you want to give, then confirm.",
        "fmtRecapLine": "<b>($1)</b>: ($2)",
        "fmtRecapNone": "<b>($1)</b>: nothing",
        "fmtRecapJoin": "($1)($2)<br/>",
        "fmtRevealNoneHeader": "No awards for ($1)!",
        "revealNoneText": "Tough crowd - not a single award. Better luck next time.",
        # play again (no scores, so nothing to keep or reset)
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another round?",
        "playAgainTargets": ["Keep playing", "I'M SO DONE"],
        "playAgainOptions": {
            "Keep playing": opt(like, "green"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        # content
        "hotTakeBank": bank,
    }


# ---------------------------------------------------------------- game
def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": MIN_PLAYERS,
        "maxPlayers": MAX_PLAYERS,
        "preferredPlayersQnt": [4, 5, 6, 7, 8],
        "timePerRound": 3,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone takes the hot seat; everyone hands out awards.",
                    "color": "#FF7A3D", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player",
                          "description": "Answer outrageous questions out loud; award the answers you hear.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "rolesPreset": {},
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "board": {"url": assets["board"]},
            "cardback": {"url": assets["cardback"]},
            "transparent": {"url": TRANSPARENT},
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
        }},
        "strings": {"Default": build_strings(bank)},
    }

    visual = {
        "backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER,
        "increaseHandHeight": True,
        "cardHandBackgroundImage": WOOD,
    }

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})
    hot_seat_layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT},
                          cached_={"top": "responderList", "bottom": "judges"})
    videobox_decks = act("createVideoboxDecks", preset={"cardback": "cardback"}, cached_={"players": "players"})

    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("playAgain", True),
            ("pileDecks", S("sublist", P("list", PILE_DECKS), P("start", 0), C("end", "numPlayers"))),
            ("pileDims", PILE_DIMS),
            ("awardNames", [c["name"] for c in json.load(open(CARDS_JSON))["cards"]]),
            ("roundTitles", []),
            # working copy of the bank — the strings bank itself is never written
            ("questions", cached("hotTakeBank")),
            ("judges", []),
            ("judgeDecks", []),
            ("judgeDurations", []),
            ("recap", ""),
            ("roundAwards", 0),
            ("voteResult", []),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        act("createDeck", preset={"name": "hot_take_cards", "set": "all", "customName": "draw"}),
        act("createCustomDeck", preset={"name": "used_questions", "public": True, "counter": False}),
        act("createCustomDeck", preset={"name": "pile_hold"}),
        *[act("createCustomDeck", preset={"name": d, "public": True, "counter": False,
                                          "inspectDeck": True, "enlargeOnHover": True}) for d in PILE_DECKS],
        act("createCustomDeck", preset={"name": "discard", "public": True, "counter": False}),
        videobox_decks,
        act("shuffleDeck", preset={"deck": "draw"}),
        act("dealDeck", preset={"deck": "draw", "qnt": HAND_SIZE, "sortBy": "weight", "order": "asc"},
            cached_={"targets": "players"}),
        act("showAllPlayersHands"),
        act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
        layout,
    ]

    # ---------------------------------------------------------------- loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 16, "image": "cardback"}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut6Header", "text": "tut6Text"}),
        notif(preset={"duration": 14, "image": "winner"}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    light_board = assets["board"].replace("/image/upload/", "/image/upload/%s/" % LIGHT_BOARD_TINT)

    # label every pile with its player's name (refreshed each round in case the roster changed)
    label_piles = group("Label piles", [
        act("setDeckLabel",
            computed={"deck": S("selectElement", C("list", "pileDecks"), C("index", "spaIndex")),
                      "label": name_of(X("id", S("selectElement", C("list", "players"), C("index", "spaIndex"))))}),
    ], parallel={"type": "smart", "qnt": cached("numPlayers")})

    show_board = group("Show board", [
        act("createGenericCardWidget",
            preset={"cardback": "cardback", "backgroundImage": light_board, "ratio": "1.6"},
            cached_={"decks": "pileDecks"},
            computed={"dimensions": S("getCachedObjectValue", P("objectName", "pileDims"),
                                      C("value", "numPlayers"), P("defaultValue", [4, 3]))}),
    ])

    # draw pile short of a worst-case round (2 per judge) → shuffle the discard back in
    recycle = group("Recycle awards", [
        act("moveCards", preset={"type": "deck", "from": "discard", "to": "draw"}),
        act("shuffleDeck", preset={"deck": "draw"}),
    ], skipCondition=[
        gte(X("arg1", deck_count(P("deck", "draw"))), X("arg2", S("multiply", P("arg1", MAX_GIVE), C("arg2", "numPlayers")))),
        eq(X("arg1", deck_count(P("deck", "discard"))), P("arg2", 0)),
    ])

    # deficit top-up to HAND_SIZE for everyone (also seeds a player who joined between rounds)
    refill = group("Refill hands", [
        empty(
            ("refillPlayer", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
            ("refillList", one_list(C("arg1", "refillPlayer"))),
            ("refillNeed", S("maxValue", X("list", S("createList",
                X("arg1", S("subtract", P("arg1", HAND_SIZE),
                            X("arg2", S("listLength", X("list", S("playerHand", C("playerId", "refillPlayer"))))))),
                P("arg2", 0))))),
            ("refillQnt", S("minValue", X("list", S("createList",
                C("arg1", "refillNeed"), X("arg2", deck_count(P("deck", "draw"))))))),
        ),
        act("dealDeck", preset={"deck": "draw", "sortBy": "weight", "order": "asc"},
            cached_={"targets": "refillList", "qnt": "refillQnt"},
            skip=eq(C("arg1", "refillQnt"), P("arg2", 0))),
    ], repeat={"qnt": cached("numPlayers")})

    questions_empty = eq(X("arg1", length("questions")), P("arg2", 0))

    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("responderIdx", S("remainder", C("arg1", "gameLoopIndex"), C("arg2", "numPlayers"))),
            ("responder", S("selectElement", C("list", "players"), C("index", "responderIdx"))),
            ("responderName", name_of(C("id", "responder"))),
            ("responderList", one_list(C("arg1", "responder"))),
            ("responderPile", S("formatString", P("format", "pile_($1)"), C("arg1", "responderIdx"))),
            ("questionName", S("formatString", P("format", "question_($1)"), C("arg1", "roundNumber"))),
            ("roundTitles", []),
            ("judges", S("listsSubtract", C("list1", "players"), C("list2", "responderList"))),
            ("numJudges", length("judges")),
            ("judgeDecks", []),
            ("judgeDurations", []),
            ("recap", ""),
            ("roundAwards", 0),
            # refill the working question list once it has been used up, then take one
            # by INDEX (shuffle, pop the head) — items are objects, so no listsSubtract
            ("questions", S("ifElse", X("condition", questions_empty), C("thenValue", "hotTakeBank"), C("elseValue", "questions"))),
            ("questions", S("shuffleList", C("list", "questions"))),
            ("questionCount", length("questions")),
            ("questionItem", S("selectElement", C("list", "questions"), P("index", 0))),
            ("questions", S("sublist", C("list", "questions"), P("start", 1), C("end", "questionCount"))),
            ("questionText", S("getObjectField", C("obj", "questionItem"), P("field", "question"))),
        ),
        act("startClip", computed={"title": fmt("fmtRoundClip", C("arg1", "roundNumber"))}),
        act("createCard",
            preset={"fontHeightPercentage": 8, "ratio": 1.6, "background": CARD_BG, "textColor": CARD_TEXT},
            cached_={"deck": "responderPile", "cardText": "questionText", "name": "questionName"}),
        act("highlightPlayers", preset={"color": HIGHLIGHT}, cached_={"listOfPlayers": "responderList"}),
        hot_seat_layout,
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.place"]},
              cached_={"playList.0": "players"}),
    ])

    # per-judge data the smart-parallel award block reads by spaIndex (nothing is
    # written inside the parallel block itself — feedback_parallel_precompute_pattern)
    judge_decks = group("Judge decks", [
        empty(
            ("judgeAt", S("selectElement", C("list", "judges"), C("index", "repeatIndex"))),
            ("judgeDecks", S("append", C("list", "judgeDecks"),
                             X("element", S("formatString", P("format", "videobox_($1)"), C("arg1", "judgeAt"))))),
            ("judgeDurations", S("append", C("list", "judgeDurations"),
                                 X("element", connected_duration(C("element", "judgeAt"), AWARD_SECONDS)))),
        ),
    ], repeat={"qnt": cached("numJudges")})

    # the talk window: a one-button vote so the whole table sees the countdown
    hot_seat = group("Hot seat", [
        act("createVote",
            preset={"type": "target_poll", "terminationCondition": "get_all_votes",
                    "showResultInRealTime": True, "showResultDuration": 0, "showResultDelay": 0,
                    "oneClick": True, "allowRevoting": False,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"actors": "responderList", "playList.0": "players", "title": "hotSeatTitle",
                     "targets": "doneTalkingTargets", "pollVoteTargetsOptions": "doneTalkingOptions"},
            computed={"question": fmt("fmtHotSeatQuestion", C("arg1", "responderName"), C("arg2", "questionText")),
                      "duration": connected_duration(C("element", "responder"), TALK_SECONDS)},
            save=svc(("voteResult", cached("lastActionResult.voteResult")))),
    ])

    awards_cue = group("Awards cue", [
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
              cached_={"playList.0": "judges"}),
    ])

    give_awards = group("Give awards", [
        act("playCards",
            preset={"minCards": 0, "maxCards": MAX_GIVE, "playable": "availableCards"},
            computed={"actor": S("selectElement", C("list", "judges"), C("index", "spaIndex")),
                      "target": S("selectElement", C("list", "judgeDecks"), C("index", "spaIndex")),
                      "duration": S("selectElement", C("list", "judgeDurations"), C("index", "spaIndex")),
                      "notification": fmt("fmtGiveAwards", C("arg1", "responderName"))}),
    ], parallel={"type": "smart", "qnt": cached("numJudges")})

    tally = group("Tally", [
        empty(
            ("judge", S("selectElement", C("list", "judges"), C("index", "repeatIndex"))),
            ("judgeName", name_of(C("id", "judge"))),
            ("judgeDeck", S("selectElement", C("list", "judgeDecks"), C("index", "repeatIndex"))),
            ("givenCards", S("getDeckCards", C("deck", "judgeDeck"))),
            ("givenTitles", S("getObjectFieldList", C("list", "givenCards"), P("field", "label"))),
            ("givenCount", length("givenTitles")),
            ("roundAwards", S("add", C("arg1", "roundAwards"), C("arg2", "givenCount"))),
            ("roundTitles", S("concat", C("list1", "roundTitles"), C("list2", "givenTitles"))),
            ("recapLine", S("ifElse",
                            X("condition", gt(C("arg1", "givenCount"), P("arg2", 0))),
                            X("thenValue", fmt("fmtRecapLine", C("arg1", "judgeName"),
                                               X("arg2", S("listToString", C("list", "givenTitles"), P("delimiter", ", "))))),
                            X("elseValue", fmt("fmtRecapNone", C("arg1", "judgeName"))))),
            ("recap", fmt("fmtRecapJoin", C("arg1", "recap"), C("arg2", "recapLine"))),
        ),
        act("drawArrows", preset={"duration": 1},
            computed={"arrows": S("createDict", X("keys", one_list(C("arg1", "judge"))),
                                  X("values", S("createList", C("arg1", "responderList"))))},
            skip=eq(C("arg1", "givenCount"), P("arg2", 0))),
        act("moveCards", preset={"type": "deck", "reverseOrder": True}, cached_={"from": "judgeDeck", "to": "responderPile"},
            skip=eq(C("arg1", "givenCount"), P("arg2", 0))),
    ], repeat={"qnt": cached("numJudges")})

    # no scoring: a clap + animation when the speaker got anything, a short card when nobody gave a thing
    reveal = group("Reveal", [
        empty(preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.clap"]},
              cached_={"playList.0": "players"}, skip=eq(C("arg1", "roundAwards"), P("arg2", 0))),
        act("animateBox", preset={"animation": "success"}, cached_={"userIds": "responderList"},
            skip=eq(C("arg1", "roundAwards"), P("arg2", 0))),
        notif(preset={"duration": 5},
              cached_={"to": "players", "text": "revealNoneText"},
              computed={"header": fmt("fmtRevealNoneHeader", C("arg1", "responderName"))},
              skip=gt(C("arg1", "roundAwards"), P("arg2", 0))),
    ])

    # the 90-card award deck can't sit on the table for a whole lap, so the real award
    # cards return to the discard and the pile keeps a text card listing them
    round_end = group("Round end", [
        empty(
            ("awardsCardText", S("ifElse", X("condition", gt(C("arg1", "roundAwards"), P("arg2", 0))),
                                 X("thenValue", fmt("fmtAwardsCard", C("arg1", "roundAwards"))),
                                 C("elseValue", "awardsCardNone"))),
        ),
        act("createCard",
            preset={"deck": "pile_hold", "fontHeightPercentage": 14, "ratio": 1.6, "background": CARD_BG,
                    "textColor": CARD_TEXT},
            cached_={"cardText": "awardsCardText"}),
        act("moveCards", preset={"type": "deck", "from": "pile_hold", "reverseOrder": True}, cached_={"to": "responderPile"}),
        act("moveCards", preset={"type": "deck", "to": "pile_hold", "qnt": 1},
            cached_={"from": "responderPile"}, computed={"cardNames": one_list(C("arg1", "questionName"))}),
        act("moveCards", preset={"type": "deck", "from": "pile_hold"}, cached_={"to": "responderPile"}),
        # a beat to look at the board with the award count on top
        empty(preset={"delay": 4}),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
        layout,
        act("removeAllHighlights"),
    ])

    lap_done = eq(X("arg1", S("remainder", X("arg1", S("inc", C("arg", "gameLoopIndex"))), C("arg2", "numPlayers"))),
                  P("arg2", 0))
    # asked after EVERY round (Ankit 2026-09-30); there are no scores to keep or reset
    play_again = group("Play again?", [
        play_again_vote(play_again_ref),
    ])

    # awards stay on the piles for the whole lap; when it ends they go back into circulation
    clear_piles = group("Clear piles", [
        empty(
            ("clearPile", S("selectElement", C("list", "pileDecks"), C("index", "repeatIndex"))),
            ("clearAwardNames", S("intersect",
                                  X("list1", S("getObjectFieldList", X("list", S("getDeckCards", C("deck", "clearPile"))),
                                               P("field", "name"))),
                                  C("list2", "awardNames"))),
            ("clearAwardCount", length("clearAwardNames")),
        ),
        act("moveCards", preset={"type": "deck", "to": "discard"},
            cached_={"from": "clearPile", "cardNames": "clearAwardNames", "qnt": "clearAwardCount"},
            skip=eq(C("arg1", "clearAwardCount"), P("arg2", 0))),
        act("moveCards", preset={"type": "deck", "to": "used_questions"}, cached_={"from": "clearPile"}),
    ], skipCondition=[NOT(X("arg", lap_done))], repeat={"qnt": cached("numPlayers")})

    check_win = group("Check win", [], checkWinCondition=True)

    end_clip = group("End clip", [{"key": "endClip"}])

    change_players = group("Change players", [],
                           turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, recycle, refill, round_setup, judge_decks, hot_seat, label_piles, show_board, awards_cue,
            give_awards, tally, reveal, round_end, play_again, clear_piles, check_win, end_clip, change_players]

    # ---------------------------------------------------------------- transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players")),
              ("pileDecks", S("sublist", P("list", PILE_DECKS), P("start", 0), C("end", "numPlayers")))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
        videobox_decks,
        layout,
    ]
    player_to_spec = [
        act("recallCards", preset={"deck": "discard"}, cached_={"targets": "oldPlayer"}),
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
        # scoreless: the game just ends when the group is done - no winner card. The validator wants the
        # canonical winners selector; with no scores everyone ties at 0, so everyone is a winner.
        "playersWinCondition": {
            "gameOverCondition": NOT(C("arg", "playAgain")),
            "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore"))),
        },
        "postGameActions": [act("hideAllPlayersHands"), {"key": "endClip"}],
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
        raise SystemExit("run scripts/hot_take/gen_hot_take_images.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}

    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {"sound_first": True, "hover": True})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
