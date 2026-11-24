#!/usr/bin/env python3
"""Generate game_jsons/one_word.json - One Word (retheme of Password).

Red vs Blue. A password is shown privately to both teams' current cluegivers.
The active team's giver types ONE word; the rest of that team makes ONE guess together
(a team-scope input: any of them can submit it). Teams: red / blue are each side's
guessers, redCG / blueCG hold that side's cluegiver - roles move every word.
Miss -> the same password passes to the other team for one point less
(10, 9, ... 1) and every clue so far stays on the board as a text card.
Hit -> the team scores the current value. When a team reaches 25, BOTH teams play a 60-second
Lightning Round (+2 per password; leader first - Ankit 2026-10-02), then the host decides whether to play on.
The Lightning Round plays like Fishbowl: the giver holds the password card and
a PASS card, clues out loud, and clicks the password onto the board when it is
guessed; the board swaps to a grid of the passwords guessed so far.

Structure (flat gameLoop - ONE ITERATION = ONE CLUE ATTEMPT):
    Tutorial -> Create board (once) -> New game (when a round starts; players see "Round N")
    -> New word (when the previous word is done) -> Clue -> Legality scan
    -> Illegal clue | Show clue + Guess -> Host judges (close miss only)
    -> Hit | Miss -> Game point? -> [Lightning loop] -> Lightning result
    -> End game? (host vote) -> Reset / Keep -> Round end -> Change players

Content: new_games_2026/content/one_word.json (450 words with level).
Loaded into strings.Default.wordBank GROUPED BY LEVEL:
    wordBank = {"easy": [...], "medium": [...], "hard": [...]}
Draw policy: within a game, words 1-2 are easy, 3-4 medium, 5+ hard
(tier = min(wordsThisGame // 2, 2)); the Lightning Round uses easy words.
Each level pool is consumed without repeats and refilled from the bank when
it runs dry. The strings bank itself is never written.

  python3 scripts/one_word/gen_one_word.py           # write game_jsons/one_word.json

Standard kit (tutorial mixVote, play-again vote) is copied from
new_games_2026/templates/{enigma,emeralds}.json with the hoisted-strings form
the validator accepts (same as Ballpark / Expired).
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "one_word.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "one_word.json")
ASSETS_JSON = os.path.join(HERE, "one_word_assets.json")

# ---------------------------------------------------------------- tunables
TARGET = 25              # points to win a round
START_VALUE = 10         # first-clue value; drops by 1 per miss
CLUE_SECONDS = 30
GUESS_SECONDS = 30   # Ankit 2026-10-02: players wanted longer to discuss (patched on prod directly)
JUDGE_SECONDS = 15
LIGHTNING_SECONDS = 60
LIGHTNING_BONUS = 2
LIGHTNING_SLOTS = 10      # guessed-password grid
LIGHTNING_WORDS = 10      # the Lightning Round's fixed deck: a pass uses one up, and when all 10 have been
                          # shown the round is over whatever the clock says (Ankit 2026-10-02)
LEVELS = ["easy", "medium", "hard"]
CLUE_SLOTS = START_VALUE          # one board slot per possible clue
# The engine validator warns when createInput fires with the widget visible.
# One Word wants the clue board visible while people type (Enigma precedent),
# so by default the widget stays; flip to True to hide it around every input.
HIDE_WIDGET_ON_INPUT = False

RED_HEX = "#D83232"
BLUE_HEX = "#4EC1D0"
BG = "#2B2D42"
TEXT = "white"
BORDER = "#FFD166"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"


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
    if extra:
        a.update(extra)
    if svc_:
        a["saveValueInCache"] = svc(*svc_)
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


def volunteer(team_var, name_var, out_var, prompt_key, color_var):
    """`out_var` = this team's cluegiver: the first teammate to press ME! (prod Fishbowl's vote, as in Lucky Letters).
    Untimed; the reminder reaches only the team asked. A team with one reachable player skips the vote and that
    player gives the clues (no one reachable: its first member)."""
    no_vote = S("lessThan", X("arg1", length("vPool")), P("arg2", 2))
    return [
        empty(("vPool", S("intersect", C("list1", team_var),
                          X("list2", S("concat", X("list1", S("allConnectedUsers")), X("list2", S("allRobotPlayers")))))),
              (out_var, S("selectElement", X("list", S("concat", C("list1", "vPool"), C("list2", team_var))),
                          P("index", 0)))),
        empty(skip=no_vote, preset={"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
              cached_={"playList.0": "vPool"}),
        act("removeWidget", skip=no_vote, preset={"id": "GenericCardWidget"}),
        act("createVote", skip=no_vote,
            preset={"type": "target_poll", "terminationCondition": "get_needed_votes", "neededVotes": 1,
                    "showResultInRealTime": True, "showResultDuration": 1},
            # the vote's background is the team's colour (Ankit 2026-10-10)
            cached_={"actors": "vPool", "title": "giverTitle", "targets": "meTargets", "pollVoteTargetsOptions": "meOptions",
                     "backgroundColor": color_var},
            computed={"question": fmt(prompt_key, C("", name_var))},
            svc_=[("vVoters", cached("lastActionResult.answersVoters")),
                  (out_var, S("selectElement",
                              X("list", S("getCachedObjectValue", P("objectName", "vVoters"), C("value", "meTargets.0"),
                                          X("defaultValue", one_list(C("", out_var))))),
                              P("index", 0)))]),
        act("restoreWidget", skip=no_vote, preset={"id": "GenericCardWidget"}),
        notif(preset={"duration": 1, "isAnnounceOnly": True}, cached_={"to": "players"},
              computed={"header": fmt("fmtGiverLine", C("", name_var), X("", name_of(C("", out_var))))}),
    ]


def connected_duration(actor_var, secs):
    """Timed single-actor actions give a disconnected actor 1 s (Emeralds pattern)."""
    return IF(S("contains", X("list", S("allConnectedUsers")), C("element", actor_var)),
              P("", secs), P("", 1))


def slot_deck(i):
    return "clue_%d" % i


CARD_RATIO = 1.5          # clue / password cards are landscape (Ankit 2026-10-02)
SPACERS = ["spacer_1", "spacer_2"]   # blank cells: 10 slots on a 3 x 4 board, the last row centred
TRANSPARENT = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"


def grid_3x4(decks):
    """10 decks -> 12 cells: two full rows of 4, then spacer, 9, 10, spacer."""
    return decks[:8] + [SPACERS[0]] + decks[8:10] + [SPACERS[1]]


def worth_label(i):
    """Slot i holds the i-th clue, worth START_VALUE - (i - 1) if it is the one guessed."""
    return "%d pts" % (START_VALUE - i + 1)


def lightning_deck(i):
    return "lw_%d" % i


# ---------------------------------------------------------------- content
def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    # passwords are American-spelled (Ankit 2026-10-02: "rumour" / "humour" slipped through - review_patterns
    # only rewrites prose, never a lone lowercase word, so the bank is mapped here)
    sys.path.insert(0, os.path.dirname(HERE))
    from review_patterns import _US_MAP
    bank = {lvl: [] for lvl in LEVELS}
    seen = set()
    for it in items:
        w = it["word"].strip().lower()
        if w in _US_MAP:
            print("  american spelling: %s -> %s" % (w, _US_MAP[w]))
            w = _US_MAP[w]
        lvl = it.get("level", "easy").strip().lower()
        if not w.isalpha():
            print("  skipped (not a single alphabetic word):", w)
            continue
        if w in seen:
            print("  dup skipped:", w)
            continue
        if lvl not in bank:
            print("  unknown level %r for %s -> easy" % (lvl, w))
            lvl = "easy"
        seen.add(w)
        bank[lvl].append(w)
    for lvl in LEVELS:
        print("  %-6s %3d words" % (lvl, len(bank[lvl])))
        if not bank[lvl]:
            raise SystemExit("level %s has no words" % lvl)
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
def us_spellings():
    """review_patterns' British -> American word map (every listed suffix form), lowercase."""
    sys.path.insert(0, os.path.dirname(HERE))
    from review_patterns import _US_MAP
    return dict(sorted(_US_MAP.items()))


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
        "welcomeHeader": "Welcome to One Word!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play One Word!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "One Word",
        "tut1Text": "Two teams, Red and Blue, chase the same secret password. The cluegiver types <b>exactly one word</b>; the rest of the team agrees on <b>one guess</b>, and any of them can type it. Get it on the first clue and it is worth <b>10 points</b>.",
        "tut2Header": "Passing the word",
        "tut2Text": "Miss, and the same password slides across to the other team for <b>one point less</b> - 10, 9, 8... down to 1. Every clue given so far stays on the board, so each new clue can build on the last.",
        "tut3Header": "Legal clues",
        "tut3Text": "One word only. <b>No part of the password</b>, no hyphens, no made-up words - names and places are fine. An illegal clue <b>kills the word</b> and nobody scores it.",
        "tut4Header": "Volunteer to give clues",
        "tut4Text": "Before every password, each team picks its <b>cluegiver</b>: the first player to press <b>ME!</b> gives the clues for that password. Everyone else on the team guesses together. Talk it over out loud - but cluegivers, keep quiet!",
        "tut5Header": "Winning",
        "tut5Text": "When a team reaches <b>25</b>, <b>both teams</b> play a <b>Lightning Round</b>, the leading team first: 10 passwords, 60 seconds, <b>2 points</b> each. The cluegiver holds the password card and a <b>PASS</b> card, gives one-word clues out loud, and clicks the password when the team gets it. A passed password still goes on the board, crossed out in red, and a Lightning Round ends when all 10 have been played. The higher score wins the round, then the host decides whether to play another round.",
        # team setup
        "fmtPassedCard": "❌ ($1)",
        # cluegivers volunteer (Ankit 2026-10-10): first press of ME! on each team, before every password and
        # before each team's Lightning Round
        "giverTitle": "Cluegiver",
        "fmtWhoGives": "($1) team: who gives the clues for this password? First to press ME! does it.",
        "fmtWhoGivesLightning": "($1) team: who gives the clues in your Lightning Round? First to press ME! does it.",
        "meTargets": ["ME!"],
        "meOptions": {"ME!": opt(like, "green")},
        "fmtGiverLine": "($1) cluegiver: ($2)",
        "redName": "Red",
        "blueName": "Blue",
        "redColor": RED_HEX,
        "blueColor": BLUE_HEX,
        # board
        "fmtSlotLabel": "($1) pts - ($2)",
        "fmtGuessRight": "($1) ✅",
        "fmtGuessWrong": "($1) ❌",
        "noGuessLabel": "no guess ❌",
        "noClueLabel": "no clue ❌",
        # round / word flow
        "fmtGameClip": "One Word - round ($1)",
        "fmtGameHeader": "Round ($1)",
        "fmtPasswordHeader": "The password is ($1)",
        "passwordText": "Give ONE word. No part of the password, no hyphens. Keep it to yourself - and no talking!",
        # clue
        "clueTitle": "Your one-word clue",
        "fmtClueQuestion": "The password is ($1), worth ($2). Type ONE word that will make team ($3) say it.",
        "illegalHeader": "Illegal clue!",
        "fmtIllegalText": "($1)'s clue \"($2)\" breaks the rules - it shares part of the password <b>($3)</b> or isn't one word. The word is forfeited, nobody scores.",
        "fmtClueAnnounce": "($1) ($2)'s clue: ($3)",
        "fmtClueAnnounceText": "Team ($1), your guess? Worth ($2).",
        # guess
        "guessTitle": "Your guess",
        "fmtGuessQuestion": "($1)'s clue: \"($2)\". One guess for ($3) points - what is the password?",
        "judgeTitle": "Count it?",
        "fmtJudgeQuestion": "Team ($1) guessed \"($2)\". The password is ($3). Close enough to count?",
        "countItTargets": ["Count it!", "No"],
        "countItOptions": {"Count it!": opt(like, "green"), "No": opt(dislike, "red")},
        # hit / miss
        "fmtHitHeader": "Team ($1) got it: ($2)!",
        "fmtHitText": "<b>($1)</b> scores ($2) points for ($3).",
        "fmtMissHeader": "Not \"($1)\"",
        "fmtNoClueHeader": "No clue from ($1)",
        "fmtMissText": "The password passes to <b>($1)</b> - now worth ($2).",
        "fmtDeadHeader": "Nobody got ($1)!",
        "deadText": "Ten clues and no luck. On to a new word.",
        # lightning
        "fmtLightningHeader": "($1) reaches ($2) - Lightning Round!",
        "fmtLightningHeader2": "Now ($1) - their Lightning Round!",
        "fmtLightningText": "<b>($1)</b> gives one-word clues out loud, team <b>($2)</b> guesses. 10 passwords, 60 seconds, +2 each. ($1): click the password when it's guessed, or PASS to skip.",
        "fmtLightningClick": "($1): click the password when it's guessed, or PASS to skip it.",
        "passText": "PASS",
        "fmtLightningResultHeader": "Lightning Round: ($1) passwords!",
        "fmtLightningResultText": "<b>($1)</b> banks ($2) bonus points.",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another round?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(like, "green"),
            "Reset scores": opt(like, "blue"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        "fmtKeepHeader": "Playing on to ($1)!",
        "keepText": "Scores stay - this round's target is 25 points further.",
        "redWinsHeader": "Team Red wins!",
        "blueWinsHeader": "Team Blue wins!",
        "tieHeader": "It's a tie!",
        "fmtFinalText": "Final score: Red ($1) - Blue ($2).",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        # content
        "levelNames": LEVELS,
        # British -> American for guesses: "rumour" scores for RUMOR without a host vote (Ankit 2026-10-02)
        "spellUS": us_spellings(),
        "lightningLevel": "easy",
        "wordBank": bank,
    }


