#!/usr/bin/env python3
"""Generate Letterbox AND Betterbox (retheme of Wordle) - one generator, two games (Ankit 2026-10-05: the
spectator logic differs, so the modes are separate games now):
  game_jsons/letterbox.json  - collaborative: everyone is one team (1-12 players)
  game_jsons/betterbox.json  - competitive: Red vs Blue alternating on one grid (2-12 players)
Typists: a team without one (game start, the typist left, teams reshuffled) is asked "ME!" before the next
guess. Betterbox: a joiner goes to the smaller team; "Reset scores, shuffle teams" re-deals random teams
(Interference's labels).

Revamp after Ankit's play-test (2026-10-05). The host picks a mode at the start:
  * COLLABORATIVE - everyone is one team cracking the secret five-letter word, Wordle style.
  * COMPETITIVE   - Red vs Blue on ONE shared grid, alternating guesses (Red, Blue, Red, ...);
    whoever solves it scores.
Each team has one TYPIST, a volunteer picked before the first word ("ME!" vote, first click wins);
teammates talk it over and the typist submits. Nothing is given away: no first letter, no free letter.

The grid is 6x5 (six guesses). After every guess the row is coloured green / yellow / grey (exact
Wordle duplicate-letter rule, colour_entries()). (The hand-card keyboard - and, briefly, playing
the guess as letter cards - were tried and dropped, Ankit 2026-10-05: clunky. No cards; the image row came back
2026-10-21 for the createKeyboard, see below.)

Second play-test (2026-10-05): 1+ players (one player = collaborative); teams are always random; the host
picks TIMED (each team gets 3 minutes per word for all its turns, Picky Eaters / Phantom Ink style: the input
runs on the team's remaining clock, getRemainingTimer reads what is left; a team that runs out loses the word)
or UNTIMED; a typing animation on the typist's camera every turn; a new celebration + sound on a solve; no
image row (the board needs the height - hands can be closed).

Third play-test (2026-10-05): the guess is typed again, but checkIfValid makes the input accept only a real word;
untimed = a copy of the input with NO duration (timed and untimed are two copies, one skipped); Letterbox's copy
never mentions teams; Letterbox and Betterbox have their own banners.

Round 5 (2026-10-05): before the host's play-again vote the board stays up until the host clicks the top-left
tile (time to look at the words). Betterbox: a team of 2+ talks in its own breakout room during its turn
(Interference's room preset; the room id is lastActionId, Hungarian Mafia's destroy pattern).

Round 6 (2026-10-05): no timed/untimed vote. Letterbox is always untimed (no reminder on the input) and the host's
play-again vote comes after EVERY word. Betterbox is always timed: 30 s per turn; no guess = the turn passes,
no row used (no team clocks, no "out of time" loss). Bot typists get the board as text in aiBotContext.goal:
the green pattern and every earlier guess with its colours.

Round 7 (2026-10-05): no createCard per tile (slow). Every coloured tile already exists in the letterbox_cards
deck (g_/y_/x_<letter>, 20 copies each - the old keyboard deck, same images as the board), loaded once as the
hidden `tilePool`; a guess MOVES the right tile into each cell, and a new word moves the rows back to the pool.

Betterbox board (Ankit 2026-10-05): 4 rows x 10 columns - Red's guesses fill the left five columns, Blue's the right
five, each team on its own next row (a dark red | dark blue background). Eight guesses per word, four per team;
60 s a turn; a team whose four rows are full is skipped. changeLayout percent 65.
Betterbox scoring + timeouts (player feedback, 2026-10-26): each NEW green (a position nobody had green yet this
word) is 1 point to the guessing team, and solving is a flat +5 on any guess. A timeout fills the team's row with
five untested X tiles (k_x, 40 copies in the deck) and uses that guess, so stalling no longer saves a row.

Keyboard (Ankit 2026-10-21): the guess is typed on a createKeyboard beside the board, coloured like Wordle's keyboard -
a letter's best result this word (green > yellow > grey; never-guessed letters black), in the variant's tile
colours (keyGreen / keyYellow strings). Viewers watch it read-only: Letterbox everyone but the typist, Betterbox the
typist's own team. minLetters = maxLetters = 5. A transparent image row of 170 makes room for it.

Solving on row r scores 7 - r (6 .. 1). Six rows without a solve (or 12 turns, counting blanks and
timeouts) and the word is dead. A round is WORDS_PER_ROUND words, then the host's Reset / Keep /
I'M SO DONE vote.

Structure (flat gameLoop - ONE ITERATION = ONE GUESS):
    Tutorial -> Check / Pick typists -> Create board (once) -> New round -> New word -> Guess
    -> Colour row | Invalid guess -> Solved -> Out of time -> Word dead
    -> Next turn -> Word end -> End round? (host vote) -> Reset / Keep -> Round end -> Change players

Content: new_games_2026/content/letterbox.json (600 five-letter words) loaded
into strings.Default.wordBank (never written); a shuffled working `pool` is
consumed without repeats and refilled from the bank when it runs dry.

Tiles: cards of the letterbox_cards deck moved from the hidden tilePool (names g_a / y_a /
x_a; images by gen_letterbox_assets.py) - nothing is created during play.

  python3 scripts/letterbox/gen_letterbox.py           # write game_jsons/letterbox.json

Standard kit (tutorial mixVote, play-again vote) is copied from
new_games_2026/templates/{enigma,emeralds}.json in the hoisted-strings form the
validator accepts (same as One Word / Ballpark / Expired).
"""
import json
import os
import string

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "letterbox.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUTS = {"collab": os.path.join(ROOT, "game_jsons", "letterbox.json"),
        "comp": os.path.join(ROOT, "game_jsons", "betterbox.json")}
# Betterbox's end-of-round vote: keeping the scores keeps the teams, resetting shuffles them (Interference)
COMP_TARGETS = ["Reset scores, shuffle teams", "Keep scores, keep teams", "I'M SO DONE"]
ASSETS_JSON = os.path.join(HERE, "letterbox_assets.json")

# ---------------------------------------------------------------- tunables
WORD_LEN = 5
ROWS = 6                 # six guesses per word, shared by both teams in competitive (grid rows 1..6)
MAX_TURNS = 12           # blanks / timeouts use a turn but no row: the word dies after this many turns
MAX_POINTS = 7           # solve on row r scores MAX_POINTS - r (6 .. 1)
WORDS_PER_ROUND = {"collab": 1, "comp": 2}    # then the host's play-again vote (Letterbox: after every word)
TURN_SECONDS = 60        # Betterbox: each turn's guess (Ankit 2026-10-05: 30 -> 60)
# Betterbox's board: 4 rows x 10 columns, Red's half on the left, Blue's on the right (Ankit 2026-10-05)
COMP_ROWS = 4            # guesses per team per word
GAP_DECK = "gap_%d"      # Betterbox: the blank column between the halves, one deck per row
# Betterbox's board colours (betterbox_board.jpg: Red's half #5C1619, Blue's #122D51). Each half's tiles and empty
# cells have their transparent corners filled with that colour (b_rgb), so they merge into the board (2026-11-12).
TEAM_BG = {"r": "5C1619", "b": "122D51"}
# the middle column: a square from the centre of the board image itself, so it is half red, half blue, with the
# board's own dark divider line running down it. The divider is 8 px wide at x 997-1004 of the 2000 px board; a
# 170 px square scaled to 400 makes it ~17 px, which at the column's on-screen size matches the board's line
# (measured from Ankit's 2026-11-12 screenshot: ~9 retina px each).
GAP_IMAGE = ("https://res.cloudinary.com/liars-club/image/upload/c_crop,x_915,y_315,w_170,h_170/w_400,h_400/f_png/"
             "images/zee_games/letterbox/betterbox_board.jpg")
# Betterbox tile names: r_ / b_ + the tile (deck sets keys_teams / Halloween_teams, gen_letterbox_cards.py)
COMP_TILE_STRINGS = {"Default": {"cardSet": "keys_teams", "fmtTileName": "($3)_($1)_($2)"},
                     "Halloween": {"cardSet": "Halloween_teams", "fmtTileName": "($3)_hw_($1)_($2)"}}


def team_bg(url, team):
    return url.replace("/upload/", "/upload/b_rgb:%s/" % TEAM_BG[team], 1)
