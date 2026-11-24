#!/usr/bin/env python3
"""Generate game_jsons/going_once.json (+ going_once_describe.json) — Going Once,
a retheme of Jackbox's Bidiots.

Round:
  1. Paint    — everyone draws TWO artworks (createDrawing x2, smart parallel,
                60 s each, capture on, private; the title comes from the prompt
                bank, drawn without replacement, and only the artist sees it).
  2. Lots     — every artwork becomes a lot: a Cloudinary composite of our gilt
                frame with the capture on the canvas. The auction order is a
                shuffle of all 2N lots and every lot gets a secret value — a
                shuffled slice of valueBank (100..900 in steps of 50), so values
                are UNIQUE within a round and rank tips are unambiguous.
  3. Auction  — one lot at a time. Before the lot, one random non-artist gets a
                TRUE tip and another a FALSE tip (artist / value / rank
                templates from the bank filled with real or wrong data); nobody
                is told which kind they got. Everyone but the artist bids in a
                sealed createInput type:number (20 s, defaultValue -1 = no bid;
                bids are clamped to the bidder's coins) — one createInput per
                player in a smart-parallel block so the tip sits in the bid
                prompt next to the lot image. Highest bid wins and pays; the
                artist receives the price; ties go to a shuffled order. Then the
                true value is revealed with the buyer's net.
  4. Results  — net worth = coins + value of art owned; the highest net worth
                wins the round (+1, the main score). Coins are the secondScore.

  python3 scripts/going_once/gen_going_once.py          # writes both JSONs

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Structure follows
scripts/merch/gen_merch.py (captures, smart-parallel per-player prompts).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "going_once.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "going_once.json")
OUT_DESCRIBE = os.path.join(ROOT, "game_jsons", "going_once_describe.json")
ASSETS_JSON = os.path.join(HERE, "going_once_assets.json")

DRAW_SECONDS = 60          # per artwork
BID_SECONDS = 20           # sealed bid (the tip is in the prompt)
ARTIST_NOTE_SECONDS = 6    # "your lot is up" card for the artist while others bid
REVEAL_SECONDS = 6         # per lot result
SUBMIT_NOTE_SECONDS = 4    # "artwork saved" confirmation
RESULTS_SECONDS = 6
ARTWORKS = 2
START_COINS = 1000
VALUE_BANK = list(range(100, 901, 50))      # 17 unique values; 2 x 8 players = 16 lots max
FALSE_DELTAS = [50, 100, 150, 200, 250, 300]
MIN_VALUE, MAX_VALUE = 50, 1000             # clamp for false value tips
MIN_PLAYERS, MAX_PLAYERS = 3, 8

CLOUD_PREFIX = "https://res.cloudinary.com/liars-club/image/upload/"
# substring offsets into a capture URL (Stitch Up / Merch):
#   https://res.cloudinary.com/liars-club/image/upload/v1789869591/drawings/<id>.png
PID_SKIP = len("v1789869591/") + len("drawings/")     # 21
EXT_LEN = len(".png")

# ---------------------------------------------------------------- palette
BG = "#FBF3E4"        # cream
TEXT = "#3B1F2B"      # plum
BORDER = "#C9A227"    # gold
DONE_HIGHLIGHT = "#2ECC71"
BID_HIGHLIGHT = "#C9A227"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
DRAW_COLORS = ["black", "red", "orange", "gold", "green", "aqua", "blue", "purple", "pink", "brown", "grey"]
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


def atx(list_var, index_sel):
    """selectElement(list, computed index)."""
    return S("selectElement", C("list", list_var), X("index", index_sel))


def one(var):
    return S("createList", C("arg1", var))


def obj_get(obj, value_param, default_param):
    return S("getCachedObjectValue", P("objectName", obj), value_param, default_param)


def obj_set(obj, field_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), field_param, value_param)


def name_of(id_param):
    return S("getPlayerNameById", id_param)


def fmt(key, *args):
    return S("formatString", C("format", key), *[
        (a if isinstance(a, dict) and "name" in a else X("arg%d" % (i + 1), a))
        for i, a in enumerate(args)])


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def lt(a, b):
    return S("lessThan", a, b)


def AND(*args):
    return S("logicalAND", *[{"name": "arg%d" % (i + 1), "type": a["type"], "value": a["value"]}
                              for i, a in enumerate(args)])


def NOT(var):
    return S("logicalNOT", C("arg", var))


def NOTX(sel):
    return S("logicalNOT", X("arg", sel))


def ifelse(cond, then, else_):
    return S("ifElse", cond, then, else_)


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


def action(key, preset=None, cached_=None, computed=None, skip=None, svc_=None, post=None):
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


def connected_duration(player_var, seconds):
    return ifelse(X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", player_var))),
                  P("thenValue", seconds), P("elseValue", 1))


def sound(alias):
    return {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard." + alias]}


# ---------------------------------------------------------------- content bank
def clean(text, what):
    text = text.strip()
    for ch in '"':
        if ch in text:
            raise SystemExit("%s %r contains %r (breaks formatString/JSON)" % (what, text, ch))
    return text


def load_bank(path):
    doc = json.load(open(path))
    prompts, seen = [], set()
    for it in doc["prompts"]:
        p = clean(it["prompt"] if isinstance(it, dict) else it, "prompt")
        if "(" in p or ")" in p:
            raise SystemExit("prompt %r contains parentheses (formatString placeholder syntax)" % p)
        if p.lower() in seen:
            print("  dup prompt skipped:", p)
            continue
        seen.add(p.lower())
        prompts.append(p)

    artist, artist_neg, value, value_up, value_down, rank = [], [], [], [], [], []
    for t in doc["tips"]:
        tpl, kind = clean(t["template"], "tip"), t["kind"]
        if kind == "artist":
            if "($artist)" not in tpl:
                raise SystemExit("artist tip without ($artist): %r" % tpl)
            tpl1 = tpl.replace("($artist)", "($1)")
            artist.append(tpl1)
            if " NOT " in tpl:
                artist_neg.append(tpl1)
        elif kind == "value":
            if "($value)" not in tpl:
                raise SystemExit("value tip without ($value): %r" % tpl)
            tpl1 = tpl.replace("($value)", "($1)")
            value.append(tpl1)
            low = tpl.lower()
            # a FALSE version of these must quote a value HIGHER than the truth
            if "at least" in low or "do not pay more than" in low or "under" in low:
                value_up.append(tpl1)
            # ... and of these, LOWER than the truth
            elif "no more than" in low:
                value_down.append(tpl1)
        elif kind == "rank":
            if "(" in tpl:
                raise SystemExit("rank tip with a placeholder: %r" % tpl)
            rank.append(tpl)
        else:
            raise SystemExit("unknown tip kind %r" % kind)
    return {"prompts": prompts, "artist": artist, "artist_neg": artist_neg, "value": value,
            "value_up": value_up, "value_down": value_down, "rank": rank}


def rank_evaluator(template):
    """Map a rank template to (truth selector, needsPrev) from its wording.
    The selectors read the lot stats cached by 'Prepare lot'."""
    low = template.lower()
    # the stats (isTop, isSecond, isBottom, beatsPrev, losesToPrev, beatsRest,
    # inTopHalf) are cached booleans computed once per lot in 'Prepare lot'
    # returns (stat var, negated, needsPrev)
    if "second most valuable" in low or "exactly one lot" in low:
        return "isSecond", False, False
    if "most valuable" in low:
        return "isTop", False, False
    if "least valuable" in low:
        return "isBottom", False, False
    if "more than the one before" in low:
        return "beatsPrev", False, True
    if "less than the one before" in low:
        return "losesToPrev", False, True
    if "nothing left" in low or "everything after" in low:
        return "beatsRest", False, False
    if "top half" in low:
        return "inTopHalf", False, False
    if "bottom half" in low:
        return "inTopHalf", True, False
    raise SystemExit("no evaluator for rank tip %r" % template)


def rank_stat_entries():
    return [
        ("isTop", eq(C("arg1", "lotRank"), P("arg2", 1))),
        ("isSecond", eq(C("arg1", "lotRank"), P("arg2", 2))),
        ("isBottom", eq(C("arg1", "lotRank"), C("arg2", "numLots"))),
        ("beatsPrev", gt(C("arg1", "lotValue"), C("arg2", "prevValue"))),
        ("losesToPrev", lt(C("arg1", "lotValue"), C("arg2", "prevValue"))),
        ("beatsRest", gt(C("arg1", "lotValue"), C("arg2", "restMax"))),
        ("inTopHalf", S("lessThanOrEqual", C("arg1", "lotRank"), C("arg2", "halfLots"))),
    ]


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
def build_strings(bank, assets):
    like = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
    dislike = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    g = assets["_geometry"]
    frame_path = assets["frame"]["public_id"] + ".png"
    fmt_lot = (CLOUD_PREFIX + "l_drawings:($1)/c_fit,w_%d,h_%d/fl_layer_apply,g_center/"
               % (g["canvas_w"], g["canvas_h"]) + frame_path)

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Going Once!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Going Once!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Going Once",
        "tut1Text": "An art auction where the art is <b>terrible</b> and the information is <b>worse</b>. Everyone paints two pictures, then every picture goes under the hammer. Buy low, sell high, and do not trust anyone.",
        "tut2Header": "Paint",
        "tut2Text": "You get two titles, about <b>60 seconds</b> each. Only you see your titles - the buyers only see the painting. Draw whatever the title says, as well or as badly as you like.",
        "tut3Header": "The auction",
        "tut3Text": "Everyone starts with <b>1000 coins</b>. Lots come up one at a time. Everyone except the artist places a <b>sealed bid</b> (type a number; 0 to pass). The highest bid wins and pays - and the coins go <b>to the artist</b>.",
        "tut4Header": "Tips",
        "tut4Text": "Every lot has a <b>secret value</b> between 100 and 900 coins. Before each lot, two players get a private tip - who painted it, what it is worth, or how it ranks. <b>One tip is true and one is a lie</b>, and you are never told which one you got.",
        "tut5Header": "Winning",
        "tut5Text": "After every sale the true value is revealed. At the end of the round your <b>net worth</b> is your coins plus the value of everything you bought. Highest net worth wins the round and scores <b>+1</b>. Your coins show as the small score on your camera.",
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "roundStartText": "Two paintings each, then the auction. Everyone starts with <b>1000 coins</b>.",
        "fmtRoundClip": "Going Once round ($1)",
        "fmtDrawQuestion": "ARTWORK ($1) of 2 - paint: ($2). Only you can see this title.",
        "artworkSavedHeader": "Artwork saved!",
        "artworkSavedText": "It goes under the hammer shortly. Hang tight while the others finish.",
        "auctionHeader": "The auction begins",
        "fmtAuctionText": "<b>($1) lots</b>, one at a time. Before each lot two players get a private tip - one true, one false. Sealed bids: type a number, 0 to pass. Highest bid wins and pays the artist.",
        "bidTitle": "Place your bid",
        "fmtBidQuestion": "Lot ($1) of ($2): ($3). You have ($4) coins. TIP: ($5) - Your bid? Type 0 to pass.",
        "noTipText": "No inside information on this one, trust your eye.",
        "yourLotHeader": "Your lot is on the block",
        "fmtYourLotText": "Lot ($1): <b>($2)</b>. You cannot bid on your own work - whatever it sells for is yours.",
        "fmtSoldHeader": "SOLD to ($1) for ($2) coins",
        "unsoldHeader": "No bids - lot withdrawn",
        "fmtRevealText": "<b>($1)</b> - by <b>($2)</b>. True value: <b>($3) coins</b>. ($4)",
        "fmtNetLine": "($1) paid ($2) for it: <b>($3)</b>.",
        "unsoldLine": "Nobody wanted it. The artist keeps a masterpiece nobody understood.",
        "fmtPlus": "+($1)",
        "fmtMinus": "-($1)",
        "fmtResultLine": "<b>($1)</b>: ($2) coins + art worth ($3) = <b>($4)</b><br/>",
        "fmtRoundWinHeader": "($1) wins the round!",
        "resultsIntro": "Net worth = coins + the true value of the art you own.<br/>",
        "secondScoreFormat": "($1) coins",
        "netWorthFormat": "worth ($1)",
        "netWorthNote": "Net worth = coins + the true value of the art you own - it's the small number on each camera.",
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
        # whiteboard + Cloudinary plumbing (not player-facing, hoisted so geometry is tweakable)
        "drawColors": DRAW_COLORS,
        "fmtLotUrl": fmt_lot,
        "blankCaptureUrl": assets["blank"]["secure_url"],
        # auction economics (data, hoisted so a variant can retune it)
        "valueBank": VALUE_BANK,
        "kindChoices": [0, 1, 2],
        "dirChoices": [1, -1],
        "deltaChoices": FALSE_DELTAS,
        # content
        "goingOnceBank": bank["prompts"],
        "artistTips": bank["artist"],
        "artistTipsNeg": bank["artist_neg"],
        "valueTips": bank["value"],
        "valueTipsUp": bank["value_up"],
        "valueTipsDown": bank["value_down"],
        "rankTips": bank["rank"],
    }


# ---------------------------------------------------------------- helpers for URLs
def url_offset(url_var):
    """51 for https://res.cloudinary.com/liars-club/image/upload/, 50 for http://."""
    return ifelse(X("condition", eq(X("arg1", S("substring", C("text", url_var), P("start", 0), P("end", 5))),
                                    P("arg2", "https"))),
                  P("thenValue", len(CLOUD_PREFIX)),
                  P("elseValue", len(CLOUD_PREFIX) - 1))


