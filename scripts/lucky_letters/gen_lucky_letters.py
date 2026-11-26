#!/usr/bin/env python3
"""Generate game_jsons/lucky_letters.json - Lucky Letters (retheme of Wheel of Fortune).

TEAMS (Ankit 2026-10-02 - solo play left late seats waiting forever): up to four teams,
Red / Blue / Green / Purple, filled by rolesPreset at game start (Caption Contraption's
approach; 2-4 players = one each, more players spread evenly). Each team with 2+ players
picks a CLICKER once (first press of "ME!", prod Fishbowl's cluegiver vote); the clicker
plays the team's action and letter cards. SOLVE puts the team in a breakout room
(createConversationGroup) and the guess is a team-scope input anyone on it can submit.
Banks, scores and the turn are per team; the turn passes team to team.

Each puzzle is a hidden phrase on a 3x13 tile board (Letterbox's tiles: hidden
letters face-down behind a teal tile back, spaces as empty cells). The category
is announced in the puzzle pop-up and every action prompt; the wedge in its pop-up.

Ankit's play-test (2026-10-02): the actions are CARDS IN THE ACTIVE PLAYER'S HAND,
not a header row, and letters are called by playing a letter card (Knockout's
`is_it_a_word` green_letters) - only the not-yet-called letters of the right kind
are dealt. Each action plays an animation on the actor's camera with its sound.

A turn (one gameLoop iteration = one decision):
  * the active player is dealt SPIN, VOWEL and SOLVE and plays one (playCards;
    VOWEL is unplayable unless affordable with a vowel left, SPIN unless a
    consonant is left);
  * SPIN draws a weighted random wedge (values 100-900, Bankrupt x2, Lose a Turn
    x1 - the 24-wedge `wheel` list) shown as a 3-s card and on the board; a
    value -> play ONE consonant card: every occurrence flips (flipOverTopCard) and pays
    value x count into the player's round bank (secondScore, shown as $); a miss
    passes the turn. Bankrupt zeroes the player's bank and passes;
    Lose a Turn passes.
  * VOWEL charges 250 then the same letter flow for a vowel (no payment);
  * SOLVE -> type the whole phrase (fuzzy: case, spaces and punctuation ignored);
    right = every remaining tile flips and max(bank, SOLVE_MIN) is banked to the
    score; wrong passes the turn.
One puzzle per round (the starter rotates); after every round the host votes (Emeralds):
keep playing with the scores kept, with the scores reset, or end the game.

Content: new_games_2026/content/lucky_letters.json (300 {category, phrase}) is
loaded into strings.Default.puzzleBank with a pre-computed 39-char `layout`
(word-wrapped and centred on the 3x13 board, lowercase, spaces for empty cells)
and a `key` for the category tile image. The bank is never written; a shuffled
working `pool` is consumed and refilled.

Keyboard (Ankit 2026-10-21): the letter is picked on a createKeyboard beside the board, not played as a card. After
SPIN only the uncalled consonants can be pressed, after VOWEL only the uncalled vowels; the title says which. Called
letters are coloured (green = in the puzzle, grey = not) and everyone else watches. Nobody holds letter cards any
more (no per-puzzle deal, no clickerHold); the hand is just the clicker's three action cards, from Lucky Letters' own
deck lucky_letters_cards (game_jsons/lucky_letters_cards.json). A timeout - or a bot pressing anything else - picks a
random allowed letter, as the old random card did.

  python3 scripts/lucky_letters/gen_lucky_letters.py     # write game_jsons/lucky_letters.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json in the hoisted-strings form the
validator accepts (same as Letterbox / Ballpark / Hot Streak).
"""
import json
import os
import string

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "lucky_letters.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "lucky_letters.json")
ASSETS_JSON = os.path.join(HERE, "lucky_letters_assets.json")

# ---------------------------------------------------------------- tunables
COLS = 13
ROWS = 3                      # phrase rows; row 0 of the widget is the header row
CELLS = COLS * ROWS
# the board's top row spells the category in gold tiles (Ankit 2026-10-21; replaced the per-category backgrounds)
CAT_TILE = {"&": "amp"}          # character -> ct_<x> tile suffix where it isn't the letter itself
PUZZLES_PER_ROUND = 1         # Ankit 2026-10-02: the host decides after every puzzle
VOWEL_COST = 250
SOLVE_MIN = 500               # a solve banks at least this much (the show's minimum-round rule)
DECIDE_SECONDS = 25
LETTER_SECONDS = 25
SOLVE_SECONDS = 40
WEDGE_CARD_SECONDS = 1   # the spin result is announce-only and brief: you pick a letter either way (Ankit 2026-10-03)
WEDGE_PENALTY_SECONDS = 3   # BANKRUPT / LOSE A TURN: a real pop-up for everyone (Ankit 2026-10-05)
FLIP_DELAY = 0.3

# the 24 wedges - same keys as gen_lucky_letters_assets.WHEEL (the wedge images)
WHEEL_KEYS = ["500", "bankrupt", "300", "600", "100", "800", "400", "loseturn", "700", "200", "500", "900",
              "300", "bankrupt", "600", "100", "400", "700", "200", "800", "500", "300", "900", "400"]

BG = "#14213D"
TEXT = "white"
BORDER = "#FCA311"
GOLD = "#FCA311"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
ALPHABET = list(string.ascii_lowercase)
VOWELS = list("aeiou")
CONSONANTS = [c for c in ALPHABET if c not in VOWELS]
NON_LETTERS = [" ", "'", "-", ".", ",", "!", "?", "\"", ":", ";", "&"]
CATEGORY_KEYS = {
    "Phrase": "phrase", "Thing": "thing", "Place": "place", "Person": "person",
    "Food & Drink": "food_drink", "Living Thing": "living_thing", "Event": "event",
    "Occupation": "occupation", "Title": "title", "In the House": "in_the_house",   # was "Around the House" (16 > 13)
}

ACTION_CARDS = ["act_spin", "act_vowel", "act_solve"]   # card names = their tile image names
LAYOUT_PERCENT = 70
TEAMS = [("red", "Red", "#D83232"), ("blue", "Blue", "#4EC1D0"), ("green", "Green", "#3BA55C"),
         ("purple", "Purple", "#8E5BD0")]
TEAM_IDS = [t for t, _, _ in TEAMS]
NUM_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]


MAX_PLAYERS = 12


def team_sizes(n):
    """Players per team for n players, in TEAM_IDS order - up to 4 teams, sizes as even as possible, the first
    teams taking the remainder. Team count (Ankit 2026-10-02): 2-4 players one each; 5-7 THREE teams; 8+ four."""
    k = max(1, n if n <= 4 else 3 if n <= 7 else len(TEAMS))
    return [n // k + (1 if i < n % k else 0) for i in range(k)]


def roles_preset():
    """Caption Contraption's shape: {"<n>": {"qnt": n, "presets": [{team: size}, ...]}}."""
    return {NUM_WORDS[n]: {"qnt": n, "presets": [{TEAM_IDS[i]: s} for i, s in enumerate(team_sizes(n))]}
            for n in range(2, MAX_PLAYERS + 1)}


# the same plan as a cached lookup, indexed by player count: {team: size} with every team present (0 = no team).
# A joiner re-plans the teams from it (turnSpectatorToPlayerActions).
TEAM_PLAN = [{t: (team_sizes(n) + [0] * len(TEAM_IDS))[i] for i, t in enumerate(TEAM_IDS)}
             for n in range(MAX_PLAYERS + 1)]
ACTIONS_DECK = "lucky_letters_cards"    # SPIN / VOWEL / SOLVE hand cards: game_jsons/lucky_letters_cards.json
KEY_HIT = "#6aaa64"      # keyboard: a called letter that is in the puzzle
KEY_MISS = "#3A3A3C"     # keyboard: a called letter that is not
IMAGE_ROW_HEIGHT = 170   # room for the keyboard (validator KEYBOARD_ROW_HEIGHT)
BOT_MODEL = "deepseek/deepseek-v4-pro-0813"   # strong model, used only for the solve (Ankit 2026-10-03)
VISION_MODEL = "xiaomi/mimo-v2.6-flash"       # unused: no bot decision carries an image (DeepSeek is text-only)
# Smart bots ONLY on the solve input (Ankit 2026-10-03). The action choice and the letter pick are plain bot
# moves (random playable card): aiBotContext.enabled False. Earlier all three ran on mimo-flash.
BOT_SOLVE_ONLY = True           # Ankit: give the central board most of the screen
SND_TREASURE = "https://res.cloudinary.com/liars-club/video/upload/audio/treasure.mp3"
SND_IDEA = "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3"
# music while a new board lays out (Ankit 2026-10-03): Caption Contraption's soft_indie, trimmed on the fly to its
# first 25 s with a 3 s fade (eo_25 + e_fade:-3000; checked: 25.08 s, fade audible in the last 2-3 s). The next
# sound (the first turn's reminder) cuts it off.
SND_BOARD_MUSIC = "https://res.cloudinary.com/liars-club/video/upload/eo_25/e_fade:-3000/audio/soft_indie.mp3"


# ---------------------------------------------------------------- selector DSL (Letterbox's)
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
    if "selector" in p:
        if p["selector"] == "getCachedValue" and p["params"][0]["type"] == "preset":
            return C(name, p["params"][0]["value"])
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


def GT(a, b):
    return S("greaterThan", _p(a, "arg1"), _p(b, "arg2"))


def GE(a, b):
    return S("greaterThanOrEqual", _p(a, "arg1"), _p(b, "arg2"))


def IF(cond, then, else_):
    return S("ifElse", _p(cond, "condition"), _p(then, "thenValue"), _p(else_, "elseValue"))


def one_list(p):
    return S("createList", _p(p, "arg1"))


def length(var):
    return S("listLength", C("list", var))


def length_of(sel):
    return S("listLength", X("list", sel))


def contains(list_p, el_p):
    return S("contains", _p(list_p, "list"), _p(el_p, "element"))


def fmt(key, *args):
    return S("formatString", C("format", key), *[dict(a, name="arg%d" % (i + 1)) for i, a in enumerate(args)])


def name_of(p):
    return S("getPlayerNameById", dict(p, name="id"))


def svc(*entries):
    return [{"name": n, "value": v} for n, v in entries]


def act(key, skip=None, preset=None, cached_=None, computed=None, svc_=None, extra=None, cached2=None):
    if cached2:
        cached_ = dict(cached_ or {}, **cached2)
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
    if extra:
        a.update(extra)
    if svc_:
        a["saveValueInCache"] = svc(*svc_)
    return a


def empty(*entries, **kw):
    return act("emptyAction", skip=kw.get("skip"), preset=kw.get("preset"), cached_=kw.get("cached_"),
               computed=kw.get("computed"), svc_=list(entries) if entries else None)


def each_entry(*entries):
    """One emptyAction per cache entry, in order (see Turn setup)."""
    return [empty(e) for e in entries]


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


def score_entry(list_ref, key, value_param, second=False):
    keys = ["list", key] + (["secondScore"] if second else [])
    values = [list_ref, value_param] + ([P("arg3", True)] if second else [])
    return S("createDict", P("keys", keys), X("values", S("createList", *values)))


def update_score(entries, skip=None):
    a = {"key": "updateScore"}
    if skip is not None:
        a["skipCondition"] = skip
    a["payload"] = {"computed": {"scores": S("createList", *[
        X("arg%d" % (i + 1), e) for i, e in enumerate(entries)])}}
    return a


def connected_duration(actor_var, secs_param):
    """Timed single-actor actions give a disconnected actor 1 s (Emeralds pattern)."""
    return IF(contains(X("", S("allConnectedUsers")), C("", actor_var)), secs_param, P("", 1))


def obj_get(obj, key_param, default_param):
    return S("getCachedObjectValue", P("objectName", obj), dict(key_param, name="value"),
             dict(default_param, name="defaultValue"))


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), dict(key_param, name="fieldName"),
             dict(value_param, name="value"))


