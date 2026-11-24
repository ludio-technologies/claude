#!/usr/bin/env python3
"""Generate game_jsons/stitch_up.json (+ stitch_up_describe.json) — Stitch Up,
a retheme of Gartic Phone's Exquisite Corpse mode.

Round: N chains (one per player), each a creature prompt from the bank. Three
segments — head, torso, legs — each drawn by a different player: segment k of
chain i is drawn by player (i + k) mod N. A drawer of segment 2 or 3 sees ONLY a
thin strip (the bottom STRIP px) of the previous segment, painted onto their
whiteboard as the createDrawing `defaultImage`. When the legs are in, every chain
is stitched into one tall image, revealed one by one, and everyone votes for the
best creature; its three artists score 2 each.

Everything visual is a Cloudinary URL transform of the captured whiteboard PNGs
(the engine uploads captures to OUR cloud: res.cloudinary.com/liars-club/…/drawings/…).
The transform templates live in strings.Default (fmtStripUrl / fmtCompositeUrl)
so the geometry can be tweaked without touching the loop.

  python3 scripts/stitch_up/gen_stitch_up.py          # writes both JSONs

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Structure follows
scripts/ballpark/gen_ballpark.py.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "stitch_up.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "stitch_up.json")
OUT_DESCRIBE = os.path.join(ROOT, "game_jsons", "stitch_up_describe.json")
ASSETS_JSON = os.path.join(HERE, "stitch_up_assets.json")

DRAW_SECONDS = 90          # per segment
SUBMIT_NOTE_SECONDS = 5    # "got it" confirmation to the drawer
REVEAL_SECONDS = 8         # per creature
VOTE_SECONDS = 30
WINNER_SECONDS = 8
SMALL_GROUP = 4            # <= this many players: self-votes count (else nobody could vote at N=3)
SEGMENTS = ["head", "torso", "legs"]

CLOUD_PREFIX = "https://res.cloudinary.com/liars-club/image/upload/"
# substring offsets into a capture URL:
#   https://res.cloudinary.com/liars-club/image/upload/v1789869591/drawings/<id>.png
#   ^ 0                                                ^ 51 (50 if http://)  ^ 72 = off + len("v1789869591/") + len("drawings/")
PID_SKIP = len("v1789869591/") + len("drawings/")     # 21
EXT_LEN = len(".png")

# ---------------------------------------------------------------- palette
BG = "#FFF4E0"        # cream
TEXT = "#2B2D42"      # ink
BORDER = "#E76F51"    # coral
DONE_HIGHLIGHT = "#2ECC71"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
DRAW_COLORS = ["black", "red", "orange", "gold", "green", "aqua", "blue", "purple", "pink", "brown", "coral"]
DRAW_TOOLS = ["pen", "eraser", "circle", "circleFill", "rect", "rectFill"]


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


def empty(*entries, **kw):
    a = {"key": "emptyAction"}
    if "skip" in kw:
        a["skipCondition"] = kw["skip"]
    if "payload" in kw:
        a["payload"] = kw["payload"]
    if entries:
        a["saveValueInCache"] = svc(*entries)
    return a


def length(var):
    return S("listLength", C("list", var))


def at(list_var, index_var):
    """selectElement(list, cached index)."""
    return S("selectElement", C("list", list_var), C("index", index_var))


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


def action(key, preset=None, cached_=None, computed=None, skip=None, svc_=None):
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
        a["saveValueInCache"] = svc_
    return a


def notif(preset=None, cached_=None, computed=None, skip=None):
    return action("createNotification", preset, cached_, computed, skip)


def group(name, actions, **kw):
    g = {"name": name}
    for k in ("turnPlayersToSpectators", "turnSpectatorsToPlayers", "skipCondition",
              "repeat", "parallel", "checkWinCondition"):
        if k in kw:
            g[k] = kw[k]
    g["actions"] = actions
    return g


def NOT(var):
    return S("logicalNOT", C("arg", var))


# ---------------------------------------------------------------- content bank
def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    out, seen = [], set()
    for it in items:
        p = (it["prompt"] if isinstance(it, dict) else it).strip()
        for ch in '"()':
            if ch in p:
                raise SystemExit("prompt %r contains %r (breaks formatString/JSON)" % (p, ch))
        if p.lower() in seen:
            print("  dup skipped:", p)
            continue
        seen.add(p.lower())
        out.append(p)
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
def build_strings(bank, assets, geo):
    like = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
    dislike = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    W, H, STRIP = geo["w"], geo["h"], geo["strip"]
    BODY = H - STRIP
    COMP_H = H + 2 * BODY
    guide_layer = "l_" + assets["guide"]["public_id"].replace("/", ":")
    fmt_strip = (CLOUD_PREFIX
                 + "c_scale,w_%d,h_%d/c_crop,w_%d,h_%d,g_south/c_pad,w_%d,h_%d,g_north/" % (W, H, W, STRIP, W, H)
                 + guide_layer + "/fl_layer_apply/($1)")
    fmt_comp = (CLOUD_PREFIX
                + "c_scale,w_%d,h_%d/c_pad,w_%d,h_%d,g_north,b_white/" % (W, H, W, COMP_H)
                + "l_drawings:($2)/c_scale,w_%d,h_%d/c_crop,w_%d,h_%d,g_south/fl_layer_apply,g_north,y_%d/" % (W, H, W, BODY, H)
                + "l_drawings:($3)/c_scale,w_%d,h_%d/c_crop,w_%d,h_%d,g_south/fl_layer_apply,g_north,y_%d/($1)" % (W, H, W, BODY, H + BODY))

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Stitch Up!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Stitch Up!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Stitch Up",
        "tut1Text": "Every round starts one creature per player - a prompt like <b>a rockstar octopus</b>. Three different artists each draw one part of it: the <b>head</b>, the <b>torso</b> and the <b>legs</b> - without ever seeing each other's work.",
        "tut2Header": "The stitch line",
        "tut2Text": "Run your lines down through the <b>dashed line</b> near the bottom of your canvas. Only that thin strip is passed on: the next artist sees just the ends of your lines at the top of their canvas and has to carry on from there.",
        "tut3Header": "Three drawings each",
        "tut3Text": "You draw a head for one creature, then a torso for another, then legs for a third. About <b>90 seconds</b> per part - hit <b>Submit</b> when you're done. The prompt is shown to all three artists.",
        "tut4Header": "The reveal",
        "tut4Text": "When the legs are in, every creature is stitched together and shown one by one. Then everyone votes for their favourite. You can't vote for a creature you helped draw (unless there are 4 or fewer of you).",
        "tut5Header": "Scoring",
        "tut5Text": "The three artists behind the winning creature get <b>2 points</b> each. After every round the host decides whether to keep playing - most points wins. It's about the reveal, not the points!",
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "roundStartText": "Three drawings each: a head, then a torso, then legs. You only ever see a sliver of the previous artist's work - keep your lines running through the dashed line!",
        "fmtRoundClip": "Stitch Up round ($1)",
        "fmtDrawHead": "HEAD of ($1). Draw the head, and run your neck lines down through the dashed line at the bottom - that strip is all the next artist will see.",
        "fmtDrawTorso": "TORSO of ($1). The marks at the top are the bottom of the head - carry on from them, and run your lines down through the dashed line at the bottom.",
        "fmtDrawLegs": "LEGS of ($1). The marks at the top are the bottom of the torso - carry on from them and finish the creature.",
        "submittedHeader": "Got it!",
        "submittedText": "This is what you passed on. Hang tight while the other artists finish.",
        "fmtChainLabel": "($1). ($2)",
        "fmtRevealText": "Head by <b>($1)</b>, torso by <b>($2)</b>, legs by <b>($3)</b>.",
        "voteTitle": "Best creature?",
        "voteQuestion": "Which creature is the best stitch-up? Votes for a creature you drew on don't count.",
        "voteQuestionSmall": "Which creature is the best stitch-up? Small group - you may vote for your own.",
        "fmtWinnerHeader": "Best creature: ($1)",
        "fmtWinnerText": "Stitched up by <b>($1)</b> with ($2) votes - 2 points each!",
        "fmtGalleryQuestion": "All the creatures! ($1), click any creature to continue.",
        "noVotesHeader": "No votes!",
        "noVotesText": "Nobody voted for anyone else's creature - no points this round.",
        "fmtMoment": "($1) - stitched up by ($2)",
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
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        "guideImg": "guide",
        # whiteboard + Cloudinary plumbing (not player-facing, hoisted so geometry is tweakable)
        "drawColors": DRAW_COLORS,
        "fmtStripUrl": fmt_strip,
        "fmtCompositeUrl": fmt_comp,
        "blankCaptureUrl": assets["blank"]["secure_url"],
        # content
        "promptBank": bank,
    }


# ---------------------------------------------------------------- helpers for URLs
def url_offset(url_var):
    """51 for https://res.cloudinary.com/liars-club/image/upload/, 50 for http://."""
    return S("ifElse",
             X("condition", S("equals",
                              X("arg1", S("substring", C("text", url_var), P("start", 0), P("end", 5))),
                              P("arg2", "https"))),
             P("thenValue", len(CLOUD_PREFIX)),
             P("elseValue", len(CLOUD_PREFIX) - 1))


