#!/usr/bin/env python3
"""Generate game_jsons/main_event.json (+ main_event_describe.json) — Main Event,
a retheme of Jackbox's Champ'd Up.

Round (N players = N matchups):
  1. Champions   — everyone gets a title ("The Champion of Parallel Parking") and
                   draws its champion (createDrawing, smart parallel, 60 s, capture
                   on, private). The whiteboard background (`defaultImage`) is a
                   split canvas: the title on the LEFT panel, the drawing zone on
                   the RIGHT — so the title stays visible while drawing.
  2. Challengers — champion i (drawn by players[i]) is passed to players[i+1],
                   who sees ONLY the drawing (the right half of the capture,
                   layered into the LEFT panel of their own split canvas — the
                   title never travels) and draws a CHALLENGER on the right.
  3. Face-offs   — one at a time: the title is revealed on the versus board
                   (CHAMPION left, CHALLENGER right, title across the top — one
                   Cloudinary URL), everyone except the two artists votes
                   CHAMPION / CHALLENGER (20 s), the result card names the artists.
                   The winner's artist scores +1 per vote received; ties go to the
                   challenger, and a challenger win adds the +2 underdog bonus.
  4. Blowout     — the widest winning margin of the round gets a card and a
                   createMoment (winner artist x loser artist, the versus board).

Every fighter image is the RIGHT HALF of a whiteboard capture
(`c_crop,w_0.5,h_1.0,g_east` — the `h_1.0` is load-bearing: without it Cloudinary
halves both dimensions). Captures include the defaultImage (Stitch Up / Contour),
which is exactly why the champion's title panel is cropped away before the
challenger sees the drawing. The URL templates live in strings.Default so the
geometry can be tweaked without touching the loop; the titles are pre-encoded for
Cloudinary text layers at build time (`titleBankEnc`), so the game needs no
per-character encoder loop.

  python3 scripts/main_event/gen_main_event.py          # writes both JSONs

Standard kit (tutorial mixVote, play-again vote, postGame winner) is copied from
new_games_2026/templates/{enigma,emeralds}.json — the validator checks those
verbatim (modulo hoisted strings and cosmetic colours). Structure follows
scripts/merch/gen_merch.py and scripts/stitch_up/gen_stitch_up.py.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "main_event.json")
TEMPLATES = os.path.join(ROOT, "new_games_2026", "templates")
OUT = os.path.join(ROOT, "game_jsons", "main_event.json")
OUT_DESCRIBE = os.path.join(ROOT, "game_jsons", "main_event_describe.json")
ASSETS_JSON = os.path.join(HERE, "main_event_assets.json")

DRAW_SECONDS = 60          # per fighter
SUBMIT_NOTE_SECONDS = 4    # "fighter saved" confirmation
PASS_SECONDS = 5           # "pass it on" card between the two drawing phases
REVEAL_SECONDS = 4         # title reveal card before each vote
VOTE_SECONDS = 20          # per face-off vote
RESULT_SECONDS = 6         # per face-off result card
BLOWOUT_SECONDS = 6
UNDERDOG_BONUS = 2
TAG_SECONDS = 30           # artists pick a fighter for the tag-team bout
KEEP_BONUS = 2             # the tag-team winner kept the fighter that just fought
CYCLE_ROUNDS = 2           # gallery + play-again vote every 2 rounds; tag-team bouts in round 2
RESULT_HOLD = 2            # seconds the board stays up after a bout's result
CARD_DELAY = 0.4
FIGHTER_RATIO = "0.83"     # the fighter crop is 400x480
PAIR_RATIO = "1.67"        # the versus board is 1600x960
WIN_HIGHLIGHT = "#F6C44A"
# Bout boards alternate between two deck sets, so a vote that times out with no clicks
# (which leaves the PREVIOUS action's result in lastActionResult) can never be read as
# clicks on the current decks.
TITLE_DECK = "fight_title"
DECKS_A = ["fight_a0", "fight_a1"]       # champion side
DECKS_B = ["fight_b0", "fight_b1"]       # challenger side
BENCH_DECK = "bench_temp"                # staging pile: a card is created here, then dealt to one hand
GALLERY_DECKS = ["gallery_%d" % i for i in range(16)]   # 2 rows x 8 players
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"   # board + hand background
HAND_HEIGHT = 230          # the bench strip while it is in use (increaseHandHeight)
HAND_TUCKED = 5            # while drawing: the strip would eat the canvas

CLOUD_PREFIX = "https://res.cloudinary.com/liars-club/image/upload/"
# substring offsets into a capture URL:
#   https://res.cloudinary.com/liars-club/image/upload/v1789869591/drawings/<id>.png
#   ^ 0                                                ^ 51 (50 if http://)  ^ 72 = off + len("v1789869591/") + len("drawings/")
PID_SKIP = len("v1789869591/") + len("drawings/")     # 21
EXT_LEN = len(".png")

# ---------------------------------------------------------------- palette
BG = "#FFF7E6"        # cream
TEXT = "#1E2140"      # navy ink
BORDER = "#D9432F"    # red
DONE_HIGHLIGHT = "#2ECC71"
STANDARD_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
DRAW_COLORS = ["black", "red", "orange", "gold", "green", "aqua", "blue", "purple", "pink", "brown", "white"]
DRAW_TOOLS = ["pen", "eraser", "circle", "circleFill", "rect", "rectFill", "fill"]

# Percent-encoding for a Cloudinary l_text layer (verified against the live cloud
# by Merch: comma and slash are DOUBLE-encoded, letters/digits/. ! * - _ pass through).
TEXT_LAYER_ENCODE = {
    " ": "%20", ",": "%252C", "/": "%252F", "%": "%25", "?": "%3F", "#": "%23",
    "&": "%26", "+": "%2B", ":": "%3A", "$": "%24", "'": "%27", "\"": "%22",
    "(": "%28", ")": "%29", "<": "%3C", ">": "%3E", ";": "%3B", "=": "%3D", "@": "%40",
}
TEXT_LAYER_RAW = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.!*-_")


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


def push(list_var, element_param):
    """list_var = append(list_var, element)."""
    return (list_var, S("append", C("list", list_var), element_param))


def score_entry(list_ref, key, value_param):
    return S("createDict", P("keys", ["list", key]), X("values", S("createList", list_ref, value_param)))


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
def encode_title(t):
    out = []
    for ch in t:
        if ch in TEXT_LAYER_RAW:
            out.append(ch)
        elif ch in TEXT_LAYER_ENCODE:
            out.append(TEXT_LAYER_ENCODE[ch])
        else:
            raise SystemExit("title %r has a character I can't encode for a text layer: %r" % (t, ch))
    return "".join(out)


def load_bank(path):
    doc = json.load(open(path))
    titles, seen = [], set()
    for it in doc["items"]:
        t = (it["title"] if isinstance(it, dict) else it).strip()
        for ch in '"()':
            if ch in t:
                raise SystemExit("title %r contains %r (breaks formatString/JSON)" % (t, ch))
        if t.lower() in seen:
            print("  dup title skipped:", t)
            continue
        seen.add(t.lower())
        titles.append(t)
    return titles, [encode_title(t) for t in titles]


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
def build_strings(titles, titles_enc, assets):
    like = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
    dislike = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
    grey = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}

    def opt(icon, color):
        d = {"icon": icon}
        d.update(grey)
        d["widgetIconColor"] = color
        return d

    def opt_plain(bg, text="black"):
        return {"backgroundColor": bg, "boxIconColor": bg, "textColor": text, "widgetIconColor": text}

    g = assets["_geometry"]
    text_color = TEXT.lstrip("#")
    champ_path = assets["champ_canvas"]["public_id"] + ".png"
    chal_path = assets["chal_canvas"]["public_id"] + ".png"
    vs_path = assets["versus"]["public_id"] + ".png"
    # the right half of a capture, padded to a fixed box (the fighter)
    crop = "c_crop,w_0.5,h_1.0,g_east/"
    # champion canvas = the title as a text layer centred in the left panel
    fmt_champ_canvas = (CLOUD_PREFIX
                        + "l_text:Arial_%d_bold_center:($1),co_rgb:%s,w_%d,c_fit/fl_layer_apply,g_north,x_%d,y_%d/"
                        % (g["champ_title_size"], text_color, g["champ_title_w"], g["champ_title_x"], g["champ_title_y"])
                        + champ_path)
    sx, sy, sw, sh = g["chal_slot"]
    # challenger canvas = the champion's fighter padded into the left-panel slot
    fmt_chal_canvas = (CLOUD_PREFIX
                       + "l_drawings:($1)/" + crop + "c_pad,w_%d,h_%d,b_white/fl_layer_apply,g_north_west,x_%d,y_%d/"
                       % (sw, sh, sx, sy)
                       + chal_path)
    lx, ly = g["vs_left"]
    rx, ry = g["vs_right"]
    fighter = crop + "c_pad,w_%d,h_%d,b_white/" % (g["vs_slot_w"], g["vs_slot_h"])
    # versus board = champion fighter (left slot) + challenger fighter (right slot) + the title
    fmt_pair = (CLOUD_PREFIX
                + "l_drawings:($1)/" + fighter + "fl_layer_apply,g_north_west,x_%d,y_%d/" % (lx, ly)
                + "l_drawings:($2)/" + fighter + "fl_layer_apply,g_north_west,x_%d,y_%d/" % (rx, ry)
                + "l_text:Arial_%d_bold_center:($3),co_rgb:FFFFFF,w_%d,c_fit/fl_layer_apply,g_north,y_%d/"
                % (g["vs_title_size"], g["vs_title_w"], g["vs_title_y"])
                + vs_path)

    return {
        # welcome + tutorial vote
        "welcomeHeader": "Welcome to Main Event!",
        "fmtTeachMoment": "<b>($1)</b> - in a moment, tell me whether you want Ludio to teach your group how to play Main Event!",
        "tutorialModeTitle": "Tutorial mode",
        "fmtWhoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
        "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
        "everybodyNobodyOptions": {"Everybody!": opt(like, "green"), "Nobody!": opt(dislike, "red")},
        # tutorial cards
        "tut1Header": "Main Event",
        "tut1Text": "Every player gets a title like <b>The Champion of Parallel Parking</b> and draws its champion. Then each champion is passed to another player, who sees the drawing but <b>not the title</b> - and draws a challenger to beat it. The crowd decides who deserves the belt.",
        "tut2Header": "Draw the champion",
        "tut2Text": "Your title sits on the <b>left</b> of the canvas; draw in the white zone on the <b>right</b>. About <b>60 seconds</b>. Make a fighter who clearly owns the title - the crowd votes on who fits it best.",
        "tut3Header": "Draw the challenger",
        "tut3Text": "You get someone's champion on the left of your canvas and no title. Work out what contest it might be in, then draw a <b>challenger</b> on the right to beat it. Also 60 seconds.",
        "tut4Header": "The face-off",
        "tut4Text": "One matchup at a time: the title is revealed with the CHAMPION and the CHALLENGER on separate cards. Everyone except the two artists clicks the fighter who deserves the title. Then the arrows show who drew what.",
        "tut5Header": "Scoring",
        "tut5Text": "The winning fighter's artist scores <b>1 point per vote</b>. The challenger never saw the title, so ties go to the challenger and a challenger win earns an <b>underdog bonus of +2</b>. The round's biggest blowout gets a moment. Most points when the host ends the game wins.",
        "tut6Header": "Tag-team bouts",
        "tut6Text": "Every fighter you draw goes into your hand - your <b>bench</b>. From round 2, each face-off is followed by a surprise bout with a brand-new title. Both artists play a fighter from their bench: tag in an old one, even a loser, or play the one that just fought to keep it in. Keep it in and win for <b>+2</b>.",
        "tut7Header": "The gallery",
        "tut7Text": "Every 2 rounds you get a gallery of every matchup, then the host decides whether to play on. Your bench starts fresh after each gallery.",
        # round flow
        "fmtRoundHeader": "Round ($1)",
        "roundStartText": "First, everyone draws a champion for their title. Then every champion is passed on, and someone who never saw the title draws a challenger. Then the face-offs!",
        "fmtRoundClip": "Main Event round ($1)",
        "fmtChampQuestion": "THE CHAMPION OF ($1) - draw this title's champion in the white zone on the RIGHT. 60 seconds!",
        "champSavedHeader": "Champion saved!",
        "champSavedText": "Your champion is off to another player, who will draw a challenger without knowing the title. Hang tight.",
        "passHeader": "Pass it on",
        "passText": "Every champion now goes to another player - who sees the drawing but NOT the title - to draw a challenger that beats it.",
        "chalQuestion": "BEAT THIS! The fighter on the left is someone's champion of a secret title. Guess the contest and draw a CHALLENGER in the white zone on the RIGHT to beat it. 60 seconds!",
        "chalSavedHeader": "Challenger saved!",
        "chalSavedText": "The title gets revealed at the face-off. Hang tight while the others finish.",
        "faceoffHeader": "The face-offs",
        "faceoffText": "One matchup at a time. The title is revealed, then everyone who did not draw the two fighters clicks the one who deserves it.",
        "tagRoundText": "This round, every face-off is followed by a <b>tag-team bout</b> with a surprise title. The two artists play a fighter from their bench (the cards in their hand), or keep the one that just fought for <b>+2</b> if it wins.",
        "fmtVoteQuestion": "Matchup ($1) of ($2) - THE CHAMPION OF ($3): click the fighter who deserves the title. Ties go to the challenger.",
        "fmtTagVoteQuestion": "Tag-team bout - THE CHAMPION OF ($1): click the fighter who deserves the title.",
        "fmtTitleCard": "THE CHAMPION OF ($1)",
        "fmtTagTitleCard": "TAG-TEAM BOUT! THE CHAMPION OF ($1)",
        "champChalTargets": ["CHAMPION", "CHALLENGER"],
        "fightLabels": ["", "CHAMPION", "CHALLENGER"],
        "fmtTagLabel": "($1)'s pick",
        "fmtTagPrompt": "TAG-TEAM BOUT: THE CHAMPION OF ($1). Play a fighter from your bench, or play the one that just fought to keep it in (+2 if it wins).",
        "fmtTagPlayLabel": "You sent in $(cards)",
        "fmtFighterCardLabel": "Champion of ($1)",
        "fmtChallengerCardLabel": "Challenger for ($1)",
        "fmtTitleHeader": "The Champion of ($1)",
        "fmtNoVotesText": "CHAMPION by <b>($1)</b>, CHALLENGER by <b>($2)</b> (drawn blind). Nobody voted - the title stays vacant.",
        "fmtTagNoVotesText": "Nobody voted - the title stays vacant.",
        "galleryHeader": "The gallery",
        "galleryText": "Every matchup from the last few rounds, one round at a time. Hover over a card to see it big.",
        "fmtGalleryQuestion": "Round ($1) of ($2). ($3), click any matchup to continue.",
        "fmtGalleryLabel": "($1) vs ($2)",
        "blowoutHeader": "Blowout of the round",
        "fmtBlowoutText": "The Champion of <b>($1)</b>: the ($2) by <b>($3)</b> crushed it, ($4) votes to ($5).",
        "fmtMoment": "Blowout: ($1)'s ($2) took The Champion of ($3), ($4)-($5)",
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
        "fmtChampCanvasUrl": fmt_champ_canvas,
        "fmtChalCanvasUrl": fmt_chal_canvas,
        "fmtPairUrl": fmt_pair,
        # one fighter on its own: the right half of the capture, padded white
        "fmtFighterUrl": CLOUD_PREFIX + crop + "c_pad,w_%d,h_%d,b_white/drawings/($1).png"
                         % (g["fighter_w"], g["fighter_h"]),
        "fightDecksA": DECKS_A,
        "fightDecksB": DECKS_B,
        "galleryDecks": GALLERY_DECKS,
        "blankCaptureUrl": assets["blank"]["secure_url"],
        # content
        "titleBank": titles,
        "titleBankEnc": titles_enc,
        "titleIndexes": list(range(len(titles))),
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


def capture_url(dict_name, matchup_param):
    return obj_get(dict_name, matchup_param, C("defaultValue", "blankCaptureUrl"))


# ---------------------------------------------------------------- game loop pieces
DRAW_LISTS = ["drawMatchups", "drawQuestions", "drawDefaults", "drawDurations"]
MATCH_LISTS = ["mTitle", "mTagTitle", "mTagTitleEnc", "mChampArtist", "mChalArtist", "mChampPid", "mChalPid",
               "mPair", "mWinnerLabel", "mWinnerArtist", "mLoserArtist", "mWinN", "mLoseN",
               "rPairs", "rLabels", "rTagPairs", "rTagLabels"]
CYCLE_LISTS = ["cycPairs", "cycLabels", "cycPageSizes", "cycPageRows", "cycPageCols"]


def prev_index(index_var):
    """(index + N - 1) mod N."""
    return S("remainder",
             X("arg1", S("add", C("arg1", index_var), X("arg2", S("dec", C("arg", "numPlayers"))))),
             C("arg2", "numPlayers"))


def next_index(index_var):
    """(index + 1) mod N."""
    return S("remainder", X("arg1", S("inc", C("arg", index_var))), C("arg2", "numPlayers"))


def drawing_groups(phase):
    """Prepare (sequential repeat) -> Draw (smart parallel) -> Finish, for one
    phase: 'champ' (player p draws the champion of matchup p) or 'chal' (player p
    draws the challenger of matchup p-1, whose champion players[p-1] drew)."""
    is_champ = phase == "champ"
    urls_dict = "champUrls" if is_champ else "chalUrls"
    label = "champions" if is_champ else "challengers"

    entries = [("prepPlayer", at("players", "repeatIndex"))]
    if is_champ:
        entries += [
            ("prepMatchup", cached("repeatIndex")),
            ("prepTitleIdx", at("roundTitleIdx", "prepMatchup")),
            push("drawQuestions", X("element", fmt("fmtChampQuestion", X("arg1", at("titleBank", "prepTitleIdx"))))),
            push("drawDefaults", X("element", fmt("fmtChampCanvasUrl", X("arg1", at("titleBankEnc", "prepTitleIdx"))))),
        ]
    else:
        entries += [
            ("prepMatchup", prev_index("repeatIndex")),
            ("prepChampUrl", capture_url("champUrls", C("value", "prepMatchup"))),
            ("prepChampOff", url_offset("prepChampUrl")),
            ("prepChampPid", url_pid("prepChampUrl", "prepChampOff")),
            push("drawQuestions", C("element", "chalQuestion")),
            push("drawDefaults", X("element", fmt("fmtChalCanvasUrl", C("arg1", "prepChampPid")))),
        ]
    entries += [
        push("drawMatchups", C("element", "prepMatchup")),
        push("drawDurations", X("element", connected_duration("prepPlayer", DRAW_SECONDS))),
    ]
    prepare = group("Prepare %s" % label, [empty(*entries)], repeat={"qnt": cached("numPlayers")})

    # spaIndex-aligned lists are precomputed above so the parallel branches share
    # no scratch variable (feedback_parallel_precompute_pattern)
    me = S("createList", X("arg1", at("players", "spaIndex")))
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
            "defaultImage": at("drawDefaults", "spaIndex"),
            "duration": at("drawDurations", "spaIndex"),
        },
        svc_=svc(
            # keyed by matchup index; the value is inlined so parallel branches share no scratch var
            (urls_dict, obj_set(urls_dict,
                                X("fieldName", at("drawMatchups", "spaIndex")),
                                X("value", S("getCachedObjectValue", P("objectName", "lastActionResult"),
                                             P("value", "url"), C("defaultValue", "blankCaptureUrl"))))),
        ),
    )
    done_highlight = action("highlightPlayers", preset={"color": DONE_HIGHLIGHT}, computed={"listOfPlayers": me})
    confirm = notif(
        preset={"duration": SUBMIT_NOTE_SECONDS},
        cached_={"header": "champSavedHeader" if is_champ else "chalSavedHeader",
                 "text": "champSavedText" if is_champ else "chalSavedText"},
        computed={
            "to": me,
            # the raw capture (this player's whole canvas) — private, they drew it
            "image": capture_url(urls_dict, X("value", at("drawMatchups", "spaIndex"))),
        })
    draw_group = group("Draw %s" % label, [draw, done_highlight, confirm],
                       parallel={"type": "smart", "qnt": cached("numPlayers")})

    finish = group("Finish %s" % label, [
        {"key": "removeAllHighlights"},
        empty(*[(v, []) for v in DRAW_LISTS]),
    ])
    return [prepare, draw_group, finish]


def build_matchups_group():
    """Per matchup: the versus board, the fighters' public ids, the tag-team title, and the
    two new bench cards (each artist's fighter, dealt into their own hand)."""
    e = empty(
        ("bTitleIdx", at("roundTitleIdx", "repeatIndex")),
        # the tag-team bout's surprise title comes from the second half of this round's draw
        ("bTagTitleIdx", atx("roundTitleIdx", S("add", C("arg1", "repeatIndex"), C("arg2", "numPlayers")))),
        ("bChampUrl", capture_url("champUrls", C("value", "repeatIndex"))),
        ("bChalUrl", capture_url("chalUrls", C("value", "repeatIndex"))),
        ("bChampOff", url_offset("bChampUrl")),
        ("bChalOff", url_offset("bChalUrl")),
        ("bChampPid", url_pid("bChampUrl", "bChampOff")),
        ("bChalPid", url_pid("bChalUrl", "bChalOff")),
        ("bTitleEnc", at("titleBankEnc", "bTitleIdx")),
        ("bTitle", at("titleBank", "bTitleIdx")),
        # champion i drawn by players[i], its challenger by players[(i + 1) mod N]
        ("bChamp", at("players", "repeatIndex")),
        ("bChal", atx("players", next_index("repeatIndex"))),
        push("mTitle", C("element", "bTitle")),
        push("mTagTitle", X("element", at("titleBank", "bTagTitleIdx"))),
        push("mTagTitleEnc", X("element", at("titleBankEnc", "bTagTitleIdx"))),
        push("mChampArtist", C("element", "bChamp")),
        push("mChalArtist", C("element", "bChal")),
        push("mChampPid", C("element", "bChampPid")),
        push("mChalPid", C("element", "bChalPid")),
        push("mPair", X("element", fmt("fmtPairUrl", C("arg1", "bChampPid"), C("arg2", "bChalPid"), C("arg3", "bTitleEnc")))),
    )

    def bench_card(pid_var, label_key, artist_var):
        make = action("createCard",
                      preset={"deck": BENCH_DECK, "ratio": float(FIGHTER_RATIO), "background": "white",
                              "enlargeOnHover": True},
                      computed={
                          "cardImage": fmt("fmtFighterUrl", C("arg1", pid_var)),
                          # the card's name IS the capture's public id, so a played card can be
                          # turned back into a fighter image and a versus board (getCardField name)
                          "name": cached(pid_var),
                          "label": fmt(label_key, C("arg1", "bTitle")),
                      })
        deal = action("dealDeck", preset={"deck": BENCH_DECK}, cached_={"targets": artist_var})
        return [make, deal]

    acts = [e] + bench_card("bChampPid", "fmtFighterCardLabel", "bChamp") \
               + bench_card("bChalPid", "fmtChallengerCardLabel", "bChal")
    return group("Build matchups", acts, repeat={"qnt": cached("numPlayers")})


def pick_decks():
    """Flip to the other deck set (see DECKS_A) and remember this bout's two decks."""
    return [
        ("foSet", S("remainder", C("arg1", "voteSerial"), P("arg2", 2))),
        ("voteSerial", S("inc", C("arg", "voteSerial"))),
        ("foDeckA", at("fightDecksA", "foSet")),
        ("foDeckB", at("fightDecksB", "foSet")),
        ("foDecks", S("createList", C("arg1", "foDeckA"), C("arg2", "foDeckB"))),
        ("foBoard", S("createList", P("arg1", TITLE_DECK), C("arg2", "foDeckA"), C("arg3", "foDeckB"))),
    ]


def board_widget():
    return action("createGenericCardWidget",
                  preset={"ratio": FIGHTER_RATIO, "dimensions": [1, 3], "textColor": TEXT, "enlargeOnHover": True,
                          "backgroundImage": WOOD},
                  cached_={"decks": "foBoard"})


def title_card(fmt_key, title_var):
    return action("createCard",
                  preset={"deck": TITLE_DECK, "ratio": float(FIGHTER_RATIO), "fontHeightPercentage": 9,
                          "background": TEXT, "textColor": "#FFFFFF", "enlargeOnHover": True},
                  computed={"cardText": fmt(fmt_key, C("arg1", title_var))})


def fighter_card(deck_var, pid_var):
    return action("createCard",
                  preset={"ratio": float(FIGHTER_RATIO), "background": "white", "enlargeOnHover": True},
                  cached_={"deck": deck_var},
                  computed={"cardImage": fmt("fmtFighterUrl", C("arg1", pid_var))})


def card_vote(question):
    """Everyone but the two artists clicks a fighter's card. A multi-actor click ends when every
    actor has clicked or the timer runs out. The result is {voterId: deck}; a timeout with no
    clicks leaves the previous action's result behind, so a bare id/string is treated as empty."""
    stale = S("contains", X("list", S("allPlayers")), X("element", S("formatString", P("format", "($1)"),
                                                                       C("arg1", "lastActionResult"))))
    return action(
        "selectCentralWidgetDeck",
        preset={"duration": VOTE_SECONDS, "pulse": True, "sounds.waitForSoundEnd": False,
                "sounds.list": ["soundboard.reminder"]},
        cached_={"actors": "foVoters", "playList.0": "foVoters", "decks": "foDecks"},
        computed={"question": question},
        svc_=svc(("foClick", S("ifElse", X("condition", stale), P("thenValue", {}), C("elseValue", "lastActionResult")))),
    )


def ballots_group(name, skip=None):
    """Split the clicks into the two sides' voter lists (only clicks on this bout's decks count)."""
    e = empty(
        ("vVoter", at("foVoters", "repeatIndex")),
        ("vChoice", S("formatString", P("format", "($1)"),
                      X("arg1", S("getCachedObjectValue", P("objectName", "foClick"), C("value", "vVoter"),
                                  P("defaultValue", "none"))))),
        ("foChampVoters", S("ifElse", X("condition", S("equals", C("arg1", "vChoice"), C("arg2", "foDeckA"))),
                            X("thenValue", S("append", C("list", "foChampVoters"), C("element", "vVoter"))),
                            C("elseValue", "foChampVoters"))),
        ("foChalVoters", S("ifElse", X("condition", S("equals", C("arg1", "vChoice"), C("arg2", "foDeckB"))),
                           X("thenValue", S("append", C("list", "foChalVoters"), C("element", "vVoter"))),
                           C("elseValue", "foChalVoters"))),
    )
    kw = {"skipCondition": skip} if skip else {}
    return group(name, [e], repeat={"qnt": length("foVoters")}, **kw)


def result_actions(side_a, side_b, bonus_flag, bonus):
    """Tally -> arrows from each voter to the artist they backed -> highlight the winning card,
    score, sound, animation. side_a/side_b: the artists behind the champion/challenger cards.
    bonus_flag: a cached boolean computed here that earns the winner +bonus."""
    tally = empty(
        ("foChampN", S("listLength", C("list", "foChampVoters"))),
        ("foChalN", S("listLength", C("list", "foChalVoters"))),
        ("foHasVotes", S("greaterThan", X("arg1", S("add", C("arg1", "foChampN"), C("arg2", "foChalN"))), P("arg2", 0))),
        # the challenger side wins ties
        ("foChalWins", S("logicalAND", C("arg1", "foHasVotes"),
                         X("arg2", S("greaterThanOrEqual", C("arg1", "foChalN"), C("arg2", "foChampN"))))),
        ("foWinnerArtist", S("ifElse", C("condition", "foChalWins"), C("thenValue", side_b), C("elseValue", side_a))),
        ("foLoserArtist", S("ifElse", C("condition", "foChalWins"), C("thenValue", side_a), C("elseValue", side_b))),
        ("foWinnerDeck", S("ifElse", C("condition", "foChalWins"), C("thenValue", "foDeckB"), C("elseValue", "foDeckA"))),
        ("foWinnerList", one("foWinnerArtist")),
        ("foWinN", S("ifElse", C("condition", "foChalWins"), C("thenValue", "foChalN"), C("elseValue", "foChampN"))),
        ("foLoseN", S("ifElse", C("condition", "foChalWins"), C("thenValue", "foChampN"), C("elseValue", "foChalN"))),
    )
    bonus_calc = empty(
        ("foPoints", S("ifElse", C("condition", bonus_flag),
                       X("thenValue", S("add", C("arg1", "foWinN"), P("arg2", bonus))),
                       C("elseValue", "foWinN"))),
    )
    no_votes = NOT("foHasVotes")
    champ_arrows = action("drawArrows", preset={"duration": 1},
                          computed={"arrows": S("createDict", C("keys", "foChampVoters"),
                                                X("values", S("createItemList", C("length", "foChampN"),
                                                              X("item", one(side_a)))))},
                          skip=S("equals", C("arg1", "foChampN"), P("arg2", 0)))
    chal_arrows = action("drawArrows", preset={"duration": 1},
                         computed={"arrows": S("createDict", C("keys", "foChalVoters"),
                                               X("values", S("createItemList", C("length", "foChalN"),
                                                             X("item", one(side_b)))))},
                         skip=S("equals", C("arg1", "foChalN"), P("arg2", 0)))
    highlight = action("highlightDecks", preset={"color": WIN_HIGHLIGHT},
                       computed={"decks": one("foWinnerDeck")}, skip=no_votes)
    award = update_score([score_entry(C("arg1", "foWinnerList"), "delta", C("arg2", "foPoints"))], skip=no_votes)
    win_sound = empty(skip=no_votes, payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
                                              "cached": {"playList.0": "players"}})
    cheer = action("animateBox", preset={"animation": "winner"}, cached_={"userIds": "foWinnerList"}, skip=no_votes)
    hold = empty(payload={"preset": {"delay": RESULT_HOLD}})
    return [tally, bonus_calc, champ_arrows, chal_arrows, highlight, award, win_sound, cheer, hold]


