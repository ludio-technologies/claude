#!/usr/bin/env python3
"""Build game_jsons/a_day_in_oz.json — A Day in Oz (Crossfire retheme; was "Water Fight").

Renamed 2026-10-01 to mirror production's A Night in Oz (same art): Counsellor ->
Dorothy, Lifeguard -> Glinda, Prankster -> Witch, Camper -> Munchkin, Wet Blanket ->
Wizard of Oz; shooting -> zapping with magic. The reveal is sequential, in the
order the magic resolves: Glinda's role then her arrows, the Witches then theirs,
Dorothy then hers, then the Munchkins and the Wizard (no magic, no arrows).

Skeleton: the wave-1 Party Crasher build (hidden roles, private per-player
notifications from precomputed dicts in a smart-parallel block, a free-talk
conversation group, one simultaneous target vote) — no card widget at all, so
the game runs on the plain `dist` bundle. The role scramble follows the
Crossfire rulebook exactly: deal -> look -> pass left -> look -> the dealer and
every third player shuffle their card with both neighbours (groups at seats
0, 3, 6, 9; a seat in two groups is shuffled twice, in order) -> look. The
zap resolves in the rulebook's order: roles without magic never fire,
Glinda's zaps land first, anyone zapped by Glinda loses their magic,
then the surviving Witches and Dorothy cast, then Dorothy is checked; the
Wizard of Oz (decoy) wins alone if zapped by anyone.

Standard kit: tutorial createMixVote in the validator-approved hoisted form,
the Emeralds play-again host vote + postGame winner (willpower's hoisted
form), spectator transitions per BUILD_BRIEF.md. All player-facing copy lives
in gameInitOptions.strings.Default.

  python3 scripts/water_fight/gen_water_fight.py
  python3 documentation/validate_game_json.py game_jsons/a_day_in_oz.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(REPO, "game_jsons", "a_day_in_oz.json")

# Role art + wallpaper are A Night in Oz's (production), reused as-is (Ankit 2026-10-01). The banner is
# our own: a square crop of W. W. Denslow's 1900 colour plate (Dorothy, Toto, the Lion, the Scarecrow and the
# Tin Man on the yellow brick road), public domain, from Wikimedia Commons "File:Cowardly lion2.jpg".
_OZ = "https://res.cloudinary.com/liars-club/image/upload/images/a_night_in_oz/"
_SFX = "https://res.cloudinary.com/liars-club/video/upload/audio/a_day_in_oz/"
OZ = {
    "banner": "https://res.cloudinary.com/liars-club/image/upload/images/zee_games/a_day_in_oz/banner.jpg",
    "wallpaper": _OZ + "oz_wallpaper.jpg",
    "dorothy": _OZ + "dorothy.jpg",
    "glinda": _OZ + "glinda.jpg",
    "witch": _OZ + "witch.png",
    "munchkin": _OZ + "munchkin.jpg",
    "wizard": _OZ + "wizard_of_oz.jpg",
}


TALK_SECONDS = 180
SHOT_SECONDS = 15
SHUFFLE_SEATS = [0, 3, 6, 9]          # Crossfire: the dealer and every third player clockwise

# Role table by player count — the Crossfire chart with Decoy / Red Decoy / Blue
# Decoy collapsed into the single Wet Blanket and any spare decoy slot becoming a
# Munchkin. 3 and 4 are safety fallbacks (minPlayers is 5) for a roster that
# shrinks mid-game; 11-12 are never reachable (maxPlayers 10).
ROLE_TABLE = {
    3: ["dorothy", "glinda", "witch"],
    4: ["dorothy", "glinda", "witch", "wizard"],
    5: ["dorothy", "glinda", "witch", "wizard", "munchkin"],
    6: ["dorothy", "glinda", "witch", "witch", "wizard", "munchkin"],
    7: ["dorothy", "glinda", "glinda", "witch", "witch", "wizard", "munchkin"],
    8: ["dorothy", "glinda", "glinda", "witch", "witch", "wizard", "munchkin", "munchkin"],
    9: ["dorothy", "glinda", "glinda", "glinda", "witch", "witch", "witch", "wizard", "munchkin"],
    10: ["dorothy", "glinda", "glinda", "glinda", "witch", "witch", "witch", "wizard", "munchkin", "munchkin"],
    11: ["dorothy", "glinda", "glinda", "glinda", "witch", "witch", "witch", "wizard", "munchkin", "munchkin", "munchkin"],
    12: ["dorothy", "glinda", "glinda", "glinda", "glinda", "witch", "witch", "witch", "witch", "wizard", "munchkin", "munchkin"],
}
for n, roles in ROLE_TABLE.items():
    assert len(roles) == n, n


# ── selector helpers ────────────────────────────────────────────────────────
def P(name, value):
    return {"name": name, "type": "preset", "value": value}


def C(name, var):
    return {"name": name, "type": "cached", "value": var}


def X(name, sel):
    return {"name": name, "type": "computed", "value": sel}


def S(selector, *params):
    if params:
        return {"selector": selector, "params": list(params)}
    return {"selector": selector}


def cached(var):
    return S("getCachedValue", P("name", var))


def var(name, value):
    return {"name": name, "value": value}


def act(key, preset=None, cached_=None, computed=None, svc=None, skip=None, post=None):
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
    if svc:
        a["saveValueInCache"] = svc
    return a


def group(name, actions, skip=None, repeat=None, parallel=None, check_win=False, flags=None):
    g = {"name": name}
    if flags:
        g.update(flags)
    if skip is not None:
        g["skipCondition"] = skip
    if repeat is not None:
        g["repeat"] = repeat
    if parallel is not None:
        g["parallel"] = parallel
    if check_win:
        g["checkWinCondition"] = True
    g["actions"] = actions
    return g


def NOT(param):
    return S("logicalNOT", param)


def AND(*params):
    return S("logicalAND", *params)


def OR(*params):
    return S("logicalOR", *params)


def eq(a, b):
    return S("equals", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def length(list_param):
    return S("listLength", list_param)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def names_of(ids_param):
    return S("getPlayerNamesByIds", ids_param)


def one_list(param):
    return S("createList", param)


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default)


def obj_set(obj, key_param, value_param):
    return S("setCachedObjectFieldValue", P("objectName", obj), key_param, value_param)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def fmt(key, *args):
    return S("formatString", C("format", key), *args)


def sel_at(list_param, index_param):
    return S("selectElement", list_param, index_param)


def ifelse(cond, then_, else_):
    return S("ifElse", cond, then_, else_)


def readable_names(ids_param):
    return S("listToString", X("list", names_of(ids_param)), P("readable", True))


def names_or_nobody(list_var):
    """'A, B and C' for a non-empty player list, the strings 'nobody' word otherwise."""
    return ifelse(X("condition", gt(X("arg1", length(C("list", list_var))), P("arg2", 0))),
                  X("thenValue", readable_names(C("ids", list_var))),
                  C("elseValue", "nobodyWord"))


def role_name(role_param):
    return obj_get("roleNames", role_param, C("defaultValue", "roleNames.munchkin"))


def role_blurb(role_param):
    return obj_get("roleBlurbs", role_param, C("defaultValue", "roleBlurbs.munchkin"))


def role_img(role_param):
    return obj_get("roleImgs", role_param, C("defaultValue", "roleImgs.munchkin"))


def player_at(index_param):
    return sel_at(C("list", "players"), index_param)


def mod_players(sel):
    return S("remainder", X("arg1", sel), C("arg2", "numPlayers"))


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


ROLE_IDS = ["dorothy", "glinda", "witch", "munchkin", "wizard"]
ROLE_NAMES = {"dorothy": "Dorothy", "glinda": "Glinda", "witch": "Witch",
              "munchkin": "Munchkin", "wizard": "Wizard of Oz"}
ROLE_BLURBS = {
    "dorothy": "everyone's favourite visitor. You have magic. You win if nobody zaps you.",
    "glinda": "the Good Witch. You have magic, and yours lands first. You win if Dorothy is not zapped.",
    "witch": "you have magic. You win if Dorothy gets zapped.",
    "munchkin": "no magic. You just want to stay out of trouble.",
    "wizard": "a humbug with no real magic. You WANT to be zapped - if anyone zaps you, you win alone.",
}
ROLE_IMGS = {r: r for r in ROLE_IDS}   # image aliases == role ids
CLAIM_TARGETS = ["Dorothy", "Glinda", "Munchkin", "No comment"]

STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "zapImg": "banner",
    "roleNames": ROLE_NAMES,
    "roleBlurbs": ROLE_BLURBS,
    "roleImgs": ROLE_IMGS,
    "nobodyWord": "nobody",
    "welcomeHeader": "Welcome to A Day in Oz!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: A Day in Oz",
    "tut1Text": "One sunny day in Munchkinland, everyone gets a secret role. <b>Dorothy</b> and <b>Glinda</b>, the Good Witch, want Dorothy to stay safe; the <b>Witches</b> want to zap Dorothy. <b>Munchkins</b> just want to stay out of trouble. The <b>Wizard of Oz</b> is a humbug who wants to be zapped - by anyone.",
    "tut2Header": "The scramble",
    "tut2Text": "Roles get mixed up on purpose. You see your role card, then <b>pass it to the player on your left</b> and look at the one you receive. Then a few players <b>shuffle their card with both neighbours</b> and draw again - some cards get shuffled twice. Remember everything you saw: it is stale, but it is evidence.",
    "tut3Header": "3 minutes in Munchkinland",
    "tut3Text": "Talk it out on voice. Use the board to <b>claim</b> a role (Dorothy, Glinda, Munchkin or No comment) - you can change your claim at any time, and you can lie. Who saw what during the scramble? If too many people claim the same role, someone is fibbing.",
    "tut4Header": "3... 2... 1... ZAP!",
    "tut4Text": "Time's up: everyone secretly points their magic at one OTHER player (you can't zap yourself). Munchkins and the Wizard have no magic - their zaps do nothing. <b>Glinda's magic lands first</b>: a Witch zapped by Glinda never gets to cast. Then the remaining Witches and Dorothy cast.",
    "tut5Header": "Who wins?",
    "tut5Text": "Wizard zapped by anyone: <b>Wizard +2, nobody else scores</b>. Otherwise: Dorothy zapped - <b>every Witch +2</b>; Dorothy safe - <b>Dorothy and Glinda +2</b>. Every Munchkin nobody zapped <b>+1</b>. At the end, roles are revealed group by group, in the order the magic happens.",
    "tut6Header": "Rounds",
    "tut6Text": "Each round is a fresh deal and a fresh scramble. After every round the host decides whether to keep going; the highest total wins. Rounds are short - play lots.",
    "clipTitle": "A Day in Oz",
    "dealHeader": "Your first card",
    "dealText": "You were dealt: <b>($1)</b> - ($2)<br/><br/>Memorise it. In a moment you pass this card to <b>($3)</b>.",
    "passHeader": "Pass to the left!",
    "passText": "<b>($1)</b> passed you their card. You now hold: <b>($2)</b> - ($3)<br/><br/>(Your first card went to <b>($4)</b>.)",
    "shuffleHeader": "Shuffle with your neighbours",
    "shuffleText": "Your card was shuffled together with <b>($1)</b> and dealt back out. You drew: <b>($2)</b> - ($3)",
    "finalHeader": "Cards are set",
    "finalText": "The scramble is over - the role on your camera is the one you hold. Talk starts now: work out who is who, and remember what you saw.",
    "talkTitle": "Munchkinland - 3 minutes",
    "talkQuestion": "Talk it out! Click a role to CLAIM it - you may lie and change your claim. Nobody can prove a role.",
    "claimTargets": CLAIM_TARGETS,
    "claimOptions": {
        # the portraits do not render as vote icons (Ankit 2026-10-01): these show as coloured squares
        "Dorothy": opt(OZ["dorothy"], "gold"),
        "Glinda": opt(OZ["glinda"], "pink"),
        "Munchkin": opt(OZ["munchkin"], "green"),
        "No comment": opt(DISLIKE, "grey"),
    },
    "talkIndicator": "✨",
    "countdownHeader": "3... 2... 1...",
    "countdownText": "Time's up! Pick who to zap. Glinda's magic lands first.",
    "shotTitle": "ZAP!",
    "shotQuestion": "Point your magic at one other player. Everyone zaps at once.",
    "wizardWinHeader": "The Wizard of Oz wins!",
    "wizardWinText": "<b>($1)</b> was the Wizard and got zapped - pay no attention to the man behind the curtain!<br/>Wizard +2. Nobody else scores this round.",
    "redWinHeader": "Dorothy was zapped!",
    "redWinText": "<b>($1)</b> was Dorothy and got zapped. The Witches (<b>($2)</b>) win the round: +2 each.",
    "blueWinHeader": "Dorothy is safe!",
    "blueWinText": "<b>($1)</b> was Dorothy and nobody zapped her. Dorothy and Glinda (<b>($2)</b>) win the round: +2 each.",
    "zapLine": "($1) [($2)] zapped ($3)",
    "noZapLine": "($1) [($2)] zapped nobody",
    "zapLogHeader": "Who zapped whom: ($1)",
    "munchkinsText": "<br/>Munchkins nobody zapped (<b>($1)</b>): +1 each.",
    "playAgainTitle": "PLAY AGAIN?",
    "wouldYouLikeTo": "Would you like to play another round?",
    "resetScoresKeepScoresTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
    "keepScoresResetScoresOptions": {
        "Keep scores": opt(LIKE, "green"),
        "Reset scores": opt(LIKE, "blue"),
        "I'M SO DONE": opt(DISLIKE, "red"),
    },
    "winnerHeaderFmt": "($1) ($2)!",
    "winsWord": "wins",
    "shareWinWord": "share the win",
}


# ── gameInitOptions ─────────────────────────────────────────────────────────
def roles_preset():
    words = {5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
    out = {}
    for n, w in words.items():
        counts = {}
        for r in ROLE_TABLE[n]:
            counts[r] = counts.get(r, 0) + 1
        out[w] = {"qnt": n, "presets": [{r: counts[r]} for r in ROLE_IDS if r in counts]}
    return out


def role(rid, team, description, prefix, default=False, required=False):
    return {
        "roleInfo": {"id": rid, "name": ROLE_NAMES[rid], "description": description,
                     "avatar": OZ[rid], "team": team, "prefix": prefix},
        "isDefaultRole": default,
        "isRequired": required,
    }


game_init = {
    "allowRecorder": True,
    "roleConfirmation": False,
    "useDefaultRoles": True,
    "allowPlayerBecomeSpectator": True,
    "allowSpectatorBecomePlayer": True,
    "minPlayers": 5,
    "maxPlayers": 10,
    "preferredPlayersQnt": [6, 7, 8, 9],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 5,
    "teams": {
        "good": {"id": "good", "name": "Dorothy", "description": "Keep Dorothy safe!",
                 "color": "#4EC1D0", "roles": ["dorothy", "glinda"]},
        "witches": {"id": "witches", "name": "Witches", "description": "Zap Dorothy!",
                    "color": "#D83232", "roles": ["witch"]},
        "munchkins": {"id": "munchkins", "name": "Munchkins", "description": "Stay out of trouble.",
                      "color": "#9AA5B1", "roles": ["munchkin"]},
        "wizard": {"id": "wizard", "name": "Wizard of Oz", "description": "Get zapped to win!",
                   "color": "#90EE90", "roles": ["wizard"]},
    },
    "roles": [
        role("munchkin", "munchkins", "You don't have any magic. Stay out of trouble: you score a point if nobody zaps you.", "a ", default=True),
        role("dorothy", "good", "Everyone's favourite visitor. You have magic. You and Glinda win if nobody zaps you.", "", required=True),
        role("glinda", "good", "The Good Witch. You have magic, and yours lands first. You win if Dorothy is not zapped.", "", required=True),
        role("witch", "witches", "You have magic. You win if Dorothy gets zapped.", "a ", required=True),
        role("wizard", "wizard", "A humbug with no real magic. If anyone zaps you, you win alone!", "the "),
    ],
    "rolesPreset": roles_preset(),
    "images": {
        "banner": {"url": OZ["banner"]},
        "wallpaper": {"url": OZ["wallpaper"]},
        "dorothy": {"url": OZ["dorothy"], "tooltip": "Dorothy: stay safe - you win if nobody zaps you!"},
        "glinda": {"url": OZ["glinda"], "tooltip": "Glinda: your magic lands first. Keep Dorothy safe!"},
        "witch": {"url": OZ["witch"], "tooltip": "Witch: zap Dorothy!"},
        "munchkin": {"url": OZ["munchkin"], "tooltip": "Munchkin: no magic - stay out of trouble!"},
        "wizard": {"url": OZ["wizard"], "tooltip": "Wizard of Oz: get zapped to win!"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        # the Wizard's hot-air balloon (LottieFiles free "hot-air-balloon-PeJSIACH30"), hosted as raw JSON
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/a_day_in_oz/winner.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/evil_reveal.mp3",
            "secret": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            # reveal stings, one per caster group (Freesound previews, trimmed + loudnorm'd, 2026-10-01)
            "glinda_zap": _SFX + "glinda_zap.mp3",     # "Twinkle Chimes" by everythingsounds
            "witch_zap": _SFX + "witch_zap.mp3",       # "Laughing Witch (or Old Woman) in a Rocking Chair", first 4 s
            "dorothy_zap": _SFX + "dorothy_zap.mp3",   # "Magic15" by RICHERlandTV
            "no_magic": _SFX + "no_magic.mp3",         # "Poof in cloud" by Mateusz_Chenc
        }
    },
}

visual_settings = {
    "isCardAnimationsOff": True,
    "backgroundColor": "#EAF6EA",
    "textColor": "#14452F",
    "borderColor": "#2E9E5B",
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", ifelse(
    X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
    X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
    X("elseValue", one_list(C("arg1", "players.0"))),
))

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", length(C("list", "players"))),
    var("currentMinScore", 0),
    var("playAgain", True),
    var("reset", False),
    var("roleTable", {str(n): r for n, r in ROLE_TABLE.items()}),
    var("roleList", []),
    var("rotated", []),
    var("roleOf", {}),
    var("dealTexts", {}),
    var("dealImgs", {}),
    var("passTexts", {}),
    var("passImgs", {}),
    var("trio", []),
    var("trioRoles", []),
    var("shufTexts", []),
    var("shufImgs", []),
    var("dorothy", []),
    var("glindas", []),
    var("witches", []),
    var("munchkins", []),
    var("wizards", []),
    var("blueTeam", []),
    var("zapOf", {}),
    var("zapLines", []),
    var("zapVoterAt", {}),
    var("zapActorAt", {}),
    var("zapTargetsAt", {}),
    var("survivingWitches", []),
    var("glindaHits", []),
    var("shotList", []),
    var("arrowsGlinda", {}),
    var("arrowsWitch", {}),
    var("arrowsDorothy", {}),
    var("armedDorothy", []),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", names_of(C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma
# reference (as shipped in shark/expired/party_crasher); "Everybody!" stays literal.
tutorial_vote = {
    "key": "createMixVote",
    "payload": {
        "preset": {
            "terminationCondition": "get_all_votes",
            "showResultInRealTime": True,
            "showResultDuration": 2,
            "showResultDelay": 0,
            "point.allowFewerAnswers": True,
            "point.terminationCondition": "get_all_votes",
            "poll.answersQuantity": 1,
            "oneClick": True,
            "allowRevoting": True,
            "poll.terminationCondition": "get_all_votes",
        },
        "cached": {
            "actors": "host",
            "point.targets": "players",
            "point.answersQuantity": "numPlayers",
            "title": "tutorialTitle",
            "poll.targets": "everybodyNobodyTargets",
            "pollVoteTargetsOptions": "everybodyNobodyOptions",
        },
        "computed": {
            "question": fmt("whoNeedsTutorial", X("arg1", name_of(C("id", "host.0")))),
        },
    },
    "saveValueInCache": [
        var("voteResult", cached("lastActionResult.voteResult")),
        var("learners", ifelse(
            X("condition", S("contains", C("list", "players"), C("element", "voteResult.0"))),
            C("thenValue", "voteResult"),
            X("elseValue", ifelse(
                X("condition", S("contains", C("list", "voteResult"), P("element", "Everybody!"))),
                C("thenValue", "players"),
                P("elseValue", []),
            )),
        )),
        var("tutorial", gt(X("arg1", length(C("list", "learners"))), P("arg2", 0))),
    ],
}

SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
LAYOUT = act("changeLayout", preset={"type": "ANNULUS"})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    LAYOUT,
    SHOW_SCORE,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
SMART_PLAYERS = {"type": "smart", "qnt": cached("numPlayers")}
SMART_TRIO = {"type": "smart", "qnt": 3}


def tut(header, text, image=None, duration=14):
    cached_ = {"to": "learners", "header": header, "text": text}
    if image:
        cached_["image"] = image
    return act("createNotification", preset={"duration": duration}, cached_=cached_)


tutorial_group = group("Tutorial", [
    tut("tut1Header", "tut1Text", image="bannerImg"),
    tut("tut2Header", "tut2Text", image="roleImgs.munchkin"),
    tut("tut3Header", "tut3Text", image="roleImgs.glinda"),
    tut("tut4Header", "tut4Text", image="zapImg"),
    tut("tut5Header", "tut5Text", image="roleImgs.wizard"),
    tut("tut6Header", "tut6Text", image="bannerImg", duration=10),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

first_round = group("First round", [
    act("startClip", cached_={"title": "clipTitle"}),
], skip=SKIP_AFTER_FIRST_LOOP)

# ── round setup: the deal and the pass-left ─────────────────────────────────
round_setup = group("Round setup", [
    act("hideRole", cached_={"to": "players", "from": "players"}),
    act("emptyAction", svc=[
        var("roleList", S("shuffleList", X("list", obj_get("roleTable", C("value", "numPlayers"),
                                                            C("defaultValue", "roleTable.10"))))),
        # pass left: seat i receives the card seat i-1 was dealt
        var("rotated", S("concat",
                         X("arg1", S("sublist", C("list", "roleList"),
                                     X("start", S("dec", C("arg", "numPlayers"))), C("end", "numPlayers"))),
                         X("arg2", S("sublist", C("list", "roleList"), P("start", 0),
                                     X("end", S("dec", C("arg", "numPlayers"))))))),
        var("roleOf", S("createDict", C("keys", "players"), C("values", "rotated"))),
        var("dealTexts", []),
        var("dealImgs", []),
        var("passTexts", []),
        var("passImgs", []),
        var("glindaHits", []),
        var("shotList", []),
        var("emptyDict", S("createDict", P("keys", []), P("values", []))),
        var("zapOf", cached("emptyDict")),
        var("zapLines", []),
        var("zapVoterAt", cached("emptyDict")),
        var("zapActorAt", cached("emptyDict")),
        var("zapTargetsAt", cached("emptyDict")),
        var("survivingWitches", []),
        var("arrowsGlinda", cached("emptyDict")),
        var("arrowsWitch", cached("emptyDict")),
        var("arrowsDorothy", cached("emptyDict")),
    ]),
])

# Per-player card text for the deal and the pass, precomputed into
# repeatIndex-aligned lists so the parallel blocks write nothing (Airlock pattern).
prepare_cards = group("Prepare deal and pass cards", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pRole", sel_at(C("list", "roleList"), C("index", "repeatIndex"))),
        var("pPassRole", sel_at(C("list", "rotated"), C("index", "repeatIndex"))),
        var("pLeft", player_at(X("index", mod_players(S("inc", C("arg", "repeatIndex")))))),
        var("pRight", player_at(X("index", mod_players(S("add", X("arg1", S("dec", C("arg", "repeatIndex"))),
                                                            C("arg2", "numPlayers")))))),
        var("dealTexts", S("append", C("list", "dealTexts"),
                           X("element", fmt("dealText",
                                            X("arg1", role_name(C("value", "pRole"))),
                                            X("arg2", role_blurb(C("value", "pRole"))),
                                            X("arg3", name_of(C("id", "pLeft"))))))),
        var("dealImgs", S("append", C("list", "dealImgs"), X("element", role_img(C("value", "pRole"))))),
        var("passTexts", S("append", C("list", "passTexts"),
                           X("element", fmt("passText",
                                            X("arg1", name_of(C("id", "pRight"))),
                                            X("arg2", role_name(C("value", "pPassRole"))),
                                            X("arg3", role_blurb(C("value", "pPassRole"))),
                                            X("arg4", name_of(C("id", "pLeft"))))))),
        var("passImgs", S("append", C("list", "passImgs"), X("element", role_img(C("value", "pPassRole"))))),
    ]),
], repeat=REPEAT_PLAYERS)


def live_role(player_sel, role_sel, skip=None):
    """The scramble updates the camera in real time (Ankit 2026-10-01): set the role the player
    now holds and show it to them alone, so the camera always matches the card they were just told."""
    return [
        act("setRole", computed={"roleId": role_sel, "playerId": one_list(X("arg1", player_sel))}, skip=skip),
        act("showRole", computed={"from": one_list(X("arg1", player_sel)), "to": one_list(X("arg1", player_sel))},
            skip=skip),
    ]


def private_cards(name, header_key, texts, imgs, duration, roles, sound=None):
    preset = {"duration": duration}
    cached_ = {"header": header_key}
    if sound:
        preset["sounds.list"] = [sound]
        preset["sounds.waitForSoundEnd"] = False
        cached_["playList.0"] = "players"
    return group(name, live_role(player_at(C("index", "spaIndex")), sel_at(C("list", roles), C("index", "spaIndex"))) + [
        act("createNotification",
            preset=preset,
            cached_=cached_,
            computed={
                "to": one_list(X("arg1", player_at(C("index", "spaIndex")))),
                "text": sel_at(C("list", texts), C("index", "spaIndex")),
                "image": sel_at(C("list", imgs), C("index", "spaIndex")),
            }),
    ], parallel=SMART_PLAYERS)


deal_cards = private_cards("Deal", "dealHeader", "dealTexts", "dealImgs", 9, "roleList", sound="soundboard.secret")
pass_cards = private_cards("Pass left", "passHeader", "passTexts", "passImgs", 8, "rotated")


# ── the neighbour shuffles: seats 0, 3, 6, 9, each with both neighbours ─────
def shuffle_groups(k):
    skip_k = [gte(P("arg1", k), C("arg2", "numPlayers"))]
    # seat k-1 (wrapping to the last seat for the dealer) and seat k+1 (wrapping to seat 0)
    prev_idx = X("index", S("dec", C("arg", "numPlayers"))) if k == 0 else P("index", k - 1)
    next_idx = P("index", 1) if k == 0 else X("index", S("remainder", P("arg1", k + 1), C("arg2", "numPlayers")))

    def others(i):
        return X("arg1", readable_names(X("ids", S("listsSubtract", C("list1", "trio"),
                                                    X("list2", one_list(C("arg1", f"trio.{i}")))))))

    prep = group(f"Shuffle seat {k} with neighbours", [
        act("emptyAction", svc=[
            var("trio", S("createList",
                          X("arg1", player_at(prev_idx)),
                          X("arg2", player_at(P("index", k))),
                          X("arg3", player_at(next_idx)))),
            var("trioRoles", S("shuffleList", X("list", S("listByDictionary", C("list", "trio"), C("dict", "roleOf"))))),
            var("roleOf", S("setCachedObjectFieldsValues", P("objectName", "roleOf"),
                            C("fieldsNames", "trio"), C("values", "trioRoles"))),
            var("shufTexts", S("createList", *[
                X(f"arg{i + 1}", fmt("shuffleText", others(i),
                                     X("arg2", role_name(C("value", f"trioRoles.{i}"))),
                                     X("arg3", role_blurb(C("value", f"trioRoles.{i}")))))
                for i in range(3)])),
            var("shufImgs", S("createList", *[
                X(f"arg{i + 1}", role_img(C("value", f"trioRoles.{i}"))) for i in range(3)])),
        ]),
    ], skip=skip_k)
    show = group(f"Show shuffle seat {k}", live_role(sel_at(C("list", "trio"), C("index", "spaIndex")),
                                                     sel_at(C("list", "trioRoles"), C("index", "spaIndex")),
                                                     skip=skip_k) + [
        act("createNotification",
            preset={"duration": 8},
            cached_={"header": "shuffleHeader"},
            computed={
                "to": one_list(X("arg1", sel_at(C("list", "trio"), C("index", "spaIndex")))),
                "text": sel_at(C("list", "shufTexts"), C("index", "spaIndex")),
                "image": sel_at(C("list", "shufImgs"), C("index", "spaIndex")),
            },
            skip=skip_k),
    ], parallel=SMART_TRIO)
    return [prep, show]


shuffles = []
for k in SHUFFLE_SEATS:
    shuffles += shuffle_groups(k)

# ── final roles onto the cameras ────────────────────────────────────────────
assign_roles = group("Assign roles", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pRole", obj_get("roleOf", C("value", "p"), P("defaultValue", "munchkin"))),
    ]),
    act("setRole", cached_={"roleId": "pRole", "playerId": "pList"}),
    act("showRole", cached_={"from": "pList", "to": "pList"}),
], repeat=REPEAT_PLAYERS)

role_lists = group("Role lists", [
    act("emptyAction", svc=[
        var("dorothy", S("getPlayersByRole", P("role", "dorothy"))),
        var("glindas", S("getPlayersByRole", P("role", "glinda"))),
        var("witches", S("getPlayersByRole", P("role", "witch"))),
        var("munchkins", S("getPlayersByRole", P("role", "munchkin"))),
        var("wizards", S("getPlayersByRole", P("role", "wizard"))),
        var("blueTeam", S("concat", C("arg1", "dorothy"), C("arg2", "glindas"))),
    ]),
    act("createNotification",
        preset={"duration": 5},
        cached_={"to": "players", "header": "finalHeader", "text": "finalText", "image": "bannerImg"}),
])

# ── Munchkinland talk: 3 minutes on voice, a live claim board ───────────────────────
camp_talk = group("Munchkinland talk", [
    act("createConversationGroup",
        preset={"video": True, "audio": True, "private": False, "isVideoForAll": False},
        cached_={"members": "players", "indicator": "talkIndicator"}),
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "time", "duration": TALK_SECONDS,
                "showResultInRealTime": True, "showResultDuration": 1, "showResultDelay": 0,
                "allowRevoting": True, "oneClick": True, "allowFewerAnswers": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "players", "targets": "claimTargets", "pollVoteTargetsOptions": "claimOptions",
                 "title": "talkTitle", "question": "talkQuestion", "playList.1": "players"}),
    act("destroyConversationGroups"),
])

# ── the zap ────────────────────────────────────────────────────────────
countdown = group("Countdown", [
    act("createNotification",
        preset={"duration": 4, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "countdownHeader",
                 "text": "countdownText", "image": "zapImg"}),
])

# One vote per player, in parallel, so nobody can zap themselves (Ankit 2026-10-01: otherwise the
# Wizard just zaps himself). Each player's target list is precomputed in a sequential pass (smart-parallel
# blocks must look per-player data up by player id), and each vote writes {voter: target} straight into
# zapOf with the value computed inline (no shared scratch var across parallel iterations).
zap_targets = group("Zap targets", [
    act("emptyAction", svc=[
        var("zp", player_at(C("index", "repeatIndex"))),
        var("zpList", one_list(C("arg1", "zp"))),
        # keyed by seat index: the parallel vote reads its seat's voter, actor list and targets with one lookup each
        var("zapVoterAt", obj_set("zapVoterAt", C("fieldName", "repeatIndex"), C("value", "zp"))),
        var("zapActorAt", obj_set("zapActorAt", C("fieldName", "repeatIndex"), C("value", "zpList"))),
        var("zapTargetsAt", obj_set("zapTargetsAt", C("fieldName", "repeatIndex"),
                                    X("value", S("listsSubtract", C("list1", "players"), C("list2", "zpList"))))),
    ]),
], repeat=REPEAT_PLAYERS)

ZAPPED = S("selectElement",
           X("list", S("append", C("list", "lastActionResult.voteResult"), P("element", "none"))),
           P("index", 0))

shot_vote = group("Zap", [
    act("createVote",
        preset={"type": "target_point", "terminationCondition": "get_all_votes", "duration": SHOT_SECONDS,
                "showResultInRealTime": False, "showResultDuration": 0, "showResultDelay": 0,
                "private": True, "oneClick": True, "answersQuantity": 1, "allowFewerAnswers": False},
        cached_={"title": "shotTitle", "question": "shotQuestion"},
        computed={
            "actors": obj_get("zapActorAt", C("value", "spaIndex"), P("defaultValue", [])),
            "targets": obj_get("zapTargetsAt", C("value", "spaIndex"), C("defaultValue", "players")),
        },
        svc=[var("zapOf", obj_set("zapOf", X("fieldName", obj_get("zapVoterAt", C("value", "spaIndex"),
                                                                     P("defaultValue", "none"))),
                                  X("value", ZAPPED)))]),
], parallel=SMART_PLAYERS)

# Rulebook order. Pass 1 (over voters): who did Glinda zap? Her magic lands first.
lifeguard_pass = group("Glinda zaps first", [
    act("emptyAction", svc=[
        var("v", player_at(C("index", "repeatIndex"))),
        var("vTarget", obj_get("zapOf", C("value", "v"), P("defaultValue", "none"))),
        var("vZapped", NOT(X("arg", eq(C("arg1", "vTarget"), P("arg2", "none"))))),
        var("gHit", AND(C("arg1", "vZapped"), X("arg2", S("contains", C("list", "glindas"), C("element", "v"))))),
        var("glindaHits", ifelse(C("condition", "gHit"),
                                 X("thenValue", S("append", C("list", "glindaHits"), C("element", "vTarget"))),
                                 C("elseValue", "glindaHits"))),
        var("vTargetList", one_list(C("arg1", "vTarget"))),
    ]),
    act("emptyAction", skip=[NOT(C("arg", "gHit"))], svc=[
        var("arrowsGlinda", obj_set("arrowsGlinda", C("fieldName", "v"), C("value", "vTargetList"))),
    ]),
], repeat=REPEAT_PLAYERS)

# Anyone zapped by Glinda loses their magic; Munchkins and the Wizard never had any.
armed_pass = group("Who is still armed", [
    act("emptyAction", svc=[
        var("survivingWitches", S("listsSubtract", C("list1", "witches"), C("list2", "glindaHits"))),
        var("armedDorothy", S("listsSubtract", C("list1", "dorothy"), C("list2", "glindaHits"))),
    ]),
])

# Pass 2 (over voters): every zap from a player who still has magic lands. Arrows are kept per caster
# group, so the reveal can show Glinda's, then the Witches', then Dorothy's.
shots_land = group("Shots land", [
    act("emptyAction", svc=[
        var("v", player_at(C("index", "repeatIndex"))),
        var("vTarget", obj_get("zapOf", C("value", "v"), P("defaultValue", "none"))),
        var("vZapped", NOT(X("arg", eq(C("arg1", "vTarget"), P("arg2", "none"))))),
        var("gHit", AND(C("arg1", "vZapped"), X("arg2", S("contains", C("list", "glindas"), C("element", "v"))))),
        var("wHit", AND(C("arg1", "vZapped"), X("arg2", S("contains", C("list", "survivingWitches"), C("element", "v"))))),
        var("dHit", AND(C("arg1", "vZapped"), X("arg2", S("contains", C("list", "armedDorothy"), C("element", "v"))))),
        var("lands", OR(C("arg1", "gHit"), C("arg2", "wHit"), C("arg3", "dHit"))),
        var("shotList", ifelse(C("condition", "lands"),
                               X("thenValue", S("append", C("list", "shotList"), C("element", "vTarget"))),
                               C("elseValue", "shotList"))),
        var("vTargetList", one_list(C("arg1", "vTarget"))),
        var("vRoleName", role_name(X("value", obj_get("roleOf", C("value", "v"), P("defaultValue", "munchkin"))))),
        var("zapLines", S("append", C("list", "zapLines"), X("element", ifelse(
            C("condition", "vZapped"),
            X("thenValue", fmt("zapLine", X("arg1", name_of(C("id", "v"))), C("arg2", "vRoleName"),
                               X("arg3", name_of(X("id", ifelse(C("condition", "vZapped"), C("thenValue", "vTarget"),
                                                               C("elseValue", "v"))))))),
            X("elseValue", fmt("noZapLine", X("arg1", name_of(C("id", "v"))), C("arg2", "vRoleName"))))))),
    ]),
    act("emptyAction", skip=[NOT(C("arg", "wHit"))], svc=[
        var("arrowsWitch", obj_set("arrowsWitch", C("fieldName", "v"), C("value", "vTargetList"))),
    ]),
    act("emptyAction", skip=[NOT(C("arg", "dHit"))], svc=[
        var("arrowsDorothy", obj_set("arrowsDorothy", C("fieldName", "v"), C("value", "vTargetList"))),
    ]),
], repeat=REPEAT_PLAYERS)

outcome = group("Outcome", [
    act("emptyAction", svc=[
        var("wizardWin", gt(X("arg1", length(X("list", S("intersect", C("list1", "wizards"), C("list2", "shotList"))))),
                         P("arg2", 0))),
        var("dorothyZapped", gt(X("arg1", length(X("list", S("intersect", C("list1", "dorothy"), C("list2", "shotList"))))),
                                 P("arg2", 0))),
        var("noWizardWin", NOT(C("arg", "wizardWin"))),
        var("redWin", AND(C("arg1", "noWizardWin"), C("arg2", "dorothyZapped"))),
        var("blueWin", AND(C("arg1", "noWizardWin"), X("arg2", NOT(C("arg", "dorothyZapped"))))),
        var("safeMunchkins", S("listsSubtract", C("list1", "munchkins"), C("list2", "shotList"))),
        var("munchkinsScore", AND(C("arg1", "noWizardWin"),
                                X("arg2", gt(X("arg1", length(C("list", "safeMunchkins"))), P("arg2", 0))))),
        var("winners", ifelse(C("condition", "wizardWin"), C("thenValue", "wizards"),
                              X("elseValue", ifelse(C("condition", "redWin"), C("thenValue", "witches"),
                                                    C("elseValue", "blueTeam"))))),
        var("dorothyNames", names_or_nobody("dorothy")),
        var("witchNames", names_or_nobody("witches")),
        var("blueNames", names_or_nobody("blueTeam")),
        var("wizardNames", names_or_nobody("wizards")),
        var("safeMunchkinNames", names_or_nobody("safeMunchkins")),
        var("noMagic", S("concat", C("arg1", "munchkins"), C("arg2", "wizards"))),
        var("munchkinsLine", ifelse(C("condition", "munchkinsScore"),
                                  X("thenValue", fmt("munchkinsText", C("arg1", "safeMunchkinNames"))),
                                  P("elseValue", ""))),
        var("outcomeHeader", ifelse(C("condition", "wizardWin"), C("thenValue", "wizardWinHeader"),
                                    X("elseValue", ifelse(C("condition", "redWin"), C("thenValue", "redWinHeader"),
                                                          C("elseValue", "blueWinHeader"))))),
        var("outcomeBody", ifelse(C("condition", "wizardWin"),
                                  X("thenValue", fmt("wizardWinText", C("arg1", "wizardNames"))),
                                  X("elseValue", ifelse(C("condition", "redWin"),
                                                        X("thenValue", fmt("redWinText", C("arg1", "dorothyNames"), C("arg2", "witchNames"))),
                                                        X("elseValue", fmt("blueWinText", C("arg1", "dorothyNames"), C("arg2", "blueNames"))))))),
        var("outcomeImg", ifelse(C("condition", "wizardWin"), C("thenValue", "roleImgs.wizard"),
                                 X("elseValue", ifelse(C("condition", "redWin"), C("thenValue", "roleImgs.witch"),
                                                       C("elseValue", "roleImgs.dorothy"))))),
    ]),
])

ARROW_SECONDS = 5


def reveal_stage(name, who_var, sound, arrows_var=None):
    """Reveal one group's roles, then draw that group's arrows with its own sound (Ankit 2026-10-01:
    no cards, no extra delay - the sound plays during drawArrows; a group with no magic sounds on the reveal)."""
    sfx = {"sounds.list": [f"soundboard.{sound}"], "sounds.waitForSoundEnd": False}
    if not arrows_var:
        return group(name, [act("showRole", preset=sfx, cached_={"to": "players", "from": who_var, "playList.0": "players"})])
    no_arrows = [eq(X("arg1", length(X("list", S("getObjectKeys", C("obj", arrows_var))))), P("arg2", 0))]
    return group(name, [
        act("showRole", cached_={"to": "players", "from": who_var}),
        act("drawArrows", preset=dict({"duration": ARROW_SECONDS}, **sfx),
            cached_={"arrows": arrows_var, "playList.0": "players"}, skip=no_arrows),
    ])


# Sequential reveal in the order the magic resolved (Ankit 2026-10-01).
reveal_glinda = reveal_stage("Reveal Glinda", "glindas", "glinda_zap", "arrowsGlinda")
reveal_witches = reveal_stage("Reveal Witches", "witches", "witch_zap", "arrowsWitch")
reveal_dorothy = reveal_stage("Reveal Dorothy", "dorothy", "dorothy_zap", "arrowsDorothy")
reveal_rest = reveal_stage("Reveal Munchkins and the Wizard", "noMagic", "no_magic")

reveal = group("Result", [
    act("createNotification", preset={"isAnnounceOnly": True},
        cached_={"to": "players"},
        computed={"header": fmt("zapLogHeader", X("arg1", S("listToString", C("list", "zapLines"),
                                                              P("readable", False), P("delimiter", "; "))))}),
    act("createNotification",
        preset={"duration": 9, "sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "outcomeHeader", "image": "outcomeImg"},
        computed={"text": S("formatString", P("format", "($1)($2)"), C("arg1", "outcomeBody"), C("arg2", "munchkinsLine"))}),
    act("updateScore", skip=[NOT(C("arg", "wizardWin"))],
        computed={"scores": score_entry(["list", "delta"], [C("arg1", "wizards"), P("arg2", 2)])}),
    act("updateScore", skip=[NOT(C("arg", "redWin"))],
        computed={"scores": score_entry(["list", "delta"], [C("arg1", "witches"), P("arg2", 2)])}),
    act("updateScore", skip=[NOT(C("arg", "blueWin"))],
        computed={"scores": score_entry(["list", "delta"], [C("arg1", "blueTeam"), P("arg2", 2)])}),
    act("updateScore", skip=[NOT(C("arg", "munchkinsScore"))],
        computed={"scores": score_entry(["list", "delta"], [C("arg1", "safeMunchkins"), P("arg2", 1)])}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "winners", "playList.0": "players"}),
    act("emptyAction", preset={"delay": 3}, svc=[var("currentMinScore", S("getMinCurrentScore"))]),
])

# End-of-round host vote — emeralds.json, hoisted the way willpower.json does it.
play_again_vote = group("Play again?", [
    {
        "key": "createVote",
        "payload": {
            "preset": {
                "type": "target_poll",
                "terminationCondition": "get_majority",
                "showResultInRealTime": True,
                "showResultDuration": 1,
                "showResultDelay": 0,
                "duration": 120,
                "allowRevoting": True,
            },
            "cached": {
                "actors": "host",
                "title": "playAgainTitle",
                "question": "wouldYouLikeTo",
                "targets": "resetScoresKeepScoresTargets",
                "pollVoteTargetsOptions": "keepScoresResetScoresOptions",
            },
        },
        "saveValueInCache": [
            var("playAgain", NOT(X("arg", S("isTargetGotMajority", C("voteResult", "lastActionResult"),
                                                P("target", "I'M SO DONE"))))),
            var("reset", S("isTargetGotMajority", C("voteResult", "lastActionResult"), P("target", "Reset scores"))),
        ],
    },
])

reset_scores = group("Reset scores", [
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 0)])}),
], skip=[NOT(C("arg", "reset"))])

end_round = group("End round", [
    act("hideRole", cached_={"to": "players", "from": "players"}),
], check_win=True)

change_players = {"name": "Change players", "turnPlayersToSpectators": True, "turnSpectatorsToPlayers": True,
                  "actions": []}

game_loop = [
    tutorial_group,
    first_round,
    round_setup,
    prepare_cards,
    deal_cards,
    pass_cards,
    *shuffles,
    assign_roles,
    role_lists,
    camp_talk,
    countdown,
    zap_targets,
    shot_vote,
    lifeguard_pass,
    armed_pass,
    shots_land,
    outcome,
    reveal_glinda,
    reveal_witches,
    reveal_dorothy,
    reveal_rest,
    reveal,
    play_again_vote,
    reset_scores,
    end_round,
    change_players,
]

# ── spectator transitions ───────────────────────────────────────────────────
spectator_to_player = [
    act("emptyAction", svc=[
        var("newPlayer", cached("waitingSpectator")),
        var("players", S("allPlayers")),
        var("numPlayers", length(C("list", "players"))),
    ]),
    act("setRole", preset={"roleId": "munchkin"}, computed={"playerId": one_list(C("arg1", "newPlayer"))}),
    act("updateScore", computed={"scores": score_entry(
        ["list", "score"], [X("arg1", one_list(C("arg1", "newPlayer"))), C("arg2", "currentMinScore")])}),
    SHOW_SCORE,
    LAYOUT,
]

player_to_spectator = [
    act("emptyAction", svc=[
        var("players", S("allPlayers")),
        var("numPlayers", length(C("list", "players"))),
    ]),
    LAYOUT,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": fmt(
            "winnerHeaderFmt", C("arg1", "winner"),
            X("arg2", ifelse(
                X("condition", eq(X("arg1", length(X("list", S("getPlayersWithMaxScore")))), P("arg2", 1))),
                C("thenValue", "winsWord"), C("elseValue", "shareWinWord"))))}),
    act("endClip"),
]

game = {
    "gameInitOptions": game_init,
    "visualSettings": visual_settings,
    "turnPlayerToSpectatorActions": player_to_spectator,
    "turnSpectatorToPlayerActions": spectator_to_player,
    "beforeLoopActions": before_loop,
    "gameLoop": game_loop,
    "winCondition": {},
    "playersWinCondition": {
        "gameOverCondition": NOT(C("arg", "playAgain")),
        "winners": names_of(X("ids", S("getPlayersWithMaxScore"))),
    },
    "winnersInfo": {"userIds": S("getPlayersWithMaxScore")},
    "postGameActions": post_game,
}

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {'timers': {'Zap': 20}})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS), "strings keys")