COMP_GUESSES = 2 * COMP_ROWS
COMP_MAX_TURNS = 16      # timeouts use a turn but no row
COMP_LAYOUT_PERCENT = 65
# Betterbox scoring (player feedback, 2026-10-26): every NEW green - a position nobody had green yet this word - is
# 1 point for the team that found it, and solving is a flat bonus on top, whichever guess it comes on.
COMP_SOLVE_BONUS = 5
TIMEOUT_TILE = "k_x"     # no guess in time: the team's row is filled with untested X tiles and the guess is used up
TEAM_HEX = "#538D4E"     # collaborative: everyone's border
IMAGE_ROW_HEIGHT = 170   # room for the keyboard (a little taller than an increaseHandHeight hand)
# keyboard key colours: green / yellow / grey = the board tiles' (gen_letterbox_assets.py GREEN / YELLOW / GREY);
# letters not guessed yet are black (Ankit 2026-10-22: the old Wordle greys read backwards - ruled-out keys looked black)
KEY_GREEN = "#538D4E"
KEY_YELLOW = "#B59F3B"
KEY_GREY = "#565758"
KEY_UNUSED = "#000000"

RED_HEX = "#D83232"
BLUE_HEX = "#4EC1D0"
BG = "#121214"
TEXT = "white"
BORDER = "#538D4E"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
ALPHABET = list(string.ascii_lowercase)
POS = list(range(WORD_LEN))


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


def _p(p, name):
    """Accept a param (from P/C/X) or a bare selector; return a param named `name`."""
    if "selector" in p:
        if p["selector"] == "getCachedValue" and p["params"][0]["type"] == "preset":
            return C(name, p["params"][0]["value"])      # prefer type:cached over the wrapper
        return X(name, p)
    return dict(p, name=name)


def NOT(p):
    return S("logicalNOT", _p(p, "arg"))


def AND(*ps):
    return S("logicalAND", *[_p(p, "arg%d" % (i + 1)) for i, p in enumerate(ps)])


def OR(*ps):
    return S("logicalOR", *[_p(p, "arg%d" % (i + 1)) for i, p in enumerate(ps)])


def EQ(a, b):
    return S("equals", _p(a, "arg1"), _p(b, "arg2"))


def IF(cond, then, else_):
    return S("ifElse", _p(cond, "condition"), _p(then, "thenValue"), _p(else_, "elseValue"))


def one_list(p):
    return S("createList", _p(p, "arg1"))


def length(var):
    return S("listLength", C("list", var))


def fmt(key, *args):
    return S("formatString", C("format", key), *[dict(a, name="arg%d" % (i + 1)) for i, a in enumerate(args)])


def name_of(p):
    return S("getPlayerNameById", dict(p, name="id"))


def concat_all(*parts):
    """Pairwise-nested concat (the engine's concat is documented with list1/list2)."""
    acc = parts[0]
    for part in parts[1:]:
        acc = X("", S("concat", _p(acc, "list1"), _p(part, "list2")))
    return acc["value"]


def svc(*entries):
    return [{"name": n, "value": v} for n, v in entries]


def act(key, skip=None, preset=None, cached_=None, computed=None, svc_=None, extra=None):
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
    if svc_:
        a["saveValueInCache"] = svc(*svc_)
    if extra:
        a.update(extra)
    return a


def empty(*entries, **kw):
    return act("emptyAction", skip=kw.get("skip"), preset=kw.get("preset"), cached_=kw.get("cached_"),
               computed=kw.get("computed"), svc_=list(entries) if entries else None)


def notif(preset=None, cached_=None, computed=None, skip=None):
    return act("createNotification", skip=skip, preset=preset, cached_=cached_, computed=computed)


def group(name, actions, **kw):
    g = {"name": name}
    for k in ("turnPlayersToSpectators", "turnSpectatorsToPlayers", "skipCondition",
              "repeat", "parallel", "checkWinCondition"):
        if k in kw:
            g[k] = kw[k]
    g["actions"] = actions
    return g


def score_entry(list_ref, key, value_param):
    return S("createDict", P("keys", ["list", key]), X("values", S("createList", list_ref, value_param)))


def update_score(entries, skip=None):
    a = {"key": "updateScore"}
    if skip is not None:
        a["skipCondition"] = skip
    a["payload"] = {"computed": {"scores": S("createList", *[
        X("arg%d" % (i + 1), e) for i, e in enumerate(entries)])}}
    return a


def connected_duration(actor_var, secs):
    """Timed single-actor actions give a disconnected actor 1 s (Emeralds pattern)."""
    return IF(S("contains", X("list", S("allConnectedUsers")), C("element", actor_var)),
              P("", secs), P("", 1))


def cell(row, col):
    return "cell_%d_%d" % (row, col)


def cell_in_row(row_var, col):
    """Deck name of column `col` in the cached row number."""
    return S("formatString", P("format", "cell_($1)_%d" % col), C("arg1", row_var))


# ---------------------------------------------------------------- content
def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    words, seen = [], set()
    for it in items:
        w = (it["word"] if isinstance(it, dict) else it).strip().lower()
        if len(w) != WORD_LEN or not w.isalpha() or not w.isascii():
            print("  skipped (not %d ascii letters):" % WORD_LEN, w)
            continue
        if w in seen:
            print("  dup skipped:", w)
            continue
        seen.add(w)
        words.append(w)
    print("  %d words" % len(words))
    if len(words) < 20:
        raise SystemExit("bank too small")
    return words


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
    return mix, play_again


def tutorial_vote(mix):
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


# ---------------------------------------------------------------- strings
def build_strings(bank, tile_base, mode="collab"):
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
        "welcomeHeader": "Welcome to Letterbox!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Letterbox!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # mode
        "modeTitle": "How do you want to play?",
        "fmtModeQuestion": "($1), pick the mode: everyone together on one word, or Red vs Blue taking turns.",
        "modeTargets": ["Collaborative", "Competitive"],
        "modeOptions": {"Collaborative": opt(like, "green"), "Competitive": opt(like, "red")},
        # tutorial cards
        "tut1Header": "Letterbox",
        "tut1Text": "Crack a secret <b>five-letter word</b> in <b>six guesses</b>. Play <b>together</b> as one team, or <b>Red vs Blue</b> taking turns on the same grid - whoever solves it scores.",
        "tut2Header": "Reading the tiles",
        "tut2Text": "After every guess the row lights up: <b>green</b> = right letter, right place. <b>Yellow</b> = that letter is in the word, but somewhere else. <b>Grey</b> = not in the word.",
        "tut4Header": "The typist",
        "tut4Text": "Each team has one <b>typist</b>, a volunteer. Talk it over out loud, then the typist types the guess - it has to be a real five-letter word. Each turn has <b>60 seconds</b>: no guess in time and the turn passes to the other team (no row is used).",
        "tut5Header": "Scoring",
        "tut5Text": "Solve it on row 1 for <b>6 points</b>, row 2 for 5... row 6 for 1. After every two words the host decides whether to play on.",
        # team setup
        "redName": "Red",
        "blueName": "Blue",
        "teamName": "your team",
        "redColor": RED_HEX,
        "blueColor": BLUE_HEX,
        "teamColor": TEAM_HEX,
        "teamsHeader": "Teams are set!",
        "fmtTeamsText": "<b>Red</b>: ($1)<br/><b>Blue</b>: ($2)<br/>Red starts the first word.",
        # typists (Lucky Letters' clicker vote)
        "typistTitle": "Your team's typist",
        "fmtWhoTypist": "Who wants to type for ($1)? Everyone talks it over; the typist submits the guesses.",
        "meTargets": ["ME!"],
        "meOptions": {"ME!": opt(like, "green")},
        "fmtTypistLine": "($1) types for ($2).",
        # round / word flow
        "fmtRoundClip": "Letterbox - round ($1)",
        "fmtRoundHeader": "Round ($1)",
        "fmtRoundText": "($1) words this round. Six guesses each - make them count!",
        "fmtAdvanceQuestion": "($1), take a look at the words - click the top-left tile when everyone is ready to move on.",
        "redRoomIndicator": "🔴",
        "blueRoomIndicator": "🔵",
        # guess
        "guessTitle": "Your guess",
        "fmtGuessQuestion": "Guess ($1) of 6 for ($2) - type a real five-letter word.",
        # bot typists read the board as text (Ankit 2026-10-05)
        "botGuessSummary": "Letterbox is Wordle: guess a hidden five-letter English word in six tries. After each guess every letter is colored: green = right letter in the right spot, yellow = in the word but in a different spot, gray = not in the word.",
        "fmtBotGuessGoal": "Letters known in place: ($1) (_ = unknown). Earlier guesses: ($2). Type ONE common five-letter English word that fits every clue: keep each green letter in its spot, use every yellow letter in a different spot from where it was yellow, and do not use gray letters (unless that letter is also green or yellow elsewhere). Do not repeat an earlier guess. Output only the word.",
        "noGuessesYet": "none yet - open with a word of five different common letters",
        "colourWords": {"g": "green", "y": "yellow", "x": "gray"},
        "fmtInvalidHeader": "\"($1)\" is not five letters",
        "fmtNoGuessHeader": "No guess from ($1)",
        "invalidText": "The turn passes to the other team.",
        # dead / solved
        "fmtDeadHeader": "Nobody got ($1)!",
        "deadText": "Out of guesses. On to the next word.",
        "fmtSolveHeader": "($1) got it: ($2)!",
        "fmtSolveText": "<b>($1)</b> solved it on row ($2) for <b>($3) points</b>.<br/>Red ($4) - Blue ($5).",
        "fmtTeamSolveText": "Solved on row ($1) for <b>($2) points</b>. Team total: ($3).",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another round?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(like, "green"),
            "Reset scores": opt(like, "blue"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        "redWinsHeader": "Team Red wins!",
        "blueWinsHeader": "Team Blue wins!",
        "tieHeader": "It's a tie!",
        "teamDoneHeader": "Great teamwork!",
        "fmtFinalText": "Final score: Red ($1) - Blue ($2).",
        "fmtTeamFinalText": "You solved ($1) of ($2) words for ($3) points.",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        "fmtTileUrl": tile_base + "/($1).png",
        # keyboard colours (createKeyboard backgroundColorMapping keys)
        "keyGreen": KEY_GREEN,
        "keyYellow": KEY_YELLOW,
        "keyGrey": KEY_GREY,
        "keyUnused": KEY_UNUSED,
        # content
        "wordBank": bank,
    } | (COLLAB_STRINGS if mode == "collab" else comp_strings(opt, like, dislike))