# ---------------------------------------------------------------- pieces
def pool_for(level_var):
    """pools[level] if that level was played, else the pristine bank list."""
    return S("getCachedObjectValue", P("objectName", "pools"), C("value", level_var),
             X("defaultValue", S("getCachedObjectValue", P("objectName", "wordBank"),
                                 C("value", level_var), P("defaultValue", []))))


def draw_word(prefix, level_var):
    """saveValueInCache entries that draw <prefix>Password from the level pool.
    prefix "" -> pool/password/passwordUpper/pwLen/pwS; "l" -> lPool/lPassword/..."""
    def nm(base):
        return base if not prefix else prefix + base[0].upper() + base[1:]
    pool = nm("pool")
    pw = nm("password")
    return [
        (pool, S("shuffleList", X("list", pool_for(level_var)))),
        # a dry pool starts over from the bank
        (pool, IF(EQ(X("", length(pool)), P("", 0)),
                  X("", S("getCachedObjectValue", P("objectName", "wordBank"), C("value", level_var), P("defaultValue", []))),
                  C("", pool))),
        (pw, S("selectElement", C("list", pool), P("index", 0))),
        ("pools", S("setCachedObjectFieldValue", P("objectName", "pools"), C("fieldName", level_var),
                    X("value", S("listsSubtract", C("list1", pool), X("list2", one_list(C("", pw))))))),
        (nm("passwordUpper"), S("toUpperCase", C("text", pw))),
        (nm("pwLen"), S("stringLength", C("text", pw))),
        (nm("pwS"), S("formatString", P("format", "($1)s"), C("arg1", pw))),
    ]


