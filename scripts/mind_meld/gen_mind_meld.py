#!/usr/bin/env python3
"""Generate game_jsons/mind_meld.json - Mind Meld (retheme of Sync).

Red vs Blue. Each team owns a shared pool of six "1" tokens and four "2"
tokens; every player owns one personal Meld token. On a team's turn its
guesser (rotates) must name a secret word the rest of the team can see.
Teammates spend tokens to give clues: the token's number is the word LIMIT
of the clue (a "1" = one word, a "2" = up to two words); a Meld token is a
"1", or a SUPER MELD - the first and only clue for the word, one word, worth
2 points. The same player never spends two tokens in a row. The guesser has
ONE guess, whenever they like. A miss lets the other team spend ONE token to
steal with one guess. Tokens never come back; when both teams are out the
team with more points wins (a tie is broken by token-less one-clue words).

Token economy in as few modals as possible:
  * ONE team vote per clue ("Who clues?"): first click wins
    (get_needed_votes / neededVotes 1). Targets are computed from what the
    team can still afford (1-word / 2-word / Meld / Super Meld / Guess now);
    the voter is read back with getVotersByAnswer. The player who gave the
    last clue is simply not among the actors, which enforces the
    no-back-to-back rule; the guesser is an actor from the second clue on
    and ANY click by the guesser means "guess now".
  * the chosen player types the clue (createInput); the clue is checked
    against the word limit and the word (substring / stringLength scans);
  * the guesser types one guess; a near miss goes to the host ("Count it?");
  * the other team gets ONE steal vote (which token / let it go), then
    their on-deck guesser types one guess.

Structure (flat gameLoop - ONE ITERATION = ONE WORD):
    Tutorial -> Create board (once) -> New game (tokens refilled)
    -> New word -> [Who clues? -> Clue -> Clue scan -> Word scan
    -> Illegal | No clue | Show clue -> loop control]
    -> Guess -> Host judges -> Steal? -> Steal guess -> Host judges
    -> Word result -> Refresh board -> Game state (out of tokens? tie?)
    -> End game? (host vote) -> Reset / Keep -> Round end -> Change players

Content: new_games_2026/content/one_word.json (450 words, mixed levels)
loaded flat into strings.Default.wordBank; drawn without repeats from a
consumption pool that refills from the bank when dry.

  python3 scripts/mind_meld/gen_mind_meld.py           # write game_jsons/mind_meld.json

Standard kit (tutorial mixVote, play-again vote) is copied from
new_games_2026/templates/{enigma,emeralds}.json in the hoisted-strings form
the validator accepts (same as One Word / Ballpark / Expired).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "one_word.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "mind_meld.json")
ASSETS_JSON = os.path.join(HERE, "mind_meld_assets.json")

# ---------------------------------------------------------------- tunables
ONES = 6                 # "1" tokens per team
TWOS = 4                 # "2" tokens per team
SUPER_POINTS = 2         # a Super Meld hit
CLUE_SECONDS = 30
GUESS_SECONDS = 20
VOTE_SECONDS = 30        # "who clues?" vote
STEAL_SECONDS = 20
JUDGE_SECONDS = 15
MAX_CLUES = 8            # board slots; the 8th clue forces the guess
# The validator warns when createInput fires with the widget visible. Mind Meld
# wants the clue board visible while people type (Enigma / One Word precedent);
# flip to True to hide it around every input for a 0/0 validator run.
HIDE_WIDGET_ON_INPUT = False

RED_HEX = "#D83232"
BLUE_HEX = "#4EC1D0"
BG = "#2D1B4E"
TEXT = "white"
BORDER = "#7FE3C2"
GOLD = "#F4D35E"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
ICONS = "https://res.cloudinary.com/liars-club/image/upload/icons/"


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


def GT(a, b):
    return S("greaterThan", _p(a, "arg1"), _p(b, "arg2"))


def GE(a, b):
    return S("greaterThanOrEqual", _p(a, "arg1"), _p(b, "arg2"))


def LT(a, b):
    return S("lessThan", _p(a, "arg1"), _p(b, "arg2"))


def IF(cond, then, else_):
    return S("ifElse", _p(cond, "condition"), _p(then, "thenValue"), _p(else_, "elseValue"))


def one_list(p):
    return S("createList", _p(p, "arg1"))


def length(var):
    return S("listLength", C("list", var))


def length_of(p):
    return S("listLength", _p(p, "list"))


def fmt(key, *args):
    return S("formatString", C("format", key), *[dict(a, name="arg%d" % (i + 1)) for i, a in enumerate(args)])


def name_of(p):
    return S("getPlayerNameById", dict(p, name="id"))


def names_of(var):
    return S("listToString", X("list", S("getPlayerNamesByIds", C("ids", var))), P("readable", True))


def first_or(list_p, fallback):
    """selectElement(append(list, fallback), 0) - the safe head of a maybe-empty list."""
    return S("selectElement", X("list", S("append", _p(list_p, "list"), _p(fallback, "element"))), P("index", 0))


def upper(var):
    return S("toUpperCase", C("text", var))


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


def slot_deck(i):
    return "clue_%d" % i


def opt_slice(list_key, i):
    """The one-element sublist [list[i]] of a strings list."""
    return S("sublist", C("list", list_key), P("start", i), P("end", i + 1))


# ---------------------------------------------------------------- content
def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    words = []
    seen = set()
    for it in items:
        w = it["word"].strip().lower()
        if not w.isalpha():
            print("  skipped (not a single alphabetic word):", w)
            continue
        if w in seen:
            print("  dup skipped:", w)
            continue
        seen.add(w)
        words.append(w)
    print("  %d words (all levels mixed)" % len(words))
    if len(words) < 40:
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
def build_strings(bank):
    like = ICONS + "like.svg"
    dislike = ICONS + "dislike.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    token_targets = ["1-word clue", "2-word clue", "Meld: 1 word", "SUPER MELD", "Guess now"]
    steal_targets = ["Steal with a 1", "Steal with a 2", "Steal with a Meld", "Let it go"]
    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Mind Meld!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Mind Meld!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Mind Meld",
        "tut1Text": "Two teams, Red and Blue. On your team's turn one of you is the <b>guesser</b>; everyone else sees the secret word. Get the guesser to say it using as few words as you can.",
        "tut2Header": "Tokens",
        "tut2Text": "Each team shares six <b>1</b> tokens and four <b>2</b> tokens; every player also owns one <b>Meld</b> token. A token buys one clue and its number is the <b>word limit</b>: a 1 is one word, a 2 is up to two words. Spent tokens never come back.",
        "tut3Header": "Cluing",
        "tut3Text": "Each clue starts with a quick team vote: click the token you want to spend, or <b>Guess now</b>. First click wins, and you can never spend two tokens in a row. You may discuss WHO clues - never WHAT to say. The guesser makes <b>one guess</b> whenever they like.",
        "tut4Header": "Super Meld",
        "tut4Text": "Play your Meld token as a plain 1, or go for a <b>Super Meld</b>: it must be the first clue, exactly one word, and no more clues after it. Right, and it is worth <b>2 points</b> instead of 1. Wrong, and the other team may spend one token to <b>steal</b> with a guess of their own.",
        "tut5Header": "Winning",
        "tut5Text": "Turns alternate while both teams have tokens. When both are out, the most points wins; a tie is settled with token-less one-word clues. Clues must not contain any part of the word, and hyphens count as separate words.",
        # team setup
        "captainsTitle": "First guessers",
        "fmtPickCaptains": "($1), pick the two players who guess first - one leads Red, the other leads Blue.",
        "redName": "Red",
        "blueName": "Blue",
        "redColor": RED_HEX,
        "blueColor": BLUE_HEX,
        "teamsHeader": "Teams are set!",
        "fmtTeamsText": "<b>Red</b>: ($1)<br/><b>Blue</b>: ($2)<br/>Each team has ($3) one-word tokens, ($4) two-word tokens and a Meld per player.",
        # board
        "redTokensLabel": "Red tokens",
        "blueTokensLabel": "Blue tokens",
        "scoreLabel": "Score",
        "wordLabel": "Word",
        "fmtScoreCard": "Red ($1) - Blue ($2)",
        "fmtTokensCard": "1: ($1)  2: ($2)  Meld: ($3)",
        "fmtWordCard": "Word ($1) - ($2)",
        "blankLabel": "",
        "tokenNames": ["1", "2", "Meld", "SUPER MELD", "Tiebreak"],
        "fmtSlotLabel": "($1) - ($2)",
        "noCluesYet": "(none yet)",
        "fmtClueList": "($1), ($2)",
        # game / word flow
        "fmtGameClip": "Mind Meld - game ($1)",
        "fmtGameHeader": "Game ($1) - tokens refilled!",
        "gameText": "Guessers rotate; teams alternate. When both teams are out of tokens, the most points wins.",
        "fmtWordHeader": "Word ($1) - ($2) guesses",
        "fmtWordText": "<b>($1)</b> is the guesser. Everyone else on team ($2): spend tokens to clue, or wait for the vote.",
        "fmtTiebreakWordText": "<b>($1)</b> is the guesser. Tiebreaker: team ($2) gets ONE one-word clue, no tokens, no steal.",
        "fmtSecretHeader": "The word is ($1)",
        "secretText": "Keep it to yourself. Spend a token to clue - but never right after your own clue.",
        # who clues vote
        "whoCluesTitle": "Who clues?",
        "fmtWhoCluesQuestion": "Team ($1): click the token you spend on the next clue - first click wins. Pool: 1s x($2), 2s x($3). Melds: ($4). Clues so far: ($5).",
        "fmtTiebreakVoteQuestion": "Tiebreaker for team ($1): who gives the one-word clue? First click wins.",
        "tokenTargets": token_targets,
        "tokenOptions": {
            token_targets[0]: opt(ICONS + "one.svg", "white"),
            token_targets[1]: opt(ICONS + "two.svg", "white"),
            token_targets[2]: opt(ICONS + "heart.svg", "gold"),
            token_targets[3]: opt(ICONS + "fire.svg", "gold"),
            token_targets[4]: opt(ICONS + "hand.svg", "green"),
        },
        "tbTargets": ["Give the clue"],
        "tbOptions": {"Give the clue": opt(ICONS + "hand.svg", "green")},
        "nobodyName": "nobody",
        # clue
        "clueTitle": "Your clue",
        "fmtClueQuestion": "The word is ($1). Give a clue of at most ($2) word(s) for ($3). Clues so far: ($4).",
        "fmtSuperClueQuestion": "SUPER MELD! The word is ($1). ONE word for ($2) - nobody clues after you. Right = 2 points.",
        "illegalHeader": "Illegal clue!",
        "fmtIllegalText": "($1)'s clue \"($2)\" breaks the rules - too many words, or it shares part of the word <b>($3)</b>. The word is forfeited and the token is gone.",
        "fmtNoClueHeader": "No clue from ($1)",
        "noClueText": "The token is spent anyway. Someone else, or guess now.",
        "fmtClueAnnounce": "($1)'s clue: ($2)",
        "fmtClueAnnounceText": "($1) may guess or ask for more.",
        "fmtBurnHeader": "($1) let the clock run out",
        "burnText": "Nobody offered a clue, so a token is lost. The guesser must guess blind.",
        # guess
        "guessTitle": "Your guess",
        "fmtGuessQuestion": "Clues: ($1). ONE guess - what is the word? (worth ($2))",
        "stealGuessTitle": "Steal guess",
        "fmtStealGuessQuestion": "($1) steals! Clues: ($2). ONE guess for team ($3) - what is the word?",
        "judgeTitle": "Count it?",
        "fmtJudgeQuestion": "($1) guessed \"($2)\". The word is ($3). Close enough to count?",
        "countItTargets": ["Count it!", "No"],
        "countItOptions": {"Count it!": opt(like, "green"), "No": opt(dislike, "red")},
        # steal
        "stealTitle": "Steal?",
        "fmtStealQuestion": "($1) missed. Team ($4): spend ONE token so ($5) can steal? Clues: ($3). Pool: 1s x($6), 2s x($7), Melds x($8).",
        "stealTargets": steal_targets,
        "stealOptions": {
            steal_targets[0]: opt(ICONS + "one.svg", "white"),
            steal_targets[1]: opt(ICONS + "two.svg", "white"),
            steal_targets[2]: opt(ICONS + "heart.svg", "gold"),
            steal_targets[3]: opt(dislike, "red"),
        },
        # word result
        "fmtHitHeader": "($1) got it: ($2)!",
        "fmtStealHitHeader": "($1) steal it: ($2)!",
        "fmtMissHeader": "Nobody got ($1)",
        "fmtResultText": "<b>($1)</b> +($2).",
        "fmtNoPointsText": "No points.",
        # game state
        "tiebreakHeader": "Tokens gone - it's a tie!",
        "fmtTiebreakText": "Red ($1) - Blue ($1). Each team gets one word with a single one-word clue and no steal. If only one team guesses right, they win.",
        "stillTiedHeader": "Still tied!",
        "stillTiedText": "One more word each.",
        "outHeader": "Both teams are out of tokens",
        "fmtOutText": "Final: Red ($1) - Blue ($2).",
        "fmtOneOutHeader": "($1) is out of tokens",
        "fmtOneOutText": "($1) keeps playing until their tokens run out too.",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another game?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(like, "green"),
            "Reset scores": opt(like, "blue"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        "keepHeader": "Playing on!",
        "keepText": "Scores stay, and both teams get a fresh set of tokens.",
        "redWinsHeader": "Team Red wins!",
        "blueWinsHeader": "Team Blue wins!",
        "tieHeader": "It's a tie!",
        "fmtFinalText": "Final score: Red ($1) - Blue ($2).",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        # content
        "wordBank": bank,
    }


# ---------------------------------------------------------------- pieces
def draw_word():
    """saveValueInCache entries drawing `password` from the consumption pool (refilled from the bank)."""
    return [
        ("pool", IF(EQ(X("", length("pool")), P("", 0)), C("", "wordBank"), C("", "pool"))),
        ("pool", S("shuffleList", C("list", "pool"))),
        ("password", S("selectElement", C("list", "pool"), P("index", 0))),
        ("pool", S("listsSubtract", C("list1", "pool"), X("list2", one_list(C("", "password"))))),
        ("passwordUpper", upper("password")),
        ("pwLen", S("stringLength", C("text", "password"))),
        ("pwS", S("formatString", P("format", "($1)s"), C("arg1", "password"))),
    ]


def is_sep(var):
    return OR(EQ(C("", var), P("", " ")), EQ(C("", var), P("", "-")))


def clue_scan_action():
    """One repeat iteration over the clue's characters at index repeatIndex:
    counts words (space / hyphen separated), remembers the first and last separator
    and checks whether the clue contains the word."""
    return empty(
        ("scanI", cached("repeatIndex")),
        ("scanChar", S("substring", C("text", "clue"), C("start", "scanI"), X("end", S("inc", C("arg", "scanI"))))),
        ("scanPrev", S("substring", C("text", "clue"),
                       X("start", S("maxValue", X("list", S("createList", X("arg1", S("dec", C("arg", "scanI"))), P("arg2", 0))))),
                       C("end", "scanI"))),
        ("scanSep", is_sep("scanChar")),
        ("scanPrevSep", is_sep("scanPrev")),
        ("scanStart", AND(NOT(C("arg", "scanSep")), OR(EQ(C("", "scanI"), P("", 0)), C("", "scanPrevSep")))),
        ("wordCount", S("add", C("arg1", "wordCount"), X("arg2", IF(cached("scanStart"), P("", 1), P("", 0))))),
        ("firstSep", IF(AND(cached("scanSep"), EQ(C("", "firstSep"), P("", -1))), C("", "scanI"), C("", "firstSep"))),
        ("lastSep", IF(cached("scanSep"), C("", "scanI"), C("", "lastSep"))),
        ("clueHasPw", OR(C("", "clueHasPw"),
                         EQ(X("", S("substring", C("text", "clue"), C("start", "scanI"),
                                    X("end", S("add", C("arg1", "scanI"), C("arg2", "pwLen"))))),
                            C("", "password")))),
    )


def word_scan_action():
    """One repeat iteration over the WORD's characters: does the word contain the
    clue's first or last word (3+ letters)?"""
    def hit(word, wlen, flag):
        return (flag, OR(C("", flag),
                         AND(GE(C("", wlen), P("", 3)),
                             EQ(X("", S("substring", C("text", "password"), C("start", "scanJ"),
                                        X("end", S("add", C("arg1", "scanJ"), C("arg2", wlen))))),
                                C("", word)))))
    return empty(
        ("scanJ", cached("repeatIndex")),
        hit("word1", "w1Len", "pwHasW1"),
        hit("word2", "w2Len", "pwHasW2"),
    )