# Letterbox has no teams (Ankit 2026-10-05): none of its copy says "team". Prompts that pass a team name ($2 / $1)
# simply don't use it here.
COLLAB_STRINGS = {
    "tut1Text": "Crack a secret <b>five-letter word</b> in <b>six guesses</b> - all together, Wordle style.",
    "tut4Text": "One player is the <b>typist</b>, a volunteer. Talk it over out loud, then the typist types the guess - it has to be a real five-letter word. There is no clock: take your time.",
    "tut5Text": "Solve it on row 1 for <b>6 points</b>, row 2 for 5... row 6 for 1. After every word the host decides whether to play on.",
    "fmtRoundHeader": "Word ($1)",
    "fmtRoundText": "Six guesses - make them count!",
    "invalidText": "Try again.",
    "fmtGuessQuestion": "Guess ($1) of 6 - type a real five-letter word.",
    "typistTitle": "The typist",
    "fmtWhoTypist": "Who wants to be the typist? Everyone talks it over; the typist types the guesses.",
    "fmtTypistLine": "($1) is the typist.",
    "fmtTeamSolveText": "Solved on row ($1) for <b>($2) points</b>. Total: ($3).",
    "teamDoneHeader": "Well played!",
    "teamName": "",
}


# The tile deck set + tile-name template, per variant (Halloween: Letterbox 2026-10-19, Betterbox 2026-10-21)
LETTERBOX_TILE_STRINGS = {"cardSet": "keys", "fmtTileName": "($1)_($2)"}
HW_PURPLE = "#7C4DBD"    # right letter, right place (gen_letterbox_assets.py PURPLE)
HW_ORANGE = "#D66E16"    # in the word elsewhere (gen_letterbox_assets.py ORANGE)


def halloween_strings(default):
    """"Halloween" (Letterbox 2026-10-19, Betterbox 2026-10-21): purple = right letter right place, orange = in the
    word elsewhere (replacing green / yellow) - the tiles (hw_ deck set "Halloween"), the keyboard, the everyone-border
    colour (Letterbox only; Betterbox keeps Red / Blue), the tutorial and the bots' rules."""
    v = dict(default, **LETTERBOX_TILE_STRINGS)
    v.update({
        "cardSet": "Halloween",
        "fmtTileName": "hw_($1)_($2)",
        "teamColor": HW_PURPLE,
        "keyGreen": HW_PURPLE,
        "keyYellow": HW_ORANGE,
        "tut2Text": "After every guess the row lights up: <b>purple</b> = right letter, right place. <b>Orange</b> = that letter is in the word, but somewhere else. <b>Gray</b> = not in the word.",
        "colourWords": {"g": "purple", "y": "orange", "x": "gray"},
        "bannerImg": "hw_banner",          # Ankit's banner in purple / orange, with a moon and bats
        "wallpaperImg": "hw_wallpaper",
    })
    for key in ("botGuessSummary", "fmtBotGuessGoal"):
        v[key] = default[key].replace("green", "purple").replace("yellow", "orange")
    assert "green" not in json.dumps(v["tut2Text"] + v["botGuessSummary"] + v["fmtBotGuessGoal"]).lower()
    assert set(v) == set(default) | set(LETTERBOX_TILE_STRINGS)
    return v


def comp_strings(opt, like, dislike):
    return {
        "welcomeHeader": "Welcome to Betterbox!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Betterbox!",
        "tut1Header": "Betterbox",
        "fmtRoundClip": "Betterbox - round ($1)",
        "tut1Text": "<b>Red vs Blue</b> crack a secret <b>five-letter word</b> on one board, taking turns - Red's guesses fill the <b>left half</b>, Blue's the <b>right half</b>. Four guesses each; whoever solves it scores.",
        "tut4Text": "Each team has one <b>typist</b>, a volunteer. Talk it over out loud, then the typist types the guess - it has to be a real five-letter word. Each turn has <b>60 seconds</b>: no guess in time and your row fills with <b>XXXXX</b> - that guess is gone.",
        "tut5Text": "Every <b>new green</b> letter is <b>1 point</b> for your team - a green already found earlier in the word scores nothing. Solving the word is a <b>5-point bonus</b>, on any guess. After every two words the host decides whether to play on.",
        "fmtGuessQuestion": "Guess ($1) of 4 for ($2) - type a real five-letter word nobody has guessed yet.",
        "fmtRoundText": "($1) words this round. Four guesses per team - make them count!",
        "fmtSolveText": "<b>($1)</b> solved it for a <b>($2)-point bonus</b>.<br/>Red ($3) - Blue ($4).",
        "invalidText": "That guess is used up: the row fills with XXXXX and the turn passes to the other team.",
        "resetScoresKeepScoresTargets": COMP_TARGETS,
        "keepScoresResetScoresOptions": {
            COMP_TARGETS[1]: opt(like, "green"),
            COMP_TARGETS[0]: opt(like, "blue"),
            COMP_TARGETS[2]: opt(dislike, "red"),
        },
    }


# ---------------------------------------------------------------- pieces
def draw_word_entries():
    """Take the next word from the shuffled pool; refill from the bank when dry."""
    return [
        ("pool", IF(EQ(X("", length("pool")), P("", 0)),
                    X("", S("shuffleList", C("list", "wordBank"))),
                    C("", "pool"))),
        ("secret", S("selectElement", C("list", "pool"), P("index", 0))),
        ("pool", S("sublist", C("list", "pool"), P("start", 1), X("end", length("pool")))),
        ("secretUpper", S("toUpperCase", C("text", "secret"))),
        *[("s%d" % i, S("substring", C("text", "secret"), P("start", i), P("end", i + 1))) for i in POS],
        ("secretChars", S("createList", *[C("arg%d" % (i + 1), "s%d" % i) for i in POS])),
    ]


def tile_card(deck_sel, tile_param):
    """Move the tile named in tile_param (g_a / y_a / x_a) from the hidden pool into the cell deck - no
    createCard (Ankit 2026-10-05: creating cards was slowing every guess down)."""
    return act("moveCards", preset={"type": "deck", "from": "tilePool", "qnt": 1, "facedown": False},
               computed={"to": deck_sel, "cardNames": one_list(tile_param)})


