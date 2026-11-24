#!/usr/bin/env python3
"""Generate game_jsons/hot_streak.json - Hot Streak (retheme of Card Sharks).

Two teams (Red / Blue), each with its own face-down row of playing cards in the
central widget (two rows, one per team). A control question ("Out of 100
people, how many...") decides who plays: the asked team types a number 0-100,
the other team calls Higher or Lower, the correct side takes control and plays
its row: Higher / Lower on every next card (ace high, a tie is a miss), Freeze
to bank progress after at least one correct call. A miss re-covers the run
(the revealed cards after the base card are moved to a used pile and fresh
face-down cards are dealt into those slots) and the opponent plays from their
own base card; after the opponent's turn ends a new question is asked. Clearing
the row wins the round. Best of three rounds, rows of 7 / 7 / 5, with a cap of
4 / 4 / 3 questions per round; the last question of a round is sudden death
(no freeze, any miss loses the round). ("Round" in player-facing text: on Ludio
the whole session is the game. The code still says gameNo / gameWon.)

Every call happens ON the board (Ankit 2026-10-02): HIGHER / LOWER / FREEZE are
piles at the end of the rows, the team clicks one (selectCentralWidgetDeck,
neededVotes 1 - the first click is the answer), and the card being called is
highlighted. FREEZE is only on the board while freezing is allowed.

Cards come from the shared staging deck `classic_cards` (set `without_jokers`,
52 cards with `weight` 2..14, ace = 14) imported twice via createDeck
(customName red_draw / blue_draw), so no cards JSON is needed.

Content: new_games_2026/content/hot_streak.json -> strings.Default.questionBank
(list of {question, answer, source}; answer is an integer 0-100). The game reads
only question/answer, never writes the bank (a shuffled working copy is
consumed and refilled), so a new bank is a re-run of this script.

  python3 scripts/hot_streak/gen_hot_streak.py
  python3 documentation/validate_game_json.py game_jsons/hot_streak.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied
from new_games_2026/templates/{enigma,emeralds}.json - the validator checks
those verbatim (modulo hoisted strings and cosmetic colours).
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "hot_streak.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "hot_streak.json")
ASSETS_JSON = os.path.join(HERE, "hot_streak_assets.json")

ROW_LENS = [7, 7, 5]          # cards per row in games 1, 2, 3
MAX_QUESTIONS = [4, 4, 3]     # questions per game; the last one is sudden death
GAMES_TO_WIN = 2              # best of three
MAX_SLOTS = max(ROW_LENS)

INPUT_SECONDS = 30            # control question: type a number
HL_SECONDS = 20               # control question: higher / lower call
CALL_SECONDS = 20             # card call: higher / lower / freeze
AUTO_CALL_THRESHOLD = 8       # nobody voted: weight <= 8 -> Higher, else Lower

CARD_BASE = "https://res.cloudinary.com/liars-club/image/upload/images/standard_cards"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"

BG = "#1B1B2F"
TEXT = "white"
BORDER = "#FF6B35"
RED_HEX = "#D83232"
BLUE_HEX = "#4EC1D0"

TEAMS = ("red", "blue")

# call piles in a third row under the two card rows, centred between blank spacers.
# Their cards come from the hot_streak_calls deck (scripts/hot_streak/gen_hot_streak_calls_deck.py).
HIGHER_DECK = "hs_higher"
LOWER_DECK = "hs_lower"
FREEZE_DECK = "hs_freeze"
FREEZE_STORE = "hs_freeze_store"   # off the board: FREEZE waits here while it can't be used
SPACER_DECKS = ["hs_spacer_%d" % i for i in range((max([7, 7, 5]) - 3 + 1) // 2 * 2)]
CALLS_DECK = "hot_streak_calls"
QUESTION_DECK = "hs_question"      # the control question, as a card, left of the call piles
ANSWER_DECK = "hs_answer"          # the asked team's number, right of them; label = the real answer once known
QA_DISCARD = "hs_qa_discard"
CURRENT_GOLD = "#FFD700"           # the card being called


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


def act(key, preset=None, cached_=None, computed=None, save=None, skip=None):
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
    if save:
        a["saveValueInCache"] = save
    return a


def empty(*entries, **kw):
    return act("emptyAction", save=svc(*entries) if entries else None, **kw)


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


def NOT(param):
    return S("logicalNOT", param)


def AND(*params):
    return S("logicalAND", *[{"name": "arg%d" % (i + 1), "type": p["type"], "value": p["value"]}
                             for i, p in enumerate(params)])


def OR(*params):
    return S("logicalOR", *[{"name": "arg%d" % (i + 1), "type": p["type"], "value": p["value"]}
                            for i, p in enumerate(params)])


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def length(var):
    return S("listLength", C("list", var))


def one_list(param):
    return S("createList", param)


def fmt(key, *args):
    return S("formatString", C("format", key), *[{"name": "arg%d" % (i + 1), "type": a["type"], "value": a["value"]}
                                                 for i, a in enumerate(args)])


def ident(template, *args):
    """formatString with an identifier template (deck names) - stays preset."""
    return S("formatString", P("format", template), *[{"name": "arg%d" % (i + 1), "type": a["type"], "value": a["value"]}
                                                      for i, a in enumerate(args)])


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default)


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def deck_len(deck_param):
    return S("listLength", X("list", S("getDeckCards", deck_param)))


def deck_empty(deck_param):
    return eq(X("arg1", deck_len(deck_param)), P("arg2", 0))


def team_name(team_param):
    return obj_get("teamNames", {"name": "value", "type": team_param["type"], "value": team_param["value"]},
                   P("defaultValue", "Team"))


def score_entry(list_param, key, value_param):
    return S("createDict", P("keys", ["list", key]), X("values", S("createList", list_param, value_param)))


def update_score(entries, skip=None):
    return act("updateScore", computed={"scores": S("createList", *[X("arg%d" % (i + 1), e) for i, e in enumerate(entries)])},
               skip=skip)


def sound(alias, to_var, skip=None, wait=False):
    """wait=True for a sound the next sound could land on top of with nothing blocking in between: the client
    plays one sound at a time, and a new one arriving before the last has started rejects its play() and
    shows the "Sound payload invalid" toast (2026-10-02)."""
    return act("emptyAction", preset={"sounds.waitForSoundEnd": wait, "sounds.list": ["soundboard." + alias]},
               cached_={"playList.0": to_var}, skip=skip)


# ---------------------------------------------------------------- content
RANKS = [("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"),
         ("eight", "8"), ("nine", "9"), ("ten", "10"), ("jack", "J"), ("queen", "Q"), ("king", "K"),
         ("ace", "A")]
SUITS = ["hearts", "diamonds", "clubs", "spades"]


def card_images():
    """One image alias per classic_cards card name -> its face image, so a vote
    can show the current card via cached image: <card name>."""
    imgs = {}
    for word, short in RANKS:
        for suit in SUITS:
            imgs["%s_of_%s" % (word, suit)] = {"url": "%s/%s_%s.png" % (CARD_BASE, suit, short)}
    return imgs


def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    bank, seen = [], set()
    for it in items:
        q = it["question"].strip()
        a = it["answer"]
        if not isinstance(a, int) or isinstance(a, bool) or not 0 <= a <= 100:
            raise SystemExit("answer must be an integer 0-100: %r" % it)
        if q.lower() in seen:
            print("  dup skipped:", q)
            continue
        seen.add(q.lower())
        bank.append({"question": q, "answer": a, "source": it.get("source", "")})
    if len(bank) < 4:
        raise SystemExit("need at least 4 questions")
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
    """Enigma's tutorial createMixVote with title / question / targets / options
    hoisted to strings (the validator strips exactly these before its verbatim
    compare). Colours dropped so visualSettings applies."""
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
    """Emeralds' winner notification. `winner` is the engine-provided winCondition
    key ("Team Red" / "Team Blue" / "Both teams"); the wins / share-the-win
    switch keys off the tie key rather than the max-score count, because every
    player on the winning team shares the top score."""
    v = json.loads(json.dumps(ref))
    preset = v["payload"]["preset"]
    for k in ("backgroundColor", "borderColor", "textColor"):
        preset.pop(k, None)
    preset["duration"] = 10
    header = v["payload"]["computed"]["header"]
    header["params"][0] = C("format", "fmtWinnerLine")
    arg2 = header["params"][2]["value"]
    arg2["params"][0] = X("condition", eq(C("arg1", "winner"), C("arg2", "bothTeamsKey")))
    arg2["params"][1] = C("thenValue", "shareWinWord")
    arg2["params"][2] = C("elseValue", "winsWord")
    return v


# ---------------------------------------------------------------- strings
def opt(icon, color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": color}


def build_strings(bank, assets):
    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Hot Streak!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Hot Streak!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
        # tutorial cards
        "tut1Header": "Hot Streak",
        "tut1Text": "Two teams, two rows of face-down playing cards. Clear your row by calling every card <b>higher</b> or <b>lower</b> than the one before it. Aces are high, suits do not matter, and a card of the <b>same rank</b> counts as a miss.",
        "tut2Header": "The control question",
        "tut2Text": "Every question is a number from 0 to 100 - \"Out of 100 people, how many...\". One team types a number; the other team clicks <b>HIGHER</b> or <b>LOWER</b> on the board. Whoever is right takes control of the cards. Teams take turns answering first.",
        "tut3Header": "Playing your row",
        "tut3Text": "The team in control calls the next card in <b>their own row</b>: Higher or Lower? Right - the card flips and you carry on. Wrong - the cards you turned this turn are swept away and replaced face down, you drop back to your base card, and the other team gets a turn on <b>their</b> row.",
        "tut4Header": "Freeze",
        "tut4Text": "After at least one correct call a <b>FREEZE</b> pile appears - click it and the turn ends: the card you are on becomes your new base card, and the other team does NOT get to play. Then a new question is asked.",
        "tut5Header": "Sudden death",
        "tut5Text": "Each round allows a few questions (4, 4 and 3). The last question of a round is <b>sudden death</b>: no freeze, and any miss hands the round to the other team.",
        "tut6Header": "Winning",
        "tut6Text": "Clearing your row wins the round. The match is <b>best of three rounds</b> - rows of 7, 7 and then 5 cards. Every round won is a point. The <b>first click</b> on HIGHER, LOWER or FREEZE is your team's answer, so agree who clicks!",
        # team names
        "teamNames": {"red": "Team Red", "blue": "Team Blue"},
        "redLabel": "Red",
        "blueLabel": "Blue",
        # game start
        "fmtGameHeader": "Round ($1) of 3",
        "fmtGameText": "First to clear <b>($1) cards</b> wins the round. Match so far: Red ($2) - Blue ($3).<br/>($4) answers the first question.",
        "fmtClipTitle": "Hot Streak round ($1)",
        # control question
        "controlTitle": "Control question",
        "fmtControlQuestion": "($1) - ($2), type a whole number from 0 to 100.",
        "suddenDeathHeader": "Sudden death!",
        "suddenDeathText": "Last question of this round. No freezing - and any miss hands the round to the other team.",
        "fmtHigherLowerQuestion": "($1) says ($2). ($3): is the real answer higher or lower? Click HIGHER or LOWER - the first click counts.",
        "fmtAnswerHeader": "The answer is ($1)",
        "questionLabel": "Question",
        "fmtAnswerCard": "($1): ($2)",
        "noAnswerText": "no answer",
        "fmtAnswerLabelBefore": "($1)'s number",
        "fmtAnswerLabelAfter": "Real answer: ($1)",
        "teamColors": {"red": RED_HEX, "blue": BLUE_HEX},
        "fmtControlRightText": "($1) said ($2). ($3) called <b>($4)</b> - correct! ($3) takes control.",
        "fmtControlWrongText": "($1) said ($2). ($3) called <b>($4)</b> - wrong! ($1) takes control.",
        "fmtControlExactText": "($1) said ($2) - <b>exactly right!</b> ($1) takes control.",
        "fmtControlNoAnswerText": "($1) did not answer in time. ($2) takes control.",
        # card calls
        "fmtCallQuestion": "($1) - card ($2) of ($3) is the ($4). Will the next card be higher or lower? First click counts.($5)",
        "freezeHint": " Or FREEZE to bank your progress and end the turn.",
        "noHint": "",
        # the call piles
        "deckToCall": {HIGHER_DECK: "Higher", LOWER_DECK: "Lower", FREEZE_DECK: "Freeze"},
        "fmtFreezeHeader": "($1) freezes!",
        "fmtFreezeText": "The ($1) is now ($2)'s base card. New question coming up.",
        "fmtClearHeader": "($1) clears the row!",
        # game / match end
        "fmtGameWonHeader": "($1) wins round ($2)!",
        "fmtGameWonText": "Match: Red ($1) - Blue ($2).",
        "fmtMatchWonHeader": "($1) wins the match ($2)-($3)!",
        "matchWonText": "Total rounds won so far are the scores on your cameras.",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another match?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(LIKE, "green"),
            "Reset scores": opt(LIKE, "blue"),
            "I'M SO DONE": opt(DISLIKE, "red"),
        },
        "fmtWinnerLine": "($1) ($2)!",
        "winsWord": "wins",
        "shareWinWord": "share the win",
        "bothTeamsKey": "Both teams",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        "tableImg": "table_light",
        # content
        "questionBank": bank,
    }


# ---------------------------------------------------------------- pieces
def slot(team, i):
    return "%s_%d" % (team, i)


def slot_decks(row_len):
    """Widget decks, row-major: the red row, the blue row, then QUESTION / HIGHER / LOWER / FREEZE / ANSWER
    centred (rows of 7 get a blank at each end)."""
    pad = row_len - 5
    left = SPACER_DECKS[:pad // 2]
    right = SPACER_DECKS[pad // 2:pad]
    return ([slot("red", i) for i in range(row_len)] + [slot("blue", i) for i in range(row_len)]
            + left + [QUESTION_DECK, HIGHER_DECK, LOWER_DECK, FREEZE_DECK, ANSWER_DECK] + right)


def hide():
    return act("removeWidget", preset={"id": "GenericCardWidget"})


def show():
    return act("restoreWidget", preset={"id": "GenericCardWidget"})


def team_duration(players_var, seconds):
    """Full timer while anyone on the acting team is connected, else 1 s."""
    return S("ifElse",
             X("condition", gt(X("arg1", S("listLength", X("list", S("intersect", C("list1", players_var),
                                                                       X("list2", S("allConnectedUsers")))))),
                               P("arg2", 0))),
             P("thenValue", seconds), P("elseValue", 1))


def pick_vote_answer(result_var, fallback_param):
    """A random one of the top answers; the fallback when nobody voted."""
    return S("selectElement",
             X("list", S("append", C("list", result_var), fallback_param)),
             X("index", S("randomNumber",
                          X("max", S("maxValue", X("list", S("createList", P("arg1", 1),
                                                              X("arg2", length(result_var)))))))))


def your_turn(players_var, skip=None):
    """The bell on every camera of the team that has to act now (no pop-up)."""
    return act("animateBox", preset={"animation": "turn"}, cached_={"userIds": players_var}, skip=skip)


def board_click(actors_var, decks, question, duration, result_var, fallback_var, skip=None, reminder=True):
    """The team answers by clicking a pile; the first click ends it (neededVotes 1).
    decks = a literal list or the name of a cached list; fallback_var = the cached deck
    used when nobody clicked. It is also the action's defaultSelect: without one a BOT
    submits -1, and comparing -1 with a deck name crashed the game ("equals arguments
    are not same types", Ankit 2026-10-02). The clicked value is then made text with
    formatString (NOT toString, which rejects anything but a number) and accepted only if
    it is one of the offered piles. reminder=False when the caller plays the reminder itself,
    on its own emptyAction ahead of the turn bell (sound before animation)."""
    preset = {"terminationCondition": "get_needed_votes", "neededVotes": 1, "privatePrompt": False, "pulse": True}
    cached_ = {"actors": actors_var, "defaultSelect": fallback_var}
    if reminder:
        preset.update({"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]})
        cached_["playList.0"] = actors_var
    if isinstance(decks, list):
        preset["decks"] = decks
        decks_param = P("list", decks)
    else:
        cached_["decks"] = decks
        decks_param = C("list", decks)
    raw = result_var + "Raw"
    return act("selectCentralWidgetDeck", preset=preset, cached_=cached_,
               computed={"question": question, "duration": duration}, skip=skip,
               save=svc(
                   ("clickers", S("getObjectKeys", C("obj", "lastActionResult"))),
                   (raw, S("ifElse",
                           X("condition", eq(X("arg1", length("clickers")), P("arg2", 0))),
                           C("thenValue", fallback_var),
                           X("elseValue", S("formatString", P("format", "($1)"),
                                            X("arg1", obj_get("lastActionResult", C("value", "clickers.0"),
                                                              C("defaultValue", fallback_var))))))),
                   (result_var, S("ifElse", X("condition", S("contains", decks_param, C("element", raw))),
                                  C("thenValue", raw), C("elseValue", fallback_var))),
               ))


def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit

    images = {
        "banner": {"url": assets["banner"]},
        "wallpaper": {"url": assets["wallpaper"]},
        "table_light": {"url": assets["table_light"]},
        "cardback_red": {"url": assets["cardback_red"]},
        "cardback_blue": {"url": assets["cardback_blue"]},
        "winner": {"url": WINNER_GIF},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    }
    images.update(card_images())

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 2,
        "maxPlayers": 12,
        "preferredPlayersQnt": [2, 4, 6, 8],
        "time": 15,
        "notChangeLayoutAfterGame": True,
        "teams": {
            "red": {"id": "red", "name": "Team Red", "description": "The Red team - the top row of cards.",
                    "color": RED_HEX, "roles": ["redPlayer"]},
            "blue": {"id": "blue", "name": "Team Blue", "description": "The Blue team - the bottom row of cards.",
                     "color": BLUE_HEX, "roles": ["bluePlayer"]},
            "all": {"id": "all", "name": "All", "description": "Everyone", "color": "#297a4d", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player", "description": "Higher or lower?",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isRequired": False, "isDefaultRole": True},
            {"roleInfo": {"id": "redPlayer", "name": "Red", "description": "You are on Team Red - the top row.",
                          "avatar": STANDARD_AVATAR, "team": "red", "prefix": "a "},
             "isRequired": False},
            {"roleInfo": {"id": "bluePlayer", "name": "Blue", "description": "You are on Team Blue - the bottom row.",
                          "avatar": STANDARD_AVATAR, "team": "blue", "prefix": "a "},
             "isRequired": False},
        ],
        "rolesPreset": {},
        "soundboard": {"default": {
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp3",
            "flip": "https://res.cloudinary.com/liars-club/video/upload/audio/other/swap.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }},
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/hot_streak/winner.json",
                       # rings on a team's cameras whenever the play passes to that team
                       "turn": "https://res.cloudinary.com/liars-club/raw/upload/animations/hot_streak/turn.json"},
        "images": images,
        "strings": {"Default": build_strings(bank, assets)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER, "isCardAnimationsOff": False}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
                     X("elseValue", one_list(C("arg1", "players.0"))))

    team_lists = [
        ("redTeam", S("getPlayersFromTeam", P("teamId", "red"))),
        ("blueTeam", S("getPlayersFromTeam", P("teamId", "blue"))),
    ]
    layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50},
                 cached_={"top": "redTeam", "bottom": "blueTeam"})
    highlights = [
        act("removeAllHighlights"),
        act("highlightPlayers", preset={"color": RED_HEX}, cached_={"listOfPlayers": "redTeam"}),
        act("highlightPlayers", preset={"color": BLUE_HEX}, cached_={"listOfPlayers": "blueTeam"}),
    ]
    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})

    # ------------------------------------------------------------ beforeLoop
    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("playAgain", True),
            ("reset", False),
            ("winnerName", ""),
            ("redScore", 0),
            ("blueScore", 0),
            ("gameNo", 1),
            ("redGames", 0),
            ("blueGames", 0),
            ("rowLens", ROW_LENS),
            ("maxQuestions", MAX_QUESTIONS),
            ("slotDecksByLen", {str(n): slot_decks(n) for n in sorted(set(ROW_LENS))}),
            ("redSlots", [slot("red", i) for i in range(MAX_SLOTS)]),
            ("blueSlots", [slot("blue", i) for i in range(MAX_SLOTS)]),
            ("otherOf", {"red": "blue", "blue": "red"}),
            ("baseIdx", S("createDict", P("keys", ["red", "blue"]), P("values", [0, 0]))),
            ("posIdx", S("createDict", P("keys", ["red", "blue"]), P("values", [0, 0]))),
            ("questionsLeft", S("shuffleList", C("list", "questionBank"))),
            ("askedTeam", "blue"),          # flips to red before the first question
            ("ctrl", "red"),
            ("gameWon", ""),
            ("needQuestion", True),
            ("wrong", False),
            ("correct", False),
            ("cleared", False),
            ("isFreeze", False),
            ("isHigher", False),
            ("isTie", False),
            ("canFreeze", False),
            ("suddenDeath", False),
            ("questionOver", False),
            ("switchCtrl", False),
            ("bellDue", False),           # ring the turn bell at the next call (control is new)
            ("matchOver", False),
            ("hasGuess", False),
            ("exact", False),
            ("calledHigher", False),
            ("callerRight", False),
            ("callerControls", False),
            ("turnsThisQuestion", 1),
            ("questionNo", 0),
            ("hlCall", "Higher"),
            ("hlDeck", HIGHER_DECK),
            ("call", "Higher"),
            ("callDeck", HIGHER_DECK),
            ("callDeckRaw", HIGHER_DECK),
            ("hlDeckRaw", HIGHER_DECK),
            ("hlFallback", HIGHER_DECK),
            ("autoDeck", HIGHER_DECK),
            ("callDecks", [HIGHER_DECK, LOWER_DECK]),
            ("redealCount", 1),
            ("redealFrom", 1),
            ("missTeam", "red"),
            ("missDraw", "red_draw"),
            ("missUsed", "red_used"),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        # random split into Red / Blue (Enigma); Blue takes the odd player
        empty(
            ("shuffledPlayers", S("shuffleList", C("list", "players"))),
            ("halfPlayers", S("integerDivide", C("arg1", "numPlayers"), P("arg2", 2))),
            ("redTeam", S("sublist", C("list", "shuffledPlayers"), P("start", 0), C("end", "halfPlayers"))),
            ("blueTeam", S("sublist", C("list", "shuffledPlayers"), C("start", "halfPlayers"), C("end", "numPlayers"))),
        ),
        act("setRole", preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}),
        act("setRole", preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}),
        empty(*team_lists),
        *highlights,
        layout,
        act("showRole", cached_={"from": "redTeam", "to": "players"}),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}),
        # cards: the shared classic deck, once per team
        act("createDeck", preset={"name": "classic_cards", "set": "without_jokers", "customName": "red_draw"}),
        act("createDeck", preset={"name": "classic_cards", "set": "without_jokers", "customName": "blue_draw"}),
        act("createCustomDeck", preset={"name": "red_used"}),
        act("createCustomDeck", preset={"name": "blue_used"}),
    ]
    for team, back, label in (("red", "cardback_red", "redLabel"), ("blue", "cardback_blue", "blueLabel")):
        for i in range(MAX_SLOTS):
            preset = {"name": slot(team, i), "public": True, "facedown": True, "cardback": back}
            before.append(act("createCustomDeck", preset=preset, cached_={"label": label} if i == 0 else None))
    for d in [HIGHER_DECK, LOWER_DECK, FREEZE_DECK] + SPACER_DECKS:
        before.append(act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                                       "emptyImage": "transparent"}))
    before.append(act("createCustomDeck", preset={"name": FREEZE_STORE}))
    before.append(act("createCustomDeck", preset={"name": QUESTION_DECK, "public": True, "facedown": False,
                                                   "counter": False, "emptyImage": "transparent",
                                                   "enlargeOnHover": True}, cached_={"label": "questionLabel"}))
    before.append(act("createCustomDeck", preset={"name": ANSWER_DECK, "public": True, "facedown": False,
                                                   "counter": False, "emptyImage": "transparent",
                                                   "enlargeOnHover": True}))
    before.append(act("createCustomDeck", preset={"name": QA_DISCARD}))
    before.append(act("createDeck", preset={"name": CALLS_DECK, "set": "calls", "customName": "callCards"}))
    for card, pile in (("higher", HIGHER_DECK), ("lower", LOWER_DECK), ("freeze", FREEZE_STORE)):
        before.append(act("moveCards", preset={"type": "deck", "from": "callCards", "to": pile, "qnt": 1,
                                               "cardNames": [card], "facedown": False}))
    before.append(show_score)

    # ------------------------------------------------------------ gameLoop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 12, "image": "freeze_icon"}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        notif(preset={"duration": 12, "image": "winner"}, cached_={"to": "learners", "header": "tut6Header", "text": "tut6Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])
    images["freeze_icon"] = {"url": assets["freeze"]}

    game_idx = X("index", S("dec", C("arg", "gameNo")))
    game_reset = group("Game reset", [
        empty(
            ("rowLen", S("selectElement", C("list", "rowLens"), game_idx)),
            ("maxQ", S("selectElement", C("list", "maxQuestions"), game_idx)),
            ("lastSlot", S("dec", C("arg", "rowLen"))),
            ("widgetDecks", obj_get("slotDecksByLen", C("value", "rowLen"), C("defaultValue", "redSlots"))),
            ("questionNo", 0),
            ("gameWon", ""),
            ("needQuestion", True),
            ("wrong", False),
            ("suddenDeath", False),
            ("bellDue", False),
            ("baseIdx", S("createDict", P("keys", ["red", "blue"]), P("values", [0, 0]))),
            ("posIdx", S("createDict", P("keys", ["red", "blue"]), P("values", [0, 0]))),
        ),
        # everything back into the draw piles, then shuffle
        act("moveCards", preset={"type": "deck", "from": "red_used", "to": "red_draw"},
            skip=deck_empty(P("deck", "red_used"))),
        act("moveCards", preset={"type": "deck", "from": "blue_used", "to": "blue_draw"},
            skip=deck_empty(P("deck", "blue_used"))),
    ])
    recall_slots = group("Recall slots", [
        empty(("redSlot", S("selectElement", C("list", "redSlots"), C("index", "repeatIndex"))),
              ("blueSlot", S("selectElement", C("list", "blueSlots"), C("index", "repeatIndex")))),
        act("moveCards", preset={"type": "deck", "to": "red_draw"}, cached_={"from": "redSlot"},
            skip=deck_empty(C("deck", "redSlot"))),
        act("moveCards", preset={"type": "deck", "to": "blue_draw"}, cached_={"from": "blueSlot"},
            skip=deck_empty(C("deck", "blueSlot"))),
    ], repeat={"qnt": MAX_SLOTS})
    shuffle_draws = group("Shuffle", [
        act("shuffleDeck", preset={"deck": "red_draw"}),
        act("shuffleDeck", preset={"deck": "blue_draw"}),
    ])
    deal_rows = group("Deal rows", [
        empty(("redSlot", S("selectElement", C("list", "redSlots"), C("index", "repeatIndex"))),
              ("blueSlot", S("selectElement", C("list", "blueSlots"), C("index", "repeatIndex")))),
        act("moveCards", preset={"type": "deck", "from": "red_draw", "qnt": 1, "facedown": True}, cached_={"to": "redSlot"}),
        act("moveCards", preset={"type": "deck", "from": "blue_draw", "qnt": 1, "facedown": True}, cached_={"to": "blueSlot"}),
    ], repeat={"qnt": cached("rowLen")})
    show_board = group("Show board", [
        act("createGenericCardWidget",
            # light table + black text: the widget textColor also colours the click prompt's grey box
            preset={"ratio": "0.71", "cardback": "cardback_red", "textColor": "black"},
            cached_={"decks": "widgetDecks", "backgroundImage": "tableImg"},
            computed={"dimensions": S("createList", P("arg1", 3), C("arg2", "rowLen"))}),
        act("startClip", computed={"title": fmt("fmtClipTitle", C("arg1", "gameNo"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "image": "bannerImg"},
              computed={"header": fmt("fmtGameHeader", C("arg1", "gameNo")),
                        "text": fmt("fmtGameText", C("arg1", "rowLen"), C("arg2", "redGames"), C("arg3", "blueGames"),
                                    X("arg4", team_name(X("x", obj_get("otherOf", C("value", "askedTeam"), P("defaultValue", "red"))))))}),
        act("flipOverTopCard", preset={"deck": "red_0", "delay": 0.8}),
        act("flipOverTopCard", preset={"deck": "blue_0", "delay": 0.8}),
    ])

    # -------------------------------------------------- the game loop body
    need_q = C("arg", "needQuestion")

    control_question = group("Control question", [
        empty(
            ("questionsLeft", S("ifElse",
                                X("condition", eq(X("arg1", length("questionsLeft")), P("arg2", 0))),
                                X("thenValue", S("shuffleList", C("list", "questionBank"))),
                                C("elseValue", "questionsLeft"))),
            ("questionNo", S("inc", C("arg", "questionNo"))),
            ("suddenDeath", S("greaterThanOrEqual", C("arg1", "questionNo"), C("arg2", "maxQ"))),
            ("q", cached("questionsLeft.0")),
            ("qText", S("getObjectField", C("obj", "q"), P("field", "question"))),
            ("qAnswer", S("getObjectField", C("obj", "q"), P("field", "answer"))),
            ("questionsLeft", S("sublist", C("list", "questionsLeft"), P("start", 1),
                                X("end", length("questionsLeft")))),
            ("askedTeam", obj_get("otherOf", C("value", "askedTeam"), P("defaultValue", "red"))),
            ("callerTeam", obj_get("otherOf", C("value", "askedTeam"), P("defaultValue", "blue"))),
            ("askedName", team_name(C("value", "askedTeam"))),
            ("callerName", team_name(C("value", "callerTeam"))),
            ("askedPlayers", S("getPlayersFromTeam", C("teamId", "askedTeam"))),
            ("callerPlayers", S("getPlayersFromTeam", C("teamId", "callerTeam"))),
            ("askedTeamList", one_list(C("arg1", "askedTeam"))),
            ("hlFallback", S("randomElement", P("list", [HIGHER_DECK, LOWER_DECK]))),
        ),
        act("moveCards", preset={"type": "deck", "from": [QUESTION_DECK, ANSWER_DECK], "to": QA_DISCARD},
            skip=AND(X("a", deck_empty(P("deck", QUESTION_DECK))), X("b", deck_empty(P("deck", ANSWER_DECK))))),
        act("createCard", preset={"deck": QUESTION_DECK, "name": "question", "background": "#FFF8EE", "textColor": "black",
                                  "fontHeightPercentage": 7, "facedown": False, "enlargeOnHover": True},
            cached_={"cardText": "qText"}),
        act("setDeckLabel", preset={"deck": ANSWER_DECK}, computed={"label": fmt("fmtAnswerLabelBefore", C("arg1", "askedName"))}),
        notif(preset={"duration": 4}, cached_={"to": "players", "header": "suddenDeathHeader", "text": "suddenDeathText"},
              skip=NOT(C("arg", "suddenDeath"))),
        # every turn bell: the reminder goes first on its own emptyAction (no wait), then the animation
        sound("reminder", "askedPlayers"),
        your_turn("askedPlayers"),
        # the board hides while the number is typed (Ankit tried it visible, 2026-10-02, and prefers hidden)
        hide(),
        act("createInput",
            # public: the other team sees the question and the number typed
            preset={"type": "number", "defaultValue": 0, "scope": "team",   # Ankit: 0, not -1
                    "private": False, "terminationCondition": "get_all_values"},
            cached_={"actors": "askedTeamList", "title": "controlTitle"},
            computed={"question": fmt("fmtControlQuestion", C("arg1", "qText"), C("arg2", "askedName")),
                      "duration": team_duration("askedPlayers", INPUT_SECONDS)},
            save=svc(
                ("rawGuess", obj_get("lastActionResult", C("value", "askedTeam"), P("defaultValue", -1))),
                ("hasGuess", S("greaterThanOrEqual", C("arg1", "rawGuess"), P("arg2", 0))),
                ("guess", S("minValue", X("list", S("createList", P("arg1", 100),
                                                     X("arg2", S("maxValue", X("list", S("createList", P("arg1", 0), C("arg2", "rawGuess"))))))))),
            )),
        show(),
        act("createCard", preset={"deck": ANSWER_DECK, "name": "answer", "textColor": "white",
                                  "fontHeightPercentage": 13, "facedown": False, "enlargeOnHover": True},
            computed={"background": obj_get("teamColors", C("value", "askedTeam"), P("defaultValue", RED_HEX)),
                      "cardText": fmt("fmtAnswerCard", C("arg1", "askedName"),
                                      X("arg2", S("ifElse", C("condition", "hasGuess"), C("thenValue", "guess"),
                                                  C("elseValue", "noAnswerText"))))}),
        sound("reminder", "callerPlayers", skip=NOT(C("arg", "hasGuess"))),
        your_turn("callerPlayers", skip=NOT(C("arg", "hasGuess"))),
        board_click("callerPlayers", [HIGHER_DECK, LOWER_DECK],
                    fmt("fmtHigherLowerQuestion", C("arg1", "askedName"), C("arg2", "guess"), C("arg3", "callerName")),
                    team_duration("callerPlayers", HL_SECONDS), "hlDeck",
                    "hlFallback", skip=NOT(C("arg", "hasGuess")), reminder=False),
        act("highlightDecks", preset={"color": CURRENT_GOLD}, computed={"decks": one_list(C("arg1", "hlDeck"))},
            skip=NOT(C("arg", "hasGuess"))),
        empty(
            ("hlCall", obj_get("deckToCall", C("value", "hlDeck"), P("defaultValue", "Higher"))),
            ("calledHigher", eq(C("arg1", "hlDeck"), P("arg2", HIGHER_DECK))),
            ("exact", eq(C("arg1", "qAnswer"), C("arg2", "guess"))),
            ("callerRight", AND(C("a", "hasGuess"),
                                X("b", S("ifElse", C("condition", "calledHigher"),
                                         X("thenValue", gt(C("arg1", "qAnswer"), C("arg2", "guess"))),
                                         X("elseValue", lt(C("arg1", "qAnswer"), C("arg2", "guess"))))))),
            ("callerControls", OR(C("a", "callerRight"), X("b", NOT(C("arg", "hasGuess"))))),
            ("ctrl", S("ifElse", C("condition", "callerControls"), C("thenValue", "callerTeam"), C("elseValue", "askedTeam"))),
            ("ctrlName", team_name(C("value", "ctrl"))),
            ("ctrlPlayers", S("getPlayersFromTeam", C("teamId", "ctrl"))),
            ("otherPlayers", S("listsSubtract", C("list1", "players"), C("list2", "ctrlPlayers"))),
            ("needQuestion", False),
            ("turnsThisQuestion", 1),
        ),
        sound("success", "ctrlPlayers"),
        sound("failure", "otherPlayers", skip=eq(X("arg1", length("otherPlayers")), P("arg2", 0))),
        notif(preset={"duration": 6},
              cached_={"to": "players"},
              computed={
                  "header": fmt("fmtAnswerHeader", C("arg1", "qAnswer")),
                  "text": S("ifElse", C("condition", "hasGuess"),
                            X("thenValue", S("ifElse", C("condition", "exact"),
                                             X("thenValue", fmt("fmtControlExactText", C("arg1", "askedName"), C("arg2", "guess"))),
                                             X("elseValue", S("ifElse", C("condition", "callerRight"),
                                                              X("thenValue", fmt("fmtControlRightText", C("arg1", "askedName"), C("arg2", "guess"),
                                                                                 C("arg3", "callerName"), C("arg4", "hlCall"))),
                                                              X("elseValue", fmt("fmtControlWrongText", C("arg1", "askedName"), C("arg2", "guess"),
                                                                                 C("arg3", "callerName"), C("arg4", "hlCall"))))))),
                            X("elseValue", fmt("fmtControlNoAnswerText", C("arg1", "askedName"), C("arg2", "callerName")))),
              }),
        act("setDeckLabel", preset={"deck": ANSWER_DECK}, computed={"label": fmt("fmtAnswerLabelAfter", C("arg1", "qAnswer"))}),
        act("removeHighlightDecks", preset={"decks": [HIGHER_DECK, LOWER_DECK]}),
        # the team in control gets the bell at its first call, right after the call reminder
        empty(("bellDue", True)),
    ], skipCondition=[NOT(need_q)])

    call_setup = group("Call setup", [
        empty(
            ("wrong", False),
            ("cleared", False),
            ("isFreeze", False),
            ("ctrlName", team_name(C("value", "ctrl"))),
            ("ctrlPlayers", S("getPlayersFromTeam", C("teamId", "ctrl"))),
            ("curBase", obj_get("baseIdx", C("value", "ctrl"), P("defaultValue", 0))),
            ("curPos", obj_get("posIdx", C("value", "ctrl"), P("defaultValue", 0))),
            ("nextPos", S("inc", C("arg", "curPos"))),
            ("curSlot", ident("($1)_($2)", C("arg1", "ctrl"), C("arg2", "curPos"))),
            ("nextSlot", ident("($1)_($2)", C("arg1", "ctrl"), C("arg2", "nextPos"))),
            ("curCard", S("selectElement", X("list", S("getDeckCards", C("deck", "curSlot"))), P("index", 0))),
            ("curWeight", S("getObjectField", C("obj", "curCard"), P("field", "weight"))),
            ("curLabel", S("getObjectField", C("obj", "curCard"), P("field", "label"))),
            ("curName", S("getObjectField", C("obj", "curCard"), P("field", "name"))),
            ("curShown", S("inc", C("arg", "curPos"))),
            ("canFreeze", AND(X("a", gt(C("arg1", "curPos"), C("arg2", "curBase"))),
                              X("b", NOT(C("arg", "suddenDeath"))))),
            ("callDecks", S("ifElse", C("condition", "canFreeze"), P("thenValue", [HIGHER_DECK, LOWER_DECK, FREEZE_DECK]),
                            P("elseValue", [HIGHER_DECK, LOWER_DECK]))),
            ("callHint", S("ifElse", C("condition", "canFreeze"), C("thenValue", "freezeHint"), C("elseValue", "noHint"))),
            ("autoDeck", S("ifElse", C("condition", "canFreeze"), P("thenValue", FREEZE_DECK),
                           X("elseValue", S("ifElse",
                                            X("condition", S("lessThanOrEqual", C("arg1", "curWeight"), P("arg2", AUTO_CALL_THRESHOLD))),
                                            P("thenValue", HIGHER_DECK), P("elseValue", LOWER_DECK))))),
        ),
    ])

    call_vote = group("Call", [
        # FREEZE is on the board only while it can be used
        act("moveCards", preset={"type": "deck", "from": FREEZE_STORE, "to": FREEZE_DECK},
            skip=NOT(C("arg", "canFreeze"))),
        act("highlightDecks", preset={"color": CURRENT_GOLD}, computed={"decks": one_list(C("arg1", "curSlot"))}),
        # reminder first (no wait), then the bell when control is new, then the click
        sound("reminder", "ctrlPlayers"),
        your_turn("ctrlPlayers", skip=NOT(C("arg", "bellDue"))),
        empty(("bellDue", False)),
        board_click("ctrlPlayers", "callDecks",
                    fmt("fmtCallQuestion", C("arg1", "ctrlName"), C("arg2", "curShown"), C("arg3", "rowLen"),
                        C("arg4", "curLabel"), C("arg5", "callHint")),
                    team_duration("ctrlPlayers", CALL_SECONDS), "callDeck", "autoDeck", reminder=False),
        act("highlightDecks", preset={"color": CURRENT_GOLD}, computed={"decks": one_list(C("arg1", "callDeck"))}),
        empty(
            ("call", obj_get("deckToCall", C("value", "callDeck"), P("defaultValue", "Higher"))),
            ("isFreeze", eq(C("arg1", "callDeck"), P("arg2", FREEZE_DECK))),
            ("isHigher", eq(C("arg1", "callDeck"), P("arg2", HIGHER_DECK))),
        ),
        act("removeHighlightDecks", preset={"decks": [FREEZE_DECK]}, skip=NOT(C("arg", "isFreeze"))),
        act("moveCards", preset={"type": "deck", "from": FREEZE_DECK, "to": FREEZE_STORE},
            skip=deck_empty(P("deck", FREEZE_DECK))),
    ])

    freeze = group("Freeze", [
        empty(
            ("baseIdx", obj_set("baseIdx", C("fieldName", "ctrl"), C("value", "curPos"))),
            ("needQuestion", True),
        ),
        notif(preset={"duration": 4, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.flip"]},
              cached_={"to": "players", "playList.0": "players", "image": "curName"},
              computed={"header": fmt("fmtFreezeHeader", C("arg1", "ctrlName")),
                        "text": fmt("fmtFreezeText", C("arg1", "curLabel"), C("arg2", "ctrlName"))}),
    ], skipCondition=[NOT(C("arg", "isFreeze"))])

    flip = group("Flip", [
        act("flipOverTopCard", preset={"delay": 1.5}, cached_={"deck": "nextSlot"}),
        empty(
            ("nextCard", S("selectElement", X("list", S("getDeckCards", C("deck", "nextSlot"))), P("index", 0))),
            ("nextWeight", S("getObjectField", C("obj", "nextCard"), P("field", "weight"))),
            ("nextLabel", S("getObjectField", C("obj", "nextCard"), P("field", "label"))),
            ("nextName", S("getObjectField", C("obj", "nextCard"), P("field", "name"))),
            ("isTie", eq(C("arg1", "nextWeight"), C("arg2", "curWeight"))),
            ("correct", S("ifElse", C("condition", "isHigher"),
                          X("thenValue", gt(C("arg1", "nextWeight"), C("arg2", "curWeight"))),
                          X("elseValue", lt(C("arg1", "nextWeight"), C("arg2", "curWeight"))))),
            ("wrong", NOT(C("arg", "correct"))),
        ),
    ], skipCondition=[cached("isFreeze")])

    correct_call = group("Correct call", [
        empty(
            ("posIdx", obj_set("posIdx", C("fieldName", "ctrl"), C("value", "nextPos"))),
            ("cleared", eq(C("arg1", "nextPos"), C("arg2", "lastSlot"))),
            ("gameWon", S("ifElse", C("condition", "cleared"), C("thenValue", "ctrl"), C("elseValue", "gameWon"))),
        ),
        # waits: the next call's reminder (or the game-over clap) follows with nothing blocking in between
        sound("success", "players", wait=True),
    ], skipCondition=[cached("isFreeze"), NOT(C("arg", "correct"))])

    wrong_call = group("Wrong call", [
        empty(
            ("redealCount", S("subtract", C("arg1", "nextPos"), C("arg2", "curBase"))),
            ("redealFrom", S("inc", C("arg", "curBase"))),
            ("missTeam", cached("ctrl")),
            ("missDraw", ident("($1)_draw", C("arg1", "ctrl"))),
            ("missUsed", ident("($1)_used", C("arg1", "ctrl"))),
            ("posIdx", obj_set("posIdx", C("fieldName", "ctrl"), C("value", "curBase"))),
            ("questionOver", AND(X("a", NOT(C("arg", "suddenDeath"))),
                                 X("b", S("greaterThanOrEqual", C("arg1", "turnsThisQuestion"), P("arg2", 2))))),
        ),
        # no "a miss!" pop-up: the sound says it. Waits for the same reason as the success sound
        sound("failure", "players", wait=True),
    ], skipCondition=[cached("isFreeze"), cached("correct")])

    refill = group("Refill draw pile", [
        act("moveCards", preset={"type": "deck"}, cached_={"from": "missUsed", "to": "missDraw"}),
        act("shuffleDeck", cached_={"deck": "missDraw"}),
    ], skipCondition=[NOT(C("arg", "wrong")),
                      S("greaterThanOrEqual", X("arg1", deck_len(C("deck", "missDraw"))), C("arg2", "redealCount"))])

    redeal = group("Re-deal the run", [
        empty(("redealSlot", ident("($1)_($2)", C("arg1", "missTeam"),
                                    X("arg2", S("add", C("arg1", "redealFrom"), C("arg2", "repeatIndex")))))),
        act("moveCards", preset={"type": "deck"}, cached_={"from": "redealSlot", "to": "missUsed"}),
        act("moveCards", preset={"type": "deck", "qnt": 1, "facedown": True}, cached_={"from": "missDraw", "to": "redealSlot"}),
    ], skipCondition=[NOT(C("arg", "wrong"))],
        repeat={"qnt": S("maxValue", X("list", S("createList", P("arg1", 1), C("arg2", "redealCount"))))})

    advance = group("Advance", [
        # the called card and the clicked pile go dark before the next call
        act("removeHighlightDecks", computed={"decks": S("createList", C("arg1", "curSlot"), C("arg2", "callDeck"))}),
        empty(
            ("gameWon", S("ifElse",
                          X("condition", AND(C("a", "wrong"), C("b", "suddenDeath"))),
                          X("thenValue", obj_get("otherOf", C("value", "ctrl"), P("defaultValue", "red"))),
                          C("elseValue", "gameWon"))),
            ("switchCtrl", AND(C("a", "wrong"), X("b", NOT(C("arg", "suddenDeath"))),
                               X("c", eq(C("arg1", "turnsThisQuestion"), P("arg2", 1))))),
            ("needQuestion", S("ifElse", X("condition", AND(C("a", "wrong"), C("b", "questionOver"))),
                               P("thenValue", True), C("elseValue", "needQuestion"))),
            ("ctrl", S("ifElse", C("condition", "switchCtrl"),
                       X("thenValue", obj_get("otherOf", C("value", "ctrl"), P("defaultValue", "red"))),
                       C("elseValue", "ctrl"))),
            ("turnsThisQuestion", S("ifElse", C("condition", "switchCtrl"), P("thenValue", 2), C("elseValue", "turnsThisQuestion"))),
            ("ctrlName", team_name(C("value", "ctrl"))),
            ("isActionLoop", eq(C("arg1", "gameWon"), P("arg2", ""))),
        ),
        # control switched: the new team gets the bell at its next call, right after the call reminder
        empty(("ctrlPlayers", S("getPlayersFromTeam", C("teamId", "ctrl"))), ("bellDue", True),
              skip=NOT(C("arg", "switchCtrl"))),
    ])

    game_loop_body = [control_question, call_setup, call_vote, freeze, flip, correct_call, wrong_call, refill, redeal, advance]

    red_won = eq(C("arg1", "gameWon"), P("arg2", "red"))
    game_over = group("Game over", [
        empty(
            ("winPlayers", S("getPlayersFromTeam", C("teamId", "gameWon"))),
            ("winName", team_name(C("value", "gameWon"))),
            ("redWonGame", red_won),
            ("redGames", S("add", C("arg1", "redGames"), X("arg2", S("ifElse", C("condition", "redWonGame"), P("thenValue", 1), P("elseValue", 0))))),
            ("blueGames", S("add", C("arg1", "blueGames"), X("arg2", S("ifElse", C("condition", "redWonGame"), P("thenValue", 0), P("elseValue", 1))))),
            ("redScore", S("add", C("arg1", "redScore"), X("arg2", S("ifElse", C("condition", "redWonGame"), P("thenValue", 1), P("elseValue", 0))))),
            ("blueScore", S("add", C("arg1", "blueScore"), X("arg2", S("ifElse", C("condition", "redWonGame"), P("thenValue", 0), P("elseValue", 1))))),
            ("matchOver", OR(X("a", S("greaterThanOrEqual", C("arg1", "redGames"), P("arg2", GAMES_TO_WIN))),
                             X("b", S("greaterThanOrEqual", C("arg1", "blueGames"), P("arg2", GAMES_TO_WIN))))),
            ("wonGameNo", cached("gameNo")),
            ("gameNo", S("inc", C("arg", "gameNo"))),
        ),
        update_score([score_entry(C("arg1", "winPlayers"), "delta", P("arg2", 1))],
                     skip=eq(X("arg1", length("winPlayers")), P("arg2", 0))),
        # the clap rides on its own non-blocking emptyAction right before the animation (the documented
        # round-winner pattern): a sound payload on this animateBox raised "sound payload invalid" (Ankit 2026-10-02)
        sound("clap", "players", skip=[eq(X("arg1", length("winPlayers")), P("arg2", 0))]),
        act("animateBox", preset={"animation": "winner"}, cached_={"userIds": "winPlayers"},
            skip=[eq(X("arg1", length("winPlayers")), P("arg2", 0))]),
        notif(preset={"duration": 6},
              cached_={"to": "players", "image": "bannerImg"},
              computed={"header": S("ifElse", C("condition", "cleared"),
                                    X("thenValue", fmt("fmtClearHeader", C("arg1", "winName"))),
                                    X("elseValue", fmt("fmtGameWonHeader", C("arg1", "winName"), C("arg2", "wonGameNo")))),
                        "text": fmt("fmtGameWonText", C("arg1", "redGames"), C("arg2", "blueGames"))}),
        act("endClip"),
    ])

    match_over = group("Match over", [
        empty(
            ("matchWinner", S("ifElse", X("condition", S("greaterThanOrEqual", C("arg1", "redGames"), P("arg2", GAMES_TO_WIN))),
                              P("thenValue", "red"), P("elseValue", "blue"))),
            ("matchWinnerName", team_name(C("value", "matchWinner"))),
            ("matchWinnerGames", S("maxValue", X("list", S("createList", C("arg1", "redGames"), C("arg2", "blueGames"))))),
            ("matchLoserGames", S("minValue", X("list", S("createList", C("arg1", "redGames"), C("arg2", "blueGames"))))),
        ),
        notif(preset={"duration": 6, "image": "winner"},
              cached_={"to": "players", "text": "matchWonText"},
              computed={"header": fmt("fmtMatchWonHeader", C("arg1", "matchWinnerName"),
                                      C("arg2", "matchWinnerGames"), C("arg3", "matchLoserGames"))}),
        empty(("gameNo", 1), ("redGames", 0), ("blueGames", 0)),
    ], skipCondition=[NOT(C("arg", "matchOver"))])

    end_game = group("End game?", [
        hide(),
        play_again_vote(play_again_ref),
        show(),
        empty(("winnerName", S("ifElse", C("condition", "playAgain"), P("thenValue", ""),
                               X("elseValue", S("ifElse", X("condition", gt(C("arg1", "redScore"), C("arg2", "blueScore"))),
                                                P("thenValue", "red"),
                                                X("elseValue", S("ifElse", X("condition", gt(C("arg1", "blueScore"), C("arg2", "redScore"))),
                                                                 P("thenValue", "blue"), P("elseValue", "tie")))))))),
    ], skipCondition=[NOT(C("arg", "matchOver"))])

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        empty(("redScore", 0), ("blueScore", 0), ("reset", False)),
    ], skipCondition=[NOT(C("arg", "reset"))])

    end_round = group("End round", [empty(("matchOver", False))], checkWinCondition=True)

    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, game_reset, recall_slots, shuffle_draws, deal_rows, show_board, game_loop_body,
            game_over, match_over, end_game, reset_scores, end_round, change_players]

    # ------------------------------------------------------------ transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    live_team = lambda team: S("intersect", X("list1", S("getPlayersFromTeam", P("teamId", team))), X("list2", S("allPlayers")))
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")),
              ("alreadySeated", OR(X("a", S("contains", X("list", S("getPlayersFromTeam", P("teamId", "red"))), C("element", "waitingSpectator"))),
                                   X("b", S("contains", X("list", S("getPlayersFromTeam", P("teamId", "blue"))), C("element", "waitingSpectator"))))),
              ("fewerRed", S("lessThanOrEqual", X("arg1", S("listLength", X("list", live_team("red")))),
                             X("arg2", S("listLength", X("list", live_team("blue")))))),
              ("newRole", S("ifElse", C("condition", "fewerRed"), P("thenValue", "redPlayer"), P("elseValue", "bluePlayer"))),
              ("newScore", S("ifElse", C("condition", "fewerRed"), C("thenValue", "redScore"), C("elseValue", "blueScore"))),
              *roster),
        act("setRole", cached_={"roleId": "newRole", "playerId": "newPlayer"}, skip=cached("alreadySeated")),
        empty(("redTeam", live_team("red")), ("blueTeam", live_team("blue"))),
        update_score([score_entry(X("arg1", one_list(C("arg1", "newPlayer"))), "score", C("arg2", "newScore"))]),
        show_score,
        *highlights,
        layout,
    ]
    player_to_spec = [
        empty(*roster, ("redTeam", live_team("red")), ("blueTeam", live_team("blue"))),
        *highlights,
        layout,
    ]

    game = {
        "gameInitOptions": gio,
        "visualSettings": visual,
        "turnPlayerToSpectatorActions": player_to_spec,
        "turnSpectatorToPlayerActions": spec_to_player,
        "beforeLoopActions": before,
        "gameLoop": loop,
        "winCondition": {
            "Team Red": eq(C("arg1", "winnerName"), P("arg2", "red")),
            "Team Blue": eq(C("arg1", "winnerName"), P("arg2", "blue")),
            "Both teams": eq(C("arg1", "winnerName"), P("arg2", "tie")),
        },
        "winnersInfo": {"userIds": {"selector": "getPlayersWithMaxScore", "params": []}},
        "postGameActions": [post_game_notification(post_ref), {"key": "endClip"}],
    }
    return game


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", default=CONTENT, help="content bank JSON")
    args = ap.parse_args()
    if not os.path.exists(args.bank):
        raise SystemExit("no bank at %s" % args.bank)
    bank = load_bank(args.bank)
    print("bank: %s (%d questions)" % (os.path.relpath(args.bank, ROOT), len(bank)))
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/hot_streak/gen_hot_streak_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}
    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions: scripts/review_patterns.py (American spelling for every game)
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    # every sound on its own emptyAction (Ankit 2026-10-02: "sound payload invalid" kept recurring)
    game = review_apply(game, {"sounds_on_empty": True})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
