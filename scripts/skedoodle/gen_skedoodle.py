"""Skedoodle: skribbl-style draw-and-guess, built on the dev blueprint "Drawing chat".

Source: dev.ludio.gg setup ecfa904d-2c02-45a4-9702-69fbd89dd232 (snapshot saved next to
this file as blueprint_drawing_chat_dev_ecfa904d.json, fetched 2026-12-02). The guess chat
itself (openGuessChat / createGuessChat, the scoring/hint/bot dicts, the word lists) is
kept exactly as the blueprint wires it. Changes (Ankit, 2026-12-02):

  * 3-20 players (blueprint: 2-12).
  * No fixed number of rounds. A "round" = everyone draws once. After each round the
    host gets the standard play-again vote (Keep scores / Reset scores / I'M SO DONE).
    Who has drawn is tracked as a set (drawnThisRound), not gameLoopIndex % N, so
    mid-round joins and leaves work: a joiner draws later in the same round.
  * No tutorial (Quick Rules replace them, 2026-11-26): the vote, the 3 voice groups,
    the voices and the learners/tutorial cache are gone.
  * Spectators can join (start at the current lowest score) and players can leave.
  * Categories instead of theme variants (2026-12-02): one strings variant. At the start
    the host ticks any of the CATEGORIES below (createVote target_poll, answersQuantity =
    all of them, allowFewerAnswers), their server word lists are merged (concat + unique)
    and words are drawn at random from the merged pool. Nothing ticked = General.
    Halloween is gone.
  * All copy hoisted into strings.
  * Welcome notification, visualSettings, cameras re-sorted by score after each turn,
    winner header that says "share the win" on a tie, winnersInfo.

Word lists: the blueprint's server-side lists (getWordList "guess-chat-*"). Each
category's list name is a strings key (wl_<slug>), so pointing a category at our own
list (admin /api/word-list) is a one-word change. Bots can only DRAW words that are also
in guess-chat-doodles; a pool with none of those means bot drawers skip their turn (they
still guess).

Outputs: game_jsons/skedoodle.json, game_jsons/skedoodle_describe.json
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BLUEPRINT = os.path.join(HERE, "blueprint_drawing_chat_dev_ecfa904d.json")
OUT = os.path.join(REPO, "game_jsons", "skedoodle.json")
OUT_DESCRIBE = os.path.join(REPO, "game_jsons", "skedoodle_describe.json")

sys.path.insert(0, HERE)
from category_icons import CATEGORY_STYLE, options as category_options

bp_setup = json.load(open(BLUEPRINT))
bp = bp_setup["raw"]


# ── tiny builders (same idiom as scripts/palette/gen_palette.py) ───────────
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, var):
    return {"name": name, "type": "cached", "value": var}


def X(name, sel):
    return {"name": name, "type": "computed", "value": sel}


def S(selector, *params):
    return {"selector": selector, "params": list(params)}


def var(name, value):
    return {"name": name, "value": value}


def act(key, preset=None, cached_=None, computed=None, svc=None, skip=None):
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
    if svc:
        a["saveValueInCache"] = svc
    return a


def group(name, actions, skip=None, parallel=None, check_win=False, flags=False):
    g = {"name": name}
    if flags:
        g["turnPlayersToSpectators"] = True
        g["turnSpectatorsToPlayers"] = True
    if skip is not None:
        g["skipCondition"] = skip
    if parallel is not None:
        g["parallel"] = parallel
    if check_win:
        g["checkWinCondition"] = True
    g["actions"] = actions
    return g


def NOT(param):
    return S("logicalNOT", param)


def one_list(param):
    return S("createList", param)


def score_entry(keys, values):
    """updateScore.scores = [ {keys[0]: values[0], keys[1]: values[1]} ]"""
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def host_name():
    return X("arg1", S("getPlayerNameById", C("id", "host.0")))


# ── strings ────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


# (label the host sees, strings key holding the list name, server word list)
CATEGORIES = [
    ("General", "wl_general", "guess-chat-en"),
    ("Animals", "wl_animals", "guess-chat-animals"),
    ("Food", "wl_food", "guess-chat-food"),
    ("Sports", "wl_sports", "guess-chat-sports"),
    ("Music", "wl_music", "guess-chat-music"),
    ("Places", "wl_places", "guess-chat-places"),
    ("Movies", "wl_movies", "guess-chat-movies"),
    ("TV Shows", "wl_tv_shows", "guess-chat-tv-shows"),
    ("Actors", "wl_actors", "guess-chat-actors"),
    ("Disney", "wl_disney", "guess-chat-disney"),
    ("Harry Potter", "wl_harry_potter", "guess-chat-harry-potter"),
]

COMMON = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "categoryTargets": [label for label, _, _ in CATEGORIES],
    **{key: wl for _, key, wl in CATEGORIES},
    "categoryOptions": category_options(),   # color + icon per category (category_icons.py)
    "categoryTitle": "CATEGORIES",
    "categoryFmt": "($1), which categories should the words come from? Pick as many as you like.",
    "categoriesChosenFmt": "Categories: ($1)",
    "keyboard": "en",
    "welcomeHeader": "Welcome to Skedoodle!",
    "welcomeText": "<b>($1)</b> is hosting. New to this game? Open <b>Quick Rules</b> any time to see how to play.",
    "choosingFmt": "Round ($1) · ($2) is choosing a word…",
    "drawingFmt": "Round ($1) · ($2) is drawing!",
    "pickWordTitle": "Your word",
    "pickWordQuestion": "Choose a word to draw",
    "drawQuestion": "Draw your word!",
    "guessQuestion": "Guess this",
    "playAgainTitle": "PLAY AGAIN?",
    "playAgainFmt": "($1), everyone has drawn! Would you like to keep playing?",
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
STRINGS = {"Default": COMMON}   # one variant: categories are chosen in-game now
assert set(CATEGORY_STYLE) == set(COMMON["categoryTargets"]), "every category needs a color + icon"

# ── gameInitOptions ────────────────────────────────────────────────────────
# 1680x1200 banner made by make_banner.py from a CC0 StockSnap photo ("colorful pencils",
# https://stocksnap.io/photo/colorful-pencils-Z8EF7IZ8OR) + the title in Marker Felt.
BANNER = "https://res.cloudinary.com/liars-club/image/upload/images/skedoodle/banner.png"
gio = copy.deepcopy(bp["gameInitOptions"])
gio["minPlayers"] = 3
gio["maxPlayers"] = 20
# The blueprint has neither flag, so without these the engine never runs the two
# transition blocks below (players could not join mid-game or step out to spectate).
gio["allowSpectatorBecomePlayer"] = True
gio["allowPlayerBecomeSpectator"] = True
gio["strings"] = STRINGS
# 1600x900 wallpaper made by make_wallpaper.py from a CC0 StockSnap photo ("chalkboard chalk",
# https://stocksnap.io/photo/chalkboard-chalk-FQCCUDQ3N0): calm, details only at the edges.
WALLPAPER = "https://res.cloudinary.com/liars-club/image/upload/images/skedoodle/wallpaper.png"
gio["images"] = {"banner": {"url": BANNER}, "wallpaper": {"url": WALLPAPER}}
gio.pop("voices", None)   # tutorial-only voice lines
gio["configVariables"] = [c for c in gio["configVariables"] if c["name"] != "rounds"]

visual_settings = {"backgroundColor": "#1B1530", "textColor": "#FFFFFF", "borderColor": "#B05CFF"}

# ── beforeLoopActions ──────────────────────────────────────────────────────
bp_init = bp["beforeLoopActions"][0]["saveValueInCache"]
KEEP_INIT = {"players", "numPlayers", "host", "wordOptionsCount", "drawerLeftTimeout", "hint", "scoring",
             "closeGuess", "bots", "doodleWords"}
init_svc = [copy.deepcopy(e) for e in bp_init if e["name"] in KEEP_INIT]
dropped = [e["name"] for e in bp_init if e["name"] not in KEEP_INIT]
# totalTurns: rounds-based end, replaced by the play-again vote.
# wordDeck/wordPool: one variant's list, replaced by the merged category pool below.
assert set(dropped) == {"totalTurns", "wordDeck", "wordPool"}, dropped
init_svc += [
    var("playAgain", True),
    var("reset", False),
    var("currentMinScore", 0),
    var("drawnThisRound", []),
    var("roundNum", 1),
]

welcome = act("createNotification", preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("welcomeText", host_name())})

LAYOUT = copy.deepcopy(bp["beforeLoopActions"][2])   # HIGHLIGHT VERTICAL maxPercent 60
assert LAYOUT["key"] == "changeLayout"
SHOW_SCORE = copy.deepcopy(bp["beforeLoopActions"][3])
assert SHOW_SCORE["key"] == "showScore"
open_chat = copy.deepcopy(bp["beforeLoopActions"][4])
assert open_chat["key"] == "openGuessChat"

# Category pick: host-only, untimed, any number of the categories (the trivia nights'
# multi-select pattern: target_poll + answersQuantity + allowFewerAnswers; voteResult
# is the list of every ticked option).
pick_categories = {
    "key": "createVote",
    "payload": {
        "preset": {"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": False,
                   "allowFewerAnswers": True, "allowRevoting": True, "vertical": True},
        "cached": {"actors": "host", "title": "categoryTitle", "targets": "categoryTargets",
                   "pollVoteTargetsOptions": "categoryOptions"},
        "computed": {"question": fmt("categoryFmt", host_name()),
                     "answersQuantity": S("listLength", C("list", "categoryTargets"))},
    },
    "saveValueInCache": [
        var("chosenCategories", S("getCachedValue", P("name", "lastActionResult.voteResult"))),
        # nothing ticked -> General
        var("chosenCategories", S("ifElse",
                                  X("condition", S("equals", X("arg1", S("listLength", C("list", "chosenCategories"))),
                                                   P("arg2", 0))),
                                  X("thenValue", one_list(C("arg1", "categoryTargets.0"))),
                                  C("elseValue", "chosenCategories"))),
    ],
}


def category_words(i, key):
    """The category's word list if the host ticked it, else []."""
    return X(f"arg{i + 1}", S("ifElse",
                              X("condition", S("contains", C("list", "chosenCategories"),
                                               C("element", f"categoryTargets.{i}"))),
                              X("thenValue", S("getWordList", C("name", key))),
                              P("elseValue", [])))