def url_tail(url_var, off_var):
    """v<ts>/drawings/<id>.png"""
    return S("substring", C("text", url_var), C("start", off_var),
             X("end", S("stringLength", C("text", url_var))))


def url_pid(url_var, off_var):
    """<id> — the public id inside the drawings/ folder (no extension)."""
    return S("substring", C("text", url_var),
             X("start", S("add", C("arg1", off_var), P("arg2", PID_SKIP))),
             X("end", S("subtract", X("arg1", S("stringLength", C("text", url_var))), P("arg2", EXT_LEN))))


def seg_url(k, chain_var):
    return S("getCachedObjectValue", P("objectName", "seg%dUrls" % k), C("value", chain_var),
             C("defaultValue", "blankCaptureUrl"))


# ---------------------------------------------------------------- game loop pieces
def segment_groups(k):
    """Prepare (sequential repeat) -> Draw (smart parallel) -> Finish, for segment k."""
    name = SEGMENTS[k]
    fmt_key = {0: "fmtDrawHead", 1: "fmtDrawTorso", 2: "fmtDrawLegs"}[k]

    # chain drawn by player p in segment k: (p + N - k) mod N
    if k == 0:
        chain_expr = cached("repeatIndex")
    else:
        n_minus_k = (S("dec", C("arg", "numPlayers")) if k == 1
                     else S("subtract", C("arg1", "numPlayers"), P("arg2", k)))
        chain_expr = S("remainder",
                       X("arg1", S("add", C("arg1", "repeatIndex"), X("arg2", n_minus_k))),
                       C("arg2", "numPlayers"))
    entries = [
        ("prepPlayer", at("players", "repeatIndex")),
        ("prepChain", chain_expr),
        ("prepPrompt", at("roundPrompts", "prepChain")),
    ]
    if k == 0:
        entries.append(("prepDefault", cached("guideImg")))
    else:
        entries += [
            ("prepPrevUrl", seg_url(k - 1, "prepChain")),
            ("prepPrevOff", url_offset("prepPrevUrl")),
            ("prepDefault", S("formatString", C("format", "fmtStripUrl"),
                              X("arg1", url_tail("prepPrevUrl", "prepPrevOff")))),
        ]
    entries += [
        ("drawChains", S("append", C("list", "drawChains"), C("element", "prepChain"))),
        ("drawQuestions", S("append", C("list", "drawQuestions"),
                            X("element", S("formatString", C("format", fmt_key), C("arg1", "prepPrompt"))))),
        ("drawDefaults", S("append", C("list", "drawDefaults"), C("element", "prepDefault"))),
        ("drawDurations", S("append", C("list", "drawDurations"),
                            X("element", S("ifElse",
                                           X("condition", S("contains", X("list", S("allConnectedUsers")),
                                                            C("element", "prepPlayer"))),
                                           P("thenValue", DRAW_SECONDS), P("elseValue", 1))))),
    ]
    prepare = group("Prepare %s" % name, [empty(*entries)], repeat={"qnt": cached("numPlayers")})

    me = S("createList", X("arg1", at("players", "spaIndex")))
    draw = action(
        "createDrawing",
        preset={
            "terminationCondition": "get_all",
            "capture": True,
            "vertical": bool(GEO["vertical"]),
            "private": True,
            "tools": DRAW_TOOLS,
            "sounds.waitForSoundEnd": False,
            "sounds.list": ["soundboard.reminder"],
        },
        cached_={"colors": "drawColors"},
        computed={
            "actors": me,
            "playList.1": me,
            "question": at("drawQuestions", "spaIndex"),
            "defaultImage": at("drawDefaults", "spaIndex"),
            "duration": at("drawDurations", "spaIndex"),
        },
        svc_=svc(
            # keyed by chain index; the value is inlined so parallel branches share no scratch var
            ("seg%dUrls" % k, S("setCachedObjectFieldValue",
                                 P("objectName", "seg%dUrls" % k),
                                 X("fieldName", at("drawChains", "spaIndex")),
                                 X("value", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                              P("value", "url"), C("defaultValue", "blankCaptureUrl"))))),
        ),
    )
    done_highlight = action("highlightPlayers", preset={"color": DONE_HIGHLIGHT},
                            computed={"listOfPlayers": me})
    confirm = notif(
        preset={"duration": SUBMIT_NOTE_SECONDS},
        cached_={"header": "submittedHeader", "text": "submittedText"},
        computed={
            "to": me,
            "image": S("getCachedObjectValue", P("objectName", "seg%dUrls" % k),
                       X("value", at("drawChains", "spaIndex")), C("defaultValue", "blankCaptureUrl")),
        })
    draw_group = group("Draw %s" % name, [draw, done_highlight, confirm],
                       parallel={"type": "smart", "qnt": cached("numPlayers")})

    finish = group("Finish %s" % name, [
        {"key": "removeAllHighlights"},
        empty(("drawChains", []), ("drawQuestions", []), ("drawDefaults", []), ("drawDurations", [])),
    ])
    return [prepare, draw_group, finish]


