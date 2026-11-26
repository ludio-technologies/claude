#!/usr/bin/env python3
"""Generate game_jsons/same_prompt.json (+ same_prompt_describe.json) — Who Drew That?
(formerly "Same Prompt"; file names kept), a retheme of Gartic Phone's
Icebreaker mode. 3–8 players.

Round: ONE prompt for everyone ("Draw your go-to comfort food"). Every player
draws their own answer on a private portrait whiteboard (createDrawing, smart
parallel, capture, 75 s). Then the drawings come up one at a time in a
shuffled order WITHOUT the artist's name, as the image of a `target_point`
createVote ("Whose drawing is this?", 20 s, actors = everyone - the artist too, so they are not given away; their own vote is ignored -
targets = all players). When it closes the artist is revealed with a 6-s card.
Every correct guesser +1; the artist +1 per person who guessed them. A
createMoment records the most recognisable answer of the round. (The >8-player
favourite-vote mode was dropped on Ankit's review, 2026-09-27.)

Every ROUNDS_PER_VOTE rounds, the Emeralds play-again host vote. Prompts are drawn from
strings.Default.promptBank (never written) through the consumable
`unusedPrompts`, refilled when empty.

  python3 scripts/same_prompt/gen_same_prompt.py          # writes both JSONs

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Structure follows
scripts/stitch_up/gen_stitch_up.py (the wave-1 template).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "same_prompt.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "same_prompt.json")
OUT_DESCRIBE = os.path.join(ROOT, "game_jsons", "same_prompt_describe.json")
ASSETS_JSON = os.path.join(HERE, "same_prompt_assets.json")

DRAW_SECONDS = 75
SUBMIT_NOTE_SECONDS = 5    # "got it" confirmation to the drawer
GUESS_SECONDS = 20         # per drawing, match mode
MAX_PLAYERS = 8
ROUNDS_PER_VOTE = 3        # the host's play-again vote comes every 3 rounds
GAME_NAME = "Who Drew That?"         # renamed from "Who Drew?" (Ankit 2026-10-05)
GALLERY_RATIO = 0.8        # the portrait 4:5 whiteboard
GALLERY_DECKS = ["gallery_%d" % i for i in range(8)]
GALLERY_BG = "https://res.cloudinary.com/liars-club/image/upload/images/zee_games/same_prompt/wallpaper.jpg"


def gallery_dims(n):
    """[rows, cols]: one row up to 4 drawings, then two rows of up to 4."""
    return [1, n] if n <= 4 else [2, -(-n // 2)]

# ---------------------------------------------------------------- palette
BG = "#EEF3FF"        # pale periwinkle
TEXT = "#1E2A44"      # navy ink
BORDER = "#5E60CE"    # indigo
DONE_HIGHLIGHT = "#2ECC71"
ARTIST_HIGHLIGHT = "#5E60CE"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
DRAW_COLORS = ["black", "red", "orange", "gold", "green", "aqua", "blue", "purple", "pink", "brown", "coral"]
DRAW_TOOLS = ["pen", "eraser", "circle", "circleFill", "rect", "rectFill"]
MUSIC = ["soundboard.music_1", "soundboard.music_2", "soundboard.music_3"]   # Definitely's drawing/writing tracks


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


def one(var):
    """createList(cached var) — a single id wrapped as a list."""
    return S("createList", C("arg1", var))


def name_of(var):
    return S("getPlayerNameById", C("id", var))


def drawing_of(player_var):
    return S("getCachedObjectValue", P("objectName", "drawingUrls"), C("value", player_var),
             C("defaultValue", "blankDrawingUrl"))


def voters_for(dict_name, target_var):
    """answersVoters[target] minus the target themself (defensive)."""
    return S("listsSubtract",
             X("list1", S("getCachedObjectValue", P("objectName", dict_name), C("value", target_var),
                          P("defaultValue", []))),
             X("list2", one(target_var)))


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


def GT(var, n):
    return S("greaterThan", C("arg1", var), P("arg2", n))


def EQ0(var):
    return S("equals", C("arg1", var), P("arg2", 0))


# ---------------------------------------------------------------- content bank
def load_bank(path):
    doc = json.load(open(path))
    items = doc["items"] if isinstance(doc, dict) else doc
    out, seen = [], set()
    for it in items:
        p = (it["prompt"] if isinstance(it, dict) else it).strip()
        # parentheses collide with formatString's ($n) placeholders: rewrite "x (y)" as "x - y"
        if "(" in p:
            fixed = p.replace(" (", " - ").replace("(", "").replace(")", "")
            print("  paren rewrite: %r -> %r" % (p, fixed))
            p = fixed
        if '"' in p:
            raise SystemExit("prompt %r contains a double quote (breaks JSON/formatString)" % p)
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
        "welcomeHeader": "Welcome to %s" % GAME_NAME,
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play %s" % GAME_NAME,
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": GAME_NAME,
        "tut1Text": "Every round there is one question for everyone - something like <b>Draw your go-to comfort food</b>. You each get a private whiteboard and <b>75 seconds</b> to draw your own answer. Hit <b>Submit</b> when you're done.",
        "tut2Header": "Who drew it?",
        "tut2Text": "The drawings come up one at a time <b>without a name</b>. Click on the player you think drew it - you have 20 seconds. Nobody is told who drew what until the end of the round, when every drawing goes up with its artist's name.",
        "tut3Header": "Scoring",
        "tut3Text": "Guess right and your box lights up with <b>1 point</b> - quietly, so keep track of your hits to narrow down the last few. Artists get <b>1 point for each person</b> who recognized them, added when the drawings are revealed. So draw like yourself!",
        "tut4Header": "Rounds",
        "tut4Text": "Every round has a new prompt. After every %d rounds the host decides whether to keep playing. Most points wins - but really, it's about seeing what everyone drew." % ROUNDS_PER_VOTE,
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "fmtRoundStartText": "The prompt: <b>($1)</b><br/>Everyone draws their own answer - 75 seconds!",
        "fmtRoundClip": GAME_NAME + " round ($1)",
        "fmtDrawQuestion": "($1) - draw YOUR answer, then hit Submit.",
        "submittedHeader": "Got it!",
        "submittedText": "This is your answer. Hang tight while the others finish drawing.",
        # match mode
        "guessTitle": "Whose drawing?",
        # the round's prompt under each drawing (players asked, 2026-10-19)
        "fmtGuessQuestion": "($1). Whose drawing is this? Click on the player you think drew it.",
        "fmtGalleryQuestion": "($2). Everyone's drawings! ($1), click any drawing to continue.",
        "fmtMatchMoment": "($1) drew the most recognisable answer to: ($2)",
        # play again + post game
        "playAgainTitle": "PLAY AGAIN?",
        "playAgainQuestion": "Would you like to play %d more rounds?" % ROUNDS_PER_VOTE,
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
        # whiteboard plumbing (not player-facing, hoisted so it is tweakable)
        "drawColors": DRAW_COLORS,
        "blankDrawingUrl": assets["blank"]["url"],
        # content
        "promptBank": bank,
    }


# ---------------------------------------------------------------- game loop pieces
def draw_groups():
    """Prepare (sequential repeat) -> Draw (smart parallel) -> Finish."""
    # spaIndex-aligned lists, precomputed sequentially so the parallel branches share no scratch var
    prepare = group("Prepare drawing", [empty(
        ("prepPlayer", at("players", "repeatIndex")),
        ("drawActors", S("append", C("list", "drawActors"), X("element", one("prepPlayer")))),
        ("drawDurations", S("append", C("list", "drawDurations"),
                            X("element", S("ifElse",
                                           X("condition", S("contains", X("list", S("allConnectedUsers")),
                                                            C("element", "prepPlayer"))),
                                           P("thenValue", DRAW_SECONDS), P("elseValue", 1))))),
    )], repeat={"qnt": cached("numPlayers")})

    me = at("drawActors", "spaIndex")
    draw = action(
        "createDrawing",
        preset={
            "terminationCondition": "get_all",
            "capture": True,
            "vertical": True,
            "private": True,
            "tools": DRAW_TOOLS,
            "sounds.waitForSoundEnd": False,
        },
        cached_={"colors": "drawColors", "question": "drawQuestion"},
        computed={
            "sounds.list": S("createList", P("arg1", "soundboard.reminder"), C("arg2", "drawMusic")),
            "actors": me,
            "playList.0": me,     # .0 plays every sound in the list (reminder + music); .1 only the first
            "duration": at("drawDurations", "spaIndex"),
        },
        svc_=svc(
            # keyed by player id; the value is inlined so parallel branches share no scratch var
            ("drawingUrls", S("setCachedObjectFieldValue",
                              P("objectName", "drawingUrls"),
                              X("fieldName", at("players", "spaIndex")),
                              X("value", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                           P("value", "url"), C("defaultValue", "blankDrawingUrl"))))),
        ),
    )
    done_highlight = action("highlightPlayers", preset={"color": DONE_HIGHLIGHT},
                            computed={"listOfPlayers": me})
    confirm = notif(
        preset={"duration": SUBMIT_NOTE_SECONDS},
        cached_={"header": "submittedHeader", "text": "submittedText"},
        computed={
            "to": me,
            "image": S("getCachedObjectValue", P("objectName", "drawingUrls"),
                       X("value", at("players", "spaIndex")), C("defaultValue", "blankDrawingUrl")),
        })
    draw_group = group("Draw", [draw, done_highlight, confirm],
                       parallel={"type": "smart", "qnt": cached("numPlayers")})

    finish = group("Finish drawing", [
        {"key": "removeAllHighlights"},
        empty(("drawActors", []), ("drawDurations", [])),
    ])
    return [prepare, draw_group, finish]


def match_groups():
    """One target vote per drawing (shuffled, anonymous). Nobody is told who drew
    it: correct guessers get the animation and +1, and the artist's points (+1 per
    correct guesser) are held in artistPoints until the gallery, because a score
    moving mid-round would give the artist away."""
    pick = empty(
        ("gArtist", at("revealOrder", "repeatIndex")),
        ("gArtistList", one("gArtist")),
        ("gUrl", drawing_of("gArtist")),
    )
    vote = action(
        "createVote",
        preset={
            "type": "target_point",
            "terminationCondition": "get_all_votes",
            # fully anonymous, as Clash on Baker Street's mission vote: no live
            # results and no reveal, or players could work out who guessed whom
            "showResultInRealTime": False,
            "showResultDuration": 0,
            "revealResults": False,
            "showResultDelay": 0,
            "duration": GUESS_SECONDS,
            "oneClick": True,
            "allowRevoting": True,
            "sounds.waitForSoundEnd": False,
            "sounds.list": ["soundboard.reminder"],
        },
        cached_={"actors": "players", "targets": "players", "image": "gUrl",
                 "title": "guessTitle", "playList.1": "players"},
        computed={"question": S("formatString", C("format", "fmtGuessQuestion"), C("arg1", "roundPrompt"))},
        svc_=svc(
            ("guessVoters", cached("lastActionResult.answersVoters")),
            ("gCorrect", voters_for("guessVoters", "gArtist")),
            ("gNum", length("gCorrect")),
            ("gAny", GT("gNum", 0)),
            ("artistPoints", S("setCachedObjectFieldValue", P("objectName", "artistPoints"),
                               C("fieldName", "gArtist"), C("value", "gNum"))),
            # most recognisable answer of the round (boolean-flag update pattern)
            ("gIsBest", S("greaterThan", C("arg1", "gNum"), C("arg2", "bestCount"))),
            ("bestArtist", S("ifElse", C("condition", "gIsBest"), C("thenValue", "gArtist"), C("elseValue", "bestArtist"))),
            ("bestCount", S("ifElse", C("condition", "gIsBest"), C("thenValue", "gNum"), C("elseValue", "bestCount"))),
            ("bestCorrect", S("ifElse", C("condition", "gIsBest"), C("thenValue", "gCorrect"), C("elseValue", "bestCorrect"))),
        ),
    )
    not_any = NOT("gAny")
    award = update_score([score_entry(C("arg1", "gCorrect"), "delta", P("arg2", 1))], skip=not_any)
    cheer = empty(skip=not_any, payload={"preset": {"sounds.waitForSoundEnd": False,
                                                    "sounds.list": ["soundboard.success"]},
                                         "cached": {"playList.0": "gCorrect"}})
    animate = action("animateBox", preset={"animation": "winner", "delay": 1}, cached_={"userIds": "gCorrect"},
                     skip=not_any)
    guess = group("Guess the artist", [pick, vote, award, cheer, animate],
                  repeat={"qnt": cached("numPlayers")})

    moment = group("Match moment", [
        empty(
            ("mArtistList", one("bestArtist")),
            ("mUrl", drawing_of("bestArtist")),
            ("mText", S("formatString", C("format", "fmtMatchMoment"),
                        X("arg1", name_of("bestArtist")), C("arg2", "roundPrompt"))),
        ),
        action("createMoment",
               cached_={"list1": "mArtistList", "list2": "bestCorrect", "mediaUrl": "mUrl", "description": "mText"}),
    ], skipCondition=[EQ0("bestCount")])
    return [guess, moment]


def gallery_groups():
    """All of the round's drawings at once on the central widget, one deck per
    player labelled with their name (the Caption Contraption / Frantic ending).
    The host clicks any drawing to move on."""
    show = group("Gallery board", [
        empty(("galleryDecks", S("sublist", C("list", "allGalleryDecks"), P("start", 0), C("end", "numPlayers")))),
        action("createGenericCardWidget",
               preset={"ratio": str(GALLERY_RATIO), "textColor": "black", "backgroundImage": GALLERY_BG},
               cached_={"decks": "galleryDecks"},
               computed={"dimensions": S("getObjectField", C("obj", "galleryDims"), C("field", "numPlayers"))}),
        action("setDeckLabels", cached_={"decks": "galleryDecks"},
               computed={"labels": S("getPlayerNamesByIds", C("ids", "players"))}),
    ])
    place = group("Gallery cards", [
        empty(("galPlayer", at("players", "repeatIndex")),
              ("galDeck", at("galleryDecks", "repeatIndex")),
              ("galUrl", drawing_of("galPlayer"))),
        empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.place"]},
                       "cached": {"playList.0": "players"}}),
        action("createCard", preset={"ratio": GALLERY_RATIO, "background": "white", "enlargeOnHover": True},
               cached_={"deck": "galDeck", "cardImage": "galUrl"}),
        # the artist's held points: +1 for each player who recognised their drawing
        empty(("galPoints", S("getCachedObjectValue", P("objectName", "artistPoints"), C("value", "galPlayer"),
                              P("defaultValue", 0)))),
        update_score([score_entry(X("arg1", one("galPlayer")), "delta", C("arg2", "galPoints"))],
                     skip=EQ0("galPoints")),
        empty(payload={"preset": {"delay": 0.4}}),
    ], repeat={"qnt": cached("numPlayers")})
    advance = group("Gallery advance", [
        action("selectCentralWidgetDeck",
               preset={"pulse": False},   # untimed: the host moves on when the group is ready
               cached_={"actors": "host", "decks": "galleryDecks", "defaultSelect": "galleryDecks.0"},
               computed={"question": S("formatString", C("format", "fmtGalleryQuestion"),
                                       X("arg1", name_of("host.0")), C("arg2", "roundPrompt"))}),
        action("moveCards", preset={"type": "deck", "to": "galleryDiscard"}, cached_={"from": "galleryDecks"}),
        action("removeWidget", preset={"id": "GenericCardWidget"}),
    ])
    return [show, place, advance]


# ---------------------------------------------------------------- assembly
def build_game(bank, assets, kit):
    mix, play_again_ref, post_ref = kit

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 3,
        "maxPlayers": MAX_PLAYERS,
        "preferredPlayersQnt": [5, 6, 8],
        "timePerRound": 4,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone draws.",
                    "color": "#4EC1D0", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Artist",
                          "description": "Draw your own answer to the prompt.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "an "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "soundboard": {"default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            # each drawing landing in the end-of-round gallery (was never defined: "place not found in the
            # soundboard" on prod, 2026-10-05) - the CC0 card slide Jack in the Box uses for a draw
            "place": "https://res.cloudinary.com/liars-club/video/upload/audio/jack_in_the_box/draw.mp3",
            "music_1": "https://res.cloudinary.com/liars-club/video/upload/audio/soft_indie.mp3",
            "music_2": "https://res.cloudinary.com/liars-club/video/upload/audio/music_2.mp3",
            "music_3": "https://res.cloudinary.com/liars-club/video/upload/audio/music_3.mp3",
        }},
        "animations": {"winner": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json"},
        "images": {
            "banner": {"url": assets["banner"]["url"]},
            "wallpaper": {"url": assets["wallpaper"]["url"]},
            "winner": {"url": WINNER_GIF},
        },
        "strings": {"Default": build_strings(bank, assets)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    layout = action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})

    round_lists = [("drawActors", []), ("drawDurations", []), ("artistPoints", {}),
                   ("bestArtist", ""), ("bestCount", 0), ("bestCorrect", [])]

    before = [
        action("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("roundNumber", 0),
            ("roundsSinceVote", 0),
            ("unusedPrompts", cached("promptBank")),
            ("drawingUrls", {}),
            ("revealOrder", []),
            ("allGalleryDecks", GALLERY_DECKS),
            ("galleryDims", {str(n): gallery_dims(n) for n in range(1, MAX_PLAYERS + 1)}),
            *round_lists,
        ),
        empty(("host", host_snippet)),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": S("formatString", C("format", "fmtTeachMoment"),
                                  X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        *[action("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                             "enlargeOnHover": True})
          for d in GALLERY_DECKS],
        action("createCustomDeck", preset={"name": "galleryDiscard", "public": True, "counter": False}),
        action("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"}),
    ]

    tutorial = group("Tutorial", [
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT("tutorial")])

    first_layout = group("Vertical layout", [layout],
                         skipCondition=[S("greaterThan", C("arg1", "gameLoopIndex"), P("arg2", 0))])

    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("reset", False),
            ("roundsSinceVote", S("inc", C("arg", "roundsSinceVote"))),
            # refill from the pristine bank when no prompts are left
            ("promptPool", S("shuffleList", X("list", S("ifElse",
                X("condition", S("equals", X("arg1", length("unusedPrompts")), P("arg2", 0))),
                C("thenValue", "promptBank"), C("elseValue", "unusedPrompts"))))),
            ("promptPoolSize", length("promptPool")),
            ("roundPrompt", cached("promptPool.0")),
            ("unusedPrompts", S("sublist", C("list", "promptPool"), P("start", 1), C("end", "promptPoolSize"))),
            ("drawQuestion", S("formatString", C("format", "fmtDrawQuestion"), C("arg1", "roundPrompt"))),
            ("drawMusic", S("randomElement", P("list", MUSIC))),
            ("drawingUrls", {}),
            ("revealOrder", S("shuffleList", C("list", "players"))),
            *round_lists,
        ),
        action("startClip", computed={"title": S("formatString", C("format", "fmtRoundClip"), C("arg1", "roundNumber"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players"},
              computed={"header": S("formatString", C("format", "fmtRoundHeader"), C("arg1", "roundNumber")),
                        "text": S("formatString", C("format", "fmtRoundStartText"), C("arg1", "roundPrompt"))}),
    ])

    round_end = group("Round end", [empty(("currentMinScore", S("getMinCurrentScore")))])
    # the host is asked every ROUNDS_PER_VOTE rounds, not every round
    end_game = group("End game?", [
        play_again_vote(play_again_ref),
        empty(("roundsSinceVote", 0)),
    ], checkWinCondition=True,
        skipCondition=[S("lessThan", C("arg1", "roundsSinceVote"), P("arg2", ROUNDS_PER_VOTE))])
    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT("reset")])
    end_clip = group("End clip", [{"key": "endClip"}])
    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, first_layout, round_setup]
    loop += draw_groups()
    loop += match_groups()
    loop += gallery_groups()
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
        "name": GAME_NAME,
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",
        "banner": assets["banner"]["url"],
        "description": {
            "summary": "Everyone draws the same prompt, then guesses who drew what.",
            "description_title": GAME_NAME + " Overview",
            "# Players": "3-%d" % MAX_PLAYERS,
            "players": "3-%d" % MAX_PLAYERS,
            "Duration": "4 mins/round",
        },
        "rules": [
            {"name": "Basic Rules", "icon": "icon.png", "content": [
                {"title": "One prompt for everyone",
                 "text": "Every round there is a single question, such as 'Draw your go-to comfort food'. Every player gets a private whiteboard and 75 seconds to draw their own answer. Hit Submit when you are done."},
                {"title": "Who drew it?",
                 "text": "The drawings are shown one at a time, in a random order and without the artist's name. Everyone has 20 seconds to click on the player they think drew it - the artist clicks too, so they don't stand out, but their own vote doesn't count. The artist is NOT revealed: if you guessed right, your box lights up and you score, so keep track of your hits to narrow down the last few drawings."},
                {"title": "The gallery",
                 "text": "Once every drawing has been guessed, the whole round's drawings go up on the board together, each labeled with its artist - this is when you find out who drew what. The host clicks any drawing to move on to the next prompt."},
                {"title": "Scoring",
                 "text": "Every correct guess is worth 1 point to the guesser, straight away. The artist gets 1 point for each person who recognized their drawing, added when the gallery reveals who drew what."},
                {"title": "Rounds",
                 "text": "Every round has a new prompt. After every %d rounds the host chooses to keep playing, reset the scores, or end the game." % ROUNDS_PER_VOTE},
            ]},
            {"name": "Win Conditions", "icon": "icon.png", "content": [
                {"title": "Most points",
                 "text": "When the host ends the game, the player with the most points wins. Ties share the win. Honestly, seeing everyone's answers is the prize."},
            ]},
        ],
        "tags": ["drawing game", "icebreaker", "creativity", "new"],   # "new": Ankit, 2026-09-27
    }


def main():
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/same_prompt/gen_same_prompt_images.py first (needs %s)" % ASSETS_JSON)
    assets = json.load(open(ASSETS_JSON))
    bank = load_bank(CONTENT)
    print("bank: %d prompts" % len(bank))
    game = build_game(bank, assets, load_kit())
    # No in-game tutorials since 2026-11-26 (Quick Rules replace them): strip the one this builder makes.
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '../remove_tutorials'))
    from remove_tutorials import strip_tutorial
    game = strip_tutorial(game)
    json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
    open(OUT, "a").write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), "(%d bytes)" % os.path.getsize(OUT))
    json.dump(build_describe(assets), open(OUT_DESCRIBE, "w"), indent=1, ensure_ascii=False)
    open(OUT_DESCRIBE, "a").write("\n")
    print("wrote", os.path.relpath(OUT_DESCRIBE, ROOT))


if __name__ == "__main__":
    main()