merge_words = act("emptyAction", svc=[
    var("wordDeck", S("unique", X("list", S("concat", *[category_words(i, key)
                                                       for i, (_, key, _) in enumerate(CATEGORIES)])))),
    var("wordPool", S("getCachedValue", P("name", "wordDeck"))),
])

announce_categories = act("createNotification", preset={"isAnnounceOnly": True}, cached_={"to": "players"},
                          computed={"text": fmt("categoriesChosenFmt",
                                                X("arg1", S("listToString", C("list", "chosenCategories"))))})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    welcome,
    copy.deepcopy(LAYOUT),   # vertical before the host's category vote (Ankit, 2026-12-02)
    pick_categories,
    merge_words,
    announce_categories,
    copy.deepcopy(SHOW_SCORE),
    open_chat,
]

# ── gameLoop ───────────────────────────────────────────────────────────────
groups = {g["name"]: g for g in bp["gameLoop"]}

# Turn: the drawer is the first player (seat order) who hasn't drawn this round.
turn = copy.deepcopy(groups["Turn"])
turn_svc = turn["actions"][0]["saveValueInCache"]
assert turn_svc[0]["name"] == "drawer"
remaining = S("listsSubtract", C("list1", "players"), C("list2", "drawnThisRound"))
turn_svc[0:1] = [
    # A round can empty out between the vote check and here (everyone left to draw has
    # left the call). Start a fresh round instead of picking nobody.
    var("drawnThisRound", S("ifElse",
                            X("condition", S("equals", X("arg1", S("listLength", X("list", remaining))), P("arg2", 0))),
                            P("thenValue", []), C("elseValue", "drawnThisRound"))),
    var("drawer", S("selectElement",
                    X("list", S("listsSubtract", C("list1", "players"), C("list2", "drawnThisRound"))),
                    P("index", 0))),
    var("drawnThisRound", S("append", C("list", "drawnThisRound"), C("element", "drawer"))),
]

