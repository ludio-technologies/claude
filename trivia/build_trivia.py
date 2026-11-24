#!/usr/bin/env python3
"""Turn a trivia question bank into the two Ludio game setups.

  python3 trivia/build_trivia.py                 # build + validate, write files
  python3 trivia/build_trivia.py --deploy fri    # also PATCH that night to prod
  python3 trivia/build_trivia.py --deploy both

Reads  trivia/questions_<batch>.json   (the question bank - the only file a
                                        writer should ever edit)
       trivia/assets_<batch>.json      (uploaded asset dimensions)
Writes game_jsons/ankits_<night>_trivia_<batch>.json

The game loop is patched IDEMPOTENTLY on top of whatever is live, so this can
be run any number of times without stacking edits.

One game from one bank, on the template instead of a live setup (the Trivia
Studio path; bank.schema.json describes the bank):
  python3 trivia/build_trivia.py --bank my_bank.json --assets my_assets.json --out game.json
  python3 trivia/build_trivia.py --save-template     # refresh template/trivia_base.json
"""
import argparse, copy, json, os, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BATCH = "138"

# The game's shape comes from the bank's optional "format" block; these are the
# defaults, which reproduce the classic night (4 categories, 1 veto, 3 rounds):
#   "format": {"vetoes": 1, "timer": 60, "points": 10}
# A round may also carry its own "timer". Rounds played = categories - vetoes,
# and the game ends when the last of them is played: no playoffs, ties share.
# With vetoes, a timer belongs to a CATEGORY, not a round position: nobody knows
# which category will be round 1 until the players have voted.
DEFAULT_FORMAT = {"vetoes": 1, "timer": 60, "points": 10}
ORDINALS = ("first", "second", "third", "fourth")
# Icon + colour for each category tile in the veto vote, letter A..E.
CATEGORY_LOOKS = [
    ("letter_a", "#ebc3a5"), ("letter_b", "#d9d9d9"), ("letter_c", "#f9cb9c"),
    ("letter_d", "#b6d7a8"), ("letter_e", "#ffe599"),
]

IMG_BASE = "https://res.cloudinary.com/liars-club/image/upload"
AUD_BASE = "https://res.cloudinary.com/liars-club/video/upload"
PROD = "https://try.ludio.gg/api/setup/"
STAGING = "https://ptr.ludio.gg/api/setup/"

# Copy that names the night. Carried over from whatever setup is being written
# to, so a staging deploy keeps saying "Friday Night Trivia" rather than
# inheriting production's wording.
TITLE_STRINGS = ("welcomeToAnkitS", "ankitSTriviaNight")
PLACEHOLDER = "https://res.cloudinary.com/liars-club/image/upload/questions_gnh6cx.jpg"


# --------------------------------------------------------------- asset URLs
def img_url(bank, assets, slug, negate=False, w=1200):
    """Compose a delivery URL.

    Two Cloudinary rules are load-bearing here:
      * e_negate must be its OWN component - combined with e_sharpen in one
        component only one effect survives and the negate is silently dropped.
      * the resize must come FIRST - the effect has a ~25MP ceiling and the
        largest source portrait is over it, which returns HTTP 400.
    """
    a = assets.get(slug) or {}
    small = a.get("w") and a.get("h") and (a["w"] < 700 or a["h"] < 700)
    comps = ["w_%d,c_scale,e_sharpen:60" % w if small else "w_%d,c_limit" % w]
    if negate:
        comps.append("e_negate")
    return "%s/%s/%s/%s.jpg" % (IMG_BASE, "/".join(comps), bank["images_folder"], slug)


def aud_url(bank, slug):
    return "%s/%s/%s.mp3" % (AUD_BASE, bank["audio_folder"], slug)


# ------------------------------------------------------------- question data
def game_format(bank):
    """-> the bank's format, defaults filled in and checked, plus the derived counts."""
    fmt = dict(DEFAULT_FORMAT, **bank.get("format", {}))
    n_cat = len(bank["rounds"])
    fmt["categories"] = n_cat
    fmt["rounds_played"] = n_cat - fmt["vetoes"]
    if not 1 <= n_cat <= len(CATEGORY_LOOKS):
        raise SystemExit("%d categories; the veto tiles allow 1-%d"
                         % (n_cat, len(CATEGORY_LOOKS)))
    if not 0 <= fmt["vetoes"] <= min(n_cat - 1, len(ORDINALS)):
        raise SystemExit("%d vetoes with %d categories leaves no round to play"
                         % (fmt["vetoes"], n_cat))
    names = [r["category"] for r in bank["rounds"]]
    if len(set(names)) != len(names):
        raise SystemExit("category names repeat: %s" % names)
    if any(q.get(k) for r in bank["rounds"] for q in r["questions"] for k in ("audio", "audio_short")) \
            and not bank.get("audio_folder"):
        raise SystemExit("questions have audio but the bank has no audio_folder")
    for rnd in bank["rounds"]:
        t = rnd.get("timer", fmt["timer"])
        if not (isinstance(t, int) and 10 <= t <= 300):
            raise SystemExit("round %d (%s): timer %r, want 10-300 seconds"
                             % (rnd["round"], rnd["category"], t))
    return fmt