def clear_guess_rows(is_comp=False):
    """moveCards every filled guess row back to the tile pool. Letterbox: rows 1..rowsFilled. Betterbox: the left
    half up to redRows, the right half up to blueRows."""
    if is_comp:
        moves = [act("moveCards", skip=S("lessThan", C("arg1", "redRows" if c < WORD_LEN else "blueRows"), P("arg2", r)),
                     preset={"type": "deck", "from": cell(r, c), "to": "tilePool", "facedown": True})
                 for r in range(1, COMP_ROWS + 1) for c in range(2 * WORD_LEN)]
        return moves + [empty(("rowsFilled", 0), ("attempt", 0), ("turnsTaken", 0), ("redRows", 0), ("blueRows", 0))]
    return [act("moveCards", skip=S("lessThan", C("arg1", "rowsFilled"), P("arg2", r)),
                preset={"type": "deck", "from": cell(r, c), "to": "tilePool", "facedown": True})
            for r in range(1, ROWS + 1) for c in POS] + [empty(("rowsFilled", 0), ("attempt", 0), ("turnsTaken", 0))]


def colour_entries(is_comp=False):
    """Exact Wordle colouring with duplicate letters:
    greens first; the secret's remaining letters (multiset, trueSubtract) are then
    consumed left to right by yellows, so a second copy of a letter is grey when
    the secret has only one."""
    e = []
    for i in POS:
        e.append(("green%d" % i, EQ(C("", "g%d" % i), C("", "s%d" % i))))
    green_lists = [X("", IF(C("", "green%d" % i), X("", one_list(C("", "g%d" % i))), P("", []))) for i in POS]
    e.append(("greenChars", concat_all(*green_lists)))
    e.append(("left0", S("trueSubtract", C("list1", "secretChars"), C("list2", "greenChars"))))
    for i in POS:
        e.append(("y%d" % i, AND(NOT(C("arg", "green%d" % i)),
                                 S("contains", C("list", "left%d" % i), C("element", "g%d" % i)))))
        if i < WORD_LEN - 1:
            e.append(("left%d" % (i + 1), IF(C("", "y%d" % i),
                                             X("", S("trueSubtract", C("list1", "left%d" % i),
                                                     X("list2", one_list(C("", "g%d" % i))))),
                                             C("", "left%d" % i))))
    for i in POS:
        e.append(("c%d" % i, IF(C("", "green%d" % i), P("", "g"), X("", IF(C("", "y%d" % i), P("", "y"), P("", "x"))))))
        # the tile-name template comes from strings (fmtTileName: Default "($1)_($2)", Halloween "hw_($1)_($2)" ->
        # the purple / orange tiles); both games since Betterbox got its Halloween variant (2026-10-21)
        # Betterbox adds the team's tile prefix (r / b) as ($3)
        e.append(("tile%d" % i, S("formatString", C("format", "fmtTileName"), C("arg1", "c%d" % i), C("arg2", "g%d" % i),
                                  *([C("arg3", "tilePrefix")] if is_comp else []))))
    e.append(("solved", AND(*[C("", "green%d" % i) for i in POS])))
    return e


def key_colour_entries():
    """After a coloured row: add each guessed letter, once, to the word's kbGreen / kbYellow / kbGrey lists (the
    row's own colour for that letter; the keyboard later shows the best of them)."""
    e = []
    for i in POS:
        for var, hit in (("kbGreen", C("", "green%d" % i)), ("kbYellow", C("", "y%d" % i)),
                         ("kbGrey", X("", EQ(C("", "c%d" % i), P("", "x"))))):
            e.append((var, IF(AND(hit, NOT(X("", S("contains", C("list", var), C("element", "g%d" % i))))),
                              X("", S("append", C("list", var), C("element", "g%d" % i))),
                              C("", var))))
    return e


def key_map_entries():
    """Wordle's keyboard: a letter shows its best result this word - green, else yellow, else grey; letters not yet
    guessed are black."""
    return [
        ("kbYellowKeys", S("listsSubtract", C("list1", "kbYellow"), C("list2", "kbGreen"))),
        ("kbGreyKeys", S("listsSubtract", X("list1", S("listsSubtract", C("list1", "kbGrey"), C("list2", "kbGreen"))),
                         C("list2", "kbYellow"))),
        ("kbUnusedKeys", S("listsSubtract", C("list1", "alphabet"),
                           X("list2", concat_all(C("", "kbGreen"), C("", "kbYellow"), C("", "kbGrey"))))),
    ]