def build_group():
    """Per chain: composite URL, label, its three drawers."""
    e = empty(
        ("bUrl0", seg_url(0, "repeatIndex")),
        ("bUrl1", seg_url(1, "repeatIndex")),
        ("bUrl2", seg_url(2, "repeatIndex")),
        ("bOff0", url_offset("bUrl0")),
        ("bOff1", url_offset("bUrl1")),
        ("bOff2", url_offset("bUrl2")),
        ("composites", S("append", C("list", "composites"),
                         X("element", S("formatString", C("format", "fmtCompositeUrl"),
                                        X("arg1", url_tail("bUrl0", "bOff0")),
                                        X("arg2", url_pid("bUrl1", "bOff1")),
                                        X("arg3", url_pid("bUrl2", "bOff2")))))),
        ("chainLabels", S("append", C("list", "chainLabels"),
                          X("element", S("formatString", C("format", "fmtChainLabel"),
                                         X("arg1", S("inc", C("arg", "repeatIndex"))),
                                         X("arg2", at("roundPrompts", "repeatIndex")))))),
        # who drew what: segment k of chain i was drawn by players[(i + k) mod N]
        ("headDrawers", S("append", C("list", "headDrawers"), X("element", at("players", "repeatIndex")))),
        ("torsoDrawers", S("append", C("list", "torsoDrawers"),
                           X("element", S("selectElement", C("list", "players"),
                                          X("index", S("remainder", X("arg1", S("inc", C("arg", "repeatIndex"))),
                                                       C("arg2", "numPlayers"))))))),
        ("legDrawers", S("append", C("list", "legDrawers"),
                         X("element", S("selectElement", C("list", "players"),
                                        X("index", S("remainder", X("arg1", S("add", C("arg1", "repeatIndex"), P("arg2", 2))),
                                                     C("arg2", "numPlayers"))))))),
    )
    return group("Build creatures", [e], repeat={"qnt": cached("numPlayers")})