def rounds_for(bank, assets, night):
    """-> (list of (key, questions) per category, soundboard entries, categoryMapping,
    categoryTimers)."""
    out, sounds, mapping, timers = [], {}, {}, {}
    fmt = game_format(bank)
    for rnd in sorted(bank["rounds"], key=lambda r: r["round"]):
        key = "round%dQuestions" % rnd["round"]
        mapping[rnd["category"]] = key
        timers[rnd["category"]] = rnd.get("timer", fmt["timer"])
        items = []
        for q in rnd["questions"]:
            if night is not None and q.get("night") != night:
                continue
            item = {"q": q["q"], "answer": q["answer"]}
            # multiple choice: the game shows `m` as vote tiles (icons one..ten)
            # instead of a typed answer; the host still marks the result
            if q.get("options"):
                opts = q["options"]
                where = "round %d (%s), %s: %r" % (rnd["round"], rnd["category"], night, q["q"][:40])
                if not (2 <= len(opts) <= 10 and all(isinstance(o, str) and o for o in opts)):
                    raise SystemExit("%s - options must be 2-10 non-empty strings" % where)
                if len(set(opts)) != len(opts):
                    raise SystemExit("%s - options repeat" % where)
                if q["answer"] not in opts:
                    raise SystemExit("%s - answer %r is not one of the options" % (where, q["answer"]))
                item["m"] = opts
            if q.get("image"):
                item["i"] = img_url(bank, assets, q["image"],
                                    negate=bool(q.get("image_negate")))
            if q.get("answer_image"):
                item["iA"] = img_url(bank, assets, q["answer_image"])
            if q.get("audio"):
                item["a"] = "soundboard." + q["audio"]
                sounds[q["audio"]] = aud_url(bank, q["audio"])
            if q.get("audio_short"):
                item["a5"] = "soundboard." + q["audio_short"]
                sounds[q["audio_short"]] = aud_url(bank, q["audio_short"])
            items.append(item)
        # any count works: the question loop runs to listLength(roundQuestions)
        if not items:
            raise SystemExit("round %d (%s) has no questions for %s"
                             % (rnd["round"], rnd["category"], night))
        out.append((key, items))
    return out, sounds, mapping, timers


# -------------------------------------------------------------- loop patching
def find_group(raw, name):
    """An action group by name, at the top of gameLoop or inside one of its [] loops.
    By name, not index: the veto section's group count depends on the format."""
    for x in raw["gameLoop"]:
        for g in (x if isinstance(x, list) else [x]):
            if g.get("name") == name:
                return g
    raise SystemExit("no action group named %r" % name)


def patch_loop(raw):
    """Wire the optional `iA` (answer image) field. Safe to re-run.

    createVote supports only the SINGULAR `image` field - it has no `images`.
    So the grading vote keeps `image` and simply points at a new cache var that
    resolves iA -> i -> placeholder.
    """
    fetch = find_group(raw, "Fetch all answers to this question")
    ask = find_group(raw, "Answer round questions")
    notes = []

    svc = fetch["actions"][0]["saveValueInCache"]
    if not any(s.get("name") == "currentAnswerImage" for s in svc):
        idx = next(i for i, s in enumerate(svc) if s.get("name") == "currentImage")
        svc.insert(idx + 1, {
            "name": "currentAnswerImage",
            "value": {"selector": "getCachedObjectValue", "params": [
                {"name": "objectName", "type": "preset", "value": "currentItem"},
                {"name": "value", "type": "preset", "value": "iA"},
                {"name": "defaultValue", "type": "cached", "value": "currentImage"},
            ]},
        })
        notes.append("added currentAnswerImage")

    cached = find_group(raw, "Host marks the answers")["actions"][0]["payload"]["cached"]
    cached.pop("images", None)                 # never valid on a createVote
    if cached.get("image") != "currentAnswerImage":
        cached["image"] = "currentAnswerImage"
        notes.append("grading vote -> currentAnswerImage")

    # the question-side votes must keep the plain question image
    for path, act in (("read.a2", ask["actions"][2]),
                      ("read.a7", ask["actions"][7]),
                      ("answer.a0", find_group(raw, "Answer question")["actions"][0])):
        c = act["payload"]["cached"]
        c.pop("images", None)
        if c.get("image") != "currentImage":
            c["image"] = "currentImage"
            notes.append("%s -> currentImage" % path)

    # currentImage must fall back to the placeholder URL, not an alias
    for stage in (ask["actions"][0], fetch["actions"][0]):
        for s in stage["saveValueInCache"]:
            if s.get("name") == "currentImage":
                for p in s["value"]["params"]:
                    if p["name"] == "defaultValue" and p["value"] != PLACEHOLDER:
                        p["value"] = PLACEHOLDER
                        notes.append("currentImage default restored")
    return notes or ["already wired"]


def patch_inputs(raw):
    """Password case and answer resubmission. Safe to re-run.

    * The host password is compared case-insensitively: what was typed goes
      through toLowerCase before the notEqual against the (lowercase) password.
    * Teams can change a typed answer until every team has submitted
      (allowResubmit). The multiple-choice vote already has allowRevoting.
    """
    notes = []
    pw = _password_step(raw)          # absent in the template: see patch_password
    if pw is not None:
        check = next(s for s in pw["saveValueInCache"] if s["name"] == "invalid")["value"]
        assert check["selector"] == "notEqual"
        typed = check["params"][0]
        if typed["value"].get("selector") != "toLowerCase":
            assert check["params"][1]["value"] == check["params"][1]["value"].lower()
            typed["value"] = {"selector": "toLowerCase", "params": [
                {"name": "text", "type": "computed", "value": typed["value"]}]}
            notes.append("password case-insensitive")

    answer = find_group(raw, "Answer question")["actions"][0]
    assert answer["key"] == "createInput"
    assert answer["payload"]["cached"]["title"] == "answerTheQuestion"
    if answer["payload"]["preset"].get("allowResubmit") is not True:
        answer["payload"]["preset"]["allowResubmit"] = True
        notes.append("answers resubmittable")
    return notes or ["inputs already patched"]