def legality_scan_action(clue, clue_len, pw, pw_len, flag):
    """One repeat iteration of the clue legality scan at index repeatIndex:
    interior space/hyphen, clue contains password, password contains clue (len>=3)."""
    return empty(
        ("scanI", cached("repeatIndex")),
        ("scanChar", S("substring", C("text", clue), C("start", "scanI"), X("end", S("inc", C("arg", "scanI"))))),
        ("scanInterior", AND(S("greaterThan", C("arg1", "scanI"), P("arg2", 0)),
                             S("lessThan", C("arg1", "scanI"), X("arg2", S("dec", C("arg", clue_len)))))),
        ("scanBadChar", AND(C("", "scanInterior"),
                            OR(EQ(C("", "scanChar"), P("", " ")), EQ(C("", "scanChar"), P("", "-"))))),
        ("scanHitPw", EQ(X("", S("substring", C("text", clue), C("start", "scanI"),
                                X("end", S("add", C("arg1", "scanI"), C("arg2", pw_len))))),
                         C("", pw))),
        ("scanHitClue", AND(S("greaterThanOrEqual", C("arg1", clue_len), P("arg2", 3)),
                            EQ(X("", S("substring", C("text", pw), C("start", "scanI"),
                                       X("end", S("add", C("arg1", "scanI"), C("arg2", clue_len))))),
                               C("", clue)))),
        (flag, OR(C("", flag), C("", "scanBadChar"), C("", "scanHitPw"), C("", "scanHitClue"))),
    )


def clue_input(actor_var, title_key, question, duration, pw_var, result_var, extra_svc=()):
    preset = {
        "type": "text",
        "terminationCondition": "get_all_values",
        "scope": "player",
        "private": True,
        "checkIfSingle": True,
        "lowerCase": True,
        # clues may be one-word proper nouns (Ankit 2026-10-06): no word check here, only on the guess
        "overrideSpellCheck": True,
        "defaultValue": "",
        "maxCount": 24,
        "sounds.list": ["soundboard.reminder"],
        "sounds.waitForSoundEnd": False,
    }
    return act("createInput", preset=preset, cached_={"title": title_key},
               computed={
                   "actors": one_list(C("", actor_var)),
                   "playList.0": one_list(C("", actor_var)),
                   "options.restrictedWords": one_list(C("", pw_var)),
                   "question": question,
                   "duration": duration,
               },
               svc_=[(result_var, S("toLowerCase", X("text", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                                                 C("value", actor_var), P("defaultValue", "")))))]
               + list(extra_svc))


def guess_input(team_var, title_key, question, duration, result_var, extra_svc=()):
    """A TEAM-scope input: the actor is the guessing team (cached team id), so any guesser can
    submit the one guess; the result is keyed by that team id."""
    preset = {
        "type": "text",
        "terminationCondition": "get_all_values",
        "scope": "team",
        # public, so the other team sees the question and the countdown (players asked, 2026-10-19);
        # it holds only the clue, never the password
        "private": False,
        "lowerCase": True,
        "checkIfValid": True,          # only real words (Ankit 2026-10-06)
        "defaultValue": "",
        "maxCount": 24,
        "sounds.list": ["soundboard.reminder"],
        "sounds.waitForSoundEnd": False,
    }
    return act("createInput", preset=preset, cached_={"title": title_key},
               computed={
                   "actors": one_list(C("", team_var)),
                   "playList.0": S("getPlayersFromTeam", C("teamId", team_var)),
                   "question": question,
                   "duration": duration,
               },
               svc_=[(result_var, S("toLowerCase", X("text", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                                                 C("value", team_var), P("defaultValue", "")))))]
               + list(extra_svc))