def clear_board():
    return [
        {"key": "removeAllHighlightDecks"},
        action("moveCards", preset={"type": "deck", "to": "boardDiscard"}, cached_={"from": "foBoard"}),
        action("removeWidget", preset={"id": "GenericCardWidget"}),
    ]


def faceoff_groups():
    intro = group("Face-off intro", [
        notif(preset={"duration": 4}, cached_={"to": "players", "header": "faceoffHeader", "text": "faceoffText"}),
        notif(preset={"duration": 8}, cached_={"to": "players", "header": "faceoffHeader", "text": "tagRoundText"},
              skip=NOT("isTagRound")),
        empty(("foIdx", 0)),
    ])

    # ---- main bout: the round's champion against its challenger
    setup = empty(
        ("foNum", S("inc", C("arg", "foIdx"))),
        ("foTitle", at("mTitle", "foIdx")),
        ("foChamp", at("mChampArtist", "foIdx")),
        ("foChal", at("mChalArtist", "foIdx")),
        ("foChampPid", at("mChampPid", "foIdx")),
        ("foChalPid", at("mChalPid", "foIdx")),
        ("foPair", at("mPair", "foIdx")),
        ("foVoters", S("listsSubtract", C("list1", "players"),
                       X("list2", S("createList", C("arg1", "foChamp"), C("arg2", "foChal"))))),
        ("foHeader", fmt("fmtTitleHeader", C("arg1", "foTitle"))),
        ("foChampName", name_of(C("id", "foChamp"))),
        ("foChalName", name_of(C("id", "foChal"))),
        ("foChampVoters", []), ("foChalVoters", []),
        *pick_decks(),
    )
    reveal_sound = empty(payload={"preset": {"sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.reveal"]},
                                  "cached": {"playList.0": "players"}})
    main_vote = group("Face-off", [
        setup,
        board_widget(),
        action("setDeckLabels", cached_={"decks": "foBoard", "labels": "fightLabels"}),
        reveal_sound,
        title_card("fmtTitleCard", "foTitle"),
        empty(payload={"preset": {"delay": CARD_DELAY}}),
        fighter_card("foDeckA", "foChampPid"),
        empty(payload={"preset": {"delay": CARD_DELAY}}),
        fighter_card("foDeckB", "foChalPid"),
        card_vote(fmt("fmtVoteQuestion", C("arg1", "foNum"), C("arg2", "numPlayers"), C("arg3", "foTitle"))),
    ])
    main_ballots = ballots_group("Count face-off clicks")

    underdog = empty(("foUnderdog", cached("foChalWins")))
    main_res = result_actions("foChamp", "foChal", "foUnderdog", UNDERDOG_BONUS)
    main_res.insert(1, underdog)
    record = empty(
        # the blowout of the round (main bouts only): decide once, then update both fields from the flag
        ("foMargin", S("subtract", C("arg1", "foWinN"), C("arg2", "foLoseN"))),
        ("foIsBlow", S("logicalAND", C("arg1", "foHasVotes"),
                       X("arg2", S("greaterThan", C("arg1", "foMargin"), C("arg2", "blowMargin"))))),
        ("blowIdx", S("ifElse", C("condition", "foIsBlow"), C("thenValue", "foIdx"), C("elseValue", "blowIdx"))),
        ("blowMargin", S("ifElse", C("condition", "foIsBlow"), C("thenValue", "foMargin"), C("elseValue", "blowMargin"))),
        ("foWinnerLabel", S("ifElse", C("condition", "foChalWins"),
                            C("thenValue", "champChalTargets.1"), C("elseValue", "champChalTargets.0"))),
        ("foText", fmt("fmtNoVotesText", C("arg1", "foChampName"), C("arg2", "foChalName"))),
        push("mWinnerLabel", C("element", "foWinnerLabel")),
        push("mWinnerArtist", C("element", "foWinnerArtist")),
        push("mLoserArtist", C("element", "foLoserArtist")),
        push("mWinN", C("element", "foWinN")),
        push("mLoseN", C("element", "foLoseN")),
        # gallery: this bout's versus board, labelled with the two artists
        push("rPairs", C("element", "foPair")),
        push("rLabels", X("element", fmt("fmtGalleryLabel", C("arg1", "foChampName"), C("arg2", "foChalName")))),
    )
    no_vote_note = notif(preset={"duration": 5}, skip=cached("foHasVotes"),
                         cached_={"to": "players", "header": "foHeader", "text": "foText"})
    main_result = group("Face-off result", main_res + [record, no_vote_note] + clear_board())

    # ---- tag-team bout (rounds 2+ of a cycle): a surprise title, each artist plays a bench card
    tag_skip = [NOT("isTagRound")]
    tag_setup = group("Tag-team setup", [
        empty(
            ("foTagTitle", at("mTagTitle", "foIdx")),
            ("foTagTitleEnc", at("mTagTitleEnc", "foIdx")),
            ("foTagHeader", fmt("fmtTitleHeader", C("arg1", "foTagTitle"))),
            ("foChampVoters", []), ("foChalVoters", []),
            ("tagPids", {}),
            *pick_decks(),
            # spaIndex-aligned lists for the two parallel picks: 0 = champion's artist, 1 = challenger's
            ("tagActors", S("createList", C("arg1", "foChamp"), C("arg2", "foChal"))),
            ("tagDurations", S("createList", X("arg1", connected_duration("foChamp", TAG_SECONDS)),
                               X("arg2", connected_duration("foChal", TAG_SECONDS)))),
            ("tagLabels", S("createList", P("arg1", ""),
                            X("arg2", fmt("fmtTagLabel", C("arg1", "foChampName"))),
                            X("arg3", fmt("fmtTagLabel", C("arg1", "foChalName"))))),
            ("tagPrompt", fmt("fmtTagPrompt", C("arg1", "foTagTitle"))),
        ),
        board_widget(),
        action("setDeckLabels", cached_={"decks": "foBoard", "labels": "tagLabels"}),
        reveal_sound,
        title_card("fmtTagTitleCard", "foTagTitle"),
    ], skipCondition=tag_skip)

    me = S("createList", X("arg1", at("tagActors", "spaIndex")))
    pick = action(
        "playCards",
        preset={"maxCards": 1, "minCards": 1, "oneClick": True, "sounds.waitForSoundEnd": False,
                "sounds.list": ["soundboard.reminder"]},
        cached_={"notification": "tagPrompt", "label": "fmtTagPlayLabel"},
        computed={
            "actor": at("tagActors", "spaIndex"),
            "playList.0": me,
            "target": at("foDecks", "spaIndex"),
            "duration": at("tagDurations", "spaIndex"),
        },
        svc_=svc(("tagPids", obj_set("tagPids", X("fieldName", at("tagActors", "spaIndex")),
                                     X("value", S("getCardField", C("cardId", "lastActionResult.cards.0"),
                                                  P("field", "name")))))),
        post="playOneRandomCard",
    )
    tag_picks = group("Tag-team picks", [pick], parallel={"type": "smart", "qnt": 2}, skipCondition=tag_skip)

    tag_vote = group("Tag-team vote", [
        empty(
            ("tagChampPid", obj_get("tagPids", C("value", "foChamp"), C("defaultValue", "foChampPid"))),
            ("tagChalPid", obj_get("tagPids", C("value", "foChal"), C("defaultValue", "foChalPid"))),
            ("tagChampKept", S("equals", C("arg1", "tagChampPid"), C("arg2", "foChampPid"))),
            ("tagChalKept", S("equals", C("arg1", "tagChalPid"), C("arg2", "foChalPid"))),
        ),
        card_vote(fmt("fmtTagVoteQuestion", C("arg1", "foTagTitle"))),
    ], skipCondition=tag_skip)
    tag_ballots = ballots_group("Count tag-team clicks", tag_skip)

    kept = empty(("foKept", S("ifElse", C("condition", "foChalWins"),
                              C("thenValue", "tagChalKept"), C("elseValue", "tagChampKept"))))
    tag_res = result_actions("foChamp", "foChal", "foKept", KEEP_BONUS)
    tag_res.insert(1, kept)
    tag_record = empty(
        push("rTagPairs", X("element", fmt("fmtPairUrl", C("arg1", "tagChampPid"), C("arg2", "tagChalPid"),
                                           C("arg3", "foTagTitleEnc")))),
        push("rTagLabels", X("element", fmt("fmtGalleryLabel", C("arg1", "foChampName"), C("arg2", "foChalName")))),
    )
    tag_no_votes = notif(preset={"duration": 4}, skip=cached("foHasVotes"),
                         cached_={"to": "players", "header": "foTagHeader", "text": "fmtTagNoVotesText"})
    # the played cards go back to their artists' hands: via the staging pile, one artist at a time
    give_back = [
        {"key": "removeAllHighlightDecks"},
        action("moveCards", preset={"type": "deck", "to": BENCH_DECK}, cached_={"from": "foDeckA"}),
        action("dealDeck", preset={"deck": BENCH_DECK}, cached_={"targets": "foChamp"}),
        action("moveCards", preset={"type": "deck", "to": BENCH_DECK}, cached_={"from": "foDeckB"}),
        action("dealDeck", preset={"deck": BENCH_DECK}, cached_={"targets": "foChal"}),
    ]
    tag_result = group("Tag-team result", tag_res + [tag_record, tag_no_votes] + give_back + clear_board(),
                       skipCondition=tag_skip)

    advance = group("Next face-off", [empty(
        ("foIdx", S("inc", C("arg", "foIdx"))),
        ("isActionLoop", S("lessThan", C("arg1", "foIdx"), C("arg2", "numPlayers"))),
    )])
    bouts = [main_vote, main_ballots, main_result, tag_setup, tag_picks, tag_vote, tag_ballots, tag_result, advance]

    bw = empty(
        ("bwTitle", at("mTitle", "blowIdx")),
        ("bwPair", at("mPair", "blowIdx")),
        ("bwLabel", at("mWinnerLabel", "blowIdx")),
        ("bwWinner", at("mWinnerArtist", "blowIdx")),
        ("bwLoser", at("mLoserArtist", "blowIdx")),
        ("bwWinN", at("mWinN", "blowIdx")),
        ("bwLoseN", at("mLoseN", "blowIdx")),
        ("bwWinnerName", name_of(C("id", "bwWinner"))),
        ("bwWinnerList", one("bwWinner")),
        ("bwLoserList", one("bwLoser")),
    )
    bw_note = notif(
        preset={"duration": BLOWOUT_SECONDS, "sounds.waitForSoundEnd": False, "sounds.list": ["soundboard.success"]},
        cached_={"to": "players", "playList.0": "players", "header": "blowoutHeader", "image": "bwPair"},
        computed={"text": fmt("fmtBlowoutText", C("arg1", "bwTitle"), C("arg2", "bwLabel"),
                              C("arg3", "bwWinnerName"), C("arg4", "bwWinN"), C("arg5", "bwLoseN"))})
    moment = action("createMoment", cached_={"list1": "bwWinnerList", "list2": "bwLoserList", "mediaUrl": "bwPair"},
                    computed={"description": fmt("fmtMoment", C("arg1", "bwWinnerName"), C("arg2", "bwLabel"),
                                                 C("arg3", "bwTitle"), C("arg4", "bwWinN"), C("arg5", "bwLoseN"))})
    blowout = group("Blowout", [bw, bw_note, moment],
                    skipCondition=[S("lessThan", C("arg1", "blowMargin"), P("arg2", 0))])

    # this round's page of the gallery: main bouts on the top row, tag-team bouts below
    page = group("Gallery page", [empty(
        ("cycPairs", S("concat", C("list1", "cycPairs"), C("list2", "rPairs"), C("list3", "rTagPairs"))),
        ("cycLabels", S("concat", C("list1", "cycLabels"), C("list2", "rLabels"), C("list3", "rTagLabels"))),
        ("cycPageSizes", S("append", C("list", "cycPageSizes"),
                           X("element", S("add", X("arg1", length("rPairs")), X("arg2", length("rTagPairs")))))),
        ("cycPageRows", S("append", C("list", "cycPageRows"),
                          X("element", S("ifElse", C("condition", "isTagRound"), P("thenValue", 2), P("elseValue", 1))))),
        ("cycPageCols", S("append", C("list", "cycPageCols"), C("element", "numPlayers"))),
    )])
    return [intro, bouts, blowout, page]