def patch_grading(raw):
    """Keep the answer off the grading vote; announce it to the host. Safe to re-run.

    Players can see the "Host marks the answers" vote, so its question is just
    the question. The answer goes to the host alone as an announce-only
    notification, which stays in their history for the whole grading vote.
    """
    notes = []
    d = raw["gameInitOptions"]["strings"]["Default"]
    for key, text in (("questionOnly", "($1)"), ("answerForHost", "Answer: ($1)")):
        if d.get(key) != text:
            d[key] = text
            notes.append("string %s" % key)

    fetch = find_group(raw, "Fetch all answers to this question")
    if not any(a["key"] == "createNotification" for a in fetch["actions"]):
        fetch["actions"].append({
            "key": "createNotification",
            "payload": {
                "preset": {"isAnnounceOnly": True},
                "cached": {"to": "host"},
                "computed": {"header": {"selector": "formatString", "params": [
                    {"name": "format", "type": "cached", "value": "answerForHost"},
                    {"name": "arg1", "type": "cached", "value": "currentAnswer"},
                ]}},
            },
        })
        notes.append("answer announced to host")

    vote = find_group(raw, "Host marks the answers")["actions"][0]
    assert vote["key"] == "createVote" and vote["payload"]["cached"]["title"] == "markAnswers"
    want = {"selector": "formatString", "params": [
        {"name": "format", "type": "cached", "value": "questionOnly"},
        {"name": "arg1", "type": "cached", "value": "currentQuestion"},
    ]}
    if vote["payload"]["computed"]["question"] != want:
        vote["payload"]["computed"]["question"] = want
        notes.append("grading vote shows question only")
    return notes or ["grading already patched"]


MAX_PLAYERS = 50           # 10 teams of 5; the game has exactly 10 team colours


def _sel(name, *params):
    return {"selector": name, "params": list(params)}


def _c(name, var):
    return {"name": name, "type": "cached", "value": var}


def _p(name, value):
    return {"name": name, "type": "preset", "value": value}


def _x(name, sel):
    return {"name": name, "type": "computed", "value": sel}


def _planned_teams():
    """How many teams, decided up front from numPlayers (host excluded), capped at the colours:
    41+ -> teams of at most 5, 31-40 -> at most 4, 6-30 -> 3 or 4 (never 2),
    4-5 -> 2 teams, 3 -> 3 teams of one. For 3-40 players this gives exactly the team sizes
    the old fill-one-colour-at-a-time rule produced; above 40 it splits evenly."""
    n = _c("arg1", "numPlayers")

    def ceil_div(k):           # ceil(n / k) = (n + k - 1) // k
        return _sel("integerDivide", _x("arg1", _sel("add", n, _p("arg2", k - 1))), _p("arg2", k))

    def above(k):
        return _sel("greaterThan", n, _p("arg2", k))

    def pick(cond, then, other):
        return _sel("ifElse", _x("condition", cond), then, _x("elseValue", other))

    small = _sel("ifElse", _x("condition", above(3)), _p("thenValue", 2), _c("elseValue", "numPlayers"))
    mid = pick(above(5), _x("thenValue", _sel("integerDivide", n, _p("arg2", 3))), small)
    t = pick(above(40), _x("thenValue", ceil_div(5)),
             pick(above(30), _x("thenValue", ceil_div(4)), mid))
    colours = _sel("listLength", _c("list", "teamColors"))
    return _sel("minValue", _x("list", _sel("createList", _x("arg1", t), _x("arg2", colours))))


def team_entries():
    """Per pass of 'Recreate teams': the first `teamExtra` teams get teamBase + 1 players, the rest
    teamBase, so sizes never differ by more than one. Passes past plannedTeams find nobody left
    (noneLeft) and skip, exactly as before."""
    return [
        {"name": "plannedTeams", "value": _planned_teams()},
        {"name": "teamBase", "value": _sel("integerDivide", _c("arg1", "numPlayers"), _c("arg2", "plannedTeams"))},
        {"name": "teamExtra", "value": _sel("remainder", _c("arg1", "numPlayers"), _c("arg2", "plannedTeams"))},
        {"name": "teamSizeNow", "value": _sel("ifElse",
            _x("condition", _sel("lessThan", _c("arg1", "repeatIndex"), _c("arg2", "teamExtra"))),
            _x("thenValue", _sel("inc", _c("arg", "teamBase"))),
            _c("elseValue", "teamBase"))},
        # the host may pick up to the biggest planned team, and never fewer than 4 as before
        {"name": "biggestTeam", "value": _sel("ifElse",
            _x("condition", _sel("greaterThan", _c("arg1", "teamExtra"), _p("arg2", 0))),
            _x("thenValue", _sel("inc", _c("arg", "teamBase"))),
            _c("elseValue", "teamBase"))},
        {"name": "hostTeamCap", "value": _sel("maxValue",
            _x("list", _sel("createList", _p("arg1", 4), _c("arg2", "biggestTeam"))))},
    ]


TEAM_VARS = ("playersLeft", "coloursLeft", "plannedTeams", "teamBase", "teamExtra", "teamSizeNow", "biggestTeam", "hostTeamCap")