def cell(i):
    return "cell_%d" % i


def active_list():
    """The player acting for the active team: its clicker."""
    return one_list(C("", "clicker"))


# ---------------------------------------------------------------- content
def layout_phrase(phrase):
    """Word-wrap the phrase onto ROWS x COLS, centre each line, return the flat
    lowercase layout string (spaces = empty cells)."""
    words = phrase.lower().split()
    lines, cur = [], ""
    for w in words:
        if len(w) > COLS:
            raise SystemExit("word too long for the board: " + phrase)
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= COLS:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > ROWS:
        raise SystemExit("phrase needs more than %d rows: %s" % (ROWS, phrase))
    top = (ROWS - len(lines)) // 2                     # 1 line -> row 1; 2 lines -> rows 0-1; 3 -> all
    grid = [" " * COLS] * ROWS
    for r, line in enumerate(lines):
        left = (COLS - len(line)) // 2
        grid[top + r] = (" " * left + line).ljust(COLS)
    flat = "".join(grid)
    assert len(flat) == CELLS
    return flat


def category_row(label):
    """The category centred on the board's top row: one tile suffix per column (" " = empty cell)."""
    text = label.lower()
    if len(text) > COLS:
        raise SystemExit("category too long for the %d-column category row: %s" % (COLS, label))
    left = (COLS - len(text)) // 2
    row = list(" " * left + text + " " * (COLS - left - len(text)))
    return [CAT_TILE.get(c, c) for c in row]


def head(i):
    return "head_%d" % i


def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    out, seen = [], set()
    for it in items:
        phrase = " ".join(it["phrase"].strip().upper().split())
        cat = it["category"].strip()
        if not all(c == " " or "A" <= c <= "Z" for c in phrase):
            print("  skipped (not A-Z + spaces):", phrase)
            continue
        if phrase in seen:
            print("  dup skipped:", phrase)
            continue
        if cat not in CATEGORY_KEYS:
            raise SystemExit("unknown category %r (add a tile in gen_lucky_letters_assets.py)" % cat)
        seen.add(phrase)
        out.append({"category": cat, "cat": CATEGORY_KEYS[cat], "phrase": phrase, "layout": layout_phrase(phrase)})
    print("  %d puzzles" % len(out))
    if len(out) < 20:
        raise SystemExit("bank too small")
    return out


def wheel_list():
    out = []
    for k in WHEEL_KEYS:
        # (field is `id`, not `key`: the validator reads any {"key": ...} dict as an action)
        if k == "bankrupt":
            out.append({"id": k, "kind": "bankrupt", "value": 0, "label": "BANKRUPT"})
        elif k == "loseturn":
            out.append({"id": k, "kind": "loseturn", "value": 0, "label": "LOSE A TURN"})
        else:
            out.append({"id": k, "kind": "cash", "value": int(k), "label": k})
    return out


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
    arg2 = header["params"][2]["value"]
    arg2["params"][1] = C("thenValue", "winsWord")
    arg2["params"][2] = C("elseValue", "shareWinWord")
    return v