# Pick word: "Round N · X is …", no "of M" since rounds are open-ended.
pick = copy.deepcopy(groups["Pick word"])
for a in pick["actions"]:
    if a["key"] == "createNotification":
        text = json.dumps(a)
        key = "choosingFmt" if "choosing" in text else "drawingFmt"
        a["payload"]["computed"]["text"] = fmt(key, C("arg1", "roundNum"),
                                               X("arg2", S("getPlayerNameById", C("id", "drawer"))))
    elif a["key"] == "createVote":
        pre = a["payload"]["preset"]
        pre.pop("title"), pre.pop("question")
        a["payload"]["cached"].update({"title": "pickWordTitle", "question": "pickWordQuestion"})

draw = copy.deepcopy(groups["Draw"])
dp = draw["actions"][0]["payload"]
dp["preset"].pop("question")
draw["actions"][0]["payload"] = {"preset": dp["preset"], "cached": {"question": "drawQuestion"},
                                 "computed": dp["computed"]}

guess = copy.deepcopy(groups["Guess"])
guess["actions"][0]["payload"]["preset"].pop("question")
guess["actions"][0]["payload"]["cached"]["question"] = "guessQuestion"

skip_turn = copy.deepcopy(groups["Pick word"]["skipCondition"])
scores = group("Scores", [
    act("orderByScore", preset={"order": "desc"}),
    copy.deepcopy(LAYOUT),
    act("emptyAction", svc=[var("currentMinScore", S("getMinCurrentScore"))]),
], skip=skip_turn)