def gallery_groups():
    """Before the play-again vote (every CYCLE_ROUNDS rounds): one page per round of the cycle, every
    bout's versus board as a card. Untimed: the host clicks a card to turn the page.

    No action loop here: in the rounds without a gallery every group is skipped, and an action loop
    whose groups are all skipped stalled the game on staging (2026-10-15). A plain repeat group per
    page, with one createCard slot per gallery deck (unused slots skip), does the same job."""
    too_soon = [S("lessThan", C("arg1", "roundsSinceVote"), P("arg2", CYCLE_ROUNDS))]
    start = group("Gallery", [
        action("hidePlayersHands", cached_={"userIds": "players"}),
        action("setImagesRow", preset={"maxHeight": HAND_TUCKED, "images": ["transparent"]}),
        notif(preset={"duration": 5}, cached_={"to": "players", "header": "galleryHeader", "text": "galleryText"}),
        action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 60}),
        empty(("galStart", 0), ("galPages", length("cycPageSizes"))),
    ], skipCondition=too_soon)

    page_vars = empty(
        ("galSize", at("cycPageSizes", "repeatIndex")),
        ("galEnd", S("add", C("arg1", "galStart"), C("arg2", "galSize"))),
        ("galDecks", S("sublist", C("list", "galleryDecks"), P("start", 0), C("end", "galSize"))),
        ("galLabels", S("sublist", C("list", "cycLabels"), C("start", "galStart"), C("end", "galEnd"))),
        ("galPagePairs", S("sublist", C("list", "cycPairs"), C("start", "galStart"), C("end", "galEnd"))),
        ("galDims", S("createList", X("arg1", at("cycPageRows", "repeatIndex")), X("arg2", at("cycPageCols", "repeatIndex")))),
    )
    slots = []
    for i, deck in enumerate(GALLERY_DECKS):
        slots.append(action("createCard", preset={"deck": deck, "ratio": float(PAIR_RATIO), "background": "white",
                                                  "enlargeOnHover": True},
                            cached_={"cardImage": "galPagePairs.%d" % i},
                            skip=S("greaterThanOrEqual", P("arg1", i), C("arg2", "galSize"))))
    page = group("Gallery page show", [
        page_vars,
        action("createGenericCardWidget",
               preset={"ratio": PAIR_RATIO, "textColor": TEXT, "enlargeOnHover": True, "backgroundImage": WOOD},
               cached_={"decks": "galDecks", "dimensions": "galDims"}),
        action("setDeckLabels", cached_={"decks": "galDecks", "labels": "galLabels"}),
        *slots,
        action("selectCentralWidgetDeck",
               preset={"pulse": False},   # untimed: the host moves on when the room is ready
               cached_={"actors": "host", "decks": "galDecks", "defaultSelect": "galDecks.0"},
               computed={"question": fmt("fmtGalleryQuestion", X("arg1", S("inc", C("arg", "repeatIndex"))),
                                         C("arg2", "galPages"), X("arg3", name_of(C("id", "host.0"))))}),
        action("moveCards", preset={"type": "deck", "to": "boardDiscard"}, cached_={"from": "galDecks"}),
        action("removeWidget", preset={"id": "GenericCardWidget"}),
        empty(("galStart", cached("galEnd"))),
    ], skipCondition=too_soon, repeat={"qnt": cached("galPages")})
    # a new cycle starts with an empty bench and an empty gallery
    reset = group("Gallery reset", [
        action("recallCards", preset={"deck": "boardDiscard"}, computed={"targets": S("allPlayers")}),
        empty(("cycPairs", []), ("cycLabels", []), ("cycPageSizes", []), ("cycPageRows", []), ("cycPageCols", [])),
        action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50}),
    ], skipCondition=too_soon)
    return [start, page, reset]


