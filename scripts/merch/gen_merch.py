#!/usr/bin/env python3
"""Generate game_jsons/merch.json (+ merch_describe.json) — Merch, a retheme of
Jackbox's Tee K.O.

Round:
  1. Draw     — everyone draws TWO designs (createDrawing x2, smart parallel, 60 s
                each, capture on, private, any subject; an optional nudge from the
                bank is printed in the question).
  2. Slogans  — everyone types THREE short slogans (createInput x3, 30 s each,
                actors = players, a random seed from the bank in the question).
  3. Assemble — every player is dealt 3 designs and 3 slogans by OTHER players
                (rotation in two shuffled orders, so nobody gets their own) and
                picks one of each: two private createVotes in a smart-parallel
                block — the design vote shows a triptych image labelled A/B/C,
                the slogan vote lists the three slogans as targets and shows the
                chosen design already on the tee.
  4. Shirts   — the composite is ONE Cloudinary URL: our blank tee + the drawing
                capture overlaid on the chest (l_drawings:<id>) + the slogan as a
                text overlay (l_text). The engine has no URL-encoder, so the
                slogan is encoded one character at a time in a flat repeat
                (numPlayers x SLOGAN_MAX iterations) through the urlEncodeMap.
  5. Reveal   — one notification per shirt (maker, artist, writer).
  6. Bracket  — a queue: the first two shirts face off LEFT vs RIGHT (one vote
                image: both shirts on the versus board), everyone votes 20 s, the
                winner goes to the back of the queue; numPlayers-1 votes leave one
                shirt. Every win = +1 to the shirt's maker; the champion's maker
                +3, its artist +1 and its writer +1.

The URL templates (fmtShirtLayers / fmtShirtUrl / fmtShirtNoTextUrl /
fmtTriptychUrl / fmtPairUrl) and the encoder map live in strings.Default so the
geometry can be tweaked without touching the loop.

  python3 scripts/merch/gen_merch.py          # writes both JSONs

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Structure follows
scripts/stitch_up/gen_stitch_up.py.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "merch.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "merch.json")
OUT_DESCRIBE = os.path.join(ROOT, "game_jsons", "merch_describe.json")
ASSETS_JSON = os.path.join(HERE, "merch_assets.json")

DRAW_SECONDS = 60          # per design
SLOGAN_SECONDS = 30        # per slogan
ASSEMBLE_SECONDS = 30      # per pick (design, then slogan)
SUBMIT_NOTE_SECONDS = 4    # "shirt submitted" confirmation
REVEAL_SECONDS = 5         # per shirt
BRACKET_SECONDS = 20       # per face-off vote
CHAMPION_SECONDS = 8
SLOGAN_MAX = 40            # characters kept on the shirt (and encoded)
DESIGNS = 2
SLOGANS = 3

CLOUD_PREFIX = "https://res.cloudinary.com/liars-club/image/upload/"
# substring offsets into a capture URL:
#   https://res.cloudinary.com/liars-club/image/upload/v1789869591/drawings/<id>.png
#   ^ 0                                                ^ 51 (50 if http://)  ^ 72 = off + len("v1789869591/") + len("drawings/")
PID_SKIP = len("v1789869591/") + len("drawings/")     # 21
EXT_LEN = len(".png")

# ---------------------------------------------------------------- palette
BG = "#FDF6E3"        # cream
TEXT = "#1F2937"      # ink
BORDER = "#E63976"    # pink
DONE_HIGHLIGHT = "#2ECC71"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
DRAW_COLORS = ["black", "red", "orange", "gold", "green", "aqua", "blue", "purple", "pink", "brown", "white"]
DRAW_TOOLS = ["pen", "eraser", "circle", "circleFill", "rect", "rectFill"]

# Characters that must be percent-encoded inside a Cloudinary l_text layer. Comma
# and slash are DOUBLE-encoded (%252C / %252F) — verified against the live cloud:
# %2C / %2F 404 ("Resource not found"), %252C / %252F render a literal , and /.
# Everything else (letters, digits, . ! * - _ and non-ASCII) passes through: the
# browser percent-encodes UTF-8 itself and Cloudinary renders it.
URL_ENCODE_MAP = {
    " ": "%20", ",": "%252C", "/": "%252F", "%": "%25", "?": "%3F", "#": "%23",
    "&": "%26", "+": "%2B", ":": "%3A", "$": "%24", "\\": "%5C", "\"": "%22",
    "'": "%27", "(": "%28", ")": "%29", "<": "%3C", ">": "%3E", "|": "%7C",
    ";": "%3B", "=": "%3D", "@": "%40", "[": "%5B", "]": "%5D", "{": "%7B",
    "}": "%7D", "^": "%5E", "`": "%60", "~": "%7E",
}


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


def NOT(var):
    return S("logicalNOT", C("arg", var))


def connected_duration(player_var, seconds):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", player_var))),
             P("thenValue", seconds), P("elseValue", 1))


# ---------------------------------------------------------------- content bank
def load_bank(path):
    doc = json.load(open(path))
    prompts, seen = [], set()
    for it in doc["items"]:
        p = (it["prompt"] if isinstance(it, dict) else it).strip()
        for ch in '"()':
            if ch in p:
                raise SystemExit("prompt %r contains %r (breaks formatString/JSON)" % (p, ch))
        if p.lower() in seen:
            print("  dup prompt skipped:", p)
            continue
        seen.add(p.lower())
        prompts.append(p)
    seeds, seen = [], set()
    for s in doc.get("slogan_seeds", []):
        s = s.strip()
        for ch in '"()':
            if ch in s:
                raise SystemExit("seed %r contains %r" % (s, ch))
        if s.lower() in seen:
            print("  dup seed skipped:", s)
            continue
        seen.add(s.lower())
        seeds.append(s)
    return prompts, seeds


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
def build_strings(prompts, seeds, assets):
    like = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
    dislike = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    def opt_plain(bg):
        return {"backgroundColor": bg, "boxIconColor": bg, "textColor": "black", "widgetIconColor": "black"}

    g = assets["_geometry"]
    shirt_layer = "l_" + assets["shirt"]["public_id"].replace("/", ":")
    shirt_path = assets["shirt"]["public_id"] + ".png"
    tri_path = assets["triptych"]["public_id"] + ".png"
    vs_path = assets["versus"]["public_id"] + ".png"
    text_color = TEXT.lstrip("#")
    # inner layers of one shirt: ($1) = drawing public id, ($2) = URL-encoded slogan
    fmt_layers = ("l_drawings:($1)/c_fit,w_%d,h_%d/fl_layer_apply,g_north,y_%d/"
                  % (g["print_w"], g["print_h"], g["print_y"])
                  + "l_text:Arial_%d_bold_center:($2),co_rgb:%s,w_%d,c_fit/fl_layer_apply,g_north,y_%d/"
                  % (g["text_size"], text_color, g["text_w"], g["text_y"]))
    fmt_shirt = CLOUD_PREFIX + "($1)" + shirt_path
    fmt_shirt_no_text = (CLOUD_PREFIX
                         + "l_drawings:($1)/c_fit,w_%d,h_%d/fl_layer_apply,g_north,y_%d/"
                         % (g["print_w"], g["print_h"], g["print_y"]) + shirt_path)
    tri = ""
    for i, off in enumerate(g["tri_x"]):
        xoff = ("x_%d," % off) if off else ""
        tri += ("l_drawings:($%d)/c_fit,w_%d,h_%d/fl_layer_apply,g_north,%sy_%d/"
                % (i + 1, g["tri_drw"], g["tri_drh"], xoff, g["tri_y"]))
    fmt_tri = CLOUD_PREFIX + tri + tri_path
    vs_w = assets["versus"]["width"]
    lx, ly = g["vs_left"]
    rx, ry = g["vs_right"]
    shirt = g["shirt"]
    left_off = lx + shirt // 2 - vs_w // 2
    right_off = rx + shirt // 2 - vs_w // 2
    fmt_pair = (CLOUD_PREFIX
                + shirt_layer + "/($1)fl_layer_apply,g_north,x_%d,y_%d/" % (left_off, ly)
                + shirt_layer + "/($2)fl_layer_apply,g_north,x_%d,y_%d/" % (right_off, ry)
                + vs_path)

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Merch!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Merch!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Merch",
        "tut1Text": "Everyone draws <b>two designs</b> and writes <b>three slogans</b>. Then the designs and slogans get shuffled out to <b>other</b> players, who pair one of each into a T-shirt. The shirts battle it out and the crowd picks a champion.",
        "tut2Header": "Draw",
        "tut2Text": "Two designs, about <b>60 seconds</b> each. Draw anything - a character, an object, a mood. Only your lines are printed on the tee, so no need to fill the background. Stuck? Each canvas comes with a nudge.",
        "tut3Header": "Write",
        "tut3Text": "Three slogans, about <b>30 seconds</b> each. Short and punchy prints best - the first <b>40 characters</b> go on the shirt. Each box gives you a fill-in-the-blank starter if you want one.",
        "tut4Header": "Make a shirt",
        "tut4Text": "You are dealt <b>three designs</b> and <b>three slogans</b> by other players. Pick one design (A, B or C), then pick the words - and that shirt is yours to root for.",
        "tut5Header": "The bracket",
        "tut5Text": "Shirts face off two at a time: <b>LEFT or RIGHT</b>, everyone votes (yes, for your own too). Each win is <b>+1</b> for the shirt's maker. The last shirt standing scores its maker <b>+3</b>, plus <b>+1</b> for whoever drew the design and <b>+1</b> for whoever wrote the words.",
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "roundStartText": "First, two designs each - draw anything you'd wear. Then three slogans. Then you build a shirt from other people's parts.",
        "fmtRoundClip": "Merch round ($1)",
        "fmtDrawQuestion": "DESIGN ($1) of 2 - draw ANYTHING for a T-shirt. Stuck? Try: ($2).",
        "designSubmittedHeader": "Design saved!",
        "designSubmittedText": "This is what goes on someone's shirt. Hang tight while the others finish.",
        "sloganTitle": "Slogan time",
        "fmtSloganQuestion": "SLOGAN ($1) of 3 - short and printable. Need a start? ($2)",
        "fallbackSlogans": ["THIS SPACE FOR RENT", "NO COMMENT", "I FORGOT TO WRITE A SLOGAN"],
        "assembleHeader": "Build your shirt",
        "assembleText": "You've been dealt three designs and three slogans by other players. Pick one of each!",
        "pickDesignTitle": "Pick a design",
        "pickDesignQuestion": "Which design goes on your shirt? A, B or C.",
        "abcTargets": ["A", "B", "C"],
        "abcOptions": {"A": opt_plain("#FFD166"), "B": opt_plain("#A8E6CF"), "C": opt_plain("#FFB3C6")},
        "pickWordsTitle": "Pick the words",
        "pickWordsQuestion": "Now the slogan - which one goes under your design?",
        "shirtSubmittedHeader": "Shirt submitted!",
        "fmtShirtSubmittedText": "Your words: <b>($1)</b>. Hang tight while the others finish theirs.",
        "fmtShirtLabel": "Shirt ($1) - made by ($2)",
        "fmtRevealText": "Design by <b>($1)</b>, words by <b>($2)</b>: ($3)",
        "revealHeader": "The shirts",
        "revealText": "Here come this round's shirts. Then they battle.",
        "bracketTitle": "Which shirt?",
        "fmtBracketQuestion": "LEFT: ($1)   vs   RIGHT: ($2)",
        "leftRightTargets": ["LEFT", "RIGHT"],
        "leftRightOptions": {"LEFT": opt_plain("#FFD166"), "RIGHT": opt_plain("#A8E6CF")},
        "championHeader": "CHAMPION SHIRT",
        "fmtGalleryQuestion": "All the shirts! ($1), click any shirt to continue.",
        "fmtChampionText": "Made by <b>($1)</b> (+3). Design by <b>($2)</b> (+1), words by <b>($3)</b> (+1).",
        "fmtMoment": "($1)'s champion shirt: ($2)",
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
        "fmtShirtLayers": fmt_layers,
        "fmtShirtUrl": fmt_shirt,
        "fmtShirtNoTextUrl": fmt_shirt_no_text,
        "fmtTriptychUrl": fmt_tri,
        "fmtPairUrl": fmt_pair,
        "blankCaptureUrl": assets["blank"]["secure_url"],
        "urlEncodeMap": URL_ENCODE_MAP,
        # content
        "promptBank": prompts,
        "seedBank": seeds,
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


def url_pid(url_var, off_var):
    """<id> — the public id inside the drawings/ folder (no extension)."""
    return S("substring", C("text", url_var),
             X("start", S("add", C("arg1", off_var), P("arg2", PID_SKIP))),
             X("end", S("subtract", X("arg1", S("stringLength", C("text", url_var))), P("arg2", EXT_LEN))))


def draw_url(k, player_param):
    return obj_get("draw%dUrls" % k, player_param, C("defaultValue", "blankCaptureUrl"))


# ---------------------------------------------------------------- game loop pieces
def design_groups(k):
    """Prepare (sequential repeat) -> Draw (smart parallel) -> Finish, for design k."""
    prepare = group("Prepare design %d" % (k + 1), [empty(
        ("prepPlayer", at("players", "repeatIndex")),
        ("drawQuestions", S("append", C("list", "drawQuestions"),
                            X("element", fmt("fmtDrawQuestion", P("arg1", k + 1),
                                             S("randomElement", C("list", "promptBank")))))),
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
            # keyed by player id; the value is inlined so parallel branches share no scratch var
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
        cached_={"header": "designSubmittedHeader", "text": "designSubmittedText"},
        computed={
            "to": me,
            "image": obj_get("draw%dUrls" % k, X("value", at("players", "spaIndex")),
                             C("defaultValue", "blankCaptureUrl")),
        })
    draw_group = group("Draw design %d" % (k + 1), [draw, done_highlight, confirm],
                       parallel={"type": "smart", "qnt": cached("numPlayers")})

    finish = group("Finish design %d" % (k + 1), [
        {"key": "removeAllHighlights"},
        empty(("drawQuestions", []), ("drawDurations", []), ("drawActors", [])),
    ])
    return [prepare, draw_group, finish]


def one_at(list_var, index_var):
    return S("createList", X("arg1", at(list_var, index_var)))


def slogan_group():
    inputs = []
    for k in range(SLOGANS):
        inputs.append(action(
            "createInput",
            preset={"type": "text", "terminationCondition": "get_all_values", "scope": "player",
                    "duration": SLOGAN_SECONDS, "private": True, "vertical": True,
                    "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
            cached_={"actors": "players", "playList.0": "players", "title": "sloganTitle",
                     "defaultValue": "fallbackSlogans.%d" % k},
            computed={"question": fmt("fmtSloganQuestion", P("arg1", k + 1),
                                      S("randomElement", C("list", "seedBank")))},
            svc_=svc(("slogans%d" % k, cached("lastActionResult"))),
        ))
    return group("Write slogans", inputs)


def deal_group():
    """Two shuffled orders; player at position q gets designs from q+1 / q+2 / q+k3
    and slogans from q+1 / q+2 / q+k3 (k3 = 3, or 1 when only 3 play) — never their own."""
    return group("Deal", [empty(
        ("dealOrder", S("shuffleList", C("list", "players"))),
        ("sloganOrder", S("shuffleList", C("list", "players"))),
        ("k3", S("ifElse", X("condition", S("greaterThan", C("arg1", "numPlayers"), P("arg2", 3))),
                 P("thenValue", 3), P("elseValue", 1))),
        ("pickDraw", {}), ("pickSlogan", {}), ("encSlogans", {}),
        *[(v, []) for v in ASM_LISTS + SHIRT_LISTS],
    ), notif(preset={"duration": 5}, cached_={"to": "players", "header": "assembleHeader", "text": "assembleText"})])


ASM_LISTS = ["asmPidA", "asmPidB", "asmPidC", "asmDrawerA", "asmDrawerB", "asmDrawerC",
             "asmSloganA", "asmSloganB", "asmSloganC", "asmWriterA", "asmWriterB", "asmWriterC",
             "asmTriptych", "asmDurations", "asmActors"]
SHIRT_LISTS = ["shirtIdx", "shirtMakers", "shirtPids", "shirtDrawers", "shirtSlogans", "shirtWriters",
               "shirtLayers", "shirtUrls", "shirtLabels", "alive"]


def rot(order_var, pos_var, step):
    """order[(pos + step) mod N]; step is an int or a cached var name."""
    if isinstance(step, int):
        adv = S("inc", C("arg", pos_var)) if step == 1 else S("add", C("arg1", pos_var), P("arg2", step))
    else:
        adv = S("add", C("arg1", pos_var), C("arg2", step))
    return atx(order_var, S("remainder", X("arg1", adv), C("arg2", "numPlayers")))


def capped(raw_var, fallback_ref):
    return S("ifElse",
             X("condition", S("equals", X("arg1", S("stringLength", C("text", raw_var))), P("arg2", 0))),
             C("thenValue", fallback_ref),
             X("elseValue", S("substring", C("text", raw_var), P("start", 0), P("end", SLOGAN_MAX))))


def prepare_assembly_group():
    e = empty(
        ("aPlayer", at("players", "repeatIndex")),
        ("aQ", S("indexOf", C("list", "dealOrder"), C("element", "aPlayer"))),
        ("aD1", rot("dealOrder", "aQ", 1)),
        ("aD2", rot("dealOrder", "aQ", 2)),
        ("aD3", rot("dealOrder", "aQ", "k3")),
        ("aJ", S("ifElse", X("condition", S("greaterThan", C("arg1", "numPlayers"), P("arg2", 3))),
                 X("thenValue", S("remainder", C("arg1", "aQ"), P("arg2", 2))), P("elseValue", 1))),
        ("aUrlA", draw_url(0, C("value", "aD1"))),
        ("aUrlB", draw_url(1, C("value", "aD2"))),
        ("aUrlC", S("ifElse", X("condition", S("equals", C("arg1", "aJ"), P("arg2", 0))),
                    X("thenValue", draw_url(0, C("value", "aD3"))),
                    X("elseValue", draw_url(1, C("value", "aD3"))))),
        ("aOffA", url_offset("aUrlA")), ("aOffB", url_offset("aUrlB")), ("aOffC", url_offset("aUrlC")),
        ("aPidA", url_pid("aUrlA", "aOffA")), ("aPidB", url_pid("aUrlB", "aOffB")), ("aPidC", url_pid("aUrlC", "aOffC")),
        ("aQs", S("indexOf", C("list", "sloganOrder"), C("element", "aPlayer"))),
        ("aS1", rot("sloganOrder", "aQs", 1)),
        ("aS2", rot("sloganOrder", "aQs", 2)),
        ("aS3", rot("sloganOrder", "aQs", "k3")),
        ("aRawA", obj_get("slogans0", C("value", "aS1"), C("defaultValue", "fallbackSlogans.0"))),
        ("aRawB", obj_get("slogans1", C("value", "aS2"), C("defaultValue", "fallbackSlogans.1"))),
        ("aRawC", obj_get("slogans2", C("value", "aS3"), C("defaultValue", "fallbackSlogans.2"))),
        ("aTextA", capped("aRawA", "fallbackSlogans.0")),
        ("aTextB", capped("aRawB", "fallbackSlogans.1")),
        ("aTextC", capped("aRawC", "fallbackSlogans.2")),
        ("asmPidA", S("append", C("list", "asmPidA"), C("element", "aPidA"))),
        ("asmPidB", S("append", C("list", "asmPidB"), C("element", "aPidB"))),
        ("asmPidC", S("append", C("list", "asmPidC"), C("element", "aPidC"))),
        ("asmDrawerA", S("append", C("list", "asmDrawerA"), C("element", "aD1"))),
        ("asmDrawerB", S("append", C("list", "asmDrawerB"), C("element", "aD2"))),
        ("asmDrawerC", S("append", C("list", "asmDrawerC"), C("element", "aD3"))),
        ("asmSloganA", S("append", C("list", "asmSloganA"), C("element", "aTextA"))),
        ("asmSloganB", S("append", C("list", "asmSloganB"), C("element", "aTextB"))),
        ("asmSloganC", S("append", C("list", "asmSloganC"), C("element", "aTextC"))),
        ("asmWriterA", S("append", C("list", "asmWriterA"), C("element", "aS1"))),
        ("asmWriterB", S("append", C("list", "asmWriterB"), C("element", "aS2"))),
        ("asmWriterC", S("append", C("list", "asmWriterC"), C("element", "aS3"))),
        ("asmTriptych", S("append", C("list", "asmTriptych"),
                          X("element", fmt("fmtTriptychUrl", C("arg1", "aPidA"), C("arg2", "aPidB"), C("arg3", "aPidC"))))),
        ("asmDurations", S("append", C("list", "asmDurations"),
                           X("element", connected_duration("aPlayer", ASSEMBLE_SECONDS)))),
        ("asmActors", S("append", C("list", "asmActors"), X("element", one("aPlayer")))),
    )
    return group("Prepare assembly", [e], repeat={"qnt": cached("numPlayers")})


def trio(prefix, index_var):
    """createList(prefixA[i], prefixB[i], prefixC[i])."""
    return S("createList", X("arg1", at(prefix + "A", index_var)),
             X("arg2", at(prefix + "B", index_var)), X("arg3", at(prefix + "C", index_var)))


def assemble_group():
    # spaIndex-aligned lists precomputed in "Prepare assembly"; no scratch vars in the branches
    me = at("asmActors", "spaIndex")
    me_id = at("players", "spaIndex")
    vote_base = {
        "type": "target_poll",
        "terminationCondition": "get_all_votes",
        "showResultInRealTime": False,
        "showResultDuration": 0,
        "private": True,
        "vertical": True,
        "oneClick": True,
        "sounds.waitForSoundEnd": False,
        "sounds.list": ["soundboard.reminder"],
    }
    pick_design = action(
        "createVote",
        preset=dict(vote_base),
        cached_={"title": "pickDesignTitle", "question": "pickDesignQuestion",
                 "targets": "abcTargets", "pollVoteTargetsOptions": "abcOptions"},
        computed={
            "actors": me,
            "playList.1": me,
            "image": at("asmTriptych", "spaIndex"),
            "duration": at("asmDurations", "spaIndex"),
        },
        post="randomSelectForOneAnswerTargetVote",
        svc_=svc(("pickDraw", obj_set("pickDraw", X("fieldName", me_id),
                                      X("value", S("indexOf", C("list", "abcTargets"),
                                                   X("element", S("selectElement", C("list", "lastActionResult"),
                                                                  P("index", 0)))))))),
    )
    chosen_pid = S("selectElement", X("list", trio("asmPid", "spaIndex")),
                   X("index", obj_get("pickDraw", X("value", me_id), P("defaultValue", 0))))
    shirt_preview = fmt("fmtShirtNoTextUrl", X("arg1", chosen_pid))
    pick_words = action(
        "createVote",
        preset=dict(vote_base),
        cached_={"title": "pickWordsTitle", "question": "pickWordsQuestion"},
        computed={
            "actors": me,
            "playList.1": me,
            "targets": trio("asmSlogan", "spaIndex"),
            "image": shirt_preview,
            "duration": at("asmDurations", "spaIndex"),
        },
        post="randomSelectForOneAnswerTargetVote",
        svc_=svc(("pickSlogan", obj_set("pickSlogan", X("fieldName", me_id),
                                        X("value", S("indexOf", X("list", trio("asmSlogan", "spaIndex")),
                                                     X("element", S("selectElement", C("list", "lastActionResult"),
                                                                    P("index", 0)))))))),
    )
    done_highlight = action("highlightPlayers", preset={"color": DONE_HIGHLIGHT},
                            computed={"listOfPlayers": me})
    confirm = notif(
        preset={"duration": SUBMIT_NOTE_SECONDS},
        cached_={"header": "shirtSubmittedHeader"},
        computed={
            "to": me,
            "text": fmt("fmtShirtSubmittedText",
                        X("arg1", S("selectElement", X("list", trio("asmSlogan", "spaIndex")),
                                    X("index", obj_get("pickSlogan", X("value", me_id), P("defaultValue", 0)))))),
            "image": shirt_preview,
        })
    return group("Assemble", [pick_design, pick_words, done_highlight, confirm],
                 parallel={"type": "smart", "qnt": cached("numPlayers")})


def build_shirts_group():
    e = empty(
        ("bMaker", at("players", "repeatIndex")),
        ("bDrawIdx", obj_get("pickDraw", C("value", "bMaker"), P("defaultValue", 0))),
        ("bSlIdx", obj_get("pickSlogan", C("value", "bMaker"), P("defaultValue", 0))),
        ("shirtIdx", S("append", C("list", "shirtIdx"), C("element", "repeatIndex"))),
        ("shirtMakers", S("append", C("list", "shirtMakers"), C("element", "bMaker"))),
        ("shirtPids", S("append", C("list", "shirtPids"),
                        X("element", S("selectElement", X("list", trio("asmPid", "repeatIndex")), C("index", "bDrawIdx"))))),
        ("shirtDrawers", S("append", C("list", "shirtDrawers"),
                           X("element", S("selectElement", X("list", trio("asmDrawer", "repeatIndex")), C("index", "bDrawIdx"))))),
        ("shirtSlogans", S("append", C("list", "shirtSlogans"),
                           X("element", S("selectElement", X("list", trio("asmSlogan", "repeatIndex")), C("index", "bSlIdx"))))),
        ("shirtWriters", S("append", C("list", "shirtWriters"),
                           X("element", S("selectElement", X("list", trio("asmWriter", "repeatIndex")), C("index", "bSlIdx"))))),
    )
    return group("Build shirts", [e], repeat={"qnt": cached("numPlayers")})


def encode_group():
    """Percent-encode every shirt's slogan one character at a time: iteration r
    handles character (r mod SLOGAN_MAX) of shirt (r div SLOGAN_MAX). Past the end
    of a slogan substring returns "" and nothing is appended."""
    e = empty(
        ("eShirt", S("integerDivide", C("arg1", "repeatIndex"), P("arg2", SLOGAN_MAX))),
        ("eI", S("remainder", C("arg1", "repeatIndex"), P("arg2", SLOGAN_MAX))),
        ("eMaker", at("shirtMakers", "eShirt")),
        ("eText", at("shirtSlogans", "eShirt")),
        ("eChar", S("substring", C("text", "eText"), C("start", "eI"), X("end", S("inc", C("arg", "eI"))))),
        ("eEnc", obj_get("urlEncodeMap", C("value", "eChar"), C("defaultValue", "eChar"))),
        ("encSlogans", obj_set("encSlogans", C("fieldName", "eMaker"),
                               X("value", S("formatString", P("format", "($1)($2)"),
                                            X("arg1", obj_get("encSlogans", C("value", "eMaker"), P("defaultValue", ""))),
                                            C("arg2", "eEnc"))))),
    )
    return group("Encode slogans", [e],
                 repeat={"qnt": S("multiply", C("arg1", "numPlayers"), P("arg2", SLOGAN_MAX))})


def finish_shirts_group():
    e = empty(
        ("fMaker", at("shirtMakers", "repeatIndex")),
        ("fLayers", fmt("fmtShirtLayers", X("arg1", at("shirtPids", "repeatIndex")),
                        X("arg2", obj_get("encSlogans", C("value", "fMaker"), P("defaultValue", "%20"))))),
        ("shirtLayers", S("append", C("list", "shirtLayers"), C("element", "fLayers"))),
        ("shirtUrls", S("append", C("list", "shirtUrls"), X("element", fmt("fmtShirtUrl", C("arg1", "fLayers"))))),
        ("shirtLabels", S("append", C("list", "shirtLabels"),
                          X("element", fmt("fmtShirtLabel", X("arg1", S("inc", C("arg", "repeatIndex"))),
                                           X("arg2", name_of(C("id", "fMaker"))))))),
    )
    return group("Finish shirts", [e], repeat={"qnt": cached("numPlayers")})


def reveal_groups():
    intro = group("Reveal intro", [
        notif(preset={"duration": 3}, cached_={"to": "players", "header": "revealHeader", "text": "revealText"}),
    ])
    show = notif(
        preset={"duration": REVEAL_SECONDS, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reveal"]},
        cached_={"to": "players", "playList.0": "players"},
        computed={
            "header": at("shirtLabels", "repeatIndex"),
            "text": fmt("fmtRevealText",
                        X("arg1", name_of(X("id", at("shirtDrawers", "repeatIndex")))),
                        X("arg2", name_of(X("id", at("shirtWriters", "repeatIndex")))),
                        X("arg3", at("shirtSlogans", "repeatIndex"))),
            "image": at("shirtUrls", "repeatIndex"),
        })
    return [intro, group("Reveal shirts", [show], repeat={"qnt": cached("numPlayers")})]


def bracket_groups():
    setup = group("Bracket setup", [empty(("alive", S("shuffleList", C("list", "shirtIdx"))))])

    pair = empty(
        ("bkL", cached("alive.0")),
        ("bkR", cached("alive.1")),
        ("bkPair", fmt("fmtPairUrl", X("arg1", at("shirtLayers", "bkL")), X("arg2", at("shirtLayers", "bkR")))),
        ("bkQuestion", fmt("fmtBracketQuestion", X("arg1", at("shirtSlogans", "bkL")), X("arg2", at("shirtSlogans", "bkR")))),
    )
    vote = action(
        "createVote",
        preset={
            "type": "target_poll",
            "terminationCondition": "get_all_votes",
            "showResultInRealTime": False,
            "showResultDuration": 3,
            "showResultDelay": 0,
            "duration": BRACKET_SECONDS,
            "oneClick": True,
            "allowRevoting": False,
            "sounds.waitForSoundEnd": False,
            "sounds.list": ["soundboard.reminder"],
        },
        cached_={"actors": "players", "playList.1": "players", "title": "bracketTitle",
                 "targets": "leftRightTargets", "pollVoteTargetsOptions": "leftRightOptions",
                 "image": "bkPair", "question": "bkQuestion"},
        svc_=svc(("bkVoters", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                P("value", "answersVoters"), P("defaultValue", {})))),
    )
    resolve = empty(
        ("bkLeftN", S("listLength", X("list", obj_get("bkVoters", C("value", "leftRightTargets.0"), P("defaultValue", []))))),
        ("bkRightN", S("listLength", X("list", obj_get("bkVoters", C("value", "leftRightTargets.1"), P("defaultValue", []))))),
        # tie -> coin flip
        ("bkRightWins", S("ifElse",
                          X("condition", S("equals", C("arg1", "bkLeftN"), C("arg2", "bkRightN"))),
                          X("thenValue", S("equals", X("arg1", S("randomNumber", P("max", 2))), P("arg2", 1))),
                          X("elseValue", S("greaterThan", C("arg1", "bkRightN"), C("arg2", "bkLeftN"))))),
        ("bkWinner", S("ifElse", C("condition", "bkRightWins"), C("thenValue", "bkR"), C("elseValue", "bkL"))),
        ("bkWinMaker", at("shirtMakers", "bkWinner")),
        ("bkWinMakerList", one("bkWinMaker")),
        ("aliveLen", length("alive")),
        ("alive", S("append", X("list", S("sublist", C("list", "alive"), P("start", 2), C("end", "aliveLen"))),
                    C("element", "bkWinner"))),
    )
    award = update_score([score_entry(C("arg1", "bkWinMakerList"), "delta", P("arg2", 1))])
    # fast-paced feedback: a sound + the winner Lottie on the maker's box, no notification
    ding = empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
                          "cached": {"playList.0": "players"}})
    cheer = action("animateBox", preset={"animation": "winner"}, cached_={"userIds": "bkWinMakerList"})
    loop = group("Bracket", [pair, vote, resolve, award, ding, cheer],
                 repeat={"qnt": S("dec", C("arg", "numPlayers"))})

    champ_pick = empty(
        ("chIdx", cached("alive.0")),
        ("chMaker", at("shirtMakers", "chIdx")),
        ("chDrawer", at("shirtDrawers", "chIdx")),
        ("chWriter", at("shirtWriters", "chIdx")),
        ("chUrl", at("shirtUrls", "chIdx")),
        ("chSlogan", at("shirtSlogans", "chIdx")),
        ("chMakerList", one("chMaker")),
        ("chDrawerList", one("chDrawer")),
        ("chWriterList", one("chWriter")),
        ("chCrew", S("unique", X("list", S("createList", C("arg1", "chMaker"), C("arg2", "chDrawer"), C("arg3", "chWriter"))))),
        ("chMakerName", name_of(C("id", "chMaker"))),
    )
    champ_note = notif(
        preset={"duration": CHAMPION_SECONDS, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
        cached_={"to": "players", "playList.0": "players", "header": "championHeader", "image": "chUrl"},
        computed={"text": fmt("fmtChampionText", C("arg1", "chMakerName"),
                              X("arg2", name_of(C("id", "chDrawer"))), X("arg3", name_of(C("id", "chWriter"))))})
    champ_board = group("Champion on the gallery", [
        champ_pick,
        action("highlightDecks", preset={"color": WIN_HIGHLIGHT},
               computed={"decks": S("createList", X("arg1", at("galleryDecks", "chIdx")))}),
        empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
                       "cached": {"playList.0": "players"}}),
    ])
    champ = group("Champion", [
        update_score([score_entry(C("arg1", "chMakerList"), "delta", P("arg2", 3))]),
        update_score([score_entry(C("arg1", "chDrawerList"), "delta", P("arg2", 1))]),
        update_score([score_entry(C("arg1", "chWriterList"), "delta", P("arg2", 1))]),
        action("animateBox", preset={"animation": "winner"}, cached_={"userIds": "chCrew"}),
        action("createMoment", cached_={"list1": "chMakerList", "list2": "chCrew", "mediaUrl": "chUrl"},
               computed={"description": fmt("fmtMoment", C("arg1", "chMakerName"), C("arg2", "chSlogan"))}),
    ])
    return [setup, loop] + gallery_show_groups() + [champ_board, champ, gallery_advance_group()]


# ---------------------------------------------------------------- end-of-round gallery
# Every shirt of the round on the central widget at once, labelled with its maker; the champion is
# highlighted gold and animated instead of announced in a notification (Ankit, 2026-09-27).
GALLERY_DECKS = ["gallery_%d" % i for i in range(12)]
GALLERY_RATIO = 1
WIN_HIGHLIGHT = "#F6C44A"
GALLERY_BG = None


def gallery_dims(n):
    return [1, n] if n <= 4 else ([2, -(-n // 2)] if n <= 8 else [3, 4])


def gallery_setup_actions():
    return [action("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                                "enlargeOnHover": True}) for d in GALLERY_DECKS] + [
        action("createCustomDeck", preset={"name": "galleryDiscard", "public": True, "counter": False})]


def gallery_show_groups():
    show = group("Gallery board", [
        empty(("galleryDecks", S("sublist", C("list", "allGalleryDecks"), P("start", 0), C("end", "numPlayers")))),
        action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50}),
        action("createGenericCardWidget",
               preset={"ratio": str(GALLERY_RATIO), "textColor": "black", "backgroundImage": GALLERY_BG},
               cached_={"decks": "galleryDecks"},
               computed={"dimensions": S("getObjectField", C("obj", "galleryDims"), C("field", "numPlayers"))}),
        action("setDeckLabels", cached_={"decks": "galleryDecks"},
               computed={"labels": S("getPlayerNamesByIds", C("ids", "shirtMakers"))}),
    ])
    place = group("Gallery cards", [
        empty(("galDeck", at("galleryDecks", "repeatIndex")), ("galImage", at("shirtUrls", "repeatIndex"))),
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
def build_game(prompts, seeds, assets, kit):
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
        "maxPlayers": 10,
        "preferredPlayersQnt": [5, 6, 8],
        "timePerRound": 8,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone designs.",
                    "color": "#4EC1D0", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Designer",
                          "description": "Draw designs, write slogans, build a shirt, vote.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "a "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "soundboard": {"default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
        }},
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/merch/winner.json"},
        "images": {
            "banner": {"url": assets["banner"]["url"]},
            "wallpaper": {"url": assets["wallpaper"]["url"]},
            "winner": {"url": WINNER_GIF},
        },
        "strings": {"Default": build_strings(prompts, seeds, assets)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    layout = action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})

    per_round_lists = ["drawQuestions", "drawDurations", "drawActors"] + ASM_LISTS + SHIRT_LISTS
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
            ("galleryDims", {str(n): gallery_dims(n) for n in range(1, len(GALLERY_DECKS) + 1)}),
            ("k3", 3),
            ("draw0Urls", {}), ("draw1Urls", {}),
            ("slogans0", {}), ("slogans1", {}), ("slogans2", {}),
            ("pickDraw", {}), ("pickSlogan", {}), ("encSlogans", {}),
            *[(v, []) for v in per_round_lists],
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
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
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT("tutorial")])

    first_layout = group("Vertical layout", [layout],
                         skipCondition=[S("greaterThan", C("arg1", "gameLoopIndex"), P("arg2", 0))])

    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("reset", False),
            ("draw0Urls", {}), ("draw1Urls", {}),
            ("slogans0", {}), ("slogans1", {}), ("slogans2", {}),
            ("drawQuestions", []), ("drawDurations", []), ("drawActors", []),
        ),
        action("startClip", computed={"title": fmt("fmtRoundClip", C("arg1", "roundNumber"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "text": "roundStartText"},
              computed={"header": fmt("fmtRoundHeader", C("arg1", "roundNumber"))}),
    ])

    finish_assembly = group("Finish assembly", [{"key": "removeAllHighlights"}])

    round_end = group("Round end", [empty(("currentMinScore", S("getMinCurrentScore")))])
    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)
    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT("reset")])
    end_clip = group("End clip", [{"key": "endClip"}])
    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, first_layout, round_setup]
    for k in range(DESIGNS):
        loop += design_groups(k)
    loop += [slogan_group(), deal_group(), prepare_assembly_group(), assemble_group(), finish_assembly,
             build_shirts_group(), encode_group(), finish_shirts_group()]
    loop += reveal_groups() + bracket_groups()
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
        "name": "Merch",
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",  # cards: the end-of-round gallery
        "banner": assets["banner"]["url"],
        "description": {
            "summary": "Design T-shirts from other players' drawings and slogans, then battle them head to head.",
            "description_title": "Merch Overview",
            "# Players": "3-10",
            "players": "3-10",
            "Duration": "8 mins/round",
        },
        "rules": [
            {"name": "Basic Rules", "icon": "icon.png", "content": [
                {"title": "Draw",
                 "text": "Everyone draws two designs, about 60 seconds each. Draw anything you would wear: a character, an object, a mood. Only your lines are printed on the tee. Each canvas comes with an optional nudge if you are stuck."},
                {"title": "Write",
                 "text": "Everyone writes three slogans, about 30 seconds each. Short and punchy prints best: the first 40 characters go on the shirt. Each box offers a fill-in-the-blank starter."},
                {"title": "Make a shirt",
                 "text": "You are dealt three designs and three slogans made by other players (never your own). Pick one design (A, B or C), then pick the words. That shirt is yours: you are its maker."},
                {"title": "The bracket",
                 "text": "All shirts are revealed, then they face off two at a time, LEFT against RIGHT. At the end every shirt goes up on the board with its maker's name, and the champion is highlighted. Everyone votes, including for their own shirt. The winner goes back into the queue; the loser is out. Ties are a coin flip. With N shirts there are N-1 face-offs."},
                {"title": "Scoring",
                 "text": "Every face-off win scores +1 for the shirt's maker. The last shirt standing scores its maker +3, and +1 each for the player who drew its design and the player who wrote its words. After every round the host chooses to play on, reset the scores, or end the game."},
            ]},
            {"name": "Win Conditions", "icon": "icon.png", "content": [
                {"title": "Most points",
                 "text": "When the host ends the game, the player with the most points wins. Ties share the win."},
            ]},
        ],
        "tags": ["drawing game", "creativity"],
    }


def main():
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/merch/gen_merch_images.py first (needs %s)" % ASSETS_JSON)
    assets = json.load(open(ASSETS_JSON))
    if os.path.exists(CONTENT):
        prompts, seeds = load_bank(CONTENT)
        print("bank: %d prompts, %d seeds" % (len(prompts), len(seeds)))
    else:
        prompts, seeds = ["something you'd wear"], ["I survived ___"]
        print("!! no content bank at %s — building with placeholders" % CONTENT)
    game = build_game(prompts, seeds, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {'bots': 'merch'})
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