def patch_teams(raw):
    """Up to 50 players, split into even teams. Safe to re-run.

    There is no rolesPreset (it is {}): everyone is reset to the blank team and the
    "Recreate teams" group fills one colour per pass, ten colours in all. The old rule
    filled each colour greedily (4 above 30 players, else 3, and the last <= 9 players
    in 3s and 4s), which ran out of colours above 40 and left odd tails (45 -> ..., 3, 2).
    Now the number of teams is planned up front (_planned_teams) and the players are
    split evenly across them: 45 -> nine 5s, 50 -> ten 5s. For 3-40 players the team
    sizes are exactly what the old rule produced (replayed for every count).
    The host-picked teams were capped at 4 per team; the cap is now the biggest planned
    team, at least 4, so the host can always place everyone.
    """
    notes = []
    g = raw["gameInitOptions"]
    if g.get("maxPlayers") != MAX_PLAYERS:
        g["maxPlayers"] = MAX_PLAYERS
        notes.append("maxPlayers %d" % MAX_PLAYERS)

    grp = next(x for x in raw["gameLoop"] if isinstance(x, dict) and x.get("name") == "Recreate teams")
    first = grp["actions"][0]["saveValueInCache"]
    want = team_entries()
    mine = [s for s in first if s["name"] in TEAM_VARS]
    if mine != want:
        rest = [s for s in first if s["name"] not in TEAM_VARS]
        idx = next(i for i, s in enumerate(rest) if s["name"] == "randomTeamSize")
        first[:] = rest[:idx + 1] + want + rest[idx + 1:]
        notes.append("even team split")

    pick = next(a for a in grp["actions"] if a.get("key") == "emptyAction"
                and any(s["name"] == "teammates" for s in a.get("saveValueInCache", []) or []))
    for s in pick["saveValueInCache"]:
        if s["name"] == "teammates":
            for p in s["value"]["params"]:
                if p["name"] == "length" and p["value"] != "teamSizeNow":
                    p["type"], p["value"] = "cached", "teamSizeNow"
                    notes.append("random pick uses teamSizeNow")

    vote = next(a for a in grp["actions"] if a.get("key") == "createVote")
    assert vote["payload"]["cached"]["title"] == "chooseTeams"
    if vote["payload"]["preset"].pop("answersQuantity", None) is not None \
            or vote["payload"]["cached"].get("answersQuantity") != "hostTeamCap":
        vote["payload"]["cached"]["answersQuantity"] = "hostTeamCap"
        notes.append("host can pick up to hostTeamCap per team")
    return notes or ["teams already patched"]


VETO_HEAD, VETO_VOTE, VETO_SHOW = "Vote for categories", "Veto a category", "Show final categories"


def _setup_cache(raw):
    """The beforeLoopActions emptyAction that seeds categories, round, roundWeights..."""
    return next(a for a in raw["beforeLoopActions"]
                if any(s["name"] == "categoryAppearances" for s in a.get("saveValueInCache", []) or []))


def patch_vetoes(raw, fmt):
    """Offer every category, veto `fmt["vetoes"]` of them, show what is left. Safe to re-run.

    Three groups, all first-pass only:
      Vote for categories    changeLayout; finalCategories = categories
      Veto a category        ONE target_poll on finalCategories, repeat qnt = vetoes;
                             each pass removes the winner. Absent when vetoes = 0.
      Show final categories  "your final categories are" + one line per round played
    Older setups kept every veto vote in the first group; this reads the vote and
    the notification from wherever they are and rebuilds all three groups.
    """
    gl = raw["gameLoop"]
    head = find_group(raw, VETO_HEAD)
    old = [g for g in gl if isinstance(g, dict) and g.get("name") in (VETO_VOTE, VETO_SHOW)]
    acts = head["actions"] + [a for g in old for a in g["actions"]]
    notice = next(a for a in acts if a["key"] == "createNotification")
    layout = next(a for a in acts if a["key"] == "changeLayout")
    first_pass = head["skipCondition"]
    n_veto, n_rounds = fmt["vetoes"], fmt["rounds_played"]

    groups = [{"name": VETO_HEAD, "skipCondition": copy.deepcopy(first_pass), "actions": [
        layout,
        {"key": "emptyAction", "saveValueInCache": [{"name": "finalCategories", "value":
            _sel("getCachedValue", _p("name", "categories"))}]},
    ]}]

    if n_veto:
        # built here rather than copied, so a 0-veto build can go back to vetoes later
        winner = _sel("selectElement",
                      _x("list", _sel("append", _c("list", "lastActionResult.voteResult"),
                                      _x("element", _sel("randomElement", _c("list", "finalCategories"))))),
                      _p("index", 0))
        vote = {
            "key": "createVote",
            "payload": {
                "preset": {"type": "target_poll", "terminationCondition": "get_all_votes",
                           "duration": 45, "showResultInRealTime": False, "showResultDuration": 1,
                           "sounds.waitForSoundEnd": True, "sounds.list": ["soundboard.reminder"],
                           "vertical": True},
                "cached": {"targets": "finalCategories", "pollVoteTargetsOptions": "categoryAppearances",
                           "actors": "players", "playList.1": "players", "title": "vetoCategories"},
                "computed": {"question": _sel("selectElement", _c("list", "vetoPrompts"),
                                              _c("index", "repeatIndex"))},
            },
            "saveValueInCache": [
                {"name": "veto", "value": _sel("createList", _x("arg1", winner))},
                {"name": "finalCategories", "value": _sel("listsSubtract",
                    _c("list1", "finalCategories"), _c("list2", "veto"))},
            ],
        }
        groups.append({"name": VETO_VOTE, "skipCondition": copy.deepcopy(first_pass),
                       "repeat": {"qnt": n_veto}, "actions": [vote]})

    shown = copy.deepcopy(notice)
    shown["payload"]["computed"]["text"] = _sel(
        "formatString", _c("format", "fmtLine4"),
        *[_c("arg%d" % (k + 1), "finalCategories.%d" % k) for k in range(n_rounds)])
    groups.append({"name": VETO_SHOW, "skipCondition": copy.deepcopy(first_pass),
                   "actions": [shown]})

    at = gl.index(head)
    before = json.dumps(gl[at:at + 1 + len(old)], sort_keys=True)
    for g in old:
        gl.remove(g)
    gl[at:at + 1] = groups
    notes = [] if json.dumps(groups, sort_keys=True) == before else ["%d veto vote(s)" % n_veto]

    d = raw["gameInitOptions"]["strings"]["Default"]
    want = {
        "vetoPrompts": (["Choose the category to veto."] if n_veto == 1 else
                        ["Choose the %s category to veto." % o for o in ORDINALS[:n_veto]]),
        "yourFinalCategoriesAre": ("Your final categories are..." if n_veto
                                   else "Your categories are..."),
        "fmtLine4": "<br/>".join("- <b>($%d)</b>" % (k + 1) for k in range(n_rounds)) + "!!",
    }
    for k, v in want.items():
        if d.get(k) != v:
            d[k] = v
            notes.append("string %s" % k)
    for k in ("chooseTheFirstCategory", "chooseTheSecondCategory"):   # now vetoPrompts
        if d.pop(k, None) is not None:
            notes.append("dropped %s" % k)

    # one icon/colour per category tile - createDict zips keys with values
    looks = [{"icon": "https://res.cloudinary.com/liars-club/image/upload/icons/%s.svg" % ic,
              "backgroundColor": col, "boxIconColor": col,
              "textColor": "black", "widgetIconColor": "black"}
             for ic, col in CATEGORY_LOOKS[:fmt["categories"]]]
    for s in _setup_cache(raw)["saveValueInCache"]:
        if s.get("name") == "categoryAppearances":
            p = s["value"]["params"][1]
            if p["value"] != looks:
                p["value"] = looks
                notes.append("%d category tiles" % fmt["categories"])
    return notes or ["vetoes already wired"]