# ---------------------------------------------------------------- strings
def build_strings(bank, own_base, letterbox_base):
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
        "welcomeHeader": "Welcome to Lucky Letters!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Lucky Letters!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Lucky Letters",
        "tut1Text": "You play in <b>teams</b> (up to four), each with its own colour. A hidden phrase sits on the board as face-down tiles, with its <b>category</b> spelled out in gold across the top. Teams take turns trying to uncover it. Solve it and your team banks everything it earned on that puzzle.",
        "tut2Header": "Your turn: spin, buy or solve",
        "tut2Text": "Each team has one <b>clicker</b>, chosen at the start. On your team's turn your team moves to the top of the screen and the clicker gets three cards: <b>SPIN</b> the wheel, buy a <b>VOWEL</b> for $250, or <b>SOLVE</b> the puzzle - talk it over, then the clicker plays one.",
        "tut3Header": "Spinning",
        "tut3Text": "A spin lands on a value from $100 to $900 - then the clicker picks ONE <b>consonant</b> on the keyboard. Letters already called are colored and can't be picked again: green if they are in the phrase, gray if not. Every copy of it in the phrase flips over and pays that value each, into your team's bank for this puzzle. Then it is your turn again: spin, buy or solve.",
        "tut4Header": "Losing the turn",
        "tut4Text": "The turn passes to the next team if your letter is not in the phrase. Two wedges hurt: <b>BANKRUPT</b> wipes your team's bank for this puzzle, <b>LOSE A TURN</b> just passes. A wrong solve passes too.",
        "tut5Header": "Vowels",
        "tut5Text": "A E I O U are never paid for - your team <b>buys</b> them for $250 from its bank when it needs them. A vowel that is in the phrase keeps your turn, one that is not passes it.",
        "tut6Header": "Solving and winning",
        "tut6Text": "To solve, your whole team goes into a breakout room to agree on the phrase, and the clicker types it on the keyboard while the team watches - letters already shown not to be in the phrase can't be pressed. Solving banks your team's puzzle bank into its <b>score</b> - at least 500. Every other team's bank is lost. Each puzzle is a round: after every round the host decides whether to keep playing, and whether to keep or reset the scores.",
        # round / puzzle flow
        "fmtRoundClip": "Lucky Letters - round ($1)",
        "fmtPuzzleHeader": "Round ($1): ($2)",
        "fmtPuzzleText": "($1) letters in ($2) word(s). <b>($3)</b> goes first.",
        # the decision
        "fmtDecideQuestion": "Category: ($3). ($1), play ($4)'s card.",
        # teams + clickers
        "teamNames": {t: "Team " + n for t, n, _ in TEAMS},
        "clickerTitle": "Your team's clicker",
        "fmtWhoClicker": "($1), who wants to be the clicker? They play your team's cards.",
        "meTargets": ["ME!"],
        "meOptions": {"ME!": opt(like, "green")},
        "fmtClickerLine": "($1)'s clicker: ($2)",
        # spin cards
        "fmtSpinHeader": "($1) spins... ($2)!",
        "fmtSpinCashText": "Pick a consonant - each one in the puzzle pays <b>$($1)</b>.",
        "fmtBankruptText": "<b>($1)</b> loses a bank of $($2). Over to <b>($3)</b>.",
        "fmtLoseTurnText": "No letter this time. Over to <b>($1)</b>.",
        # the letter keyboard + solving
        "fmtConsonantPick": "($1): $($2) per letter! Pick a consonant. Category: ($3).",
        "fmtVowelPick": "($1): $250 paid. Pick a vowel. Category: ($2).",
        "consonantKeysTitle": "Pick a consonant",
        "vowelKeysTitle": "Pick a vowel",
        "botActionSummary": "Lucky Letters is Wheel of Fortune, played in teams; you are your team's clicker. SPIN then call a consonant to earn money for the team, VOWEL buys a vowel for $250 from the team's bank, SOLVE sends the team to type the whole phrase (a wrong solve passes the turn).",
        "fmtBotActionGoal": "Category: ($1). The phrase, one symbol per letter, / between words: ($2). Team bank: $($3). Play SOLVE only if the board makes the phrase clear; VOWEL if the board is short on vowels and you can afford it; otherwise SPIN. Decide quickly: do not list options or explain.",
        "botLetterSummary": "Lucky Letters is Wheel of Fortune. Only letters not yet called can be pressed on the keyboard; the goal shows the category and the board (unknown letters as _).",
        "fmtBotLetterGoal": "Category: ($1). Board: ($2). Type the letter most likely to be in the phrase (consonants: R S T L N C D M H G first). Decide quickly: do not list options or explain.",
        "solveTitle": "Solve the puzzle",
        "botSolveSummary": "Lucky Letters is Wheel of Fortune. You are solving the hidden phrase. Every letter that has been called is already shown in place, so each hidden letter is one that has NOT been called yet.",
        "fmtBotSolveGoal": "Category: ($1). The phrase, one symbol per letter, / between words: ($2). Each _ is a hidden letter, and every hidden letter is one of: ($3). Find the common phrase belonging to the category that fits exactly - the same number of words, the same word lengths, every shown letter in its place, hidden letters only from that list. Type only the phrase.",
        "fmtSolveQuestion": "Category: ($1). Board: ($2). Agree on the whole phrase - the clicker types it.",
        "solveRoomIndicator": "\U0001F4AD",
        # letter outcomes
        "fmtHitHeader": "($1) - ($2) of them!",
        "fmtHitOneHeader": "($1) - there is one!",
        "fmtHitText": "<b>($1)</b> banks $($2) and keeps the turn.",
        "fmtVowelHitText": "Vowel bought. <b>($1)</b> keeps the turn.",
        "fmtMissHeader": "No ($1) in the puzzle",
        "fmtRepeatHeader": "($1) was already called",
        "fmtBadHeader": "\"($1)\" is not a ($2)",
        "consonantWord": "consonant",
        "vowelWord": "vowel",
        "fmtNoLetterHeader": "No letter from ($1)",
        "fmtPassText": "Over to <b>($1)</b>.",
        # solve outcomes
        "fmtSolvedHeader": "($1) solved it: ($2)!",
        "fmtSolvedText": "<b>($1)</b> banks <b>($2) points</b> (puzzle bank $($3), minimum ($4)). Everyone else's bank is gone.",
        "fmtWrongSolveHeader": "\"($1)\" is not it",
        "fmtNoSolveHeader": "No answer from ($1)",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another round?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(like, "green"),
            "Reset scores": opt(like, "blue"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        "fmtWinnerLine": "($1) ($2)!",
        "winsWord": "wins",
        "shareWinWord": "share the win",
        # score displays
        "bankFormat": "$($1)",
        "noneYet": "none yet",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        # Board tiles are OPAQUE "ringed" tiles (2026-11-26, player feedback): the board createCards carry
        # background #14213D, which showed through the transparent edges of Letterbox's g_<x> and our ct_<x> as
        # navy blocks. rg_<x> = Letterbox's green on the blue hidden tile, rc_<x> = gold on the gray empty slot,
        # both on the cell's white (gen_lucky_letters_assets.py ringed()).
        "fmtLetterTileUrl": own_base + "/rg_($1).png",
        "fmtOwnTileUrl": own_base + "/($1).png",
        # the category row: one tile suffix per column
        "fmtCatTileUrl": own_base + "/rc_($1).png",
        "catRows": {key: category_row(label) for label, key in CATEGORY_KEYS.items()},
        # content
        "puzzleBank": bank,
        "teamPlan": TEAM_PLAN,
    }


# ---------------------------------------------------------------- pieces
def draw_puzzle_entries():
    """Take the next puzzle from the shuffled pool; refill from the bank when dry."""
    return [
        ("pool", IF(EQ(X("", length("pool")), P("", 0)),
                    X("", S("shuffleList", C("list", "puzzleBank"))),
                    C("", "pool"))),
        ("puzzle", S("selectElement", C("list", "pool"), P("index", 0))),
        ("pool", S("sublist", C("list", "pool"), P("start", 1), X("end", length("pool")))),
        ("category", S("getObjectField", C("obj", "puzzle"), P("field", "category"))),
        ("categoryKey", S("getObjectField", C("obj", "puzzle"), P("field", "cat"))),
        ("phrase", S("getObjectField", C("obj", "puzzle"), P("field", "phrase"))),
        ("layout", S("getObjectField", C("obj", "puzzle"), P("field", "layout"))),
        ("phraseLower", S("toLowerCase", C("text", "phrase"))),
        ("phraseAll", S("stringToList", C("text", "phraseLower"))),
        ("phraseChars", S("listsSubtract", C("list1", "phraseAll"), P("list2", [" "]))),
        ("phraseLetters", S("unique", C("list", "phraseChars"))),
        ("phraseKey", S("listToString", C("list", "phraseChars"))),
        ("letterCount", length("phraseChars")),
        ("wordCount", S("inc", X("arg", S("subtract", X("arg1", length("phraseAll")), X("arg2", length("phraseChars")))))),
        *[("L%d" % i, S("substring", C("text", "layout"), P("start", i), P("end", i + 1))) for i in range(CELLS)],
        *[("P%d" % i, S("substring", C("text", "phraseLower"), P("start", i), P("end", i + 1))) for i in range(26)],
        ("catRow", S("getObjectField", C("obj", "catRows"), C("field", "categoryKey"))),
        *[("K%d" % i, S("selectElement", C("list", "catRow"), P("index", i))) for i in range(COLS)],
    ]


LIST_CHUNK = 9   # createList arity proven in live games tops out at 12 (Dodgeball)


def chunked_list(items):
    """createList over many items, as concat of createLists of <= LIST_CHUNK args each. A single 26-arg
    createList in Turn setup is the prime suspect for the 2026-10-02 freeze before the first action card."""
    chunks = [items[i:i + LIST_CHUNK] for i in range(0, len(items), LIST_CHUNK)]
    return S("concat", *[X("list%d" % (c + 1), S("createList", *[X("arg%d" % (j + 1), it) for j, it in enumerate(chunk)]))
                         for c, chunk in enumerate(chunks)])


def bot_pattern():
    """'_ _ L _ S S _ _ _ / _ _ / _ _ S _ _ _ S _' for the solving bot: one symbol per letter, / between words."""
    return S("listToString",
             X("list", chunked_list([
                 IF(EQ(C("", "P%d" % i), P("", "")), P("", ""),
                    X("", IF(EQ(C("", "P%d" % i), P("", " ")), P("", "/"),
                             X("", IF(contains(C("", "called"), C("", "P%d" % i)),
                                      X("", S("toUpperCase", C("text", "P%d" % i))),
                                      P("", "_"))))))
                 for i in range(26)])),
             P("delimiter", " "))


def board_display():
    """'_ E _ _ E R   L A _ E' from the phrase characters and the called letters."""
    return S("listToString",
             X("list", chunked_list([
                 IF(contains(C("", "called"), C("", "P%d" % i)),
                    X("", S("toUpperCase", C("text", "P%d" % i))),
                    X("", IF(EQ(C("", "P%d" % i), P("", " ")), P("", " "),
                             X("", IF(EQ(C("", "P%d" % i), P("", "")), P("", ""), P("", "_"))))))
                 for i in range(26)])),
             P("delimiter", " "))


def image_card(deck, alias_param, url_key, skip=None):
    """A face-up image card (cardImage URL built from a strings url template)."""
    return act("createCard", skip=skip, preset={"deck": deck, "ratio": 1, "background": BG, "facedown": False},
               computed={"cardImage": S("formatString", C("format", url_key), dict(alias_param, name="arg1"))})


def lay_board():
    """Per cell: create the letter tile straight into its cell FACE-DOWN (Liar's Dice pattern) - one action per
    tile, so the board fills twice as fast as the old create-in-stage-then-move pair (Ankit 2026-10-22)."""
    return [act("createCard", skip=EQ(C("", "L%d" % i), P("", " ")),
                preset={"deck": cell(i), "ratio": 1, "background": BG, "facedown": True},
                computed={"cardImage": S("formatString", C("format", "fmtLetterTileUrl"), C("arg1", "L%d" % i))})
            for i in range(CELLS)]


def lay_category_row():
    """The category across the top row, face up: each gold tile is created straight into its deck."""
    return [act("createCard", skip=EQ(C("", "K%d" % i), P("", " ")),
                preset={"deck": head(i), "ratio": 1, "background": BG, "facedown": False},
                computed={"cardImage": S("formatString", C("format", "fmtCatTileUrl"), C("arg1", "K%d" % i))})
            for i in range(COLS)]


def clear_board():
    # runs before the next puzzle is drawn, so L<i> / K<i> still describe the board being cleared
    return [act("moveCards", skip=EQ(C("", "L%d" % i), P("", " ")),
                preset={"type": "deck", "from": cell(i), "to": "discard"})
            for i in range(CELLS)] + \
           [act("moveCards", skip=EQ(C("", "K%d" % i), P("", " ")),
                preset={"type": "deck", "from": head(i), "to": "discard"})
            for i in range(COLS)]