def match_entries(guess, pw, pw_s, out):
    """out = guess == pw, or trailing-s either way."""
    return [
        (out, OR(EQ(C("", guess), C("", pw)),
                 EQ(C("", guess), C("", pw_s)),
                 EQ(X("", S("formatString", P("format", "($1)s"), C("arg1", guess))), C("", pw)))),
    ]


def sync_team_scores():
    return update_score([score_entry(C("arg1", "redTeam"), "score", C("arg2", "redScore")),
                         score_entry(C("arg1", "blueTeam"), "score", C("arg2", "blueScore"))])


def widget_hide():
    return act("removeWidget", preset={"id": "GenericCardWidget"})


def widget_show():
    return act("restoreWidget", preset={"id": "GenericCardWidget"})


TEAM_LAYOUT = None   # set in build_game; the team split must precede every input


def wrap_input(action):
    if HIDE_WIDGET_ON_INPUT:
        return [widget_hide(), TEAM_LAYOUT, action, widget_show()]
    return [TEAM_LAYOUT, action]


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
            # each side is two engine teams: its guessers (red / blue) and its cluegiver (redCG / blueCG)
            "red": {"id": "red", "name": "Red Team", "description": "Team Red's guessers", "color": RED_HEX,
                    "roles": ["redPlayer"]},
            "redCG": {"id": "redCG", "name": "Red Cluegiver", "description": "Team Red's cluegiver", "color": RED_HEX,
                      "roles": ["redGiver"]},
            "blue": {"id": "blue", "name": "Blue Team", "description": "Team Blue's guessers", "color": BLUE_HEX,
                     "roles": ["bluePlayer"]},
            "blueCG": {"id": "blueCG", "name": "Blue Cluegiver", "description": "Team Blue's cluegiver", "color": BLUE_HEX,
                       "roles": ["blueGiver"]},
            "all": {"id": "all", "name": "All", "description": "All teams", "color": "#297a4d",
                    "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player", "description": "One clue, one guess.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isRequired": False, "isDefaultRole": True},
            {"roleInfo": {"id": "redPlayer", "name": "Red", "description": "You're on team Red! Guess together - any of you can type the team's guess.",
                          "avatar": assets["red_avatar"], "team": "red", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "redGiver", "name": "Red Cluegiver", "description": "You see the password. Give ONE word.",
                          "avatar": assets["red_avatar"], "team": "redCG", "prefix": "the "}, "isRequired": False},
            {"roleInfo": {"id": "bluePlayer", "name": "Blue", "description": "You're on team Blue! Guess together - any of you can type the team's guess.",
                          "avatar": assets["blue_avatar"], "team": "blue", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "blueGiver", "name": "Blue Cluegiver", "description": "You see the password. Give ONE word.",
                          "avatar": assets["blue_avatar"], "team": "blueCG", "prefix": "the "}, "isRequired": False},
        ],
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        },
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/one_word/winner.json",
                       # Pitfall pattern: plays on the camera of the cluegiver whose turn it is
                       "clue": "https://res.cloudinary.com/liars-club/raw/upload/animations/one_word/clue.json"},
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

    side = lambda color: S("concat", X("list1", S("getPlayersFromTeam", P("teamId", color + "CG"))),
                           X("list2", S("getPlayersFromTeam", P("teamId", color))))
    layout = act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50},
                 computed={"top": side("red"), "bottom": side("blue")})
    global TEAM_LAYOUT
    TEAM_LAYOUT = layout
    highlights = [
        act("removeAllHighlights"),
        act("highlightPlayers", cached_={"listOfPlayers": "redTeam", "color": "redColor"}),
        act("highlightPlayers", cached_={"listOfPlayers": "blueTeam", "color": "blueColor"}),
        layout,
    ]
    teams_from_engine = [
        ("redTeam", side("red")),
        ("blueTeam", side("blue")),
    ]
    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})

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
            ("targetScore", TARGET),
            ("gameNumber", 1),
            ("wordsThisGame", 0),
            ("needNewWord", True),
            ("wordDone", False),
            ("gamePoint", False),
            ("attempt", 0),
            ("value", START_VALUE),
            ("password", ""),
            ("passwordUpper", ""),
            ("pwLen", 0),
            ("pwS", ""),
            ("clue", ""),
            ("clueLen", 0),
            ("clueEmpty", True),
            ("clueIllegal", False),
            ("guess", ""),
            ("hit", False),
            ("close", False),
            ("activeTeam", "red"),
            ("activeIsRed", True),
            ("redLeads", True),
            ("vPool", []),
            ("vVoters", S("createDict", P("keys", []), P("values", []))),
            ("pools", S("createDict", P("keys", []), P("values", []))),
            ("lightningOn", False),
            ("lightningBudget", 0),
            ("lightningHits", 0),
            ("lastCardType", "pass"),
            ("isActionLoop", False),
            ("lWords", []),
            ("lWordsAll", []),
            ("lWordCount", 0),
            ("lIdx", 0),
            ("lPassword", ""),
            ("lPasswordUpper", ""),
            ("lPwLen", 0),
            ("lPwS", ""),
            ("lTeam", "red"),
            ("lColor", RED_HEX),
            ("lTeamList", []),
            ("lName", ""),
            ("lScore", 0),
            ("winnerName", ""),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        # random, even teams (red gets the odd player); cluegivers volunteer before every password
        empty(
            ("shuffled", S("shuffleList", C("list", "players"))),
            ("halfPlayers", S("integerDivide", X("arg1", S("inc", C("arg", "numPlayers"))), P("arg2", 2))),
            ("redTeam", S("sublist", C("list", "shuffled"), P("start", 0), C("end", "halfPlayers"))),
            ("blueTeam", S("sublist", C("list", "shuffled"), C("start", "halfPlayers"), C("end", "numPlayers"))),
        ),
        act("setRole", preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}),
        act("setRole", preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}),
        empty(*teams_from_engine,
              # placeholders until the first password's volunteers
              ("redGiver", S("selectElement", C("list", "redTeam"), P("index", 0))),
              ("blueGiver", S("selectElement", C("list", "blueTeam"), P("index", 0))),
              ),
        *highlights,
        act("showRole", cached_={"from": "redTeam", "to": "players"}),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}),
        # no "teams are set" pop-up: the layout split and team borders already say it
        show_score,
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

    first_iteration = S("greaterThan", C("arg1", "gameLoopIndex"), P("arg2", 0))
    slots = [slot_deck(i) for i in range(1, CLUE_SLOTS + 1)]
    l_slots = [lightning_deck(i) for i in range(1, LIGHTNING_SLOTS + 1)]
    # widget text is black (it also colours the grey prompt box), so the board is a light tint
    main_widget = act("createGenericCardWidget",
                      preset={"dimensions": [3, 4], "decks": grid_3x4(slots), "ratio": str(CARD_RATIO),
                              "backgroundImage": assets["board_light"], "textColor": "black"})
    # Lightning Round board: just the passwords guessed so far
    lightning_widget = act("createGenericCardWidget",
                           preset={"dimensions": [3, 4], "decks": grid_3x4(l_slots), "ratio": str(CARD_RATIO),
                                   "backgroundImage": assets["board_light"], "textColor": "black"})
    create_board = group("Create board", [
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                          "emptyImage": assets["slot_wide"], "label": worth_label(i)})
          for i, d in enumerate(slots, 1)],
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                          "emptyImage": TRANSPARENT})
          for d in SPACERS],
        *[act("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                          "enlargeOnHover": True, "emptyImage": assets["slot_wide"]})
          for d in l_slots],
        # Fishbowl plumbing: the giver's PASS card lives in lPass, the next password is
        # minted into lDraw and dealt, and a clicked card lands in lTemp before it is routed
        act("createCustomDeck", preset={"name": "lPass", "public": True}),
        act("createCustomDeck", preset={"name": "lDraw", "public": True}),
        act("createCustomDeck", preset={"name": "lTemp", "public": True}),
        act("createCustomDeck", preset={"name": "discard", "public": False, "facedown": True, "counter": False}),
        main_widget,
    ], skipCondition=[first_iteration])

    new_game = group("New game", [
        act("startClip", computed={"title": fmt("fmtGameClip", C("", "gameNumber"))}),
        notif(preset={"duration": 3}, cached_={"to": "players", "image": "bannerImg"},
              computed={"header": fmt("fmtGameHeader", C("", "gameNumber"))}),
    ], skipCondition=[NOT(C("arg", "needNewWord")), S("greaterThan", C("arg1", "wordsThisGame"), P("arg2", 0))])

    tier = S("minValue", X("list", S("createList",
                                      X("arg1", S("integerDivide", C("arg1", "wordsThisGame"), P("arg2", 2))),
                                      P("arg2", len(LEVELS) - 1))))
    new_word = group("New word", [
        empty(
            ("needNewWord", False),
            ("wordDone", False),
            ("hit", False),
            ("clueIllegal", False),
            ("clueEmpty", True),
            ("attempt", 0),
            ("value", START_VALUE),
            ("level", S("selectElement", C("list", "levelNames"), X("index", tier))),
            *draw_word("", "level"),
            ("activeIsRed", EQ(X("", S("remainder", C("arg1", "wordsThisGame"), P("arg2", 2))), P("", 0))),
            ("activeTeam", IF(is_red, P("", "red"), P("", "blue"))),
            ("wordsThisGame", S("inc", C("arg", "wordsThisGame"))),
            ("activeName", team_pick("redName", "blueName")),
        ),
        # clear last word's clue cards: every slot. A clue goes in slot attempt+1, and an attempt with no clue (empty
        # or timed out) makes no card, so counting cards left a later slot uncleared (player report 2026-10-10:
        # "a word from a previous round is stuck on the board")
        act("moveCards", preset={"type": "deck", "from": slots, "to": "discard"}),
        act("setDeckLabels", preset={"decks": slots, "labels": [worth_label(i) for i in range(1, CLUE_SLOTS + 1)]}),
        *volunteer("redTeam", "redName", "redGiver", "fmtWhoGives", "redColor"),
        *volunteer("blueTeam", "blueName", "blueGiver", "fmtWhoGives", "blueColor"),
        empty(("givers", S("createList", C("arg1", "redGiver"), C("arg2", "blueGiver")))),
        act("setRole", preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}),
        act("setRole", preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}),
        act("setRole", preset={"roleId": "redGiver"}, cached_={"playerId": "redGiver"}),
        act("setRole", preset={"roleId": "blueGiver"}, cached_={"playerId": "blueGiver"}),
        act("showRole", cached_={"from": "redTeam", "to": "players"}),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}),
        # no public "Word N - X goes first" pop-up: the Clue group animates the giver on turn
        notif(preset={"duration": 5}, cached_={"to": "givers", "text": "passwordText"},
              computed={"header": fmt("fmtPasswordHeader", C("", "passwordUpper"))}),
    ], skipCondition=[NOT(C("arg", "needNewWord"))])

    word_done = cached("wordDone")
    clue_group = group("Clue", [
        empty(
            ("giver", team_pick("redGiver", "blueGiver")),
            ("guessers", S("getPlayersFromTeam", C("teamId", "activeTeam"))),
            ("guessersOnline", S("intersect", C("list1", "guessers"),
                                 X("list2", S("concat", X("list1", S("allConnectedUsers")), X("list2", S("allRobotPlayers")))))),
            ("activeTeamList", team_pick("redTeam", "blueTeam")),
            ("activeName", team_pick("redName", "blueName")),
            ("activeColor", team_pick("redColor", "blueColor")),
            ("giverName", name_of(C("", "giver"))),
            ("clueIllegal", False),
        ),
        act("animateBox", preset={"animation": "clue"}, computed={"userIds": one_list(C("", "giver"))}),
        *wrap_input(clue_input(
            "giver", "clueTitle",
            fmt("fmtClueQuestion", C("", "passwordUpper"), C("", "value"), C("", "activeName")),
            connected_duration("giver", CLUE_SECONDS),
            "password", "clue")),
        empty(
            ("clueLen", S("stringLength", C("text", "clue"))),
            ("clueEmpty", EQ(C("", "clueLen"), P("", 0))),
            ("scanLen", S("maxValue", X("list", S("createList", C("arg1", "clueLen"), C("arg2", "pwLen"))))),
        ),
    ], skipCondition=[word_done])

    scan = group("Legality scan", [legality_scan_action("clue", "clueLen", "password", "pwLen", "clueIllegal")],
                 repeat={"qnt": cached("scanLen")},
                 skipCondition=[word_done, cached("clueEmpty")])

    illegal = group("Illegal clue", [
        empty(("wordDone", True), ("needNewWord", True)),
        notif(preset={"duration": 6, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "header": "illegalHeader", "playList.0": "players"},
              computed={"text": fmt("fmtIllegalText", C("", "giverName"), C("", "clue"), C("", "passwordUpper"))}),
    ], skipCondition=[word_done, NOT(C("arg", "clueIllegal"))])

    slot_name = S("formatString", P("format", "clue_($1)"), X("arg1", S("inc", C("arg", "attempt"))))
    show_clue = group("Show clue and guess", [
        act("createCard", preset={"name": "clueCard", "textColor": "white", "fontHeightPercentage": 16, "facedown": False,
                                  "ratio": CARD_RATIO},
            cached_={"background": "activeColor"},
            computed={"deck": slot_name, "cardText": S("toUpperCase", C("text", "clue"))}),
        act("setDeckLabel", computed={"deck": slot_name,
                                      "label": fmt("fmtSlotLabel", C("", "value"), C("", "giverName"))}),
        # history-panel log line only (isAnnounceOnly = no pop-up): the clue itself is on the
        # board card everyone sees and inside the guessing team's input question
        notif(preset={"duration": 1, "isAnnounceOnly": True}, cached_={"to": "players"},
              computed={"header": fmt("fmtClueAnnounce", C("", "activeName"), C("", "giverName"),
                                      X("", S("toUpperCase", C("text", "clue")))),
                        "text": fmt("fmtClueAnnounceText", C("", "activeName"), C("", "value"))}),
        *wrap_input(guess_input(
            "activeTeam", "guessTitle",
            fmt("fmtGuessQuestion", C("", "giverName"), X("", S("toUpperCase", C("text", "clue"))), C("", "value")),
            # full time while any guesser (or bot) is connected, else 1 s
            IF(S("greaterThan", X("arg1", length("guessersOnline")), P("arg2", 0)),
               P("", GUESS_SECONDS), P("", 1)),
            "guess")),
        empty(
            # the guess in American spelling (unchanged if it isn't a British form), then the usual match
            ("guessUS", S("getCachedObjectValue", P("objectName", "spellUS"), C("value", "guess"), C("defaultValue", "guess"))),
            *match_entries("guessUS", "password", "pwS", "hit"),
            ("guessLen", S("stringLength", C("text", "guess"))),
            # only a near miss (same first three letters) goes to the host
            ("close", AND(NOT(C("arg", "hit")),
                          S("greaterThanOrEqual", C("arg1", "guessLen"), P("arg2", 3)),
                          EQ(X("", S("substring", C("text", "guess"), P("start", 0), P("end", 3))),
                             X("", S("substring", C("text", "password"), P("start", 0), P("end", 3)))))),
        ),
    ], skipCondition=[word_done, cached("clueEmpty")])

    judge = group("Host judges", [
        widget_hide(),
        act("createVote",
            preset={"type": "binary", "terminationCondition": "get_all_votes", "showResultInRealTime": True,
                    "showResultDuration": 1, "showResultDelay": 0, "duration": JUDGE_SECONDS,
                    "oneClick": True, "allowRevoting": False,
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"actors": "host", "title": "judgeTitle", "binaryAnswerAliases": "countItTargets",
                     "pollVoteTargetsOptions": "countItOptions", "playList.0": "host"},
            computed={"question": fmt("fmtJudgeQuestion", C("", "activeName"), C("", "guess"), C("", "passwordUpper"))},
            svc_=[("hit", S("isTargetGotMajority", C("voteResult", "lastActionResult"), C("target", "countItTargets.0")))]),
        widget_show(),
    ], skipCondition=[word_done, cached("clueEmpty"), NOT(C("arg", "close"))])

    hit_group = group("Hit", [
        empty(
            ("redScore", S("add", C("arg1", "redScore"), X("arg2", IF(is_red, C("", "value"), P("", 0))))),
            ("blueScore", S("add", C("arg1", "blueScore"), X("arg2", IF(is_red, P("", 0), C("", "value"))))),
            ("wordDone", True),
            ("needNewWord", True),
        ),
        sync_team_scores(),
        act("setDeckLabel", computed={"deck": slot_name, "label": fmt("fmtGuessRight", X("", S("toUpperCase", C("text", "guess"))))}),
        act("animateBox", preset={"animation": "winner"}, cached_={"userIds": "activeTeamList"}),
        notif(preset={"duration": 5, "sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtHitHeader", C("", "activeName"), C("", "passwordUpper")),
                        "text": fmt("fmtHitText", C("", "activeName"), C("", "value"), C("", "passwordUpper"),
                                    C("", "redScore"), C("", "blueScore"))}),
    ], skipCondition=[word_done, NOT(C("arg", "hit"))])

    miss_group = group("Miss", [
        # the slot this attempt used (attempt is bumped below): its label becomes the guess + ❌
        act("setDeckLabel", computed={
            "deck": slot_name,
            "label": IF(cached("clueEmpty"), C("", "noClueLabel"),
                        X("", IF(EQ(C("", "guessLen"), P("", 0)), C("", "noGuessLabel"),
                                 X("", fmt("fmtGuessWrong", X("", S("toUpperCase", C("text", "guess"))))))))}),
        empty(
            ("attempt", S("inc", C("arg", "attempt"))),
            ("value", S("dec", C("arg", "value"))),
            ("activeIsRed", NOT(is_red)),
            ("activeTeam", IF(is_red, P("", "red"), P("", "blue"))),
            ("activeName", team_pick("redName", "blueName")),
            ("wordDone", EQ(C("", "value"), P("", 0))),
            ("needNewWord", cached("wordDone")),
        ),
        empty(preset={"sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"playList.0": "players"}),
        notif(preset={"duration": 4}, skip=NOT(word_done), cached_={"to": "players", "text": "deadText"},
              computed={"header": fmt("fmtDeadHeader", C("", "passwordUpper"))}),
        notif(preset={"duration": 1, "isAnnounceOnly": True}, skip=word_done, cached_={"to": "players"},
              computed={"header": IF(cached("clueEmpty"),
                                     X("", fmt("fmtNoClueHeader", C("", "giverName"))),
                                     X("", fmt("fmtMissHeader", C("", "guess")))),
                        "text": fmt("fmtMissText", C("", "activeName"), C("", "value"))}),
    ], skipCondition=[word_done, cached("hit")])

    reached = OR(S("greaterThanOrEqual", C("arg1", "redScore"), C("arg2", "targetScore")),
                 S("greaterThanOrEqual", C("arg1", "blueScore"), C("arg2", "targetScore")))
    def lightning_pass(second):
        """The leading team's Lightning Round; second=True is the other team's, played right after
        (Ankit 2026-10-02: players asked that BOTH teams always get a Lightning Round)."""
        # first pass: the leader (worked out once, here); second pass: the other team
        red_leads = cached("lIsRed")
        sfx = "" if not second else " (second team)"
        game_point = group("Game point" + sfx, [
            empty(
                ("gamePoint", True),
                ("lightningOn", True),
                ("lightningBudget", LIGHTNING_SECONDS),
                ("lightningHits", 0),
                ("lastCardType", "pass"),
                *([] if second else [("redLeads", S("greaterThanOrEqual", C("arg1", "redScore"), C("arg2", "blueScore")))]),
            ),
            empty(
                ("lIsRed", cached("redLeads") if not second else NOT(C("arg", "redLeads"))),
                ("lTeam", IF(red_leads, P("", "red"), P("", "blue"))),
                ("lTeamList", IF(red_leads, C("", "redTeam"), C("", "blueTeam"))),
                ("lName", IF(red_leads, C("", "redName"), C("", "blueName"))),
                ("lColor", IF(red_leads, C("", "redColor"), C("", "blueColor"))),
                ("lScore", IF(red_leads, C("", "redScore"), C("", "blueScore"))),
                ("lGiver", IF(red_leads, C("", "redGiver"), C("", "blueGiver"))),
            ),
            *volunteer("lTeamList", "lName", "lGiver", "fmtWhoGivesLightning", "lColor"),
            empty(("lGiverName", name_of(C("", "lGiver")))),
            empty(
                # the round's ten passwords, drawn once from the easy pool (the full bank if the pool is short)
                ("lBank", S("getCachedObjectValue", P("objectName", "wordBank"), C("value", "lightningLevel"),
                            P("defaultValue", []))),
                ("lPoolNow", S("getCachedObjectValue", P("objectName", "pools"), C("value", "lightningLevel"),
                               C("defaultValue", "lBank"))),
                ("lWordsAll", S("shuffleList", X("list", IF(
                    S("greaterThanOrEqual", X("arg1", length("lPoolNow")), P("arg2", LIGHTNING_WORDS)),
                    C("", "lPoolNow"), C("", "lBank"))))),
                ("lWords", S("sublist", C("list", "lWordsAll"), P("start", 0), P("end", LIGHTNING_WORDS))),
                ("pools", S("setCachedObjectFieldValue", P("objectName", "pools"), C("fieldName", "lightningLevel"),
                            X("value", S("listsSubtract", C("list1", "lWordsAll"), C("list2", "lWords"))))),
                ("lWordCount", length("lWords")),
                ("lIdx", 0),
            ),
            # the board becomes the guessed-passwords grid (last Lightning Round's cards cleared)
            act("moveCards", preset={"type": "deck", "from": l_slots, "to": "discard"}),
            copy.deepcopy(lightning_widget),
            act("setImagesRow", preset={"maxHeight": 140, "images": ["transparent"]}),
            act("createCard", preset={"deck": "lPass", "name": "pass", "type": "pass", "background": "#6C6F7F",
                                      "textColor": "white", "fontHeightPercentage": 20, "facedown": False,
                                      "ratio": CARD_RATIO},
                cached_={"cardText": "passText"}),
            notif(preset={"duration": 6, "sounds.list": ["soundboard.gong"], "sounds.waitForSoundEnd": False},
                  cached_={"to": "players", "playList.0": "players"},
                  computed={"header": (fmt("fmtLightningHeader2", C("", "lName")) if second
                                       else fmt("fmtLightningHeader", C("", "lName"), C("", "lScore"))),
                            "text": fmt("fmtLightningText", C("", "lGiverName"), C("", "lName"))}),
            act("animateBox", preset={"animation": "clue"}, computed={"userIds": one_list(C("", "lGiver"))}),
        ], skipCondition=[NOT(C("arg", "wordDone")), NOT(reached)])

        # Fishbowl's turn loop (prod 717ce188 "Round N actions"): PASS card + one password in hand,
        # one click per iteration, the remaining timer carried between clicks
        not_pass = S("notEqual", C("arg1", "lastCardType"), P("arg2", "pass"))
        is_pass = EQ(C("", "lastCardType"), P("", "pass"))
        # every password takes the next slot in the order played (hits AND passes - Ankit 2026-10-06), so all ten
        # fill in; lIdx was already advanced for this password
        l_slot_name = S("formatString", P("format", "lw_($1)"), C("arg1", "lIdx"))
        l_turn = group("Lightning turn" + sfx, [
            # the next of the round's ten: shown once, passed or guessed, never again
            empty(("lPassword", S("selectElement", C("list", "lWords"), C("index", "lIdx"))),
                  ("lPasswordUpper", S("toUpperCase", C("text", "lPassword"))),
                  ("lIdx", S("inc", C("arg", "lIdx")))),
            act("createCard", preset={"deck": "lDraw", "name": "word", "type": "word", "textColor": "white",
                                      "fontHeightPercentage": 16, "facedown": False, "ratio": CARD_RATIO},
                cached_={"background": "lColor", "cardText": "lPasswordUpper"}),
            act("dealDeck", skip=not_pass, preset={"qnt": 1, "deck": "lPass"}, computed={"targets": one_list(C("", "lGiver"))}),
            act("dealDeck", preset={"qnt": 1, "deck": "lDraw"}, computed={"targets": one_list(C("", "lGiver"))}),
            act("showAllPlayersHands"),
            act("playCards",
                preset={"minCards": 1, "maxCards": 1, "oneClick": True, "target": "lTemp"},
                cached_={"actor": "lGiver"},
                computed={"duration": IF(S("contains", X("list", S("allConnectedUsers")), C("element", "lGiver")),
                                         X("", S("maxValue", X("list", S("createList", C("arg1", "lightningBudget"), P("arg2", 1))))),
                                         P("", 1)),
                          "notification": fmt("fmtLightningClick", C("", "lGiverName"))},
                svc_=[("lCardsPlayed", cached("lastActionResult.cards")),
                      ("lastCardType", S("getCardField", X("cardId", S("selectElement", C("list", "lCardsPlayed"), P("index", 0))),
                                         P("field", "type"))),
                      ("lightningBudget", S("getRemainingTimer", C("timerId", "lastActionId")))],
                extra={"postHandler": {"handler": "playOneCardByName", "params": [P("name", "pass")]}}),
            # PASS: the PASS card goes back to its pile; the password leaves the hand and a crossed-out copy
            # (dark grey, red "❌ WORD") takes the next slot so the board shows what was missed
            act("moveCards", skip=not_pass, preset={"type": "deck", "from": "lTemp", "to": "lPass"}),
            act("recallCards", skip=not_pass, preset={"deck": "discard"}, cached_={"targets": "lGiver"}),
            act("createCard", skip=not_pass,
                preset={"name": "passed", "type": "passed", "background": "#3B3B44", "textColor": "#FF5A5A",
                        "fontHeightPercentage": 14, "facedown": False, "ratio": CARD_RATIO},
                computed={"deck": l_slot_name, "cardText": fmt("fmtPassedCard", C("", "lPasswordUpper"))}),
            # guessed: the password lands in the next grid slot for everyone to see
            empty(("lightningHits", S("inc", C("arg", "lightningHits"))),
                  ("redScore", S("add", C("arg1", "redScore"),
                                 X("arg2", IF(EQ(C("", "lTeam"), P("", "red")), P("", LIGHTNING_BONUS), P("", 0))))),
                  ("blueScore", S("add", C("arg1", "blueScore"),
                                  X("arg2", IF(EQ(C("", "lTeam"), P("", "blue")), P("", LIGHTNING_BONUS), P("", 0))))),
                  skip=is_pass, preset={"sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
                  cached_={"playList.0": "players"}),
            act("moveCards", skip=is_pass, preset={"type": "deck", "from": "lTemp"}, computed={"to": l_slot_name}),
        ], skipCondition=[NOT(C("arg", "lightningOn"))])
        # never skipped: isActionLoop must be (re)written on every pass, or outside the
        # Lightning Round the block repeats forever and the game stalls after the first clue
        l_advance = group("Lightning advance" + sfx, [
            empty(("isActionLoop", AND(cached("lightningOn"),
                                       S("greaterThan", C("arg1", "lightningBudget"), P("arg2", 0)),
                                       S("lessThan", C("arg1", "lIdx"), C("arg2", "lWordCount"))))),
        ])
        lightning_loop = [l_turn, l_advance]

        l_result = group("Lightning result" + sfx, [
            empty(("lightningOn", False)),
            act("recallCards", preset={"deck": "discard"}, cached_={"targets": "lGiver"}),
            act("hidePlayersHands", computed={"userIds": one_list(C("", "lGiver"))}),
            sync_team_scores(),
            act("animateBox", preset={"animation": "winner"}, cached_={"userIds": "lTeamList"}),
            notif(preset={"duration": 6}, cached_={"to": "players"},
                  computed={"header": fmt("fmtLightningResultHeader", C("", "lightningHits")),
                            "text": fmt("fmtLightningResultText", C("", "lName"),
                                        X("", S("multiply", C("arg1", "lightningHits"), P("arg2", LIGHTNING_BONUS))),
                                        C("", "redScore"), C("", "blueScore"))}),
        ], skipCondition=[NOT(C("arg", "gamePoint"))])
        return [game_point, lightning_loop, l_result]

    lightning_first = lightning_pass(False)
    lightning_second = lightning_pass(True)

    end_game = group("End game?", [
        act("endClip"),
        widget_hide(),
        play_again_vote(play_again_ref),
        widget_show(),
        empty(("winnerName", IF(cached("playAgain"), P("", ""),
                                X("", IF(S("greaterThan", C("arg1", "redScore"), C("arg2", "blueScore")), P("", "red"),
                                         X("", IF(S("greaterThan", C("arg1", "blueScore"), C("arg2", "redScore")),
                                                  P("", "blue"), P("", "tie")))))))),
    ], skipCondition=[NOT(C("arg", "gamePoint"))], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        empty(("redScore", 0), ("blueScore", 0), ("targetScore", TARGET),
              ("wordsThisGame", 0), ("gameNumber", S("inc", C("arg", "gameNumber")))),
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT(C("arg", "gamePoint")), NOT(C("arg", "reset"))])

    keep_scores = group("Keep scores", [
        empty(("targetScore", S("add", C("arg1", "targetScore"), P("arg2", TARGET))),
              ("wordsThisGame", 0), ("gameNumber", S("inc", C("arg", "gameNumber")))),
        notif(preset={"duration": 4}, cached_={"to": "players", "text": "keepText"},
              computed={"header": fmt("fmtKeepHeader", C("", "targetScore"))}),
    ], skipCondition=[NOT(C("arg", "gamePoint")), cached("reset")])

    round_end = group("Round end", [
        # back from the Lightning Round's guessed grid to the clue board
        dict({"key": main_widget["key"], "skipCondition": NOT(C("arg", "gamePoint"))}, **main_widget),
        act("setImagesRow", skip=NOT(C("arg", "gamePoint")), preset={"maxHeight": 10, "images": ["transparent"]}),
        empty(("gamePoint", False), ("currentMinScore", S("getMinCurrentScore"))),
    ])

    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, create_board, new_game, new_word, clue_group, scan, illegal, show_clue, judge,
            hit_group, miss_group, *lightning_first, *lightning_second, end_game, reset_scores, keep_scores,
            round_end, change_players]

    # ------------------------------------------------------------ transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    fix_pointers = [
        # a pointer at a player who left is parked on the team's first member
        ("redHead", S("selectElement", C("list", "redTeam"), P("index", 0))),
        ("blueHead", S("selectElement", C("list", "blueTeam"), P("index", 0))),
        ("redGiver", IF(S("contains", C("list", "redTeam"), C("element", "redGiver")), C("", "redGiver"), C("", "redHead"))),
        ("blueGiver", IF(S("contains", C("list", "blueTeam"), C("element", "blueGiver")), C("", "blueGiver"), C("", "blueHead"))),
    ]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster, *teams_from_engine,
              ("fewerRed", S("lessThanOrEqual", X("arg1", length("redTeam")), X("arg2", length("blueTeam")))),
              ("newRole", IF(cached("fewerRed"), P("", "redPlayer"), P("", "bluePlayer"))),
              ("newScore", IF(cached("fewerRed"), C("", "redScore"), C("", "blueScore")))),
        act("setRole", cached_={"roleId": "newRole", "playerId": "newPlayer"}),
        empty(*teams_from_engine, *fix_pointers),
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
        raise SystemExit("run scripts/one_word/gen_one_word_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}
    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {'sound_first': True, 'hover': True, 'vertical': True, 'timers': {'Host judges': 20}, 'bots': 'one_word'})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