def text_input(actor_var, title_key, question, duration, result_var, restricted=None, extra_preset=None,
               extra_computed=None):
    preset = {
        "type": "text",
        "terminationCondition": "get_all_values",
        "scope": "player",
        "private": True,
        "lowerCase": True,
        "overrideSpellCheck": True,
        "defaultValue": "",
        "maxCount": 40,
        "sounds.list": ["soundboard.reminder"],
        "sounds.waitForSoundEnd": False,
    }
    if extra_preset:
        preset.update(extra_preset)
    computed = {
        "actors": one_list(C("", actor_var)),
        "playList.0": one_list(C("", actor_var)),
        "question": question,
        "duration": duration,
    }
    if restricted:
        computed["options.restrictedWords"] = one_list(C("", restricted))
    if extra_computed:
        computed.update(extra_computed)
    return act("createInput", preset=preset, cached_={"title": title_key}, computed=computed,
               svc_=[(result_var, S("toLowerCase", X("text", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                                                 C("value", actor_var), P("defaultValue", "")))))])


def match_entry(guess, out):
    """out = guess == password, or trailing-s either way."""
    return (out, OR(EQ(C("", guess), C("", "password")),
                    EQ(C("", guess), C("", "pwS")),
                    EQ(X("", S("formatString", P("format", "($1)s"), C("arg1", guess))), C("", "password"))))