PLAYOFF_VARS = ("teams", "numTeams", "gameEndsEarly")     # Game over?'s playoff narrowing


def patch_rounds(raw, fmt, timers, mapping):
    """Rounds played, game end, per-category timers and points. Safe to re-run.

      * `round` is 1..R during play and R+1 once the last round is scored; the
        game ends there. Ties share the win (postGameActions already says so).
        Older setups ran up to 3 playoffs among the tied teams; that logic, its
        notice and its questions are removed.
      * roundTimer = categoryTimers[currentCategory]; it is the duration of the
        typed answer and of the multiple-choice vote.
    """
    notes = []
    n = fmt["rounds_played"]
    d = raw["gameInitOptions"]["strings"]["Default"]

    over = find_group(raw, "Game over?")
    svc = over["actions"][0]["saveValueInCache"]
    if any(s["name"] in PLAYOFF_VARS for s in svc):
        svc[:] = [s for s in svc if s["name"] not in PLAYOFF_VARS]
        notes.append("no playoff narrowing")
    acts = [a for a in over["actions"]
            if a.get("payload", {}).get("cached", {}).get("header") != "timeForPlayoffs"]
    if len(acts) != len(over["actions"]):
        over["actions"] = acts
        notes.append("no playoff notice")
    wc = raw["playersWinCondition"]
    end = _sel("greaterThan", _c("arg1", "round"), _p("arg2", n))
    if wc["gameOverCondition"] != end:
        wc["gameOverCondition"] = end
        notes.append("game ends after round %d" % n)
    for k in ("timeForPlayoffs", "areTied", "playoffTimer") + tuple(
            k for k in list(d) if k.startswith("playoff") and k.endswith("Questions")):
        if d.pop(k, None) is not None:
            notes.append("dropped %s" % k)

    init = find_group(raw, "Initialize variables")
    svc = next(a for a in init["actions"]
               if any(s["name"] == "roundQuestions" for s in a.get("saveValueInCache", []) or []))["saveValueInCache"]
    # the defaults are never reached (currentCategory is always a mapped category)
    # but getCachedObjectValue always gets one
    want = {
        "roundQuestions": _sel("getCachedValue", _x("name", _sel(
            "getCachedObjectValue", _p("objectName", "categoryMapping"),
            _c("value", "currentCategory"), _p("defaultValue", min(mapping.values()))))),
        "roundTimer": _sel("getCachedObjectValue", _p("objectName", "categoryTimers"),
                           _c("value", "currentCategory"), _p("defaultValue", fmt["timer"])),
    }
    for name, value in want.items():
        s = next((s for s in svc if s["name"] == name), None)
        if s is None:
            svc.insert(next(i for i, s in enumerate(svc) if s["name"] == "roundQuestions") + 1,
                       {"name": name, "value": value})
            notes.append("added %s" % name)
        elif s["value"] != value:
            s["value"] = value
            notes.append("%s rewired" % name)

    for act in (find_group(raw, "Answer round questions")["actions"][7],
                find_group(raw, "Answer question")["actions"][0]):
        pl = act["payload"]
        if pl["preset"].pop("duration", None) is not None or pl["cached"].get("duration") != "roundTimer":
            pl["cached"]["duration"] = "roundTimer"
            notes.append("%s timed by roundTimer" % act["key"])

    # every round scores fmt["points"] per correct answer
    weights = {str(r): fmt["points"] for r in range(1, n + 1)}
    for s in _setup_cache(raw)["saveValueInCache"]:
        if s["name"] == "roundWeights" and s["value"] != weights:
            s["value"] = weights
            notes.append("roundWeights")
    score = find_group(raw, "Update scores")
    for node in _walk(score):
        if node.get("selector") == "getCachedObjectValue" and \
                node["params"][0]["value"] == "roundWeights" and node["params"][2]["value"] != fmt["points"]:
            node["params"][2]["value"] = fmt["points"]
            notes.append("%d points per answer" % fmt["points"])

    if d.get("categoryTimers") != timers:
        d["categoryTimers"] = timers
        notes.append("string categoryTimers")
    return notes or ["rounds already wired"]