# Play again: only once everyone in the call has drawn this round.
still_to_draw = S("greaterThan", X("arg1", S("listLength", X("list", remaining))), P("arg2", 0))
play_again = group("Play again?", [
    {
        "key": "createVote",
        "payload": {
            "preset": {"type": "target_poll", "terminationCondition": "get_majority", "showResultInRealTime": True,
                       "showResultDuration": 1, "showResultDelay": 0, "duration": 120, "allowRevoting": True},
            "cached": {"actors": "host", "title": "playAgainTitle", "targets": "resetScoresKeepScoresTargets",
                       "pollVoteTargetsOptions": "keepScoresResetScoresOptions"},
            "computed": {"question": fmt("playAgainFmt", host_name())},
        },
        # verbatim from emeralds.json (the validator compares it), like Palette
        "saveValueInCache": [
            var("playAgain", NOT(X("arg", S("isTargetGotMajority", C("voteResult", "lastActionResult"),
                                            P("target", "I'M SO DONE"))))),
            var("reset", S("isTargetGotMajority", C("voteResult", "lastActionResult"), P("target", "Reset scores"))),
        ],
    },
    act("emptyAction", svc=[var("drawnThisRound", []), var("roundNum", S("inc", C("arg", "roundNum")))]),
], skip=still_to_draw)

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
    copy.deepcopy(SHOW_SCORE),
    act("emptyAction", svc=[var("reset", False), var("currentMinScore", 0)]),   # sticky-reset guard
], skip=NOT(C("arg", "reset")))

end_round = group("End turn", [act("emptyAction")], check_win=True)
change_players = group("Change players", [], flags=True)

game_loop = [turn, pick, draw, guess, scores, play_again, reset_scores, end_round, change_players]

# ── spectator transitions ──────────────────────────────────────────────────
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", S("getCachedValue", P("name", "waitingSpectator"))),
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
    act("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    copy.deepcopy(SHOW_SCORE),
    copy.deepcopy(LAYOUT),
]
player_to_spectator = [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", S("listLength", C("list", "players"))),
    ]),
    copy.deepcopy(LAYOUT),
]

# ── end of game ────────────────────────────────────────────────────────────
bp_post = bp["postGameActions"]
final = copy.deepcopy(bp_post[1])
assert final["key"] == "createNotification"
final["payload"]["computed"]["header"] = fmt(
    "winnerHeaderFmt", C("arg1", "winner"),
    X("arg2", S("ifElse",
                X("condition", S("equals", X("arg1", S("listLength", X("list", S("getPlayersWithMaxScore")))),
                                 P("arg2", 1))),
                C("thenValue", "winsWord"), C("elseValue", "shareWinWord"))))
