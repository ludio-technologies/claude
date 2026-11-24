#!/usr/bin/env python3
"""Generate game_jsons/cold_case.json — Cold Case (retheme of Deception: Murder
in Hong Kong). 5–12 players, fixed roster, ~15 mins per case, social deduction.

One case per gameLoop iteration. The Coroner (rotates with the case number,
open role) runs the case and does not take sides. Every other player is a
suspect with 4 Evidence + 4 Method text cards face up on the central board
(one row per suspect: a name card, 4 cream evidence cards, 4 blue method
cards). One suspect is the hidden Culprit; at 6+ an Accomplice knows them; at
7+ a Witness saw the two of them leave. The Culprit clicks one of their own
evidence cards and one of their own method cards (private SCWD) — that is the
solution. The Coroner sees the solution and answers six scene tiles (Cause of
death + Location every case + 4 random) with one option each (private votes,
board hidden); the picks appear as labelled cards in the top row and as a
report notification. Three 2-minute discussion rounds: anyone with a badge can
accuse by clicking an evidence card then one of that suspect's method cards;
right = Detectives win (Witness variant: the Culprit may then name the Witness
to steal the win), wrong = the badge is gone. Between rounds the Coroner swaps
one of the four random tiles. Three rounds pass, or every badge is spent, and
the Culprit walks.

Content: new_games_2026/content/cold_case.json → strings.Default.evidenceBank
(200 strings), methodBank (90), sceneBank (32 {title, options}; the first two
are Cause of death / Location). The banks are never written.

  python3 scripts/cold_case/gen_cold_case.py
  python3 documentation/validate_game_json.py game_jsons/cold_case.json

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json (validator-checked verbatim
modulo hoisted strings and colours). Board / SCWD shapes follow Turing Test and
Party Crasher; the first-click multi-actor SCWD follows Squarefall; the fixed
roster follows Hostile Takeover.
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "cold_case.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "cold_case.json")
ASSETS_JSON = os.path.join(HERE, "cold_case_assets.json")

MIN_PLAYERS = 5
MAX_PLAYERS = 12
MAX_SUSPECTS = MAX_PLAYERS - 1
CARDS_PER_TYPE = 4
COLS = 1 + 2 * CARDS_PER_TYPE          # name + 4 evidence + 4 method
NUM_TILES = 6
RANDOM_TILES = 4
ROUNDS = 3
ROUND_SECONDS = 120
CULPRIT_PICK_SECONDS = 30
CORONER_PICK_SECONDS = 25
METHOD_PICK_SECONDS = 30
WITNESS_GUESS_SECONDS = 30
REVIEW_SECONDS = 25

# ---------------------------------------------------------------- palette
BG = "#2A1A2E"          # plum
TEXT = "#F4E9D8"        # cream
BORDER = "#C9A227"      # gold
SOLUTION_HIGHLIGHT = "#C9A227"
CULPRIT_HIGHLIGHT = "#B3322E"
SWAP_HIGHLIGHT = "#5B8FC7"
EVIDENCE_BG = "#F4E9D8"
EVIDENCE_TEXT = "#2A1A2E"
METHOD_BG = "#D6E4F5"
METHOD_TEXT = "#16243A"
REPORT_BG = "#F2D98B"
REPORT_TEXT = "#2A1A2E"
NAME_BG = "#3E2642"
NAME_TEXT = "#F4E9D8"
NEXT_BG = "#B3322E"
NEXT_TEXT = "#F4E9D8"
CANCEL_BG = "#9A9A9A"
CANCEL_TEXT = "#1E1E1E"
CARD_FONT = 15
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
TRANSPARENT = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"
AUDIO = "https://res.cloudinary.com/liars-club/video/upload/audio"

# rows = numSuspects + 1 (report row on top) = numPlayers; 9 columns
WIDGET_DIMS = {str(n): [n, COLS] for n in range(MIN_PLAYERS, MAX_PLAYERS + 1)}
LAYOUT_PERCENTS = {"5": 50, "6": 50, "7": 55, "8": 55, "9": 60, "10": 60, "11": 65, "12": 65}

# deck names
NAME_DECKS = ["n%d" % s for s in range(MAX_SUSPECTS)]
E_DECKS = ["e%d_%d" % (s, k) for s in range(MAX_SUSPECTS) for k in range(CARDS_PER_TYPE)]
M_DECKS = ["m%d_%d" % (s, k) for s in range(MAX_SUSPECTS) for k in range(CARDS_PER_TYPE)]
SUSPECT_DECKS = []
for s in range(MAX_SUSPECTS):
    SUSPECT_DECKS.append(NAME_DECKS[s])
    SUSPECT_DECKS += E_DECKS[s * 4:s * 4 + 4]
    SUSPECT_DECKS += M_DECKS[s * 4:s * 4 + 4]
TILE_DECKS = ["t%d" % k for k in range(NUM_TILES)]
NEXT_DECK = "next"
CANCEL_DECK = "cancel"
FILLER_DECK = "filler"
REPORT_ROW = [NEXT_DECK] + TILE_DECKS + [CANCEL_DECK, FILLER_DECK]
assert len(REPORT_ROW) == COLS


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
    for k in ("skipCondition", "repeat", "parallel", "checkWinCondition"):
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


def names_of(var):
    return S("listToString", X("list", S("getPlayerNamesByIds", C("ids", var))))


def NOT(x):
    return S("logicalNOT", x)


def OR(*xs):
    return S("logicalOR", *xs)


def AND(*xs):
    return S("logicalAND", *xs)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def first_or(list_param, fallback_param):
    """First element of a (possibly empty) list, else the fallback."""
    return sel_at(X("list", S("append", list_param, fallback_param)), P("index", 0))


def obj_get(obj, key_param, default_param):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default_param)


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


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


def sound(alias):
    return {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard." + alias]}


def text_card(deck_param, text_param, name_param, bg, fg, font=CARD_FONT):
    """A createCard text card. deck/text/name params are (section, value) pairs."""
    preset = {"fontHeightPercentage": font, "ratio": 1.6, "background": bg, "textColor": fg,
              "enlargeOnHover": True}
    cached_, computed = {}, {}
    for field, (section, value) in (("deck", deck_param), ("cardText", text_param), ("name", name_param)):
        if section == "preset":
            preset[field] = value
        elif section == "cached":
            cached_[field] = value
        else:
            computed[field] = value
    return act("createCard", preset=preset, cached_=cached_ or None, computed=computed or None)


# ---------------------------------------------------------------- content bank
def load_bank(path):
    doc = json.load(open(path))
    evidence, methods = [], []
    seen = set()
    for it in doc["evidence"]:
        t = it["text"].strip()
        if t.lower() in seen:
            print("  dup evidence skipped:", t)
            continue
        seen.add(t.lower())
        evidence.append(t)
    seen = set()
    for it in doc["methods"]:
        t = it["text"].strip()
        if t.lower() in seen:
            print("  dup method skipped:", t)
            continue
        seen.add(t.lower())
        methods.append(t)
    scenes = []
    for it in doc["scenes"]:
        opts = [o.strip() for o in it["options"]]
        assert len(opts) == 6, it
        scenes.append({"title": it["title"].strip(), "options": opts})
    # the two always-dealt tiles go first (the game slices sceneBank[0:2] / [2:])
    fixed_titles = ("Cause of death", "Location")
    fixed = [s for t in fixed_titles for s in scenes if s["title"] == t]
    assert len(fixed) == 2, "bank must contain 'Cause of death' and 'Location' tiles"
    rest = [s for s in scenes if s["title"] not in fixed_titles]
    scenes = fixed + rest
    need = MAX_SUSPECTS * CARDS_PER_TYPE
    assert len(evidence) >= need and len(methods) >= need, "bank too small for 11 suspects"
    assert len(rest) >= RANDOM_TILES + (ROUNDS - 1), "not enough random tiles"
    print("  %d evidence, %d methods, %d scene tiles (2 fixed + %d random)"
          % (len(evidence), len(methods), len(scenes), len(rest)))
    return evidence, methods, scenes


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
def build_strings(evidence, methods, scenes):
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
        "welcomeHeader": "Welcome to Cold Case!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Cold Case!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Cold Case",
        "tut1Text": "A cosy village whodunnit. One player is the <b>Coroner</b> and runs the case - they know the answer but may only communicate through the report. Everyone else is a suspect with <b>4 evidence cards</b> (cream) and <b>4 method cards</b> (blue) face up on the board.",
        "tut2Header": "The Culprit",
        "tut2Text": "One suspect is secretly the <b>Culprit</b>. They pick one of their OWN evidence cards and one of their OWN method cards - that pair is the solution. With 6 or more players an <b>Accomplice</b> knows who they are; with 7 or more a <b>Witness</b> saw the two of them leave the scene (but not which is which).",
        "tut3Header": "The Coroner's report",
        "tut3Text": "The Coroner sees the solution, then answers six scene tiles - Cause of death, Location and four random ones like Weather or Time of day - with ONE option each. The picks appear in the top row of the board. That is the only clue you get. Between rounds the Coroner swaps one tile for a new one.",
        "tut4Header": "Three rounds of talk",
        "tut4Text": "Three rounds of 2 minutes. Argue, ask questions, read the report. The Culprit and Accomplice are in the conversation too, pointing you at the wrong cards. The Coroner may not hint by voice, and can end a round early with the red END ROUND card.",
        "tut5Header": "One accusation each",
        "tut5Text": "Every suspect has ONE badge. To accuse, click an evidence card on the board, then one of that player's method cards (or WITHDRAW to keep your badge). Exactly right = case closed, the Detectives win. Anything else = the Coroner says no and your badge is gone. You can keep talking, but you cannot accuse again.",
        "tut6Header": "Winning",
        "tut6Text": "Solved: every Detective (and the Witness) +2, the solver +1 more. If three rounds pass or every badge is spent, the Culprit +3 and the Accomplice +2. With a Witness in play, a caught Culprit gets one guess at who the Witness is - right, and they walk free. The Coroner is neutral and takes +1 for running the case. Most points after the last case wins.",
        # case setup
        "fmtCaseHeader": "Case ($1): ($2) is the Coroner",
        "fmtCaseText": "($1) runs this case and does not take sides. Everyone else is a suspect with 4 evidence and 4 method cards on the board. ($2)",
        "rolesFiveText": "One of you is the Culprit.",
        "rolesSixText": "One of you is the Culprit, and one is their Accomplice.",
        "rolesSevenText": "One of you is the Culprit, one is their Accomplice, and one Witness saw them leave.",
        "fmtCaseClip": "Cold Case - case ($1)",
        # briefings
        "coronerHeader": "You are the Coroner",
        "coronerText": "You run this case and do not take sides. In a moment you will see the solution, then answer six report tiles with one option each - that report is the only clue the Detectives get. Do not hint by voice. You can end a round early with the red END ROUND card. You take +1 for running the case.",
        "culpritHeader": "You are the Culprit",
        "fmtCulpritText": "When the board appears, click ONE of your own evidence cards and ONE of your own method cards - that pair is the solution. Only the Coroner will know. Then talk your way out of it for three rounds. ($1)",
        "fmtAccompliceKnown": "Your Accomplice is <b>($1)</b>.",
        "noAccompliceText": "You are working alone.",
        "accompliceHeader": "You are the Accomplice",
        "fmtAccompliceText": "The Culprit is <b>($1)</b>. You will be told the solution once it is chosen. Muddy the water, defend them, and use your badge on the wrong cards. You win with the Culprit.",
        "witnessHeader": "You are the Witness",
        "fmtWitnessText": "You saw two people leaving the scene: <b>($1)</b>. One is the Culprit, the other the Accomplice - you do not know which, or how it was done. Steer the Detectives without exposing yourself: if the case is solved, the Culprit gets one guess at who you are, and if they name you they walk free.",
        "detectiveHeader": "You are a Detective",
        "detectiveText": "Read the Coroner's report, find the pair of cards it points at - one evidence, one method, both belonging to the same suspect. You have ONE badge: click an evidence card, then a method card, to accuse. Wrong and it is gone.",
        # the crime
        "eyesClosedHeader": "Everyone, eyes closed",
        "eyesClosedText": "The Culprit is choosing the solution. Study the board while you wait: every suspect's evidence (cream) and methods (blue) are face up.",
        "culpritPickEvidenceQuestion": "Culprit: click ONE of your own cream EVIDENCE cards - the key evidence.",
        "culpritPickMethodQuestion": "Now click ONE of your own blue METHOD cards - how it was done.",
        "fmtSolutionLine": "The Culprit is <b>($1)</b>: <b>($2)</b> + <b>($3)</b>.",
        "fmtAccompliceLine": "Accomplice: <b>($1)</b>.",
        "fmtWitnessLine": "Witness: <b>($1)</b>.",
        "fmtRevealText": "($1)<br/>($2) ($3)",
        "solutionHeader": "The solution",
        "fmtSolutionText": "($1)<br/>Coroner, describe this pair through the report - one option per tile. Detectives read every tile.",
        "coronerExaminingHeader": "The Coroner is examining the body...",
        "coronerExaminingText": "The Coroner is filling in the six report tiles. The board comes back with the report on top.",
        "coronerReportTitle": "CORONER'S REPORT",
        "fmtCoronerPickQuestion": "Tile ($1). The solution is ($2) + ($3). Pick the option that points the Detectives at it.",
        "fmtReportLine": "($1): ($2)",
        "fmtReportAppend": "($1)<br/>($2): ($3)",
        "unknownTile": "?",
        # rounds
        "fmtRoundHeader": "Round ($1) of 3 - 2 minutes",
        "fmtRoundText": "($1)<br/><br/>Talk it out. Click an evidence card to accuse (one badge each). Badges left: ($2).",
        "discussIndicator": "\U0001F50D",
        "fmtDiscussQuestion": "Round ($1). To accuse, click an EVIDENCE card, then a method. Badges: ($2). Coroner: END ROUND ends it early.",
        "fmtRoundOverHeader": "Round ($1) over",
        "roundOverText": "The Coroner is updating the report: one tile is replaced with a new one.",
        "nextLabel": "Coroner",
        "nextCardText": "END ROUND",
        "cancelCardText": "WITHDRAW",
        # accusation
        "fmtAccusingHeader": "($1) is making an accusation!",
        "fmtAccusingText": "($1) points at <b>($2)</b>'s <b>($3)</b> and is choosing the method.",
        "fmtMethodQuestion": "($1): which of ($2)'s blue METHOD cards goes with ($3)? Click WITHDRAW to keep your badge.",
        "withdrawnHeader": "Accusation withdrawn",
        "fmtWithdrawnText": "($1) keeps their badge. Carry on.",
        "solvedHeader": "Case closed!",
        "fmtSolvedText": "($1) accused <b>($2)</b>: <b>($3)</b> + <b>($4)</b>. The Coroner nods.",
        "wrongHeader": "No.",
        "fmtWrongText": "($1) accused <b>($2)</b>: <b>($3)</b> + <b>($4)</b>. The Coroner shakes their head. ($1)'s badge is gone. Badges left: ($5).",
        # swap
        "fmtSwapWhichQuestion": "Which tile do you replace with the new tile '($1)'?",
        "fmtSwapPickQuestion": "New tile ($1). The solution is ($2) + ($3). Pick the option that points the Detectives at it.",
        "fmtSwapHeader": "New tile: ($1)",
        "fmtSwapText": "The Coroner replaced <b>($1)</b> with <b>($2): ($3)</b>.",
        # witness endgame
        "witnessAlertHeader": "But there was a witness...",
        "fmtWitnessAlertText": "The Detectives named the solution - but someone saw ($1) leave the scene. ($1), if you can name the Witness, you walk free.",
        "witnessGuessTitle": "NAME THE WITNESS",
        "fmtWitnessGuessQuestion": "($1), click the player you think is the Witness. Right, and you walk free.",
        "witnessFoundHeader": "The Witness is silenced",
        "fmtWitnessFoundText": "($1) named <b>($2)</b> - the Witness. The case falls apart and the Culprit walks free.",
        "witnessSafeHeader": "The Witness is safe",
        "fmtWitnessSafeText": "($1) named ($2) - wrong. The Witness was <b>($3)</b>. The Detectives win.",
        # resolution
        "fmtDetectivesWinHeader": "Detectives win - ($1) cracked it",
        "timeoutHeader": "Three rounds passed - the Culprit walks",
        "badgesHeader": "Every badge is spent - the Culprit walks",
        "witnessStealHeader": "The Culprit walks free",
        "fmtReviewQuestion": "($1): the solution is highlighted in gold. Click it to continue.",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another case?",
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
        "coronerImg": "coroner",
        "culpritImg": "culprit",
        "accompliceImg": "accomplice",
        "witnessImg": "witness",
        "detectiveImg": "detective",
        "badgeImg": "badge",
        # content
        "evidenceBank": evidence,
        "methodBank": methods,
        "sceneBank": scenes,
    }


# ---------------------------------------------------------------- game
def build_game(bank, assets, kit):
    evidence, methods, scenes = bank
    mix, play_again_ref, post_ref = kit

    roles_preset = {}
    words = {5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}
    for n in range(MIN_PLAYERS, MAX_PLAYERS + 1):
        a = 1 if n >= 6 else 0
        w = 1 if n >= 7 else 0
        presets = [{"coroner": 1}, {"culprit": 1}]
        if a:
            presets.append({"accomplice": a})
        if w:
            presets.append({"witness": w})
        presets.append({"detective": n - 2 - a - w})
        roles_preset[words[n]] = {"qnt": n, "presets": presets}

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": False,
        "allowPlayerBecomeSpectator": False,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": MIN_PLAYERS,
        "maxPlayers": MAX_PLAYERS,
        "preferredPlayersQnt": [6, 7, 8],
        "minExtraRoles": 0,
        "maxExtraRoles": 0,
        "timePerRound": 15,
        "notChangeLayoutAfterGame": True,
        "teams": {
            "detectives": {"id": "detectives", "name": "Detectives",
                           "description": "Read the Coroner's report and name the culprit's evidence and method.",
                           "color": "#5B8FC7", "roles": ["detective", "witness"]},
            "culprits": {"id": "culprits", "name": "Culprits",
                         "description": "Keep the solution hidden for three rounds.",
                         "color": "#B3322E", "roles": ["culprit", "accomplice"]},
            "coroners": {"id": "coroners", "name": "Coroner",
                         "description": "Runs the case and does not take sides.",
                         "color": "#C9A227", "roles": ["coroner"]},
        },
        "roles": [
            {"roleInfo": {"id": "detective", "name": "Detective",
                          "description": "Find the pair of cards the report points at. One accusation.",
                          "avatar": assets["detective"], "team": "detectives", "prefix": "a "},
             "isDefaultRole": True, "isRequired": False},
            {"roleInfo": {"id": "coroner", "name": "Coroner",
                          "description": "Knows the solution; communicates only through the report tiles.",
                          "avatar": assets["coroner"], "team": "coroners", "prefix": "the "},
             "isRequired": False},
            {"roleInfo": {"id": "culprit", "name": "Culprit",
                          "description": "Picked the solution from their own cards. Must not be found out.",
                          "avatar": assets["culprit"], "team": "culprits", "prefix": "the "},
             "isRequired": False},
            {"roleInfo": {"id": "accomplice", "name": "Accomplice",
                          "description": "Knows the Culprit and the solution. Wins with the Culprit.",
                          "avatar": assets["accomplice"], "team": "culprits", "prefix": "the "},
             "isRequired": False},
            {"roleInfo": {"id": "witness", "name": "Witness",
                          "description": "Saw the Culprit and Accomplice leave, but not which is which.",
                          "avatar": assets["witness"], "team": "detectives", "prefix": "the "},
             "isRequired": False},
        ],
        "rolesPreset": roles_preset,
        "images": {
            "banner": {"url": assets["banner"]},
            "wallpaper": {"url": assets["wallpaper"]},
            "board": {"url": assets["board"]},
            "coroner": {"url": assets["coroner"]},
            "culprit": {"url": assets["culprit"]},
            "accomplice": {"url": assets["accomplice"]},
            "witness": {"url": assets["witness"]},
            "detective": {"url": assets["detective"]},
            "badge": {"url": assets["badge"]},
            "transparent": {"url": TRANSPARENT},
            "winner": {"url": WINNER_GIF},
        },
        "animations": {
            "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/cold_case/winner.json",
            "success": "https://lottie.host/806b6dc1-37a2-40f8-8ad3-7d25a3c42655/9ibvyYpxWu.json",
        },
        "soundboard": {"default": {
            "reminder": AUDIO + "/reminder.mp4",
            "success": AUDIO + "/avalon/sounds/success.mp3",
            "failure": AUDIO + "/avalon/sounds/failure.mp3",
            "reveal": AUDIO + "/avalon/sounds/evil_reveal.mp3",
            "secret": AUDIO + "/forsee.mp3",
            "place": AUDIO + "/other/swap.mp3",
            "clap": AUDIO + "/polite_clap.mp3",
        }},
        "strings": {"Default": build_strings(evidence, methods, scenes)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER, "isCardAnimationsOff": True}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    show_score = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})

    # ------------------------------------------------------------ beforeLoop
    before = [
        act("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("playAgain", True),
            ("reset", False),
            ("tutorial", False),
            ("widgetDims", WIDGET_DIMS),
            ("layoutPercents", LAYOUT_PERCENTS),
            ("allSuspectDecks", SUSPECT_DECKS),
            ("allEDecks", E_DECKS),
            ("allMDecks", M_DECKS),
            ("allNameDecks", NAME_DECKS),
            ("reportRowDecks", REPORT_ROW),
            ("tileDecks", TILE_DECKS),
            ("nextDeck", NEXT_DECK),
            ("cancelDeck", CANCEL_DECK),
            ("cancelList", [CANCEL_DECK]),
            # the two always-dealt tiles are the first two bank entries; the rest are drawn at random
            ("fixedTiles", S("sublist", C("list", "sceneBank"), P("start", 0), P("end", 2))),
            ("sceneCount", length("sceneBank")),
            ("randomTilePool", S("sublist", C("list", "sceneBank"), P("start", 2), C("end", "sceneCount"))),
        ),
        # per-case state, initialised so every contains()/list read has a list
        empty(
            ("host", host_snippet),
            ("coroner", ""),
            ("coronerList", []),
            ("suspects", []),
            ("culprit", ""),
            ("culpritList", []),
            ("accompliceList", []),
            ("witnessList", []),
            ("witness", ""),
            ("badTeam", []),
            ("goodTeam", []),
            ("accusers", []),
            ("accusersPlusCoroner", []),
            ("solverList", []),
            ("eDecksInPlay", []),
            ("mDecksInPlay", []),
            ("suspectDecksInPlay", []),
            ("discussionDecks", []),
            ("caseOver", False),
            ("detectivesWin", False),
            ("culpritWin", False),
            ("culpritReason", "timeout"),
            ("isAccusation", False),
            ("isWithdrawn", False),
            ("isSolved", False),
            ("isCoronerEnd", False),
            ("isTimeUp", False),
            ("witnessFound", False),
            ("roundTimeLeft", ROUND_SECONDS),
            ("roundNumber", 1),
        ),
        empty(("briefHeaders", S("createDict", P("keys", []), P("values", []))),
              ("briefTexts", S("createDict", P("keys", []), P("values", [])))),
        empty(("briefImages", S("createDict", P("keys", []), P("values", []))),
              ("tileTitleD", S("createDict", P("keys", []), P("values", [])))),
        empty(("tilePickD", S("createDict", P("keys", []), P("values", [])))),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        show_score,
        act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL"},
            computed={"percent": S("getObjectField", C("obj", "layoutPercents"), C("field", "numPlayers"))}),
    ] + [
        act("createCustomDeck", preset={"name": n, "public": True, "counter": False}) for n in NAME_DECKS
    ] + [
        act("createCustomDeck", preset={"name": n, "public": True, "counter": False}) for n in E_DECKS
    ] + [
        act("createCustomDeck", preset={"name": n, "public": True, "counter": False}) for n in M_DECKS
    ] + [
        act("createCustomDeck", preset={"name": n, "public": True, "counter": False, "label": ""}) for n in TILE_DECKS
    ] + [
        act("createCustomDeck", preset={"name": NEXT_DECK, "public": True, "counter": False},
            cached_={"label": "nextLabel"}),
        act("createCustomDeck", preset={"name": CANCEL_DECK, "public": True, "counter": False, "emptyImage": "transparent"}),
        act("createCustomDeck", preset={"name": FILLER_DECK, "public": True, "counter": False, "emptyImage": "transparent"}),
        act("createCustomDeck", preset={"name": "discard", "public": True, "counter": False}),
    ]

    # ------------------------------------------------------------ tutorial + one-off board bits
    tutorial = group("Tutorial", [
        notif(preset={"duration": 16}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 16}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text", "image": "culpritImg"}),
        notif(preset={"duration": 16}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text", "image": "coronerImg"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text", "image": "detectiveImg"}),
        notif(preset={"duration": 18}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text", "image": "badgeImg"}),
        notif(preset={"duration": 18, "image": "winner"}, cached_={"to": "learners", "header": "tut6Header", "text": "tut6Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT(C("arg", "tutorial"))])

    first_case_only = group("Permanent cards", [
        text_card(("preset", NEXT_DECK), ("cached", "nextCardText"), ("preset", "next_card"), NEXT_BG, NEXT_TEXT, font=13),
    ], skipCondition=[gt(C("arg1", "gameLoopIndex"), P("arg2", 0))])

    # ------------------------------------------------------------ case setup
    case_setup = group("Case setup", [
        empty(
            ("caseNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("coronerIdx", S("remainder", C("arg1", "gameLoopIndex"), C("arg2", "numPlayers"))),
            ("coroner", sel_at(C("list", "players"), C("index", "coronerIdx"))),
            ("coronerName", name_of(C("id", "coroner"))),
            ("coronerList", one_list(C("arg1", "coroner"))),
            ("suspects", S("listsSubtract", C("list1", "players"), C("list2", "coronerList"))),
            ("numSuspects", length("suspects")),
            ("hasAccomplice", gte(C("arg1", "numPlayers"), P("arg2", 6))),
            ("hasWitness", gte(C("arg1", "numPlayers"), P("arg2", 7))),
            ("culprit", S("randomElement", C("list", "suspects"))),
            ("culpritName", name_of(C("id", "culprit"))),
            ("culpritList", one_list(C("arg1", "culprit"))),
            ("pool1", S("listsSubtract", C("list1", "suspects"), C("list2", "culpritList"))),
            ("accompliceList", S("ifElse", C("condition", "hasAccomplice"),
                                 X("thenValue", S("randomElementsList", C("list", "pool1"), P("length", 1))),
                                 P("elseValue", []))),
            ("accompliceName", names_of("accompliceList")),
            ("pool2", S("listsSubtract", C("list1", "pool1"), C("list2", "accompliceList"))),
            ("witnessList", S("ifElse", C("condition", "hasWitness"),
                              X("thenValue", S("randomElementsList", C("list", "pool2"), P("length", 1))),
                              P("elseValue", []))),
            ("witness", first_or(C("list", "witnessList"), P("element", "nobody"))),
            ("witnessName", names_of("witnessList")),
            ("goodTeam", S("listsSubtract", C("list1", "pool1"), C("list2", "accompliceList"))),
            ("badTeam", S("concat", C("list1", "culpritList"), C("list2", "accompliceList"))),
            ("badTeamNames", names_of("badTeam")),
            # everyone but the Coroner holds a badge (the Culprit and Accomplice bluff with theirs)
            ("accusers", S("getCachedValue", P("name", "suspects"))),
            ("accusersPlusCoroner", S("getCachedValue", P("name", "players"))),
            ("badgesLeft", length("accusers")),
            ("solverList", []),
            ("caseOver", False),
            ("detectivesWin", False),
            ("culpritWin", False),
            ("culpritReason", "timeout"),
            ("witnessFound", False),
            ("roundNumber", 1),
        ),
        empty(
            # the deal: numSuspects*4 evidence + method strings, row-major by suspect index
            ("numCards", S("multiply", C("arg1", "numSuspects"), P("arg2", CARDS_PER_TYPE))),
            ("evidenceDraw", S("sublist", X("list", S("shuffleList", C("list", "evidenceBank"))),
                               P("start", 0), C("end", "numCards"))),
            ("methodDraw", S("sublist", X("list", S("shuffleList", C("list", "methodBank"))),
                             P("start", 0), C("end", "numCards"))),
            ("eDecksInPlay", S("sublist", C("list", "allEDecks"), P("start", 0), C("end", "numCards"))),
            ("mDecksInPlay", S("sublist", C("list", "allMDecks"), P("start", 0), C("end", "numCards"))),
            ("numSuspectDecks", S("multiply", C("arg1", "numSuspects"), P("arg2", COLS))),
            ("suspectDecksInPlay", S("sublist", C("list", "allSuspectDecks"), P("start", 0), C("end", "numSuspectDecks"))),
            ("widgetDecks", S("concat", C("list1", "reportRowDecks"), C("list2", "suspectDecksInPlay"))),
            ("discussionDecks", S("append", C("list", "eDecksInPlay"), C("element", "nextDeck"))),
            # the Culprit's own decks (they pick the solution from these)
            ("cIdx", S("indexOf", C("list", "suspects"), C("element", "culprit"))),
            ("cBase", S("multiply", C("arg1", "cIdx"), P("arg2", CARDS_PER_TYPE))),
            ("cEnd", S("add", C("arg1", "cBase"), P("arg2", CARDS_PER_TYPE))),
            ("culpritEDecks", S("sublist", C("list", "allEDecks"), C("start", "cBase"), C("end", "cEnd"))),
            ("culpritMDecks", S("sublist", C("list", "allMDecks"), C("start", "cBase"), C("end", "cEnd"))),
            # scene tiles: the two fixed ones + 4 random; the rest are spares for the swaps
            ("tilePool", S("shuffleList", C("list", "randomTilePool"))),
            ("tilePoolCount", length("tilePool")),
            ("caseTiles", S("concat", C("list1", "fixedTiles"),
                            X("list2", S("sublist", C("list", "tilePool"), P("start", 0), P("end", RANDOM_TILES))))),
            ("spareTiles", S("sublist", C("list", "tilePool"), P("start", RANDOM_TILES), C("end", "tilePoolCount"))),
        ),
        # fresh per-case dicts (two per action keeps the repeated-subtree check quiet)
        empty(("tileTitleD", S("createDict", P("keys", []), P("values", []))),
              ("tilePickD", S("createDict", P("keys", []), P("values", [])))),
        empty(("briefHeaders", S("createDict", P("keys", []), P("values", []))),
              ("briefTexts", S("createDict", P("keys", []), P("values", [])))),
        empty(("briefImages", S("createDict", P("keys", []), P("values", [])))),
        empty(*[e for k in range(NUM_TILES) for e in (
            ("tile%d" % k, S("getCachedValue", P("name", "caseTiles.%d" % k))),
            ("tileTitle%d" % k, S("getObjectField", C("obj", "tile%d" % k), P("field", "title"))),
            ("tileOpts%d" % k, S("getObjectField", C("obj", "tile%d" % k), P("field", "options"))),
            ("tileTitleD", obj_set("tileTitleD", P("fieldName", k), C("value", "tileTitle%d" % k))),
        )]),
        empty(
            # briefing copy that is the same for whoever gets the role (computed once)
            ("rolesText", S("ifElse", C("condition", "hasWitness"), C("thenValue", "rolesSevenText"),
                            X("elseValue", S("ifElse", C("condition", "hasAccomplice"),
                                             C("thenValue", "rolesSixText"), C("elseValue", "rolesFiveText"))))),
            ("accompliceKnownText", S("ifElse", C("condition", "hasAccomplice"),
                                      X("thenValue", fmt("fmtAccompliceKnown", C("arg1", "accompliceName"))),
                                      C("elseValue", "noAccompliceText"))),
            ("culpritText", fmt("fmtCulpritText", C("arg1", "accompliceKnownText"))),
            ("accompliceText", fmt("fmtAccompliceText", C("arg1", "culpritName"))),
            ("witnessText", fmt("fmtWitnessText", C("arg1", "badTeamNames"))),
            ("accompliceLine", S("ifElse", C("condition", "hasAccomplice"),
                                 X("thenValue", fmt("fmtAccompliceLine", C("arg1", "accompliceName"))),
                                 P("elseValue", ""))),
            ("witnessLine", S("ifElse", C("condition", "hasWitness"),
                              X("thenValue", fmt("fmtWitnessLine", C("arg1", "witnessName"))),
                              P("elseValue", ""))),
        ),
        act("setRole", preset={"roleId": "detective"}, cached_={"playerId": "players"}),
        act("setRole", preset={"roleId": "coroner"}, cached_={"playerId": "coronerList"}),
        act("setRole", preset={"roleId": "culprit"}, cached_={"playerId": "culpritList"}),
        act("setRole", preset={"roleId": "accomplice"}, cached_={"playerId": "accompliceList"},
            skip=[NOT(C("arg", "hasAccomplice"))]),
        act("setRole", preset={"roleId": "witness"}, cached_={"playerId": "witnessList"},
            skip=[NOT(C("arg", "hasWitness"))]),
        act("showFakeRole", preset={"roleId": "detective"}, cached_={"to": "players", "from": "players"}),
        act("showFakeRole", preset={"roleId": "coroner"}, cached_={"to": "players", "from": "coronerList"}),
        act("showFakeRole", preset={"roleId": "culprit"}, cached_={"to": "badTeam", "from": "culpritList"}),
        act("showFakeRole", preset={"roleId": "accomplice"}, cached_={"to": "badTeam", "from": "accompliceList"},
            skip=[NOT(C("arg", "hasAccomplice"))]),
        act("showFakeRole", preset={"roleId": "witness"}, cached_={"to": "witnessList", "from": "witnessList"},
            skip=[NOT(C("arg", "hasWitness"))]),
        act("startClip", computed={"title": fmt("fmtCaseClip", C("arg1", "caseNumber"))}),
        notif(preset={"duration": 7},
              cached_={"to": "players", "image": "coronerImg"},
              computed={"header": fmt("fmtCaseHeader", C("arg1", "caseNumber"), C("arg2", "coronerName")),
                        "text": fmt("fmtCaseText", C("arg1", "coronerName"), C("arg2", "rolesText"))}),
    ])

    # Per-player briefing copy precomputed into index-keyed dicts so the
    # smart-parallel block writes nothing (Party Crasher / Turing Test pattern).
    prepare_briefings = group("Prepare briefings", [
        empty(
            ("p", sel_at(C("list", "players"), C("index", "repeatIndex"))),
            ("pIsCoroner", eq(C("arg1", "p"), C("arg2", "coroner"))),
            ("pIsCulprit", eq(C("arg1", "p"), C("arg2", "culprit"))),
            ("pIsAccomplice", S("contains", C("list", "accompliceList"), C("element", "p"))),
            ("pIsWitness", S("contains", C("list", "witnessList"), C("element", "p"))),
            ("briefHeaders", obj_set("briefHeaders", C("fieldName", "repeatIndex"),
                                     X("value", S("ifElse", C("condition", "pIsCoroner"), C("thenValue", "coronerHeader"),
                                                  X("elseValue", S("ifElse", C("condition", "pIsCulprit"), C("thenValue", "culpritHeader"),
                                                                   X("elseValue", S("ifElse", C("condition", "pIsAccomplice"), C("thenValue", "accompliceHeader"),
                                                                                    X("elseValue", S("ifElse", C("condition", "pIsWitness"), C("thenValue", "witnessHeader"),
                                                                                                     C("elseValue", "detectiveHeader"))))))))))),
            ("briefTexts", obj_set("briefTexts", C("fieldName", "repeatIndex"),
                                   X("value", S("ifElse", C("condition", "pIsCoroner"), C("thenValue", "coronerText"),
                                                X("elseValue", S("ifElse", C("condition", "pIsCulprit"), C("thenValue", "culpritText"),
                                                                 X("elseValue", S("ifElse", C("condition", "pIsAccomplice"), C("thenValue", "accompliceText"),
                                                                                  X("elseValue", S("ifElse", C("condition", "pIsWitness"), C("thenValue", "witnessText"),
                                                                                                   C("elseValue", "detectiveText"))))))))))),
            ("briefImages", obj_set("briefImages", C("fieldName", "repeatIndex"),
                                    X("value", S("ifElse", C("condition", "pIsCoroner"), C("thenValue", "coronerImg"),
                                                 X("elseValue", S("ifElse", C("condition", "pIsCulprit"), C("thenValue", "culpritImg"),
                                                                  X("elseValue", S("ifElse", C("condition", "pIsAccomplice"), C("thenValue", "accompliceImg"),
                                                                                   X("elseValue", S("ifElse", C("condition", "pIsWitness"), C("thenValue", "witnessImg"),
                                                                                                    C("elseValue", "detectiveImg"))))))))))),
        ),
    ], repeat={"qnt": cached("numPlayers")})

    briefings = group("Briefings", [
        notif(preset={"duration": 14},
              computed={
                  "to": one_list(X("arg1", sel_at(C("list", "players"), C("index", "spaIndex")))),
                  "header": obj_get("briefHeaders", C("value", "spaIndex"), C("defaultValue", "detectiveHeader")),
                  "image": obj_get("briefImages", C("value", "spaIndex"), C("defaultValue", "detectiveImg")),
                  "text": obj_get("briefTexts", C("value", "spaIndex"), C("defaultValue", "detectiveText")),
              }),
    ], parallel={"type": "smart", "qnt": cached("numPlayers")})

    # ------------------------------------------------------------ board
    build_board = group("Build board", [
        act("createGenericCardWidget",
            preset={"ratio": "1.6", "textColor": "black",  # also the grey-box prompt colour, so the board is light
                    "backgroundImage": assets["board"].replace("/image/upload/", "/image/upload/e_colorize:90,co_rgb:F3ECE6/")},
            cached_={"decks": "widgetDecks"},
            computed={"dimensions": S("getObjectField", C("obj", "widgetDims"), C("field", "numPlayers"))}),
    ])

    deal_cards = group("Deal cards", [
        empty(
            ("sBase", S("multiply", C("arg1", "repeatIndex"), P("arg2", CARDS_PER_TYPE))),
            ("i1", S("inc", C("arg", "sBase"))),
            ("i2", S("add", C("arg1", "sBase"), P("arg2", 2))),
            ("i3", S("add", C("arg1", "sBase"), P("arg2", 3))),
            ("sName", name_of(X("id", sel_at(C("list", "suspects"), C("index", "repeatIndex"))))),
            ("sNameDeck", sel_at(C("list", "allNameDecks"), C("index", "repeatIndex"))),
        ),
        text_card(("cached", "sNameDeck"), ("cached", "sName"),
                  ("computed", S("formatString", P("format", "name_($1)"), C("arg1", "repeatIndex"))),
                  NAME_BG, NAME_TEXT, font=13),
    ] + [
        text_card(("computed", sel_at(C("list", "allEDecks"), C("index", idx))),
                  ("computed", sel_at(C("list", "evidenceDraw"), C("index", idx))),
                  ("computed", S("formatString", P("format", "ev_($1)"), C("arg1", idx))),
                  EVIDENCE_BG, EVIDENCE_TEXT)
        for idx in ("sBase", "i1", "i2", "i3")
    ] + [
        text_card(("computed", sel_at(C("list", "allMDecks"), C("index", idx))),
                  ("computed", sel_at(C("list", "methodDraw"), C("index", idx))),
                  ("computed", S("formatString", P("format", "me_($1)"), C("arg1", idx))),
                  METHOD_BG, METHOD_TEXT)
        for idx in ("sBase", "i1", "i2", "i3")
    ], repeat={"qnt": cached("numSuspects")})

    # ------------------------------------------------------------ the crime
    the_crime = group("The crime", [
        notif(preset=dict({"duration": 6}, **sound("secret")),
              cached_={"to": "players", "playList.0": "players", "header": "eyesClosedHeader",
                       "text": "eyesClosedText", "image": "culpritImg"}),
        act("selectCentralWidgetDeck",
            preset={"privatePrompt": True},
            cached_={"actors": "culpritList", "decks": "culpritEDecks", "question": "culpritPickEvidenceQuestion"},
            computed={"defaultSelect": S("randomElement", C("list", "culpritEDecks")),
                      "duration": connected_duration("culprit", CULPRIT_PICK_SECONDS)},
            save=svc(("solutionEDeck", obj_get("lastActionResult", C("value", "culprit"), C("defaultValue", "culpritEDecks.0"))))),
        act("selectCentralWidgetDeck",
            preset={"privatePrompt": True},
            cached_={"actors": "culpritList", "decks": "culpritMDecks", "question": "culpritPickMethodQuestion"},
            computed={"defaultSelect": S("randomElement", C("list", "culpritMDecks")),
                      "duration": connected_duration("culprit", CULPRIT_PICK_SECONDS)},
            save=svc(("solutionMDeck", obj_get("lastActionResult", C("value", "culprit"), C("defaultValue", "culpritMDecks.0"))))),
        empty(
            ("solutionEIdx", S("indexOf", C("list", "allEDecks"), C("element", "solutionEDeck"))),
            ("solutionMIdx", S("indexOf", C("list", "allMDecks"), C("element", "solutionMDeck"))),
            ("solutionEText", sel_at(C("list", "evidenceDraw"), C("index", "solutionEIdx"))),
            ("solutionMText", sel_at(C("list", "methodDraw"), C("index", "solutionMIdx"))),
            ("solutionDecks", S("createList", C("arg1", "solutionEDeck"), C("arg2", "solutionMDeck"))),
            ("solutionLine", fmt("fmtSolutionLine", C("arg1", "culpritName"), C("arg2", "solutionEText"), C("arg3", "solutionMText"))),
            ("revealText", fmt("fmtRevealText", C("arg1", "solutionLine"), C("arg2", "accompliceLine"), C("arg3", "witnessLine"))),
        ),
        # the Coroner (and the Accomplice) learn the solution
        notif(preset={"duration": 8},
              cached_={"header": "solutionHeader", "image": "coronerImg"},
              computed={"to": S("concat", C("list1", "coronerList"), C("list2", "accompliceList")),
                        "text": fmt("fmtSolutionText", C("arg1", "solutionLine"))}),
    ])

    def coroner_vote(k):
        return act("createVote",
                   preset={"type": "target_poll", "terminationCondition": "get_all_votes",
                           "showResultInRealTime": False, "oneClick": True, "private": True},
                   cached_={"actors": "coronerList", "targets": "tileOpts%d" % k, "title": "coronerReportTitle"},
                   computed={"question": fmt("fmtCoronerPickQuestion", C("arg1", "tileTitle%d" % k),
                                             C("arg2", "solutionEText"), C("arg3", "solutionMText")),
                             "duration": connected_duration("coroner", CORONER_PICK_SECONDS)},
                   save=svc(
                       ("pickList", cached("lastActionResult.voteResult")),
                       ("pick", first_or(C("list", "pickList"), X("element", S("randomElement", C("list", "tileOpts%d" % k))))),
                       ("tilePickD", obj_set("tilePickD", P("fieldName", k), C("value", "pick"))),
                   ))

    coroner_report = group("Coroner's report", [
        notif(preset={"duration": 5},
              cached_={"to": "players", "header": "coronerExaminingHeader", "text": "coronerExaminingText", "image": "coronerImg"}),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
    ] + [coroner_vote(k) for k in range(NUM_TILES)] + [
        act("restoreWidget", preset={"id": "GenericCardWidget"}),
        act("setDeckLabels", cached_={"decks": "tileDecks"},
            computed={"labels": S("createList", *[C("arg%d" % (k + 1), "tileTitle%d" % k) for k in range(NUM_TILES)])}),
    ] + [
        text_card(("preset", TILE_DECKS[k]),
                  ("computed", obj_get("tilePickD", P("value", k), C("defaultValue", "unknownTile"))),
                  ("preset", "pick_%d" % k), REPORT_BG, REPORT_TEXT)
        for k in range(NUM_TILES)
    ] + [
        empty(preset=dict({"delay": 1}, **sound("place")), cached_={"playList.0": "players"}),
        act("createConversationGroup",
            preset={"video": True, "audio": True, "private": False, "isVideoForAll": False},
            cached_={"members": "players", "indicator": "discussIndicator"}),
    ])

    # ------------------------------------------------------------ rounds
    def report_text_entries():
        """reportText = 'Title: pick' lines from the tile dicts (rebuilt every round)."""
        entries = [("reportText", fmt("fmtReportLine",
                                      X("arg1", obj_get("tileTitleD", P("value", 0), C("defaultValue", "unknownTile"))),
                                      X("arg2", obj_get("tilePickD", P("value", 0), C("defaultValue", "unknownTile")))))]
        for k in range(1, NUM_TILES):
            entries.append(("reportText", fmt("fmtReportAppend", C("arg1", "reportText"),
                                              X("arg2", obj_get("tileTitleD", P("value", k), C("defaultValue", "unknownTile"))),
                                              X("arg3", obj_get("tilePickD", P("value", k), C("defaultValue", "unknownTile"))))))
        return entries

    skip_case_over = [cached("caseOver")]

    def round_groups(r):
        start = group("Round %d start" % r, [
            empty(("roundNumber", r), ("roundTimeLeft", ROUND_SECONDS),
                  ("isAccusation", False), ("isWithdrawn", False), ("isCoronerEnd", False), ("isTimeUp", False),
                  *report_text_entries()),
            notif(preset=dict({"duration": 10}, **sound("reveal")),
                  cached_={"to": "players", "playList.0": "players", "image": "badgeImg"},
                  computed={"header": fmt("fmtRoundHeader", C("arg1", "roundNumber")),
                            "text": fmt("fmtRoundText", C("arg1", "reportText"), C("arg2", "badgesLeft"))}),
        ], skipCondition=skip_case_over)

        discussion = group("Discussion %d" % r, [
            act("selectCentralWidgetDeck",
                preset={"terminationCondition": "get_needed_votes", "neededVotes": 1, "defaultSelect": NEXT_DECK},
                cached_={"actors": "accusersPlusCoroner", "decks": "discussionDecks", "duration": "roundTimeLeft"},
                computed={"question": fmt("fmtDiscussQuestion", C("arg1", "roundNumber"), C("arg2", "badgesLeft"))},
                save=svc(
                    ("remaining", S("getRemainingTimer", P("timerId", "select_central_widget_deck"))),
                    ("roundTimeLeft", S("maxValue", X("list", S("createList", C("arg1", "remaining"), P("arg2", 3))))),
                    ("clicker", first_or(X("list", S("getObjectKeys", C("obj", "lastActionResult"))), C("element", "coroner"))),
                    ("clickedDeck", first_or(X("list", S("getObjectValues", C("obj", "lastActionResult"))), C("element", "nextDeck"))),
                    ("isAccusation", AND(X("arg1", S("contains", C("list", "eDecksInPlay"), C("element", "clickedDeck"))),
                                         X("arg2", S("contains", C("list", "accusers"), C("element", "clicker"))))),
                    ("isCoronerEnd", AND(X("arg1", eq(C("arg1", "clicker"), C("arg2", "coroner"))),
                                         X("arg2", eq(C("arg1", "clickedDeck"), C("arg2", "nextDeck"))))),
                    ("isTimeUp", lt(C("arg1", "remaining"), P("arg2", 3))),
                    ("isWithdrawn", False),
                    ("isSolved", False),
                )),
        ], skipCondition=skip_case_over)

        method_pick = group("Accusation %d: method" % r, [
            empty(
                ("accuser", cached("clicker")),
                ("accuserList", one_list(C("arg1", "clicker"))),
                ("accuserName", name_of(C("id", "clicker"))),
                ("accEIdx", S("indexOf", C("list", "allEDecks"), C("element", "clickedDeck"))),
                ("accEText", sel_at(C("list", "evidenceDraw"), C("index", "accEIdx"))),
                ("accusedIdx", S("integerDivide", C("arg1", "accEIdx"), P("arg2", CARDS_PER_TYPE))),
                ("accused", sel_at(C("list", "suspects"), C("index", "accusedIdx"))),
                ("accusedName", name_of(C("id", "accused"))),
                ("accMBase", S("multiply", C("arg1", "accusedIdx"), P("arg2", CARDS_PER_TYPE))),
                ("accMEnd", S("add", C("arg1", "accMBase"), P("arg2", CARDS_PER_TYPE))),
                ("accusedMDecks", S("sublist", C("list", "allMDecks"), C("start", "accMBase"), C("end", "accMEnd"))),
                ("methodChoices", S("append", C("list", "accusedMDecks"), C("element", "cancelDeck"))),
            ),
            text_card(("preset", CANCEL_DECK), ("cached", "cancelCardText"), ("preset", "cancel_card"),
                      CANCEL_BG, CANCEL_TEXT, font=13),
            notif(preset=dict({"duration": 4}, **sound("secret")),
                  cached_={"to": "players", "playList.0": "players", "image": "badgeImg"},
                  computed={"header": fmt("fmtAccusingHeader", C("arg1", "accuserName")),
                            "text": fmt("fmtAccusingText", C("arg1", "accuserName"), C("arg2", "accusedName"), C("arg3", "accEText"))}),
            act("selectCentralWidgetDeck",
                preset={"pulse": False, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
                cached_={"actors": "accuserList", "decks": "methodChoices", "playList.1": "accuserList",
                         "defaultSelect": "cancelDeck"},
                computed={"question": fmt("fmtMethodQuestion", C("arg1", "accuserName"), C("arg2", "accusedName"), C("arg3", "accEText")),
                          "duration": connected_duration("accuser", METHOD_PICK_SECONDS)},
                save=svc(
                    ("methodDeck", obj_get("lastActionResult", C("value", "accuser"), C("defaultValue", "cancelDeck"))),
                    ("isWithdrawn", eq(C("arg1", "methodDeck"), C("arg2", "cancelDeck"))),
                    ("accMIdxRaw", S("indexOf", C("list", "allMDecks"), C("element", "methodDeck"))),
                    # -1 when withdrawn: clamp so the eager selectElement below is always in range
                    ("accMIdx", S("maxValue", X("list", S("createList", C("arg1", "accMIdxRaw"), P("arg2", 0))))),
                    ("accMText", sel_at(C("list", "methodDraw"), C("index", "accMIdx"))),
                    ("isSolved", AND(X("arg1", NOT(C("arg", "isWithdrawn"))),
                                     X("arg2", eq(C("arg1", "clickedDeck"), C("arg2", "solutionEDeck"))),
                                     X("arg3", eq(C("arg1", "methodDeck"), C("arg2", "solutionMDeck"))))),
                )),
            act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "cancelList"}),
        ], skipCondition=[cached("caseOver"), NOT(C("arg", "isAccusation"))])

        withdrawn = group("Accusation %d: withdrawn" % r, [
            notif(preset={"duration": 4},
                  cached_={"to": "players", "header": "withdrawnHeader", "image": "badgeImg"},
                  computed={"text": fmt("fmtWithdrawnText", C("arg1", "accuserName"))}),
        ], skipCondition=[cached("caseOver"), NOT(C("arg", "isAccusation")), NOT(C("arg", "isWithdrawn"))])

        verdict = group("Accusation %d: verdict" % r, [
            empty(
                ("accusers", S("ifElse", C("condition", "isSolved"), C("thenValue", "accusers"),
                               X("elseValue", S("listsSubtract", C("list1", "accusers"), C("list2", "accuserList"))))),
                ("accusersPlusCoroner", S("concat", C("list1", "accusers"), C("list2", "coronerList"))),
                ("badgesLeft", length("accusers")),
                ("noBadges", eq(C("arg1", "badgesLeft"), P("arg2", 0))),
                ("caseOver", OR(C("arg1", "isSolved"), C("arg2", "noBadges"))),
                ("detectivesWin", cached("isSolved")),
                ("culpritWin", cached("noBadges")),
                ("culpritReason", S("ifElse", C("condition", "noBadges"), P("thenValue", "badges"), C("elseValue", "culpritReason"))),
                ("solverList", S("ifElse", C("condition", "isSolved"), C("thenValue", "accuserList"), C("elseValue", "solverList"))),
            ),
            notif(preset={"duration": 8, "sounds.waitForSoundEnd": False},
                  cached_={"to": "players", "playList.0": "players"},
                  computed={
                      "sounds.list": S("ifElse", C("condition", "isSolved"),
                                       P("thenValue", ["soundboard.success"]), P("elseValue", ["soundboard.failure"])),
                      "image": S("ifElse", C("condition", "isSolved"), C("thenValue", "detectiveImg"), C("elseValue", "badgeImg")),
                      "header": S("ifElse", C("condition", "isSolved"), C("thenValue", "solvedHeader"), C("elseValue", "wrongHeader")),
                      "text": S("ifElse", C("condition", "isSolved"),
                                X("thenValue", fmt("fmtSolvedText", C("arg1", "accuserName"), C("arg2", "accusedName"),
                                                   C("arg3", "accEText"), C("arg4", "accMText"))),
                                X("elseValue", fmt("fmtWrongText", C("arg1", "accuserName"), C("arg2", "accusedName"),
                                                   C("arg3", "accEText"), C("arg4", "accMText"), C("arg5", "badgesLeft")))),
                  }),
        ], skipCondition=[cached("caseOver"), NOT(C("arg", "isAccusation")), cached("isWithdrawn")])

        loop_end = group("Discussion %d end" % r, [
            empty(("isActionLoop", NOT(X("arg", OR(C("arg1", "caseOver"), C("arg2", "isCoronerEnd"), C("arg3", "isTimeUp")))))),
        ])

        groups = [start, [discussion, method_pick, withdrawn, verdict, loop_end]]

        if r < ROUNDS:
            swap_no = r - 1
            swap = group("Swap tile after round %d" % r, [
                notif(preset=dict({"duration": 5}, **sound("reminder")),
                      cached_={"to": "players", "playList.0": "players", "text": "roundOverText", "image": "coronerImg"},
                      computed={"header": fmt("fmtRoundOverHeader", C("arg1", "roundNumber"))}),
                act("removeAllHighlightDecks"),
                act("removeWidget", preset={"id": "GenericCardWidget"}),
                empty(
                    ("newTile", S("getCachedValue", P("name", "spareTiles.%d" % swap_no))),
                    ("newTitle", S("getObjectField", C("obj", "newTile"), P("field", "title"))),
                    ("newOpts", S("getObjectField", C("obj", "newTile"), P("field", "options"))),
                    ("swapTitles", S("createList", *[
                        X("arg%d" % (k - 1), obj_get("tileTitleD", P("value", k), C("defaultValue", "unknownTile")))
                        for k in range(2, NUM_TILES)])),
                ),
                act("createVote",
                    preset={"type": "target_poll", "terminationCondition": "get_all_votes",
                            "showResultInRealTime": False, "oneClick": True, "private": True},
                    cached_={"actors": "coronerList", "targets": "swapTitles", "title": "coronerReportTitle"},
                    computed={"question": fmt("fmtSwapWhichQuestion", C("arg1", "newTitle")),
                              "duration": connected_duration("coroner", CORONER_PICK_SECONDS)},
                    save=svc(
                        ("swapList", cached("lastActionResult.voteResult")),
                        ("swapTitle", first_or(C("list", "swapList"), X("element", S("randomElement", C("list", "swapTitles"))))),
                        ("swapIdx", S("add", X("arg1", S("indexOf", C("list", "swapTitles"), C("element", "swapTitle"))), P("arg2", 2))),
                        ("oldTitle", obj_get("tileTitleD", C("value", "swapIdx"), C("defaultValue", "unknownTile"))),
                        ("swapDeck", sel_at(C("list", "tileDecks"), C("index", "swapIdx"))),
                        ("swapDeckList", one_list(C("arg1", "swapDeck"))),
                    )),
                act("createVote",
                    preset={"type": "target_poll", "terminationCondition": "get_all_votes",
                            "showResultInRealTime": False, "oneClick": True, "private": True},
                    cached_={"actors": "coronerList", "targets": "newOpts", "title": "coronerReportTitle"},
                    computed={"question": fmt("fmtSwapPickQuestion", C("arg1", "newTitle"),
                                              C("arg2", "solutionEText"), C("arg3", "solutionMText")),
                              "duration": connected_duration("coroner", CORONER_PICK_SECONDS)},
                    save=svc(
                        ("newPickList", cached("lastActionResult.voteResult")),
                        ("newPick", first_or(C("list", "newPickList"), X("element", S("randomElement", C("list", "newOpts"))))),
                        ("tileTitleD", obj_set("tileTitleD", C("fieldName", "swapIdx"), C("value", "newTitle"))),
                        ("tilePickD", obj_set("tilePickD", C("fieldName", "swapIdx"), C("value", "newPick"))),
                    )),
                act("restoreWidget", preset={"id": "GenericCardWidget"}),
                act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "swapDeckList"}),
                act("setDeckLabel", cached_={"deck": "swapDeck", "label": "newTitle"}),
                text_card(("cached", "swapDeck"), ("cached", "newPick"), ("preset", "swap_%d" % swap_no),
                          REPORT_BG, REPORT_TEXT),
                act("highlightDecks", preset={"color": SWAP_HIGHLIGHT}, cached_={"decks": "swapDeckList"}),
                notif(preset=dict({"duration": 7}, **sound("place")),
                      cached_={"to": "players", "playList.0": "players", "image": "coronerImg"},
                      computed={"header": fmt("fmtSwapHeader", C("arg1", "newTitle")),
                                "text": fmt("fmtSwapText", C("arg1", "oldTitle"), C("arg2", "newTitle"), C("arg3", "newPick"))}),
            ], skipCondition=skip_case_over)
            groups.append(swap)
        return groups

    rounds = []
    for r in range(1, ROUNDS + 1):
        rounds += round_groups(r)

    # ------------------------------------------------------------ resolution
    time_up = group("Three rounds passed", [
        empty(("caseOver", True), ("culpritWin", True)),
    ], skipCondition=skip_case_over)

    witness_challenge = group("Witness challenge", [
        act("removeAllHighlightDecks"),
        notif(preset=dict({"duration": 8}, **sound("secret")),
              cached_={"to": "players", "playList.0": "players", "header": "witnessAlertHeader", "image": "witnessImg"},
              computed={"text": fmt("fmtWitnessAlertText", C("arg1", "culpritName"))}),
        act("createCardVote",
            preset={"terminationCondition": "get_all_votes", "answersQuantity": 1,
                    "allowFewerAnswers": False, "allowSkipping": False, "allowRevoting": True, "oneClick": True,
                    "showResultInRealTime": True, "showResultDuration": 3,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"actors": "culpritList", "targets": "goodTeam", "playList.1": "culpritList", "title": "witnessGuessTitle"},
            computed={"question": fmt("fmtWitnessGuessQuestion", C("arg1", "culpritName")),
                      "duration": connected_duration("culprit", WITNESS_GUESS_SECONDS)},
            save=svc(
                ("wGuessList", cached("lastActionResult.voteResult")),
                ("wGuess", first_or(C("list", "wGuessList"), P("element", "nobody"))),
                ("wGuessName", S("listToString", X("list", S("getPlayerNamesByIds", X("ids", S("intersect", C("list1", "goodTeam"), C("list2", "wGuessList"))))))),
                ("witnessFound", eq(C("arg1", "wGuess"), C("arg2", "witness"))),
                ("detectivesWin", NOT(C("arg", "witnessFound"))),
                ("culpritWin", cached("witnessFound")),
                ("culpritReason", S("ifElse", C("condition", "witnessFound"), P("thenValue", "witness"), C("elseValue", "culpritReason"))),
            )),
        notif(preset={"duration": 7, "sounds.waitForSoundEnd": False},
              cached_={"to": "players", "playList.0": "players", "image": "witnessImg"},
              computed={
                  "sounds.list": S("ifElse", C("condition", "witnessFound"),
                                   P("thenValue", ["soundboard.failure"]), P("elseValue", ["soundboard.success"])),
                  "header": S("ifElse", C("condition", "witnessFound"), C("thenValue", "witnessFoundHeader"), C("elseValue", "witnessSafeHeader")),
                  "text": S("ifElse", C("condition", "witnessFound"),
                            X("thenValue", fmt("fmtWitnessFoundText", C("arg1", "culpritName"), C("arg2", "witnessName"))),
                            X("elseValue", fmt("fmtWitnessSafeText", C("arg1", "culpritName"), C("arg2", "wGuessName"), C("arg3", "witnessName")))),
              }),
    ], skipCondition=[NOT(C("arg", "detectivesWin")), NOT(C("arg", "hasWitness"))])

    detectives_win = group("Detectives win", [
        update_score([score_entry(C("arg1", "goodTeam"), "delta", P("arg2", 2))]),
        update_score([score_entry(C("arg1", "solverList"), "delta", P("arg2", 1))]),
        update_score([score_entry(C("arg1", "coronerList"), "delta", P("arg2", 1))]),
        act("animateBox", preset={"animation": "success"}, cached_={"userIds": "goodTeam"}),
        notif(preset=dict({"duration": 10}, **sound("success")),
              cached_={"to": "players", "playList.0": "players", "image": "detectiveImg", "text": "revealText"},
              computed={"header": fmt("fmtDetectivesWinHeader", X("arg1", names_of("solverList")))}),
    ], skipCondition=[NOT(C("arg", "detectivesWin"))])

    culprit_wins = group("Culprit wins", [
        update_score([score_entry(C("arg1", "culpritList"), "delta", P("arg2", 3))]),
        update_score([score_entry(C("arg1", "accompliceList"), "delta", P("arg2", 2))], skip=[NOT(C("arg", "hasAccomplice"))]),
        update_score([score_entry(C("arg1", "coronerList"), "delta", P("arg2", 1))]),
        act("animateBox", preset={"animation": "winner"}, cached_={"userIds": "badTeam"}),
        notif(preset=dict({"duration": 10}, **sound("clap")),
              cached_={"to": "players", "playList.0": "players", "image": "culpritImg", "text": "revealText"},
              computed={"header": S("ifElse", X("condition", eq(C("arg1", "culpritReason"), P("arg2", "witness"))),
                                    C("thenValue", "witnessStealHeader"),
                                    X("elseValue", S("ifElse", X("condition", eq(C("arg1", "culpritReason"), P("arg2", "badges"))),
                                                     C("thenValue", "badgesHeader"), C("elseValue", "timeoutHeader"))))}),
    ], skipCondition=[cached("detectivesWin")])

    review = group("Review case", [
        # Sequential reveal (Ankit 2026-10-01): the culprit's side first, then the witness, then everyone.
        act("showRole", preset=dict(sound("reveal")), cached_={"to": "players", "from": "badTeam", "playList.0": "players"}),
        act("emptyAction", preset={"delay": 2}),
        act("showRole", preset=dict(sound("secret")), cached_={"to": "players", "from": "witnessList", "playList.0": "players"},
            skip=[eq(X("arg1", S("listLength", C("list", "witnessList"))), P("arg2", 0))]),
        act("emptyAction", preset={"delay": 2},
            skip=[eq(X("arg1", S("listLength", C("list", "witnessList"))), P("arg2", 0))]),
        act("showRole", cached_={"to": "players", "from": "players"}),
        act("removeAllHighlightDecks"),
        act("highlightDecks", preset={"color": SOLUTION_HIGHLIGHT}, cached_={"decks": "solutionDecks"}),
        act("highlightPlayers", preset={"color": CULPRIT_HIGHLIGHT}, cached_={"listOfPlayers": "badTeam"}),
        act("selectCentralWidgetDeck",
            preset={"duration": REVIEW_SECONDS, "pulse": False},
            cached_={"actors": "host", "decks": "solutionDecks", "defaultSelect": "solutionEDeck"},
            computed={"question": fmt("fmtReviewQuestion", X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
    ])

    cleanup = group("Cleanup", [
        act("destroyConversationGroups"),
        act("removeAllHighlightDecks"),
        act("removeAllHighlights"),
        act("hideRole", cached_={"to": "players", "from": "players"}),
        act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "tileDecks"}),
        act("moveCards", preset={"type": "deck", "to": "discard"}, cached_={"from": "suspectDecksInPlay"}),
        act("removeWidget", preset={"id": "GenericCardWidget"}),
    ])

    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)

    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT(C("arg", "reset"))])

    end_clip = group("End clip", [{"key": "endClip"}])

    loop = [tutorial, first_case_only, case_setup, prepare_briefings, briefings, build_board, deal_cards,
            the_crime, coroner_report] + rounds + [
            time_up, witness_challenge, detectives_win, culprit_wins, review, cleanup,
            end_game, reset_scores, end_clip]

    return {
        "gameInitOptions": gio,
        "visualSettings": visual,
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
        raise SystemExit("run scripts/cold_case/gen_cold_case_assets.py first (needs %s)" % ASSETS_JSON)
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