def guess_input(is_comp, skip=None):
    """The guess is typed on a createKeyboard beside the board (Ankit 2026-10-21), keys coloured Wordle style
    (key_map_entries, built in Guess). Viewers see it read-only: Letterbox everyone but the typist, Betterbox the
    typist's own team. Letterbox: untimed - no duration key at all (a long duration would still be a clock) and no
    reminder sound (it landed just before the typing-cat animation). Betterbox: 60 s a turn, the reminder stays.
    Bot typists get the board as text (botPattern / botHistory, built in Colour row)."""
    preset = {
        "type": "text",
        "terminationCondition": "get_all_values",
        "scope": "player",
        "minLetters": WORD_LEN,
        "maxLetters": WORD_LEN,
        "checkIfSingle": True,
        "lowerCase": True,
        "checkIfValid": True,          # only a real word is accepted (Ankit 2026-10-05)
        "defaultValue": "",
        "aiBotContext.enabled": True,
    }
    computed = {
        "actors": one_list(C("", "guesser")),
        "viewers": S("listsSubtract", C("list1", "activeTeamList" if is_comp else "players"),
                     X("list2", one_list(C("", "guesser")))),
        "backgroundColorMapping": S("createDict",
                                    X("keys", S("createList", C("arg1", "keyGreen"), C("arg2", "keyYellow"),
                                                C("arg3", "keyGrey"), C("arg4", "keyUnused"))),
                                    X("values", S("createList", C("arg1", "kbGreen"), C("arg2", "kbYellowKeys"),
                                                  C("arg3", "kbGreyKeys"), C("arg4", "kbUnusedKeys")))),
        # Betterbox numbers the team's own guesses (1-4); Letterbox the word's (1-6)
        "question": fmt("fmtGuessQuestion", C("", "guessNo") if is_comp else X("", S("inc", C("arg", "attempt"))),
                        C("", "activeName")),
        "aiBotContext.goal": fmt("fmtBotGuessGoal", C("", "botPattern"),
                                 X("", IF(EQ(C("", "botHistory"), P("", "")), C("", "noGuessesYet"), C("", "botHistory")))),
    }
    if is_comp:
        preset.update({"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False})
        computed["playList.0"] = one_list(C("", "guesser"))
        computed["duration"] = connected_duration("guesser", TURN_SECONDS)
    input_cached = {"title": "guessTitle", "aiBotContext.summary": "botGuessSummary"}
    if is_comp:   # no word may be guessed twice for the same secret word (Ankit 2026-10-10)
        input_cached["options.restrictedWords"] = "guessedWords"
    return act("createKeyboard", preset=preset, cached_=input_cached,
               computed=computed, skip=skip,
               svc_=[("guess", S("toLowerCase", X("text", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                                              C("value", "guesser"), P("defaultValue", "")))))])


def bot_board_entries():
    """After a coloured row: the green pattern (_ for unknown) and a running history line for bot typists."""
    e = []
    for i in POS:
        e.append(("gU%d" % i, S("toUpperCase", C("text", "g%d" % i))))
        e.append(("bp%d" % i, IF(C("", "green%d" % i), C("", "gU%d" % i), C("", "bp%d" % i))))
        e.append(("cw%d" % i, S("getCachedObjectValue", P("objectName", "colourWords"), C("value", "c%d" % i),
                                P("defaultValue", "gray"))))
    e.append(("botPattern", S("formatString", P("format", "($1) ($2) ($3) ($4) ($5)"),
                              *[C("arg%d" % (i + 1), "bp%d" % i) for i in POS])))
    # at most five placeholders per formatString: "CRANE = C gray, R yellow, A green, N gray, E gray"
    for i in POS:
        e.append(("bt%d" % i, S("formatString", P("format", "($1) ($2)"), C("arg1", "gU%d" % i), C("arg2", "cw%d" % i))))
    e.append(("botWord", S("formatString", P("format", "($1)($2)($3)($4)($5)"),
                           *[C("arg%d" % (i + 1), "gU%d" % i) for i in POS])))
    e.append(("botMarks", S("formatString", P("format", "($1), ($2), ($3), ($4), ($5)"),
                            *[C("arg%d" % (i + 1), "bt%d" % i) for i in POS])))
    e.append(("botLine", S("formatString", P("format", "($1) = ($2)"), C("arg1", "botWord"), C("arg2", "botMarks"))))
    e.append(("botHistory", IF(EQ(C("", "botHistory"), P("", "")), C("", "botLine"),
                               X("", S("formatString", P("format", "($1); ($2)"), C("arg1", "botHistory"), C("arg2", "botLine"))))))
    return e


def safe_name(var_name):
    """The player's name, or "" for "" (getPlayerNamesByIds on an empty list never fails)."""
    return S("listToString", X("list", S("getPlayerNamesByIds", X("ids", IF(
        EQ(C("", var_name), P("", "")), P("", []), X("", one_list(C("", var_name))))))))


def is_red_c():
    return cached("activeIsRed")


def sync_team_scores():
    """Every player shows their team's total. Collaborative has no Blue (an empty list), so it syncs one team."""
    collab = cached("isCollab")
    return [
        update_score([score_entry(C("arg1", "redTeam"), "score", C("arg2", "redScore")),
                      score_entry(C("arg1", "blueTeam"), "score", C("arg2", "blueScore"))], skip=collab),
        update_score([score_entry(C("arg1", "redTeam"), "score", C("arg2", "redScore"))], skip=NOT(C("arg", "isCollab"))),
    ]


def widget_hide():
    return act("removeWidget", preset={"id": "GenericCardWidget"})


def widget_show():
    return act("restoreWidget", preset={"id": "GenericCardWidget"})


# ---------------------------------------------------------------- build
def build_game(bank, assets, kit, mode):
    mix, play_again_ref = kit
    is_comp = mode == "comp"
    tile_base = assets["blank"].rsplit("/", 1)[0]

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 2 if is_comp else 1,
        "maxPlayers": 12,
        "preferredPlayersQnt": [4, 6, 8],
        "timePerRound": 4,
        "notChangeLayoutAfterGame": True,
        "teams": {
            "red": {"id": "red", "name": "Red Team", "description": "The Red team", "color": RED_HEX,
                    "roles": ["redPlayer", "redGuesser"]},
            "blue": {"id": "blue", "name": "Blue Team", "description": "The Blue team", "color": BLUE_HEX,
                     "roles": ["bluePlayer", "blueGuesser"]},
            "all": {"id": "all", "name": "All", "description": "Everyone on one word", "color": TEAM_HEX,
                    "roles": ["player", "typist"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player", "description": "Five letters, six guesses - together.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isRequired": False, "isDefaultRole": True},
            {"roleInfo": {"id": "typist", "name": "Typist", "description": "You type the team's guesses. Talk it over first!",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "the "}, "isRequired": False},
            {"roleInfo": {"id": "redPlayer", "name": "Red", "description": "You're on team Red!",
                          "avatar": assets["red_avatar"], "team": "red", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "redGuesser", "name": "Red Typist", "description": "You type Red's guesses. Talk it over first!",
                          "avatar": assets["red_avatar"], "team": "red", "prefix": "the "}, "isRequired": False},
            {"roleInfo": {"id": "bluePlayer", "name": "Blue", "description": "You're on team Blue!",
                          "avatar": assets["blue_avatar"], "team": "blue", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "blueGuesser", "name": "Blue Typist", "description": "You type Blue's guesses. Talk it over first!",
                          "avatar": assets["blue_avatar"], "team": "blue", "prefix": "the "}, "isRequired": False},
        ],
        "images": {
            "banner": {"url": assets["betterbox_banner" if is_comp else "banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
            # the Halloween banner + wallpaper (gen_letterbox_assets.py); Betterbox's banner is its own
            # (hw_betterbox_banner, 2026-10-21), the wallpaper is shared
            "hw_banner": {"url": assets["hw_betterbox_banner" if is_comp else "hw_banner"]},
            "hw_wallpaper": {"url": assets["hw_wallpaper"]},
        },
        "animations": {
            "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/letterbox/winner.json",
            # gen_letterbox_media.py: the typist's turn (a cat at a laptop) and a solve (a party popper)
            "turn": "https://res.cloudinary.com/liars-club/raw/upload/animations/letterbox/turn.json",
            "solved": "https://res.cloudinary.com/liars-club/raw/upload/animations/letterbox/solved.json",
        },
        "soundboard": {"default": {
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp3",
            "gong": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/gong.mp3",
            # CC0 "Congrats" by Fupicat (gen_letterbox_media.py)
            "solved": "https://res.cloudinary.com/liars-club/video/upload/audio/letterbox/solved.mp3",
        }},
        "strings": {"Default": dict(build_strings(bank, tile_base, mode), **LETTERBOX_TILE_STRINGS),
                    "Halloween": halloween_strings(build_strings(bank, tile_base, mode))},
    }
    if is_comp:
        for variant, tile_strings in COMP_TILE_STRINGS.items():
            gio["strings"][variant].update(tile_strings)

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    collab = cached("isCollab")
    is_red = cached("activeIsRed")
    team_pick = lambda red_var, blue_var: IF(is_red, C("", red_var), C("", blue_var))

    # competitive: Red on top, Blue below; collaborative: one green-bordered team
    layout_teams = act("changeLayout", skip=collab,
                       preset={"type": "HIGHLIGHT", "direction": "VERTICAL",
                               "percent": COMP_LAYOUT_PERCENT if is_comp else 50},
                       computed={"top": S("getPlayersFromTeam", P("teamId", "red")),
                                 "bottom": S("getPlayersFromTeam", P("teamId", "blue"))})
    layout_one = act("changeLayout", skip=NOT(C("arg", "isCollab")),
                     preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})
    highlights = [
        act("removeAllHighlights"),
        act("highlightPlayers", cached_={"listOfPlayers": "redTeam", "color": "redColor"}, skip=collab),
        act("highlightPlayers", cached_={"listOfPlayers": "blueTeam", "color": "blueColor"}, skip=collab),
        act("highlightPlayers", cached_={"listOfPlayers": "redTeam", "color": "teamColor"}, skip=NOT(C("arg", "isCollab"))),
        layout_teams,
        layout_one,
    ]
    # in collaborative the one team lives in the red slots (redTeam = everyone, blueTeam = [])
    teams_from_engine = [
        ("redTeam", IF(collab, X("", S("getPlayersFromTeam", P("teamId", "all"))),
                       X("", S("getPlayersFromTeam", P("teamId", "red"))))),
        ("blueTeam", IF(collab, P("", []), X("", S("getPlayersFromTeam", P("teamId", "blue"))))),
    ]
    first_of = lambda team: S("selectElement", C("list", team), P("index", 0))
    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
    active_entries = [
        ("activeTeam", IF(is_red, P("", "red"), P("", "blue"))),
        ("activeName", IF(collab, C("", "teamName"), X("", team_pick("redName", "blueName")))),
        ("activeTeamList", team_pick("redTeam", "blueTeam")),
        ("guesser", team_pick("redTyper", "blueTyper")),
        ("guesserName", name_of(C("", "guesser"))),
    ]

    # ------------------------------------------------------------ beforeLoop
    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("maxPick", S("maxValue", X("list", S("createList", X("arg1", S("dec", C("arg", "numPlayers"))), P("arg2", 1))))),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("isCollab", not is_comp),        # fixed per game (Letterbox / Betterbox)
            ("botPattern", "_ _ _ _ _"),
            ("botHistory", ""),
            *[("bp%d" % i, "_") for i in POS],
            ("redScore", 0),
            ("blueScore", 0),
            ("solvedCount", 0),
            ("wordsPlayed", 0),
            ("roundNumber", 1),
            ("wordsThisRound", 0),
            ("wordNumber", 0),
            ("needNewWord", True),
            ("wordDone", False),
            ("roundOver", False),
            ("attempt", 0),
            *([("redRows", 0), ("blueRows", 0), ("activeRows", 0), ("teamRow", 0), ("colOff", 0),
               ("teamFull", False), ("guessedWords", [])] if is_comp else []),
            ("turnsTaken", 0),
            ("rowsFilled", 0),
            ("turnOver", False),
            ("solved", False),
            ("valid", False),
            ("points", 0),
            ("guess", ""),
            ("guessLen", 0),
            ("secret", ""),
            ("secretUpper", ""),
            ("secretChars", []),
            *[("s%d" % i, "") for i in POS],
            *[("g%d" % i, "") for i in POS],
            *[("left%d" % i, []) for i in POS],
            ("greenChars", []),
            ("kbGreen", []),
            ("kbYellow", []),
            ("kbGrey", []),
            ("activeIsRed", True),
            ("activeTeam", "red"),
            ("alphabet", ALPHABET),
            ("pool", S("shuffleList", C("list", "wordBank"))),
            ("winnerName", ""),
            ("redTyper", ""),
            ("blueTyper", ""),
            ("needTypist", True),
            ("teamIds", ["red", "blue"]),
            ("tmPlayers", []),
            ("advanceDecks", [cell(1, 0)]),
            ("roomId", ""),
            ("useRoom", False),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        # collaborative: everyone on the one team
        act("setRole", preset={"roleId": "player"}, cached_={"playerId": "players"}, skip=NOT(C("arg", "isCollab"))),
        # competitive: random teams, always (Ankit 2026-10-05; a pick-your-teams version can come later)
        empty(("shuffled", S("shuffleList", C("list", "players"))),
              ("half", S("integerDivide", C("arg1", "numPlayers"), P("arg2", 2))),
              ("redTeam", S("sublist", C("list", "shuffled"), P("start", 0), C("end", "half"))),
              ("blueTeam", S("listsSubtract", C("list1", "players"), C("list2", "redTeam"))),
              skip=collab),
        act("setRole", preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}, skip=collab),
        act("setRole", preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}, skip=collab),
        empty(*teams_from_engine, ("numTeams", IF(collab, P("", 1), P("", 2)))),
        *highlights,
        act("showRole", cached_={"from": "redTeam", "to": "players"}, skip=collab),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}, skip=collab),
        show_score,
        notif(preset={"duration": 6}, skip=collab,
              cached_={"to": "players", "header": "teamsHeader"},
              computed={"text": fmt("fmtTeamsText",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "redTeam"))), P("readable", True))),
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "blueTeam"))), P("readable", True))))}),
        # room under the board for the keyboard (Ankit 2026-10-21)
        act("setImagesRow", preset={"maxHeight": IMAGE_ROW_HEIGHT, "images": ["transparent"]}),
    ]

    # ------------------------------------------------------------ loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    first_iteration = S("greaterThan", C("arg1", "gameLoopIndex"), P("arg2", 0))

    # A team without a typist (game start, the typist left, teams reshuffled) asks "ME!" before the next guess
    # (Lucky Letters' clicker vote: the first click wins, untimed). A one-player team just types. Once the board
    # exists it is hidden around the vote (a vote squishes it).
    check_typists = group("Check typists", [
        empty(("needTypist", OR(NOT(X("", S("contains", C("list", "redTeam"), C("element", "redTyper")))),
                                AND(NOT(C("arg", "isCollab")),
                                    NOT(X("", S("contains", C("list", "blueTeam"), C("element", "blueTyper")))))))),
    ])
    tm_vote_skip = OR(S("lessThan", X("arg1", length("tmPlayers")), P("arg2", 2)), NOT(C("arg", "tmNeeds")))
    board_up = S("greaterThan", C("arg1", "gameLoopIndex"), P("arg2", 0))
    pick_typists = group("Pick typists", [
        empty(("tm", S("selectElement", C("list", "teamIds"), C("index", "repeatIndex"))),
              ("tmIsRed", EQ(C("", "tm"), P("", "red"))),
              ("tmPlayers", IF(cached("tmIsRed"), C("", "redTeam"), C("", "blueTeam"))),
              ("tmName", IF(collab, C("", "teamName"),
                            X("", IF(cached("tmIsRed"), C("", "redName"), C("", "blueName"))))),
              ("tmCurrent", IF(cached("tmIsRed"), C("", "redTyper"), C("", "blueTyper"))),
              ("tmNeeds", NOT(X("", S("contains", C("list", "tmPlayers"), C("element", "tmCurrent"))))),
              # padded so an empty team never indexes out of range (ifElse evaluates both sides)
              ("tmTypist", IF(cached("tmNeeds"),
                              X("", S("selectElement", X("list", S("append", C("list", "tmPlayers"), P("element", ""))),
                                      P("index", 0))),
                              C("", "tmCurrent")))),
        act("removeWidget", preset={"id": "GenericCardWidget"},
            skip=[tm_vote_skip, NOT(X("", board_up))]),
        empty(skip=tm_vote_skip,
              preset={"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
              cached_={"playList.0": "tmPlayers"}),
        act("createVote", skip=tm_vote_skip,
            preset={"type": "target_poll", "terminationCondition": "get_needed_votes", "neededVotes": 1,
                    "showResultInRealTime": True, "showResultDuration": 1},
            cached_={"actors": "tmPlayers", "title": "typistTitle", "targets": "meTargets",
                     "pollVoteTargetsOptions": "meOptions"},
            computed={"question": fmt("fmtWhoTypist", C("", "tmName"))},
            svc_=[("tmVoters", cached("lastActionResult.answersVoters")),
                  ("tmTypist", S("selectElement",
                                 X("list", S("getCachedObjectValue", P("objectName", "tmVoters"), C("value", "meTargets.0"),
                                             X("defaultValue", S("randomElementsList", P("length", 1), C("list", "tmPlayers"))))),
                                 P("index", 0)))]),
        empty(("redTyper", IF(cached("tmIsRed"), C("", "tmTypist"), C("", "redTyper"))),
              ("blueTyper", IF(cached("tmIsRed"), C("", "blueTyper"), C("", "tmTypist"))),
              ("tmRole", IF(collab, P("", "typist"), X("", IF(cached("tmIsRed"), P("", "redGuesser"), P("", "blueGuesser")))))),
        act("restoreWidget", preset={"id": "GenericCardWidget"},
            skip=[tm_vote_skip, NOT(X("", board_up))]),
        act("setRole", cached_={"roleId": "tmRole", "playerId": "tmTypist"},
            skip=[NOT(C("arg", "tmNeeds")), EQ(C("", "tmTypist"), P("", ""))]),
        notif(preset={"duration": 2, "isAnnounceOnly": True}, cached_={"to": "players"},
              computed={"header": fmt("fmtTypistLine", X("", safe_name("tmTypist")), C("", "tmName"))},
              skip=[NOT(C("arg", "tmNeeds")), EQ(C("", "tmTypist"), P("", ""))]),
    ], skipCondition=[NOT(C("arg", "needTypist"))], repeat={"qnt": cached("numTeams")})

    # row-major. Letterbox: 6 x 5. Betterbox: 4 x 10, Red's columns 0-4, Blue's 5-9
    n_rows, n_cols = (COMP_ROWS, 2 * WORD_LEN) if is_comp else (ROWS, WORD_LEN)
    cells = [cell(r, c) for r in range(1, n_rows + 1) for c in range(n_cols)]
    # Betterbox (Ankit 2026-11-12): the compact widget butts the decks together, so a column of empty decks
    # (gap_<row>, GAP_IMAGE: half red, half blue) separates Red's half from Blue's. The gap decks only sit in the
    # widget; the cell_<row>_<col> names and colOff are unchanged. Empty cells are backed with their half's colour.
    gaps = [GAP_DECK % r for r in range(1, n_rows + 1)] if is_comp else []
    widget_decks = ([d for r in range(1, n_rows + 1) for d in
                     [cell(r, c) for c in range(WORD_LEN)] + [GAP_DECK % r] + [cell(r, c) for c in range(WORD_LEN, n_cols)]]
                    if is_comp else cells)
    create_board = group("Create board", [
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                          "emptyImage": (team_bg(assets["blank"], "r" if int(d.rsplit("_", 1)[1]) < WORD_LEN
                                                                 else "b") if is_comp else assets["blank"])})
          for d in cells],
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                          "emptyImage": GAP_IMAGE})
          for d in gaps],
        # every coloured tile, ready to be moved onto the board (the hidden pool; 20 copies of each)
        act("createDeck", preset={"name": "letterbox_cards", "customName": "tilePool"}, cached_={"set": "cardSet"}),
        act("createGenericCardWidget",
            # compact (Ankit 2026-11-12, as Lucky Letters): no gaps between decks, square corners
            preset={"dimensions": [n_rows, len(widget_decks) // n_rows], "decks": widget_decks, "ratio": "1",
                    "compact": "all",
                    "backgroundImage": assets["betterbox_board" if is_comp else "board"]}),
    ], skipCondition=[first_iteration])

    new_round = group("New round", [
        act("startClip", computed={"title": fmt("fmtRoundClip", C("", "roundNumber"))}),
        notif(preset={"duration": 4}, cached_={"to": "players"},
              computed={"header": fmt("fmtRoundHeader", C("", "roundNumber")),
                        "text": fmt("fmtRoundText", P("", WORDS_PER_ROUND[mode]))}),
    ], skipCondition=[NOT(C("arg", "needNewWord")), S("greaterThan", C("arg1", "wordsThisRound"), P("arg2", 0))])

    new_word = group("New word", [
        empty(
            ("needNewWord", False),
            ("wordDone", False),
            ("solved", False),
            ("turnOver", False),
            ("valid", False),
            *([("guessedWords", [])] if is_comp else []),   # Betterbox: no repeats within a word
            *draw_word_entries(),
            ("wordNumber", S("inc", C("arg", "wordNumber"))),
            # competitive: Red starts the odd words, Blue the even ones; collaborative: always "red" (the team)
            ("activeIsRed", OR(cached("isCollab"), EQ(X("", S("remainder", C("arg1", "wordNumber"), P("arg2", 2))), P("", 1)))),
            ("botPattern", "_ _ _ _ _"),
            ("botHistory", ""),
            *[("bp%d" % i, "_") for i in POS],
            ("kbGreen", []),
            ("kbYellow", []),
            ("kbGrey", []),
        ),
        *clear_guess_rows(is_comp),
    ], skipCondition=[NOT(C("arg", "needNewWord"))])

    word_done = cached("wordDone")
    team_full = cached("teamFull") if is_comp else None
    used = cached("used") if is_comp else cached("valid")

    def comp_cell(i):
        """Betterbox: cell i of the team's current row, in its own half of the board."""
        return S("formatString", P("format", "cell_($1)_($2)"), C("arg1", "teamRow"),
                 C("arg2", "colOff") if i == 0 else
                 X("arg2", S("inc", C("arg", "colOff")) if i == 1 else S("add", P("arg1", i), C("arg2", "colOff"))))
    comp_turn = [
        ("guess", ""),
        # each team's own row count; a team whose four rows are full is skipped
        ("activeRows", IF(is_red, C("", "redRows"), C("", "blueRows"))),
        ("teamFull", S("greaterThanOrEqual", C("arg1", "activeRows"), P("arg2", COMP_ROWS))),
        ("guessNo", S("inc", C("arg", "activeRows"))),
        # the team's tiles: r_ on Red's half, b_ on Blue's (each backed with its half's colour)
        ("tilePrefix", IF(is_red, P("", "r"), P("", "b"))),
    ] if is_comp else []
    guess_group = group("Guess", [
        empty(*active_entries, *comp_turn, *key_map_entries()),
        # Betterbox: a team of two or more confers in its own breakout room for its turn (Ankit 2026-10-05)
        empty(("useRoom", AND(NOT(C("arg", "isCollab")), *([NOT(C("arg", "teamFull"))] if is_comp else []),
                              S("greaterThanOrEqual", X("arg1", length("activeTeamList")), P("arg2", 2)))),
              ("roomIndicator", IF(is_red, C("", "redRoomIndicator"), C("", "blueRoomIndicator")))),
        act("createConversationGroup", skip=NOT(C("arg", "useRoom")),
            preset={"video": True, "audio": True, "private": False, "isVideoForAll": False},
            cached_={"members": "activeTeamList", "indicator": "roomIndicator"},
            svc_=[("roomId", cached("lastActionId"))]),
        # it's this team's turn: an animation on the typist's camera (Ankit 2026-10-05)
        act("animateBox", preset={"animation": "turn"}, computed={"userIds": one_list(C("", "guesser"))}, skip=team_full),
        guess_input(is_comp, skip=team_full),
        act("destroyConversationGroup", skip=NOT(C("arg", "useRoom")), cached_={"id": "roomId"}),
        empty(
            ("guessLen", S("stringLength", C("text", "guess"))),
            *[("g%d" % i, S("substring", C("text", "guess"), P("start", i), P("end", i + 1))) for i in POS],
            ("valid", AND(EQ(C("", "guessLen"), P("", WORD_LEN)),
                          *[S("contains", C("list", "alphabet"), C("element", "g%d" % i)) for i in POS])),
            # Betterbox (Ankit 2026-10-10): every valid guess is remembered for this word and fed to the next
            # input's options.restrictedWords, so a repeat can't be submitted (Rolf's pattern)
            *([("guessedWords", IF(cached("valid"), X("", S("append", C("list", "guessedWords"), C("element", "guess"))),
                                   C("", "guessedWords")))] if is_comp else []),
            # Betterbox (2026-10-26): a timeout uses the guess too - the row fills with XXXXX (Timed-out row) -
            # so a team can't stall until the other team is close. Only a full team's skipped turn uses nothing.
            *([("used", NOT(C("arg", "teamFull")))] if is_comp else []),
            ("attempt", IF(used, X("", S("inc", C("arg", "attempt"))), C("", "attempt"))),
            ("turnsTaken", S("inc", C("arg", "turnsTaken"))),
            # Betterbox: the tiles go on the team's own row, in its half of the board
            *([("redRows", IF(AND(used, is_red), X("", S("inc", C("arg", "redRows"))), C("", "redRows"))),
               ("blueRows", IF(AND(used, NOT(is_red)), X("", S("inc", C("arg", "blueRows"))), C("", "blueRows"))),
               ("teamRow", IF(is_red, C("", "redRows"), C("", "blueRows"))),
               ("colOff", IF(is_red, P("", 0), P("", WORD_LEN)))] if is_comp else []),
        ),
    ], skipCondition=[word_done])

    # Betterbox: 1 point per NEW green, read before bot_board_entries marks this guess's greens in bp0..bp4
    # (bp_i is "_" until some guess this word has position i green)
    new_green_score = [
        empty(("newGreenList", concat_all(*[X("", IF(AND(C("", "green%d" % i), EQ(C("", "bp%d" % i), P("", "_"))),
                                                     P("", [i]), P("", []))) for i in POS])),
              ("newGreens", length("newGreenList")),
              ("redScore", S("add", C("arg1", "redScore"), X("arg2", IF(is_red, C("", "newGreens"), P("", 0))))),
              ("blueScore", S("add", C("arg1", "blueScore"), X("arg2", IF(is_red, P("", 0), C("", "newGreens")))))),
        *[dict(a, skipCondition=[EQ(C("", "newGreens"), P("", 0))]) for a in sync_team_scores()[:1]],
    ] if is_comp else []
    colour_row = group("Colour row", [
        empty(*colour_entries(is_comp)),
        *new_green_score,
        empty(*bot_board_entries(), *key_colour_entries()),
        *[tile_card(comp_cell(i) if is_comp else cell_in_row("attempt", i), C("", "tile%d" % i)) for i in POS],
        # no reminder after the row (Ankit 2026-10-05: it landed right before the next turn's typing animation,
        # and its 2 s gap slowed every guess)
        empty(("rowsFilled", cached("attempt"))),
    ], skipCondition=[word_done, NOT(C("arg", "valid"))])

    # Betterbox: no guess in time (or a bot's non-word) - the team's row gets five untested X tiles, the guess is used
    timed_out_row = group("Timed-out row", [
        tile_card(comp_cell(i), X("", S("formatString", P("format", "($1)_" + TIMEOUT_TILE), C("arg1", "tilePrefix"))))
        for i in POS
    ], skipCondition=[word_done, cached("valid"), team_full])

    invalid = group("Invalid guess", [
        notif(preset={"duration": 3, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "text": "invalidText", "playList.0": "players"},
              computed={"header": IF(EQ(C("", "guessLen"), P("", 0)),
                                     X("", fmt("fmtNoGuessHeader", C("", "guesserName"))),
                                     X("", fmt("fmtInvalidHeader", C("", "guess"))))}),
    ], skipCondition=[word_done, cached("valid")] + ([team_full] if is_comp else []))

    solved_group = group("Solved", [
        empty(
            ("points", COMP_SOLVE_BONUS if is_comp else S("subtract", P("arg1", ROWS + 1), C("arg2", "attempt"))),
            ("redScore", S("add", C("arg1", "redScore"), X("arg2", IF(is_red, C("", "points"), P("", 0))))),
            ("blueScore", S("add", C("arg1", "blueScore"), X("arg2", IF(is_red, P("", 0), C("", "points"))))),
            ("solvedCount", S("inc", C("arg", "solvedCount"))),
            ("wordDone", True),
        ),
        *sync_team_scores(),
        # a new celebration (Ankit 2026-10-05): the Congrats jingle, then the party popper on the solvers
        empty(preset={"sounds.list": ["soundboard.solved"], "sounds.waitForSoundEnd": False},
              cached_={"playList.0": "players"}),
        act("animateBox", preset={"animation": "solved", "delay": 2}, cached_={"userIds": "activeTeamList"}),
        notif(preset={"duration": 6}, cached_={"to": "players"},
              computed={"header": fmt("fmtSolveHeader", C("", "guesserName"), C("", "secretUpper")),
                        "text": IF(collab,
                                   X("", fmt("fmtTeamSolveText", C("", "attempt"), C("", "points"), C("", "redScore"))),
                                   # Betterbox's solve is a flat bonus, so its line no longer names the guess
                                   X("", fmt("fmtSolveText", C("", "activeName"),
                                             *([] if is_comp else [C("", "attempt")]), C("", "points"),
                                             C("", "redScore"), C("", "blueScore"))))}),
    ], skipCondition=[word_done, NOT(C("arg", "solved"))])

    word_dead = group("Word dead", [
        empty(("wordDone", True)),
        notif(preset={"duration": 5, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "text": "deadText", "playList.0": "players"},
              computed={"header": fmt("fmtDeadHeader", C("", "secretUpper"))}),
    ], skipCondition=[word_done, AND(S("lessThan", C("arg1", "attempt" if is_comp else "rowsFilled"),
                                       P("arg2", COMP_GUESSES if is_comp else ROWS)),
                                     S("lessThan", C("arg1", "turnsTaken"), P("arg2", COMP_MAX_TURNS if is_comp else MAX_TURNS)))])

    # competitive: the turn alternates after EVERY guess (Ankit 2026-10-05), valid or not
    next_turn = group("Next turn", [
        empty(("activeIsRed", NOT(is_red))),
    ], skipCondition=[word_done, collab])

    word_end = group("Word end", [
        empty(("needNewWord", True),
              ("wordsPlayed", S("inc", C("arg", "wordsPlayed"))),
              ("wordsThisRound", S("inc", C("arg", "wordsThisRound"))),
              # entries run in order: wordsThisRound above is already the new count
              ("roundOver", S("greaterThanOrEqual", C("arg1", "wordsThisRound"), P("arg2", WORDS_PER_ROUND[mode])))),
    ], skipCondition=[NOT(C("arg", "wordDone"))])

    end_round = group("End round?", [
        act("endClip"),
        # the board stays up for a look at the words until the host clicks the top-left tile (Ankit 2026-10-05)
        act("selectCentralWidgetDeck",
            preset={"pulse": True, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"actors": "host", "decks": "advanceDecks", "defaultSelect": "advanceDecks.0", "playList.0": "host"},
            computed={"question": fmt("fmtAdvanceQuestion", X("", name_of(C("", "host.0"))))}),
        widget_hide(),
        (json.loads(json.dumps(play_again_vote(play_again_ref)).replace('"Reset scores"', json.dumps(COMP_TARGETS[0])))
         if is_comp else play_again_vote(play_again_ref)),
        widget_show(),
        empty(("winnerName", IF(cached("playAgain"), P("", ""),
                                X("", IF(collab, P("", "team"),
                                         X("", IF(S("greaterThan", C("arg1", "redScore"), C("arg2", "blueScore")), P("", "red"),
                                                  X("", IF(S("greaterThan", C("arg1", "blueScore"), C("arg2", "redScore")),
                                                           P("", "blue"), P("", "tie")))))))))),
    ], skipCondition=[NOT(C("arg", "roundOver"))], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        empty(("redScore", 0), ("blueScore", 0), ("solvedCount", 0), ("wordsPlayed", 0)),
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        # Betterbox: "Reset scores, shuffle teams" deals new random teams (Ankit 2026-10-05, Interference's rule)
        empty(("shuffled", S("shuffleList", C("list", "players"))),
              ("half", S("integerDivide", C("arg1", "numPlayers"), P("arg2", 2))),
              ("redTeam", S("sublist", C("list", "shuffled"), P("start", 0), C("end", "half"))),
              ("blueTeam", S("listsSubtract", C("list1", "players"), C("list2", "redTeam"))),
              skip=collab),
        act("setRole", preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}, skip=collab),
        act("setRole", preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}, skip=collab),
        empty(*teams_from_engine, ("redTyper", ""), ("blueTyper", ""), skip=collab),
        # the team borders and the Red-top / Blue-bottom layout for the new teams
        act("removeAllHighlights", skip=collab),
        act("highlightPlayers", cached_={"listOfPlayers": "redTeam", "color": "redColor"}, skip=collab),
        act("highlightPlayers", cached_={"listOfPlayers": "blueTeam", "color": "blueColor"}, skip=collab),
        layout_teams,
        act("showRole", cached_={"from": "redTeam", "to": "players"}, skip=collab),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}, skip=collab),
        notif(preset={"duration": 6}, skip=collab,
              cached_={"to": "players", "header": "teamsHeader"},
              computed={"text": fmt("fmtTeamsText",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "redTeam"))), P("readable", True))),
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "blueTeam"))), P("readable", True))))}),
    ], skipCondition=[NOT(C("arg", "roundOver")), NOT(C("arg", "reset"))])

    round_end = group("Round end", [
        empty(("roundOver", False), ("wordsThisRound", 0),
              ("roundNumber", S("inc", C("arg", "roundNumber"))),
              ("currentMinScore", S("getMinCurrentScore"))),
    ], skipCondition=[NOT(C("arg", "roundOver"))])

    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, check_typists, pick_typists, create_board, new_round, new_word, guess_group, colour_row,
            *([timed_out_row] if is_comp else []),
            invalid, solved_group, word_dead, next_turn, word_end, end_round, reset_scores,
            round_end, change_players]

    # ------------------------------------------------------------ transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    fix_typists = [
        # a team whose typist left asks "ME!" again before the next guess (Check typists / Pick typists)
        ("activeTeamList", team_pick("redTeam", "blueTeam")),
    ]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster, *teams_from_engine,
              ("fewerRed", S("lessThanOrEqual", X("arg1", length("redTeam")), X("arg2", length("blueTeam")))),
              ("newRole", IF(collab, P("", "player"), X("", IF(cached("fewerRed"), P("", "redPlayer"), P("", "bluePlayer"))))),
              ("newScore", IF(OR(collab, cached("fewerRed")), C("", "redScore"), C("", "blueScore")))),
        act("setRole", cached_={"roleId": "newRole", "playerId": "newPlayer"}),
        empty(*teams_from_engine, *fix_typists),
        update_score([score_entry(X("arg1", one_list(C("", "newPlayer"))), "score", C("arg2", "newScore"))]),
        show_score,
        act("showRole", computed={"from": one_list(C("", "newPlayer"))}, cached_={"to": "players"}, skip=collab),
        *highlights,
    ]
    player_to_spec = [
        empty(*roster, *teams_from_engine, *fix_typists),
        *highlights,
    ]

    win_by = lambda team: EQ(C("", "winnerName"), P("", team))
    post_game = [
        act("removeAllHighlights"),
        notif(preset={"duration": 12}, cached_={"to": "players", "image": "bannerImg"},
              computed={"header": IF(win_by("team"), C("", "teamDoneHeader"),
                                     X("", IF(win_by("red"), C("", "redWinsHeader"),
                                              X("", IF(win_by("blue"), C("", "blueWinsHeader"), C("", "tieHeader")))))),
                        "text": IF(win_by("team"),
                                   X("", fmt("fmtTeamFinalText", C("", "solvedCount"), C("", "wordsPlayed"), C("", "redScore"))),
                                   X("", fmt("fmtFinalText", C("", "redScore"), C("", "blueScore"))))}),
        act("endClip"),
    ]

    game = {
        "gameInitOptions": gio,
        "visualSettings": visual,
        "turnPlayerToSpectatorActions": player_to_spec,
        "turnSpectatorToPlayerActions": spec_to_player,
        "beforeLoopActions": before,
        "gameLoop": loop,
        "winCondition": {"red": win_by("red"), "blue": win_by("blue"), "tie": win_by("tie"), "team": win_by("team")},
        "winnersInfo": {"userIds": IF(win_by("red"), C("", "redTeam"),
                                      X("", IF(win_by("blue"), C("", "blueTeam"), C("", "players"))))},
        "postGameActions": post_game,
    }
    return game


def main():
    if not os.path.exists(CONTENT):
        raise SystemExit("no bank at %s" % CONTENT)
    print("bank:", os.path.relpath(CONTENT, ROOT))
    bank = load_bank(CONTENT)
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/letterbox/gen_letterbox_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    for mode, out in OUTS.items():
        game = build_game(bank, assets, load_kit(), mode)
        game["gameInitOptions"].setdefault("aiBotModel", __import__("review_bots").MODEL)
        game = review_apply(game, {'vertical': True})
        json.dump(game, open(out, "w"), indent=1, ensure_ascii=False)
        open(out, "a").write("\n")
        print("wrote", os.path.relpath(out, ROOT), "(%d bytes)" % os.path.getsize(out))


if __name__ == "__main__":
    main()