post_game = [copy.deepcopy(bp_post[0]), final]

game = {
    "gameInitOptions": gio,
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

# strings keys must never be written at runtime
written = set()


def collect(node):
    if isinstance(node, dict):
        for e in node.get("saveValueInCache", []) or []:
            if isinstance(e, dict):
                written.add(e.get("name"))
        for v in node.values():
            collect(v)
    elif isinstance(node, list):
        for v in node:
            collect(v)


collect(game)
clash = written & set(COMMON)
assert not clash, f"strings keys overwritten at runtime: {clash}"
assert "tutorial" not in json.dumps(game).lower().replace("quick rules", "")

sys.path.insert(0, os.path.dirname(HERE))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS), "variants x", len(COMMON) + 1, "keys")

# ── Describe ───────────────────────────────────────────────────────────────
labels = [label for label, _, _ in CATEGORIES]
describe = {
    "name": "Skedoodle",
    "demo": False,
    "parallel": True,
    "url": "../setups/ludio-v1-engine-setup/dist/app.output.js",
    "banner": BANNER,
    "description": {
        "summary": "Take turns drawing a secret word while everyone races to guess it in the chat. Faster guesses score more!",
        "description_title": "Skedoodle Overview",
        "# Players": "3-20",
        "players": "3-20",
        "Duration": "2 mins/player",
    },
    "rules": [
        {"name": "Basic Rules", "icon": "icon.png", "content": [
            {"title": "Overview", "text": "Players take turns drawing. On your turn, you secretly pick one of 3 words and draw it while everyone else races to guess it in the chat. A round ends once everyone has drawn, and then the host decides whether to keep playing."},
            {"title": "Guessing", "text": "Type your guess in the chat. Everyone sees wrong guesses, but a correct one stays hidden: the others only see that you got it, and you can't type again until the next turn. If your guess is just one letter off, only you will see that you're close."},
            {"title": "Drawing", "text": "Draw pictures only, no letters or numbers. If you don't pick a word in time, one is picked for you. The turn ends when time runs out (90 seconds by default) or as soon as everyone has guessed."},
            {"title": "Hints", "text": "Every 30 seconds one more letter of the word is revealed to the guessers, up to 2 letters per word."},
        ]},
        {"name": "Win Conditions", "icon": "icon.png", "content": [
            {"title": "Scoring", "text": "Guess within the first 10 seconds to score 300 points. After that the reward drops steadily to 25 points by the end of the turn. You also get 25 bonus points for every player who guesses after you. The drawer earns a quarter of all the points the guessers score."},
            {"title": "Winning", "text": "After every round the host can keep the scores, reset them, or end the game. When the game ends, the player with the most points wins; tied players share the win."},
        ]},
        {"name": "Mechanics", "icon": "icon.png", "content": [
            {"title": "Categories", "text": "At the start, the host picks which categories the words come from, as many as they like: " + ", ".join(labels[:-1]) + " and " + labels[-1] + ". The chosen lists are mixed together and every word option is drawn from them at random. If the host picks nothing, General is used."},
            {"title": "Joining late", "text": "Spectators can join between turns. They start with the lowest current score and draw before the round ends."},
            {"title": "Bots", "text": "Bots guess in the chat and draw simple doodles on their turn. Bots can only draw simple objects and animals, so with only pop-culture categories picked (like Actors or Movies), bots skip their drawing turn."},
            {"title": "Settings", "text": "The host can change the drawing and word choice time, how often letters are revealed, and an optional penalty for wrong guesses."},
        ]},
    ],
    "tags": ["drawing game", "creativity", "icebreaker", "new"],   # "new" from its prod launch, 2026-12-02
    # Quick Rules carousel: scripts/quick_rules/skedoodle_quick_rules.py (--upload writes these ids)
    "quickRules": [f"https://res.cloudinary.com/liars-club/image/upload/images/quick_rules/skedoodle/skedoodle_{n}.gif"
                   for n in range(1, 6)],
}
json.dump(describe, open(OUT_DESCRIBE, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT_DESCRIBE)