def close_entry(guess, guess_len, out):
    """only a near miss (same first three letters) goes to the host"""
    return (out, AND(GE(C("", guess_len), P("", 3)),
                     EQ(X("", S("substring", C("text", guess), P("start", 0), P("end", 3))),
                        X("", S("substring", C("text", "password"), P("start", 0), P("end", 3))))))


def judge_vote(guesser_name_var, guess_var, out_var):
    return act("createVote",
               preset={"type": "binary", "terminationCondition": "get_all_votes", "showResultInRealTime": True,
                       "showResultDuration": 1, "showResultDelay": 0, "duration": JUDGE_SECONDS,
                       "oneClick": True, "allowRevoting": False,
                       "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
               cached_={"actors": "host", "title": "judgeTitle", "binaryAnswerAliases": "countItTargets",
                        "pollVoteTargetsOptions": "countItOptions", "playList.0": "host"},
               computed={"question": fmt("fmtJudgeQuestion", C("", guesser_name_var), C("", guess_var), C("", "passwordUpper"))},
               svc_=[(out_var, S("isTargetGotMajority", C("voteResult", "lastActionResult"), C("target", "countItTargets.0")))])


def score_card_refresh():
    return [
        act("moveCards", preset={"type": "deck", "from": "score", "to": "discard"}),
        act("createCard", preset={"deck": "score", "name": "scoreCard", "background": BG, "textColor": TEXT,
                                  "fontHeightPercentage": 11, "facedown": False},
            computed={"cardText": fmt("fmtScoreCard", C("", "redScore"), C("", "blueScore"))}),
    ]


def tokens_card_refresh(team):
    deck = team + "_tokens"
    color = RED_HEX if team == "red" else BLUE_HEX
    return [
        act("moveCards", preset={"type": "deck", "from": deck, "to": "discard"}),
        act("createCard", preset={"deck": deck, "name": team + "TokensCard", "background": color, "textColor": "white",
                                  "fontHeightPercentage": 9, "facedown": False},
            computed={"cardText": fmt("fmtTokensCard", C("", team + "Ones"), C("", team + "Twos"),
                                      X("", length(team + "Melds")))}),
    ]


def word_card_refresh():
    return [
        act("moveCards", preset={"type": "deck", "from": "word", "to": "discard"}),
        act("createCard", preset={"deck": "word", "name": "wordCard", "background": GOLD,
                                  "textColor": "#181A28", "fontHeightPercentage": 10, "facedown": False},
            computed={"cardText": fmt("fmtWordCard", C("", "wordsThisGame"), C("", "activeName"))}),
    ]


def sync_team_scores():
    return update_score([score_entry(C("arg1", "redTeam"), "score", C("arg2", "redScore")),
                         score_entry(C("arg1", "blueTeam"), "score", C("arg2", "blueScore"))])


def widget_hide():
    return act("removeWidget", preset={"id": "GenericCardWidget"})


def widget_show():
    return act("restoreWidget", preset={"id": "GenericCardWidget"})


def wrap_input(action):
    if HIDE_WIDGET_ON_INPUT:
        return [widget_hide(), action, widget_show()]
    return [action]


def spend_actions(kind_var, spender_var, red_cond, skip_all):
    """Take one token of `kind_var` ("one" / "two" / "meld" / "none") from the team
    selected by `red_cond` (a selector); a Meld comes off `spender_var`'s own token.
    Actions carry their own skipConditions so no list op ever runs on the wrong team."""
    def kind(k):
        return EQ(C("", kind_var), P("", k))
    return [
        empty(("redOnes", IF(red_cond, X("", S("dec", C("arg", "redOnes"))), C("", "redOnes"))),
              ("blueOnes", IF(red_cond, C("", "blueOnes"), X("", S("dec", C("arg", "blueOnes"))))),
              skip=[skip_all, NOT(kind("one"))]),
        empty(("redTwos", IF(red_cond, X("", S("dec", C("arg", "redTwos"))), C("", "redTwos"))),
              ("blueTwos", IF(red_cond, C("", "blueTwos"), X("", S("dec", C("arg", "blueTwos"))))),
              skip=[skip_all, NOT(kind("two"))]),
        empty(("redMelds", S("removeElement", C("list", "redMelds"),
                             X("index", S("indexOf", C("list", "redMelds"), C("element", spender_var))))),
              skip=[skip_all, NOT(AND(kind("meld"), red_cond))]),
        empty(("blueMelds", S("removeElement", C("list", "blueMelds"),
                              X("index", S("indexOf", C("list", "blueMelds"), C("element", spender_var))))),
              skip=[skip_all, NOT(AND(kind("meld"), NOT(red_cond)))]),
    ]


# ---------------------------------------------------------------- build
def build_game(bank, assets, kit):
    mix, play_again_ref = kit

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 4,
        "maxPlayers": 12,
        "preferredPlayersQnt": [6, 8],
        "timePerRound": 5,
        "notChangeLayoutAfterGame": True,
        "teams": {
            "red": {"id": "red", "name": "Red Team", "description": "The Red team", "color": RED_HEX,
                    "roles": ["redPlayer", "redGuesser"]},
            "blue": {"id": "blue", "name": "Blue Team", "description": "The Blue team", "color": BLUE_HEX,
                     "roles": ["bluePlayer", "blueGuesser"]},
            "all": {"id": "all", "name": "All", "description": "All teams", "color": "#297a4d",
                    "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player", "description": "Few words, same wavelength.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isRequired": False, "isDefaultRole": True},
            {"roleInfo": {"id": "redPlayer", "name": "Red", "description": "You're on team Red. Spend tokens to clue.",
                          "avatar": assets["red_avatar"], "team": "red", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "redGuesser", "name": "Red Guesser", "description": "You do not see the word. One guess, whenever you like.",
                          "avatar": assets["red_avatar"], "team": "red", "prefix": "the "}, "isRequired": False},
            {"roleInfo": {"id": "bluePlayer", "name": "Blue", "description": "You're on team Blue. Spend tokens to clue.",
                          "avatar": assets["blue_avatar"], "team": "blue", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "blueGuesser", "name": "Blue Guesser", "description": "You do not see the word. One guess, whenever you like.",
                          "avatar": assets["blue_avatar"], "team": "blue", "prefix": "the "}, "isRequired": False},
        ],
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
        },
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/mind_meld/winner.json"},
        "soundboard": {"default": {
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp3",
            "gong": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/gong.mp3",
        }},
        "strings": {"Default": build_strings(bank)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    is_red = cached("activeIsRed")
    team_pick = lambda red_var, blue_var: IF(is_red, C("", red_var), C("", blue_var))
    other_pick = lambda red_var, blue_var: IF(is_red, C("", blue_var), C("", red_var))

    layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50},
                 computed={"top": S("getPlayersFromTeam", P("teamId", "red")),
                           "bottom": S("getPlayersFromTeam", P("teamId", "blue"))})
    highlights = [
        act("removeAllHighlights"),
        act("highlightPlayers", cached_={"listOfPlayers": "redTeam", "color": "redColor"}),
        act("highlightPlayers", cached_={"listOfPlayers": "blueTeam", "color": "blueColor"}),
        layout,
    ]
    teams_from_engine = [
        ("redTeam", S("getPlayersFromTeam", P("teamId", "red"))),
        ("blueTeam", S("getPlayersFromTeam", P("teamId", "blue"))),
    ]
    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})

    # tokens for a fresh game: shared pools + one Meld per player; the smaller team's
    # random member holds a second Meld (Sync's extra-token rule)
    fresh_tokens = [
        ("redOnes", ONES), ("redTwos", TWOS), ("blueOnes", ONES), ("blueTwos", TWOS),
        ("redMelds", IF(LT(X("", length("redTeam")), X("", length("blueTeam"))),
                        X("", S("append", C("list", "redTeam"), X("element", S("randomElement", C("list", "redTeam"))))),
                        C("", "redTeam"))),
        ("blueMelds", IF(LT(X("", length("blueTeam")), X("", length("redTeam"))),
                         X("", S("append", C("list", "blueTeam"), X("element", S("randomElement", C("list", "blueTeam"))))),
                         C("", "blueTeam"))),
    ]

    def team_tokens(team):
        return S("add", C("arg1", team + "Ones"), C("arg2", team + "Twos"), X("arg3", length(team + "Melds")))

    def team_can(team):
        return AND(GT(X("", team_tokens(team)), P("", 0)), GE(X("", length(team + "Team")), P("", 2)))

    # ------------------------------------------------------------ beforeLoop
    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("redScore", 0),
            ("blueScore", 0),
            ("gameNumber", 1),
            ("wordsThisGame", 0),
            ("needNewGame", True),
            ("nextIsRed", True),
            ("tiebreak", False),
            ("tbTurns", 0),
            ("gameOver", False),
            ("redOnes", 0), ("redTwos", 0), ("blueOnes", 0), ("blueTwos", 0),
            ("redMelds", []), ("blueMelds", []), ("aMelds", []), ("stealList", []),
            ("pool", []),
            ("password", ""), ("passwordUpper", ""), ("pwLen", 0), ("pwS", ""),
            ("activeIsRed", True),
            ("activeName", ""),
            ("redCan", False), ("blueCan", False),
            ("attempt", 0),
            ("clearCount", 0),
            ("cardsOnBoard", 0),
            ("lastCluer", ""),
            ("clueList", ""),
            ("superMeld", False),
            ("tbClue", False),
            ("wordOver", False),
            ("guessNow", False),
            ("clueNow", False),
            ("choice", "none"),
            ("chooser", ""),
            ("clue", ""), ("clueLen", 0), ("clueEmpty", True), ("clueIllegal", False),
            ("wordCount", 0), ("firstSep", -1), ("lastSep", -1), ("clueHasPw", False),
            ("word1", ""), ("word2", ""), ("w1Len", 0), ("w2Len", 0), ("pwHasW1", False), ("pwHasW2", False),
            ("guess", ""), ("hit", False), ("close", False),
            ("stealing", False), ("stealKind", "none"), ("melder", ""),
            ("stealGuess", ""), ("stealHit", False), ("stealClose", False),
            ("pointsWon", 0),
            ("winnerName", ""),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        # host picks the two first guessers; they seed the two teams
        act("createVote",
            preset={"type": "target_point", "terminationCondition": "get_all_votes", "showResultInRealTime": True,
                    "showResultDuration": 2, "answersQuantity": 2, "allowFewerAnswers": True,
                    "oneClick": True, "allowRevoting": True},
            cached_={"actors": "host", "targets": "players", "title": "captainsTitle"},
            computed={"question": fmt("fmtPickCaptains", X("", name_of(C("", "host.0"))))},
            svc_=[
                ("picked", cached("lastActionResult.voteResult")),
                ("pickedCount", length("picked")),
                ("padPool", S("shuffleList", X("list", S("listsSubtract", C("list1", "players"), C("list2", "picked"))))),
                ("padOne", S("selectElement", C("list", "padPool"), P("index", 0))),
                ("captains", IF(GE(C("", "pickedCount"), P("", 2)),
                                X("", S("sublist", C("list", "picked"), P("start", 0), P("end", 2))),
                                X("", IF(EQ(C("", "pickedCount"), P("", 1)),
                                         X("", S("append", C("list", "picked"), C("element", "padOne"))),
                                         X("", S("sublist", C("list", "padPool"), P("start", 0), P("end", 2))))))),
                ("captains", S("shuffleList", C("list", "captains"))),
                # explicit selectElement: the proven way to get a SCALAR id out of a vote list
                ("redFirst", S("selectElement", C("list", "captains"), P("index", 0))),
                ("blueFirst", S("selectElement", C("list", "captains"), P("index", 1))),
                ("others", S("shuffleList", X("list", S("listsSubtract", C("list1", "players"), C("list2", "captains"))))),
                ("numOthers", length("others")),
                ("halfOthers", S("integerDivide", C("arg1", "numOthers"), P("arg2", 2))),
                ("redTeam", S("concat", X("list1", one_list(C("", "redFirst"))),
                              X("list2", S("sublist", C("list", "others"), P("start", 0), C("end", "halfOthers"))))),
                ("blueTeam", S("concat", X("list1", one_list(C("", "blueFirst"))),
                               X("list2", S("sublist", C("list", "others"), C("start", "halfOthers"), C("end", "numOthers"))))),
            ]),
        act("setRole", preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}),
        act("setRole", preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}),
        empty(*teams_from_engine,
              # guesser pointers sit one BEFORE the host's picks so nextPlayer lands on them for word 1
              ("redGuesser", S("prevPlayer", C("playersList", "redTeam"), C("playerId", "redFirst"))),
              ("blueGuesser", S("prevPlayer", C("playersList", "blueTeam"), C("playerId", "blueFirst")))),
        *highlights,
        act("showRole", cached_={"from": "redTeam", "to": "players"}),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}),
        show_score,
        notif(preset={"duration": 7},
              cached_={"to": "players", "header": "teamsHeader"},
              computed={"text": fmt("fmtTeamsText", X("", names_of("redTeam")), X("", names_of("blueTeam")),
                                    P("", ONES), P("", TWOS))}),
    ]

    # ------------------------------------------------------------ loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    first_iteration = GT(C("", "gameLoopIndex"), P("", 0))
    slots = [slot_deck(i) for i in range(1, MAX_CLUES + 1)]
    create_board = group("Create board", [
        act("createCustomDeck", preset={"name": "red_tokens", "public": True, "facedown": False, "counter": False},
            cached_={"label": "redTokensLabel"}),
        act("createCustomDeck", preset={"name": "blue_tokens", "public": True, "facedown": False, "counter": False},
            cached_={"label": "blueTokensLabel"}),
        act("createCustomDeck", preset={"name": "score", "public": True, "facedown": False, "counter": False},
            cached_={"label": "scoreLabel"}),
        act("createCustomDeck", preset={"name": "word", "public": True, "facedown": False, "counter": False},
            cached_={"label": "wordLabel"}),
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                          "emptyImage": assets["slot"]}, cached_={"label": "blankLabel"})
          for d in slots],
        act("createCustomDeck", preset={"name": "discard", "public": False, "facedown": True, "counter": False}),
        act("createGenericCardWidget",
            preset={"dimensions": [2, 6], "decks": ["red_tokens"] + slots[:4] + ["score", "blue_tokens"] + slots[4:] + ["word"],
                    "backgroundImage": assets["board"]}),
        act("createCard", preset={"deck": "score", "name": "scoreCard", "background": BG, "textColor": TEXT,
                                  "fontHeightPercentage": 11, "facedown": False},
            computed={"cardText": fmt("fmtScoreCard", C("", "redScore"), C("", "blueScore"))}),
    ], skipCondition=[first_iteration])

    new_game = group("New game", [
        empty(*fresh_tokens,
              ("needNewGame", False), ("wordsThisGame", 0), ("tiebreak", False), ("tbTurns", 0),
              ("gameOver", False), ("nextIsRed", True)),
        *tokens_card_refresh("red"),
        *tokens_card_refresh("blue"),
        act("startClip", computed={"title": fmt("fmtGameClip", C("", "gameNumber"))}),
        notif(preset={"duration": 4}, cached_={"to": "players", "text": "gameText"},
              computed={"header": fmt("fmtGameHeader", C("", "gameNumber"))}),
    ], skipCondition=[NOT(C("arg", "needNewGame"))])

    new_word = group("New word", [
        empty(
            ("redCan", team_can("red")),
            ("blueCan", team_can("blue")),
            # the team whose turn it is plays if it still can; otherwise the other one
            ("activeIsRed", IF(cached("tiebreak"), C("", "nextIsRed"),
                               X("", IF(cached("nextIsRed"), C("", "redCan"), X("", NOT(C("arg", "blueCan"))))))),
            ("nextIsRed", NOT(C("arg", "activeIsRed"))),
            ("activeTeam", IF(is_red, P("", "red"), P("", "blue"))),
            ("activeTeamList", team_pick("redTeam", "blueTeam")),
            ("otherTeamList", other_pick("redTeam", "blueTeam")),
            ("activeName", team_pick("redName", "blueName")),
            ("otherName", other_pick("redName", "blueName")),
            ("activeColor", team_pick("redColor", "blueColor")),
            ("guesser", S("nextPlayer", X("playersList", team_pick("redTeam", "blueTeam")),
                          X("playerId", team_pick("redGuesser", "blueGuesser")))),
            ("redGuesser", IF(is_red, C("", "guesser"), C("", "redGuesser"))),
            ("blueGuesser", IF(is_red, C("", "blueGuesser"), C("", "guesser"))),
            ("guesserName", name_of(C("", "guesser"))),
            ("guesserRole", IF(is_red, P("", "redGuesser"), P("", "blueGuesser"))),
            ("activeCluers", S("listsSubtract", C("list1", "activeTeamList"), X("list2", one_list(C("", "guesser"))))),
            # the other team's on-deck guesser makes any steal guess (their pointer does not advance)
            ("stealGuesser", S("nextPlayer", X("playersList", other_pick("redTeam", "blueTeam")),
                               X("playerId", other_pick("redGuesser", "blueGuesser")))),
            ("stealGuesserName", name_of(C("", "stealGuesser"))),
            *draw_word(),
            ("wordsThisGame", S("inc", C("arg", "wordsThisGame"))),
            ("clearCount", cached("cardsOnBoard")),
            ("cardsOnBoard", 0),
            ("attempt", 0),
            ("lastCluer", ""),
            ("clueList", ""),
            ("superMeld", False),
            ("tbClue", False),
            ("wordOver", False),
            ("guessNow", False),
            ("clueNow", False),
            ("hit", False),
            ("close", False),
            ("stealing", False),
            ("stealKind", "none"),
            ("stealHit", False),
            ("stealClose", False),
            ("pointsWon", 0),
        ),
        # clear last word's clue cards (only the slots that were used)
        *[act("moveCards", skip=LT(C("", "clearCount"), P("", i)),
              preset={"type": "deck", "from": slot_deck(i), "to": "discard"})
          for i in range(1, MAX_CLUES + 1)],
        act("setDeckLabels", preset={"decks": slots, "labels": [""] * MAX_CLUES}),
        *word_card_refresh(),
        act("setRole", preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}),
        act("setRole", preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}),
        act("setRole", cached_={"roleId": "guesserRole", "playerId": "guesser"}),
        act("showRole", cached_={"from": "redTeam", "to": "players"}),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}),
        notif(preset={"duration": 4}, cached_={"to": "players"},
              computed={"header": fmt("fmtWordHeader", C("", "wordsThisGame"), C("", "activeName")),
                        "text": IF(cached("tiebreak"),
                                   X("", fmt("fmtTiebreakWordText", C("", "guesserName"), C("", "activeName"))),
                                   X("", fmt("fmtWordText", C("", "guesserName"), C("", "activeName"))))}),
        notif(preset={"duration": 5}, cached_={"to": "activeCluers", "text": "secretText"},
              computed={"header": fmt("fmtSecretHeader", C("", "passwordUpper"))}),
    ])

    # ---------------------------------------------------------- clue loop
    word_over = cached("wordOver")
    no_clue_now = NOT(C("arg", "clueNow"))
    tb = cached("tiebreak")

    who_clues = group("Who clues?", [
        empty(
            ("eligible0", S("listsSubtract", C("list1", "activeCluers"), X("list2", one_list(C("", "lastCluer"))))),
            # a 2-player team: the only other player may clue twice in a row (Sync's exception)
            ("eligible", IF(EQ(X("", length("eligible0")), P("", 0)), C("", "activeCluers"), C("", "eligible0"))),
            ("aOnes", team_pick("redOnes", "blueOnes")),
            ("aTwos", team_pick("redTwos", "blueTwos")),
            ("aMelds", team_pick("redMelds", "blueMelds")),
            ("eligibleMelders", S("intersect", C("list1", "aMelds"), C("list2", "eligible"))),
            ("hasOnes", GT(C("", "aOnes"), P("", 0))),
            ("hasTwos", GT(C("", "aTwos"), P("", 0))),
            ("hasMeld", GT(X("", length("eligibleMelders")), P("", 0))),
            ("canSuper", AND(cached("hasMeld"), EQ(C("", "attempt"), P("", 0)))),
            ("anyToken", OR(cached("hasOnes"), cached("hasTwos"), cached("hasMeld"))),
            ("offerGuess", GT(C("", "attempt"), P("", 0))),
            ("voters", IF(tb, C("", "activeCluers"),
                          X("", IF(cached("offerGuess"), X("", S("append", C("list", "eligible"), C("element", "guesser"))),
                                   C("", "eligible"))))),
            ("voteTargets", IF(tb, C("", "tbTargets"),
                               X("", S("concat",
                                       X("list1", IF(cached("hasOnes"), X("", opt_slice("tokenTargets", 0)), P("", []))),
                                       X("list2", IF(cached("hasTwos"), X("", opt_slice("tokenTargets", 1)), P("", []))),
                                       X("list3", IF(cached("hasMeld"), X("", opt_slice("tokenTargets", 2)), P("", []))),
                                       X("list4", IF(cached("canSuper"), X("", opt_slice("tokenTargets", 3)), P("", []))),
                                       X("list5", IF(cached("offerGuess"), X("", opt_slice("tokenTargets", 4)), P("", []))))))),
            ("voteOptions", IF(tb, C("", "tbOptions"), C("", "tokenOptions"))),
            # nothing to spend (or nobody to clue) -> the guesser just guesses
            ("skipVote", OR(EQ(X("", length("voters")), P("", 0)),
                            AND(NOT(C("arg", "tiebreak")), NOT(C("arg", "anyToken"))))),
            ("melderNames", IF(cached("hasMeld"), X("", names_of("eligibleMelders")), C("", "nobodyName"))),
            ("clueListText", IF(EQ(C("", "clueList"), P("", "")), C("", "noCluesYet"), C("", "clueList"))),
            ("choice", "none"),
            ("chooser", ""),
        ),
        widget_hide(),
        act("createVote", skip=cached("skipVote"),
            preset={"type": "target_poll", "terminationCondition": "get_needed_votes", "neededVotes": 1,
                    "showResultInRealTime": False, "showResultDuration": 1, "showResultDelay": 0,
                    "duration": VOTE_SECONDS, "oneClick": True, "private": True, "allowRevoting": False,
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"actors": "voters", "targets": "voteTargets", "pollVoteTargetsOptions": "voteOptions",
                     "title": "whoCluesTitle", "playList.0": "voters"},
            computed={"question": IF(tb, X("", fmt("fmtTiebreakVoteQuestion", C("", "activeName"))),
                                     X("", fmt("fmtWhoCluesQuestion", C("", "activeName"), C("", "aOnes"), C("", "aTwos"),
                                               C("", "melderNames"), C("", "clueListText"))))},
            svc_=[
                ("voteList", cached("lastActionResult.voteResult")),
                ("choice", first_or(C("", "voteList"), P("", "none"))),
                ("chooserList", S("getVotersByAnswer", C("voteResult", "lastActionResult"), C("answer", "choice"))),
                ("chooser", first_or(C("", "chooserList"), P("", ""))),
            ]),
        widget_show(),
        empty(
            ("chooserIsGuesser", EQ(C("", "chooser"), C("", "guesser"))),
            ("chooserHasMeld", S("contains", C("list", "aMelds"), C("element", "chooser"))),
            ("timedOut", EQ(C("", "choice"), P("", "none"))),
            ("wantOne", EQ(C("", "choice"), C("", "tokenTargets.0"))),
            ("wantTwo", EQ(C("", "choice"), C("", "tokenTargets.1"))),
            ("wantMeld", EQ(C("", "choice"), C("", "tokenTargets.2"))),
            ("wantSuper", EQ(C("", "choice"), C("", "tokenTargets.3"))),
            ("wantGuess", OR(EQ(C("", "choice"), C("", "tokenTargets.4")), cached("chooserIsGuesser"), cached("timedOut"))),
            ("tbClue", AND(tb, EQ(C("", "choice"), C("", "tbTargets.0")))),
            ("meldOk", AND(OR(cached("wantMeld"), cached("wantSuper")), cached("chooserHasMeld"))),
            ("meldFallback", AND(OR(cached("wantMeld"), cached("wantSuper")), NOT(C("arg", "chooserHasMeld")))),
            ("noOnes", NOT(C("arg", "hasOnes"))),
            # a Meld click by someone whose Meld is gone falls back to the team pool
            # a click by the guesser (or nobody) never spends anything - it is a "guess now"
            ("cluerClick", NOT(C("arg", "wantGuess"))),
            ("useOne", AND(cached("cluerClick"), OR(cached("wantOne"), AND(cached("meldFallback"), cached("hasOnes"))))),
            ("useTwo", AND(cached("cluerClick"), OR(cached("wantTwo"), AND(cached("meldFallback"), cached("noOnes"), cached("hasTwos"))))),
            ("useMeld", AND(cached("cluerClick"), cached("meldOk"), NOT(C("arg", "wantSuper")))),
            ("useSuper", AND(cached("cluerClick"), cached("meldOk"), cached("wantSuper"))),
            ("tbClue", AND(cached("cluerClick"), cached("tbClue"))),
            ("clueNow", OR(cached("useOne"), cached("useTwo"), cached("useMeld"), cached("useSuper"), cached("tbClue"))),
            ("guessNow", NOT(C("arg", "clueNow"))),
            # the clock ran out before the first clue: the team loses a token anyway
            ("burn", AND(cached("timedOut"), EQ(C("", "attempt"), P("", 0)), NOT(C("arg", "tiebreak")), cached("anyToken"))),
            ("burnOne", AND(cached("burn"), cached("hasOnes"))),
            ("burnTwo", AND(cached("burn"), cached("noOnes"), cached("hasTwos"))),
            ("burnMeld", AND(cached("burn"), cached("noOnes"), NOT(C("arg", "hasTwos")))),
            ("spendKind", IF(OR(cached("useOne"), cached("burnOne")), P("", "one"),
                             X("", IF(OR(cached("useTwo"), cached("burnTwo")), P("", "two"),
                                      X("", IF(OR(cached("useMeld"), cached("useSuper"), cached("burnMeld")), P("", "meld"),
                                               P("", "none"))))))),
            ("spender", IF(cached("burnMeld"), X("", first_or(C("", "eligibleMelders"), P("", ""))), C("", "chooser"))),
            ("limit", IF(cached("useTwo"), P("", 2), P("", 1))),
            ("superMeld", cached("useSuper")),
            ("tokenName", IF(cached("useSuper"), C("", "tokenNames.3"),
                             X("", IF(cached("useMeld"), C("", "tokenNames.2"),
                                      X("", IF(cached("useTwo"), C("", "tokenNames.1"),
                                               X("", IF(cached("tbClue"), C("", "tokenNames.4"), C("", "tokenNames.0"))))))))),
            ("cluerName", name_of(C("", "chooser"))),
        ),
        *spend_actions("spendKind", "spender", is_red, tb),
        notif(skip=NOT(C("arg", "burn")),
              preset={"duration": 4, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "text": "burnText", "playList.0": "players"},
              computed={"header": fmt("fmtBurnHeader", C("", "activeName"))}),
    ])

    clue_group = group("Clue", [
        *wrap_input(text_input(
            "chooser", "clueTitle",
            IF(cached("superMeld"),
               X("", fmt("fmtSuperClueQuestion", C("", "passwordUpper"), C("", "guesserName"))),
               X("", fmt("fmtClueQuestion", C("", "passwordUpper"), C("", "limit"), C("", "guesserName"), C("", "clueListText")))),
            connected_duration("chooser", CLUE_SECONDS),
            "clue", restricted="password",
            extra_computed={"checkIfSingle": EQ(C("", "limit"), P("", 1))})),
        empty(
            ("clueLen", S("stringLength", C("text", "clue"))),
            ("clueEmpty", EQ(C("", "clueLen"), P("", 0))),
            ("wordCount", 0), ("firstSep", -1), ("lastSep", -1), ("clueHasPw", False),
            ("pwHasW1", False), ("pwHasW2", False), ("clueIllegal", False),
        ),
    ], skipCondition=[no_clue_now])

    clue_scan = group("Clue scan", [clue_scan_action()],
                      repeat={"qnt": cached("clueLen")},
                      skipCondition=[no_clue_now, cached("clueEmpty")])

    words = group("Clue words", [
        empty(
            ("clueEmpty", EQ(C("", "wordCount"), P("", 0))),
            ("word1", S("substring", C("text", "clue"), P("start", 0),
                        X("end", IF(LT(C("", "firstSep"), P("", 0)), C("", "clueLen"), C("", "firstSep"))))),
            ("word2", S("substring", C("text", "clue"), X("start", S("inc", C("arg", "lastSep"))), C("end", "clueLen"))),
            ("w1Len", S("stringLength", C("text", "word1"))),
            ("w2Len", S("stringLength", C("text", "word2"))),
        ),
    ], skipCondition=[no_clue_now, cached("clueEmpty")])

    word_scan = group("Word scan", [word_scan_action()],
                      repeat={"qnt": cached("pwLen")},
                      skipCondition=[no_clue_now, cached("clueEmpty")])

    verdict = group("Clue verdict", [
        empty(("clueIllegal", OR(GT(C("", "wordCount"), C("", "limit")), cached("clueHasPw"),
                                 cached("pwHasW1"), cached("pwHasW2")))),
    ], skipCondition=[no_clue_now, cached("clueEmpty")])

    illegal = group("Illegal clue", [
        empty(("wordOver", True), ("lastCluer", cached("chooser"))),
        notif(preset={"duration": 6, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "header": "illegalHeader", "playList.0": "players"},
              computed={"text": fmt("fmtIllegalText", C("", "cluerName"), C("", "clue"), C("", "passwordUpper"))}),
    ], skipCondition=[no_clue_now, cached("clueEmpty"), NOT(C("arg", "clueIllegal"))])

    no_clue = group("No clue", [
        empty(("lastCluer", cached("chooser")), ("guessNow", OR(cached("superMeld"), cached("tbClue")))),
        notif(preset={"duration": 3}, cached_={"to": "players", "text": "noClueText"},
              computed={"header": fmt("fmtNoClueHeader", C("", "cluerName"))}),
    ], skipCondition=[no_clue_now, NOT(C("arg", "clueEmpty"))])

    slot_name = S("formatString", P("format", "clue_($1)"), X("arg1", S("inc", C("arg", "attempt"))))
    show_clue = group("Show clue", [
        act("createCard", preset={"name": "clueCard", "fontHeightPercentage": 10, "facedown": False},
            computed={"deck": slot_name, "cardText": upper("clue"),
                      "background": IF(cached("superMeld"), P("", GOLD), C("", "activeColor")),
                      "textColor": IF(cached("superMeld"), P("", "#181A28"), P("", "white"))}),
        act("setDeckLabel", computed={"deck": slot_name, "label": fmt("fmtSlotLabel", C("", "cluerName"), C("", "tokenName"))},
            svc_=[
                ("cardsOnBoard", S("inc", C("arg", "cardsOnBoard"))),
                ("attempt", S("inc", C("arg", "attempt"))),
                ("lastCluer", cached("chooser")),
                ("clueList", IF(EQ(C("", "clueList"), P("", "")), X("", upper("clue")),
                                X("", fmt("fmtClueList", C("", "clueList"), X("", upper("clue")))))),
                ("guessNow", OR(cached("superMeld"), cached("tbClue"), GE(C("", "attempt"), P("", MAX_CLUES)))),
            ]),
        # history-panel log line only (isAnnounceOnly = no pop-up): the clue is on the board
        # card everyone sees and inside the next vote / guess question
        notif(preset={"duration": 1, "isAnnounceOnly": True}, cached_={"to": "players"},
              computed={"header": fmt("fmtClueAnnounce", C("", "cluerName"), X("", upper("clue"))),
                        "text": fmt("fmtClueAnnounceText", C("", "guesserName"))}),
    ], skipCondition=[no_clue_now, cached("clueEmpty"), cached("clueIllegal")])

    loop_control = group("Clue loop control", [
        # the token cards track every spend as it happens
        *tokens_card_refresh("red"),
        *tokens_card_refresh("blue"),
        empty(("isActionLoop", AND(NOT(C("arg", "wordOver")), NOT(C("arg", "guessNow"))))),
    ])
    clue_loop = [who_clues, clue_group, clue_scan, words, word_scan, verdict, illegal, no_clue, show_clue, loop_control]

    # ---------------------------------------------------------- guess + steal
    guess_group = group("Guess", [
        empty(("clueListText", IF(EQ(C("", "clueList"), P("", "")), C("", "noCluesYet"), C("", "clueList"))),
              ("pointsWon", IF(cached("superMeld"), P("", SUPER_POINTS), P("", 1)))),
        *wrap_input(text_input(
            "guesser", "guessTitle",
            fmt("fmtGuessQuestion", C("", "clueListText"), C("", "pointsWon")),
            connected_duration("guesser", GUESS_SECONDS),
            "guess")),
        empty(
            match_entry("guess", "hit"),
            ("guessLen", S("stringLength", C("text", "guess"))),
            close_entry("guess", "guessLen", "close"),
        ),
    ], skipCondition=[word_over])

    judge = group("Host judges", [
        widget_hide(),
        judge_vote("guesserName", "guess", "hit"),
        widget_show(),
    ], skipCondition=[word_over, cached("hit"), NOT(C("arg", "close"))])

    no_steal = OR(word_over, cached("hit"), tb)
    steal_offer = group("Steal?", [
        empty(
            ("oOnes", other_pick("redOnes", "blueOnes")),
            ("oTwos", other_pick("redTwos", "blueTwos")),
            ("oMelds", other_pick("redMelds", "blueMelds")),
            ("oMeldCount", length("oMelds")),
            ("otherCan", GT(X("", S("add", C("arg1", "oOnes"), C("arg2", "oTwos"), C("arg3", "oMeldCount"))), P("", 0))),
            ("stealTargetsNow", S("concat",
                                  X("list1", IF(GT(C("", "oOnes"), P("", 0)), X("", opt_slice("stealTargets", 0)), P("", []))),
                                  X("list2", IF(GT(C("", "oTwos"), P("", 0)), X("", opt_slice("stealTargets", 1)), P("", []))),
                                  X("list3", IF(GT(C("", "oMeldCount"), P("", 0)), X("", opt_slice("stealTargets", 2)), P("", []))),
                                  X("list4", opt_slice("stealTargets", 3)))),
            ("stealKind", "none"),
            ("melder", ""),
        ),
        widget_hide(),
        act("createVote", skip=NOT(C("arg", "otherCan")),
            preset={"type": "target_poll", "terminationCondition": "get_all_votes",
                    "showResultInRealTime": True, "showResultDuration": 2, "showResultDelay": 0,
                    "duration": STEAL_SECONDS, "oneClick": True, "private": True, "allowRevoting": True,
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"actors": "otherTeamList", "targets": "stealTargetsNow", "pollVoteTargetsOptions": "stealOptions",
                     "title": "stealTitle", "playList.0": "otherTeamList"},
            computed={"question": fmt("fmtStealQuestion", C("", "guesserName"), C("", "guess"), C("", "clueListText"),
                                      C("", "otherName"), C("", "stealGuesserName"),
                                      C("", "oOnes"), C("", "oTwos"), C("", "oMeldCount"))},
            svc_=[
                ("stealList", cached("lastActionResult.voteResult")),
                ("s1", AND(S("contains", C("list", "stealList"), C("element", "stealTargets.0")), GT(C("", "oOnes"), P("", 0)))),
                ("sMeld", AND(S("contains", C("list", "stealList"), C("element", "stealTargets.2")), GT(C("", "oMeldCount"), P("", 0)))),
                ("s2", AND(S("contains", C("list", "stealList"), C("element", "stealTargets.1")), GT(C("", "oTwos"), P("", 0)))),
                ("stealKind", IF(cached("s1"), P("", "one"),
                                 X("", IF(cached("sMeld"), P("", "meld"), X("", IF(cached("s2"), P("", "two"), P("", "none"))))))),
                # the Meld comes off a player who voted for it if they hold one, else any holder
                ("meldVoters", S("getVotersByAnswer", C("voteResult", "lastActionResult"), C("answer", "stealTargets.2"))),
                ("melder", first_or(X("", S("concat", X("list1", S("intersect", C("list1", "meldVoters"), C("list2", "oMelds"))),
                                                C("list2", "oMelds"))), P("", ""))),
            ]),
        widget_show(),
        empty(("stealing", NOT(EQ(C("", "stealKind"), P("", "none"))))),
        *spend_actions("stealKind", "melder", NOT(C("arg", "activeIsRed")), NOT(C("arg", "stealing"))),
    ], skipCondition=[no_steal])

    steal_guess = group("Steal guess", [
        *wrap_input(text_input(
            "stealGuesser", "stealGuessTitle",
            fmt("fmtStealGuessQuestion", C("", "otherName"), C("", "clueListText"), C("", "otherName")),
            connected_duration("stealGuesser", GUESS_SECONDS),
            "stealGuess")),
        empty(
            match_entry("stealGuess", "stealHit"),
            ("stealGuessLen", S("stringLength", C("text", "stealGuess"))),
            close_entry("stealGuess", "stealGuessLen", "stealClose"),
        ),
    ], skipCondition=[no_steal, NOT(C("arg", "stealing"))])

    steal_judge = group("Host judges steal", [
        widget_hide(),
        judge_vote("stealGuesserName", "stealGuess", "stealHit"),
        widget_show(),
    ], skipCondition=[no_steal, NOT(C("arg", "stealing")), cached("stealHit"), NOT(C("arg", "stealClose"))])

    scored = OR(cached("hit"), cached("stealHit"))
    word_result = group("Word result", [
        empty(
            ("stealGain", IF(cached("stealHit"), P("", 1), P("", 0))),
            ("pointsWon", IF(cached("hit"), C("", "pointsWon"), C("", "stealGain"))),
            ("scorerName", IF(cached("hit"), C("", "activeName"), C("", "otherName"))),
            ("scorerList", IF(cached("hit"), C("", "activeTeamList"), C("", "otherTeamList"))),
            ("hitGain", IF(cached("hit"), C("", "pointsWon"), P("", 0))),
            ("redGain", IF(is_red, C("", "hitGain"), C("", "stealGain"))),
            ("blueGain", IF(is_red, C("", "stealGain"), C("", "hitGain"))),
            ("redScore", S("add", C("arg1", "redScore"), C("arg2", "redGain"))),
            ("blueScore", S("add", C("arg1", "blueScore"), C("arg2", "blueGain"))),
        ),
        sync_team_scores(),
        act("animateBox", skip=NOT(scored), preset={"animation": "winner"}, cached_={"userIds": "scorerList"}),
        notif(preset={"duration": 5, "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={
                  "sounds.list": IF(scored, P("", ["soundboard.success"]), P("", ["soundboard.failure"])),
                  "header": IF(cached("hit"), X("", fmt("fmtHitHeader", C("", "guesserName"), C("", "passwordUpper"))),
                               X("", IF(cached("stealHit"), X("", fmt("fmtStealHitHeader", C("", "otherName"), C("", "passwordUpper"))),
                                        X("", fmt("fmtMissHeader", C("", "passwordUpper")))))),
                  "text": IF(scored, X("", fmt("fmtResultText", C("", "scorerName"), C("", "pointsWon"),
                                               C("", "redScore"), C("", "blueScore"))),
                             X("", fmt("fmtNoPointsText", C("", "redScore"), C("", "blueScore")))),
              }),
    ], skipCondition=[word_over])

    refresh = group("Refresh board", [
        *score_card_refresh(),
        *tokens_card_refresh("red"),
        *tokens_card_refresh("blue"),
    ])

    scores_equal = cached("scoresEqual")
    game_state = group("Game state", [
        empty(
            ("scoresEqual", EQ(C("", "redScore"), C("", "blueScore"))),
            ("noTiebreak", NOT(C("arg", "tiebreak"))),
            ("redCanBefore", cached("redCan")),
            ("blueCanBefore", cached("blueCan")),
            ("redCan", team_can("red")),
            ("blueCan", team_can("blue")),
            ("bothOut", AND(NOT(C("arg", "redCan")), NOT(C("arg", "blueCan")))),
            ("tbTurns", S("add", C("arg1", "tbTurns"), X("arg2", IF(tb, P("", 1), P("", 0))))),
            ("tbPairDone", AND(tb, EQ(X("", S("remainder", C("arg1", "tbTurns"), P("arg2", 2))), P("", 0)))),
            ("enterTiebreak", AND(cached("noTiebreak"), cached("bothOut"), scores_equal)),
            ("gameOver", OR(AND(cached("noTiebreak"), cached("bothOut"), NOT(scores_equal)),
                            AND(cached("tbPairDone"), NOT(scores_equal)))),
            ("stillTied", AND(cached("tbPairDone"), scores_equal)),
            ("redJustOut", AND(cached("redCanBefore"), NOT(C("arg", "redCan")))),
            ("blueJustOut", AND(cached("blueCanBefore"), NOT(C("arg", "blueCan")))),
            ("justOutName", IF(cached("redJustOut"), C("", "redName"), C("", "blueName"))),
            ("justOutOther", IF(cached("redJustOut"), C("", "blueName"), C("", "redName"))),
            ("oneJustOut", AND(cached("noTiebreak"), NOT(C("arg", "bothOut")),
                               OR(cached("redJustOut"), cached("blueJustOut")))),
            ("tiebreak", OR(cached("tiebreak"), cached("enterTiebreak"))),
        ),
        notif(skip=NOT(C("arg", "oneJustOut")), preset={"duration": 4}, cached_={"to": "players"},
              computed={"header": fmt("fmtOneOutHeader", C("", "justOutName")),
                        "text": fmt("fmtOneOutText", C("", "justOutOther"))}),
        notif(skip=NOT(C("arg", "enterTiebreak")),
              preset={"duration": 6, "sounds.list": ["soundboard.gong"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "header": "tiebreakHeader", "playList.0": "players"},
              computed={"text": fmt("fmtTiebreakText", C("", "redScore"))}),
        notif(skip=NOT(C("arg", "stillTied")), preset={"duration": 4},
              cached_={"to": "players", "header": "stillTiedHeader", "text": "stillTiedText"}),
        notif(skip=NOT(C("arg", "gameOver")),
              preset={"duration": 5, "sounds.list": ["soundboard.gong"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "header": "outHeader", "playList.0": "players"},
              computed={"text": fmt("fmtOutText", C("", "redScore"), C("", "blueScore"))}),
    ])

    not_over = NOT(C("arg", "gameOver"))
    end_game = group("End game?", [
        act("endClip"),
        widget_hide(),
        play_again_vote(play_again_ref),
        widget_show(),
        empty(("winnerName", IF(cached("playAgain"), P("", ""),
                                X("", IF(GT(C("", "redScore"), C("", "blueScore")), P("", "red"),
                                         X("", IF(GT(C("", "blueScore"), C("", "redScore")), P("", "blue"), P("", "tie")))))))),
    ], skipCondition=[not_over], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        empty(("redScore", 0), ("blueScore", 0), ("gameNumber", S("inc", C("arg", "gameNumber"))), ("needNewGame", True)),
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        *score_card_refresh(),
    ], skipCondition=[not_over, NOT(C("arg", "reset"))])

    keep_scores = group("Keep scores", [
        empty(("gameNumber", S("inc", C("arg", "gameNumber"))), ("needNewGame", True)),
        notif(preset={"duration": 4}, cached_={"to": "players", "header": "keepHeader", "text": "keepText"}),
    ], skipCondition=[not_over, cached("reset")])

    round_end = group("Round end", [
        empty(("gameOver", False), ("currentMinScore", S("getMinCurrentScore"))),
    ])

    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, create_board, new_game, new_word, clue_loop, guess_group, judge, steal_offer, steal_guess,
            steal_judge, word_result, refresh, game_state, end_game, reset_scores, keep_scores, round_end, change_players]

    # ------------------------------------------------------------ transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    fix_pointers = [
        # a pointer at a player who left is parked on the team's first member
        ("redHead", S("selectElement", C("list", "redTeam"), P("index", 0))),
        ("blueHead", S("selectElement", C("list", "blueTeam"), P("index", 0))),
        ("redGuesser", IF(S("contains", C("list", "redTeam"), C("element", "redGuesser")), C("", "redGuesser"), C("", "redHead"))),
        ("blueGuesser", IF(S("contains", C("list", "blueTeam"), C("element", "blueGuesser")), C("", "blueGuesser"), C("", "blueHead"))),
        # Meld tokens of players who left are dropped (a phantom token would keep a team "alive")
        ("redMelds", S("intersect", C("list1", "redMelds"), C("list2", "redTeam"))),
        ("blueMelds", S("intersect", C("list1", "blueMelds"), C("list2", "blueTeam"))),
    ]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster, *teams_from_engine,
              ("fewerRed", S("lessThanOrEqual", X("arg1", length("redTeam")), X("arg2", length("blueTeam")))),
              ("newRole", IF(cached("fewerRed"), P("", "redPlayer"), P("", "bluePlayer"))),
              ("newScore", IF(cached("fewerRed"), C("", "redScore"), C("", "blueScore")))),
        act("setRole", cached_={"roleId": "newRole", "playerId": "newPlayer"}),
        empty(*teams_from_engine, *fix_pointers,
              # the newcomer brings their own Meld token
              ("redMelds", IF(cached("fewerRed"), X("", S("append", C("list", "redMelds"), C("element", "newPlayer"))), C("", "redMelds"))),
              ("blueMelds", IF(cached("fewerRed"), C("", "blueMelds"), X("", S("append", C("list", "blueMelds"), C("element", "newPlayer")))))),
        update_score([score_entry(X("arg1", one_list(C("", "newPlayer"))), "score", C("arg2", "newScore"))]),
        show_score,
        act("showRole", computed={"from": one_list(C("", "newPlayer"))}, cached_={"to": "players"}),
        *highlights,
    ]
    player_to_spec = [
        empty(*roster, *teams_from_engine, *fix_pointers),
        *highlights,
    ]

    win_by = lambda team: EQ(C("", "winnerName"), P("", team))
    post_game = [
        act("removeAllHighlights"),
        notif(preset={"duration": 12}, cached_={"to": "players", "image": "bannerImg"},
              computed={"header": IF(win_by("red"), C("", "redWinsHeader"),
                                     X("", IF(win_by("blue"), C("", "blueWinsHeader"), C("", "tieHeader")))),
                        "text": fmt("fmtFinalText", C("", "redScore"), C("", "blueScore"))}),
        act("endClip"),
    ]

    game = {
        "gameInitOptions": gio,
        "visualSettings": visual,
        "turnPlayerToSpectatorActions": player_to_spec,
        "turnSpectatorToPlayerActions": spec_to_player,
        "beforeLoopActions": before,
        "gameLoop": loop,
        "winCondition": {"red": win_by("red"), "blue": win_by("blue"), "tie": win_by("tie")},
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
        raise SystemExit("run scripts/mind_meld/gen_mind_meld_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}
    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {'sound_first': True, 'hover': True, 'vertical': True, 'timers': {'Host judges': 20, 'Host judges steal': 20}, 'bots': 'mind_meld'})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