def url_pid(url_var, off_var):
    """<id> — the public id inside the drawings/ folder (no extension)."""
    return S("substring", C("text", url_var),
             X("start", S("add", C("arg1", off_var), P("arg2", PID_SKIP))),
             X("end", S("subtract", X("arg1", S("stringLength", C("text", url_var))), P("arg2", EXT_LEN))))


def draw_url(k, player_param):
    return obj_get("draw%dUrls" % k, player_param, C("defaultValue", "blankCaptureUrl"))


# ---------------------------------------------------------------- game loop pieces
PER_LOT_LISTS = ["bidQuestions", "bidActors", "bidDurations", "bidIsArtist"]
ROUND_LISTS = ["drawQuestions", "drawDurations", "drawActors", "lotPrompts", "lotArtists",
               "lotIds", "lotUrls", "lotOrder", "orderedValues", "roundWinners"] + PER_LOT_LISTS
ROUND_DICTS = ["draw0Urls", "draw1Urls", "coins", "artValue", "netWorth", "bids"]


def artwork_groups(k):
    """Prepare (sequential repeat) -> Draw (smart parallel) -> Finish, for artwork k.
    Prepare also records the lot's title and artist (lot id = k * N + player index)."""
    prepare = group("Prepare artwork %d" % (k + 1), [empty(
        ("prepPlayer", at("players", "repeatIndex")),
        ("prepPrompt", S("randomElement", C("list", "promptPool"))),
        ("promptPool", S("listsSubtract", C("list1", "promptPool"), X("list2", one("prepPrompt")))),
        ("lotPrompts", S("append", C("list", "lotPrompts"), C("element", "prepPrompt"))),
        ("lotArtists", S("append", C("list", "lotArtists"), C("element", "prepPlayer"))),
        ("drawQuestions", S("append", C("list", "drawQuestions"),
                            X("element", fmt("fmtDrawQuestion", P("arg1", k + 1), C("arg2", "prepPrompt"))))),
        ("drawDurations", S("append", C("list", "drawDurations"),
                            X("element", connected_duration("prepPlayer", DRAW_SECONDS)))),
        ("drawActors", S("append", C("list", "drawActors"), X("element", one("prepPlayer")))),
    )], repeat={"qnt": cached("numPlayers")})

    # spaIndex-aligned lists are precomputed above so the parallel branches share
    # no scratch variable (feedback_parallel_precompute_pattern)
    me = at("drawActors", "spaIndex")
    draw = action(
        "createDrawing",
        preset={
            "terminationCondition": "get_all",
            "capture": True,
            "vertical": False,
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
            "duration": at("drawDurations", "spaIndex"),
        },
        svc_=svc(
            ("draw%dUrls" % k, obj_set("draw%dUrls" % k,
                                       X("fieldName", at("players", "spaIndex")),
                                       X("value", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                                    P("value", "url"), C("defaultValue", "blankCaptureUrl"))))),
        ),
    )
    done_highlight = action("highlightPlayers", preset={"color": DONE_HIGHLIGHT},
                            computed={"listOfPlayers": me})
    confirm = notif(
        preset={"duration": SUBMIT_NOTE_SECONDS},
        cached_={"header": "artworkSavedHeader", "text": "artworkSavedText"},
        computed={
            "to": me,
            "image": obj_get("draw%dUrls" % k, X("value", at("players", "spaIndex")),
                             C("defaultValue", "blankCaptureUrl")),
        })
    draw_group = group("Paint artwork %d" % (k + 1), [draw, done_highlight, confirm],
                       parallel={"type": "smart", "qnt": cached("numPlayers")})

    finish = group("Finish artwork %d" % (k + 1), [
        {"key": "removeAllHighlights"},
        empty(("drawQuestions", []), ("drawDurations", []), ("drawActors", [])),
    ])
    return [prepare, draw_group, finish]