def drawers_of(index_var):
    """[head, torso, legs] drawer ids of chain <index_var>."""
    return S("createList", X("arg1", at("headDrawers", index_var)),
             X("arg2", at("torsoDrawers", index_var)), X("arg3", at("legDrawers", index_var)))


def reveal_group():
    show = notif(
        preset={"duration": REVEAL_SECONDS, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reveal"]},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": at("chainLabels", "repeatIndex"),
            "text": S("formatString", C("format", "fmtRevealText"),
                      X("arg1", S("getPlayerNameById", X("id", at("headDrawers", "repeatIndex")))),
                      X("arg2", S("getPlayerNameById", X("id", at("torsoDrawers", "repeatIndex")))),
                      X("arg3", S("getPlayerNameById", X("id", at("legDrawers", "repeatIndex"))))),
            "image": at("composites", "repeatIndex"),
        })
    return group("Reveal creatures", [show], repeat={"qnt": cached("numPlayers")})


def vote_group():
    vote = action(
        "createVote",
        preset={
            "type": "target_poll",
            "terminationCondition": "get_all_votes",
            "showResultInRealTime": False,
            "showResultDuration": 3,
            "showResultDelay": 0,
            "duration": VOTE_SECONDS,
            "oneClick": True,
            "allowRevoting": False,
            "vertical": True,
        },
        cached_={"actors": "players", "title": "voteTitle", "targets": "chainLabels"},
        computed={"question": S("ifElse", C("condition", "smallGroup"),
                                C("thenValue", "voteQuestionSmall"), C("elseValue", "voteQuestion"))},
        svc_=svc(("voteVoters", cached("lastActionResult.answersVoters"))),
    )
    return group("Vote", [vote])