# ---------------------------------------------------------------- assembly
def build_game(titles, titles_enc, assets, kit):
    mix, play_again_ref, post_ref = kit

    gio = {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "useDefaultRoles": True,
        "roleConfirmation": False,
        "minPlayers": 3,
        "maxPlayers": 8,
        "preferredPlayersQnt": [5, 6, 8],
        "timePerRound": 8,
        "teams": {
            "all": {"id": "all", "name": "All", "description": "Everyone draws.",
                    "color": "#4EC1D0", "roles": ["player"]},
        },
        "roles": [
            {"roleInfo": {"id": "player", "name": "Artist",
                          "description": "Draw a champion, draw a challenger, vote on the face-offs.",
                          "avatar": STANDARD_AVATAR, "team": "all", "prefix": "an "},
             "isDefaultRole": True, "isRequired": False},
        ],
        "soundboard": {"default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
        }},
        "animations": {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/main_event/winner.json"},
        "images": {
            "banner": {"url": assets["banner"]["url"]},
            "wallpaper": {"url": assets["wallpaper"]["url"]},
            "winner": {"url": WINNER_GIF},
            "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        },
        "strings": {"Default": build_strings(titles, titles_enc, assets)},
    }

    visual = {"backgroundColor": BG, "textColor": TEXT, "borderColor": BORDER, "increaseHandHeight": True,
              "cardHandBackgroundImage": WOOD}

    host_snippet = S("ifElse",
                     X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
                     X("thenValue", S("createList", X("arg1", S("getHostPlayerId")))),
                     X("elseValue", S("createList", X("arg1", S("selectElement", X("list", S("allPlayers")), P("index", 0))))))

    layout = action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50})

    per_round_lists = DRAW_LISTS + MATCH_LISTS
    before = [
        action("changeBackground", cached_={"image": "wallpaperImg"}),
        empty(
            ("players", S("allPlayers")),
            ("numPlayers", length("players")),
            ("currentMinScore", 0),
            ("playAgain", True),
            ("reset", False),
            ("roundNumber", 0),
            ("unusedTitles", []),
            ("roundTitleIdx", []),
            ("champUrls", {}), ("chalUrls", {}),
            ("blowIdx", -1), ("blowMargin", -1),
            ("voteSerial", 0), ("isTagRound", False),
            *[(v, []) for v in per_round_lists + CYCLE_LISTS],
        ),
        empty(("host", host_snippet)),
        *[action("createCustomDeck", preset={"name": d, "public": True, "facedown": False, "counter": False,
                                             "enlargeOnHover": True})
          for d in [TITLE_DECK] + DECKS_A + DECKS_B + GALLERY_DECKS],
        action("createCustomDeck", preset={"name": BENCH_DECK, "public": False, "counter": False}),
        action("createCustomDeck", preset={"name": "boardDiscard", "public": True, "counter": False}),
        notif(preset={"duration": 8},
              cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
              computed={"text": fmt("fmtTeachMoment",
                                    X("arg1", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host"))))))}),
        tutorial_vote(mix),
        action("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"}),
    ]

    tutorial = group("Tutorial", [
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut2Header", "text": "tut2Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut3Header", "text": "tut3Text"}),
        notif(preset={"duration": 12}, cached_={"to": "learners", "header": "tut4Header", "text": "tut4Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut5Header", "text": "tut5Text"}),
        notif(preset={"duration": 14}, cached_={"to": "learners", "header": "tut6Header", "text": "tut6Text"}),
        notif(preset={"duration": 10}, cached_={"to": "learners", "header": "tut7Header", "text": "tut7Text"}),
        empty(("tutorial", False)),
    ], skipCondition=[NOT("tutorial")])

    first_layout = group("Vertical layout", [layout],
                         skipCondition=[S("greaterThan", C("arg1", "gameLoopIndex"), P("arg2", 0))])

    round_setup = group("Round setup", [
        empty(
            ("roundNumber", S("inc", C("arg", "gameLoopIndex"))),
            ("reset", False),
            # rounds 2..CYCLE_ROUNDS of a cycle add a tag-team bout to every face-off
            # (roundsSinceVote is counted by review_patterns.cadence at the top of the loop)
            ("isTagRound", S("greaterThanOrEqual", C("arg1", "roundsSinceVote"), P("arg2", 2))),
            # 2N titles a round: N for the face-offs, N surprise titles for the tag-team bouts.
            # Refill from the pristine bank when fewer than that are left.
            ("titlesNeeded", S("multiply", C("arg1", "numPlayers"), P("arg2", 2))),
            ("titlePool", S("shuffleList", X("list", S("ifElse",
                X("condition", S("lessThan", X("arg1", length("unusedTitles")), C("arg2", "titlesNeeded"))),
                C("thenValue", "titleIndexes"), C("elseValue", "unusedTitles"))))),
            ("titlePoolSize", length("titlePool")),
            ("roundTitleIdx", S("sublist", C("list", "titlePool"), P("start", 0), C("end", "titlesNeeded"))),
            ("unusedTitles", S("sublist", C("list", "titlePool"), C("start", "titlesNeeded"), C("end", "titlePoolSize"))),
            ("champUrls", {}), ("chalUrls", {}),
            ("blowIdx", -1), ("blowMargin", -1),
            *[(v, []) for v in per_round_lists],
        ),
        action("hidePlayersHands", cached_={"userIds": "players"}),
        action("setImagesRow", preset={"maxHeight": HAND_TUCKED, "images": ["transparent"]}),
        action("startClip", computed={"title": fmt("fmtRoundClip", C("arg1", "roundNumber"))}),
        notif(preset={"duration": 6},
              cached_={"to": "players", "text": "roundStartText"},
              computed={"header": fmt("fmtRoundHeader", C("arg1", "roundNumber"))}),
    ])

    pass_on = group("Pass it on", [
        notif(preset={"duration": PASS_SECONDS}, cached_={"to": "players", "header": "passHeader", "text": "passText"}),
    ])

    round_end = group("Round end", [empty(("currentMinScore", S("getMinCurrentScore")))])
    end_game = group("End game?", [play_again_vote(play_again_ref)], checkWinCondition=True)
    reset_scores = group("Reset scores", [
        update_score([score_entry(C("arg1", "players"), "score", P("arg2", 0))]),
    ], skipCondition=[NOT("reset")])
    end_clip = group("End clip", [{"key": "endClip"}])
    change_players = group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True)

    loop = [tutorial, first_layout, round_setup]
    loop += drawing_groups("champ")
    loop += [pass_on]
    loop += drawing_groups("chal")
    loop += [build_matchups_group(), group("Open benches", [
        action("setImagesRow", preset={"maxHeight": HAND_HEIGHT, "images": ["transparent"]}),
        {"key": "showAllPlayersHands"},
    ])]
    loop += faceoff_groups()
    loop += [round_end] + gallery_groups()
    loop += [end_game, reset_scores, end_clip, change_players]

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
        "name": "Main Event",
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",
        "banner": assets["banner"]["url"],
        "description": {
            "summary": "Draw a champion for a ridiculous title, then a challenger for someone else's. The crowd votes on who gets the belt.",
            "description_title": "Main Event Overview",
            "# Players": "3-8",
            "players": "3-8",
            "Duration": "8 mins/round",
        },
        "rules": [
            {"name": "Basic Rules", "icon": "icon.png", "content": [
                {"title": "Draw the champion",
                 "text": "Every player gets a title such as The Champion of Parallel Parking. The title sits on the left of your canvas; draw its champion in the white zone on the right, about 60 seconds. Make a fighter who clearly owns the title."},
                {"title": "Draw the challenger",
                 "text": "Every champion is passed to another player, who sees the drawing on the left of their canvas but NOT the title. They work out what contest it might be and draw a challenger on the right to beat it, about 60 seconds."},
                {"title": "The face-off",
                 "text": "One matchup at a time, the title is revealed on a card next to the two fighters: the CHAMPION card and the CHALLENGER card. Everyone except the two artists clicks the fighter who deserves the title. Arrows then show who backed whom and who drew what."},
                {"title": "Your bench",
                 "text": "Every fighter you draw is dealt into your hand as a card. That hand is your bench for the next few rounds."},
                {"title": "Tag-team bouts",
                 "text": "In the second round of every two, each face-off is followed by a surprise bout with a brand-new title. Both artists play a card from their bench: tag in an older fighter, even one that lost, or play the fighter that just fought to keep it in. The table votes again. The winner scores 1 point per vote, plus 2 if they kept their fighter in. Ties go to the challenger's artist."},
                {"title": "Scoring",
                 "text": "The winning fighter's artist scores 1 point per vote received. The challenger never saw the title, so ties go to the challenger, and a challenger win earns an underdog bonus of 2 points. If nobody votes, the title stays vacant and nobody scores. The widest winning margin of the round is the blowout of the round."},
                {"title": "Rounds",
                 "text": "A round is one matchup per player, with fresh titles every round. Every two rounds there is a gallery of every matchup, the benches are cleared, and the host chooses to play on, reset the scores, or end the game."},
            ]},
            {"name": "Win Conditions", "icon": "icon.png", "content": [
                {"title": "Most points",
                 "text": "When the host ends the game, the player with the most points wins. Ties share the win."},
            ]},
        ],
        "tags": ["drawing game", "creativity", "new"],
    }


def main():
    if not os.path.exists(ASSETS_JSON):
        raise SystemExit("run scripts/main_event/gen_main_event_images.py first (needs %s)" % ASSETS_JSON)
    assets = json.load(open(ASSETS_JSON))
    if not os.path.exists(CONTENT):
        raise SystemExit("content bank missing: %s" % CONTENT)
    titles, titles_enc = load_bank(CONTENT)
    print("bank: %d titles" % len(titles))
    game = build_game(titles, titles_enc, assets, load_kit())
    # Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
    __import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from review_patterns import apply as review_apply
    game = review_apply(game, {"cadence": CYCLE_ROUNDS})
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