def build_lots_group():
    """One framed-composite URL per lot; lot i is artwork (i div N) of player (i mod N)."""
    e = empty(
        ("blArtist", at("lotArtists", "repeatIndex")),
        ("blSecond", S("greaterThanOrEqual", C("arg1", "repeatIndex"), C("arg2", "numPlayers"))),
        ("blRaw", ifelse(C("condition", "blSecond"),
                         X("thenValue", draw_url(1, C("value", "blArtist"))),
                         X("elseValue", draw_url(0, C("value", "blArtist"))))),
        ("blOff", url_offset("blRaw")),
        ("blPid", url_pid("blRaw", "blOff")),
        ("lotIds", S("append", C("list", "lotIds"), C("element", "repeatIndex"))),
        ("lotUrls", S("append", C("list", "lotUrls"), X("element", fmt("fmtLotUrl", C("arg1", "blPid"))))),
    )
    return group("Build lots", [e], repeat={"qnt": cached("numLots")})


def auction_setup_group():
    return group("Auction setup", [
        empty(
            ("lotOrder", S("shuffleList", C("list", "lotIds"))),
            ("orderedValues", S("sublist", X("list", S("shuffleList", C("list", "valueBank"))),
                                P("start", 0), C("end", "numLots"))),
            ("halfLots", cached("numPlayers")),
            ("valueBankLen", length("valueBank")),
        ),
        notif(preset={"duration": 7},
              cached_={"to": "players", "header": "auctionHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtAuctionText", C("arg1", "numLots"))}),
    ])