def tally_groups():
    tally = group("Tally", [empty(
        ("tLabel", at("chainLabels", "repeatIndex")),
        ("tVoters", S("getCachedObjectValue", P("objectName", "voteVoters"), C("value", "tLabel"),
                      P("defaultValue", []))),
        ("tValid", S("ifElse", C("condition", "smallGroup"), C("thenValue", "tVoters"),
                     X("elseValue", S("listsSubtract", C("list1", "tVoters"),
                                      X("list2", drawers_of("repeatIndex")))))),
        ("chainVotes", S("append", C("list", "chainVotes"), X("element", length("tValid")))),
    )], repeat={"qnt": cached("numPlayers")})

    count = group("Count votes", [empty(
        ("maxVotes", S("maxValue", C("list", "chainVotes"))),
        ("noVotes", S("equals", C("arg1", "maxVotes"), P("arg2", 0))),
    )])

    pick = empty(
        ("aVotes", at("chainVotes", "repeatIndex")),
        ("aWin", S("logicalAND", X("arg1", S("equals", C("arg1", "aVotes"), C("arg2", "maxVotes"))),
                   X("arg2", S("greaterThan", C("arg1", "maxVotes"), P("arg2", 0))))),
        ("aDrawers", drawers_of("repeatIndex")),
        ("aLabel", at("chainLabels", "repeatIndex")),
        ("aComposite", at("composites", "repeatIndex")),
        ("aNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "aDrawers"))),
                     P("readable", True))),
    )
    not_win = NOT("aWin")
    win_deck = action("highlightDecks", preset={"color": WIN_HIGHLIGHT}, skip=not_win,
                      computed={"decks": S("createList", X("arg1", at("galleryDecks", "repeatIndex")))})
    win_sound = empty(skip=not_win, payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
                                             "cached": {"playList.0": "players"}})
    award = update_score([score_entry(C("arg1", "aDrawers"), "delta", P("arg2", 2))], skip=not_win)
    animate = action("animateBox", preset={"animation": "winner"}, cached_={"userIds": "aDrawers"}, skip=not_win)
    cheer = notif(
        skip=not_win,
        preset={"duration": WINNER_SECONDS, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
        cached_={"to": "players", "image": "aComposite", "playList.0": "players"},
        computed={
            "header": S("formatString", C("format", "fmtWinnerHeader"), C("arg1", "aLabel")),
            "text": S("formatString", C("format", "fmtWinnerText"), C("arg1", "aNames"), C("arg2", "aVotes")),
        })
    moment = action("createMoment", skip=not_win,
                    cached_={"list1": "aDrawers", "list2": "aDrawers", "mediaUrl": "aComposite"},
                    computed={"description": S("formatString", C("format", "fmtMoment"),
                                               C("arg1", "aLabel"), C("arg2", "aNames"))})
    awards = group("Award winners", [pick, win_deck, award, win_sound, animate, moment],
                   repeat={"qnt": cached("numPlayers")})

    no_votes = group("No votes", [
        notif(preset={"duration": 5}, cached_={"to": "players", "header": "noVotesHeader", "text": "noVotesText"}),
    ], skipCondition=[NOT("noVotes")])
    return [tally, count] + gallery_show_groups("composites", GALLERY_BG) + [awards, no_votes, gallery_advance_group()]


# ---------------------------------------------------------------- end-of-round gallery
# Every creatures of the round on the central widget at once, labelled with the number it had in
# the vote; winners are highlighted gold and animated instead of announced in a notification
# (Ankit, 2026-09-27: Who Drew? / Caption Contraption ending). The host clicks to move on.
GALLERY_DECKS = ["gallery_%d" % i for i in range(12)]
GALLERY_RATIO = 0.6
WIN_HIGHLIGHT = "#F6C44A"


def gallery_dims(n):
    return [1, n] if n <= 5 else [2, -(-n // 2)]


def gallery_setup_actions():
    return [action("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                                 "enlargeOnHover": True}) for d in GALLERY_DECKS] + [
        action("createCustomDeck", preset={"name": "galleryDiscard", "public": True, "counter": False})]


def gallery_show_groups(images_var, bg_url):
    show = group("Gallery board", [
        empty(("galleryDecks", S("sublist", C("list", "allGalleryDecks"), P("start", 0), C("end", "numPlayers")))),
        action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50}),
        action("createGenericCardWidget",
               preset={"ratio": str(GALLERY_RATIO), "textColor": "black", "backgroundImage": bg_url},
               cached_={"decks": "galleryDecks"},
               computed={"dimensions": S("getObjectField", C("obj", "galleryDims"), C("field", "numPlayers"))}),
        action("setDeckLabels", cached_={"decks": "galleryDecks"},
               computed={"labels": S("sublist", C("list", "galleryLabels"), P("start", 0), C("end", "numPlayers"))}),
    ])
    place = group("Gallery cards", [
        empty(("galDeck", at("galleryDecks", "repeatIndex")), ("galImage", at(images_var, "repeatIndex"))),
        action("createCard", preset={"ratio": GALLERY_RATIO, "background": "white", "enlargeOnHover": True},
               cached_={"deck": "galDeck", "cardImage": "galImage"}),
        empty(payload={"preset": {"delay": 0.3}}),
    ], repeat={"qnt": cached("numPlayers")})
    return [show, place]


def gallery_advance_group():
    return group("Gallery advance", [
        action("selectCentralWidgetDeck",
               preset={"pulse": False},   # untimed: the host moves on when the group is ready
               cached_={"actors": "host", "decks": "galleryDecks", "defaultSelect": "galleryDecks.0"},
               computed={"question": S("formatString", C("format", "fmtGalleryQuestion"),
                                       X("arg1", S("getPlayerNameById", C("id", "host.0"))))}),
        {"key": "removeAllHighlightDecks"},
        action("moveCards", preset={"type": "deck", "to": "galleryDiscard"}, cached_={"from": "galleryDecks"}),
        action("removeWidget", preset={"id": "GenericCardWidget"}),
    ])


# ---------------------------------------------------------------- assembly
GEO = None


def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit
    global GALLERY_BG
    GALLERY_BG = assets["wallpaper"]["url"].replace("/image/upload/", "/image/upload/e_colorize:88,co_rgb:F6F3EC/")

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 3,
        "maxPlayers": 12,
        "preferredPlayersQnt": [5, 6, 8],
        "timePerRound": 8,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone draws.",
                    "color": "#4EC1D0", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Artist",
                          "description": "Draw one part of a creature - head, torso or legs.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "an "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "soundboard": {"default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
        }},
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/stitch_up/winner.json"},
        "images": {
            "banner": {"url": assets["banner"]["url"]},
            "wallpaper": {"url": assets["wallpaper"]["url"]},
            "guide": {"url": assets["guide"]["url"]},
            "winner": {"url": WINNER_GIF},
        },
        "strings": {"Default": build_strings(bank, assets, GEO)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    layout = action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})

    before = [
        action("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("roundNumber", 0),
            ("allGalleryDecks", GALLERY_DECKS),
            ("galleryLabels", [str(i + 1) for i in range(len(GALLERY_DECKS))]),
            ("galleryDims", {str(n): gallery_dims(n) for n in range(1, len(GALLERY_DECKS) + 1)}),
            ("unusedPrompts", cached("promptBank")),
            ("drawChains", []), ("drawQuestions", []), ("drawDefaults", []), ("drawDurations", []),
            ("composites", []), ("chainLabels", []), ("chainVotes", []),
            ("headDrawers", []), ("torsoDrawers", []), ("legDrawers", []),
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": S("formatString", C("format", "fmtTeachMoment"),
                                  X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        *gallery_setup_actions(),
        action("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"}),
    ]

    tutorial = group("Tutorial", [
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT("tutorial")])

    first_layout = group("Vertical layout", [layout],
                         skipCondition=[S("greaterThan", C("arg1", "gameLoopIndex"), P("arg2", 0))])

    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("reset", False),
            ("smallGroup", S("lessThanOrEqual", C("arg1", "numPlayers"), P("arg2", SMALL_GROUP))),
            # refill from the pristine bank when fewer than numPlayers prompts are left
            ("promptPool", S("shuffleList", X("list", S("ifElse",
                X("condition", S("lessThan", X("arg1", length("unusedPrompts")), C("arg2", "numPlayers"))),
                C("thenValue", "promptBank"), C("elseValue", "unusedPrompts"))))),
            ("promptPoolSize", length("promptPool")),
            ("roundPrompts", S("sublist", C("list", "promptPool"), P("start", 0), C("end", "numPlayers"))),
            ("unusedPrompts", S("sublist", C("list", "promptPool"), C("start", "numPlayers"), C("end", "promptPoolSize"))),
            ("seg0Urls", {}), ("seg1Urls", {}), ("seg2Urls", {}),
            ("drawChains", []), ("drawQuestions", []), ("drawDefaults", []), ("drawDurations", []),
            ("composites", []), ("chainLabels", []), ("chainVotes", []),
            ("headDrawers", []), ("torsoDrawers", []), ("legDrawers", []),
        ),
        action("startClip", computed={"title": S("formatString", C("format", "fmtRoundClip"), C("arg1", "roundNumber"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "text": "roundStartText"},
              computed={"header": S("formatString", C("format", "fmtRoundHeader"), C("arg1", "roundNumber"))}),
    ])

    round_end = group("Round end", [empty(("currentMinScore", S("getMinCurrentScore")))])
    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)
    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT("reset")])
    end_clip = group("End clip", [{"key": "endClip"}])
    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, first_layout, round_setup]
    for k in range(3):
        loop += segment_groups(k)
    loop += [build_group(), reveal_group(), vote_group()] + tally_groups()
    loop += [round_end, end_game, reset_scores, end_clip, change_players]

    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        action("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
        update_score([score_entry(X("arg1", S("createList", C("arg1", "newPlayer"))), "score", C("arg2", "currentMinScore"))]),
        action("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"}),
        layout,
    ]
    player_to_spec = [empty(*roster), layout]

    return {
        "gameInitOptions": gio,
        "visualSettings": visual,
        "turnPlayerToSpectatorActions": player_to_spec,
        "turnSpectatorToPlayerActions": spec_to_player,
        "beforeLoopActions": before,
        "gameLoop": loop,
        "playersWinCondition": {
            "gameOverCondition": NOT("playAgain"),
            "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore"))),
        },
        "winnersInfo": {"userIds": {"selector": "getPlayersWithMaxScore", "params": []}},
        "postGameActions": [post_game_notification(post_ref), {"key": "endClip"}],
    }