def patch_identity(raw, bank, assets):
    """The bank's optional "game" block: name, banner, wallpaper. Safe to re-run.

      "game": {"name": "Office Trivia Night", "banner": "banner_1", "wallpaper": "wall_1"}

    The name fills the welcome header and the round title ("<name>, Round 2");
    banner and wallpaper are asset names in images_folder and replace the
    setup's `banner` / `wallpaper` image aliases. Any field left out keeps
    whatever the setup already has.
    """
    game = bank.get("game", {})
    notes = []
    d = raw["gameInitOptions"]["strings"]["Default"]
    name = game.get("name")
    if name is not None:
        if not (isinstance(name, str) and name.strip() and "($" not in name and len(name) <= 40):
            raise SystemExit("game name %r: want 1-40 characters" % name)
        for k, v in (("welcomeToAnkitS", "Welcome to %s!" % name),
                     ("ankitSTriviaNight", "%s, Round ($1)" % name)):
            if d.get(k) != v:
                d[k] = v
                notes.append("string %s" % k)
    images = raw["gameInitOptions"]["images"]
    for alias, w in (("banner", 1200), ("wallpaper", 1920)):
        if game.get(alias):
            url = img_url(bank, assets, game[alias], w=w)
            if images.get(alias) != {"url": url}:
                images[alias] = {"url": url}
                notes.append("%s image" % alias)
    if "password" in game:
        notes += patch_password(raw, game["password"])
    return notes or ["identity unchanged"]


def _password_step(raw):
    """The host-password createInput in beforeLoopActions, or None."""
    return next((a for a in raw["beforeLoopActions"] if a.get("key") == "createInput"
                 and a["payload"].get("cached", {}).get("title") == "hostPassword"), None)


def _password_actions(password):
    """Ask the host for the password; a wrong one parks the game (a 6000 s delay).
    The comparison is case-insensitive, as patch_inputs makes it on older setups."""
    typed = _sel("getCachedObjectValue", _p("objectName", "password"), _c("value", "host.0"),
                 _p("defaultValue", "INVALID PASSWORD"))
    return [
        {"key": "createInput",
         "payload": {"preset": {"type": "text", "scope": "player", "vertical": True,
                                "terminationCondition": "get_all_values",
                                "sounds.waitForSoundEnd": True,
                                "sounds.list": ["soundboard.reminder"], "private": True},
                     "cached": {"playList.0": "host", "actors": "host",
                                "title": "hostPassword", "question": "whatIsThePassword"}},
         "saveValueInCache": [
             {"name": "password", "value": _sel("getCachedValue", _p("name", "lastActionResult"))},
             {"name": "invalid", "value": _sel("notEqual",
                 _x("arg1", _sel("toLowerCase", _x("text", typed))),
                 _p("arg2", password.lower()))}]},
        {"key": "emptyAction",
         "skipCondition": _sel("logicalNOT", _c("arg", "invalid")),
         "payload": {"preset": {"delay": 6000}}},
    ]


def patch_password(raw, password):
    """game.password: a string requires it from the host before the game starts;
    null removes the step. Absent from the bank = leave the setup's step alone."""
    bl = raw["beforeLoopActions"]
    step = _password_step(raw)
    at = bl.index(step) if step is not None else None
    if password is None:
        if at is None:
            return []
        assert bl[at + 1].get("skipCondition") == _sel("logicalNOT", _c("arg", "invalid"))
        del bl[at:at + 2]                      # the input and its wrong-password delay
        return ["password step removed"]
    if not (isinstance(password, str) and password.strip()):
        raise SystemExit("game password %r: want a non-empty string or null" % password)
    want = _password_actions(password)
    if at is not None and bl[at:at + 2] == want:
        return []
    if at is not None:
        assert bl[at + 1].get("skipCondition") == _sel("logicalNOT", _c("arg", "invalid"))
        del bl[at:at + 2]
    else:      # right after the welcome notification, before the random-teams vote
        at = next(i for i, a in enumerate(bl) if a.get("key") == "createNotification") + 1
    bl[at:at] = want
    return ["password set"]


def _walk(node):
    """Every dict under `node`."""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


# ---------------------------------------------------------------------- build
def get(url):
    with urllib.request.urlopen(url, timeout=180) as r:
        return json.load(r)


AUDIO_FORMATS = ("mp3", "m4a", "wav", "ogg")