def rank_pool_entries(rank_templates):
    """rankTrue / rankFalse: the rank templates that are true (resp. applicable and
    false) for the current lot. Chained ifElse appends, one pair per template."""
    entries = [("rankTrue", []), ("rankFalse", [])]

    def cond(stat, negated, needs_prev):
        """the ifElse 'condition' param for stat (or its negation), gated on hasPrev."""
        if needs_prev:
            return X("condition", AND(C("arg1", "hasPrev"), (X("arg2", NOT(stat)) if negated else C("arg2", stat))))
        return X("condition", NOT(stat)) if negated else C("condition", stat)

    for i, tpl in enumerate(rank_templates):
        stat, negated, needs_prev = rank_evaluator(tpl)
        entries.append(("rankTrue", ifelse(cond(stat, negated, needs_prev),
                                           X("thenValue", S("append", C("list", "rankTrue"), C("element", "rankTips.%d" % i))),
                                           C("elseValue", "rankTrue"))))
        entries.append(("rankFalse", ifelse(cond(stat, not negated, needs_prev),
                                            X("thenValue", S("append", C("list", "rankFalse"), C("element", "rankTips.%d" % i))),
                                            C("elseValue", "rankFalse"))))
    return entries


def tip_entries(prefix, is_true, recipient_var):
    """Build <prefix>Text: a true (is_true) or false tip for the current lot,
    addressed to recipient_var (never named in an artist tip about themselves)."""
    kind = prefix + "Kind"
    art_tpl, art_neg, pool, art_name, art_text = (prefix + s for s in ("ArtTpl", "ArtNeg", "Pool", "ArtName", "ArtText"))
    val_tpl, val_text, rank_text = prefix + "ValTpl", prefix + "ValText", prefix + "RankText"
    other_name = name_of(X("id", S("randomElement", C("list", pool))))
    entries = [
        (kind, S("randomElement", C("list", "kindChoices"))),
        (art_tpl, S("randomElement", C("list", "artistTips"))),
        (art_neg, S("contains", C("list", "negArtistTips"), C("element", art_tpl))),
        (pool, S("listsSubtract", C("list1", "nonArtists"), X("list2", one(recipient_var)))),
    ]
    if is_true:
        # positive template -> the real artist; "NOT by" template -> someone else
        entries.append((art_name, ifelse(C("condition", art_neg), X("thenValue", other_name), C("elseValue", "lotArtistName"))))
    else:
        entries.append((art_name, ifelse(C("condition", art_neg), C("thenValue", "lotArtistName"), X("elseValue", other_name))))
    entries.append((art_text, S("formatString", C("format", art_tpl), C("arg1", art_name))))
    entries.append((val_tpl, S("randomElement", C("list", "valueTips"))))
    if is_true:
        entries.append((val_text, S("formatString", C("format", val_tpl), C("arg1", "lotValue"))))
        entries.append((rank_text, S("randomElement", C("list", "rankTrue"))))
    else:
        d, delta, fv = prefix + "Dir", prefix + "Delta", prefix + "Value"
        entries += [
            (d, ifelse(X("condition", S("contains", C("list", "upValueTips"), C("element", val_tpl))),
                       P("thenValue", 1),
                       X("elseValue", ifelse(X("condition", S("contains", C("list", "downValueTips"), C("element", val_tpl))),
                                             P("thenValue", -1),
                                             X("elseValue", S("randomElement", C("list", "dirChoices"))))))),
            (delta, S("randomElement", C("list", "deltaChoices"))),
            (fv, ifelse(X("condition", eq(C("arg1", d), P("arg2", 1))),
                        X("thenValue", S("minValue", X("list", S("createList",
                                                                 X("arg1", S("add", C("arg1", "lotValue"), C("arg2", delta))),
                                                                 P("arg2", MAX_VALUE))))),
                        X("elseValue", S("maxValue", X("list", S("createList",
                                                                 X("arg1", S("subtract", C("arg1", "lotValue"), C("arg2", delta))),
                                                                 P("arg2", MIN_VALUE))))))),
            (val_text, S("formatString", C("format", val_tpl), C("arg1", fv))),
            (rank_text, S("randomElement", C("list", "rankFalse"))),
        ]
    entries.append((prefix + "Text", ifelse(X("condition", eq(C("arg1", kind), P("arg2", 0))),
                                            C("thenValue", art_text),
                                            X("elseValue", ifelse(X("condition", eq(C("arg1", kind), P("arg2", 1))),
                                                                  C("thenValue", val_text),
                                                                  C("elseValue", rank_text))))))
    return entries