def build_describe(assets):
    return {
        "name": "Stitch Up",
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",  # cards: the end-of-round gallery
        "banner": assets["banner"]["url"],
        "description": {
            "summary": "Three artists, one creature: draw the head, pass on a sliver, and see what the others stitched onto it. Then vote for the best beast.",
            "description_title": "Stitch Up Overview",
            "# Players": "3-12",
            "players": "3-12",
            "Duration": "8 mins/round",
        },
        "rules": [
            {"name": "Basic Rules", "icon": "icon.png", "content": [
                {"title": "One creature per player",
                 "text": "Every round starts one creature per player, from a prompt like 'a rockstar octopus'. Each creature is drawn in three parts by three different artists: the HEAD, then the TORSO, then the LEGS. Nobody sees the other parts until the end."},
                {"title": "The stitch line",
                 "text": "Your canvas has a dashed line near the bottom. Run your lines down through it: only that thin strip is passed on. The next artist sees just the ends of your lines at the top of their canvas and carries on from there."},
                {"title": "Three drawings each",
                 "text": "You draw a head for one creature, a torso for another and legs for a third, about 90 seconds each. Hit Submit when you are done. The prompt is shown to all three artists of a creature."},
                {"title": "Reveal and vote",
                 "text": "When the legs are in, every creature is stitched together and shown one by one. Then everyone votes for their favourite. Votes for a creature you helped draw do not count, unless there are 4 or fewer players."},
                {"title": "Scoring",
                 "text": "The three artists behind the winning creature score 2 points each (ties: every tied creature scores). After the vote every creature goes up on the board together, with the winners highlighted. After every round the host chooses to play on, reset the scores, or end the game."},
            ]},
            {"name": "Win Conditions", "icon": "icon.png", "content": [
                {"title": "Most points",
                 "text": "When the host ends the game, the player with the most points wins. Ties share the win. Honestly, the reveal is the prize."},
            ]},
        ],
        "tags": ["drawing game", "creativity"],
    }


def main():
    global GEO
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/stitch_up/gen_stitch_up_images.py first (needs %s)" % ASSETS_JSON)
    assets = json.load(open(ASSETS_JSON))
    GEO = assets["_geometry"]
    bank = load_bank(CONTENT)
    print("bank: %d prompts" % len(bank))
    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {"sound_first": True})
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import americanize as review_americanize
    json.dump(review_americanize(build_describe(assets)), open(OUT_DESCRIBE, "w"), indent=1, ensure_ascii=False)
    open(OUT_DESCRIBE, "a").write("\n")
    print("wrote", os.path.relpath(OUT_DESCRIBE, ROOT))


if __name__ == "__main__":
    main()
