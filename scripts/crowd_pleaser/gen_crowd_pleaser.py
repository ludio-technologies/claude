#!/usr/bin/env python3
"""Generate game_jsons/crowd_pleaser.json - Crowd Pleaser (retheme of Family Feud).

Red vs Blue (One Word's two-team setup). A round is one board: a question and
4-8 ranked answers with panel counts, hidden face-down on a [3,4] widget.
  Face-off  - one player per team (rotating) types an answer, both at once (15 s).
              The higher-ranked hit takes control; matched answers are revealed.
  Play/pass - the controlling team votes Play or Pass.
  Play      - the playing team answers one player at a time (20 s each). A hit
              flips that answer's tile and adds its count to the bank; a miss is
              a strike. Clearing the board wins the bank.
  Steal     - three strikes: the other team's face-off player types ONE answer
              (25 s, confer aloud). Hit = they take the whole bank.
  Bank x multiplier (x1, x1, x2, x3 from round 4 on) goes to the round winner.
First to 300 wins -> Fast Money for the leading team: one player, five quick
questions, 20 s each, panel counts add up; 200+ = bonus (+100). Then the host's
play-again vote.

Structure (flat gameLoop - ONE ITERATION = ONE ANSWER ATTEMPT), driven by a
cached `phase` string (faceoff / playpass / play / steal / over / idle):
    Tutorial -> Create board (once) -> New game -> New round -> Face-off input
    -> Face-off judge red/blue (near miss only) -> Face-off resolve
    -> Play or pass -> Answer -> Judge -> Hit | Strike -> Steal -> Steal judge
    -> Steal resolve -> Round over -> Fast Money intro -> Fast Money x5
    -> Fast Money result -> End game? -> Reset / Keep -> Round end -> Change players

Board reveal = the answer card is created face-up in a hidden `stage` deck and
moved with `moveCards facedown:true` into its face-down slot deck (cardback =
numbered tile); a hit calls `flipOverTopCard` on that slot (Hot Streak / Rat in
the Kitchen pattern). The slot label then shows the count.

Answer matching (no list-filter / substring-search selectors in the engine):
  * auto hit: the lower-cased guess is IN the answer's alias list, precomputed
    at build time (text, bank aliases, singular/plural, the/a/an/my variants);
  * near miss: guess (4+ letters) shares its first 4 letters with an unrevealed
    answer -> the host gets a binary "Count it?" vote (One Word's judge);
  * anything else is a strike.

Content: new_games_2026/content/crowd_pleaser.json (main boards + `fast` boards)
-> strings.Default.boardBank / fastBank as lists of {q, n, a[8], c[8], k[8], s[8]}
(padded to 8 so every dotted index is safe under eager evaluation). Draw pools
are lists of bank INDEXES (mainPool / fastPool), consumed without repeats and
refilled from boardIndexes / fastIndexes when dry. The strings bank is never
written.

  python3 scripts/crowd_pleaser/gen_crowd_pleaser.py    # write game_jsons/crowd_pleaser.json

Standard kit (tutorial mixVote, play-again vote) is copied from
new_games_2026/templates/{enigma,emeralds}.json in the hoisted-strings form the
validator accepts (same as One Word / Ballpark / Expired).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "crowd_pleaser.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "crowd_pleaser.json")
ASSETS_JSON = os.path.join(HERE, "crowd_pleaser_assets.json")

# ---------------------------------------------------------------- tunables
TARGET = 300              # points to win a game
MAX_ANS = 8               # board slots
MULTIPLIERS = [1, 1, 2, 3]   # round 1, 2, 3, 4+ (index = min(round-1, 3))
STRIKES_MAX = 3
FACEOFF_SECONDS = 15
FACEOFF_TRIES = 3         # face-offs with no hit before control goes to the tie-break team
ANSWER_SECONDS = 20
STEAL_SECONDS = 25
JUDGE_SECONDS = 15
PLAYPASS_SECONDS = 15
FAST_QUESTIONS = 5
FAST_SECONDS = 20
FAST_BONUS_AT = 200
FAST_BONUS_POINTS = 100
STEM = 4                  # letters compared for the host "near miss" judgement
ARTICLES = ["the ", "a ", "an ", "my "]
# The validator warns when createInput / createVote fire with the widget visible.
# True (default, 0 warnings) hides the board around every prompt and puts the
# board state (question, revealed answers, strikes) in the prompt text instead.
HIDE_WIDGET_ON_INPUT = True

RED_HEX = "#D83232"
BLUE_HEX = "#4EC1D0"
BG = "#14213D"
TEXT = "white"
BORDER = "#FCA311"
CARD_BG = "#F5F1E6"
CARD_TEXT = "#101422"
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


def GE(a, b):
    return S("greaterThanOrEqual", _p(a, "arg1"), _p(b, "arg2"))


def GT(a, b):
    return S("greaterThan", _p(a, "arg1"), _p(b, "arg2"))


def LT(a, b):
    return S("lessThan", _p(a, "arg1"), _p(b, "arg2"))


def LE(a, b):
    return S("lessThanOrEqual", _p(a, "arg1"), _p(b, "arg2"))


def ADD(a, b):
    return S("add", _p(a, "arg1"), _p(b, "arg2"))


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


def contains(list_p, elem_p):
    return S("contains", _p(list_p, "list"), _p(elem_p, "element"))


def elem(list_p, idx_p):
    return S("selectElement", _p(list_p, "list"), _p(idx_p, "index"))


def clamp0(var):
    return S("maxValue", X("list", S("createList", C("arg1", var), P("arg2", 0))))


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
    """1-based slot deck name."""
    return "ans_%d" % i


def slot_from_idx(idx_var):
    """Deck name for a 0-based cached index."""
    return S("formatString", P("format", "ans_($1)"), X("arg1", S("inc", C("arg", idx_var))))


# ---------------------------------------------------------------- content
def variants(text):
    """All typed strings that count as this answer (lower case)."""
    t = " ".join(text.lower().split())
    base = {t}
    if t.endswith("ies"):
        base.add(t[:-3] + "y")
    if t.endswith("es"):
        base.add(t[:-2])
    if t.endswith("s"):
        base.add(t[:-1])
    else:
        base.add(t + "s")
        base.add(t + "es")
    if t.endswith("y") and not t.endswith(("ay", "ey", "oy", "uy")):
        base.add(t[:-1] + "ies")
    out = set()
    for b in base:
        out.add(b)
        out.add(b.replace("-", " "))
        out.add(b.replace("-", ""))
    return out


def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    main, fast = [], []
    seen_q = set()
    for it in items:
        q = it["question"].strip()
        if q.lower() in seen_q:
            print("  dup question skipped:", q)
            continue
        seen_q.add(q.lower())
        answers = it["answers"]
        if not 3 <= len(answers) <= MAX_ANS:
            raise SystemExit("board %r needs 3-%d answers" % (q, MAX_ANS))
        counts = [int(a["count"]) for a in answers]
        if counts != sorted(counts, reverse=True) or sum(counts) > 100:
            raise SystemExit("board %r: counts must be descending and sum <= 100" % q)
        texts, aliases, stems = [], [], []
        for a in answers:
            text = a["text"].strip()
            al = set()
            for v in [text] + list(a.get("aliases", [])):
                al.update(variants(v))
            texts.append(text)
            aliases.append(sorted(al))
            stems.append(text.lower()[:STEM])
        n = len(answers)
        pad = MAX_ANS - n
        board = {
            "q": q,
            "n": n,
            "a": texts + [""] * pad,
            "c": counts + [0] * pad,
            "k": aliases + [[] for _ in range(pad)],
            "s": stems + ["#" * STEM] * pad,     # never equals a typed prefix
        }
        (fast if it.get("fast") else main).append(board)
    print("  %d main boards, %d fast boards" % (len(main), len(fast)))
    if len(main) < 4 or len(fast) < FAST_QUESTIONS:
        raise SystemExit("need at least 4 main boards and %d fast boards" % FAST_QUESTIONS)
    return main, fast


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
def build_strings(main, fast):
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
        "welcomeHeader": "Welcome to Crowd Pleaser!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Crowd Pleaser!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Crowd Pleaser",
        "tut1Text": "We asked our panel a question - \"Name something people lose at the beach\" - and put their <b>top answers</b> on the board, face down, ranked by how many people said each one. Red and Blue fight over every board.",
        "tut2Header": "The face-off",
        "tut2Text": "One player from each team types an answer at the same time. The <b>higher-ranked</b> answer takes control, and both answers go up on the board if they're there. The team in control can <b>play</b> the board or <b>pass</b> it across.",
        "tut3Header": "Playing the board",
        "tut3Text": "The playing team answers <b>one player at a time</b>, in turn. A hit flips that tile and adds its count to the <b>bank</b>. A miss - or an answer already showing - is a <b>strike</b>. Clear the whole board and the bank is yours.",
        "tut4Header": "Three strikes = a steal",
        "tut4Text": "After three strikes the other team confers and gets <b>one</b> answer. Hit anything still hidden and they <b>steal the whole bank</b>; miss and the playing team keeps it. Rounds 3 and 4 are worth double and triple.",
        "tut5Header": "Winning",
        "tut5Text": "First team to <b>300</b> wins and plays <b>Fast Money</b>: one player, five quick questions, 20 seconds each. The panel counts add up - reach <b>200</b> for the bonus. Then the host decides whether to play on.",
        # team setup
        "captainsTitle": "First face-off",
        "fmtPickCaptains": "($1), pick the two players who face off first - one leads Red, the other leads Blue.",
        "redName": "Red",
        "blueName": "Blue",
        "redColor": RED_HEX,
        "blueColor": BLUE_HEX,
        "teamsHeader": "Teams are set!",
        "fmtTeamsText": "<b>Red</b>: ($1)<br/><b>Blue</b>: ($2)<br/>First to ($3) wins.",
        # board
        "questionLabel": "Question",
        "bankLabel": "Bank",
        "strikesLabel": "Strikes",
        "scoreLabel": "Score",
        "blankLabel": "",
        "readyText": "Get ready!",
        "fmtScoreCard": "Red ($1) - Blue ($2)",
        "fmtNumber": "($1)",
        "strikeMarks": ["-", "X", "X X", "X X X"],
        "fmtPointsWord": "($1) points",
        "notOnBoard": "not on the board",
        "noAnswerWord": "no answer",
        "nothingYet": "nothing yet",
        # game / round flow
        "fmtGameClip": "Crowd Pleaser - game ($1)",
        "fmtGameHeader": "Game ($1) - first to ($2)!",
        "gameText": "Every board starts with a face-off. Higher answer takes control, then play or pass. Three strikes and the other team can steal.",
        "fmtRoundHeader": "Round ($1) - worth x($2)",
        "fmtRoundText": "<b>($1)</b><br/>Face-off: <b>($2)</b> for Red vs <b>($3)</b> for Blue. Both type your best answer - the higher one on the board takes control.",
        # face-off
        "faceoffTitle": "Face-off!",
        "fmtFaceoffQuestion": "($1) Type your best answer. The higher-ranked answer takes control of the board.",
        "fmtFaceoffAgainQuestion": "($1) Nobody hit the board - your turn. Type your best answer.",
        "fmtControlHeader": "($1) takes control!",
        "fmtDefaultControlHeader": "Three misses - ($1) takes control by default",
        "faceoffNobodyHeader": "Nobody hit the board - next two up!",
        "fmtFaceoffText": "<b>($1)</b> (Red): \"($2)\" - ($3)<br/><b>($4)</b> (Blue): \"($5)\" - ($6)",
        # judge
        "judgeTitle": "Count it?",
        "fmtJudgeQuestion": "($1) said \"($2)\". Does that count as ($3)?",
        "countItTargets": ["Count it!", "No"],
        "countItOptions": {"Count it!": opt(like, "green"), "No": opt(dislike, "red")},
        # play or pass
        "playPassTitle": "Play or pass?",
        "fmtPlayPassQuestion": "($1), you have control. Play this board yourselves, or pass it to ($2)?",
        "playPassTargets": ["Play", "Pass"],
        "playPassOptions": {"Play": opt(like, "green"), "Pass": opt(dislike, "blue")},
        "fmtPlaysHeader": "($1) plays the board!",
        "fmtPassHeader": "($1) passes - ($2) plays the board!",
        "fmtPlaysText": "One answer at a time, in turn. Three strikes and <b>($1)</b> can steal the bank.",
        # answering
        "answerTitle": "Your answer",
        "fmtAnswerQuestion": "($1)  |  On the board so far: ($2)  |  Strikes: ($3). Type ONE answer.",
        "fmtHitHeader": "($1): ($2) - ($3) points!",
        "fmtClearedHeader": "($1) clears the board!",
        "fmtHitText": "Bank: <b>($1)</b>. ($2) of ($3) answers found.",
        "fmtStrikeHeader": "Strike ($1)!",
        "fmtNotOnBoardText": "\"($1)\" is not on the board.",
        "fmtDupText": "\"($1)\" is already up there!",
        "fmtNoAnswerText": "($1) didn't answer in time.",
        # steal
        "fmtStealHeader": "($1) can steal!",
        "fmtStealText": "Three strikes. <b>($1)</b>, confer with your team, then type ONE answer. Hit anything still hidden and ($2) takes the whole bank of ($3).",
        "stealTitle": "Steal!",
        "fmtStealQuestion": "($1)  |  Already showing: ($2)  |  ($3) answers still hidden. ONE answer to steal the bank.",
        "fmtStolenHeader": "($1) steals the bank!",
        "fmtNotStolenHeader": "No steal - ($1) keeps the bank",
        "fmtStealResultText": "<b>($1)</b> said \"($2)\" - ($3).",
        # round over
        "fmtRoundWinHeader": "($1) wins the round: ($2) x ($3) = ($4)!",
        "fmtRoundWinText": "First to ($3) wins.",
        # fast money
        "fmtFastHeader": "($1) reaches ($2) - Fast Money!",
        "fmtFastText": "<b>($1)</b>, five quick questions, 20 seconds each. Our panel's counts add up - reach ($2) for the bonus!",
        "fastTitle": "Fast Money",
        "fmtFastQuestion": "Question ($1) of ($2): ($3)",
        "fmtFastHitHeader": "\"($1)\" - ($2) points!",
        "fmtFastMissHeader": "\"($1)\" - not on our list",
        "fmtFastRunningText": "Fast Money total: <b>($1)</b>",
        "fmtFastBonusHeader": "($1) points - FAST MONEY BONUS!",
        "fmtFastNoBonusHeader": "($1) points - so close!",
        "fmtFastBonusText": "<b>($1)</b> banks ($2) bonus points for ($3).",
        "fmtFastNoBonusText": "($1) needed for the bonus.",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another game?",
        "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
        "keepScoresResetScoresOptions": {
            "Keep scores": opt(like, "green"),
            "Reset scores": opt(like, "blue"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        "fmtKeepHeader": "Playing on to ($1)!",
        "keepText": "Scores stay - the next target is 300 points further.",
        "redWinsHeader": "Team Red wins!",
        "blueWinsHeader": "Team Blue wins!",
        "tieHeader": "It's a tie!",
        "fmtFinalText": "Final score: Red ($1) - Blue ($2).",
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        # content + tables
        "multipliers": MULTIPLIERS,
        "boardBank": main,
        "fastBank": fast,
        "boardIndexes": list(range(len(main))),
        "fastIndexes": list(range(len(fast))),
    }


# ---------------------------------------------------------------- pieces
def draw_board(pool, indexes, bank, prefix):
    """svc entries: draw one board (by index) from `pool`, refilling from `indexes` when dry,
    and unpack it into <prefix>Question / N / Texts / Counts / Aliases / Stems."""
    obj = prefix + "Board"

    def field(f, default):
        return S("getCachedObjectValue", P("objectName", obj), P("value", f), P("defaultValue", default))
    return [
        (pool, IF(EQ(X("", length(pool)), P("", 0)), X("", S("shuffleList", C("list", indexes))), C("", pool))),
        (prefix + "Index", elem(C("", pool), P("", 0))),
        (pool, S("sublist", C("list", pool), P("start", 1), X("end", length(pool)))),
        (obj, elem(C("", bank), C("", prefix + "Index"))),
        (prefix + "Question", field("q", "")),
        (prefix + "N", field("n", 0)),
        (prefix + "Texts", field("a", [""] * MAX_ANS)),
        (prefix + "Counts", field("c", [0] * MAX_ANS)),
        (prefix + "Aliases", field("k", [[] for _ in range(MAX_ANS)])),
        (prefix + "Stems", field("s", ["#" * STEM] * MAX_ANS)),
    ]


def match_cascade(out, guess_var, aliases_var):
    """out = lowest answer index whose alias list contains the guess, else -1."""
    entries = [(out, -1)]
    for i in reversed(range(MAX_ANS)):
        entries.append((out, IF(contains(C("", "%s.%d" % (aliases_var, i)), C("", guess_var)),
                                P("", i), C("", out))))
    return entries


def near_cascade(out, guess_var, stems_var, revealed_var):
    """out = lowest UNREVEALED answer index whose 4-letter stem equals the guess's, else -1."""
    entries = [(out, -1)]
    for i in reversed(range(MAX_ANS)):
        entries.append((out, IF(AND(NOT(contains(C("", revealed_var), P("", i))),
                                    EQ(C("", guess_var + "Stem"), C("", "%s.%d" % (stems_var, i)))),
                                P("", i), C("", out))))
    return entries