def prepare_lot_group(rank_templates):
    e = empty(
        ("pos", cached("loopIndex")),
        ("lotNo", S("inc", C("arg", "pos"))),
        ("lotId", at("lotOrder", "pos")),
        ("lotArtist", at("lotArtists", "lotId")),
        ("lotArtistName", name_of(C("id", "lotArtist"))),
        ("lotArtistList", one("lotArtist")),
        ("lotPrompt", at("lotPrompts", "lotId")),
        ("lotUrl", at("lotUrls", "lotId")),
        ("lotValue", at("orderedValues", "pos")),
        ("nonArtists", S("listsSubtract", C("list1", "players"), C("list2", "lotArtistList"))),
        ("lotBidders", S("shuffleList", C("list", "nonArtists"))),
        ("tipTrueTo", cached("lotBidders.0")),
        ("tipFalseTo", cached("lotBidders.1")),
        ("bids", {}),
        ("highBid", 0),
        ("winner", cached("lotArtist")),
        *[(v, []) for v in PER_LOT_LISTS],
        # rank statistics (values are unique within the round)
        ("vIdx", S("indexOf", C("list", "valueBank"), C("element", "lotValue"))),
        ("above", S("sublist", C("list", "valueBank"), X("start", S("inc", C("arg", "vIdx"))), C("end", "valueBankLen"))),
        ("lotRank", S("inc", X("arg", S("listLength", X("list", S("intersect", C("list1", "orderedValues"), C("list2", "above"))))))),
        ("hasPrev", gt(C("arg1", "pos"), P("arg2", 0))),
        ("prevIdx", S("maxValue", X("list", S("createList", X("arg1", S("dec", C("arg", "pos"))), P("arg2", 0))))),
        ("prevValue", at("orderedValues", "prevIdx")),
        ("restMax", S("maxValue", X("list", S("append", X("list", S("sublist", C("list", "orderedValues"),
                                                                      C("start", "lotNo"), C("end", "numLots"))),
                                             P("element", 0))))),
        *rank_stat_entries(),
        *rank_pool_entries(rank_templates),
        *tip_entries("tipTrue", True, "tipTrueTo"),
        *tip_entries("tipFalse", False, "tipFalseTo"),
    )
    return group("Prepare lot", [e])