def reveal_flips():
    return [act("flipOverTopCard", skip=NOT(contains(C("", "toReveal"), C("", "L%d" % i))),
                preset={"deck": cell(i), "delay": FLIP_DELAY})
            for i in range(CELLS)]


def sound(alias, to_var="players"):
    return {"preset": {"sounds.list": ["soundboard." + alias], "sounds.waitForSoundEnd": False},
            "cached_": {"playList.0": to_var}}


# ---------------------------------------------------------------- build
def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit
    own_base = assets["back"].rsplit("/", 1)[0]
    letterbox_base = assets["_letterbox_tiles"]

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "roleConfirmation": False,
        "minPlayers": 2,
        "maxPlayers": MAX_PLAYERS,
        "preferredPlayersQnt": [3, 4, 5, 6],
        "timePerRound": 5,
        "notChangeLayoutAfterGame": True,
        # one role per team; rolesPreset fills the teams at game start
        "teams": {t: {"id": t, "name": "Team " + n, "description": "Team %s: spin, buy and solve together." % n,
                      "color": col, "roles": [t]} for t, n, col in TEAMS},
        "roles": [{"roleInfo": {"id": t, "name": "Team " + n, "description": "You're on Team %s - solve together!" % n,
                                "avatar": assets["avatar"], "team": t, "prefix": ""}, "isRequired": False}
                  for t, n, _ in TEAMS],
        "rolesPreset": roles_preset(),
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "winner": {"url": WINNER_GIF},
            "back": {"url": assets["back"]},
            "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
            **{"wedge_%s" % k: {"url": assets["wedge_%s" % k]} for k in sorted(set(WHEEL_KEYS))},
            **{"cat_%s" % k: {"url": assets["cat_%s" % k]} for k in sorted(CATEGORY_KEYS.values())},
        },
        "animations": {
            "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/lucky_letters/winner.json",
            # one per action, on the actor's camera, with its sound at the same moment
            "spin": "https://res.cloudinary.com/liars-club/raw/upload/animations/lucky_letters/spin.json",
            "vowel": "https://res.cloudinary.com/liars-club/raw/upload/animations/lucky_letters/vowel.json",
            "solve": "https://res.cloudinary.com/liars-club/raw/upload/animations/lucky_letters/solve.json",
        },
        "soundboard": {"default": {
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp3",
            "gong": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/gong.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            # softer than the old drum roll (players found it jarring, 2026-10-02): CC0 freesound 398235 by pooky1,
            # "Wheel Spin Click Slow Down", trimmed and normalised to -20 LUFS
            "wheel": "https://res.cloudinary.com/liars-club/video/upload/audio/lucky_letters/wheel_spin.mp3",
            "treasure": SND_TREASURE,
            "idea": SND_IDEA,
            "board_music": SND_BOARD_MUSIC,
        }},
        "strings": {"Default": build_strings(bank, own_base, letterbox_base)},
        "aiBotModel": BOT_MODEL,
        "aiBotVisionModel": VISION_MODEL,
    }

    # the hand strip uses the central board's own (lightened) image instead of plain white
    board_bg = assets["board"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:E8EDF6/")
    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER, "cardHandBackgroundImage": board_bg}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    # the last player (numPlayers is always recomputed right before this is used)
    last_player = S("selectElement", C("list", "players"), X("index", S("dec", C("arg", "numPlayers"))))
    layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT})
    # whose turn = position, not a border (Ankit 2026-10-02): the acting team moves to the top / left
    turn_layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT},
                      cached_={"top": "activePlayers"},
                      computed={"bottom": S("listsSubtract", C("list1", "players"), C("list2", "activePlayers"))})
    # every team in its own colour, all game (Caption Contraption) - nothing clears these mid-game
    team_highlights = [act("highlightPlayers", preset={"color": col},
                           computed={"listOfPlayers": S("getPlayersFromTeam", P("teamId", t))},
                           skip=EQ(X("", S("listLength", X("list", S("getPlayersFromTeam", P("teamId", t))))), P("", 0)))
                       for t, _, col in TEAMS]
    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
    show_bank = act("showScore", preset={"secondScore": True, "order": "highest"},
                    cached_={"from": "players", "to": "players", "format": "bankFormat"})
    set_bank = lambda list_param, value_param, skip=None: update_score(
        [score_entry(list_param, "score", value_param, second=True)], skip=skip)
    puzzle_done = cached("puzzleDone")
    turn_over = cached("turnOver")
    team_name = lambda team_param: obj_get("teamNames", team_param, P("", "Team"))
    next_idx = S("remainder", X("arg1", S("inc", C("arg", "activeIdx"))), C("arg2", "numTeams"))
    next_name = ("nextName", team_name(X("", S("selectElement", C("list", "teamIds"), X("index", next_idx)))))
    # the teams still in play (a team whose players all left drops out) - the engine's own selector,
    # as in Ankit's trivia nights (Ankit 2026-10-02)
    team_ids = S("getNonEmptyTeamsIds")
    clicker_list = lambda: one_list(C("", "clicker"))
    mode_is = lambda m: EQ(C("", "mode"), P("", m))
    outcome_is = lambda o: EQ(C("", "outcome"), P("", o))

    # ------------------------------------------------------------ beforeLoop
    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("roundNumber", 1),
            ("puzzlesThisRound", 0),
            ("puzzleNumber", 0),
            ("needNewPuzzle", True),
            ("puzzleDone", False),
            ("roundOver", False),
            ("turnOver", False),
            ("solved", False),
            ("hit", False),
            ("validCall", False),
            ("alphabet", ALPHABET),
            ("vowels", VOWELS),
            ("consonants", CONSONANTS),
            ("nonLetters", NON_LETTERS),
            ("wheel", wheel_list()),
            ("pool", S("shuffleList", C("list", "puzzleBank"))),
            ("puzzle", {}),
            ("category", ""),
            ("categoryKey", ""),
            ("phrase", ""),
            ("layout", " " * CELLS),
            ("phraseLower", ""),
            ("phraseAll", []),
            ("phraseChars", []),
            ("phraseLetters", []),
            ("phraseKey", ""),
            ("wordCount", 0),
            *[("L%d" % i, " ") for i in range(CELLS)],
            *[("K%d" % i, " ") for i in range(COLS)],
            ("catRow", []),
            *[("P%d" % i, "") for i in range(26)],
            ("called", []),
            ("calledUpper", []),
            ("toReveal", []),
            ("banks", {}),
            ("bank", 0),
            ("newBank", 0),
            ("vowelsLeft", 0),
            ("canBuy", False),
            ("allShown", False),
            ("options", ["act_spin", "act_solve"]),
            ("blockedActions", []),
            ("consonantsLeft", 0),
            ("canSpin", True),
            ("letterChoices", []),
            ("letterCount", 0),
            ("defaultDeck", "act_spin"),
            ("choice", ""),
            ("mode", ""),
            ("outcome", ""),
            ("wedgeObj", {}),
            ("wedgeKey", ""),
            ("wedgeKind", ""),
            ("wedgeLabel", ""),
            ("spinValue", 0),
            ("isCash", False),
            ("isBankrupt", False),
            ("typed", ""),
            ("typedUpper", ""),
            ("typedLen", 0),
            ("letter", ""),
            ("letterUpper", ""),
            ("isRepeat", False),
            ("isRightKind", False),
            ("count", 0),
            ("earn", 0),
            ("guessChars", []),
            ("guessKey", ""),
            ("prize", 0),
            ("boardDisplay", ""),
            ("botPattern", ""),
            ("calledDisplay", ""),
            ("activeName", ""),
            ("nextName", ""),
            ("teamIds", team_ids),
            ("numTeams", length("teamIds")),
            ("clickers", {}),
            ("teamScores", {}),
            ("active", ""),
            ("activePlayers", []),
            ("activeName", ""),
            ("clicker", ""),
            ("clickerName", ""),
            # starterIdx parks on -1 so the first puzzle starts with the first team
            ("starterIdx", -1),
            ("activeIdx", 0),
            ("ctPlayers", []),
            ("ctClicker", ""),
            # joiner team re-plan (turnSpectatorToPlayerActions)
            ("oldTeamIds", []),
            ("joinPool", []),
            *[("tg_" + t, []) for t in TEAM_IDS],
            *[("tx_" + t, []) for t in TEAM_IDS],
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        act("orderByTeam"),   # cameras grouped by team
        layout,
        *team_highlights,
        # the strip under the board: the clicker's action cards, and the letter keyboard (a little taller)
        act("setImagesRow", preset={"maxHeight": IMAGE_ROW_HEIGHT, "images": ["transparent"]}),
        act("showAllPlayersHands"),
        show_score,
        show_bank,
    ]

    # ------------------------------------------------------------ loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 12, "image": "wedge_500"}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 12, "image": "wedge_bankrupt"}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut6Header", "text": "tut6Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    first_iteration = GT(C("", "gameLoopIndex"), P("", 0))
    # at the start of every round, before the board: each team WITHOUT a clicker on it picks one - first press of
    # "ME!" wins (Fishbowl's vote); a one-player team's player is its clicker. That's every team in round 1, then a
    # team the between-rounds re-plan created or whose clicker moved or left (Ankit 2026-10-04).
    ct_vote_skip = OR(NOT(C("arg", "ctNeeds")), S("lessThan", X("arg1", length("ctPlayers")), P("arg2", 2)))
    pick_clickers = group("Pick clickers", [
        *each_entry(("ct", S("selectElement", C("list", "teamIds"), C("index", "repeatIndex"))),
                    ("ctPlayers", S("intersect", X("list1", S("getPlayersFromTeam", C("teamId", "ct"))), C("list2", "players"))),
                    ("ctName", team_name(C("", "ct"))),
                    ("ctOld", obj_get("clickers", C("", "ct"), P("", ""))),
                    ("ctNeeds", NOT(contains(C("", "ctPlayers"), C("", "ctOld")))),
                    ("ctClicker", IF(cached("ctNeeds"), X("", S("selectElement", C("list", "ctPlayers"), P("index", 0))),
                                     C("", "ctOld")))),
        # the team being asked hears the reminder (its own emptyAction, like every sound here)
        empty(skip=ct_vote_skip,
              preset={"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
              cached_={"playList.0": "ctPlayers"}),
        # untimed (Ankit 2026-10-02): no duration - the team takes as long as it needs
        act("createVote", skip=ct_vote_skip,
            preset={"type": "target_poll", "terminationCondition": "get_needed_votes", "neededVotes": 1,
                    "showResultInRealTime": True, "showResultDuration": 1},
            cached_={"actors": "ctPlayers", "title": "clickerTitle", "targets": "meTargets",
                     "pollVoteTargetsOptions": "meOptions"},
            computed={"question": fmt("fmtWhoClicker", C("", "ctName"))},
            svc_=[("ctVoters", cached("lastActionResult.answersVoters")),
                  ("ctClicker", S("selectElement",
                                  X("list", S("getCachedObjectValue", P("objectName", "ctVoters"), C("value", "meTargets.0"),
                                              X("defaultValue", S("randomElementsList", P("length", 1), C("list", "ctPlayers"))))),
                                  P("index", 0)))]),
        empty(("clickers", obj_set("clickers", C("", "ct"), C("", "ctClicker"))), skip=NOT(C("arg", "ctNeeds"))),
        notif(preset={"duration": 1, "isAnnounceOnly": True}, cached_={"to": "players"},
              computed={"header": fmt("fmtClickerLine", C("", "ctName"), X("", name_of(C("", "ctClicker"))))},
              skip=NOT(C("arg", "ctNeeds"))),
    ], repeat={"qnt": cached("numTeams")})
    cells = [cell(i) for i in range(CELLS)]
    heads = [head(i) for i in range(COLS)]
    create_board = group("Create board", [
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": True, "counter": False,
                                          "cardback": "back", "emptyImage": assets["space"]})
          for d in cells],
        # the category row: face-up gold tiles
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                          "emptyImage": assets["space"]})
          for d in heads],
        act("createCustomDeck", preset={"name": "discard", "public": False, "facedown": True, "counter": False}),
        # the hand cards: the three action cards, played into their own temp deck (letters are on the keyboard)
        act("createDeck", preset={"name": ACTIONS_DECK, "set": "actions", "customName": "actionPile"}),
        act("createCustomDeck", preset={"name": "actionPlayed", "public": True}),
        # once: the category is a tile row now, so the board keeps one plain background (Ankit 2026-10-21 - the
        # per-category backgrounds got covered up on web and looked poor on mobile)
        act("createGenericCardWidget",
            preset={"dimensions": [ROWS + 1, COLS], "decks": heads + cells, "ratio": "1", "backgroundImage": board_bg,
                    "textColor": "black",  # also the grey-box prompt colour, so the board is light
                    "compact": "all"}),  # tiles butt together, square corners; labels/counters on hover
    ], skipCondition=[first_iteration])

    need_puzzle = cached("needNewPuzzle")
    new_round = group("New round", [
        act("startClip", computed={"title": fmt("fmtRoundClip", C("", "roundNumber"))}),
    ], skipCondition=[NOT(need_puzzle), GT(C("", "puzzlesThisRound"), P("", 0))])

    clear_group = group("Clear board", [
        *clear_board(),
    ], skipCondition=[NOT(need_puzzle)])

    new_puzzle = group("New puzzle", [
        empty(
            ("needNewPuzzle", False),
            ("puzzleDone", False),
            ("solved", False),
            ("turnOver", False),
            ("outcome", ""),
            *draw_puzzle_entries(),
            ("called", []),
            ("calledUpper", []),
            ("toReveal", []),
            ("puzzleNumber", S("inc", C("arg", "puzzleNumber"))),
            ("starterIdx", S("remainder", X("arg1", S("inc", C("arg", "starterIdx"))), C("arg2", "numTeams"))),
            ("activeIdx", cached("starterIdx")),
            ("active", S("selectElement", C("list", "teamIds"), C("index", "activeIdx"))),
            ("activeName", team_name(C("", "active"))),
            ("banks", S("createDict", C("keys", "teamIds"),
                        X("values", S("createItemList", C("length", "numTeams"), P("item", 0))))),
            ("wedgeKey", ""),
        ),
        # music while the face-down board lays out; no wait, so the board keeps loading under it
        empty(preset={"sounds.list": ["soundboard.board_music"], "sounds.waitForSoundEnd": False},
              cached_={"playList.0": "players"}),
        set_bank(C("arg1", "players"), P("arg2", 0)),
        # the category stays on screen all puzzle (Ankit 2026-10-05: players forget it), now as the top tile row
        *lay_category_row(),
        *lay_board(),
        # the category is announced here (it isn't on the board), with its tile as the picture
        notif(preset={"duration": 6}, cached_={"to": "players"},
              computed={"header": fmt("fmtPuzzleHeader", C("", "roundNumber"), C("", "category")),
                        "text": fmt("fmtPuzzleText", C("", "letterCount"), C("", "wordCount"), C("", "activeName")),
                        "image": S("formatString", P("format", "cat_($1)"), C("arg1", "categoryKey"))}),
    ], skipCondition=[NOT(need_puzzle)])

    # ONE emptyAction PER ENTRY (Ankit 2026-10-02): as a single 25-entry emptyAction this hung silently on prod -
    # the game never reached the first action card, no red error. Split one-per-entry it runs (staging debug
    # build). Cause not pinned down; the action re-wrote clicker and canBuy from their own earlier values.
    turn_setup = group("Turn setup", [
        *each_entry(
            ("turnOver", False),
            ("hit", False),
            ("mode", ""),
            ("outcome", ""),
            ("toReveal", []),
            ("active", S("selectElement", C("list", "teamIds"), C("index", "activeIdx"))),
            ("activeName", team_name(C("", "active"))),
            ("activePlayers", S("getPlayersFromTeam", C("teamId", "active"))),
            ("clicker", obj_get("clickers", C("", "active"), C("", "activePlayers.0"))),
            ("clickerName", name_of(C("", "clicker"))),
            ("bank", obj_get("banks", C("", "active"), P("", 0))),
            ("vowelsLeft", length_of(S("listsSubtract", C("list1", "vowels"), C("list2", "called")))),
            ("canBuy", AND(GE(C("", "bank"), P("", VOWEL_COST)), GT(C("", "vowelsLeft"), P("", 0)))),
            ("allShown", EQ(X("", length_of(S("listsSubtract", C("list1", "phraseLetters"), C("list2", "called")))), P("", 0))),
            ("consonantsLeft", length_of(S("listsSubtract", C("list1", "consonants"), C("list2", "called")))),
            ("canSpin", AND(NOT(C("arg", "allShown")), GT(C("", "consonantsLeft"), P("", 0)))),
            ("canBuy", AND(cached("canBuy"), NOT(C("arg", "allShown")))),
            ("blockedActions", S("concat",
                                 X("list1", IF(cached("canSpin"), P("", []), P("", ["act_spin"]))),
                                 X("list2", IF(cached("canBuy"), P("", []), P("", ["act_vowel"]))))),
            ("options", S("listsSubtract", P("list1", ACTION_CARDS), C("list2", "blockedActions"))),
            # the timeout default (and the guard for a random postHandler pick): spin if it can, else solve
            ("defaultDeck", IF(cached("canSpin"), P("", "act_spin"), P("", "act_solve"))),
            ("boardDisplay", board_display()),
            ("botPattern", bot_pattern()),   # the bots' view of the board, for the action and solve goals
            ("calledDisplay", IF(EQ(X("", length("calledUpper")), P("", 0)), C("", "noneYet"),
                                 X("", S("listToString", C("list", "calledUpper"), P("delimiter", " "))))),
        ),
        turn_layout,
        # everyone sees the clicker's action cards
        act("showAllPlayersHands"),
    ], skipCondition=[puzzle_done])

    first_played = lambda field: S("getCardField", X("cardId", S("selectElement", C("list", "lastActionResult.cards"),
                                                                P("index", 0))), P("field", field))
    choose = group("Spin, vowel or solve", [
        act("dealDeck", preset={"deck": "actionPile", "qnt": len(ACTION_CARDS), "sortBy": "rank", "order": "asc"},
            computed={"targets": active_list()}),
        act("playCards",
            # no smart bots here (Ankit 2026-10-03): only the solve uses the model
            # "availableCards" switches the playable filter on - without it every card in the hand is playable
            preset={"minCards": 1, "maxCards": 1, "oneClick": True, "target": "actionPlayed", "playable": "availableCards",
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                    "aiBotContext.enabled": not BOT_SOLVE_ONLY},
            # only the allowed action cards are playable (SPIN / VOWEL can be blocked)
            cached_={"actor": "clicker", "playableInclude.cards": "options",
                     "aiBotContext.summary": "botActionSummary"},
            computed={
                "playList.0": active_list(),
                "notification": fmt("fmtDecideQuestion", C("", "clickerName"), C("", "bank"), C("", "category"),
                                    C("", "activeName")),
                "duration": connected_duration("clicker", P("", DECIDE_SECONDS)),
                "aiBotContext.goal": fmt("fmtBotActionGoal", C("", "category"), C("", "botPattern"), C("", "bank")),
            },
            extra={"postHandler": {"handler": "playOneRandomCard", "params": []}},
            svc_=[("choice", first_played("name")),
                  # a timeout's random pick can be an unplayable card: fall back to the default
                  ("choice", IF(contains(C("", "options"), C("", "choice")), C("", "choice"), C("", "defaultDeck")))]),
        act("recallCards", preset={"deck": "actionPile", "type": "action"}, computed={"targets": active_list()}),
        act("moveCards", preset={"type": "deck", "from": "actionPlayed", "to": "actionPile"}),
    ], skipCondition=[puzzle_done])

    spin = group("Spin", [
        empty(
            ("wedgeObj", S("randomElement", C("list", "wheel"))),
            ("wedgeKey", S("getObjectField", C("obj", "wedgeObj"), P("field", "id"))),
            ("wedgeKind", S("getObjectField", C("obj", "wedgeObj"), P("field", "kind"))),
            ("wedgeLabel", S("getObjectField", C("obj", "wedgeObj"), P("field", "label"))),
            ("spinValue", S("getObjectField", C("obj", "wedgeObj"), P("field", "value"))),
            ("isCash", EQ(C("", "wedgeKind"), P("", "cash"))),
            ("isBankrupt", EQ(C("", "wedgeKind"), P("", "bankrupt"))),
            ("turnOver", NOT(C("arg", "isCash"))),
            ("outcome", cached("wedgeKind")),
            ("mode", "consonant"),
            ("newBank", IF(cached("isBankrupt"), P("", 0), C("", "bank"))),
            ("banks", obj_set("banks", C("", "active"), C("", "newBank"))),
            next_name,
        ),
        # animation delays = the sound's length, rounded, 1-3 s (review_patterns moves each sound onto its own
        # emptyAction just before the animation): wheel 2.75 s -> 3, treasure 4.46 -> 3, idea 1.88 -> 2, clap 2.43 -> 2
        act("animateBox", preset={"animation": "spin", "delay": 3, "sounds.list": ["soundboard.wheel"], "sounds.waitForSoundEnd": False},
            cached_={"playList.0": "players"}, computed={"userIds": active_list()}),
        set_bank(C("arg1", "activePlayers"), C("arg2", "newBank"), skip=NOT(C("arg", "isBankrupt"))),
        # a cash wedge is announce-only and brief (you pick a letter either way); BANKRUPT and LOSE A TURN
        # pop up for everyone for 3 s so the room sees why the turn passed (Ankit 2026-10-05)
        notif(preset={"sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players", "isAnnounceOnly": "isCash"},
              computed={"duration": IF(cached("isCash"), P("", WEDGE_CARD_SECONDS), P("", WEDGE_PENALTY_SECONDS)),
                        "header": fmt("fmtSpinHeader", C("", "activeName"), C("", "wedgeLabel")),
                        "text": IF(cached("isCash"), X("", fmt("fmtSpinCashText", C("", "spinValue"))),
                                   X("", IF(cached("isBankrupt"),
                                            X("", fmt("fmtBankruptText", C("", "activeName"), C("", "bank"), C("", "nextName"))),
                                            X("", fmt("fmtLoseTurnText", C("", "nextName")))))),
                        "image": S("formatString", P("format", "wedge_($1)"), C("arg1", "wedgeKey")),
                        "sounds.list": IF(cached("isCash"), P("", []),
                                          X("", IF(cached("isBankrupt"), P("", ["soundboard.failure"]), P("", ["soundboard.gong"]))))}),
    ], skipCondition=[puzzle_done, S("notEqual", C("arg1", "choice"), P("arg2", "act_spin"))])

    buy_vowel = group("Buy a vowel", [
        empty(
            ("mode", "vowel"),
            ("newBank", S("subtract", C("arg1", "bank"), P("arg2", VOWEL_COST))),
            ("bank", cached("newBank")),
            ("banks", obj_set("banks", C("", "active"), C("", "newBank"))),
        ),
        set_bank(C("arg1", "activePlayers"), C("arg2", "newBank")),
        act("animateBox", preset={"animation": "vowel", "delay": 3, "sounds.list": ["soundboard.treasure"], "sounds.waitForSoundEnd": False},
            cached_={"playList.0": "players"}, computed={"userIds": active_list()}),
    ], skipCondition=[puzzle_done, S("notEqual", C("arg1", "choice"), P("arg2", "act_vowel"))])

    solve_chosen = group("Solve chosen", [
        empty(("mode", "solve")),
        act("animateBox", preset={"animation": "solve", "delay": 2, "sounds.list": ["soundboard.idea"], "sounds.waitForSoundEnd": False},
            cached_={"playList.0": "players", "userIds": "activePlayers"}),
    ], skipCondition=[puzzle_done, S("notEqual", C("arg1", "choice"), P("arg2", "act_solve"))])

    is_solve = mode_is("solve")
    is_consonant = mode_is("consonant")
    # the clicker picks on the keyboard: only the letters of the right kind still in play can be pressed; the
    # letters already called are coloured (in the puzzle / not), and the title says which kind is being picked
    pick_letter = group("Pick a letter", [
        empty(
            ("letterChoices", S("listsSubtract", X("list1", IF(is_consonant, C("", "consonants"), C("", "vowels"))),
                                C("list2", "called"))),
            ("keysTitle", IF(is_consonant, C("", "consonantKeysTitle"), C("", "vowelKeysTitle"))),
            ("keysHit", S("intersect", C("list1", "called"), C("list2", "phraseLetters"))),
            ("keysMiss", S("listsSubtract", C("list1", "called"), C("list2", "phraseLetters"))),
            ("keysMap", S("createDict", P("keys", [KEY_HIT, KEY_MISS]),
                          X("values", S("createList", C("arg1", "keysHit"), C("arg2", "keysMiss"))))),
        ),
    ], skipCondition=[puzzle_done, turn_over, is_solve])

    typed_key = S("toLowerCase", X("text", S("selectElement",
                                             X("list", S("append", X("list", S("getObjectValues", C("obj", "lastActionResult"))),
                                                         P("element", ""))),
                                             P("index", 0))))
    play_letter = group("Play a letter", [
        act("createKeyboard",
            preset={"type": "text", "terminationCondition": "get_all_values", "scope": "player",
                    "minLetters": 1, "maxLetters": 1,
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                    "aiBotContext.enabled": not BOT_SOLVE_ONLY},
            cached_={"title": "keysTitle", "clickable": "letterChoices", "backgroundColorMapping": "keysMap",
                     "aiBotContext.summary": "botLetterSummary"},
            computed={
                "actors": clicker_list(),
                # everyone else watches the keyboard
                "viewers": S("listsSubtract", C("list1", "players"), X("list2", clicker_list())),
                "playList.0": active_list(),
                "question": IF(is_consonant, X("", fmt("fmtConsonantPick", C("", "clickerName"), C("", "spinValue"), C("", "category"))),
                               X("", fmt("fmtVowelPick", C("", "clickerName"), C("", "category")))),
                "duration": connected_duration("clicker", P("", LETTER_SECONDS)),
                "aiBotContext.goal": fmt("fmtBotLetterGoal", C("", "category"), C("", "boardDisplay")),
            },
            # a timeout (or a bot pressing anything else) picks a random allowed letter, as the random card did
            svc_=[("typed", typed_key),
                  ("typed", IF(contains(C("", "letterChoices"), C("", "typed")), C("", "typed"),
                               X("", S("randomElement", C("list", "letterChoices"))))),
                  ("typedUpper", S("toUpperCase", C("text", "typed"))),
                  ("typedLen", S("stringLength", C("text", "typed")))]),
    ], skipCondition=[puzzle_done, turn_over, is_solve])

    solo_team = S("lessThan", X("arg1", length("activePlayers")), P("arg2", 2))
    type_group = group("Solve", [
        # the team talks it over in its own breakout room (only for this action)
        act("createConversationGroup", skip=solo_team,
            preset={"video": True, "audio": True, "private": False, "isVideoForAll": False},
            cached_={"members": "activePlayers", "indicator": "solveRoomIndicator"}),
        # the solve keyboard (Ankit 2026-10-21): a letter already shown not to be in the phrase can't be pressed;
        # the called letters keep their colours, and Enter needs exactly the phrase's letter count (spaces free).
        # The clicker types it (scope player); the rest of the team watches the same keyboard.
        empty(("keysHit", S("intersect", C("list1", "called"), C("list2", "phraseLetters"))),
              ("keysMiss", S("listsSubtract", C("list1", "called"), C("list2", "phraseLetters"))),
              ("keysMap", S("createDict", P("keys", [KEY_HIT, KEY_MISS]),
                            X("values", S("createList", C("arg1", "keysHit"), C("arg2", "keysMiss"))))),
              ("solveKeys", S("listsSubtract", C("list1", "alphabet"), C("list2", "keysMiss")))),
        # the solving team on top
        turn_layout,
        act("createKeyboard",
            preset={"type": "text", "terminationCondition": "get_all_values", "scope": "player",
                    "lowerCase": True, "defaultValue": "",
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                    "aiBotContext.enabled": True},
            cached_={"title": "solveTitle", "clickable": "solveKeys", "backgroundColorMapping": "keysMap",
                     "minLetters": "letterCount", "maxLetters": "letterCount",
                     "aiBotContext.summary": "botSolveSummary"},
            computed={"actors": clicker_list(),
                      # the clicker's teammates watch the keyboard while they talk it over
                      "viewers": S("listsSubtract", C("list1", "activePlayers"), X("list2", clicker_list())),
                      "question": fmt("fmtSolveQuestion", C("", "category"), C("", "boardDisplay")),
                      # full time while the clicker (or a bot) is connected, else 1 s - as the letter pick
                      "duration": connected_duration("clicker", P("", SOLVE_SECONDS)),
                      "aiBotContext.goal": fmt("fmtBotSolveGoal", C("", "category"), C("", "botPattern"),
                                               X("", S("toUpperCase", X("text", S("listToString",
                                                   X("list", S("listsSubtract", C("list1", "alphabet"), C("list2", "called"))),
                                                   P("delimiter", " "))))))},
            cached2={"playList.0": "activePlayers"},
            svc_=[("typed", S("toLowerCase", X("text", obj_get("lastActionResult", C("", "clicker"), P("", ""))))),
                  ("typedUpper", S("toUpperCase", C("text", "typed"))),
                  ("typedLen", S("stringLength", C("text", "typed")))]),
        act("destroyConversationGroups", skip=solo_team),
    ], skipCondition=[puzzle_done, turn_over, NOT(is_solve)])

    resolve_letter = group("Resolve letter", [
        empty(
            ("letter", cached("typed")),
            ("letterUpper", cached("typedUpper")),
            ("isRepeat", contains(C("", "called"), C("", "letter"))),
            ("isRightKind", contains(X("", IF(is_consonant, C("", "consonants"), C("", "vowels"))), C("", "letter"))),
            ("count", S("subtract", X("arg1", length("phraseChars")),
                        X("arg2", length_of(S("listsSubtract", C("list1", "phraseChars"), X("list2", one_list(C("", "letter")))))))),
            ("validCall", AND(cached("isRightKind"), NOT(C("arg", "isRepeat")))),
            ("hit", AND(cached("validCall"), GT(C("", "count"), P("", 0)))),
            ("earn", IF(AND(cached("hit"), is_consonant),
                        X("", S("multiply", C("arg1", "spinValue"), C("arg2", "count"))), P("", 0))),
            ("newBank", S("add", C("arg1", "bank"), C("arg2", "earn"))),
            ("bank", cached("newBank")),
            ("banks", obj_set("banks", C("", "active"), C("", "newBank"))),
            # every valid call (hit or miss) is "called": shown in the prompts, a repeat later, a used-up vowel
            ("called", IF(cached("validCall"), X("", S("append", C("list", "called"), C("element", "letter"))), C("", "called"))),
            ("calledUpper", IF(cached("validCall"), X("", S("append", C("list", "calledUpper"), C("element", "letterUpper"))), C("", "calledUpper"))),
            ("toReveal", IF(cached("hit"), X("", one_list(C("", "letter"))), P("", []))),
            ("turnOver", NOT(C("arg", "hit"))),
            ("outcome", IF(cached("hit"), P("", "hit"),
                           X("", IF(EQ(C("", "typedLen"), P("", 0)), P("", "none"),
                                    X("", IF(cached("isRepeat"), P("", "repeat"),
                                             X("", IF(cached("isRightKind"), P("", "miss"), P("", "bad"))))))))),
            next_name,
        ),
        set_bank(C("arg1", "activePlayers"), C("arg2", "newBank"), skip=NOT(C("arg", "hit"))),
    ], skipCondition=[puzzle_done, turn_over, is_solve])

    resolve_solve = group("Resolve solve", [
        empty(
            ("guessChars", S("listsSubtract", X("list1", S("stringToList", C("text", "typed"))), C("list2", "nonLetters"))),
            ("guessKey", S("listToString", C("list", "guessChars"))),
            ("solved", AND(GT(X("", length("guessChars")), P("", 0)), EQ(C("", "guessKey"), C("", "phraseKey")))),
            ("prize", IF(cached("solved"),
                         X("", S("maxValue", X("list", S("createList", C("arg1", "bank"), P("arg2", SOLVE_MIN))))), P("", 0))),
            ("toReveal", IF(cached("solved"), X("", S("listsSubtract", C("list1", "phraseLetters"), C("list2", "called"))), P("", []))),
            ("called", IF(cached("solved"), X("", S("concat", C("list1", "called"), C("list2", "toReveal"))), C("", "called"))),
            ("turnOver", NOT(C("arg", "solved"))),
            ("puzzleDone", cached("solved")),
            ("outcome", IF(cached("solved"), P("", "solved"),
                           X("", IF(EQ(C("", "typedLen"), P("", 0)), P("", "nosolve"), P("", "wrong"))))),
            next_name,
        ),
        update_score([score_entry(C("arg1", "activePlayers"), "delta", C("arg2", "prize"))], skip=NOT(C("arg", "solved"))),
        empty(("teamScores", obj_set("teamScores", C("", "active"),
                                     X("", S("add", X("arg1", obj_get("teamScores", C("", "active"), P("", 0))),
                                                 C("arg2", "prize"))))), skip=NOT(C("arg", "solved"))),
        set_bank(C("arg1", "players"), P("arg2", 0), skip=NOT(C("arg", "solved"))),
    ], skipCondition=[puzzle_done, turn_over, NOT(is_solve)])

    reveal = group("Reveal", [
        *reveal_flips(),
        empty(("toReveal", [])),
    ], skipCondition=[EQ(X("", length("toReveal")), P("", 0))])

    letter_outcomes = ["hit", "miss", "repeat", "bad", "none"]
    letter_outcome = group("Letter outcome", [
        notif(preset={"duration": 4, "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={
                  "header": IF(outcome_is("hit"),
                               X("", IF(EQ(C("", "count"), P("", 1)),
                                        X("", fmt("fmtHitOneHeader", C("", "letterUpper"))),
                                        X("", fmt("fmtHitHeader", C("", "letterUpper"), C("", "count"))))),
                               X("", IF(outcome_is("miss"), X("", fmt("fmtMissHeader", C("", "letterUpper"))),
                                        X("", IF(outcome_is("repeat"), X("", fmt("fmtRepeatHeader", C("", "letterUpper"))),
                                                 X("", IF(outcome_is("none"), X("", fmt("fmtNoLetterHeader", C("", "activeName"))),
                                                          X("", fmt("fmtBadHeader", C("", "typedUpper"),
                                                                    X("", IF(is_consonant, C("", "consonantWord"), C("", "vowelWord")))))))))))),
                  "text": IF(cached("hit"),
                             X("", IF(is_consonant, X("", fmt("fmtHitText", C("", "activeName"), C("", "earn"))),
                                      X("", fmt("fmtVowelHitText", C("", "activeName"))))),
                             X("", fmt("fmtPassText", C("", "nextName")))),
                  "sounds.list": IF(cached("hit"), P("", ["soundboard.success"]), P("", ["soundboard.failure"])),
              }),
    ], skipCondition=[NOT(contains(P("", letter_outcomes), C("", "outcome")))])

    solved_group = group("Solved", [
        act("animateBox", preset={"animation": "winner", "delay": 2}, cached_={"userIds": "activePlayers"}),
        notif(preset={"duration": 7, "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtSolvedHeader", C("", "activeName"), C("", "phrase")),
                        "text": fmt("fmtSolvedText", C("", "activeName"), C("", "prize"), C("", "bank"), P("", SOLVE_MIN))}),
        # a beat after the solve announcement (once review_patterns' clap gap, kept as it is live)
        act("emptyAction", preset={"delay": 2.5}),
    ], skipCondition=[NOT(outcome_is("solved"))])

    wrong_solve = group("Wrong solve", [
        notif(preset={"duration": 4, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": IF(outcome_is("wrong"), X("", fmt("fmtWrongSolveHeader", C("", "typedUpper"))),
                                     X("", fmt("fmtNoSolveHeader", C("", "activeName")))),
                        "text": fmt("fmtPassText", C("", "nextName"))}),
    ], skipCondition=[NOT(contains(P("", ["wrong", "nosolve"]), C("", "outcome")))])

    pass_turn = group("Pass the turn", [
        empty(("activeIdx", next_idx)),
    ], skipCondition=[puzzle_done, NOT(turn_over)])

    puzzle_end = group("Puzzle end", [
        empty(("needNewPuzzle", True),
              ("puzzlesThisRound", S("inc", C("arg", "puzzlesThisRound"))),
              ("roundOver", GE(C("", "puzzlesThisRound"), P("", PUZZLES_PER_ROUND)))),
    ], skipCondition=[NOT(puzzle_done)])

    end_round = group("End round?", [
        act("endClip"),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
        play_again_vote(play_again_ref),
        act("restoreWidget", preset={"id": "GenericCardWidget"}),
    ], skipCondition=[NOT(C("arg", "roundOver"))], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        empty(("teamScores", {})),
    ], skipCondition=[NOT(C("arg", "roundOver")), NOT(C("arg", "reset"))])

    round_end = group("Round end", [
        empty(("roundOver", False), ("puzzlesThisRound", 0),
              ("roundNumber", S("inc", C("arg", "roundNumber"))),
              ("currentMinScore", S("getMinCurrentScore"))),
    ], skipCondition=[NOT(C("arg", "roundOver"))])

    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    # the turns repeat INSIDE one gameLoop pass (Willpower's trick loop) until the puzzle is solved, so one pass =
    # one puzzle = one round. The engine runs spectator<->player transitions whenever a flagged group is reached,
    # even a skipped one, so with "Change players" last, people join or leave only after the play-again vote
    # (Ankit 2026-10-04: never mid-round). This group is never skipped: it is the only exit from the turn loop.
    turn_loop_control = group("Next turn", [empty(("isActionLoop", NOT(puzzle_done)))])
    turns = [turn_setup, choose, spin, buy_vowel, solve_chosen, pick_letter, play_letter, type_group, resolve_letter,
             resolve_solve, reveal, letter_outcome, solved_group, wrong_solve, pass_turn, turn_loop_control]
    loop = [tutorial, pick_clickers, create_board, new_round, clear_group, new_puzzle, turns,
            puzzle_end, end_round, reset_scores, round_end, change_players]

    # ------------------------------------------------------------ transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    fix_pointers = [
        # the teams still in play (the next puzzle starts the turn on them: starterIdx is taken mod numTeams)
        ("teamIds", team_ids),
        ("numTeams", length("teamIds")),
    ]
    # Any roster change RE-PLANS the teams (Ankit 2026-10-04): the teams become what rolesPreset gives for the new
    # player count. A 2-player game that gains a player gets a third team (Green), 4 -> 5 folds Purple into the
    # other three; 3 -> 2 folds the third team away, 5 -> 4 splits back to four solo teams. Fewest moves: each team
    # keeps its first `target` members; the newcomer (if any) and any overflow fill the teams that are short, in
    # team order. (The old smallest-team pick also crashed: ifElse is eager, so selectElement(teamIds, 2) ran with
    # two teams.) Roster changes happen only between rounds (after the play-again vote), so the next puzzle sets
    # the turn, the banks and everyone's letters; individual scores stay with the player, and a team left without
    # its clicker picks a new one at the start of the round (Pick clickers).
    m_ = lambda t: "tm_" + t        # current members still playing (minus the newcomer)
    keep_n = lambda t: "tk_" + t    # how many of them stay
    give_ = lambda t: "tg_" + t     # who joins the team

    def replan_entries(joining):
        """Cache entries that work out tg_<team> (who moves where) for the current roster. Membership is
        'on the team AND in allPlayers', so a leaver (or a spectator still carrying a role) never counts."""
        out = [*roster, ("oldTeamIds", team_ids)]
        if joining:
            out.insert(0, ("newPlayer", cached("waitingSpectator")))
            out.append(("planN", length_of(S("unique", X("list", S("append", C("list", "players"), C("element", "newPlayer")))))))
        else:
            out.append(("planN", cached("numPlayers")))
        out.append(("plan", S("selectElement", C("list", "teamPlan"),
                              X("index", S("minValue", X("list", S("createList", C("arg1", "planN"),
                                                                        P("arg2", len(TEAM_PLAN) - 1))))))))
        for t in TEAM_IDS:
            target = S("getObjectField", C("obj", "plan"), P("field", t))
            members = S("intersect", X("list1", S("getPlayersFromTeam", P("teamId", t))), C("list2", "players"))
            if joining:
                members = S("listsSubtract", X("list1", members), X("list2", one_list(C("", "newPlayer"))))
            out += [(m_(t), members),
                    (keep_n(t), S("minValue", X("list", S("createList", X("arg1", target), X("arg2", length(m_(t)))))))]
        overflow = [S("sublist", C("list", m_(t)), C("start", keep_n(t)), X("end", length(m_(t)))) for t in TEAM_IDS]
        if joining:
            overflow.insert(0, one_list(C("", "newPlayer")))
        out.append(("joinPool", S("concat", *[X("list%d" % (i + 1), o) for i, o in enumerate(overflow)])))
        out += [("poolN", length("joinPool")), ("cursor", 0)]
        for t in TEAM_IDS:
            need = S("subtract", X("arg1", S("getObjectField", C("obj", "plan"), P("field", t))), C("arg2", keep_n(t)))
            out += [
                ("cursorEnd", S("minValue", X("list", S("createList", X("arg1", S("add", C("arg1", "cursor"), X("arg2", need))),
                                                           C("arg2", "poolN"))))),
                (give_(t), S("sublist", C("list", "joinPool"), C("start", "cursor"), C("end", "cursorEnd"))),
                ("cursor", cached("cursorEnd")),
            ]
        return out

    moved_ = lambda t: "tx_" + t    # who joins the team, minus the newcomer

    def apply_replan(joining):
        """Move the players, then re-read the roster and the teams in play. The newcomer's role is set on its own,
        with playerId = newPlayer, as every live game does it; the team lists then move only existing players."""
        out = []
        if joining:
            out.append(act("setRole", cached_={"roleId": "newTeam", "playerId": "newPlayer"}))
        lists = moved_ if joining else give_
        out += [act("setRole", preset={"roleId": t}, cached_={"playerId": lists(t)},
                    skip=EQ(X("", length(lists(t))), P("", 0))) for t in TEAM_IDS]
        out += each_entry(("players", S("allPlayers")), ("numPlayers", length("players")), *fix_pointers)
        return out

    join_entries = replan_entries(True)
    # the newcomer's team, read off the plan (falls back to the first team in play)
    join_entries.append(("newTeam", S("selectElement", C("list", "oldTeamIds"), P("index", 0))))
    join_entries += [("newTeam", IF(contains(C("", give_(t)), C("", "newPlayer")), P("", t), C("", "newTeam"))) for t in TEAM_IDS]
    # joining an existing team = its score; founding a new one = the usual joiner's score, the current minimum
    join_entries.append(("newScore", IF(contains(C("", "oldTeamIds"), C("", "newTeam")),
                                        X("", obj_get("teamScores", C("", "newTeam"), P("", 0))), C("", "currentMinScore"))))
    join_entries.append(("teamScores", obj_set("teamScores", C("", "newTeam"), C("", "newScore"))))
    join_entries += [(moved_(t), S("listsSubtract", C("list1", give_(t)), X("list2", one_list(C("", "newPlayer")))))
                     for t in TEAM_IDS]
    spec_to_player = [
        # one emptyAction per entry (the 25-entry emptyAction hang, see Turn setup)
        *each_entry(*join_entries),
        *apply_replan(True),
        update_score([score_entry(X("arg1", one_list(C("", "newPlayer"))), "score", C("arg2", "newScore"))]),
        show_score,
        show_bank,
        act("showAllPlayersHands"),
        act("orderByTeam"),
        act("removeAllHighlights"),
        *team_highlights,
        layout,   # the next turn puts the acting team on top
    ]
    player_to_spec = [
        # the teams re-plan for the smaller count (a team that falls below the plan is topped up from overflow)
        *each_entry(*replan_entries(False)),
        *apply_replan(False),
        act("orderByTeam"),
        act("removeAllHighlights"),
        *team_highlights,
        layout,
    ]

    game = {
        "gameInitOptions": gio,
        "visualSettings": visual,
        "turnPlayerToSpectatorActions": player_to_spec,
        "turnSpectatorToPlayerActions": spec_to_player,
        "beforeLoopActions": before,
        "gameLoop": loop,
        "playersWinCondition": {
            "gameOverCondition": S("logicalNOT", C("arg", "playAgain")),
            "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore"))),
        },
        "winnersInfo": {"userIds": {"selector": "getPlayersWithMaxScore", "params": []}},
        "postGameActions": [act("removeAllHighlights"), post_game_notification(post_ref), {"key": "endClip"}],
    }
    return game


def drop_spin_gap(game):
    """Remove the bare delay emptyAction review_patterns' sound-gap pass adds to the Spin group (Ankit 2026-10-04:
    no 5.1 s wait after a spin)."""
    def groups(gl):
        for g in gl:
            if isinstance(g, list):
                yield from groups(g)
            else:
                yield g
    for g in groups(game["gameLoop"]):
        if g.get("name") == "Spin":
            before = len(g["actions"])
            g["actions"] = [a for a in g["actions"]
                            if not (a.get("key") == "emptyAction" and set(a) <= {"key", "payload", "skipCondition"}
                                    and list(a.get("payload", {})) == ["preset"] and list(a["payload"]["preset"]) == ["delay"])]
            print("  dropped %d spin gap(s)" % (before - len(g["actions"])))


def main():
    if not os.path.exists(CONTENT):
        raise SystemExit("no bank at %s" % CONTENT)
    print("bank:", os.path.relpath(CONTENT, ROOT))
    bank = load_bank(CONTENT)
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/lucky_letters/gen_lucky_letters_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}
    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {'sound_first': True, 'vertical': True, 'bots': 'lucky_letters'})
    drop_spin_gap(game)
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