def check_assets(bank, assets, night=None):
    """Every asset the bank names must be in the assets file, i.e. uploaded and measured.
    A missing one would still build and validate, then show as a broken picture.
    -> notes. Audio is checked only once the assets file records audio uploads."""
    images, audio = set(), set()
    for rnd in bank["rounds"]:
        for q in rnd["questions"]:
            if night is not None and q.get("night") != night:
                continue
            images.update(q[k] for k in ("image", "answer_image") if q.get(k))
            audio.update(q[k] for k in ("audio", "audio_short") if q.get(k))
    images.update(v for k, v in bank.get("game", {}).items() if k in ("banner", "wallpaper") and v)
    missing = sorted(images - set(assets))
    recorded_audio = {k for k, a in assets.items() if a.get("format") in AUDIO_FORMATS}
    if recorded_audio:
        missing += sorted(audio - recorded_audio)
    if missing:
        raise SystemExit("not in the assets file (upload them first): %s" % ", ".join(missing))
    return [] if recorded_audio or not audio else ["audio not checked (assets file has no audio)"]


def build_game(bank, assets, base, night=None):
    """The single entry point: question bank + assets + a base trivia game -> game JSON.

    `base` is any working trivia setup's raw JSON: the template in TEMPLATE for a
    new game, or a live setup (Ankit's weekly nights build on production). Nothing
    here touches the network. `night` picks one night's questions out of a two-night
    bank; leave it None for a bank with one set of questions.
    -> (raw, notes)
    """
    raw = copy.deepcopy(base)
    fmt = game_format(bank)
    notes = check_assets(bank, assets, night)
    rounds, sounds, mapping, timers = rounds_for(bank, assets, night)
    d = raw["gameInitOptions"]["strings"]["Default"]
    sb = raw["gameInitOptions"]["soundboard"]["default"]

    # the base's own questions name their sounds: drop exactly those
    old_sounds = {q[f].split(".", 1)[1] for k, v in d.items() if re.fullmatch(r"round\d+Questions", k)
                  for q in v for f in ("a", "a5") if q.get(f, "").startswith("soundboard.")}
    for k in [k for k in list(sb) if k in old_sounds or k.startswith(LEGACY_SOUND_PREFIXES)]:
        del sb[k]
    sb.update(sounds)

    # a category the bank no longer has must not leave last week's questions
    # behind - the only route to a round is categoryMapping, so drop the rest
    # (this also clears the old playoff questions, round6..round8Questions)
    for k in [k for k in d if re.fullmatch(r"round\d+Questions", k) and k not in mapping.values()]:
        del d[k]
        notes.append("dropped %s" % k)
    for key, items in rounds:
        d[key] = items
    d["categoryMapping"] = mapping

    notes += (patch_loop(raw) + patch_vetoes(raw, fmt) + patch_rounds(raw, fmt, timers, mapping)
              + patch_inputs(raw) + patch_grading(raw) + patch_teams(raw)
              + patch_identity(raw, bank, assets))
    return raw, notes


# question sounds from banks before the exact cleanup above, by asset-name prefix
LEGACY_SOUND_PREFIXES = ("tv_", "ms_", "ds_", "lang_", "song_", "theme_", "inst_", "dlg_")
TEMPLATE = os.path.join(HERE, "template", "trivia_base.json")
TEMPLATE_NAME = "Trivia Night"
TEMPLATE_BANNER = "https://res.cloudinary.com/liars-club/image/upload/questions_jibw1h.jpg"


def build(bank, assets, night):
    """Ankit's weekly nights: build on what is live for that night."""
    setup = bank["setups"][night]
    raw, notes = build_game(bank, assets, get(PROD + setup["id"])["raw"], night)
    return raw, notes, setup


def make_template(raw):
    """A built setup -> the base for a brand-new game: same game logic, none of
    Ankit's content. No questions, categories or question sounds, a generic name
    and banner, and no host password (a user's private game needs none)."""
    t = copy.deepcopy(raw)
    g = t["gameInitOptions"]
    d = g["strings"]["Default"]
    sb = g["soundboard"]["default"]
    for k in [k for k in d if re.fullmatch(r"round\d+Questions", k)]:
        for q in d.pop(k):
            for f in ("a", "a5"):
                if q.get(f, "").startswith("soundboard."):
                    sb.pop(q[f].split(".", 1)[1], None)
    d["categoryMapping"], d["categoryTimers"] = {}, {}
    d["welcomeToAnkitS"] = "Welcome to %s!" % TEMPLATE_NAME
    d["ankitSTriviaNight"] = "%s, Round ($1)" % TEMPLATE_NAME
    g["images"]["banner"] = {"url": TEMPLATE_BANNER}
    # the source's password, read from its own step, so it is never written here
    step = _password_step(t)
    password = step and next(s for s in step["saveValueInCache"] if s["name"] == "invalid") \
        ["value"]["params"][1]["value"]
    patch_password(t, None)
    # shown text only: the names welcomeToAnkitS / ankitSTriviaNight are internal
    values = " ".join(s for s in _strings(t) if s not in TITLE_STRINGS).lower()
    leaked = [s for s in ("ankit", password) if s and s.lower() in values]
    assert not leaked, "template still contains Ankit's name or the host password"
    return t


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def validate(path):
    """-> (raw output, n_errors, n_warnings) parsed from the summary lines."""
    import re
    v = os.path.join(REPO, "documentation", "validate_game_json.py")
    r = subprocess.run([sys.executable, v, path], capture_output=True)
    out = r.stdout.decode()
    err = warn = 0
    for line in out.splitlines():
        m = re.match(r"✗ (\d+) error", line)
        if m:
            err = int(m.group(1))
        m = re.match(r"⚠ (\d+) warning", line)
        if m:
            warn = int(m.group(1))
    return out, err, warn