def prepare_bids_group():
    e = empty(
        ("bp", at("players", "repeatIndex")),
        ("bpIsArtist", eq(C("arg1", "bp"), C("arg2", "lotArtist"))),
        ("bpCoins", obj_get("coins", C("value", "bp"), C("defaultValue", "startCoins"))),
        ("bpTip", ifelse(X("condition", eq(C("arg1", "bp"), C("arg2", "tipTrueTo"))),
                         C("thenValue", "tipTrueText"),
                         X("elseValue", ifelse(X("condition", eq(C("arg1", "bp"), C("arg2", "tipFalseTo"))),
                                               C("thenValue", "tipFalseText"),
                                               C("elseValue", "noTipText"))))),
        ("bidQuestions", S("append", C("list", "bidQuestions"),
                           X("element", fmt("fmtBidQuestion", C("arg1", "lotNo"), C("arg2", "numLots"),
                                            C("arg3", "lotPrompt"), C("arg4", "bpCoins"), C("arg5", "bpTip"))))),
        ("bidActors", S("append", C("list", "bidActors"), X("element", one("bp")))),
        ("bidDurations", S("append", C("list", "bidDurations"), X("element", connected_duration("bp", BID_SECONDS)))),
        ("bidIsArtist", S("append", C("list", "bidIsArtist"), C("element", "bpIsArtist"))),
    )
    return group("Prepare bids", [e], repeat={"qnt": cached("numPlayers")})


def bids_group():
    me = at("bidActors", "spaIndex")
    me_id = at("players", "spaIndex")
    is_artist = at("bidIsArtist", "spaIndex")
    bid = action(
        "createInput",
        preset={"type": "number", "terminationCondition": "get_all_values", "scope": "player",
                "defaultValue": -1, "private": True, "vertical": True,
                "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
        cached_={"title": "bidTitle", "image": "lotUrl"},
        computed={
            "actors": me,
            "playList.0": me,
            "question": at("bidQuestions", "spaIndex"),
            "duration": at("bidDurations", "spaIndex"),
        },
        skip=[is_artist],
        svc_=svc(("bids", obj_set("bids", X("fieldName", me_id),
                                  X("value", S("selectElement",
                                               X("list", S("append", X("list", S("getObjectValues", C("obj", "lastActionResult"))),
                                                           P("element", -1))),
                                               P("index", 0)))))),
    )
    artist_note = notif(
        preset={"duration": ARTIST_NOTE_SECONDS},
        cached_={"header": "yourLotHeader", "image": "lotUrl"},
        computed={"to": me, "text": fmt("fmtYourLotText", C("arg1", "lotNo"), C("arg2", "lotPrompt"))},
        skip=[NOTX(is_artist)],
    )
    return group("Sealed bids", [bid, artist_note], parallel={"type": "smart", "qnt": cached("numPlayers")})


def tally_bids_group():
    """Effective bid = floor(clamp(raw, 0, coins)); first strictly-higher bid in the
    shuffled bidder order wins (ties -> random)."""
    e = empty(
        ("tb", at("lotBidders", "repeatIndex")),
        ("tbRaw", obj_get("bids", C("value", "tb"), P("defaultValue", -1))),
        ("tbCoins", obj_get("coins", C("value", "tb"), C("defaultValue", "startCoins"))),
        ("tbEff", S("floor", X("arg", S("minValue", X("list", S("createList",
                                                                X("arg1", S("maxValue", X("list", S("createList", C("arg1", "tbRaw"), P("arg2", 0))))),
                                                                C("arg2", "tbCoins"))))))),
        ("tbNewHigh", gt(C("arg1", "tbEff"), C("arg2", "highBid"))),
        ("winner", ifelse(C("condition", "tbNewHigh"), C("thenValue", "tb"), C("elseValue", "winner"))),
        ("highBid", ifelse(C("condition", "tbNewHigh"), C("thenValue", "tbEff"), C("elseValue", "highBid"))),
    )
    return group("Tally bids", [e], repeat={"qnt": length("lotBidders")})


def resolve_lot_group():
    not_sold = NOT("sold")
    compute = empty(
        ("sold", gt(C("arg1", "highBid"), P("arg2", 0))),
        ("winnerName", name_of(C("id", "winner"))),
        ("winnerList", one("winner")),
        ("winCoins", S("subtract", X("arg1", obj_get("coins", C("value", "winner"), C("defaultValue", "startCoins"))),
                       C("arg2", "highBid"))),
        ("artCoins", S("add", X("arg1", obj_get("coins", C("value", "lotArtist"), C("defaultValue", "startCoins"))),
                       C("arg2", "highBid"))),
        ("net", S("subtract", C("arg1", "lotValue"), C("arg2", "highBid"))),
        ("netText", ifelse(X("condition", lt(C("arg1", "net"), P("arg2", 0))),
                           X("thenValue", fmt("fmtMinus", X("arg1", S("abs", C("arg", "net"))))),
                           X("elseValue", fmt("fmtPlus", C("arg1", "net"))))),
    )
    settle = empty(
        ("coins", obj_set("coins", C("fieldName", "winner"), C("value", "winCoins"))),
        ("coins", obj_set("coins", C("fieldName", "lotArtist"), C("value", "artCoins"))),
        ("artValue", obj_set("artValue", C("fieldName", "winner"),
                             X("value", S("add", X("arg1", obj_get("artValue", C("value", "winner"), P("defaultValue", 0))),
                                          C("arg2", "lotValue"))))),
        skip=[not_sold],
    )
    pay = update_score([
        score_entry(C("arg1", "winnerList"), "score", C("arg2", "winCoins"), second=True),
        score_entry(C("arg1", "lotArtistList"), "score", C("arg2", "artCoins"), second=True),
    ], skip=[not_sold])
    reveal = notif(
        preset={"duration": REVEAL_SECONDS, "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "image": "lotUrl"},
        computed={
            "header": ifelse(C("condition", "sold"),
                             X("thenValue", fmt("fmtSoldHeader", C("arg1", "winnerName"), C("arg2", "highBid"))),
                             C("elseValue", "unsoldHeader")),
            "text": fmt("fmtRevealText", C("arg1", "lotPrompt"), C("arg2", "lotArtistName"), C("arg3", "lotValue"),
                        X("arg4", ifelse(C("condition", "sold"),
                                         X("thenValue", fmt("fmtNetLine", C("arg1", "winnerName"), C("arg2", "highBid"), C("arg3", "netText"))),
                                         C("elseValue", "unsoldLine")))),
            "sounds.list": ifelse(C("condition", "sold"), P("thenValue", ["soundboard.sold"]), P("elseValue", ["soundboard.unsold"])),
        })
    cheer = action("animateBox", preset={"animation": "winner"}, cached_={"userIds": "winnerList"},
                   skip=[not_sold, S("lessThanOrEqual", C("arg1", "net"), P("arg2", 0))])
    return group("Resolve lot", [compute, settle, pay, reveal, cheer])


def loop_check_group():
    return group("Next lot?", [empty(("isActionLoop", lt(C("arg1", "lotNo"), C("arg2", "numLots"))))])


def results_groups():
    tally = group("Net worth", [empty(
        ("rp", at("players", "repeatIndex")),
        ("rpName", name_of(C("id", "rp"))),
        ("rpCoins", obj_get("coins", C("value", "rp"), C("defaultValue", "startCoins"))),
        ("rpArt", obj_get("artValue", C("value", "rp"), P("defaultValue", 0))),
        ("rpNet", S("add", C("arg1", "rpCoins"), C("arg2", "rpArt"))),
        ("netWorth", obj_set("netWorth", C("fieldName", "rp"), C("value", "rpNet"))),
        ("resultsText", S("formatString", P("format", "($1)($2)"), C("arg1", "resultsText"),
                          X("arg2", fmt("fmtResultLine", C("arg1", "rpName"), C("arg2", "rpCoins"),
                                        C("arg3", "rpArt"), C("arg4", "rpNet"))))),
    ),
        update_score([score_entry(X("arg1", S("createList", C("arg1", "rp"))), "score", C("arg2", "rpNet"), second=True)]),
    ], repeat={"qnt": cached("numPlayers")})
    best = group("Best net worth", [empty(
        ("maxNet", S("maxValue", X("list", S("getObjectValues", C("obj", "netWorth"))))),
        ("roundWinners", []),
    )])
    pick = group("Round winners", [empty(
        ("rw", at("players", "repeatIndex")),
        ("rwNet", obj_get("netWorth", C("value", "rw"), P("defaultValue", 0))),
        ("roundWinners", ifelse(X("condition", eq(C("arg1", "rwNet"), C("arg2", "maxNet"))),
                                X("thenValue", S("append", C("list", "roundWinners"), C("element", "rw"))),
                                C("elseValue", "roundWinners"))),
    )], repeat={"qnt": cached("numPlayers")})
    # visual results (Ankit, 2026-09-27): cameras show "worth N" (set in Net worth), winners animated,
    # a one-line verdict instead of the per-player list
    announce = group("Round results", [
        action("showScore", preset={"secondScore": True, "order": "highest"},
               cached_={"from": "players", "to": "players", "format": "netWorthFormat"}),
        update_score([score_entry(C("arg1", "roundWinners"), "delta", P("arg2", 1))]),
        action("animateBox", preset={"animation": "winner", **sound("clap")},
               cached_={"userIds": "roundWinners", "playList.0": "players"}),
        notif(preset={"duration": RESULTS_SECONDS},
              cached_={"to": "players", "image": "bannerImg", "text": "netWorthNote"},
              computed={
                  "header": fmt("fmtRoundWinHeader",
                                X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "roundWinners")))))),
              }),
    ])
    return [tally, best, pick, announce]