def text_input(actors_sel, playlist_sel, title_key, question, duration, extra_preset=None):
    preset = {
        "type": "text",
        "terminationCondition": "get_all_values",
        "scope": "player",
        "private": True,
        "lowerCase": True,
        "overrideSpellCheck": True,
        "defaultValue": "",
        "maxCount": 30,
        "sounds.list": ["soundboard.reminder"],
        "sounds.waitForSoundEnd": False,
    }
    if extra_preset:
        preset.update(extra_preset)
    cached_ = {"title": title_key}
    computed = {"question": question}
    for field, sel in (("actors", actors_sel), ("playList.0", playlist_sel)):
        p = _p(sel, field)
        (cached_ if p["type"] == "cached" else computed)[field] = p["value"]
    if isinstance(duration, dict):
        computed["duration"] = duration
    else:
        preset["duration"] = duration
    return act("createInput", preset=preset, cached_=cached_, computed=computed)


def read_input(result_var, actor_var):
    """svc entries: read one actor's typed text, lower-case it and strip a leading
    article (the/a/an/my) so 'the remote' matches the REMOTE alias list; then the
    length and the 4-letter stem used by the near-miss check."""
    entries = [(result_var, S("toLowerCase", X("text", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                                          C("value", actor_var), P("defaultValue", "")))))]
    for art in ARTICLES:
        n = len(art)
        entries.append((result_var, IF(
            EQ(X("", S("substring", C("text", result_var), P("start", 0), P("end", n))), P("", art)),
            X("", S("substring", C("text", result_var), P("start", n), P("end", 64))),   # end clamps to the length; maxCount is 30
            C("", result_var))))
    entries.append((result_var + "Len", S("stringLength", C("text", result_var))))
    entries.append((result_var + "Stem", S("substring", C("text", result_var), P("start", 0), P("end", STEM))))
    return entries