def patch(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"},
                                 method="PATCH")
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.status


def deploy(raw, base, setup_id, keep_title=True):
    """Write `raw` to a setup, keeping that setup's own night-name copy unless the
    bank names the game itself (keep_title=False)."""
    url = base + setup_id
    current = get(url)["raw"]
    payload = copy.deepcopy(raw)
    src = current["gameInitOptions"]["strings"]["Default"]
    dst = payload["gameInitOptions"]["strings"]["Default"]
    for k in TITLE_STRINGS if keep_title else ():
        if k in src:
            dst[k] = src[k]
    status = patch(url, {"raw": payload})
    back = get(url)["raw"]
    same = json.dumps(back, sort_keys=True) == json.dumps(payload, sort_keys=True)
    return status, same


def build_one(args):
    """--bank: one bank -> one game JSON on the template, validated, never deployed."""
    bank = json.load(open(args.bank))
    assets = json.load(open(args.assets)) if args.assets else {}
    raw, notes = build_game(bank, assets, json.load(open(TEMPLATE)))
    out = args.out or os.path.splitext(args.bank)[0] + "_game.json"
    json.dump(raw, open(out, "w"), indent=1)
    _out, errs, warns = validate(out)
    fmt = game_format(bank)
    d = raw["gameInitOptions"]["strings"]["Default"]
    print("built %s" % out)
    print("    %s | %d round(s) played of %d categories, %d veto(es)"
          % (d["welcomeToAnkitS"], fmt["rounds_played"], fmt["categories"], fmt["vetoes"]))
    print("    notes: %s" % "; ".join(notes))
    print("    validator: %d error(s), %d warning(s)" % (errs, warns))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deploy", choices=["fri", "sat", "both"], default=None,
                    help="Deploy that night. Goes to STAGING unless --prod.")
    ap.add_argument("--prod", action="store_true",
                    help="Deploy to PRODUCTION instead of staging. "
                         "Ankit only - never run this without his go-ahead.")
    ap.add_argument("--batch", default=BATCH)
    ap.add_argument("--bank", help="Build ONE game from this bank on the template "
                                   "(the Trivia Studio path). No deploy.")
    ap.add_argument("--assets", help="With --bank: its assets file (default: none).")
    ap.add_argument("--out", help="With --bank: where to write the game JSON.")
    ap.add_argument("--save-template", action="store_true",
                    help="Rebuild %s from the live Friday setup." % os.path.relpath(TEMPLATE, REPO))
    args = ap.parse_args()

    if args.bank:
        return build_one(args)

    bank = json.load(open("%s/questions_%s.json" % (HERE, args.batch)))
    assets = json.load(open("%s/assets_%s.json" % (HERE, args.batch)))

    if args.save_template:
        raw, _notes, _setup = build(bank, assets, "fri")
        os.makedirs(os.path.dirname(TEMPLATE), exist_ok=True)
        json.dump(make_template(raw), open(TEMPLATE, "w"), indent=1)
        _out, errs, warns = validate(TEMPLATE)
        print("wrote %s | validator: %d error(s), %d warning(s)"
              % (os.path.relpath(TEMPLATE, REPO), errs, warns))
        return

    for night in ("fri", "sat"):
        raw, notes, setup = build(bank, assets, night)
        path = "%s/game_jsons/ankits_%s_trivia_%s.json" % (
            REPO, {"fri": "friday", "sat": "saturday"}[night], args.batch)
        json.dump(raw, open(path, "w"), indent=1)

        _out, errs, warns = validate(path)
        d = raw["gameInitOptions"]["strings"]["Default"]
        n_ia = sum(1 for r in range(1, 9)
                   for q in d.get("round%dQuestions" % r, []) if "iA" in q)
        live_raw = get(PROD + setup["id"])["raw"]
        drift = json.dumps(live_raw, sort_keys=True) != json.dumps(raw, sort_keys=True)
        print("=== %s  (%s)" % (setup["name"], night))
        print("    loop: %s" % "; ".join(notes))
        fmt = game_format(bank)
        print("    categories: %s" % list(d["categoryMapping"]))
        print("    format: %d round(s) played, %d veto(es), timers %s, %d points"
              % (fmt["rounds_played"], fmt["vetoes"], d["categoryTimers"], fmt["points"]))
        print("    questions per round: %s" % [len(d[k]) for k in sorted(set(d["categoryMapping"].values()))])
        print("    answer-images (iA): %d | validator: %d error(s), %d warning(s)"
              % (n_ia, errs, warns))
        print("    differs from what is live: %s" % ("YES" if drift else "no"))
        print("    wrote %s" % os.path.relpath(path, REPO))

        if args.deploy in (night, "both"):
            keep = "name" not in bank.get("game", {})
            if args.prod:
                status, same = deploy(raw, PROD, setup["id"], keep)
                where = "PRODUCTION  %s" % setup["name"]
            else:
                status, same = deploy(raw, STAGING, setup["staging_id"], keep)
                where = "staging     %s" % setup["staging_name"]
            print("    DEPLOYED -> %s | HTTP %s | verified: %s" % (where, status, same))
        else:
            print("    not deployed (--deploy %s for staging, add --prod for live)"
                  % night)


if __name__ == "__main__":
    main()