# ---------------------------------------------------------------- assembly
def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": MIN_PLAYERS,
        "maxPlayers": MAX_PLAYERS,
        "preferredPlayersQnt": [4, 5, 6],
        "timePerRound": 8,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone paints, everyone bids.",
                    "color": "#C9A227", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Collector",
                          "description": "Paint two pictures, then bid on everyone else's.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "soundboard": {"default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "sold": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "unsold": "https://res.cloudinary.com/liars-club/video/upload/audio/bubbles.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        }},
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/going_once/winner.json"},
        "images": {
            "banner": {"url": assets["banner"]["url"]},
            "wallpaper": {"url": assets["wallpaper"]["url"]},
            "winner": {"url": WINNER_GIF},
        },
        "strings": {"Default": build_strings(bank, assets)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = ifelse(
        X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
        X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
        X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    layout = action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})
    show_score = action("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
    show_second = action("showScore", preset={"secondScore": True, "order": "highest"},
                         cached_={"from": "players", "to": "players", "format": "secondScoreFormat"})

    before = [
        action("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("numLots", S("multiply", C("arg1", "numPlayers"), P("arg2", ARTWORKS))),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("roundNumber", 0),
            ("startCoins", START_COINS),
            ("promptPool", cached("goingOnceBank")),
            # working copies of the tip sub-banks (contains() wants a cache-initialised list)
            ("negArtistTips", cached("artistTipsNeg")),
            ("upValueTips", cached("valueTipsUp")),
            ("downValueTips", cached("valueTipsDown")),
            ("resultsText", ""),
            *[(v, {}) for v in ROUND_DICTS],
            *[(v, []) for v in ROUND_LISTS],
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        show_score,
        show_second,
    ]

    tutorial = group("Tutorial", [
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT("tutorial")])

    first_layout = group("Vertical layout", [layout],
                         skipCondition=[gt(C("arg1", "gameLoopIndex"), P("arg2", 0))])

    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("reset", False),
            ("numLots", S("multiply", C("arg1", "numPlayers"), P("arg2", ARTWORKS))),
            # the bank is drawn without replacement; refill only when a round could not be served
            ("promptPool", ifelse(X("condition", lt(X("arg1", length("promptPool")), C("arg2", "numLots"))),
                                  C("thenValue", "goingOnceBank"),
                                  C("elseValue", "promptPool"))),
            ("resultsText", ""),
            *[(v, {}) for v in ROUND_DICTS],
            *[(v, []) for v in ROUND_LISTS],
        ),
        update_score([score_entry(C("arg1", "players"), "score", C("arg2", "startCoins"), second=True)]),
        show_second,   # back to "N coins" after the previous round's "worth N"
        action("startClip", computed={"title": fmt("fmtRoundClip", C("arg1", "roundNumber"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "text": "roundStartText", "image": "bannerImg"},
              computed={"header": fmt("fmtRoundHeader", C("arg1", "roundNumber"))}),
    ])

    auction_loop = [prepare_lot_group(bank["rank"]), prepare_bids_group(), bids_group(),
                    tally_bids_group(), resolve_lot_group(), loop_check_group()]

    round_end = group("Round end", [empty(("currentMinScore", S("getMinCurrentScore")))])
    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)
    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT("reset")])
    end_clip = group("End clip", [{"key": "endClip"}])
    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, first_layout, round_setup]
    for k in range(ARTWORKS):
        loop += artwork_groups(k)
    loop += [build_lots_group(), auction_setup_group(), auction_loop]
    loop += results_groups()
    loop += [round_end, end_game, reset_scores, end_clip, change_players]

    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        action("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
        update_score([score_entry(X("arg1", S("createList", C("arg1", "newPlayer"))), "score", C("arg2", "currentMinScore"))]),
        show_score,
        show_second,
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
        "name": "Going Once",
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist/app.output.js",
        "banner": assets["banner"]["url"],
        "description": {
            "summary": "Paint two pictures, then bid on everyone else's in a sealed-bid auction. Your private tips are half true, half lies.",
            "description_title": "Going Once Overview",
            "# Players": "3-8",
            "players": "3-8",
            "Duration": "8 mins/round",
        },
        "rules": [
            {"name": "Basic Rules", "icon": "icon.png", "content": [
                {"title": "Paint",
                 "text": "Everyone paints two artworks, about 60 seconds each, from a title only the artist can see. Every artwork becomes a lot in the auction."},
                {"title": "Coins and values",
                 "text": "Everyone starts the round with 1000 coins. Every lot has a secret value between 100 and 900 coins, different for every lot, that is revealed only after it is sold."},
                {"title": "The auction",
                 "text": "Lots come up one at a time in a random order. Everyone except the artist places a sealed bid: type a number, or 0 to pass. You cannot bid more than you have. The highest bid wins and pays, and the coins go to the artist. Ties are broken at random. A lot nobody bids on is withdrawn."},
                {"title": "Tips",
                 "text": "Before each lot, two players (never the artist) receive a private tip: who painted it, what it is worth, or how it ranks against the other lots of the round. One tip is true and the other is false, and you are never told which kind you received."},
                {"title": "Scoring",
                 "text": "After every sale the true value is revealed with the buyer's profit or loss. At the end of the round your net worth is your coins plus the true value of every lot you bought. The highest net worth wins the round and scores 1 point; ties all score. Coins are shown as the small score on each camera. After every round the host chooses to play on, reset the scores, or end the game."},
            ]},
            {"name": "Win Conditions", "icon": "icon.png", "content": [
                {"title": "Most rounds won",
                 "text": "When the host ends the game, the player with the most round wins takes it. Ties share the win."},
            ]},
        ],
        "tags": ["drawing game", "creativity"],
    }


def main():
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/going_once/gen_going_once_images.py first (needs %s)" % ASSETS_JSON)
    assets = json.load(open(ASSETS_JSON))
    if not os.path.exists(CONTENT):
        raise SystemExit("content bank missing: %s" % CONTENT)
    bank = load_bank(CONTENT)
    print("bank: %d prompts, %d artist tips (%d negative), %d value tips (%d up, %d down), %d rank tips" % (
        len(bank["prompts"]), len(bank["artist"]), len(bank["artist_neg"]), len(bank["value"]),
        len(bank["value_up"]), len(bank["value_down"]), len(bank["rank"])))
    for t in bank["rank"]:
        rank_evaluator(t)
    if len(VALUE_BANK) < ARTWORKS * MAX_PLAYERS:
        raise SystemExit("valueBank too small for %d lots" % (ARTWORKS * MAX_PLAYERS))
    game = build_game(bank, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {})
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