def judge_vote(question, out_entries):
    return act("createVote",
               preset={"type": "binary", "terminationCondition": "get_all_votes", "showResultInRealTime": True,
                       "showResultDuration": 1, "showResultDelay": 0, "duration": JUDGE_SECONDS,
                       "oneClick": True, "allowRevoting": False,
                       "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
               cached_={"actors": "host", "title": "judgeTitle", "binaryAnswerAliases": "countItTargets",
                        "pollVoteTargetsOptions": "countItOptions", "playList.0": "host"},
               computed={"question": question},
               svc_=[("judged", S("isTargetGotMajority", C("voteResult", "lastActionResult"), C("target", "countItTargets.0")))]
               + list(out_entries))


def card_refresh(deck, name, text_sel, font, bg, color):
    return [
        act("moveCards", preset={"type": "deck", "from": deck, "to": "discard"}),
        act("createCard", preset={"deck": deck, "name": name, "background": bg, "textColor": color,
                                  "fontHeightPercentage": font, "ratio": 1.6},
            computed={"cardText": text_sel}),
    ]


def score_card_refresh():
    return card_refresh("score", "scoreCard", fmt("fmtScoreCard", C("", "redScore"), C("", "blueScore")), 11, BG, TEXT)


def bank_card_refresh(value_var="bank"):
    return card_refresh("bank", "bankCard", fmt("fmtNumber", C("", value_var)), 34, BORDER, CARD_TEXT)


def strikes_card_refresh():
    return card_refresh("strikes", "strikesCard", elem(C("", "strikeMarks"), C("", "strikes")), 30, BG, RED_HEX)


def question_card_refresh(text_sel):
    return card_refresh("question", "questionCard", text_sel, 7, CARD_BG, CARD_TEXT)


def reveal_slot(idx_var, count_var, skip, delay=None):
    """Flip the slot for a 0-based cached index and label it with its count."""
    preset = {"delay": delay} if delay else None
    return [
        act("flipOverTopCard", skip=skip, preset=preset, computed={"deck": slot_from_idx(idx_var)}),
        act("setDeckLabel", skip=skip, computed={"deck": slot_from_idx(idx_var),
                                                 "label": fmt("fmtPointsWord", C("", count_var))}),
    ]


def add_revealed(idx_var, text_var, cond):
    """svc entries appending index + text to the revealed bookkeeping when cond."""
    joined = S("formatString", P("format", "($1), ($2)"), C("arg1", "revealedText"), C("arg2", text_var))
    return [
        ("revealedIdx", IF(cond, X("", S("append", C("list", "revealedIdx"), C("element", idx_var))), C("", "revealedIdx"))),
        ("revealedText", IF(cond,
                            X("", IF(EQ(C("", "revealedText"), P("", "")), C("", text_var), X("", joined))),
                            C("", "revealedText"))),
        ("revealedCount", length("revealedIdx")),
    ]


def sync_team_scores():
    return update_score([score_entry(C("arg1", "redTeam"), "score", C("arg2", "redScore")),
                         score_entry(C("arg1", "blueTeam"), "score", C("arg2", "blueScore"))])


def widget_hide():
    return act("removeWidget", preset={"id": "GenericCardWidget"})


def widget_show():
    return act("restoreWidget", preset={"id": "GenericCardWidget"})


def wrap_prompt(action):
    if HIDE_WIDGET_ON_INPUT:
        return [widget_hide(), action, widget_show()]
    return [action]


def sound(alias, skip=None):
    return empty(skip=skip, preset={"sounds.list": ["soundboard." + alias], "sounds.waitForSoundEnd": False},
                 cached_={"playList.0": "players"})


# ---------------------------------------------------------------- build
def build_game(main, fast, assets, kit):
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
                    "roles": ["redPlayer", "redFace"]},
            "blue": {"id": "blue", "name": "Blue Team", "description": "The Blue team", "color": BLUE_HEX,
                     "roles": ["bluePlayer", "blueFace"]},
            "all": {"id": "all", "name": "All", "description": "All teams", "color": "#297a4d",
                    "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Player", "description": "Name what the panel said.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isRequired": False, "isDefaultRole": True},
            {"roleInfo": {"id": "redPlayer", "name": "Red", "description": "You're on team Red!",
                          "avatar": assets["red_avatar"], "team": "red", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "redFace", "name": "Red Face-Off", "description": "You face off for Red this round.",
                          "avatar": assets["red_avatar"], "team": "red", "prefix": "the "}, "isRequired": False},
            {"roleInfo": {"id": "bluePlayer", "name": "Blue", "description": "You're on team Blue!",
                          "avatar": assets["blue_avatar"], "team": "blue", "prefix": "a "}, "isRequired": False},
            {"roleInfo": {"id": "blueFace", "name": "Blue Face-Off", "description": "You face off for Blue this round.",
                          "avatar": assets["blue_avatar"], "team": "blue", "prefix": "the "}, "isRequired": False},
        ],
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
        },
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/crowd_pleaser/winner.json"},
        "soundboard": {"default": {
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp3",
            "gong": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/gong.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }},
        "strings": {"Default": build_strings(main, fast)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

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
    def face_roles(skip=None):
        return [
            act("setRole", skip=skip, preset={"roleId": "redPlayer"}, cached_={"playerId": "redTeam"}),
            act("setRole", skip=skip, preset={"roleId": "bluePlayer"}, cached_={"playerId": "blueTeam"}),
            act("setRole", skip=skip, preset={"roleId": "redFace"}, cached_={"playerId": "redFace"}),
            act("setRole", skip=skip, preset={"roleId": "blueFace"}, cached_={"playerId": "blueFace"}),
            act("showRole", skip=skip, cached_={"from": "redTeam", "to": "players"}),
            act("showRole", skip=skip, cached_={"from": "blueTeam", "to": "players"}),
        ]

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
            ("roundInGame", 0),
            ("needNewBoard", True),
            ("phase", "idle"),
            ("gamePoint", False),
            ("mainPool", []),
            ("fastPool", []),
            ("mainIndex", 0),
            ("mainBoard", {}),
            ("mainQuestion", ""),
            ("mainN", 0),
            ("prevN", 0),
            ("mainTexts", [""] * MAX_ANS),
            ("mainCounts", [0] * MAX_ANS),
            ("mainAliases", [[] for _ in range(MAX_ANS)]),
            ("mainStems", ["#" * STEM] * MAX_ANS),
            ("fastIndex", 0),
            ("fastBoard", {}),
            ("fastQuestion", ""),
            ("fastN", 0),
            ("fastTexts", [""] * MAX_ANS),
            ("fastCounts", [0] * MAX_ANS),
            ("fastAliases", [[] for _ in range(MAX_ANS)]),
            ("fastStems", ["#" * STEM] * MAX_ANS),
            ("multiplier", 1),
            ("bank", 0),
            ("strikes", 0),
            ("revealedIdx", []),
            ("revealedText", ""),
            ("revealedCount", 0),
            ("faceTries", 0),
            ("redGuess", ""),
            ("redGuessLen", 0),
            ("redGuessStem", ""),
            ("blueGuess", ""),
            ("blueGuessLen", 0),
            ("blueGuessStem", ""),
            ("redIdx", -1),
            ("blueIdx", -1),
            ("redNear", -1),
            ("blueNear", -1),
            ("redHit", False),
            ("blueHit", False),
            ("judged", False),
            ("controlIsRed", True),
            ("playIsRed", True),
            ("playTeamList", []),
            ("otherTeamList", []),
            ("playPtr", ""),
            ("answerer", ""),
            ("guess", ""),
            ("guessLen", 0),
            ("guessStem", ""),
            ("mIdx", -1),
            ("nIdx", -1),
            ("dup", False),
            ("hit", False),
            ("near", False),
            ("cleared", False),
            ("stealer", ""),
            ("sGuess", ""),
            ("sGuessLen", 0),
            ("sGuessStem", ""),
            ("fGuess", ""),
            ("fGuessLen", 0),
            ("fGuessStem", ""),
            ("sIdx", -1),
            ("sNear", -1),
            ("sHit", False),
            ("sDup", False),
            ("roundWinnerIsRed", True),
            ("fastPlayer", ""),
            ("fastTotal", 0),
            ("fastQ", 0),
            ("leadRed", True),
            ("winnerName", ""),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        # host picks the two first face-off players; they seed the two teams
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
                ("padOne", elem(C("", "padPool"), P("", 0))),
                ("captains", IF(GE(C("", "pickedCount"), P("", 2)),
                                X("", S("sublist", C("list", "picked"), P("start", 0), P("end", 2))),
                                X("", IF(EQ(C("", "pickedCount"), P("", 1)),
                                         X("", S("append", C("list", "picked"), C("element", "padOne"))),
                                         X("", S("sublist", C("list", "padPool"), P("start", 0), P("end", 2))))))),
                ("captains", S("shuffleList", C("list", "captains"))),
                # explicit selectElement: the proven way to get a SCALAR id out of a vote list
                ("redFirst", elem(C("", "captains"), P("", 0))),
                ("blueFirst", elem(C("", "captains"), P("", 1))),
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
              # pointers sit one BEFORE the first face-off player so nextPlayer lands on them in round 1
              ("redFace", S("prevPlayer", C("playersList", "redTeam"), C("playerId", "redFirst"))),
              ("blueFace", S("prevPlayer", C("playersList", "blueTeam"), C("playerId", "blueFirst")))),
        *highlights,
        act("showRole", cached_={"from": "redTeam", "to": "players"}),
        act("showRole", cached_={"from": "blueTeam", "to": "players"}),
        show_score,
        notif(preset={"duration": 6},
              cached_={"to": "players", "header": "teamsHeader"},
              computed={"text": fmt("fmtTeamsText",
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "redTeam"))), P("readable", True))),
                                    X("", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "blueTeam"))), P("readable", True))),
                                    C("", "targetScore"))}),
    ]

    # ------------------------------------------------------------ loop
    tutorial = group("Tutorial", [
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    first_iteration = GT(C("", "gameLoopIndex"), P("", 0))
    slots = [slot_deck(i) for i in range(1, MAX_ANS + 1)]
    top_row = ["question", "bank", "strikes", "score"]
    create_board = group("Create board", [
        act("createCustomDeck", preset={"name": "question", "public": True, "facedown": False, "counter": False},
            cached_={"label": "questionLabel"}),
        act("createCustomDeck", preset={"name": "bank", "public": True, "facedown": False, "counter": False},
            cached_={"label": "bankLabel"}),
        act("createCustomDeck", preset={"name": "strikes", "public": True, "facedown": False, "counter": False},
            cached_={"label": "strikesLabel"}),
        act("createCustomDeck", preset={"name": "score", "public": True, "facedown": False, "counter": False},
            cached_={"label": "scoreLabel"}),
        *[act("createCustomDeck", preset={"name": slot_deck(i), "public": True, "facedown": True, "counter": False,
                                          "cardback": assets["back_%d" % i], "emptyImage": assets["slot_empty"]},
              cached_={"label": "blankLabel"})
          for i in range(1, MAX_ANS + 1)],
        act("createCustomDeck", preset={"name": "stage", "public": False, "facedown": False, "counter": False}),
        act("createCustomDeck", preset={"name": "discard", "public": False, "facedown": True, "counter": False}),
        act("createGenericCardWidget",
            preset={"dimensions": [3, 4], "decks": top_row + slots, "ratio": "1.6",
                    "backgroundImage": assets["board"]}),
        act("createCard", preset={"deck": "question", "name": "questionCard", "background": CARD_BG, "textColor": CARD_TEXT,
                                  "fontHeightPercentage": 7, "ratio": 1.6},
            cached_={"cardText": "readyText"}),
        act("createCard", preset={"deck": "bank", "name": "bankCard", "background": BORDER, "textColor": CARD_TEXT,
                                  "fontHeightPercentage": 34, "ratio": 1.6},
            computed={"cardText": fmt("fmtNumber", C("", "bank"))}),
        act("createCard", preset={"deck": "strikes", "name": "strikesCard", "background": BG, "textColor": RED_HEX,
                                  "fontHeightPercentage": 30, "ratio": 1.6},
            computed={"cardText": elem(C("", "strikeMarks"), C("", "strikes"))}),
        act("createCard", preset={"deck": "score", "name": "scoreCard", "background": BG, "textColor": TEXT,
                                  "fontHeightPercentage": 11, "ratio": 1.6},
            computed={"cardText": fmt("fmtScoreCard", C("", "redScore"), C("", "blueScore"))}),
    ], skipCondition=[first_iteration])

    need_board = cached("needNewBoard")
    new_game = group("New game", [
        act("startClip", computed={"title": fmt("fmtGameClip", C("", "gameNumber"))}),
        notif(preset={"duration": 5}, cached_={"to": "players", "text": "gameText"},
              computed={"header": fmt("fmtGameHeader", C("", "gameNumber"), C("", "targetScore"))}),
    ], skipCondition=[NOT(need_board), GT(C("", "roundInGame"), P("", 0))])

    mult_index = S("minValue", X("list", S("createList",
                                            X("arg1", S("dec", C("arg", "roundInGame"))),
                                            P("arg2", len(MULTIPLIERS) - 1))))
    new_round = group("New round", [
        empty(
            ("needNewBoard", False),
            ("roundInGame", S("inc", C("arg", "roundInGame"))),
            ("multiplier", elem(C("", "multipliers"), X("", mult_index))),
            ("bank", 0),
            ("strikes", 0),
            ("revealedIdx", []),
            ("revealedText", ""),
            ("revealedCount", 0),
            ("faceTries", 0),
            ("cleared", False),
            ("phase", "faceoff"),
            *draw_board("mainPool", "boardIndexes", "boardBank", "main"),
            ("redFace", S("nextPlayer", C("playersList", "redTeam"), C("playerId", "redFace"))),
            ("blueFace", S("nextPlayer", C("playersList", "blueTeam"), C("playerId", "blueFace"))),
            ("faceoffPair", S("createList", C("arg1", "redFace"), C("arg2", "blueFace"))),
        ),
        # clear last round's answer cards (only the slots that were used)
        *[act("moveCards", skip=LT(C("", "prevN"), P("", i)),
              preset={"type": "deck", "from": slot_deck(i), "to": "discard"})
          for i in range(1, MAX_ANS + 1)],
        act("setDeckLabels", preset={"decks": slots, "labels": [""] * MAX_ANS}),
        # lay the new board face-down: create each answer card in the hidden stage
        # deck, then move it face-down into its numbered slot
        *sum([[
            act("createCard", skip=LT(C("", "mainN"), P("", i)),
                preset={"deck": "stage", "name": "a_%d" % i, "background": CARD_BG, "textColor": CARD_TEXT,
                        "fontHeightPercentage": 12, "ratio": 1.6},
                computed={"cardText": S("toUpperCase", C("text", "mainTexts.%d" % (i - 1)))}),
            act("moveCards", skip=LT(C("", "mainN"), P("", i)),
                preset={"type": "deck", "from": "stage", "to": slot_deck(i), "qnt": 1, "facedown": True}),
        ] for i in range(1, MAX_ANS + 1)], []),
        *question_card_refresh(cached("mainQuestion")),
        *bank_card_refresh(),
        *strikes_card_refresh(),
        *face_roles(),
        notif(preset={"duration": 6},
              cached_={"to": "players"},
              computed={"header": fmt("fmtRoundHeader", C("", "roundInGame"), C("", "multiplier")),
                        "text": fmt("fmtRoundText", C("", "mainQuestion"),
                                    X("", name_of(C("", "redFace"))), X("", name_of(C("", "blueFace"))))}),
    ], skipCondition=[NOT(need_board)])

    def in_phase(p):
        return EQ(C("", "phase"), P("", p))

    def not_phase(p):
        return NOT(in_phase(p))

    faceoff_q = IF(EQ(C("", "faceTries"), P("", 0)),
                   X("", fmt("fmtFaceoffQuestion", C("", "mainQuestion"))),
                   X("", fmt("fmtFaceoffAgainQuestion", C("", "mainQuestion"))))
    faceoff_input = group("Face-off input", [
        *wrap_prompt(text_input(cached("faceoffPair"), cached("faceoffPair"), "faceoffTitle", faceoff_q, FACEOFF_SECONDS)),
        empty(
            *read_input("redGuess", "redFace"),
            *read_input("blueGuess", "blueFace"),
            *match_cascade("redIdx", "redGuess", "mainAliases"),
            *match_cascade("blueIdx", "blueGuess", "mainAliases"),
            *near_cascade("redNear", "redGuess", "mainStems", "revealedIdx"),
            *near_cascade("blueNear", "blueGuess", "mainStems", "revealedIdx"),
            ("redNear", IF(AND(EQ(C("", "redIdx"), P("", -1)), GE(C("", "redGuessLen"), P("", STEM))), C("", "redNear"), P("", -1))),
            ("blueNear", IF(AND(EQ(C("", "blueIdx"), P("", -1)), GE(C("", "blueGuessLen"), P("", STEM))), C("", "blueNear"), P("", -1))),
            ("redNearC", clamp0("redNear")),
            ("blueNearC", clamp0("blueNear")),
        ),
    ], skipCondition=[not_phase("faceoff")])

    judge_red = group("Face-off judge Red", [
        *wrap_prompt(judge_vote(
            fmt("fmtJudgeQuestion", X("", name_of(C("", "redFace"))), C("", "redGuess"),
                X("", S("toUpperCase", X("text", elem(C("", "mainTexts"), C("", "redNearC")))))),
            [("redIdx", IF(cached("judged"), C("", "redNear"), C("", "redIdx")))])),
    ], skipCondition=[not_phase("faceoff"), LT(C("", "redNear"), P("", 0))])

    judge_blue = group("Face-off judge Blue", [
        *wrap_prompt(judge_vote(
            fmt("fmtJudgeQuestion", X("", name_of(C("", "blueFace"))), C("", "blueGuess"),
                X("", S("toUpperCase", X("text", elem(C("", "mainTexts"), C("", "blueNearC")))))),
            [("blueIdx", IF(cached("judged"), C("", "blueNear"), C("", "blueIdx")))])),
    ], skipCondition=[not_phase("faceoff"), LT(C("", "blueNear"), P("", 0))])

    red_hit = cached("redHit")
    blue_hit = cached("blueHit")
    same_idx = cached("sameIdx")
    tie_red = cached("tieRed")
    retry = cached("faceRetry")
    side_result = lambda hit_var, count_var, len_var: IF(
        cached(hit_var), X("", fmt("fmtPointsWord", C("", count_var))),
        X("", IF(EQ(C("", len_var), P("", 0)), C("", "noAnswerWord"), C("", "notOnBoard"))))
    faceoff_resolve = group("Face-off resolve", [
        empty(
            ("redHit", GE(C("", "redIdx"), P("", 0))),
            ("blueHit", GE(C("", "blueIdx"), P("", 0))),
            ("redIdxC", clamp0("redIdx")),
            ("blueIdxC", clamp0("blueIdx")),
            ("redCount", IF(red_hit, X("", elem(C("", "mainCounts"), C("", "redIdxC"))), P("", 0))),
            ("blueCount", IF(blue_hit, X("", elem(C("", "mainCounts"), C("", "blueIdxC"))), P("", 0))),
            ("redText", elem(C("", "mainTexts"), C("", "redIdxC"))),
            ("blueText", elem(C("", "mainTexts"), C("", "blueIdxC"))),
            ("sameIdx", AND(red_hit, blue_hit, EQ(C("", "redIdx"), C("", "blueIdx")))),
            ("blueNew", AND(blue_hit, NOT(same_idx))),
            ("anyHit", OR(red_hit, blue_hit)),
            ("faceTries", S("inc", C("arg", "faceTries"))),
            ("tieRed", EQ(X("", S("remainder", C("arg1", "roundInGame"), P("arg2", 2))), P("", 1))),
            ("redWins", AND(red_hit, OR(NOT(blue_hit), LT(C("", "redIdx"), C("", "blueIdx")), AND(same_idx, tie_red)))),
            ("blueWins", AND(blue_hit, OR(NOT(red_hit), LT(C("", "blueIdx"), C("", "redIdx")), AND(same_idx, NOT(tie_red))))),
            ("faceRetry", AND(NOT(C("", "anyHit")), LT(C("", "faceTries"), P("", FACEOFF_TRIES)))),
            ("faceDefault", AND(NOT(C("", "anyHit")), NOT(retry))),
            ("controlIsRed", OR(C("", "redWins"), AND(NOT(C("", "blueWins")), tie_red))),
            ("bank", ADD(C("", "bank"), X("", ADD(C("", "redCount"), X("", IF(same_idx, P("", 0), C("", "blueCount"))))))),
            *add_revealed("redIdx", "redText", red_hit),
            *add_revealed("blueIdx", "blueText", cached("blueNew")),
            ("phase", IF(retry, P("", "faceoff"), P("", "playpass"))),
            # a retried face-off moves both teams' pointers on
            ("redFace", IF(retry, X("", S("nextPlayer", C("playersList", "redTeam"), C("playerId", "redFace"))), C("", "redFace"))),
            ("blueFace", IF(retry, X("", S("nextPlayer", C("playersList", "blueTeam"), C("playerId", "blueFace"))), C("", "blueFace"))),
            ("faceoffPair", S("createList", C("arg1", "redFace"), C("arg2", "blueFace"))),
            ("controlName", IF(cached("controlIsRed"), C("", "redName"), C("", "blueName"))),
        ),
        *reveal_slot("redIdx", "redCount", NOT(red_hit)),
        *reveal_slot("blueIdx", "blueCount", NOT(C("arg", "blueNew")), delay=0.5),
        *bank_card_refresh(),
        *face_roles(NOT(retry)),
        notif(preset={"duration": 6},
              cached_={"to": "players", "playList.0": "players"},
              computed={
                  "sounds.list": IF(cached("anyHit"), P("", ["soundboard.success"]), P("", ["soundboard.failure"])),
                  "header": IF(cached("anyHit"), X("", fmt("fmtControlHeader", C("", "controlName"))),
                               X("", IF(retry, C("", "faceoffNobodyHeader"),
                                        X("", fmt("fmtDefaultControlHeader", C("", "controlName")))))),
                  "text": fmt("fmtFaceoffText",
                              X("", name_of(C("", "redFace"))), C("", "redGuess"), X("", side_result("redHit", "redCount", "redGuessLen")),
                              X("", name_of(C("", "blueFace"))), C("", "blueGuess"), X("", side_result("blueHit", "blueCount", "blueGuessLen"))),
              }),
    ], skipCondition=[not_phase("faceoff")])

    control_red = cached("controlIsRed")
    play_red = cached("playIsRed")
    play_pass = group("Play or pass", [
        empty(
            ("controlTeamList", IF(control_red, C("", "redTeam"), C("", "blueTeam"))),
            ("controlName", IF(control_red, C("", "redName"), C("", "blueName"))),
            ("notControlName", IF(control_red, C("", "blueName"), C("", "redName"))),
        ),
        *wrap_prompt(act("createVote",
                         preset={"type": "target_poll", "terminationCondition": "get_all_votes", "showResultInRealTime": True,
                                 "showResultDuration": 1, "duration": PLAYPASS_SECONDS, "oneClick": True,
                                 "allowRevoting": True, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
                         cached_={"actors": "controlTeamList", "playList.0": "controlTeamList", "title": "playPassTitle",
                                  "targets": "playPassTargets", "pollVoteTargetsOptions": "playPassOptions"},
                         computed={"question": fmt("fmtPlayPassQuestion", C("", "controlName"), C("", "notControlName"))},
                         svc_=[("passed", S("isTargetGotMajority", C("voteResult", "lastActionResult"), C("target", "playPassTargets.1")))])),
        empty(
            ("playIsRed", OR(AND(control_red, NOT(C("", "passed"))), AND(NOT(control_red), cached("passed")))),
            ("playTeamList", IF(play_red, C("", "redTeam"), C("", "blueTeam"))),
            ("otherTeamList", IF(play_red, C("", "blueTeam"), C("", "redTeam"))),
            ("playName", IF(play_red, C("", "redName"), C("", "blueName"))),
            ("otherName", IF(play_red, C("", "blueName"), C("", "redName"))),
            ("playPtr", IF(play_red, C("", "redFace"), C("", "blueFace"))),
            ("phase", "play"),
        ),
        notif(preset={"duration": 5}, cached_={"to": "players"},
              computed={"header": IF(cached("passed"), X("", fmt("fmtPassHeader", C("", "controlName"), C("", "playName"))),
                                     X("", fmt("fmtPlaysHeader", C("", "playName")))),
                        "text": fmt("fmtPlaysText", C("", "otherName"))}),
    ], skipCondition=[not_phase("playpass")])

    revealed_or_nothing = IF(EQ(C("", "revealedText"), P("", "")), C("", "nothingYet"), C("", "revealedText"))
    answer = group("Answer", [
        empty(
            ("answerer", S("nextPlayer", C("playersList", "playTeamList"), C("playerId", "playPtr"))),
            ("playPtr", cached("answerer")),
            ("answererName", name_of(C("", "answerer"))),
        ),
        *wrap_prompt(text_input(
            one_list(C("", "answerer")), one_list(C("", "answerer")), "answerTitle",
            fmt("fmtAnswerQuestion", C("", "mainQuestion"), X("", revealed_or_nothing), C("", "strikes")),
            connected_duration("answerer", ANSWER_SECONDS))),
        empty(
            *read_input("guess", "answerer"),
            *match_cascade("mIdx", "guess", "mainAliases"),
            ("dup", contains(C("", "revealedIdx"), C("", "mIdx"))),
            ("hit", AND(GE(C("", "mIdx"), P("", 0)), NOT(C("", "dup")))),
            *near_cascade("nIdx", "guess", "mainStems", "revealedIdx"),
            ("near", AND(EQ(C("", "mIdx"), P("", -1)), GE(C("", "guessLen"), P("", STEM)), GE(C("", "nIdx"), P("", 0)))),
            ("nIdxC", clamp0("nIdx")),
        ),
    ], skipCondition=[not_phase("play")])

    judge = group("Host judges", [
        *wrap_prompt(judge_vote(
            fmt("fmtJudgeQuestion", C("", "answererName"), C("", "guess"),
                X("", S("toUpperCase", X("text", elem(C("", "mainTexts"), C("", "nIdxC")))))),
            [("mIdx", IF(cached("judged"), C("", "nIdx"), C("", "mIdx"))),
             ("hit", OR(C("", "hit"), C("", "judged")))])),
    ], skipCondition=[not_phase("play"), NOT(C("arg", "near"))])

    hit_group = group("Hit", [
        empty(
            ("hitCount", elem(C("", "mainCounts"), C("", "mIdx"))),
            ("hitText", elem(C("", "mainTexts"), C("", "mIdx"))),
            ("bank", ADD(C("", "bank"), C("", "hitCount"))),
            *add_revealed("mIdx", "hitText", P("", True)),
            ("cleared", EQ(C("", "revealedCount"), C("", "mainN"))),
            ("roundWinnerIsRed", cached("playIsRed")),
            ("phase", IF(cached("cleared"), P("", "over"), P("", "play"))),
        ),
        *reveal_slot("mIdx", "hitCount", None),
        *bank_card_refresh(),
        notif(preset={"duration": 4, "sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": IF(cached("cleared"), X("", fmt("fmtClearedHeader", C("", "playName"))),
                                     X("", fmt("fmtHitHeader", C("", "answererName"),
                                               X("", S("toUpperCase", C("text", "hitText"))), C("", "hitCount")))),
                        "text": fmt("fmtHitText", C("", "bank"), C("", "revealedCount"), C("", "mainN"))}),
    ], skipCondition=[not_phase("play"), NOT(C("arg", "hit"))])

    strike = group("Strike", [
        empty(
            ("strikes", S("inc", C("arg", "strikes"))),
            ("phase", IF(GE(C("", "strikes"), P("", STRIKES_MAX)), P("", "steal"), P("", "play"))),
        ),
        *strikes_card_refresh(),
        notif(preset={"duration": 4, "sounds.list": ["soundboard.failure"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtStrikeHeader", C("", "strikes")),
                        "text": IF(EQ(C("", "guessLen"), P("", 0)), X("", fmt("fmtNoAnswerText", C("", "answererName"))),
                                   X("", IF(cached("dup"), X("", fmt("fmtDupText", C("", "guess"))),
                                            X("", fmt("fmtNotOnBoardText", C("", "guess"))))))}),
    ], skipCondition=[not_phase("play"), cached("hit")])

    hidden_left = S("subtract", C("arg1", "mainN"), C("arg2", "revealedCount"))
    steal = group("Steal", [
        empty(
            ("stealer", IF(play_red, C("", "blueFace"), C("", "redFace"))),
            ("stealerName", name_of(C("", "stealer"))),
        ),
        notif(preset={"duration": 5, "sounds.list": ["soundboard.gong"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtStealHeader", C("", "otherName")),
                        "text": fmt("fmtStealText", C("", "stealerName"), C("", "otherName"), C("", "bank"))}),
        *wrap_prompt(text_input(
            one_list(C("", "stealer")), one_list(C("", "stealer")), "stealTitle",
            fmt("fmtStealQuestion", C("", "mainQuestion"), X("", revealed_or_nothing), X("", hidden_left)),
            connected_duration("stealer", STEAL_SECONDS))),
        empty(
            *read_input("sGuess", "stealer"),
            *match_cascade("sIdx", "sGuess", "mainAliases"),
            ("sDup", contains(C("", "revealedIdx"), C("", "sIdx"))),
            ("sHit", AND(GE(C("", "sIdx"), P("", 0)), NOT(C("", "sDup")))),
            *near_cascade("sNear", "sGuess", "mainStems", "revealedIdx"),
            ("sNearOn", AND(EQ(C("", "sIdx"), P("", -1)), GE(C("", "sGuessLen"), P("", STEM)), GE(C("", "sNear"), P("", 0)))),
            ("sNearC", clamp0("sNear")),
        ),
    ], skipCondition=[not_phase("steal")])

    steal_judge = group("Steal judge", [
        *wrap_prompt(judge_vote(
            fmt("fmtJudgeQuestion", C("", "stealerName"), C("", "sGuess"),
                X("", S("toUpperCase", X("text", elem(C("", "mainTexts"), C("", "sNearC")))))),
            [("sIdx", IF(cached("judged"), C("", "sNear"), C("", "sIdx"))),
             ("sHit", OR(C("", "sHit"), C("", "judged")))])),
    ], skipCondition=[not_phase("steal"), NOT(C("arg", "sNearOn"))])

    s_hit = cached("sHit")
    steal_resolve = group("Steal resolve", [
        empty(
            ("sIdxC", clamp0("sIdx")),
            ("sCount", IF(s_hit, X("", elem(C("", "mainCounts"), C("", "sIdxC"))), P("", 0))),
            ("sText", elem(C("", "mainTexts"), C("", "sIdxC"))),
            ("bank", ADD(C("", "bank"), C("", "sCount"))),
            *add_revealed("sIdx", "sText", s_hit),
            ("roundWinnerIsRed", OR(AND(s_hit, NOT(play_red)), AND(NOT(s_hit), play_red))),
            ("phase", "over"),
        ),
        *reveal_slot("sIdx", "sCount", NOT(s_hit)),
        *bank_card_refresh(),
        notif(preset={"duration": 5},
              cached_={"to": "players", "playList.0": "players"},
              computed={
                  "sounds.list": IF(s_hit, P("", ["soundboard.success"]), P("", ["soundboard.failure"])),
                  "header": IF(s_hit, X("", fmt("fmtStolenHeader", C("", "otherName"))),
                               X("", fmt("fmtNotStolenHeader", C("", "playName")))),
                  "text": fmt("fmtStealResultText", C("", "stealerName"), C("", "sGuess"),
                              X("", side_result("sHit", "sCount", "sGuessLen"))),
              }),
    ], skipCondition=[not_phase("steal")])

    rw_red = cached("roundWinnerIsRed")
    round_over = group("Round over", [
        empty(
            ("roundPoints", S("multiply", C("arg1", "bank"), C("arg2", "multiplier"))),
            ("redScore", ADD(C("", "redScore"), X("", IF(rw_red, C("", "roundPoints"), P("", 0))))),
            ("blueScore", ADD(C("", "blueScore"), X("", IF(rw_red, P("", 0), C("", "roundPoints"))))),
            ("roundWinnerName", IF(rw_red, C("", "redName"), C("", "blueName"))),
            ("roundWinnerList", IF(rw_red, C("", "redTeam"), C("", "blueTeam"))),
            ("needNewBoard", True),
            ("prevN", cached("mainN")),
            ("phase", "idle"),
            ("gamePoint", OR(GE(C("", "redScore"), C("", "targetScore")), GE(C("", "blueScore"), C("", "targetScore")))),
        ),
        # show the rest of the board
        *sum([[
            act("flipOverTopCard", skip=OR(LE(C("", "mainN"), P("", i)), contains(C("", "revealedIdx"), P("", i))),
                preset={"delay": 0.6}, computed={"deck": S("formatString", P("format", "ans_($1)"), P("arg1", i + 1))}),
            act("setDeckLabel", skip=OR(LE(C("", "mainN"), P("", i)), contains(C("", "revealedIdx"), P("", i))),
                preset={"deck": slot_deck(i + 1)}, computed={"label": fmt("fmtPointsWord", C("", "mainCounts.%d" % i))}),
        ] for i in range(MAX_ANS)], []),
        sync_team_scores(),
        *score_card_refresh(),
        act("animateBox", preset={"animation": "winner"}, cached_={"userIds": "roundWinnerList"}),
        notif(preset={"duration": 6, "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtRoundWinHeader", C("", "roundWinnerName"), C("", "bank"),
                                      C("", "multiplier"), C("", "roundPoints")),
                        "text": fmt("fmtRoundWinText", C("", "redScore"), C("", "blueScore"), C("", "targetScore"))}),
    ], skipCondition=[not_phase("over")])

    game_point = cached("gamePoint")
    lead_red = cached("leadRed")
    fast_intro = group("Fast Money intro", [
        empty(
            ("leadRed", GE(C("", "redScore"), C("", "blueScore"))),
            ("fName", IF(lead_red, C("", "redName"), C("", "blueName"))),
            ("fTeamList", IF(lead_red, C("", "redTeam"), C("", "blueTeam"))),
            ("fScore", IF(lead_red, C("", "redScore"), C("", "blueScore"))),
            ("fastPlayer", IF(lead_red,
                              X("", S("nextPlayer", C("playersList", "redTeam"), C("playerId", "redFace"))),
                              X("", S("nextPlayer", C("playersList", "blueTeam"), C("playerId", "blueFace"))))),
            ("fastPlayerName", name_of(C("", "fastPlayer"))),
            ("fastTotal", 0),
            ("fastQ", 0),
        ),
        *bank_card_refresh("fastTotal"),
        notif(preset={"duration": 7, "sounds.list": ["soundboard.gong"], "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players"},
              computed={"header": fmt("fmtFastHeader", C("", "fName"), C("", "fScore")),
                        "text": fmt("fmtFastText", C("", "fastPlayerName"), P("", FAST_BONUS_AT))}),
    ], skipCondition=[NOT(game_point)])

    f_hit = cached("fHit")
    fast_question = group("Fast Money question", [
        empty(
            ("fastQ", S("inc", C("arg", "fastQ"))),
            *draw_board("fastPool", "fastIndexes", "fastBank", "fast"),
        ),
        *wrap_prompt(text_input(
            one_list(C("", "fastPlayer")), one_list(C("", "fastPlayer")), "fastTitle",
            fmt("fmtFastQuestion", C("", "fastQ"), P("", FAST_QUESTIONS), C("", "fastQuestion")),
            connected_duration("fastPlayer", FAST_SECONDS))),
        empty(
            *read_input("fGuess", "fastPlayer"),
            *match_cascade("fIdx", "fGuess", "fastAliases"),
            ("fHit", GE(C("", "fIdx"), P("", 0))),
            ("fIdxC", clamp0("fIdx")),
            ("fCount", IF(f_hit, X("", elem(C("", "fastCounts"), C("", "fIdxC"))), P("", 0))),
            ("fastTotal", ADD(C("", "fastTotal"), C("", "fCount"))),
        ),
        *bank_card_refresh("fastTotal"),
        notif(preset={"duration": 3},
              cached_={"to": "players", "playList.0": "players"},
              computed={
                  "sounds.list": IF(f_hit, P("", ["soundboard.success"]), P("", ["soundboard.failure"])),
                  "header": IF(f_hit, X("", fmt("fmtFastHitHeader", C("", "fGuess"), C("", "fCount"))),
                               X("", fmt("fmtFastMissHeader", C("", "fGuess")))),
                  "text": fmt("fmtFastRunningText", C("", "fastTotal")),
              }),
    ], repeat={"qnt": FAST_QUESTIONS}, skipCondition=[NOT(game_point)])

    bonus = cached("fastBonus")
    fast_result = group("Fast Money result", [
        empty(
            ("fastBonus", GE(C("", "fastTotal"), P("", FAST_BONUS_AT))),
            ("redScore", ADD(C("", "redScore"), X("", IF(AND(bonus, lead_red), P("", FAST_BONUS_POINTS), P("", 0))))),
            ("blueScore", ADD(C("", "blueScore"), X("", IF(AND(bonus, NOT(lead_red)), P("", FAST_BONUS_POINTS), P("", 0))))),
        ),
        sync_team_scores(),
        *score_card_refresh(),
        act("animateBox", skip=NOT(bonus), preset={"animation": "winner"}, cached_={"userIds": "fTeamList"}),
        notif(preset={"duration": 7},
              cached_={"to": "players", "playList.0": "players"},
              computed={
                  "sounds.list": IF(bonus, P("", ["soundboard.gong"]), P("", ["soundboard.clap"])),
                  "header": IF(bonus, X("", fmt("fmtFastBonusHeader", C("", "fastTotal"))),
                               X("", fmt("fmtFastNoBonusHeader", C("", "fastTotal")))),
                  "text": IF(bonus,
                             X("", fmt("fmtFastBonusText", C("", "fastPlayerName"), P("", FAST_BONUS_POINTS), C("", "fName"),
                                       C("", "redScore"), C("", "blueScore"))),
                             X("", fmt("fmtFastNoBonusText", P("", FAST_BONUS_AT), C("", "redScore"), C("", "blueScore")))),
              }),
    ], skipCondition=[NOT(game_point)])

    end_game = group("End game?", [
        act("endClip"),
        widget_hide(),
        play_again_vote(play_again_ref),
        widget_show(),
        empty(("winnerName", IF(cached("playAgain"), P("", ""),
                                X("", IF(GT(C("", "redScore"), C("", "blueScore")), P("", "red"),
                                         X("", IF(GT(C("", "blueScore"), C("", "redScore")),
                                                  P("", "blue"), P("", "tie")))))))),
    ], skipCondition=[NOT(game_point)], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        empty(("redScore", 0), ("blueScore", 0), ("targetScore", TARGET),
              ("roundInGame", 0), ("gameNumber", S("inc", C("arg", "gameNumber")))),
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
        *score_card_refresh(),
    ], skipCondition=[NOT(game_point), NOT(C("arg", "reset"))])

    keep_scores = group("Keep scores", [
        empty(("targetScore", ADD(C("", "targetScore"), P("", TARGET))),
              ("roundInGame", 0), ("gameNumber", S("inc", C("arg", "gameNumber")))),
        notif(preset={"duration": 4}, cached_={"to": "players", "text": "keepText"},
              computed={"header": fmt("fmtKeepHeader", C("", "targetScore"))}),
    ], skipCondition=[NOT(game_point), cached("reset")])

    round_end = group("Round end", [
        empty(("gamePoint", False), ("currentMinScore", S("getMinCurrentScore"))),
    ])

    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, create_board, new_game, new_round, faceoff_input, judge_red, judge_blue, faceoff_resolve,
            play_pass, answer, judge, hit_group, strike, steal, steal_judge, steal_resolve, round_over,
            fast_intro, fast_question, fast_result, end_game, reset_scores, keep_scores, round_end, change_players]

    # ------------------------------------------------------------ transitions
    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    fix_pointers = [
        # a pointer at a player who left is parked on the team's first member
        ("redHead", elem(C("", "redTeam"), P("", 0))),
        ("blueHead", elem(C("", "blueTeam"), P("", 0))),
        ("redFace", IF(contains(C("", "redTeam"), C("", "redFace")), C("", "redFace"), C("", "redHead"))),
        ("blueFace", IF(contains(C("", "blueTeam"), C("", "blueFace")), C("", "blueFace"), C("", "blueHead"))),
        ("faceoffPair", S("createList", C("arg1", "redFace"), C("arg2", "blueFace"))),
        ("playTeamList", IF(play_red, C("", "redTeam"), C("", "blueTeam"))),
        ("otherTeamList", IF(play_red, C("", "blueTeam"), C("", "redTeam"))),
        ("playPtr", IF(contains(C("", "playTeamList"), C("", "playPtr")), C("", "playPtr"),
                       X("", elem(C("", "playTeamList"), P("", 0))))),
    ]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster, *teams_from_engine,
              ("fewerRed", LE(X("", length("redTeam")), X("", length("blueTeam")))),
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
    main_boards, fast_boards = load_bank(CONTENT)
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/crowd_pleaser/gen_crowd_pleaser_assets.py first (needs %s)" % ASSETS_JSON)
    assets = {k: v["url"] for k, v in json.load(open(ASSETS_JSON)).items()}
    game = build_game(main_boards, fast_boards, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {'sound_first': True, 'hover': True, 'vertical': True, 'timers': {'Face-off input': 20, 'Face-off judge Red': 20, 'Face-off judge Blue': 20, 'Play or pass': 20, 'Host judges': 20, 'Steal judge': 20}, 'bots': 'crowd_pleaser'})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))


if __name__ == "__main__":
    main()
