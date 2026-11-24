#!/usr/bin/env python3
"""Generate game_jsons/photocopy.json (+ photocopy_describe.json) — Photocopy,
a retheme of Gartic Phone's Knock-Off mode.

Round: N chains (one per player), each starting from a creature prompt in the
bank. Step 0: player i draws chain i's prompt (60 s). Step t >= 1: chain i is
passed to player (i + t) mod N, who gets a GLIMPSE of the previous drawing (a
private notification, glimpseSeconds long), after which it vanishes and they
redraw it from memory on a blank canvas with a shrinking clock
(stepDurations: 60 -> 45 -> 30 -> 20 -> 15). A chain has
steps = min(N - 1, maxSteps) drawings, so at least one player is off every
chain and the vote is never forced. The steps run in a `[]` action loop (the
Bingo pattern: smart-parallel createDrawing inside a loop) — no unrolled
copies of the groups.

Board (Ankit 2026-10-15, built to stay readable at 12 players):
  reveal - one chain at a time on the central widget, one card per drawing
           (original, copy 1, ...); cleared and redrawn for the next prompt.
  vote   - every chain as ONE album card in a grid. The album is a Cloudinary
           composite: the captures padded onto the labelled slots of a
           Pillow-rendered base (album3/4/5.png, picked by `steps`). Everyone
           clicks the funniest; a vote for your own album is discarded; the
           player who drew the winning original scores 2. The host clicks an
           album to move on.

  python3 scripts/photocopy/gen_photocopy.py          # writes both JSONs

Standard kit (tutorial mixVote, play-again vote) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Structure follows
scripts/stitch_up/gen_stitch_up.py.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "stitch_up.json")   # shared creature prompts
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "photocopy.json")
OUT_DESCRIBE = os.path.join(ROOT, "game_jsons", "photocopy_describe.json")
ASSETS_JSON = os.path.join(HERE, "photocopy_assets.json")

STEP_DURATIONS = [60, 45, 30, 20, 15]   # seconds per drawing, by step (original first)
MAX_STEPS = len(STEP_DURATIONS)         # drawings per chain, capped
GLIMPSE_SECONDS = 6
VOTE_SECONDS = 45

CLOUD_PREFIX = "https://res.cloudinary.com/liars-club/image/upload/"
# substring offsets into a capture URL:
#   https://res.cloudinary.com/liars-club/image/upload/v1789869591/drawings/<id>.png
#   ^ 0                                                ^ 51 (50 if http://)  ^ +21 = public id inside drawings/
PID_SKIP = len("v1789869591/") + len("drawings/")     # 21
EXT_LEN = len(".png")

# ---------------------------------------------------------------- palette
BG = "#F4F6F8"        # paper
TEXT = "#1B1F24"      # toner
BORDER = "#00B4D8"    # copier glow
DONE_HIGHLIGHT = "#2ECC71"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
# celebration on the camera of whoever drew a favorite album's original (LottieFiles, see gen_photocopy_media.py)
FAVORITE_ANIMATION = "https://res.cloudinary.com/liars-club/raw/upload/animations/photocopy/favorite.json"
DRAW_COLORS = ["black", "red", "orange", "gold", "green", "aqua", "blue", "purple", "pink", "brown", "coral"]
DRAW_TOOLS = ["pen", "eraser", "circle", "circleFill", "rect", "rectFill", "fill"]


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
    """No scores (Ankit 2026-10-15), so no keep/reset choice: Hot Take's Keep playing / I'M SO DONE."""
    v = json.loads(json.dumps(ref))
    preset = v["payload"]["preset"]
    for k in ("title", "targets", "pollVoteTargetsOptions", "question",
              "backgroundColor", "borderColor", "textColor"):
        preset.pop(k, None)
    v["payload"]["cached"] = {
        "actors": "host",
        "title": "playAgainTitle",
        "question": "playAgainQuestion",
        "targets": "playAgainTargets",
        "pollVoteTargetsOptions": "playAgainOptions",
    }
    v["saveValueInCache"] = svc(("playAgain", S("logicalNOT", X("arg", S(
        "isTargetGotMajority", C("voteResult", "lastActionResult"), P("target", "I'M SO DONE"))))))
    return v


def album_format(assets, steps):
    """Cloudinary template: ($k) = public id (inside drawings/) of drawing k-1,
    padded onto slot k-1 of album<steps>.png (the bottom layer)."""
    geo = assets["_geometry"]
    cw, ch = geo["cell_w"], geo["cell_h"]
    parts = []
    for k, (x, y) in enumerate(geo["albums"][str(steps)]["slots"]):
        parts.append("l_drawings:($%d)/c_pad,w_%d,h_%d,b_white/fl_layer_apply,g_north_west,x_%d,y_%d/"
                     % (k + 1, cw, ch, x, y))
    return CLOUD_PREFIX + "".join(parts) + assets["album%d" % steps]["public_id"] + ".png"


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

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Photocopy!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Photocopy!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Photocopy",
        "tut1Text": "Every round, each player draws a creature from a prompt like <b>a rockstar octopus</b>. Then the drawing goes on a journey: it is passed from player to player, and each one has to <b>copy it from memory</b>.",
        "tut2Header": "The glimpse",
        "tut2Text": "When a drawing reaches you, you get a <b>6-second glimpse</b> of it. Then it vanishes and you redraw what you remember on a blank canvas. You never see the prompt - only the picture.",
        "tut3Header": "The shrinking clock",
        "tut3Text": "The original gets <b>60 seconds</b>. Every copy gets less time than the last - 45, 30, 20, then 15 seconds. Bold, simple shapes survive the trip; fine detail does not.",
        "tut4Header": "The reveal",
        "tut4Text": "When the chains are done, the board shows them one prompt at a time: the prompt, then the original, then each copy in order. Watch a cowboy penguin turn into a traffic cone.",
        "tut5Header": "Pick a favorite",
        "tut5Text": "Then every chain comes back as one album card, and everyone votes for their favorite (you can't pick your own). The favorite gets a celebration. There are no points - everyone drew on every chain, so the reveal is the prize. After every round the host decides whether to keep playing.",
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "roundStartText": "Draw your prompt, then copy whatever you glimpse - from memory. The clock shrinks with every copy!",
        "fmtRoundClip": "Photocopy round ($1)",
        "fmtDrawOriginal": "Draw ($1). Keep it bold and clear - the next artist gets a ($2)-second glimpse of it, then has to copy it from memory. You have ($3) seconds.",
        "fmtDrawCopy": "Photocopy number ($1): redraw the picture you just glimpsed, from memory. No peeking! You have ($2) seconds.",
        "glimpseHeader": "MEMORIZE THIS!",
        "fmtGlimpseText": "Look closely - in ($1) seconds it vanishes and you'll have to redraw it from memory.",
        "fmtChainLabel": "($1). ($2)",
        "voteQuestion": "Vote for your favorite!",
        "fmtGalleryQuestion": "($1), click any album to continue.",
        "fmtRevealNext": "($1), click the prompt card to show the next one.",
        "fmtRevealLast": "($1), click the prompt card to see all the albums and vote.",
        "emptyLabel": "",
        "noVotesHeader": "No votes!",
        "noVotesText": "Nobody voted this round.",
        "fmtMoment": "($1) - photocopied by ($2)",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play another round?",
        "playAgainTargets": ["Keep playing", "I'M SO DONE"],
        "playAgainOptions": {
            "Keep playing": opt(like, "green"),
            "I'M SO DONE": opt(dislike, "red"),
        },
        # images
        "bannerImg": "banner",
        "wallpaperImg": "wallpaper",
        # whiteboard + pacing + Cloudinary plumbing (not player-facing; hoisted so it is tweakable)
        "drawColors": DRAW_COLORS,
        "stepDurations": STEP_DURATIONS,
        "maxSteps": MAX_STEPS,
        "glimpseSeconds": GLIMPSE_SECONDS,
        "fmtAlbum3": album_format(assets, 3),
        "fmtAlbum4": album_format(assets, 4),
        "fmtAlbum5": album_format(assets, 5),
        "missingCaptureUrl": assets["missing"]["secure_url"],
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


def url_pid(url_var, off_var):
    """<id> — the public id inside the drawings/ folder (no extension)."""
    return S("substring", C("text", url_var),
             X("start", S("add", C("arg1", off_var), P("arg2", PID_SKIP))),
             X("end", S("subtract", X("arg1", S("stringLength", C("text", url_var))), P("arg2", EXT_LEN))))


def chain_key(chain_param, step_param):
    """'<chain>_<step>' — the key into the chainUrls dict."""
    return S("formatString", P("format", "($1)_($2)"), chain_param, step_param)


def chain_url(chain_param, step_param):
    return S("getCachedObjectValue", P("objectName", "chainUrls"),
             X("value", chain_key(chain_param, step_param)), C("defaultValue", "missingCaptureUrl"))


def artists_of(index_var):
    """Artists of chain i, in drawing order: players[i], players[i+1], ... (steps of them, mod N)."""
    return S("sublist", C("list", "playersTwice"), C("start", index_var),
             X("end", S("add", C("arg1", index_var), C("arg2", "steps"))))


# ---------------------------------------------------------------- the step loop
def step_loop():
    """[Prepare step (repeat N) -> Draw step (smart parallel N) -> Finish step] as a [] action loop."""
    # chain drawn by player p at step t: (p + N - t) mod N
    chain_expr = S("remainder",
                   X("arg1", S("add", C("arg1", "repeatIndex"),
                               X("arg2", S("subtract", C("arg1", "numPlayers"), C("arg2", "step"))))),
                   C("arg2", "numPlayers"))
    prepare = group("Prepare step", [empty(
        ("prepPlayer", at("players", "repeatIndex")),
        ("prepChain", chain_expr),
        ("prepPrompt", at("roundPrompts", "prepChain")),
        ("prepSeconds", at("stepDurations", "step")),
        ("prepGlimpse", chain_url(C("arg1", "prepChain"), X("arg2", S("dec", C("arg", "step"))))),
        ("prepQuestion", S("ifElse", C("condition", "isOriginal"),
                           X("thenValue", S("formatString", C("format", "fmtDrawOriginal"), C("arg1", "prepPrompt"),
                                            C("arg2", "glimpseSeconds"), C("arg3", "prepSeconds"))),
                           X("elseValue", S("formatString", C("format", "fmtDrawCopy"), C("arg1", "step"),
                                            C("arg2", "prepSeconds"))))),
        ("drawChains", S("append", C("list", "drawChains"), C("element", "prepChain"))),
        ("drawQuestions", S("append", C("list", "drawQuestions"), C("element", "prepQuestion"))),
        ("drawGlimpses", S("append", C("list", "drawGlimpses"), C("element", "prepGlimpse"))),
        ("drawDurations", S("append", C("list", "drawDurations"),
                            X("element", S("ifElse",
                                           X("condition", S("contains", X("list", S("allConnectedUsers")),
                                                            C("element", "prepPlayer"))),
                                           C("thenValue", "prepSeconds"), P("elseValue", 1))))),
    )], repeat={"qnt": cached("numPlayers")})

    me = S("createList", X("arg1", at("players", "spaIndex")))
    glimpse = notif(
        skip=cached("isOriginal"),
        preset={"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reminder"]},
        cached_={"header": "glimpseHeader", "duration": "glimpseSeconds"},
        computed={
            "to": me,
            "playList.0": me,
            "image": at("drawGlimpses", "spaIndex"),
            "text": S("formatString", C("format", "fmtGlimpseText"), C("arg1", "glimpseSeconds")),
        })
    draw = action(
        "createDrawing",
        preset={
            "terminationCondition": "get_all",
            "capture": True,
            "vertical": bool(GEO["vertical"]),
            "private": True,
            "tools": DRAW_TOOLS,
        },
        cached_={"colors": "drawColors"},
        computed={
            "actors": me,
            "question": at("drawQuestions", "spaIndex"),
            "duration": at("drawDurations", "spaIndex"),
        },
        svc_=svc(
            # keyed "<chain>_<step>"; the value is inlined so parallel branches share no scratch var
            ("chainUrls", S("setCachedObjectFieldValue",
                            P("objectName", "chainUrls"),
                            X("fieldName", chain_key(X("arg1", at("drawChains", "spaIndex")), C("arg2", "step"))),
                            X("value", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                         P("value", "url"), C("defaultValue", "missingCaptureUrl"))))),
        ),
    )
    done_highlight = action("highlightPlayers", preset={"color": DONE_HIGHLIGHT},
                            computed={"listOfPlayers": me})
    draw_group = group("Draw step", [glimpse, draw, done_highlight],
                       parallel={"type": "smart", "qnt": cached("numPlayers")})

    finish = group("Finish step", [
        {"key": "removeAllHighlights"},
        empty(
            ("step", S("inc", C("arg", "step"))),
            ("isOriginal", False),
            ("isActionLoop", S("lessThan", C("arg1", "step"), C("arg2", "steps"))),
            ("drawChains", []), ("drawQuestions", []), ("drawGlimpses", []), ("drawDurations", []),
        ),
    ])
    return [prepare, draw_group, finish]


def build_group():
    """Per chain: album composite URL, label, its artists (players[i .. i+steps-1] mod N)."""
    entries = []
    for t in range(MAX_STEPS):
        entries.append(("bUrl%d" % t, chain_url(C("arg1", "repeatIndex"), P("arg2", t))))
    for t in range(MAX_STEPS):
        entries.append(("bOff%d" % t, url_offset("bUrl%d" % t)))
    for t in range(MAX_STEPS):
        entries.append(("bPid%d" % t, url_pid("bUrl%d" % t, "bOff%d" % t)))
    entries += [
        ("albums", S("append", C("list", "albums"),
                     X("element", S("formatString", C("format", "albumFmt"),
                                    *[C("arg%d" % (t + 1), "bPid%d" % t) for t in range(MAX_STEPS)])))),
        ("chainLabels", S("append", C("list", "chainLabels"),
                          X("element", S("formatString", C("format", "fmtChainLabel"),
                                         X("arg1", S("inc", C("arg", "repeatIndex"))),
                                         X("arg2", at("roundPrompts", "repeatIndex")))))),
    ]
    return group("Build albums", [empty(*entries)], repeat={"qnt": cached("numPlayers")})


# ---------------------------------------------------------------- the board
# Ankit, 2026-10-15 (built to stay readable at 12 players; no scoring):
#   REVEAL - one prompt at a time: the widget shows only that chain - a PROMPT card (the text), then one card
#            per drawing (original, copy 1, ...) labelled with who drew it. The host clicks the prompt card
#            (untimed) to clear the board and redraw it for the next prompt.
#   VOTE   - every chain as ONE card: its Cloudinary album composite (all of the chain's drawings in one
#            image), in a grid. Each player votes in their own parallel branch whose clickable decks leave out
#            their own album (Caption Contraption's pattern), so self-votes are impossible. The most-voted
#            album(s) light up and whoever drew the original gets a celebration - no points.
MAX_PLAYERS = 12
CARD_RATIO = "0.77"                      # portrait, as Caption Contraption's drawing cards (4:5 vertical canvas)
WIN_HIGHLIGHT = "#F6C44A"
CARD_DELAY = 0.4                         # between cards while a chain fills in
SLOT_DECKS = ["slot_%d" % t for t in range(MAX_STEPS + 1)]      # the reveal grid: prompt card + drawings
ALBUM_DECKS = ["album_%d" % i for i in range(MAX_PLAYERS)]       # the vote grid
PROMPT_CARD = {"ratio": float(CARD_RATIO), "fontHeightPercentage": 9, "background": TEXT, "textColor": "#FFFFFF",
               "enlargeOnHover": True}


def steps_for(n):
    return max(1, min(n - 1, MAX_STEPS))


def reveal_dims(cards):
    """Prompt card + drawings, a few rows rather than one long row (Ankit): 2x2 up to 4 cards, 2x3 up to 6,
    2x4 up to 8, 3x4 beyond. Chains are capped at MAX_STEPS drawings, so 2x3 is the largest that occurs."""
    return [2, 2] if cards <= 4 else [2, 3] if cards <= 6 else [2, 4] if cards <= 8 else [3, 4]


def album_ratio(n):
    a = GEO["albums"][str(steps_for(n))] if str(steps_for(n)) in GEO["albums"] else GEO["albums"]["3"]
    return "%.2f" % (a["width"] / a["height"])


def album_dims(n):
    """Portrait albums (3-4 drawings, n <= 5) sit in one row; the near-square 5-drawing albums in 3-4 columns."""
    if steps_for(n) < 5:
        return [1, n]
    cols = 3 if n <= 9 else 4
    return [-(-n // cols), cols]


def board_tables():
    """Per player count n (string keys, read with getObjectField(obj, numPlayers))."""
    ns = range(1, MAX_PLAYERS + 1)
    return [
        ("slotDecksByN", {str(n): SLOT_DECKS[:steps_for(n) + 1] for n in ns}),
        ("slotDimsByN", {str(n): reveal_dims(steps_for(n) + 1) for n in ns}),
        ("albumDecksByN", {str(n): ALBUM_DECKS[:n] for n in ns}),
        ("albumDimsByN", {str(n): album_dims(n) for n in ns}),
        # album composite shape: 2x2 portrait cells for 3-4 drawings (~0.79), 2x3 for 5 (~1.18)
        ("albumRatioByN", {str(n): album_ratio(n) for n in ns}),
    ]


def by_n(table):
    return S("getObjectField", C("obj", table), C("field", "numPlayers"))


def board_setup_actions():
    return [action("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                                 "enlargeOnHover": True}) for d in SLOT_DECKS + ALBUM_DECKS] + [
        action("createCustomDeck", preset={"name": "boardDiscard", "public": True, "counter": False})]


def reveal_loop():
    """[Reveal setup -> Reveal cards (repeat steps) -> Reveal clear] as a [] action loop, once per chain."""
    start = group("Reveal start", [
        empty(
            ("revealChain", 0),
            ("slotDecks", by_n("slotDecksByN")),
            ("albumDecks", by_n("albumDecksByN")),
            ("albumRatio", by_n("albumRatioByN")),
        ),
        action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 55}),
    ])
    setup = group("Reveal setup", [
        action("createGenericCardWidget",
               preset={"ratio": CARD_RATIO, "textColor": "black", "backgroundImage": GALLERY_BG},
               cached_={"decks": "slotDecks"},
               computed={"dimensions": by_n("slotDimsByN")}),
        # the prompt itself, as a readable card (a label would truncate it)
        empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reveal"]},
                       "cached": {"playList.0": "players"}}),
        action("setDeckLabel", preset={"deck": SLOT_DECKS[0]}, cached_={"label": "emptyLabel"}),
        action("createCard", preset=dict(PROMPT_CARD, deck=SLOT_DECKS[0]),
               computed={"cardText": at("roundPrompts", "revealChain")}),
        empty(payload={"preset": {"delay": CARD_DELAY}}),
    ])
    pick = empty(
        ("rDeck", S("selectElement", C("list", "slotDecks"), X("index", S("inc", C("arg", "repeatIndex"))))),
        ("rImage", chain_url(C("arg1", "revealChain"), C("arg2", "repeatIndex"))),
        # who drew it: chain i, step t was drawn by players[i + t] (step 0 = the one who saw the prompt)
        ("rLabel", S("getPlayerNameById",
                     X("id", S("selectElement", C("list", "playersTwice"),
                               X("index", S("add", C("arg1", "revealChain"), C("arg2", "repeatIndex"))))))),
    )
    label = action("setDeckLabel", cached_={"deck": "rDeck", "label": "rLabel"})
    card = action("createCard", preset={"ratio": float(CARD_RATIO), "background": "white", "enlargeOnHover": True},
                  cached_={"deck": "rDeck", "cardImage": "rImage"})
    beat = empty(payload={"preset": {"delay": CARD_DELAY}})
    cards = group("Reveal cards", [pick, label, card, beat], repeat={"qnt": cached("steps")})
    clear = group("Reveal clear", [
        # untimed: the host clicks the prompt card when everyone has had a look
        empty(("rLast", S("equals", X("arg1", S("inc", C("arg", "revealChain"))), C("arg2", "numPlayers")))),
        action("selectCentralWidgetDeck",
               preset={"pulse": True, "decks": [SLOT_DECKS[0]], "defaultSelect": SLOT_DECKS[0]},
               cached_={"actors": "host"},
               computed={"question": S("formatString",
                                       X("format", S("ifElse", C("condition", "rLast"),
                                                     C("thenValue", "fmtRevealLast"), C("elseValue", "fmtRevealNext"))),
                                       X("arg1", S("getPlayerNameById", C("id", "host.0"))))}),
        action("moveCards", preset={"type": "deck", "to": "boardDiscard"}, cached_={"from": "slotDecks"}),
        action("removeWidget", preset={"id": "GenericCardWidget"}),
        empty(
            ("revealChain", S("inc", C("arg", "revealChain"))),
            ("isActionLoop", S("lessThan", C("arg1", "revealChain"), C("arg2", "numPlayers"))),
        ),
    ])
    return [start, [setup, cards, clear]]


def album_board_groups():
    show = group("Album board", [
        action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 60}),
        action("createGenericCardWidget",
               preset={"textColor": "black", "backgroundImage": GALLERY_BG},
               cached_={"decks": "albumDecks", "ratio": "albumRatio"},
               computed={"dimensions": by_n("albumDimsByN")}),
        action("setDeckLabels", cached_={"decks": "albumDecks", "labels": "chainLabels"}),
    ])
    place = group("Album cards", [
        empty(("galDeck", at("albumDecks", "repeatIndex")), ("galImage", at("albums", "repeatIndex"))),
        action("createCard", preset={"background": "white", "enlargeOnHover": True},
               cached_={"deck": "galDeck", "cardImage": "galImage", "ratio": "albumRatio"}),
        empty(payload={"preset": {"delay": 0.2}}),
    ], repeat={"qnt": cached("numPlayers")})
    return [show, place]


def vote_group():
    """One branch per player (smart parallel). Album i holds the chain player i started, so player i's
    clickable decks are albumDecks minus index spaIndex. Each branch merges its {userId: deck} result into
    voteResult inline - no shared scratch variable between branches."""
    me = S("createList", X("arg1", at("players", "spaIndex")))
    vote = action(
        "selectCentralWidgetDeck",
        preset={"duration": VOTE_SECONDS, "pulse": False, "sounds.waitForSoundEnd": False,
                "sounds.list": ["soundboard.reminder"]},
        cached_={"question": "voteQuestion"},
        computed={
            "actors": me,
            "playList.0": me,
            "decks": S("removeElement", C("list", "albumDecks"), C("index", "spaIndex")),
        },
        svc_=svc(("voteResult", S("setCachedObjectFieldsValues", P("objectName", "voteResult"),
                                  X("fieldsNames", S("getObjectKeys", C("obj", "lastActionResult"))),
                                  X("values", S("getObjectValues", C("obj", "lastActionResult")))))),
    )
    return group("Vote", [vote], parallel={"type": "smart", "qnt": cached("numPlayers")})


def tally_groups():
    # each voter's click -> +1 for that album (own albums were never clickable)
    ballots = group("Count ballots", [empty(
        ("vChoice", S("getCachedObjectValue", P("objectName", "voteResult"), X("value", at("players", "repeatIndex")),
                      P("defaultValue", "none"))),
        ("voteCount", S("setCachedObjectFieldValue", P("objectName", "voteCount"), C("fieldName", "vChoice"),
                        X("value", S("inc", X("arg", S("getCachedObjectValue", P("objectName", "voteCount"),
                                                       C("value", "vChoice"), P("defaultValue", 0))))))),
    )], repeat={"qnt": cached("numPlayers")})

    per_album = group("Votes per album", [empty(
        ("chainVotes", S("append", C("list", "chainVotes"),
                         X("element", S("getCachedObjectValue", P("objectName", "voteCount"),
                                        X("value", at("albumDecks", "repeatIndex")), P("defaultValue", 0))))),
    )], repeat={"qnt": cached("numPlayers")})

    count = group("Count votes", [empty(
        ("maxVotes", S("maxValue", C("list", "chainVotes"))),
        ("noVotes", S("equals", C("arg1", "maxVotes"), P("arg2", 0))),
        ("winDecks", []),
        ("winStarters", []),
    )])

    pick = empty(
        ("aVotes", at("chainVotes", "repeatIndex")),
        ("aWin", S("logicalAND", X("arg1", S("equals", C("arg1", "aVotes"), C("arg2", "maxVotes"))),
                   X("arg2", S("greaterThan", C("arg1", "maxVotes"), P("arg2", 0))))),
        ("aStarter", S("createList", X("arg1", at("players", "repeatIndex")))),
        ("aArtists", artists_of("repeatIndex")),
        ("aLabel", at("chainLabels", "repeatIndex")),
        ("aAlbum", at("albums", "repeatIndex")),
        ("aNames", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "aArtists"))),
                     P("readable", True))),
    )
    not_win = NOT("aWin")
    # collect every favorite first (ties included), so they are celebrated together, not one by one
    collect = empty(
        ("winDecks", S("ifElse", C("condition", "aWin"),
                       X("thenValue", S("append", C("list", "winDecks"), X("element", at("albumDecks", "repeatIndex")))),
                       C("elseValue", "winDecks"))),
        ("winStarters", S("ifElse", C("condition", "aWin"),
                          X("thenValue", S("append", C("list", "winStarters"), X("element", at("players", "repeatIndex")))),
                          C("elseValue", "winStarters"))),
    )
    moment = action("createMoment", skip=not_win,
                    cached_={"list1": "aArtists", "list2": "aArtists", "mediaUrl": "aAlbum"},
                    computed={"description": S("formatString", C("format", "fmtMoment"),
                                               C("arg1", "aLabel"), C("arg2", "aNames"))})
    find = group("Find favorites", [pick, collect, moment], repeat={"qnt": cached("numPlayers")})

    # all at once: every favorite album lights up, ONE sound, then ONE animation on every original artist's camera
    celebrate = group("Celebrate favorites", [
        action("highlightDecks", preset={"color": WIN_HIGHLIGHT}, cached_={"decks": "winDecks"}),
        empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
                       "cached": {"playList.0": "players"}}),
        # delay = the success sound's length (0.84 s), rounded and clamped to 1-3 s (feedback-animatebox-inline-delay)
        action("animateBox", preset={"animation": "favorite", "delay": 1}, cached_={"userIds": "winStarters"}),
    ], skipCondition=[cached("noVotes")])

    no_votes = group("No votes", [
        notif(preset={"duration": 5}, cached_={"to": "players", "header": "noVotesHeader", "text": "noVotesText"}),
    ], skipCondition=[NOT("noVotes")])
    return [ballots, per_album, count, find, celebrate, no_votes, board_advance_group()]


def board_advance_group():
    return group("Board advance", [
        action("selectCentralWidgetDeck",
               preset={"pulse": False},   # untimed: the host moves on when the group is ready
               cached_={"actors": "host", "decks": "albumDecks", "defaultSelect": "albumDecks.0"},
               computed={"question": S("formatString", C("format", "fmtGalleryQuestion"),
                                       X("arg1", S("getPlayerNameById", C("id", "host.0"))))}),
        {"key": "removeAllHighlightDecks"},
        action("moveCards", preset={"type": "deck", "to": "boardDiscard"}, cached_={"from": "albumDecks"}),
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
        "minPlayers": 4,
        "maxPlayers": 12,
        "preferredPlayersQnt": [6, 7, 8],
        "timePerRound": 6,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone draws.",
                    "color": "#00B4D8", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Artist",
                          "description": "Draw a creature, then photocopy other people's drawings from memory.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "an "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "soundboard": {"default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
        }},
        # played on the camera of whoever drew a favorite album's original
        "animations": {"favorite": FAVORITE_ANIMATION},
        "images": {
            "banner": {"url": assets["banner"]["url"]},
            "wallpaper": {"url": assets["wallpaper"]["url"]},
        },
        "strings": {"Default": build_strings(bank, assets)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    layout = action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})

    per_round_lists = [
        ("drawChains", []), ("drawQuestions", []), ("drawGlimpses", []), ("drawDurations", []),
        ("albums", []), ("chainLabels", []), ("chainVotes", []), ("voteCount", {}), ("voteResult", {}),
    ]

    before = [
        action("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("playAgain", True),
            ("roundNumber", 0),
            *board_tables(),
            ("slotDecks", []), ("albumDecks", []), ("albumRatio", "1.48"), ("revealChain", 0),
            ("unusedPrompts", cached("promptBank")),
            ("chainUrls", {}),
            ("step", 0),
            ("isOriginal", True),
            *per_round_lists,
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": S("formatString", C("format", "fmtTeachMoment"),
                                  X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        *board_setup_actions(),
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
            # drawings per chain: min(N - 1, maxSteps) — at least one player is off every chain
            ("steps", S("minValue", X("list", S("createList", X("arg1", S("dec", C("arg", "numPlayers"))),
                                                   C("arg2", "maxSteps"))))),
            ("albumFmt", S("ifElse", X("condition", S("equals", C("arg1", "steps"), P("arg2", 3))),
                           C("thenValue", "fmtAlbum3"),
                           X("elseValue", S("ifElse", X("condition", S("equals", C("arg1", "steps"), P("arg2", 4))),
                                            C("thenValue", "fmtAlbum4"), C("elseValue", "fmtAlbum5"))))),
            ("playersTwice", S("concat", C("list1", "players"), C("list2", "players"))),
            # refill from the pristine bank when fewer than numPlayers prompts are left
            ("promptPool", S("shuffleList", X("list", S("ifElse",
                X("condition", S("lessThan", X("arg1", length("unusedPrompts")), C("arg2", "numPlayers"))),
                C("thenValue", "promptBank"), C("elseValue", "unusedPrompts"))))),
            ("promptPoolSize", length("promptPool")),
            ("roundPrompts", S("sublist", C("list", "promptPool"), P("start", 0), C("end", "numPlayers"))),
            ("unusedPrompts", S("sublist", C("list", "promptPool"), C("start", "numPlayers"), C("end", "promptPoolSize"))),
            ("chainUrls", {}),
            ("step", 0),
            ("isOriginal", True),
            *per_round_lists,
        ),
        action("startClip", computed={"title": S("formatString", C("format", "fmtRoundClip"), C("arg1", "roundNumber"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "text": "roundStartText"},
              computed={"header": S("formatString", C("format", "fmtRoundHeader"), C("arg1", "roundNumber"))}),
    ])

    # no scoring at all (Ankit 2026-10-15): every player drew on every chain, so the vote only celebrates
    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)
    end_clip = group("End clip", [{"key": "endClip"}])
    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, first_layout, round_setup, step_loop()]
    loop += [build_group(), *reveal_loop()] + album_board_groups() + [vote_group()] + tally_groups()
    loop += [end_game, end_clip, change_players]

    roster = [("players", S("allPlayers")), ("numPlayers", length("players"))]
    spec_to_player = [
        empty(("newPlayer", cached("waitingSpectator")), *roster),
        action("setRole", preset={"roleId": "player"}, cached_={"playerId": "newPlayer"}),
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
        # Hot Take's no-score ending: the host ends it, nobody is crowned
        "playersWinCondition": {
            "gameOverCondition": NOT("playAgain"),
            "winners": S("getPlayerNamesByIds", X("ids", S("getPlayersWithMaxScore"))),
        },
        "postGameActions": [{"key": "endClip"}],
    }


def build_describe(assets):
    return {
        "name": "Photocopy",
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",  # cards: the drawing board
        "banner": assets["banner"]["url"],
        "description": {
            "summary": "Copy a drawing from a quick glimpse, with less time each hop. Then vote for your favorite chain.",
            "description_title": "Photocopy Overview",
            "# Players": "4-12",
            "players": "4-12",
            "Duration": "6 mins/round",
        },
        "rules": [
            {"name": "Basic Rules", "icon": "icon.png", "content": [
                {"title": "Draw the original",
                 "text": "Every round, each player gets a creature prompt like 'a rockstar octopus' and draws it in 60 seconds. Keep it bold and clear: the next artist only gets a glimpse of it."},
                {"title": "The glimpse",
                 "text": "Each drawing is passed to the next player, who sees it for 6 seconds. Then it vanishes and they redraw it from memory on a blank canvas. Copiers never see the prompt, only the picture."},
                {"title": "The shrinking clock",
                 "text": "Every copy gets less time than the last: 45, 30, 20, then 15 seconds. A chain has up to 5 drawings (fewer with 4 or 5 players), and each player draws once on each chain they visit."},
                {"title": "The reveal",
                 "text": "When the chains are done, the board shows them one prompt at a time: a card with the prompt, then the original, then each copy in order, each labeled with who drew it. The host clicks the prompt card to move on to the next one."},
                {"title": "Pick a favorite",
                 "text": "Then every chain comes back as one album card holding all of its drawings, and everyone has 45 seconds to vote for their favorite. You can't vote for your own album (the one whose original you drew). The most-voted album lights up, and whoever drew its original gets a celebration. Tied albums all get one."},
            ]},
            {"name": "Win Conditions", "icon": "icon.png", "content": [
                {"title": "No points",
                 "text": "Photocopy has no scores and no winner: everyone draws on every chain, so the reveal is the prize. After every round the host chooses whether to keep playing."},
            ]},
        ],
        "tags": ["drawing game", "creativity", "new"],
    }


def main():
    global GEO
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/photocopy/gen_photocopy_images.py first (needs %s)" % ASSETS_JSON)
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
